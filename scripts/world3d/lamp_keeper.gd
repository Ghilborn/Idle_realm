class_name LampKeeper
extends WorldLayer3D
## Tells the light grid of the running game every flame and every wall round the hero (docs/plans/world_rebuild, S2-06; GUIDE.md 3.3).
## It draws nothing: a layer of World3DView, stepped before the grid.
##
## Flames: the LightGlows of the 2D game (Lighting.add: the hero's torch, trinket and spells, a miner's torch), props that shine
## (Lighting.PROP_LIGHTS) and the torches of crypts. Houses bring their own (SetNode.join, KitHouse.join), and whatever stands inside a
## house is left to it: it would shine twice.
## Walls: cells that stop light (rock, city walls, all that is not floor underground), the edges of raised ground, tree trunks. A house
## brings its own walls too.

const PALE := 0.75  # so much of its light a torch in the hand loses beside a brazier
const PX := 45.0  # 2D pixels of a LightGlow's radius to one unit
const REACH := 1.35  # the grid's light thins out sooner than the 2D glow with its long tail
const POWER := 2.1  # a glow of energy 1 is as strong as a lantern of KitLight
const DARK := 0.02  # Lighting's own limit: weaker shines on nothing
const SNUFFED := 0.16  # a street lamp is out while the lamps of the day are weaker than this (from 8 to 16 o'clock)
const OPEN_FROM := 0.09
const OPEN_POWER := 0.85  # so that a brazier lights its garden as in the picture the owner chose
const RIM := 0.3  # how thick the edge of raised ground is on the wall map
const TRUNK := 0.5
const HEDGE := 0.88  # how high a hedge is to the lamps: the same all along, or the edge of its shadow is ragged
const AIRY: Array[String] = ["iron", "gate", "washing", "laundry", "fence_wood", "cage", "ladder", "net_rack", "gallows", "signpost", "hitching", "mine_beam", "rail", "broom", "flag"]  # light goes through these
const SOLID := {"st_stall_stores": 0.6, "st_stall": 0.95, "st_well": 0.85, "st_fountain": 0.7, "st_fishing_boat": 1.0, "st_wagon": 1.3}  # as high as they are closed: over it only posts, a roof or a mast
const FURTHER := 1.9  # an open fire is still seen this much further out, weaker and weaker (owner, 2026-12-27)
const STREET_FURTHER := 1.6
const STREET_WIDER := 1.9
const ROWS := 4  # rows of cells in one go
const NEAR := 16.0  # units from the hero; what is farther is not reckoned
const CRYPT := {"wall_torch": [115.0, Color(1.0, 0.65, 0.30), 0.13, 0.75],
	"candle_stand": [85.0, Color(1.0, 0.80, 0.48), 0.06, 0.6], "altar": [110.0, Color(0.76, 0.62, 1.0), 0.05, 0.6]}  # as DungeonKit has them, stronger: no 2D ambient here (the braziers are lit by Crypt3D, that sets them to the walls)


## A flame that stays where it is.
class Flame:
	var item: Dictionary
	var cell := Vector2i.ZERO
	var at := Vector2.ZERO  # in cells, the middle of cell (0, 0) at 0.5, 0.5
	var colour := Color.WHITE  # linear, times its strength
	var reach := 3.0
	var high := LightGrid.LAMP  # over the ground, in units
	var wide := 1.0  # the bright middle, in units
	var flicker := 0.0  # as the 2D game has it: from OPEN_FROM on it is an open fire
	var fire := true
	var dice := 0.0
	var number := -1  # in the grid, -1 = out
	var indoors := false
	var tended := false  # a street lamp of the lamplighter's round
	var sparse := false
	var snuffed := false  # by day: a lamplighter looks after it


var flames: Array[Flame] = []

var _glows := {}  # LightGlow -> number in the grid
var _pieces: Array = []  # the items of the city walls that are here
var _houses: Array = []  # the items of the buildings that are here
var _half := {}  # chunk -> [Array[Rect2], next row]
var _done := {}  # chunk -> its rectangles in cells


# --- walls -------------------------------------------------------------------------------------------------------------

func load_chunk(chunk: Vector2i) -> bool:
	if not _half.has(chunk):
		_half[chunk] = [[] as Array[Rect2], 0]
	var job: Array = _half[chunk]
	var n := world.chunk_size
	var from: int = job[1]
	_scan(Rect2i(chunk * n + Vector2i(0, from), Vector2i(n, mini(ROWS, n - from))), job[0])
	job[1] = from + ROWS
	if from + ROWS < n:
		return false
	_half.erase(chunk)
	_done[chunk] = job[0]
	_send(chunk)
	return true


