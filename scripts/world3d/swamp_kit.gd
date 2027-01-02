class_name SwampKit
extends RefCounted
## What the swamps are made of (SwampLayer, swamp_look.gd): the owner's mushroom trees and plants with their light, dead trees, lanterns
## and the worn boards of old walks. Meshes are made once and copied.

const GREEN := Vector3(0.10, 1.0, 0.42)
const TEAL := Vector3(0.05, 0.80, 0.85)
const BLUE := Vector3(0.10, 0.42, 1.25)
const PURPLE := Vector3(0.62, 0.20, 1.15)
const AMBER := Vector3(1.20, 0.52, 0.10)
const FIRE := Vector3(1.7, 0.86, 0.30)
const ROTTEN := Color(0.50, 0.52, 0.44)
const MOSSY := Color(0.34, 0.48, 0.22)
## Kinds of great mushroom: model, light, colour of the cap (zero: its own). The more often one is named, the more often it grows.
const TREES := [["shroom_3", GREEN, Vector3.ZERO], ["shroom_1", BLUE, Vector3(0.10, 0.34, 0.95)], ["shroom_2", TEAL, Vector3(0.10, 0.62, 0.66)], ["shroom_3", TEAL, Vector3(0.08, 0.48, 0.72)],
	["shroom_1", TEAL, Vector3(0.08, 0.55, 0.62)], ["shroom_2", BLUE, Vector3(0.14, 0.38, 0.92)], ["shroom_3", GREEN, Vector3.ZERO], ["shroom_1", PURPLE, Vector3.ZERO], ["shroom_2", AMBER, Vector3.ZERO]]
const CAPS := {"shroom_1": 0.70, "shroom_2": 0.66, "shroom_3": 0.62}  # how high the cap begins, of the whole
const FILES := "res://assets/world3d/swamp/%s.%s"

static var _materials := {}
static var _meshes := {}


static func model(id: String) -> Mesh:
	if not _meshes.has(id):
		_meshes[id] = load(FILES % [id if id.ends_with("_small") else id + "_far", "res"])  # (lighter ones: tools/world3d/swamp_lighten.gd)
	return _meshes[id]


## The stuff of a plant that shines. under: from below its cap, all: the whole plant, bend: how far it sways.
static func glowing(id: String, glow: Vector3, paint := Vector3.ZERO, under := 1.0, all := 0.0, bend := 0.0) -> ShaderMaterial:
	var key := str([id, glow, paint, under, all, bend])
	if not _materials.has(key):
		var m := ShaderMaterial.new()
		m.shader = preload("res://shaders/world3d/shroom.gdshader")
		if CAPS.has(id):
			m.set_shader_parameter("picture", load(FILES % [id, "png"]))
		m.set_shader_parameter("painted", not CAPS.has(id))
		m.set_shader_parameter("glow", glow)
		m.set_shader_parameter("under", under)
		m.set_shader_parameter("all", all)
		m.set_shader_parameter("bend", bend)
		m.set_shader_parameter("cap", CAPS.get(id, 2.0))
		if paint != Vector3.ZERO:
			m.set_shader_parameter("paint", paint)
			m.set_shader_parameter("repaint", 0.88)
		_materials[key] = m
	return _materials[key]


## Light in the damp air, turned to the camera.
static func air(tone: Vector3) -> ShaderMaterial:
	var key := "air" + str(tone)
	if not _materials.has(key):
		var m := ShaderMaterial.new()
		m.shader = preload("res://shaders/world3d/glow_air.gdshader")
		m.set_shader_parameter("tone", tone)
		m.render_priority = 6
		_materials[key] = m
	return _materials[key]


static func shining(tone: Vector3) -> StandardMaterial3D:
	var key := "shine" + str(tone)
	if not _materials.has(key):
		var m := StandardMaterial3D.new()
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		m.albedo_color = Color(tone.x, tone.y, tone.z)
		_materials[key] = m
	return _materials[key]


static func start() -> SurfaceTool:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	return st


