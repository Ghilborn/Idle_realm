class_name ShoreLayer
extends WorldLayer3D
## The banks of ponds and rivers in the green country (S4-07, step 5): the owner's cattails and long reeds in stands along the water, lily pads on what
## is still, mossy stones at the edge and ferns above it. Everything solid stands in the water, where nobody walks. The sea has none of it.
## Pieces of the approved swamp and hills only. --shore3d=0 switches them off.

const CELLS := 128
const ROUND: Array[Vector2i] = [Vector2i.RIGHT, Vector2i.DOWN, Vector2i.LEFT, Vector2i.UP, Vector2i(1, 1), Vector2i(-1, 1), Vector2i(1, -1), Vector2i(-1, -1)]


static var on := -1

const DEEP: Array[String] = ["mk_boulder_a", "mk_boulder_b", "mk_boulder_c", "mk_boulder_d"]  # under the water in the middle
const GROUP := 5  # cells: at most one group of stones in every square of the bed

static var _drowned: ShaderMaterial

var _jobs := {}  # chunk -> {next, sets}
var _drawn := InPicture.new()
var _held := false


static func wanted() -> bool:
	if on < 0:
		on = int(World3DView.wanted() and not "--shore3d=0" in OS.get_cmdline_user_args())
	return on == 1


func setup(the_view: World3DView) -> void:
	super(the_view)
	add_child(_drawn)
	if wanted():
		SetLibrary.ask(StrandLayer.PICTURES)


func load_chunk(chunk: Vector2i) -> bool:
	if not wanted():
		return true
	var n := world.chunk_size
	var from := chunk * n
	if not _jobs.has(chunk):
		free_chunk(chunk)
		if absi(from.x) > 45000:
			return true
		if not _held:
			SetLibrary.hold(StrandLayer.PICTURES)
			_held = true
		_jobs[chunk] = {"next": 0, "sets": {}}
	var job: Dictionary = _jobs[chunk]
	for i in range(job.next, mini(job.next + CELLS, n * n)):
		_cell(from + Vector2i(i % n, i / n), from, job.sets)
	job.next += CELLS
	if job.next < n * n:
		return false
	_brooks(from, n, job.sets)
	_jobs.erase(chunk)
	for what: Array in job.sets:
		if what[0] in DEEP:
			var more := PackedFloat32Array()
			for t: Transform3D in job.sets[what]:
				more.append_array([1.0, 1.0, 1.0, 1.0, t.origin.y, posmod(hash(t.origin), 100) / 100.0, 1.0, 0.0])
			_drawn.add(chunk, from, what[0], Mountains3D.mesh_of(what[0]), drowned(), false, job.sets[what], more)
			continue
		if what[0] == "cattails":
			_drawn.add(chunk, from, what[0], Pieces3D.mesh_of("co_cattails"), StrandLayer.stuff(true), true, job.sets[what])
			continue
		if what[0] == "pebble":
			_drawn.add(chunk, from, what[0], RockLayer.pebble(what[1]), RockLayer.stuff(), false, job.sets[what])
			continue
		var stone: bool = what[0] == "stone"
		var mesh: Mesh = RockLayer.stones()[RockLayer.BLOCKS + what[1]] if stone else (SwampKit.growth(what[0], what[1]) if what[0] in ["reeds", "lily"] else SwampKit.model(what[0]))
		var stuff: Material = RockLayer.stuff() if stone else SwampKit.glowing(what[0], Vector3.ZERO, Vector3.ZERO, 0.0, 0.0, 0.0 if what[0] == "lily" else 0.8)
		_drawn.add(chunk, from, what[0], mesh, stuff, stone, job.sets[what])
	return true


## Fresh water of the green country: a pond, a lake or a river.
static func is_fresh(gen: WorldGenerator, c: Vector2i) -> bool:
	if in_river(gen, c):
		return true
	return gen.tile_at(c) == WorldGenerator.Tile.WATER and gen.biome_at(c) == WorldGenerator.Biome.MEADOW and not (gen.is_finite_continent() and gen.is_ocean(c))


