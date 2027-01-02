class_name AmbientLife
extends WorldLayer3D
## What moves in a view when nobody walks there (docs/plans/world_rebuild, S2-19; GUIDE.md 6.1, rule 7): leaves that come down from the trees,
## moths round the lamps at night, and by day a few pigeons that walk about and peck until the hero comes near. Only to look at: the game knows
## nothing of it. Four draw calls at most, everything that moves is moved by its shader; numbers in data/world3d/ambient.json.

const ABOUT := "res://data/world3d/ambient.json"
const BARE: Array[int] = [GroundBlend.COBBLE, GroundBlend.ROAD, GroundBlend.DIRT, GroundBlend.PAVED, Ground3D.MAIN_STREET, Ground3D.SIDE_STREET, Ground3D.YARD, Ground3D.MARKET]
const LOST := 14.0  # cells from the hero: the flock is out of the picture
const LOOK := 0.7  # seconds from one choice of trees and lamps to the next

static var _cfg := {}
static var _bird: ArrayMesh

var _leaves: MultiMeshInstance3D
var _moths: MultiMeshInstance3D
var _birds: MultiMeshInstance3D
var _shades: MultiMeshInstance3D  # the dark under each bird
var _clock := 0.0
var _wait := 0.0
var _rng := RandomNumberGenerator.new()
var _plants: Plants3D
var day: WildDay  # null: switched off
var _keeper: LampKeeper
var _houses: SetLayer
var flock := ""  # what the birds do: "" nowhere, "come", "sit", "go"
var _since := 0.0
var _until := 3.0
var _spot := Vector2.ZERO  # the middle of the flock, in cells of the world


static func cfg() -> Dictionary:
	if _cfg.is_empty():
		_cfg = JSON.parse_string(FileAccess.get_file_as_string(ABOUT))
	return _cfg


func setup(the_view: World3DView) -> void:
	super(the_view)
	_rng.seed = hash([world.generator.world_seed, "ambient"])
	_leaves = _swarm(int(cfg().leaves.trees) * int(cfg().leaves.each), _quad(), "fx_leaves", {})
	_moths = _swarm(int(cfg().moths.lamps) * int(cfg().moths.each), _quad(), "fx_points", {"way": 3, "room": Vector3(0.34, 0.34, 0.34), "dot_size": 0.055, "tone": Color(0.95, 0.80, 0.55)})
	_birds = _swarm(int(cfg().birds.most), bird(), "fx_birds", {})
	_shades = _swarm(int(cfg().birds.most), _quad(), "fx_birds_shade", {})
	if WildDay.wanted():
		day = WildDay.new()
		add_child(day)
		day.setup(the_view)
	for i in int(cfg().birds.most):  # (the same dice: they go where their birds go)
		_shades.multimesh.set_instance_custom_data(i, _birds.multimesh.get_instance_custom_data(i))


static func _quad() -> QuadMesh:
	var q := QuadMesh.new()
	q.size = Vector2.ONE
	return q


func _swarm(n: int, mesh: Mesh, shader: String, about: Dictionary) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = mesh
	mm.instance_count = n
	for i in n:
		mm.set_instance_custom_data(i, Color((i + _rng.randf() * 0.5) / n, _rng.randf(), _rng.randf(), _rng.randf()))
	mm.visible_instance_count = 0
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = mm
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/world3d/%s.gdshader" % shader)
	for k: String in about:
		m.set_shader_parameter(k, about[k])
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.visible = false
	mi.custom_aabb = AABB(Vector3(-40.0, -5.0, -40.0), Vector3(80.0, 20.0, 80.0))  # (chosen by place already; most of the way it goes is known to the shader alone)
	add_child(mi)
	return mi


func shift(_by: Vector3) -> void:
	_wait = 0.0  # (all places are set anew)
	if day != null:
		day.shift(_by)


func step(delta: float) -> void:
	var on := bool(cfg().on) and not hero.in_dungeon() and view.house_at(hero.cell) == null and Quality3D.step > 0
	_wait -= delta
	var at := view.place_of(hero)
	if _wait <= 0.0:
		_wait = LOOK
		for swarm: MultiMeshInstance3D in [_leaves, _moths, _birds, _shades]:  # (they are drawn round the hero, wherever the origin lies)
			swarm.custom_aabb = AABB(at - swarm.position - Vector3(40.0, 10.0, 40.0), Vector3(80.0, 30.0, 80.0))
		_choose_leaves(at, on)
		_choose_moths(at, on)
	_step_birds(delta, at, on)
	if day != null:
		day.step(delta, on)


