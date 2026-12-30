class_name SetCatalogue
extends RefCounted
## Which finished buildings (sets) there are, and what the simulation needs to know of them
## (docs/plans/world_rebuild/GUIDE.md 3.4, 5.1). Pure data from data/world3d/sets/*.json: no meshes, no pictures (those are
## SetLibrary's). Ask has(type) first for every building: a type without a set keeps its InteriorLayout and is built from the
## kit. Adding a set's file is all it takes to move a type from the kit to a finished building.
##
## A building stands as a set when its dictionary carries `set` (the id) and `door_side`; Interiors.layout_of then asks
## layout_of here, which answers in the exact words of InteriorLayout.generate. Three spaces:
##   set       the json's cells: (0, 0) in the north-west corner, y growing towards the street
##   building  the same after the turn for the street's side (E and W: x and y changed over); size = rect_for
##   world     building + rect.position
## Sides are S, E, N, W here; a building's door_side is "+y", "+x", "-y", "-x". Both are understood.

const FOLDER := "res://data/world3d/sets/"
const DOOR_SIDES := {"S": "+y", "E": "+x", "N": "-y", "W": "-x"}
const SIDES: Array[String] = ["S", "E", "N", "W"]
const TURNED := {"N": "W", "W": "N", "S": "E", "E": "S"}
const SETTLEMENTS := "res://data/settlements.json"

static var _lock := Mutex.new()  # a city is laid out on a worker thread
static var _sets := {}  # id -> its json, in the order of the names
const PLACEMENT := "res://data/world3d/placement.json"
static var _placement := {}
static var _in_towns := -1
static var _open_late := {}  # type -> true: its door does not lock at night


# --- which sets there are ----------------------------------------------------------------------

## Reads every set once.
static func _all() -> Dictionary:
	_lock.lock()
	if _sets.is_empty():
		var files := Array(DirAccess.get_files_at(FOLDER))
		files.sort()
		for f: String in files:
			if not f.ends_with(".json"):
				continue
			var d: Variant = JSON.parse_string(FileAccess.get_file_as_string(FOLDER + f))
			if d is Dictionary and (d as Dictionary).has("front"):
				_sets[f.get_basename()] = d
			else:
				push_error("no set in " + f)
		var types: Dictionary = GameData.load_json(SETTLEMENTS).get("building_types", {})
		for t: String in types:
			if bool((types[t] as Dictionary).get("open_at_night", false)):
				_open_late[t] = true
	_lock.unlock()
	return _sets


## The json of a set, {} for an unknown one. Not to be changed.
static func info(id: String) -> Dictionary:
	return _all().get(id, {})


static func ids() -> Array:
	return _all().keys()


## The sets for a building type, by name.
static func ids_for(type: String) -> Array[String]:
	var out: Array[String] = []
	var all := _all()
	for id: String in all:
		if type in (all[id]["types"] as Array) and (samples() or not bool(all[id].get("waits", false))):
			out.append(id)
	return out


## A drawn plan ("kit": true in its json, tools/world3d/plans): the rooms of a set, the house and its things from the kit (KitHouse).
static func from_kit(id: String) -> bool:
	return bool(info(id).get("kit", false))


## A set with "waits": true in its json is a sample that waits for the owner's yes: no town takes it. --samples=1 lets them stand.
static func samples() -> bool:
	return "--samples=1" in OS.get_cmdline_user_args()


## Is there a finished building for this type? If not, it comes from the kit.
static func has(type: String) -> bool:
	return not ids_for(type).is_empty()


## The smallest set for a type (by ground covered), as frontage along the street x depth. ZERO: it has none.
static func min_footprint(type: String) -> Vector2i:
	var best := Vector2i.ZERO
	for id in ids_for(type):
		var s := _size(id)
		if best == Vector2i.ZERO or s.x * s.y < best.x * best.y:
			best = s
	return best


