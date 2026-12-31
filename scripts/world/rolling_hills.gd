class_name RollingHills
extends RefCounted
## The land of the 3D world outdoors: rolling hills, higher towards the mountains, level in towns, at places and by the water
## (data/world3d/land.json). A pure function of the seed. Only the 3D view shows it, so main.gd makes it only there
## (WorldGenerator.hills); without it the land is level as before. All heights are in levels, places in cells with the middle of
## cell (x, y) at (x, y), as DesertDunes has them.
##
## How high the land may be is known at every GRID-th cell and is smoothed between: a node is held at 0 near anything that must
## stay level. The hills themselves are noise.

const PATH := "res://data/world3d/land.json"
const GRID := 4
const SQUARE := 20.0  # cells: at most one ledge in each square
const BEHIND := 8.0  # cells behind a ledge until the land is as it would be without it
const NODES_MAX := 60000


## A rocky ledge along a hillside: the land behind it stands `lift` levels higher, and nobody climbs it.
class Ledge:
	var at := Vector2.ZERO
	var up := Vector2.ZERO  # the way uphill
	var half := 3.0  # half its length, in cells
	var bend := 0.0  # its ends lie so much further uphill, times the square of the way along
	var lift := 1.0
	var dice := 0

	## How far a place is along it, and uphill of its edge.
	func side(p: Vector2) -> Vector2:
		var s := p - at
		var x := s.x * -up.y + s.y * up.x
		return Vector2(x, s.dot(up) - bend * x * x)


static var _data := {}

var bare := false  # the land without the valleys of its rivers (LandBrooks asks)
var _gen: WeakRef
var _hill := FastNoiseLite.new()
var _calm := FastNoiseLite.new()
var _meadow := 0.0
var _swamp := 0.0
var _regions := 0.0
var _add := 0.0
var _from := 1.0
var _flat := 0.0
var _slope := 1.0
var _reach := 5
var _level := {}  # node -> true where the land must stay level
var _most := {}  # node -> how high the land may be there
var _ledges := {}  # square -> Ledge or null
var _near: Array[Vector3i] = []  # x, y of a node round another, their distance in 1/16 cells


static func data() -> Dictionary:
	if _data.is_empty():
		_data = GameData.load_json(PATH)
	return _data


func _init(gen: WorldGenerator) -> void:
	_gen = weakref(gen)
	var d := data()
	_meadow = float(d.meadow)
	_swamp = float(d.swamp)
	_regions = float(d.regions)
	_add = float(d.mountains.add)
	_from = float(d.mountains.from)
	_flat = float(d.flat)
	_slope = float(d.slope)
	_hill.seed = gen.world_seed + 90001
	_hill.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	_hill.frequency = 1.0 / float(d.wide)
	_hill.fractal_octaves = 2
	_hill.fractal_gain = 0.32
	_calm.seed = gen.world_seed + 90007
	_calm.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	_calm.frequency = 0.006
	_calm.fractal_type = FastNoiseLite.FRACTAL_NONE
	_reach = ceili((_flat + _slope) / GRID)
	for y in range(-_reach, _reach + 1):
		for x in range(-_reach, _reach + 1):
			_near.append(Vector3i(x, y, roundi(Vector2(x, y).length() * GRID * 16.0)))
	_near.sort_custom(func(a: Vector3i, b: Vector3i) -> bool: return a.z < b.z)


## How high the land lies at a place.
func height(p: Vector2) -> float:
	if absf(p.x) > 45000.0:  # dungeons and upper floors have no hills
		return 0.0
	var h := slope(p)
	if h <= 0.05:
		return h
	for l in ledges_near(p):
		var s := l.side(p)
		var x := absf(s.x) / l.half
		if x < 1.2 and s.y > -0.4 and s.y < BEHIND:
			h += l.lift * smoothstep(-0.4, 0.4, s.y) * (1.0 - smoothstep(1.0, BEHIND, s.y)) * (1.0 - smoothstep(0.6, 1.2, x))
	return h


