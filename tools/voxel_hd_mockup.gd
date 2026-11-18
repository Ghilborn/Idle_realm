extends SceneTree
## A look test for a detailed, realistic voxel style: small voxels (the hero is ~46 tall with
## real proportions), every voxel's colour textured, rugged terrain with a cut soil edge, a cliff
## and waterfall. Three panels: overworld, mine, hero close-up. Drawn by Godot's 3D engine with an
## isometric orthographic camera (the game's mobile renderer).
## Run with a window (it renders); it saves build/mockups/voxel_hd.png and quits:
##   Godot --path . --script res://tools/voxel_hd_mockup.gd

const BG := Color("1e1b17")
const PANEL := 900
const MATTE := 0
const WET := 1
const GLOW := 2

const BARK := Color(0.27, 0.20, 0.14)
const DEAD := Color(0.19, 0.16, 0.13)
const COPPER := Color(0.66, 0.38, 0.18)
const WOOD := Color(0.36, 0.25, 0.15)
const IRON := Color(0.30, 0.30, 0.32)


class Vox:
	var cells := {}  # Vector3i -> [Color, layer]
	var rng := RandomNumberGenerator.new()
	var tex := FastNoiseLite.new()

	func _init() -> void:
		tex.seed = 3
		tex.frequency = 0.3

	## Colour with a little per-voxel jitter (`jit`) and soft blotches (`mot`), so surfaces read
	## as material rather than flat paint.
	func put(p: Vector3i, c: Color, jit := 0.06, layer := 0, mot := 0.14) -> void:
		var k := 1.0 + rng.randf_range(-jit, jit) + tex.get_noise_3d(p.x, p.y, p.z) * mot
		cells[p] = [Color(clampf(c.r * k, 0, 1), clampf(c.g * k, 0, 1), clampf(c.b * k, 0, 1)), layer]

	func box(a: Vector3i, b: Vector3i, c: Color, jit := 0.06, layer := 0, mot := 0.14) -> void:
		for x in range(a.x, b.x + 1):
			for y in range(a.y, b.y + 1):
				for z in range(a.z, b.z + 1):
					put(Vector3i(x, y, z), c, jit, layer, mot)

	func capsule(a: Vector3, b: Vector3, r: float, c: Color, jit := 0.06, mot := 0.14, layer := 0) -> void:
		var lo := Vector3i((a.min(b) - Vector3.ONE * r).floor())
		var hi := Vector3i((a.max(b) + Vector3.ONE * r).ceil())
		var ab := b - a
		var l2 := maxf(ab.length_squared(), 0.0001)
		for x in range(lo.x, hi.x + 1):
			for y in range(lo.y, hi.y + 1):
				for z in range(lo.z, hi.z + 1):
					var p := Vector3(x, y, z)
					var t := clampf((p - a).dot(ab) / l2, 0.0, 1.0)
					if p.distance_squared_to(a + ab * t) <= r * r:
						put(Vector3i(x, y, z), c, jit, layer, mot)

	func ellipsoid(c: Vector3, rad: Vector3, col: Color, jit := 0.06, mot := 0.14, layer := 0, keep := Callable()) -> void:
		var lo := Vector3i((c - rad).floor())
		var hi := Vector3i((c + rad).ceil())
		for x in range(lo.x, hi.x + 1):
			for y in range(lo.y, hi.y + 1):
				for z in range(lo.z, hi.z + 1):
					var p := Vector3(x, y, z)
					if ((p - c) / rad).length_squared() > 1.0:
						continue
					if keep.is_valid() and not keep.call(p):
						continue
					put(Vector3i(x, y, z), col, jit, layer, mot)


var noise := FastNoiseLite.new()
var rng := RandomNumberGenerator.new()
var _views: Array[SubViewport] = []
var _frames := 0


func _init() -> void:
	noise.seed = 7
	noise.frequency = 0.02
	rng.seed = 5
	_panel(_overworld())
	_panel(_mine())
	_panel(_closeup())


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
	sheet.save_png("res://build/mockups/voxel_hd.png")
	print("saved build/mockups/voxel_hd.png")
	return true


# --- scene setup -------------------------------------------------------------------------------

func _panel(s: Dictionary) -> void:
	var sv := SubViewport.new()
	sv.own_world_3d = true
	sv.size = Vector2i(PANEL, PANEL)
	sv.msaa_3d = Viewport.MSAA_4X
	sv.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(sv)
	_views.append(sv)
	_add_meshes(sv, s.vox)
	var cam := Camera3D.new()
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.size = s.zoom
	cam.far = 1500.0
	cam.rotation_degrees = Vector3(-30, 45, 0)
	sv.add_child(cam)
	cam.position = (s.centre as Vector3) + cam.basis.z * 500.0
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = BG
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = s.ambient
	env.ambient_light_energy = s.ambient_energy
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	env.tonemap_exposure = s.exposure
	env.glow_enabled = true
	env.glow_intensity = 0.6
	env.glow_hdr_threshold = 0.9
	var we := WorldEnvironment.new()
	we.environment = env
	sv.add_child(we)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50, 25, 0)
	sun.light_color = s.sun_color
	sun.light_energy = s.sun
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 1500.0
	sv.add_child(sun)
	for l: Array in s.lights:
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
		for d: Vector3i in dirs:
			if not v.cells.has(p + d):
				by_layer[v.cells[p][1]].append(p)
				break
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
				c = Color(c.r * 1.7, c.g * 1.7, c.b * 1.7)
			mm.set_instance_color(i, c)
		var mi := MultiMeshInstance3D.new()
		mi.multimesh = mm
		mi.material_override = mat
		sv.add_child(mi)


