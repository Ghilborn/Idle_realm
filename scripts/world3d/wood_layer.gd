class_name WoodLayer
extends WorldLayer3D
## What grows and lies under trees that stand close (S4-01 to S4-03): the floor of leaves and needles (Ground3D.WOOD_FLOOR), ferns that give way
## to the hero, and at the feet of the trees brambles, young hazels, fallen trunks, boughs and stumps. In the middle of a big wood stands one
## giant hollow oak. Where a wood is the land of the game says by itself (WorldGenerator's woods); whatever is solid here lies on cells
## that a tree blocks already, so nobody's way changes. Only in the 3D world; --wood3d=0 switches it off.

const CELLS := 128  # so many cells of a chunk in one go
const GIANT := "tr_oak_giant"
const SQUARE := 48  # cells: at most one giant oak in each square of this size
const SHARE := 0.3  # so many of the squares have one
const ROOM := 3.2  # cells round it where no other tree grows
const NONE := Vector2i(1 << 30, 0)
const PICTURES: Array[String] = ["models_woods"]

const PLOT := 9  # cells: at most one fallen trunk in each square of this size
const FALLEN := 0.55  # so many of them have one, where three trees stood in a row
const PATCHES := 2.1  # how bright the spots of sun are on the floor of a wood (ground.gdshader). --lightpatches=0 = none
const TURNED := 0.38  # how far the leaf trees have turned: every seventh of them, in groups
const FEWER := 0.27  # so many of the trees of a wood are not there: one sees its trunks and its floor

static var on := -1
static var ages := -1  # 0 or 1 once it is known: are there young and old trees? --treeages=0 = no
static var _logs := {}  # [seed, square] -> [the cell of a trunk's middle, the way it lies], or []
static var _giants := {}  # [seed, square] -> the cell north-west of its foot, or NONE
static var _plant: Material

var _jobs := {}  # chunk -> {next, sets}
var _drawn := InPicture.new()
var _held := false
var _lit := false  # the ground knows how bright the sun falls through the crowns
var felled: FelledTrees  # null: switched off


static func wanted() -> bool:
	if on < 0:
		on = int(World3DView.wanted() and not "--wood3d=0" in OS.get_cmdline_user_args())
	return on == 1


func setup(the_view: World3DView) -> void:
	super(the_view)
	add_child(_drawn)
	if wanted():
		SetLibrary.ask(PICTURES)
	if has_ages():
		Pieces3D.leaf_material().set_shader_parameter("autumn", autumn())
	if FelledTrees.wanted():
		felled = FelledTrees.new()
		add_child(felled)
		felled.setup(the_view)


## How deep in a wood or a copse a cell lies: 0 = outside, 1 = where its trees stand closest.
static func depth(gen: WorldGenerator, cell: Vector2i) -> float:
	var grove := gen.region_value(cell, 3)
	if grove <= 0.42:
		return 0.0
	var f: float = gen._forest.get_noise_2d(cell.x, cell.y) - gen._params[WorldGenerator.Biome.MEADOW].forest_threshold
	return clampf(maxf(minf(f / 0.10, (grove - 0.42) / 0.10), (grove - 0.70) / 0.05), 0.0, 1.0)


## Do leaves cover the ground here? They reach a little further than the trees, and their edge is ragged.
static func is_floor(gen: WorldGenerator, cell: Vector2i) -> bool:
	var grove := gen.region_value(cell, 3)
	if grove <= 0.36:
		return false
	var f: float = gen._forest.get_noise_2d(cell.x, cell.y) - gen._params[WorldGenerator.Biome.MEADOW].forest_threshold
	if maxf(minf(f + 0.05, (grove - 0.38) * 0.8), (grove - 0.67) * 1.5) <= 0.05 * gen.cell_random(cell, 141):
		return false
	for y in range(-2, 3):  # (no leaves where no tree stands near)
		for x in range(-2, 3):
			if absi(x) + absi(y) < 4 and gen.tile_at(cell + Vector2i(x, y)) == WorldGenerator.Tile.TREE:
				return true
	return false


