class_name Dungeons
extends RefCounted
## Instanced dungeons (data/dungeons.json). Each dungeon belongs to a location (a
## cemetery's crypt, or a cave, mine or tomb) and has 1-3 levels generated from the seed:
## rooms joined by corridors, up stairs in the first room, down stairs (or the boss and
## its treasure) in the last.
##
## Levels live in their own far-away part of the world grid ("dungeon space", x >= BASE_X),
## so pathfinding, fog of war, monsters and rendering all work unchanged inside them.
## Moving between spaces goes through portals: the entrance <-> level 1's `up`, and
## each level's `down` <-> the next level's `up`. In crypts and grottoes those are stairs; in caves
## and mines (MineLayout) there are no stairs: level 1's `up` is the inner end of a tunnel mouth and
## `down` the end of a sloping tunnel (the "decline"), whose bottom is the next level's `up`.

const DATA_PATH := "res://data/dungeons.json"
const BASE_X := 100_000  # far beyond any walkable surface, near enough for float precision
const REGION_STRIDE := 300  # dungeon-space x block per location region (3 levels x 100)
const REGION_STRIDE_Y := 128  # dungeon-space y block per location region (multiple of chunk_size 16, > level_size 90)
const LEVEL_STRIDE := 100  # levels sit side by side inside the block
const REGION_OFFSET := 200  # keeps block indices positive; locations beyond +-190 regions get no dungeon

var _gen_ref: WeakRef
var _levels: Dictionary = {}  # [region, level] -> layout Dictionary
## Caves and mines: MineLayout.generate takes ~120 ms a level, so it can be made ahead on a worker
## thread (see level_if_ready). Raw layouts (local cells) by [region, level]; jobs by the same key.
## `async_prewarm` is set by the running game (main.gd); tests and sims leave it off: all synchronous.
static var async_prewarm := false
var _mine_raw: Dictionary = {}
var _mine_jobs: Dictionary = {}
var _mine_lock := Mutex.new()
## Chests that have been opened (shared by everyone): cell -> true.
var opened: Dictionary = {}
## One-time bosses (dungeon bosses, camp captains) that have been beaten: slot id -> true.
var defeated_bosses: Dictionary = {}
## Dungeons whose boss is dead: location region -> true (unlocks the boss chest).
var boss_defeated: Dictionary = {}


## Bosses (and the chests they guard) come back BOSS_RESET seconds (24 hours) after they fall.
const BOSS_RESET := 86400.0


## When something is stamped as beaten or opened: the clock (the books keep this).
static func day_of(clock: float) -> float:
	return clock


## True if `key` in `book` (defeated_bosses, boss_defeated, opened) fell less than 24 hours ago.
## (Older saves kept `true` or a day number: those bosses are back.)
static func beaten_today(book: Dictionary, key: Variant, clock: float) -> bool:
	var v: Variant = book.get(key, null)
	return v != null and v is float and clock - float(v) < BOSS_RESET


## Seconds until a beaten boss in `region` is back (0 if it is about now).
func boss_back_in(region: Vector2i, clock: float) -> float:
	var v: Variant = boss_defeated.get(region, null)
	return maxf(0.0, BOSS_RESET - (clock - float(v))) if v is float else 0.0


## A chest opened already? A boss's chest fills again each day, with the boss.
func is_opened(chest: Dictionary, clock: float) -> bool:
	var c: Vector2i = chest["cell"]
	if bool(chest.get("boss", false)):
		return beaten_today(opened, c, clock)
	return opened.has(c)

static var _data: Dictionary = {}


static func data() -> Dictionary:
	if _data.is_empty():
		_data = GameData.load_json(DATA_PATH)
	return _data


func _init(generator: WorldGenerator) -> void:
	_gen_ref = weakref(generator)


func _g() -> WorldGenerator:
	return _gen_ref.get_ref()


static func is_dungeon(cell: Vector2i) -> bool:
	return cell.x >= BASE_X


## {region, level} for a dungeon-space cell.
static func locate(cell: Vector2i) -> Dictionary:
	var lx := cell.x - BASE_X
	var rx := floori(float(lx) / REGION_STRIDE) - REGION_OFFSET
	var bx := BASE_X + (rx + REGION_OFFSET) * REGION_STRIDE
	var ry := floori(float(cell.y + bx) / REGION_STRIDE_Y)
	var level := posmod(lx, REGION_STRIDE) / LEVEL_STRIDE + 1
	return {"region": Vector2i(rx, ry), "level": level}


## Top-left cell of a level's grid. `y` cancels `bx` so isometric screen Y `(x + y) * 16` stays
## near 0 rather than ~3.56M, keeping Godot's `is_equal_approx` Y-sort tolerance (`1e-5 * |y|`)
## sub-pixel instead of ~36 px.
static func origin(region: Vector2i, level: int) -> Vector2i:
	var bx := BASE_X + (region.x + REGION_OFFSET) * REGION_STRIDE
	return Vector2i(bx + (level - 1) * LEVEL_STRIDE, -bx + region.y * REGION_STRIDE_Y)


## "world" for the overworld, or "region.x,region.y,level" for a dungeon level.
static func space_key(cell: Vector2i) -> String:
	if not is_dungeon(cell):
		return "world"
	var l := locate(cell)
	return "%d,%d,%d" % [l["region"].x, l["region"].y, l["level"]]


## The dungeon info of a location region ({type, levels, entrance, name}), or {}.
func dungeon_of(region: Vector2i) -> Dictionary:
	if absi(region.x) > REGION_OFFSET - 10 or absi(region.y) > REGION_OFFSET - 10:
		return {}  # too far out to fit in dungeon space
	var p := _g().pois.poi_in_region(region)
	var d: Dictionary = p.get("dungeon", {}) if not p.is_empty() else {}
	if d.is_empty() and _g().sites != null:
		d = _g().sites.town_mine_dungeon(region)  # (the mine under a mining town)
	return d


## A level's layout (generated on first use): {region, level, floor_cells: {cell: true},
## rooms: [Rect2i], up: Vector2i, down: Vector2i (or none), boss_room: Rect2i or empty,
## chests: [{cell, locked, boss}], type, levels}.
func level(region: Vector2i, lvl: int) -> Dictionary:
	var key := [region, lvl]
	if _levels.has(key):
		return _levels[key]
	var d := dungeon_of(region)
	var layout := {} if d.is_empty() or lvl < 1 or lvl > int(d["levels"]) else _generate(region, lvl, d)
	_levels[key] = layout
	return layout


## A level's layout if it was made already, else {} (never makes one: for cheap look-ups such as wild plants).
func level_if_made(region: Vector2i, lvl: int) -> Dictionary:
	return _levels.get([region, lvl], {})


## Types whose levels come from MineLayout (organic tunnels, no stairs).
static func uses_mine_layout(dungeon_type: String) -> bool:
	return dungeon_type == "cave" or dungeon_type == "mine" or dungeon_type == "corrupted_oasis"


## Like level(), but a cave or mine level that is not made yet is started on a worker thread and {}
## returned (ask again later): the hero's planning never stalls a frame on it. Same as level() when
## `async_prewarm` is off or for the other dungeon types.
func level_if_ready(region: Vector2i, lvl: int) -> Dictionary:
	var key := [region, lvl]
	if _levels.has(key):
		return _levels[key]
	var d := dungeon_of(region)
	if not async_prewarm or d.is_empty() or lvl < 1 or lvl > int(d["levels"]) or not uses_mine_layout(String(d["type"])):
		return level(region, lvl)
	_mine_lock.lock()
	var ready := _mine_raw.has(key)
	_mine_lock.unlock()
	if ready:
		return level(region, lvl)
	prewarm(region, lvl)
	return {}


## Starts making a cave or mine level (raw layout) on a worker thread, once.
func prewarm(region: Vector2i, lvl: int) -> void:
	var key := [region, lvl]
	var d := dungeon_of(region)
	if d.is_empty() or lvl < 1 or lvl > int(d["levels"]) or not uses_mine_layout(String(d["type"])) or _levels.has(key):
		return
	_mine_lock.lock()
	var busy := _mine_raw.has(key) or _mine_jobs.has(key)
	_mine_lock.unlock()
	if busy:
		return
	MineLayout.config()  # (read the tunables here, not racing on a worker)
	var kind := String(d["type"])
	var levels := int(d["levels"])
	var seed_value := _mine_seed(region)
	# (the worker captures plain values and the mine store only: never `self`, the generator or the world)
	var store := _mine_raw
	var lock := _mine_lock
	var job := ThreadJobs.start(func() -> void:
		var raw := MineLayout.generate(seed_value, kind, lvl, levels)
		lock.lock()
		store[key.duplicate()] = raw
		lock.unlock(), "mine level")
	_mine_lock.lock()
	_mine_jobs[key] = job
	_mine_lock.unlock()


## Waits for the worker making this level, if any (a level wanted now beats making it twice).
func _join_mine_job(key: Array) -> void:
	_mine_lock.lock()
	var job: Variant = _mine_jobs.get(key, null)
	_mine_jobs.erase(key)
	_mine_lock.unlock()
	if job != null:
		ThreadJobs.wait(int(job))


func _mine_seed(region: Vector2i) -> int:
	return hash([_g().world_seed, "mine_layout", region.x, region.y])


## Where a hero saved at `cell` in a cave or mine stands now: the cell itself when it is floor, else
## the level's `up` (the layouts of old saves were different caves).
func safe_cell(cell: Vector2i) -> Vector2i:
	if not is_dungeon(cell):
		return cell
	var at := locate(cell)
	var d := dungeon_of(at["region"])
	if d.is_empty() or not uses_mine_layout(String(d["type"])):
		return cell
	var lay := level(at["region"], at["level"])
	if lay.is_empty() or (lay["floor_cells"] as Dictionary).has(cell):
		return cell
	return lay["up"]


## Where a game started "in" a dungeon level stands: its `up`, and in a cave or mine two cells inside
## the tunnel mouth (a hero on the portal cell itself would at once plan to leave).
func start_cell(region: Vector2i, lvl: int) -> Vector2i:
	var lay := level(region, lvl)
	if lay.is_empty():
		return Vector2i.ZERO
	if bool(lay.get("organic", false)):
		return lay["arrive"]
	return lay["up"]


## The cell a hero comes out at when arriving at a cave or mine level's `up` (from above, `from_below`
## false) or at its `down` (from below, true): two cells inside the tunnel, off the portal cell.
func arrival_in(lay: Dictionary, from_below: bool) -> Vector2i:
	var fc: Dictionary = lay["floor_cells"]
	var base: Vector2i = lay["down"] if from_below else lay["up"]
	var inward: Vector2i = -(lay["decline_dir"] as Vector2i) if from_below else (lay["entry_dir"] as Vector2i)
	for k in [2, 1]:
		if fc.has(base + inward * k):
			return base + inward * k
	return base


func tile_at(cell: Vector2i) -> int:
	var l := locate(cell)
	var lay := level(l["region"], l["level"])
	if lay.is_empty():
		return WorldGenerator.Tile.VOID
	var floor_cells: Dictionary = lay["floor_cells"]
	if is_cave_style(lay) and not floor_cells.has(cell):
		return WorldGenerator.Tile.VOID  # caves and mines have no built walls: just the dark beyond
	if floor_cells.has(cell):
		if lay.get("smelter", Vector2i(-99999, 0)) == cell:
			return WorldGenerator.Tile.BUILDING  # the mine's smelter
		if (lay.get("blocking_cells", {}) as Dictionary).has(cell):
			return WorldGenerator.Tile.BUILDING  # blocking dungeon prop (pillar, sarcophagus, brazier, altar...)
		return WorldGenerator.Tile.BUILDING if (lay["chest_cells"] as Dictionary).has(cell) else WorldGenerator.Tile.ROAD
	for dy in range(-1, 2):
		for dx in range(-1, 2):
			if floor_cells.has(cell + Vector2i(dx, dy)):
				return WorldGenerator.Tile.WALL
	return WorldGenerator.Tile.VOID


## A mine or cave: dark cell right beside the cave floor. The floor is drawn on into these (and
## the outline cut by CaveEdges), so the cave's edge is a natural line, not the tiles' zigzag.
func is_cave_rim(cell: Vector2i) -> bool:
	var l := locate(cell)
	var lay := level(l["region"], l["level"])
	if lay.is_empty() or not is_cave_style(lay):
		return false
	var fc: Dictionary = lay["floor_cells"]
	if fc.has(cell):
		return false
	for dy in range(-1, 2):
		for dx in range(-1, 2):
			if fc.has(cell + Vector2i(dx, dy)):
				return true
	return false


## True for organic cave-style dungeons ("cave", "swamp_cave", and "corrupted_oasis") that use
## ragged cavern carving, CaveEdges outlines, and RockWall rims (independent of whether `mineable`).
static func is_cave_style(spec_or_style: Variant) -> bool:
	var s := ""
	if spec_or_style is String:
		s = String(spec_or_style)
	elif spec_or_style is Dictionary:
		var d := spec_or_style as Dictionary
		if d.has("style"):
			s = String(d["style"])
		elif d.has("type"):
			s = style_of(String(d["type"]))
		elif bool(d.get("mineable", false)):
			s = "cave"
	return s == "cave" or s == "swamp_cave" or s == "corrupted_oasis"


## Monster danger (0-5) on a dungeon cell: 0 for peaceful mines/caves, else base danger plus depth.
func danger_at(cell: Vector2i) -> int:
	var l := locate(cell)
	var d := dungeon_of(l["region"])
	if d.is_empty():
		return 1
	var spec: Dictionary = (data()["types"] as Dictionary).get(d["type"], {})
	var base := int(spec.get("danger", 3))
	if base <= 0:
		return 0
	return clampi(base + int(l["level"]) - 1, 1, 5)


## Visual style of a dungeon type ("crypt" or "cave", from data/dungeons.json).
static func style_of(dungeon_type: String) -> String:
	var spec: Dictionary = (data().get("types", {}) as Dictionary).get(dungeon_type, {})
	return String(spec.get("style", "cave" if bool(spec.get("mineable", false)) else "crypt"))


## Visual style of the dungeon at `cell` ("crypt", "cave", or "" when not in a dungeon).
func style_at(cell: Vector2i) -> String:
	if not is_dungeon(cell):
		return ""
	var d := dungeon_of(locate(cell)["region"])
	return style_of(String(d.get("type", ""))) if not d.is_empty() else ""


## Is this dungeon wall mineable? (Walls in mines and caves.)
func mineable_wall(cell: Vector2i) -> bool:
	var d := dungeon_of(locate(cell)["region"])
	return not d.is_empty() and bool(((data()["types"] as Dictionary).get(d["type"], {}) as Dictionary).get("mineable", false))


## The next portal on the way from `from` to `to`: {portal: cell to walk to, arrive: cell
## you come out at}, or {} if both are in the same space.
func next_portal(from: Vector2i, to: Vector2i) -> Dictionary:
	if space_key(from) == space_key(to):
		return {}
	if not is_dungeon(from):
		var target := locate(to)
		var d := dungeon_of(target["region"])
		var first := level(target["region"], 1)
		if d.is_empty() or first.is_empty():
			return {}
		return {"portal": d["entrance"], "arrive": first.get("arrive", first["up"])}
	var here := locate(from)
	var region: Vector2i = here["region"]
	var lvl: int = here["level"]
	var lay := level(region, lvl)
	if lay.is_empty():
		return {}
	if is_dungeon(to):
		var there := locate(to)
		if there["region"] == region and int(there["level"]) > lvl and lay.has("down"):
			var below := level(region, lvl + 1)
			return {"portal": lay["down"], "arrive": below.get("arrive", below["up"])}
	if lvl == 1:
		return {"portal": lay["up"], "arrive": dungeon_of(region)["entrance"]}
	var above := level(region, lvl - 1)
	return {"portal": lay["up"], "arrive": above.get("arrive_down", above["down"])}