## Fills ground columns: `tops` maps (x, z) to the top voxel's height, `bottoms` to the lowest.
## A column is filled only as deep as a neighbour can see it, so cut edges show their soil.
func _columns(v: Vox, tops: Dictionary, bottoms: Dictionary, col: Callable) -> void:
	for k: Vector2i in tops:
		var t: int = tops[k]
		var bot: int = bottoms.get(k, -14)
		var lo := t
		for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			lo = mini(lo, (int(tops[k + d]) + 1) if tops.has(k + d) else bot)
		for y in range(maxi(lo, bot), t + 1):
			v.put(Vector3i(k.x, y, k.y), col.call(k.x, y, k.y, t, bot))


## Ragged edge: columns near the border are bitten away here and there.
func _bitten(x: int, z: int, n: int) -> bool:
	var e := mini(mini(x, z), mini(n - 1 - x, n - 1 - z))
	return e < 4 and noise.get_noise_2d(x * 6.0, z * 6.0) > 0.12 + e * 0.15


func _soil(x: int, y: int, z: int, t: int, bot: int) -> Color:
	var depth := t - y
	if depth <= 2 and noise.get_noise_2d(x * 9.0 + y * 4.0, z * 9.0) > 0.1 + depth * 0.25:
		return Color(0.20, 0.28, 0.15)  # grass hanging over the cut edge
	var r := rng.randf()
	if r < 0.035:
		return Color(0.40, 0.38, 0.35)  # a stone in the soil
	if r < 0.05:
		return Color(0.17, 0.12, 0.08)  # a root
	var c := Color(0.31, 0.23, 0.15).lerp(Color(0.24, 0.18, 0.13), clampf(float(t - y) / maxf(1.0, t - bot), 0.0, 1.0))
	return c


# --- the overworld -----------------------------------------------------------------------------

const N := 120


func _pond_d(x: float, z: float) -> float:
	return sqrt(pow((x - 44.0) / 14.0, 2) + pow((z - 42.0) / 10.0, 2))


func _path_d(x: float, z: float) -> float:
	# A path past the hero (70, 78) towards the slime (92, 72).
	var a := Vector2(70, 78)
	var d := Vector2(22, -6).normalized()
	var p := Vector2(x, z) - a
	return absf(p.x * d.y - p.y * d.x)


func _cliff_d(x: int, z: int) -> float:
	return x + z + noise.get_noise_2d(x * 2.0, z * 2.0) * 18.0


func _ow_height(x: int, z: int) -> int:
	var d := _cliff_d(x, z)
	if d < 56.0:
		return 22 + int((56.0 - d) * 0.45) + int(noise.get_noise_2d(x * 5.0, z * 5.0) * 4.0)
	if _pond_d(x, z) <= 1.0:
		return -2
	return int(round(noise.get_noise_2d(x * 3.0 + 40.0, z * 3.0) * 1.6))


