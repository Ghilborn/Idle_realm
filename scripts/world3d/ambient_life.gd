class_name AmbientLife
extends WorldLayer3D
## What moves in a view when nobody walks there (docs/plans/world_rebuild, S2-19; GUIDE.md 6.1, rule 7): leaves that come down from the trees,
## moths round the lamps at night, and by day a few sparrows that peck on the ground until the hero comes near. Only to look at: the game knows
## nothing of it. Three draw calls at most, everything that moves is moved by its shader; numbers in data/world3d/ambient.json.

const ABOUT := "res://data/world3d/ambient.json"
const BARE: Array[int] = [GroundBlend.COBBLE, GroundBlend.ROAD, GroundBlend.DIRT, GroundBlend.PAVED, Ground3D.MAIN_STREET, Ground3D.SIDE_STREET, Ground3D.YARD, Ground3D.MARKET]
const LOST := 14.0  # cells from the hero: the flock is out of the picture
const LOOK := 0.7  # seconds from one choice of trees and lamps to the next

static var _cfg := {}
static var _bird: ArrayMesh

var _leaves: MultiMeshInstance3D
var _moths: MultiMeshInstance3D
var _birds: MultiMeshInstance3D
var _wait := 0.0
var _rng := RandomNumberGenerator.new()
var _plants: Plants3D
var _keeper: LampKeeper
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


func step(delta: float) -> void:
	var on := bool(cfg().on) and not hero.in_dungeon() and view.house_at(hero.cell) == null and Quality3D.step > 0
	_wait -= delta
	var at := view.place_of(hero)
	if _wait <= 0.0:
		_wait = LOOK
		_choose_leaves(at, on)
		_choose_moths(at, on)
	_step_birds(delta, at, on)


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


# --- sparrows --------------------------------------------------------------------------------------------------------------------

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
		(_birds.material_override as ShaderMaterial).set_shader_parameter("gone", {"come": float(c.air) - _since, "go": _since}.get(flock, 0.0))


func _say(what: String) -> void:
	flock = what
	_since = 0.0


func _fly(way: Vector2) -> void:
	(_birds.material_override as ShaderMaterial).set_shader_parameter("away", way if way.length() > 0.1 else Vector2.RIGHT)


## Looks for an open place in the picture, a few steps from the hero. False when this one was none: tried again soon.
func _settle(me: Vector2) -> bool:
	var c: Dictionary = cfg().birds
	var mid := (me + Vector2.from_angle(_rng.randf() * TAU) * _rng.randf_range(c.near[0], c.near[1])).floor()
	for y in range(-1, 2):
		for x in range(-1, 2):
			var c_ := Vector2i(mid) + Vector2i(x, y)
			if not is_open(world.generator, c_) or not view.ground.kind_drawn(c_) in BARE:
				return false
	_spot = mid + Vector2(0.5, 0.5)
	var many := _rng.randi_range(int(c.least), int(c.most))
	var mm := _birds.multimesh
	for i in many:
		var p := Vector2.from_angle((i + _rng.randf() * 0.7) * TAU / many) * _rng.randf_range(0.25, 1.2)
		mm.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ONE * float(c.size)), Vector3(p.x, view.foot_at(_spot + p) + 0.01, p.y)))
	mm.visible_instance_count = many
	_fly(Vector2.from_angle(_rng.randf() * TAU))
	return true


## Ground that sparrows come down on: a street, a square, a path or a yard (BARE: in grass they would not be seen).
static func is_open(gen: WorldGenerator, cell: Vector2i) -> bool:
	return gen.is_walkable(cell) and not gen.structures.has(cell) and String(cfg().birds.biomes).contains(WorldGenerator.Biome.keys()[gen.biome_at(cell)].to_lower())


## A sparrow of 0.24 units, looking along z: a body of rings, a beak, a tail and two wings (fx_birds.gdshader says how its colours are read).
static func bird() -> ArrayMesh:
	if _bird != null:
		return _bird
	var back := Color(0.115, 0.085, 0.060)
	var belly := Color(0.40, 0.36, 0.31)
	var cap := Color(0.060, 0.045, 0.035)
	var rings: Array = [[-0.085, 0.062, 0.012, 0.010, back], [-0.045, 0.058, 0.030, 0.028, back], [0.0, 0.058, 0.040, 0.040, back], [0.035, 0.070, 0.034, 0.034, back],
		[0.055, 0.092, 0.026, 0.026, cap], [0.078, 0.098, 0.022, 0.021, cap], [0.094, 0.095, 0.008, 0.008, Color(0.10, 0.08, 0.05)], [0.112, 0.090, 0.001, 0.001, Color(0.10, 0.08, 0.05)]]
	const AROUND := 7
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var corner := func(ring: Array, i: int) -> void:
		var a := TAU * i / AROUND
		var way := Vector3(cos(a), sin(a), 0.0)
		var low := smoothstep(0.15, -0.5, way.y)
		var tone: Color = (ring[4] as Color).lerp(belly, low)
		st.set_color(Color(tone, 1.0))
		st.set_uv(Vector2.ZERO)
		st.set_normal(way)
		st.add_vertex(Vector3(way.x * ring[2], ring[1] + way.y * ring[3], ring[0]))
	for k in rings.size() - 1:
		for i in AROUND:
			for q: Array in [[k, i], [k + 1, i], [k + 1, i + 1], [k, i], [k + 1, i + 1], [k, i + 1]]:
				corner.call(rings[q[0]], q[1])
	var tail: Array = [Vector3(-0.012, 0.066, -0.075), Vector3(0.012, 0.066, -0.075), Vector3(0.020, 0.078, -0.150), Vector3(-0.020, 0.078, -0.150)]
	for i: int in [0, 1, 2, 0, 2, 3]:
		st.set_color(Color(back * 0.7, 1.0))
		st.set_normal(Vector3.UP)
		st.add_vertex(tail[i])
	for side in 2:  # (y of UV: which one; x: how far out)
		var wing: Array = [[0.0, 0.034, false], [0.0, -0.040, false], [0.060, 0.026, false], [0.070, -0.052, true], [0.125, -0.030, true]]
		for i: int in [0, 1, 3, 0, 3, 2, 2, 3, 4]:
			var w: Array = wing[i]
			st.set_color(Color((back * 0.6 if w[2] else back * 0.8), 0.5))
			st.set_uv(Vector2(w[0], side))
			st.set_normal(Vector3.UP)
			st.add_vertex(Vector3(0.0, 0.078, w[1]))
	_bird = st.commit()
	return _bird
