class_name WakeLayer
extends WorldLayer3D
## What the hero does to the water he wades in (owner, 31 December, on the rings that went out from him before: "they look like boring circles"): his legs
## push up a wave before them and leave a wake that opens behind him, the longer the faster he goes; each step splashes, froth trails off and thins; in
## a river all of it drifts away with the current, and where he stands in one the water piles up against him; in still water it calms down. The water really moves:
## a small field of waves round him (wake_sim.gdshader) that the sheets of water read (wake.gdshaderinc, RiverLayer, Water3D). It costs two passes over a
## small picture, and nothing while nobody is in the water. --wake=0 brings the rings back.

const SIDE := 208  # texels of the field to a side
const TEXEL := 0.0625  # units
const SPEED := 0.72  # units a second that a wave runs
const CURRENT := 0.55  # units a second (as river.gdshader draws it)
const DROPS := 96
const ROUND := 16.0  # seconds after which the drops' clock starts anew (an instance keeps its numbers in 16 bits)
const CALM := 6.0  # seconds after the last splash until the field rests

static var on := -1

var _fields: Array[SubViewport] = []
var _stuff: Array[ShaderMaterial] = []
var _turn := 0
var _at := Vector2.ZERO  # the field's corner, in cells
var _busy := 0.0  # seconds left
var _new := 0  # so many steps start from still water
var _feet: Array[int] = [-1, -1]
var _of: Skeleton3D
var _toes: Array[Vector2] = [Vector2.ZERO, Vector2.ZERO]
var _speeds: Array[Vector2] = [Vector2.ZERO, Vector2.ZERO]
var _up := [false, false]
var _was := Vector2.INF
var _shown := 0.0
var _now := 0.0
var _slot := 0
var _drops: MultiMesh
var _drop_stuff: ShaderMaterial
var _actors: ActorLayer
var _river: ShaderMaterial
var _water: Water3D
var _rng := RandomNumberGenerator.new()
var _stir := 0.0
var _flows := Vector2.ZERO


static func wanted() -> bool:
	if on < 0:
		on = int(World3DView.wanted() and not "--wake=0" in OS.get_cmdline_user_args())
	return on == 1


func setup(the_view: World3DView) -> void:
	super(the_view)
	if wanted():
		_build()


func _build() -> void:
	for i in 2:
		var v := SubViewport.new()
		v.size = Vector2i(SIDE, SIDE)
		v.disable_3d = true
		v.use_hdr_2d = true
		v.transparent_bg = true
		v.render_target_clear_mode = SubViewport.CLEAR_MODE_NEVER
		v.render_target_update_mode = SubViewport.UPDATE_DISABLED
		var r := ColorRect.new()
		r.size = Vector2(SIDE, SIDE)
		var m := ShaderMaterial.new()
		m.shader = preload("res://shaders/world3d/wake_sim.gdshader")
		r.material = m
		v.add_child(r)
		add_child(v)
		_fields.append(v)
		_stuff.append(m)
	for i in 2:
		_stuff[i].set_shader_parameter("before", _fields[1 - i].get_texture())
	var card := QuadMesh.new()
	_drop_stuff = ShaderMaterial.new()
	_drop_stuff.shader = preload("res://shaders/world3d/wake_drop.gdshader")
	_drop_stuff.render_priority = 3
	card.material = _drop_stuff
	_drops = MultiMesh.new()
	_drops.transform_format = MultiMesh.TRANSFORM_3D
	_drops.use_colors = true
	_drops.use_custom_data = true
	_drops.mesh = card
	_drops.instance_count = DROPS
	_drops.custom_aabb = AABB(Vector3(-4096, -64, -4096), Vector3(8192, 128, 8192))
	for i in DROPS:
		_drops.set_instance_color(i, Color(0, 0, 0, 0))
	var mi := MultiMeshInstance3D.new()
	mi.name = "Drops"
	mi.multimesh = _drops
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)


## How high the water stands over a place and which way it runs there: [height, current]; [] where there is none.
func _water_at(p: Vector2) -> Array:
	var c := Vector2i(p.floor())
	var high := Iso3D.up_of_px(Heights.level_px())
	var low := float(RollingHills.data().water)
	var ponds := world.generator.ponds
	if ponds != null and ponds.brooks != null and ponds.brooks.at(c) == 1:
		var best := []
		var near := INF
		for b in ponds.brooks.round_(Rect2(p - Vector2(0.5, 0.5), Vector2.ZERO)):
			var f := b.field(p - Vector2(0.5, 0.5))
			if f.x < near:
				near = f.x
				var i := clampi(int(f.y), 0, b.path.size() - 2)
				best = [(LandBrooks.Brook.along(b.land, f.y) - low) * high, (b.path[i] - b.path[i + 1]).normalized() * CURRENT * (0.5 + 0.5 * smoothstep(0.4, -1.0, f.x))]
		return best
	if view.ground != null and view.ground.kind_drawn(c) in [GroundBlend.WATER, GroundBlend.SWAMP_WATER, GroundBlend.SAND, GroundBlend.PEBBLE, GroundBlend.WET]:
		return [-low * high, Vector2.ZERO]
	return []