func free_chunk(chunk: Vector2i) -> void:
	_half.erase(chunk)
	if _done.erase(chunk):
		view.grid.clear_walls(chunk)


func refresh(chunk: Vector2i, _rect: Rect2i) -> void:
	_half.erase(chunk)
	while not load_chunk(chunk):
		pass


func is_ready(chunk: Vector2i) -> bool:
	return _done.has(chunk)


## How light meets a cell: 1 = a wall, 0.5 = a trunk, 0 = open.
func stops(cell: Vector2i) -> float:
	var tile := world.view_tile(cell)
	if Dungeons.is_dungeon(cell):
		return 0.0 if tile == WorldGenerator.Tile.FLOOR or world.generator.is_walkable(cell) else 1.0
	match tile:
		WorldGenerator.Tile.WALL, WorldGenerator.Tile.OUTCROP, WorldGenerator.Tile.VOID:
			return 1.0
		WorldGenerator.Tile.TREE:
			return 0.5
	return 0.0


## The walls of some rows of cells, as rectangles in cells; walls side by side are one.
func _scan(cells: Rect2i, out: Array[Rect2]) -> void:
	var gen := world.generator
	var raised := not Dungeons.is_dungeon(cells.position) and gen.has_relief_in(cells.grow(1))
	for y in range(cells.position.y, cells.end.y):
		var run := 0
		for x in range(cells.position.x, cells.end.x + 1):
			var cell := Vector2i(x, y)
			var s := stops(cell) if x < cells.end.x else 0.0
			if s == 1.0:
				run += 1
				continue
			if run > 0:
				out.append(Rect2(x - run, y, run, 1.0))
				run = 0
			if s == 0.5:
				out.append(Rect2(x + 0.5 - TRUNK * 0.5, y + 0.5 - TRUNK * 0.5, TRUNK, TRUNK))
			if raised and x < cells.end.x:
				_edges(gen, cell, out)


## Raised ground stops light at its edge, but for ramps and stairs.
func _edges(gen: WorldGenerator, cell: Vector2i, out: Array[Rect2]) -> void:
	var here := gen.relief_at(cell)
	if Heights.level_of(here) == 0:
		return
	for d: Vector2i in Heights.DIRS:
		var there := gen.relief_at(cell + d)
		if Heights.level_of(there) >= Heights.level_of(here) or Heights.edge_open(here, there, d, 0, 0):
			continue
		var c := Vector2(cell)
		if d.x != 0:
			out.append(Rect2(c.x + (1.0 - RIM if d.x > 0 else 0.0), c.y, RIM, 1.0))
		else:
			out.append(Rect2(c.x, c.y + (1.0 - RIM if d.y > 0 else 0.0), 1.0, RIM))


func _send(chunk: Vector2i) -> void:
	var o := Vector2(Iso3D.origin)
	var here: Array[Rect2] = []
	for r: Rect2 in _done[chunk]:
		here.append(Rect2(r.position - o, r.size))
	if here.is_empty():
		view.grid.clear_walls(chunk)
	else:
		view.grid.set_walls(chunk, here)


func _send_piece(item: Dictionary) -> void:
	var r: Rect2i = item.data.rect
	var out: Array[Rect2] = []
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			if not world.generator.is_walkable(Vector2i(x, y)):
				out.append(Rect2(Vector2(x, y) - Vector2(Iso3D.origin), Vector2.ONE))
	view.grid.set_walls("wall %s" % r, out)


## Does this piece throw a shadow from the lamps?
static func stops_lamps(id: String) -> bool:
	return (Pieces3D.about().has(id) or PieceLayer.knows(id)) and not AIRY.any(func(word: String) -> bool: return id.contains(word))


