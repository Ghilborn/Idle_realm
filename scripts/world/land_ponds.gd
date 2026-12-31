class_name LandPonds
extends RefCounted
## The ponds of the green country (S4-07). They are laid last, when towns, roads, places and mountains have their ground: each only where nothing but
## grass and trees stands, with a ring of open grass round it, so nothing else in the world moves and every way stays open. A pure function of the seed.
## Worlds of an older layout have none.
## Only in the 3D world; --ponds=0 switches them off.

const SQUARE := 52  # cells: at most one pond in each square of this size
const CHANCE := 0.8  # of a square having one, if there is room
const TRIES := 6
const LEAST := 4.6  # cells: how wide a pond is from its middle
const MOST := 8.6
const RING := 2.6  # cells round the water that are walkable
const FREE := 4.0  # cells round the water where nothing else may stand
const VIEW := 7  # cells: on the side of the camera no tree stands so near, or its crown would lie over the water in the picture
const REACH := 16  # cells: no pond with its ring reaches further from its middle


class Pond:
	var at := Vector2i.ZERO
	var wide := 5.0
	var turn := 0.0
	var thin := 1.0
	var dice := 0.0
	var sea := false  # no pond: a place in the sea before a beach, where a river ends (LandBrooks)

	## How far a cell lies inside the water's edge (less than 0: outside).
	func depth(c: Vector2i) -> float:
		var d := Vector2(c - at)
		if d == Vector2.ZERO:
			return wide
		if sea:
			return wide - d.length()
		var q := d.rotated(turn)
		q.y /= thin
		var a := q.angle()
		var rim := wide * (1.0 + 0.17 * sin(2.0 * a + dice * 31.0) + 0.10 * sin(3.0 * a + dice * 77.0) + 0.06 * sin(5.0 * a + dice * 53.0))
		return (rim - q.length()) * d.length() / q.length()


static var on := -1

var brooks: LandBrooks  # what runs into them (null: none)
var _gen: WeakRef
var _of := {}  # square -> Pond or null
var _lock := Mutex.new()


static func wanted() -> bool:
	if on < 0:
		on = int(World3DView.wanted() and not "--ponds=0" in OS.get_cmdline_user_args())
	return on == 1 and BuildingShape.layout_version >= BuildingShape.CURRENT


func _init(gen: WorldGenerator) -> void:
	_gen = weakref(gen)
	if LandBrooks.wanted():
		brooks = LandBrooks.new(gen, self)


## The pond whose water or ring lies on a cell, or null.
func pond_at(c: Vector2i, ring := RING) -> Pond:
	var i := Vector2i((Vector2(c) / SQUARE).floor())
	var p := pond_of(i)  # (a pond stays inside its own square)
	return p if p != null and p.depth(c) > -ring else null


## Does a pond's water come within `far` cells of a place?
func is_near(c: Vector2i, far: int) -> bool:
	for y in [-far, far]:
		for x in [-far, far]:
			var p := pond_of(Vector2i((Vector2(c + Vector2i(x, y)) / SQUARE).floor()))
			if p != null and p.depth(c) > -far:
				return true
	return brooks != null and brooks.is_near(c, far)


## What a pond makes of the ground `t` of a cell: water, a sandy bank here and there, grass without trees round it.
func tile(c: Vector2i, t: int) -> int:
	var p := pond_at(c)
	if brooks != null and (p == null or p.depth(c) <= 0.0):
		var here := brooks.at(c)
		if here > 0:
			if here == 1 and brooks.is_cliff(c):
				return WorldGenerator.Tile.GRASS  # (hills make a ledge of it)
			if here == 1 and brooks.is_deep(c):
				return WorldGenerator.Tile.WATER
			if here == 2 and brooks.is_sandy(c):
				return WorldGenerator.Tile.SAND
			return WorldGenerator.Tile.MARSH if here == 1 else WorldGenerator.Tile.GRASS
		if t == WorldGenerator.Tile.TREE:
			for k in range(1, LandBrooks.VIEW + 1):
				if brooks.at(c - Vector2i(k, k)) > 0:
					return WorldGenerator.Tile.GRASS
			if brooks.hides_fall(c):
				return WorldGenerator.Tile.GRASS
	if p == null:
		if t == WorldGenerator.Tile.TREE:
			for k in range(1, VIEW + 1):
				if pond_at(c - Vector2i(k, k), 0.0) != null:
					return WorldGenerator.Tile.GRASS
		return t
	var d := p.depth(c)
	if d > 0.0:
		return WorldGenerator.Tile.WATER
	if d > -1.9 and (_gen.get_ref() as WorldGenerator).region_value(c * 3, 11) > 0.36:
		return WorldGenerator.Tile.SAND
	return WorldGenerator.Tile.GRASS


