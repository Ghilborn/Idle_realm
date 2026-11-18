extends SceneTree
## A look test for a voxel art style: a small overworld scene and a mine, built from cubes and
## drawn by Godot's 3D engine with an isometric orthographic camera (the game's mobile renderer).
## Run with a window (it renders); it saves build/mockups/voxel.png and quits:
##   Godot --path . --script res://tools/voxel_mockup.gd

const BG := Color("1e1b17")
const MATTE := 0
const WET := 1
const GLOW := 2


class Vox:
	var cells := {}  # Vector3i -> [Color, layer]
	var rng := RandomNumberGenerator.new()

	func put(p: Vector3i, c: Color, jit := 0.035, layer := 0) -> void:
		var j := rng.randf_range(-jit, jit)
		cells[p] = [Color(clampf(c.r + j, 0, 1), clampf(c.g + j, 0, 1), clampf(c.b + j, 0, 1)), layer]

	func box(a: Vector3i, b: Vector3i, c: Color, jit := 0.035, layer := 0) -> void:
		for x in range(a.x, b.x + 1):
			for y in range(a.y, b.y + 1):
				for z in range(a.z, b.z + 1):
					put(Vector3i(x, y, z), c, jit, layer)


const PANEL := 900

var noise := FastNoiseLite.new()
var _views: Array[SubViewport] = []
var _frames := 0


func _init() -> void:
	noise.seed = 7
	noise.frequency = 0.09
	_panel(_overworld())
	_panel(_mine())


func _process(_delta: float) -> bool:
	_frames += 1
	if _frames < 12:
		return false
	var sheet := Image.create(PANEL * 2 + 12, PANEL, false, Image.FORMAT_RGBA8)
	sheet.fill(BG)
	for i in _views.size():
		var img := _views[i].get_texture().get_image()
		img.convert(Image.FORMAT_RGBA8)
		sheet.blit_rect(img, Rect2i(Vector2i.ZERO, img.get_size()), Vector2i(i * (PANEL + 12), 0))
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://build/mockups"))
	sheet.save_png("res://build/mockups/voxel.png")
	print("saved build/mockups/voxel.png")
	return true


# --- scene setup -------------------------------------------------------------------------------

func _panel(scene: Dictionary) -> void:
	var sv := SubViewport.new()
	sv.own_world_3d = true
	sv.size = Vector2i(PANEL, PANEL)
	sv.msaa_3d = Viewport.MSAA_4X
	sv.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(sv)
	_views.append(sv)
	var v: Vox = scene.vox
	var centre: Vector3 = scene.centre
	_add_meshes(sv, v)
	var cam := Camera3D.new()
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.size = scene.zoom
	cam.far = 500.0
	cam.rotation_degrees = Vector3(-30, 45, 0)
	sv.add_child(cam)
	cam.position = centre + cam.basis.z * 200.0
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = BG
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = scene.ambient
	env.ambient_light_energy = scene.ambient_energy
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure = scene.exposure
	env.glow_enabled = true
	env.glow_intensity = 0.7
	env.glow_hdr_threshold = 0.9
	var we := WorldEnvironment.new()
	we.environment = env
	sv.add_child(we)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-52, 20, 0)
	sun.light_color = scene.sun_color
	sun.light_energy = scene.sun
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 400.0
	sv.add_child(sun)
	for l: Array in scene.lights:
		var o := OmniLight3D.new()
		o.position = l[0]
		o.light_color = l[1]
		o.light_energy = l[2]
		o.omni_range = l[3]
		o.shadow_enabled = true
		sv.add_child(o)