## Undergrowth, its colours in its corners (shroom.gdshader, painted). reeds: a tussock of long blades; shrub: a low bush of broad leaves;
## lily: pads that lie on the water.
static func growth(id: String, dice: int) -> Mesh:
	var key := "%s%d" % [id, dice % 3]
	if not _meshes.has(key):
		var rng := RandomNumberGenerator.new()
		rng.seed = 300 + dice % 3 + id.length() * 10
		var st := start()
		match id:
			"reeds":
				for i in 34:
					var a := rng.randf() * TAU
					var foot := Vector3(cos(a), 0.0, sin(a)) * 0.40 * sqrt(rng.randf())
					var high := rng.randf_range(0.45, 1.0)
					var out := Vector3(cos(a), 0.0, sin(a)) * rng.randf_range(0.05, 0.42) * high
					var side := Vector3(0.7071, 0, -0.7071) * 0.013
					var mid := foot + out * 0.35 + Vector3(0, high * 0.62, 0)
					var c := Color(0.24, 0.34, 0.13).lerp(Color(0.42, 0.40, 0.18), rng.randf() * rng.randf())
					_leaf(st, [foot - side, foot + side, mid + side * 0.8, mid - side * 0.8], [c * 0.35, c * 0.35, c, c], out)
					_leaf(st, [mid - side * 0.8, mid + side * 0.8, foot + out + Vector3(0, high, 0)], [c, c, c * 1.25], out)
			"shrub":
				for i in 58:
					var a := i * 2.39996
					var up := 1.0 - (i + 0.5) / 58.0
					var way := Vector3(cos(a) * sqrt(1.0 - up * up), up, sin(a) * sqrt(1.0 - up * up))
					var at := way * Vector3(0.46, 0.50, 0.46) * rng.randf_range(0.72, 1.08) + Vector3(0, 0.05, 0)
					var tip := (way + Vector3(0, -0.35, 0) + Vector3(rng.randf_range(-0.4, 0.4), 0, rng.randf_range(-0.4, 0.4))).normalized() * rng.randf_range(0.14, 0.22)
					var side := tip.cross(way).normalized() * tip.length() * 0.30
					var c := Color(0.16, 0.29, 0.13).lerp(Color(0.26, 0.37, 0.13), rng.randf()) * lerpf(0.42, 1.12, up)
					_leaf(st, [at, at + tip * 0.5 - side, at + tip, at + tip * 0.5 + side], [c * 0.7, c, c * 1.2, c], way * 2.0)
			_:
				for i in 6:
					var a := rng.randf() * TAU
					var mid := Vector3(cos(a), 0.0, sin(a)) * 0.42 * sqrt(rng.randf()) + Vector3(0, 0.004 * i, 0)
					var wide := rng.randf_range(0.09, 0.19)
					var gap := rng.randf() * TAU
					var c := Color(0.20, 0.36, 0.15).lerp(Color(0.35, 0.38, 0.14), rng.randf())
					for k in 8:
						var b := gap + 0.25 + k * 0.72
						_leaf(st, [mid, mid + Vector3(cos(b), 0, sin(b)) * wide, mid + Vector3(cos(b + 0.72), 0, sin(b + 0.72)) * wide], [c * 0.75, c, c], Vector3.UP * 3.0)
		_meshes[key] = st.commit()
	return _meshes[key]


static func _leaf(st: SurfaceTool, p: Array, c: Array, out: Vector3) -> void:
	var n := (out + Vector3(0, 0.8, 0)).normalized()
	for k: int in ([0, 1, 2, 0, 2, 3] if p.size() == 4 else [0, 1, 2]):
		st.set_color(c[k])
		st.set_normal(n)
		st.add_vertex(p[k])


## One of four dead trees, 1 unit high for 6 units of tree: scale it by its height / 6.
static func dead_tree(dice: int) -> Mesh:
	var key := "dead%d" % (dice % 4)
	if not _meshes.has(key):
		var rng := RandomNumberGenerator.new()
		rng.seed = 70 + dice % 4
		var st := start()
		for i in 5:  # roots
			var a := TAU * (i + rng.randf_range(-0.3, 0.3)) / 5.0
			_limb(st, Vector3(0, 0.55, 0), Vector3(cos(a), -0.35, sin(a)), 1.0, 0.17, 0, rng)
		_limb(st, Vector3.ZERO, Vector3(rng.randf_range(-0.12, 0.12), 1, rng.randf_range(-0.12, 0.12)), 3.7, 0.24, 4, rng)
		_meshes[key] = st.commit()
	return _meshes[key]


