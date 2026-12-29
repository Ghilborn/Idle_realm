class_name FountainWater
extends RefCounted
## The water of st_fountain (tools/world3d/fine/things.py: fountain): the basin's face, those of the two bowls, and what falls from one to the next.
## All in one mesh and one draw; shaders/world3d/fountain.gdshader moves it.

const POOLS := [[0.0, 0.27, 1.475, 0.545, 5], [0.25, 0.11, 0.735, 1.446, 4], [0.5, 0.075, 0.335, 1.918, 3]]  # what, from, to, height, rings
const FALLS := [[0.832, 1.488, 0.13, 0.943, 0.0, 12, 72], [0.362, 1.932, 0.085, 0.486, 0.0, 0, 40], [0.012, 2.262, 0.205, 0.980, 0.653, 0, 20]]  # radius, height, how far out, how far down, first up by, lobes, sides

static var _mesh: ArrayMesh
static var _paint: ShaderMaterial


static func node() -> MeshInstance3D:
	var it := MeshInstance3D.new()
	it.name = "Water"
	it.mesh = mesh()
	if _paint == null:
		_paint = ShaderMaterial.new()
		_paint.shader = preload("res://shaders/world3d/fountain.gdshader")
	it.material_override = _paint
	it.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return it


## How strongly the lamps under the rims burn (PieceLayer.step).
static func light(power: float) -> void:
	if _paint != null:
		_paint.set_shader_parameter("lit", power)


static func mesh() -> ArrayMesh:
	if _mesh != null:
		return _mesh
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var base := 0
	for p: Array in POOLS:
		for i: int in p[4] + 1:
			var r := lerpf(p[1], p[2], float(i) / float(p[4]))
			for k in 33:
				var a := k * TAU / 32
				st.set_color(Color(p[0], 0.0, 0.0))
				st.set_uv(Vector2(k / 32.0, r))
				st.set_normal(Vector3.UP)
				st.add_vertex(Vector3(r * cos(a), p[3], r * sin(a)))
		base = _weave(st, base, p[4], 32)
	for f: Array in FALLS:
		for i in 9:
			var u := i / 8.0
			var r: float = f[0] + f[2] * u
			var y: float = f[1] + f[4] * u - f[3] * u * u
			for k: int in f[6] + 1:
				var a: float = k * TAU / float(f[6])
				st.set_color(Color(1.0, f[5] / 255.0, 0.0))
				st.set_uv(Vector2(float(k) / f[6], u))
				st.set_normal(Vector3(cos(a), 0.3, sin(a)))
				st.add_vertex(Vector3(r * cos(a), y, r * sin(a)))
		base = _weave(st, base, 8, f[6])
	var g: Array = FALLS[0]
	for k: int in g[5]:
		var a: float = (k + 0.5) * TAU / float(g[5])
		for i in 9:
			var u := i / 8.0
			for s: float in [-1.0, 1.0]:
				var r: float = g[0] + g[2] * u + s * 0.09
				st.set_color(Color(1.0, g[5] / 255.0, 1.0))
				st.set_uv(Vector2((k + 0.5 + s * 0.215) / float(g[5]), u))
				st.set_normal(Vector3(-sin(a), 0.3, cos(a)))
				st.add_vertex(Vector3(r * cos(a), g[1] - g[3] * u * u, r * sin(a)))
		for i in 8:
			for n: int in [0, 1, 2, 1, 3, 2]:
				st.add_index(base + i * 2 + n)
		base += 18
	_mesh = st.commit()
	return _mesh


static func _weave(st: SurfaceTool, base: int, rows: int, sides: int) -> int:
	for i in rows:
		for k in sides:
			var q := base + i * (sides + 1) + k
			for n: int in [q, q + 1, q + sides + 1, q + 1, q + sides + 2, q + sides + 1]:
				st.add_index(n)
	return base + (rows + 1) * (sides + 1)