func _add_meshes(sv: SubViewport, v: Vox) -> void:
	var dirs := [Vector3i.UP, Vector3i.DOWN, Vector3i.LEFT, Vector3i.RIGHT, Vector3i.FORWARD, Vector3i.BACK]
	var by_layer := [[], [], []]
	for p: Vector3i in v.cells:
		var shown := false
		for d: Vector3i in dirs:
			if not v.cells.has(p + d):
				shown = true
				break
		if shown:
			by_layer[v.cells[p][1]].append(p)
	for layer in 3:
		var keys: Array = by_layer[layer]
		if keys.is_empty():
			continue
		var mat := StandardMaterial3D.new()
		mat.vertex_color_use_as_albedo = true
		mat.vertex_color_is_srgb = true
		match layer:
			MATTE:
				mat.roughness = 1.0
			WET:
				mat.roughness = 0.15
				mat.metallic_specular = 0.9
			GLOW:
				mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = true
		var bm := BoxMesh.new()
		bm.size = Vector3.ONE
		mm.mesh = bm
		mm.instance_count = keys.size()
		for i in keys.size():
			var p: Vector3i = keys[i]
			mm.set_instance_transform(i, Transform3D(Basis(), Vector3(p)))
			var c: Color = v.cells[p][0]
			if layer == GLOW:
				c = c * 1.6  # over-bright so the glow pass blooms it
				c.a = 1.0
			mm.set_instance_color(i, c)
		var mi := MultiMeshInstance3D.new()
		mi.multimesh = mm
		mi.material_override = mat
		sv.add_child(mi)


# --- the overworld -----------------------------------------------------------------------------

func _overworld() -> Dictionary:
	var v := Vox.new()
	v.rng.seed = 11
	var n := 48
	var grass_a := Color(0.25, 0.35, 0.17)
	var grass_b := Color(0.36, 0.46, 0.22)
	var dirt := Color(0.38, 0.28, 0.18)
	var stone := Color(0.33, 0.32, 0.31)
	var sand := Color(0.64, 0.57, 0.40)
	var water := Color(0.24, 0.39, 0.52)
	var tops := {}
	for x in n:
		for z in n:
			var edge := x + z + noise.get_noise_2d(x * 3.0, z * 3.0) * 5.0
			var h := 2 if edge < 12 else (1 if edge < 23 else 0)
			var pond := pow((x - 35) / 7.5, 2) + pow((z - 11) / 5.5, 2)
			var path := absf((x - 20) * 29.0 + (z - 47) * 27.0) / Vector2(29, 27).length()
			for y in range(-3, h):
				v.put(Vector3i(x, y, z), stone if y == -3 else dirt)
			var top := grass_a.lerp(grass_b, noise.get_noise_2d(x * 2.0, z * 2.0) * 0.5 + 0.5)
			if pond <= 1.0:
				v.put(Vector3i(x, h - 1, z), water.lerp(Color(0.5, 0.65, 0.75), 0.6 if v.rng.randf() < 0.07 else 0.0), 0.02, WET)
				v.cells.erase(Vector3i(x, h, z))
				tops[Vector2i(x, z)] = -99
				continue
			if pond <= 1.45:
				top = sand
			elif path < 2.4 and h == 0:
				top = Color(0.47, 0.42, 0.34) if v.rng.randf() < 0.6 else Color(0.42, 0.33, 0.23)
			v.put(Vector3i(x, h, z), top)
			tops[Vector2i(x, z)] = h if top != sand and path >= 2.4 else -99
	# Lily pads.
	for p: Vector3i in [Vector3i(33, -1, 9), Vector3i(37, -1, 13), Vector3i(38, -1, 12)]:
		v.put(p + Vector3i.UP, Color(0.30, 0.50, 0.22))
	_oak(v, Vector3i(8, 1, 31), 9.0)
	_oak(v, Vector3i(44, 1, 4), 6.5)
	_pine(v, Vector3i(5, 3, 5), 1.0)
	_pine(v, Vector3i(13, 3, 3), 0.8)
	_pine(v, Vector3i(4, 2, 15), 0.7)
	_rock(v, Vector3(24, 1, 7), Vector3(3.0, 2.2, 2.5))
	_rock(v, Vector3(44, 1, 26), Vector3(2.2, 1.8, 2.0))
	_rock(v, Vector3(27, 1, 9), Vector3(1.5, 1.2, 1.4))
	_bush(v, Vector3(19, 1, 22))
	_bush(v, Vector3(6, 1, 43))
	_bush(v, Vector3(28, 1, 44))
	# Flowers and tufts of tall grass on the open grass.
	var flowers := [Color(0.95, 0.85, 0.30), Color(0.92, 0.92, 0.88), Color(0.70, 0.45, 0.85), Color(0.85, 0.30, 0.25)]
	for i in 160:
		var x := v.rng.randi_range(0, n - 1)
		var z := v.rng.randi_range(0, n - 1)
		var h: int = tops.get(Vector2i(x, z), -99)
		if h < 0 and h != 0:
			continue
		if v.cells.has(Vector3i(x, h + 1, z)):
			continue
		if i < 45:
			v.put(Vector3i(x, h + 1, z), flowers[i % flowers.size()], 0.03)
		else:
			v.put(Vector3i(x, h + 1, z), Color(0.40, 0.55, 0.25), 0.05)
			if v.rng.randf() < 0.4:
				v.put(Vector3i(x, h + 2, z), Color(0.48, 0.62, 0.28), 0.05)
	_campfire(v, Vector3i(19, 1, 39))
	# The hero on the path, sword drawn, facing a slime.
	_hero(v, Vector3i(30, 1, 35), 1, "sword")
	_slime(v, Vector3i(38, 1, 30))
	return {"vox": v, "centre": Vector3(24, 11, 24), "zoom": 86.0, "ambient": Color(0.62, 0.68, 0.80),
		"ambient_energy": 0.55, "sun": 1.25, "sun_color": Color(1.0, 0.95, 0.85), "exposure": 1.05,
		"lights": [[Vector3(19.5, 5, 39.5), Color(1.0, 0.6, 0.25), 1.6, 12.0]]}