## Does this tree of a wood give way to light? (WorldGenerator._base_tile: grass is there instead. No path, town or place changes by it.)
static func clears(gen: WorldGenerator, cell: Vector2i) -> bool:
	return gen.cell_random(cell, 139) < FEWER and depth(gen, cell) > 0.0


## The fallen trunk that takes this cell: [the cell of its middle, the way it lies], or []. It lies where three trees stood in a row; they are not drawn.
static func log_at(gen: WorldGenerator, cell: Vector2i) -> Array:
	var square := Vector2i((Vector2(cell) / PLOT).floor())
	var key := [gen.world_seed, square]
	if not _logs.has(key):
		var best := []
		var least := 2.0
		for i in (PLOT - 2) * (PLOT - 2) if gen.cell_random(square, 137) < FALLEN else 0:
			var c := square * PLOT + Vector2i(1 + i % (PLOT - 2), 1 + i / (PLOT - 2))
			var r := gen.cell_random(c, 138)
			if r >= least or not is_tree(gen, c) or depth(gen, c) <= 0.0:
				continue
			for way: Vector2i in [Vector2i.RIGHT, Vector2i.DOWN]:
				if is_tree(gen, c - way) and is_tree(gen, c + way) and [c - way, c, c + way].all(func(o: Vector2i) -> bool: return giant_near(gen, o) == NONE):
					best = [c, way]
					least = r
					break
		if _logs.size() > 20000:
			_logs.clear()
		_logs[key] = best
	var l: Array = _logs[key]
	return l if not l.is_empty() and (cell == l[0] or cell == l[0] + l[1] or cell == l[0] - l[1]) else []


## The giant oak whose room a cell lies in: the cell north-west of its foot (it stands on four that trees block), or NONE.
static func giant_near(gen: WorldGenerator, cell: Vector2i) -> Vector2i:
	var g := _giant_of(gen, Vector2i((Vector2(cell) / SQUARE).floor()))
	return g if g != NONE and (Vector2(cell) - Vector2(g) - Vector2(0.5, 0.5)).length() < ROOM else NONE


static func _giant_of(gen: WorldGenerator, square: Vector2i) -> Vector2i:
	var key := [gen.world_seed, square]
	if not _giants.has(key):
		var best := NONE
		var least := 2.0
		for i in 1600 if gen.cell_random(square, 148) < SHARE else 0:  # (it keeps 4 cells from the edge of its square, so nobody has to look at two)
			var c := square * SQUARE + Vector2i(4 + i % 40, 4 + i / 40)
			var r := gen.cell_random(c, 142)
			if r >= least or not is_tree(gen, c) or depth(gen, c) < 0.4:
				continue
			if [c, c + Vector2i.RIGHT, c + Vector2i.DOWN, c + Vector2i.ONE].all(func(o: Vector2i) -> bool: return is_tree(gen, o)):
				best = c
				least = r
		_giants[key] = best
	return _giants[key]


const AGES := {"oak": true, "birch": true, "pine": true, "willow": true}  # the kinds that have a young and an old one: tr_oak_young, tr_oak_old


## How many of the oaks, birches and willows stand in autumn colours, 0 to 1. --autumn=0.3; the game has no seasons, so they are a few groups all the year.
static func autumn() -> float:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--autumn="):
			return float(a.trim_prefix("--autumn="))
	return TURNED


static func patches() -> float:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--lightpatches="):
			return float(a.trim_prefix("--lightpatches="))
	return PATCHES


static func has_ages() -> bool:
	if ages < 0:
		ages = int(wanted() and not "--treeages=0" in OS.get_cmdline_user_args())
	return ages == 1


