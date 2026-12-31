extends SpellShow
## Poison: a churning ball of green gas flies at the foe, bursts over him and hangs about him as long as it poisons.

var flies := 0.45
var stays := 5.0


func plan() -> void:
	flies = Spells.flight("gas", Vector2(to.x - from.x, to.z - from.z).length())
	stays = float(opts.get("stays", stays))
	life = flies + maxf(stays, 1.2) + 1.0


func begin() -> void:
	var m := SpellMotes.new(number)
	var goal := to + Vector3.UP * 0.95
	var way := goal - hand
	var some := 1.0 if full else 0.55
	var speed := way / flies
	var lob := 5.0  # it flies in a low bow
	speed.y += lob * flies * 0.5
	var there := func(t: float) -> Vector3: return hand + speed * t + Vector3.DOWN * 0.5 * lob * t * t
	for i in 15:  # the ball
		var off := m.ball(0.26)
		m.add(SpellMotes.PUFF, hand + off, speed, 0.0, flies + 0.03, m.any(0.75, 1.1), {"grow": 1.45, "rise": -lob, "turn": m.any(-5.0, 5.0), "much": 1.0, "tint": _tone(m)})
	m.add(SpellMotes.LIGHT, hand, speed, 0.0, flies + 0.05, 1.9, {"rise": -lob, "much": 0.4})
	for i in int(20 * some):  # what it trails
		var t := flies * (i + m.any(0.0, 1.0)) / (20.0 * some)
		m.add(SpellMotes.PUFF, there.call(t) + m.ball(0.12), speed * 0.16 + m.ball(0.35), t, m.any(0.30, 0.55), m.any(0.30, 0.5), {"grow": 1.8, "drag": 2.0, "turn": m.any(-1.5, 1.5), "much": 0.5})
	for i in int(16 * some):
		var t := flies * m.dice.randf()
		m.add(SpellMotes.SPARK, there.call(t), speed * 0.3 + m.ball(1.2), t, m.any(0.35, 0.7), m.any(0.05, 0.09), {"tint": Color(0.5, 0.9, 0.25), "rise": -5.0, "stretch": 0.25})
	# it bursts
	m.add(SpellMotes.LIGHT, goal, Vector3.ZERO, flies, 0.4, 3.4, {"much": 1.1})
	for i in int(26 * some):  # out in a ring that turns
		var a := TAU * (i + m.dice.randf()) / (26.0 * some)
		var out := Vector3(cos(a), 0, sin(a))
		var round := Vector3(-sin(a), 0, cos(a))
		m.add(SpellMotes.PUFF, goal + out * 0.35 + Vector3.DOWN * m.any(0.0, 0.7), out * m.any(1.2, 3.0) + round * m.any(1.6, 3.4) + Vector3.UP * m.any(-0.2, 1.2), flies + m.any(0.0, 0.08), m.any(1.1, 2.0), m.any(0.6, 1.1), {"grow": 1.9, "drag": 3.0, "turn": m.any(0.5, 1.4), "much": _before(out, 0.42), "tint": _tone(m)})
	for i in int(20 * some):
		m.add(SpellMotes.SPARK, goal, m.ball(5.0) + Vector3.UP * 1.5, flies, m.any(0.4, 0.8), m.any(0.05, 0.09), {"tint": Color(0.5, 0.9, 0.25), "drag": 1.0, "rise": -8.0, "stretch": 0.3})
	for i in int(18 * some):  # low fog that creeps outwards and round
		var a := TAU * (i + m.dice.randf()) / (18.0 * some)
		m.add(SpellMotes.PUFF, to + Vector3(cos(a) * 0.5, 0.14, sin(a) * 0.5), Vector3(cos(a), 0.0, sin(a)) * m.any(0.9, 2.2) + Vector3(-sin(a), 0, cos(a)) * m.any(0.8, 2.0), flies + m.any(0.05, 0.35), m.any(1.6, 2.6), m.any(0.6, 1.0), {"grow": 1.8, "drag": 2.0, "turn": m.any(0.2, 0.8), "much": 0.30, "tint": _tone(m)})
	put_motes(m, -2)
	# what clings to him
	var c := SpellMotes.new(number + 1)
	var n := int(clampf(stays * 6.5, 6, 46) * some)
	for i in n:
		var t := flies + 0.20 + (stays - 0.6) * i / n
		var a := i * 2.4
		var r := c.any(0.45, 1.0)
		var out := Vector3(cos(a), 0, sin(a))
		c.add(SpellMotes.PUFF, out * r + Vector3.UP * c.any(0.10, 1.05), Vector3(-out.z, 0, out.x) * c.any(0.7, 1.2) + Vector3.UP * c.any(0.05, 0.35), t, c.any(1.2, 1.9), c.any(0.5, 0.95), {"grow": 1.8, "drag": 0.6, "turn": c.any(0.3, 1.0), "much": _before(out, 0.46), "tint": _tone(c)})
	for i in int(stays * 4.0 * some):
		var a := c.any(0.0, TAU)
		var r := c.any(0.1, 0.95)
		c.add(SpellMotes.BUBBLE, Vector3(cos(a) * r, c.any(0.05, 0.6), sin(a) * r), Vector3(c.any(-0.1, 0.1), c.any(0.35, 0.85), c.any(-0.1, 0.1)), flies + c.any(0.1, stays), c.any(0.6, 1.2), c.any(0.05, 0.10), {"grow": 1.4, "much": 0.8})
	_cling = put_motes(c, -1)
	_cling.position = to
	_cling.custom_aabb = AABB(Vector3.ONE * -4.0, Vector3.ONE * 8.0)
	put(on_ground(9, 9, func(u: float, v: float) -> Vector3: return to + Vector3(u - 0.5, 0, v - 0.5) * 3.6), "gas_ground", -6, {"born": flies, "stays": stays})


## Not one green: bright sour swathes between dark bottle green ones.
static func _tone(m: SpellMotes) -> Color:
	return Color(1.75, 1.45, 0.62) if m.dice.randf() < 0.45 else Color(0.62, 0.78, 0.50).lerp(Color(0.20, 0.42, 0.34), m.dice.randf())


## Gas between him and the camera is thin, so that he is seen all the time.
static func _before(out: Vector3, much: float) -> float:
	return much * lerpf(1.0, 0.30, smoothstep(-0.2, 0.8, (out.x + out.z) * 0.707))


var _cling: MultiMeshInstance3D
var _at := Vector3.INF


func shift(by: Vector3) -> void:
	super.shift(by)
	if _at != Vector3.INF:
		_at += by


func show(delta: float) -> void:
	var c := Color(String(look.get("light", "7cf03c")))
	var with: Variant = opts.get("follow")
	var goal := to
	if with is Callable and (with as Callable).is_valid():
		var p: Variant = (with as Callable).call()
		if p is Vector3:
			goal = p
	if _at == Vector3.INF or age < flies:
		_at = goal
	_at = _at.lerp(goal, 1.0 - exp(-7.0 * delta))
	if root != null:
		_cling.position = _at - root.position
		_cling.set_instance_shader_parameter("floor_y", _at.y)
	var u := clampf(age / flies, 0.0, 1.0)
	var flash := exp(-maxf(age - flies, 0.0) * 5.0) if age > flies else 0.45 * smoothstep(0.0, 0.1, age)
	lamp(0, hand.lerp(to + Vector3.UP * 0.9, u) if u < 1.0 else _at + Vector3.UP * 0.7, c, 2.7 * flash + (0.75 + 0.2 * sin(age * 5.0)) * (1.0 - smoothstep(life - 1.6, life - 0.6, age)), 5.2, 1.7)
