extends RefCounted
## World rebuild, the space maths (GUIDE.md 3.2 in docs/plans/world_rebuild): cells, 2D pixels and 3D units turn into each
## other, and the 3D camera sees a cell exactly where the 2D view draws it. Run from tests/run_tests.gd.

var runner: Object

const FAR_ORIGIN := Vector2i(-150000, 20000)  # upper floors lie this far out


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


## 20 cells round `middle`, always the same ones.
func _cells(middle: Vector2i) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	for i in 20:
		out.append(middle + Vector2i(i * 37 % 41 - 20, i * 23 % 47 - 23))
	return out


func cells_and_units() -> void:
	var before := Iso3D.origin
	for origin: Vector2i in [Vector2i.ZERO, FAR_ORIGIN]:
		Iso3D.origin = origin
		for cell in _cells(origin):
			var p := Iso3D.at(cell, 1.5)
			var back := Vector2i(floori(p.x), floori(p.z)) + origin
			_check(back == cell, "cell %s became %s and came back as %s" % [cell, p, back])
			_check(is_equal_approx(p.y, 1.5), "cell %s: height %f (1.5 wanted)" % [cell, p.y])
			_check(is_equal_approx(p.x - floorf(p.x), 0.5) and is_equal_approx(p.z - floorf(p.z), 0.5), "cell %s: %s is not the middle of a unit" % [cell, p])
	Iso3D.origin = Vector2i.ZERO
	for cell in _cells(Vector2i.ZERO):
		var px := Vector2((cell.x - cell.y) * 32.0, (cell.x + cell.y) * 16.0)
		_check(Iso3D.from_px(px, Vector2.ZERO).distance_to(Iso3D.at(cell)) < 0.0001, "pixel %s is not at cell %s" % [px, cell])
	_check(absf(Iso3D.up_of_px(84.0) - 2.1433) < 0.001, "a storey of 84 pixels is %f units" % Iso3D.up_of_px(84.0))
	Iso3D.origin = before


## The projection done by hand from GUIDE.md 3.2: orthographic, rotation (-30, 45, 0) degrees, 45.2548 pixels a unit.
func camera_agrees() -> void:
	var before := Iso3D.origin
	Iso3D.origin = Vector2i.ZERO
	var turn := Basis.from_euler(Vector3(deg_to_rad(-30.0), deg_to_rad(45.0), 0.0))
	var zero := Iso3D.at(Vector2i.ZERO)
	for cell in _cells(Vector2i.ZERO):
		var d := Iso3D.at(cell) - zero
		var seen := Vector2(d.dot(turn.x), -d.dot(turn.y)) * 45.254834
		var drawn := Vector2((cell.x - cell.y) * 32.0, (cell.x + cell.y) * 16.0)
		_check(seen.distance_to(drawn) < 0.01, "cell %s: the 3D camera sees %s, the 2D view draws %s" % [cell, seen, drawn])
	var cam := Camera3D.new()
	Iso3D.aim(cam, zero, 1280.0)
	_check(cam.basis.is_equal_approx(turn), "Iso3D.aim turns the camera to %s" % cam.rotation_degrees)
	_check(cam.projection == Camera3D.PROJECTION_ORTHOGONAL and absf(cam.size * 45.254834 - 1280.0) < 0.01, "Iso3D.aim: size %f" % cam.size)
	cam.free()
	Iso3D.origin = before
