class_name HouseShapes
extends RefCounted
## Houses with a shape (docs/plans/world_rebuild, S2-34): an upper floor that stands out on brackets, a bay window, a chimney that climbs a gable,
## a door with two worn steps, an attic window, curved braces, rafter ends. The pieces are the approved ones of tools/world3d/kit/shapes.py.
## data/world3d/kit/shapes.json has the shares and the numbers.
##
##   lay(town)           once, when a town is made: says which house has what, by the dice of the house and by the room that the plan has.
##                       It goes into the building's dictionary as b.shapes; the cells under a bay or a chimney become solid.
##   dress(view, b)      the pieces of the closed house with its shapes: KitHouse asks this on its thread
##
## The upper floor stands out as a whole: all that lies higher than the first floor, roof and all, moves by OUT to the south and to the east. The
## camera looks along (-1, -1), so on the screen that is straight down: windows stay in line with those below, corners, gables, valleys and eaves
## keep meeting, and the two sides where the upper floor steps back are never seen.

const BOOK := "res://data/world3d/kit/shapes.json"
const OUT := 0.35  # shapes.py
const FLOOR_1 := 2.3  # what stands higher moves
const SIDES := {"L": Vector2(0, 1), "R": Vector2(1, 0)}  # the last letter of a piece's id -> where its wall looks
const BAY := Vector2(0.54, 0.51)  # half as wide, how far out
const STACK := Vector2(0.60, 0.84)
const PILLAR := Vector3(0.325, 0.33, 0.76)  # the bricks: half as wide, from ... to ... out
const NARROW := 1.70  # up to here the chimney is as wide as at its foot
const SEEN := 2.6  # cells before a door, towards the camera, that nothing may stand in; before a bay and a chimney no lamppost
const UNSEEN := 5  # cells towards the camera: a part of the house there hides what stands at the wall
const HANGS := ["lean", "porch", "shop_", "awning", "sign", "door_hood", "lantern"]  # what stands or hangs at a wall, by the beginning of its id

static var _book := {}
static var _put := -1


static func book() -> Dictionary:
	if _book.is_empty():
		_book = JSON.parse_string(FileAccess.get_file_as_string(BOOK))
	return _book


## Only with the 3D view (nobody may walk into something unseen), and the same for the whole run of the game, as SetCatalogue.in_towns.
static func on() -> bool:
	if _put >= 0:
		return _put == 1
	return SetCatalogue.in_towns() and not "--shapes=0" in OS.get_cmdline_user_args()


## For tests: 1, 0, or -1 = ask again.
static func put(how: int) -> void:
	_put = how


# --- which house has what ----------------------------------------------------------------------------------------------------------

## What is known of a house while its town is laid out.
class Look:
	var b := {}
	var sheet := ""
	var view: Array = []
	var storeys := 1
	var dice := 0
	var walls: Array[Dictionary] = []  # of the ground floor, seen from the camera: {f, at, cell, out, row, door}
	var over := {}  # [f, place] -> the walls over it, from below
	var cells := {}  # of the house
	var hung: Array = []  # what hangs or stands at the walls: [f, place, how many cells of the wall]
	var gables: Array[Dictionary] = []  # {f, at: its columns from left to right, z: of its eave, top: of its ridge in units}
	var can := {}  # shape -> what is possible: an Array of places, or [true]
	var has := {}  # shape -> the choice

	func big() -> int:
		return int(has.has("jetty")) + int(has.has("bay")) + int(has.has("chimney"))

	func set_of() -> String:
		var k := has.keys()
		k.erase("steps")
		k.erase("rafters")
		k.sort()
		return ",".join(k)


static func lay(town: SettlementTown) -> void:
	if not on():
		return
	var all: Array[Look] = []
	for b: Dictionary in town.buildings:
		b.erase("shapes")
		var h := look(b)
		if h != null:
			all.append(h)
	if all.is_empty():
		return
	var ways := {}  # cells that stay free: before every door
	for b: Dictionary in town.buildings:
		if b.has("door_front"):
			for c in SettlementLayout.way_to_door(b.door_front, b.door_front - b.door):
				ways[c] = true
	for p: Dictionary in town.props:
		ways[p.cell] = true
	for h in all:
		_room(town, h, ways)
	_share_out(all)
	for h in all:
		if h.has.is_empty():
			continue
		h.b["shapes"] = h.has.merged({"sheet": h.sheet})
		for c in solid(h.b):
			town.block(c)


## null: a house that gets no shapes whatever its plan is like.
static func look(b: Dictionary) -> Look:
	if b.has("set") or bool(b.get("plot", false)) or not b.has("door_front") or (book().never as Array).any(func(s: String) -> bool: return String(b.type).begins_with(s)):
		return null
	var style := KitHouse.style_of(b)
	if not (book().styles as Dictionary).has(style):
		return null
	var h := Look.new()
	h.b = b
	h.sheet = book().styles[style]
	KitHouse._plan_lock.lock()
	var lk := BuildingKit.look(b)
	h.storeys = int(lk.storeys)
	var parts := BuildingShape.parts_of(b)
	var plan := BuildingKit.steep_plan(b, lk, parts, KitHouse.planner(style))
	var full := BuildingKit.assemble(b, {"mode": "full", "roofs": KitHouse.planner(style)})
	var before := BuildingKit.assemble(b, {"mode": "full"}) if full.any(func(p: Dictionary) -> bool: return p.has("turned")) else full  # (Job.before: the stall and the windows go by it)
	var shops: Array = BuildingKit.cfg().get("shop_types", [])
	var boards: Dictionary = BuildingKit.k4_cfg().get("signs3d", {})
	KitHouse._plan_lock.unlock()
	if plan == null or not JoinedRoof.lone(plan).is_empty():  # (a little roof by itself beside the main one: nothing on or beside it)
		return null
	h.dice = hash([int(b.get("sid", 0)), int(b.get("vseed", 0)), "shapes"])
	h.view = KitHouse.put_right(full, b.type, shops, KitHouse._dice(before, (b.rect as Rect2i).position), boards)
	for c in BuildingShape.cells(parts):
		h.cells[c] = true
	_read(h)
	if h.gables.any(func(g: Dictionary) -> bool: return g.at.size() < int(book().odd_gable)):  # (the same: a gable that sticks out of a slope)
		return null
	return h