func _overworld() -> Dictionary:
	var v := Vox.new()
	v.rng.seed = 11
	var tops := {}
	var bottoms := {}
	for x in N:
		for z in N:
			if _bitten(x, z, N):
				continue
			var k := Vector2i(x, z)
			tops[k] = _ow_height(x, z)
			bottoms[k] = -16 + int(noise.get_noise_2d(x * 5.0 + 300.0, z * 5.0) * 5.0)
	# A creek from the foot of the cliff to the pond, fed by a waterfall.
	var falls := []
	for x in range(33, 38):
		var ze := 0
		while ze < N and int(tops.get(Vector2i(x, ze), 0)) >= 10:
			ze += 1
		falls.append([x, ze, int(tops.get(Vector2i(x, ze - 1), 20))])
		var z := ze
		while z < N and _pond_d(x, z) > 1.0:
			tops[Vector2i(x, z)] = -2
			z += 1
	var water := []
	for k: Vector2i in tops:
		if int(tops[k]) == -2:
			water.append(k)
	_columns(v, tops, bottoms, _ow_colour)
	for k: Vector2i in water:
		v.put(Vector3i(k.x, -1, k.y), Color(0.20, 0.34, 0.34).lerp(Color(0.55, 0.68, 0.66), 0.5 if v.rng.randf() < 0.06 else 0.0), 0.04, WET, 0.1)
	for f: Array in falls:
		for y in range(-1, int(f[2]) + 1):
			var foam := v.rng.randf() < 0.3 or y < 3
			v.put(Vector3i(f[0], y, f[1]), Color(0.72, 0.82, 0.80) if foam else Color(0.36, 0.52, 0.52), 0.05, WET, 0.1)
	for i in 14:
		var fx: int = v.rng.randi_range(31, 39)
		var fz: int = falls[0][1] + v.rng.randi_range(0, 3)
		v.put(Vector3i(fx, 0, fz), Color(0.80, 0.88, 0.86), 0.04, WET)
	var top := func(x: int, z: int) -> int: return int(tops.get(Vector2i(x, z), 0)) + 1
	_oak(v, Vector3(22, top.call(22, 92), 92), 1.0)
	_pine(v, Vector3(8, top.call(8, 72), 72), 1.0)
	_pine(v, Vector3(76, top.call(76, 10), 10), 0.9)
	_pine(v, Vector3(90, top.call(90, 16), 16), 0.75)
	_dead_tree(v, Vector3(14, top.call(14, 14), 14), 1.0)
	_dead_tree(v, Vector3(106, top.call(106, 40), 40), 0.8)
	_dead_tree(v, Vector3(30, top.call(30, 6), 6), 0.6)
	for r: Array in [[Vector2i(62, 58), Vector3(6, 4, 5)], [Vector2i(102, 60), Vector3(4, 3, 4)], [Vector2i(56, 30), Vector3(3, 2.5, 3)],
			[Vector2i(84, 104), Vector3(5, 3.5, 4)], [Vector2i(98, 92), Vector3(2.5, 2, 2.5)]]:
		var k: Vector2i = r[0]
		_rock(v, Vector3(k.x, top.call(k.x, k.y) - 1, k.y), r[1])
	for b: Vector2i in [Vector2i(40, 72), Vector2i(12, 104), Vector2i(66, 104), Vector2i(110, 76)]:
		_bush(v, Vector3(b.x, top.call(b.x, b.y), b.y))
	v.capsule(Vector3(92, top.call(92, 110) + 2, 110), Vector3(108, top.call(108, 98) + 2, 98), 2.6, BARK, 0.06, 0.2)
	v.ellipsoid(Vector3(100, top.call(100, 104) + 4, 104), Vector3(9, 1.5, 4), Color(0.22, 0.30, 0.15), 0.08, 0.2, MATTE,
		func(p: Vector3) -> bool: return rng.randf() < 0.5)
	# Grass tufts and little yellow flowers.
	for i in 900:
		var x := v.rng.randi_range(2, N - 3)
		var z := v.rng.randi_range(2, N - 3)
		var k := Vector2i(x, z)
		if not tops.has(k) or int(tops[k]) < -1 or int(tops[k]) > 6 or _path_d(x, z) < 4.0:
			continue
		var t: int = tops[k]
		if v.cells.has(Vector3i(x, t + 1, z)):
			continue
		if i % 9 == 0:
			v.put(Vector3i(x, t + 1, z), Color(0.80, 0.64, 0.20), 0.08)
			if v.rng.randf() < 0.5:
				v.put(Vector3i(x + 1, t + 1, z), Color(0.74, 0.58, 0.18), 0.08)
			continue
		var hgt := v.rng.randi_range(1, 3)
		for y in hgt:
			v.put(Vector3i(x, t + 1 + y, z), Color(0.24, 0.34, 0.17).lerp(Color(0.36, 0.44, 0.21), float(y) / 2.0), 0.08)
	var fire := Vector3(46, top.call(46, 104), 104)
	_campfire(v, fire)
	_hero(v, Vector3i(70, top.call(70, 78), 78), 1, "sword")
	_slime(v, Vector3(92, top.call(92, 72), 72))
	return {"vox": v, "centre": Vector3(60, 16, 60), "zoom": 178.0, "ambient": Color(0.60, 0.66, 0.78),
		"ambient_energy": 0.5, "sun": 1.3, "sun_color": Color(1.0, 0.94, 0.84), "exposure": 1.05,
		"lights": [[fire + Vector3(0, 8, 0), Color(1.0, 0.58, 0.25), 2.0, 32.0]]}


func _ow_colour(x: int, y: int, z: int, t: int, bot: int) -> Color:
	var depth := t - y
	if t >= 10:
		# Cliff rock in layers, mossy on top.
		if depth == 0 or (depth == 1 and rng.randf() < 0.45):
			return Color(0.22, 0.29, 0.16).lerp(Color(0.30, 0.34, 0.19), rng.randf())
		var band := 0.08 * sin(y * 0.7 + noise.get_noise_2d(x * 8.0, z * 8.0) * 3.0)
		var c := Color(0.33, 0.29, 0.24) * (1.0 + band)
		return c.darkened(0.35) if noise.get_noise_3d(x * 12.0, y * 12.0, z * 12.0) < -0.45 else c
	if depth == 0:
		if t == -2:
			return Color(0.24, 0.21, 0.15)
		var pd := _pond_d(x, z)
		if pd < 1.25:
			return Color(0.38, 0.33, 0.24)
		if _path_d(x, z) < 3.5:
			return Color(0.40, 0.33, 0.24) if rng.randf() < 0.7 else Color(0.46, 0.43, 0.38)
		return Color(0.20, 0.28, 0.15).lerp(Color(0.29, 0.36, 0.18), noise.get_noise_2d(x * 4.0, z * 4.0) * 0.5 + 0.5)
	return _soil(x, y, z, t, bot)


