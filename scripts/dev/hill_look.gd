extends Node3D
## The sample hill: rolling land, ledges, a sunken stream, pines, and a hero whose steps move grass and water.
##   godot --path . --resolution 900x1400 res://scenes/hill_look.tscn -- --shot=/tmp/hill [--looks=day,golden,night,blocky] [--zoom=1.3] [--at=u,v] [--hero=0.4]
##   ... --film=/tmp/film/f_ --seconds=8 --fps=24 [--from=0.2 --to=0.6]: the pictures of a walk along the hero's way
## u: units to the right on the screen, v: towards the viewer, both from the middle of the scene.

const LOOKS := {"day": [11.0, 0.0], "golden": [18.0, 0.0], "night": [22.0, 0.0], "blocky": [11.0, 0.0625], "morning": [8.0, 0.0]}
const STRIDE := 4.35  # units a second at which the clip "run" does not slide (measured from its feet)
const MIDDLE := Vector2(24, 24)
const BASE := 2.0  # levels: the plain
const WATER := 1.28  # levels: the stream's face
const PATH: Array[Vector2] = [Vector2(-9, -40), Vector2(-4.5, -31), Vector2(-1, -23), Vector2(3.2, -15.5), Vector2(2.6, -8), Vector2(-3, -2.5), Vector2(-5.2, 3), Vector2(-1.5, 7.2), Vector2(4.5, 6.6), Vector2(11, 3), Vector2(20, 1)]
const STREAM: Array[Vector2] = [Vector2(-24, 13), Vector2(-13, 17), Vector2(-7, 14.2), Vector2(-1.5, 15.5), Vector2(4, 19), Vector2(9, 16.5), Vector2(15, 12), Vector2(26, 9)]
## Where the hero goes: down the path, through long grass, into the water and along it.
const WALK: Array[Vector2] = [Vector2(2.6, -8), Vector2(-0.4, -4.4), Vector2(-3.6, -1.6), Vector2(-3.4, 2.6), Vector2(-0.8, 5.4), Vector2(1.2, 9.0), Vector2(0.4, 12.6), Vector2(0.6, 15.9), Vector2(3.6, 18.6), Vector2(6.8, 18.2)]
## middle, radius, levels
const HILLS: Array = [[Vector2(-6.2, -13), 7.4, 4.6], [Vector2(9.0, -4.0), 6.2, 3.3], [Vector2(8.5, -25), 8.8, 5.2], [Vector2(-8, 25.5), 6.6, 3.0], [Vector2(8.5, 27), 7.0, 2.6], [Vector2(-10.5, 6.5), 5.0, 2.2], [Vector2(0.8, 1.2), 4.0, 1.1], [Vector2(-9, -30), 7, 2.4]]
## Ledges: middle, half their length, levels, how they are bent, turned
const LEDGES: Array = [[Vector2(-6.0, -8.6), 3.4, 1.55, 0.07, 0.10], [Vector2(8.4, 0.4), 2.7, 1.35, 0.09, -0.16], [Vector2(7.0, -18.6), 3.6, 1.7, 0.06, -0.08], [Vector2(-7.4, 22.0), 2.4, 1.1, 0.08, 0.05]]

var args := {}
var water_at := WATER  # levels
var clock := SkyClock.new()
var grid := LightGrid.new()
var cam := Camera3D.new()
var ground: Ground3D
var water: MeshInstance3D
var hero: Actor3D
var _path := Curve2D.new()
var _stream := Curve2D.new()
var _walk := Curve2D.new()
var _wave := FastNoiseLite.new()
var _patches := FastNoiseLite.new()
var _rings: Array[Vector4] = []
var _next_step := 0.0
var _cache := {}


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		var kv := a.trim_prefix("--").split("=", true, 1)
		args[kv[0]] = kv[1] if kv.size() > 1 else "1"
	var we := WorldEnvironment.new()
	we.environment = SkyClock.film()
	add_child(we)
	clock.environment = we.environment
	clock.sun = SkyClock.make_sun()
	clock.live_sun = true
	add_child(clock.sun)
	add_child(grid)
	add_child(cam)
	Quality3D.apply(int(args.get("quality", "4")), get_viewport(), clock, grid)
	_lines()
	_wave.frequency = 0.055
	_wave.seed = 4
	_patches.frequency = 0.085
	_patches.seed = 11
	for i in 16:
		_rings.append(Vector4.ZERO)
	Iso3D.origin = Vector2i.ZERO
	ground = Ground3D.new()
	ground.land_at = land
	ground.length_at = _length
	add_child(ground)
	ground.setup_made(Rect2i(-1, -1, 5, 5), _kind)
	ground.work(MIDDLE, 0)
	_water()
	water.visible = not args.has("dry")
	_rocks()
	_plants()
	_hero()
	_finish()
	if args.has("film"):
		await _film()
	else:
		await _stills()
	get_tree().quit()