static func _at(p: Dictionary) -> Vector2:
	return Vector2(p.u, p.v)


static func _along(f: String) -> Vector2:
	return Vector2(SIDES[f].y, SIDES[f].x)


static func _read(h: Look) -> void:
	var columns := {}  # [f, how far out] -> the gables' pieces
	for p: Dictionary in h.view:
		var id := String(p.id)
		var f := id.right(1) if id.length() > 2 and id[-2] == "_" else ""
		if (p.role == "wall" or p.role == "door") and SIDES.has(f):
			var way: Vector2 = SIDES[f]
			if p.z < 1.0:
				var cell := Vector2i((_at(p) + Vector2(0.5, 0.5) - way * 0.5).floor())
				h.walls.append({"f": f, "at": _at(p), "cell": cell, "out": cell + Vector2i(way), "row": p, "door": p.role == "door" or id.contains("door")})
			else:
				var k := [f, _at(p)]
				if not h.over.has(k):
					h.over[k] = []
				h.over[k].append(p)
		elif p.role == "roof" and String(p.sheet).contains("_gables_") and id.left(3) in ["gx_", "gy_"]:
			f = "R" if id.begins_with("gx") else "L"
			var line := [f, _at(p).dot(SIDES[f])]
			if not columns.has(line):
				columns[line] = []
			columns[line].append(p)
		if p.z < 1.0 and p.get("dir") is Vector2i and HANGS.any(func(s: String) -> bool: return id.begins_with(s)) or p.role == "dressing":
			var many := maxi(int(id.trim_prefix("porch_long").trim_prefix("lean_to").left(1)), 1) if id.begins_with("porch_long") or id.begins_with("lean_to") else 1
			h.hung.append([f if SIDES.has(f) else "", _at(p), many])
	for w in h.walls:
		(h.over.get([w.f, w.at], []) as Array).sort_custom(func(a: Dictionary, c: Dictionary) -> bool: return a.z < c.z)
	h.walls.sort_custom(func(a: Dictionary, c: Dictionary) -> bool: return a.f < c.f or a.f == c.f and (a.at.dot(SIDES[a.f]) < c.at.dot(SIDES[a.f]) or a.at.dot(SIDES[a.f]) == c.at.dot(SIDES[a.f]) and a.at.dot(_along(a.f)) < c.at.dot(_along(a.f))))
	for line: Array in columns:
		var along := _along(line[0])
		var list: Array = columns[line]
		list.sort_custom(func(a: Dictionary, c: Dictionary) -> bool: return _at(a).dot(along) < _at(c).dot(along))
		var one: Array = []
		for i in list.size():
			one.append(list[i])
			if i + 1 == list.size() or _at(list[i + 1]).dot(along) - _at(list[i]).dot(along) > 1.01:
				var low := INF
				var top := -INF
				for p: Dictionary in one:
					low = minf(low, p.z)
					top = maxf(top, p.z / Iso3D.PX_UP + KitHouse.EAVES + (0.5 if String(p.id).contains("_pk") else 1.0))  # (its peak lies in the middle of its last cell, or between two)
				h.gables.append({"f": line[0], "at": one.map(_at), "z": low, "top": top})
				one = []


# --- the room for it ---------------------------------------------------------------------------------------------------------------

const PATHS: Array[int] = [SettlementTown.Kind.ROAD, SettlementTown.Kind.PLAZA, SettlementTown.Kind.ALLEY, SettlementTown.Kind.DOCK, SettlementTown.Kind.YARD,
	SettlementTown.Kind.GARDEN, SettlementTown.Kind.FIELD, SettlementTown.Kind.CLEARING]


static func walks(town: SettlementTown, c: Vector2i) -> bool:
	return town.kind_at(c) in PATHS and not town.is_island(c) and not SettlementPlanting.is_blocking(town.plant_at(c))


static func _room(town: SettlementTown, h: Look, ways: Dictionary) -> void:
	h.can = {}
	h.can["rafters"] = [true]
	if _can_jut(town, h):
		h.can["jetty"] = [true]
		var places := _chimneys(town, h, ways)
		if not places.is_empty():
			h.can["chimney"] = places
	var bays := _bays(town, h, ways)
	if not bays.is_empty():
		h.can["bay"] = bays
	for w in h.walls:
		if w.door and _can_step(town, h, w):
			h.can["steps"] = [true]
	for g in h.gables:
		var n: int = g.at.size()
		if n < int(book().gable):
			continue
		if n % 2 == 1:
			h.can["attic"] = (h.can.get("attic", []) as Array) + [{"f": g.f, "at": g.at[n / 2], "z": g.z}]
		var bent := _braces(h, g)
		if not bent.is_empty():
			h.can["braces"] = (h.can.get("braces", []) as Array) + [bent]


