extends SpellShow
## Mage Armour: splinters of light fly together, a bubble closes over the caster from his feet up; it stays, clear and quiet, as long as the spell
## lasts, flares where a blow lands on it, and goes in a ring of splinters.

const CLOSES := 0.55
const BODY := Vector3(0.66, 1.07, 0.66)  # close round him
var _shell: MeshInstance3D
var _idle: MultiMeshInstance3D
var _at := Vector3.ZERO
var _hp := -1.0
var _hit := -10.0
var _hits := 0
var _struck := Vector3(0.0, 0.0, 1.0)
var _blow: MultiMeshInstance3D  # what flies off where a blow lands (towards +z)


func plan() -> void:
	life = maxf(float(opts.get("life", 60.0)), 1.5)


func begin() -> void:
	var ball := SphereMesh.new()
	ball.radius = 1.0
	ball.height = 2.0
	ball.radial_segments = 40
	ball.rings = 20
	_shell = put(ball, "ward_shell", 1, {"stays": life})
	_shell.scale = BODY
	var m := SpellMotes.new(number)
	m.add(SpellMotes.LIGHT, Vector3.ZERO, Vector3.ZERO, 0.05, 0.75, 3.0, {"much": 0.4})
	for i in 64:  # they fly together into the shell
		var out := m.ball(1.0).normalized()
		var kind := SpellMotes.SHARD if i % 2 else SpellMotes.SPARK
		m.add(kind, out * BODY, out * m.any(0.8, 2.0), CLOSES * 0.75 * (out.y * 0.5 + 0.5) * m.any(0.6, 1.0), m.any(0.25, 0.42), m.any(0.09, 0.19) if i % 2 else m.any(0.04, 0.07), {"drag": -1.7, "rise": m.any(1.0, 2.6), "stretch": 0.0 if i % 2 else 0.3, "turn": m.any(-5.0, 5.0)})
	for i in 40:  # and apart when it ends
		var out := m.ball(1.0).normalized()
		m.add(SpellMotes.SHARD if i % 2 else SpellMotes.GLINT, out * BODY, out * m.any(0.6, 2.4) + Vector3.UP * 0.4, life - 0.45 + m.any(0.0, 0.12), m.any(0.25, 0.42), m.any(0.09, 0.2), {"drag": 1.5, "rise": -3.0, "turn": m.any(-6.0, 6.0)})
	var burst := put_motes(m, 2)
	var i_ := SpellMotes.new(number + 1)
	for i in 14:  # while it stands: here and there a glint runs over it
		var out := i_.ball(1.0).normalized()
		i_.add(SpellMotes.GLINT, out * BODY * 1.01, Vector3(-out.z, 0.2, out.x) * 0.25, i * 0.36, i_.any(0.6, 1.0), i_.any(0.12, 0.26), {"much": 0.8})
	_idle = put_motes(i_, 2)
	_idle.set_instance_shader_parameter("over", 5.0)
	for n: MultiMeshInstance3D in [burst, _idle]:
		n.set_instance_shader_parameter("floor_y", -1000.0)
		n.custom_aabb = AABB(Vector3.ONE * -4.0, Vector3.ONE * 8.0)
	var b := SpellMotes.new(number + 2)
	var there := Vector3(0.0, BODY.y * 0.32, BODY.z * 0.98)
	b.add(SpellMotes.LIGHT, there, Vector3.ZERO, 0.0, 0.26, 2.2, {"much": 1.8})
	b.add(SpellMotes.GLINT, there, Vector3.ZERO, 0.0, 0.24, 2.3, {"grow": 0.4})
	for i in 26:
		var out := (Vector3(b.any(-1.0, 1.0), b.any(-0.6, 1.0), b.any(0.3, 1.2))).normalized()
		b.add(SpellMotes.SPARK if i % 3 else SpellMotes.SHARD, there, out * b.any(1.2, 4.5), 0.0, b.any(0.25, 0.65), b.any(0.03, 0.06) if i % 3 else b.any(0.07, 0.14), {"drag": 2.0, "rise": -6.0, "stretch": 0.35 if i % 3 else 0.0, "turn": b.any(-9.0, 9.0)})
	_blow = put_motes(b, 2)
	_timed.erase(_blow)
	_blow.visible = false
	_blow.set_instance_shader_parameter("floor_y", -1000.0)
	_blow.custom_aabb = AABB(Vector3.ONE * -4.0, Vector3.ONE * 8.0)
	var foot := PlaneMesh.new()
	foot.size = Vector2.ONE * 1.75
	_foot = put(foot, "ward_foot", -3, {"stays": life})
	_hung = [_shell, burst, _idle, _foot]
	show(0.0)


var _hung: Array[GeometryInstance3D] = []
var _foot: MeshInstance3D


func end() -> void:
	life = minf(life, age + 0.1)


func show(delta: float) -> void:
	var feet: Variant = (opts["follow"] as Callable).call() if opts.has("follow") else from
	if feet is Vector3:
		var goal: Vector3 = feet + Vector3.UP * 1.0
		_at = goal if _at == Vector3.ZERO or _at.distance_to(goal) > 2.0 else _at.lerp(goal, 1.0 - exp(-9.0 * delta))
	var c := Color(String(look.get("light", "5eaaff")))
	if opts.has("hp"):
		var hp := float((opts["hp"] as Callable).call())
		if hp < _hp - 0.5 and age - _hit > 0.25:
			_hit = age
			_hits += 1
			var by: Variant = (opts["by"] as Callable).call() if opts.has("by") else null  # from whom it came, else from the front
			var way := (by as Vector3) - _at if by is Vector3 else Vector3(1.0, 0.0, 0.3)
			_struck = (Vector3(way.x, 0.0, way.z).normalized() + Vector3.UP * (0.15 + 0.35 * fx._det_float([number, _hits]))).normalized()
		_hp = hp
	var flare := exp(-(age - _hit) * 5.0)
	for n in _hung:
		n.position = _at - root.position
	if root != null:
		_foot.position = _at - root.position + Vector3.DOWN * 0.95
		_foot.set_instance_shader_parameter("hit", age - _hit)
		_idle.visible = age > 1.0 and age < life - 0.5
		_shell.set_instance_shader_parameter("hit", age - _hit)
		_shell.set_instance_shader_parameter("hit_at", _struck)
		_blow.visible = age - _hit < 0.8
		if _blow.visible:
			_blow.basis = Basis(Vector3.UP, atan2(_struck.x, _struck.z))
			_blow.position = _at - root.position
			_blow.set_instance_shader_parameter("age", age - _hit)
	var forms := smoothstep(0.0, 0.2, age) * exp(-maxf(age - 0.35, 0.0) * 3.0)
	lamp(0, _at, c, (0.62 + 2.8 * forms + 1.5 * flare) * (1.0 - smoothstep(life - 0.4, life, age)), 4.6, 1.4)
