extends RefCounted
## World rebuild: the street doors of kit houses swing (Door3D). Found by tests/run_tests.gd.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func cases() -> Array:
	return [
		["world3d: a door's leaf comes out of its two models and swings", leaf],
		["world3d: a house's door opens, lets light out and shuts", house],
	]


func leaf() -> void:
	KitHouse._book()  # (reads the models)
	var shut: Dictionary = KitHouse._numbers["timber_door"]
	var wide: Dictionary = KitHouse._numbers["timber_door_open"]
	var d := Door3D.of("test timber", shut, wide)
	_check(not d.is_empty(), "the timber door does not come apart")
	if d.is_empty():
		return
	var all := (shut.arrays[Mesh.ARRAY_INDEX] as PackedInt32Array).size()
	var one := (d.leaf.arrays[Mesh.ARRAY_INDEX] as PackedInt32Array).size()
	_check(one + (d.wall.arrays[Mesh.ARRAY_INDEX] as PackedInt32Array).size() == all, "triangles were lost")
	_check(one > all / 4, "the leaf has only %d of %d corners" % [one, all])
	_check(absf(absf(d.angle) - PI * 0.5) < 0.2, "it opens %.0f degrees" % rad_to_deg(absf(d.angle)))
	# Turned as it was made, the leaf lies where the open model has it.
	var turn := Transform3D(Basis.IDENTITY, d.hinge) * Transform3D(Basis(Vector3.UP, d.made), Vector3.ZERO) * Transform3D(Basis.IDENTITY, -d.hinge)
	var there := {}
	for v in (wide.arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array):
		there[Vector3i((v / 0.05).round())] = true
	var off := 0
	var leaf_: PackedVector3Array = d.leaf.arrays[Mesh.ARRAY_VERTEX]
	for v in leaf_:
		var k := Vector3i(((turn * v) / 0.05).round())
		var near := false
		for x in range(-1, 2):
			for z in range(-1, 2):
				near = near or there.has(k + Vector3i(x, 0, z))
		off += int(not near)
	_check(off < leaf_.size() * 0.03, "%d of %d corners of the leaf miss the open door" % [off, leaf_.size()])
	# In the game it opens into the house (the street is at +z), clear of the middle of the way.
	var inward := Transform3D(Basis.IDENTITY, d.hinge) * Transform3D(Basis(Vector3.UP, d.angle), Vector3.ZERO) * Transform3D(Basis.IDENTITY, -d.hinge)
	for v in leaf_:
		var q := inward * v
		_check(q.z < 0.1 and absf(q.x) > 0.12, "the open leaf is in the way at %s" % q)
		if q.z >= 0.1 or absf(q.x) <= 0.12:
			break
	_check(d.hinge.x < -0.2 or d.hinge.x > 0.2, "the hinge stands in the way at %s" % d.hinge)


func house() -> void:
	KitHouse.read_sheets()
	var b := KitHouse.sample("house", "S", Vector2i.ZERO, 1, "timber", Vector2i(6, 6))
	var k := KitHouse.new()
	var stood := k.setup(b)
	_check(stood, "the house does not stand: " + k.problem)
	if stood:
		_check(not k._skin.leaf.is_empty() and k._parts.has("front_door") and not k._parts.has("front_door_open"), "its door does not swing")
		var mi: MeshInstance3D = k._parts.front_door
		var middle := mi.mesh.get_aabb().get_center()
		k.swing(1.0)
		k.step(0.1)
		var moved := (mi.transform * middle).distance_to(middle)
		_check(moved > 0.3 and moved < 1.0, "the open leaf has moved %.2f" % moved)
		var gap := k.walls().size()
		k.open("in")
		_check(k.walls().size() >= gap, "walls got lost")
		var light := k.walls()
		k.swing(0.0)
		k.step(0.1)
		_check(mi.transform.is_equal_approx(Transform3D.IDENTITY), "the leaf does not shut")
		var dark := k.walls()
		var len_ := func(all: Array[Rect2]) -> float: return all.reduce(func(s: float, r: Rect2) -> float: return s + maxf(r.size.x, r.size.y), 0.0)
		_check(len_.call(dark) > len_.call(light) + 0.9, "a shut door does not keep the light in")
	k.free()
	KitHouse.forget()
