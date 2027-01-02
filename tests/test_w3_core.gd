extends RefCounted
## World rebuild, the space maths (GUIDE.md 3.2 in docs/plans/world_rebuild): cells, 2D pixels and 3D units turn into each
## other, and the 3D camera sees a cell exactly where the 2D view draws it. Run from tests/run_tests.gd.

var runner: Object

const FAR_ORIGIN := Vector2i(-150000, 20000)  # upper floors lie this far out


func _init(the_runner: Object) -> void:
	runner = the_runner


func cases() -> Array:
	return [
		["world3d: upstairs is above", upstairs_is_above],
		["world3d: moving the origin moves nothing on the screen", origin_moves],
		["world3d: what the screen shows is laid first", screen_first],
	]


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


## 20 cells round `middle`, always the same ones.
func _cells(middle: Vector2i) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	for i in 20:
		out.append(middle + Vector2i(i * 37 % 41 - 20, i * 23 % 47 - 23))
	return out


## A tall phone: two chunks up the screen come before two chunks beside it.
func screen_first() -> void:
	var seen := Vector2(760.0, 1350.0)
	var up := World3DView.off_screen(Vector2(-16, -16), seen)
	_check(up < 1.0 and up < World3DView.off_screen(Vector2(16, -16), seen), "the ground at the upper rim waits for what nobody sees")
	_check(World3DView.off_screen(Vector2.ZERO, seen) == 0.0, "the hero's own ground is not the first")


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


func upstairs_is_above() -> void:
	var before := Iso3D.origin
	Iso3D.origin = Iso3D.origin_for(Vector2i(300, -200))
	for cell in _cells(Vector2i(300, -200)):
		for f: int in [1, 2]:
			var up := Iso3D.place(Upstairs.on_floor(cell, f), 0.25)
			var want: Vector3 = Iso3D.at(cell, 0.25) + Vector3.UP * Iso3D.STOREY * f
			_check(up.is_equal_approx(want), "floor %d over %s is at %s, not %s" % [f, cell, up, want])
		_check(World3DView.ground_of(Upstairs.on_floor(cell, 1)) == cell, "%s has another ground" % cell)
		_check(Iso3D.place(cell, 0.5) == Iso3D.at(cell, 0.5), "%s on the map" % cell)
	for cell: Vector2i in [Vector2i.ZERO, Vector2i(383, -385), Vector2i(-5000, 100123)]:
		var d := (Iso3D.origin_for(cell) - cell).abs()
		_check(maxi(d.x, d.y) <= Iso3D.ORIGIN_STEP / 2 and Iso3D.ORIGIN_STEP / 2 < Iso3D.REBASE, "the origin for %s is %s away" % [cell, d])
	Iso3D.origin = before


## Everything in a running view, seen from the hero, before and after the origin moves.
func origin_moves() -> void:
	var root: Node = runner.get("root")
	var g := WorldCache.shared(7, runner.get("_world_cfg"))
	var world := WorldMap.new()
	world.draws = false
	var cfg: Dictionary = (runner.get("_world_cfg") as Dictionary).duplicate()
	cfg["load_radius_chunks"] = 1
	world.setup(g, cfg)
	root.add_child(world)
	var hero := Hero.new()
	world.add_child(hero)
	hero.setup(world, g.town.spawn_cell, (runner.get("_hero_cfg") as Dictionary).duplicate(true), 5, Personality.from_ids([]))
	var cam := Camera2D.new()
	hero.add_child(cam)
	var before := Iso3D.origin
	var view := World3DView.new()
	view.setup(world, hero, cam)
	root.add_child(view)
	var city := SettlementStreamer.new()
	root.add_child(city)
	city.setup(world, g.town)
	view.listen(city)
	world.on_hero_moved(hero.cell, hero.reveal_radius())
	city.flush()
	var t0 := Time.get_ticks_msec()
	var turns := 0
	while turns < 200 or not view._jobs.is_empty() and Time.get_ticks_msec() - t0 < 30000:  # (some is made on other threads: a busy computer needs longer)
		if turns >= 200:
			OS.delay_msec(5)
		turns += 1
		view.work(100000)
		for layer in view.layers:
			layer.step(0.1)
	view.grid._drawn_corner = Vector2(3, 3)
	var lamp := view.grid.add(Vector2(4.5, 6.5), Color.WHITE, 5.0)
	view.grid.set_walls(self, [Rect2(1, 2, 3, 0.3)] as Array[Rect2])
	var seen := _seen(view)
	_check(seen.size() > 30, "only %d things to look at" % seen.size())
	for to: Vector2i in [Iso3D.origin + Vector2i(768, -1536), Iso3D.origin + Vector2i(1, 7), Iso3D.origin]:
		var by := Vector2(Iso3D.origin - to)
		var rect := view.grid._drawn_corner
		view.move_origin(to)
		_check(Iso3D.origin == to, "the origin is %s" % Iso3D.origin)
		var now := _seen(view)
		var worst := 0.0
		var who := ""
		for k: Object in seen:
			var d: float = (seen[k] as Vector2).distance_to(now.get(k, Vector2.INF))
			if d > worst:
				worst = d
				var of: Node = (k as Node).get_parent()
				who = "%s of %s (%s)" % [k, of, of.get_script().resource_path if of.get_script() != null else ""]
		_check(worst < 0.01, "%s moved %.3f px" % [who, worst])
		_check(view.grid._drawn_corner == rect + by, "the drawn light stays behind")
	var home := Vector2(view.place_of(hero).x, view.place_of(hero).z)
	_check(view.grid._lamps[lamp].at.distance_to(home) < 100.0 and (view.grid._walls[self][0] as Rect2).position == view.grid._lamps[lamp].at - Vector2(3.5, 4.5), "lamps and walls moved together")
	city.free()
	world.view_3d = null
	view.free()
	world.free()
	Iso3D.origin = before
	Grey3D.drop_material()


## Where every mesh of the view is on the screen, from the hero's feet, in pixels. (No tree in the test runner: reckoned by hand.)
func _seen(view: World3DView) -> Dictionary:
	var out := {}
	var turn := Basis.from_euler(Iso3D.TILT * PI / 180.0)
	var from := view.place_of(view.hero)
	for n: Node in view.find_children("*", "MeshInstance3D", true, false):
		var t := Transform3D.IDENTITY
		var p := n
		while p is Node3D and p != view:
			t = (p as Node3D).transform * t
			p = p.get_parent()
		if n.is_queued_for_deletion():
			continue
		var d := t.origin - from
		out[n] = Vector2(d.dot(turn.x), -d.dot(turn.y)) * Iso3D.PX
	return out
