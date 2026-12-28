class_name Fx3D
extends RefCounted
## Things that move, cheaply: every kind is one quad or one MultiMesh, moved by its shader (docs/plans/world_rebuild/GUIDE.md 6.1,
## rule 7). make() gives a node to put at the place of a set's `fx` entry; shine() passes on how strongly its fire burns.

const FACE := Vector3(0.0, 45.0, 0.0)  # upright and turned to the camera, which never turns
const KINDS := ["flame", "fire", "candle", "embers", "hearth_smoke", "chimney_smoke", "dust", "shaft", "steam", "sparks", "moths"]

const SMALL := 0.1  # a "flame" below this is a candle's
const WIDE := 0.33  # and below this a torch's
const CANDLE := Vector2(0.062, 0.15)

static var _mats := {}
static var _quad: QuadMesh
static var _tall: QuadMesh
static var _ribbon: ArrayMesh
static var _fires := {}  # how far the front sheet stands before the middle -> mesh
static var _randoms := {}


## `size`: how wide the thing is, in units (chimney smoke: half as wide as its pot). The node is already turned for the camera; add it to something that is not swapped.
static func make(kind: String, at: Vector3, size := 1.0) -> Node3D:
	var gi: GeometryInstance3D
	match kind:
		"flame":  # any fire without a basket round its foot: the size says what it is
			if size < SMALL:
				gi = _single(CANDLE * (size / 0.07), candle())
			elif size < WIDE:
				gi = _open(0.10, {"torch": true, "bare": true, "bed": 0.13}, Vector3.ONE * size * 2.0)
			else:  # logs in a hearth or a campfire: broader than high
				gi = _open(0.21, {"bare": true}, Vector3(2.5, 2.0, 2.0) * size)
		"fire":  # in the basket of a brazier
			gi = _open(0.21, {}, Vector3.ONE * size)
		"candle":
			gi = _single(CANDLE * size, candle())
		"embers":
			gi = _many(24, _material("fx_points", {"way": 0, "room": Vector3(0.5, 1.5, 0.5), "life": 2.4, "dot_size": 0.030}))
		"sparks":
			gi = _many(16, _material("fx_points", {"way": 1, "room": Vector3(0.9, 0.9, 0.9), "life": 0.7, "dot_size": 0.035}))
		"dust":
			gi = _many(60, _material("fx_points", {"way": 2, "room": Vector3(3.0, 2.6, 3.0), "dot_size": 0.016, "tone": Color(1.0, 0.82, 0.55)}))
		"moths":
			gi = _many(4, _material("fx_points", {"way": 3, "room": Vector3(0.35, 0.3, 0.35), "dot_size": 0.045, "tone": Color(0.9, 0.78, 0.55)}))
		"hearth_smoke":
			gi = _many(3, _material("fx_smoke", {"rise": 1.1, "life": 3.4, "small": 0.18, "big": 0.55, "thick": 0.12, "wind": Vector2.ZERO}))
		"steam":
			gi = _many(3, _material("fx_smoke", {"rise": 0.8, "life": 2.6, "small": 0.10, "big": 0.45, "thick": 0.14, "wind": Vector2(0.05, 0.0), "tone": Vector3(0.9, 0.9, 0.9)}))
		"chimney_smoke":
			gi = MeshInstance3D.new()
			(gi as MeshInstance3D).mesh = _strip()
			gi.material_override = _material("fx_plume", {})
			gi.material_override.set_shader_parameter("noise", load("res://assets/world3d/fx/smoke_noise.png"))
			gi.set_instance_shader_parameter("pot", clampf(size, 0.07, 0.16))
			gi.set_instance_shader_parameter("phase", fposmod(at.x * 0.37 + at.z * 0.73 + randf(), 1.0))
		"shaft":
			gi = _single(Vector2(1.0, 2.6) * size, _material("fx_shaft", {}))
		_:
			push_error("no effect called " + kind)
			gi = MeshInstance3D.new()
	gi.position = at
	if kind in ["flame", "fire", "candle", "shaft"]:
		gi.rotation_degrees = FACE
		gi.set_instance_shader_parameter("phase", fposmod(at.x * 3.1 + at.z * 1.7, 1.0))
	gi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	gi.set_meta("kind", kind)
	return gi


## Lays an open fire along its hearth: `way` is the direction of the back wall on the ground (none: as round as a campfire).
static func along(node: Node3D, way: Vector3) -> void:
	if String(node.get_meta("kind", "")) == "flame" and way.length() > 0.1:
		way = way.normalized()
		var lie := Vector2(way.x - way.z, way.x + way.z) * 0.70710678  # across the picture, towards the camera
		(node as GeometryInstance3D).set_instance_shader_parameter("lie", lie if lie.x >= 0.0 else -lie)