## The deep of a great river (LandBrooks): its water is RiverLayer's, and what grows along it BrookDress's.
static func in_river(gen: WorldGenerator, c: Vector2i) -> bool:
	return gen.ponds != null and gen.ponds.brooks != null and gen.ponds.brooks.is_deep(c)


func _cell(c: Vector2i, from: Vector2i, sets: Dictionary) -> void:
	var gen := world.generator
	if in_river(gen, c):
		return
	var tile := world.view_tile(c)
	var r := gen.cell_random(c, 161)
	var size := gen.cell_random(c, 162)
	var turn := gen.cell_random(c, 163) * TAU
	var off := Vector2(gen.cell_random(c, 164), gen.cell_random(c, 165)) - Vector2(0.5, 0.5)
	var stand := gen.region_value(c * 2, 9)  # where the banks are overgrown
	if tile == WorldGenerator.Tile.WATER:
		if not is_fresh(gen, c):
			return
		_group(c, from, sets)
		var bank := 0
		var land := Vector2.ZERO
		for o in ROUND:
			if gen.tile_at(c + o) != WorldGenerator.Tile.WATER:
				bank += 1
				land += Vector2(o)
		if bank > 0 and stand > 0.50:
			if r < 0.55:
				_put(sets, ["cattails", 0], c, land.normalized() * 0.42 + off * 0.5, from, turn, lerpf(0.85, 1.15, size), -0.05)
			if r > 0.45:
				_put(sets, ["reeds", int(size * 99.0) % 3], c, land.normalized() * 0.50 - off * 0.6, from, turn + 1.0, lerpf(1.35, 2.1, fposmod(size * 7.0, 1.0)), -0.03)
		elif bank > 0 and (r < 0.16 or stand < 0.36 and r < 0.4):
			for i in 1 + int(size * 3.0):
				var s := lerpf(0.75, 0.22, minf(1.0, i * 0.4 + size * 0.5))
				_put(sets, ["stone", (i + int(r * 999.0)) % RockLayer.LOOSE], c, land.normalized() * 0.66 + Vector2.from_angle(turn + i * 2.2) * 0.34 * float(i > 0), from, turn + i, s, 0.02)
		elif bank > 0 and stand > 0.40 and r < 0.50 and gen.region_value(c, 10) > 0.44:
			_put(sets, ["lily", int(size * 99.0) % 3], c, land.normalized() * 0.15 + off * 0.6, from, turn, lerpf(0.75, 1.25, size), INF)
		return
	if tile != WorldGenerator.Tile.GRASS and tile != WorldGenerator.Tile.TALL_GRASS and tile != WorldGenerator.Tile.SAND or r > 0.5 or gen.biome_at(c) != WorldGenerator.Biome.MEADOW or TerrainArt.town_at(gen, c) != null:
		return
	for o in ROUND.slice(0, 4):
		if is_fresh(gen, c + o):  # above the bank
			if view.ground != null and view.ground.height_at(Vector2(c) + Vector2(0.5, 0.5) + off * 0.4 - Vector2(o) * 0.40) < -float(RollingHills.data().water) * Iso3D.up_of_px(Heights.level_px()) + 0.04:
				return
			if stand > 0.48 and r < 0.30:
				_put(sets, ["fern", 0], c, off * 0.4 - Vector2(o) * 0.40, from, turn, lerpf(0.55, 0.9, size), 0.0)
			elif stand > 0.44 and r < 0.48 or r < 0.06:
				_put(sets, ["reeds", int(size * 99.0) % 3], c, off * 0.6 + Vector2(o) * 0.15, from, turn, lerpf(0.7, 1.15, size), 0.0)
			return


## What lies along the brooks that run through this chunk (BrookDress).
func _brooks(from: Vector2i, n: int, sets: Dictionary) -> void:
	var ponds := world.generator.ponds
	if ponds == null or ponds.brooks == null:
		return
	var land := Rect2(Vector2(from), Vector2.ONE * n)
	for b in ponds.brooks.round_(land):
		for t: Array in BrookDress.things(b):
			var place: Vector2 = t[1]
			var c := Vector2i(place.round())
			if c.x < from.x or c.y < from.y or c.x >= from.x + n or c.y >= from.y + n:
				continue
			if world.generator.roads.is_road(c):
				continue  # (a ford)
			_put(sets, t[0], c, place - Vector2(c), from, t[2], t[3].x, t[4], Vector3(1.0, t[3].y / t[3].x, t[3].z / t[3].x), t[5], b.sea)


