extends SceneTree
## Which twigs, leaves and flowers of the trees, beds and bushes the camera sees: it never turns, and a plant is turned by little, so a good half of them only
## ever lies behind the others (docs/plans/world_rebuild, S3-33). Makes assets/world3d/pieces/leaves_seen.res for Plants3D.light_mesh: for each plant its cards,
## the best seen first, and how much of what is seen each hides. Run it again after a plant changed (the test "plants" says so):
##   xvfb-run -a godot --path . --script res://tools/world3d/leaves_seen.gd

const OUT := "res://assets/world3d/pieces/leaves_seen.res"
const SIDE := 1024  # points a picture
const PETAL := 4.0  # a blossom is small, but it is what the eye goes to: it counts so many times
const FINE := 110.0  # points a unit at most: about twice a phone


func _init() -> void:
	_run.call_deferred()


func _run() -> void:
	var vp := SubViewport.new()
	vp.size = Vector2i(SIDE, SIDE)
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	vp.own_world_3d = true
	vp.world_3d = World3D.new()
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color.BLACK
	env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	vp.world_3d.environment = env
	root.add_child(vp)
	var cam := Camera3D.new()
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.basis = Basis.looking_at(-ScreenSieve.TO_CAMERA, Vector3.UP)
	vp.add_child(cam)
	cam.current = true
	var mi := MeshInstance3D.new()
	vp.add_child(mi)
	var mat: ShaderMaterial = Pieces3D.leaf_material().duplicate()
	mat.shader = _shader()
	mat.set_shader_parameter("blows", 0.0)
	mi.material_override = mat
	var add := "--add" in OS.get_cmdline_user_args()  # (only the plants that are not in the list yet, or have changed since)
	var out: Dictionary = load(OUT).get_meta("cards").duplicate() if add else {}
	for f in ResourceLoader.list_directory("res://assets/world3d/pieces"):
		var id := f.get_basename()
		if not (f.begins_with("tr_") and f.ends_with(".glb")) or id.ends_with("_lo"):
			continue
		if add and out.has(id) and Plants3D.fits((Pieces3D.mesh_of(id, 1) as ArrayMesh).surface_get_arrays(0), out[id]):
			continue
		var mesh := Pieces3D.mesh_of(id, 1) as ArrayMesh
		if mesh.get_surface_count() != 1:
			continue
		var a := mesh.surface_get_arrays(0)
		if a[Mesh.ARRAY_COLOR] == null:
			continue
		var whole := hash(a[Mesh.ARRAY_INDEX])
		Plants3D.thin_bed(id, a)
		var cards := Plants3D.units(id, a)
		if cards.is_empty():
			continue
		var n := (a[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
		var was: PackedInt32Array = a[Mesh.ARRAY_INDEX]
		var of := PackedInt32Array()
		var ids := PackedFloat32Array()
		var layers: PackedColorArray = a[Mesh.ARRAY_COLOR]
		for c in cards.size():
			for k: int in cards[c]:
				of.append(k)
				ids.append(c + 1)
		for k in Mesh.ARRAY_INDEX:
			if a[k] != null:
				a[k] = FrontOnly._pick(a[k], of, n)
		a[Mesh.ARRAY_CUSTOM0] = ids
		a[Mesh.ARRAY_INDEX] = null
		var marked := ArrayMesh.new()
		marked.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a, [], {}, Mesh.ARRAY_CUSTOM_R_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
		mi.mesh = marked
		var box := mesh.get_aabb().grow(0.5)
		cam.size = minf(maxf(box.size.length(), 2.0), SIDE / FINE) if box.size.length() < SIDE / FINE else box.size.length()
		cam.position = box.get_center() * Vector3(0, 1, 0) + ScreenSieve.TO_CAMERA * 40.0
		cam.far = 100.0
		var seen := PackedFloat32Array()
		seen.resize(cards.size())
		var turns: Array = range(5).map(func(i: int) -> float: return Plants3D.TURNS * (i / 2.0 - 1.0)) if Plants3D.is_tree(id) else range(8).map(func(i: int) -> float: return TAU * i / 8.0)
		for turn: float in turns:
			mi.transform = Transform3D(Basis(Vector3.UP, turn), Vector3.ZERO)
			for _k in 2:
				await RenderingServer.frame_post_draw
			var data := vp.get_texture().get_image()
			data.convert(Image.FORMAT_RGBA8)
			var px := data.get_data().to_int32_array()
			px.sort()  # (a loop over a million points takes a second)
			for c in cards.size():
				var paint := _paint(c + 1)
				seen[c] += (px.bsearch(paint, false) - px.bsearch(paint)) * (PETAL if floori(layers[cards[c][0]].a * 64.0) == 54 else 1.0)
		var order := range(cards.size())
		order.sort_custom(func(x: int, y: int) -> bool: return seen[x] > seen[y])
		var sum := 0.0
		for c in cards.size():
			sum += seen[c]
		var share := PackedByteArray()  # of all that is seen, what is still missing after this card, in 200ths
		var so_far := 0.0
		var marks := {}
		for i in order.size():
			so_far += seen[order[i]]
			share.append(ceili((1.0 - so_far / sum) * 200.0))
			for m: float in [0.7, 0.85, 0.9, 0.96, 0.97]:
				if so_far / sum >= m and not marks.has(m):
					marks[m] = "%d%%" % roundi((i + 1) * 100.0 / order.size())
		out[id] = [n, whole, PackedInt32Array(order), share]
		print("%-16s %5d parts of %5d triangles; parts for a share of what is seen: %s" % [id, cards.size(), was.size() / 3, marks])
	var made := Resource.new()
	made.set_meta("cards", out)
	ResourceSaver.save(made, OUT, ResourceSaver.FLAG_COMPRESS)
	quit()


## A part's colour in the picture, as one number (steps that the renderer's ten bits hold exactly).
static func _paint(k: int) -> int:
	var out := PackedByteArray()
	for v: int in [k & 31, k >> 5 & 31, (k >> 10 & 31) + 1]:
		out.append(roundi((1.055 * pow((v * 15.0 + 16.0) * 2.0 / 1023.0, 1.0 / 2.4) - 0.055) * 255.0))
	out.append(255)
	return out.decode_s32(0)


## The shader of the plants, but each card in a colour that is its number.
func _shader() -> Shader:
	var s := Shader.new()
	var code := FileAccess.get_file_as_string("res://shaders/world3d/leaf.gdshader")
	code = code.replace("render_mode ambient_light_disabled, cull_disabled;", "render_mode unshaded, cull_disabled, fog_disabled;\nvarying flat float number;")
	code = code.replace("void vertex() {", "void vertex() {\n\tnumber = CUSTOM0.x;")
	var at := code.find("#ifdef FRONT_IN\n\tEMISSION")
	code = code.substr(0, at) + "\tint k = int(number + 0.5);\n\tALBEDO = k == 0 ? vec3(0.0) : (vec3(float(k & 31), float((k >> 5) & 31), float((k >> 10) & 31) + 1.0) * 15.0 + 16.0) * 2.0 / 1023.0;\n\tEMISSION = vec3(0.0);\n" + code.substr(at)
	s.code = code
	return s
