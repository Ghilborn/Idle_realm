extends SceneTree
## A picture of every indoor and decor model in the game's angle, all lit the same.  xvfb-run godot --path . --resolution 256x256 --script res://tools/world3d/decor_catalogue.gd -- LIST.json OUT_DIR
## LIST.json: [{id, path, array: a picture array, "atlas:<file>" beside it, or "" for its own material}, ...]. Writes <id>.png and sizes.json.

func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var list: Array = JSON.parse_string(FileAccess.get_file_as_string(args[0]))
	var we := WorldEnvironment.new()
	we.environment = SkyClock.film()
	we.environment.background_color = Color(0.10, 0.115, 0.13)
	we.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	we.environment.ambient_light_color = Color(1, 1, 1)
	we.environment.ambient_light_energy = 0.55
	root.add_child(we)
	var clock := SkyClock.new()
	clock.sun = SkyClock.make_sun()
	root.add_child(clock.sun)
	clock.environment = we.environment
	clock.live_sun = true
	clock.apply(clock.at(11.0))
	we.environment.background_mode = Environment.BG_COLOR
	RenderingServer.global_shader_parameter_set("w3_voxel", 0.0)
	var cam := Camera3D.new()
	root.add_child(cam)
	var made := {}
	var out := {}
	for one: Dictionary in list:
		var state := GLTFState.new()
		var doc := GLTFDocument.new()
		if doc.append_from_file(one.path, state) != OK:
			print("ERROR no ", one.path)
			continue
		var scene := doc.generate_scene(state)
		root.add_child(scene)
		var box := AABB()
		var tris := 0
		for mi: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
			var b := mi.global_transform * mi.get_aabb()
			box = b if box.size == Vector3.ZERO else box.merge(b)
			for s in mi.mesh.get_surface_count():
				tris += (mi.mesh as ArrayMesh).surface_get_array_index_len(s) / 3
			var array := String(one.array)
			if array == "":
				continue
			if not made.has(array):
				if array.begins_with("atlas:"):
					var m := StandardMaterial3D.new()
					m.vertex_color_use_as_albedo = array == "atlas:"
					var dir := String(one.path).get_base_dir()
					for name_: String in [array.substr(6), array.substr(6) + "_col.png", array.substr(6) + "_albedo.png", array.substr(6) + ".png", array.substr(6) + "_alb.png"]:
						if FileAccess.file_exists(dir + "/" + name_) and not DirAccess.dir_exists_absolute(dir + "/" + name_):
							m.albedo_texture = ImageTexture.create_from_image(Image.load_from_file(dir + "/" + name_))
							break
					made[array] = m
				else:
					var m := SetLibrary.set_material(array)
					m.set_shader_parameter("stored", false)
					made[array] = SetLibrary.painted(m) if array.begins_with("models_") else SetLibrary.outside(m)
			if array == "atlas:" or not array.begins_with("atlas:") or (made[array] as StandardMaterial3D).albedo_texture != null:
				mi.material_override = made[array]
		var lo := Vector2(INF, INF)
		var hi := -lo
		for i in 8:
			var p := ScreenSieve.on_screen(box.get_endpoint(i))
			lo = lo.min(p)
			hi = hi.max(p)
		Iso3D.aim(cam, box.get_center(), 100.0)
		cam.size = maxf(hi.x - lo.x, hi.y - lo.y) * 1.08
		for i in 2:
			await process_frame
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png("%s/%s.png" % [args[1], one.id])
		out[one.id] = [snappedf(box.size.x, 0.01), snappedf(box.size.y, 0.01), snappedf(box.size.z, 0.01), tris]
		scene.free()
	FileAccess.open(args[1] + "/sizes.json", FileAccess.WRITE).store_string(JSON.stringify(out))
	print("CATALOGUE OK ", out.size())
	quit()