func _oak(v: Vox, o: Vector3i, r: float) -> void:
	var bark := Color(0.36, 0.26, 0.18)
	var trunk_h := int(r * 2.0)
	v.box(o, o + Vector3i(1, trunk_h, 1), bark)
	for d: Vector3i in [Vector3i(-1, 0, 0), Vector3i(2, 0, 1), Vector3i(0, 0, 2), Vector3i(1, 0, -1)]:
		v.put(o + d, bark.darkened(0.1))
	var c := Vector3(o) + Vector3(0.5, trunk_h + r * 0.6, 0.5)
	var blobs := [[c, r], [c + Vector3(r * 0.5, -r * 0.35, -r * 0.4), r * 0.7], [c + Vector3(-r * 0.5, -r * 0.25, r * 0.4), r * 0.65]]
	for b: Array in blobs:
		var bc: Vector3 = b[0]
		var br: float = b[1]
		var ri := int(ceil(br + 1))
		for x in range(-ri, ri + 1):
			for y in range(-ri, ri + 1):
				for z in range(-ri, ri + 1):
					var p := bc + Vector3(x, y * 1.15, z)
					var d := Vector3(x, y * 1.15, z).length() + noise.get_noise_3d(p.x * 4.0, p.y * 4.0, p.z * 4.0) * 1.6
					if d > br:
						continue
					var lit := clampf((y + br) / (2.0 * br), 0.0, 1.0)
					var leaf := Color(0.15, 0.27, 0.13).lerp(Color(0.30, 0.45, 0.20), lit)
					v.put(Vector3i(roundi(bc.x + x), roundi(bc.y + y), roundi(bc.z + z)), leaf, 0.04)


func _pine(v: Vox, o: Vector3i, s: float) -> void:
	v.box(o, o + Vector3i(0, 4, 0), Color(0.32, 0.22, 0.15))
	var y := o.y + 4
	for tier in 4:
		var rad := (6.0 - tier * 1.2) * s
		for step in 6:
			var rr := rad * (1.0 - step / 6.5)
			var ri := int(ceil(rr))
			for x in range(-ri, ri + 1):
				for z in range(-ri, ri + 1):
					if x * x + z * z <= rr * rr + 0.5:
						var shade := 0.5 + 0.5 * (x + z) / maxf(1.0, rr * 2.0)
						v.put(Vector3i(o.x + x, y, o.z + z), Color(0.10, 0.22, 0.16).lerp(Color(0.18, 0.33, 0.22), shade), 0.03)
			y += 1
	v.box(Vector3i(o.x, y, o.z), Vector3i(o.x, y + 1, o.z), Color(0.16, 0.30, 0.20))