## Has the upper floor room to stand out, and is there only one of it?
static func _can_jut(town: SettlementTown, h: Look) -> bool:
	if h.storeys < 2 or h.walls.is_empty():
		return false
	for p: Dictionary in h.view:
		if String(p.id).begins_with("balcony") or String(p.id).begins_with("upper_door") or p.role == "roof" and p.z / Iso3D.PX_UP + KitHouse.EAVES < FLOOR_1 + 1.0:
			return false
	for w in h.walls:
		if (h.over.get([w.f, w.at], []) as Array).size() != h.storeys - 1:
			return false
		var way := Vector2i(SIDES[w.f])
		for c: Vector2i in [w.out, w.out + way, w.cell + Vector2i.ONE]:  # (two eaves of neighbours must not run through each other)
			if not h.cells.has(c) and (not town.building_at(c).is_empty() or town.kind_at(c) in [SettlementTown.Kind.WALL, SettlementTown.Kind.ROCK]):
				return false
		if SettlementPlanting.is_blocking(town.plant_at(w.out)) or town.props.any(func(p: Dictionary) -> bool: return p.kind == "ladder" and p.cell == w.out):
			return false
	return true


## Is this cell open grass beside the house, where something may stand for good? The next cell must be free too: nothing in a lane one cell wide.
static func _is_free(town: SettlementTown, h: Look, w: Dictionary, ways: Dictionary) -> bool:
	for t in range(1, UNSEEN):
		if h.cells.has(w.out + Vector2i.ONE * t):  # (behind another part of the house)
			return false
	return not w.door and not ways.has(w.out) and _is_lawn(town, w.out) and walks(town, w.out + Vector2i(SIDES[w.f])) \
		and not h.hung.any(func(q: Array) -> bool: return Vector2i((q[1] + Vector2(0.5, 0.5)).floor()) == w.out or q[0] == w.f and _beside(q, w.at, 0.9))


## Grass where nothing is planted, built or paved.
static func _is_lawn(town: SettlementTown, c: Vector2i) -> bool:
	return walks(town, c) and int(town.layout.kind[town.layout.idx(c - town.origin)]) in [SettlementLayout.Kind.GRASS, SettlementLayout.Kind.YARD, SettlementLayout.Kind.GARDEN] \
		and town.plant_at(c) in [0, SettlementPlanting.EMPTY]


## Lies this place of the wall within `far` of what hangs there?
static func _beside(q: Array, at: Vector2, far: float) -> bool:
	var along := _along(q[0])
	var a := at.dot(along) - (q[1] as Vector2).dot(along)
	return absf((at - q[1]).dot(SIDES[q[0]])) < 1.1 and a > -far and a < int(q[2]) - 1 + far


static func _bays(town: SettlementTown, h: Look, ways: Dictionary) -> Array:
	var out: Array = []
	for w in h.walls:
		var way: Vector2 = SIDES[w.f]
		var along := _along(w.f)
		var beside := h.walls.filter(func(o: Dictionary) -> bool: return o.f == w.f and o.at.distance_to(w.at) < 1.01 and o != w)
		if beside.size() < 2 or not _is_free(town, h, w, ways):  # (not in the last cell before a corner)
			continue
		if h.walls.any(func(o: Dictionary) -> bool: return o.door and o.f == w.f and o.at.distance_to(w.at) < float(book().from_door) - 0.01):
			continue
		if h.view.any(func(p: Dictionary) -> bool: return String(p.id) == "balcony_" + w.f and _at(p).distance_to(w.at) < 1.6):
			continue
		var foot := (w.at as Vector2) + Vector2(0.5, 0.5)
		if _hides_door(town, foot, way, along, BAY) or not _stays_open(town, [w.out]) or not _is_straight(town, [w], Vector2i(way), Vector2i(along)):
			continue
		var luck := float(posmod(hash([h.dice, w.f, w.at - Vector2(h.b.rect.position)]), 1000)) / 1000.0
		if String(w.row.id).begins_with("wall_window"):  # (it takes the place of a window)
			luck += 1.0
		if not (h.over.get([w.f, w.at], []) as Array).is_empty() and String(h.over[[w.f, w.at]][0].id).begins_with("upper_window"):
			luck += 0.5
		if beside.all(func(o: Dictionary) -> bool: return o.at.dot(along) > w.at.dot(along) or not String(o.row.id).contains("window")):  # (it hides half of what lies to its left)
			luck += 0.7
		out.append({"f": w.f, "at": w.at, "cells": [w.out], "luck": luck})
	out.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.luck > b.luck)
	return out