## A barrel, a hedge, a garden wall: each of its pieces throws a shadow from the lamps, as long as it is high.
func _send_thing(item: Dictionary) -> void:
	var list: Variant = item.data.get("pieces", PieceLayer.cfg().props.get(String(item.data.get("kind", ""))))
	if item.data.has("piece"):
		list = [[item.data.piece, 0.0, 0.0, 0.0, item.data.get("size", 1.0)]]
	if not list is Array:
		return
	var turn := float(item.data.get("turn", 0.0))
	var middle := Vector2(item.cell) + Vector2(0.5 + float(item.data.get("x", 0.0)), 0.5 + float(item.data.get("z", 0.0))) - Vector2(Iso3D.origin)
	var rects: Array[Rect2] = []
	var highs := PackedFloat32Array()
	for p: Array in list:
		var id := String(p[0])
		if not stops_lamps(id):
			continue
		var size: Vector3 = Pieces3D.mesh_of(id, 1).get_aabb().size
		var way := deg_to_rad(float(p[3]) + turn)
		var half := Vector2(size.x, size.z) * (0.5 if id.contains("hedge") or id.contains("wall") else 0.42) * float(p[4])
		half.x *= float(p[6]) if p.size() > 6 else 1.0  # (drawn out along itself)
		half = Vector2(absf(cos(way)) * half.x + absf(sin(way)) * half.y, absf(sin(way)) * half.x + absf(cos(way)) * half.y).clampf(0.12, 2.5)
		var at := middle + (Vector2(p[1], p[2]) if (list as Array).size() == 1 else Vector2(p[1], p[2]).rotated(-deg_to_rad(turn)))
		rects.append(Rect2(at - half, half * 2.0))
		var tall := HEDGE if id.contains("hedge") else size.y
		for one: String in SOLID:
			if id.begins_with(one):
				tall = minf(tall, SOLID[one])
		highs.append(tall * float(p[4]) + (float(p[5]) if p.size() > 5 else 0.0))
	if not rects.is_empty():
		view.grid.set_walls("thing %d,%d %s" % [item.cell.x, item.cell.y, item.data.get("kind", "")], rects, highs)


# --- flames that stay ----------------------------------------------------------------------------------------------------

func saw_item(item: Dictionary) -> void:
	var d: Dictionary = item.data
	match String(item.kind):
		"building":
			_houses.append(item)
			for f in flames:
				f.indoors = f.indoors or (d.rect as Rect2i).has_point(f.cell)
		"wall":  # a piece of a city's or castle's wall, a tower: all of it that nobody walks through
			_pieces.append(item)
			_send_piece(item)
			for f: Array in WallLayer.flames(world.generator, d):
				_add(item, f[0], f[1], f[2])
		"prop":
			if (d.get("meta", {}) as Dictionary).get("mine", false) and String(d.kind) == "wall_torch":
				return  # (Cave3D hangs and lights them)
			var about: Array = Lighting.PROP_LIGHTS.get(String(d.kind), [])
			if about.is_empty():
				_send_thing(item)
				return
			var way: Vector2i = (d.get("meta", {}) as Dictionary).get("face", Vector2i.ZERO)
			if d.kind == "campfire" or d.kind == "waystone_portal":  # as strong as the braziers of a town, or what stands round it throws no shadow that is seen
				d = d.merged({"power": float(LightPlan.cfg().strong), "wide": LightPlan.cfg().wide, "farther": LightPlan.cfg().farther})
			_add(item, item.cell, d.get("flame", Vector2(item.cell) + Vector2(0.5, 0.5) + Vector2(way) * 0.3), [about[0], about[1], about[2], float(about[4]) * float(d.get("power", 1.0))], d)
		"pier":
			var about: Array = Lighting.PROP_LIGHTS.lantern
			for l: Array in Pier3D.lamps(world, d):
				_add(item, l[0], l[1], [about[0], about[1], about[2], about[4]])
		"dungeon":
			var part: Rect2i = d.rect
			for e: Dictionary in (d.layout as Dictionary).get("wall_edges", []):
				if CRYPT.has(String(e.kind)) and part.has_point(e.cell) and e.dir.x + e.dir.y < 0:  # (on a wall that shows its face; no torch hangs on the others)
					_add(item, e.cell, Vector2(e.u, e.v) + Vector2(0.5, 0.5) - Vector2(e.dir) * 0.2, CRYPT[String(e.kind)])
			for p: Dictionary in (d.layout as Dictionary).get("crypt_props", []):
				if CRYPT.has(String(p.kind)) and part.has_point(p.cell):
					_add(item, p.cell, Vector2(p.cell) + Vector2(0.5, 0.5), CRYPT[String(p.kind)])


