extends Node3D
var mm: ShaderMaterial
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
	var doc := GLTFDocument.new(); var st := GLTFState.new(); doc.append_from_file("res://room.glb", st)
	var root := doc.generate_scene(st); add_child(root)
	var info: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://room.json"))
	var m := ShaderMaterial.new(); m.shader = load("res://set_lit.gdshader")
	m.set_shader_parameter("lib_albedo", arr([Color(.42,.24,.12), Color(.72,.62,.48), Color(.28,.3,.38), Color(.4,.38,.36)], .1))
	m.set_shader_parameter("lib_nrm", arr([Color(.5,.5,.5,1), Color(.5,.5,.9,1), Color(.5,.5,.6,1), Color(.5,.5,.8,1)], 0.0))
	for k in ["a", "b"]:
		m.set_shader_parameter("light_" + k, ImageTexture.create_from_image(Image.load_from_file("res://room_%s.png" % k)))
		var r: Array = info["range_" + k]; m.set_shader_parameter("range_" + k, Vector3(r[0], r[1], r[2]))
	mm = m.duplicate()
	for k: String in ["albedo", "nrm"]:
		var big := Image.load_from_file("res://models_in_%s.png" % k); var ims: Array[Image] = []
		for q in 8:
			var im := big.get_region(Rect2i((q % 8) * 512, (q / 8) * 512, 512, 512)); im.generate_mipmaps(); ims.append(im)
		var ta := Texture2DArray.new(); ta.create_from_images(ims); mm.set_shader_parameter("lib_" + k, ta)
	for c in root.find_children("*", "", true, false):
		var gi := c as GeometryInstance3D
		if gi == null: continue
		gi.material_override = (mm if String(gi.name).ends_with("_m") else m); parts[String(gi.name)] = gi
	RenderingServer.global_shader_parameter_set("w3_grid_rect", Vector4(0,0,.05,0))
	add_child(cam); cam.make_current(); Iso3D.aim(cam, Vector3(4.5, 0.4, 3.6), 560.0)
	sun.light_energy = 1.0; sun.shadow_enabled = true; sun.rotation_degrees = Vector3(-50, -35, 0); add_child(sun)
	var we := WorldEnvironment.new(); we.environment = Environment.new(); we.environment.background_mode = Environment.BG_COLOR
	we.environment.background_color = Color(.02,.03,.06); we.environment.tonemap_mode = Environment.TONE_MAPPER_AGX
	we.environment.glow_enabled = true; add_child(we)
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
	for i in 6: await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("res://shot_%s.png" % nm)
func looks() -> void:
	setg(Color(.03,.05,.12), Color(.02,.03,.06), 0.0); await look("r_night", 1.0, 1.5)
	setg(Color(.35,.42,.55), Color(1.3,1.15,.9), 0.0); await look("r_day", 1.0, .5)
	print("DRAWS ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), " TRIS ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)); get_tree().quit()
