extends "res://scripts/dev/hill_look.gd"
## The sample swamp: dark water, mud islands, mushrooms as high as trees with light under their caps, dead trees, a bog hut, lanterns
## and what is left of a boardwalk. The same options as hill_look.gd.

const TRAIL: Array[Vector2] = [Vector2(-5, -40), Vector2(-2.6, -27), Vector2(1.8, -17), Vector2(3.0, -10), Vector2(0.6, -2.4), Vector2(-2.4, 3.6), Vector2(-1.8, 10.0), Vector2(1.2, 17.5), Vector2(3.0, 26), Vector2(2, 40)]
const STEPS: Array[Vector2] = [Vector2(2.2, -14.5), Vector2(3.0, -10), Vector2(1.9, -6.0), Vector2(0.6, -2.4), Vector2(-1.4, 1.2), Vector2(-2.4, 4.6), Vector2(-2.0, 9.0), Vector2(-0.6, 13.6), Vector2(1.0, 17.2), Vector2(2.2, 21.5)]
## Islands: middle, radius
const ISLES: Array = [[Vector2(-6.8, -14), 4.4], [Vector2(8.2, -20), 4.2], [Vector2(-8.6, 2.6), 3.0], [Vector2(8.0, 12.5), 3.6], [Vector2(-7.4, 19.5), 3.6], [Vector2(8.6, -5.4), 2.8], [Vector2(-8, -31), 4.5], [Vector2(9, 29), 4], [Vector2(-7, 34), 4]]
## The boardwalk: from, to (along the trail), how much of it is gone
const BOARDS: Array = [[Vector2(3.0, -10.6), Vector2(0.4, -1.8), 0.16], [Vector2(-1.9, 9.4), Vector2(1.6, 18.4), 0.5]]
const HUT := Vector2(4.6, 5.6)
const DECK := 0.36  # units over the water

var _boards: Array[Dictionary] = []


func _lines() -> void:
	water_at = 1.3
	_smooth(_path, TRAIL)
	_smooth(_stream, STREAM)
	_smooth(_walk, STEPS)


## Everything beside the trail, drawn in towards it: a phone shows about 6 units to either side.
static func _in(q: Vector2) -> Vector2:
	return Vector2(q.x * 0.70, q.y)


func _gap(q: Vector2) -> float:  # 1 where the trail crosses water
	var g := 0.0
	for b: Array in BOARDS:
		var a: Vector2 = b[0]
		var way: Vector2 = (b[1] as Vector2) - a
		var t := (q - a).dot(way) / way.length_squared()
		g = maxf(g, smoothstep(0.10, 0.24, t) * (1.0 - smoothstep(0.76, 0.90, t)))
	return g


func _dry(place: Vector2) -> float:  # over 0: land, in units from the shore
	var q := uv(place)
	var d := 2.0 - _off(_path, q) - _gap(q) * 5.0
	for i: Array in ISLES:
		d = maxf(d, float(i[1]) - q.distance_to(_in(i[0])))
	return d + _wave.get_noise_2dv(place * 2.2) * 1.5 + _patches.get_noise_2dv(place * 3.0) * 0.7


func land(place: Vector2) -> float:
	if _cache.has(place):
		return _cache[place]
	var d := _dry(place)
	var h := water_at + (0.16 * tanh(d * 1.6) + 0.10 * clampf(d - 0.8, 0.0, 3.0) if d > 0.0 else -0.62 * (1.0 - exp(d * 0.75)))
	h += _patches.get_noise_2dv(place * 5.0) * 0.10
	_cache[place] = h
	return h


func _kind(c: Vector2i) -> int:
	var place := Vector2(c) + Vector2(0.5, 0.5)
	var d := _dry(place)
	if d < 0.7 or _off(_path, uv(place)) < 0.8:
		return GroundBlend.SWAMP_BANK
	return GroundBlend.WET if _patches.get_noise_2dv(place * 1.4) < 0.1 else GroundBlend.TURF


