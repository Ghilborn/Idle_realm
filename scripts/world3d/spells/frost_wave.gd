extends SpellShow
## Frost Wave: a breaker of ice rolls from the caster over the ground. Behind it the ground is frozen and crystals stand up out of it; they
## stay as long as the ice slows, then all of it melts.

const START := 0.12
var reach := 7.0
var wide := 3.0
var speed := 9.0
var ice := 4.0
var way := Vector3.FORWARD
var side := Vector3.RIGHT


func plan() -> void:
	reach = float(opts.get("reach", reach))
	wide = float(opts.get("wide", wide))
	speed = float(opts.get("speed", speed))
	ice = float(opts.get("ice", ice))
	way = Vector3(to.x - from.x, 0, to.z - from.z).normalized()
	if way == Vector3.ZERO:
		way = Vector3(0.7071, 0, 0.7071)
	side = Vector3(-way.z, 0, way.x)
	life = START + reach / speed + ice + 0.9


func at(along: float, across: float, up := 0.0) -> Vector3:
	var p := from + way * along + side * across
	return Vector3(p.x, fx._ground_y(p.x, p.z) + up, p.z)


## Half as wide as the tongue of ice is, `a` units from the caster (ice_ground.gdshader has the same).
func _breadth(a: float) -> float:
	var u := clampf(a / (reach + 0.4), -0.2, 1.2)
	return wide * 0.5 * (0.30 + 0.85 * smoothstep(-0.05, 0.55, u)) * sqrt(maxf(1.0 - pow(maxf(u - 0.62, 0.0) / 0.42, 2.0), 0.0))


