extends SceneTree
## A look test for a smooth, rounded 3D style (the follow-up to tools/voxel_mockup.gd): a small
## overworld and a mine built from spheres, capsules, cones and a smooth heightmap, drawn by
## Godot's 3D engine with an isometric orthographic camera (the game's mobile renderer).
## Only things that really have hard edges (blades, cut timber, rails, crystals) are boxy.
## Run with a window (it renders); it saves build/mockups/smooth.png and quits:
##   Godot --path . --script res://tools/smooth_mockup.gd

const BG := Color("1e1b17")
const PANEL := 900

const SKIN := Color(0.86, 0.64, 0.48)
const HAIR := Color(0.36, 0.22, 0.12)
const TUNIC := Color(0.58, 0.17, 0.14)
const PANTS := Color(0.24, 0.28, 0.38)
const BOOT := Color(0.26, 0.17, 0.10)
const LEATHER := Color(0.34, 0.22, 0.12)
const STEEL := Color(0.78, 0.80, 0.84)
const GOLD := Color(0.90, 0.72, 0.28)
const BARK := Color(0.36, 0.26, 0.18)
const COPPER := Color(0.78, 0.46, 0.22)

var noise := FastNoiseLite.new()
var rng := RandomNumberGenerator.new()
var _views: Array[SubViewport] = []
var _frames := 0
var _mats := {}
var _rocks: Array = []  # mine wall boulders: [centre, radius, y-stretch]


func _init() -> void:
	noise.seed = 7
	noise.frequency = 0.06
	rng.seed = 5
	_panel(_overworld)
	_panel(_mine)
	_panel(_closeup)


func _process(_delta: float) -> bool:
	_frames += 1
	if _frames < 12:
		return false
	var sheet := Image.create(PANEL * _views.size() + 12 * (_views.size() - 1), PANEL, false, Image.FORMAT_RGBA8)
	sheet.fill(BG)
	for i in _views.size():
		var img := _views[i].get_texture().get_image()
		img.convert(Image.FORMAT_RGBA8)
		sheet.blit_rect(img, Rect2i(Vector2i.ZERO, img.get_size()), Vector2i(i * (PANEL + 12), 0))
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://build/mockups"))
	sheet.save_png("res://build/mockups/smooth.png")
	print("saved build/mockups/smooth.png")
	return true


# --- scene setup -------------------------------------------------------------------------------

func _panel(build: Callable) -> void:
	var sv := SubViewport.new()
	sv.own_world_3d = true
	sv.size = Vector2i(PANEL, PANEL)
	sv.msaa_3d = Viewport.MSAA_4X
	sv.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(sv)
	_views.append(sv)
	var world := Node3D.new()
	sv.add_child(world)
	var s: Dictionary = build.call(world)
	var cam := Camera3D.new()
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.size = s.zoom
	cam.far = 500.0
	cam.rotation_degrees = Vector3(-30, 45, 0)
	sv.add_child(cam)
	cam.position = (s.centre as Vector3) + cam.basis.z * 200.0
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = BG
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = s.ambient
	env.ambient_light_energy = s.ambient_energy
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure = s.exposure
	env.glow_enabled = true
	env.glow_intensity = 0.7
	env.glow_hdr_threshold = 0.9
	var we := WorldEnvironment.new()
	we.environment = env
	sv.add_child(we)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-52, 20, 0)
	sun.light_color = s.sun_color
	sun.light_energy = s.sun
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 400.0
	sv.add_child(sun)
	for l: Array in s.lights:
		var o := OmniLight3D.new()
		o.position = l[0]
		o.light_color = l[1]
		o.light_energy = l[2]
		o.omni_range = l[3]
		o.shadow_enabled = true
		sv.add_child(o)


func _mat(c: Color, kind := "matte") -> StandardMaterial3D:
	var key := "%s|%s" % [c.to_html(), kind]
	if _mats.has(key):
		return _mats[key]
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = 0.9
	match kind:
		"wet":
			m.roughness = 0.12
			m.metallic_specular = 0.9
		"metal":
			m.metallic = 0.8
			m.roughness = 0.3
		"ore":
			m.metallic = 0.5
			m.roughness = 0.45
		"gem":
			m.roughness = 0.1
			m.emission_enabled = true
			m.emission = c
			m.emission_energy_multiplier = 0.6
		"glow":
			m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
			m.albedo_color = Color(c.r * 1.8, c.g * 1.8, c.b * 1.8)
		"vcol":
			m.vertex_color_use_as_albedo = true
			m.vertex_color_is_srgb = true
			m.cull_mode = BaseMaterial3D.CULL_DISABLED
	_mats[key] = m
	return m


func _put(p: Node3D, mesh: Mesh, pos: Vector3, c: Color, scl := Vector3.ONE, kind := "matte", rot := Vector3.ZERO) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = _mat(c, kind)
	mi.position = pos
	mi.rotation_degrees = rot
	mi.scale = scl
	p.add_child(mi)
	return mi


