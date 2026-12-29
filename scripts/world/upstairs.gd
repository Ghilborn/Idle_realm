class_name Upstairs
extends RefCounted
## The upper floors of buildings with more than one storey (the Mages' Guild, two-storey
## houses, the hero's Villa, Tower or Keep). Roadmap B4: kept as the space the floors live in (and
## for the hero's house); a settlement building's upper floor is its InteriorLayout's (rooms,
## furniture, stairs: Interiors.upper_tile, InteriorView, from_layout), walked up its real flight. Each floor is a room the size of the building's
## ground-floor interior, walled round, in its own space far off the map (like dungeon levels,
## but at x < UP_X): floor f of a building is its ground plan shifted by (BASE_X, f x STRIDE).
## Stairs join the floors: floor f's stairs up stand in one back corner of the room, the next
## floor's in the other, so each flight arrives beside the stairs it came up.
##
## Buildings are found where they stand (the home city, villages, the hero's house), so nothing
## needs registering except the hero's house (add_house).

const BASE_X := -150_000
const UP_X := -100_000  # anything west of this is upstairs
const STRIDE := 20_000  # floor f sits f x STRIDE cells south of the ground plan

var _gen_ref: WeakRef
var _houses: Array[Dictionary] = []  # building infos of the hero's house(s)
var _cache: Dictionary = {}  # world cell -> building info (or {})


func _init(generator: WorldGenerator) -> void:
	_gen_ref = weakref(generator)


func _g() -> WorldGenerator:
	return _gen_ref.get_ref()


static func is_upstairs(cell: Vector2i) -> bool:
	return cell.x < UP_X


## The cell on floor `f` (0 = the ground, the real map) above world cell `w`.
static func on_floor(w: Vector2i, f: int) -> Vector2i:
	return w if f <= 0 else w + Vector2i(BASE_X, STRIDE * f)


## {world: the cell on the ground plan, floor: f} for any cell (floor 0 on the map).
static func locate(cell: Vector2i) -> Dictionary:
	if not is_upstairs(cell):
		return {"world": cell, "floor": 0}
	var f := floori(float(cell.y + STRIDE / 2) / STRIDE)
	return {"world": Vector2i(cell.x - BASE_X, cell.y - STRIDE * f), "floor": f}


## The hero's house (its building info), so its upper floors exist; replaces any older one.
func add_house(info: Dictionary) -> void:
	_houses = [info]
	_cache.clear()
	if _g() != null and _g().interiors != null:
		_g().interiors.home_walls(info)


## The ground plan of the hero's house (no area: none).
func hero_house() -> Rect2i:
	return Rect2i() if _houses.is_empty() else _houses[0].rect


## The building with interior whose footprint holds world cell `w`, or {}.
func building_at(w: Vector2i) -> Dictionary:
	if _cache.has(w):
		return _cache[w]
	var found := {}
	for h in _houses:
		if (h["rect"] as Rect2i).has_point(w):
			found = h
	var gen := _g()
	if found.is_empty() and gen != null:
		var t: SettlementTown = gen.town if gen.town.contains(w) else null
		if t == null:
			var p := gen.pois.poi_at(w)
			if not p.is_empty() and p.get("town") != null:
				t = p["town"]
		if t != null:
			var b := t.building_at(w)
			if b.has("interior"):
				found = b
	if _cache.size() > 4000:
		_cache.clear()
	_cache[w] = found
	return found


static func floors(b: Dictionary) -> int:
	if not b.has("interior"):
		return 1
	var n := int(b.get("stories", 1))
	if n < 2 and Interiors.handles(b) and int(b.get("box_stories", 1)) >= 2 and not Interiors.flight_of(b).is_empty():
		n = 2  # a settlement building whose layout has an upper floor (roadmap 14.4)
	return n


## The stairs leading up from floor `f` of building `b`, as a ground-plan (world) cell:
## alternating back corners of the room.
## Settlement buildings with a laid-out flight (roadmap 14.4): its top step, walked up from the
## ground floor.
static func stairs(b: Dictionary, f: int) -> Vector2i:
	if f == 0 and Interiors.handles(b):
		var fl := Interiors.flight_of(b)
		if not fl.is_empty():
			return (fl["cells"] as Array).back()
	var inner: Rect2i = b["interior"]
	return inner.position if f % 2 == 0 else Vector2i(inner.end.x - 1, inner.position.y)


## Where someone coming up (or down) a flight to floor `f` steps off: beside its foot.
static func landing(b: Dictionary, f_from: int) -> Vector2i:
	if f_from == 0 and Interiors.handles(b):
		var fl := Interiors.flight_of(b)
		if not fl.is_empty():
			return fl["landing"]  # beside the opening above the top step
	return stairs(b, f_from) + Vector2i(0, 1)


## Where someone coming down the flight from floor `f_to + 1` arrives on floor `f_to`: on the top
## step of a laid-out flight (then walks down it), else beside the stairs.
static func arrive_down(b: Dictionary, f_to: int) -> Vector2i:
	if f_to == 0 and Interiors.handles(b) and not Interiors.flight_of(b).is_empty():
		return stairs(b, 0)
	return landing(b, f_to)


