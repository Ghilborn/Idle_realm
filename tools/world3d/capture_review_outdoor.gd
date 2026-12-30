extends SceneTree
## Captures v6 Fire Bolt at Night (stills + 22 FPS anim + Medium cost),
## v6 Rain at Night in a Town Street (stills + 22 FPS anim + Medium cost),
## and Daytime Tree & Bushes in Wind (still + 22 FPS anim) in one clean window.
##
## Usage:
##   Godot --path . --audio-driver Dummy --resolution 1080x1920 --fixed-fps 22 \
##     --script res://tools/world3d/capture_review_outdoor.gd -- --view3d=1 --seed=7 --nosave --out=<dir>

const READY_FRAMES := 12
const GIVE_UP := 150.0


func _initialize() -> void:
	Settings._load().set_value("game", "graphics_quality", 2)
	_run.call_deferred()


func _out_dir() -> String:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="):
			return a.get_slice("=", 1)
	return ProjectSettings.globalize_path("user://review_outdoor_v6")


func _run() -> void:
	seed(7)
	var base := _out_dir()
	var dir_bolt := base + "/frames_bolt_v6"
	var dir_rain := base + "/frames_rain_v6"
	var dir_wind := base + "/frames_tree_wind"
	for d: String in [base, dir_bolt, dir_rain, dir_wind]:
		DirAccess.make_dir_recursive_absolute(d)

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

	var stats := {}

	# --- 0. BASELINE OFF ---
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(base + "/street_night_off.png")
	stats["night_off"] = _perf()

	# --- 1. FIRE BOLT AT NIGHT v6 (new pyroclastic explosion, zero ground mark) ---
	var combat_fx := CombatFx.new()
	combat_fx.name = "CombatFx"
	combat_fx.setup(view)
	view.add_child(combat_fx)

	var hpos := view.place_of(hero)
	var start_p := hpos + Vector3(-0.9, 1.15, 0.35)
	var end_p := hpos + Vector3(-4.6, 1.02, 2.15)
	# Pre-warm flight + impact shaders (fly past impact once so burst & ring shaders compile cleanly!)
	combat_fx.spawn_spell("fireball", start_p, end_p, {"fly_time": 0.12})
	for _w in 12:
		combat_fx.step(0.04)
		await process_frame
	combat_fx.clear_effects()
	for _w in 4:
		await process_frame

	var bolt_imgs: Array[Image] = []
	var fly_cost := {}
	var impact_cost := {}
	for f in 46:
		if f == 3:
			combat_fx.spawn_spell("fireball", start_p, end_p, {"fly_time": 0.62})
		elif f > 3:
			combat_fx.step(1.0 / 22.0)
		await process_frame
		await RenderingServer.frame_post_draw
		var img := root.get_texture().get_image()
		bolt_imgs.append(img)
		if f == 12:
			fly_cost = _perf()
		elif f == 20:
			impact_cost = _perf()
	for f in bolt_imgs.size():
		bolt_imgs[f].save_png("%s/f_%03d.png" % [dir_bolt, f])
	bolt_imgs[12].save_png(base + "/fire_bolt_v6_fly.png")
	bolt_imgs[20].save_png(base + "/fire_bolt_v6_impact.png")
	bolt_imgs[24].save_png(base + "/fire_bolt_v6_impact_plume.png")
	bolt_imgs.clear()
	stats["bolt_fly"] = fly_cost
	stats["bolt_impact"] = impact_cost

	combat_fx.clear_effects()
	combat_fx.queue_free()
	if "--only=bolt" in OS.get_cmdline_user_args():
		var fjson0 := FileAccess.open(base + "/bolt_stats.json", FileAccess.WRITE)
		fjson0.store_string(JSON.stringify(stats, "  "))
		fjson0.close()
		print("BOLT_CAPTURE_DONE ", JSON.stringify(stats))
		quit()
		return
	for _i in 6:
		await process_frame

	# --- 2. RAIN AT NIGHT IN A TOWN STREET v6 (skip when --skip-rain is passed) ---
	var weather := Weather3D.new()
	weather.name = "Weather3D"
	weather.setup(view)
	view.add_child(weather)
	if not ("--skip-rain" in OS.get_cmdline_user_args()):
		weather.forced_kind = "rain"
		weather.set_weather("rain", true)
		view.clock.apply(weather.dim(view.clock.at(22.0)))
		for _i in 12:
			weather.step(1.0 / 22.0)
			await process_frame

		var rain_imgs: Array[Image] = []
		for f in 32:
			weather.step(1.0 / 22.0)
			await process_frame
			await RenderingServer.frame_post_draw
			rain_imgs.append(root.get_texture().get_image())
			if f == 16:
				stats["rain_on"] = _perf()
		for f in rain_imgs.size():
			rain_imgs[f].save_png("%s/f_%03d.png" % [dir_rain, f])
		rain_imgs[16].save_png(base + "/rain_street_v6_on.png")
		rain_imgs.clear()

	# --- 3. DAYTIME TREE & BUSHES IN WIND (14:00 sunny breeze/gale, NO rain streaks!) ---
	# Find a scenic daytime spot right beside a leafy town tree & hedges/bushes (seed 7).
	weather.forced_kind = "clear"
	weather.set_weather("clear", true)
	# Keep clear sky/sun, dial up strong gusty daytime wind so oak/willow canopy + bushes sway visibly!
	weather.wind_strength = 0.88
	weather.wind_gust = 0.92
	weather.wind_dir = Vector2(0.84, -0.54).normalized()
	RenderingServer.global_shader_parameter_set("w3_rain", 0.0)

	# Stand on the leafy town avenue beside the large oak tree, hedges and flower bushes (seed 7).
	var tree_cell := _walkable(m.generator, Vector2i(16, -9))
	hero.teleport(tree_cell)
	hero.life.day_offset = World3DView.share_of(14.0) * float(Life.data()["day_seconds"]) - hero.clock
	(m.camera as Camera2D).reset_smoothing()
	var until2 := Time.get_ticks_msec() + 30000
	var ready2 := false
	while not ready2 and Time.get_ticks_msec() < until2:
		await process_frame
		ready2 = m.world.finish_view(m.world.view_chunks(m._view_rect()), 400000)

	view.clock.apply(view.clock.at(14.0))
	view.hour = 14.0
	# Apply strong daytime wind directly (bypassing clear preset overwrite) so trees, willow strands, grass & bushes sway!
	RenderingServer.global_shader_parameter_set("w3_wind", Vector4(0.84, -0.54, 0.92, 0.95))
	Pieces3D.still_material().set_shader_parameter("blows", 0.95)
	if view.ground != null and view.ground.material != null:
		view.ground.material.set_shader_parameter("rain", 0.0)
		view.ground.material.set_shader_parameter("cloud_shadow", 0.25)
	for _i in 10:
		await process_frame

	var wind_imgs: Array[Image] = []
	for f in 44:
		# Smooth realistic breezy daytime wind gust surging across the trees & bushes!
		var gust_now := 0.56 + 0.24 * sin(float(f) * 0.19)
		RenderingServer.global_shader_parameter_set("w3_wind", Vector4(0.84, -0.54, gust_now, 0.85))
		Pieces3D.still_material().set_shader_parameter("blows", 0.78)
		await process_frame
		await RenderingServer.frame_post_draw
		wind_imgs.append(root.get_texture().get_image())
	for f in wind_imgs.size():
		wind_imgs[f].save_png("%s/f_%03d.png" % [dir_wind, f])
	wind_imgs[14].save_png(base + "/tree_wind_day.png")
	wind_imgs.clear()

	weather.queue_free()
	var fjson := FileAccess.open(base + "/outdoor_stats.json", FileAccess.WRITE)
	fjson.store_string(JSON.stringify(stats, "  "))
	fjson.close()
	print("OUTDOOR_CAPTURE_DONE ", JSON.stringify(stats))
	quit()


func _perf() -> Dictionary:
	return {
		"tris": int(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)),
		"draws": int(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)),
	}


func _walkable(gen: WorldGenerator, at: Vector2i) -> Vector2i:
	for r in 12:
		for dy in range(-r, r + 1):
			for dx in range(-r, r + 1):
				if maxi(absi(dx), absi(dy)) == r and gen.is_walkable(at + Vector2i(dx, dy)):
					return at + Vector2i(dx, dy)
	return at