## The pond of a square of SQUARE cells, null where there is none.
func pond_of(square: Vector2i) -> Pond:
	_lock.lock()
	var had := _of.has(square)
	var p: Pond = _of.get(square)
	_lock.unlock()
	if had:
		return p
	var gen: WorldGenerator = _gen.get_ref()
	if gen.roads == null or gen.roads._busy:  # (the roads are being laid: nobody can say yet)
		return null
	if absi(square.x) * SQUARE < 44000 and gen.cell_random(square, 951) < CHANCE:
		var room := SQUARE - 2 * REACH
		var more := 40 if brooks != null and LandBrooks.has_mountain(gen, square) else 0  # (it looks longer for a place to which a river can come from there)
		for i in TRIES + more:
			var q := Pond.new()
			q.at = square * SQUARE + Vector2i(REACH + int(gen.cell_random(square, 960 + i if i < TRIES else 4000 + i) * room), REACH + int(gen.cell_random(square, 970 + i if i < TRIES else 4100 + i) * room))
			q.wide = lerpf(LEAST, MOST, pow(gen.cell_random(square, 980 + i), 1.4)) * (1.0 - 0.12 * mini(i, TRIES) / TRIES)
			q.turn = gen.cell_random(square, 990 + i) * PI
			q.thin = lerpf(0.62, 0.95, gen.cell_random(square, 1000 + i))
			q.dice = gen.cell_random(square, 1010 + i)
			if not _fits(gen, q):
				continue
			if brooks == null:
				p = q
				break
			if not LandBrooks.mountains(gen, q, true).is_empty():  # (a river can come down to it from a mountain)
				p = q
				break
			if p == null and i < TRIES:
				p = q
	_lock.lock()
	if _of.size() > 8192:
		_of.clear()
	_of[square] = p
	_lock.unlock()
	return p


func _fits(gen: WorldGenerator, p: Pond) -> bool:
	for step in [5, 2, 1]:  # (a coarse look first: most places fail at once)
		for y in range(-REACH, REACH + 1, step):
			for x in range(-REACH, REACH + 1, step):
				var c := p.at + Vector2i(x, y)
				if p.depth(c) > -FREE and not _free(gen, c):
					return false
	return true


## Does the outer wall of a graveyard (PoiLayer: twice its radius, 18 at least) reach this cell? Its place in the plan is only the yard within.
static func _by_graves(gen: WorldGenerator, c: Vector2i) -> bool:
	const FAR := 24
	var a := gen.pois.region_of(c - Vector2i(FAR, FAR))
	var b := gen.pois.region_of(c + Vector2i(FAR, FAR))
	for y in range(a.y, b.y + 1):
		for x in range(a.x, b.x + 1):
			var p := gen.pois.poi_in_region(Vector2i(x, y))
			if p.get("type", "") == "cemetery":
				var off := (c - (p.center as Vector2i)).abs()
				if maxi(off.x, off.y) <= maxi(18, int(p.get("radius", 8)) * 2) + 2:
					return true
	return false


## Is this cell of the open country bare of towns, places, roads, quarries and waystones, with only grass or trees on it?
static func _free(gen: WorldGenerator, c: Vector2i, roads := false, sand := false) -> bool:  # roads: these may lie there; sand: a beach may
	if gen.biome_at(c) != WorldGenerator.Biome.MEADOW or RollingHills._in_place(gen, c) or gen.town != null and gen.town.clearing.grow(6).has_point(c):
		return false
	var t := gen.natural_tile(c)
	if t not in [WorldGenerator.Tile.GRASS, WorldGenerator.Tile.TALL_GRASS, WorldGenerator.Tile.TREE] and not (sand and t == WorldGenerator.Tile.SAND):
		return false
	return not gen.town.contains(c) and gen.waystones.at(c).is_empty() and gen.pois.poi_at(c).is_empty() and (roads or not gen.roads.is_road(c)) and gen.quarry_at(c).is_empty() and not _by_graves(gen, c)