func _oak(v: Vox, b: Vector3, s: float) -> void:
	v.capsule(b, b + Vector3(1, 22, 0) * s, 3.4 * s, BARK, 0.06, 0.25)
	v.capsule(b + Vector3(1, 22, 0) * s, b + Vector3(2, 40, -1) * s, 2.6 * s, BARK, 0.06, 0.25)
	for a in 5:
		var ang := TAU * a / 5.0 + 0.3
		v.capsule(b + Vector3(0, 3, 0) * s, b + Vector3(cos(ang) * 7.0, -0.5, sin(ang) * 7.0) * s, 1.4 * s, BARK.darkened(0.1), 0.06, 0.2)
	var tips := [Vector3(13, 46, 4), Vector3(-11, 44, -3), Vector3(3, 52, -10), Vector3(-4, 50, 10), Vector3(8, 40, -9), Vector3(-9, 38, 8)]
	for tp: Vector3 in tips:
		v.capsule(b + Vector3(1, 26, 0) * s, b + tp * s * 0.8, 1.5 * s, BARK, 0.06, 0.2)
	var greens := [Color(0.13, 0.22, 0.11), Color(0.18, 0.28, 0.13), Color(0.24, 0.33, 0.15)]
	var blobs := [[Vector3(0, 50, 0), Vector3(15, 11, 15)], [Vector3(12, 45, 4), Vector3(10, 8, 10)], [Vector3(-11, 43, -3), Vector3(10, 8, 10)],
		[Vector3(3, 52, -10), Vector3(9, 7, 9)], [Vector3(-4, 50, 10), Vector3(9, 7, 9)], [Vector3(2, 58, 1), Vector3(9, 6, 9)]]
	for bl: Array in blobs:
		var c: Vector3 = b + (bl[0] as Vector3) * s
		var rad: Vector3 = (bl[1] as Vector3) * s
		var lo := Vector3i((c - rad).floor())
		var hi := Vector3i((c + rad).ceil())
		for x in range(lo.x, hi.x + 1):
			for y in range(lo.y, hi.y + 1):
				for z in range(lo.z, hi.z + 1):
					var p := Vector3(x, y, z)
					var q := ((p - c) / rad).length() + noise.get_noise_3d(x * 7.0, y * 7.0, z * 7.0) * 0.35
					if q > 1.0 or (q > 0.8 and v.rng.randf() < 0.3):
						continue
					var lit := clampf((y - c.y) / rad.y * 0.5 + 0.5 + v.rng.randf_range(-0.3, 0.3), 0.0, 0.99)
					v.put(Vector3i(x, y, z), greens[int(lit * 3.0)], 0.08, MATTE, 0.15)


func _pine(v: Vox, b: Vector3, s: float) -> void:
	var h := 64.0 * s
	v.capsule(b, b + Vector3(0, h, 0), 1.8 * s, BARK.darkened(0.15), 0.06, 0.2)
	var y := 12.0 * s
	while y < h:
		var u := (y - 12.0 * s) / (h - 12.0 * s)
		var rad := (1.0 - u) * 13.0 * s + 2.0
		for step in 4:
			var rr := rad * (1.0 - step * 0.18)
			var ri := int(ceil(rr))
			for x in range(-ri, ri + 1):
				for z in range(-ri, ri + 1):
					var d := sqrt(x * x + z * z) + noise.get_noise_2d((b.x + x) * 9.0, (b.z + z) * 9.0 + y) * 2.0
					if d <= rr and v.rng.randf() < 0.88:
						var g := Color(0.08, 0.17, 0.12).lerp(Color(0.17, 0.27, 0.17), clampf(float(x + z) / (rr * 2.0) + 0.5, 0.0, 1.0))
						v.put(Vector3i(int(b.x) + x, int(b.y + y) - step + 3, int(b.z) + z), g, 0.08, MATTE, 0.1)
		y += 5.0 * s


## Bare, twisted branches like the reference's dead trees.
func _dead_tree(v: Vox, b: Vector3, s: float) -> void:
	_branch(v, b, Vector3(0.1, 1, 0.05).normalized(), 18.0 * s, 1.8 * s, 3)


func _branch(v: Vox, a: Vector3, dir: Vector3, length: float, r: float, depth: int) -> void:
	var mid := a + dir * length * 0.5 + Vector3(rng.randf_range(-1.5, 1.5), 0, rng.randf_range(-1.5, 1.5))
	var e := a + dir * length
	v.capsule(a, mid, r, DEAD, 0.06, 0.2)
	v.capsule(mid, e, r * 0.85, DEAD, 0.06, 0.2)
	if depth <= 0:
		return
	for i in 2 + (1 if depth == 3 else 0):
		var nd := (dir + Vector3(rng.randf_range(-0.9, 0.9), rng.randf_range(0.1, 0.5), rng.randf_range(-0.9, 0.9))).normalized()
		_branch(v, e, nd, length * rng.randf_range(0.5, 0.7), maxf(0.6, r * 0.65), depth - 1)


func _rock(v: Vox, c: Vector3, rad: Vector3) -> void:
	var lo := Vector3i((c - rad).floor())
	var hi := Vector3i((c + rad).ceil())
	for x in range(lo.x, hi.x + 1):
		for y in range(int(c.y), hi.y + 1):
			for z in range(lo.z, hi.z + 1):
				var p := Vector3(x, y, z)
				if ((p - c) / rad).length() + noise.get_noise_3d(x * 10.0, y * 10.0, z * 10.0) * 0.3 > 1.0:
					continue
				var mossy := y > c.y + rad.y * 0.55 and v.rng.randf() < 0.6
				v.put(Vector3i(x, y, z), Color(0.24, 0.30, 0.17) if mossy else Color(0.36, 0.34, 0.30), 0.07, MATTE, 0.2)


func _bush(v: Vox, c: Vector3) -> void:
	for o: Vector3 in [Vector3(0, 3, 0), Vector3(3, 2, 2), Vector3(-3, 2, 2), Vector3(1, 2, -3)]:
		v.ellipsoid(c + o, Vector3(4, 3.4, 4), Color(0.15, 0.24, 0.12), 0.1, 0.2, MATTE, func(p: Vector3) -> bool: return rng.randf() < 0.85)
	for i in 9:
		v.put(Vector3i(c) + Vector3i(rng.randi_range(-5, 5), rng.randi_range(2, 6), rng.randi_range(3, 6)), Color(0.55, 0.10, 0.12), 0.05)