func _sphere(p: Node3D, pos: Vector3, r: float, c: Color, scl := Vector3.ONE, kind := "matte", rot := Vector3.ZERO) -> MeshInstance3D:
	var m := SphereMesh.new()
	m.radius = r
	m.height = r * 2.0
	m.radial_segments = 24
	m.rings = 12
	return _put(p, m, pos, c, scl, kind, rot)


func _cyl(p: Node3D, pos: Vector3, rb: float, rt: float, h: float, c: Color, kind := "matte", rot := Vector3.ZERO, segs := 18, scl := Vector3.ONE) -> MeshInstance3D:
	var m := CylinderMesh.new()
	m.bottom_radius = rb
	m.top_radius = rt
	m.height = h
	m.radial_segments = segs
	return _put(p, m, pos, c, scl, kind, rot)


func _box(p: Node3D, pos: Vector3, size: Vector3, c: Color, kind := "matte", rot := Vector3.ZERO) -> MeshInstance3D:
	var m := BoxMesh.new()
	m.size = size
	return _put(p, m, pos, c, Vector3.ONE, kind, rot)


func _torus(p: Node3D, pos: Vector3, inner: float, outer: float, c: Color, scl := Vector3.ONE, kind := "matte", rot := Vector3.ZERO) -> MeshInstance3D:
	var m := TorusMesh.new()
	m.inner_radius = inner
	m.outer_radius = outer
	m.rings = 24
	m.ring_segments = 10
	return _put(p, m, pos, c, scl, kind, rot)


## A capsule running from a to b: arms, legs, branches.
func _limb(p: Node3D, a: Vector3, b: Vector3, r: float, c: Color, kind := "matte") -> void:
	var d := b - a
	var m := CapsuleMesh.new()
	m.radius = r
	m.height = d.length() + r * 2.0
	m.radial_segments = 16
	m.rings = 6
	var mi := MeshInstance3D.new()
	mi.mesh = m
	mi.material_override = _mat(c, kind)
	var dn := d.normalized()
	var basis := Basis() if absf(dn.y) > 0.999 else Basis(Quaternion(Vector3.UP, dn))
	mi.transform = Transform3D(basis, (a + b) * 0.5)
	p.add_child(mi)


## A smooth ground from a height function and a colour function, with the visible sides of the
## slab filled in down to `bottom`.
func _terrain(p: Node3D, n: float, step: float, hf: Callable, cf: Callable, bottom: float, top_side: Color, low_side: Color) -> void:
	var cnt := int(n / step) + 1
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in cnt:
		for j in cnt:
			var x := i * step
			var z := j * step
			var h: float = hf.call(x, z)
			var nx: float = float(hf.call(x - step, z)) - float(hf.call(x + step, z))
			var nz: float = float(hf.call(x, z - step)) - float(hf.call(x, z + step))
			st.set_normal(Vector3(nx, 2.0 * step, nz).normalized())
			st.set_color(cf.call(x, z, h))
			st.add_vertex(Vector3(x, h, z))
	for i in cnt - 1:
		for j in cnt - 1:
			var a := i * cnt + j
			for k in [a, a + cnt, a + 1, a + 1, a + cnt, a + cnt + 1]:
				st.add_index(k)
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	mi.material_override = _mat(Color.WHITE, "vcol")
	p.add_child(mi)
	# The two sides that face the camera.
	var sk := SurfaceTool.new()
	sk.begin(Mesh.PRIMITIVE_TRIANGLES)
	for side in 2:
		var nrm := Vector3(1, 0, 0) if side == 0 else Vector3(0, 0, 1)
		for i in cnt - 1:
			var a0 := Vector3(n, 0, i * step) if side == 0 else Vector3(i * step, 0, n)
			var a1 := Vector3(n, 0, (i + 1) * step) if side == 0 else Vector3((i + 1) * step, 0, n)
			a0.y = hf.call(a0.x, a0.z)
			a1.y = hf.call(a1.x, a1.z)
			var b0 := Vector3(a0.x, bottom, a0.z)
			var b1 := Vector3(a1.x, bottom, a1.z)
			for v: Vector3 in [a0, b0, a1, a1, b0, b1]:
				sk.set_normal(nrm)
				sk.set_color(low_side.lerp(top_side, clampf((v.y - bottom) / (absf(bottom) + 1.0), 0.0, 1.0)))
				sk.add_vertex(v)
	var skm := MeshInstance3D.new()
	skm.mesh = sk.commit()
	skm.material_override = _mat(Color.WHITE, "vcol")
	p.add_child(skm)


func _rim(x: float, z: float, n: float) -> float:
	var e := minf(minf(x, z), minf(n - x, n - z))
	return 1.4 * (1.0 - smoothstep(0.0, 2.2, e))


# --- the overworld -----------------------------------------------------------------------------

func _pond_d(x: float, z: float) -> float:
	return sqrt(pow((x - 35.0) / 7.5, 2) + pow((z - 11.0) / 5.5, 2))