## Can the set stand with its door on that side? (N and W need a back plan; the test room has none.)
static func fits_side(id: String, side: String) -> bool:
	return _side(side) != "" and info(id).has(plan_of(side))


# --- turning ----------------------------------------------------------------------------------------

static func plan_of(side: String) -> String:
	return "front" if _side(side) in ["S", "E"] else "back"


static func swapped(side: String) -> bool:
	return _side(side) in ["E", "W"]


## "S" from "S" or "+y", and so on; "" for anything else.
static func _side(side: String) -> String:
	return side if side in SIDES else String(DOOR_SIDES.find_key(side) if side in DOOR_SIDES.values() else "")


static func _size(id: String) -> Vector2i:
	return _v(info(id).get("size", [0, 0]))


static func _v(a: Array) -> Vector2i:
	return Vector2i(int(a[0]), int(a[1]))


static func _turn(c: Vector2i, swap: bool) -> Vector2i:
	return Vector2i(c.y, c.x) if swap else c


## The size of its rect with the street on that side.
static func rect_for(id: String, side: String) -> Vector2i:
	return _turn(_size(id), swapped(side))


## A cell of the set's json -> the cell in the world, for the set standing on `rect`; and back.
static func to_world(_id: String, side: String, rect: Rect2i, local: Vector2i) -> Vector2i:
	return rect.position + _turn(local, swapped(side))


static func to_set(_id: String, side: String, rect: Rect2i, cell: Vector2i) -> Vector2i:
	return _turn(cell - rect.position, swapped(side))


## Where a piece that faces `facing` in the json faces in the world.
static func side_of_piece(side: String, facing: String) -> String:
	return String(TURNED[facing]) if swapped(side) else facing


# --- the ground plan ----------------------------------------------------------------------------------

## The value of the plan if it has one of its own, else what both plans share.
static func _of_plan(id: String, side: String, key: String) -> Variant:
	var d := info(id)
	return (d[plan_of(side)] as Dictionary).get(key, d.get(key))


static func _at(rows: Array, c: Vector2i) -> String:
	if c.y < 0 or c.y >= rows.size() or c.x < 0 or c.x >= String(rows[c.y]).length():
		return " "
	return String(rows[c.y])[c.x]


## The floor cells of a storey, in building cells, row by row. Ground floor: every `.`, the street door's cell among them.
## An upper floor without walls of its own (`solid`) is open from outer wall to outer wall.
static func _floor_cells(id: String, side: String, level: int) -> Array[Vector2i]:
	var swap := swapped(side)
	var rows: Array = _of_plan(id, side, "solid")
	var floors: Array = _of_plan(id, side, "floors")
	var own: bool = level > 0 and (floors[level] as Dictionary).has("solid")
	if own:
		rows = floors[level]["solid"]
	var out: Array[Vector2i] = []
	var size := rect_for(id, side)
	for y in size.y:
		for x in size.x:
			var c := _turn(Vector2i(x, y), swap)
			var open := _at(rows, c) == "."
			if level > 0 and not own:
				open = true
				for dy in [-1, 0, 1]:
					for dx in [-1, 0, 1]:
						open = open and _at(rows, c + Vector2i(dx, dy)) != " "
			if open:
				out.append(Vector2i(x, y))
	return out


## Rectangles that cover exactly these cells, none twice (`cells` row by row).
static func _rects(cells: Array[Vector2i], off: Vector2i) -> Array[Rect2i]:
	var left := {}
	for c in cells:
		left[c] = true
	var out: Array[Rect2i] = []
	for c in cells:
		if not left.has(c):
			continue
		var w := 1
		while left.has(c + Vector2i(w, 0)):
			w += 1
		var h := 1
		while range(w).all(func(x: int) -> bool: return left.has(c + Vector2i(x, h))):
			h += 1
		for y in h:
			for x in w:
				left.erase(c + Vector2i(x, y))
		out.append(Rect2i(c + off, Vector2i(w, h)))
	return out


# --- layout version 9: made for its buildings (S3-02) ------------------------------------------------

