class_name Interiors
extends RefCounted
## The in-game side of settlement interiors (roadmap 14.4, design §6.1a; plan in
## docs/plans/14_4_ingame.md). InteriorLayout lays a building out (pure data); this turns the
## ground floor of that layout into walk data for WorldGenerator and the pathfinder, and keeps the
## state that changes while playing: doors that lock at night, who is standing in a doorway.
##
## One per WorldGenerator (`gen.interiors`). For each settlement building that is streamed in
## (activate):
##   - a tile per interior cell: FLOOR, or BUILDING under blocking furniture (old indoor props are
##     overridden). Cells the old game logic sends people to (the cell inside the door, tavern
##     seats, townsfolk spots) always stay walkable: a piece covering one is walked through;
##   - closed edges: thin room walls (every edge between two rooms, except where a door is) and
##     the sides of the stair flight;
##   - the stair flight: walkable cells lifted step by step (surface_level), entered from its foot;
##     its top step is the way up (Upstairs.stairs);
##   - its doors (DoorNode reads them).
## Every registered building whose door locks (open_at_night false) closes the step from its
## door_front into the door at night: one way, so whoever is inside can still leave.
##
## Edges are stored per cell as a 4-bit mask of closed exits, in DIRS order (bit i = the step
## DIRS[i] out of the cell is closed).

const DIRS: Array[Vector2i] = [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]
const DIR_VEC := {"N": Vector2i(0, -1), "E": Vector2i(1, 0), "S": Vector2i(0, 1), "W": Vector2i(-1, 0)}
const FACING := {"+y": "S", "-y": "N", "+x": "E", "-x": "W"}
const BLOCK := 16  # cells per side of the index blocks used by has_edges_in
const LAYOUT_CACHE_MAX := 800

static var _layout_lock := Mutex.new()  # a city is laid out on a worker thread (WorldSites.prefetch) and asks layout_of too
static var _layouts: Dictionary = {}  # key -> InteriorLayout output (pure, shared by every world)

## A building's walk data changed (activated): NavGrid drops its cached chunks there (roadmap 14.5).
signal changed(rect: Rect2i)

var night := false
var _town_registered := false
var _last_follow := Vector2i(-999999, -999999)
var occupied: Dictionary = {}  # cell -> true: where walkers stand or step next (doors open for them)
var keyed: Dictionary = {}  # cell -> true: the same, for walkers that ignore night locks (townsfolk)
## On while a walker that ignores night locks (an NPC; Walker.obeys_locks false) paths or steps:
## locks then don't count. Only the hero and monsters are kept out at night.
var ignore_locks := false
var _tile: Dictionary = {}  # cell -> WorldGenerator.Tile
var _walls: Dictionary = {}  # cell -> closed-exit mask (always)
var _locks: Dictionary = {}  # cell (a door_front) -> closed-exit mask (at night)
var _home_edges: Array = []  # [[a, b]]: closed steps in the hero's own house
var _lift: Dictionary = {}  # cell -> levels a stair step is raised
var _room: Dictionary = {}  # cell -> room id (ground floor)
var _active: Dictionary = {}  # building rect -> {b, layout, doors, flight, soft} ({} = no usable layout)
var _registered: Dictionary = {}  # building rect -> true
var _edge_blocks: Dictionary = {}  # Vector2i block -> true where active interiors have closed edges
var _lock_index: Dictionary = {}  # Vector2i block -> Array[Rect2i] of buildings whose door locks
var _lock_parts: Dictionary = {}  # building rect -> Array[Rect2i] parts (shaped buildings only: the rect is their bounding box)


# --- layouts (pure) ----------------------------------------------------------------------------

## True for buildings this system lays out: settlement buildings with an inside.
static func handles(b: Dictionary) -> bool:
	return b.has("interior") and b.has("sid") and bool(b.get("placeholder", false))


