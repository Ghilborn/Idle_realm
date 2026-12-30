extends RefCounted
## World rebuild: finished buildings as the simulation sees them (SetCatalogue): turned to four sides, in the words of
## InteriorLayout, walked through with the real pathfinder. The runner finds cases() by itself.

const SIDES: Array[String] = ["S", "E", "N", "W"]
const MARGIN := 6
## A corner house made up for these tests: a notch, a room wall, a station, a stair and a bed upstairs.
const CORNER := {"types": ["test_home"], "size": [8, 7], "stories": 2, "storey": 2.6,
	"solid": ["#####   ", "#...#   ", "#...#   ", "#...####", "#......#", "#......#", "###.####"],
	"front": {"door": [3, 6], "inside": [3, 5], "floors": [
		{"rooms": [{"type": "living_room", "cells": "auto", "public": true}, {"type": "kitchen", "cells": [[5, 4], [6, 4], [5, 5], [6, 5]]}],
			"doors": [{"cell": [4, 5], "to": [5, 5]}],
			"stairs": {"cells": [[1, 3], [1, 2], [1, 1]], "foot": [1, 4], "landing": [2, 1], "dir": "N", "turn": ""},
			"furniture": [{"tag": "cooking_pot", "cell": [6, 4], "size": [1, 1], "facing": "S", "role": "workstation", "use": [6, 5], "craft": "cooking"},
				{"tag": "chair", "cell": [3, 1], "size": [1, 1], "facing": "W", "role": "seat", "at": [3.7, 1.4]}]},
		{"rooms": [{"type": "bedroom", "cells": "auto", "public": true}], "doors": [],
			"furniture": [{"tag": "bed", "cell": [5, 4], "size": [2, 1], "facing": "W", "role": "bed"}]}]}}

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func cases() -> Array:
	return [
		["world3d: which finished buildings there are", which],
		["world3d: a set's cells turn with its side", turning],
		["world3d: a set speaks the interiors' language", language],
		["world3d: every seat and station can be reached", reached],
		["world3d: two sides, one room", two_sides],
		["world3d: a set with a notch, a room wall and a stair", corner_house],
	]


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func _building(id: String, side: String, at: Vector2i) -> Dictionary:
	return SetCatalogue.building_dict(id, side, at, 9000 + SIDES.find(side), "tavern_quarter")


## Puts a set of these tests among the read ones, as a new file in data/world3d/sets would.
func _add(id: String, set_json: Dictionary) -> void:
	SetCatalogue.info("toy")  # (reads the folder first)
	SetCatalogue._sets[id] = set_json


## A flat world with the building put on grass at its rect: its walls and notches stand, its floor is what Interiors lays.
func _stand(g: WorldGenerator, b: Dictionary) -> Dictionary:
	var rect: Rect2i = b["rect"]
	var rows: Array = SetCatalogue._of_plan(b["set"], b["side"], "solid")
	for y in range(rect.position.y - 2, rect.end.y + 2):
		for x in range(rect.position.x - 2, rect.end.x + 2):
			var c := Vector2i(x, y)
			match SetCatalogue._at(rows, SetCatalogue.to_set(b["set"], b["side"], rect, c)):
				"#": g.structures[c] = WorldGenerator.Tile.WALL
				" ": g.structures[c] = WorldGenerator.Tile.GRASS
	return g.interiors.activate(b)


func _world() -> WorldGenerator:
	var g := WorldCache.shared(7, runner.get("_world_cfg"))
	g.height_provider = null
	return g


## Steps from the street to `to`, a diagonal one 1.4; -1: no way.
func _walk(g: WorldGenerator, b: Dictionary, to: Vector2i) -> float:
	var from: Vector2i = b["door_front"]
	var way := GridPathfinder.find_path(g, from, to, MARGIN)
	if way.is_empty() or way.back() != to:
		return -1.0
	if not way.has(b["door"]):
		return -1.0  # (through a wall)
	var sum := 0.0
	for c in way:
		sum += 1.4 if (c - from).length_squared() == 2 else 1.0
		from = c
	return sum