func _rock(v: Vox, c: Vector3, r: Vector3) -> void:
	var ri := Vector3i(ceili(r.x), ceili(r.y), ceili(r.z))
	for x in range(-ri.x, ri.x + 1):
		for y in range(0, ri.y + 1):
			for z in range(-ri.z, ri.z + 1):
				var q := Vector3(x / r.x, y / r.y, z / r.z)
				if q.length() + noise.get_noise_3d((c.x + x) * 5.0, y * 5.0, (c.z + z) * 5.0) * 0.35 <= 1.0:
					var g := 0.36 + 0.06 * y / r.y
					v.put(Vector3i(c) + Vector3i(x, y, z), Color(g, g * 0.97, g * 0.93), 0.04)


func _bush(v: Vox, c: Vector3) -> void:
	for x in range(-2, 3):
		for y in range(0, 3):
			for z in range(-2, 3):
				if Vector3(x, y * 1.3, z).length() <= 2.4 and v.rng.randf() < 0.92:
					v.put(Vector3i(c) + Vector3i(x, y, z), Color(0.17, 0.30, 0.14).lerp(Color(0.26, 0.40, 0.18), y / 2.0), 0.04)
	for i in 4:
		v.put(Vector3i(c) + Vector3i(v.rng.randi_range(-2, 2), v.rng.randi_range(1, 2), 2), Color(0.75, 0.15, 0.18), 0.02)


func _campfire(v: Vox, o: Vector3i) -> void:
	for a in 10:
		var ang := TAU * a / 10.0
		v.put(o + Vector3i(roundi(cos(ang) * 2.6), 0, roundi(sin(ang) * 2.6)), Color(0.42, 0.41, 0.40), 0.05)
	v.box(o + Vector3i(-1, 0, 0), o + Vector3i(1, 0, 0), Color(0.30, 0.20, 0.12))
	v.box(o + Vector3i(0, 0, -1), o + Vector3i(0, 0, 1), Color(0.34, 0.23, 0.14))
	var flame := [[Vector3i(0, 1, 0), Color(1.0, 0.85, 0.35)], [Vector3i(1, 1, 0), Color(1.0, 0.55, 0.15)],
		[Vector3i(0, 1, 1), Color(1.0, 0.55, 0.15)], [Vector3i(-1, 1, 0), Color(0.95, 0.35, 0.10)],
		[Vector3i(0, 2, 0), Color(1.0, 0.70, 0.25)], [Vector3i(0, 3, 0), Color(1.0, 0.45, 0.12)]]
	for f: Array in flame:
		v.put(o + f[0], f[1], 0.02, GLOW)


func _slime(v: Vox, o: Vector3i) -> void:
	for x in range(-3, 4):
		for y in range(0, 4):
			for z in range(-3, 4):
				if pow(x / 3.4, 2) + pow(y / 3.6, 2) + pow(z / 3.4, 2) <= 1.0:
					v.put(o + Vector3i(x, y, z), Color(0.40, 0.70, 0.30).lerp(Color(0.55, 0.85, 0.40), y / 3.0), 0.03, WET)
	v.put(o + Vector3i(3, 2, -1), Color(0.08, 0.10, 0.06), 0.0)
	v.put(o + Vector3i(3, 2, 1), Color(0.08, 0.10, 0.06), 0.0)
	v.put(o + Vector3i(-1, 3, 1), Color(0.85, 1.0, 0.8), 0.0, WET)