## Does a ledge stand on this cell? (WorldGenerator makes it Tile.OUTCROP there.)
func is_ledge(cell: Vector2i) -> bool:
	var gen: WorldGenerator = _gen.get_ref()
	if gen.ponds != null and gen.ponds.brooks != null and gen.ponds.brooks.is_cliff(cell):
		return true
	for l in ledges_near(cell):
		var s := l.side(cell)
		if absf(s.y) < 0.62 and absf(s.x) < l.half * 0.92:
			return true
	return false


const HUTS := 34  # cells: in each square of this size there may be one bog hut
var _huts := {}
const NO_HUT := Vector2i(1 << 30, 0)


## The middle cell of the bog hut of a square, NO_HUT where there is none: on dry swamp land, clear of places and towns.
func hut_of(square: Vector2i) -> Vector2i:
	if _huts.has(square):
		return _huts[square]
	var out := NO_HUT
	var gen: WorldGenerator = _gen.get_ref()
	var middle := square * HUTS + Vector2i.ONE * (HUTS / 2)
	if absi(middle.x) < 45000 and gen.cell_random(square, 921) < float(data().swamp_life.huts):
		for i in 7:
			var c := square * HUTS + Vector2i(5 + int(gen.cell_random(square, 930 + i) * (HUTS - 10)), 5 + int(gen.cell_random(square, 940 + i) * (HUTS - 10)))
			if _hut_fits(gen, c):
				out = c
				break
	if _huts.size() > 8192:
		_huts.clear()
	_huts[square] = out
	return out


func _hut_fits(gen: WorldGenerator, c: Vector2i) -> bool:
	if gen.biome_at(c) != WorldGenerator.Biome.SWAMP or _in_place(gen, c) or gen.town != null and gen.town.clearing.grow(6).has_point(c):
		return false
	for y in range(-2, 3):
		for x in range(-2, 4):
			if gen.natural_tile(c + Vector2i(x, y)) not in [WorldGenerator.Tile.GRASS, WorldGenerator.Tile.TALL_GRASS, WorldGenerator.Tile.TREE]:
				return false
	return true


## Does a bog hut stand on this cell? Its house is three cells by three, its porch one more towards +x.
func is_hut(cell: Vector2i) -> bool:
	var h := hut_of(Vector2i((Vector2(cell) / HUTS).floor()))
	return h != NO_HUT and cell.x >= h.x - 1 and cell.x <= h.x + 2 and absi(cell.y - h.y) <= 1


func hut_within(cell: Vector2i, far: float) -> bool:
	var i := Vector2i((Vector2(cell) / HUTS).floor())
	for y in range(-1, 2):
		for x in range(-1, 2):
			var h := hut_of(i + Vector2i(x, y))
			if h != NO_HUT and Vector2(cell - h).length() < far:
				return true
	return false


## The ledges that may reach a place.
func ledges_near(p: Vector2) -> Array[Ledge]:
	var out: Array[Ledge] = []
	var q := p / SQUARE
	var i := Vector2i(q.floor())
	var f := q - q.floor()
	var ox := -1 if f.x < 0.5 else 1
	var oy := -1 if f.y < 0.5 else 1
	for sq: Vector2i in [i, i + Vector2i(ox, 0), i + Vector2i(0, oy), i + Vector2i(ox, oy)]:
		var l := ledge_of(sq)
		if l != null:
			out.append(l)
	return out


## The ledge of a square of SQUARE cells, null where there is none: only on a slope, well up the hill.
func ledge_of(square: Vector2i) -> Ledge:
	if _ledges.has(square):
		return _ledges[square]
	var gen: WorldGenerator = _gen.get_ref()
	var l: Ledge = null
	if gen.cell_random(square, 901) < float(data().ledges.chance):
		var at := (Vector2(square) + Vector2(0.3 + 0.4 * gen.cell_random(square, 902), 0.3 + 0.4 * gen.cell_random(square, 903))) * SQUARE
		var h := slope(at)
		var rise := Vector2(slope(at + Vector2(1.5, 0)) - slope(at - Vector2(1.5, 0)), slope(at + Vector2(0, 1.5)) - slope(at - Vector2(0, 1.5))) / 3.0
		if h > 0.8 and rise.length() > 0.07 and not (gen.ponds != null and gen.ponds.is_near(Vector2i(at.round()), 9)):
			l = Ledge.new()
			l.at = at
			l.up = rise.normalized()
			var size := gen.cell_random(square, 904)
			l.half = lerpf(2.4, 4.6, size)
			l.lift = lerpf(0.9, float(data().ledges.most), size)
			l.bend = lerpf(-0.03, 0.05, gen.cell_random(square, 905))
			l.dice = int(gen.cell_random(square, 906) * 100000.0)
	if _ledges.size() > 20000:
		_ledges.clear()
	_ledges[square] = l
	return l