func _path_d(x: float, z: float) -> float:
	return absf((x - 20.0) * 29.0 + (z - 47.0) * 27.0) / Vector2(29, 27).length()


func _ow_h(x: float, z: float) -> float:
	var hill := 3.5 * (1.0 - smoothstep(6.0, 26.0, x + z + noise.get_noise_2d(x * 2.0, z * 2.0) * 4.0))
	var bumps := noise.get_noise_2d(x * 3.0 + 100.0, z * 3.0) * 0.35
	var pond := -2.0 * (1.0 - smoothstep(0.55, 1.15, _pond_d(x, z)))
	return hill + bumps + pond - _rim(x, z, 48.0)


func _ow_col(x: float, z: float, h: float) -> Color:
	var pd := _pond_d(x, z)
	if pd < 0.95:
		return Color(0.30, 0.28, 0.20)
	if pd < 1.35:
		return Color(0.66, 0.58, 0.41)
	if _path_d(x, z) < 2.3 and h > -0.5:
		return Color(0.52, 0.45, 0.34).lerp(Color(0.44, 0.35, 0.25), noise.get_noise_2d(x * 9.0, z * 9.0) * 0.5 + 0.5)
	var g := Color(0.25, 0.36, 0.17).lerp(Color(0.38, 0.48, 0.22), noise.get_noise_2d(x * 2.0, z * 2.0) * 0.5 + 0.5)
	if _rim(x, z, 48.0) > 0.9:
		g = g.lerp(Color(0.38, 0.28, 0.18), 0.7)
	return g


func _ground(x: float, z: float) -> Vector3:
	return Vector3(x, _ow_h(x, z), z)


func _overworld(w: Node3D) -> Dictionary:
	_terrain(w, 48.0, 0.5, _ow_h, _ow_col, -4.0, Color(0.40, 0.29, 0.18), Color(0.30, 0.29, 0.28))
	var water := PlaneMesh.new()
	water.size = Vector2(18, 14)
	_put(w, water, Vector3(35, -0.75, 11), Color(0.26, 0.42, 0.56), Vector3.ONE, "wet")
	for lp: Vector3 in [Vector3(33, -0.7, 9.5), Vector3(37.5, -0.7, 13), Vector3(38.5, -0.7, 11.5)]:
		_cyl(w, lp, 0.9, 0.9, 0.1, Color(0.32, 0.52, 0.24))
	_oak(w, _ground(8, 31), 1.0)
	_oak(w, _ground(44, 4), 0.75)
	_pine(w, _ground(5, 5), 1.0)
	_pine(w, _ground(13, 3), 0.85)
	_pine(w, _ground(4, 15), 0.8)
	_rock(w, _ground(24, 7), 2.6)
	_rock(w, _ground(44, 26), 2.0)
	_rock(w, _ground(27, 9), 1.3)
	_bush(w, _ground(19, 22))
	_bush(w, _ground(6, 43))
	_bush(w, _ground(28, 44))
	_grass_and_flowers(w)
	_campfire(w, _ground(19, 39))
	var hero_at := _ground(30, 35)
	var slime_at := _ground(38, 30)
	var face := slime_at - hero_at
	_hero(w, hero_at, rad_to_deg(atan2(face.x, face.z)), "sword")
	_slime(w, slime_at, -face)
	return {"centre": Vector3(24, 11, 24), "zoom": 86.0, "ambient": Color(0.62, 0.68, 0.80),
		"ambient_energy": 0.55, "sun": 1.25, "sun_color": Color(1.0, 0.95, 0.85), "exposure": 1.05,
		"lights": [[_ground(19, 39) + Vector3(0, 4, 0), Color(1.0, 0.6, 0.25), 1.6, 12.0]]}


func _oak(w: Node3D, base: Vector3, s: float) -> void:
	_cyl(w, base + Vector3(0, 9, 0) * s, 1.6 * s, 1.0 * s, 18.0 * s, BARK)
	for a in 4:
		var ang := TAU * a / 4.0 + 0.4
		_limb(w, base + Vector3(0, 2.2, 0) * s, base + Vector3(cos(ang) * 2.4, 0.2, sin(ang) * 2.4) * s, 0.55 * s, BARK.darkened(0.1))
	_limb(w, base + Vector3(0, 13, 0) * s, base + Vector3(3.5, 18, 1.5) * s, 0.55 * s, BARK)
	_limb(w, base + Vector3(0, 14, 0) * s, base + Vector3(-3, 19, -1) * s, 0.5 * s, BARK)
	var c := base + Vector3(0, 23, 0) * s
	var blobs := [[Vector3(0, 0, 0), 7.5], [Vector3(4, -2, 2), 5.5], [Vector3(-4, -1.5, -1), 5.5], [Vector3(1, 3, -3), 5.0],
		[Vector3(-2, 2.5, 3), 5.0], [Vector3(3.5, 1, -4), 4.5], [Vector3(-4, -3, 4), 4.0], [Vector3(0, 5, 0), 4.5]]
	for i in blobs.size():
		var b: Array = blobs[i]
		var leaf := Color(0.17, 0.30, 0.14).lerp(Color(0.32, 0.47, 0.21), clampf(((b[0] as Vector3).y + 3.0) / 8.0, 0.0, 1.0))
		_sphere(w, c + (b[0] as Vector3) * s, float(b[1]) * s, leaf.lightened(rng.randf_range(-0.04, 0.06)), Vector3(1, 0.85, 1))