## A little hero, about two tiles tall. `rot` turns it in quarter turns: 0 faces +z, 1 faces +x,
## 2 faces -z, 3 faces -x. `tool` is "sword" (held down at the side) or "pick" (raised to swing).
func _hero(v: Vox, o: Vector3i, rot: int, tool: String) -> void:
	var skin := Color(0.86, 0.64, 0.48)
	var hair := Color(0.36, 0.22, 0.12)
	var tunic := Color(0.58, 0.17, 0.14)
	var pants := Color(0.24, 0.28, 0.38)
	var boot := Color(0.26, 0.17, 0.10)
	var leather := Color(0.32, 0.21, 0.11)
	var steel := Color(0.76, 0.79, 0.83)
	var gold := Color(0.90, 0.72, 0.28)
	var d := {}
	# Slim, normal proportions: 18 voxels tall, the head about a fifth of that.
	for side in [0, 2]:
		_lbox(d, Vector3i(side, 0, 0), Vector3i(side + 1, 1, 1), boot)
		_lbox(d, Vector3i(side, 0, 2), Vector3i(side + 1, 0, 2), boot)
		_lbox(d, Vector3i(side, 2, 0), Vector3i(side + 1, 7, 1), pants if side == 0 else pants.darkened(0.12))
	_lbox(d, Vector3i(0, 8, 0), Vector3i(3, 12, 1), tunic)
	_lbox(d, Vector3i(0, 8, 0), Vector3i(3, 8, 1), leather)
	_lbox(d, Vector3i(1, 8, 1), Vector3i(2, 8, 1), gold)
	# Left arm hangs down.
	_lbox(d, Vector3i(-1, 10, 0), Vector3i(-1, 12, 1), tunic.darkened(0.1))
	_lbox(d, Vector3i(-1, 8, 0), Vector3i(-1, 9, 1), skin)
	# Head with hair on top, at the back and a fringe.
	_lbox(d, Vector3i(0, 13, -1), Vector3i(3, 16, 1), skin)
	_lbox(d, Vector3i(0, 17, -1), Vector3i(3, 17, 1), hair)
	_lbox(d, Vector3i(0, 14, -1), Vector3i(3, 16, -1), hair)
	_lbox(d, Vector3i(0, 15, 0), Vector3i(0, 16, 0), hair)
	_lbox(d, Vector3i(3, 15, 0), Vector3i(3, 16, 0), hair)
	_lbox(d, Vector3i(0, 16, 1), Vector3i(3, 16, 1), hair)
	d[Vector3i(1, 15, 1)] = Color(0.10, 0.08, 0.08)
	d[Vector3i(2, 15, 1)] = Color(0.10, 0.08, 0.08)
	if tool == "pick":
		# Right arm raised, the pickaxe up over the head ready to swing.
		_lbox(d, Vector3i(4, 11, 0), Vector3i(4, 13, 1), tunic.darkened(0.1))
		_lbox(d, Vector3i(4, 14, 0), Vector3i(4, 15, 1), skin)
		_lbox(d, Vector3i(4, 13, 2), Vector3i(4, 21, 2), leather)
		_lbox(d, Vector3i(4, 21, -1), Vector3i(4, 21, 5), steel.darkened(0.2))
		d[Vector3i(4, 20, -1)] = steel
		d[Vector3i(4, 20, 5)] = steel
	else:
		_lbox(d, Vector3i(4, 10, 0), Vector3i(4, 12, 1), tunic.darkened(0.1))
		_lbox(d, Vector3i(4, 8, 0), Vector3i(4, 9, 1), skin)
		_lbox(d, Vector3i(4, 8, 2), Vector3i(4, 9, 2), leather)
		_lbox(d, Vector3i(4, 7, 1), Vector3i(4, 7, 3), gold)
		_lbox(d, Vector3i(4, 1, 2), Vector3i(4, 6, 2), steel)
		d[Vector3i(4, 10, 2)] = gold
	for p: Vector3i in d:
		var lx := p.x - 2
		var lz := p.z - 1
		var w := Vector2i(lx, lz)
		match rot:
			1: w = Vector2i(lz, -lx)
			2: w = Vector2i(-lx, -lz)
			3: w = Vector2i(-lz, lx)
		v.put(o + Vector3i(w.x, p.y, w.y), d[p], 0.015)


