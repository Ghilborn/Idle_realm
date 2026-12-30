extends SceneTree
## Captures Swamp Cave (S5-13) Entrance, Up/Down Level Transitions, and Real Multi-Room Layouts (L1, L2, L3 Boss).
## Always run with `--path .` so Forward Mobile matches the live game.

func _initialize() -> void:
	Settings._load().set_value("game", "graphics_quality", 2)
	_run.call_deferred()


func _out_dir() -> String:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="):
			return a.get_slice("=", 1)
	return ProjectSettings.globalize_path("user://review_swamp_showcase")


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
	h.facing = 5
	if h.body != null:
		h.play("stance")
	return h


func _run() -> void:
	seed(7)
	var base := _out_dir()
	var stills_only := "--stills" in OS.get_cmdline_user_args()
	var dir_ent := base + "/frames_swamp_entrance"
	for d: String in [base, dir_ent]:
		DirAccess.make_dir_recursive_absolute(d)

	Iso3D.origin = Vector2i.ZERO
	RenderingServer.global_shader_parameter_set("w3_voxel", 0.0)
	RenderingServer.global_shader_parameter_set("w3_hero", Vector4.ZERO)
	RenderingServer.global_shader_parameter_set("w3_rain", 0.0)
	RenderingServer.global_shader_parameter_set("w3_wind", Vector4(0.8, 0.6, 0.15, 0.15))

	var scene_root := Node3D.new()
	root.add_child(scene_root)

	var env_node := WorldEnvironment.new()
	env_node.environment = SkyClock.film()
	env_node.environment.background_mode = Environment.BG_COLOR
	env_node.environment.background_color = Color(0.0, 0.0, 0.0)
	env_node.environment.tonemap_exposure = 1.08
	scene_root.add_child(env_node)

	var sun := SkyClock.make_sun()
	sun.visible = false
	scene_root.add_child(sun)

	var clock := SkyClock.new()
	clock.sun = sun
	clock.environment = env_node.environment
	var night_sky := clock.at(23.5)
	clock.apply(night_sky)
	clock.live_sun = false
	RenderingServer.global_shader_parameter_set("w3_live_sun", 0.0)
	RenderingServer.global_shader_parameter_set("w3_sky", Vector3(0.075, 0.135, 0.155))
	RenderingServer.global_shader_parameter_set("w3_sun", Vector3.ZERO)
	RenderingServer.global_shader_parameter_set("w3_sun_dir", Vector3(-0.4, -0.8, -0.4).normalized())

	var rig := CameraRig3D.new()
	scene_root.add_child(rig)
	rig.camera.current = true

	var grid := LightGrid.new()
	scene_root.add_child(grid)

	var layer := BogOasis3D.new()
	scene_root.add_child(layer)

	var hero_3d := _make_hero(scene_root, clock)
	hero_3d.throw_shadow(false)

	Quality3D.step = 2
	root.scaling_3d_scale = 1.0
	root.msaa_3d = Viewport.MSAA_4X

	var stats := {}

	# --- 1. SWAMP CAVE ENTRANCE (Level 1 Up to Surface) ---
	var ent := layer.build_swamp_cave_portal(grid, "entrance", 7)
	var ent_c: Vector3 = ent.center
	var h_ent := BogOasis3D._scr(0.10, -0.45)
	hero_3d.visible = true
	hero_3d.facing = 5
	hero_3d.place = Vector3(h_ent.x, BogOasis3D._swamp_y(0.10, -0.45), h_ent.y)
	Iso3D.aim(rig.camera, ent_c + Vector3(-1.1, 0.55, -1.1), 730.0)
	grid.step(0.1, Vector2(ent_c.x, ent_c.z))
	for _w in 12:
		layer.step(1.0 / 22.0)
		grid.step(1.0 / 22.0, Vector2(ent_c.x, ent_c.z))
		hero_3d.step(1.0 / 22.0)
		await process_frame
	if stills_only:
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(base + "/swamp_entrance_phone.png")
		stats["entrance"] = _perf()
	else:
		var imgs: Array[Image] = []
		for f in 28:
			layer.step(1.0 / 22.0)
			grid.step(1.0 / 22.0, Vector2(ent_c.x, ent_c.z))
			hero_3d.step(1.0 / 22.0)
			await process_frame
			await RenderingServer.frame_post_draw
			imgs.append(root.get_texture().get_image())
			if f == 12:
				stats["entrance"] = _perf()
		for f in imgs.size():
			imgs[f].save_png("%s/f_%03d.png" % [dir_ent, f])
		imgs[12].save_png(base + "/swamp_entrance_phone.png")
		imgs.clear()
	layer.clear_rooms()
	for _w in 4:
		await process_frame

	# --- 2. SWAMP CAVE GOING DOWN (L1 -> L2 Descent) ---
	var dn := layer.build_swamp_cave_portal(grid, "down", 11)
	var dn_c: Vector3 = dn.center
	var h_dn := BogOasis3D._scr(0.12, -0.35)
	hero_3d.place = Vector3(h_dn.x, BogOasis3D._swamp_y(0.12, -0.35), h_dn.y)
	Iso3D.aim(rig.camera, dn_c + Vector3(-1.1, 0.55, -1.1), 730.0)
	grid.step(0.1, Vector2(dn_c.x, dn_c.z))
	for _w in 12:
		layer.step(1.0 / 22.0)
		grid.step(1.0 / 22.0, Vector2(dn_c.x, dn_c.z))
		hero_3d.step(1.0 / 22.0)
		await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(base + "/swamp_down_phone.png")
	stats["down"] = _perf()
	layer.clear_rooms()
	for _w in 4:
		await process_frame

	# --- 3. SWAMP CAVE GOING UP (L2 -> L1 Ascent) ---
	var up := layer.build_swamp_cave_portal(grid, "up", 17)
	var up_c: Vector3 = up.center
	var h_up := BogOasis3D._scr(0.12, -0.35)
	hero_3d.place = Vector3(h_up.x, BogOasis3D._swamp_y(0.12, -0.35), h_up.y)
	Iso3D.aim(rig.camera, up_c + Vector3(-1.1, 0.55, -1.1), 730.0)
	grid.step(0.1, Vector2(up_c.x, up_c.z))
	for _w in 12:
		layer.step(1.0 / 22.0)
		grid.step(1.0 / 22.0, Vector2(up_c.x, up_c.z))
		hero_3d.step(1.0 / 22.0)
		await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(base + "/swamp_up_phone.png")
	stats["up"] = _perf()
	layer.clear_rooms()
	for _w in 4:
		await process_frame

	# --- 4. DOUBLE-SIZE 72x72 REAL GENERATED MULTI-ROOM `bog_cave` LAYOUTS (Tunnels, Siderooms, Dead-End Treasure Chests!) ---
	var gen := WorldGenerator.new(42, GameData.load_json("res://data/world_gen.json"))
	var dng := gen.dungeons
	var bog_spec := {"type": "bog_cave", "levels": 3, "name": "Sunken Grotto"}

	for l_spec: Array in [
		[1, Vector2i(3, 5), "swamp_layout_l1.png", 3450.0, false, true],
		[2, Vector2i(3, 5), "swamp_layout_l2.png", 3450.0, false, false],
		[3, Vector2i(3, 5), "swamp_layout_l3_boss.png", 3250.0, true, false],
	]:
		var lvl_n: int = int(l_spec[0])
		var lay: Dictionary = dng._generate(l_spec[1] as Vector2i, lvl_n, bog_spec)
		var info := layer.build_swamp_cave_layout(grid, lay, 42 + lvl_n * 7)
		var focus_p: Vector3 = info.center
		hero_3d.visible = true
		hero_3d.place = info.up_world if not bool(l_spec[4]) else (info.boss_world + Vector3(0.5, 0.0, 0.5))
		Iso3D.aim(rig.camera, focus_p + Vector3(0.0, 0.4, 0.0), float(l_spec[3]))
		grid.step(0.1, Vector2(focus_p.x, focus_p.z))
		for _w in 12:
			layer.step(1.0 / 22.0)
			grid.step(1.0 / 22.0, Vector2(focus_p.x, focus_p.z))
			hero_3d.step(1.0 / 22.0)
			await process_frame
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png(base + "/" + String(l_spec[2]))
		stats["layout_l%d" % lvl_n] = _perf()
		stats["layout_l%d" % lvl_n]["rooms"] = (lay.get("rooms", []) as Array).size()
		stats["layout_l%d" % lvl_n]["side_rooms"] = (lay.get("side_rooms", []) as Array).size()
		stats["layout_l%d" % lvl_n]["dead_ends"] = (lay.get("dead_ends", []) as Array).size()
		stats["layout_l%d" % lvl_n]["chests"] = (lay.get("chests", []) as Array).size()
		stats["layout_l%d" % lvl_n]["floor_cells"] = (lay.get("floor_cells", {}) as Dictionary).size()

		# Also capture a playable Hero close-up inside a real Dead-End Treasure Chest alcove on Level 1!
		if bool(l_spec[5]):
			var ch_w: Vector3 = info.chest_world
			hero_3d.facing = 6
			hero_3d.place = ch_w + Vector3(1.18, 0.0, 0.62)
			Iso3D.aim(rig.camera, ch_w + Vector3(0.35, 0.42, 0.25), 680.0)
			grid.step(0.1, Vector2(ch_w.x, ch_w.z))
			for _w in 10:
				layer.step(1.0 / 22.0)
				grid.step(1.0 / 22.0, Vector2(ch_w.x, ch_w.z))
				hero_3d.step(1.0 / 22.0)
				await process_frame
			await RenderingServer.frame_post_draw
			root.get_texture().get_image().save_png(base + "/swamp_deadend_chest.png")
			stats["deadend_chest"] = _perf()

		layer.clear_rooms()
		for _w in 4:
			await process_frame

	var fjson := FileAccess.open(base + "/swamp_showcase_stats.json", FileAccess.WRITE)
	fjson.store_string(JSON.stringify(stats, "  "))
	fjson.close()
	print("SWAMP_SHOWCASE_DONE ", JSON.stringify(stats))
	quit()


func _perf() -> Dictionary:
	return {
		"tris": int(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)),
		"draws": int(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)),
	}
