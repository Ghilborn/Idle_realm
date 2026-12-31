extends SpellShow
## The power that gathers in the hand while the words are spoken: each kind of magic in its own way. Follows the hand until the spell is
## away or the cast breaks off.

var _motes: MultiMeshInstance3D
var _over := -1.0


func plan() -> void:
	life = float(opts.get("life", 1.5)) + 0.25


func begin() -> void:
	var how := String(look.get("how", "arcane"))
	var m := SpellMotes.new(number)
	var secs := life - 0.25
	m.add(SpellMotes.LIGHT, Vector3.ZERO, Vector3.ZERO, 0.0, secs * 2.2, 0.75, {"grow": 1.9, "much": 0.9})
	m.add(SpellMotes.LIGHT, Vector3.ZERO, Vector3.ZERO, secs * 0.25, secs * 1.6, 0.42, {"grow": 1.8, "much": 1.0})
	var n := int(clampf(secs * 26.0, 18, 60))
	for i in n:
		var t := secs * 0.92 * i / n
		var kind := SpellMotes.SPARK
		var size := m.any(0.035, 0.07)
		if i % 3 == 0:
			kind = {"ice": SpellMotes.SHARD, "arcane": SpellMotes.SHARD, "life": SpellMotes.GLINT, "storm": SpellMotes.GLINT, "gas": SpellMotes.BUBBLE}.get(how, SpellMotes.SPARK)
			size = m.any(0.08, 0.16)
		m.add(kind, Vector3.ZERO, m.ball(0.9) + Vector3.DOWN * 0.15, t, m.any(0.35, 0.6), size, {"drag": -1.8, "rise": 2.6, "stretch": 0.35 if kind == SpellMotes.SPARK else 0.0, "turn": m.any(-4.0, 4.0)})
	if how == "fire":
		for i in int(secs * 7.0) + 2:
			m.add(SpellMotes.FLAME, Vector3(m.any(-0.05, 0.05), -0.08, m.any(-0.05, 0.05)), Vector3.ZERO, secs * i / (secs * 7.0 + 2.0), 0.45, 0.32 + 0.38 * i / (secs * 7.0 + 2.0))
	elif how in ["gas", "ice"]:
		for i in int(secs * 8.0) + 2:
			m.add(SpellMotes.PUFF, m.ball(0.07), Vector3(m.any(-0.2, 0.2), m.any(-0.1, 0.35), m.any(-0.2, 0.2)), secs * i / (secs * 8.0 + 2.0), 0.6, 0.28 + 0.22 * i / (secs * 8.0 + 2.0), {"grow": 1.7, "much": 0.7})
	_motes = put_motes(m, 0)
	_motes.set_instance_shader_parameter("floor_y", -1000.0)
	_motes.custom_aabb = AABB(Vector3.ONE * -4.0, Vector3.ONE * 8.0)


func show(_delta: float) -> void:
	var at: Variant = (opts["follow"] as Callable).call() if opts.has("follow") else hand
	if at is Vector3:
		hand = at
	elif _over < 0.0:
		_over = age
		life = minf(life, age + 0.18)
	var fade := 1.0 - clampf((age - _over) / 0.18, 0.0, 1.0) if _over >= 0.0 else 1.0 - smoothstep(life - 0.2, life, age)
	if root != null:
		_motes.position = hand - root.position
		_motes.set_instance_shader_parameter("power", fade * smoothstep(0.0, 0.2, age))
	lamp(0, hand, Color(String(look.get("light", "ffffff"))), 1.5 * fade * clampf(age / maxf(life - 0.25, 0.2), 0.0, 1.0), 3.6, 1.0)
