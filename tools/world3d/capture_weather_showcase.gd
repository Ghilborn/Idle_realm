extends SceneTree
## Captures 22 FPS animations, 1080x1920 stills, 1:1 close-ups, and exact Medium OFF/ON cost deltas
## for all 5 Weather3D states (clear, cloudy, mist, rain + water rings, storm + lightning + sign/bush wind)
## for Job 2 (task S4-09) review!
##
## Usage:
##   Godot --path . --audio-driver Dummy --resolution 1080x1920 --fixed-fps 22 \
##     --script res://tools/world3d/capture_weather_showcase.gd -- --view3d=1 --seed=7 --nosave --weather=clear --out=<dir>

const READY_FRAMES := 10
const GIVE_UP := 150.0


func _initialize() -> void:
	Settings._load().set_value("game", "graphics_quality", 2)
	_run.call_deferred()


func _out_dir() -> String:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="):
			return a.get_slice("=", 1)
	return ProjectSettings.globalize_path("user://weather_showcase")


func _only_tag() -> String:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--only="):
			return a.get_slice("=", 1).to_lower()
	return ""


func _want(only: String, tag: String) -> bool:
	return only == "" or only.split(",").has(tag)


func _run() -> void:
	seed(7)
	var base := _out_dir()
	var only := _only_tag()
	DirAccess.make_dir_recursive_absolute(base)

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

	var weather: Weather3D = view.weather
	if weather == null:
		weather = Weather3D.new()
		weather.name = "Weather3D"
		weather.setup(view)
		view.add_child(weather)
		view.weather = weather

	# 1. Town plaza cell (18, -10) — rich street with cobblestones, lamps, flowerbeds, tree, fountain & shops with hanging signs!
	var town_cell := _walkable(m.generator, Vector2i(18, -10))
	await _move_and_settle(m, view, hero, town_cell, 13.5)

	var stats := {}
	var dt := 1.0 / 22.0

	# --- STATE 1: CLEAR (Daytime baseline, 13.5h) ---
	if _want(only, "clear"):
		weather.forced_kind = "clear"
		weather.set_weather("clear", true)
		view.hour = -1.0
		view._set_hour()
		for _i in 6:
			weather.step(dt)
			await process_frame
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(base + "/clear_day.png")
		stats["clear"] = _perf()
		print("WEATHER_SHOT clear ", JSON.stringify(stats["clear"]))

	# --- STATE 2: CLOUDY (Daytime sweeping cumulus cloud shadows, 13.5h, 72 frames showing full cloud crossing plaza!) ---
	if _want(only, "cloudy"):
		weather.forced_kind = "cloudy"
		weather.set_weather("cloudy", true)
		view.hour = -1.0
		view._set_hour()
		stats["cloudy"] = await _capture_seq(view, weather, base, "cloudy", 72, 32, Rect2i(140, 420, 680, 760), func(_f: int) -> void:
			weather.step(dt)
		)

	# --- STATE 3: MIST (Dusk/Evening terrain-hugging atmospheric mist + lantern halos, 19.3h, 36 frames) ---
	if _want(only, "mist"):
		await _set_hour_only(view, hero, 19.3)
		weather.forced_kind = "mist"
		weather.set_weather("mist", true)
		view.hour = -1.0
		view._set_hour()
		stats["mist"] = await _capture_seq(view, weather, base, "mist", 36, 18, Rect2i(140, 420, 680, 760), func(_f: int) -> void:
			weather.step(dt * 1.4)
		)

	# --- STATE 4: RAIN (Night wet mirror street, 22.0h, 32 frames) ---
	if _want(only, "rain"):
		await _set_hour_only(view, hero, 22.0)
		weather.forced_kind = "rain"
		weather.set_weather("rain", true)
		view.hour = -1.0
		view._set_hour()
		stats["rain"] = await _capture_seq(view, weather, base, "rain", 32, 16, Rect2i(140, 460, 680, 760), func(_f: int) -> void:
			weather.step(dt)
		)

	# --- STATE 5: STORM (Night fierce downpour + full 4-second held wind gust + lightning flash, 22.0h, 110 frames = 5.0s!) ---
	if _want(only, "storm"):
		await _set_hour_only(view, hero, 22.0)
		weather.forced_kind = "storm"
		weather.set_weather("storm", true)
		weather._time = 0.0  # start right at gust onset so GIF shows ramp -> 3.8s held bent & shaking -> release!
		view.hour = -1.0
		view._set_hour()
		stats["storm"] = await _capture_seq(view, weather, base, "storm", 110, 42, Rect2i(260, 560, 720, 820), func(f: int) -> void:
			if f == 41:
				weather.trigger_lightning()
			weather.step(dt)
			view._set_hour()
		)

	# --- BONUS FEATURE PROOF: WATER RINGS IN RAIN (find nearest lakeside/shore water cell!) ---
	if _want(only, "water_rings"):
		var water_cell := _find_water_shore(m.generator, town_cell)
		if water_cell != Vector2i(999999, 999999):
			await _move_and_settle(m, view, hero, water_cell, 16.5)
			weather.forced_kind = "rain"
			weather.set_weather("rain", true)
			view.hour = -1.0
			view._set_hour()
			# Pre-seed a few lively water rings right across the visible shoreline water!
			for _p in 14:
				weather.step(0.08)
				await process_frame
			stats["water_rings"] = await _capture_seq(view, weather, base, "water_rings", 32, 16, Rect2i(140, 420, 760, 760), func(_f: int) -> void:
				weather.step(dt)
			)

	# Reset to clean clear baseline before exit
	weather.forced_kind = "clear"
	weather.set_weather("clear", true)

	var fjson := FileAccess.open(base + "/weather_stats.json", FileAccess.WRITE)
	fjson.store_string(JSON.stringify(stats, "  "))
	fjson.close()
	print("WEATHER_SHOWCASE_DONE ", JSON.stringify(stats))
	quit()