static func placement() -> Dictionary:
	_lock.lock()
	if _placement.is_empty():
		_placement = GameData.load_json(PLACEMENT)
	_lock.unlock()
	return _placement


## The sets for this type that may stand with their door on that side, the best first: `used` holds [id, centre] of what stands already; a set that
## is near by comes later. `roll` (0 to 1) turns the list. `biome`: the land's name ("desert"); a set with "biomes" wants to be in one of them.
static func choices(type: String, side: String, at: Vector2i, used: Array, roll: float, biome := "") -> Array[String]:
	var near := float(placement().near)
	var fresh: Array[String] = []
	var again: Array[String] = []
	var fit: Array[String] = ids_for(type).filter(func(id: String) -> bool:
		var land: Array = info(id).get("biomes", [])
		return fits_side(id, side) and (land.is_empty() or biome in land))
	for i in fit.size():
		var id := fit[(i + int(roll * fit.size())) % fit.size()]
		(again if used.any(func(u: Array) -> bool: return u[0] == id and Vector2(u[1]).distance_to(Vector2(at)) < near) else fresh).append(id)
	return fresh + again


## What a building wears where it stands: {"skin", "dress"} for a set, {"style"} for the kit where placement.json has something to say.
## `places`: the names to try, in order. `rolls`: two dice from 0 to 1.
static func dress_for(id: String, places: Array, rolls: Vector2) -> Dictionary:
	var out := {}
	if from_kit(id) and info(id).has("style") and not (info(id).style == "timber" and places.has("desert")):  # (a barn is of logs everywhere, but no timber frames in the desert)
		out["style"] = info(id).style
		return out
	if id == "" or from_kit(id):
		var styles := _first(placement().styles, places)
		if not styles.is_empty():
			out["style"] = _drawn(styles, rolls.x)
		return out
	var skins: Dictionary = _first(placement().skins, places).duplicate()
	for s: String in skins.keys():
		if not (info(id).get("skins", {}) as Dictionary).has(s):
			skins.erase(s)
	out["skin"] = _drawn(skins, rolls.x) if not skins.is_empty() else ("stone" if places.has("desert") and (info(id).get("skins", {}) as Dictionary).has("stone") else "plaster")
	var dress := _drawn(_first(placement().dress, places), rolls.y)
	out["dress"] = dress if dress in info(id).get("dress", []) else "common"
	return out


static func _first(all: Dictionary, places: Array) -> Dictionary:
	for p: String in places + ["else"]:
		if all.has(p):
			return all[p]
	return {}


static func _drawn(shares: Dictionary, roll: float) -> String:
	var sum := 0.0
	for s: String in shares:
		sum += float(shares[s])
	for s: String in shares:
		roll -= float(shares[s]) / sum
		if roll < 0.0:
			return s
	return String(shares.keys().back()) if not shares.is_empty() else ""


## The door of a set standing on `rect`, and the way out of it, in the world.
static func door_at(id: String, side: String, rect: Rect2i) -> Vector2i:
	return to_world(id, _side(side), rect, _v(info(id)[plan_of(side)]["door"]))


# --- in the towns of today ------------------------------------------------------------------------------------

## Do finished buildings stand in the towns? Only with the new 3D view (it draws nothing of them in 2D), and the same for the whole
## run of the game. Layouts as they are (version 8) already keep lots of 16 to 18 by 11 to 12 cells for taverns. (Lots made for sets
## come with stage 3: S3-01, S3-02.)
static func in_towns() -> bool:
	if _in_towns < 0:
		_in_towns = int(World3DView.wanted())
	return _in_towns == 1


## For tests: 1, 0, or -1 = ask again.
static func put_in_towns(how: int) -> void:
	_in_towns = how