func _pine(w: Node3D, base: Vector3, s: float) -> void:
	_cyl(w, base + Vector3(0, 8, 0) * s, 0.8 * s, 0.4 * s, 16.0 * s, BARK.darkened(0.1))
	for t in 5:
		var r := (6.5 - t * 1.15) * s
		var col := Color(0.11, 0.23, 0.17).lerp(Color(0.19, 0.34, 0.23), t / 4.0)
		_cyl(w, base + Vector3(0, (8.5 + t * 4.6) * s, 0), r, 0.0, 9.0 * s, col, "matte", Vector3.ZERO, 14)


func _rock(w: Node3D, at: Vector3, r: float) -> void:
	var g := rng.randf_range(0.38, 0.44)
	_sphere(w, at + Vector3(0, r * 0.25, 0), r, Color(g, g * 0.97, g * 0.93), Vector3(1.0, 0.62, 0.85), "matte", Vector3(0, rng.randf() * 180.0, 0))
	_sphere(w, at + Vector3(r * 0.8, r * 0.1, r * 0.4), r * 0.55, Color(g - 0.04, g * 0.95, g * 0.9), Vector3(1.0, 0.7, 0.9))


func _bush(w: Node3D, at: Vector3) -> void:
	for o: Vector3 in [Vector3(0, 1.2, 0), Vector3(1.4, 0.9, 0.6), Vector3(-1.2, 0.9, 0.8), Vector3(0.2, 0.8, -1.3)]:
		_sphere(w, at + o, rng.randf_range(1.5, 2.0), Color(0.18, 0.31, 0.14).lerp(Color(0.27, 0.41, 0.18), rng.randf()), Vector3(1, 0.85, 1))
	for i in 7:
		var a := rng.randf() * TAU
		_sphere(w, at + Vector3(cos(a) * 1.9, rng.randf_range(0.8, 2.2), sin(a) * 1.9), 0.3, Color(0.78, 0.13, 0.17), Vector3.ONE, "wet")


func _grass_and_flowers(w: Node3D) -> void:
	var blade := CylinderMesh.new()
	blade.top_radius = 0.0
	blade.bottom_radius = 0.14
	blade.height = 1.4
	blade.radial_segments = 4
	var head := SphereMesh.new()
	head.radius = 0.32
	head.height = 0.56
	head.radial_segments = 10
	head.rings = 5
	var blades := []
	var heads := []
	var flower_cols := [Color(0.95, 0.85, 0.30), Color(0.93, 0.93, 0.88), Color(0.70, 0.45, 0.85), Color(0.86, 0.30, 0.26)]
	for t in 220:
		var x := rng.randf_range(2.0, 46.0)
		var z := rng.randf_range(2.0, 46.0)
		if _pond_d(x, z) < 1.45 or _path_d(x, z) < 2.6:
			continue
		if t < 60:
			var p := _ground(x, z)
			blades.append([Transform3D(Basis().scaled(Vector3(0.5, 0.55, 0.5)), p + Vector3(0, 0.38, 0)), Color(0.30, 0.45, 0.20)])
			heads.append([Transform3D(Basis(), p + Vector3(0, 0.85, 0)), flower_cols[t % flower_cols.size()]])
			continue
		for k in 6:
			var bx := x + rng.randf_range(-0.6, 0.6)
			var bz := z + rng.randf_range(-0.6, 0.6)
			var sc := rng.randf_range(0.6, 1.3)
			var basis := Basis.from_euler(Vector3(rng.randf_range(-0.3, 0.3), 0, rng.randf_range(-0.3, 0.3))).scaled(Vector3(1, sc, 1))
			blades.append([Transform3D(basis, _ground(bx, bz) + Vector3(0, 0.6 * sc, 0)),
				Color(0.30, 0.45, 0.19).lerp(Color(0.46, 0.60, 0.26), rng.randf())])
	for pair: Array in [[blade, blades], [head, heads]]:
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_colors = true
		mm.mesh = pair[0]
		var items: Array = pair[1]
		mm.instance_count = items.size()
		for i in items.size():
			mm.set_instance_transform(i, items[i][0])
			mm.set_instance_color(i, items[i][1])
		var mi := MultiMeshInstance3D.new()
		mi.multimesh = mm
		var m := StandardMaterial3D.new()
		m.vertex_color_use_as_albedo = true
		m.vertex_color_is_srgb = true
		m.roughness = 0.9
		mi.material_override = m
		w.add_child(mi)