func lost_item(item: Dictionary) -> void:
	if String(item.kind) == "prop":
		view.grid.clear_walls("thing %d,%d %s" % [item.cell.x, item.cell.y, item.data.get("kind", "")])
	for i in range(_pieces.size() - 1, -1, -1):
		if is_same(_pieces[i], item):
			_pieces.remove_at(i)
			view.grid.clear_walls("wall %s" % item.data.rect)
	for i in range(_houses.size() - 1, -1, -1):
		if is_same(_houses[i], item):
			_houses.remove_at(i)
	for i in range(flames.size() - 1, -1, -1):
		if is_same(flames[i].item, item):
			_out(flames[i])
			flames.remove_at(i)


## about: [radius in 2D pixels, colour, flicker, energy]
func _add(item: Dictionary, cell: Vector2i, at: Vector2, about: Array, pool := {}) -> void:
	var f := Flame.new()
	f.item = item
	f.cell = cell
	f.at = at
	var tint: Color = item.data.get("tint", about[1])
	f.colour = tint.srgb_to_linear() * (float(about[3]) * POWER)
	f.reach = float(about[0]) / PX * REACH * float(pool.get("farther", 1.0))
	f.wide = f.reach * float(pool.wide) if pool.has("wide") else _wide(f.reach)
	f.flicker = about[2]
	f.fire = FireLight.is_fire(about[1])
	if f.fire:
		f.reach *= FURTHER
		if f.flicker >= OPEN_FROM:
			f.colour *= OPEN_POWER
	f.dice = dice_of(cell)
	f.snuffed = item.data.has("flame")
	f.tended = String(item.data.get("kind", "")) == "lantern"
	if f.tended:  # (the lamps of a town light the street from one to the next: the owner, 29 December, "lights should spread light further")
		f.reach *= STREET_FURTHER
		f.wide *= STREET_WIDER
	f.sparse = f.tended and is_sparse(cell, bool(item.data.get("weak", false)))
	f.high = _height(String(item.data.get("kind", "")))
	f.indoors = _houses.any(func(h: Dictionary) -> bool: return (h.data.rect as Rect2i).has_point(cell))
	flames.append(f)


## How high the flame of a prop is: as things.json has its glass.
static func _height(kind: String) -> float:
	var list: Variant = PieceLayer.cfg().props.get(kind)
	if list is Array and not (list as Array).is_empty() and PieceLayer.cfg().flames.has(list[0][0]):  # the middle of an open fire; a hedge beside it is lower, so its shadow has an end
		return float(PieceLayer.cfg().flames[list[0][0]][1]) + 0.28
	if list is Array and not (list as Array).is_empty() and PieceLayer.cfg().lamps.has(list[0][0]):
		return PieceLayer.cfg().lamps[list[0][0]][1]
	return LightGrid.LAMP


func _out(f: Flame) -> void:
	if f.number >= 0:
		view.grid.remove(f.number)
		f.number = -1


# --- every frame ---------------------------------------------------------------------------------------------------------

func step(_delta: float) -> void:
	var grid := view.grid
	var now := view.clock.now
	grid.day = maxf(maxf(now.sky.x, now.sky.y), now.sky.z)
	var t := Time.get_ticks_msec() / 1000.0
	var o := Vector2(Iso3D.origin)
	var middle := view.place_of(hero)
	var near := Vector2(middle.x, middle.z)
	for f in flames:
		var at := f.at - o
		var lit := float(now.lamps) if not f.snuffed else smoothstep(SNUFFED, 0.5, float(now.lamps)) * float(now.lamps)
		if f.tended:
			lit *= tended(f.at, float(now.lamps), view.hour, f.sparse)
		if f.indoors or lit <= DARK or at.distance_to(near) > NEAR + f.reach:
			_out(f)
			continue
		if f.number < 0:
			f.number = grid.add(at, f.colour, f.reach, f.wide, f.high)
		var burns := _burns(t, f.dice, f.flicker, f.fire)
		grid.move(f.number, at)
		grid.burn(f.number, FireLight.size(t, f.dice) if f.fire else 1.0, FireLight.shake(t, f.dice) if f.fire else Vector2.ZERO)
		grid.tint(f.number, f.colour * (lit * burns))
	_step_glows(t, near)


static func _burns(t: float, dice: float, flicker: float, fire: bool) -> float:
	return FireLight.at(t, dice, flicker >= OPEN_FROM) if fire else FireLight.calm(t, dice, flicker)


## A flame's own number: its light and the flame itself (PieceLayer) burn alike.
static func dice_of(cell: Vector2i) -> float:
	return float(posmod(hash(cell), 100)) / 10.0