func _length(c: Vector2i) -> int:
	var place := Vector2(c) + Vector2(0.5, 0.5)
	if _off(_path, uv(place)) < 1.3 or _dry(place) < 0.5:
		return Grass3D.LAWN
	return Grass3D.TALL if _patches.get_noise_2dv(place) > 0.05 else Grass3D.MEADOW


func _foot(q: Vector2) -> Vector3:
	var p := on(q)
	for b in _boards:
		if q.distance_to(b.q) < 0.42:
			p.y = maxf(p.y, b.y)
	return p


func _look(_look_: String) -> void:  # always dim: what little there is comes from the plants and the lanterns
	RenderingServer.global_shader_parameter_set("w3_voxel", 0.0625 if _look_ == "blocky" else 0.0)
	var d := clock.at(23.0)
	d.sky = Vector3(0.120, 0.175, 0.190)
	d.sun = Vector3(0.110, 0.200, 0.215)
	d.lift = Vector3(0.0, 0.006, 0.012)
	d.gain = Vector3(0.97, 1.0, 1.0)
	clock.apply(d)


func _finish() -> void:
	grid.strength = 1.0
	grid.day = 0.0
	var m: ShaderMaterial = water.material_override
	m.set_shader_parameter("shallow", Vector3(0.060, 0.070, 0.035))
	m.set_shader_parameter("deeper", Vector3(0.012, 0.030, 0.024))
	m.set_shader_parameter("murk", 5.5)
	m.set_shader_parameter("lamps", 0.13)
	m.set_shader_parameter("glimmers", 0.55)
	m.set_shader_parameter("froth", 0.15)
	m.set_shader_parameter("weed", 0.42)
	m.set_shader_parameter("flow", Vector2(0.06, -0.06))
	for i in 3:
		var mi := MeshInstance3D.new()
		var plane := PlaneMesh.new()
		plane.size = Vector2(80, 80)
		mi.mesh = plane
		var mist := ShaderMaterial.new()
		mist.shader = preload("res://shaders/world3d/mist.gdshader")
		mist.set_shader_parameter("noise", ground.material.get_shader_parameter("noise"))
		mist.set_shader_parameter("thick", [0.15, 0.10, 0.06][i])
		mist.set_shader_parameter("heights", ground.material.get_shader_parameter("heights"))
		mist.set_shader_parameter("far", i * 0.37)
		mist.render_priority = 2 + i
		mi.material_override = mist
		mi.position = water.position + Vector3(0, [0.30, 0.85, 1.7][i], 0)
		add_child(mi)


# --- what stands in it ------------------------------------------------------------------------------------------------------



func _rocks() -> void:
	_stone = SetLibrary.outside(SetLibrary.set_material())
	_stone.set_shader_parameter("stored", false)
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	for r: Array in [[Vector2(-4.6, -9.6), 0.5], [Vector2(5.4, -14.6), 0.6], [Vector2(-3.9, 7.0), 0.4], [Vector2(4.6, 21.6), 0.5]]:
		_rock(r[0], Vector3(1.0, 0.7, 0.85) * float(r[1]), rng.randi() % 99, 0.3, 1.0)
	for i in BOARDS.size():
		_boardwalk(BOARDS[i], rng)
	_hut(HUT, rng)
	for l: Vector2 in [Vector2(3.9, -11.6), Vector2(-0.8, -0.6), Vector2(-3.2, 9.3), Vector2(2.9, 19.4)]:
		_lantern(l, rng)