func which() -> void:
	_check(SetCatalogue.ids_for("tavern").has("tavern_hearth"), "the tavern is not listed: %s" % [SetCatalogue.ids_for("tavern")])
	_check(SetCatalogue.has("tavern") and not SetCatalogue.has("test_home") and not SetCatalogue.has(""), "which types have a set")
	_check(SetCatalogue.min_footprint("toy") == Vector2i(6, 5), "the toy's lot is %s" % SetCatalogue.min_footprint("toy"))
	_check(SetCatalogue.min_footprint("test_home") == Vector2i.ZERO, "a type without a set has a lot")
	_check(SetCatalogue.info("nothing").is_empty() and SetCatalogue.layout_of({"set": "nothing", "door_side": "+y", "rect": Rect2i()}).is_empty(), "an unknown set answers")
	_check(SetCatalogue.fits_side("tavern_hearth", "W") and not SetCatalogue.fits_side("toy", "N"), "which sides a set has a plan for")
	_add("test_corner", CORNER)
	_check(SetCatalogue.has("test_home") and SetCatalogue.min_footprint("test_home") == Vector2i(8, 7), "a new file does not bring its type")
	var small := CORNER.duplicate(true)
	small["size"] = [7, 6]
	_add("test_small", small)
	_check(SetCatalogue.min_footprint("test_home") == Vector2i(7, 6), "the smallest set does not give the lot")
	SetCatalogue._sets.erase("test_corner")
	SetCatalogue._sets.erase("test_small")


## Against SetNode, which draws the same json.
func turning() -> void:
	var at := Vector2i(-40, 70)
	for side in SIDES:
		var b := _building("tavern_hearth", side, at)
		var rect: Rect2i = b["rect"]
		var n := SetNode.new()
		n.id = "tavern_hearth"
		n.plan = SetLibrary.plan_of(side)
		n.swap = SetLibrary.swapped(side)
		n.cell = at
		_check(rect.size == (Vector2i(18, 12) if side in ["S", "N"] else Vector2i(12, 18)), "%s: its rect is %s" % [side, rect])
		_check(b["door"] == n.door() and b["inside"] == n.inside() and b["door_front"] == n.outside(), "%s: door %s, drawn at %s" % [side, b["door"], n.door()])
		_check(not rect.has_point(b["door_front"]) and rect.has_point(b["door"]) and (b["interior"] as Rect2i).has_point(b["inside"]), "%s: the door does not lead in" % side)
		_check(Interiors.FACING[b["door_side"]] == side and InteriorLayout.DIRS[InteriorLayout.DIR_NAMES.find(side)] == b["door_front"] - b["door"], "%s: it opens to %s" % [side, b["door_side"]])
		for c: Vector2i in [Vector2i(0, 0), Vector2i(3, 7), Vector2i(17, 11)]:
			var w := SetCatalogue.to_world("tavern_hearth", side, rect, c)
			_check(w == n.to_world(c) and SetCatalogue.to_set("tavern_hearth", side, rect, w) == c, "%s: %s lands on %s" % [side, c, w])
		# The pieces as SetNode gives them to the lab's walkers: the same cells, sizes, ways, and places off the middle.
		var drawn: Array = n.floors()[0].furniture
		var lay := SetCatalogue.layout_of(b)
		var mine: Array = lay["floors"][0]["furniture"]
		_check(drawn.size() == mine.size(), "%s: %d pieces, %d drawn" % [side, mine.size(), drawn.size()])
		for i in mini(drawn.size(), mine.size()):
			var p: Dictionary = mine[i]
			var d: Dictionary = drawn[i]
			var middle := Vector2(p["cell"]) + (Vector2(p["size"]) - Vector2.ONE) * 0.5 + (p["shift"] as Vector2)
			_check(p["tag"] == d.tag and p["cell"] == d.cell and p["size"] == d.size and InteriorLayout.DIRS[InteriorLayout.DIR_NAMES.find(p["facing"])] == d.way,
				"%s: %s at %s facing %s is drawn at %s" % [side, p["tag"], p["cell"], p["facing"], d.cell])
			_check(not d.has("at") or middle.is_equal_approx(d.at), "%s: %s stands at %s, drawn at %s" % [side, p["tag"], middle, d.get("at")])
		n.free()
	_check(SetCatalogue.side_of_piece("E", "N") == "W" and SetCatalogue.side_of_piece("W", "S") == "E" and SetCatalogue.side_of_piece("N", "E") == "E", "pieces face the wrong way")