func _finish() -> void:
	grid.strength = 0.0


func _lines() -> void:
	_smooth(_path, PATH)
	_smooth(_stream, STREAM)
	_smooth(_walk, WALK)


## Where the feet are at a place, and what else moves with time (the swamp has its own).
func _foot(q: Vector2) -> Vector3:
	return on(q)


func _pass(_delta: float) -> void:
	pass


static func _smooth(curve: Curve2D, points: Array[Vector2]) -> void:
	for i in points.size():
		var way := (points[mini(i + 1, points.size() - 1)] - points[maxi(i - 1, 0)]) / 6.0
		curve.add_point(points[i], -way, way)


## Place in cells -> (u, v), and back.
static func uv(place: Vector2) -> Vector2:
	var q := place - MIDDLE
	return Vector2(q.x - q.y, q.x + q.y) * 0.70710678


static func cells(q: Vector2) -> Vector2:
	return MIDDLE + Vector2(q.x + q.y, q.y - q.x) * 0.70710678


func _off(curve: Curve2D, q: Vector2) -> float:
	return q.distance_to(curve.get_closest_point(q))


## The land's height at a place, in levels.
func land(place: Vector2) -> float:
	if _cache.has(place):
		return _cache[place]
	var q := uv(place)
	var h := BASE
	for hill: Array in HILLS:
		var d: float = q.distance_to(hill[0]) / hill[1]
		h += float(hill[2]) * exp(-d * d * 1.7)
	h += _wave.get_noise_2dv(place) * 0.8
	for l: Array in LEDGES:
		var s := (q - (l[0] as Vector2)).rotated(-float(l[4]))
		var along := absf(s.x) / float(l[1])
		if along < 1.5:
			var front := s.y - s.x * s.x * float(l[3]) * -1.0 + _wave.get_noise_1d(q.x * 9.0) * 0.5
			var up := 1.0 - smoothstep(-0.35, 0.35, front)
			up *= smoothstep(-6.0, -1.0, front)  # it runs out into the hill behind
			h += float(l[2]) * up * (1.0 - smoothstep(0.62, 1.25, along))
	var wet := _off(_stream, q) + _wave.get_noise_2dv(place * 3.0) * 0.45
	var bed := WATER - 0.52 + 0.10 * _wave.get_noise_2dv(place * 5.0)
	var bank := lerpf(BASE - 0.10, h, smoothstep(2.6, 7.0, wet))
	h = lerpf(bed, bank, smoothstep(0.55, 2.7, wet))
	_cache[place] = h
	return h


func _kind(c: Vector2i) -> int:
	var q := uv(Vector2(c) + Vector2(0.5, 0.5))
	var wet := _off(_stream, q)
	if wet < 1.35:
		return GroundBlend.PEBBLE
	if wet < 2.05 + _wave.get_noise_2dv(Vector2(c) * 2.0):
		return GroundBlend.SAND
	if _off(_path, q) < 0.95:
		return GroundBlend.DIRT
	return GroundBlend.BLOOM


func _length(c: Vector2i) -> int:
	var place := Vector2(c) + Vector2(0.5, 0.5)
	var q := uv(place)
	var near := minf(_off(_path, q), _off(_stream, q) - 1.2)
	var n := _patches.get_noise_2dv(place)
	if near > 1.7 and n > 0.12:
		return Grass3D.TALL
	return Grass3D.LAWN if near < 1.6 or n < -0.28 else Grass3D.MEADOW


func on(q: Vector2, up := 0.0) -> Vector3:
	var c := cells(q)
	return Vector3(c.x, ground.height_at(c) + up, c.y)


func _water() -> void:
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/world3d/water.gdshader")
	for k: String in ["heights", "level_high", "noise"]:
		m.set_shader_parameter(k, ground.material.get_shader_parameter(k))
	m.set_shader_parameter("origin", Vector2.ZERO)
	var plane := PlaneMesh.new()
	plane.size = Vector2(80, 80)
	water = MeshInstance3D.new()
	water.mesh = plane
	water.material_override = m
	water.position = Vector3(24, water_at * ground._level_high, 24)
	water.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(water)


