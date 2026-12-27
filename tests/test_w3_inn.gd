extends RefCounted
## World rebuild: the coaching inn (data/world3d/sets/inn_coach.json, S3-15) as the simulation sees it: two guest rooms on the ground
## floor, a desk, a bar closed on every side, a yard nobody walks in. Run from tests/run_tests.gd (cases() lists the tests).

const SIDES: Array[String] = ["S", "E", "N", "W"]
const ID := "inn_coach"

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func cases() -> Array:
	return [["world3d: the coaching inn: rooms, beds, desk and bar can be reached on all four sides", reached]]


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


## Steps' way from the street door to `to`, only through the door.
func _reaches(g: WorldGenerator, b: Dictionary, to: Vector2i) -> bool:
	var way := GridPathfinder.find_path(g, b["door_front"], to, 6)
	return not way.is_empty() and way.back() == to and way.has(b["door"])


func reached() -> void:
	_check(int(SetCatalogue.info(ID).get("since", 8)) == 9, "today's towns would take the inn")
	_check(SetCatalogue.samples() or not SetCatalogue.ids_for("inn").has(ID), "the inn is a sample: no town may take it yet")
	_check(not SetCatalogue.info(ID).is_empty(), "no finished inn")
	var g := WorldCache.shared(7, runner.get("_world_cfg"))
	g.height_provider = null
	for side in SIDES:
		var b := SetCatalogue.building_dict(ID, side, Vector2i(4000, 4600) + Vector2i(40, 0) * SIDES.find(side), 9100 + SIDES.find(side), "tavern_quarter")
		var rect: Rect2i = b["rect"]
		_check(rect.size == (Vector2i(18, 13) if side in ["S", "N"] else Vector2i(13, 18)), "%s: its rect is %s" % [side, rect])
		var rows: Array = SetCatalogue._of_plan(ID, side, "solid")
		for y in range(rect.position.y - 2, rect.end.y + 2):
			for x in range(rect.position.x - 2, rect.end.x + 2):
				var c := Vector2i(x, y)
				match SetCatalogue._at(rows, SetCatalogue.to_set(ID, side, rect, c)):  # (the floor is what Interiors lays)
					"#": g.structures[c] = WorldGenerator.Tile.WALL
					" ": g.structures[c] = WorldGenerator.Tile.GRASS
		var e: Dictionary = g.interiors.activate(b)
		_check(not e.is_empty(), "%s: Interiors lays nothing out" % side)
		if e.is_empty():
			continue
		var lay: Dictionary = e["layout"]
		_check((lay["problems"] as Array).is_empty(), "%s: %s" % [side, lay["problems"]])
		_check((lay["seats"] as Array).size() >= 20, "%s: only %d seats" % [side, lay["seats"].size()])
		for s: Dictionary in lay["seats"]:
			_check(_reaches(g, b, s.get("from", s["cell"])), "%s: no way to the %s at %s" % [side, s["tag"], s["cell"]])
		_check(lay["beds"].size() == 2, "%s: %d beds" % [side, lay["beds"].size()])
		for s: Dictionary in lay["beds"]:
			_check(int(s["floor"]) == 0 and _reaches(g, b, s["use_cell"]), "%s: no way to the bed at %s" % [side, s["cell"]])
		_check(lay["workstations"].has("cooking"), "%s: no kitchen fire" % side)
		for craft: String in lay["workstations"]:
			for w: Dictionary in lay["workstations"][craft]:
				_check(_reaches(g, b, w["use_cell"]), "%s: no way to the %s" % [side, w["tag"]])
		var counters := 0
		for p: Dictionary in lay["floors"][0]["furniture"]:
			if p["role_anchor"] == "counter":
				counters += 1
				_check(_reaches(g, b, p["staff_cell"]) and _reaches(g, b, p["use_cell"]), "%s: no way behind or before the %s" % [side, p["tag"]])
		_check(counters == 2, "%s: %d counters, wanted the bar and the desk" % [side, counters])
		var roles: Array = lay["npc_anchors"].map(func(a: Dictionary) -> String: return a["role"])
		for want: String in ["innkeeper", "maid", "cook"]:
			_check(want in roles, "%s: no work for the %s: %s" % [side, want, roles])
		for a: Dictionary in lay["npc_anchors"]:
			_check(_reaches(g, b, a["cell"]), "%s: no way for the %s to %s" % [side, a["role"], a["cell"]])
		# Guest rooms are entered by their doors only, and nobody walks in the yard.
		var guests := 0
		for i in (lay["floors"][0]["rooms"] as Array).size():
			var r: Dictionary = lay["floors"][0]["rooms"][i]
			guests += int(r["type"] == "guest_room")
			_check(_reaches(g, b, r["entry"]), "%s: no way into the %s" % [side, r["type"]])
		_check(guests == 2, "%s: %d guest rooms" % [side, guests])
		var at := func(x: int, y: int) -> Vector2i: return SetCatalogue.to_world(ID, side, rect, Vector2i(x, y))
		_check(not g.is_walkable(at.call(15, 5)) and not g.is_walkable(at.call(15, 12)), "%s: one walks in the yard" % side)
		_check(not g.relief_allows(at.call(2, 5), at.call(3, 5)) and g.relief_allows(at.call(2, 6), at.call(3, 6)), "%s: the guest room's wall or its door" % side)
		for c: Vector2i in [at.call(7, 5), at.call(8, 5), at.call(9, 5), at.call(10, 5), at.call(7, 1), at.call(7, 2), at.call(7, 3), at.call(7, 4)]:
			_check(not g.is_walkable(c), "%s: the bar is open at %s" % [side, c])
		_check(g.relief_allows(at.call(11, 5), at.call(11, 4)), "%s: the bar's swinging door is shut" % side)