## On the seam between two cells of a gable wall, near its middle; its pots stand over the ridge.
static func _chimneys(town: SettlementTown, h: Look, ways: Dictionary) -> Array:
	var out: Array = []
	if h.storeys != 2 or not h.view.any(func(p: Dictionary) -> bool: return p.role == "chimney"):
		return out
	for g in h.gables:
		if g.top > float(book().ridge):
			continue
		var along := _along(g.f)
		var middle: Vector2 = (g.at[0] + g.at[-1]) * 0.5
		for i in range(1, g.at.size()):
			var at: Vector2 = (g.at[i - 1] + g.at[i]) * 0.5
			var both := h.walls.filter(func(w: Dictionary) -> bool: return w.f == g.f and (w.at.distance_to(g.at[i - 1]) < 0.1 or w.at.distance_to(g.at[i]) < 0.1))
			if both.size() < 2 or not both.all(func(w: Dictionary) -> bool: return _is_free(town, h, w, ways)):
				continue
			if h.walls.any(func(o: Dictionary) -> bool: return o.door and o.f == g.f and o.at.distance_to(at) < 1.6):
				continue
			var cells := both.map(func(w: Dictionary) -> Vector2i: return w.out)
			var foot := at + Vector2(0.5, 0.5)
			if _hides_door(town, foot, SIDES[g.f], along, STACK) or not _stays_open(town, cells) or not _is_straight(town, both, Vector2i(SIDES[g.f]), Vector2i(along)):
				continue
			out.append({"f": g.f, "at": at, "cells": cells, "luck": -at.distance_to(middle) + 0.1 * float(posmod(hash([h.dice, i]), 10)) / 10.0})
	out.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.luck > b.luck)
	return out


## The kerb runs along the border of the next cells, .1 wide on this side: only where that border is straight does it miss the foot of a chimney.
static func _is_straight(town: SettlementTown, both: Array, way: Vector2i, along: Vector2i) -> bool:
	var kinds := {}
	for w: Dictionary in both:
		for k in range(-1, 2):
			var c: Vector2i = w.out + along * k
			if town.is_street(c):
				return false
			kinds[town.is_street(c + way)] = true
	return kinds.size() == 1


## Would a thing at this foot of a wall (cells, `big`: half as wide, how far out) stand before a door: for who walks in or for the camera?
static func _hides_door(town: SettlementTown, foot: Vector2, way: Vector2, along: Vector2, big: Vector2) -> bool:
	for b: Dictionary in town.buildings:
		if not b.has("door_front") or not (b.rect as Rect2i).grow(4).has_point(Vector2i(foot.floor())):
			continue
		var out_ := Vector2((b.door_front as Vector2i) - (b.door as Vector2i))
		var door := Vector2(b.door) + Vector2(0.5, 0.5) + out_ * 0.5
		if out_.x + out_.y < 0.0:
			continue  # (never seen)
		for i in 14:
			var p := door + Vector2.ONE * SEEN * i / 13.0 - foot
			if absf(p.dot(along)) < big.x + KitHouse.DOOR_HALF and p.dot(way) > 0.02 and p.dot(way) < big.y + 0.1:
				return true
	return false


## Can everybody still get from each cell round these to every other, without going far?
static func _stays_open(town: SettlementTown, cells: Array) -> bool:
	var box := Rect2i(cells[0], Vector2i.ONE)
	for c: Vector2i in cells:
		box = box.expand(c).expand(c + Vector2i.ONE)
	var ring := box.grow(1)
	var room := box.grow(4)
	var first := Vector2i.MAX
	var todo := {}
	for y in range(ring.position.y, ring.end.y):
		for x in range(ring.position.x, ring.end.x):
			var c := Vector2i(x, y)
			if not cells.has(c) and walks(town, c):
				todo[c] = true
				first = c
	if todo.is_empty():
		return false
	var seen := {first: true}
	var next: Array[Vector2i] = [first]
	while not next.is_empty():
		var c: Vector2i = next.pop_back()
		todo.erase(c)
		for d: Vector2i in SettlementLayout.DIRS:
			if not seen.has(c + d) and room.has_point(c + d) and not cells.has(c + d) and walks(town, c + d):
				seen[c + d] = true
				next.append(c + d)
	return todo.is_empty()


## Two steps reach half a cell into the street, a landing of flags nearly a whole one: not in a lane one cell wide, not over a kerb.
static func _can_step(town: SettlementTown, h: Look, w: Dictionary) -> bool:
	var way := Vector2i(SIDES[w.f])
	var along := Vector2i(_along(w.f))
	if not String(w.row.id).begins_with("wall_door_closed") or h.view.any(func(p: Dictionary) -> bool: return String(p.id).begins_with("porch_steps")):
		return false
	if h.view.any(func(p: Dictionary) -> bool: return String(p.id).begins_with("awning") and String(p.id).right(1) == w.f and KitHouse.stands_before(_at(p) - w.at, _along(w.f), 1.4)):
		return false  # (an awning hangs before the door, as the camera sees it)
	if not town.is_street(w.out) and town.kind_at(w.out) != SettlementTown.Kind.ALLEY:
		return false  # (blades of grass would come through the flags)
	if not walks(town, w.out) or not walks(town, w.out + way) or town.props.any(func(p: Dictionary) -> bool: return p.cell == w.out):
		return false
	for c: Vector2i in [w.out + along, w.out - along]:
		if town.building_at(c).is_empty() and town.is_street(c) != town.is_street(w.out):
			return false
	return true


## The two bays of the upper wall beside its middle ones, each with a plain wall: a curve rises from each side towards the middle.
static func _braces(h: Look, g: Dictionary) -> Array:
	var n: int = g.at.size()
	var out: Array = []
	if h.view.any(func(p: Dictionary) -> bool: return String(p.id) == "balcony_" + g.f and (g.at as Array).any(func(q: Vector2) -> bool: return q.distance_to(_at(p)) < 0.1)):
		return out
	for i: int in [1, n - 2]:
		var up: Array = h.over.get([g.f, g.at[i]], [])
		if up.is_empty() or not String(up[-1].id).begins_with("upper_plain"):
			return []
		var left: bool = (i == 1) == (g.f == "L")  # (the model's left is the far end of a wall that looks east)
		out.append({"f": g.f, "at": g.at[i], "z": up[-1].z, "id": "brace_a_" if left else "brace_b_"})
	return out


