extends Node3D
var cam := Camera3D.new()
var sun := DirectionalLight3D.new()
var parts := {}
var vps: Array[SubViewport] = []
var n := 0
var probes: SetProbes
var folk: Array[MeshInstance3D] = []
func arr(cols: Array, noise: float) -> Texture2DArray:
	var ims: Array[Image] = []
	for c: Color in cols:
		var im := Image.create(64, 64, true, Image.FORMAT_RGBA8)
		for y in 64:
			for x in 64:
				var v := 1.0 + noise * (randf() - 0.5) * 2.0 - (0.35 * noise * 4.0 if (x % 16 == 0 or y % 32 == 0) else 0.0)
				im.set_pixel(x, y, Color(c.r * v, c.g * v, c.b * v, c.a))
		im.generate_mipmaps(); ims.append(im)
	var t := Texture2DArray.new(); t.create_from_images(ims); return t
func _ready() -> void:
	var doc := GLTFDocument.new(); var st := GLTFState.new(); doc.append_from_file("res://toy.glb", st)
	var root := doc.generate_scene(st); add_child(root)
	var info: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://toy.json"))
	var m := ShaderMaterial.new(); m.shader = load("res://set_lit.gdshader")
	m.set_shader_parameter("lib_albedo", arr([Color(.42,.24,.12), Color(.72,.62,.48), Color(.28,.3,.38), Color(.4,.38,.36)], .1))
	m.set_shader_parameter("lib_nrm", arr([Color(.5,.5,.5,1), Color(.5,.5,.9,1), Color(.5,.5,.6,1), Color(.5,.5,.8,1)], 0.0))
	for k in ["a", "b"]:
		m.set_shader_parameter("light_" + k, ImageTexture.create_from_image(Image.load_from_file("res://toy_%s.png" % k)))
		var r: Array = info["range_" + k]; m.set_shader_parameter("range_" + k, Vector3(r[0], r[1], r[2]))
	for c in root.find_children("*", "", true, false):
		var gi := c as GeometryInstance3D
		if gi == null: continue
		gi.material_override = m; parts[String(gi.name)] = gi
	var m2: ShaderMaterial = m.duplicate(); m2.set_shader_parameter("light_b", ImageTexture.create_from_image(Image.load_from_file("res://toy_m.png")))
	var rm: Array = info["range_m"]; m2.set_shader_parameter("range_b", Vector3(rm[0], rm[1], rm[2]))
	var twin := root.duplicate(); add_child(twin); (twin as Node3D).transform = Transform3D(Basis(Vector3(0, 0, 1), Vector3(0, 1, 0), Vector3(1, 0, 0)), Vector3(8.5, 0, -2.0))
	for c in twin.find_children("*", "", true, false):
		var gi := c as GeometryInstance3D
		if gi != null: gi.material_override = m2; parts[String(gi.name) + "_twin"] = gi
	print("PARTS ", parts.keys(), " ranges ", info["range_a"], info["range_b"])
	add_child(cam); cam.make_current(); Iso3D.aim(cam, Vector3(6.0, 0.6, 1.5), 620.0)
	sun.light_energy = 1.0; sun.shadow_enabled = true; sun.rotation_degrees = Vector3(-50, -35, 0); add_child(sun)
	var we := WorldEnvironment.new(); we.environment = Environment.new(); we.environment.background_mode = Environment.BG_COLOR
	we.environment.background_color = Color(.02,.03,.06); we.environment.tonemap_mode = Environment.TONE_MAPPER_AGX
	we.environment.glow_enabled = true; add_child(we)
	probes = SetProbes.new(info["probes"]["in"])
	var am := ShaderMaterial.new(); am.shader = Shader.new(); am.shader.code = "shader_type spatial; render_mode ambient_light_disabled;\n#include \"res://w3_actor.gdshaderinc\"\nvoid fragment(){ ALBEDO=vec3(.6,.55,.5); ROUGHNESS=.8; EMISSION=ALBEDO*w3_cube(NORMAL, INV_VIEW_MATRIX);} void light(){DIFFUSE_LIGHT += max(dot(NORMAL,LIGHT),0.0)*ATTENUATION*LIGHT_COLOR/PI;}"
	for q in [Vector3(1.0,.8,1.5), Vector3(3.1,.8,2.0), Vector3(4.8,.8,3.6), Vector3(1.2,.8,4.2)]:
		var mi := MeshInstance3D.new(); var cm2 := CapsuleMesh.new(); cm2.radius = .28; cm2.height = 1.6; mi.mesh = cm2; mi.position = q; mi.material_override = am; add_child(mi); folk.append(mi)
	# ground
	var g := MeshInstance3D.new(); var pm := PlaneMesh.new(); pm.size = Vector2(20, 20); g.mesh = pm; g.position = Vector3(3, -.11, 2.5)
	var gm := ShaderMaterial.new(); gm.shader = Shader.new(); gm.shader.code = "shader_type spatial; render_mode ambient_light_disabled; global uniform vec3 w3_sky; global uniform vec4 w3_grid_rect; global uniform sampler2D w3_grid : filter_linear, repeat_disable; varying vec3 p; void vertex(){p=(MODEL_MATRIX*vec4(VERTEX,1.0)).xyz;} void fragment(){vec3 a=vec3(.22,.2,.17); ALBEDO=a; ROUGHNESS=.9; EMISSION=a*(w3_sky+texture(w3_grid,(p.xz-w3_grid_rect.xy)*w3_grid_rect.z).rgb*w3_grid_rect.w);}"
	g.material_override = gm; add_child(g)
	# light grid: 128 x 128 over 20 x 20 units from (-7, -7.5); walls of the room with the door gap in front
	var wall := Image.create(128, 128, false, Image.FORMAT_R8)
	var put := func(x0: float, z0: float, x1: float, z1: float) -> void:
		for y in range(int((z0 + 7.5) * 6.4), int((z1 + 7.5) * 6.4) + 1):
			for x in range(int((x0 + 7) * 6.4), int((x1 + 7) * 6.4) + 1): wall.set_pixel(x, y, Color.WHITE)
	put.call(-.15, -.15, 6.15, .15); put.call(-.15, 0, .15, 5); put.call(0, 4.85, 2.4, 5.15); put.call(3.4, 4.85, 6, 5.15); put.call(5.85, 0, 6.15, 5.15)
	var wt := ImageTexture.create_from_image(wall)
	for i in 2:
		var vp := SubViewport.new(); vp.size = Vector2i(128, 128); vp.use_hdr_2d = true; vp.disable_3d = true; vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
		var cr := ColorRect.new(); cr.size = Vector2(128, 128); var cm := ShaderMaterial.new(); cm.shader = load("res://light_grid.gdshader"); cr.material = cm
		vp.add_child(cr); add_child(vp); vps.append(vp)
		cm.set_shader_parameter("walls", wt); cm.set_shader_parameter("count", 2)
		cm.set_shader_parameter("lamp", [Vector4((2.9 + 7) / 20, (4.6 + 7.5) / 20, .28, .05), Vector4((9.5 + 7) / 20, (6.5 + 7.5) / 20, .3, .05)])
		cm.set_shader_parameter("tone", [Vector4(3.0, 1.35, .45, 0), Vector4(.4, .8, 2.2, 0)])
	for i in 2: (vps[i].get_child(0) as ColorRect).material.set_shader_parameter("before", vps[1 - i].get_texture())
	RenderingServer.global_shader_parameter_set("w3_grid_rect", Vector4(-7, -7.5, 1.0 / 20.0, 1.0))
	# camera check against the 2D view
	var cam2 := Camera2D.new(); add_child(cam2); cam2.make_current()
	var tm := TileMapLayer.new(); var ts := TileSet.new(); ts.tile_shape = TileSet.TILE_SHAPE_ISOMETRIC; ts.tile_layout = TileSet.TILE_LAYOUT_DIAMOND_DOWN; ts.tile_size = Vector2i(64, 32); tm.tile_set = ts; add_child(tm)
	cam2.zoom = Vector2(1.7, 1.7); cam2.position = tm.map_to_local(Vector2i(2, 2))
	await get_tree().process_frame
	var c3 := Camera3D.new(); add_child(c3); Iso3D.aim(c3, Iso3D.at(Vector2i(2, 2)), 720.0 / 1.7); c3.make_current()
	await get_tree().process_frame; await get_tree().process_frame
	var worst := 0.0
	for c in [Vector2i(0, 0), Vector2i(5, 1), Vector2i(-3, 4), Vector2i(8, 8)]:
		var a2 := get_viewport().get_canvas_transform() * tm.map_to_local(c); var a3 := c3.unproject_position(Iso3D.at(c)); worst = maxf(worst, a2.distance_to(a3))
		var back := Iso3D.from_px(tm.map_to_local(c), tm.map_to_local(Vector2i.ZERO)); worst = maxf(worst, 100.0 * back.distance_to(Iso3D.at(c)))
	var up2 := get_viewport().get_canvas_transform() * (tm.map_to_local(Vector2i(1, 1)) - Vector2(0, 84)); var up3 := c3.unproject_position(Iso3D.at(Vector2i(1, 1), Iso3D.up_of_px(84.0)))
	print("ALIGN worst px ", worst, " height px ", up2.distance_to(up3)); cam2.enabled = false; cam.make_current()
	looks()