func _lbox(d: Dictionary, a: Vector3i, b: Vector3i, c: Color) -> void:
	for x in range(a.x, b.x + 1):
		for y in range(a.y, b.y + 1):
			for z in range(a.z, b.z + 1):
				d[Vector3i(x, y, z)] = c


# --- the mine ----------------------------------------------------------------------------------

func _mine() -> Dictionary:
	var v := Vox.new()
	v.rng.seed = 23
	var n := 40
	var floor_a := Color(0.27, 0.25, 0.23)
	var floor_b := Color(0.36, 0.33, 0.29)
	var wall_z := {}
	var wall_x := {}
	for i in n:
		wall_z[i] = 5 + int(round(noise.get_noise_1d(i * 4.0) * 3.0))
		wall_x[i] = 5 + int(round(noise.get_noise_1d(i * 4.0 + 300.0) * 3.0))
	for x in n:
		for z in n:
			v.put(Vector3i(x, -2, z), floor_a.darkened(0.2))
			v.put(Vector3i(x, -1, z), floor_a.darkened(0.1))
			var in_wall: bool = z < wall_z[x] or x < wall_x[z]
			if not in_wall:
				v.put(Vector3i(x, 0, z), floor_a.lerp(floor_b, noise.get_noise_2d(x * 3.0, z * 3.0) * 0.5 + 0.5), 0.05)
				continue
			var top := 22 + int(round(noise.get_noise_2d(x * 2.5 + 50.0, z * 2.5) * 4.0))
			for y in range(0, top + 1):
				var band := 0.04 * sin(y * 1.3 + noise.get_noise_2d(x * 6.0, z * 6.0) * 2.0)
				var g := 0.37 + band - (0.06 if y == top else 0.0)
				v.put(Vector3i(x, y, z), Color(g, g * 0.96, g * 0.92), 0.05)
	# A copper vein with gold flecks in the back wall, ore lumps poking out of the face.
	var copper := Color(0.74, 0.44, 0.20)
	for x in range(15, 25):
		var face: int = wall_z[x] - 1
		var mid := 7.0 + sin(x * 0.55) * 2.0
		for y in range(2, 14):
			if absf(y - mid) + noise.get_noise_2d(x * 7.0, y * 7.0) * 2.0 > 2.6:
				continue
			for dz in [0, -1]:
				if v.cells.has(Vector3i(x, y, face + dz)):
					v.put(Vector3i(x, y, face + dz), copper.lerp(Color(0.9, 0.6, 0.35), v.rng.randf() * 0.4), 0.04)
			if v.rng.randf() < 0.3:
				v.put(Vector3i(x, y, face + 1), copper.darkened(0.1), 0.05)
			if v.rng.randf() < 0.12:
				v.put(Vector3i(x, y, face), Color(1.0, 0.82, 0.35), 0.0, GLOW)
	# A thin blue valorite seam in the side wall.
	for z in range(23, 37):
		var face2: int = wall_x[z] - 1
		var mid2 := 4.0 + (z - 23) * 0.45
		for y in range(2, 11):
			if absf(y - mid2) + noise.get_noise_2d(z * 9.0, y * 9.0) * 1.5 <= 1.8 and v.cells.has(Vector3i(face2, y, z)):
				v.put(Vector3i(face2, y, z), Color(0.18, 0.32, 0.78), 0.05)
				if v.rng.randf() < 0.08:
					v.put(Vector3i(face2, y, z), Color(0.45, 0.65, 1.0), 0.0, GLOW)
	var lights := []
	# Torches on the walls.
	for t: Array in [[Vector3i(9, 0, 0), "z"], [Vector3i(0, 0, 20), "x"], [Vector3i(33, 0, 0), "z"]]:
		var p: Vector3i = t[0]
		var out := Vector3i(0, 0, 1) if t[1] == "z" else Vector3i(1, 0, 0)
		var at := Vector3i(p.x, 0, wall_z[p.x]) if t[1] == "z" else Vector3i(wall_x[p.z], 0, p.z)
		v.box(at + Vector3i(0, 7, 0), at + Vector3i(0, 9, 0), Color(0.33, 0.22, 0.13), 0.02)
		v.put(at + Vector3i(0, 10, 0), Color(1.0, 0.75, 0.30), 0.02, GLOW)
		v.put(at + Vector3i(0, 11, 0), Color(1.0, 0.50, 0.15), 0.02, GLOW)
		lights.append([Vector3(at) + Vector3(out) * 2.5 + Vector3(0, 10.5, 0), Color(1.0, 0.62, 0.30), 3.2, 20.0])
	# Timber props at the side wall.
	var wood := Color(0.40, 0.28, 0.17)
	for z in [10, 16]:
		var wx: int = wall_x[z]
		v.box(Vector3i(wx, 1, z), Vector3i(wx + 1, 12, z + 1), wood)
	v.box(Vector3i(wall_x[10], 13, 10), Vector3i(wall_x[10] + 1, 14, 17), wood.darkened(0.1))
	# The smelter: a brick kiln with a glowing mouth and a chimney.
	var brick := Color(0.46, 0.38, 0.33)
	for x in range(31, 38):
		for y in range(1, 7):
			for z in range(22, 28):
				var mortar := (y % 2 == 0 and (x + z) % 3 == 0) or (y % 2 == 1 and (x + z) % 3 == 1)
				v.put(Vector3i(x, y, z), brick.darkened(0.25) if mortar else brick, 0.04)
	v.box(Vector3i(33, 7, 23), Vector3i(35, 13, 25), brick.darkened(0.1), 0.04)
	for x in range(33, 36):
		for y in range(2, 5):
			v.cells.erase(Vector3i(x, y, 27))
			v.put(Vector3i(x, y, 26), Color(1.0, 0.45 + 0.1 * y, 0.12), 0.03, GLOW)
	lights.append([Vector3(34, 3.5, 30), Color(1.0, 0.5, 0.2), 3.5, 16.0])
	# Rails and an ore cart.
	for z in range(17, n):
		if z % 3 == 0:
			v.box(Vector3i(21, 1, z), Vector3i(26, 1, z), wood.darkened(0.2))
		v.put(Vector3i(22, 1, z), Color(0.48, 0.48, 0.52), 0.02)
		v.put(Vector3i(25, 1, z), Color(0.48, 0.48, 0.52), 0.02)
	var cart := Color(0.30, 0.22, 0.15)
	for x in range(21, 27):
		for y in range(3, 7):
			for z in range(27, 32):
				var wall := x == 21 or x == 26 or z == 27 or z == 31 or y == 3
				if wall:
					v.put(Vector3i(x, y, z), Color(0.45, 0.45, 0.48) if y == 6 else cart, 0.03)
	for x in range(22, 26):
		for z in range(28, 31):
			v.put(Vector3i(x, 6 + (1 if v.rng.randf() < 0.4 else 0), z), copper.lerp(Color(0.5, 0.35, 0.25), v.rng.randf() * 0.5), 0.05)
	for wpos: Vector3i in [Vector3i(21, 2, 28), Vector3i(21, 2, 30), Vector3i(26, 2, 28), Vector3i(26, 2, 30)]:
		v.put(wpos, Color(0.18, 0.18, 0.20), 0.02)
	# Rubble under the vein.
	for i in 14:
		var rx := v.rng.randi_range(13, 27)
		var rz: int = wall_z[rx] + v.rng.randi_range(0, 2)
		if not v.cells.has(Vector3i(rx, 1, rz)):
			v.put(Vector3i(rx, 1, rz), Color(0.40, 0.38, 0.35) if i % 3 else copper, 0.05)
	_hero(v, Vector3i(11, 1, 13), 2, "pick")
	return {"vox": v, "centre": Vector3(20, 10, 20), "zoom": 72.0, "ambient": Color(0.45, 0.42, 0.50),
		"ambient_energy": 0.35, "sun": 0.35, "sun_color": Color(0.7, 0.75, 0.9), "exposure": 1.1, "lights": lights}