# --- Generation ------------------------------------------------------------------

func _generate(region: Vector2i, lvl: int, d: Dictionary) -> Dictionary:
	var spec: Dictionary = (data()["types"] as Dictionary).get(d["type"], {})
	if uses_mine_layout(String(d["type"])):
		return _generate_mine(region, lvl, d, spec)
	var style := style_of(String(d["type"]))
	var size := int(spec.get("level_size", data().get("level_size", 80)))
	var o := origin(region, lvl)
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([_g().world_seed, "dungeon", region.x, region.y, lvl])
	var rooms_range: Array = spec.get("rooms", [5, 8])
	var room_size: Array = spec.get("room_size", [4, 8])
	var corridor := int(spec.get("corridor", 1))
	var want := rng.randi_range(int(rooms_range[0]), int(rooms_range[1]))

	var rooms: Array[Rect2i] = []
	var rmin := int(room_size[0])
	var rmax := int(room_size[1])
	var grand_min := mini(11, rmax)
	var is_swamp_boss := (style == "swamp_cave" or style == "corrupted_oasis") and lvl == int(d["levels"]) and String(spec.get("boss", "")) != ""
	var swamp_boss_idx := -1
	if style == "crypt" and rmax >= 11:
		# Place 2-3 grand vaulted halls (>= 11x11 up to rmax) first so they always fit cleanly,
		# then fill the rest with cozy-to-medium side chambers for strong spatial contrast.
		var grand_want := 2 if want <= 6 else 3
		for _try in 600:
			if rooms.size() >= want:
				break
			var make_grand := rooms.size() < grand_want
			var lo := grand_min if make_grand else rmin
			var hi := rmax if make_grand else (mini(rmax, 10) if rooms.size() % 2 == 0 else rmax)
			var w := rng.randi_range(lo, hi)
			var h := rng.randi_range(lo, hi)
			var r := Rect2i(o + Vector2i(rng.randi_range(3, size - w - 4), rng.randi_range(3, size - h - 4)), Vector2i(w, h))
			if rooms.any(func(x: Rect2i) -> bool: return x.grow(2).intersects(r)):
				continue
			rooms.append(r)
	elif style == "swamp_cave" or style == "corrupted_oasis":
		var margin := 4 if style == "swamp_cave" else 3
		if is_swamp_boss:
			# Reserve a spacious Boss Chamber first so floor-3 bosses (Bog Witch AoEs /
			# Crimson Wendigo dancer strafes & lunges) always have dramatic arena space.
			var min_boss_dim := 11 if style == "corrupted_oasis" else 10
			var blo := clampi(maxi(min_boss_dim, rmax - 1), rmin, rmax + 2)
			var bw := rng.randi_range(blo, rmax + (2 if style == "swamp_cave" else 0))
			var bh := rng.randi_range(blo, rmax + (2 if style == "swamp_cave" else 0))
			var br := Rect2i(o + Vector2i(rng.randi_range(margin, size - bw - margin - 1), rng.randi_range(margin, size - bh - margin - 1)), Vector2i(bw, bh))
			rooms.append(br)
			swamp_boss_idx = 0
		var pad_passes: Array = [5, 3] if style == "swamp_cave" else [2, 1]
		for pass_pad_v in pad_passes:
			var pass_pad: int = int(pass_pad_v)
			for _try in 420:
				if rooms.size() >= want:
					break
				var hi := mini(rmax, 8 if style == "swamp_cave" else 10) if pass_pad <= 3 else rmax
				var w := rng.randi_range(rmin, hi)
				var h := rng.randi_range(rmin, hi)
				var r := Rect2i(o + Vector2i(rng.randi_range(margin, size - w - margin - 1), rng.randi_range(margin, size - h - margin - 1)), Vector2i(w, h))
				if rooms.any(func(x: Rect2i) -> bool: return x.grow(pass_pad).intersects(r)):
					continue
				rooms.append(r)
	else:
		for _try in 300:
			if rooms.size() >= want:
				break
			var w := rng.randi_range(rmin, rmax)
			var h := rng.randi_range(rmin, rmax)
			var r := Rect2i(o + Vector2i(rng.randi_range(3, size - w - 4), rng.randi_range(3, size - h - 4)), Vector2i(w, h))
			if rooms.any(func(x: Rect2i) -> bool: return x.grow(2).intersects(r)):
				continue
			rooms.append(r)

	# Order rooms into a winding chain (nearest neighbour), so the first and last are far apart.
	var chain: Array[Rect2i] = []
	if style == "crypt" and rmax >= 11 and rooms.size() >= 2:
		# Start in a non-grand entrance chamber when available; on the final level, guarantee the
		# furthest grand hall is the final Boss Chamber.
		var start_i := 0
		for i in rooms.size():
			if rooms[i].size.x < grand_min or rooms[i].size.y < grand_min:
				start_i = i
				break
		var left: Array[Rect2i] = []
		for i in rooms.size():
			if i != start_i:
				left.append(rooms[i])
		chain.append(rooms[start_i])
		var boss_reserve := Rect2i()
		if lvl == int(d["levels"]):
			var best_bi := -1
			var best_dist := -1.0
			var sc := chain[0].get_center()
			for i in left.size():
				if left[i].size.x >= grand_min and left[i].size.y >= grand_min:
					var dist := Vector2(left[i].get_center() - sc).length()
					if dist > best_dist:
						best_dist = dist
						best_bi = i
			if best_bi >= 0:
				boss_reserve = left[best_bi]
				left.remove_at(best_bi)
		while not left.is_empty():
			var last := chain[chain.size() - 1].get_center()
			left.sort_custom(func(a: Rect2i, b: Rect2i) -> bool: return Vector2(a.get_center() - last).length() < Vector2(b.get_center() - last).length())
			chain.append(left.pop_front())
		if boss_reserve.has_area():
			chain.append(boss_reserve)
	elif is_swamp_boss and swamp_boss_idx >= 0 and rooms.size() >= 2:
		# Put the spacious Boss Chamber last and start in the room furthest from it.
		var boss_reserve := rooms[swamp_boss_idx]
		var left: Array[Rect2i] = []
		for i in rooms.size():
			if i != swamp_boss_idx:
				left.append(rooms[i])
		var best_si := 0
		var best_dist := -1.0
		var bc := boss_reserve.get_center()
		for i in left.size():
			var dist := Vector2(left[i].get_center() - bc).length()
			if dist > best_dist:
				best_dist = dist
				best_si = i
		chain.append(left[best_si])
		left.remove_at(best_si)
		while not left.is_empty():
			var last := chain[chain.size() - 1].get_center()
			left.sort_custom(func(a: Rect2i, b: Rect2i) -> bool: return Vector2(a.get_center() - last).length() < Vector2(b.get_center() - last).length())
			chain.append(left.pop_front())
		chain.append(boss_reserve)
	else:
		chain = [rooms[0]]
		var left := rooms.slice(1)
		while not left.is_empty():
			var last := chain[chain.size() - 1].get_center()
			left.sort_custom(func(a: Rect2i, b: Rect2i) -> bool: return Vector2(a.get_center() - last).length() < Vector2(b.get_center() - last).length())
			chain.append(left.pop_front())

	var floor_cells := {}
	var crypt_dead_ends: Array[Rect2i] = []
	var swamp_dead_ends: Array[Rect2i] = []
	var swamp_side_rooms: Array[Rect2i] = []
	if style == "crypt" and chain.size() >= 3:
		# Branching catacomb layout: a compact main spine (arrival -> halls -> down/boss),
		# side-wing rooms off intermediate halls, and dedicated dead-end treasure vaults!
		var spine_max := clampi(chain.size() - 1, 4, 6)
		var spine: Array[Rect2i] = [chain[0]]
		var extra_pool: Array[Rect2i] = []
		var middle: Array[Rect2i] = []
		for i in range(1, chain.size() - 1):
			middle.append(chain[i])
		var keep_mid := mini(middle.size(), spine_max - 2)
		# Prefer grand halls along the main spine so players traverse dramatic vaulted rooms
		var grand_mid: Array[Rect2i] = []
		var small_mid: Array[Rect2i] = []
		for mr: Rect2i in middle:
			if mr.size.x >= grand_min and mr.size.y >= grand_min:
				grand_mid.append(mr)
			else:
				small_mid.append(mr)
		var chosen_mid: Array[Rect2i] = []
		for gr: Rect2i in grand_mid:
			if chosen_mid.size() < keep_mid:
				chosen_mid.append(gr)
			else:
				extra_pool.append(gr)
		for sr: Rect2i in small_mid:
			if chosen_mid.size() < keep_mid:
				chosen_mid.append(sr)
			else:
				extra_pool.append(sr)
		# Re-order chosen spine middle rooms nearest-neighbour from arrival to exit/boss
		var rem_mid := chosen_mid.duplicate()
		while not rem_mid.is_empty():
			var prev_c := spine[spine.size() - 1].get_center()
			rem_mid.sort_custom(func(a: Rect2i, b: Rect2i) -> bool: return Vector2(a.get_center() - prev_c).length() < Vector2(b.get_center() - prev_c).length())
			spine.append(rem_mid.pop_front())
		var end_room: Rect2i = chain[chain.size() - 1]
		spine.append(end_room)

		var all_rooms: Array[Rect2i] = spine.duplicate()
		var side_rooms: Array[Rect2i] = []
		for r: Rect2i in all_rooms:
			_fill_room(floor_cells, r)
		for i in range(1, spine.size()):
			_corridor(floor_cells, spine[i - 1].get_center(), spine[i].get_center(), corridor, rng)

		# Attach any non-spine initial rooms as branching side wings off intermediate spine rooms
		for er: Rect2i in extra_pool:
			var best_pi := 1
			var best_d := 1e9
			for pi in range(1, maxi(2, spine.size() - 1)):
				var dd := Vector2(er.get_center() - spine[pi].get_center()).length()
				if dd < best_d:
					best_d = dd
					best_pi = pi
			_fill_room(floor_cells, er)
			_corridor(floor_cells, spine[best_pi].get_center(), er.get_center(), corridor, rng)
			all_rooms.append(er)
			side_rooms.append(er)

		# Sprout 2-3 new branching side chambers (6x6..9x9) off multiple sides of spine halls
		var side_want := rng.randi_range(2, 3)
		var anchors: Array[Rect2i] = []
		for pi in range(1, spine.size() - 1):
			anchors.append(spine[pi])
		if anchors.is_empty():
			anchors.append(spine[0])
		for si in side_want:
			var anc: Rect2i = anchors[(si + rng.randi_range(0, anchors.size() - 1)) % anchors.size()]
			var placed := _try_place_crypt_branch(floor_cells, all_rooms, anc, o, size, 6, 9, corridor, rng)
			if placed.has_area():
				all_rooms.append(placed)
				side_rooms.append(placed)

		# One optional shortcut loop between nearby spine/side rooms (placed BEFORE dead-end vaults so
		# dead-end treasure vaults can NEVER be intersected or turned into pass-through rooms!)
		var loop_pool: Array[Rect2i] = []
		for pi in range(1, spine.size() - 1):
			loop_pool.append(spine[pi])
		for sr: Rect2i in side_rooms:
			loop_pool.append(sr)
		if loop_pool.size() >= 3 and rng.randf() < 0.70:
			var best_a := -1
			var best_b := -1
			var best_ld := 28.0
			for a in loop_pool.size():
				for b in range(a + 2, loop_pool.size()):
					var dd := Vector2(loop_pool[a].get_center() - loop_pool[b].get_center()).length()
					if dd < best_ld and dd >= 10.0:
						best_ld = dd
						best_a = a
						best_b = b
			if best_a >= 0:
				_corridor(floor_cells, loop_pool[best_a].get_center(), loop_pool[best_b].get_center(), corridor, rng)

		# Sprout 3-4 dedicated dead-end treasure vaults (6x6..7x7) off side rooms and spine halls!
		# Prefer extending off side_rooms first (creating multi-room side wings ending in treasure!),
		# plus direct alcoves off spine halls. Because they're placed last with clean corridor collision checks,
		# every single treasure vault is guaranteed to be a true single-entry dead-end!
		var vault_want := rng.randi_range(3, 4)
		var vault_anchors: Array[Rect2i] = []
		for sr: Rect2i in side_rooms:
			vault_anchors.append(sr)
		for pi in range(1, spine.size() - 1):
			vault_anchors.append(spine[pi])
		vault_anchors.append(spine[0])
		for vi in vault_want:
			var got := Rect2i()
			for ai in vault_anchors.size():
				var anc: Rect2i = vault_anchors[(vi + ai) % vault_anchors.size()]
				got = _try_place_crypt_branch(floor_cells, all_rooms, anc, o, size, 6, 7, corridor, rng)
				if got.has_area():
					all_rooms.append(got)
					crypt_dead_ends.append(got)
					break

		# Rebuild `chain` with arrival room FIRST (index 0) and down/boss room LAST (index -1)
		chain = [spine[0]]
		for pi in range(1, spine.size() - 1):
			chain.append(spine[pi])
		for sr: Rect2i in side_rooms:
			chain.append(sr)
		for vr: Rect2i in crypt_dead_ends:
			chain.append(vr)
		chain.append(end_room)
	elif style == "swamp_cave" and chain.size() >= 3:
		# Double-sized exploratory Swamp Cave: winding tunnel spine (arrival -> main grotto chambers -> down/boss),
		# branching side-rooms off tunnels/halls, and dedicated dead-end alcoves that sometimes hold treasure chests!
		var spine_max := clampi(chain.size() - 2, 4, 6)
		var spine: Array[Rect2i] = [chain[0]]
		var extra_pool: Array[Rect2i] = []
		var end_room: Rect2i = chain[chain.size() - 1]
		for i in range(1, chain.size() - 1):
			if spine.size() < spine_max - 1:
				spine.append(chain[i])
			else:
				extra_pool.append(chain[i])
		spine.append(end_room)

		var all_rooms: Array[Rect2i] = spine.duplicate()
		for r: Rect2i in all_rooms:
			_fill_room(floor_cells, r)
		for i in range(1, spine.size()):
			_corridor(floor_cells, spine[i - 1].get_center(), spine[i].get_center(), corridor, rng)

		# Connect leftover chambers as branching side-rooms via winding tunnels off nearest spine chamber
		for er: Rect2i in extra_pool:
			var best_pi := 1
			var best_d := 1e9
			for pi in range(1, maxi(2, spine.size() - 1)):
				var dd := Vector2(er.get_center() - spine[pi].get_center()).length()
				if dd < best_d:
					best_d = dd
					best_pi = pi
			_fill_room(floor_cells, er)
			_corridor(floor_cells, spine[best_pi].get_center(), er.get_center(), corridor, rng)
			all_rooms.append(er)
			swamp_side_rooms.append(er)

		# Sprout 3-4 branching side-rooms (6x6..8x8) off distinct sides of spine chambers via clean rock tunnels!
		var side_want := rng.randi_range(3, 4)
		var side_anchors: Array[Rect2i] = []
		for pi in range(1, spine.size() - 1):
			side_anchors.append(spine[pi])
		if side_anchors.is_empty():
			side_anchors.append(spine[0])
		for si in side_want:
			for ai in side_anchors.size():
				var anc: Rect2i = side_anchors[(si + ai) % side_anchors.size()]
				var placed := _try_place_crypt_branch(floor_cells, all_rooms, anc, o, size, 6, 8, corridor, rng)
				if placed.has_area():
					all_rooms.append(placed)
					swamp_side_rooms.append(placed)
					break

		# Sprout 4-6 true single-entry dead-end alcoves & blind tunnels (4x4..6x6) off side-rooms & spine halls!
		# Placed LAST so dead-ends are guaranteed to be genuine dead-end branches that sometimes hold treasure chests.
		var dead_want := rng.randi_range(4, 6)
		var dead_anchors: Array[Rect2i] = []
		for sr: Rect2i in swamp_side_rooms:
			dead_anchors.append(sr)
		for pi in range(1, spine.size() - 1):
			dead_anchors.append(spine[pi])
		dead_anchors.append(spine[0])
		for di in dead_want:
			for ai in dead_anchors.size():
				var anc: Rect2i = dead_anchors[(di + ai) % dead_anchors.size()]
				var got := _try_place_crypt_branch(floor_cells, all_rooms, anc, o, size, 4, 6, corridor, rng)
				if got.has_area():
					all_rooms.append(got)
					swamp_dead_ends.append(got)
					break

		# Rebuild `chain` keeping arrival room FIRST (index 0) and down/boss room LAST (index -1)
		chain = [spine[0]]
		for pi in range(1, spine.size() - 1):
			chain.append(spine[pi])
		for sr: Rect2i in swamp_side_rooms:
			chain.append(sr)
		for vr: Rect2i in swamp_dead_ends:
			chain.append(vr)
		chain.append(end_room)
	else:
		for r in chain:
			_fill_room(floor_cells, r)
		for i in range(1, chain.size()):
			_corridor(floor_cells, chain[i - 1].get_center(), chain[i].get_center(), corridor, rng)
		# A loop or two so it isn't a single line.
		for _l in rng.randi_range(0, 2):
			if chain.size() > 3:
				var a := rng.randi_range(0, chain.size() - 1)
				var b := rng.randi_range(0, chain.size() - 1)
				if absi(a - b) > 1:
					_corridor(floor_cells, chain[a].get_center(), chain[b].get_center(), 1, rng)

	# Cave-style dungeons (mines, caves, swamp_cave): no built walls, just ragged cave ground grown
	# out round the rooms and tunnels. Mine stalagmites stay strictly `mineable`.
	var decor := {}
	var core := {}
	if is_cave_style(style):
		core = floor_cells.duplicate()
		var grow_passes := 1 if style == "swamp_cave" else 2
		for pass_i in grow_passes:
			var grow: Array[Vector2i] = []
			for c: Vector2i in floor_cells.keys():
				for dd: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1), Vector2i(1, 1), Vector2i(-1, -1), Vector2i(1, -1), Vector2i(-1, 1)]:
					var n := c + dd
					if floor_cells.has(n) or n.x < o.x + 2 or n.y < o.y + 2 or n.x > o.x + size - 3 or n.y > o.y + size - 3:
						continue
					if style == "swamp_cave":
						# Keep tunnels & side-rooms crisply separated by solid rock walls: never grow a cell that bridges opposite floors!
						var adj_n := int(floor_cells.has(n + Vector2i(0, -1)))
						var adj_s := int(floor_cells.has(n + Vector2i(0, 1)))
						var adj_w := int(floor_cells.has(n + Vector2i(-1, 0)))
						var adj_e := int(floor_cells.has(n + Vector2i(1, 0)))
						if (adj_n + adj_s == 2) or (adj_w + adj_e == 2):
							continue
						if posmod(hash([n.x, n.y, pass_i, rng.seed]), 100) < 34:
							grow.append(n)
					elif posmod(hash([n.x, n.y, pass_i, rng.seed]), 100) < (55 if pass_i == 0 else 30):
						grow.append(n)
			for n in grow:
				floor_cells[n] = true
		# Smooth the ragged growth: fill pockets (a missing cell with floor on three sides), so the
		# chamber is open, not a maze of pillars.
		var fill_passes := 1 if style == "swamp_cave" else 3
		for _fill in fill_passes:
			var pockets: Array[Vector2i] = []
			for c: Vector2i in floor_cells.keys():
				for dd: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
					var n := c + dd
					if floor_cells.has(n) or n.x < o.x + 1 or n.y < o.y + 1 or n.x > o.x + size - 2 or n.y > o.y + size - 2:
						continue
					var around := 0
					for d2: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
						if floor_cells.has(n + d2):
							around += 1
					if around >= 3:
						pockets.append(n)
			for n in pockets:
				floor_cells[n] = true
		if bool(spec.get("mineable", false)):
			var keep_clear: Array[Vector2i] = [chain[0].get_center(), chain[chain.size() - 1].get_center()]
			for c: Vector2i in floor_cells.keys():
				if core.has(c) or keep_clear.any(func(k: Vector2i) -> bool: return Vector2(c - k).length() < 3.0):
					continue
				var edge := 0
				for dd: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
					if not floor_cells.has(c + dd):
						edge += 1
				if edge == 0:
					continue
				var roll := posmod(hash([c.x, c.y, "ore", rng.seed]), 100)
				if roll >= 22 and roll < 30:
					decor[c] = true
	var layout := {
		"region": region, "level": lvl, "type": d["type"], "style": style, "levels": int(d["levels"]),
		"floor_cells": floor_cells, "rooms": chain, "up": chain[0].get_center(), "boss_room": Rect2i(),
		"chests": [], "chest_cells": {}, "npc_specs": [],
		"decor": decor, "mineable": bool(spec.get("mineable", false)),
	}
	if not swamp_dead_ends.is_empty():
		layout["dead_ends"] = swamp_dead_ends
	if not swamp_side_rooms.is_empty():
		layout["side_rooms"] = swamp_side_rooms
	var last_room := chain[chain.size() - 1]
	if lvl < int(d["levels"]):
		layout["down"] = last_room.get_center()
	elif String(spec.get("boss", "")) != "":
		layout["boss_room"] = last_room

	# Chests: in crypts, reward players for exploring dead-end treasure vaults (1 chest per vault);
	# in swamp caves, dead-end alcoves SOMETIMES hold treasure chests (~60% chance, with empty decoys too!);
	# otherwise place in random rooms (never the arrival room), plus the boss's chest.
	var cs: Dictionary = data().get("chests", {})
	var per: Array = cs.get("per_level", [1, 3])
	var locked_chance := float(cs.get("locked_chance", 0.3)) + float(cs.get("locked_per_level", 0.15)) * (lvl - 1)
	if style == "crypt" and not crypt_dead_ends.is_empty():
		for vr: Rect2i in crypt_dead_ends:
			_add_chest(layout, vr, rng.randf() < locked_chance, false, rng)
	elif style == "swamp_cave" and not swamp_dead_ends.is_empty():
		var placed_dead := 0
		var empty_dead := 0
		for di in swamp_dead_ends.size():
			var vr: Rect2i = swamp_dead_ends[di]
			var rem := swamp_dead_ends.size() - di
			var want_chest := rng.randf() < 0.62
			if placed_dead < 2 and rem <= (2 - placed_dead):
				want_chest = true
			elif empty_dead == 0 and rem == 1 and swamp_dead_ends.size() >= 3:
				want_chest = false
			if want_chest:
				_add_chest(layout, vr, rng.randf() < locked_chance, false, rng)
				placed_dead += 1
			else:
				empty_dead += 1
	elif chain.size() > 1:
		for i in rng.randi_range(int(per[0]), int(per[1])):
			var room := chain[rng.randi_range(1, chain.size() - 1)]
			_add_chest(layout, room, rng.randf() < locked_chance, false, rng)
	if layout["boss_room"] != Rect2i():
		_add_chest(layout, last_room, true, true, rng)
	# Mines and caves: a smelter by the way in (level 1), to turn ore into lighter ingots,
	# and lively friendly townsfolk miners working the rooms.
	if bool(spec.get("mineable", false)):
		if lvl == 1:
			var up: Vector2i = layout["up"]
			for off: Vector2i in [Vector2i(2, -1), Vector2i(-2, -1), Vector2i(2, 1), Vector2i(-2, 1), Vector2i(0, -2), Vector2i(0, 2), Vector2i(3, 0), Vector2i(-3, 0)]:
				var c := up + off
				if floor_cells.has(c) and not (layout["chest_cells"] as Dictionary).has(c):
					layout["smelter"] = c
					break
		_populate_miners(layout, spec, d)
	if style == "crypt":
		_build_crypt_layout(layout)
	elif style == "swamp_cave":
		_build_swamp_cave_layout(layout, core, _g().world_seed)
	elif style == "corrupted_oasis":
		_build_corrupted_oasis_layout(layout, core, _g().world_seed)
	return layout