## Gives each building of a type with a set that set, where it fits: its front stays on the street, its door on a street cell, and
## what it takes besides its own lot is free ground on the same level (or one row of a side street) with a free cell round it. Else it stays with the kit.
static func place_in(layout: SettlementLayout) -> void:
	if BuildingShape.layout_version >= SettlementLayout.NEW_LOTS:
		return  # (they have been given their sets when their lots were made)
	for b: Dictionary in layout.buildings:
		if b.has("set") or bool(b.get("landmark", false)):
			continue
		for id in ids_for(String(b.type)):
			if int(info(id).get("since", 8)) <= BuildingShape.layout_version and fits_side(id, String(b.facing)) and _put_on_lot(layout, b, id):  # ("since": 9 in a set's json keeps it out of today's towns)
				break


static func _put_on_lot(layout: SettlementLayout, b: Dictionary, id: String) -> bool:
	var side := String(b.facing)
	var old: Rect2i = b.rect
	var size := rect_for(id, side)
	var own := int(layout.occupant[layout.idx(old.position)])
	var level := int(layout.height[layout.idx(b.door)])
	var plan: Dictionary = info(id)[plan_of(side)]
	var door := _turn(_v(plan["door"]), swapped(side))
	var out := door - _turn(_v(plan["inside"]), swapped(side))
	var along := Vector2i(absi(out.y), absi(out.x))
	var at := old.position
	if out.x > 0 or out.y > 0:  # the front line stays where it is
		at -= (size - old.size) * out
	var best := Rect2i()
	var near := 1 << 30
	for slide in range(-size.x - size.y, size.x + size.y + 1):
		var r := Rect2i(at + along * slide, size)
		var far := absi(((r.position + door - (b.door as Vector2i)) * along).x + ((r.position + door - (b.door as Vector2i)) * along).y)
		if far < near and r.intersects(old) and _is_free(layout, r, own, level) and _opens(layout, r.position + door + out, level):
			best = r
			near = far
	if not best.has_area():
		return false
	for c in _cells_of(old):
		if layout.occupant[layout.idx(c)] == own:
			layout.kind[layout.idx(c)] = SettlementLayout.Kind.YARD
			layout.occupant[layout.idx(c)] = 0
	for c in _cells_of(best):
		layout.kind[layout.idx(c)] = SettlementLayout.Kind.BUILDING
		layout.occupant[layout.idx(c)] = own
	for k: String in ["shape", "parts", "notches", "yard"]:
		b.erase(k)
	for o: Dictionary in layout.buildings:  # (what others have standing in their yards)
		if o.has("yard"):
			o["yard"] = (o["yard"] as Array).filter(func(c: Vector2i) -> bool: return not best.grow(1).has_point(c))
	b["rect"] = best
	b["door"] = best.position + door
	b["stories"] = int(info(id).get("stories", 1))
	b["set"] = id
	return true


static func _cells_of(r: Rect2i) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			out.append(Vector2i(x, y))
	return out


static func _is_free(layout: SettlementLayout, r: Rect2i, own: int, level: int) -> bool:
	const OPEN: Array[int] = [SettlementLayout.Kind.YARD, SettlementLayout.Kind.GRASS, SettlementLayout.Kind.GARDEN, SettlementLayout.Kind.MUD]
	for c in _cells_of(r.grow(1)):
		if not layout.has(c):
			return false
		var i := layout.idx(c)
		if layout.occupant[i] != 0 and layout.occupant[i] != own:
			return false
		if r.has_point(c) and layout.occupant[i] != own and (layout.height[i] != level or not (layout.kind[i] in OPEN or _spares(layout, r, c))):
			return false
	return true


## A row of cells at the edge of a side street may go, where two are left to walk on.
static func _spares(layout: SettlementLayout, r: Rect2i, c: Vector2i) -> bool:
	if int(layout.kind[layout.idx(c)]) != SettlementLayout.Kind.SIDE:
		return false
	for d: Vector2i in SettlementLayout.DIRS:
		var left := 0
		for k in [1, 2]:
			var o: Vector2i = c + d * k
			left += int(not r.has_point(o) and layout.has(o) and SettlementLayout.is_street_kind(int(layout.kind[layout.idx(o)])))
		if left == 2:
			return true
	return false


