extends SceneTree
## Captures Job 3 samples (1080x1920 phone portrait, close-up, and 22 FPS animated sequences) with the real 3D Hero for scale:
##   - Sample 3: Swamp Cave Room (S5-13) — wide playable mossy cavern hallway with real 3D Hero standing inside
##   - Sample 4: Corrupted Oasis Room (S5-14) — wide open sun-drenched dusty sandstone canyon arena with real 3D Hero
##
## Usage:
##   Godot --path . --audio-driver Dummy --resolution 1080x1920 --fixed-fps 22 \
##     --script res://tools/world3d/capture_review_underground.gd -- --out=<dir>

func _initialize() -> void:
	Settings._load().set_value("game", "graphics_quality", 2)
	_run.call_deferred()


func _out_dir() -> String:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="):
			return a.get_slice("=", 1)
	return ProjectSettings.globalize_path("user://review_underground_v21")


func _make_hero(scene_root: Node3D, clock: SkyClock) -> Actor3D:
	var h := Actor3D.new("hero")
	h.name = "ReviewHero3D"
	h.clock = clock
	scene_root.add_child(h)
	h.dress(false, {
		"weapon": "sword:iron_ore",
		"chest": "outfit_leather_chest:leather",
		"legs": "outfit_leather_legs:leather",
		"feet": "outfit_leather_feet:leather",
	}, "", "e5c4a1", "4a3120", "")
	h.facing = 6
	if h.body != null:
		h.play("stance")
	return h