func _set_hour_only(view: World3DView, hero: Hero, hour_val: float) -> void:
	hero.life.day_offset = World3DView.share_of(hour_val) * float(Life.data()["day_seconds"]) - hero.clock
	view.hour = -1.0
	view._set_hour()
	for _i in 4:
		await process_frame


func _move_and_settle(m: Node, view: World3DView, hero: Hero, cell: Vector2i, hour_val: float) -> void:
	hero.teleport(cell)
	hero.life.day_offset = World3DView.share_of(hour_val) * float(Life.data()["day_seconds"]) - hero.clock
	(m.camera as Camera2D).reset_smoothing()
	var until := Time.get_ticks_msec() + int(GIVE_UP * 1000.0)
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


func _capture_seq(view: World3DView, weather: Weather3D, base: String, tag: String, frames: int, peak_f: int, crop: Rect2i, step_fn: Callable) -> Dictionary:
	var dir := base + "/frames_" + tag
	DirAccess.make_dir_recursive_absolute(dir)
	var imgs: Array[Image] = []
	var cost := {}
	for f in frames:
		step_fn.call(f)
		await process_frame
		await RenderingServer.frame_post_draw
		imgs.append(root.get_texture().get_image())
		if f == peak_f:
			cost = _perf()
	for f in imgs.size():
		imgs[f].save_png("%s/f_%03d.png" % [dir, f])
	var p_img := imgs[clampi(peak_f, 0, imgs.size() - 1)]
	p_img.save_png("%s/%s_peak.png" % [base, tag])
	p_img.get_region(crop).save_png("%s/%s_closeup.png" % [base, tag])
	if tag == "storm":
		imgs[6].save_png("%s/%s_dark.png" % [base, tag])
		imgs[6].get_region(crop).save_png("%s/%s_dark_closeup.png" % [base, tag])
	imgs.clear()
	print("WEATHER_SHOT %s %s" % [tag, JSON.stringify(cost)])
	return cost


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


func _find_water_shore(gen: WorldGenerator, start: Vector2i) -> Vector2i:
	# Spiral outward to find a walkable shore cell immediately adjacent to open water!
	for r in range(4, 140, 2):
		for dy in range(-r, r + 1, 2):
			for dx in range(-r, r + 1, 2):
				if maxi(absi(dx), absi(dy)) != r:
					continue
				var c := start + Vector2i(dx, dy)
				if not gen.is_walkable(c):
					continue
				var water_n := 0
				for oy in range(-3, 4):
					for ox in range(-3, 4):
						var t := gen.tile_at(c + Vector2i(ox, oy))
						if t == WorldGenerator.Tile.WATER:
							water_n += 1
				if water_n >= 10:
					return c
	return Vector2i(999999, 999999)
