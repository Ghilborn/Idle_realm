extends SceneTree
## Captures Job 3 first samples (1080x1920 phone portrait, close-up, and 22 FPS animated sequences):
##   - Sample 3: Swamp Cave Room v1 (S5-13) — roots, slime, green light, black pools
##   - Sample 4: Corrupted Oasis Room v1 (S5-14) — sandstone swallowed by black crystal, red & violet pulsing light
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
	return ProjectSettings.globalize_path("user://review_underground_v1")


func _run() -> void:
	seed(7)
	var base := _out_dir()
	var dir_swamp := base + "/frames_swamp_v1"
	var dir_oasis := base + "/frames_oasis_v1"
	for d: String in [base, dir_swamp, dir_oasis]:
		DirAccess.make_dir_recursive_absolute(d)

	Iso3D.origin = Vector2i.ZERO
	RenderingServer.global_shader_parameter_set("w3_voxel", 0.0)
	RenderingServer.global_shader_parameter_set("w3_hero", Vector4.ZERO)
	RenderingServer.global_shader_parameter_set("w3_rain", 0.0)
	RenderingServer.global_shader_parameter_set("w3_live_sun", 0.0)
	RenderingServer.global_shader_parameter_set("w3_sky", Vector3(0.02, 0.03, 0.04))
	RenderingServer.global_shader_parameter_set("w3_sun", Vector3.ZERO)

	var scene_root := Node3D.new()
	scene_root.name = "UndergroundReviewRoot"
	root.add_child(scene_root)

	var env_node := WorldEnvironment.new()
	env_node.environment = SkyClock.film()
	env_node.environment.background_mode = Environment.BG_COLOR
	env_node.environment.background_color = Color(0.0, 0.0, 0.0)
	env_node.environment.tonemap_exposure = 1.05
	scene_root.add_child(env_node)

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

	Quality3D.step = 2
	root.scaling_3d_scale = 1.0
	root.msaa_3d = Viewport.MSAA_4X

	var stats := {}

	# --- SAMPLE 3: SWAMP CAVE ROOM v2 (S5-13) — full-screen 1080x1920 cavern vista ---
	var bog := layer.build_swamp_cave_room(grid, 7)
	var bog_center: Vector3 = bog.center
	Iso3D.aim(rig.camera, bog_center + Vector3(0.0, 0.35, -0.1), 355.0)
	grid.step(0.1, Vector2(bog_center.x, bog_center.z))
	for _w in 12:
		layer.step(1.0 / 22.0)
		grid.step(1.0 / 22.0, Vector2(bog_center.x, bog_center.z))
		await process_frame

	var swamp_imgs: Array[Image] = []
	for f in 32:
		layer.step(1.0 / 22.0)
		grid.step(1.0 / 22.0, Vector2(bog_center.x, bog_center.z))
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

	# Close-up shot on witch's cauldron, warm brazier, small dark bog puddle, and wet sculpted boulders!
	Iso3D.aim(rig.camera, Vector3(13.0, 0.42, 13.4), 270.0)
	for _w in 6:
		layer.step(1.0 / 22.0)
		grid.step(1.0 / 22.0, Vector2(bog_center.x, bog_center.z))
		await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(base + "/swamp_cave_v1_closeup.png")

	layer.clear_rooms()
	for _w in 6:
		await process_frame

	# --- SAMPLE 4: CORRUPTED OASIS ROOM v2 (S5-14) — full-screen cavernous sandy mountain valley ---
	var oasis := layer.build_corrupted_oasis_room(grid, 7)
	var oasis_center: Vector3 = oasis.center
	Iso3D.aim(rig.camera, oasis_center + Vector3(0.0, 0.45, -0.35), 405.0)
	grid.step(0.1, Vector2(oasis_center.x, oasis_center.z))
	for _w in 12:
		layer.step(1.0 / 22.0)
		grid.step(1.0 / 22.0, Vector2(oasis_center.x, oasis_center.z))
		await process_frame

	var oasis_imgs: Array[Image] = []
	for f in 38:
		layer.step(1.0 / 22.0)
		grid.step(1.0 / 22.0, Vector2(oasis_center.x, oasis_center.z))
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

	# Close-up shot on burned palm trees, burnt sand ember cracks, roaring fire, and black obsidian crystals!
	Iso3D.aim(rig.camera, Vector3(13.0, 0.55, 12.6), 285.0)
	for _w in 6:
		layer.step(1.0 / 22.0)
		grid.step(1.0 / 22.0, Vector2(oasis_center.x, oasis_center.z))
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