func begin() -> void:
	var end := START + reach / speed + ice
	var about := {"reach": reach, "wide": wide, "speed": speed, "start": START, "melts": end, "way": way, "side": side, "tallest": 1.75}
	put(on_ground(26, 11, func(u: float, v: float) -> Vector3: return at(u * (reach + 2.4) - 0.6, (v - 0.5) * (wide + 2.6))), "ice_ground", -6, about)
	var crest := put(grid(64, 22), "ice_crest", -2, about)
	crest.position = from
	var spikes := MultiMeshInstance3D.new()
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = SpellShow.crystal()
	var m := SpellMotes.new(number)
	var put_at: Array = []
	for i in int(reach * 2.5):  # along both rims, tall ones in groups
		for s: float in [-1.0, 1.0]:
			var a := (i + m.any(0.0, 1.0)) / 2.7 + 0.5
			var tall := (0.32 + 0.62 * pow(absf(sin(a * 1.9 + s + number % 7)), 2.0)) * m.any(0.7, 1.15) * smoothstep(0.0, 1.6, a)
			put_at.append([a, s * (_breadth(a) + m.any(-0.55, 0.10)) - 0.21 * sin(a * 0.9 + 1.0), tall, s])
	for i in int(reach * 1.8):  # low ones on the ice
		var a := m.any(0.8, reach)
		put_at.append([a, m.any(-0.8, 0.8) * _breadth(a), m.any(0.12, 0.34), 0.0])
	for i in 9:  # and a wall of them where it breaks
		put_at.append([reach + m.any(-0.2, 0.3) - 1.7 * pow((i - 4.0) / 4.0, 2.0), (i - 4.0) / 9.0 * wide + m.any(-0.12, 0.12), m.any(0.35, 1.15), 0.0])
	var riders := int(wide * 5.0) + 16
	mm.instance_count = put_at.size() + riders
	for i in riders:  # and jagged ice along the lip of the wave and at its foot, as fast as the wave
		var low_ := i >= riders - 16
		var x := (i + m.any(0.1, 0.9)) / (riders - 16.0) * 2.0 - 1.0 if not low_ else (i - riders + 16 + m.any(0.1, 0.9)) / 8.0 - 1.0
		var h := 1.62 * pow(1.0 - 0.98 * x * x, 0.85)
		var tall := m.any(0.26, 0.58) * (0.45 + 0.45 * h) if not low_ else m.any(0.20, 0.42)
		var tip := way * m.any(0.9, 1.5) + side * (x * 0.5 + m.any(-0.35, 0.35)) + Vector3.UP * (m.any(-0.35, 0.55) if not low_ else m.any(0.4, 1.3))
		var turn := Basis(Vector3.UP.cross(tip).normalized(), Vector3.UP.angle_to(tip)) * Basis(Vector3.UP, m.any(0.0, TAU))
		var thick := tall * m.any(0.14, 0.20)
		var where := from + way * ((m.any(0.25, 0.60) if not low_ else m.any(0.55, 0.85)) - x * x * 1.75) + side * x * wide * 0.56 + Vector3.UP * h * (m.any(0.72, 0.95) if not low_ else 0.0) + (Vector3.UP * 0.02 if low_ else Vector3.ZERO)
		mm.set_instance_transform(put_at.size() + i, Transform3D(turn.scaled_local(Vector3(thick, tall, thick)), where))
		mm.set_instance_custom_data(put_at.size() + i, Color(-1.0 - START, m.dice.randf(), START + reach / speed + m.any(-0.02, 0.10), speed))
	for i in put_at.size():
		var c: Array = put_at[i]
		var lean := Basis(Vector3.UP, m.any(0.0, TAU))
		var tilt := (way * m.any(0.15, 0.55) + side * float(c[3]) * m.any(0.1, 0.6)).cross(Vector3.UP) * -1.0
		lean = Basis(tilt.normalized(), tilt.length()) * lean
		var thick := float(c[2]) * m.any(0.17, 0.25) + 0.045
		mm.set_instance_transform(i, Transform3D(lean.scaled_local(Vector3(thick, float(c[2]), thick)), at(c[0], c[1], -0.04)))
		mm.set_instance_custom_data(i, Color(START + maxf(0.0, float(c[0]) + 0.15) / speed, m.dice.randf(), end + m.any(-0.5, 0.35), float(c[2])))
	mm.custom_aabb = AABB(from - Vector3(12, 4, 12), Vector3(24, 10, 24))
	spikes.multimesh = mm
	spikes.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	spikes.material_override = paint("ice_crystal", look.merged({"way": way}), -3, false)
	root.add_child(spikes)
	_timed.append(spikes)
	var some := 1.0 if full else 0.5
	m.add(SpellMotes.LIGHT, hand, way * 1.5, 0.0, 0.3, 1.8)
	for i in int(26 * some):  # snow that blows off the crest
		var a := m.any(0.8, reach)
		m.add(SpellMotes.PUFF, at(a, m.any(-0.36, 0.36) * wide, m.any(0.7, 1.35)), way * m.any(1.5, 5.0) + Vector3.UP * m.any(0.3, 1.3) + side * m.any(-0.6, 0.6), START + a / speed + m.any(-0.02, 0.06), m.any(0.35, 0.7), m.any(0.24, 0.46), {"grow": 2.1, "drag": 2.0, "turn": m.any(-0.8, 0.8), "much": 0.26})
	for i in int(12 * some):  # where it breaks at the end
		m.add(SpellMotes.PUFF, at(reach, m.any(-0.5, 0.5) * wide, m.any(0.2, 0.9)), way * m.any(1.0, 3.5) + Vector3.UP * m.any(0.6, 2.0) + side * m.any(-1.6, 1.6), START + reach / speed, m.any(0.9, 1.5), m.any(0.7, 1.1), {"grow": 1.9, "drag": 2.4, "much": 0.5, "tint": Color(1.2, 1.25, 1.35)})
	for i in int(110 * some):  # spray thrown ahead off its lip
		var t := m.any(0.03, reach / speed * 0.97)
		var x := m.any(-0.95, 0.95)
		var h := 1.62 * pow(1.0 - 0.95 * x * x, 0.85)
		var lip := at(t * speed + 0.75 - x * x * 1.6, x * wide * 0.56, h * m.any(0.72, 1.0))
		if i % 4 == 0:
			m.add(SpellMotes.PUFF, lip, way * speed * m.any(1.05, 1.55) + Vector3.UP * m.any(-0.3, 1.8) + side * m.any(-0.7, 0.7), START + t, m.any(0.20, 0.38), m.any(0.14, 0.30), {"grow": 2.6, "drag": 2.0, "rise": -3.0, "turn": m.any(-2.0, 2.0), "much": 0.60, "tint": Color(1.35, 1.35, 1.4)})
		else:
			m.add(SpellMotes.SPARK, lip, way * speed * m.any(1.1, 1.6) + Vector3.UP * m.any(0.5, 3.0) + side * m.any(-1.6, 1.6), START + t, m.any(0.35, 0.65), m.any(0.03, 0.06), {"rise": -10.0, "stretch": 0.12})
	for i in int(58 * some):  # it churns at its foot
		var a := m.any(0.1, reach)
		m.add(SpellMotes.PUFF, at(a + 0.55, m.any(-0.50, 0.50) * wide, m.any(0.05, 0.26)), way * m.any(6.0, 9.5) + Vector3.UP * m.any(0.2, 1.1), START + a / speed, m.any(0.22, 0.38), m.any(0.18, 0.36), {"grow": 2.6, "drag": 2.0, "turn": m.any(-2.0, 2.0), "much": 0.62, "tint": Color(1.35, 1.35, 1.4)})
	for i in int(36 * some):  # chips of ice
		var a := m.any(0.3, reach)
		m.add(SpellMotes.SHARD, at(a, m.any(-0.5, 0.5) * wide, m.any(0.5, 1.3)), way * m.any(2.0, 7.0) + Vector3.UP * m.any(0.8, 4.0) + side * m.any(-1.8, 1.8), START + a / speed, m.any(0.5, 1.1), m.any(0.08, 0.2), {"drag": 0.6, "rise": -9.0, "turn": m.any(-14.0, 14.0)})
	for i in int(34 * some):  # it glitters over the ice
		var a := m.any(0.4, reach)
		m.add(SpellMotes.GLINT, at(a, m.any(-0.5, 0.5) * wide, m.any(0.05, 0.9)), Vector3(0, m.any(-0.05, 0.12), 0), START + a / speed + m.any(0.05, ice * 0.8), m.any(0.6, 1.3), m.any(0.14, 0.34))
	for i in int(8 * some):  # cold breath over it while it lasts
		var a := m.any(0.8, reach)
		m.add(SpellMotes.PUFF, at(a, m.any(-0.4, 0.4) * wide, 0.22), side * m.any(-0.25, 0.25) + way * 0.2, 0.9 + m.any(0.0, ice - 1.4), m.any(1.6, 2.2), m.any(0.9, 1.3), {"grow": 1.7, "much": 0.22, "turn": m.any(-0.2, 0.2)})
	put_motes(m, -1)


func show(_delta: float) -> void:
	var c := Color(String(look.get("light", "5fb8ff")))
	var gone := clampf((age - START) * speed, 0.0, reach)
	var rolls := smoothstep(0.0, 0.14, age) * (1.0 - smoothstep(START + reach / speed + 0.05, START + reach / speed + 0.5, age))
	lamp(0, at(gone, 0.0, 1.0), c, 3.4 * rolls, 6.2, 1.8)
	var lies := smoothstep(0.3, 0.9, age) * (1.0 - smoothstep(life - 1.3, life - 0.3, age))
	lamp(1, at(reach * 0.30, 0.0, 0.5), c, 0.85 * lies, 4.2, 1.8)
	lamp(2, at(reach * 0.75, 0.0, 0.5), c, 0.95 * lies, 4.4, 1.8)
