class_name Heights
extends RefCounted
## Height levels 0-3 (design §6.1a, roadmap 14.2): the rules and the packing, no state.
##
## Each world cell has one "relief" byte, served by WorldGenerator.relief_at() from a
## HeightProvider (none set: every cell is 0, flat, as the world has always been):
##   bits 0-1  height level 0-3
##   bits 2-3  connector kind (Connector: none, ramp, stairs)
##   bits 4-5  connector direction (index into DIRS): the neighbour the connector joins
##             this cell to, one level up or down.
## So a relief byte of 0 is plain level-0 ground, and anything below 4 has no connector.
##
## Movement (edge_open): a step between two cells is open when they are at the same level
## (a diagonal step also needs both corner cells at that level, so nobody cuts a cliff's
## corner), or when they are orthogonal neighbours one level apart and one of them is a
## ramp or stairs whose direction points at the other. Everything else is a cliff.

enum Connector { NONE, RAMP, STAIRS }

const DIRS: Array[Vector2i] = [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]
const DIR_KEYS := ["+x", "-x", "+y", "-y"]
const MAX_LEVEL := 3
const PATH := "res://data/heights.json"

static var _data: Dictionary = {}


static func data() -> Dictionary:
	if _data.is_empty():
		_data = GameData.load_json(PATH)
	return _data


## Screen pixels a cell is raised per level.
static func level_px() -> float:
	return GameData.num(data(), "level_px", 32.0)


## Raised ground, faces, ramps and stairs Y-sort this many pixels before their cell centre.
static func sort_bias() -> int:
	return int(data().get("sort_bias_px", 15))


static func pack(level: int, kind: int = Connector.NONE, dir: int = 0) -> int:
	if kind == Connector.NONE:
		dir = 0
	return clampi(level, 0, MAX_LEVEL) | (kind << 2) | (dir << 4)


static func level_of(r: int) -> int:
	return r & 3


static func kind_of(r: int) -> int:
	return (r >> 2) & 3


static func dir_index_of(r: int) -> int:
	return (r >> 4) & 3


static func dir_of(r: int) -> Vector2i:
	return DIRS[(r >> 4) & 3]


## Index of an orthogonal unit step in DIRS (-1 for anything else). Opposite = index ^ 1.
static func dir_index(d: Vector2i) -> int:
	return DIRS.find(d)


static func dir_from_key(key: String) -> int:
	return maxi(0, DIR_KEYS.find(key))


## The movement rule on relief bytes: `ra` at the start, `rb` at the end of a step `d`
## (a unit step, possibly diagonal); `rc1` and `rc2` are the two corner cells a diagonal
## step passes between (ignored for orthogonal steps).
static func edge_open(ra: int, rb: int, d: Vector2i, rc1: int, rc2: int) -> bool:
	var la := ra & 3
	var lb := rb & 3
	if d.x != 0 and d.y != 0:
		return la == lb and (rc1 & 3) == la and (rc2 & 3) == la
	if la == lb:
		return true
	if absi(la - lb) != 1:
		return false
	var di := DIRS.find(d)
	if ((ra >> 2) & 3) != 0 and ((ra >> 4) & 3) == di:
		return true
	return ((rb >> 2) & 3) != 0 and ((rb >> 4) & 3) == (di ^ 1)


## Path-cost multiplier of an open step between two relief bytes (1 on the level; ramp or
## stairs cost when it climbs or descends).
static func step_cost(ra: int, rb: int) -> float:
	if (ra & 3) == (rb & 3):
		return 1.0
	if kind_of(ra) == Connector.STAIRS or kind_of(rb) == Connector.STAIRS:
		return GameData.num(data(), "stairs_cost", 1.7)
	return GameData.num(data(), "ramp_cost", 1.4)


## Heights of a cell's four diamond corners [N, E, S, W] in levels: all its level, except
## that a ramp or stairs lifts (or drops) the two corners on its joined edge to its
## neighbour's level, so it slopes between the two.
static func corner_levels(r: int, joined_level: int) -> PackedFloat32Array:
	var l := float(r & 3)
	var c := PackedFloat32Array([l, l, l, l])
	if ((r >> 2) & 3) != 0:
		var o := float(joined_level)
		var edge: Array = EDGE_CORNERS[(r >> 4) & 3]
		c[int(edge[0])] = o
		c[int(edge[1])] = o
	return c


## The two corners [N=0, E=1, S=2, W=3] on each edge, in DIRS order (+x, -x, +y, -y).
const EDGE_CORNERS := [[1, 2], [3, 0], [2, 3], [0, 1]]