# --- the dice ----------------------------------------------------------------------------------------------------------------------

## Each shape goes to its share of the houses, those whose dice are lowest first. Two neighbours get the same set only when no house is left
## that would have another one.
static func _share_out(all: Array[Look]) -> void:
	var share: Dictionary = book().share
	var could := {"jetty": 0, "bay": all.size(), "chimney": 0, "rafters": all.size(), "steps": 0, "attic": 0, "braces": 0}
	for h in all:
		could.jetty += int(h.storeys > 1)
		could.chimney += int(h.view.any(func(p: Dictionary) -> bool: return p.role == "chimney"))
		could.steps += int(h.walls.any(func(w: Dictionary) -> bool: return w.door))
		could.attic += int(h.can.has("attic"))
		could.braces += int(h.can.has("braces"))
	for what: String in ["chimney", "jetty", "bay", "attic", "braces", "steps", "rafters"]:
		var list := all.filter(func(h: Look) -> bool: return h.can.has(what))
		list.sort_custom(func(a: Look, b: Look) -> bool: return _roll(a, what) < _roll(b, what))
		var want := roundi(float(share[what]) * int(could[what]))
		var have := all.filter(func(h: Look) -> bool: return h.has.has(what)).size()
		for strict: bool in [true, false]:
			for h: Look in list:
				if have >= want:
					break
				if h.has.has(what):
					continue
				var before := h.has.duplicate()
				if not _take(h, what):
					continue
				var close := all.filter(func(o: Look) -> bool: return o != h and _between(o, h) < float(book().near))
				if what in ["bay", "chimney"] and close.reduce(func(n: int, o: Look) -> int: return n + int(o.has.has("bay")) + int(o.has.has("chimney")), int(h.has.has("bay")) + int(h.has.has("chimney"))) > int(book().heavy) \
						or strict and not what in ["steps", "rafters"] and close.any(func(o: Look) -> bool: return o.set_of() == h.set_of()):
					h.has = before
					continue
				have += 1


static func _roll(h: Look, what: String) -> float:
	return float(posmod(hash([h.dice, what]), 100003)) / 100003.0


static func _between(a: Look, b: Look) -> float:
	return Vector2((a.b.rect as Rect2i).get_center()).distance_to(Vector2((b.b.rect as Rect2i).get_center()))


## Gives this house this shape. false: it would be too much for a house of its size, or it stands in the way of another.
static func _take(h: Look, what: String) -> bool:
	var most := 0
	for row: Array in book().most:
		if h.cells.size() <= int(row[0]):
			most = int(row[1])
			break
	match what:
		"jetty":
			if h.big() >= most:
				return false
			h.has["jetty"] = true
		"chimney":
			if h.big() + 1 + int(not h.has.has("jetty")) > most:
				return false
			h.has["jetty"] = true
			h.has["chimney"] = _bare(h.can.chimney[0])
		"bay":
			if h.big() >= most:
				return false
			for p: Dictionary in h.can.bay:
				if not h.has.has("chimney") or h.has.chimney.f != p.f or h.has.chimney.at.distance_to(p.at) > 1.6:
					h.has["bay"] = _bare(p)
					return true
			return false
		"attic", "braces":
			var free: Array = (h.can[what] as Array).filter(func(p: Variant) -> bool: return not h.has.has("chimney") or (p[0] if p is Array else p).f != h.has.chimney.f)
			if free.is_empty():
				return false
			h.has[what] = free[posmod(h.dice, free.size())]
		_:
			h.has[what] = true
	return true


static func _bare(p: Dictionary) -> Dictionary:
	p = p.duplicate()
	p.erase("luck")
	return p


# --- on the house ------------------------------------------------------------------------------------------------------------------

## The cells under a bay and a chimney: nobody walks there.
static func solid(b: Dictionary) -> Array:
	var out: Array = []
	var has: Dictionary = b.get("shapes", {})
	for what: String in ["bay", "chimney"]:
		if has.has(what):
			out.append_array(has[what].cells)
	return out


## Does a bay or a chimney stand on this cell of the world?
static func stands_at(gen: WorldGenerator, cell: Vector2i) -> bool:
	var town := TerrainArt.town_at(gen, cell)
	return town != null and town.buildings.any(func(b: Dictionary) -> bool: return b.has("shapes") and solid(b).has(cell))