## Every value of `got` must be of the kind its counterpart in `want` is; lists are held against the other's entry in that place,
## or its last.
func _alike(got: Variant, want: Variant, path: String, may_lack: Array) -> void:
	if path.contains(".between["):  # (a room's number, or "street")
		_check(got is int or got == "street", "%s is %s" % [path, got])
		return
	if typeof(got) != typeof(want):
		_check(false, "%s is a %s, not a %s" % [path, type_string(typeof(got)), type_string(typeof(want))])
		return
	if got is Dictionary:
		for k: Variant in want:
			_check(got.has(k) or k in may_lack, "%s lacks '%s'" % [path, k])
		for k: Variant in got:
			_check(want.has(k) or k in may_lack, "%s has '%s' of its own" % [path, k])
			if want.has(k):
				_alike(got[k], want[k], "%s.%s" % [path, k], may_lack)
	elif got is Array and not (want as Array).is_empty():
		for i in (got as Array).size():
			_alike(got[i], want[mini(i, want.size() - 1)], "%s[%d]" % [path, i], may_lack)


func language() -> void:
	_add("test_corner", CORNER)
	var tavern := InteriorLayout.generate({"id": 5, "type": "tavern", "rect": Rect2i(100, 100, 18, 12), "door": Vector2i(108, 111), "facing": "S", "stories": 2}, 77)
	var house := InteriorLayout.generate({"id": 5, "type": "house", "rect": Rect2i(100, 100, 18, 12), "door": Vector2i(108, 111), "facing": "S", "stories": 2}, 77)
	_check(not tavern["workstations"].is_empty() and not house["beds"].is_empty() and house["floors"][0]["doors"].size() > 1, "the generated ones to compare with are too bare")
	# (keys only some entries have: an anchor at a piece; a stair that turns or ends in a wall row; which crafts there are)
	var may_lack := ["piece", "from", "turn", "foot_in", "landing_in", "side_landing", "cooking", "baking", "ageing"]
	for side in SIDES:
		var b := _building("tavern_hearth", side, Vector2i(10, 20))
		var lay := Interiors.layout_of(b)
		_check(not lay.is_empty(), "%s: Interiors has no layout for it" % side)
		if lay.is_empty():
			continue
		_alike(lay, tavern, "tavern " + side, may_lack)
		_alike(lay["floors"], house["floors"], "tavern floors " + side, may_lack)
		_check(lay["id"] == b["sid"] and lay["type"] == "tavern" and lay["rect"] == b["rect"], "%s: it is %s %s %s" % [side, lay["id"], lay["type"], lay["rect"]])
		var street: Dictionary = lay["floors"][0]["doors"][0]
		_check(street["kind"] == "street" and street["cell"] == b["door"] and street["to"] == b["inside"] and InteriorLayout.DIRS[InteriorLayout.DIR_NAMES.find(street["dir"])] == b["inside"] - b["door"], "%s: its street door is %s" % [side, street])
		_check((lay["problems"] as Array).is_empty(), "%s: %s" % [side, lay["problems"]])
		var roles: Array = lay["npc_anchors"].map(func(a: Dictionary) -> String: return a["role"])
		_check(roles == ["innkeeper", "barmaid", "cook"], "%s: work for %s" % [side, roles])
		_check(Interiors.layout_of(b) == lay and is_same(Interiors.layout_of(b), lay), "%s: the layout is not kept" % side)
	for side: String in ["S", "E"]:
		var lay := Interiors.layout_of(_building("test_corner", side, Vector2i(10, 20)))
		_check(not lay.is_empty(), "the corner house %s has no layout" % side)
		_alike(lay, house, "corner house " + side, may_lack)
		if not lay.is_empty():
			_alike(lay["beds"], house["beds"], "corner house beds " + side, may_lack)
	# Without `set` nothing changes: the same building is laid out as before.
	var plain := _building("tavern_hearth", "S", Vector2i(10, 20))
	plain.erase("set")
	_check((Interiors.layout_of(plain)["floors"] as Array).size() >= 1 and Interiors.layout_of(plain)["floors"][0]["furniture"].size() != Interiors.layout_of(_building("tavern_hearth", "S", Vector2i(10, 20)))["floors"][0]["furniture"].size(),
		"a building without a set gets the set's rooms")
	# The dictionary has what a town gives its buildings.
	var town: Dictionary = {}
	for t: Dictionary in _world().town.buildings:
		if t["type"] == "tavern" and t.has("interior"):
			town = t
	var b := _building("tavern_hearth", "S", Vector2i(10, 20))
	_check(not town.is_empty(), "no tavern in the town")
	for k: String in town:
		if not k in ["seats", "yard", "shape", "parts", "notches"]:
			_check(b.has(k) and typeof(b[k]) == typeof(town[k]), "the building's '%s' is %s, in a town %s" % [k, b.get(k), town[k]])
	_check(b["open_at_night"], "the tavern locks at night")
	SetCatalogue._sets.erase("test_corner")