## The InteriorLayout of a settlement building ({} for anything else), cached; SetCatalogue's for one that is a finished set.
static func layout_of(b: Dictionary) -> Dictionary:
	if not handles(b):
		return {}
	var key := hash([int(b["sid"]), b["rect"], String(b.get("type", "")), b["door"], b.get("parts", []),
		String(b.get("set", "")), String(b.get("door_side", "")), BuildingShape.layout_version])
	_layout_lock.lock()
	var cached: Variant = _layouts.get(key)
	_layout_lock.unlock()
	if cached != null:
		return cached
	var inp := {"id": int(b["sid"]), "type": String(b.get("type", "")), "rect": b["rect"], "door": b["door"],
		"shape": b.get("shape", ""), "parts": b.get("parts", []), "notches": b.get("notches", []),
		"facing": String(FACING.get(String(b.get("door_side", "+y")), "S")),
		"stories": maxi(int(b.get("stories", 1)), int(b.get("box_stories", 1)))}
	# (a finished building of the 3D world brings its own rooms: SetCatalogue)
	var lay := SetCatalogue.layout_of(b) if String(b.get("set", "")) != "" else InteriorLayout.generate(inp, hash([int(b["sid"]), b["rect"]]))
	var ok := not bool(lay.get("empty", true)) and not (lay["floors"] as Array).is_empty()
	if ok:
		var doors: Array = lay["floors"][0]["doors"]
		ok = not doors.is_empty() and doors[0]["cell"] == b["door"] and doors[0]["to"] == b.get("inside", Vector2i(-99999, -99999))
	if not ok:
		lay = {}
	_layout_lock.lock()
	if _layouts.size() >= LAYOUT_CACHE_MAX:
		_layouts.clear()
	_layouts[key] = lay
	_layout_lock.unlock()
	return lay


## The ground floor's stair flight {cells (bottom first), dir, foot, landing}, or {} (no upper floor).
static func flight_of(b: Dictionary) -> Dictionary:
	var lay := layout_of(b)
	if lay.is_empty() or (lay["floors"] as Array).size() < 2:
		return {}
	var st: Array = lay["floors"][0]["stairs"]
	return st[0] if not st.is_empty() else {}


## True for a layout piece that stands in the way (beds, counters, tables, shelves...). Seats
## (chairs, benches, pews, the throne) are sat on, so they are walked onto; carpets, banners and the
## fighting ring are walked over.
static func blocks(p: Dictionary) -> bool:
	return bool(p.get("blocks", true)) and String(p.get("role_anchor", "")) != "seat"


## The cells of piece `p`.
static func piece_cells(p: Dictionary) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	var pr := Rect2i(p["cell"], p["size"])
	for y in range(pr.position.y, pr.end.y):
		for x in range(pr.position.x, pr.end.x):
			out.append(Vector2i(x, y))
	return out


static var _upper: Dictionary = {}  # [rect, floor] -> {ground-plan cell: tile} of an upper floor


## The tile of ground-plan cell `w` on upper floor `f` (>= 1) of settlement building `b`, from its
## layout (roadmap B4): FLOOR in its rooms, BUILDING under blocking furniture, VOID over the stair
## opening (but its top step, the way down), WALL elsewhere in the footprint, VOID outside it.
## -1 when the layout has no such floor.
static func upper_tile(b: Dictionary, f: int, w: Vector2i) -> int:
	var lay := layout_of(b)
	if lay.is_empty() or f >= (lay["floors"] as Array).size():
		return -1
	var key := [b["rect"], f]
	_layout_lock.lock()
	var t: Variant = _upper.get(key)
	_layout_lock.unlock()
	if t == null:
		var d := {}
		var fl: Dictionary = lay["floors"][f]
		for rm: Dictionary in fl["rooms"]:
			for c: Vector2i in rm["cells"]:
				d[c] = WorldGenerator.Tile.FLOOR
		for p: Dictionary in fl["furniture"]:
			if blocks(p):
				for c in piece_cells(p):
					d[c] = WorldGenerator.Tile.BUILDING
		var top := Vector2i(-99999, -99999)
		var st: Array = lay["floors"][f - 1]["stairs"]
		if not st.is_empty():
			top = (st[0]["cells"] as Array).back()
		for c: Vector2i in fl.get("openings", []):
			d[c] = WorldGenerator.Tile.FLOOR if c == top else WorldGenerator.Tile.VOID
		if not st.is_empty() and not d.has(st[0]["landing"]):
			d[st[0]["landing"]] = WorldGenerator.Tile.FLOOR  # (a stair flush on a back wall: its landing in the border row)
		_layout_lock.lock()
		if _upper.size() > LAYOUT_CACHE_MAX:
			_upper.clear()
		_upper[key] = d
		t = d
		_layout_lock.unlock()
	if (t as Dictionary).has(w):
		return int(t[w])
	return WorldGenerator.Tile.WALL if BuildingShape.contains(BuildingShape.parts_of(b), w) else WorldGenerator.Tile.VOID


## Pixels a storey rises (the stair flight climbs this far).
static func storey_px() -> float:
	return Building.STORY_HEIGHT


# --- registering and activating ------------------------------------------------------------------