static func _opens(layout: SettlementLayout, c: Vector2i, level: int) -> bool:
	if not layout.has(c) or int(layout.height[layout.idx(c)]) != level:
		return false
	var k := int(layout.kind[layout.idx(c)])
	return SettlementLayout.is_street_kind(k) or k == SettlementLayout.Kind.PORCH


# --- a building that stands as a set --------------------------------------------------------------------

## The dictionary of a settlement building for this set, its north-west corner at `at`: every key that SettlementTown gives its
## own buildings. `type`: for a set that serves several types; else its first. {} when it cannot stand that way round.
static func building_dict(id: String, side: String, at: Vector2i, sid: int, district: String, type := "") -> Dictionary:
	if not fits_side(id, side):
		push_error("the set '%s' has no plan for side '%s'" % [id, side])
		return {}
	var d := info(id)
	var s := _side(side)
	var plan: Dictionary = d[plan_of(s)]
	var rect := Rect2i(at, rect_for(id, s))
	var door := to_world(id, s, rect, _v(plan["door"]))
	var inside := to_world(id, s, rect, _v(plan["inside"]))
	if type == "":
		type = String((d["types"] as Array)[0])
	var b := {
		"id": type, "type": type, "sid": sid, "name": "House" if type in ["house", "shack", "villa", "manor", "farmhouse"] else type.capitalize(),
		"label": "", "sign": "",
		"rect": rect, "door": door, "door_front": door * 2 - inside, "door_side": DOOR_SIDES[s], "inside": inside,
		"interior": rect.grow(-1), "inner_parts": _rects(_floor_cells(id, s, 0), at),
		"stories": 1, "box_stories": int(d.get("stories", 1)),  # (as in a town: Upstairs counts the floors from the stairs)
		"district": district, "landmark": false, "open_at_night": _open_late.has(type), "level": 0, "placeholder": true,
		"set": id, "side": s, "vseed": 0,
	}
	if from_kit(id) and d.has("style"):
		b["style"] = d.style
	# An outline with notches or a yard: the parts that are building, and the rest.
	var rows: Array = _of_plan(id, s, "solid")
	var built: Array[Vector2i] = []
	var bare: Array[Vector2i] = []
	for y in rect.size.y:
		for x in rect.size.x:
			(bare if _at(rows, _turn(Vector2i(x, y), swapped(s))) == " " else built).append(Vector2i(x, y))
	if not bare.is_empty():
		b["shape"] = "set"
		b["parts"] = _rects(built, at)
		b["notches"] = _rects(bare, at)
	return b


## The inside of a building that carries `set` and `door_side`, as InteriorLayout.generate would answer: the same keys and kinds of
## value, in world cells. {} when there is no such set or plan. Interiors.layout_of keeps the answers.
static func layout_of(b: Dictionary) -> Dictionary:
	var id := String(b.get("set", ""))
	var side := _side(String(b.get("door_side", "+y")))
	if not fits_side(id, side):
		return {}
	var rect: Rect2i = b["rect"]
	var type := String(b.get("type", ""))
	var plan: Dictionary = info(id)[plan_of(side)]
	var swap := swapped(side)
	var tdef := InteriorLayout.type_def(type)
	var rules := InteriorLayout._pieces_for(tdef)
	var out := {"id": int(b.get("sid", 0)), "type": type, "rect": rect, "empty": false, "floors": [], "seats": [], "beds": [],
		"workstations": {}, "npc_anchors": [], "dropped_rooms": [], "problems": [], "ms": 0.0}
	# InteriorLayout's own working form of a storey, so that its own functions write the answer.
	var next := {"room": 0, "door": 1, "piece": 0}
	var stairs: Array = []  # of each storey, the flight up from it ({}: none), in building cells
	for f: Dictionary in plan["floors"]:
		stairs.append(_stair(f["stairs"], stairs.size(), swap) if f.get("stairs") is Dictionary else {})
	var floors: Array = []
	for level in (plan["floors"] as Array).size():
		var below: Dictionary = stairs[level - 1] if level > 0 else {}
		floors.append(_storey(id, side, level, stairs[level], below, rules, next))
	var street := InteriorLayout.DIR_NAMES.find(side)
	for level in floors.size():
		var fl: InteriorLayout.Floor = floors[level]
		var fo := InteriorLayout._floor_out(fl, rect.position, {}, _turn(_v(plan["door"]), swap), street)
		for st: Dictionary in [stairs[level], stairs[level - 1] if level > 0 else {}]:  # the flight up first: Interiors.flight_of
			if not st.is_empty():
				fo["stairs"].append(_stair_out(st, rect.position))
		for k in fl.pieces.size():
			fo["furniture"][k]["use_cell"] = _shift(_use_cell(fl, fl.pieces[k]), rect.position)
		out["floors"].append(fo)
	InteriorLayout._collect_roles(floors, out, rect.position)
	InteriorLayout.seat_ways(out)  # (benches in the wall row)
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([id, int(b.get("sid", 0)), rect])
	InteriorLayout._npc_anchors(floors, tdef, out, rect.position, rng)
	_settle_anchors(floors, out, rect.position)
	return out