func reached() -> void:
	var g := _world()
	for side in SIDES:
		var b := _building("tavern_hearth", side, Vector2i(4000, 4000) + Vector2i(40, 0) * SIDES.find(side))
		var e := _stand(g, b)
		_check(not e.is_empty(), "%s: Interiors lays nothing out" % side)
		if e.is_empty():
			continue
		var lay: Dictionary = e["layout"]
		var f0: Dictionary = lay["floors"][0]
		_check((e["soft"] as Dictionary).is_empty(), "%s: furniture stands in the way in: %s" % [side, e["soft"]])
		_check((lay["seats"] as Array).size() >= 35, "%s: only %d seats" % [side, lay["seats"].size()])
		for s: Dictionary in lay["seats"]:
			_check(_walk(g, b, s.get("from", s["cell"])) > 0.0, "%s: no way to the %s at %s" % [side, s["tag"], s["cell"]])
		_check(lay["workstations"].has("cooking"), "%s: no kitchen fire" % side)
		for craft: String in lay["workstations"]:
			for w: Dictionary in lay["workstations"][craft]:
				_check(_walk(g, b, w["use_cell"]) > 0.0, "%s: no way to the %s" % [side, w["tag"]])
		for p: Dictionary in f0["furniture"]:
			if Interiors.blocks(p):
				# (goods piled up behind others in the store room are looked at only: nobody works at them)
				var pile: bool = p["role_anchor"] == "" and p["tag"] in ["crate", "barrel", "keg"]
				_check(_walk(g, b, p["use_cell"]) > 0.0 or (pile and p["use_cell"] == InteriorLayout.NONE), "%s: no way to use the %s at %s from %s" % [side, p["tag"], p["cell"], p["use_cell"]])
				for c in Interiors.piece_cells(p):
					_check(not g.is_walkable(c), "%s: one walks through the %s at %s" % [side, p["tag"], c])
			if p["role_anchor"] == "counter":
				_check(p["staff_cell"] != InteriorLayout.NONE and _walk(g, b, p["staff_cell"]) > 0.0, "%s: no way behind the bar" % side)
		for a: Dictionary in lay["npc_anchors"]:
			_check(_walk(g, b, a["cell"]) > 0.0 and g.interiors.room_at(a["cell"]) == int(a["room"]), "%s: no way for the %s to %s" % [side, a["role"], a["cell"]])
		for r: Dictionary in f0["rooms"]:
			_check(_walk(g, b, r["entry"]) > 0.0 and (r["cells"] as Array).has(r["entry"]), "%s: no way into the %s" % [side, r["type"]])
		# How he works the pot: before it, looking at it (Hero.piece_stand).
		for p: Dictionary in f0["furniture"]:
			if p["tag"] == "cooking_pot":
				var st := Hero.piece_stand(lay, p)
				_check(st["cell"] == p["use_cell"] and Rect2i(p["cell"], p["size"]).has_point(st["face"]), "%s: at the fire he stands at %s facing %s" % [side, st["cell"], st["face"]])


func two_sides() -> void:
	var g := _world()
	var far := {}
	var pieces := {}
	for side: String in ["S", "E", "N", "W"]:
		var b := _building("tavern_hearth", side, Vector2i(4000, 4200) + Vector2i(40, 0) * SIDES.find(side))
		var lay: Dictionary = _stand(g, b).get("layout", {})
		pieces[side] = lay["floors"][0]["furniture"].size()
		var all: Array = []
		for s: Dictionary in lay["seats"]:
			all.append(snappedf(_walk(g, b, s.get("from", s["cell"])), 0.1))
		for w: Dictionary in lay["workstations"]["cooking"]:
			all.append(snappedf(_walk(g, b, w["use_cell"]), 0.1))
		for p: Dictionary in lay["floors"][0]["furniture"]:
			if p["staff_cell"] != InteriorLayout.NONE:
				all.append(snappedf(_walk(g, b, p["staff_cell"]), 0.1))
		all.sort()  # (the cells of a booth are listed the other way round)
		far[side] = all
	for pair: Array in [["S", "E"], ["N", "W"]]:
		_check(pieces[pair[0]] == pieces[pair[1]], "%s has %d pieces, %s %d" % [pair[0], pieces[pair[0]], pair[1], pieces[pair[1]]])
		_check(far[pair[0]] == far[pair[1]], "the ways from the street differ:\n%s %s\n%s %s" % [pair[0], far[pair[0]], pair[1], far[pair[1]]])