## A lantern on a crooked post, its arm towards +x; the flame hangs at LAMP.
const LAMP := Vector3(0.46, 1.90, 0.0)
static func lantern() -> Mesh:
	if not _meshes.has("lantern"):
		var rng := RandomNumberGenerator.new()
		rng.seed = 5
		var st := start()
		var top := Vector3(0.06, 2.35, -0.05)
		_beam(st, Vector3(0, -0.3, 0), top, 0.14, ROTTEN * 0.8, rng)
		_beam(st, Vector3(-0.12, 2.21, -0.05), Vector3(0.56, 2.25, 0), 0.09, ROTTEN * 0.8, rng)
		_beam(st, Vector3(0.05, 1.73, -0.04), Vector3(0.34, 2.19, 0), 0.06, ROTTEN * 0.7, rng)
		var iron := Color(0.35, 0.33, 0.30)
		_beam(st, LAMP + Vector3(0, 0.2, 0), LAMP + Vector3(0, 0.33, 0), 0.02, iron, rng, 50)
		for x: float in [-0.085, 0.085]:
			for z: float in [-0.085, 0.085]:
				_box(st, Transform3D(Basis(), LAMP + Vector3(x, 0, z)), Vector3(0.025, 0.26, 0.025), iron, 50, 1.0, rng)
		for b: Array in [[0.15, 0.24, 0.045], [0.19, 0.13, 0.05], [-0.14, 0.22, 0.04]]:
			_box(st, Transform3D(Basis(), LAMP + Vector3(0, b[0], 0)), Vector3(b[1], b[2], b[1]), iron, 50, 1.0, rng)
		_meshes["lantern"] = st.commit()
	return _meshes["lantern"]


## The light behind a hut's window, its origin that of the hut.
static func pane() -> Mesh:
	if not _meshes.has("pane"):
		var st := start()
		_box(st, Transform3D(Basis(), PANE), Vector3(0.80, 0.60, 0.03), Color.WHITE, 0, 1.0, RandomNumberGenerator.new())
		_meshes["pane"] = st.commit()
	return _meshes["pane"]


static func pane_light() -> ShaderMaterial:
	if not _materials.has("pane"):
		var m := ShaderMaterial.new()
		m.shader = preload("res://shaders/world3d/pane_glow.gdshader")
		_materials["pane"] = m
	return _materials["pane"]


