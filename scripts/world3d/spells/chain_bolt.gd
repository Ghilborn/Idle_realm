extends SpellShow
## Chain Lightning: one bolt from the hands to the first foe, and through him on to the next. It strikes the same way again and again for
## half a second, each time a little otherwise, with side branches, and crawls over those it holds.

const LEAP := 0.055  # seconds from one to the next
const AGAIN := 0.058  # a new stroke
const HELD := 0.50
var foes: Array[Vector3] = []
var _bolt: ArrayMesh
var _node: MeshInstance3D
var _stroke := -1
var _verts := PackedVector3Array()
var _uvs := PackedVector2Array()
var _colours := PackedColorArray()
var _index := PackedInt32Array()
var _dice := RandomNumberGenerator.new()


func plan() -> void:
	foes.assign(opts.get("foes", [to]))
	life = 1.5


func begin() -> void:
	_bolt = ArrayMesh.new()
	_node = put(_bolt, "bolt_line", -1)
	_node.custom_aabb = AABB(from - Vector3(12, 3, 12), Vector3(24, 10, 24))
	var m := SpellMotes.new(number)
	m.add(SpellMotes.LIGHT, hand, Vector3.ZERO, 0.0, 0.20, 1.9, {"grow": 0.7, "much": 1.0})
	var was := hand
	for k in foes.size():
		var under := foes[k]
		put(on_ground(5, 5, func(u: float, v: float) -> Vector3: return under + Vector3(u - 0.5, 0, v - 0.5) * 2.6), "scar", -3, {"born": LEAP * (k + 1), "stays": 0.35, "turn": m.any(0.0, TAU)})
		var f := foes[k] + Vector3.UP * 1.0
		var t := LEAP * (k + 1)
		m.add(SpellMotes.LIGHT, f, Vector3.ZERO, t, HELD, 1.7, {"grow": 0.6, "much": 0.7})
		m.add(SpellMotes.LIGHT, f, Vector3.ZERO, t, 0.17, 3.6, {"grow": 0.6, "much": 1.5})  # each of them is hit: a flash
		m.add(SpellMotes.GLINT, f, Vector3.ZERO, t, 0.20, 2.6, {"grow": 0.4, "much": 1.0})
		for i in 30 if full else 12:
			m.add(SpellMotes.SPARK, f + m.ball(0.2), m.ball(6.4) + Vector3.UP * 1.8, t + m.any(0.0, 0.32), m.any(0.3, 0.85), m.any(0.04, 0.085), {"drag": 1.2, "rise": -8.5, "stretch": 0.5})
		for i in 3:
			m.add(SpellMotes.PUFF, foes[k] + Vector3(m.any(-0.3, 0.3), m.any(0.4, 1.4), m.any(-0.3, 0.3)), Vector3(m.any(-0.2, 0.2), 0.75, m.any(-0.2, 0.2)), t + m.any(0.25, 0.5), m.any(0.7, 1.0), 0.55, {"grow": 1.9, "much": 0.45})
		for i in 5:  # it spits along its way
			var p := was.lerp(f, m.any(0.1, 0.95))
			m.add(SpellMotes.SPARK, p, m.ball(1.8), t + m.any(0.0, 0.35), m.any(0.35, 0.8), m.any(0.035, 0.07), {"drag": 0.6, "rise": -7.0, "stretch": 0.45})
		was = f
	put_motes(m, -2)


func shift(by: Vector3) -> void:
	super.shift(by)
	for k in foes.size():
		foes[k] += by
	if _node != null:  # (its corners are places in the view: it is drawn anew for the new middle)
		_node.position -= by
		_node.custom_aabb.position += by
		_stroke = -2


func show(_delta: float) -> void:
	var c := Color(String(look.get("light", "8cc4ff")))
	var stroke := int(minf(age, HELD) / AGAIN)
	if root != null and stroke != _stroke:
		_stroke = stroke
		_strike(stroke)
	var since := fmod(minf(age, HELD), AGAIN) / AGAIN
	var beat := (0.62 + 0.38 * exp(-since * 2.5)) * (0.75 + 0.5 * fx._det_float([number, stroke]))
	if age > HELD:
		beat = 0.55 * exp(-(age - HELD) * 9.0)
	if root != null:
		var strikes: float = [1.35, 0.8, 0.42, 1.2, 0.7, 0.35, 1.1, 0.6, 0.45][mini(stroke, 8)]  # it dies down and strikes again (the light on the ground stays calmer)
		_node.set_instance_shader_parameter("power", (0.35 + 0.65 * exp(-since * 2.2)) * strikes if age < HELD else beat * 0.9)
		_node.set_instance_shader_parameter("cool", clampf((age - HELD) / 0.35, 0.0, 1.0))
		_node.visible = age < HELD + 0.4
	lamp(0, hand, c, 2.6 * beat if age < HELD + 0.4 else 0.0, 5.0)
	for k in mini(foes.size(), 3):
		lamp(k + 1, foes[k] + Vector3.UP * 1.1, c, (1.7 + 3.4 * exp(-(age - LEAP * (k + 1)) * 9.0)) * beat if age > LEAP * (k + 1) and age < HELD + 0.4 else 0.0, 6.6, 1.5)