## A cave or mine level from MineLayout (cells shifted into dungeon space). Keys as in the other
## dungeons, plus: `organic` (true), `entry_dir`, `decline_dir`, `entry_cells`, `decline_cells`,
## `track`, `timbers`, `torches` (wall cells {cell, face}), `caverns`. Pillars are `decor` (stalagmites) and also
## `blocking_cells`.
func _generate_mine(region: Vector2i, lvl: int, d: Dictionary, spec: Dictionary) -> Dictionary:
	var kind := String(d["type"])
	var key := [region, lvl]
	_join_mine_job(key)
	_mine_lock.lock()
	var raw: Dictionary = _mine_raw.get(key, {})
	_mine_raw.erase(key)
	_mine_lock.unlock()
	if raw.is_empty():
		raw = MineLayout.generate(_mine_seed(region), kind, lvl, int(d["levels"]))
	var o := origin(region, lvl)
	var floor_cells := {}
	for c: Vector2i in (raw["floor_cells"] as Dictionary):
		floor_cells[c + o] = true
	var rooms: Array[Rect2i] = []
	for r: Rect2i in raw["rooms"]:
		rooms.append(Rect2i(r.position + o, r.size))
	var style := String(spec.get("style", "cave"))
	var is_oasis := style == "corrupted_oasis"
	var blocking := {}
	var decor := {}
	if not is_oasis:
		for c: Vector2i in (raw["blocking_cells"] as Dictionary):
			blocking[c + o] = true
		for c: Vector2i in raw["pillars"]:
			decor[c + o] = true
	var layout := {
		"region": region, "level": lvl, "type": d["type"], "style": style, "levels": int(d["levels"]), "organic": true,
		"floor_cells": floor_cells, "rooms": rooms, "up": (raw["up"] as Vector2i) + o, "boss_room": Rect2i(),
		"chests": [], "chest_cells": {}, "npc_specs": [],
		"decor": decor, "blocking_cells": blocking, "mineable": bool(spec.get("mineable", false)),
		"entry_dir": raw["entry_dir"], "entry_kind": raw["entry_kind"], "entry_cells": _shift(raw["entry_cells"], o),
		"track": _shift(raw["track"], o), "miner_cells": _shift(raw["miner_spots"], o), "caverns": [],
		"raw_violations": int(raw["violations"]),
	}
	var boss_cv: Dictionary = {}
	for cv: Dictionary in raw["caverns"]:
		var shifted_cv := {
			"center": (cv["center"] as Vector2i) + o,
			"radius": float(cv["radius"]),
			"hall": bool(cv["hall"]),
			"boss": bool(cv.get("boss", false)),
		}
		(layout["caverns"] as Array).append(shifted_cv)
		if bool(shifted_cv["boss"]):
			boss_cv = shifted_cv
	if is_oasis and lvl == int(d["levels"]) and String(spec.get("boss", "")) != "":
		if boss_cv.is_empty() and not (layout["caverns"] as Array).is_empty():
			# Fallback to the largest cavern if boss flag wasn't set.
			for cv: Dictionary in layout["caverns"]:
				if boss_cv.is_empty() or float(cv["radius"]) > float(boss_cv["radius"]):
					boss_cv = cv
		if not boss_cv.is_empty():
			var bc: Vector2i = boss_cv["center"]
			var br_rad: float = float(boss_cv["radius"])
			var r_in := maxi(11, floori(br_rad * 0.72))
			var br := Rect2i(bc - Vector2i(r_in, r_in), Vector2i(r_in * 2 + 1, r_in * 2 + 1))
			layout["boss_room"] = br
			layout["boss_cavern"] = boss_cv
			# Ensure rooms[0] is the entry/approach cavern (skipped by MonsterSpawner) and the colossal
			# boss_room sits at rooms[-1] with exact Rect2i equality so MonsterSpawner emits the boss slot.
			var reordered: Array[Rect2i] = []
			var up_pos: Vector2i = layout["up"]
			var entry_idx := -1
			var entry_d := INF
			for i in rooms.size():
				var r: Rect2i = rooms[i]
				if r.get_center() == bc:
					continue
				var dd := Vector2(r.get_center() - up_pos).length()
				if dd < entry_d:
					entry_d = dd
					entry_idx = i
			if entry_idx >= 0:
				reordered.append(rooms[entry_idx])
			for i in rooms.size():
				var r: Rect2i = rooms[i]
				if i == entry_idx or r.get_center() == bc:
					continue
				reordered.append(r)
			if reordered.is_empty():
				reordered.append(Rect2i(up_pos - Vector2i(2, 2), Vector2i(5, 5)))
			reordered.append(br)
			layout["rooms"] = reordered
	if raw.has("down"):
		layout["down"] = (raw["down"] as Vector2i) + o
		layout["decline_dir"] = raw["decline_dir"]
		layout["decline_cells"] = _shift(raw["decline_cells"], o)
	if raw.has("smelter"):
		layout["smelter"] = (raw["smelter"] as Vector2i) + o  # level 1 only
	var tims: Array[Dictionary] = []
	for t: Dictionary in raw["timbers"]:
		tims.append({"cell": (t["cell"] as Vector2i) + o, "along": t["along"], "dir": t["dir"]})
	layout["timbers"] = tims
	var torches: Array[Dictionary] = []
	for t: Dictionary in raw["torches"]:
		torches.append({"cell": (t["cell"] as Vector2i) + o, "face": t["face"]})
	layout["torches"] = torches
	# Chests: beside a wall in the open caverns, off the way through (never in a tunnel).
	var cs: Dictionary = data().get("chests", {})
	var per: Array = cs.get("per_level", [1, 3])
	var locked_chance := float(cs.get("locked_chance", 0.3)) + float(cs.get("locked_per_level", 0.15)) * (lvl - 1)
	var crng := RandomNumberGenerator.new()
	crng.seed = hash([_g().world_seed, "mine_chests", region.x, region.y, lvl])
	var on_track := {}
	for c: Vector2i in layout["track"]:
		on_track[c] = true
	var cand: Array[Vector2i] = []
	var boss_cand: Array[Vector2i] = []
	for cv: Dictionary in layout["caverns"]:
		var cc: Vector2i = cv["center"]
		var rr := int(ceil(float(cv["radius"])))
		var is_bcv := bool(cv.get("boss", false))
		for y in range(cc.y - rr, cc.y + rr + 1):
			for x in range(cc.x - rr, cc.x + rr + 1):
				var c := Vector2i(x, y)
				if not floor_cells.has(c) or on_track.has(c) or blocking.has(c) or c == layout["up"] or c == layout.get("down", Vector2i(-1, -1)):
					continue
				if Vector2(c - (layout["up"] as Vector2i)).length() <= 6.0:
					continue
				# Keep chests off southern/eastern low-rim walls so cut-away rock rims never overlap them.
				if not floor_cells.has(c + Vector2i(1, 0)) or not floor_cells.has(c + Vector2i(0, 1)) or not floor_cells.has(c + Vector2i(1, 1)):
					continue
				if is_oasis:
					# Stand 1 clean tile clear of the 3D sandstone wall slope & 2 tiles clear of southern rims.
					if _open_around(floor_cells, c, 1) == 9 and _open_around(floor_cells, c, 2) <= 23 \
							and floor_cells.has(c + Vector2i(2, 0)) and floor_cells.has(c + Vector2i(0, 2)):
						if is_bcv:
							if Vector2(c - cc).length() >= 8.0:
								boss_cand.append(c)
						else:
							cand.append(c)
				elif _open_around(floor_cells, c, 2) >= 13 and _open_around(floor_cells, c, 1) <= 8:
					if is_bcv:
						if Vector2(c - cc).length() >= 7.0:
							boss_cand.append(c)
					else:
						cand.append(c)
	if not cand.is_empty():
		for _i in crng.randi_range(int(per[0]), int(per[1])):
			if cand.is_empty():
				break
			var c: Vector2i = cand[crng.randi_range(0, cand.size() - 1)]
			cand.erase(c)
			(layout["chests"] as Array).append({"cell": c, "locked": crng.randf() < locked_chance, "boss": false, "level": lvl})
			(layout["chest_cells"] as Dictionary)[c] = true
	if is_oasis and (layout["boss_room"] as Rect2i).has_area():
		var b_chest := Vector2i(-999999, -999999)
		if not boss_cand.is_empty():
			b_chest = boss_cand[crng.randi_range(0, boss_cand.size() - 1)]
		else:
			var bc: Vector2i = (layout["boss_room"] as Rect2i).get_center()
			for off: Vector2i in [Vector2i(8, 0), Vector2i(-8, 0), Vector2i(0, -8), Vector2i(0, 8), Vector2i(5, -5)]:
				if floor_cells.has(bc + off) and not (layout["chest_cells"] as Dictionary).has(bc + off):
					b_chest = bc + off
					break
		if b_chest.x > -900000:
			(layout["chests"] as Array).append({"cell": b_chest, "locked": false, "boss": true, "level": lvl})
			(layout["chest_cells"] as Dictionary)[b_chest] = true
	if is_oasis:
		_build_corrupted_oasis_layout(layout, {}, _g().world_seed)
	layout["floor_list"] = floor_cells.keys()  # (explore targets are picked from it)
	layout["arrive"] = arrival_in(layout, false)  # (where a hero comes out coming down into this level)
	if layout.has("down"):
		layout["arrive_down"] = arrival_in(layout, true)  # (and coming back up into the level above)
	if not is_oasis:
		_populate_miners(layout, spec, d)
	if async_prewarm:
		for other in range(1, int(d["levels"]) + 1):
			prewarm(region, other)  # (the way down and back up is made before it is needed)
	return layout