## The hills without their ledges.
func slope(p: Vector2) -> float:
	var h := _slope_at(p)
	if not bare:
		var gen: WorldGenerator = _gen.get_ref()
		if gen.ponds != null and gen.ponds.brooks != null:
			h = gen.ponds.brooks.carve(p, h)
	return h


func _slope_at(p: Vector2) -> float:
	var q := p / GRID
	var i := Vector2i(q.floor())
	var f := q - q.floor()
	f = f * f * (Vector2(3, 3) - 2.0 * f)
	var most := lerpf(lerpf(_most_at(i), _most_at(i + Vector2i(1, 0)), f.x), lerpf(_most_at(i + Vector2i(0, 1)), _most_at(i + Vector2i.ONE), f.x), f.y)
	if most <= 0.001:
		return 0.0
	var n := clampf(_hill.get_noise_2dv(p) * 0.62 + 0.5, 0.0, 1.0)
	return most * n * n * (3.0 - 2.0 * n)


func _most_at(node: Vector2i) -> float:
	var known: Variant = _most.get(node)
	if known != null:
		return known
	var gen: WorldGenerator = _gen.get_ref()
	var h := 0.0
	var free := _flat + _slope
	for k in _near:  # (the nearest first)
		if _level_at(gen, node + Vector2i(k.x, k.y)):
			free = k.z / 16.0
			break
	if free > _flat:
		var c := node * GRID
		h = _swamp if gen.biome_at(c) == WorldGenerator.Biome.SWAMP else _meadow * (1.0 - _regions * clampf(_calm.get_noise_2dv(c) + 0.45, 0.0, 1.0))
		if gen.mountains != null:
			h += _add * smoothstep(gen.mountains.threshold - _from, gen.mountains.threshold, gen.mountains.field(c.x, c.y))
		h *= smoothstep(_flat, _flat + _slope, free)
	if _most.size() >= NODES_MAX:
		_most.clear()
		_level.clear()
	_most[node] = h
	return h


## The hero has bought land: it and what lies round it is measured anew, level now (_level_at).
func forget() -> void:
	_level.clear()
	_most.clear()
	_ledges.clear()


## Does a town, a village or another place lie here? By the plans alone: asking PoiManager.poi_at would lay out a whole far city.
static func _in_place(gen: WorldGenerator, c: Vector2i) -> bool:
	if gen.sites != null and not (gen.sites.city_plan_at(c).is_empty() and gen.sites.town_plan_at(c).is_empty()):
		return true
	if gen.pois == null:
		return false
	return not gen.pois.place_at(c).is_empty()


## Must the land round this node stay level: a town, a place, water, the desert (which has its dunes)?
func _level_at(gen: WorldGenerator, node: Vector2i) -> bool:
	var known: Variant = _level.get(node)
	if known != null:
		return known
	var c := node * GRID
	var out := gen.biome_at(c) == WorldGenerator.Biome.DESERT
	if not out:
		out = gen.town != null and gen.town.clearing.grow(4).has_point(c) or gen.hero_lot.has_area() and gen.hero_lot.grow(4).has_point(c)
	if not out:
		out = _in_place(gen, c)
	if not out:
		for o: Vector2i in [Vector2i(-1, -1), Vector2i(1, -1), Vector2i(-1, 1), Vector2i(1, 1)]:
			if gen.raw_wet(c + o) or gen.ponds != null and gen.ponds.pond_at(c + o) != null:
				out = true
				break
	_level[node] = out
	return out


## How much slower somebody goes who climbs from one cell to the next (1 on the level and downhill).
func pace(a: Vector2i, b: Vector2i) -> float:
	var up := (height(b) - height(a)) / Vector2(b - a).length()
	return maxf(0.5, 1.0 / (1.0 + maxf(0.0, up) * float(data().uphill)))  # (never slower than half, also past the end of a ledge)