## All young and old trees (PieceLayer fetches them with the others).
static func aged_ones() -> Array[String]:
	var out: Array[String] = []
	for kind: String in AGES if has_ages() else {}:
		out.append_array(["tr_%s_young" % kind, "tr_%s_old" % kind])
	return out


## How old the wild tree of a cell is: the piece that PieceLayer plants in place of `id`. Young ones stand at the rim of a wood and in clearings beside
## it, old ones deep in it and now and then alone in the open.
static func aged(gen: WorldGenerator, cell: Vector2i, id: String) -> String:
	var kind := id.get_slice("_", 1)
	if not has_ages() or not AGES.has(kind):
		return id
	var deep := depth(gen, cell)
	var old := 0.16 if deep >= 0.5 else 0.05 if deep > 0.0 else 0.12
	var young := 0.10 if deep >= 0.5 else 0.40 if deep > 0.0 else 0.24
	var r := gen.cell_random(cell, 153)
	return "tr_%s_old" % kind if r < old else "tr_%s_young" % kind if r > 1.0 - young else id


static func is_tree(gen: WorldGenerator, c: Vector2i) -> bool:
	return gen.tile_at(c) == WorldGenerator.Tile.TREE


## What PieceLayer plants on a tree's cell near a giant oak: the oak itself [piece, size, where in the cell], nothing [], or null = as everywhere.
static func instead(gen: WorldGenerator, cell: Vector2i) -> Variant:
	var g := giant_near(gen, cell)
	if g == NONE:
		return null if log_at(gen, cell).is_empty() else []
	return [GIANT, 1.0, Vector2(0.5, 0.5)] if cell == g else []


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
			SetLibrary.hold(PICTURES)
			_held = true
		_jobs[chunk] = {"next": 0, "sets": {}}
	var job: Dictionary = _jobs[chunk]
	for i in range(job.next, mini(job.next + CELLS, n * n)):
		_cell(from + Vector2i(i % n, i / n), from, job.sets)
	job.next += CELLS
	if job.next < n * n:
		return false
	_jobs.erase(chunk)
	for what: String in job.sets:
		if what == "fern":
			_drawn.add(chunk, from, what, SwampKit.model("fern"), SwampKit.glowing("fern", Vector3.ZERO, Vector3.ZERO, 0.0, 0.0, 1.0), false, job.sets[what])
		elif what.begins_with("tr_"):
			_drawn.add(chunk, from, what, Pieces3D.mesh_of(what, 1), Pieces3D.leaves_of(what), false, job.sets[what])
		else:
			_drawn.add(chunk, from, what, Pieces3D.mesh_of(what), _stuff(), true, job.sets[what])
	return true


static func _stuff() -> Material:
	if _plant == null:
		_plant = PieceLayer.skin("models_woods").duplicate()
		(_plant as ShaderMaterial).set_shader_parameter("leafy", 0.7)
	return _plant