static func _shift(cells: Array, o: Vector2i) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	for c: Vector2i in cells:
		out.append(c + o)
	return out


static func _open_around(floor_cells: Dictionary, c: Vector2i, r: int) -> int:
	var n := 0
	for y in range(c.y - r, c.y + r + 1):
		for x in range(c.x - r, c.x + r + 1):
			if floor_cells.has(Vector2i(x, y)):
				n += 1
	return n


## Deterministically populates friendly townsfolk miners across the rooms of a mineable dungeon level.
func _populate_miners(layout: Dictionary, spec: Dictionary, d: Dictionary) -> void:
	var miners_range: Array = spec.get("miners", [3, 6])
	if miners_range.size() < 2:
		return
	var region: Vector2i = layout["region"]
	var lvl: int = int(layout["level"])
	var rooms: Array = layout["rooms"]
	if rooms.is_empty():
		return
	var mrng := RandomNumberGenerator.new()
	mrng.seed = hash([_g().world_seed, "dungeon_miners", region.x, region.y, lvl])
	var want := mrng.randi_range(int(miners_range[0]), int(miners_range[1]))
	if want <= 0:
		return
	var floor_cells: Dictionary = layout["floor_cells"]
	var chest_cells: Dictionary = layout.get("chest_cells", {})
	var up_cell: Vector2i = layout["up"]
	var down_cell: Vector2i = layout.get("down", Vector2i(-999999, -999999))
	var smelter_cell: Vector2i = layout.get("smelter", Vector2i(-999999, -999999))
	var taken := {up_cell: true, down_cell: true, smelter_cell: true}

	var people := SettlementTown.people()
	var names_m: Array = people.get("names", ["Bram", "Toby", "Garrick", "Orin"])
	var names_f: Array = people.get("names_f", names_m)
	var workplace := String(d.get("name", "Mine"))
	var specs: Array[Dictionary] = []

	var spots: Array = layout.get("miner_cells", [])
	var spot_i := 0
	for i in want:
		var is_smelter := i == 0 and smelter_cell.x > -900000
		var room: Rect2i = rooms[0] if is_smelter else rooms[i % rooms.size()]
		var home := _pick_miner_cell(room, floor_cells, chest_cells, taken, smelter_cell if is_smelter else Vector2i(-999999, -999999), mrng)
		if bool(layout.get("organic", false)) and not is_smelter:
			if spot_i >= spots.size():
				continue
			home = spots[spot_i]  # a floor cell beside an ore seam (MineLayout)
			spot_i += 1
			room = Rect2i(home - Vector2i(5, 5), Vector2i(11, 11))
		if home.x <= -900000:
			continue
		if not is_smelter:
			home = _by_the_rock(home, floor_cells, chest_cells, taken)  # (somewhere to swing a pick)
		taken[home] = true
		var role := "smelter" if is_smelter else "miner"
		var female := posmod(hash([region.x, region.y, lvl, i, "miner_sex"]), 2) == 1
		var pool: Array = names_f if female else names_m
		var fname := String(pool[mrng.randi_range(0, pool.size() - 1)])
		var title := "Smelter" if is_smelter else "Miner"
		var look := PeopleLook.townsperson(role, female, hash([region.x, region.y, lvl, i, "miner_look"]))
		specs.append({
			"role": role,
			"name": "%s the %s" % [fname, title],
			"look": look,
			"home": home,
			"workplace": workplace,
			"wander": 4,
			"stay_in": room,
			"area": room,
		})
	layout["npc_specs"] = specs


## The floor cell nearest `from` that has rock right beside it.
static func _by_the_rock(from: Vector2i, floor_cells: Dictionary, chest_cells: Dictionary, taken: Dictionary) -> Vector2i:
	for r in range(0, 8):
		for dy in range(-r, r + 1):
			for dx in range(-r, r + 1):
				if maxi(absi(dx), absi(dy)) != r:
					continue
				var c := from + Vector2i(dx, dy)
				if not floor_cells.has(c) or chest_cells.has(c) or taken.has(c):
					continue
				for off: Vector2i in [Vector2i(1, 0), Vector2i(0, 1), Vector2i(-1, 0), Vector2i(0, -1)]:
					if not floor_cells.has(c + off):
						return c
	return from


static func _pick_miner_cell(room: Rect2i, floor_cells: Dictionary, chest_cells: Dictionary,
		taken: Dictionary, prefer_near: Vector2i, rng: RandomNumberGenerator) -> Vector2i:
	if prefer_near.x > -900000:
		for off: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1), Vector2i(1, 1), Vector2i(-1, 1)]:
			var c := prefer_near + off
			if room.has_point(c) and floor_cells.has(c) and not chest_cells.has(c) and not taken.has(c):
				return c
	var near_wall: Array[Vector2i] = []
	var open_cells: Array[Vector2i] = []
	for y in range(room.position.y, room.end.y):
		for x in range(room.position.x, room.end.x):
			var c := Vector2i(x, y)
			if not floor_cells.has(c) or chest_cells.has(c) or taken.has(c):
				continue
			open_cells.append(c)
			var touches_edge := x == room.position.x or x == room.end.x - 1 or y == room.position.y or y == room.end.y - 1
			if touches_edge:
				near_wall.append(c)
	var bucket: Array[Vector2i] = near_wall if not near_wall.is_empty() else open_cells
	if bucket.is_empty():
		return Vector2i(-999999, -999999)
	return bucket[rng.randi_range(0, bucket.size() - 1)]


func _add_chest(layout: Dictionary, room: Rect2i, locked: bool, boss: bool, rng: RandomNumberGenerator) -> void:
	for _try in 10:
		var c := room.position + Vector2i(rng.randi_range(1, room.size.x - 2), rng.randi_range(0, 1))
		if c == layout["up"] or c == layout.get("down", Vector2i(-1, -1)) or (layout["chest_cells"] as Dictionary).has(c):
			continue
		layout["chests"].append({"cell": c, "locked": locked, "boss": boss, "level": layout["level"]})
		layout["chest_cells"][c] = true
		return


static func _fill_room(floor_cells: Dictionary, r: Rect2i) -> void:
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			floor_cells[Vector2i(x, y)] = true


## Places a branching side chamber or dead-end treasure vault off one cardinal side of `anchor`,
## connected by a clean straight 2-wide corridor that never cuts through another room or existing corridor!
static func _try_place_crypt_branch(floor_cells: Dictionary, all_rooms: Array[Rect2i], anchor: Rect2i,
		o: Vector2i, size: int, min_dim: int, max_dim: int, corridor: int, rng: RandomNumberGenerator) -> Rect2i:
	var dirs: Array[Vector2i] = [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]
	for i in range(dirs.size() - 1, 0, -1):
		var j := rng.randi_range(0, i)
		var tmp := dirs[i]
		dirs[i] = dirs[j]
		dirs[j] = tmp
	var bounds := Rect2i(o + Vector2i(3, 3), Vector2i(size - 6, size - 6))
	for _attempt in 18:
		var d: Vector2i = dirs[_attempt % dirs.size()]
		var w := rng.randi_range(min_dim, max_dim)
		var h := rng.randi_range(min_dim, max_dim)
		var gap := rng.randi_range(4, 10)
		var ac := anchor.get_center()
		var pos := Vector2i.ZERO
		if d.x > 0:
			pos = Vector2i(anchor.end.x + gap, ac.y - h / 2 + rng.randi_range(-2, 2))
		elif d.x < 0:
			pos = Vector2i(anchor.position.x - gap - w, ac.y - h / 2 + rng.randi_range(-2, 2))
		elif d.y > 0:
			pos = Vector2i(ac.x - w / 2 + rng.randi_range(-2, 2), anchor.end.y + gap)
		else:
			pos = Vector2i(ac.x - w / 2 + rng.randi_range(-2, 2), anchor.position.y - gap - h)
		var cand := Rect2i(pos, Vector2i(w, h))
		if not bounds.encloses(cand):
			continue
		if all_rooms.any(func(x: Rect2i) -> bool: return x.grow(2).intersects(cand)):
			continue
		# Ensure a clean straight corridor strictly between `anchor` and `cand` does not touch existing corridors/rooms
		var overlap_x0 := maxi(anchor.position.x + 1, cand.position.x + 1)
		var overlap_x1 := mini(anchor.end.x - 2, cand.end.x - 2)
		var overlap_y0 := maxi(anchor.position.y + 1, cand.position.y + 1)
		var overlap_y1 := mini(anchor.end.y - 2, cand.end.y - 2)
		var seg_a := Vector2i.ZERO
		var seg_b := Vector2i.ZERO
		if d.x != 0:
			if overlap_y1 - overlap_y0 < corridor:
				continue
			var cy := clampi(ac.y, overlap_y0, overlap_y1 - corridor + 1)
			seg_a = Vector2i(anchor.end.x if d.x > 0 else anchor.position.x - 1, cy)
			seg_b = Vector2i(cand.position.x - 1 if d.x > 0 else cand.end.x, cy)
		else:
			if overlap_x1 - overlap_x0 < corridor:
				continue
			var cx := clampi(ac.x, overlap_x0, overlap_x1 - corridor + 1)
			seg_a = Vector2i(cx, anchor.end.y if d.y > 0 else anchor.position.y - 1)
			seg_b = Vector2i(cx, cand.position.y - 1 if d.y > 0 else cand.end.y)
		# Verify the corridor strip + 1-tile side buffer doesn't hit any existing floor cell (keeps dead-ends clean!)
		var step := Vector2i(signi(seg_b.x - seg_a.x), signi(seg_b.y - seg_a.y))
		var perp := Vector2i(0, 1) if d.x != 0 else Vector2i(1, 0)
		var blocked := false
		var cur := seg_a
		while true:
			for wi in range(-1, corridor + 1):
				var probe := cur + perp * wi
				if floor_cells.has(probe):
					blocked = true
					break
			if blocked or cur == seg_b:
				break
			cur += step
		if blocked:
			continue
		# Commit room + straight connecting corridor!
		_fill_room(floor_cells, cand)
		cur = seg_a
		while true:
			for wi in corridor:
				floor_cells[cur + perp * wi] = true
			if cur == seg_b:
				break
			cur += step
		return cand
	return Rect2i()


static func _corridor(floor_cells: Dictionary, a: Vector2i, b: Vector2i, width: int, rng: RandomNumberGenerator) -> void:
	var corner := Vector2i(b.x, a.y) if rng.randf() < 0.5 else Vector2i(a.x, b.y)
	for seg: Array in [[a, corner], [corner, b]]:
		var p: Vector2i = seg[0]
		var q: Vector2i = seg[1]
		var step := Vector2i(signi(q.x - p.x), signi(q.y - p.y))
		var c := p
		while true:
			for w in width:
				floor_cells[c + Vector2i(w if step.y != 0 else 0, w if step.x != 0 else 0)] = true
			if c == q:
				break
			c += step


## Loot from a chest: {gold, items: {id: count}}.
static func roll_chest(chest: Dictionary, rng: RandomNumberGenerator) -> Dictionary:
	var cs: Dictionary = data().get("chests", {})
	var g: Array = cs.get("gold", [20, 60])
	var lvl := int(chest.get("level", 1))
	var bonus := float(cs.get("boss_bonus", 3.0)) if bool(chest.get("boss", false)) else 1.0
	var gold := roundi((rng.randi_range(int(g[0]), int(g[1])) + float(cs.get("gold_per_level", 40)) * (lvl - 1)) * bonus)
	var items := {}
	for id: String in cs.get("items", {}):
		var chance := float(cs["items"][id]) * bonus * (1.0 + 0.3 * (lvl - 1))
		var n := int(chance) + (1 if rng.randf() < chance - int(chance) else 0)
		if n > 0:
			items[id] = n
	return {"gold": gold, "items": items}


# --- Crypt architecture (Kit v3 stone walls, stubs, corners, room & Boss Chamber props) ----------

const _CARDINALS: Array[Vector2i] = [Vector2i(0, -1), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(1, 0)]