func _strike(stroke: int) -> void:
	_dice.seed = hash([number, stroke])
	if hand_now.is_valid():
		hand = hand_now.call()
	_verts.clear(); _uvs.clear(); _colours.clear(); _index.clear()
	var was := hand
	for k in foes.size():
		var f := foes[k] + Vector3.UP * (1.0 + 0.12 * _dice.randfn())
		var born := LEAP * k
		var far := was.distance_to(f)
		var path := _crooked(was, f, 5, 0.13 * far + 0.10)
		_ribbon(path, 0.85, 1.0, born, LEAP, false, 0.80)
		_ribbon(_crooked(was, f, 5, 0.17 * far + 0.12), 0.42, 0.55, born, LEAP, false, 0.35)  # a thinner one beside it
		for b in 7 if full else 3:
			var i := _dice.randi_range(3, path.size() - 5)
			var way := (path[i + 2] - path[i - 2]).normalized()
			var end := path[i] + (way * _dice.randf_range(0.4, 1.0) + Vector3(_dice.randfn(), _dice.randfn() * 0.7 - 0.25, _dice.randfn()) * 0.75).normalized() * _dice.randf_range(0.5, 1.5)
			var fork := _crooked(path[i], end, 3, 0.22)
			_ribbon(fork, 0.42, 0.62, born + LEAP * i / path.size(), 0.03, true)
			_ribbon(_crooked(fork[4], fork[4] + (end - path[i]).rotated(Vector3.UP, _dice.randf_range(-1.2, 1.2)) * 0.5, 2, 0.10), 0.2, 0.35, born + LEAP, 0.03, true)
		var feet := foes[k]
		for b in 4:  # it crawls over him
			var a := _dice.randf() * TAU
			var y := _dice.randf_range(0.15, 1.5)
			var one := feet + Vector3(cos(a) * 0.36, y, sin(a) * 0.36)
			a += _dice.randf_range(1.0, 2.2)
			_ribbon(_crooked(one, feet + Vector3(cos(a) * 0.36, clampf(y + _dice.randf_range(-0.7, 0.7), 0.05, 1.8), sin(a) * 0.36), 3, 0.24), 0.26, 0.6, born + LEAP, 0.02, true)
		for b in 3:  # and into the ground
			var a := _dice.randf() * TAU
			var end := feet + Vector3(cos(a), 0, sin(a)) * _dice.randf_range(0.6, 1.3)
			end.y = fx._ground_y(end.x, end.z) + 0.07
			_ribbon(_crooked(feet + Vector3.UP * 0.25, end, 3, 0.2), 0.22, 0.45, born + LEAP, 0.03, true)
		was = f
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = _verts
	arrays[Mesh.ARRAY_TEX_UV] = _uvs
	arrays[Mesh.ARRAY_COLOR] = _colours
	arrays[Mesh.ARRAY_INDEX] = _index
	_bolt.clear_surfaces()
	_bolt.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)


## From a to b, bent in the middle, and each half again.
func _crooked(a: Vector3, b: Vector3, times: int, much: float) -> Array[Vector3]:
	var out: Array[Vector3] = [a, b]
	for n in times:
		var next: Array[Vector3] = [out[0]]
		for i in out.size() - 1:
			next.append((out[i] + out[i + 1]) * 0.5 + Vector3(_dice.randfn(), _dice.randfn(), _dice.randfn()) * much * 0.5)
			next.append(out[i + 1])
		out = next
		much *= 0.56
	return out


## A band that faces the camera, along `path`. COLOR: strength, when its first and last point light up, does it thin out.
func _ribbon(path: Array[Vector3], wide: float, strong: float, born: float, takes: float, thin := false, swell := 1.0, body := 1.0) -> void:
	var knots := PackedFloat32Array()  # how thick it is here and there
	for i in 9:
		knots.append(_dice.randf_range(0.12, 1.0) * (1.0 if _dice.randf() > 0.25 else 0.35))
	var eye := Basis.from_euler(Iso3D.TILT * (PI / 180.0)).z
	var first := _verts.size()
	var along := 0.0
	var whole := (path[-1] - path[0]).normalized() * (0.8 if wide < 0.7 else 3.0)  # (a broad band must not fold at a bend)
	for i in path.size():
		var way := path[mini(i + 1, path.size() - 1)] - path[maxi(i - 1, 0)]
		var side := (way.normalized() + whole).cross(eye).normalized() * wide * 0.5
		if i > 0:
			along += path[i].distance_to(path[i - 1])
		var u := float(i) / (path.size() - 1)
		var at_ := u * 7.999
		var fat := lerpf(knots[int(at_)], knots[int(at_) + 1], smoothstep(0.0, 1.0, fmod(at_, 1.0))) * swell * ((1.0 - u) * 0.8 + 0.05 if thin else 1.0)
		for s: float in [-1.0, 1.0]:
			_verts.append(path[i] + side * s)
			_uvs.append(Vector2(along, s * 0.5 + 0.5))
			_colours.append(Color(strong * (pow(1.0 - u, 0.8) if thin else 1.0), clampf((born + takes * u) / 0.5, 0.0, 1.0), clampf(fat, 0.0, 1.0), 1.0 - (body - 1.0) / 3.0))
		if i > 0:
			var a := first + (i - 1) * 2
			_index.append_array([a, a + 1, a + 3, a, a + 3, a + 2])