## A bog hut on stilts: crooked boards, a thatch that sags and grows moss, a lit window and a lantern by the door.
## The floor's middle is its origin, the porch lies towards +x; its panes shine at PANE, its lantern hangs at PORCH.
const PANE := Vector3(0, 1.03, 1.40)
const PORCH := Vector3(2.0, 1.35, 0.80)
static func hut(dice: int) -> Mesh:
	var key := "hut%d" % (dice % 2)
	if _meshes.has(key):
		return _meshes[key]
	var rng := RandomNumberGenerator.new()
	rng.seed = 900 + dice % 2
	var patches := FastNoiseLite.new()
	patches.seed = 4 + dice % 2
	patches.frequency = 0.02
	var st := start()
	var o := Vector3.ZERO
	var w := 1.45  # half its width
	for x: float in [-w, 0.0, w, w + 0.95]:
		for z: float in [-w, 0.0, w]:
			_beam(st, o + Vector3(x + rng.randf_range(-0.1, 0.1), -1.5, z + rng.randf_range(-0.1, 0.1)), o + Vector3(x, 0.0, z), 0.17, ROTTEN * 0.7, rng)
	var x_ := -w - 0.1
	while x_ < w + 1.1:  # the floor and the porch towards +x
		_box(st, Transform3D(Basis.from_euler(Vector3(0, rng.randf_range(-0.03, 0.03), 0)), o + Vector3(x_, 0, 0)), Vector3(0.22, 0.07, w * 2.0 + rng.randf_range(0.1, 0.5)), ROTTEN.lerp(MOSSY, rng.randf() * 0.4), 11, 1.4, rng, 0.02)
		x_ += 0.24
	var tall := 1.75
	for side in 4:  # upright boards all round; the camera sees the sides to +x and +z
		var along := Vector3(1, 0, 0) if side < 2 else Vector3(0, 0, 1)
		var out := Vector3(0, 0, 1) if side < 2 else Vector3(1, 0, 0)
		out *= 1.0 if side % 2 == 0 else -1.0
		var t := -w
		while t < w:
			var door := side == 2 and t > -0.42 and t < 0.42
			var hole := side == 0 and t > -0.40 and t < 0.40
			var tint := Color(0.46, 0.42, 0.36).lerp(MOSSY, rng.randf() * 0.35)
			var lean := Basis.from_euler(Vector3(0, 0 if side < 2 else PI * 0.5, 0)) * Basis.from_euler(Vector3(0, 0, rng.randf_range(-0.025, 0.025)))
			var spot := o + along * t + out * w
			if hole:
				_box(st, Transform3D(lean, spot + Vector3.UP * 0.38), Vector3(0.19, 0.72, 0.06), tint, 11, 1.4, rng, 0.015)
				_box(st, Transform3D(lean, spot + Vector3.UP * 1.52), Vector3(0.19, 0.42, 0.06), tint, 11, 1.4, rng, 0.015)
			elif not door:
				_box(st, Transform3D(lean, spot + Vector3.UP * (tall * 0.5 + rng.randf_range(-0.04, 0.02))), Vector3(0.19, tall, 0.06), tint, 11, 1.4, rng, 0.015)
			t += 0.20
	for x: float in [-w, w]:
		for z: float in [-w, w]:
			_beam(st, o + Vector3(x, 0, z), o + Vector3(x, tall + 0.1, z), 0.16, ROTTEN * 0.75, rng)
	# window and door
	for x: float in [-0.42, 0.0, 0.42]:
		_beam(st, o + Vector3(x, 0.70, w + 0.04), o + Vector3(x, 1.36, w + 0.04), 0.07, ROTTEN * 0.6, rng)
	for y: float in [0.70, 1.03, 1.36]:
		_beam(st, o + Vector3(-0.46, y, w + 0.04), o + Vector3(0.46, y, w + 0.04), 0.07 if y != 1.03 else 0.05, ROTTEN * 0.6, rng)
	for z: float in [-0.36, -0.18, 0.0, 0.18, 0.36]:
		_box(st, Transform3D(Basis(), o + Vector3(w + 0.01, 0.80, z)), Vector3(0.05, 1.52, 0.17), Color(0.33, 0.28, 0.23), 11, 1.4, rng, 0.012)
	for y: float in [0.35, 1.25]:
		_box(st, Transform3D(Basis(), o + Vector3(w + 0.05, y, 0)), Vector3(0.03, 0.06, 0.84), Color(0.35, 0.33, 0.30), 50, 1.0, rng)
	# the roof: straw in rows, lower in the middle of the ridge
	var ridge := tall + 1.25
	for s: float in [-1.0, 1.0]:
		for row in 7:
			var t := row / 6.0
			var z := -w - 0.35
			while z < w + 0.40:
				var sag := 0.20 * (1.0 - pow(absf(z) / w, 2.0)) * (1.0 - t)
				var y := lerpf(ridge, tall - 0.18, t) - sag + rng.randf_range(-0.03, 0.03)
				var x := s * lerpf(0.10, w + 0.50, t)
				var lean := Basis.from_euler(Vector3(rng.randf_range(-0.06, 0.06), 0, -s * 0.66))
				var moss := clampf(patches.get_noise_2d(z * 9.0, x * 9.0 + 40.0) * 2.0 + 0.35, 0.0, 0.9)
				_box(st, Transform3D(lean, o + Vector3(x, y, z)), Vector3(0.52, 0.13, 0.34), (Color(0.42, 0.37, 0.27).lerp(MOSSY, moss) * 1.7), 16, 1.2, rng, 0.035)
				z += 0.30
	for z: float in [-w, w]:  # the gables
		for k in 9:
			var x := lerpf(-w, w, k / 8.0)
			var high := (1.0 - absf(x) / (w + 0.3)) * 1.22
			_box(st, Transform3D(Basis(), o + Vector3(x, tall + high * 0.5, z)), Vector3(0.34, high, 0.06), Color(0.42, 0.38, 0.32), 11, 1.4, rng, 0.012)
	_beam(st, o + Vector3(0, ridge - 0.02, -w - 0.5), o + Vector3(0, ridge - 0.22, 0), 0.15, ROTTEN * 0.7, rng)
	_beam(st, o + Vector3(0, ridge - 0.22, 0), o + Vector3(0, ridge - 0.02, w + 0.5), 0.15, ROTTEN * 0.7, rng)
	var iron := Color(0.35, 0.33, 0.30)
	for x: float in [-0.085, 0.085]:
		for z: float in [-0.085, 0.085]:
			_box(st, Transform3D(Basis(), PORCH + Vector3(x, 0, z)), Vector3(0.025, 0.26, 0.025), iron, 50, 1.0, rng)
	for l: Array in [[0.15, 0.24, 0.045], [0.19, 0.13, 0.05], [-0.14, 0.22, 0.04]]:
		_box(st, Transform3D(Basis(), PORCH + Vector3(0, l[0], 0)), Vector3(l[1], l[2], l[1]), iron, 50, 1.0, rng)
	_beam(st, PORCH + Vector3(0, 0.2, 0), PORCH + Vector3(-0.1, 0.72, 0), 0.03, iron, rng, 50)
	_meshes[key] = st.commit()
	return _meshes[key]