## Stones on the bed, away from the bank: a large one, smaller ones leaning about it, crumbs; now and then the back of the largest is dry.
func _group(c: Vector2i, from: Vector2i, sets: Dictionary) -> void:
	var gen := world.generator
	var square := Vector2i(floori(c.x / float(GROUP)), floori(c.y / float(GROUP)))
	var mid := square * GROUP + Vector2i(1 + int(gen.cell_random(square, 171) * (GROUP - 1)), 1 + int(gen.cell_random(square, 172) * (GROUP - 1)))
	if c != mid or gen.cell_random(square, 173) > 0.94:
		return
	for o in ROUND:
		if not is_fresh(gen, c + o * 2) or not is_fresh(gen, c + o):
			return
	var level := -float(RollingHills.data().water) * Iso3D.up_of_px(Heights.level_px())
	var many := 1 if gen.cell_random(square, 178) < 0.12 else 3 + int(pow(gen.cell_random(square, 174), 1.3) * 7.0)
	var turn := gen.cell_random(square, 175) * TAU
	var first := lerpf(0.65, 1.45, gen.cell_random(square, 176)) * (0.8 if many < 3 else 1.0)
	var dry := gen.cell_random(square, 177) < 0.40
	for i in many:
		var dice := gen.cell_random(c, 180 + i)
		var s := first if i == 0 else first * lerpf(0.62, 0.20, minf(1.0, i / 6.0)) * lerpf(0.8, 1.2, dice)
		var far := 0.0 if i == 0 else first * 0.52 + s * 0.40 + (0.55 * dice if i > 3 else 0.08)
		var way := Vector2.from_angle(turn + i * 2.4 + dice * 0.8)
		var box := Mountains3D.mesh_of(DEEP[(i + int(turn * 9.0)) % 4]).get_aabb()
		var top := level + (0.13 if dry else -0.09) - 0.06 * float(i == 0 and s < 0.7) if i == 0 else level - lerpf(0.10, 0.34, dice)
		var bed := view.ground.height_at(Vector2(c) + Vector2(0.5, 0.5) + way * far) if view.ground != null and view.ground.kind_drawn(c) != Ground3D.NOTHING else level - 0.5
		var y := minf(top - box.end.y * s, bed - box.position.y * s - 0.03)
		var key := [DEEP[(i + int(turn * 9.0)) % 4], 0]
		if not sets.has(key):
			sets[key] = []
		sets[key].append(Transform3D(Basis(Vector3.UP, turn + i * 1.7).scaled(Vector3.ONE * s), Vector3(c.x - from.x + way.x * far, y, c.y - from.y + way.y * far)))


## The boulders of the mountains as they lie under water: drawn after its sheet, each point tinted by the water that stands over it, wet and dark just above.
static func drowned() -> ShaderMaterial:
	if _drowned == null:
		var was := Mountains3D.stuff() as ShaderMaterial
		_drowned = was.duplicate()
		var s := Shader.new()
		s.code = was.shader.code.replace("cull_back;", "cull_back, depth_draw_always;").replace("void vertex() {", UNDER_USES + "void vertex() {").replace("	EMISSION = alb * lit;", UNDER)
		_drowned.shader = s
		_drowned.render_priority = 1
		var pond := Water3D.POND
		_drowned.set_shader_parameter("water_near", pond.near)
		_drowned.set_shader_parameter("water_far", pond.far)
		_drowned.set_shader_parameter("water_how", pond.how)
		_drowned.set_shader_parameter("pool_y", -float(RollingHills.data().water) * Iso3D.up_of_px(Heights.level_px()))
	return _drowned