func _choose_leaves(at: Vector3, on: bool) -> void:
	var c: Dictionary = cfg().leaves
	var near: Array = []
	if on:
		if _plants == null:
			for l in view.layers:
				if l is PieceLayer:
					_plants = (l as PieceLayer)._plants
		if _plants != null:
			near = _plants.trees_near(at, float(c.reach))
	near.resize(mini(near.size(), int(c.trees)))
	var mm := _leaves.multimesh
	var n := 0
	for t: Array in near:
		for i in int(c.each):
			mm.set_instance_transform(n, Transform3D(Basis.from_scale(Vector3(t[1], t[2], t[1])), t[0]))
			n += 1
	mm.visible_instance_count = n
	_leaves.visible = n > 0


func _choose_moths(at: Vector3, on: bool) -> void:
	var c: Dictionary = cfg().moths
	var near: Array = []
	if on and float(view.clock.now.get("lamps", 0.0)) > float(c.dark):
		if _keeper == null:
			for l in view.layers:
				if l is LampKeeper:
					_keeper = l
		var o := Vector2(Iso3D.origin)
		for f in _keeper.flames if _keeper != null else []:
			var p: Vector2 = f.at - o
			var d := p.distance_to(Vector2(at.x, at.z))
			if f.tended and f.number >= 0 and d < float(c.reach):  # (street lamps and lanterns: an open fire would have them)
				near.append([d, Vector3(p.x, view.foot_at(f.at) + f.high, p.y)])
	near.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	near.resize(mini(near.size(), int(c.lamps)))
	var mm := _moths.multimesh
	var n := 0
	for l: Array in near:
		for i in int(c.each):
			mm.set_instance_transform(n, Transform3D(Basis.IDENTITY, l[1]))
			n += 1
	mm.visible_instance_count = n
	_moths.visible = n > 0


# --- pigeons ---------------------------------------------------------------------------------------------------------------------

func _step_birds(delta: float, at: Vector3, on: bool) -> void:
	var c: Dictionary = cfg().birds
	_since += delta
	var by_day := view.hour > float(c.from) and view.hour < float(c.to)
	var me := Vector2(at.x, at.z) + Vector2(Iso3D.origin)
	var off := me.distance_to(_spot)
	if flock != "" and off > LOST:  # (he has jumped, or walked on)
		_say("")
		_until = 1.0
	match flock:
		"":
			if on and by_day and _since > _until:
				_since = 0.0
				_until = 0.3
				if _settle(me):
					flock = "come"
		"come":
			if _since > float(c.air):
				_say("sit")
				_until = _rng.randf_range(c.stay[0], c.stay[1])
		"sit":
			if off < float(c.shy) or _since > _until or not on or not by_day:
				_fly((_spot - me).normalized() if off < 6.0 else Vector2.from_angle(_rng.randf() * TAU))
				_say("go")
		"go":
			if _since > float(c.air):
				_say("")
				_until = _rng.randf_range(c.away[0], c.away[1])
	_birds.visible = flock != "" and on
	if _birds.visible:
		_birds.position = Vector3(_spot.x - Iso3D.origin.x, 0.0, _spot.y - Iso3D.origin.y)
		_shades.position = _birds.position
		_clock = fmod(_clock + delta, 3600.0)
		_tell("gone", {"come": float(c.air) - _since, "go": _since}.get(flock, 0.0))
		_tell("time", _clock)
	_shades.visible = _birds.visible


func _say(what: String) -> void:
	flock = what
	_since = 0.0


func _fly(way: Vector2) -> void:
	_tell("away", way if way.length() > 0.1 else Vector2.RIGHT)


func _tell(what: String, value: Variant) -> void:
	for m in [_birds, _shades]:
		(m.material_override as ShaderMaterial).set_shader_parameter(what, value)


const WALKS := 3  # cells: how far from the middle of their flock they get on foot, and a little more