## Notes a building's street door for the night locks (idempotent).
func register(b: Dictionary) -> void:
	if not b.has("interior") or not b.has("door_front"):
		return
	var rect: Rect2i = b["rect"]
	if _registered.has(rect):
		return
	_registered[rect] = true
	if bool(b.get("open_at_night", true)):
		return
	var front: Vector2i = b["door_front"]
	var bit := DIRS.find((b["door"] as Vector2i) - front)
	if bit < 0:
		return
	_locks[front] = int(_locks.get(front, 0)) | (1 << bit)
	if BuildingShape.is_shaped(b):
		_lock_parts[rect] = BuildingShape.parts_of(b)
	for k: Vector2i in _blocks_of(rect):
		if not _lock_index.has(k):
			_lock_index[k] = []
		(_lock_index[k] as Array).append(rect)


## Every building of a town (the home city's streamer does this once).
func register_town(town: SettlementTown) -> void:
	for b in town.buildings:
		if not bool(b.get("plot", false)):
			register(b)


## Turns the ground floor of `b`'s layout into walk data (idempotent). `keep` holds extra cells
## that must stay walkable (townsfolk spots). Returns the activation entry ({} = no layout).
func activate(b: Dictionary, keep: Dictionary = {}) -> Dictionary:
	if not handles(b):
		return {}
	var rect: Rect2i = b["rect"]
	if _active.has(rect):
		return _active[rect]
	register(b)
	var lay := layout_of(b)
	if lay.is_empty():
		_active[rect] = {}
		return {}
	var f0: Dictionary = lay["floors"][0]
	var interior: Rect2i = b["interior"]
	var protect := keep.duplicate()
	protect[b["inside"]] = true
	for s: Dictionary in b.get("seats", []):
		protect[s["cell"]] = true
		if s.has("from"):
			protect[s["from"]] = true
	# Rooms.
	for room: Dictionary in f0["rooms"]:
		for c: Vector2i in room["cells"]:
			_room[c] = int(room["id"])
	# Tiles: floor everywhere inside (a shaped building: inside its walls only, never in a notch),
	# furniture blocking where it stands.
	var floor_rects: Array = b.get("inner_parts", [interior])
	for fr: Rect2i in floor_rects:
		for y in range(fr.position.y, fr.end.y):
			for x in range(fr.position.x, fr.end.x):
				_tile[Vector2i(x, y)] = WorldGenerator.Tile.FLOOR
	var soft := {}  # piece id -> true: blocking pieces walked through (they cover a kept cell)
	for p: Dictionary in f0["furniture"]:
		if not blocks(p):
			continue
		var pr := Rect2i(p["cell"], p["size"])
		var covers := false
		for y in range(pr.position.y, pr.end.y):
			for x in range(pr.position.x, pr.end.x):
				covers = covers or protect.has(Vector2i(x, y))
		if covers:
			soft[int(p["id"])] = true
			continue
		for y in range(pr.position.y, pr.end.y):
			for x in range(pr.position.x, pr.end.x):
				_tile[Vector2i(x, y)] = WorldGenerator.Tile.BUILDING
	# Room walls: every edge between two rooms, except doorways.
	var door_edges := {}
	for d: Dictionary in f0["doors"]:
		door_edges[[d["cell"], d["to"]]] = true
		door_edges[[d["to"], d["cell"]]] = true
	for y in range(interior.position.y, interior.end.y):
		for x in range(interior.position.x, interior.end.x):
			var c := Vector2i(x, y)
			for dv: Vector2i in [Vector2i(1, 0), Vector2i(0, 1)]:
				var n := c + dv
				if not interior.has_point(n) or not _room.has(c) or not _room.has(n):
					continue
				if int(_room[c]) != int(_room[n]) and not door_edges.has([c, n]):
					_close(c, n)
	# The stair flight: lifted steps, walked only along the run (from the foot, step to step; a turning stair turns
	# in its corner cell), closed on every other side.
	var flight := flight_of(b)
	if not flight.is_empty():
		var cells: Array = flight["cells"]
		var px := storey_px() / Heights.level_px()
		var foot: Vector2i = flight["foot"]
		if not _room.has(foot) and flight.has("foot_in") and _room.has(flight["foot_in"]):
			# (a stair flush on a back wall: the cell before its foot is in the wall's border row, floor of the room in front)
			_tile[foot] = WorldGenerator.Tile.FLOOR
			_room[foot] = _room[flight["foot_in"]]
		for i in cells.size():
			var c: Vector2i = cells[i]
			_tile[c] = WorldGenerator.Tile.FLOOR
			_lift[c] = px * float(i + 1) / float(cells.size())
			var prev: Vector2i = flight["foot"] if i == 0 else cells[i - 1]
			var next: Vector2i = cells[i + 1] if i + 1 < cells.size() else c
			for dv: Vector2i in DIRS:
				var n := c + dv
				if n == prev or n == next:
					_open(c, n)
				else:
					_close(c, n)
			if not _room.has(c) and _room.has(flight["foot"]):
				_room[c] = _room[flight["foot"]]
	_mark(_edge_blocks, rect)
	_activate_upper(b, lay)
	var entry := {"b": b, "layout": lay, "doors": f0["doors"], "flight": flight, "soft": soft}
	_active[rect] = entry
	changed.emit(rect)
	return entry


