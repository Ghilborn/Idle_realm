extends SpellShow
## Flamestrike: a whip of fire swung flat round the caster. It leaps from the hand, sweeps the arc from his right to his left, leaves a
## sheet of flame in the air and burning ground under it, and cracks at the end.

const WAKE := 0.10  # seconds until the sweep begins
const SWEEP := 0.34
const LAG := 0.10  # so much later the tip comes by
var reach := 4.5
var arc := deg_to_rad(140.0)
var yaw := 0.0
var foes: Array[Vector3] = []


func plan() -> void:
	life = 3.2
	reach = float(opts.get("reach", reach))
	arc = deg_to_rad(float(opts.get("arc", 140.0)))
	yaw = atan2(to.x - from.x, to.z - from.z)
	foes.assign(opts.get("foes", []))


## When the whip comes by, `a` radians to the right of the middle (+) and `r` units out.
func when(a: float, r: float) -> float:
	var p := clampf(0.5 - a / arc, 0.0, 1.0)
	return WAKE + SWEEP * (1.0 - pow(1.0 - p, 0.62)) + LAG * pow(r / reach, 2.0)


func at(a: float, r: float, up := 0.0) -> Vector3:
	var p := from + Vector3(sin(yaw + a), 0.0, cos(yaw + a)) * r
	return Vector3(p.x, fx._ground_y(p.x, p.z) + up, p.z)


func begin() -> void:
	var about := {"reach": reach, "arc": arc, "yaw": yaw, "wake": WAKE, "sweep": SWEEP, "lag": LAG}
	var burnt := put(on_ground(30, 7, func(u: float, v: float) -> Vector3: return at((0.5 - u) * arc * 1.06, lerpf(0.55, reach * 1.04, v))), "lash_ground", -3, about)
	burnt.name = "Burnt"
	put(_fire(), "flame_wall", -2, about).position = from
	for what: Array in [["lash_sheet", grid(48, 8), -2], ["lash_rope", strip(56), -1]]:
		var n := put(what[1], what[0], what[2], about)
		n.position = from
		n.set_instance_shader_parameter("hand", hand - from)
		_whip.append(n)
	var m := SpellMotes.new(number)
	var some := 1.0 if full else 0.5
	# smoke that rises from them
	for i in int(16 * some):
		var a := (0.5 - m.any(0.02, 0.98)) * arc
		var r := reach * m.any(0.5, 0.98)
		m.add(SpellMotes.PUFF, at(a, r, 0.95), Vector3(m.any(-0.2, 0.2), m.any(0.6, 1.1), m.any(-0.2, 0.2)), when(a, r) + m.any(0.25, 0.6), m.any(1.0, 1.7), m.any(0.5, 0.8), {"grow": 2.1, "drag": 0.7, "turn": m.any(-0.5, 0.5), "much": 0.50})
	# embers thrown the way it swings
	for i in int(70 * some):
		var a := (0.5 - m.any(0.0, 1.0)) * arc
		var r := reach * m.any(0.35, 1.02)
		var out := Vector3(sin(yaw + a), 0, cos(yaw + a))
		var along := Vector3(-out.z, 0, out.x) * -1.0
		m.add(SpellMotes.SPARK, at(a, r, m.any(0.5, 1.1)), along * -m.any(1.0, 5.0) + out * m.any(0.2, 2.4) + Vector3.UP * m.any(0.4, 3.0), when(a, r), m.any(0.45, 1.5), m.any(0.05, 0.10), {"drag": 1.3, "rise": m.any(-5.0, 0.8), "stretch": 0.5})
	# the crack at the end of the swing
	var tip := at(-arc * 0.5, reach, 0.8)
	var crack := when(-arc * 0.5, reach)
	m.add(SpellMotes.LIGHT, tip, Vector3.ZERO, crack - 0.02, 0.28, 2.6, {"much": 1.3})
	for i in int(26 * some):
		m.add(SpellMotes.SPARK, tip, m.ball(6.5) + Vector3.UP * 1.2, crack, m.any(0.25, 0.7), m.any(0.05, 0.10), {"drag": 3.0, "rise": -4.0, "stretch": 0.6})
	# whoever is hit burns for a moment
	for f in foes:
		var off := f - from
		var a := wrapf(atan2(off.x, off.z) - yaw, -PI, PI)
		var t := when(a, Vector2(off.x, off.z).length())
		m.add(SpellMotes.LIGHT, f + Vector3.UP * 0.9, Vector3.ZERO, t, 0.35, 2.3, {"much": 1.2})
		for i in 9:
			m.add(SpellMotes.SPARK, f + Vector3.UP * m.any(0.5, 1.4), off.normalized() * m.any(1.0, 4.0) + m.ball(3.0), t, m.any(0.3, 0.8), m.any(0.05, 0.1), {"drag": 2.0, "rise": -5.0, "stretch": 0.55})
	put_motes(m, -2)