## Looks for an open place in the picture, a few steps from the hero. False when this one was none: tried again soon.
func _settle(me: Vector2) -> bool:
	var c: Dictionary = cfg().birds
	var mid := (me + Vector2.from_angle(_rng.randf() * TAU) * _rng.randf_range(c.near[0], c.near[1])).floor()
	if by_crops(world.generator, Vector2i(mid), Farming.taken(hero)):
		return false
	for y in range(-1, 2):
		for x in range(-1, 2):
			var c_ := Vector2i(mid) + Vector2i(x, y)
			if not is_open(world.generator, c_) or not view.ground.kind_drawn(c_) in BARE:
				return false
			if _hidden(mid + Vector2(0.5, 0.5) + Vector2(x, y) * 2.3):  # (further than they walk about: eaves reach out over the walls)
				return false
	for high: float in [0.0, 1.2, 2.4]:  # (nor behind a street lamp: so much nearer to the camera it stands)
		if view.lamps != null and view.lamps.by_lamp(mid + Vector2(0.5, 0.5) + Vector2.ONE * high, 1.7):
			return false
	_spot = mid + Vector2(0.5, 0.5)
	var many := _rng.randi_range(int(c.least), int(c.most))
	var mm := _birds.multimesh
	for i in many:
		var p := Vector2.from_angle((i + _rng.randf() * 0.7) * TAU / many) * _rng.randf_range(0.25, 1.0)
		var t := Transform3D(Basis.from_scale(Vector3.ONE * float(c.size)), Vector3(p.x, view.foot_at(_spot + p) + 0.02, p.y))
		mm.set_instance_transform(i, t)
		_shades.multimesh.set_instance_transform(i, t)
	mm.visible_instance_count = many
	_shades.multimesh.visible_instance_count = many
	_fly(Vector2.from_angle(_rng.randf() * TAU))
	return true


## Does a house or a wall stand before this place?
func _hidden(place: Vector2) -> bool:
	if _houses == null:
		for l in view.layers:
			if l is SetLayer:
				_houses = l
	if _houses == null:
		return false
	var p := Vector3(place.x, view.foot_at(place) + 0.15, place.y)
	return _houses.covers.any(func(c: ScreenSieve.Cover) -> bool: return c.hides(p))


## Does something planted grow here, or so near that they would walk into it: a town's field, or what the hero has sown (owner 2026-12-28:
## no birds in a planted field)?
static func by_crops(gen: WorldGenerator, cell: Vector2i, sown: Dictionary) -> bool:
	for y in range(-WALKS, WALKS + 1):
		for x in range(-WALKS, WALKS + 1):
			var c := cell + Vector2i(x, y)
			if sown.has(c) or TerrainArt.field_tile(gen, c) != TerrainArt.NONE:
				return true
	return false


## Ground that pigeons come down on: a street, a square, a path or a yard (BARE: in grass they would not be seen).
static func is_open(gen: WorldGenerator, cell: Vector2i) -> bool:
	return gen.is_walkable(cell) and not gen.structures.has(cell) and String(cfg().birds.biomes).contains(WorldGenerator.Biome.keys()[gen.biome_at(cell)].to_lower())


