class_name StrandLayer
extends WorldLayer3D
## What the sea leaves on its beaches (S5-06): the owner's shells and starfish, kelp in the line of the last tide, bleached trunks further up, crabs, and rocks
## with mussels and weed where the breakers run. The rocks stand in the water, where nobody walks. Crabs run to the water when the hero comes near.
## --surf3d=0 switches it off (with the breakers of Water3D and Ground3D).

const CELLS := 128
const PICTURES: Array[String] = ["models_strand"]
const CRABS := 14.0  # cells: crabs are drawn so near the hero
const SHY := 2.6  # cells

static var _wet: Material
static var _slack: Material
static var _square: PlaneMesh
static var _ring: ShaderMaterial

var _jobs := {}  # chunk -> {next, sets, crabs}
var _drawn := InPicture.new()
var _crabs := {}  # chunk -> [[node, home, way to the water, how far it has run]]
var _held := false
var _time := 0.0


func setup(the_view: World3DView) -> void:
	super(the_view)
	add_child(_drawn)
	if Water3D.surf():
		SetLibrary.ask(PICTURES)


static func is_sea(gen: WorldGenerator, c: Vector2i) -> bool:
	return gen.tile_at(c) == WorldGenerator.Tile.WATER and not ShoreLayer.is_fresh(gen, c) and gen.biome_at(c) != WorldGenerator.Biome.SWAMP


## Which way the sea lies from a cell of the beach, and how far: Vector3(x, y, cells), or ZERO with none within three cells.
static func sea_from(gen: WorldGenerator, c: Vector2i) -> Vector3:
	for far in [1, 2, 3]:
		var to := Vector2.ZERO
		for i in 8:
			var o := Vector2.from_angle(i * TAU / 8.0)
			if is_sea(gen, c + Vector2i((o * far * 1.01).round())):
				to += o
		if to.length() > 0.3:
			to = to.normalized()
			return Vector3(to.x, to.y, far)
	return Vector3.ZERO


func load_chunk(chunk: Vector2i) -> bool:
	if not Water3D.surf():
		return true
	var n := world.chunk_size
	var from := chunk * n
	if not _jobs.has(chunk):
		free_chunk(chunk)
		if absi(from.x) > 45000:
			return true
		if not _held:
			SetLibrary.hold(PICTURES)
			_held = true
		_jobs[chunk] = {"next": 0, "sets": {}, "crabs": []}
	var job: Dictionary = _jobs[chunk]
	for i in range(job.next, mini(job.next + CELLS, n * n)):
		_cell(from + Vector2i(i % n, i / n), from, job)
	job.next += CELLS
	if job.next < n * n:
		return false
	_jobs.erase(chunk)
	for what: String in job.sets:
		if what == "foam":
			_drawn.add(chunk, from, what, flat(), foam(), false, job.sets[what])
			continue
		_drawn.add(chunk, from, what, Pieces3D.mesh_of(what), stuff(what == "co_kelp"), what in ["co_driftwood", "co_tide_rocks"], job.sets[what])
	for c: Array in job.crabs:
		var it := MeshInstance3D.new()
		it.mesh = Pieces3D.mesh_of("co_crab")
		it.material_override = stuff(false)
		it.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(it)
		if not _crabs.has(chunk):
			_crabs[chunk] = []
		_crabs[chunk].append([it, c[0], c[1], 0.0])
	return true


## leafy: weed and cattails let light through and sway.
static func stuff(leafy: bool) -> Material:
	if leafy:
		if _slack == null:
			_slack = PieceLayer.skin("models_strand").duplicate()
			(_slack as ShaderMaterial).set_shader_parameter("leafy", 0.8)
		return _slack
	if _wet == null:
		_wet = PieceLayer.skin("models_strand")
		(_wet as ShaderMaterial).set_shader_parameter("rainy", 0.30)  # (a wet stone is darker, not white: as RockLayer has it)
	return _wet


static func flat() -> Mesh:
	if _square == null:
		_square = PlaneMesh.new()
		_square.size = Vector2.ONE
	return _square