func _campfire(w: Node3D, at: Vector3) -> void:
	for a in 9:
		var ang := TAU * a / 9.0
		_sphere(w, at + Vector3(cos(ang) * 2.3, 0.3, sin(ang) * 2.3), 0.7, Color(0.44, 0.43, 0.41).lightened(rng.randf_range(-0.05, 0.05)), Vector3(1, 0.65, 1))
	for a in 3:
		var ang := PI * a / 3.0
		_limb(w, at + Vector3(cos(ang) * 1.5, 0.35, sin(ang) * 1.5), at + Vector3(-cos(ang) * 1.5, 0.55, -sin(ang) * 1.5), 0.35, BARK.darkened(0.15))
	_cyl(w, at + Vector3(0, 1.6, 0), 0.95, 0.0, 2.8, Color(1.0, 0.45, 0.12), "glow")
	_cyl(w, at + Vector3(0, 1.4, 0.1), 0.6, 0.0, 2.0, Color(1.0, 0.80, 0.30), "glow")
	_cyl(w, at + Vector3(0.6, 1.1, -0.3), 0.4, 0.0, 1.4, Color(1.0, 0.60, 0.20), "glow")


func _slime(w: Node3D, at: Vector3, look: Vector3) -> void:
	var f := Vector3(look.x, 0, look.z).normalized()
	var side := f.cross(Vector3.UP)
	_sphere(w, at + Vector3(0, 1.9, 0), 2.8, Color(0.42, 0.72, 0.30), Vector3(1, 0.72, 1), "wet")
	for sgn in [-1.0, 1.0]:
		_sphere(w, at + Vector3(0, 2.4, 0) + f * 2.3 + side * 0.8 * sgn, 0.42, Color(0.06, 0.08, 0.05))
	_sphere(w, at + Vector3(0, 3.5, 0) - f * 0.6 + side * 0.9, 0.45, Color(0.9, 1.0, 0.85), Vector3(1, 0.6, 1), "wet")


# --- the hero ----------------------------------------------------------------------------------