## The room walls of the layout's upper floors (B4), in their Upstairs space: every edge between two
## rooms except the floor's doors (never round the stair opening: its top step is the way down, and
## the rest of it is no floor).
func _activate_upper(b: Dictionary, lay: Dictionary) -> void:
	var floors: Array = lay["floors"]
	var rect: Rect2i = b["rect"]
	for f in range(1, floors.size()):
		var fl: Dictionary = floors[f]
		var room := {}
		for rm: Dictionary in fl["rooms"]:
			for c: Vector2i in rm["cells"]:
				room[c] = int(rm["id"])
		var door_edges := {}
		for d: Dictionary in fl["doors"]:
			door_edges[[d["cell"], d["to"]]] = true
			door_edges[[d["to"], d["cell"]]] = true
		for c: Vector2i in fl.get("openings", []):
			room.erase(c)
		for c: Vector2i in room:
			for dv: Vector2i in [Vector2i(1, 0), Vector2i(0, 1)]:
				var n: Vector2i = c + dv
				if room.has(n) and int(room[c]) != int(room[n]) and not door_edges.has([c, n]):
					_close(Upstairs.on_floor(c, f), Upstairs.on_floor(n, f))
		_mark(_edge_blocks, Rect2i(Upstairs.on_floor(rect.position, f), rect.size))


func is_active(b: Dictionary) -> bool:
	return not (_active.get(b.get("rect", Rect2i()), {}) as Dictionary).is_empty()


## The activation entry of the building on `rect` ({} if none or no layout).
func entry_for(rect: Rect2i) -> Dictionary:
	return _active.get(rect, {})


func _close(a: Vector2i, b: Vector2i) -> void:
	var i := DIRS.find(b - a)
	_walls[a] = int(_walls.get(a, 0)) | (1 << i)
	_walls[b] = int(_walls.get(b, 0)) | (1 << (i ^ 1))


## The walls between the rooms of the hero's own house (HomeRooms), in place of those of the house before it. Only in the 3D view: the flat one draws none.
func home_walls(info: Dictionary) -> void:
	for e: Array in _home_edges:
		_open(e[0], e[1])
	_home_edges = []
	if SetCatalogue.in_towns() and info.has("home"):
		_home_edges = HomeRooms.closed_steps(info)
	for e: Array in _home_edges:
		_close(e[0], e[1])
		_mark(_edge_blocks, Rect2i(e[0], Vector2i.ONE))


func _open(a: Vector2i, b: Vector2i) -> void:
	var i := DIRS.find(b - a)
	if _walls.has(a):
		_walls[a] = int(_walls[a]) & ~(1 << i)
	if _walls.has(b):
		_walls[b] = int(_walls[b]) & ~(1 << (i ^ 1))


static func _mark(blocks: Dictionary, r: Rect2i) -> void:
	for k: Vector2i in _blocks_of(r.grow(1)):
		blocks[k] = true


static func _blocks_of(r: Rect2i) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	for by in range(floori(float(r.position.y) / BLOCK), floori(float(r.end.y - 1) / BLOCK) + 1):
		for bx in range(floori(float(r.position.x) / BLOCK), floori(float(r.end.x - 1) / BLOCK) + 1):
			out.append(Vector2i(bx, by))
	return out


static func _block_of(c: Vector2i) -> Vector2i:
	return Vector2i(floori(float(c.x) / BLOCK), floori(float(c.y) / BLOCK))


# --- night locks -------------------------------------------------------------------------------