## Deterministically populates `wall_edges`, `wall_corners`, `crypt_props`, and `blocking_cells`
## for `style == "crypt"` dungeon levels without altering rooms, corridors, stairs, or chests.
static func _build_crypt_layout(layout: Dictionary) -> void:
	var floor_cells: Dictionary = layout["floor_cells"]
	var rooms: Array = layout["rooms"]
	var boss_room: Rect2i = layout["boss_room"]
	var region: Vector2i = layout["region"]
	var lvl: int = int(layout["level"])
	var seed_base := hash(["crypt_arch", region.x, region.y, lvl])

	var cell_room := {}  # Vector2i -> room index
	for ri in rooms.size():
		var r: Rect2i = rooms[ri]
		for y in range(r.position.y, r.end.y):
			for x in range(r.position.x, r.end.x):
				cell_room[Vector2i(x, y)] = ri

	# Sorted floor list for deterministic iteration.
	var sorted_floor: Array[Vector2i] = []
	for c: Vector2i in floor_cells:
		sorted_floor.append(c)
	sorted_floor.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return a.y < b.y or (a.y == b.y and a.x < b.x))

	# 1. Wall edges: back walls (tall) vs front walls (cutaway stubs), thin 1-tile dividers kept low,
	# and back-edge room-to-corridor thresholds framed with wall_arch.
	var wall_edges: Array[Dictionary] = []
	var verts := {}  # Vector2i(u*2, v*2) -> {has_L, has_R, count, any_tall, any_stub}
	for c in sorted_floor:
		var in_boss := boss_room.has_area() and boss_room.has_point(c)
		var ri := int(cell_room.get(c, -1))
		for d in _CARDINALS:
			var is_back := d.x < 0 or d.y < 0
			var f := "L" if d.y != 0 else "R"
			var u := float(c.x) + (0.5 * float(d.x) if d.x != 0 else 0.0)
			var v := float(c.y) + (0.5 * float(d.y) if d.y != 0 else 0.0)
			var nb := c + d
			if not floor_cells.has(nb):
				# All back walls stay tall (WorldMap.see_through handles hero visibility behind
				# tall walls); all front walls are low cut-away stubs.
				var tall := is_back
				var kind := _pick_wall_kind(seed_base, c, d, f, tall, in_boss)
				wall_edges.append({
					"cell": c, "dir": d, "u": u, "v": v, "f": f,
					"kind": kind, "tall": tall, "boss": in_boss, "arch": false, "room": ri,
				})
				_record_edge_verts(verts, u, v, f, tall)
			elif is_back and ri >= 0 and not cell_room.has(nb):
				# Room-to-corridor threshold on a back edge: frame with a stone archway.
				wall_edges.append({
					"cell": c, "dir": d, "u": u, "v": v, "f": f,
					"kind": "wall_arch", "tall": true, "boss": in_boss, "arch": true, "room": ri,
				})

	# 2. Wall corners: corner_tall if touching any tall wall, else corner_stub.
	var vert_keys: Array[Vector2i] = []
	for vk: Vector2i in verts:
		vert_keys.append(vk)
	vert_keys.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return a.y < b.y or (a.y == b.y and a.x < b.x))
	var wall_corners: Array[Dictionary] = []
	for vk in vert_keys:
		var info: Dictionary = verts[vk]
		var is_corner := (bool(info["has_L"]) and bool(info["has_R"])) or int(info["count"]) == 1 or (bool(info["any_tall"]) and bool(info["any_stub"]))
		if not is_corner:
			continue
		var u := float(vk.x) * 0.5
		var v := float(vk.y) * 0.5
		var tall := bool(info["any_tall"])
		wall_corners.append({
			"u": u, "v": v, "owner": Vector2i(floori(u), floori(v)),
			"kind": "corner_tall" if tall else "corner_stub", "tall": tall,
		})

	# 3. Crypt props: doorways, protected walkways, Boss Chamber dressing, >= 6x6 room dressing,
	# and non-blocking edge dressing.
	var room_doorways := {}  # ri -> Array[Vector2i]
	var all_doorways: Array[Vector2i] = []
	for ri in rooms.size():
		var r: Rect2i = rooms[ri]
		var doors: Array[Vector2i] = []
		for y in range(r.position.y, r.end.y):
			for x in range(r.position.x, r.end.x):
				var c := Vector2i(x, y)
				if x > r.position.x and x < r.end.x - 1 and y > r.position.y and y < r.end.y - 1:
					continue
				for d in _CARDINALS:
					var nb := c + d
					if floor_cells.has(nb) and not r.has_point(nb):
						doors.append(c)
						all_doorways.append(c)
						break
		room_doorways[ri] = doors

	var up_cell: Vector2i = layout["up"]
	var down_cell: Vector2i = layout.get("down", Vector2i(-999999, -999999))
	var chest_cells: Dictionary = layout["chest_cells"]
	var protected := {}  # Chebyshev <= 2 around doorways, up, down, chests
	var hard_protected := {}  # Chebyshev <= 2 around doorways, up, down; exact chests & centers
	_mark_chebyshev(protected, up_cell, 2)
	_mark_chebyshev(hard_protected, up_cell, 2)
	if down_cell.x > -900000:
		_mark_chebyshev(protected, down_cell, 2)
		_mark_chebyshev(hard_protected, down_cell, 2)
	for ch_cell: Vector2i in chest_cells:
		_mark_chebyshev(protected, ch_cell, 2)
		hard_protected[ch_cell] = true
		hard_protected[ch_cell + Vector2i(0, 1)] = true  # always keep direct front of chest clear
		hard_protected[ch_cell + Vector2i(1, 0)] = true
	for dc in all_doorways:
		_mark_chebyshev(protected, dc, 2)
		_mark_chebyshev(hard_protected, dc, 2)
	for ri in rooms.size():
		var ctr := (rooms[ri] as Rect2i).get_center()
		_mark_chebyshev(protected, ctr, 1)
		_mark_chebyshev(hard_protected, ctr, 1)

	var crypt_props: Array[Dictionary] = []
	var blocking_cells := {}
	var prop_cells := {}

	# 3a. Grand Boss Chamber dressing (flanking braziers near entrance, altar + sarcophagus framing
	# boss chest along far back wall, perimeter pillar_tall / iron_rail accents).
	if boss_room.has_area():
		var boss_ri := rooms.size() - 1
		_dress_boss_chamber(layout, boss_room, room_doorways.get(boss_ri, []), hard_protected, blocking_cells, prop_cells, crypt_props, seed_base)

	# 3b. Blocking room dressing ONLY in regular rooms >= 6x6 keeping >= 2-tile walkway clear.
	for ri in rooms.size():
		var r: Rect2i = rooms[ri]
		if boss_room.has_area() and r == boss_room:
			continue
		if r.size.x < 6 or r.size.y < 6:
			continue
		_dress_large_room(layout, r, ri, room_doorways.get(ri, []), protected, blocking_cells, prop_cells, crypt_props, seed_base)

	# 3c. Non-blocking edge dressing across rooms & corridors (cobweb_L/R, rubble_1..3, bones_1..2, puddle).
	for c in sorted_floor:
		if c == up_cell or c == down_cell or chest_cells.has(c) or blocking_cells.has(c) or prop_cells.has(c):
			continue
		var back_l := not floor_cells.has(c + Vector2i(0, -1))
		var back_r := not floor_cells.has(c + Vector2i(-1, 0))
		if back_l and back_r:
			var ch := posmod(hash([seed_base, "cobweb", c.x, c.y]), 100)
			if ch < 35:
				var cf := "L" if posmod(ch, 2) == 0 else "R"
				var cd := Vector2i(0, -1) if cf == "L" else Vector2i(-1, 0)
				crypt_props.append({
					"cell": c, "kind": "cobweb", "facing": cf, "blocks": false, "tall": true,
					"boss": boss_room.has_area() and boss_room.has_point(c),
					"u": float(c.x) + (0.5 * float(cd.x) if cd.x != 0 else 0.0),
					"v": float(c.y) + (0.5 * float(cd.y) if cd.y != 0 else 0.0),
					"dir": cd,
				})
				prop_cells[c] = true
				continue
		var touches_wall := false
		for d in _CARDINALS:
			if not floor_cells.has(c + d):
				touches_wall = true
				break
		var h := posmod(hash([seed_base, "decor", c.x, c.y]), 100)
		var dkind := ""
		if touches_wall:
			if h < 6:
				dkind = "rubble_%d" % (posmod(h, 3) + 1)
			elif h < 11:
				dkind = "bones_%d" % (posmod(h, 2) + 1)
			elif h < 14:
				dkind = "puddle" if h == 11 else "puddle_small"
		elif h < 2:
			dkind = "puddle_small"
		if dkind != "":
			crypt_props.append({
				"cell": c, "kind": dkind, "facing": "", "blocks": false, "tall": false,
				"boss": boss_room.has_area() and boss_room.has_point(c),
				"u": float(c.x), "v": float(c.y), "dir": Vector2i.ZERO,
			})
			prop_cells[c] = true

	layout["wall_edges"] = wall_edges
	layout["wall_corners"] = wall_corners
	for i in range(crypt_props.size() - 1, -1, -1):  # no pillars that stand alone (owner, 2026-12-28); the rest was placed round them and stays where it is
		if String(crypt_props[i].kind).begins_with("pillar_"):
			blocking_cells.erase(crypt_props[i].cell)
			crypt_props.remove_at(i)
	layout["crypt_props"] = crypt_props
	layout["blocking_cells"] = blocking_cells


static func _pick_wall_kind(seed_base: int, c: Vector2i, d: Vector2i, f: String, tall: bool, in_boss: bool) -> String:
	if not tall:
		var sh := posmod(hash([seed_base, "stub", c.x, c.y, d.x, d.y]), 100)
		if sh < 52:
			return "stub_plain_1"
		if sh < 82:
			return "stub_plain_2"
		return "stub_rubble"
	var coord := c.x if f == "L" else c.y
	var cross := c.y if f == "L" else c.x
	var h := posmod(hash([seed_base, "wall", c.x, c.y, d.x, d.y]), 100)
	if in_boss:
		if posmod(coord + cross, 2) == 0:
			return "wall_torch" if posmod(int(floori(float(coord) / 2.0)) + cross, 2) == 0 else "wall_alcove_lit"
		if h < 25:
			return "wall_alcove"
		if h < 55:
			return "wall_plain_2"
		if h < 78:
			return "wall_plain_3"
		return "wall_plain_1"
	if posmod(coord + cross * 3, 4) == 0:
		if h < 45:
			return "wall_torch"
		if h < 75:
			return "wall_alcove_lit"
		return "wall_alcove"
	if h < 50:
		return "wall_plain_1"
	if h < 80:
		return "wall_plain_2"
	return "wall_plain_3"


static func _record_edge_verts(verts: Dictionary, u: float, v: float, f: String, tall: bool) -> void:
	var ends: Array[Vector2] = []
	if f == "L":
		ends = [Vector2(u - 0.5, v), Vector2(u + 0.5, v)]
	else:
		ends = [Vector2(u, v - 0.5), Vector2(u, v + 0.5)]
	for pt in ends:
		var vk := Vector2i(roundi(pt.x * 2.0), roundi(pt.y * 2.0))
		if not verts.has(vk):
			verts[vk] = {"has_L": false, "has_R": false, "count": 0, "any_tall": false, "any_stub": false}
		var info: Dictionary = verts[vk]
		if f == "L":
			info["has_L"] = true
		else:
			info["has_R"] = true
		info["count"] = int(info["count"]) + 1
		if tall:
			info["any_tall"] = true
		else:
			info["any_stub"] = true


static func _mark_chebyshev(book: Dictionary, center: Vector2i, radius: int) -> void:
	for dy in range(-radius, radius + 1):
		for dx in range(-radius, radius + 1):
			book[center + Vector2i(dx, dy)] = true


## Verifies that all doorways, `room.get_center()`, stairs, and >= 2 walkable neighbours of each
## chest in `room` remain connected inside `room` with `blocking_cells` applied.
static func _room_stays_connected(layout: Dictionary, room: Rect2i, doorways: Array, blocking_cells: Dictionary) -> bool:
	var chest_cells: Dictionary = layout["chest_cells"]
	var is_open := func(c: Vector2i) -> bool:
		return room.has_point(c) and not blocking_cells.has(c) and not chest_cells.has(c)
	var start := room.get_center()
	if not is_open.call(start):
		return false
	var visited := {start: true}
	var q: Array[Vector2i] = [start]
	var head := 0
	while head < q.size():
		var cur := q[head]
		head += 1
		for d in _CARDINALS:
			var nb := cur + d
			if not visited.has(nb) and is_open.call(nb):
				visited[nb] = true
				q.append(nb)
	for dc: Vector2i in doorways:
		if not visited.has(dc):
			return false
	var up_cell: Vector2i = layout["up"]
	if room.has_point(up_cell) and not visited.has(up_cell):
		return false
	var down_cell: Vector2i = layout.get("down", Vector2i(-999999, -999999))
	if room.has_point(down_cell) and not visited.has(down_cell):
		return false
	for ch: Dictionary in layout["chests"]:
		var cc: Vector2i = ch["cell"]
		if not room.has_point(cc):
			continue
		var adj := 0
		for d in WorldMap.NEIGHBOURS:
			if visited.has(cc + d):
				adj += 1
		if adj < 2:
			return false
	return true


static func _try_place_blocking(layout: Dictionary, room: Rect2i, doorways: Array, guard: Dictionary,
		blocking_cells: Dictionary, prop_cells: Dictionary, crypt_props: Array[Dictionary],
		cell: Vector2i, kind: String, facing: String, tall: bool, boss: bool) -> bool:
	if not room.has_point(cell) or guard.has(cell) or blocking_cells.has(cell) or prop_cells.has(cell):
		return false
	# Never place wall-hugging props on front cut-away stub edges (+x / +y) where stubs clip them.
	if kind in ["sarcophagus", "sarcophagus_open", "iron_rail", "altar", "cell_bars"] \
			and (cell.x >= room.end.x - 1 or cell.y >= room.end.y - 1):
		return false
	if (layout["chest_cells"] as Dictionary).has(cell) or cell == layout["up"] or cell == layout.get("down", Vector2i(-999999, -999999)):
		return false
	blocking_cells[cell] = true
	if not _room_stays_connected(layout, room, doorways, blocking_cells):
		blocking_cells.erase(cell)
		return false
	prop_cells[cell] = true
	crypt_props.append({
		"cell": cell, "kind": kind, "facing": facing, "blocks": true, "tall": tall,
		"boss": boss, "u": float(cell.x), "v": float(cell.y), "dir": Vector2i.ZERO,
	})
	return true