func tile_at(cell: Vector2i) -> int:
	var at := locate(cell)
	var w: Vector2i = at["world"]
	var b := building_at(w)
	if b.is_empty() or int(at["floor"]) >= floors(b):
		return WorldGenerator.Tile.VOID
	if Interiors.handles(b):
		var t := Interiors.upper_tile(b, int(at["floor"]), w)  # rooms and furniture of the layout (B4)
		if t >= 0:
			return t
	if (b["interior"] as Rect2i).has_point(w):
		return WorldGenerator.Tile.FLOOR
	return WorldGenerator.Tile.WALL if (b["rect"] as Rect2i).has_point(w) else WorldGenerator.Tile.VOID


## "world" on the map, or which building floor a cell is on.
func space_key(cell: Vector2i) -> String:
	if not is_upstairs(cell):
		return "world"
	var at := locate(cell)
	var b := building_at(at["world"])
	return "up:%s:%d" % [b.get("rect", Rect2i()), int(at["floor"])]


## The next flight of stairs on the way from `from` to `to` (either may be upstairs):
## {portal: cell to walk to, arrive: cell you come out at}, or {} if no stairs are needed.
func next_portal(from: Vector2i, to: Vector2i) -> Dictionary:
	if not is_upstairs(from) and not is_upstairs(to):
		return {}
	var here := locate(from)
	var there := locate(to)
	var f := int(here["floor"])
	var b_here := building_at(here["world"]) if f > 0 else {}
	var b_there := building_at(there["world"]) if int(there["floor"]) > 0 else {}
	var same: bool = not b_here.is_empty() and not b_there.is_empty() and b_here["rect"] == b_there["rect"]
	if f > 0 and (not same or int(there["floor"]) < f):
		# Down a flight (out of this building, or to a lower floor of it).
		var down := stairs(b_here, f - 1)
		return {"portal": on_floor(down, f), "arrive": on_floor(arrive_down(b_here, f - 1), f - 1)}
	if f > 0 and same and int(there["floor"]) > f:
		var up := stairs(b_here, f)
		return {"portal": on_floor(up, f), "arrive": on_floor(landing(b_here, f), f + 1)}
	if f == 0 and not b_there.is_empty():
		# On the ground: in through the door and up the first flight.
		var first := stairs(b_there, 0)
		return {"portal": first, "arrive": on_floor(landing(b_there, 0), 1)}
	return {}


## True when floor `f` of `b` comes from its InteriorLayout (a settlement building, B4): rooms,
## furniture (drawn by InteriorView) and the stairs of the layout.
static func from_layout(b: Dictionary, f: int) -> bool:
	if f <= 0 or not Interiors.handles(b):
		return false
	var lay := Interiors.layout_of(b)
	return not lay.is_empty() and f < (lay["floors"] as Array).size()


## Furniture for an upper floor of a building: [{cell (on that floor), kind}] (none for a floor laid
## out by InteriorLayout: InteriorView draws its kit furniture).
static func props_for(b: Dictionary, f: int) -> Array:
	var out: Array = []
	if from_layout(b, f):
		return out
	var inner: Rect2i = b["interior"]
	if f < floors(b) - 1:
		out.append({"cell": on_floor(stairs(b, f), f), "kind": "stairs"})
	out.append({"cell": on_floor(stairs(b, f - 1), f), "kind": "stairs_down"})
	if b.has("floor_props"):  # a baked design brings its own furniture for each floor
		for p: Dictionary in b["floor_props"]:
			if int(p["floor"]) == f:
				out.append({"cell": on_floor(p["world"], f), "kind": String(p["kind"])})
		return out
	var kinds: Array = {
		"mages_guild": ["bookshelf", "bookshelf", "orb", "table", "candles"],
		"house": ["bed", "chest", "rug"],
	}.get(String(b.get("id", "")), ["bed", "table", "chest"])
	var used := {stairs(b, f): true, stairs(b, f - 1): true, landing(b, f): true, landing(b, f - 1): true}
	var spots: Array[Vector2i] = []
	for y in range(inner.position.y, inner.end.y):
		for x in range(inner.position.x, inner.end.x):
			var c := Vector2i(x, y)
			if not used.has(c) and (y == inner.position.y or x == inner.position.x or x == inner.end.x - 1):
				spots.append(c)
	for i in mini(kinds.size(), spots.size()):
		out.append({"cell": on_floor(spots[i], f), "kind": String(kinds[i])})
	return out


## Where to settle on an upper floor: the middle of the room on floor `f` (a laid-out floor: the
## free floor cell nearest the middle, off the stair opening and its landing).
static func room_spot(b: Dictionary, f: int) -> Vector2i:
	var inner: Rect2i = b["interior"]
	var mid := inner.position + inner.size / 2
	if from_layout(b, f):
		var fl: Dictionary = Interiors.layout_of(b)["floors"][f]
		var landing := landing(b, f - 1)
		var best := Vector2i(-99999, -99999)
		var best_d := 1 << 30
		for rm: Dictionary in fl["rooms"]:
			for c: Vector2i in rm["cells"]:
				var d := (c - mid).length_squared()
				if d < best_d and c != landing and Interiors.upper_tile(b, f, c) == WorldGenerator.Tile.FLOOR:
					best = c
					best_d = d
		if best_d < (1 << 30):
			return on_floor(best, f)
	return on_floor(mid, f)