## Follows the hero's clock (Hero.step): night locks on in the Night phase, and the home city's
## doors registered the first time. `activate_radius` > 0 also lays out every building within that
## many cells of `cell`, as streaming does in the game (headless sims, which have no streamer).
func follow(gen: WorldGenerator, cell: Vector2i, is_night: bool, activate_radius: int = 0) -> void:
	if not _town_registered and gen.town != null:
		_town_registered = true
		register_town(gen.town)
	set_night(is_night)
	if activate_radius > 0 and (cell - _last_follow).length_squared() > 16:
		_last_follow = cell
		var area := Rect2i(cell - Vector2i(activate_radius, activate_radius), Vector2i.ONE * (2 * activate_radius + 1))
		for b in gen.town.buildings:
			if Interiors.handles(b) and area.intersects(b["rect"]):
				activate(b)


## Sets whether it is night (doors lock). Returns true if that changed.
func set_night(on: bool) -> bool:
	if on == night:
		return false
	night = on
	return true


## True when `b`'s street door is locked now (night, and not a tavern, brothel, pit or castle).
func is_locked(b: Dictionary) -> bool:
	return night and b.has("interior") and b.has("open_at_night") and not bool(b["open_at_night"])


# --- queries (WorldGenerator, GridPathfinder) ------------------------------------------------------

## The tile an interior cell has now, or -1 (not overridden).
func tile_override(cell: Vector2i) -> int:
	if _tile.is_empty():
		return -1
	return int(_tile.get(cell, -1))


## Closed exits of a cell (bits in DIRS order), locks included at night.
func wall_mask(cell: Vector2i) -> int:
	var m := int(_walls.get(cell, 0))
	if night and not ignore_locks and not _locks.is_empty():
		m |= int(_locks.get(cell, 0))
	return m


## Closed exits of a cell that never change (room walls, stair sides; no night locks). NavGrid caches these.
func base_wall_mask(cell: Vector2i) -> int:
	return int(_walls.get(cell, 0))


## The night locks that count right now: door_front cell -> closed-exit mask ({} by day, or while
## a walker with keys paths). NavGrid lays these over its cached walls.
func lock_overlay() -> Dictionary:
	if night and not ignore_locks:
		return _locks
	return {}


## True when nothing closes the step from `a` to its neighbour `b` (a diagonal needs all four
## edges round its corner open).
func edge_open(a: Vector2i, b: Vector2i) -> bool:
	if _walls.is_empty() and (not night or ignore_locks or _locks.is_empty()):
		return true
	var d := b - a
	if d.x != 0 and d.y != 0:
		var c1 := Vector2i(b.x, a.y)
		var c2 := Vector2i(a.x, b.y)
		return edge_open(a, c1) and edge_open(c1, b) and edge_open(a, c2) and edge_open(c2, b)
	var i := DIRS.find(d)
	return i < 0 or (wall_mask(a) & (1 << i)) == 0


## True when `to` lies in a building locked for the night and `from` is outside it: there is no way
## in. (A building has one street door, so a lock never matters to a path that doesn't end inside;
## the pathfinder asks this instead of searching round every locked door in town.)
func locked_goal(from: Vector2i, to: Vector2i) -> bool:
	if not night or ignore_locks or _lock_index.is_empty():
		return false
	for r: Rect2i in _lock_index.get(_block_of(to), []):
		if _in_building(r, to) and not _in_building(r, from):
			return true
	return false


## True when `c` is a cell of the building on `r` (its bounding rect): not a notch of a shaped one.
func _in_building(r: Rect2i, c: Vector2i) -> bool:
	if not r.has_point(c):
		return false
	var parts: Array = _lock_parts.get(r, [])
	return parts.is_empty() or BuildingShape.contains(parts, c)


## True if some cell of `rect` (or next to it) may have a closed room wall or stair side (locks
## are left to locked_goal).
func has_edges_in(rect: Rect2i) -> bool:
	if _edge_blocks.is_empty():
		return false
	for by in range(floori(float(rect.position.y) / BLOCK), floori(float(rect.end.y - 1) / BLOCK) + 1):
		for bx in range(floori(float(rect.position.x) / BLOCK), floori(float(rect.end.x - 1) / BLOCK) + 1):
			if _edge_blocks.has(Vector2i(bx, by)):
				return true
	return false


func has_lifts() -> bool:
	return not _lift.is_empty()


## Levels a stair step is raised (0 elsewhere).
func lift_at(cell: Vector2i) -> float:
	return float(_lift.get(cell, 0.0))


## The ground-floor room id at a cell of an active building (-1 if none).
func room_at(cell: Vector2i) -> int:
	return int(_room.get(cell, -1))


## Where walkers stand (and step next): doors open for them. `keyed_cells`: those of walkers that
## ignore night locks (a locked door opens for them from outside too).
func set_occupied(cells: Dictionary, keyed_cells: Dictionary = {}) -> void:
	occupied = cells
	keyed = keyed_cells