static func _dress_boss_chamber(layout: Dictionary, room: Rect2i, doorways: Array, hard_protected: Dictionary,
		blocking_cells: Dictionary, prop_cells: Dictionary, crypt_props: Array[Dictionary], seed_base: int) -> void:
	# Find the boss chest cell (falls back to back-wall center if somehow missing).
	var boss_chest := Vector2i(room.get_center().x, room.position.y)
	for ch: Dictionary in layout["chests"]:
		if bool(ch.get("boss", false)) and room.has_point(ch["cell"]):
			boss_chest = ch["cell"]
			break

	# 1. Altar + sarcophagus framing the boss chest along the far back wall.
	var altar_cands: Array[Vector2i] = [
		Vector2i(boss_chest.x - 2, room.position.y), Vector2i(boss_chest.x - 1, room.position.y),
		Vector2i(room.position.x + 1, room.position.y), Vector2i(room.position.x, room.position.y),
		Vector2i(room.position.x, room.position.y + 1),
	]
	var sarc_cands: Array[Vector2i] = [
		Vector2i(boss_chest.x + 2, room.position.y), Vector2i(boss_chest.x + 1, room.position.y),
		Vector2i(room.end.x - 2, room.position.y), Vector2i(room.end.x - 1, room.position.y),
		Vector2i(room.position.x, room.position.y + 2),
	]
	# Use a relaxed guard for back-wall boss-chest framing (allows being 1-2 tiles from chest,
	# while still protecting doorways, center, and front of chest via _room_stays_connected).
	var back_guard := {}
	for dc: Vector2i in doorways:
		_mark_chebyshev(back_guard, dc, 1)
	_mark_chebyshev(back_guard, room.get_center(), 1)
	back_guard[boss_chest] = true
	back_guard[boss_chest + Vector2i(0, 1)] = true

	var altar_placed := false
	for c in altar_cands:
		if _try_place_blocking(layout, room, doorways, back_guard, blocking_cells, prop_cells, crypt_props, c, "altar", "S", false, true):
			altar_placed = true
			break
	if not altar_placed:
		for x in range(room.position.x, room.end.x):
			if _try_place_blocking(layout, room, doorways, back_guard, blocking_cells, prop_cells, crypt_props, Vector2i(x, room.position.y), "altar", "S", false, true):
				break

	var sarc_placed := false
	for c in sarc_cands:
		if _try_place_blocking(layout, room, doorways, back_guard, blocking_cells, prop_cells, crypt_props, c, "sarcophagus", "S", false, true):
			sarc_placed = true
			break
	if not sarc_placed:
		for x in range(room.end.x - 1, room.position.x - 1, -1):
			if _try_place_blocking(layout, room, doorways, back_guard, blocking_cells, prop_cells, crypt_props, Vector2i(x, room.position.y), "sarcophagus", "S", false, true):
				break

	# 2. Flanking braziers near entrance (with interior corner fallbacks so Boss Chamber always glows).
	var braziers := 0
	var floor_cells: Dictionary = layout["floor_cells"]
	if not doorways.is_empty():
		var dc: Vector2i = doorways[0]
		var in_d := Vector2i.ZERO
		for d in _CARDINALS:
			if floor_cells.has(dc - d) and not room.has_point(dc - d):
				in_d = d
				break
		if in_d != Vector2i.ZERO:
			var perp := Vector2i(absi(in_d.y), absi(in_d.x))
			for side: int in [-2, 2]:
				for step: int in [1, 2]:
					var cand := dc + in_d * step + perp * side
					if _try_place_blocking(layout, room, doorways, back_guard, blocking_cells, prop_cells, crypt_props, cand, "brazier", "", false, true):
						braziers += 1
						break
	var corner_braziers: Array[Vector2i] = [
		Vector2i(room.position.x + 1, room.end.y - 2),
		Vector2i(room.end.x - 2, room.end.y - 2),
		Vector2i(room.position.x + 1, room.position.y + 1),
		Vector2i(room.end.x - 2, room.position.y + 1),
		Vector2i(room.position.x, room.position.y),
		Vector2i(room.end.x - 2, room.position.y),
	]
	for cb in corner_braziers:
		if braziers >= 2:
			break
		if _try_place_blocking(layout, room, doorways, back_guard, blocking_cells, prop_cells, crypt_props, cb, "brazier", "", false, true):
			braziers += 1

	# 3. Perimeter pillar_tall colonnade, arena braziers, & iron_rail alcoves.
	var is_grand := room.size.x >= 10 and room.size.y >= 10
	if is_grand:
		# Keep a generous open central arena (Chebyshev <= 2 around center) for the 3x Boss.
		var arena_guard := hard_protected.duplicate()
		_mark_chebyshev(arena_guard, room.get_center(), 2)
		var ix := 2 if room.size.x <= 12 else 3
		var iy := 2 if room.size.y <= 12 else 3
		var x_left := room.position.x + ix
		var x_right := room.end.x - 1 - ix
		var y_top := room.position.y + iy
		var y_bot := room.end.y - 1 - iy
		# Symmetrical twin colonnade along the hall length.
		var ys := _sym_steps(y_top, y_bot, 3)
		for py in ys:
			_try_place_blocking(layout, room, doorways, arena_guard, blocking_cells, prop_cells, crypt_props, Vector2i(x_left, py), "pillar_tall", "", true, true)
			_try_place_blocking(layout, room, doorways, arena_guard, blocking_cells, prop_cells, crypt_props, Vector2i(x_right, py), "pillar_tall", "", true, true)
		# Additional flanking braziers lighting the boss arena & dais.
		var extra_braziers: Array[Vector2i] = [
			Vector2i(x_left, room.get_center().y),
			Vector2i(x_right, room.get_center().y),
			Vector2i(room.position.x + 2, room.position.y + 2),
			Vector2i(room.end.x - 3, room.position.y + 2),
		]
		var extra_b := 0
		for eb in extra_braziers:
			if extra_b >= 2:
				break
			if _try_place_blocking(layout, room, doorways, arena_guard, blocking_cells, prop_cells, crypt_props, eb, "brazier", "", false, true):
				extra_b += 1
		# Back dais flanking candle_stands + iron_rail alcoves & sarcophagus bay along back walls only
		# (never on front cut-away stub edges x == end.x - 1 or y == end.y - 1).
		_try_place_blocking(layout, room, doorways, back_guard, blocking_cells, prop_cells, crypt_props, Vector2i(boss_chest.x - 4, room.position.y), "candle_stand", "", false, true)
		_try_place_blocking(layout, room, doorways, back_guard, blocking_cells, prop_cells, crypt_props, Vector2i(boss_chest.x + 4, room.position.y), "candle_stand", "", false, true)
		var mid_y := room.get_center().y
		var wx := room.position.x
		_try_place_blocking(layout, room, doorways, hard_protected, blocking_cells, prop_cells, crypt_props, Vector2i(wx, mid_y), "sarcophagus", "E", false, true)
		_try_place_blocking(layout, room, doorways, hard_protected, blocking_cells, prop_cells, crypt_props, Vector2i(wx, mid_y - 2), "iron_rail", "R", false, true)
		_try_place_blocking(layout, room, doorways, hard_protected, blocking_cells, prop_cells, crypt_props, Vector2i(wx, mid_y + 2), "iron_rail", "R", false, true)
		_try_place_blocking(layout, room, doorways, hard_protected, blocking_cells, prop_cells, crypt_props, Vector2i(room.position.x + 1, room.position.y), "iron_rail", "L", false, true)
		_try_place_blocking(layout, room, doorways, hard_protected, blocking_cells, prop_cells, crypt_props, Vector2i(room.end.x - 2, room.position.y), "iron_rail", "L", false, true)
	else:
		var pillar_cands: Array[Vector2i] = [
			Vector2i(room.position.x + 1, room.position.y + 1),
			Vector2i(room.end.x - 2, room.position.y + 1),
			Vector2i(room.position.x + 1, room.end.y - 2),
			Vector2i(room.end.x - 2, room.end.y - 2),
		]
		for pc in pillar_cands:
			_try_place_blocking(layout, room, doorways, hard_protected, blocking_cells, prop_cells, crypt_props, pc, "pillar_tall", "", true, true)
		var rail_cands: Array = [
			[Vector2i(room.position.x, room.get_center().y), "R"],
			[Vector2i(room.position.x, room.position.y + 1), "R"],
			[Vector2i(room.position.x + 1, room.position.y), "L"],
			[Vector2i(room.end.x - 2, room.position.y), "L"],
		]
		var rails := 0
		for rc: Array in rail_cands:
			if rails >= 2:
				break
			if _try_place_blocking(layout, room, doorways, hard_protected, blocking_cells, prop_cells, crypt_props, rc[0], "iron_rail", String(rc[1]), false, true):
				rails += 1
		if room.size.x >= 7 and posmod(hash([seed_base, "boss_candle"]), 2) == 0:
			_try_place_blocking(layout, room, doorways, hard_protected, blocking_cells, prop_cells, crypt_props, Vector2i(room.position.x, room.position.y + 2), "candle_stand", "", false, true)


## Symmetrical integer coordinates in `[lo, hi]` spaced by ~`step` (always includes `lo` and `hi` when `lo < hi`).
static func _sym_steps(lo: int, hi: int, step: int) -> Array[int]:
	var out: Array[int] = []
	if hi < lo:
		return out
	if hi - lo < step:
		out.append((lo + hi) / 2)
		return out
	var span := hi - lo
	var n := maxi(2, roundi(float(span) / float(step)) + 1)
	for i in n:
		var v := lo + roundi(float(span) * float(i) / float(n - 1))
		if out.is_empty() or out[out.size() - 1] != v:
			out.append(v)
	return out


static func _dress_grand_hall(layout: Dictionary, room: Rect2i, ri: int, doorways: Array, protected: Dictionary,
		blocking_cells: Dictionary, prop_cells: Dictionary, crypt_props: Array[Dictionary], seed_base: int) -> void:
	# Monumental vaulted hall (width >= 10 and height >= 10): symmetrical twin colonnade of
	# pillar_tall inset 2-3 tiles from walls, flanking braziers/candle_stands, sarcophagus bays
	# along walls, and iron_rail accents — preserving wide walkable aisles & BFS connectivity.
	var p0 := room.position
	var p1 := room.end - Vector2i.ONE
	var ix := 2 if room.size.x <= 12 else 3
	var iy := 2 if room.size.y <= 12 else 3
	var along_y := room.size.y >= room.size.x
	var broken_pick := posmod(hash([seed_base, "grand_brk", ri]), 7)
	var pidx := 0
	if along_y:
		var ys := _sym_steps(p0.y + iy, p1.y - iy, 3)
		for py in ys:
			for px: int in [p0.x + ix, p1.x - ix]:
				var pk := "pillar_broken" if pidx == broken_pick else "pillar_tall"
				_try_place_blocking(layout, room, doorways, protected, blocking_cells, prop_cells, crypt_props, Vector2i(px, py), pk, "", pk == "pillar_tall", false)
				pidx += 1
	else:
		var xs := _sym_steps(p0.x + ix, p1.x - ix, 3)
		for px in xs:
			for py: int in [p0.y + iy, p1.y - iy]:
				var pk := "pillar_broken" if pidx == broken_pick else "pillar_tall"
				_try_place_blocking(layout, room, doorways, protected, blocking_cells, prop_cells, crypt_props, Vector2i(px, py), pk, "", pk == "pillar_tall", false)
				pidx += 1

	# Flanking braziers & candle_stands lighting the central nave and side galleries.
	var ctr := room.get_center()
	var brazier_cands: Array[Vector2i] = [
		Vector2i(p0.x + ix, ctr.y), Vector2i(p1.x - ix, ctr.y),
		Vector2i(ctr.x, p0.y + iy), Vector2i(ctr.x, p1.y - iy),
	]
	var placed_b := 0
	for bc in brazier_cands:
		if placed_b >= 2:
			break
		if _try_place_blocking(layout, room, doorways, protected, blocking_cells, prop_cells, crypt_props, bc, "brazier", "", false, false):
			placed_b += 1
	for cc: Vector2i in [Vector2i(p0.x + 1, p0.y + 1), Vector2i(p1.x - 1, p0.y + 1)]:
		_try_place_blocking(layout, room, doorways, protected, blocking_cells, prop_cells, crypt_props, cc, "candle_stand", "", false, false)

	# Symmetrical sarcophagus bays along back walls only (never on front cut-away stub edges).
	var open_idx := posmod(hash([seed_base, "grand_open", ri]), 5)
	var back_xs := _sym_steps(p0.x + 2, p1.x - 2, 4)
	for i in back_xs.size():
		var sk := "sarcophagus_open" if i == open_idx else "sarcophagus"
		_try_place_blocking(layout, room, doorways, protected, blocking_cells, prop_cells, crypt_props, Vector2i(back_xs[i], p0.y), sk, "S", false, false)
	var side_ys := _sym_steps(p0.y + 3, p1.y - 3, 4)
	for sy in side_ys:
		_try_place_blocking(layout, room, doorways, protected, blocking_cells, prop_cells, crypt_props, Vector2i(p0.x, sy), "sarcophagus", "E", false, false)

	# Iron rail accents framing back-wall bays only (never clipping front cut-away stubs).
	var rail_cands: Array = [
		[Vector2i(p0.x, p0.y + 2), "R"], [Vector2i(p0.x, p1.y - 2), "R"],
		[Vector2i(p0.x + 1, p0.y), "L"], [Vector2i(p1.x - 2, p0.y), "L"],
	]
	var rails := 0
	for rc: Array in rail_cands:
		if rails >= 4:
			break
		if _try_place_blocking(layout, room, doorways, protected, blocking_cells, prop_cells, crypt_props, rc[0], "iron_rail", String(rc[1]), false, false):
			rails += 1


static func _dress_large_room(layout: Dictionary, room: Rect2i, ri: int, doorways: Array, protected: Dictionary,
		blocking_cells: Dictionary, prop_cells: Dictionary, crypt_props: Array[Dictionary], seed_base: int) -> void:
	if room.size.x >= 10 and room.size.y >= 10:
		_dress_grand_hall(layout, room, ri, doorways, protected, blocking_cells, prop_cells, crypt_props, seed_base)
		return
	var theme := posmod(hash([seed_base, "theme", ri]), 4)
	var p0 := room.position
	var p1 := room.end - Vector2i.ONE
	var inset: Array[Vector2i] = [
		Vector2i(p0.x + 1, p0.y + 1), Vector2i(p1.x - 1, p0.y + 1),
		Vector2i(p0.x + 1, p1.y - 1), Vector2i(p1.x - 1, p1.y - 1),
	]
	match theme:
		0:  # Crypt vault: pillars + sarcophagus + brazier
			for i in inset.size():
				var pkind := "pillar_broken" if (i == 2 and posmod(hash([seed_base, "brk", ri]), 2) == 0) else "pillar_tall"
				_try_place_blocking(layout, room, doorways, protected, blocking_cells, prop_cells, crypt_props, inset[i], pkind, "", pkind == "pillar_tall", false)
			_try_place_blocking(layout, room, doorways, protected, blocking_cells, prop_cells, crypt_props, Vector2i(room.get_center().x, p0.y), "sarcophagus", "S", false, false)
			_try_place_blocking(layout, room, doorways, protected, blocking_cells, prop_cells, crypt_props, Vector2i(p0.x, room.get_center().y), "brazier", "", false, false)
		1:  # Burial chamber: sarcophagi + candle_stand + iron_rail
			_try_place_blocking(layout, room, doorways, protected, blocking_cells, prop_cells, crypt_props, Vector2i(p0.x + 1, p0.y), "sarcophagus", "S", false, false)
			_try_place_blocking(layout, room, doorways, protected, blocking_cells, prop_cells, crypt_props, Vector2i(p1.x - 1, p0.y), "sarcophagus_open", "S", false, false)
			_try_place_blocking(layout, room, doorways, protected, blocking_cells, prop_cells, crypt_props, Vector2i(p0.x, p0.y + 2), "candle_stand", "", false, false)
			_try_place_blocking(layout, room, doorways, protected, blocking_cells, prop_cells, crypt_props, Vector2i(p0.x, room.get_center().y), "iron_rail", "R", false, false)
		2:  # Holding / ossuary: cell_bars along back wall + brazier + broken pillar
			_try_place_blocking(layout, room, doorways, protected, blocking_cells, prop_cells, crypt_props, Vector2i(p0.x + 1, p0.y), "cell_bars", "S", true, false)
			_try_place_blocking(layout, room, doorways, protected, blocking_cells, prop_cells, crypt_props, Vector2i(p0.x + 2, p0.y), "cell_bars", "S", true, false)
			_try_place_blocking(layout, room, doorways, protected, blocking_cells, prop_cells, crypt_props, inset[1], "brazier", "", false, false)
			_try_place_blocking(layout, room, doorways, protected, blocking_cells, prop_cells, crypt_props, inset[3], "pillar_broken", "", false, false)
		_:  # Pillared hall: symmetric pillars + candle_stand / brazier
			for i in inset.size():
				_try_place_blocking(layout, room, doorways, protected, blocking_cells, prop_cells, crypt_props, inset[i], "pillar_tall", "", true, false)
			var light_kind := "brazier" if posmod(ri, 2) == 0 else "candle_stand"
			_try_place_blocking(layout, room, doorways, protected, blocking_cells, prop_cells, crypt_props, Vector2i(p0.x, p0.y), light_kind, "", false, false)


# --- Swamp Cave architecture (`style == "swamp_cave"`, wet floor variation + `bog_dungeon` props) ---