func _run() -> void:
	seed(7)
	var base := _out_dir()
	var stills_only := "--stills" in OS.get_cmdline_user_args()
	var only_oasis := "--only=oasis" in OS.get_cmdline_user_args()
	var only_swamp := "--only=swamp" in OS.get_cmdline_user_args()
	var dir_swamp := base + "/frames_swamp_v1"
	var dir_oasis := base + "/frames_oasis_v1"
	for d: String in [base, dir_swamp, dir_oasis]:
		DirAccess.make_dir_recursive_absolute(d)

	Iso3D.origin = Vector2i.ZERO
	RenderingServer.global_shader_parameter_set("w3_voxel", 0.0)
	RenderingServer.global_shader_parameter_set("w3_hero", Vector4.ZERO)
	RenderingServer.global_shader_parameter_set("w3_rain", 0.0)
	RenderingServer.global_shader_parameter_set("w3_wind", Vector4(0.8, 0.6, 0.15, 0.15))

	var scene_root := Node3D.new()
	scene_root.name = "UndergroundReviewRoot"
	root.add_child(scene_root)

	var env_node := WorldEnvironment.new()
	env_node.environment = SkyClock.film()
	env_node.environment.background_mode = Environment.BG_COLOR
	env_node.environment.background_color = Color(0.0, 0.0, 0.0)
	env_node.environment.tonemap_exposure = 1.05
	scene_root.add_child(env_node)

	var sun := SkyClock.make_sun()
	RenderingServer.directional_shadow_atlas_set_size(4096, true)
	scene_root.add_child(sun)

	var clock := SkyClock.new()
	clock.sun = sun
	clock.environment = env_node.environment

	var rig := CameraRig3D.new()
	rig.name = "CameraRig3D"
	scene_root.add_child(rig)
	rig.camera.current = true

	var grid := LightGrid.new()
	grid.name = "LightGrid"
	scene_root.add_child(grid)

	var layer := BogOasis3D.new()
	layer.name = "BogOasis3D"
	scene_root.add_child(layer)

	var hero_3d := _make_hero(scene_root, clock)

	Quality3D.step = 2
	root.scaling_3d_scale = 1.0
	root.msaa_3d = Viewport.MSAA_4X

	var stats := {}

	# --- SAMPLE 3: SWAMP CAVE ROOM (S5-13) — Wide playable mossy hallway + real 3D Hero ---
	if not only_oasis:
		var night_sky := clock.at(23.5)
		clock.apply(night_sky)
		clock.live_sun = false
		sun.visible = false
		RenderingServer.global_shader_parameter_set("w3_live_sun", 0.0)
		RenderingServer.global_shader_parameter_set("w3_sky", Vector3(0.075, 0.135, 0.155))
		RenderingServer.global_shader_parameter_set("w3_sun", Vector3.ZERO)
		RenderingServer.global_shader_parameter_set("w3_sun_dir", Vector3(-0.4, -0.8, -0.4).normalized())
		env_node.environment.background_color = Color(0.0, 0.0, 0.0)
		env_node.environment.tonemap_exposure = 1.08

		var bog := layer.build_swamp_cave_room(grid, 7)
		var bog_center: Vector3 = bog.center
		var hero_bog_2d := BogOasis3D._scr(0.18, 0.95)
		hero_3d.visible = true
		hero_3d.throw_shadow(false)
		hero_3d.facing = 5
		hero_3d.place = Vector3(hero_bog_2d.x, BogOasis3D._swamp_y(0.18, 0.95), hero_bog_2d.y)
		Iso3D.aim(rig.camera, bog_center + Vector3(0.0, 0.35, 0.0), 720.0)
		grid.step(0.1, Vector2(bog_center.x, bog_center.z))
		for _w in 12:
			layer.step(1.0 / 22.0)
			grid.step(1.0 / 22.0, Vector2(bog_center.x, bog_center.z))
			hero_3d.step(1.0 / 22.0)
			await process_frame

		if stills_only:
			await RenderingServer.frame_post_draw
			root.get_texture().get_image().save_png(base + "/swamp_cave_v1_phone.png")
			stats["swamp_v1"] = _perf()
			stats["swamp_v1"]["missing_models"] = bog.missing_models
		else:
			var swamp_imgs: Array[Image] = []
			for f in 32:
				layer.step(1.0 / 22.0)
				grid.step(1.0 / 22.0, Vector2(bog_center.x, bog_center.z))
				hero_3d.step(1.0 / 22.0)
				await process_frame
				await RenderingServer.frame_post_draw
				swamp_imgs.append(root.get_texture().get_image())
				if f == 12:
					stats["swamp_v1"] = _perf()
					stats["swamp_v1"]["missing_models"] = bog.missing_models
			for f in swamp_imgs.size():
				swamp_imgs[f].save_png("%s/f_%03d.png" % [dir_swamp, f])
			swamp_imgs[12].save_png(base + "/swamp_cave_v1_phone.png")
			swamp_imgs.clear()

		# Close-up on the Hero standing inside the wide Swamp Cave hallway with rack, candle shrine, log & mushrooms!
		Iso3D.aim(rig.camera, hero_3d.place + Vector3(0.0, 0.65, 0.0), 420.0)
		for _w in 6:
			layer.step(1.0 / 22.0)
			grid.step(1.0 / 22.0, Vector2(bog_center.x, bog_center.z))
			hero_3d.step(1.0 / 22.0)
			await process_frame
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(base + "/swamp_cave_v1_closeup.png")

		layer.clear_rooms()
		for _w in 6:
			await process_frame

	# --- SAMPLE 4: CORRUPTED OASIS ROOM (S5-14) — Wide Open Sun-Drenched Dusty Sandstone Canyon Arena ---
	if not only_swamp:
		clock.live_sun = true
		var day_sky := clock.at(14.8)
		clock.apply(day_sky)
		sun.visible = true
		sun.shadow_enabled = true
		sun.directional_shadow_max_distance = 44.0
		sun.shadow_bias = 0.04
		sun.shadow_normal_bias = 1.05
		sun.shadow_blur = 2.65
		# Dramatic late-afternoon golden desert sun pouring diagonally from upper-left across the Desert Mountain cliffs!
		sun.basis = Basis.looking_at(Vector3(0.64, -0.58, 0.36).normalized(), Vector3.UP)
		sun.light_color = Color(1.0, 0.85, 0.65)
		sun.light_energy = 1.98
		RenderingServer.global_shader_parameter_set("w3_sky", Vector3(0.28, 0.19, 0.13))
		RenderingServer.global_shader_parameter_set("w3_sun", Vector3(1.00, 0.82, 0.58))
		env_node.environment.background_color = Color(0.14, 0.088, 0.060)
		env_node.environment.tonemap_exposure = 1.04

		var oasis := layer.build_corrupted_oasis_room(grid, 7)
		var oasis_center: Vector3 = oasis.center
		var hero_oasis_2d := BogOasis3D._scr(-0.20, 1.40)
		hero_3d.visible = true
		hero_3d.throw_shadow(true)
		hero_3d.facing = 5
		hero_3d.place = Vector3(hero_oasis_2d.x, BogOasis3D._oasis_y(-0.20, 1.40), hero_oasis_2d.y)
		Iso3D.aim(rig.camera, oasis_center + Vector3(0.0, 0.35, 0.0), 760.0)
		grid.step(0.1, Vector2(oasis_center.x, oasis_center.z))
		for _w in 12:
			layer.step(1.0 / 22.0)
			grid.step(1.0 / 22.0, Vector2(oasis_center.x, oasis_center.z))
			hero_3d.step(1.0 / 22.0)
			await process_frame

		if stills_only:
			await RenderingServer.frame_post_draw
			root.get_texture().get_image().save_png(base + "/corrupted_oasis_v1_phone.png")
			stats["oasis_v1"] = _perf()
			stats["oasis_v1"]["missing_models"] = oasis.missing_models
		else:
			var oasis_imgs: Array[Image] = []
			for f in 38:
				layer.step(1.0 / 22.0)
				grid.step(1.0 / 22.0, Vector2(oasis_center.x, oasis_center.z))
				hero_3d.step(1.0 / 22.0)
				await process_frame
				await RenderingServer.frame_post_draw
				oasis_imgs.append(root.get_texture().get_image())
				if f == 10:
					stats["oasis_v1"] = _perf()
					stats["oasis_v1"]["missing_models"] = oasis.missing_models
			for f in oasis_imgs.size():
				oasis_imgs[f].save_png("%s/f_%03d.png" % [dir_oasis, f])
			oasis_imgs[10].save_png(base + "/corrupted_oasis_v1_phone.png")
			oasis_imgs.clear()

		# Close-up on the wide sunlit canyon arena, gnarled bonsai dead-tree, dusty burgundy corruption & Hero!
		Iso3D.aim(rig.camera, oasis_center + Vector3(-0.35, 0.45, -0.35), 470.0)
		for _w in 6:
			layer.step(1.0 / 22.0)
			grid.step(1.0 / 22.0, Vector2(oasis_center.x, oasis_center.z))
			hero_3d.step(1.0 / 22.0)
			await process_frame
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(base + "/corrupted_oasis_v1_closeup.png")

		layer.clear_rooms()

	var fjson := FileAccess.open(base + "/underground_stats.json", FileAccess.WRITE)
	fjson.store_string(JSON.stringify(stats, "  "))
	fjson.close()
	print("UNDERGROUND_CAPTURE_DONE ", JSON.stringify(stats))
	quit()


func _perf() -> Dictionary:
	return {
		"tris": int(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)),
		"draws": int(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)),
	}
