extends RefCounted
## World rebuild: finished buildings (sets) in Godot. Sides, probes in a swapped set, opening. Run from tests/run_tests.gd.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func _node(id: String, side: String, at: Vector2i) -> SetNode:
	var n := SetNode.new()
	n.by_itself = false
	n.setup(id, side, at, 3)
	return n


## Door, inside and street cells of a set on all four sides of a street, worked out by hand for the toy (6 x 5, door (3, 4)) and
## read from the json for the tavern, whose back plan has its door in the north wall.
func sides() -> void:
	var at := Vector2i(100, 200)
	var s := _node("toy", "S", at)
	_check(s.door() == at + Vector2i(3, 4) and s.inside() == at + Vector2i(3, 3) and s.outside() == at + Vector2i(3, 5), "toy S: door %s, outside %s" % [s.door(), s.outside()])
	_check(s.size == Vector2i(6, 5), "toy S is %s" % s.size)
	var e := _node("toy", "E", at)
	_check(e.door() == at + Vector2i(4, 3) and e.outside() == at + Vector2i(5, 3), "toy E: door %s, outside %s" % [e.door(), e.outside()])
	_check(e.size == Vector2i(5, 6), "toy E is %s" % e.size)
	for n: SetNode in [s, e]:  # the corner of the set lies on the corner of its first cell, and the door's cell under the door
		_check(n.spot(Vector3.ZERO).is_equal_approx(Iso3D.at(at) - Vector3(0.5, 0, 0.5)), "%s: the corner is at %s" % [n.swap, n.spot(Vector3.ZERO)])
		_check(n.spot(Vector3(3.5, 0, 4.5)).is_equal_approx(Iso3D.at(n.door())), "%s: the door is drawn at %s" % [n.swap, n.spot(Vector3(3.5, 0, 4.5))])
		_check(n.to_set(n.to_world(Vector2i(2, 1))) == Vector2i(2, 1), "cells do not turn back")
		n.free()
	var d := SetLibrary.info("tavern_hearth")
	for side: String in ["S", "E", "N", "W"]:
		var plan := SetLibrary.plan_of(side)
		_check(plan == ("back" if side in ["N", "W"] else "front"), "%s uses the %s plan" % [side, plan])
		var door: Array = d[plan].door
		var wall := {"S": door[1] == d.size[1] - 1, "E": door[1] == d.size[1] - 1, "N": door[1] == 0, "W": door[1] == 0}
		_check(wall[side], "tavern %s: the door %s is not in the street's wall" % [side, door])


## A place in a swapped room gets the light of the same place in the unswapped room, its x and z sides changed over; only the sun,
## which does not turn with the house, comes from its own bake.
func swapped_probes() -> void:
	var pr: SetProbes = SetLibrary.light("toy", "front").probes["in"]
	var fires: Array[Vector3] = [Vector3(2, 1, 0.5), Vector3(1, 0.8, 0.4), Vector3.ZERO, Vector3(0.1, 0.2, 0.3), Vector3.ZERO, Vector3.ZERO]
	for p: Vector3 in [Vector3(1.2, 0.8, 1.5), Vector3(3.1, 0.9, 2.2), Vector3(4.7, 1.3, 3.6)]:
		var a := pr.read(p, fires, false)
		var b := pr.read(p, fires, true)
		for f in 6:
			var g: int = [4, 5, 2, 3, 0, 1][f]
			_check(b[f].is_equal_approx(a[g]), "probe at %s: side %d swapped is %s, wanted %s" % [p, f, b[f], a[g]])
	var near := pr.read(Vector3(3.0, 0.8, 1.6), fires)
	var far := pr.read(Vector3(1.0, 0.8, 3.8), fires)
	_check(near[5].x > far[5].x * 1.5, "beside the hearth it is no brighter (%s) than in the corner (%s)" % [near[5], far[5]])


func opens() -> void:
	var want := {"base": [0, 0, 0], "stub": [0, 0, 0], "front_wall": [0, 1, 0], "roof_0": [0, 1, 1], "up_front": [0, 1, 1], "in_furniture_m": [1, 0, 1], "up_in_room": [1, 1, 0]}
	for n: String in want:
		for i in 3:
			var state: String = ["closed", "in", "up_in"][i]
			_check(SetNode.goal(n, state) == float(want[n][i]), "%s when %s: %s" % [n, state, SetNode.goal(n, state)])
	var s := _node("toy", "S", Vector2i.ZERO)
	_check(s.part_node("roof_0").visible and not s.part_node("in_walls").visible, "closed: the roof is off or the room shows")
	s.open("in")
	s.step(0.06)
	_check(s.gone("roof_0") > s.gone("roof_3"), "the front eave (%.2f) does not go before the ridge (%.2f)" % [s.gone("roof_0"), s.gone("roof_3")])
	for i in 60:
		s.step(1.0 / 60.0)
	_check(not s.busy() and not s.part_node("roof_0").visible and s.part_node("in_walls").visible and s.part_node("stub").visible, "after a second the room is not open")
	s.open("closed")
	for i in 60:
		s.step(1.0 / 60.0)
	_check(s.part_node("roof_0").visible and not s.part_node("in_walls").visible, "it does not close again")
	s.lamps = 0.0
	s.step(0.01)
	_check((s.fire.A as Vector3).x > 0.3 and (s.fire.B as Vector3) == Vector3.ZERO, "by day the hearth %s and the lamps %s" % [s.fire.A, s.fire.B])
	s.free()


