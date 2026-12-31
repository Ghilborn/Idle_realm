extends SpellShow
## Frost Nova: splinters of ice grow out of the air in a ring round the caster, hang there for a breath and shoot outwards; where they end
## they burst. They leave a thin rime on the ground for as long as the foes are slowed.

const START := 0.0
const HOVER := 0.20  # seconds they hang round him
var reach := 4.0
var speed := 12.0
var ice := 1.9


func plan() -> void:
	reach = float(opts.get("reach", reach))
	ice = float(opts.get("ice", ice))
	speed = 8.0 + reach
	life = HOVER + reach / speed + ice + 0.9


func at(a: float, r: float, up := 0.0) -> Vector3:
	var p := from + Vector3(cos(a), 0, sin(a)) * r
	return Vector3(p.x, fx._ground_y(p.x, p.z) + up, p.z)


func begin() -> void:
	var some := 1.0 if full else 0.6
	var m := SpellMotes.new(number)
	var ends := HOVER + (reach - 0.7) / speed
	var wide := (reach + 1.1) * 2.0
	put(on_ground(12, 12, func(u: float, v: float) -> Vector3: return from + Vector3(u - 0.5, 0, v - 0.5) * wide), "ice_ground", -6, {"ring": 1.0, "thin": 1.0, "reach": reach - 0.3, "speed": speed, "start": HOVER, "melts": ends + ice, "middle": from})
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = SpellShow.crystal()
	var big := 22
	var small := int(34 * some)
	mm.instance_count = big + small
	for i in big + small:
		var large := i < big
		var a := TAU * (i + m.any(-0.22, 0.22)) / big if large else m.any(0.0, TAU)
		var out := Vector3(cos(a), 0, sin(a))
		var tall := m.any(0.85, 1.30) if large else m.any(0.28, 0.55)
		var tip := (out + Vector3.UP * m.any(-0.06, 0.16)).normalized()
		var turn := Basis(Vector3.UP.cross(tip).normalized(), Vector3.UP.angle_to(tip)) * Basis(Vector3.UP, m.any(0.0, TAU))
		var thick := tall * (m.any(0.13, 0.18) if large else m.any(0.12, 0.18))
		var up := m.any(0.72, 1.02) if large else m.any(0.35, 1.35)
		var r := m.any(0.55, 0.70) if large else m.any(0.5, 0.9)
		var fast := speed * (m.any(0.96, 1.04) if large else m.any(0.72, 1.0))
		var stops := ends + (m.any(-0.02, 0.03) if large else m.any(-0.05, 0.05))
		mm.set_instance_transform(i, Transform3D(turn.scaled_local(Vector3(thick, tall, thick)), from + out * r + Vector3.UP * up))
		mm.set_instance_custom_data(i, Color(-1.0 - (m.any(0.0, 0.05) if large else m.any(0.0, 0.10)), m.dice.randf(), stops, fast))
		# a tail of mist and glitter behind it, and it bursts
		if large:
			var y := up
			for k in 4 if full else 2:
				var way := (k + m.any(0.0, 0.8)) / 4.0
				var p := from + out * (r + way * (reach - 0.9)) + Vector3.UP * y
				m.add(SpellMotes.PUFF, p, out * m.any(0.8, 2.2) + Vector3.UP * m.any(-0.1, 0.3), HOVER + way * (reach - 0.7) / speed + 0.02, m.any(0.35, 0.65), m.any(0.16, 0.28), {"grow": 1.8, "drag": 3.0, "turn": m.any(-1.0, 1.0), "much": 0.30, "tint": Color(1.2, 1.2, 1.25)})
				m.add(SpellMotes.SPARK, p, out * speed * 0.35 + m.ball(0.5), HOVER + way * (reach - 0.7) / speed, m.any(0.25, 0.5), m.any(0.03, 0.05), {"drag": 2.0, "stretch": 0.5})
			var there := from + out * (r + tall + reach - 0.9) + Vector3.UP * y
			for k in 11 if full else 5:  # it shatters along its length
				m.add(SpellMotes.SHARD, there - out * tall * m.any(0.0, 0.9), out * m.any(1.0, 5.5) + m.ball(1.8) + Vector3.UP * m.any(0.3, 2.2), stops - 0.03 + m.any(0.0, 0.04), m.any(0.4, 0.85), m.any(0.09, 0.26) if k % 3 else m.any(0.24, 0.38), {"drag": 0.8, "rise": -8.0, "turn": m.any(-14.0, 14.0)})
			m.add(SpellMotes.GLINT, there, Vector3.ZERO, stops, 0.28, m.any(0.7, 1.1), {"grow": 0.5})
			m.add(SpellMotes.PUFF, there, out * 1.2 + Vector3.UP * 0.2, stops + 0.02, m.any(0.35, 0.6), m.any(0.30, 0.45), {"grow": 1.7, "drag": 3.0, "much": 0.26, "tint": Color(1.2, 1.2, 1.25)})
	mm.custom_aabb = AABB(from - Vector3(9, 3, 9), Vector3(18, 8, 18))
	var ring := MultiMeshInstance3D.new()
	ring.multimesh = mm
	ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	ring.material_override = paint("ice_crystal", look.merged({"ring": 1.0, "hover": HOVER}), -3, false)
	ring.set_instance_shader_parameter("at_middle", from)
	root.add_child(ring)
	_timed.append(ring)
	m.add(SpellMotes.LIGHT, from + Vector3.UP * 0.9, Vector3.ZERO, 0.0, 0.42, 3.2, {"much": 0.8})
	for i in int(30 * some):  # snow is drawn in as they grow
		var a := m.any(0.0, TAU)
		var out := Vector3(cos(a), m.any(-0.3, 0.3), sin(a))
		m.add(SpellMotes.GLINT if i % 3 == 0 else SpellMotes.SPARK, from + Vector3(cos(a) * 0.7, m.any(0.6, 1.1), sin(a) * 0.7), out * m.any(0.6, 1.3), m.any(0.0, 0.06), m.any(0.12, 0.20), m.any(0.12, 0.22) if i % 3 == 0 else m.any(0.03, 0.06), {"drag": -1.6, "rise": 1.0, "stretch": 0.0 if i % 3 == 0 else 0.3})
	for i in int(30 * some):  # the rime glitters
		var a := m.any(0.0, TAU)
		m.add(SpellMotes.GLINT, at(a, m.any(0.5, reach), m.any(0.05, 0.5)), Vector3(0, m.any(0.0, 0.2), 0), 0.5 + m.any(0.0, ice), m.any(0.5, 1.0), m.any(0.12, 0.26))
	put_motes(m, -1)


func show(_delta: float) -> void:
	var c := Color(String(look.get("light", "5fb8ff")))
	var gone := clampf((age - HOVER) * speed, 0.0, reach)
	var after := maxf(age - HOVER - reach / speed, 0.0)
	lamp(0, from + Vector3.UP * 0.9, c, 3.6 * smoothstep(0.0, HOVER, age) * exp(-after * 3.5) + 0.5 * smoothstep(0.3, 0.6, age) * (1.0 - smoothstep(life - 1.2, life - 0.3, age)), 3.0 + gone * 1.25, 2.2)
