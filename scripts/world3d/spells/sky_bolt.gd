extends "res://scripts/world3d/spells/chain_bolt.gd"
## Lightning: the air crackles over the foe, a thin leader feels its way down, then the stroke: a thick trunk of light out of the sky that beats
## three or four times down the same way, forks as it comes, runs out over the ground and leaves a burnt star.

const HITS := 0.22
const BEATS := 0.075
const LASTS := 0.42
var _top := Vector3.ZERO


func plan() -> void:
	super.plan()
	foes = [foes[0]]
	life = 2.9


func begin() -> void:
	var f := foes[0]
	var dice := RandomNumberGenerator.new()
	dice.seed = number
	var right := Basis.from_euler(Iso3D.TILT * (PI / 180.0)).x
	_top = f + Vector3.UP * 15.0 + right * dice.randf_range(-3.2, 3.2)
	put(on_ground(8, 8, func(u: float, v: float) -> Vector3: return f + Vector3(u - 0.5, 0, v - 0.5) * 4.6), "scar", -3, {"born": HITS, "stays": 1.7, "turn": dice.randf() * TAU})
	_bolt = ArrayMesh.new()
	_node = put(_bolt, "bolt_line", 0)
	_node.custom_aabb = AABB(f - Vector3(9, 2, 9), Vector3(18, 20, 18))
	var some := 1.0 if full else 0.5
	var m := SpellMotes.new(number)
	var heart := f + Vector3.UP * 1.0
	for i in int(16 * some):  # the air crackles before it comes
		m.add(SpellMotes.SPARK if i % 2 else SpellMotes.GLINT, heart + m.ball(0.7), m.ball(1.2) + Vector3.UP * 1.4, m.any(0.0, HITS), m.any(0.15, 0.3), m.any(0.04, 0.07) * (1.0 if i % 2 else 3.0), {"stretch": 0.3 if i % 2 else 0.0})
	m.add(SpellMotes.LIGHT, heart, Vector3.ZERO, HITS, LASTS + 0.1, 3.2, {"grow": 0.7, "much": 0.7})
	m.add(SpellMotes.LIGHT, f + Vector3.UP * 0.4, Vector3.ZERO, HITS, 0.20, 6.0, {"grow": 0.7, "much": 1.8})  # the hit
	m.add(SpellMotes.GLINT, f + Vector3.UP * 0.5, Vector3.ZERO, HITS, 0.24, 4.2, {"grow": 0.4, "much": 1.1})
	for i in int(22 * some):  # splinters of the ground fly
		var a := m.any(0.0, TAU)
		m.add(SpellMotes.SHARD, f + Vector3(cos(a) * 0.25, 0.1, sin(a) * 0.25), Vector3(cos(a), 0, sin(a)) * m.any(1.0, 4.0) + Vector3.UP * m.any(2.0, 6.5), HITS + 0.01, m.any(0.5, 1.0), m.any(0.07, 0.17), {"rise": -13.0, "turn": m.any(-14.0, 14.0), "tint": Color(0.30, 0.27, 0.24)})
	for i in int(70 * some):
		var a := m.any(0.0, TAU)
		m.add(SpellMotes.SPARK, f + Vector3.UP * m.any(0.05, 1.1), Vector3(cos(a), 0, sin(a)) * m.any(1.5, 7.5) + Vector3.UP * m.any(1.0, 6.5), HITS + (0.0 if i % 3 else BEATS * m.dice.randi_range(1, 4)), m.any(0.45, 1.3), m.any(0.035, 0.09), {"drag": 0.9, "rise": -11.0, "stretch": 0.35})
	for i in int(14 * some):  # dust and steam rush out
		var a := TAU * i / (14.0 * some)
		m.add(SpellMotes.PUFF, f + Vector3(cos(a) * 0.3, 0.16, sin(a) * 0.3), Vector3(cos(a), 0.10, sin(a)) * m.any(2.4, 4.6), HITS + 0.03, m.any(0.8, 1.3), m.any(0.55, 0.85), {"grow": 2.0, "drag": 3.4, "much": 0.5, "turn": m.any(-0.6, 0.6)})
	for i in int(6 * some):  # he smokes
		m.add(SpellMotes.PUFF, f + Vector3(m.any(-0.3, 0.3), m.any(0.5, 1.5), m.any(-0.3, 0.3)), Vector3(0, m.any(0.6, 1.1), 0), HITS + m.any(0.35, 0.9), m.any(0.9, 1.3), m.any(0.5, 0.75), {"grow": 1.9, "much": 0.42})
	put_motes(m, -1)


func shift(by: Vector3) -> void:
	super.shift(by)
	_top += by


