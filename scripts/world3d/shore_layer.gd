class_name ShoreLayer
extends WorldLayer3D
## The banks of ponds and rivers in the green country (S4-07, step 5): the owner's cattails and long reeds in stands along the water, lily pads on what
## is still, mossy stones at the edge and ferns above it. Everything solid stands in the water, where nobody walks. The sea has none of it.
## Pieces of the approved swamp and hills only. A sample until the owner has said yes: only with --shore3d=1.

const CELLS := 128
const ROUND: Array[Vector2i] = [Vector2i.RIGHT, Vector2i.DOWN, Vector2i.LEFT, Vector2i.UP, Vector2i(1, 1), Vector2i(-1, 1), Vector2i(1, -1), Vector2i(-1, -1)]


static var on := -1

var _jobs := {}  # chunk -> {next, sets}
var _drawn := InPicture.new()
var _held := false


static func wanted() -> bool:
	if on < 0:
		on = int("--shore3d=1" in OS.get_cmdline_user_args())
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
	_jobs.erase(chunk)
	for what: Array in job.sets:
		if what[0] == "cattails":
			_drawn.add(chunk, from, what[0], Pieces3D.mesh_of("co_cattails"), StrandLayer.stuff(true), true, job.sets[what])
			continue
		var stone: bool = what[0] == "stone"
		var mesh: Mesh = RockLayer.stones()[RockLayer.BLOCKS + what[1]] if stone else (SwampKit.growth(what[0], what[1]) if what[0] in ["reeds", "lily"] else SwampKit.model(what[0]))
		var stuff: Material = RockLayer.stuff() if stone else SwampKit.glowing(what[0], Vector3.ZERO, Vector3.ZERO, 0.0, 0.0, 0.0 if what[0] == "lily" else 0.8)
		_drawn.add(chunk, from, what[0], mesh, stuff, stone, job.sets[what])
	return true


## Fresh water of the green country: a pond, a lake or a river.
static func is_fresh(gen: WorldGenerator, c: Vector2i) -> bool:
	return gen.tile_at(c) == WorldGenerator.Tile.WATER and gen.biome_at(c) == WorldGenerator.Biome.MEADOW and not (gen.is_finite_continent() and gen.is_ocean(c))


func _cell(c: Vector2i, from: Vector2i, sets: Dictionary) -> void:
	var gen := world.generator
	var tile := world.view_tile(c)
	var r := gen.cell_random(c, 161)
	var size := gen.cell_random(c, 162)
	var turn := gen.cell_random(c, 163) * TAU
	var off := Vector2(gen.cell_random(c, 164), gen.cell_random(c, 165)) - Vector2(0.5, 0.5)
	var stand := gen.region_value(c * 2, 9)  # where the banks are overgrown
	if tile == WorldGenerator.Tile.WATER:
		if not is_fresh(gen, c):
			return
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


## `up`: over the ground there; INF: on the water.
func _put(sets: Dictionary, what: Array, c: Vector2i, off: Vector2, from: Vector2i, turn: float, size: float, up: float) -> void:
	var place := Vector2(c) + off
	var y := world.generator.land_level(place) * Iso3D.up_of_px(Heights.level_px())
	if up == INF:
		y = -float(RollingHills.data().water) * Iso3D.up_of_px(Heights.level_px()) + 0.02
	elif view.ground != null and view.ground.kind_drawn(c) != Ground3D.NOTHING:
		y = view.ground.height_at(place + Vector2(0.5, 0.5))
		if what[0] in ["reeds", "cattails"]:  # every stem reaches the bed
			for o in 4:
				y = minf(y, view.ground.height_at(place + Vector2(0.5, 0.5) + Vector2.from_angle(o * TAU / 4.0) * 0.42 * size))
		elif what[0] == "stone":  # its back stays dry
			y = maxf(y, -float(RollingHills.data().water) * Iso3D.up_of_px(Heights.level_px()) - 0.22 * size)
		y += up
	if not sets.has(what):
		sets[what] = []
	sets[what].append(Transform3D(Basis(Vector3.UP, turn).scaled(Vector3.ONE * size), Vector3(place.x - from.x, y, place.y - from.y)))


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


func is_ready(chunk: Vector2i) -> bool:
	return not _jobs.has(chunk)