func step(delta: float) -> void:
	if _drops == null or delta <= 0.0:
		return
	_now = fmod(_now + delta, ROUND)
	if Boat3D.stirs():  # (the boat he is on has a field of its own)
		_busy = 0.0
		_shown = 0.0
		_drop_stuff.set_shader_parameter("now", _now)
		return
	if _actors == null:
		for l in view.layers:
			if l is ActorLayer:
				_actors = l
			elif l is Water3D:
				_water = l
			elif l is RiverLayer:
				_river = (l as RiverLayer).stuff()
	var origin := Vector2(Iso3D.origin)
	var a: Actor3D = _actors.bodies.get(hero) if _actors != null else null
	var legs: Array[Vector4] = [Vector4.ZERO, Vector4.ZERO, Vector4.ZERO, Vector4.ZERO]
	var more: Array[Vector4] = [Vector4.ZERO, Vector4.ZERO, Vector4.ZERO, Vector4.ZERO]
	var current := Vector2.ZERO
	var here := Vector2.INF
	if a != null and a.body != null and hero.visible and not a.lying and a.house == null and not Upstairs.is_upstairs(hero.cell):
		here = Vector2(a.position.x, a.position.z) + origin
		var water := _water_at(here)
		var deep: float = water[0] - a.position.y if not water.is_empty() else 0.0
		if deep > 0.02:
			current = water[1]
			if _busy <= 0.0 or _was == Vector2.INF or here.distance_to(_was) > 3.0:
				_new = 2
				_at = here - Vector2.ONE * SIDE * TEXEL * 0.5
			_busy = CALM
			_wade(a, here, deep, float(water[0]), current, delta, legs, more)
		elif _busy > 0.0:
			_last_current(here)
			current = _flows
	if not Fishing3D.stir.is_empty() and here != Vector2.INF:  # his float
		if _busy <= 0.0:
			_new = 2
			_at = here - Vector2.ONE * SIDE * TEXEL * 0.5
		_busy = CALM
		legs[3] = Fishing3D.stir[0]
		more[3] = Fishing3D.stir[1] * Vector4(1.0 / TEXEL, 1.0, 1.0, 1.0)
	_flows = current
	_was = here
	_busy -= delta
	_shown = move_toward(_shown, 1.0 if _busy > 0.0 else 0.0, delta * (4.0 if _busy > 0.0 else 1.0))
	_drop_stuff.set_shader_parameter("now", _now)
	if _busy <= 0.0:
		_show(Vector4.ZERO)
		return
	_move(here, current, delta, legs, more)


## One step of the field: it drifts with the water, and is moved on by whole texels so that he stays in its middle.
func _move(here: Vector2, current: Vector2, delta: float, legs: Array[Vector4], more: Array[Vector4]) -> void:
	var origin := Vector2(Iso3D.origin)
	_at += current * delta
	var off := (here - Vector2.ONE * SIDE * TEXEL * 0.5 - _at) / TEXEL if here != Vector2.INF else Vector2.ZERO
	var by := Vector2(signf(off.x) * floorf(absf(off.x)), signf(off.y) * floorf(absf(off.y))) if off.length() > 6.0 else Vector2.ZERO
	_at += by * TEXEL
	for i in 4:
		if more[i].x > 0.0:
			var p := (Vector2(legs[i].x, legs[i].y) - _at) / TEXEL
			legs[i].x = p.x
			legs[i].y = p.y
	var t := minf(delta, 0.05)
	var m := _stuff[_turn]
	m.set_shader_parameter("shift", by)
	m.set_shader_parameter("fresh", 1.0 if _new > 0 else 0.0)
	m.set_shader_parameter("wave", minf(pow(SPEED * t / TEXEL, 2.0), 0.62))
	m.set_shader_parameter("keep", exp(-t * 0.75))
	m.set_shader_parameter("froth_keep", exp(-t * 0.95))
	m.set_shader_parameter("legs", legs)
	m.set_shader_parameter("leg_more", more)
	_new = maxi(_new - 1, 0)
	_fields[_turn].render_target_update_mode = SubViewport.UPDATE_ONCE
	_show(Vector4(_at.x - origin.x, _at.y - origin.y, 1.0 / (SIDE * TEXEL), _shown))
	_turn = 1 - _turn


func _last_current(here: Vector2) -> void:  # (he is out of it: what he left behind drifts on)
	for d: Vector2 in [Vector2.ZERO, Vector2(1.5, 0), Vector2(-1.5, 0), Vector2(0, 1.5), Vector2(0, -1.5)]:
		var w := _water_at(here + d)
		if not w.is_empty() and w[1] != Vector2.ZERO:
			_flows = w[1]
			return


func _show(rect: Vector4) -> void:
	for m: ShaderMaterial in [_river, _water._sheets[0].material_override if _water != null else null, _water._sheets[1].material_override if _water != null else null]:
		if m != null:
			m.set_shader_parameter("wake_rect", rect)
			if rect.z > 0.0:
				m.set_shader_parameter("wake_map", _fields[_turn].get_texture())


