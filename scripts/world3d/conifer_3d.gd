class_name Conifer3D
extends RefCounted
## Pines: a trunk and whorls of flat branches that hang a little, each a picture of real twigs (assets/world3d/pieces/pine_branch.png).

const SHADER := preload("res://shaders/world3d/pine.gdshader")
static var _material: ShaderMaterial


static func material() -> ShaderMaterial:
	if _material == null:
		_material = ShaderMaterial.new()
		_material.shader = SHADER
		_material.set_shader_parameter("branch", load("res://assets/world3d/pieces/pine_branch.png"))
	return _material


## A tree `high` units high. The same dice give the same tree.
static func mesh(high: float, dice: int) -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = dice
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var thick := high * 0.017 + 0.03
	for i in 7:  # the trunk
		var a := TAU * i / 7.0
		var b := TAU * (i + 1) / 7.0
		var corner := func(w: float, y: float, r: float, u: float, open: float) -> void:
			st.set_color(Color(open, open, open, 0.0))
			st.set_normal(Vector3(cos(w), 0.0, sin(w)))
			st.set_uv(Vector2(u, y))
			st.set_uv2(Vector2.ZERO)
			st.add_vertex(Vector3(cos(w) * r, y, sin(w) * r))
		for q: Array in [[0.0, 0.12 * high, 1.5, 1.0, 0.75], [0.12 * high, high * 0.96, 1.0, 0.12, 0.5]]:
			corner.call(a, q[0], thick * q[2], i, 0.35)
			corner.call(b, q[1], thick * q[3], i + 1, q[4])
			corner.call(b, q[0], thick * q[2], i + 1, 0.35)
			corner.call(a, q[0], thick * q[2], i, 0.35)
			corner.call(a, q[1], thick * q[3], i, q[4])
			corner.call(b, q[1], thick * q[3], i + 1, q[4])
	var y := high * 0.13
	var turn := rng.randf() * TAU
	while y < high * 0.97:
		var t := (y - high * 0.13) / (high * 0.84)
		var long := high * 0.235 * pow(1.0 - t, 0.82) * minf(1.0, 0.72 + t * 3.0) + 0.10
		var many := maxi(4, roundi(lerpf(8.0, 4.0, t)))
		for i in many:
			var a := turn + TAU * (i + rng.randf_range(-0.22, 0.22)) / many
			_branch(st, rng, Vector3(0, y + rng.randf_range(-0.05, 0.05), 0), a, long * rng.randf_range(0.78, 1.12), lerpf(-0.38, 0.55, t) + rng.randf_range(-0.08, 0.08), t)
		turn += 2.4
		y += lerpf(0.30, 0.17, t) * (high / 6.0) + 0.02
	for i in 3:
		_branch(st, rng, Vector3(0, high * 0.93, 0), TAU * i / 3.0, high * 0.075, 1.25, 1.0)
	st.index()
	return st.commit()


## One branch: two lengths of a card with a fold along its middle.
static func _branch(st: SurfaceTool, rng: RandomNumberGenerator, from: Vector3, a: float, long: float, rise: float, t: float) -> void:
	var out := Vector3(cos(a), 0.0, sin(a))
	var side := Vector3(-sin(a), 0.0, cos(a))
	var half := long * 0.46
	var u0 := 0.5 * (rng.randi() & 1)
	var points: Array[Vector3] = []
	var opens: Array[float] = []
	for i in 3:
		var f := i * 0.5
		var mid := from + out * long * f * cos(rise) + Vector3.UP * (sin(rise) * long * f - long * 0.16 * f * f)
		for s: float in [-1.0, 0.0, 1.0]:
			points.append(mid + side * half * s - Vector3.UP * absf(s) * half * 0.30)
			opens.append(lerpf(0.30, 1.0, f) * lerpf(0.74, 0.86, t))
	for i in 2:
		for s in 2:
			var k := i * 3 + s
			for c: int in [k, k + 1, k + 4, k, k + 4, k + 3]:
				var o := opens[c]
				st.set_color(Color(o, o, o, 1.0))
				st.set_normal((out * 0.55 + Vector3.UP * 0.9 + side * (float(c % 3) - 1.0) * 0.35).normalized())
				st.set_uv(Vector2(u0 + 0.5 * (c / 3) * 0.5, (c % 3) * 0.5))
				st.set_uv2(Vector2((c / 3) * 0.5 * long, 0.0))
				st.add_vertex(points[c])