## The fire that stays standing: rows across the view, the far ones first, taller where somebody burns and low in front of him.
func _fire() -> ArrayMesh:
	var right := Vector3(1, 0, -1).normalized()
	var near := Vector3(1, 0, 1).normalized()
	var apart := 0.66 if full else 1.05
	var rows := ceili(reach / apart)
	var cols := ceili(reach / 0.30)
	var verts := PackedVector3Array()
	var uvs := PackedVector2Array()
	var more := PackedVector2Array()
	var index := PackedInt32Array()
	for j in range(-rows, rows + 1):
		for i in range(-cols, cols + 1):
			var x := i * reach / cols
			var p := right * x + near * (j * apart + 0.17 * sin(x * 2.3 + j * 1.9) + 0.16 * sin(x * 1.1 - j * 2.7))
			var r := p.length()
			var seen := r < reach * 1.12 and absf(wrapf(atan2(p.x, p.z) - yaw, -PI, PI)) < arc * 0.5 + 0.25
			var tall := 0.0  # -1: low, 1: tall
			for f in foes:
				var by := p + from - f
				var side := absf(by.dot(right))
				var front := by.dot(near)
				if front > 0.05 and front < 2.3:  # he can be seen
					tall = minf(tall, smoothstep(0.55, 1.25, side) - 1.0)
				elif front > -0.9 and front <= 0.05:
					tall = maxf(tall, 1.0 - smoothstep(0.25, 0.95, side)) if tall >= 0.0 else tall
			var k := verts.size()
			for v in 2:
				verts.append(Vector3(p.x, fx._ground_y(p.x + from.x, p.z + from.z) - from.y, p.z))
				uvs.append(Vector2(x, v * 2.85))
				more.append(Vector2(tall, dice_of(j)))
			if seen and i < cols:
				index.append_array([k, k + 1, k + 3, k, k + 3, k + 2])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_TEX_UV2] = more
	arrays[Mesh.ARRAY_INDEX] = index
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return m


func dice_of(row: int) -> float:
	return fposmod(row * 0.618034 + number * 0.37, 1.0)


var _whip: Array[MeshInstance3D] = []


func show(_delta: float) -> void:
	if hand_now.is_valid() and not _whip.is_empty() and age < 1.0:
		hand = hand_now.call()
		_whip[1].set_instance_shader_parameter("hand", hand - from)
	var c := Color(String(look.get("light", "ff8a30")))
	var p := clampf((age - WAKE) / SWEEP, 0.0, 1.0)
	var a := arc * (0.5 - (1.0 - pow(1.0 - p, 1.613)))
	var up := smoothstep(0.0, 0.12, age)
	var fade := 1.0 - smoothstep(WAKE + SWEEP + LAG, WAKE + SWEEP + 0.55, age)
	var live := FireLight.at(age * 1.7, float(number % 97) / 97.0, true)
	lamp(0, at(a, reach * 0.62, 1.1), c, 4.2 * up * fade * live, 7.5, 1.9)
	var glow := smoothstep(WAKE, WAKE + SWEEP, age) * (1.0 - smoothstep(0.9, 1.9, age))
	lamp(1, at(-arc * 0.24, reach * 0.8, 0.7), c, 1.7 * glow * live, 5.0, 1.6)
	lamp(2, at(arc * 0.24, reach * 0.8, 0.7), c, 1.7 * glow * (2.0 - live), 5.0, 1.6)