func _rock(q: Vector2, size: Vector3, dice: int, sunk := 0.3, moss := 0.5, turn := NAN) -> void:
	var mi := MeshInstance3D.new()
	mi.mesh = Rock3D.mesh(size, dice, moss)
	mi.material_override = _stone
	mi.position = on(q, size.y * (1.0 - 2.0 * sunk) * 0.75)
	mi.rotation.y = turn if not is_nan(turn) else dice * 1.7
	add_child(mi)

var _stone: ShaderMaterial


func _rocks() -> void:
	_stone = SetLibrary.outside(SetLibrary.set_material())
	_stone.set_shader_parameter("stored", false)
	var rng := RandomNumberGenerator.new()
	rng.seed = 3
	var n := 100
	for l: Array in LEDGES:  # blocks side by side along each ledge, two rows deep
		var x := -float(l[1]) * 1.02
		while x < float(l[1]) * 1.02:
			var wide := rng.randf_range(0.8, 1.5)
			var low := 1.0 - 0.55 * pow(absf(x) / float(l[1]), 2.0)
			var high := float(l[2]) * ground._level_high * 0.72 * low * rng.randf_range(0.80, 1.12)
			var y := -x * x * float(l[3]) - 0.02
			var q := (l[0] as Vector2) + Vector2(x + wide * 0.5, y).rotated(float(l[4]))
			var foot := on(q + Vector2(0, 0.55))
			var mi := MeshInstance3D.new()
			mi.mesh = Rock3D.mesh(Vector3(wide * 0.80, high * 1.25, rng.randf_range(0.55, 0.8)), n, 0.75, 9, true)
			mi.material_override = _stone
			var c := cells(q)
			mi.position = Vector3(c.x, foot.y + high * 0.30, c.y)
			mi.rotation = Vector3(rng.randf_range(-0.06, 0.06), PI * 0.25 + rng.randf_range(-0.35, 0.35), rng.randf_range(-0.08, 0.08))
			add_child(mi)
			n += 1
			if rng.randf() < 0.55:  # what has broken off lies before it
				_rock(q + Vector2(rng.randf_range(-0.4, 0.4), rng.randf_range(0.8, 1.7)), Vector3(0.22, 0.17, 0.2) * rng.randf_range(0.7, 1.6), n, 0.3, 0.3)
				n += 1
			x += wide * 0.80
	for r: Array in [[Vector2(-4.2, 5.7), 0.5], [Vector2(4.6, -11.5), 0.62], [Vector2(5.5, 9.8), 0.45], [Vector2(-7.2, -2.2), 0.55], [Vector2(-1.4, -14.5), 0.4]]:
		_rock(r[0], Vector3(1.0, 0.72, 0.85) * float(r[1]), n, 0.25, 0.8)
		_rock((r[0] as Vector2) + Vector2(0.75, 0.5) * float(r[1]) * 1.3, Vector3(0.5, 0.36, 0.45) * float(r[1]), n + 1, 0.25, 0.5)
		n += 2
	var many := 0
	while many < 120:  # stones of the stream, most of them at its edge
		var f := rng.randf_range(0.18, 0.86) * _stream.get_baked_length()
		var at := _stream.sample_baked(f)
		var side := 1.0 if rng.randf() < 0.5 else -1.0
		var out := lerpf(0.25, 2.3, pow(rng.randf(), 0.55)) * side
		var ahead := (_stream.sample_baked(f + 0.2) - at).normalized()
		var size := 0.07 + 0.26 * pow(rng.randf(), 3.0)
		_rock(at + Vector2(-ahead.y, ahead.x) * out, Vector3(1.0, 0.62, 0.8) * size * rng.randf_range(0.85, 1.25), 900 + many % 24, 0.25, 0.25, rng.randf() * TAU)
		many += 1


