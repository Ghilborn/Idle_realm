extends SpellShow
## Glow: a blue orb of light that floats beside the caster, follows him a little late and lights his way. Its lamp is its own; without the 3D view
## the hero's LightGlow shines (colour in data/spells.json `glow`).

const RISES := 1.1
const SMALL := 0.42
var _orb: MeshInstance3D
var _dust: MultiMeshInstance3D
var _at := Vector3.INF
var _going := -1.0


func plan() -> void:
	life = INF


func begin() -> void:
	var q := QuadMesh.new()
	q.size = Vector2.ONE * 2.4
	_orb = put(q, "glow_orb", 0)
	var m := SpellMotes.new(number)
	for i in 14:  # dust that is drawn round it
		var a := i * 2.4
		m.add(SpellMotes.GLINT, Vector3(cos(a), m.any(-0.6, 0.6), sin(a)) * m.any(0.10, 0.24), Vector3(-sin(a), m.any(-0.4, 0.1), cos(a)) * m.any(0.10, 0.25), i * 0.214, m.any(1.0, 1.7), m.any(0.05, 0.12), {"rise": -0.15, "much": 0.9})
	for i in 16:  # now and then it spits a few sparks, which fall and go out
		var burst := [0.35, 0.42, 1.30, 1.36, 1.42, 2.20, 2.26, 2.75][i % 8] as float
		m.add(SpellMotes.SPARK, m.ball(0.10), m.ball(1.0) + Vector3.UP * 0.6, burst + m.any(0.0, 0.05), m.any(0.45, 0.85), m.any(0.030, 0.050), {"drag": 1.0, "rise": -3.2, "stretch": 0.30})
	_dust = put_motes(m, -1)
	_dust.set_instance_shader_parameter("over", 3.0)
	_dust.custom_aabb = AABB(Vector3.ONE * -4.0, Vector3.ONE * 8.0)
	_dust.set_instance_shader_parameter("floor_y", -1000.0)
	var c := SpellMotes.new(number + 1)  # it gathers over the hand first
	for i in 30:
		c.add(SpellMotes.SPARK if i % 3 else SpellMotes.GLINT, hand + Vector3.UP * 0.35, c.ball(1.1), c.any(0.0, 0.3), c.any(0.35, 0.6), c.any(0.05, 0.09) * (1.0 if i % 3 else 2.4), {"drag": -1.7, "rise": 3.0, "stretch": 0.3})
	put_motes(c, -1)


func end() -> void:
	if _going < 0.0:
		_going = age
		life = age + 0.6


func show(delta: float) -> void:
	var feet: Variant = (opts["follow"] as Callable).call() if opts.has("follow") else from
	if not feet is Vector3:
		return
	var beside: Vector3 = Basis.from_euler(Iso3D.TILT * (PI / 180.0)).x * 0.80 + Vector3.UP * (1.98 + 0.10 * sin(age * 1.7)) + Vector3(0.07 * sin(age * 0.9), 0, 0.07 * cos(age * 1.1))
	var goal: Vector3 = feet + beside
	if _at == Vector3.INF or _at.distance_to(goal) > 5.0:
		_at = goal if _at != Vector3.INF or age > RISES else hand + Vector3.UP * 0.35
	_at = _at.lerp(goal, 1.0 - exp(-(5.0 if age > RISES else 5.0 * smoothstep(0.55, RISES, age)) * delta))
	var big := smoothstep(0.25, 0.9, age) * (1.0 + 0.25 * exp(-pow((age - 0.72) / 0.12, 2.0)))
	if _going >= 0.0:
		big *= 1.0 - smoothstep(0.0, 0.5, age - _going)
	var breath := 1.0 + 0.10 * sin(age * 2.6)
	lamp(0, _at, Color(String(look.get("light", "5aa8ff"))), 2.3 * big * breath, 8.5, 1.6)
	if root == null:
		return
	_orb.position = _at - root.position
	_orb.scale = Vector3.ONE * SMALL * (1.0 + 0.045 * sin(age * 2.6))
	_orb.set_instance_shader_parameter("power", big)
	_dust.position = _at - root.position
	_dust.set_instance_shader_parameter("power", big)