## A pigeon of 0.34 units, looking along z: rings from the tail to the beak, two wings laid along its flanks, a tail and two legs
## (fx_birds.gdshader says how its colours are read).
static func bird() -> ArrayMesh:
	if _bird != null:
		return _bird
	var grey := Color(0.060, 0.072, 0.098)
	var dark := Color(0.010, 0.012, 0.018)
	var green := Color(0.014, 0.085, 0.050)
	var violet := Color(0.090, 0.030, 0.090)
	var bill := Color(0.10, 0.09, 0.09)
	# how far forward, how high, how wide and how tall by half, its colour, neck and head
	var rings: Array = [[-0.125, 0.090, 0.012, 0.008, Color(0.20, 0.21, 0.23), false], [-0.085, 0.090, 0.034, 0.026, Color(0.15, 0.16, 0.18), false], [-0.04, 0.090, 0.047, 0.042, grey, false],
		[0.01, 0.094, 0.052, 0.050, grey, false], [0.05, 0.104, 0.047, 0.052, grey.lerp(violet, 0.6), false], [0.078, 0.122, 0.035, 0.042, violet, true], [0.095, 0.146, 0.025, 0.032, green, true],
		[0.104, 0.168, 0.021, 0.023, green.lerp(dark, 0.6), true], [0.120, 0.180, 0.021, 0.021, dark * 1.5, true], [0.136, 0.178, 0.015, 0.016, dark * 1.5, true], [0.143, 0.175, 0.007, 0.007, Color(0.22, 0.21, 0.20), true],
		[0.149, 0.173, 0.005, 0.005, bill, true], [0.166, 0.166, 0.001, 0.001, bill, true]]
	const AROUND := 8
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var put := func(at: Vector3, n: Vector3, tone: Color, what: float, uv := Vector2.ZERO, uv2 := Vector2.ZERO) -> void:
		st.set_color(Color(tone, what))
		st.set_uv(uv)
		st.set_uv2(uv2)
		st.set_normal(n)
		st.add_vertex(at)
	for k in rings.size() - 1:
		for i in AROUND:
			for q: Array in [[k, i], [k + 1, i], [k + 1, i + 1], [k, i], [k + 1, i + 1], [k, i + 1]]:
				var ring: Array = rings[q[0]]
				var a := TAU * float(q[1]) / AROUND
				put.call(Vector3(cos(a) * ring[2], ring[1] + sin(a) * ring[3], ring[0]), Vector3(cos(a), sin(a), 0.0), ring[4], 0.75 if ring[5] else 1.0)
	for side: float in [-1.0, 1.0]:  # an eye: orange, on a dark head
		var e := Vector3(side * 0.0205, 0.184, 0.122)
		for t: Array in [[0.0, 0.006], [-0.005, -0.004], [0.005, -0.004]]:
			put.call(e + Vector3(side * 0.001, t[1], t[0]), Vector3(side, 0.0, 0.0), Color(0.75, 0.25, 0.04), 0.75)
	for i in 4:  # the tail: a fan with a dark end
		for q: Array in [[i, 0], [i, 1], [i + 1, 1], [i, 0], [i + 1, 1], [i + 1, 0], [i, 1], [i, 2], [i + 1, 2], [i, 1], [i + 1, 2], [i + 1, 1]]:
			var x: float = (q[0] - 2.0) / 2.0
			var z: float = [-0.09, -0.155, -0.185][q[1]]
			put.call(Vector3(x * [0.016, 0.029, 0.033][q[1]], 0.094 - absf(x) * 0.008 + (z + 0.09) * 0.12, z), Vector3.UP, dark if q[1] == 2 or i % 2 == 1 and q[1] == 1 else grey * 0.85, 1.0)
	const OUT := 9
	var pale := Color(0.098, 0.115, 0.145)
	var bands: Array[Color] = [pale, pale, pale, pale, dark, pale, dark, pale * 0.8, dark, dark]
	for side in 2:
		var s := 1.0 if side == 1 else -1.0
		for i in OUT:
			for j in 2:
				for q: Array in [[i, j], [i + 1, j], [i + 1, j + 1], [i, j], [i + 1, j + 1], [i, j + 1]]:
					var u: float = float(q[0]) / OUT
					var v: float = q[1] / 2.0
					var tip := smoothstep(0.45, 1.0, u)
					var a := lerpf(lerpf(1.25, -0.45, v), 0.85, tip)  # round the flank, from the back down; its tip lies on the tail
					var z := 0.052 - u * 0.202 - (1.0 - tip) * (v - 0.4) * (v - 0.4) * 0.09
					var fat := lerpf(1.0, 0.42, smoothstep(0.35, 1.0, u))
					var at := Vector3(s * cos(a) * 0.060 * fat, lerpf(0.103, 0.094, smoothstep(0.0, 0.5, u)) + sin(a) * 0.060 * lerpf(1.0, 0.35, tip), z)
					var chord := 0.105 * (1.0 - 0.75 * u * u)
					put.call(at, Vector3(s * cos(a), sin(a) + 0.2, 0.0).normalized(), bands[i], 0.5, Vector2(u, side), Vector2(u * 0.25, 0.055 - smoothstep(0.5, 1.0, u) * 0.05 - v * chord))
	var red := Color(0.42, 0.085, 0.05)
	for s: float in [-1.0, 1.0]:
		var x := s * 0.020
		for t: Array in [[Vector3(-0.005, 0.06, 0.0), Vector3(0.005, 0.06, 0.0), Vector3(0.004, 0.004, 0.006)], [Vector3(-0.005, 0.06, 0.0), Vector3(0.004, 0.004, 0.006), Vector3(-0.004, 0.004, 0.006)],
				[Vector3(-0.014, 0.004, 0.030), Vector3(0.0, 0.006, -0.012), Vector3(0.0, 0.004, 0.012)], [Vector3(0.014, 0.004, 0.030), Vector3(0.0, 0.004, 0.012), Vector3(0.0, 0.006, -0.012)], [Vector3(-0.004, 0.005, 0.0), Vector3(0.004, 0.005, 0.0), Vector3(0.0, 0.004, 0.036)]]:
			for c: Vector3 in t:
				put.call(c + Vector3(x, 0.0, 0.0), Vector3.UP, red, 0.25)
	_bird = st.commit()
	return _bird