static func foam() -> Material:
	if _ring == null:
		_ring = ShaderMaterial.new()
		_ring.shader = preload("res://shaders/world3d/foam_ring.gdshader")
		_ring.set_shader_parameter("noise", Ground3D._noises()[0])
		_ring.set_shader_parameter("sea_foam", load(Water3D.SEA % "foam"))
		_ring.render_priority = 2
	return _ring


func _cell(c: Vector2i, from: Vector2i, job: Dictionary) -> void:
	var gen := world.generator
	var tile := gen.tile_at(c)
	if tile not in [WorldGenerator.Tile.SAND, WorldGenerator.Tile.WATER, WorldGenerator.Tile.MARSH] or gen.biome_at(c) == WorldGenerator.Biome.SWAMP:
		return
	if LandBrooks.to_sea() and gen.ponds != null and gen.ponds.brooks != null and gen.ponds.brooks.at(c) == 1:  # (a river washes it clean)
		if tile == WorldGenerator.Tile.MARSH and gen.ponds.brooks.is_spit(c):  # but on the sand it has laid down before its mouth lies what the sea brings
			for i in int(gen.cell_random(c, 189) * 3.4):
				_put(job.sets, "co_shell_a" if gen.cell_random(c, 194 + i) < 0.4 else "co_shell_b", c, Vector2.from_angle(gen.cell_random(c, 183) * TAU + i * 2.4) * (0.14 + 0.30 * gen.cell_random(c, 190 + i)), from, i * 1.9 + gen.cell_random(c, 182) * 9.0, lerpf(0.55, 1.1, gen.cell_random(c, 198 + i)))
			if gen.cell_random(c, 181) > 0.95:
				_put(job.sets, "co_starfish", c, Vector2(0.2, -0.1), from, gen.cell_random(c, 183) * TAU, 1.0)
		return
	var r := gen.cell_random(c, 181)
	var size := gen.cell_random(c, 182)
	var turn := gen.cell_random(c, 183) * TAU
	var off := Vector2(gen.cell_random(c, 184), gen.cell_random(c, 185)) - Vector2(0.5, 0.5)
	if tile == WorldGenerator.Tile.MARSH:
		return
	if tile == WorldGenerator.Tile.WATER:
		if r > 0.05 or not is_sea(gen, c):
			return
		for far in [1, 2]:
			for way in ShoreLayer.ROUND:
				if gen.tile_at(c + way * far) == WorldGenerator.Tile.SAND:
					_put(job.sets, "co_tide_rocks", c, off * 0.4, from, turn, lerpf(0.62, 1.2, size), true)
					var foam := Vector2(c) + off * 0.4
					var wide := lerpf(0.62, 1.2, size) * 3.4
					job.sets["foam"] = job.sets.get("foam", [])
					job.sets["foam"].append(Transform3D(Basis(Vector3.UP, turn) * Basis.from_scale(Vector3(wide, 1.0, wide * 0.86)), Vector3(foam.x - from.x, -float(RollingHills.data().water) * Iso3D.up_of_px(Heights.level_px()) + 0.012, foam.y - from.y)))
					return
		return
	var sea := sea_from(gen, c)
	if sea == Vector3.ZERO or TerrainArt.town_at(gen, c) != null:
		return
	var to := Vector2(sea.x, sea.y)
	var rich := gen.region_value(c * 2, 11)  # in some places the tide leaves a lot
	if sea.z == 1.0:
		if r < clampf((rich - 0.42) * 2.6, 0.05, 0.55):
			for i in 2 + int(rich * 3.0):  # in a line where the highest wave turned, laid over one another
				var on := gen.cell_random(c, 206 + i)
				_put(job.sets, "co_kelp", c, -to * (1.35 + 0.45 * size + 0.20 * on) + Vector2(-to.y, to.x) * ((i + on) * 0.42 - 0.6), from, atan2(to.x, to.y) + (on - 0.5) * 1.1 + PI * float(i % 2), lerpf(0.36, 0.78, on), false, Vector3(1.35, 0.8, 0.62))
		elif r > 0.955:
			_put(job.sets, "co_starfish", c, off * 0.7, from, turn, lerpf(0.8, 1.2, size))
	if sea.z >= 2.0 and r > 0.972:
		_put(job.sets, "co_driftwood", c, off * 0.3, from, atan2(-to.x, -to.y) + (size - 0.5) * 1.2, lerpf(0.8, 1.15, size))
	if sea.z <= 2.0 and gen.cell_random(c, 189) < clampf((rich - 0.36) * 1.8, 0.06, 0.45):
		for i in 1 + int(size * 3.4):
			var place := Vector2.from_angle(turn + i * 2.4) * (0.12 + 0.30 * gen.cell_random(c, 190 + i))
			_put(job.sets, "co_shell_a" if gen.cell_random(c, 194 + i) < 0.4 else "co_shell_b", c, place, from, turn * 3.0 + i * 1.9, lerpf(0.55, 1.1, gen.cell_random(c, 198 + i)))
	if sea.z == 1.0 and gen.cell_random(c, 202) < 0.05:
		job.crabs.append([Vector2(c) + off * 0.6, to])