static func _shift(c: Vector2i, off: Vector2i) -> Vector2i:
	return c if c == InteriorLayout.NONE else c + off


## A flight of the json in building cells, its words those of InteriorLayout.
static func _stair(j: Dictionary, level: int, swap: bool) -> Dictionary:
	var st := {"id": level, "cells": [], "from_level": level, "to_level": level + 1, "dir": _way(String(j["dir"]), swap)}
	for c: Array in j["cells"]:
		st["cells"].append(_turn(_v(c), swap))
	for k: String in ["foot", "landing", "foot_in", "landing_in"]:
		if j.get(k) is Array:
			st[k] = _turn(_v(j[k]), swap)
	if j.get("turn") is String and String(j["turn"]) in SIDES:
		st["turn"] = _way(String(j["turn"]), swap)
	return st


static func _stair_out(st: Dictionary, off: Vector2i) -> Dictionary:
	var o := st.duplicate()
	o["cells"] = InteriorLayout._world(st["cells"], off)
	for k: String in ["foot", "landing", "foot_in", "landing_in"]:
		if st.has(k):
			o[k] = (st[k] as Vector2i) + off
	return o


static func _way(facing: String, swap: bool) -> String:
	return String(TURNED[facing]) if swap else facing


static func _room_at(fl: InteriorLayout.Floor, c: Vector2i) -> int:
	return fl.room_of[c.y * fl.w + c.x] if c.x >= 0 and c.y >= 0 and c.x < fl.w and c.y < fl.h else -1


static func _set_state(fl: InteriorLayout.Floor, c: Vector2i, to: int) -> void:
	if c.x >= 0 and c.y >= 0 and c.x < fl.w and c.y < fl.h:
		fl.state[c.y * fl.w + c.x] = to