func _plants() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 12
	# place, model, height, glow, repainted cap
	for t: Array in [[Vector2(-6.2, -14.6), 3, 8.4, SwampKit.GREEN, Vector3.ZERO], [Vector2(7.6, -20.6), 1, 8.8, SwampKit.BLUE, Vector3(0.10, 0.34, 0.95)], [Vector2(-8.2, 2.2), 2, 6.6, SwampKit.TEAL, Vector3(0.10, 0.62, 0.66)],
			[Vector2(8.2, 23.5), 1, 6.4, SwampKit.PURPLE, Vector3.ZERO], [Vector2(-6.6, 19.6), 3, 7.0, SwampKit.TEAL, Vector3(0.08, 0.48, 0.72)], [Vector2(8.8, -5.2), 2, 4.8, SwampKit.AMBER, Vector3.ZERO],
			[Vector2(-3.7, -20.5), 1, 4.4, SwampKit.BLUE, Vector3(0.12, 0.40, 0.95)], [Vector2(-8.6, -9.2), 1, 3.6, SwampKit.TEAL, Vector3(0.08, 0.55, 0.62)], [Vector2(-5.4, 4.6), 3, 2.8, SwampKit.GREEN, Vector3.ZERO], [Vector2(5.0, -21.4), 3, 3.4, SwampKit.GREEN, Vector3.ZERO],
			[Vector2(6.0, 15.8), 2, 2.6, SwampKit.BLUE, Vector3(0.14, 0.38, 0.92)], [Vector2(-4.7, 21.9), 1, 2.7, SwampKit.BLUE, Vector3(0.12, 0.36, 0.95)], [Vector2(-9.2, 6.0), 1, 2.2, SwampKit.PURPLE, Vector3.ZERO],
			[Vector2(-7.5, -31), 3, 8, SwampKit.TEAL, Vector3.ZERO], [Vector2(9, 28.5), 3, 7, SwampKit.GREEN, Vector3.ZERO], [Vector2(-7, 34), 1, 7, SwampKit.BLUE, Vector3(0.1, 0.35, 0.95)]]:
		t[0] = _in(t[0])
		_shroom(t, rng)
	for i in 420:  # small things by the shore and on the islands
		var q := Vector2(rng.randf_range(-11, 11), rng.randf_range(-34, 36))
		var d := _dry(cells(q))
		if _off(_path, q) < 1.25 or q.distance_to(HUT) < 3.0:
			continue
		if d > -0.7 and d < 0.25 and rng.randf() < 0.42:
			_small("cattails", q, rng.randf_range(1.0, 1.6), Vector3.ZERO, 0.0, 1.0, rng)
		elif d > 0.5 and rng.randf() < 0.30:
			_small("fern", q, rng.randf_range(1.0, 1.7), Vector3.ZERO, 0.0, 1.0, rng, Vector3(0.85, 0.52, 0.85))
		elif d > 0.3 and rng.randf() < 0.24:
			var g: Vector3 = [SwampKit.TEAL, SwampKit.BLUE, SwampKit.GREEN, SwampKit.TEAL, SwampKit.PURPLE, SwampKit.AMBER][rng.randi() % 6]
			_small("patch", q, rng.randf_range(0.5, 0.95), g, 0.5, 0.0, rng)
			if rng.randf() < 0.6:
				_lamp(q, g * 0.55, 1.7, 0.5)
		elif d > 0.2 and rng.randf() < 0.24:
			_small("glowplant", q, rng.randf_range(0.7, 1.1), SwampKit.BLUE if rng.randf() < 0.6 else SwampKit.TEAL, 0.55, 0.6, rng)
			if rng.randf() < 0.4:
				_lamp(q, SwampKit.BLUE * 0.45, 1.6, 0.5)
	for t: Array in [[Vector2(-2.9, -11.5), 6.2], [Vector2(4.9, -1.2), 5.0], [Vector2(5.3, 18.6), 5.6], [Vector2(-9.6, 13.6), 6.4], [Vector2(9.6, -13), 6.6]]:
		_dead(_in(t[0]), t[1], rng)
	_spores(rng)


func _lamp(q: Vector2, colour: Vector3, reach: float, flame: float) -> void:
	grid.add(cells(q), Color(colour.x, colour.y, colour.z), reach, flame)


func _halo(at: Vector3, tone: Vector3, size: float) -> void:
	var mi := MeshInstance3D.new()
	var quad := QuadMesh.new()
	quad.size = Vector2.ONE * size
	mi.mesh = quad
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/world3d/glow_air.gdshader")
	m.set_shader_parameter("tone", tone)
	m.render_priority = 6
	mi.material_override = m
	mi.basis = Basis.looking_at(-Vector3(0.6123724, 0.5, 0.6123724), Vector3.UP)
	mi.position = at + Vector3(0.6123724, 0.5, 0.6123724) * 0.6
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)


