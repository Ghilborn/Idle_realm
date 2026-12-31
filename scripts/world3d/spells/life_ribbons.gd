extends SpellShow
## Heal, and Cure in orange: ribbons of light like silk wind up round the caster from his feet over his head, close there and let go a shower of
## small stars. Goes with him.

var _hung: Array[GeometryInstance3D] = []


func plan() -> void:
	life = 2.1


func begin() -> void:
	var n := put(_ribbons(), "life_ribbon", 0)
	n.custom_aabb = AABB(Vector3(-2, -1, -2), Vector3(4, 5, 4))
	var m := SpellMotes.new(number)
	var some := 1.0 if full else 0.6
	m.add(SpellMotes.LIGHT, Vector3.UP * 0.9, Vector3.ZERO, 0.0, 1.5, 3.4, {"much": 0.18})
	m.add(SpellMotes.LIGHT, Vector3.UP * 0.25, Vector3.UP * 1.6, 0.05, 1.0, 1.7, {"much": 0.18})
	m.add(SpellMotes.LIGHT, Vector3.UP * 2.05, Vector3.ZERO, 0.85, 0.5, 2.4, {"much": 0.8})
	for i in int(54 * some):  # little stars go up with the ribbons
		var a := m.any(0.0, TAU)
		var r := m.any(0.35, 0.85)
		var kind := SpellMotes.GLINT if i % 3 else SpellMotes.SPARK
		m.add(kind, Vector3(cos(a) * r, m.any(0.0, 1.3), sin(a) * r), Vector3(-sin(a), 0, cos(a)) * m.any(0.6, 1.5) + Vector3.UP * m.any(0.5, 1.4), m.any(0.0, 1.0), m.any(0.6, 1.1), m.any(0.14, 0.34) if i % 3 else m.any(0.035, 0.065), {"drag": 0.8, "much": 1.0})
	for i in int(44 * some):  # and rain from over his head
		var a := m.any(0.0, TAU)
		m.add(SpellMotes.GLINT if i % 2 else SpellMotes.SPARK, Vector3.UP * 2.05, Vector3(cos(a) * m.any(0.6, 2.4), m.any(0.4, 2.2), sin(a) * m.any(0.6, 2.4)), 0.92 + m.any(0.0, 0.12), m.any(0.6, 1.1), (m.any(0.05, 0.16) if m.dice.randf() < 0.7 else m.any(0.24, 0.42)) if i % 2 else m.any(0.03, 0.07), {"drag": 2.0, "rise": -3.2, "stretch": 0.0 if i % 2 else 0.25})
	m.add(SpellMotes.LIGHT, Vector3.UP * 1.15, Vector3.ZERO, 0.55, 0.9, 1.0, {"grow": 1.5, "much": 0.25})  # his heart lights up
	if bool(look.get("cleans", false)):  # Cure: the poison is driven out of him and burns away
		for i in int(46 * some):  # as the light comes past, poison is thrown out of him in thin wisps and drops, and burns off
			var a := TAU * (i * 0.618 + m.any(0.0, 0.1))
			var y := 0.25 + 1.5 * i / (46.0 * some)
			var t := 0.12 + y * 0.42 + m.any(0.0, 0.08)
			var out := Vector3(cos(a), 0, sin(a))
			var way := out * m.any(2.6, 4.6) + Vector3(-out.z, 0, out.x) * 1.2 + Vector3.UP * m.any(0.2, 1.4)
			m.add(SpellMotes.PUFF, out * 0.30 + Vector3.UP * y, way, t, m.any(0.40, 0.70), m.any(0.22, 0.40), {"grow": 2.4, "drag": 3.2, "rise": 1.0, "turn": m.any(-2.0, 2.0), "much": m.any(0.40, 0.70), "tint": Color(0.30, 1.45, 0.20) if i % 3 else Color(0.14, 0.80, 0.18)})
			for k in 2:
				m.add(SpellMotes.SPARK, out * 0.35 + Vector3.UP * (y + m.any(-0.1, 0.1)), way * m.any(0.8, 1.4), t, m.any(0.30, 0.60), m.any(0.045, 0.085), {"drag": 2.6, "rise": -2.5, "stretch": 0.30, "tint": Color(0.10, 1.2, 0.35)})
			m.add(SpellMotes.SPARK, out * m.any(1.1, 1.5) + Vector3.UP * (y + 0.35), out * 0.6 + Vector3.UP * m.any(0.6, 1.8), t + 0.34, m.any(0.3, 0.6), m.any(0.045, 0.08), {"drag": 1.6, "rise": 1.0, "stretch": 0.3})
	for i in int(9 * some):  # a soft breath at his feet
		var a := TAU * i / (9.0 * some)
		m.add(SpellMotes.PUFF, Vector3(cos(a) * 0.4, 0.2, sin(a) * 0.4), Vector3(-sin(a), 0.5, cos(a)) * 0.9, m.any(0.0, 0.25), m.any(0.8, 1.2), m.any(0.5, 0.8), {"grow": 1.8, "drag": 1.2, "much": 0.30})
	var motes := put_motes(m, -1)
	motes.custom_aabb = AABB(Vector3.ONE * -4.0, Vector3.ONE * 8.0)
	motes.set_instance_shader_parameter("floor_y", -1000.0)
	_hung = [n, motes]
	show(1.0)


func show(delta: float) -> void:
	var feet: Variant = (opts["follow"] as Callable).call() if opts.has("follow") else from
	if feet is Vector3:
		to = feet if to.distance_to(feet) > 2.0 else to.lerp(feet, 1.0 - exp(-9.0 * delta))
	for n in _hung:
		n.position = to - root.position
	var c := Color(String(look.get("light", "6ef08a")))
	var glow := smoothstep(0.0, 0.25, age) * (1.0 - smoothstep(1.1, 1.9, age))
	lamp(0, to + Vector3.UP * lerpf(0.4, 2.0, clampf(age, 0.0, 1.0)), c, (2.2 * glow + 1.9 * exp(-pow((age - 0.98) / 0.13, 2.0))) * float(look.get("lamp", 1.0)), 6.0, 1.5)


## The streams in one mesh: four broad ones and four thin ones between them.
static func _ribbons() -> ArrayMesh:
	if _meshes.has("ribbons"):
		return _meshes["ribbons"]
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for k in 8:
		for i in 44:
			for c: Array in [[0, 0], [1, 0], [1, 1], [0, 0], [1, 1], [0, 1]]:
				st.set_color(Color(k / 4.0 if k < 4 else (k - 3.6) / 4.0, [0.30, 0.17, 0.24, 0.13][k] if k < 4 else 0.06, 0))
				st.set_uv(Vector2((i + c[0]) / 44.0, c[1]))
				st.add_vertex(Vector3.ZERO)
	st.index()
	_meshes["ribbons"] = st.commit()
	return _meshes["ribbons"]