func corner_house() -> void:
	_add("test_corner", CORNER)
	var g := _world()
	for side: String in ["S", "E"]:
		var b := _building("test_corner", side, Vector2i(4000, 4400) + Vector2i(40, 0) * SIDES.find(side))
		var rect: Rect2i = b["rect"]
		var at := func(x: int, y: int) -> Vector2i: return SetCatalogue.to_world("test_corner", side, rect, Vector2i(x, y))
		# The floor rectangles hold exactly the `.` cells, each once; the outline's parts everything but the notch.
		for want: Array in [["inner_parts", "."], ["parts", ".#"], ["notches", " "]]:
			var seen := {}
			for r: Rect2i in b[want[0]]:
				for y in range(r.position.y, r.end.y):
					for x in range(r.position.x, r.end.x):
						_check(not seen.has(Vector2i(x, y)), "%s: %s twice in %s" % [side, Vector2i(x, y), want[0]])
						seen[Vector2i(x, y)] = true
			for y in 7:
				for x in 8:
					_check(seen.has(at.call(x, y)) == String(want[1]).contains(String(CORNER["solid"][y])[x]), "%s: cell %d,%d and %s" % [side, x, y, want[0]])
		var e := _stand(g, b)
		_check(not e.is_empty(), "%s: Interiors lays nothing out" % side)
		if e.is_empty():
			continue
		_check(not g.is_walkable(at.call(4, 2)) and g.is_walkable(at.call(6, 1)), "%s: the wall by the notch or the yard in it" % side)
		_check(not g.relief_allows(at.call(4, 4), at.call(5, 4)) and g.relief_allows(at.call(4, 5), at.call(5, 5)), "%s: the kitchen's wall or its door" % side)
		_check(_walk(g, b, at.call(6, 5)) > 0.0, "%s: no way to the stove" % side)
		_check(e["layout"]["seats"].size() == 1 and _walk(g, b, at.call(3, 1)) > 0.0, "%s: no way to the chair" % side)
		# Up the stair, from its foot only.
		var flight: Dictionary = e["flight"]
		_check(not flight.is_empty() and flight["cells"].back() == at.call(1, 1) and flight["dir"] == SetCatalogue.side_of_piece(side, "N"), "%s: the flight is %s" % [side, flight])
		_check(_walk(g, b, at.call(1, 1)) > 0.0 and not g.relief_allows(at.call(2, 2), at.call(1, 2)), "%s: the stair is not climbed, or from its side" % side)
		_check(Upstairs.floors(b) == 2 and Upstairs.landing(b, 0) == at.call(2, 1), "%s: %d floors" % [side, Upstairs.floors(b)])
		var tiles := {}
		for y in 7:
			for x in 8:
				var t := Interiors.upper_tile(b, 1, at.call(x, y))
				tiles[t] = int(tiles.get(t, 0)) + 1
		# (21 cells within the walls: 3 stair, of which the top step is walked, and 2 of bed; 9 cells of notch)
		_check(tiles.get(WorldGenerator.Tile.FLOOR, 0) == 17 and tiles.get(WorldGenerator.Tile.BUILDING, 0) == 2 and tiles.get(WorldGenerator.Tile.VOID, 0) == 2 + 9,
			"%s: upstairs %s" % [side, tiles])
		var bed: Dictionary = e["layout"]["beds"][0]
		_check(bed["floor"] == 1 and Rect2i(bed["cell"], bed["size"]).has_point(at.call(6, 4)) and Interiors.upper_tile(b, 1, bed["use_cell"]) == WorldGenerator.Tile.FLOOR, "%s: the bed %s" % [side, bed])
	SetCatalogue._sets.erase("test_corner")