## The pieces of the closed house with its shapes. A house without any keeps its own list.
static func dress(view: Array, b: Dictionary) -> Array:
	var has: Dictionary = b.get("shapes", {})
	if has.is_empty():
		return view
	var sheet := String(has.sheet)
	var jut := has.has("jetty")
	var walls: Array = view.filter(func(p: Dictionary) -> bool: return (p.role == "wall" or p.role == "door") and String(p.id).right(2) in ["_L", "_R"])
	var other := _windows(view, walls, has)
	var out: Array = []
	for p: Dictionary in view:
		var id := String(p.id)
		if jut and id.begins_with("jetty") or has.has("chimney") and p.role == "chimney":
			continue
		if other.has([id.right(1), _at(p), roundi(p.z)]) and p.role == "wall":
			p = p.duplicate()
			p.id = other[[id.right(1), _at(p), roundi(p.z)]]
			if p.id.contains("_plain"):
				p["calm"] = true
		if has.has("steps") and id.begins_with("wall_door_closed"):
			p = p.duplicate()
			p["steps"] = sheet + "/wall_door_" + id.right(1)
		if id.begins_with("porch_post") and (jut or has.has("steps")):
			out.append(_row(sheet, "pad_" + id.right(1), _at(p), 0.0))
		if jut and p.z / Iso3D.PX_UP + (KitHouse.EAVES if p.role == "roof" else 0.0) > FLOOR_1:
			p = p.duplicate()
			p["jut"] = true
		out.append(p)
	for what: String in ["bay", "chimney"]:
		if has.has(what):
			var q := _row(sheet, "%s_%s" % [what, has[what].f], has[what].at, 0.0, "addon")
			q["keep"] = BAY.x + 0.1 if what == "bay" else STACK.x + 0.1
			out.append(q)
	if has.has("attic"):
		out.append(_row(sheet, "gable_window_" + has.attic.f, has.attic.at, has.attic.z, "trim", jut))
	for p: Dictionary in has.get("braces", []):
		out.append(_row(sheet, p.id + p.f, p.at, p.z, "trim", jut))
	if has.has("rafters"):
		out.append_array(_rafters(view, walls, sheet, jut))
	if jut:
		out.append_array(_jetty(view, walls, b, sheet, has))
	return out


static func _row(sheet: String, id: String, at: Vector2, z: float, role := "trim", jut := false) -> Dictionary:
	var out := {"sheet": sheet, "id": id, "u": at.x, "v": at.y, "z": z, "role": role, "dir": Vector2i(1, 0) if id.ends_with("_R") else Vector2i(0, 1)}
	if jut:
		out["jut"] = true
	return out


## Behind a bay and a chimney the wall is plain, and beside them where the camera would see half a window past them (they hide what lies to their
## left). Such a window goes to the nearest plain wall beside it, if there is one. -> [side, place, height] -> the id that stands there instead
static func _windows(view: Array, walls: Array, has: Dictionary) -> Dictionary:
	var out := {}
	var gone: Array = []
	for what: String in ["bay", "chimney"]:
		if not has.has(what):
			continue
		var f: String = has[what].f
		var at: Vector2 = has[what].at
		for w: Dictionary in walls:
			var a := (_at(w) - at).dot(_along(f))
			if w.role != "wall" or String(w.id).right(1) != f or absf((_at(w) - at).dot(SIDES[f])) > 0.1:
				continue
			var behind: bool = absf(a) < 0.6 and (what == "chimney" or w.z < 1.0)
			if not behind and not (w.z < 1.0 and a < 0.0 and a > (-1.1 if what == "bay" else -1.6)) or not behind and not (String(w.id).contains("window") or String(w.id).contains("_plain")):
				continue
			if String(w.id).contains("window") and not (what == "bay" and behind):  # (a bay is a window)
				gone.append(w)
			if behind or String(w.id).contains("window"):
				out[[f, _at(w), roundi(w.z)]] = ("wall_plain_" if w.z < 1.0 else "upper_plain_") + f
			else:
				out[[f, _at(w), roundi(w.z)]] = String(w.id)
	for w: Dictionary in gone:
		var f := String(w.id).right(1)
		var best := {}
		for o: Dictionary in walls:
			if String(o.id).right(1) != f or absf(o.z - w.z) > 1.0 or not String(o.id).contains("_plain") or out.has([f, _at(o), roundi(o.z)]) or absf((_at(o) - _at(w)).dot(SIDES[f])) > 0.1 or _at(o).distance_to(_at(w)) > 2.1:
				continue
			if o.z < 1.0 and view.any(func(q: Dictionary) -> bool: return HANGS.any(func(s: String) -> bool: return String(q.id).begins_with(s)) and _at(q).distance_to(_at(o)) < 1.1):
				continue
			if (has.get("braces", []) as Array).any(func(q: Dictionary) -> bool: return o.z > 1.0 and q.f == f and q.at.distance_to(_at(o)) < 0.1):
				continue
			if best.is_empty() or _at(o).distance_to(_at(w)) < _at(best).distance_to(_at(w)):
				best = o
		if not best.is_empty():
			out[[f, _at(best), roundi(best.z)]] = ("wall_window_" if w.z < 1.0 else "upper_window_") + f
	return out


## Three rafter feet under each cell of an eave over a wall that is seen; beside a valley only two.
static func _rafters(view: Array, walls: Array, sheet: String, jut: bool) -> Array:
	var out: Array = []
	for p: Dictionary in view:
		var id := String(p.id)
		if p.role != "roof" or not id.left(7) in ["rx_eave", "ry_eave"]:
			continue
		var f := "L" if id.begins_with("rx") else "R"
		var at: Vector2 = _at(p) + SIDES[f] * 0.5
		if not walls.any(func(w: Dictionary) -> bool: return String(w.id).right(1) == f and _at(w).distance_to(at) < 0.1):
			continue
		if id.contains("_val"):
			if f == "R":
				continue  # (its valley lies at the other end: no such piece)
			out.append(_row(sheet, "rafters_in_L", at, p.z + KitHouse.EAVES * Iso3D.PX_UP, "trim", jut))
		else:
			out.append(_row(sheet, "rafters_" + f, at, p.z + KitHouse.EAVES * Iso3D.PX_UP, "trim", jut))
	return out