func _campfire(v: Vox, at: Vector3) -> void:
	for a in 11:
		var ang := TAU * a / 11.0
		v.ellipsoid(at + Vector3(cos(ang) * 5.5, 0.5, sin(ang) * 5.5), Vector3(1.6, 1.2, 1.6), Color(0.38, 0.36, 0.34), 0.08, 0.2)
	for a in 3:
		var ang := PI * a / 3.0
		v.capsule(at + Vector3(cos(ang) * 3.5, 0.5, sin(ang) * 3.5), at + Vector3(-cos(ang) * 3.5, 1.5, -sin(ang) * 3.5), 0.9, BARK.darkened(0.2), 0.06, 0.2)
	for y in 7:
		var r := 2.6 * (1.0 - y / 7.0)
		for x in range(-3, 4):
			for z in range(-3, 4):
				if x * x + z * z <= r * r and rng.randf() < 0.8:
					var c := Color(1.0, 0.85, 0.35) if y < 2 and x * x + z * z < 2 else (Color(1.0, 0.55, 0.15) if y < 4 else Color(0.9, 0.30, 0.08))
					v.put(Vector3i(at) + Vector3i(x, 2 + y, z), c, 0.04, GLOW, 0.0)


func _slime(v: Vox, c: Vector3) -> void:
	v.ellipsoid(c + Vector3(0, 5, 0), Vector3(7.5, 5.5, 7.5), Color(0.30, 0.55, 0.22), 0.06, 0.3, WET, func(p: Vector3) -> bool: return p.y >= c.y)
	for z in [-2, 2]:
		v.put(Vector3i(c) + Vector3i(-7, 6, z), Color(0.05, 0.06, 0.04), 0.0, MATTE, 0.0)
		v.put(Vector3i(c) + Vector3i(-7, 7, z), Color(0.05, 0.06, 0.04), 0.0, MATTE, 0.0)
	v.put(Vector3i(c) + Vector3i(-2, 10, -3), Color(0.8, 0.95, 0.75), 0.0, WET, 0.0)


# --- the hero ----------------------------------------------------------------------------------