## A set with a raised floor: somebody who walks from the street over its steps to the door and on goes up without a jump, both ways round,
## and nobody beside the steps is lifted.
func raised_steps() -> void:
	for side: String in ["S", "E"]:
		var n := _node("villa_terrace", side, Vector2i(40, 60))
		var top := n.raised()
		_check(top > 0.5, "the terrace lies %s over the street" % top)
		var way := Vector2(n.inside() - n.door())
		var from := Vector2(n.outside()) + Vector2(0.5, 0.5)
		var last := SetNode.step_up(n.outside() - Vector2i(way), from - way * 0.5, 0.0)
		_check(absf(last) < 0.01, "%s: already %s up on the street" % [side, last])
		for i in range(0, 101):  # from the street cell to the terrace: the floors rise by `top` between the two cells
			var t := i / 100.0
			var up := top * t + SetNode.step_up(n.outside(), from + way * t, top * t)
			if i > 0:
				_check(up - last > -0.001 and up - last < 0.05, "%s: from %.2f to %.2f at %.2f" % [side, last, up, t])
			last = up
		_check(absf(last - top) < 0.001, "%s: ends at %s" % [side, last])
		var across := Vector2(way.y, way.x)
		_check(SetNode.step_up(n.outside() + Vector2i(across), from + across * 1.1, 0.0) == 0.0, "%s: lifted beside the steps" % side)
		n.free()
		_check(SetNode._steps.is_empty(), "steps of a building that is gone")


## A sample that waits for the owner's yes is known, and taken by nobody.
func waits() -> void:
	for id: String in SetCatalogue.ids():
		if bool(SetCatalogue.info(id).get("waits", false)):
			for type: String in SetCatalogue.info(id).types:
				_check(not id in SetCatalogue.ids_for(type), "%s stands in the towns already" % id)


## Adobe on the light of the timber house: other walls, the boards joined; what a set has not, it does not wear. The joined floors are of the .glb that is there now.
func joined_floors() -> void:
	var some := 0
	for f in DirAccess.get_files_at("res://data/world3d/sets"):
		var id := f.get_basename()
		if not SetLibrary.wears(id, "adobe"):
			continue
		for plan: String in ["front", "back"]:
			var glb := SetLibrary.FILES % [id, "%s_%s.glb" % [id, plan]]
			if not ResourceLoader.exists(glb):
				continue
			some += 1
			var file := SetLibrary.floors_file(id, plan)
			_check(ResourceLoader.exists(file) and load(file).get_meta("made_from") == FileAccess.get_md5(glb), "%s %s was baked again: run tools/world3d/join_floors.gd -- %s" % [id, plan, id])
	_check(some >= 6, "only %d plans can wear adobe" % some)
	var n := _node("tavern_gable", "S", Vector2i(100, 200))
	var was: Mesh = n._parts["in_floor"].mesh
	var walls: Material = n._parts["in_walls"].material_override
	n.wear("log")
	_check(n.skin == "" and n._parts["in_walls"].material_override == walls, "the game puts logs on, which nobody has approved")
	n.wear("adobe")
	n._take_floors(true)
	_check(n._parts["in_floor"].mesh != was and n._parts["in_walls"].material_override != walls, "adobe changes nothing")
	_check(n._parts["in_furniture"].material_override == SetLibrary.material("tavern_gable", "front", false, "in_furniture"), "the furniture is of clay too")
	_check(n._parts["in_floor"].mesh.get_aabb().size.distance_to(was.get_aabb().size) < 0.1, "the joined floor has another size")
	n.free()
	_check(SetCatalogue.dress_for("tavern_gable", ["desert"], Vector2(0.3, 0.3)).skin == "adobe", "in the desert the tavern is not of adobe")
	_check(SetCatalogue.dress_for("tavern_gable", ["town"], Vector2(0.3, 0.3)).skin != "adobe", "adobe in a green town")
	_check(SetCatalogue.dress_for("castle_court", ["desert"], Vector2(0.9, 0.3)).skin == "sandstone", "the desert's castle is not of sandstone")


## Every kind of part that a bake gives a picture array of its own (TWIN in tools/world3d/setkit/models.py) is known to the game: a
## missing one is drawn with the wall pictures (crates, sacks and washing were, until December 2026).
func twins() -> void:
	var line := ""
	for l in FileAccess.get_file_as_string("res://tools/world3d/setkit/models.py").split("\n"):
		if l.begins_with("TWIN = {"):
			line = l.trim_prefix("TWIN = ").replace("'", "\"")
	var made: Variant = JSON.parse_string(line)
	_check(made is Dictionary and not (made as Dictionary).is_empty(), "TWIN not found in setkit/models.py")
	if made is Dictionary:
		for array: String in made:
			_check(SetLibrary.TWINS.get(made[array], "") == array, "parts named *%s belong to %s, the game takes %s" % [made[array], array, SetLibrary.TWINS.get(made[array], "library")])