## The beam under the upper floor with its joists, one for each cell; a block at every corner; brackets under it where nothing is in their way.
static func _jetty(view: Array, walls: Array, b: Dictionary, sheet: String, has: Dictionary) -> Array:
	var out: Array = []
	var cells := {}
	for c in BuildingShape.cells(BuildingShape.parts_of(b)):
		cells[c] = true
	for f: String in SIDES:
		var way: Vector2 = SIDES[f]
		var along := _along(f)
		var run: Array = []  # places of one straight wall
		var list: Array = walls.filter(func(w: Dictionary) -> bool: return String(w.id).right(1) == f and w.z < 1.0)
		list.sort_custom(func(p: Dictionary, q: Dictionary) -> bool: return _at(p).dot(way) * 1000.0 + _at(p).dot(along) < _at(q).dot(way) * 1000.0 + _at(q).dot(along))
		for i in list.size():
			var at := _at(list[i])
			out.append(_row(sheet, "jetty_" + f, at, 0.0, "trim", true))
			run.append(at)
			if i + 1 < list.size() and _at(list[i + 1]).distance_to(at + along) < 0.1:
				continue
			var cell := func(q: Vector2) -> Vector2i: return Vector2i((q + Vector2(0.5, 0.5) - way * 0.5).floor())
			if not cells.has(cell.call(run[0] - along)):
				out.append(_row(sheet, "jetty_end", run[0] - along * 0.5, 0.0))
			if f == "L" and not cells.has(cell.call(at + along)):  # (the corner towards the viewer: both walls end there)
				out.append(_row(sheet, "jetty_corner", at + along * 0.5, 0.0))
			out.append_array(_brackets(view, walls, run, f, sheet, has))
			run = []
	return out


static func _brackets(view: Array, walls: Array, run: Array, f: String, sheet: String, has: Dictionary) -> Array:
	var out: Array = []
	var along := _along(f)
	var seams: Array = []
	for i in range(1, run.size()):
		var at: Vector2 = (run[i - 1] + run[i]) * 0.5
		if view.any(func(p: Dictionary) -> bool: return p.role == "door" and String(p.id).right(1) == f and KitHouse.stands_before(at - _at(p), along, 0.4)):
			continue
		var off := func(what: String, far: float) -> bool: return has.has(what) and has[what].f == f and has[what].at.distance_to(at) < far
		if off.call("bay", 0.7) or off.call("chimney", 0.9):
			continue
		if view.any(func(p: Dictionary) -> bool:
				var id := String(p.id)
				if not id.right(2) in ["_" + f] or not HANGS.any(func(s: String) -> bool: return id.begins_with(s)):
					return false
				var many := maxi(int(id.trim_prefix("porch_long").trim_prefix("lean_to").left(1)), 1) if id.begins_with("porch_long") or id.begins_with("lean_to") else 1
				return _beside([f, _at(p), many], at, 0.7 if many > 1 or not (id.begins_with("sign") or id.begins_with("lantern")) else 0.3)):
			continue
		var bad := 0.0
		for w: Dictionary in walls:  # (it hides a little of a window to its left, as the camera sees it)
			if w.z < 1.0 and String(w.id).begins_with("wall_window") and String(w.id).right(1) == f and _at(w).distance_to(at - along * 0.5) < 0.1:
				bad = 1.0
		seams.append([bad + absf(float(i) - run.size() * 0.5) * 0.01, at])
	seams.sort_custom(func(p: Array, q: Array) -> bool: return p[0] < q[0])
	var want := maxi(1, roundi(run.size() / float(book().bracket_every)))
	for s: Array in seams:
		if out.size() >= want:
			break
		if not out.any(func(o: Dictionary) -> bool: return _at(o).distance_to(s[1]) < 1.9):
			out.append(_row(sheet, "bracket_" + f, s[1], 0.0))
	return out


# --- in the mesh (KitHouse) ----------------------------------------------------------------------------------------------------------

## Moves a piece of the upper floor out with it.
static func move(s: Dictionary, p: Dictionary) -> void:
	if p.has("jut") and not s.is_empty():
		s.at.origin += Vector3(OUT, 0.0, OUT)


## The light that a bay throws on the ground, and the smoke of a chimney.
static func lights(m: KitHouse.Made, p: Dictionary, s: Dictionary) -> void:
	if s.is_empty():
		return
	if String(p.id).begins_with("bay"):
		m.street.append([KitHouse._out_of(s.at, 1.0), 1.3, 3.4])
	else:
		KitHouse._pots(m, s)


## A door whose leaf swings (Door3D.of), with the wall that has the steps instead of its own.
static func stepped(p: Dictionary, swings: Dictionary, numbers: Dictionary) -> Dictionary:
	if not p.has("steps") or swings.is_empty():
		return swings
	var row: Dictionary = KitHouse.kit().pieces.get(p.steps, {})
	if row.is_empty() or not numbers.has(row.mesh):
		return swings
	var model: Dictionary = numbers[row.mesh]
	var out := swings.duplicate()
	out["wall"] = Door3D._part(model, Door3D._loose(model, Door3D._places(swings.leaf)))
	out["name"] = row.mesh
	return out


