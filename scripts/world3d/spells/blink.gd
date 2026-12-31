extends SpellShow
## Blink: the caster is gone in a wink and there again somewhere else. He turns to a figure of light that comes apart from the feet up
## and is drawn into a line (CombatFx.hero_light, hero_shape); the line snaps shut. At the other end it opens and he unfolds from it. Nothing on the ground, nothing between.

const SHUTS := 0.26  # seconds until he is gone (CombatFx.GONE)
const OPENS := 0.42  # and there again
var far := false  # does he go and come, or only come?


func plan() -> void:
	far = from.distance_to(to) > 0.5
	life = 1.45


func begin() -> void:
	var m := SpellMotes.new(number)
	if far:
		_end(m, from, SHUTS, false)
	_end(m, to, OPENS if far else 0.05, true)
	put_motes(m, 0)


func _end(m: SpellMotes, feet: Vector3, t: float, comes: bool) -> void:
	var mid := feet + Vector3.UP * 1.02 + (opts.get("lean", Vector3.ZERO) as Vector3)
	# the line he is drawn into: soft and violet round a white hair, longer than he is tall; it snaps shut to a point
	for k in 3:
		m.add(SpellMotes.SPARK, mid + Vector3.UP * 0.15, Vector3.UP * 0.02, t + (([-0.03, -0.07, -0.11] if comes else [-0.10, -0.08, -0.06])[k] as float), [0.26, 0.24, 0.20][k], [0.34, 0.15, 0.05][k], {"stretch": [330.0, 900.0, 3200.0][k], "tint": [Color(0.13, 0.09, 0.32), Color(0.42, 0.33, 0.80), Color(1, 1, 1)][k]})
	m.add(SpellMotes.LIGHT, mid, Vector3.ZERO, t - 0.05, 0.22, 2.6, {"grow": 0.7, "much": 0.9})
	var some := 1.0 if full else 0.5
	for i in int(34 * some):  # strands of light stream up and down along it
		var y := m.any(-0.95, 1.05)
		var off := Vector3(m.any(-0.26, 0.26), y, m.any(-0.26, 0.26))
		m.add(SpellMotes.SPARK, mid + off * (Vector3(0.35, 1, 0.35) if comes else Vector3.ONE), Vector3.UP * m.any(2.2, 5.5) * (-1.0 if comes else 1.0), t - 0.16 + (y + 1.0) * 0.05 + m.any(0.0, 0.05), m.any(0.14, 0.26), m.any(0.028, 0.055), {"drag": 1.5, "stretch": 0.55})
	for i in int(44 * some):  # his figure as splinters: drawn into the line, or thrown off as he unfolds
		var a := m.any(0.0, TAU)
		var y := m.any(-0.95, 0.90)
		var out := Vector3(cos(a), 0.0, sin(a))
		var shard := i % 2 == 0
		var big := m.any(0.08, 0.17) if shard else m.any(0.03, 0.055)
		if comes:
			m.add(SpellMotes.SHARD if shard else SpellMotes.SPARK, mid + out * m.any(0.10, 0.28) + Vector3.UP * y, out * m.any(1.4, 4.6) + Vector3.UP * m.any(0.2, 1.8), t + 0.06 + (y + 1.0) * 0.05, m.any(0.35, 0.75), big, {"drag": 3.6, "rise": -2.2, "stretch": 0.0 if shard else 0.35, "turn": m.any(-9.0, 9.0)})
		else:
			m.add(SpellMotes.SHARD if shard else SpellMotes.SPARK, mid + Vector3.UP * y * 0.35, out * m.any(0.45, 1.25) + Vector3.UP * y * 0.7, t - 0.20 + m.any(0.0, 0.07), m.any(0.18, 0.26), big, {"drag": -2.2, "rise": 2.4, "stretch": 0.0 if shard else 0.35, "turn": m.any(-9.0, 9.0)})
	for i in int(10 * some):  # dust of light stays in the air where he was, and sinks
		m.add(SpellMotes.GLINT, mid + m.ball(0.5) + Vector3.UP * m.any(-0.5, 0.6), Vector3.UP * m.any(-0.25, 0.15), t + m.any(0.02, 0.25), m.any(0.35, 0.75), m.any(0.08, 0.17))


func show(_delta: float) -> void:
	var c := Color(String(look.get("light", "8a7cff")))
	var bump := func(t: float) -> float: return smoothstep(t - 0.08, t, age) * exp(-maxf(age - t, 0.0) * 9.0)
	if far:
		lamp(0, from + Vector3.UP, c, 3.0 * bump.call(SHUTS), 5.0, 1.6)
	lamp(1, to + Vector3.UP, c, 3.2 * bump.call(OPENS if far else 0.05), 5.2, 1.6)