var cur := [Color(), Color(), 0.0]
func setg(sky: Color, sn: Color, live: float) -> void:
	cur = [sky, sn, live]
	RenderingServer.global_shader_parameter_set("w3_sky", Vector3(sky.r, sky.g, sky.b)); RenderingServer.global_shader_parameter_set("w3_sun", Vector3(sn.r, sn.g, sn.b))
	RenderingServer.global_shader_parameter_set("w3_live_sun", live); sun.visible = live > .5; sun.light_color = sn.linear_to_srgb(); 
func look(nm: String, open: float, fire: float) -> void:
	for k: String in parts:
		var gi: GeometryInstance3D = parts[k]
		gi.set_instance_shader_parameter("fire_a", Vector3(1.0, .42, .13) * fire); gi.set_instance_shader_parameter("fire_b", Vector3(1.0, .62, .27) * fire)
		var d := open if (k.begins_with("roof") or k.begins_with("front")) else 0.0
		gi.set_instance_shader_parameter("dissolve", d); gi.visible = d < .99
	var sk: Vector3 = Vector3(cur[0].r, cur[0].g, cur[0].b); var su := Vector3(cur[1].r, cur[1].g, cur[1].b)
	var t0 := Time.get_ticks_usec()
	for f in folk: SetProbes.put(f, probes.read(f.position, [Vector3(1.0, .42, .13) * fire, Vector3(1.0, .62, .27) * fire, Vector3.ZERO, sk, su, Vector3.ZERO if cur[2] > .5 else su] as Array[Vector3]))
	print(nm, " probe read us each ", (Time.get_ticks_usec() - t0) / 4)
	for i in 14:
		vps[i % 2].render_target_update_mode = SubViewport.UPDATE_ONCE; RenderingServer.global_shader_parameter_set("w3_grid", vps[i % 2].get_texture()); await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("res://shot_%s.png" % nm)
func looks() -> void:
	setg(Color(.03,.05,.12), Color(.02,.03,.06), 0.0); await look("night_open", 1.0, 1.6); await look("night_closed", 0.0, 1.6); await look("half", .5, 1.6)
	setg(Color(.35,.42,.55), Color(1.3,1.15,.9), 1.0); await look("day_live", 1.0, .5); setg(Color(.35,.42,.55), Color(1.3,1.15,.9), 0.0); await look("day_stored", 1.0, .5)
	RenderingServer.global_shader_parameter_set("w3_voxel", 0.0625); await look("vox_day", 1.0, .5); setg(Color(.03,.05,.12), Color(.02,.03,.06), 0.0); await look("vox_night", 1.0, 1.6)
	vps[1].get_texture().get_image().save_png("res://shot_grid.png"); get_tree().quit()