## A beam or board: `size` before `at` turns it; its corners are knocked about by `worn`.
static func _box(st: SurfaceTool, at: Transform3D, size: Vector3, colour: Color, layer: int, span: float, rng: RandomNumberGenerator, worn := 0.0) -> void:
	var p: Array[Vector3] = []
	for i in 8:
		p.append(at * (Vector3((i & 1) - 0.5, ((i >> 1) & 1) - 0.5, ((i >> 2) & 1) - 0.5) * size + Vector3(rng.randf_range(-worn, worn), rng.randf_range(-worn, worn) * 0.5, rng.randf_range(-worn, worn))))
	var c := colour * rng.randf_range(0.82, 1.12)
	c.a = (layer + 0.5) / 64.0
	var shift := Vector2(rng.randf(), rng.randf())
	for f: Array in [[0, 2, 3, 1], [4, 5, 7, 6], [0, 1, 5, 4], [2, 6, 7, 3], [0, 4, 6, 2], [1, 3, 7, 5]]:
		var n := (p[f[2]] - p[f[0]]).cross(p[f[1]] - p[f[0]]).normalized()
		var long := (p[f[1]] - p[f[0]]).length() / span
		var wide := (p[f[3]] - p[f[0]]).length() / span
		var turned := wide > long  # the grain runs along the board (U)
		var uvs: Array[Vector2] = [Vector2.ZERO, Vector2(long, 0), Vector2(long, wide), Vector2(0, wide)]
		for k: int in [0, 1, 2, 0, 2, 3]:
			var w := uvs[k]
			st.set_color(c)
			st.set_normal(n)
			st.set_uv((Vector2(w.y, w.x) if turned else w) + shift)
			st.add_vertex(p[f[k]])


static func _beam(st: SurfaceTool, a: Vector3, b: Vector3, thick: float, colour: Color, rng: RandomNumberGenerator, layer := 8) -> void:
	var way := b - a
	var x := way.normalized()
	var z := x.cross(Vector3.UP if absf(x.y) < 0.95 else Vector3.RIGHT).normalized()
	_box(st, Transform3D(Basis(x, z.cross(x), z), (a + b) * 0.5), Vector3(way.length() + thick * 0.5, thick, thick), colour, layer, 1.2, rng, thick * 0.08)