func show(_delta: float) -> void:
	var c := Color(String(look.get("light", "8cc4ff")))
	var since := age - HITS
	var stroke := -1 if since < 0.0 else int(minf(since, LASTS) / BEATS)
	if root != null and (stroke != _stroke or _verts.is_empty()):
		_stroke = stroke
		_sky(stroke)
	var beat := 0.0
	if since >= 0.0:
		var part := fmod(minf(since, LASTS), BEATS) / BEATS
		beat = (0.55 + 0.45 * exp(-part * 2.6)) * ([1.35, 0.75, 1.15, 0.65, 0.95, 0.55][mini(stroke, 5)] as float)
		if since > LASTS:
			beat = 0.55 * exp(-(since - LASTS) * 8.0)
	if root != null:
		var part_ := fmod(minf(maxf(since, 0.0), LASTS), BEATS) / BEATS
		var strikes: float = [1.5, 0.55, 1.25, 0.40, 1.0, 0.5][clampi(stroke, 0, 5)]
		_node.set_instance_shader_parameter("power", 0.75 if since < 0.0 else ((0.4 + 0.6 * exp(-part_ * 1.8)) * strikes if since < LASTS else beat))
		_node.set_instance_shader_parameter("cool", clampf((since - LASTS) / 0.35, 0.0, 1.0))
		_node.visible = since < LASTS + 0.45
	var f := foes[0]
	lamp(0, f + Vector3.UP * 1.2, c, 0.8 * smoothstep(0.0, HITS, age) if since < 0.0 else (6.2 * beat if since < LASTS + 0.5 else 0.0), 11.0, 2.2)


func _sky(stroke: int) -> void:
	_verts.clear(); _uvs.clear(); _colours.clear(); _index.clear()
	_dice.seed = hash([number, "way"])  # every beat takes the same way
	var f := foes[0]
	var end := f + Vector3.UP * 0.9
	var path := _crooked(_top, end, 7, 1.7)
	if stroke < 0:
		_ribbon(path, 0.34, 0.55, 0.02, HITS - 0.03)
	_dice.seed = hash([number, stroke])
	if stroke >= 0:
		for i in range(1, path.size() - 1):
			path[i] += Vector3(_dice.randfn(), _dice.randfn(), _dice.randfn()) * 0.03
		var soft: Array[Vector3] = []  # its glow runs along a smooth way: a broad band would fold at the bends
		for i in range(0, path.size(), 8):
			var sum := Vector3.ZERO
			var n := 0
			for j in range(maxi(i - 8, 0), mini(i + 9, path.size())):
				sum += path[j]
				n += 1
			soft.append(path[i] if i == 0 or i == path.size() - 1 else sum / n)
		_ribbon(soft, 1.9, 0.95, 0.0, 0.0, false, 0.0)
		_ribbon(path, 0.62, 1.35, 0.0, 0.0, false, 1.0, 2.2)
		var beside := path.duplicate()  # a thread that leaves the trunk and finds back to it
		for i in range(1, beside.size() - 1):
			beside[i] += Vector3(_dice.randfn(), 0.0, _dice.randfn()) * 0.05 + Vector3(0.34, 0.0, -0.34) * sin(i * 0.21 + stroke)
		_ribbon(beside, 0.5, 0.5, 0.0, 0.0, false, 0.25)
	var forks := 9 if full else 4
	for b in forks:  # forks: the same places, new ends
		var i := int(path.size() * (0.12 + 0.75 * b / forks)) + (number + b * 7) % 8
		var way := (end - _top).normalized()
		var out := (way * 1.1 + Vector3(_dice.randfn(), 0.0, _dice.randfn()) * 0.9).normalized() * _dice.randf_range(1.2, 3.6)
		var fork := _crooked(path[i], path[i] + out, 4, 0.55)
		var born := (HITS - 0.03) * i / path.size() if stroke < 0 else 0.0
		_ribbon(fork, 0.24 if stroke < 0 else 0.62, 0.35 if stroke < 0 else 0.85, born, 0.05 if stroke < 0 else 0.0, true)
		if stroke >= 0:
			for k in 3:
				var j := _dice.randi_range(3, 12)
				_ribbon(_crooked(fork[j], fork[j] + (out * 0.45).rotated(Vector3.UP, _dice.randf_range(-1.3, 1.3)) + Vector3.DOWN * 0.3, 3, 0.25), 0.24, 0.45, 0.0, 0.0, true)
	if stroke >= 0:
		for b in 9 if full else 4:  # it runs out over the ground
			var a := TAU * (b + _dice.randf() * 0.8) / 9.0
			var far := f + Vector3(cos(a), 0, sin(a)) * _dice.randf_range(1.0, 2.7)
			far.y = fx._ground_y(far.x, far.z) + 0.07
			var run := _crooked(f + Vector3.UP * 0.12, far, 4, 0.42)
			for i in range(1, run.size()):
				run[i].y = fx._ground_y(run[i].x, run[i].z) + 0.08
			_ribbon(run, 0.34, 0.75, 0.0, 0.0, true)
		for b in 6:  # and over him
			var a := _dice.randf() * TAU
			var y := _dice.randf_range(0.1, 1.6)
			_ribbon(_crooked(f + Vector3(cos(a) * 0.36, y, sin(a) * 0.36), f + Vector3(cos(a + 1.7) * 0.36, clampf(y + _dice.randf_range(-0.8, 0.8), 0.05, 1.9), sin(a + 1.7) * 0.36), 3, 0.26), 0.26, 0.65, 0.0, 0.0, true)
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = _verts
	arrays[Mesh.ARRAY_TEX_UV] = _uvs
	arrays[Mesh.ARRAY_COLOR] = _colours
	arrays[Mesh.ARRAY_INDEX] = _index
	_bolt.clear_surfaces()
	_bolt.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