const UNDER_USES := """uniform vec3 water_near;
uniform vec3 water_far;
uniform vec4 water_how;
uniform float pool_y;
"""
const UNDER := """
	float below = pool_y - at.y + 0.014 * sin(at.x * 7.0 + TIME * 1.3) * sin(at.z * 6.0 - TIME * 1.1);
	float hid = below > 0.0 ? 1.0 - exp(-(below * (water_how.x + water_how.y * 1.6) + 0.08)) : 0.0;
	float drowned = smoothstep(-0.02, 0.05, below);
	alb = mix(alb, dot(alb, vec3(0.3, 0.55, 0.15)) * vec3(0.98, 0.98, 0.62), 0.65 * drowned);  // a brown-green skin of weed
	alb *= mix(vec3(1.0), vec3(0.50, 0.52, 0.50), smoothstep(-0.11, 0.02, below)) * (1.0 - hid) * exp(-max(below, 0.0) * vec3(1.0, 0.35, 0.50));
	ALBEDO = alb;
	EMISSION = alb * lit + mix(water_near, water_far, 0.55 + 0.45 * hid) * (w3_sky * 1.3 + w3_sun * 0.42) * hid;
	EMISSION += vec3(0.10, 0.12, 0.12) * (w3_sky + w3_sun * 0.5) * smoothstep(0.016, 0.004, abs(below));
	ALPHA = smoothstep(0.53, 0.43, below);  // (no hard edge where it lies in the sand)
"""


## `up`: over the ground there; INF: on the water.
func _put(sets: Dictionary, what: Array, c: Vector2i, off: Vector2, from: Vector2i, turn: float, size: float, up: float, shape := Vector3.ONE, lies := 0.0, clear := false) -> void:  # lies: how high the land by this water lies, in levels; clear: one sees down to the bed
	var place := Vector2(c) + off
	var y := world.generator.land_level(place) * Iso3D.up_of_px(Heights.level_px())
	var face := (lies - float(RollingHills.data().water)) * Iso3D.up_of_px(Heights.level_px())
	if clear and what[0] == "fern" and world.generator.tile_at(c) == WorldGenerator.Tile.SAND:
		return  # (none grows on a beach)
	if up == INF:
		y = face + (0.02 if what[0] != "stone" else -0.20 * size * shape.y)
	elif view.ground != null and view.ground.kind_drawn(c) != Ground3D.NOTHING:
		y = view.ground.height_at(place + Vector2(0.5, 0.5))
		if what[0] in ["reeds", "cattails"]:  # every stem reaches the bed
			for o in 4:
				y = minf(y, view.ground.height_at(place + Vector2(0.5, 0.5) + Vector2.from_angle(o * TAU / 4.0) * 0.42 * size))
		elif what[0] in ["stone", "pebble"]:  # its back stays dry
			if clear and face > y + 0.26 * size:  # (one under clear water is a blue blot)
				return
			y = y - 0.04 * size if clear else maxf(y, face - 0.22 * size)
		y += up
	elif clear:  # (the ground comes later)
		var brooks := world.generator.ponds.brooks
		y += up - brooks.dip(place, brooks.round_(Rect2(place, Vector2.ZERO))) * Iso3D.up_of_px(Heights.level_px())
		if what[0] in ["stone", "pebble"]:
			if face > y + 0.26 * size:
				return
			y -= 0.04 * size
	if not sets.has(what):
		sets[what] = []
	sets[what].append(Transform3D(Basis(Vector3.UP, turn).scaled_local(shape * size), Vector3(place.x - from.x, y, place.y - from.y)))


func refresh(chunk: Vector2i, _rect: Rect2i) -> void:
	_jobs.erase(chunk)
	while not load_chunk(chunk):
		pass


func free_chunk(chunk: Vector2i) -> void:
	_jobs.erase(chunk)
	_drawn.drop(chunk)


func shift(by: Vector3) -> void:
	super(by)
	_drawn.again()


func step(_delta: float) -> void:
	if wanted() and view.rig != null and view.rig.camera.is_inside_tree():
		var picture := view.rig.camera.get_viewport().get_visible_rect().size
		_drawn.look(view.rig.camera, picture.x / maxf(picture.y, 1.0))


func finish() -> void:
	_drowned = null


func is_ready(chunk: Vector2i) -> bool:
	return not _jobs.has(chunk)