## Deterministically populates `floor_kind`, `bog_floor_seed`, `bog_props`, and `blocking_cells`
## for `style == "swamp_cave"` dungeon levels (e.g. `bog_cave`). All floor cells remain walkable
## (except verified-connected blocking props) so pathfinding stays 100% connected.
static func _build_swamp_cave_layout(layout: Dictionary, core: Dictionary, world_seed: int) -> void:
	var floor_cells: Dictionary = layout["floor_cells"]
	var rooms: Array = layout["rooms"]
	var boss_room: Rect2i = layout["boss_room"]
	var region: Vector2i = layout["region"]
	var lvl: int = int(layout["level"])
	var o := origin(region, lvl)
	var seed_base := hash([world_seed, "swamp_cave", region.x, region.y, lvl])
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_base

	var sorted_floor: Array[Vector2i] = []
	for c: Vector2i in floor_cells:
		sorted_floor.append(c)
	sorted_floor.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return a.y < b.y or (a.y == b.y and a.x < b.x))

	var cell_room := {}
	for ri in rooms.size():
		var r: Rect2i = rooms[ri]
		for y in range(r.position.y, r.end.y):
			for x in range(r.position.x, r.end.x):
				cell_room[Vector2i(x, y)] = ri

	var up_cell: Vector2i = layout["up"]
	var down_cell: Vector2i = layout.get("down", Vector2i(-999999, -999999))
	var chest_cells: Dictionary = layout["chest_cells"]
	var boss_center := boss_room.get_center() if boss_room.has_area() else Vector2i(-999999, -999999)

	# 1. Organic wet floor variation: mud, shallow walkable murky water, thick sludge, and rotting moss.
	var pool_noise := FastNoiseLite.new()
	pool_noise.seed = seed_base & 0x7fffffff
	pool_noise.noise_type = FastNoiseLite.TYPE_SIMPLEX
	pool_noise.fractal_type = FastNoiseLite.FRACTAL_FBM
	pool_noise.fractal_octaves = 2
	pool_noise.frequency = 0.14

	var moss_noise := FastNoiseLite.new()
	moss_noise.seed = hash([seed_base, "moss"]) & 0x7fffffff
	moss_noise.noise_type = FastNoiseLite.TYPE_SIMPLEX
	moss_noise.fractal_type = FastNoiseLite.FRACTAL_FBM
	moss_noise.fractal_octaves = 2
	moss_noise.frequency = 0.22

	var floor_kind := {}
	var wall_adj := {}
	for c in sorted_floor:
		var touches_wall := false
		for d in _CARDINALS:
			if not floor_cells.has(c + d):
				touches_wall = true
				break
		if touches_wall:
			wall_adj[c] = true
		var lx := float(c.x - o.x)
		var ly := float(c.y - o.y)
		var keep_dry := maxi(absi(c.x - up_cell.x), absi(c.y - up_cell.y)) <= 1 \
			or (down_cell.x > -900000 and maxi(absi(c.x - down_cell.x), absi(c.y - down_cell.y)) <= 1) \
			or chest_cells.has(c)
		if keep_dry:
			floor_kind[c] = "mud"
			continue
		var in_boss_arena := boss_room.has_area() and maxi(absi(c.x - boss_center.x), absi(c.y - boss_center.y)) <= 2
		if in_boss_arena:
			floor_kind[c] = "mud"
			continue
		var pv := pool_noise.get_noise_2d(lx, ly)
		var mv := moss_noise.get_noise_2d(lx + 19.3, ly - 11.7)
		if touches_wall:
			if mv > -0.18:
				floor_kind[c] = "moss"
			elif pv < -0.12:
				floor_kind[c] = "sludge"
			else:
				floor_kind[c] = "mud"
		else:
			if pv < -0.22:
				floor_kind[c] = "water"
			elif pv < -0.04:
				floor_kind[c] = "sludge"
			elif mv > 0.28:
				floor_kind[c] = "moss"
			else:
				floor_kind[c] = "mud"

	# Fringe moss around shallow water/sludge pools for natural bog transitions.
	for c in sorted_floor:
		if String(floor_kind[c]) != "mud":
			continue
		if boss_room.has_area() and maxi(absi(c.x - boss_center.x), absi(c.y - boss_center.y)) <= 1:
			continue
		if c == up_cell or c == down_cell or chest_cells.has(c):
			continue
		var near_pool := false
		for d in _CARDINALS:
			var nk := String(floor_kind.get(c + d, ""))
			if nk == "water" or nk == "sludge":
				near_pool = true
				break
		if near_pool and moss_noise.get_noise_2d(float(c.x - o.x) + 41.0, float(c.y - o.y) + 7.0) > 0.05:
			floor_kind[c] = "moss"

	# 2. Protected zones (never block stairs, chests, room doorways, or the boss combat center).
	var protected := {}
	_mark_chebyshev(protected, up_cell, 1)
	if down_cell.x > -900000:
		_mark_chebyshev(protected, down_cell, 1)
	for ch_cell: Vector2i in chest_cells:
		_mark_chebyshev(protected, ch_cell, 1)
	for ri in rooms.size():
		var r: Rect2i = rooms[ri]
		_mark_chebyshev(protected, r.get_center(), 2 if (boss_room.has_area() and r == boss_room) else 1)
		for y in range(r.position.y, r.end.y):
			for x in range(r.position.x, r.end.x):
				var c := Vector2i(x, y)
				if x > r.position.x and x < r.end.x - 1 and y > r.position.y and y < r.end.y - 1:
					continue
				for d in _CARDINALS:
					var nb := c + d
					if floor_cells.has(nb) and not r.has_point(nb) and core.has(nb):
						_mark_chebyshev(protected, c, 1)
						break

	var bog_props: Array[Dictionary] = []
	var blocking_cells := {}
	var prop_cells := {}

	var try_block := func(c: Vector2i, kind: String, tall: bool, in_boss: bool) -> bool:
		if not floor_cells.has(c) or protected.has(c) or blocking_cells.has(c) or prop_cells.has(c) or chest_cells.has(c):
			return false
		blocking_cells[c] = true
		if not _swamp_level_connected(floor_cells, blocking_cells, chest_cells, rooms, up_cell, down_cell):
			blocking_cells.erase(c)
			return false
		prop_cells[c] = true
		bog_props.append({"cell": c, "kind": kind, "blocks": true, "tall": tall, "flat": false, "boss": in_boss})
		return true

	# 3a. Lit iron braziers (`bog_iron_brazier`): arrival room, key intermediate chambers, and
	#     dramatic perimeter framing around the floor-3 Bog Witch Boss Chamber.
	for off: Vector2i in [Vector2i(2, -1), Vector2i(-2, -1), Vector2i(2, 1), Vector2i(-2, 1), Vector2i(0, -2), Vector2i(0, 2)]:
		if try_block.call(up_cell + off, "bog_iron_brazier", false, false):
			break
	if boss_room.has_area():
		var br0 := boss_room.position
		var br1 := boss_room.end - Vector2i.ONE
		var boss_braziers: Array[Vector2i] = [
			Vector2i(br0.x + 1, br0.y + 1),
			Vector2i(br1.x - 1, br0.y + 1),
			Vector2i(br0.x + 1, br1.y - 1),
			Vector2i(br1.x - 1, br1.y - 1),
			Vector2i(boss_center.x - 3, br0.y + 1),
			Vector2i(boss_center.x + 3, br0.y + 1),
		]
		var placed_bb := 0
		for bc in boss_braziers:
			if placed_bb >= 4:
				break
			if try_block.call(bc, "bog_iron_brazier", false, true):
				placed_bb += 1
		# Gibbet posts framing the outer boss chamber corners.
		var boss_gibbets: Array[Vector2i] = [
			Vector2i(br0.x, br0.y + 2),
			Vector2i(br1.x, br0.y + 2),
			Vector2i(br0.x + 2, br0.y),
			Vector2i(br1.x - 2, br0.y),
		]
		var placed_bg := 0
		for gc in boss_gibbets:
			if placed_bg >= 2:
				break
			if try_block.call(gc, "bog_gibbet_post", true, true):
				placed_bg += 1
		# Dim bruised-rust rot fungi tucked near boss chamber edges.
		var boss_fungi: Array[Vector2i] = [
			Vector2i(br0.x, br1.y), Vector2i(br1.x, br1.y),
			Vector2i(br0.x, br0.y), Vector2i(br1.x, br0.y),
		]
		var placed_bf := 0
		for fc in boss_fungi:
			if placed_bf >= 2:
				break
			if try_block.call(fc, "bog_rot_fungi", false, true):
				placed_bf += 1
	elif down_cell.x > -900000:
		for off: Vector2i in [Vector2i(-2, -1), Vector2i(2, -1), Vector2i(-2, 1), Vector2i(2, 1)]:
			if try_block.call(down_cell + off, "bog_iron_brazier", false, false):
				break

	# 3b. Intermediate room dressing: braziers, gibbet posts, broken carts, rot fungi.
	var carts_placed := 0
	var gibbets_placed := 0
	for ri in range(1, rooms.size()):
		var r: Rect2i = rooms[ri]
		if boss_room.has_area() and r == boss_room:
			continue
		var p0 := r.position
		var p1 := r.end - Vector2i.ONE
		if ri % 2 == 1:
			for bc: Vector2i in [Vector2i(p0.x + 1, p0.y + 1), Vector2i(p1.x - 1, p0.y + 1), Vector2i(p0.x + 1, p1.y - 1)]:
				if try_block.call(bc, "bog_iron_brazier", false, false):
					break
		if carts_placed < 2 and posmod(hash([seed_base, "cart", ri]), 3) == 0:
			for cc: Vector2i in [Vector2i(p0.x, p0.y + 1), Vector2i(p1.x, p0.y + 1), Vector2i(p0.x + 1, p0.y)]:
				if try_block.call(cc, "bog_broken_cart", false, false):
					carts_placed += 1
					break
		if gibbets_placed < 2 and posmod(hash([seed_base, "gibbet", ri]), 2) == 0:
			for gc: Vector2i in [Vector2i(p0.x, p0.y), Vector2i(p1.x, p0.y), Vector2i(p0.x, p1.y - 1)]:
				if try_block.call(gc, "bog_gibbet_post", true, false):
					gibbets_placed += 1
					break

	# 3c. Tall stalagmites & dim rot fungi along ragged wall edges (never blocking corridors).
	var stalagmites := 0
	var fungi := 0
	for c in sorted_floor:
		if not wall_adj.has(c) or protected.has(c) or blocking_cells.has(c) or prop_cells.has(c):
			continue
		var in_boss := boss_room.has_area() and boss_room.has_point(c)
		var is_corridor := not cell_room.has(c) and core.has(c)
		if is_corridor:
			continue
		var h := posmod(hash([seed_base, "bog_edge", c.x, c.y]), 100)
		if not core.has(c) and h < 14 and stalagmites < 14:
			if try_block.call(c, "bog_stalagmite_tall", true, in_boss):
				stalagmites += 1
		elif h >= 14 and h < 22 and fungi < 8:
			if try_block.call(c, "bog_rot_fungi", false, in_boss):
				fungi += 1

	# 3d. Rotting plank walkways (`bog_plank_walkway`, flat non-blocking) bridging wet corridor/entry stretches.
	var planks := 0
	for c in sorted_floor:
		if planks >= 14:
			break
		if prop_cells.has(c) or blocking_cells.has(c) or chest_cells.has(c) or c == up_cell or c == down_cell:
			continue
		var fk := String(floor_kind.get(c, "mud"))
		if fk != "water" and fk != "sludge":
			continue
		# Prefer core corridor/threshold tiles so walkways visually guide traversal across mire.
		var in_corridor := not cell_room.has(c) and core.has(c)
		var near_door := false
		if cell_room.has(c):
			var r: Rect2i = rooms[int(cell_room[c])]
			if c.x == r.position.x or c.x == r.end.x - 1 or c.y == r.position.y or c.y == r.end.y - 1:
				near_door = true
		if not in_corridor and not near_door:
			continue
		if posmod(hash([seed_base, "plank_start", c.x, c.y]), 100) < 26:
			var step := Vector2i(1, 0) if posmod(hash([seed_base, "plank_dir", c.x, c.y]), 2) == 0 else Vector2i(0, 1)
			var run_len := rng.randi_range(2, 3)
			for k in run_len:
				var pc := c + step * k
				if not floor_cells.has(pc) or prop_cells.has(pc) or blocking_cells.has(pc) or chest_cells.has(pc) or pc == up_cell or pc == down_cell:
					break
				var pfk := String(floor_kind.get(pc, "mud"))
				if pfk != "water" and pfk != "sludge":
					break
				prop_cells[pc] = true
				bog_props.append({
					"cell": pc, "kind": "bog_plank_walkway", "blocks": false, "tall": false, "flat": true,
					"boss": boss_room.has_area() and boss_room.has_point(pc),
				})
				planks += 1

	# 3e. Skull sludge (`bog_skull_sludge`, flat non-blocking): scattered in mire + extra framing boss chamber.
	var skulls := 0
	for c in sorted_floor:
		if prop_cells.has(c) or blocking_cells.has(c) or chest_cells.has(c) or c == up_cell or c == down_cell:
			continue
		var in_boss := boss_room.has_area() and boss_room.has_point(c)
		var fk := String(floor_kind.get(c, "mud"))
		var h := posmod(hash([seed_base, "skull_sludge", c.x, c.y]), 100)
		var want_skull := false
		if in_boss:
			var d_boss := maxi(absi(c.x - boss_center.x), absi(c.y - boss_center.y))
			if d_boss >= 2 and h < 18:
				want_skull = true
		elif (fk == "sludge" or fk == "water") and h < 7 and skulls < 12:
			want_skull = true
		elif fk == "mud" and wall_adj.has(c) and h < 3 and skulls < 12:
			want_skull = true
		if want_skull:
			prop_cells[c] = true
			bog_props.append({"cell": c, "kind": "bog_skull_sludge", "blocks": false, "tall": false, "flat": true, "boss": in_boss})
			skulls += 1

	layout["floor_kind"] = floor_kind
	layout["bog_floor_seed"] = seed_base
	layout["bog_props"] = bog_props
	layout["blocking_cells"] = blocking_cells


## Verifies that `up_cell`, `down_cell`, every room center, and >= 2 walkable neighbours of each
## chest remain 4-connected across `floor_cells` with `blocking_cells` applied.
static func _swamp_level_connected(floor_cells: Dictionary, blocking_cells: Dictionary,
		chest_cells: Dictionary, rooms: Array, up_cell: Vector2i, down_cell: Vector2i) -> bool:
	var is_open := func(c: Vector2i) -> bool:
		return floor_cells.has(c) and not blocking_cells.has(c) and not chest_cells.has(c)
	if not is_open.call(up_cell):
		return false
	var visited := {up_cell: true}
	var q: Array[Vector2i] = [up_cell]
	var head := 0
	while head < q.size():
		var cur := q[head]
		head += 1
		for d in _CARDINALS:
			var nb := cur + d
			if not visited.has(nb) and is_open.call(nb):
				visited[nb] = true
				q.append(nb)
	if down_cell.x > -900000 and not visited.has(down_cell):
		return false
	for r: Rect2i in rooms:
		if not visited.has(r.get_center()):
			return false
	for cc: Vector2i in chest_cells:
		var adj := 0
		for d in WorldMap.NEIGHBOURS:
			if visited.has(cc + d):
				adj += 1
		if adj < 2:
			return false
	return true


# --- Corrupted Oasis architecture (`style == "corrupted_oasis"`, "The Sunken Maw") ---------------