## One storey: rooms, doors, stair openings and furniture, turned, in building cells.
static func _storey(id: String, side: String, level: int, up: Dictionary, below: Dictionary, rules: Dictionary, next: Dictionary) -> InteriorLayout.Floor:
	var swap := swapped(side)
	var plan: Dictionary = info(id)[plan_of(side)]
	var f: Dictionary = plan["floors"][level]
	var size := rect_for(id, side)
	var fl := InteriorLayout.Floor.new(level, size.x, size.y)
	fl.entry = _turn(_v(plan["inside"]), swap) if level == 0 else below.get("landing_in", below.get("landing", Vector2i.ZERO))
	fl.holes = below.get("cells", [])
	# Rooms: the cells they name, "auto" takes what is left.
	var free := {}
	for c in _floor_cells(id, side, level):
		free[c] = true
	if level == 0:
		free.erase(_turn(_v(plan["door"]), swap))  # (the doorway is in the wall row, no part of a room)
	for hole: Dictionary in [up, below]:
		for c: Vector2i in hole.get("cells", []):
			free.erase(c)
			_set_state(fl, c, InteriorLayout.HOLE)
	var cells_of: Array = []
	var rooms: Array = f["rooms"]
	if not rooms.any(func(r: Dictionary) -> bool: return not r["cells"] is Array):
		rooms = rooms + [{"type": "landing" if level > 0 else "passage", "cells": "auto"}]  # (what lies between the rooms is one too: their doors open onto it)
	for r: Dictionary in rooms:
		var cells: Array = []
		if r["cells"] is Array:
			for c: Array in r["cells"]:
				if free.erase(_turn(_v(c), swap)):
					cells.append(_turn(_v(c), swap))
		cells_of.append(cells)
	for i in cells_of.size():
		var r: Dictionary = rooms[i]
		if not r["cells"] is Array:
			cells_of[i] = free.keys()
			free = {}
		if (cells_of[i] as Array).is_empty():
			continue
		for c: Vector2i in cells_of[i]:
			fl.room_of[c.y * fl.w + c.x] = fl.rooms.size()
		fl.rooms.append({"id": next["room"], "type": String(r["type"]), "cells": cells_of[i], "rect": InteriorLayout._bbox(cells_of[i]),
			"public": bool(r.get("public", false)), "entry": cells_of[i][0]})
		next["room"] += 1
	for d: Dictionary in f.get("doors", []):
		var a := _turn(_v(d["cell"]), swap)
		var to := _turn(_v(d["to"]), swap)
		if _room_at(fl, a) < 0 or _room_at(fl, to) < 0:
			push_error("%s: the door %s-%s is not between two rooms" % [id, d["cell"], d["to"]])
			continue
		fl.doors.append({"id": next["door"], "a": a, "b": to, "ra": _room_at(fl, a), "rb": _room_at(fl, to)})
		next["door"] += 1
	_enter_rooms(fl)
	# Furniture, then what has to stay clear of idlers: doorways, the way in, the ends of a flight.
	for e: Dictionary in f.get("furniture", []):
		var p := _piece(fl, e, rules, swap)
		p["id"] = next["piece"]
		next["piece"] += 1
		fl.pieces.append(p)
	for p: Dictionary in fl.pieces:  # (what one walks over never frees a cell under something that blocks)
		for c in _cells(p):
			var st := fl.state[c.y * fl.w + c.x]
			if st != InteriorLayout.HOLE and (bool(p["blocks"]) or st == InteriorLayout.FREE):
				_set_state(fl, c, InteriorLayout.BLOCK if bool(p["blocks"]) else InteriorLayout.SOFT)
	var clear: Array = [fl.entry]
	for d: Dictionary in fl.doors:
		clear.append_array([d["a"], d["b"]])
	for p: Dictionary in fl.pieces:
		clear.append_array(p["gap"])
	if up.has("foot"):
		clear.append(up.get("foot_in", up["foot"]))
	for c: Vector2i in clear:
		if _room_at(fl, c) >= 0 and fl.state[c.y * fl.w + c.x] in [InteriorLayout.FREE, InteriorLayout.SOFT]:
			_set_state(fl, c, InteriorLayout.RESV)
	return fl


## The cell by which each room is entered, coming from the way in.
static func _enter_rooms(fl: InteriorLayout.Floor) -> void:
	var first := maxi(0, _room_at(fl, fl.entry))
	var seen := {}
	if not fl.rooms.is_empty():
		seen[first] = true
		if _room_at(fl, fl.entry) >= 0:
			fl.rooms[first]["entry"] = fl.entry
	var more := true
	while more:
		more = false
		for d: Dictionary in fl.doors:
			for way: Array in [[d["ra"], d["rb"], d["b"]], [d["rb"], d["ra"], d["a"]]]:
				if seen.has(way[0]) and not seen.has(way[1]):
					seen[way[1]] = true
					fl.rooms[way[1]]["entry"] = way[2]
					more = true


