extends RefCounted
## World rebuild: the hero's boat (Boat3D) and the travellers on the trade roads (RoadFolk). Run from tests/run_tests.gd (cases() lists the tests).

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func cases() -> Array:
	return [
		["world3d: the boat's bow and its oars point where they should", bow_and_oars],
		["world3d: the hero's hands reach the oars through the whole stroke", hands_reach],
		["world3d: a wagon finds the long way along a road and not along its side paths", long_way],
		["world3d: each trader party has its own horse and canopy colour", looks],
	]


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func bow_and_oars() -> void:
	for i in 16:
		var way := Vector2.from_angle(TAU * i / 16.0)
		_check(Boat3D.way_of(Boat3D.yaw_to(way)).distance_to(way) < 0.001, "the bow turned to %s points to %s" % [way, Boat3D.way_of(Boat3D.yaw_to(way))])
		var x := Basis(Vector3.UP, Boat3D.yaw_to(way)).x
		_check(Vector2(x.x, x.z).distance_to(way) < 0.001, "the model's +x is not its bow at %s" % way)
	for s: float in [1.0, -1.0]:
		for dip: float in [0.0, 0.5, 1.0]:
			var out := Vector3(0.2, -0.5, 0.84 * s).normalized()
			var b := Boat3D._oar_basis(out, dip)
			_check(b.x.distance_to(out) < 0.001 and absf(b.determinant() - 1.0) < 0.001, "an oar is bent or mirrored (side %s, dip %s)" % [s, dip])


func hands_reach() -> void:
	# His shoulders are 1.35 units over the hatch and 0.17 to each side, 0.45 over his hips; he leans with the stroke (BoatPose). An arm is 0.55 long with the hand.
	var far := 0.0
	for i in 24:
		var beat := i / 24.0
		for s: float in [1.0, -1.0]:
			var swing := -cos(beat * TAU) * 0.29
			var down := lerpf(0.34, 0.565, smoothstep(-0.25, 0.35, sin(beat * TAU)))
			var out := Vector3(-sin(swing) * cos(down), -sin(down), cos(swing) * cos(down) * s)
			var hand := Vector3(Boat3D.PIN.x, Boat3D.PIN.y + Boat3D.PIVOT, Boat3D.PIN.z * s) - out * Boat3D.IN
			var rocks := -cos(beat * TAU)
			var bent := deg_to_rad(9.0 + 15.0 * rocks)
			var shoulder := Boat3D.ROWS_AT + Vector3(0.10 * rocks + 0.45 * sin(bent), 0.855 + 0.45 * cos(bent), 0.17 * s)
			far = maxf(far, hand.distance_to(shoulder))
			_check(hand.z * s > 0.0, "the hands cross at beat %.2f" % beat)
	_check(far < 0.60, "a hand is %.2f units from its shoulder" % far)


func long_way() -> void:
	var there := {}
	for x in 60:
		there[Vector2i(x, x / 3)] = true
		there[Vector2i(x, x / 3 + 1)] = true
	for y in 12:
		there[Vector2i(30, 11 + y)] = true  # a path that leaves it
	var a: Vector2i = RoadFolk._last(there, Vector2i(31, 10))[0]
	var found := RoadFolk._last(there, a)
	var b: Vector2i = found[0]
	_check(absi(a.x - b.x) >= 58, "it runs from %s to %s" % [a, b])
	var n := 0
	var c := b
	while c != a and n < 200:
		c = found[1][c]
		n += 1
	_check(c == a and n < 70, "the way back takes %d steps" % n)
	var line := PackedVector2Array([Vector2.ZERO, Vector2(3, 0), Vector2(3, 4)])
	_check(is_equal_approx(RoadFolk.length_of(line), 7.0), "its length is %.2f" % RoadFolk.length_of(line))
	_check((RoadFolk.along(line, 5.0)[0] as Vector2).distance_to(Vector2(3, 2)) < 0.001, "5 units along it lies %s" % RoadFolk.along(line, 5.0)[0])


## Every party gets a coat and a canopy of its own by chance, never those of the one before it, and all of them come up.
func looks() -> void:
	var folk := RoadFolk.new()
	folk._rng.seed = 3
	var coats := {}
	var dyes := {}
	var was := {}
	for i in 120:
		var now := folk._looks()
		_check(now.coat != was.get("coat") and now.dye != was.get("dye"), "party %d looks like the one before it: %s" % [i, now])
		coats[now.coat] = true
		dyes[now.dye] = true
		was = now
	_check(coats.size() == (Horses.data()["coats"] as Array).size() and dyes.size() == PieceLayer.DYES.size(), "%d coats and %d canopies came up" % [coats.size(), dyes.size()])
	folk.free()