## The hero, about 20 units (2.5 tiles) tall, facing `yaw` degrees (0 faces +z). `tool` is
## "sword" (held out in front) or "pick" (raised to swing).
func _hero(w: Node3D, at: Vector3, yaw: float, tool: String) -> void:
	var h := Node3D.new()
	h.position = at
	h.rotation_degrees = Vector3(0, yaw, 0)
	w.add_child(h)
	var sleeve := TUNIC.darkened(0.12)
	for sx in [-1.0, 1.0]:
		_limb(h, Vector3(1.05 * sx, 9.0, 0), Vector3(1.1 * sx, 5.2, 0.15), 0.85, PANTS)
		_limb(h, Vector3(1.1 * sx, 5.2, 0.15), Vector3(1.1 * sx, 2.4, 0), 0.75, PANTS)
		_limb(h, Vector3(1.1 * sx, 3.4, 0), Vector3(1.1 * sx, 1.2, 0), 0.82, BOOT)
		_sphere(h, Vector3(1.1 * sx, 0.7, 0.55), 0.8, BOOT, Vector3(1.0, 0.8, 1.6))
		_cyl(h, Vector3(1.1 * sx, 3.5, 0), 0.95, 0.95, 0.5, LEATHER.darkened(0.15))
	# Body: hips, tunic with a flared hem, belt, collar and shoulder pads.
	_sphere(h, Vector3(0, 9.2, 0), 1.9, PANTS, Vector3(1.15, 0.7, 0.8))
	_sphere(h, Vector3(0, 12.3, 0), 2.3, TUNIC, Vector3(1.0, 1.5, 0.72))
	_cyl(h, Vector3(0, 8.6, 0), 2.45, 2.1, 2.0, TUNIC.darkened(0.08), "matte", Vector3.ZERO, 20, Vector3(1, 1, 0.75))
	_torus(h, Vector3(0, 9.7, 0), 1.95, 2.4, LEATHER, Vector3(1, 1.3, 0.78))
	_box(h, Vector3(0, 9.7, 1.85), Vector3(0.9, 0.7, 0.25), GOLD, "metal")
	_sphere(h, Vector3(1.9, 9.4, 0.7), 0.6, LEATHER.lightened(0.05), Vector3(0.8, 1.0, 0.8))
	_torus(h, Vector3(0, 15.3, 0), 0.75, 1.2, sleeve)
	for sx in [-1.0, 1.0]:
		_sphere(h, Vector3(2.2 * sx, 14.6, 0), 1.05, sleeve)
	# Neck and head.
	_cyl(h, Vector3(0, 15.9, 0), 0.65, 0.65, 1.2, SKIN)
	_sphere(h, Vector3(0, 18.0, 0), 1.9, SKIN, Vector3(0.95, 1.08, 1.0))
	_sphere(h, Vector3(0, 17.0, 0.5), 1.3, SKIN, Vector3(1.0, 0.8, 1.0))
	_sphere(h, Vector3(0, 17.9, 1.95), 0.32, SKIN.darkened(0.06), Vector3(1.0, 1.3, 1.2))
	for sx in [-1.0, 1.0]:
		_sphere(h, Vector3(0.68 * sx, 18.3, 1.6), 0.34, Color(0.95, 0.94, 0.92), Vector3(1, 1, 0.5))
		_sphere(h, Vector3(0.68 * sx, 18.3, 1.8), 0.2, Color(0.20, 0.14, 0.10))
		_limb(h, Vector3(0.35 * sx, 18.85, 1.78), Vector3(1.05 * sx, 18.95, 1.6), 0.12, HAIR)
		_sphere(h, Vector3(1.85 * sx, 18.0, 0), 0.45, SKIN, Vector3(0.5, 1.0, 0.8))
	_limb(h, Vector3(-0.35, 17.15, 1.72), Vector3(0.35, 17.15, 1.72), 0.09, Color(0.55, 0.25, 0.22))
	var cap := SphereMesh.new()
	cap.radius = 2.08
	cap.height = 2.08
	cap.is_hemisphere = true
	cap.radial_segments = 24
	cap.rings = 8
	_put(h, cap, Vector3(0, 18.4, -0.15), HAIR, Vector3.ONE, "matte", Vector3(-20, 0, 0))
	_sphere(h, Vector3(0, 17.8, -0.6), 1.85, HAIR, Vector3(1.05, 1.05, 1.0))
	for fx in [-0.9, 0.0, 0.9]:
		_sphere(h, Vector3(fx, 19.35, 1.45), 0.55, HAIR)
	# Left arm hangs relaxed, with a leather bracer.
	_limb(h, Vector3(-2.35, 14.3, 0), Vector3(-2.7, 11.0, 0.1), 0.68, sleeve)
	_limb(h, Vector3(-2.7, 11.0, 0.1), Vector3(-2.75, 8.3, 0.5), 0.58, SKIN)
	_cyl(h, Vector3(-2.72, 9.4, 0.35), 0.66, 0.66, 1.2, LEATHER, "matte", Vector3(8, 0, 0))
	_sphere(h, Vector3(-2.78, 7.8, 0.55), 0.62, SKIN)
	if tool == "pick":
		# Right arm raised, the pickaxe up and back, ready to swing.
		_limb(h, Vector3(2.35, 14.3, 0), Vector3(2.9, 17.2, 0.4), 0.68, sleeve)
		_limb(h, Vector3(2.9, 17.2, 0.4), Vector3(2.9, 20.0, 0.9), 0.58, SKIN)
		_sphere(h, Vector3(2.9, 20.5, 1.0), 0.62, SKIN)
		var pick := Node3D.new()
		pick.position = Vector3(2.9, 20.5, 1.0)
		pick.rotation_degrees = Vector3(-30, 0, 0)
		h.add_child(pick)
		_cyl(pick, Vector3(0, 2.5, 0), 0.25, 0.22, 7.0, LEATHER)
		_sphere(pick, Vector3(0, 6.0, 0), 0.45, STEEL.darkened(0.2), Vector3.ONE, "metal")
		_cyl(pick, Vector3(0, 6.0, 1.5), 0.42, 0.0, 3.0, STEEL, "metal", Vector3(90, 0, 0), 8)
		_cyl(pick, Vector3(0, 6.0, -1.5), 0.42, 0.0, 3.0, STEEL, "metal", Vector3(-90, 0, 0), 8)
	else:
		# Right arm forward, the sword held out and down.
		_limb(h, Vector3(2.35, 14.3, 0), Vector3(2.7, 11.0, 0.3), 0.68, sleeve)
		_limb(h, Vector3(2.7, 11.0, 0.3), Vector3(2.75, 8.6, 1.4), 0.58, SKIN)
		_cyl(h, Vector3(2.72, 9.6, 0.9), 0.66, 0.66, 1.2, LEATHER, "matte", Vector3(25, 0, 0))
		_sphere(h, Vector3(2.8, 8.3, 1.7), 0.62, SKIN)
		var sword := Node3D.new()
		sword.position = Vector3(2.8, 8.3, 1.7)
		sword.rotation_degrees = Vector3(120, 0, 0)
		h.add_child(sword)
		_cyl(sword, Vector3(0, -0.4, 0), 0.22, 0.22, 1.6, LEATHER)
		_sphere(sword, Vector3(0, -1.3, 0), 0.32, GOLD, Vector3.ONE, "metal")
		_box(sword, Vector3(0, 0.55, 0), Vector3(1.9, 0.3, 0.4), GOLD, "metal")
		_box(sword, Vector3(0, 4.2, 0), Vector3(0.55, 7.0, 0.12), STEEL, "metal")
		_cyl(sword, Vector3(0, 8.2, 0), 0.39, 0.0, 1.0, STEEL, "metal", Vector3.ZERO, 4, Vector3(1, 1, 0.3))


# --- the mine ----------------------------------------------------------------------------------