## The lowest quality step draws its smoke with half the looks into the picture.
static func plain(on: bool) -> void:
	_material("fx_plume", {}).set_shader_parameter("simple", on)


## An open fire: the body of its flames, and before it a see-through sheet of low ones at the front of the coals (fx_fire.gdshader); one draw.
## `sheet`: how far the front one stands before the middle, in units.
static func _hearth(sheet: float) -> ArrayMesh:
	if not _fires.has(sheet):
		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		for front in 2:  # (the far one first: they are drawn in this order)
			st.set_color(Color(front, 0.0, 0.0))
			for c: Vector2 in [Vector2(0, 0), Vector2(0, 1), Vector2(1, 1), Vector2(0, 0), Vector2(1, 1), Vector2(1, 0)]:
				st.set_uv(Vector2(c.x, 1.0 - c.y))
				st.add_vertex(Vector3(c.x - 0.5, c.y * 1.5, front * sheet))
		_fires[sheet] = st.commit()
	return _fires[sheet]


static func _open(sheet: float, set_: Dictionary, size: Vector3) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = _hearth(sheet)
	mi.scale = size
	mi.material_override = _material("fx_fire", set_)
	return mi


## A candle's or a lantern's flame, for one quad or for a MultiMesh of them.
static func candle() -> ShaderMaterial:
	return _material("fx_candle", {})


## A ribbon of 2 x 26 triangles, upwards; its shader gives it its shape.
static func _strip() -> ArrayMesh:
	const ROWS := 26
	if _ribbon == null:
		var a := []
		a.resize(Mesh.ARRAY_MAX)
		var v := PackedVector3Array()
		var uv := PackedVector2Array()
		var idx := PackedInt32Array()
		for i in ROWS + 1:
			var h := pow(float(i) / ROWS, 1.3)  # (closer together at the pot, where it bends and widens most)
			for x in 2:
				v.append(Vector3(x - 0.5, h, 0.0))
				uv.append(Vector2(x, h))
			if i > 0:
				idx.append_array([i * 2 - 2, i * 2 - 1, i * 2, i * 2 - 1, i * 2 + 1, i * 2])
		a[Mesh.ARRAY_VERTEX] = v
		a[Mesh.ARRAY_TEX_UV] = uv
		a[Mesh.ARRAY_INDEX] = idx
		_ribbon = ArrayMesh.new()
		_ribbon.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
		_ribbon.custom_aabb = AABB(Vector3(-4, -1, -4), Vector3(8, 9, 8))
	return _ribbon


## power: 1 = as made; flames and embers follow the flicker of their fire.
static func shine(node: Node3D, power: float) -> void:
	node.visible = power > 0.02
	if String(node.get_meta("kind", "")) in ["flame", "fire", "candle", "embers", "sparks", "moths", "dust", "chimney_smoke"]:
		(node as GeometryInstance3D).set_instance_shader_parameter("power", power)


static func _single(size: Vector2, m: ShaderMaterial) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var q := QuadMesh.new()
	q.size = size
	q.center_offset = Vector3(0.0, size.y / 2.0, 0.0)
	mi.mesh = q
	mi.material_override = m
	return mi


static func _many(n: int, m: ShaderMaterial) -> MultiMeshInstance3D:
	if not _randoms.has(n):
		if _quad == null:
			_quad = QuadMesh.new()
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_custom_data = true
		mm.mesh = _quad
		mm.instance_count = n
		var rng := RandomNumberGenerator.new()
		rng.seed = n
		for i in n:
			mm.set_instance_transform(i, Transform3D.IDENTITY)
			mm.set_instance_custom_data(i, Color((i + rng.randf() * 0.5) / n, rng.randf(), rng.randf(), rng.randf()))
		mm.custom_aabb = AABB(Vector3(-4, -1, -4), Vector3(8, 9, 8))
		_randoms[n] = mm
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = _randoms[n]
	mi.material_override = m
	return mi


static func _material(shader: String, set_: Dictionary) -> ShaderMaterial:
	var key := shader + str(set_)
	if not _mats.has(key):
		var m := ShaderMaterial.new()
		m.shader = load("res://shaders/world3d/%s.gdshader" % shader)
		for k: String in set_:
			m.set_shader_parameter(k, set_[k])
		_mats[key] = m
	return _mats[key]