static func _limb(st: SurfaceTool, from: Vector3, way: Vector3, long: float, thick: float, more: int, rng: RandomNumberGenerator) -> void:
	var sides: int = [3, 4, 5, 7, 7][mini(more, 4)] if thick < 0.16 else 7  # (a twig needs no round bark)
	var steps := 6 if more > 0 else 4
	var p := from
	var d := way.normalized()
	var ring: Array[Vector3] = []
	var normal_: Array[Vector3] = []
	var turn := rng.randf() * TAU
	var last := 0
	var skip := 2 if more < 4 and thick < 0.16 else 1  # (a branch is drawn from every second ring: nobody sees the bends between)
	for i in steps + 1:
		var t := float(i) / steps
		var r := thick * lerpf(1.0, 0.42 if more > 0 else 0.08, t) * (1.35 if i == 0 and more == 4 else 1.0)
		var a := d.cross(Vector3.RIGHT if absf(d.x) < 0.8 else Vector3.FORWARD).normalized()
		var b := d.cross(a)
		var fresh: Array[Vector3] = []
		var fresh_n: Array[Vector3] = []
		for k in sides:
			var w := TAU * k / sides
			var n := a * cos(w) + b * sin(w)
			fresh.append(p + n * r * (1.0 + 0.16 * sin(w * 3.0 + turn)))
			fresh_n.append(n)
		if i > 0:
			for k in sides if i % skip == 0 else 0:
				var j := (k + 1) % sides
				for v: Array in [[ring, normal_, k, 0], [fresh, fresh_n, k, 1], [fresh, fresh_n, j, 1], [ring, normal_, k, 0], [fresh, fresh_n, j, 1], [ring, normal_, j, 0]]:
					var n: Vector3 = v[1][v[2]]
					var c := Color(0.60, 0.60, 0.58).lerp(MOSSY, smoothstep(0.2, 0.9, n.y) * 0.6)
					c.a = 13.5 / 64.0
					st.set_color(c)
					st.set_normal(n)
					st.set_uv(Vector2((v[2] if v[2] >= k else sides) * thick * 6.0 / sides, (t - (1.0 - v[3]) * (i - last) / steps) * long) * 0.8)
					st.add_vertex(v[0][v[2]])
			if more > 0 and more < 4 and rng.randf() < 0.16:
				_rag(st, p, rng)
			if more > 0 and i >= (3 if more == 4 else 2) and rng.randf() < 0.85:
				var out := (a * rng.randf_range(-1, 1) + b * rng.randf_range(-1, 1)).normalized()
				_limb(st, p - d * r, (d * 0.55 + out + Vector3.UP * 0.22).normalized(), long * rng.randf_range(0.42, 0.66), r * 0.62, more - 1, rng)
		if i % skip == 0:
			ring = fresh
			normal_ = fresh_n
			last = i
		d = (d + Vector3(rng.randf_range(-1, 1), rng.randf_range(-0.5, 0.7), rng.randf_range(-1, 1)) * 0.24).normalized()
		p += d * long / steps


static func _rag(st: SurfaceTool, from: Vector3, rng: RandomNumberGenerator) -> void:
	for i in 3:
		var long := rng.randf_range(0.25, 0.75)
		var side := Vector3(0.7071, 0, -0.7071) * rng.randf_range(0.02, 0.045)
		var at := from + Vector3(rng.randf_range(-0.12, 0.12), 0, rng.randf_range(-0.12, 0.12))
		var end := at + Vector3(rng.randf_range(-0.06, 0.06), -long, rng.randf_range(-0.06, 0.06))
		var c := Color(0.62, 0.80, 0.50)
		c.a = 57.5 / 64.0
		for v: Vector3 in [at - side, at + side, end, at + side, at - side, end]:
			st.set_color(c)
			st.set_normal(Vector3(0.6, 0.5, 0.6))
			st.set_uv(Vector2(v.x, v.y))
			st.add_vertex(v)