func _mine_h(x: float, z: float) -> float:
	return noise.get_noise_2d(x * 4.0, z * 4.0) * 0.4 - _rim(x, z, 40.0)


func _mine_col(x: float, z: float, _h: float) -> Color:
	var c := Color(0.25, 0.23, 0.21).lerp(Color(0.36, 0.33, 0.29), noise.get_noise_2d(x * 3.0, z * 3.0) * 0.5 + 0.5)
	return c.lerp(Color(0.30, 0.22, 0.15), 0.35) if noise.get_noise_2d(x * 1.5 + 70.0, z * 1.5) > 0.3 else c


## How far the rock wall reaches out from the back (along z) or side (along x) at this point.
func _wall_front(u: float, y: float, along_x: bool) -> float:
	var best := 0.0
	for r: Array in _rocks:
		if r[3] != along_x:
			continue
		var c: Vector3 = r[0]
		var rad: float = r[1]
		var cu := c.x if along_x else c.z
		var cd := c.z if along_x else c.x
		var q := 1.0 - pow((u - cu) / rad, 2) - pow((y - c.y) / (rad * float(r[2])), 2)
		if q > 0.0:
			best = maxf(best, cd + rad * sqrt(q))
	return best


func _mine(w: Node3D) -> Dictionary:
	_terrain(w, 40.0, 0.5, _mine_h, _mine_col, -3.0, Color(0.30, 0.28, 0.26), Color(0.20, 0.19, 0.18))
	# Rock walls along the back and the left: overlapping boulders, stacked four high.
	for along_x in [true, false]:
		for layer in 4:
			var u := -2.0
			while u < 42.0:
				var r := rng.randf_range(3.5, 5.5)
				var depth := 1.5 + rng.randf_range(-1.0, 2.0) - layer * 0.5
				var y := 1.5 + layer * 6.0 + rng.randf_range(-1.0, 1.0)
				var c := Vector3(u, y, depth) if along_x else Vector3(depth, y, u)
				_rocks.append([c, r, 1.35, along_x])
				var g := rng.randf_range(0.33, 0.44)
				_sphere(w, c, r, Color(g, g * 0.96, g * 0.92), Vector3(1, 1.35, 1) if along_x else Vector3(1, 1.35, 1), "matte", Vector3(0, rng.randf() * 180.0, 0))
				u += r * 1.1
	# A copper vein with gold flecks in the back wall.
	for i in 46:
		var x := rng.randf_range(15.0, 26.0)
		var y := 8.0 + sin(x * 0.55) * 2.0 + rng.randf_range(-1.6, 1.6)
		var z := _wall_front(x, y, true) - 0.25
		_sphere(w, Vector3(x, y, z), rng.randf_range(0.45, 0.95), COPPER.lerp(Color(0.92, 0.62, 0.36), rng.randf() * 0.4),
			Vector3(1.0, rng.randf_range(0.6, 1.0), 0.8), "ore", Vector3(rng.randf() * 90.0, rng.randf() * 90.0, 0))
		if i % 4 == 0:
			_sphere(w, Vector3(x + 0.3, y + 0.2, z + 0.55), 0.2, Color(1.0, 0.82, 0.35), Vector3.ONE, "glow")
	# Blue valorite crystals growing out of the side wall.
	for k in 7:
		var z := rng.randf_range(23.0, 35.0)
		var y := 4.0 + (z - 23.0) * 0.4 + rng.randf_range(-0.8, 0.8)
		var x := _wall_front(z, y, false) - 0.3
		for j in 3:
			_cyl(w, Vector3(x + 0.4, y, z + rng.randf_range(-0.6, 0.6)), 0.4, 0.06, rng.randf_range(1.2, 2.2), Color(0.25, 0.45, 0.95),
				"gem", Vector3(rng.randf_range(-25, 25), 0, rng.randf_range(-80, -45)), 6)
	var lights := []
	# Torches.
	for t: Array in [[9.0, true], [20.0, false], [33.0, true]]:
		var u: float = t[0]
		var front := _wall_front(u, 10.0, t[1])
		var base := Vector3(u, 9.0, front - 0.3) if t[1] else Vector3(front - 0.3, 9.0, u)
		var out := Vector3(0, 0, 1) if t[1] else Vector3(1, 0, 0)
		var tip := base + out * 1.0 + Vector3(0, 1.6, 0)
		_limb(w, base, tip, 0.22, BARK)
		_cyl(w, tip + Vector3(0, 0.7, 0), 0.5, 0.0, 1.6, Color(1.0, 0.50, 0.15), "glow")
		_cyl(w, tip + Vector3(0, 0.5, 0), 0.3, 0.0, 1.0, Color(1.0, 0.85, 0.35), "glow")
		lights.append([tip + out * 1.5 + Vector3(0, 1.0, 0), Color(1.0, 0.62, 0.30), 3.2, 22.0])
	# Timber props by the side wall (cut beams: square is right for these).
	var wood := Color(0.42, 0.29, 0.17)
	for z in [10.0, 17.0]:
		_box(w, Vector3(_wall_front(z, 6.0, false) + 0.4, 7.0, z), Vector3(1.2, 14.0, 1.2), wood)
	_box(w, Vector3(_wall_front(13.5, 14.0, false) + 0.4, 14.6, 13.5), Vector3(1.4, 1.2, 9.0), wood.darkened(0.1))
	# A beehive smelter with a glowing mouth.
	var stone := Color(0.47, 0.39, 0.33)
	var sm := Vector3(34, _mine_h(34, 25), 25)
	_cyl(w, sm + Vector3(0, 2.0, 0), 3.6, 3.3, 4.0, stone)
	_sphere(w, sm + Vector3(0, 4.0, 0), 3.3, stone.lightened(0.04), Vector3(1, 0.9, 1))
	_cyl(w, sm + Vector3(0, 8.5, -0.8), 0.95, 0.85, 5.0, stone.darkened(0.08))
	_torus(w, sm + Vector3(0, 11.0, -0.8), 0.75, 1.15, stone.darkened(0.15))
	_torus(w, sm + Vector3(0, 1.7, 3.45), 1.2, 1.75, stone.darkened(0.2), Vector3.ONE, "matte", Vector3(90, 0, 0))
	_cyl(w, sm + Vector3(0, 1.7, 3.35), 1.25, 1.25, 0.3, Color(1.0, 0.55, 0.15), "glow", Vector3(90, 0, 0))
	lights.append([sm + Vector3(0, 2.5, 6.0), Color(1.0, 0.5, 0.2), 3.5, 16.0])
	# Rails and an ore cart.
	var iron := Color(0.50, 0.50, 0.54)
	var fy := 0.2
	for x in [22.5, 25.5]:
		_box(w, Vector3(x, fy + 0.45, 28.5), Vector3(0.35, 0.35, 23.0), iron, "metal")
	var tz := 17.5
	while tz < 40.0:
		_box(w, Vector3(24, fy + 0.15, tz), Vector3(4.6, 0.3, 0.8), wood.darkened(0.25))
		tz += 2.2
	_box(w, Vector3(24, fy + 3.3, 29.5), Vector3(5.2, 3.0, 4.4), Color(0.32, 0.23, 0.15))
	_box(w, Vector3(24, fy + 4.85, 29.5), Vector3(5.5, 0.3, 4.7), iron, "metal")
	for wx in [21.6, 26.4]:
		for wz in [28.0, 31.0]:
			_cyl(w, Vector3(wx, fy + 1.3, wz), 0.95, 0.95, 0.4, Color(0.2, 0.2, 0.22), "metal", Vector3(0, 0, 90))
	for i in 9:
		_sphere(w, Vector3(rng.randf_range(22.3, 25.7), fy + 5.0, rng.randf_range(28.2, 30.8)), rng.randf_range(0.6, 0.9),
			COPPER.lerp(Color(0.5, 0.36, 0.26), rng.randf() * 0.5), Vector3(1, 0.8, 1), "ore")
	# Rubble at the foot of the vein.
	for i in 14:
		var rx := rng.randf_range(13.0, 28.0)
		var rz := _wall_front(rx, 1.0, true) + rng.randf_range(0.3, 2.5)
		var g := rng.randf_range(0.35, 0.42)
		_sphere(w, Vector3(rx, _mine_h(rx, rz) + 0.3, rz), rng.randf_range(0.4, 0.9), COPPER if i % 3 == 0 else Color(g, g * 0.96, g * 0.92),
			Vector3(1, 0.6, 1), "ore" if i % 3 == 0 else "matte")
	var hx := 13.0
	var hz := _wall_front(13.0, 6.0, true) + 4.5
	_hero(w, Vector3(hx, _mine_h(hx, hz), hz), 200.0, "pick")
	return {"centre": Vector3(20, 11, 20), "zoom": 74.0, "ambient": Color(0.45, 0.42, 0.50),
		"ambient_energy": 0.35, "sun": 0.35, "sun_color": Color(0.7, 0.75, 0.9), "exposure": 1.1, "lights": lights}


# --- a close-up of the hero --------------------------------------------------------------------

func _closeup(w: Node3D) -> Dictionary:
	_cyl(w, Vector3(0, -0.5, 0), 9.0, 9.0, 1.0, Color(0.32, 0.43, 0.20), "matte", Vector3.ZERO, 40)
	_cyl(w, Vector3(0, -2.0, 0), 8.8, 9.0, 2.0, Color(0.38, 0.28, 0.18), "matte", Vector3.ZERO, 40)
	_hero(w, Vector3.ZERO, 45.0, "sword")
	return {"centre": Vector3(0, 10, 0), "zoom": 27.0, "ambient": Color(0.62, 0.68, 0.80),
		"ambient_energy": 0.55, "sun": 1.25, "sun_color": Color(1.0, 0.95, 0.85), "exposure": 1.05, "lights": []}