static func _cells(p: Dictionary) -> Array[Vector2i]:
	return Interiors.piece_cells({"cell": p["pos"], "size": p["size"]})


static func _piece(fl: InteriorLayout.Floor, e: Dictionary, rules: Dictionary, swap: bool) -> Dictionary:
	var tag := String(e["tag"])
	var rule: Dictionary = rules.get(tag, {})
	var role := String(e.get("role", ""))
	var p := {"tag": tag, "pos": _turn(_v(e["cell"]), swap), "size": _turn(_v(e["size"]), swap),
		"facing": InteriorLayout.DIR_NAMES.find(_way(String(e.get("facing", "S")), swap)), "role": role,
		"craft": String(e.get("craft", rule.get("craft", "") if role == "workstation" else "")), "blocks": bool(rule.get("blocks", true)),
		"seat_ends": bool(rule.get("seat_ends", false)), "gap": [], "shift": Vector2.ZERO, "use": InteriorLayout.NONE}
	if e.has("blocks"):
		p["blocks"] = bool(e["blocks"])
	for k: String in ["flip", "loose"]:
		if e.has(k):
			p[k] = bool(e[k])
	if e.get("at") is Array:  # it stands off the middle of its cells
		var off := Vector2(e["at"][0], e["at"][1]) - Vector2(_v(e["cell"])) - Vector2(_v(e["size"])) * 0.5
		p["shift"] = Vector2(off.y, off.x) if swap else off
	if e.get("use") is Array:
		p["use"] = _turn(_v(e["use"]), swap)
	if e.get("staff") is Array:
		p["gap"] = [_turn(_v(e["staff"]), swap)]
	# Its room: of the floor it covers, else of the floor before it (its back row may stand in the wall row), else beside it.
	var room := -1
	var beside := -1
	var cells := _cells(p)
	for c in cells:
		if room < 0:
			room = _room_at(fl, c)
	for d: int in [p["facing"], 0, 1, 2, 3]:
		for c in cells:
			if beside < 0:
				beside = _room_at(fl, c + InteriorLayout.DIRS[d])
	p["room"] = maxi(0, room if room >= 0 else beside)
	return p


## Where one stands to use a piece: the cell the set names, else as InteriorLayout chooses, else on a seat drawn up to it (a table
## with chairs all round).
static func _use_cell(fl: InteriorLayout.Floor, p: Dictionary) -> Vector2i:
	if p["use"] != InteriorLayout.NONE:
		return p["use"]
	var c := InteriorLayout._access_cell(fl, p)
	if c != InteriorLayout.NONE:
		return c
	var strict := fl.state.duplicate()
	for q: Dictionary in fl.pieces:
		if String(q["role"]) == "seat":
			for s in _cells(q):
				_set_state(fl, s, InteriorLayout.SOFT)
	c = InteriorLayout._access_cell(fl, p)
	fl.state = strict
	return c


## People who work at a piece stand on the cell the set names for it, and in the room that cell is in.
static func _settle_anchors(floors: Array, out: Dictionary, off: Vector2i) -> void:
	var used := {}
	for a: Dictionary in out["npc_anchors"]:
		used[[a["cell"], a["floor"]]] = true
	for a: Dictionary in out["npc_anchors"]:
		var fl: InteriorLayout.Floor = floors[int(a["floor"])]
		if a.has("piece"):
			for p: Dictionary in fl.pieces:
				if p["id"] != a["piece"] or p["use"] == InteriorLayout.NONE or not (p["gap"] as Array).is_empty() or String(p["role"]) == "seat":
					continue
				var c: Vector2i = (p["use"] as Vector2i) + off
				if not used.has([c, a["floor"]]):
					used[[c, a["floor"]]] = true
					a["cell"] = c
		var ri := _room_at(fl, (a["cell"] as Vector2i) - off)
		if ri >= 0:
			a["room"] = fl.rooms[ri]["id"]
