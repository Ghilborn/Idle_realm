extends SceneTree
## Pictures of the running game in the 3D view, with their triangles and draws: use shot_game.sh, which lists the options.

const READY_FRAMES := 12  # drawn frames after everything stands, so that light grid, shadows and grass have settled
const GIVE_UP := 150.0  # seconds a place may take to be drawn

var _o := {"seed": "1", "hour": "14", "step": "2", "wait": "2", "hud": "0", "hero": "1", "sharp": "0", "cell": "", "out": "/tmp/game.png"}


func _initialize() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--"):
			_o[a.get_slice("=", 0).substr(2)] = a.substr(a.find("=") + 1) if a.contains("=") else "1"
	Settings._load().set_value("game", "graphics_quality", int(_o.step))  # (in memory only)
	_run.call_deferred()


func _run() -> void:
	var t0 := Time.get_ticks_msec()
	seed(1)
	change_scene_to_file("res://scenes/main.tscn")
	while current_scene == null or current_scene.get("view3d") == null or current_scene.get("hud") == null:
		await process_frame
	var m := current_scene
	var hero: Hero = m.hero
	await create_timer(float(_o.wait)).timeout
	hero.set_process(false)  # (stays where it is; its clock stands too)
	var hours: PackedStringArray = str(_o.hour).split(",")
	var cells: PackedStringArray = str(_o.cell).split("/")
	if str(_o.get("hole", _o.hero)) == "0":  # (the view sets it anew every frame)
		RenderingServer.frame_pre_draw.connect(_no_hole)
	print("game ready after %.0f s, hero at %s" % [(Time.get_ticks_msec() - t0) / 1000.0, hero.cell])
	for c in cells.size():
		if cells[c] != "":
			hero.teleport(_walkable(m.generator, cells[c]))
		for h in hours:
			hero.life.day_offset = World3DView.share_of(float(h)) * float(Life.data()["day_seconds"]) - hero.clock
			var name := str(_o.out).get_basename() + ("_c%d" % (c + 1) if cells.size() > 1 else "") + ("_h%s" % h if hours.size() > 1 else "") + ".png"
			await _shoot(m, hero, name, h)
	if RenderingServer.frame_pre_draw.is_connected(_no_hole):
		RenderingServer.frame_pre_draw.disconnect(_no_hole)
	quit()


func _no_hole() -> void:
	RenderingServer.global_shader_parameter_set("w3_hero", Vector4.ZERO)


func _walkable(gen: WorldGenerator, spec: String) -> Vector2i:
	var at := Vector2i(int(spec.get_slice(",", 0)), int(spec.get_slice(",", 1)))
	for r in 12:
		for dy in range(-r, r + 1):
			for dx in range(-r, r + 1):
				if maxi(absi(dx), absi(dy)) == r and gen.is_walkable(at + Vector2i(dx, dy)):
					return at + Vector2i(dx, dy)
	return at


func _shoot(m: Node, hero: Hero, path: String, hour: String) -> void:
	m.hud.visible = _o.hud == "1"
	hero.visible = _o.hero != "0"
	(m.camera as Camera2D).reset_smoothing()
	var view: World3DView = m.view3d
	var t0 := Time.get_ticks_msec()
	var until := t0 + int(GIVE_UP * 1000.0)
	var ready := false
	while not ready and Time.get_ticks_msec() < until:
		await process_frame
		ready = m.world.finish_view(m.world.view_chunks(m._view_rect()), 400000)
	print("%s: everything stands after %.0f s" % [path.get_file(), (Time.get_ticks_msec() - t0) / 1000.0])
	var calls := 0
	var triangles := 0
	for sharp: bool in ([false, true] if _o.sharp == "1" else [false]):
		view.ground.grass.work(Vector2(hero.cell), 0)
		Quality3D.apply(int(_o.step), root, view.clock, view.grid)  # (a slow machine lowers its picture by itself: put back)
		if sharp:
			root.scaling_3d_scale = 1.0
			root.msaa_3d = Viewport.MSAA_4X
		for i in READY_FRAMES:
			await process_frame
		await RenderingServer.frame_post_draw
		if not sharp:  # (of the step itself)
			calls = RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)
			triangles = RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)
	root.get_texture().get_image().save_png(path)
	if str(_o.get("parts", "0")) == "1":
		var parts := {}
		for l: Node in view.layers:
			if not l is Node3D or not (l as Node3D).visible:
				continue
			(l as Node3D).visible = false
			for i in 3:
				await process_frame
			await RenderingServer.frame_post_draw
			parts[l.name] = [calls - int(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)),
				triangles - int(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))]
			(l as Node3D).visible = true
		print("SHOT PARTS %s [draws, triangles] %s" % [path.get_file(), parts])
	print("SHOT %s seed %d cell %d,%d hour %s step %s triangles %d draws %d (%.0f s)%s" % [path, m.world_seed, hero.cell.x, hero.cell.y, hour, Quality3D.now.name, triangles, calls, (Time.get_ticks_msec() - t0) / 1000.0, "" if ready else " NOT READY: things are missing"])