func _plants() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 8
	var pines: Array[ArrayMesh] = []
	for i in 4:
		pines.append(Conifer3D.mesh([6.6, 5.6, 4.6, 3.2][i], 20 + i))
	for p: Array in [[Vector2(-7.6, -16.5), 0], [Vector2(-5.4, -18.4), 1], [Vector2(-9.2, -14.2), 1], [Vector2(-8.6, -19.5), 0], [Vector2(-3.6, -16.4), 3], [Vector2(9.0, -28), 0], [Vector2(6.6, -26.5), 1], [Vector2(5.2, -29), 0], [Vector2(8.4, -23.5), 2],
			[Vector2(10.4, -6.2), 1], [Vector2(8.6, -8.4), 0], [Vector2(6.9, -6.6), 3], [Vector2(-9.2, 24.8), 1], [Vector2(-7.0, 27.4), 0], [Vector2(8.2, 25.2), 1], [Vector2(6.0, 28.2), 2], [Vector2(10.2, 28.5), 0], [Vector2(-2.6, -28), 2], [Vector2(-10.6, 7.8), 2], [Vector2(-11.5, 5.2), 1]]:
		var mi := MeshInstance3D.new()
		mi.mesh = pines[p[1]]
		mi.material_override = Conifer3D.material()
		mi.position = on(p[0], -0.05)
		mi.rotation.y = rng.randf() * TAU
		mi.scale = Vector3.ONE * rng.randf_range(0.9, 1.1)
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
		add_child(mi)
	var trees := Pieces3D.new()
	add_child(trees)
	for p: Array in [[Vector2(6.8, 11.6), "tr_oak_b"]]:
		trees.put(p[1], on(p[0]), 40.0)
	trees.build()
	# a few flowers, in small groups
	for g: Array in [[Vector2(-0.6, -0.4), Color(0.95, 0.92, 0.85)], [Vector2(5.6, 3.2), Color(0.42, 0.26, 0.72)], [Vector2(-7.6, 0.2), Color(0.95, 0.72, 0.14)], [Vector2(-1.2, 10.8), Color(0.95, 0.92, 0.85)], [Vector2(0.2, -11.8), Color(0.95, 0.72, 0.14)], [Vector2(-5.4, 10.4), Color(0.42, 0.26, 0.72)]]:
		for i in 9:
			var q: Vector2 = g[0] + Vector2(rng.randfn(0.0, 0.7), rng.randfn(0.0, 0.8))
			if _off(_path, q) < 1.3 or _off(_stream, q) < 2.6:
				continue
			_flower(q, g[1], rng)


func _flower(q: Vector2, colour: Color, rng: RandomNumberGenerator) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var high := rng.randf_range(0.26, 0.42)
	var tip := Vector3(rng.randf_range(-0.05, 0.05), high, rng.randf_range(-0.05, 0.05))
	var put := func(p: Vector3, c: Color) -> void:
		c = c.srgb_to_linear() * 1.7
		c.a = 23.5 / 64.0
		st.set_color(c)
		st.set_normal(Vector3.UP)
		st.set_uv(Vector2(p.x, p.z))
		st.add_vertex(p)
	var w := Vector3(0.7071, 0, -0.7071) * 0.008
	for p: Vector3 in [-w, tip + w, w, -w, tip - w, tip + w]:
		put.call(p, Color(0.22, 0.36, 0.12))
	for i in 6:
		var a := TAU * i / 6.0
		var out := Vector3(cos(a), 0.25, sin(a)) * 0.085
		var s := Vector3(-sin(a), 0.0, cos(a)) * 0.036
		for p: Vector3 in [Vector3.ZERO, out + s, out - s, Vector3.ZERO, out - s, out + s]:
			put.call(tip + p, colour)
	for i in 5:
		var a := TAU * i / 5.0
		var b := TAU * (i + 1) / 5.0
		for p: Vector3 in [Vector3(0, 0.022, 0), Vector3(cos(b), 0.6, sin(b)) * 0.018, Vector3(cos(a), 0.6, sin(a)) * 0.018, Vector3(0, 0.022, 0), Vector3(cos(a), 0.6, sin(a)) * 0.018, Vector3(cos(b), 0.6, sin(b)) * 0.018]:
			put.call(tip + p, Color(0.80, 0.55, 0.10))
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	mi.material_override = _stone
	mi.position = on(q)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)


func _hero() -> void:
	hero = Actor3D.new("hero")
	add_child(hero)
	hero.clock = clock
	hero.dress(false, HeroLook.dress({"weapon": "sword:iron_ore"}, "plate", false), "short")
	hero.play("stance")
	_stand(float(args.get("hero", "0.5")))