func _shroom(t: Array, rng: RandomNumberGenerator) -> void:
	var id := "shroom_%d" % t[1]
	var high: float = t[2]
	var glow: Vector3 = t[3]
	var m := SwampKit.glowing(id, glow, t[4])
	var mi := MeshInstance3D.new()
	mi.mesh = load("res://assets/world3d/swamp/%s.res" % id)
	mi.material_override = m
	mi.position = on(t[0], -0.03 * high)
	mi.scale = Vector3.ONE * high
	mi.rotation.y = rng.randf() * TAU
	add_child(mi)
	_lamp(t[0], glow * (0.9 + high * 0.16), 1.6 + high * 0.72, 0.5 + high * 0.24)
	_halo(mi.position + Vector3.UP * high * 0.52, glow * 0.16, high * 0.95)


func _small(id: String, q: Vector2, high: float, glow: Vector3, all: float, bend: float, rng: RandomNumberGenerator, squash := Vector3.ONE) -> void:
	var mi := MeshInstance3D.new()
	mi.mesh = load("res://assets/world3d/swamp/%s.res" % id)
	mi.material_override = SwampKit.glowing(id, glow, Vector3.ZERO, 0.0, all, bend)
	mi.position = on(q, -0.05 * high)
	mi.scale = squash * high
	mi.rotation.y = rng.randf() * TAU
	add_child(mi)

func _spores(rng: RandomNumberGenerator) -> void:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.use_custom_data = true
	var quad := QuadMesh.new()
	quad.size = Vector2(2, 2)
	mm.mesh = quad
	mm.instance_count = 260
	for i in 260:
		var q := Vector2(rng.randf_range(-11, 11), rng.randf_range(-34, 34))
		mm.set_instance_transform(i, Transform3D(Basis(), on(q, 0.4)))
		var g: Vector3 = [SwampKit.TEAL, SwampKit.GREEN, SwampKit.BLUE, SwampKit.GREEN, SwampKit.AMBER][rng.randi() % 5]
		mm.set_instance_color(i, Color(g.x, g.y, g.z))
		mm.set_instance_custom_data(i, Color(rng.randf(), rng.randf(), rng.randf(), rng.randf()))
	var node := MultiMeshInstance3D.new()
	node.multimesh = mm
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/world3d/spores.gdshader")
	m.render_priority = 7
	node.material_override = m
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(node)


# --- built things: worn boxes in the library's surfaces -------------------------------------------------------------------------

func _show(st: SurfaceTool) -> void:
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	mi.material_override = _stone
	add_child(mi)




