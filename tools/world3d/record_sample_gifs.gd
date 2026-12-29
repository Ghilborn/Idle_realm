extends SceneTree
## Records smooth animation frame sequences of the v5 Fire Bolt at Night and v5 Rain at Night
## in a Town Street for animated GIF review (same exact v5 shaders & setup as sample_effects_weather.gd).
##
## Usage:
##   Godot --path . --audio-driver Dummy --resolution 1080x1920 --script res://tools/world3d/record_sample_gifs.gd -- --view3d=1 --nosave

const READY_FRAMES := 12
const GIVE_UP := 150.0


func _initialize() -> void:
	Settings._load().set_value("game", "graphics_quality", 2)
	_run.call_deferred()


func _run() -> void:
	seed(7)
	var out_bolt := ProjectSettings.globalize_path("res://build/world3d/samples/frames_bolt_v5")
	var out_rain := ProjectSettings.globalize_path("res://build/world3d/samples/frames_rain_v5")
	DirAccess.make_dir_recursive_absolute(out_bolt)
	DirAccess.make_dir_recursive_absolute(out_rain)

	change_scene_to_file("res://scenes/main.tscn")
	while current_scene == null or current_scene.get("view3d") == null or current_scene.get("hud") == null:
		await process_frame

	var m := current_scene
	var hero: Hero = m.hero
	var view: World3DView = m.view3d
	await create_timer(1.5).timeout
	hero.set_process(false)
	for child in m.world.get_children():
		if child is Walker or child is Animal:
			child.set_process(false)
	for layer in view.layers:
		if layer is AmbientLife:
			layer.set_process(false)
			layer.visible = false
	m.hud.visible = false

	var cell := _walkable(m.generator, Vector2i(18, -10))
	hero.teleport(cell)
	hero.life.day_offset = World3DView.share_of(22.0) * float(Life.data()["day_seconds"]) - hero.clock
	(m.camera as Camera2D).reset_smoothing()

	var t0 := Time.get_ticks_msec()
	var until := t0 + int(GIVE_UP * 1000.0)
	var ready := false
	while not ready and Time.get_ticks_msec() < until:
		await process_frame
		ready = m.world.finish_view(m.world.view_chunks(m._view_rect()), 400000)

	view.ground.grass.work(Vector2(hero.cell), 0)
	Quality3D.apply(2, root, view.clock, view.grid)
	root.scaling_3d_scale = 1.0
	root.msaa_3d = Viewport.MSAA_4X
	for _i in READY_FRAMES:
		await process_frame

	# --- 1. RECORD FIRE BOLT AT NIGHT (v5): 44 frames @ 22 FPS (buffered in RAM so TIME stays silky smooth!) ---
	var combat_fx := CombatFx.new()
	combat_fx.name = "CombatFx"
	combat_fx.setup(view)
	view.add_child(combat_fx)

	var hpos := view.place_of(hero)
	var start_p := hpos + Vector3(-0.9, 1.15, 0.35)
	var end_p := hpos + Vector3(-4.6, 1.02, 2.15)
	# Pre-warm spell shaders once so frame 1 of the animation renders immediately with zero async compile delay.
	combat_fx.spawn_spell("fireball", start_p, end_p, {"fly_time": 0.65})
	for _w in 8:
		combat_fx.step(0.02)
		await process_frame
	combat_fx.clear_effects()
	for _w in 4:
		await process_frame

	var bolt_imgs: Array[Image] = []
	for f in 44:
		if f == 3:
			combat_fx.spawn_spell("fireball", start_p, end_p, {"fly_time": 0.65})
		elif f > 3:
			combat_fx.step(1.0 / 22.0)
		await process_frame
		await RenderingServer.frame_post_draw
		bolt_imgs.append(root.get_texture().get_image())
	for f in bolt_imgs.size():
		bolt_imgs[f].save_png("%s/f_%03d.png" % [out_bolt, f])
	bolt_imgs.clear()

	combat_fx.clear_effects()
	combat_fx.queue_free()
	for _i in 6:
		await process_frame

	# --- 2. RECORD RAIN AT NIGHT IN A TOWN STREET (v5): 32 frames @ 22 FPS ---
	var weather := Weather3D.new()
	weather.name = "Weather3D"
	weather.setup(view)
	view.add_child(weather)
	weather.forced_kind = "rain"
	weather.set_weather("rain", true)
	view.clock.apply(weather.dim(view.clock.at(22.0)))
	for _i in 10:
		weather.step(1.0 / 22.0)
		await process_frame

	var rain_imgs: Array[Image] = []
	for f in 32:
		weather.step(1.0 / 22.0)
		await process_frame
		await RenderingServer.frame_post_draw
		rain_imgs.append(root.get_texture().get_image())
	for f in rain_imgs.size():
		rain_imgs[f].save_png("%s/f_%03d.png" % [out_rain, f])
	rain_imgs.clear()

	weather.queue_free()
	print("RECORDED bolt=44 frames, rain=32 frames in %.1f s" % [(Time.get_ticks_msec() - t0) / 1000.0])
	quit()


func _walkable(gen: WorldGenerator, at: Vector2i) -> Vector2i:
	for r in 12:
		for dy in range(-r, r + 1):
			for dx in range(-r, r + 1):
				if maxi(absi(dx), absi(dy)) == r and gen.is_walkable(at + Vector2i(dx, dy)):
					return at + Vector2i(dx, dy)
	return at