## The hero: ~46 voxels tall, slim with real proportions. `rot` turns him in quarter turns
## (0 faces +z, 1 faces +x, 2 faces -z, 3 faces -x). `tool` is "sword" or "pick".
func _hero(v: Vox, o: Vector3i, rot: int, tool: String) -> void:
	var h := Vox.new()
	h.rng.seed = 9
	var skin := Color(0.78, 0.58, 0.45)
	var hair := Color(0.27, 0.17, 0.10)
	var tunic := Color(0.44, 0.15, 0.12)
	var pants := Color(0.27, 0.27, 0.28)
	var boot := Color(0.23, 0.15, 0.09)
	var leather := Color(0.34, 0.22, 0.12)
	var steel := Color(0.66, 0.68, 0.72)
	var gold := Color(0.76, 0.60, 0.25)
	for s in [-1.0, 1.0]:
		h.ellipsoid(Vector3(3 * s, 1.5, 1.6), Vector3(2.2, 1.8, 3.4), boot, 0.05, 0.15)
		h.capsule(Vector3(3 * s, 2, 0), Vector3(3 * s, 9, 0), 2.2, boot, 0.05, 0.15)
		h.capsule(Vector3(3 * s, 9, 0), Vector3(3 * s, 14, 0.6), 2.0, pants)
		h.capsule(Vector3(3 * s, 14, 0.6), Vector3(2.8 * s, 22, 0), 2.4, pants)
	h.ellipsoid(Vector3(0, 22, 0), Vector3(5.3, 3.2, 3.2), pants)
	h.ellipsoid(Vector3(0, 20.5, 0), Vector3(5.8, 3.0, 3.7), tunic.darkened(0.12), 0.06, 0.2)
	h.ellipsoid(Vector3(0, 25.5, 0), Vector3(5.1, 4.0, 3.2), tunic, 0.06, 0.2)
	h.ellipsoid(Vector3(0, 30.5, 0), Vector3(5.4, 6.0, 3.5), tunic, 0.06, 0.2)
	h.ellipsoid(Vector3(0, 23.8, 0), Vector3(5.7, 0.9, 3.8), leather, 0.04, 0.08)
	h.box(Vector3i(-1, 23, 4), Vector3i(1, 24, 4), gold, 0.04, 0, 0.05)
	h.ellipsoid(Vector3(4.6, 21.5, 2.4), Vector3(1.6, 2.0, 1.3), leather.darkened(0.1))
	for s in [-1.0, 1.0]:
		h.ellipsoid(Vector3(5.3 * s, 34.0, 0), Vector3(2.3, 2.0, 2.5), tunic.darkened(0.06), 0.06, 0.2)
	h.ellipsoid(Vector3(0, 37.0, 0), Vector3(3.2, 1.2, 2.8), tunic.darkened(0.2))
	# Left arm hangs relaxed: sleeve, bare forearm, leather bracer, hand.
	h.capsule(Vector3(-6.2, 35, 0), Vector3(-6.8, 28, 0.4), 1.9, tunic.darkened(0.06), 0.06, 0.2)
	h.capsule(Vector3(-6.8, 28, 0.4), Vector3(-7.0, 21, 1.4), 1.5, skin, 0.04, 0.06)
	h.capsule(Vector3(-6.9, 22.5, 1.2), Vector3(-6.85, 25.5, 0.8), 1.8, leather)
	h.ellipsoid(Vector3(-7.1, 19.3, 1.7), Vector3(1.4, 2.1, 1.7), skin, 0.04, 0.06)
	# Neck, head and hair.
	h.capsule(Vector3(0, 35, 0), Vector3(0, 40, 0.3), 1.7, skin, 0.04, 0.06)
	h.ellipsoid(Vector3(0, 43.6, 0.4), Vector3(3.2, 3.9, 3.4), skin, 0.03, 0.05)
	h.ellipsoid(Vector3(0, 44.8, -0.2), Vector3(3.7, 3.6, 3.8), hair, 0.1, 0.25, MATTE,
		func(p: Vector3) -> bool: return p.y >= 47.0 or p.z <= -1.0 or (p.y >= 44.0 and absf(p.x) >= 3.0 and p.z <= 1.0))
	_face(h, -1, 44, Color(0.10, 0.08, 0.07))
	_face(h, 1, 44, Color(0.10, 0.08, 0.07))
	_face(h, -2, 46, hair.darkened(0.1))
	_face(h, 2, 46, hair.darkened(0.1))
	_face(h, 0, 43, skin.darkened(0.08), 1)
	_face(h, 0, 42, skin.darkened(0.12), 1)
	_face(h, -1, 41, Color(0.46, 0.26, 0.22))
	_face(h, 0, 41, Color(0.46, 0.26, 0.22))
	_face(h, 1, 41, Color(0.46, 0.26, 0.22))
	for y in range(39, 42):
		for x in range(-2, 3):
			if h.rng.randf() < 0.35:
				_face(h, x, y, skin.darkened(0.25))  # stubble
	if tool == "pick":
		h.capsule(Vector3(6.2, 35, 0), Vector3(7.2, 41, 1.0), 1.9, tunic.darkened(0.06), 0.06, 0.2)
		h.capsule(Vector3(7.2, 41, 1.0), Vector3(7.4, 47, 2.5), 1.5, skin, 0.04, 0.06)
		h.ellipsoid(Vector3(7.5, 48.6, 2.8), Vector3(1.6, 1.8, 1.6), skin, 0.04, 0.06)
		var hand := Vector3(7.5, 48.6, 2.8)
		var d := Vector3(0, 0.45, -0.89)
		var e := Vector3(0, 0.89, 0.45)
		h.capsule(hand - d * 3.0, hand + d * 17.0, 0.9, leather, 0.05, 0.2)
		var hc := hand + d * 17.0
		h.capsule(hc - e * 2.0, hc + e * 2.0, 1.4, steel.darkened(0.25), 0.04, 0.1)
		h.capsule(hc + e * 2.0, hc + e * 7.5 + d * 1.5, 0.9, steel, 0.04, 0.1)
		h.capsule(hc - e * 2.0, hc - e * 7.5 + d * 1.5, 0.9, steel, 0.04, 0.1)
	else:
		h.capsule(Vector3(6.2, 35, 0), Vector3(6.8, 28, 0.8), 1.9, tunic.darkened(0.06), 0.06, 0.2)
		h.capsule(Vector3(6.8, 28, 0.8), Vector3(7.0, 22, 3.0), 1.5, skin, 0.04, 0.06)
		h.capsule(Vector3(6.95, 23.2, 2.6), Vector3(6.9, 26.0, 1.6), 1.8, leather)
		var hand := Vector3(7.1, 20.8, 3.6)
		h.ellipsoid(hand, Vector3(1.5, 1.9, 1.7), skin, 0.04, 0.06)
		var d := Vector3(0, -0.6, 0.8).normalized()
		h.capsule(hand - d * 2.5, hand + d * 1.5, 0.8, leather, 0.04, 0.1)
		h.ellipsoid(hand - d * 3.2, Vector3(1.0, 1.0, 1.0), gold, 0.04, 0.05)
		h.capsule(hand + d * 2.2 + Vector3(-2.8, 0, 0), hand + d * 2.2 + Vector3(2.8, 0, 0), 0.75, gold, 0.04, 0.05)
		h.capsule(hand + d * 3.0, hand + d * 19.0, 0.85, steel, 0.03, 0.04)
	for p: Vector3i in h.cells:
		var w := Vector2i(p.x, p.z)
		match rot:
			1: w = Vector2i(p.z, -p.x)
			2: w = Vector2i(-p.x, -p.z)
			3: w = Vector2i(-p.z, p.x)
		v.cells[o + Vector3i(w.x, p.y, w.y)] = h.cells[p]


## Recolours the front-most voxel of the face at (x, y); `out` puts it one voxel further out (nose).
func _face(h: Vox, x: int, y: int, c: Color, out := 0) -> void:
	for z in range(8, -6, -1):
		if h.cells.has(Vector3i(x, y, z)):
			h.cells[Vector3i(x, y, z + out)] = [c, MATTE]
			return


# --- the mine ----------------------------------------------------------------------------------

const M := 104


func _wall_face(v: Vox, u: int, y: int, back: bool) -> int:
	for d in range(34, -1, -1):
		if v.cells.has(Vector3i(u, y, d) if back else Vector3i(d, y, u)):
			return d
	return 0