func _cell(c: Vector2i, from: Vector2i, sets: Dictionary) -> void:
	var gen := world.generator
	var deep := depth(gen, c)
	if deep <= 0.0 or gen.biome_at(c) != WorldGenerator.Biome.MEADOW or TerrainArt.town_at(gen, c) != null:
		return
	var tile := world.view_tile(c)
	var r := gen.cell_random(c, 143)
	var size := gen.cell_random(c, 144)
	var turn := gen.cell_random(c, 145) * TAU
	var off := Vector2(gen.cell_random(c, 146), gen.cell_random(c, 147)) - Vector2(0.5, 0.5)
	if tile == WorldGenerator.Tile.TREE:
		var g := giant_near(gen, c)
		if g != NONE:
			if not Rect2i(g, Vector2i(2, 2)).has_point(c):  # (the trees that make room for it: a thicket in their place, or an old stump)
				_put(sets, "wo_old_stump" if r < 0.3 else "wo_bramble", c, off * 0.2, from, turn, lerpf(0.9, 1.1, size))
			return
		var l := log_at(gen, c)
		if not l.is_empty():
			if c == l[0]:
				_put(sets, "wo_fallen_log", c, Vector2.ZERO, from, (0.0 if l[1].x == 1 else -PI * 0.5) + (PI if size < 0.5 else 0.0) + off.x * 0.2, lerpf(0.92, 1.08, r))
			elif r < 0.5:
				_put(sets, "fern", c, Vector2(l[1].y, l[1].x) * (0.55 if r < 0.25 else -0.55), from, turn, lerpf(0.8, 1.2, size))
			return
		var trunk := (Vector2(gen.cell_random(c, 73), gen.cell_random(c, 74)) - Vector2(0.5, 0.5)) * 0.36  # (PieceLayer._plant)
		var away := (-trunk.normalized() if trunk.length() > 0.03 else Vector2.RIGHT) * 0.34
		if r < 0.05:
			_put(sets, "wo_old_stump", c, away, from, turn, lerpf(0.65, 0.85, size))
		elif r < 0.12:
			_put(sets, "wo_bramble", c, away * 0.8, from, turn, lerpf(0.62, 0.88, size))
		elif r < 0.19:
			_put(sets, "tr_bush_hazel", c, away * 0.8, from, turn, lerpf(0.40, 0.62, size))
		elif r < 0.36:
			_put(sets, "fern", c, away, from, turn, lerpf(0.9, 1.4, size))
		return
	if tile != WorldGenerator.Tile.GRASS and tile != WorldGenerator.Tile.TALL_GRASS or TerrainArt._kept_short(gen, c):
		return
	var by_tree := 0
	for o: Vector2i in [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]:
		by_tree += int(is_tree(gen, c + o))
	var bed := gen.region_value(c * 3, 7)  # ferns stand together, with bare floor between
	if r < clampf((bed - 0.52) * 4.0, 0.0, 0.50) * (0.45 + 0.35 * by_tree) * (0.4 + 0.6 * deep):
		_put(sets, "fern", c, off * 0.8, from, turn, lerpf(0.85, 1.45, size))
		if size > 0.75:
			_put(sets, "fern", c, -off * 0.9 + Vector2(0.1, -0.1), from, turn + 2.0, lerpf(0.6, 1.0, r * 2.0))
	elif r > 0.990 - 0.004 * by_tree and deep > 0.3:
		_put(sets, "wo_bough", c, off * 0.4, from, turn, lerpf(0.85, 1.15, size))


func _put(sets: Dictionary, what: String, c: Vector2i, off: Vector2, from: Vector2i, turn: float, size: float) -> void:
	var place := Vector2(c) + off
	var basis := Basis(Vector3.UP, turn).scaled(Vector3.ONE * size)
	if not sets.has(what):
		sets[what] = []
	sets[what].append(Transform3D(basis, Vector3(place.x - from.x, _ground(c, place), place.y - from.y)))


func _ground(c: Vector2i, place: Vector2) -> float:
	if view.ground != null and view.ground.kind_drawn(c) != Ground3D.NOTHING:
		return view.ground.height_at(place + Vector2(0.5, 0.5))
	return world.generator.land_level(place) * Iso3D.up_of_px(Heights.level_px())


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
	if felled != null:
		felled.position -= by  # (it moves its own things)
		felled.shift(by)


func step(delta: float) -> void:
	if not _lit and wanted() and view.ground != null and view.ground.material != null:
		_lit = true
		view.ground.material.set_shader_parameter("patches", patches())
	if felled != null:
		felled.step(delta)
	if wanted() and view.rig != null and view.rig.camera.is_inside_tree():
		var picture := view.rig.camera.get_viewport().get_visible_rect().size
		_drawn.look(view.rig.camera, picture.x / maxf(picture.y, 1.0))


func is_ready(chunk: Vector2i) -> bool:
	return not _jobs.has(chunk)


func finish() -> void:
	if felled != null:
		felled.finish()
	_plant = null