func _boardwalk(b: Array, rng: RandomNumberGenerator) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var from := _path.get_closest_offset(b[0])
	var to := _path.get_closest_offset(b[1])
	var top := water.position.y + DECK
	var far := from
	while far < to:
		var q := _path.sample_baked(far, true)
		var ahead := on(_path.sample_baked(far + 0.2, true)) - on(q)
		ahead.y = 0.0
		var turn := atan2(-ahead.z, ahead.x)
		var mid := absf((far - from) / (to - from) - 0.5) * 2.0  # 1 at its ends
		var gone := float(b[2]) * (1.5 - 1.2 * mid)
		var c := cells(q)
		if rng.randf() > gone:
			var sunk := rng.randf_range(0.0, 0.05) + (0.16 if rng.randf() < gone * 0.7 else 0.0)
			var lean := Basis.from_euler(Vector3(rng.randf_range(-0.05, 0.05) - sunk * rng.randf_range(-1.6, 1.6), turn + rng.randf_range(-0.09, 0.09), rng.randf_range(-0.04, 0.04)))
			var long := rng.randf_range(1.25, 1.55) * (0.6 if rng.randf() < 0.12 else 1.0)
			SwampKit._box(st, Transform3D(lean, Vector3(c.x, top - sunk, c.y)), Vector3(0.21, 0.07, long), SwampKit.ROTTEN.lerp(SwampKit.MOSSY, rng.randf() * 0.7), 11, 1.4, rng, 0.022)
			_boards.append({"q": q, "y": top - sunk + 0.03})
		far += 0.25
	far = from + 0.3
	var last: Array = []
	while far < to:  # posts in the water and the beams from one to the next
		var q := _path.sample_baked(far, true)
		var ahead := (_path.sample_baked(far + 0.2, true) - q).normalized()
		var now: Array = []
		for s: float in [-0.62, 0.62]:
			var foot := q + Vector2(-ahead.y, ahead.x) * s
			var c := cells(foot)
			var high := DECK + (rng.randf_range(0.25, 0.55) if rng.randf() < 0.4 else 0.02)
			SwampKit._box(st, Transform3D(Basis.from_euler(Vector3(rng.randf_range(-0.12, 0.12), rng.randf(), rng.randf_range(-0.12, 0.12))), Vector3(c.x, water.position.y + high * 0.5 - 0.35, c.y)), Vector3(0.15, high + 0.7, 0.15), SwampKit.ROTTEN * 0.8, 8, 1.2, rng, 0.02)
			now.append(Vector3(c.x, top - 0.11, c.y))
		if not last.is_empty():
			for k in 2:
				if rng.randf() > float(b[2]) * 0.9:
					SwampKit._beam(st, last[k], now[k], 0.11, SwampKit.ROTTEN * 0.7, rng)
		last = now
		far += 1.6
	_show(st)


## Something that shines by itself.
func _shine(at: Vector3, size: Vector3, tone: Vector3) -> void:
	var mi := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = size
	mi.mesh = box
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_color = Color(tone.x, tone.y, tone.z)
	mi.material_override = m
	mi.position = at
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)




func _lamp_box(st: SurfaceTool, at: Vector3, rng: RandomNumberGenerator) -> void:
	_shine(at, Vector3(0.13, 0.19, 0.13), Vector3(3.2, 1.7, 0.55))
	for x: float in [-0.085, 0.085]:
		for z: float in [-0.085, 0.085]:
			SwampKit._box(st, Transform3D(Basis(), at + Vector3(x, 0, z)), Vector3(0.025, 0.26, 0.025), Color(0.35, 0.33, 0.30), 50, 1.0, rng)
	SwampKit._box(st, Transform3D(Basis(), at + Vector3(0, 0.15, 0)), Vector3(0.24, 0.045, 0.24), Color(0.35, 0.33, 0.30), 50, 1.0, rng)
	SwampKit._box(st, Transform3D(Basis(), at + Vector3(0, 0.19, 0)), Vector3(0.13, 0.05, 0.13), Color(0.35, 0.33, 0.30), 50, 1.0, rng)
	SwampKit._box(st, Transform3D(Basis(), at - Vector3(0, 0.14, 0)), Vector3(0.22, 0.04, 0.22), Color(0.35, 0.33, 0.30), 50, 1.0, rng)
	_halo(at, SwampKit.FIRE * 0.11, 1.9)


func _lantern(q: Vector2, rng: RandomNumberGenerator) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var foot := on(q, -0.3)
	var side := (_path.get_closest_point(q) - q).normalized()
	var c := cells(q + side * 0.5) - cells(q)
	var arm := Vector3(c.x, 0.0, c.y)
	var top := foot + Vector3(rng.randf_range(-0.14, 0.14), 2.35, rng.randf_range(-0.14, 0.14))
	SwampKit._beam(st, foot, top, 0.14, SwampKit.ROTTEN * 0.8, rng)
	SwampKit._beam(st, top - Vector3(0, 0.14, 0) - arm * 0.25, top - Vector3(0, 0.10, 0) + arm, 0.09, SwampKit.ROTTEN * 0.8, rng)
	SwampKit._beam(st, top - Vector3(0, 0.62, 0), top - Vector3(0, 0.16, 0) + arm * 0.6, 0.06, SwampKit.ROTTEN * 0.7, rng)
	var hung := top + arm * 0.92 - Vector3(0, 0.45, 0)
	SwampKit._beam(st, hung + Vector3(0, 0.2, 0), hung + Vector3(0, 0.33, 0), 0.02, Color(0.35, 0.33, 0.30), rng, 50)
	_lamp_box(st, hung, rng)
	_show(st)
	grid.add(cells(q + side * 0.46), Color(SwampKit.FIRE.x, SwampKit.FIRE.y, SwampKit.FIRE.z), 4.4, 1.0)