func _mine() -> Dictionary:
	var v := Vox.new()
	v.rng.seed = 23
	var tops := {}
	var bottoms := {}
	for x in M:
		for z in M:
			if _bitten(x, z, M) and (x > 30 and z > 30):
				continue
			tops[Vector2i(x, z)] = int(round(noise.get_noise_2d(x * 4.0, z * 4.0) * 1.2))
			bottoms[Vector2i(x, z)] = -12 + int(noise.get_noise_2d(x * 5.0 + 300.0, z * 5.0) * 4.0)
	_columns(v, tops, bottoms, func(x: int, y: int, z: int, t: int, bot: int) -> Color:
		if y == t:
			return Color(0.24, 0.22, 0.20).lerp(Color(0.34, 0.31, 0.27), noise.get_noise_2d(x * 5.0, z * 5.0) * 0.5 + 0.5)
		return Color(0.30, 0.28, 0.25) if rng.randf() < 0.85 else Color(0.22, 0.20, 0.18))
	# Rough rock walls at the back and the left, with overhangs and dark cracks.
	for back in [true, false]:
		for u in M:
			var ceil_y := 56 + int(noise.get_noise_2d(u * 4.0, 50.0 if back else 90.0) * 6.0)
			for y in range(1, ceil_y):
				var depth := 15.0 + noise.get_noise_2d(u * 3.0 + (0.0 if back else 500.0), y * 3.0) * 7.0 + noise.get_noise_2d(u * 9.0, y * 9.0 + 77.0) * 2.0
				for d in range(0, int(depth) + 1):
					var p := Vector3i(u, y, d) if back else Vector3i(d, y, u)
					var band := 0.08 * sin(y * 0.6 + noise.get_noise_2d(u * 6.0, d * 6.0) * 3.0)
					var c := Color(0.31, 0.29, 0.26) * (1.0 + band)
					if noise.get_noise_3d(p.x * 14.0, p.y * 14.0, p.z * 14.0) < -0.42:
						c = c.darkened(0.45)
					v.put(p, c, 0.07, MATTE, 0.18)
	# A copper vein across the back wall, nuggets standing out, gold glints.
	for x in range(34, 66):
		var mid := 22.0 + sin(x * 0.18) * 5.0
		for y in range(12, 34):
			if absf(y - mid) > 2.5 + noise.get_noise_2d(x * 10.0, y * 10.0) * 2.0:
				continue
			var f := _wall_face(v, x, y, true)
			for dz in [0, -1]:
				v.put(Vector3i(x, y, f + dz), COPPER.lerp(Color(0.82, 0.55, 0.30), v.rng.randf() * 0.4), 0.08, MATTE, 0.25)
			if v.rng.randf() < 0.1:
				v.ellipsoid(Vector3(x, y, f + 1), Vector3(1.3, 1.1, 1.0), COPPER.darkened(0.1), 0.08, 0.2)
			if v.rng.randf() < 0.05:
				v.put(Vector3i(x, y, f + 1), Color(1.0, 0.80, 0.35), 0.04, GLOW, 0.0)
	# Blue valorite crystals growing from the side wall.
	for k in 7:
		var z := v.rng.randi_range(58, 88)
		var y := v.rng.randi_range(14, 30)
		var f := _wall_face(v, z, y, false)
		for j in 3:
			var tip := Vector3(f + v.rng.randf_range(3, 6), y + v.rng.randf_range(1, 4), z + v.rng.randf_range(-2, 2))
			v.capsule(Vector3(f, y, z), tip, 0.75, Color(0.20, 0.36, 0.80), 0.06, 0.1, WET)
			v.put(Vector3i(tip.round()), Color(0.55, 0.75, 1.0), 0.03, GLOW, 0.0)
	var lights := []
	# Torches.
	for t: Array in [[22, true], [48, false], [88, true]]:
		var u: int = t[0]
		var f := _wall_face(v, u, 30, t[1])
		var base := Vector3(u, 28, f) if t[1] else Vector3(f, 28, u)
		var out := Vector3(0, 0, 1) if t[1] else Vector3(1, 0, 0)
		var tip := base + out * 3.0 + Vector3(0, 3, 0)
		v.capsule(base, tip, 0.8, BARK, 0.05, 0.2)
		v.ellipsoid(tip + Vector3(0, 2.0, 0), Vector3(1.4, 2.4, 1.4), Color(1.0, 0.55, 0.15), 0.06, 0.0, GLOW)
		v.put(Vector3i((tip + Vector3(0, 1.5, 0)).round()), Color(1.0, 0.88, 0.45), 0.0, GLOW, 0.0)
		lights.append([tip + out * 3.0 + Vector3(0, 3, 0), Color(1.0, 0.60, 0.30), 3.5, 60.0])
	# Timber props by the side wall.
	for z0 in [36, 56]:
		v.box(Vector3i(26, 1, z0), Vector3i(28, 40, z0 + 2), WOOD, 0.06, MATTE, 0.3)
	v.box(Vector3i(25, 41, 34), Vector3i(29, 43, 60), WOOD.darkened(0.1), 0.06, MATTE, 0.3)
	# A brick smelter with a glowing mouth and a chimney.
	var sc := Vector2(80, 64)
	for y in range(1, 24):
		var rad := 9.5 if y < 15 else 9.5 * sqrt(maxf(0.0, 1.0 - pow((y - 14) / 8.0, 2)))
		for x in range(int(sc.x) - 10, int(sc.x) + 11):
			for z in range(int(sc.y) - 10, int(sc.y) + 11):
				if Vector2(x, z).distance_to(sc) > rad:
					continue
				var mortar := y % 3 == 0 or (x + z + (y / 3) % 2 * 2) % 5 == 0
				var c := Color(0.28, 0.25, 0.22) if mortar else Color(0.46, 0.32, 0.24)
				if z > sc.y + 4 and y >= 7 and y < 13 and absf(x - sc.x) < 5:
					c = c.darkened(0.5)  # soot above the mouth
				v.put(Vector3i(x, y, z), c, 0.07, MATTE, 0.15)
	for y in range(20, 40):
		for x in range(-3, 4):
			for z in range(-3, 4):
				if x * x + z * z <= 9:
					var hole := x * x + z * z <= 2 and y > 36
					if not hole:
						v.put(Vector3i(int(sc.x) + x, y, int(sc.y) - 4 + z), Color(0.40, 0.29, 0.22) if y % 3 else Color(0.27, 0.24, 0.21), 0.07)
	for x in range(76, 85):
		for y in range(1, 8):
			if pow((x - 80) / 4.5, 2) + pow((y - 1) / 6.5, 2) > 1.0:
				continue
			for z in range(66, 76):
				v.cells.erase(Vector3i(x, y, z))
			v.put(Vector3i(x, y, 66), Color(1.0, 0.45 + 0.05 * y, 0.12), 0.06, GLOW, 0.1)
	lights.append([Vector3(80, 6, 82), Color(1.0, 0.50, 0.20), 4.0, 45.0])
	# Rails and an ore cart.
	var z := 40
	while z < M:
		v.box(Vector3i(48, 1, z), Vector3i(66, 1, z + 1), WOOD.darkened(0.3), 0.06, MATTE, 0.3)
		z += 5
	for rx in [51, 62]:
		v.box(Vector3i(rx, 2, 40), Vector3i(rx + 1, 3, M - 1), Color(0.44, 0.43, 0.44), 0.04, MATTE, 0.1)
	for x in range(49, 66):
		for y in range(6, 17):
			for zz in range(70, 87):
				if not (x == 49 or x == 65 or zz == 70 or zz == 86 or y == 6):
					continue
				var band := (x in [49, 65] and zz in [70, 71, 85, 86]) or y == 16 or y == 6
				v.put(Vector3i(x, y, zz), IRON if band else (WOOD.darkened(0.15) if y % 3 == 0 else WOOD), 0.06, MATTE, 0.2)
	for wx in [48, 66]:
		for wz in [74, 82]:
			for y in range(1, 10):
				for zz in range(wz - 4, wz + 5):
					if pow(y - 5, 2) + pow(zz - wz, 2) <= 13:
						v.put(Vector3i(wx, y, zz), IRON.lightened(0.15) if pow(y - 5, 2) + pow(zz - wz, 2) <= 2 else IRON.darkened(0.2), 0.05)
	v.ellipsoid(Vector3(57, 15, 78), Vector3(7, 4.5, 7), COPPER, 0.1, 0.3, MATTE, func(p: Vector3) -> bool: return p.y >= 16.0)
	for i in 60:
		var px := v.rng.randi_range(51, 63)
		var pz := v.rng.randi_range(72, 84)
		for py in range(19, 15, -1):
			if v.cells.has(Vector3i(px, py, pz)):
				v.put(Vector3i(px, py, pz), Color(0.34, 0.32, 0.29), 0.08)
				break
	# Rubble at the foot of the vein.
	for i in 26:
		var rx := v.rng.randi_range(30, 70)
		var rz := _wall_face(v, rx, 2, true) + v.rng.randi_range(2, 9)
		var r := v.rng.randf_range(0.8, 1.9)
		v.ellipsoid(Vector3(rx, 1, rz), Vector3(r, r * 0.7, r), COPPER if i % 3 == 0 else Color(0.33, 0.31, 0.28), 0.08, 0.2)
	var hz := _wall_face(v, 30, 20, true) + 13
	_hero(v, Vector3i(30, 1, hz), 2, "pick")
	return {"vox": v, "centre": Vector3(52, 22, 52), "zoom": 170.0, "ambient": Color(0.45, 0.42, 0.50),
		"ambient_energy": 0.6, "sun": 0.55, "sun_color": Color(0.7, 0.75, 0.9), "exposure": 1.15, "lights": lights}