## What a piece throws its shadow with: a box or two. Brackets, rafter ends and the like throw none.
static func sun(mesh: String) -> PackedVector3Array:
	var out := PackedVector3Array()
	var boxes: Array[AABB] = []
	if mesh.contains("_chimney_"):
		boxes = [AABB(Vector3(-STACK.x, 0.0, -0.1), Vector3(STACK.x * 2.0, NARROW, STACK.y + 0.1)), AABB(Vector3(-PILLAR.x - 0.04, NARROW, PILLAR.y - 0.08), Vector3(PILLAR.x * 2.0 + 0.08, 7.3 - NARROW, PILLAR.z - PILLAR.y + 0.12))]
	elif mesh.contains("_bay_"):
		boxes = [AABB(Vector3(-0.42, 0.0, -0.05), Vector3(0.84, 2.0, 0.45))]
	elif mesh.contains("_jetty_") and not mesh.ends_with("_corner") and not mesh.ends_with("_end"):
		boxes = [AABB(Vector3(-0.54, 2.30, -0.35), Vector3(1.08, 0.2, 0.42))]
	for box in boxes:
		out.append_array(KitHouse._flat_stack(box))
	return out


## The shade under an upper floor that stands out, and none of an eave on a chimney that stands before it.
class Under extends KitHouse.Lie:
	var walls: Array[Rect2] = []
	var stack := Rect2()  # (with the shade its bricks were of two colours, under and over the eave line)

	func shade(p: Vector3, roof: bool) -> float:
		if p.y > 2.5 and stack.has_point(Vector2(p.x, p.z)):
			return super.shade(Vector3(p.x, low + 1.0, p.z), false)
		var k := super.shade(p, roof)
		if p.y < 2.44 and walls.any(func(r: Rect2) -> bool: return r.has_point(Vector2(p.x, p.z))):
			k *= lerpf(0.32, 1.0, smoothstep(0.0, 1.0, clampf(2.40 - p.y, 0.0, 1.0)))
		return k


static func lie(was: KitHouse.Lie, b: Dictionary) -> KitHouse.Lie:
	var has: Dictionary = b.get("shapes", {})
	if not has.has("jetty"):
		return was
	var out := Under.new()
	for k: String in ["low", "high", "from", "to", "along_x", "dice", "soft", "much"]:
		out.set(k, was.get(k))
	out.from += OUT
	out.to += OUT
	var corner: Vector2i = (b.rect as Rect2i).position
	for r in BuildingShape.parts_of(b):
		out.walls.append(Rect2(r.position - corner, r.size).grow(0.1))
	if has.has("chimney"):
		var way: Vector2 = SIDES[has.chimney.f]
		var foot: Vector2 = has.chimney.at + Vector2(0.5, 0.5) - Vector2(corner)
		out.stack = Rect2(foot + way * PILLAR.y, Vector2.ZERO).expand(foot + way * PILLAR.z).grow_individual(0.04 + 0.34 * way.y, 0.04 + 0.34 * way.x, 0.04 + 0.34 * way.y, 0.04 + 0.34 * way.x)
	return out


## How far the upper floor of a house stands out to the south and to the east.
static func shift(b: Dictionary) -> Vector2:
	return Vector2(OUT, OUT) if (b.get("shapes", {}) as Dictionary).has("jetty") else Vector2.ZERO


# --- beside the house ----------------------------------------------------------------------------------------------------------------

## Does a post at this place (cells) stand under an upper floor that stands out, or in the way of a bay or a chimney?
static func in_the_way(b: Dictionary, p: Vector2) -> bool:
	var has: Dictionary = b.get("shapes", {})
	if has.is_empty():
		return false
	for what: String in ["bay", "chimney"]:
		if has.has(what):
			var off: Vector2 = p - (has[what].at + Vector2(0.5, 0.5))
			if off.length() < 1.4 or (off - Vector2.ONE * clampf((off.x + off.y) * 0.5, 0.0, SEEN)).length() < 0.9:  # (nor between it and the camera)
				return true
	return has.has("jetty") and BuildingShape.parts_of(b).any(func(r: Rect2i) -> bool: return Rect2(r).grow_individual(0.0, 0.0, OUT + 0.35, OUT + 0.35).has_point(p))


## The doors with steps of the houses that stand: the cells before and behind them -> [the middle of the door's foot, its way].
static var _doors := {}


static func stand(b: Dictionary) -> void:
	if (b.get("shapes", {}) as Dictionary).has("steps"):
		var way := Vector2((b.door_front as Vector2i) - (b.door as Vector2i))
		var row := [Vector2(b.door) + Vector2(0.5, 0.5) + way * 0.5, way]
		_doors[b.door] = row
		_doors[b.door_front] = row


static func forget() -> void:
	_doors.clear()


## How high somebody has to lift the feet on the steps of a door. `cell`: where the walker is, or where the last step came from; `place`: in cells.
static func step_up(cell: Vector2i, place: Vector2) -> float:
	var row: Variant = _doors.get(cell)
	if row == null:
		row = _doors.get(Vector2i(place.floor()))
	if row == null:
		return 0.0
	var from: Vector2 = row[0]
	var way: Vector2 = row[1]
	return _high((place - from).dot(way)) * (1.0 - smoothstep(0.42, 0.56, absf((place - from).dot(Vector2(way.y, way.x)))))


static func _high(far: float) -> float:
	var rows: Array = book().steps
	if far <= float(rows[0][0]) or far >= float(rows[-1][0]):
		return 0.0
	for i in range(1, rows.size()):
		if far < float(rows[i][0]):
			return lerpf(rows[i - 1][1], rows[i][1], (far - float(rows[i - 1][0])) / (float(rows[i][0]) - float(rows[i - 1][0])))
	return 0.0