## A bog hut on stilts: crooked boards, a thatch that sags and grows moss, a lit window and a lantern by the door.
func _hut(q: Vector2, rng: RandomNumberGenerator) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var c := cells(q)
	var o := Vector3(c.x, water.position.y + 0.75, c.y)  # the floor's middle
	var w := 1.45  # half its width
	for x: float in [-w, 0.0, w, w + 0.95]:
		for z: float in [-w, 0.0, w]:
			SwampKit._beam(st, o + Vector3(x + rng.randf_range(-0.1, 0.1), -1.5, z + rng.randf_range(-0.1, 0.1)), o + Vector3(x, 0.0, z), 0.17, SwampKit.ROTTEN * 0.7, rng)
	var x_ := -w - 0.1
	while x_ < w + 1.1:  # the floor and the porch towards +x
		SwampKit._box(st, Transform3D(Basis.from_euler(Vector3(0, rng.randf_range(-0.03, 0.03), 0)), o + Vector3(x_, 0, 0)), Vector3(0.22, 0.07, w * 2.0 + rng.randf_range(0.1, 0.5)), SwampKit.ROTTEN.lerp(SwampKit.MOSSY, rng.randf() * 0.4), 11, 1.4, rng, 0.02)
		x_ += 0.24
	var tall := 1.75
	for side in 4:  # upright boards all round; the camera sees the sides to +x and +z
		var along := Vector3(1, 0, 0) if side < 2 else Vector3(0, 0, 1)
		var out := Vector3(0, 0, 1) if side < 2 else Vector3(1, 0, 0)
		out *= 1.0 if side % 2 == 0 else -1.0
		var t := -w
		while t < w:
			var door := side == 2 and t > -0.42 and t < 0.42
			var hole := side == 0 and t > -0.40 and t < 0.40
			var tint := Color(0.46, 0.42, 0.36).lerp(SwampKit.MOSSY, rng.randf() * 0.35)
			var lean := Basis.from_euler(Vector3(0, 0 if side < 2 else PI * 0.5, 0)) * Basis.from_euler(Vector3(0, 0, rng.randf_range(-0.025, 0.025)))
			var spot := o + along * t + out * w
			if hole:
				SwampKit._box(st, Transform3D(lean, spot + Vector3.UP * 0.38), Vector3(0.19, 0.72, 0.06), tint, 11, 1.4, rng, 0.015)
				SwampKit._box(st, Transform3D(lean, spot + Vector3.UP * 1.52), Vector3(0.19, 0.42, 0.06), tint, 11, 1.4, rng, 0.015)
			elif not door:
				SwampKit._box(st, Transform3D(lean, spot + Vector3.UP * (tall * 0.5 + rng.randf_range(-0.04, 0.02))), Vector3(0.19, tall, 0.06), tint, 11, 1.4, rng, 0.015)
			t += 0.20
	for x: float in [-w, w]:
		for z: float in [-w, w]:
			SwampKit._beam(st, o + Vector3(x, 0, z), o + Vector3(x, tall + 0.1, z), 0.16, SwampKit.ROTTEN * 0.75, rng)
	# window and door
	_shine(o + Vector3(0, 1.03, w - 0.05), Vector3(0.80, 0.60, 0.03), Vector3(1.9, 0.85, 0.24))
	for x: float in [-0.42, 0.0, 0.42]:
		SwampKit._beam(st, o + Vector3(x, 0.70, w + 0.04), o + Vector3(x, 1.36, w + 0.04), 0.07, SwampKit.ROTTEN * 0.6, rng)
	for y: float in [0.70, 1.03, 1.36]:
		SwampKit._beam(st, o + Vector3(-0.46, y, w + 0.04), o + Vector3(0.46, y, w + 0.04), 0.07 if y != 1.03 else 0.05, SwampKit.ROTTEN * 0.6, rng)
	for z: float in [-0.36, -0.18, 0.0, 0.18, 0.36]:
		SwampKit._box(st, Transform3D(Basis(), o + Vector3(w + 0.01, 0.80, z)), Vector3(0.05, 1.52, 0.17), Color(0.33, 0.28, 0.23), 11, 1.4, rng, 0.012)
	for y: float in [0.35, 1.25]:
		SwampKit._box(st, Transform3D(Basis(), o + Vector3(w + 0.05, y, 0)), Vector3(0.03, 0.06, 0.84), Color(0.35, 0.33, 0.30), 50, 1.0, rng)
	# the roof: straw in rows, lower in the middle of the ridge
	var ridge := tall + 1.25
	for s: float in [-1.0, 1.0]:
		for row in 7:
			var t := row / 6.0
			var z := -w - 0.35
			while z < w + 0.40:
				var sag := 0.20 * (1.0 - pow(absf(z) / w, 2.0)) * (1.0 - t)
				var y := lerpf(ridge, tall - 0.18, t) - sag + rng.randf_range(-0.03, 0.03)
				var x := s * lerpf(0.10, w + 0.50, t)
				var lean := Basis.from_euler(Vector3(rng.randf_range(-0.06, 0.06), 0, -s * 0.66))
				var moss := clampf(_patches.get_noise_2d(z * 9.0, x * 9.0 + 40.0) * 2.0 + 0.35, 0.0, 0.9)
				SwampKit._box(st, Transform3D(lean, o + Vector3(x, y, z)), Vector3(0.52, 0.13, 0.34), (Color(0.42, 0.37, 0.27).lerp(SwampKit.MOSSY, moss) * 1.7), 16, 1.2, rng, 0.035)
				z += 0.30
	for z: float in [-w, w]:  # the gables
		for k in 9:
			var x := lerpf(-w, w, k / 8.0)
			var high := (1.0 - absf(x) / (w + 0.3)) * 1.22
			SwampKit._box(st, Transform3D(Basis(), o + Vector3(x, tall + high * 0.5, z)), Vector3(0.34, high, 0.06), Color(0.42, 0.38, 0.32), 11, 1.4, rng, 0.012)
	SwampKit._beam(st, o + Vector3(0, ridge - 0.02, -w - 0.5), o + Vector3(0, ridge - 0.22, 0), 0.15, SwampKit.ROTTEN * 0.7, rng)
	SwampKit._beam(st, o + Vector3(0, ridge - 0.22, 0), o + Vector3(0, ridge - 0.02, w + 0.5), 0.15, SwampKit.ROTTEN * 0.7, rng)
	_lamp_box(st, o + Vector3(w + 0.55, 1.35, 0.80), rng)
	_show(st)
	grid.add(c + Vector2(w + 0.6, 0.8), Color(SwampKit.FIRE.x, SwampKit.FIRE.y, SwampKit.FIRE.z), 4.2, 1.0)
	grid.add(c + Vector2(0, w + 0.7), Color(SwampKit.FIRE.x, SwampKit.FIRE.y, SwampKit.FIRE.z) * 0.8, 3.4, 0.9)


## A dead tree: bare crooked limbs, moss in rags from the larger ones.
func _dead(q: Vector2, high: float, rng: RandomNumberGenerator) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var foot := on(q, -0.15)
	for i in 5:  # roots
		var a := TAU * (i + rng.randf_range(-0.3, 0.3)) / 5.0
		SwampKit._limb(st, foot + Vector3(0, 0.55, 0), Vector3(cos(a), -0.35, sin(a)), high * 0.17, high * 0.028, 0, rng)
	SwampKit._limb(st, foot, Vector3(rng.randf_range(-0.12, 0.12), 1, rng.randf_range(-0.12, 0.12)), high * 0.62, high * 0.040, 4, rng)
	_show(st)