# --- a close-up of the hero --------------------------------------------------------------------

func _closeup() -> Dictionary:
	var v := Vox.new()
	v.rng.seed = 31
	var tops := {}
	var bottoms := {}
	for x in range(-17, 18):
		for z in range(-17, 18):
			var d := Vector2(x, z).length() + noise.get_noise_2d(x * 8.0, z * 8.0) * 2.5
			if d > 16.0:
				continue
			tops[Vector2i(x, z)] = int(round(noise.get_noise_2d(x * 4.0, z * 4.0)))
			bottoms[Vector2i(x, z)] = -7 + int(noise.get_noise_2d(x * 6.0, z * 6.0) * 3.0)
	_columns(v, tops, bottoms, func(x: int, y: int, z: int, t: int, bot: int) -> Color:
		if y == t:
			return Color(0.20, 0.28, 0.15).lerp(Color(0.29, 0.36, 0.18), noise.get_noise_2d(x * 4.0, z * 4.0) * 0.5 + 0.5)
		return _soil(x, y, z, t, bot))
	for i in 70:
		var x := v.rng.randi_range(-14, 14)
		var z := v.rng.randi_range(-14, 14)
		var k := Vector2i(x, z)
		if tops.has(k) and absi(x) + absi(z) > 7:
			for y in v.rng.randi_range(1, 3):
				v.put(Vector3i(x, int(tops[k]) + 1 + y, z), Color(0.26, 0.36, 0.18), 0.08)
	_hero(v, Vector3i(0, 1, 0), 0, "sword")
	return {"vox": v, "centre": Vector3(0, 21, 0), "zoom": 64.0, "ambient": Color(0.60, 0.66, 0.78),
		"ambient_energy": 0.5, "sun": 1.3, "sun_color": Color(1.0, 0.94, 0.84), "exposure": 1.05, "lights": []}