func _put(sets: Dictionary, what: String, c: Vector2i, off: Vector2, from: Vector2i, turn: float, size: float, in_water := false, flat := Vector3.ONE) -> void:
	var place := Vector2(c) + off
	var y := _ground(place)
	if in_water:
		y = maxf(y, -float(RollingHills.data().water) * Iso3D.up_of_px(Heights.level_px()) - 0.26 * size)
	if not sets.has(what):
		sets[what] = []
	sets[what].append(Transform3D(Basis(Vector3.UP, turn) * Basis.from_scale(flat * size), Vector3(place.x - from.x, y, place.y - from.y)))


func _ground(place: Vector2) -> float:
	return view.ground.height_at(place + Vector2(0.5, 0.5)) if view.ground != null else 0.0


func refresh(chunk: Vector2i, _rect: Rect2i) -> void:
	_jobs.erase(chunk)
	load_chunk(chunk)
	while _jobs.has(chunk):
		load_chunk(chunk)


func free_chunk(chunk: Vector2i) -> void:
	_jobs.erase(chunk)
	_drawn.drop(chunk)
	for c: Array in _crabs.get(chunk, []):
		(c[0] as Node3D).queue_free()
	_crabs.erase(chunk)


func shift(by: Vector3) -> void:
	super(by)
	_drawn.again()


func step(delta: float) -> void:
	if not Water3D.surf():
		return
	_time += delta
	if view.rig != null and view.rig.camera.is_inside_tree():
		var picture := view.rig.camera.get_viewport().get_visible_rect().size
		_drawn.look(view.rig.camera, picture.x / maxf(picture.y, 1.0))
	var p := view.place_of(hero)
	var me := Vector2(p.x, p.z) + Vector2(Iso3D.origin) - Vector2(0.5, 0.5)
	for list: Array in _crabs.values():
		for c: Array in list:
			var it: MeshInstance3D = c[0]
			var home: Vector2 = c[1]
			it.visible = home.distance_to(me) < CRABS
			if not it.visible:
				c[3] = 0.0
				continue
			var way: Vector2 = c[2]
			var at := home + way * float(c[3])
			var before: float = c[3]
			if at.distance_to(me) < SHY:
				c[3] = minf(before + delta * 2.2, 1.7)  # sideways into the water
			elif home.distance_to(me) > SHY * 2.0:
				c[3] = maxf(before - delta * 0.5, 0.0)
			var runs: bool = c[3] != before
			at = home + way * float(c[3]) + Vector2(-way.y, way.x) * sin(_time * 0.35 + home.x) * 0.22
			it.position = Vector3(at.x + 0.5 - Iso3D.origin.x, _ground(at) + (absf(sin(_time * 24.0)) * 0.012 if runs else 0.0), at.y + 0.5 - Iso3D.origin.y)
			it.rotation.y = atan2(way.x, way.y) + PI * 0.5 + (0.08 * sin(_time * 30.0) if runs else 0.1 * sin(_time * 0.7 + home.y))


func is_ready(chunk: Vector2i) -> bool:
	return not _jobs.has(chunk)


func finish() -> void:
	_wet = null
	_slack = null
	_ring = null
	_square = null