## Deterministically populates `floor_kind`, `blood_pools` (empty — zero blood water), `oasis_floor_seed`,
## `corrupted_props` (zero palm trees, minimal logs), and `blocking_cells` for `MineLayout`-based
## `style == "corrupted_oasis"` ("The Sunken Maw") dungeon levels.
## Keeps the colossal Level 3 boss cavern wide open in the center for the Crimson Wendigo dancer fight,
## framing only its outer sandstone cavern perimeter with columns, balustrades, obsidian fins, and vines.
static func _build_corrupted_oasis_layout(layout: Dictionary, core: Dictionary, world_seed: int) -> void:
	var floor_cells: Dictionary = layout["floor_cells"]
	var caverns: Array = layout.get("caverns", [])
	var rooms: Array = layout["rooms"]
	var boss_room: Rect2i = layout["boss_room"]
	var boss_cavern: Dictionary = layout.get("boss_cavern", {})
	var region: Vector2i = layout["region"]
	var lvl: int = int(layout["level"])
	var o := origin(region, lvl)
	var seed_base := hash([world_seed, "corrupted_oasis", region.x, region.y, lvl])
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_base

	var sorted_floor: Array[Vector2i] = []
	for c: Vector2i in floor_cells:
		sorted_floor.append(c)
	sorted_floor.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return a.y < b.y or (a.y == b.y and a.x < b.x))

	var up_cell: Vector2i = layout["up"]
	var down_cell: Vector2i = layout.get("down", Vector2i(-999999, -999999))
	var chest_cells: Dictionary = layout["chest_cells"]
	var boss_center: Vector2i = boss_cavern.get("center", boss_room.get_center()) if (not boss_cavern.is_empty() or boss_room.has_area()) else Vector2i(-999999, -999999)
	var boss_rad: float = float(boss_cavern.get("radius", 0.0))

	# Identify wall-adjacent floor cells (distance 1 from cavern rock) & 2-from-wall cells.
	var wall_adj := {}
	var wall_ring2 := {}  # 1 clean tile clear of rock walls (`dist == 2`) so 3D rock slopes never overlap props
	for c in sorted_floor:
		for d in _CARDINALS:
			if not floor_cells.has(c + d):
				wall_adj[c] = true
				break
	for c in sorted_floor:
		if wall_adj.has(c):
			continue
		for dy in range(-1, 2):
			var hit := false
			for dx in range(-1, 2):
				if dx == 0 and dy == 0:
					continue
				if not floor_cells.has(c + Vector2i(dx, dy)) or wall_adj.has(c + Vector2i(dx, dy)):
					wall_ring2[c] = true
					hit = true
					break
			if hit:
				break
	var wall_near := {}
	for c: Vector2i in wall_adj:
		wall_near[c] = true
	for c: Vector2i in wall_ring2:
		wall_near[c] = true

	# Add 50%-smaller caged-lantern wall torches along tall back walls (+x / +y facing) of caverns
	# and the colossal Level 3 boss cavern (supplementing MineLayout's tunnel torches).
	var torches: Array[Dictionary] = []
	for t: Dictionary in layout.get("torches", []):
		torches.append(t)
	var torch_cells: Array[Vector2i] = []
	for t: Dictionary in torches:
		torch_cells.append(t["cell"] as Vector2i)
	var far_from_torch := func(wc: Vector2i, min_cheb: int) -> bool:
		if maxi(absi(wc.x - up_cell.x), absi(wc.y - up_cell.y)) < 4:
			return false
		if down_cell.x > -900000 and maxi(absi(wc.x - down_cell.x), absi(wc.y - down_cell.y)) < 4:
			return false
		for tc in torch_cells:
			if maxi(absi(wc.x - tc.x), absi(wc.y - tc.y)) < min_cheb:
				return false
		return true
	for c in sorted_floor:
		if not wall_adj.has(c):
			continue
		for d: Vector2i in [Vector2i(-1, 0), Vector2i(0, -1)]:
			var wc := c + d
			if floor_cells.has(wc) or MineWalls.cell_state(floor_cells, wc) != MineWalls.T:
				continue
			# Require a clean 3-cell straight back-wall run so the bracket sits flat against solid rock.
			var along := Vector2i(0, 1) if d.x != 0 else Vector2i(1, 0)
			var in_b := boss_rad > 0.0 and Vector2(c - boss_center).length() <= boss_rad + 2.5
			if floor_cells.has(wc + along) or floor_cells.has(wc - along):
				continue
			if not in_b and (not floor_cells.has(c + along) or not floor_cells.has(c - along)):
				continue
			var spacing := 7 if in_b else 6
			if far_from_torch.call(wc, spacing):
				var th := posmod(hash([seed_base, "oasis_torch", wc.x, wc.y]), 100)
				if th < (75 if in_b else 65):
					torches.append({"cell": wc, "face": -d})
					torch_cells.append(wc)
					break
	layout["torches"] = torches

	# Protect portals, tunnel stubs, chests, wall torches, cavern centers, and the open boss arena!
	var protected := {}
	_mark_chebyshev(protected, up_cell, 3)
	for ec: Vector2i in layout.get("entry_cells", []):
		_mark_chebyshev(protected, ec, 2)
	if down_cell.x > -900000:
		_mark_chebyshev(protected, down_cell, 3)
	for dc: Vector2i in layout.get("decline_cells", []):
		_mark_chebyshev(protected, dc, 2)
	for ch_cell: Vector2i in chest_cells:
		_mark_chebyshev(protected, ch_cell, 2)
	for t: Dictionary in torches:
		var tf_cell: Vector2i = (t["cell"] as Vector2i) + (t["face"] as Vector2i)
		_mark_chebyshev(protected, tf_cell, 1)
	for cv: Dictionary in caverns:
		_mark_chebyshev(protected, cv["center"] as Vector2i, 2)
	if boss_rad > 0.0:
		# Keep the massive central combat arena completely clear of blocking obstacles (r < boss_rad - 4.5).
		var arena_r := maxf(6.0, boss_rad - 4.5)
		var ri := ceili(arena_r)
		for dy in range(-ri, ri + 1):
			for dx in range(-ri, ri + 1):
				if Vector2(dx, dy).length() <= arena_r:
					protected[boss_center + Vector2i(dx, dy)] = true

	# True only when `c` stands cleanly in front of rock walls with ZERO overlap from either
	# northern/western 3D rock slopes (`not wall_adj`) OR southern/eastern cut-away low rims!
	var clear_of_rock := func(c: Vector2i) -> bool:
		if not floor_cells.has(c) or wall_adj.has(c):
			return false
		for dy in range(-1, 2):
			for dx in range(-1, 2):
				if not floor_cells.has(c + Vector2i(dx, dy)):
					return false
		# Extra 2-cell front clearance from southern/eastern (+x / +y) low rock rims so tall rims never clip prop bases.
		return floor_cells.has(c + Vector2i(2, 0)) and floor_cells.has(c + Vector2i(0, 2)) \
			and floor_cells.has(c + Vector2i(2, 1)) and floor_cells.has(c + Vector2i(1, 2))

	var floor_kind := {}
	var blood_pools := {}  # Zero blood water inside the desert dungeon.
	var blocking_cells: Dictionary = layout.get("blocking_cells", {})
	var prop_cells := {}
	var corrupted_props: Array[Dictionary] = []

	# 1. Floor kinds: ALL scorched earth across the entire Level 3 Boss Cavern; golden sand with subtle
	#    indoor sand dunes in outer exploration caverns & tunnels.
	var scorch_noise := FastNoiseLite.new()
	scorch_noise.seed = seed_base & 0x7fffffff
	scorch_noise.noise_type = FastNoiseLite.TYPE_SIMPLEX
	scorch_noise.fractal_type = FastNoiseLite.FRACTAL_FBM
	scorch_noise.fractal_octaves = 2
	scorch_noise.frequency = 0.16

	for c in sorted_floor:
		if boss_rad > 0.0 and Vector2(c - boss_center).length() <= boss_rad + 2.8:
			floor_kind[c] = "boss_scorched"
		else:
			var nv := scorch_noise.get_noise_2d(float(c.x - o.x), float(c.y - o.y))
			if wall_near.has(c) and nv > 0.28:
				floor_kind[c] = "scorched"
			else:
				floor_kind[c] = "sand"

	# Build connectivity anchor list (all cavern centers + chests + up/down) for fast connectivity verification.
	var room_centers: Array[Rect2i] = []
	for cv: Dictionary in caverns:
		var cc: Vector2i = cv["center"]
		if floor_cells.has(cc):
			room_centers.append(Rect2i(cc, Vector2i.ONE))
	if room_centers.is_empty():
		room_centers.assign(rooms)

	var try_block_prop := func(c: Vector2i, kind: String, sheet: String, tall: bool, in_boss: bool) -> bool:
		if not clear_of_rock.call(c) or protected.has(c) or blocking_cells.has(c) or prop_cells.has(c) or chest_cells.has(c):
			return false
		blocking_cells[c] = true
		if not _swamp_level_connected(floor_cells, blocking_cells, chest_cells, room_centers, up_cell, down_cell):
			blocking_cells.erase(c)
			return false
		prop_cells[c] = true
		corrupted_props.append({
			"cell": c, "kind": kind, "sheet": sheet,
			"blocks": true, "tall": tall, "flat": false, "boss": in_boss,
		})
		return true

	# 2. Colossal Level 3 Boss Cavern perimeter framing (inset 1-2 tiles clear of rock walls — center stays 100% wide open!).
	var sanctum_entry := Vector2i(-999999, -999999)
	if boss_rad > 0.0:
		# Find the tunnel mouth leading into the colossal boss cavern (closest rim cell to `up_cell`).
		var best_ed := INF
		for c in sorted_floor:
			var dc := Vector2(c - boss_center).length()
			if dc >= boss_rad - 3.5 and dc <= boss_rad + 1.5 and not chest_cells.has(c) and not blocking_cells.has(c):
				var du := Vector2(c - up_cell).length()
				if du < best_ed:
					best_ed = du
					sanctum_entry = c
		if sanctum_entry.x > -900000:
			_mark_chebyshev(protected, sanctum_entry, 3)

		# Collect outer-perimeter cells standing cleanly in front of the boss cavern wall (`clear_of_rock`).
		var boss_rim: Array[Vector2i] = []
		for c in sorted_floor:
			var dc := Vector2(c - boss_center).length()
			if dc >= boss_rad - 4.5 and dc <= boss_rad + 1.5 and clear_of_rock.call(c) and not protected.has(c):
				boss_rim.append(c)
		# Evenly distribute sandstone pillars, glowing cyan obsidian fins, and balustrades around the colossal rim.
		var placed_rim: Array[Vector2i] = []
		var far_from_rim := func(c: Vector2i, min_d: float) -> bool:
			var d2 := min_d * min_d
			for p in placed_rim:
				if Vector2(c - p).length_squared() < d2:
					return false
			return true
		var fins_b := 0
		var pillars_b := 0
		var bals_b := 0
		for i in boss_rim.size():
			var c := boss_rim[posmod(i * 7 + 3, boss_rim.size())]
			if not far_from_rim.call(c, 4.8):
				continue
			if fins_b < 8 and i % 3 == 0:
				var dp := Vector2(c - boss_center)
				var fk := "obsidian_fin_cyan_a" if (dp.x - dp.y) >= 0.0 else "obsidian_fin_cyan_b"
				if try_block_prop.call(c, fk, "corrupted_oasis", true, true):
					placed_rim.append(c)
					fins_b += 1
			elif pillars_b < 10 and i % 3 == 1:
				var pk := "cavern_pillar_a" if pillars_b % 2 == 0 else "cavern_pillar_b"
				if try_block_prop.call(c, pk, "corrupted_oasis", true, true):
					placed_rim.append(c)
					pillars_b += 1
			elif bals_b < 6:
				var bk := "sandstone_balustrade_x" if absi(c.y - boss_center.y) >= absi(c.x - boss_center.x) else "sandstone_balustrade_y"
				if try_block_prop.call(c, bk, "corrupted_oasis", false, true):
					placed_rim.append(c)
					bals_b += 1

	# 3. Non-boss exploration caverns: sandstone columns, ruined balustrades, obsidian fins & weathered desert ruins,
	#    all placed strictly on `clear_of_rock` cells so zero props overlap behind rock walls.
	var ruins_placed := 0
	for ci in caverns.size():
		var cv: Dictionary = caverns[ci]
		if bool(cv.get("boss", false)):
			continue
		var cc: Vector2i = cv["center"]
		var rr: float = float(cv["radius"])
		var r_i := ceili(rr)
		var cav_placed: Array[Vector2i] = []
		var near_cav := func(c: Vector2i, min_d: float) -> bool:
			var d2 := min_d * min_d
			for p in cav_placed:
				if Vector2(c - p).length_squared() < d2:
					return true
			return false
		var p_want := 4 if rr >= 8.0 else 2
		var p_done := 0
		var b_done := 0
		var f_done := 0
		for y in range(cc.y - r_i, cc.y + r_i + 1):
			for x in range(cc.x - r_i, cc.x + r_i + 1):
				var c := Vector2i(x, y)
				if not wall_ring2.has(c) or not clear_of_rock.call(c) or protected.has(c) or near_cav.call(c, 3.6):
					continue
				var dc := Vector2(c - cc).length()
				if dc < maxf(2.0, rr * 0.38) or dc > rr + 1.0:
					continue
				var h := posmod(hash([seed_base, "cav_prop", c.x, c.y]), 100)
				if p_done < p_want and h < 20:
					var pk := "cavern_pillar_a" if (p_done % 2 == 0) else "cavern_pillar_b"
					if try_block_prop.call(c, pk, "corrupted_oasis", true, false):
						cav_placed.append(c)
						p_done += 1
				elif f_done < 2 and h >= 20 and h < 32:
					var dp := Vector2(c - cc)
					var fk := "obsidian_fin_cyan_a" if (dp.x - dp.y) >= 0.0 else "obsidian_fin_cyan_b"
					if try_block_prop.call(c, fk, "corrupted_oasis", true, false):
						cav_placed.append(c)
						f_done += 1
				elif b_done < 2 and h >= 32 and h < 42:
					var bk := "sandstone_balustrade_x" if absi(c.y - cc.y) >= absi(c.x - cc.x) else "sandstone_balustrade_y"
					if try_block_prop.call(c, bk, "corrupted_oasis", false, false):
						cav_placed.append(c)
						b_done += 1
				elif ruins_placed < 2 and rr >= 7.0 and _open_around(floor_cells, c, 2) >= 24 and h >= 42 and h < 48:
					var rkind := "ruin_arch_gate" if ruins_placed % 2 == 0 else "ruin_colonnade"
					if try_block_prop.call(c, rkind, "desert_ruins", true, false):
						cav_placed.append(c)
						ruins_placed += 1

	# 4. Purple thorny vines & sparse dry desert shrubs (ZERO palms, minimal logs <= 2, ZERO grey scorch slabs),
	#    strictly on `wall_ring2` + `clear_of_rock` so vines/shrubs/logs NEVER get swallowed by rock walls or low rims.
	var vines := 0
	var flora := 0
	var logs_placed := 0
	var vine_kinds := ["purple_vines_a", "purple_vines_b", "purple_vines_c"]
	var flora_low := ["shrub_twig", "shrub_straw", "dry_grass_tuft"]
	for c in sorted_floor:
		if not wall_ring2.has(c) or not clear_of_rock.call(c):
			continue
		if blocking_cells.has(c) or prop_cells.has(c) or chest_cells.has(c) or c == up_cell or c == down_cell or protected.has(c):
			continue
		var in_boss := boss_rad > 0.0 and Vector2(c - boss_center).length() <= boss_rad + 2.0
		if in_boss and Vector2(c - boss_center).length() < boss_rad - 4.2:
			continue
		var h := posmod(hash([seed_base, "co_decor", c.x, c.y]), 100)
		if vines < 26 and h < 14:
			var vk := String(vine_kinds[posmod(h, 3)])
			prop_cells[c] = true
			corrupted_props.append({
				"cell": c, "kind": vk, "sheet": "corrupted_oasis",
				"blocks": false, "tall": false, "flat": false, "boss": in_boss,
			})
			vines += 1
		elif flora < 14 and h >= 16 and h < 23:
			var lk: String
			if not in_boss and logs_placed < 2 and h == 22:
				lk = "desert_log" if logs_placed % 2 == 0 else "desert_branch"
				logs_placed += 1
			else:
				lk = String(flora_low[posmod(h, flora_low.size())])
			prop_cells[c] = true
			corrupted_props.append({
				"cell": c, "kind": lk, "sheet": "desert_flora",
				"blocks": false, "tall": false, "flat": false, "boss": in_boss,
			})
			flora += 1

	layout["floor_kind"] = floor_kind
	layout["blood_pools"] = blood_pools
	layout["oasis_floor_seed"] = seed_base
	layout["corrupted_props"] = corrupted_props
	layout["blocking_cells"] = blocking_cells
	if sanctum_entry.x > -900000:
		layout["boss_sanctum_entry"] = sanctum_entry