## Puts the hero at a share of the walk; returns whether he wades.
func _stand(share: float) -> bool:
	var far := share * _walk.get_baked_length()
	var q := _walk.sample_baked(far, true)
	var way := _walk.sample_baked(far + 0.35, true) - _walk.sample_baked(far - 0.35, true)
	hero.place = _foot(q)
	if way.length() > 1e-4:  # on the screen v is half as long; rows 0 to 7 = W, NW, N, NE, E, SE, S, SW
		hero.heading = PI * 0.75 - atan2(way.y, way.x)
		hero.facing = posmod(roundi(atan2(way.y, way.x) / (PI / 4.0)) + 4, 8)
	RenderingServer.global_shader_parameter_set("w3_hero", Vector4(hero.place.x, hero.place.y, hero.place.z, 1.0))
	return hero.place.y < water.position.y - 0.04


func _aim(q: Vector2, zoom: float) -> void:
	Iso3D.aim(cam, on(q), 1280.0 / (ArtScale.zoom(0.7143) * zoom))
	cam.current = true


func _look(look: String) -> void:
	var l: Array = LOOKS[look]
	RenderingServer.global_shader_parameter_set("w3_voxel", l[1])
	clock.apply(clock.at(l[0]))


func _stills() -> void:
	var at := Vector2(0, 0)
	if args.has("at"):
		at = Vector2(float(String(args.at).get_slice(",", 0)), float(String(args.at).get_slice(",", 1)))
	if args.has("hero"):
		hero.play("run")
		if _stand(float(args.hero)):
			_rings_behind(float(args.hero))
	for look: String in String(args.get("looks", "day")).split(","):
		_look(look)
		_aim(at, float(args.get("zoom", "1.3")))
		for i in 6:
			hero.step(0.07)
			grid.step(0.1, cells(at))
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var file := "%s_%s.png" % [args.get("shot", "/tmp/hill"), look]
		get_viewport().get_texture().get_image().save_png(file)
		print("SHOT ", file)


func _rings_behind(share: float) -> void:
	for i in 5:
		var q := _walk.sample_baked(share * _walk.get_baked_length() - i * 0.75, true)
		var p := _foot(q)
		_rings[i] = Vector4(p.x, p.z, i * 0.32 + 0.05, 1.0 if p.y < water.position.y - 0.03 else 0.0)
	_send_rings()


func _send_rings() -> void:
	(water.material_override as ShaderMaterial).set_shader_parameter("rings", _rings)


func _film() -> void:
	_look(String(args.get("looks", "day")))
	var fps := float(args.get("fps", "24"))
	var frames := int(float(args.get("seconds", "8")) * fps)
	var from := float(args.get("from", "0.0"))
	var to := float(args.get("to", "1.0"))
	hero.play("run")
	var view := Vector2.INF
	var slot := 0
	var share := from
	for i in frames:
		var before := hero.place.y
		var wading := _stand(share)
		var climb := (hero.place.y - before) * fps  # units a second: slower uphill and in water
		var speed := 1.0 / (1.0 + maxf(climb, 0.0) * 0.35) * (0.7 if wading else 1.0)
		var pace := float(args.get("pace", "3.6")) * speed  # units a second
		share += pace / fps / _walk.get_baked_length()
		if share >= to:
			frames = i
			break
		hero.body._anim_player.speed_scale = pace / STRIDE  # his feet stand still on the ground
		for k in 16:
			if _rings[k].w > 0.0:
				_rings[k].z += 1.0 / fps
				if _rings[k].z > 3.2:
					_rings[k].w = 0.0
		_next_step -= 1.0 / fps
		if wading and _next_step <= 0.0:
			_next_step = 0.26
			_rings[slot] = Vector4(hero.place.x, hero.place.z, 0.0, 1.0)
			slot = (slot + 1) % 16
		_send_rings()
		var q := uv(Vector2(hero.place.x, hero.place.z)) + Vector2(0, -0.8)
		view = q if view == Vector2.INF else view.lerp(q, 0.10)
		_aim(view, float(args.get("zoom", "1.9")))
		hero.step(1.0 / fps)
		grid.step(1.0 / fps, cells(view))
		_pass(1.0 / fps)
		if i < int(args.get("skip", "0")):  # (only a part of the film is wanted)
			continue
		await RenderingServer.frame_post_draw
		if i > int(args.get("skip", "0")):
			get_viewport().get_texture().get_image().save_jpg("%s%04d.jpg" % [args.film, i], 0.92)
	print("FILM ", frames)