## How strongly a fire burns that is lit at dusk and put out in the morning.
static func at_night(lamps: float) -> float:
	return smoothstep(SNUFFED, 0.5, lamps)


const ROUND := 0.025  # the lamplighter: from the first street lamp to the last the lamps of the day gain this much (ten minutes)
const DUSK := 0.30  # he sets out then, a little after five
const STREET := 64.0  # cells along x + y from the first lamp of a round to the last


## 0..1: how far a street lamp at `at` (cells) is lit by the lamplighter, who goes along the street at dusk and again at dawn. `sparse`: one of
## those that he puts out after midnight. halo.gdshader reckons the same for the glass.
static func tended(at: Vector2, lamps: float, hour: float, sparse: bool) -> float:
	var walk := absf(fposmod((at.x + at.y) / STREET, 2.0) - 1.0)
	var lit := smoothstep(DUSK + ROUND * walk, DUSK + ROUND * walk + 0.008, lamps)
	return lit * (1.0 - smoothstep(0.0, 0.03, hour - walk / 6.0)) if sparse and hour < 12.0 else lit


## Of the street lamps of a town one in three stays lit all night, the strong ones always.
static func is_sparse(cell: Vector2i, weak: bool) -> bool:
	return weak and posmod(cell.x * 7 + cell.y * 13, 3) != 0


## The bright middle of a flame: a torch lights more ground than a candle.
static func _wide(reach: float) -> float:
	return maxf(0.7, reach * 0.22)


func _step_glows(t: float, near: Vector2) -> void:
	var grid := view.grid
	var lit := {}
	for one: Variant in Lighting._lights:
		if not is_instance_valid(one) or (one as LightGlow).get_parent() == null:
			continue
		var g: LightGlow = one
		var energy := g.base_energy * maxf(Lighting.night, g.day_floor)
		if energy <= DARK:
			continue
		var holder: Variant = _shown_by(g)
		if holder == null:
			continue
		var p := view.place_of(holder) if holder is Walker else Iso3D.from_px((g.get_parent() as Node2D).global_position - world.global_position, view.zero)
		var at := Vector2(p.x, p.z)
		var fire := g.flicker > 0.0 and FireLight.is_fire(g.color)
		var reach := g.texture_scale * 64.0 / LightGlow.RANGE / PX * REACH  # (the hero changes the picture's scale, not `radius`)
		var wide := _wide(reach)
		if fire:
			reach *= FURTHER
		if at.distance_to(near) > NEAR + reach:
			continue
		var burns := _burns(t, g._seed, g.flicker, fire)
		var c := g.color.srgb_to_linear() * (energy * POWER * burns)
		if holder is Walker:
			c *= 1.0 - PALE * _outshone(grid, at)
		if not _glows.has(g):
			_glows[g] = grid.add(at, c, reach, wide)
		grid.move(_glows[g], at, reach)
		grid.tint(_glows[g], c)
		grid.burn(_glows[g], FireLight.size(t, g._seed) if fire else 1.0, FireLight.shake(t, g._seed) if fire else Vector2.ZERO)
		lit[g] = true
	for g: Variant in _glows.keys():
		if not lit.has(g):
			grid.remove(_glows[g])
			_glows.erase(g)


## 0..1: how near a lamp that stands somewhere is. Beside a brazier a torch in the hand adds little, or it would fill up every shadow
## the brazier throws, first of all that of whoever carries it.
func _outshone(grid: LightGrid, at: Vector2) -> float:
	var most := 0.0
	var carried := _glows.values()
	for k: int in grid._lamps:
		if k in carried:
			continue
		var l: Dictionary = grid._lamps[k]
		var strong := clampf((l.colour as Vector3).length() / 3.0, 0.0, 1.0)
		most = maxf(most, strong * (1.0 - smoothstep(0.25, 0.7, (l.at as Vector2).distance_to(at) / maxf(l.reach, 0.1))))
	return most


## Whoever carries this glow (a Walker, or else the node it hangs on), null when it does not show now. The 3D view hides a walker's 2D
## body (`visual`): that alone puts out no light.
func _shown_by(g: LightGlow) -> Variant:
	var n := g.get_parent()
	var first := n
	while n != null and n != world:
		if n is Walker:
			return n if (n as Walker).visible else null
		if n is CanvasItem and not (n as CanvasItem).visible and not (n.get_parent() is Walker and n == (n.get_parent() as Walker).visual):
			return null
		n = n.get_parent()
	return first if n == world else null