## His legs in the water: where they are, which way they go through it, and what each step does.
func _wade(a: Actor3D, here: Vector2, deep: float, high: float, current: Vector2, delta: float, legs: Array[Vector4], more: Array[Vector4]) -> void:
	var places: Array[Vector2] = []
	var ways: Array[Vector2] = []
	var went := (here - _was) / delta if _was != Vector2.INF and here.distance_to(_was) < 1.0 else Vector2.ZERO
	var ride := a.horse != null
	var sk: Skeleton3D = a.body._skeleton
	if ride or sk == null:
		var ahead := Vector2(a.body.global_basis.z.x, a.body.global_basis.z.z).normalized()
		var across := Vector2(-ahead.y, ahead.x)
		for k: Vector2 in [Vector2(0.55, 0.16), Vector2(0.55, -0.16), Vector2(-0.55, 0.16), Vector2(-0.55, -0.16)]:
			places.append(here + ahead * k.x + across * k.y)
			ways.append(went * (1.0 + 0.6 * sin(_now * 9.0 + k.x * 3.0 + k.y * 9.0)))
	else:
		if sk != _of:
			_of = sk
			_feet = [a.body._find_bone(HeroFx.FEET[0]), a.body._find_bone(HeroFx.FEET[1])]
		for i in 2:
			var toe := sk.global_transform * sk.get_bone_global_pose(maxi(_feet[i], 0)).origin - global_position
			var at := Vector2(toe.x, toe.z) + Vector2(Iso3D.origin)
			if deep > 0.45:  # (to the thighs: these go through the water, not the feet)
				at = at.lerp(here, 0.45)
			var go := (at - _toes[i]) / delta if at.distance_to(_toes[i]) < 0.8 else Vector2.ZERO
			_toes[i] = at
			places.append(at)
			ways.append(go)
	_legs(places, ways, went, deep, high, current, delta, legs, more)


func _legs(places: Array[Vector2], ways: Array[Vector2], went: Vector2, deep: float, high: float, current: Vector2, delta: float, legs: Array[Vector4], more: Array[Vector4]) -> void:
	if places.size() == 2:
		for i in 2:
			var at := places[i]
			var go := ways[i]
			_speeds[i] = _speeds[i].lerp(go, 0.6)
			ways[i] = _speeds[i]
			var pace := went.length()
			if go.length() > maxf(1.6 * pace, 0.9):
				_up[i] = true
			elif _up[i] and go.length() < maxf(0.7 * pace, 0.5):
				_up[i] = false
				var hard := clampf(pace / 2.6, 0.35, 1.5) * lerpf(1.15, 0.65, smoothstep(0.1, 0.5, deep))
				more[i].z = -0.26 * hard
				_splash(at, went, high, hard)
	_stir -= delta
	for i in places.size():
		var v := (ways[i] - current).limit_length(5.0)
		var push := v * delta * lerpf(1.6, 1.7, smoothstep(0.05, 0.35, deep))
		var hard := v.length()
		legs[i] = Vector4(places[i].x, places[i].y, push.x, push.y)
		more[i].z += 0.085 * sin(_now * 15.0 + i * 2.1) * smoothstep(0.3, 1.2, hard) * smoothstep(0.03, 0.2, deep)  # (the water behind a leg swings to and fro: one ripple follows another)
		more[i].x = lerpf(0.105, 0.15, smoothstep(0.05, 0.5, deep)) / TEXEL
		more[i].y = clampf(hard - 0.35, 0.0, 3.0) * delta * 1.0 + (0.12 if more[i].z != 0.0 else 0.0)
		if places.size() == 4 and _stir <= 0.0 and went.length() > 0.5 and i == _rng.randi() % 4:
			_stir = 0.12
			more[i].z = -0.2
			_splash(places[i], went, high, clampf(went.length() / 2.6, 0.5, 1.8))
	if went.length() < 0.15 and _stir <= 0.0:  # he never stands quite still
		_stir = _rng.randf_range(0.7, 1.7)
		more[0].z = _rng.randf_range(-0.05, 0.05)


## Drops, thrown forward and to the sides.
func _splash(at: Vector2, went: Vector2, high: float, hard: float) -> void:
	for i in int(3.0 + 6.0 * hard):
		var way := Vector2.from_angle(_rng.randf() * TAU) * _rng.randf_range(0.2, 0.75) * (0.6 + 0.5 * hard) + went * _rng.randf_range(0.1, 0.5)
		var from := at + way.normalized() * 0.10
		_drops.set_instance_transform(_slot, Transform3D(Basis(), Vector3(from.x - Iso3D.origin.x, high + 0.02, from.y - Iso3D.origin.y)))
		_drops.set_instance_custom_data(_slot, Color(way.x, _rng.randf_range(0.7, 1.55) * (0.65 + 0.35 * hard), way.y, _now))
		_drops.set_instance_color(_slot, Color(_rng.randf_range(0.022, 0.055), 0, 0, 1))
		_slot = (_slot + 1) % DROPS


func shift(by: Vector3) -> void:
	super(by)
	if _drops != null:
		for i in DROPS:
			_drops.set_instance_color(i, Color(0, 0, 0, 0))
