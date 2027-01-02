class_name SwampLayer
extends WorldLayer3D
## The swamps of the 3D world: mushrooms as high as trees that shine under their caps, dead trees, small things that glow, lanterns by
## the paths, worn boards where a path crosses water, mist and sparks (data/world3d/land.json, "swamp_life"; SwampKit). It is always dim
## there: `here` says how much the hero is in the swamp, and the view takes its light by it.

const CELLS := 64  # so many cells of a chunk in one go
const WET: Array[int] = [WorldGenerator.Tile.WATER, WorldGenerator.Tile.MARSH]
const DECK := 0.30  # units over the water
const LAMPED := 3.0  # a mushroom higher than this throws light
const GLOW_AT := 1.25  # units over the ground: it shines all down its stem, and as low as a brazier the shadows are long
const SHINE := 3.0  # how strong the light of a great one is, times its colour: it lights the ground as a brazier does
const STEM := 0.62  # units: its own stem does not stand in its light

var here := 0.0  # 0: no swamp near, 1: deep in it

const PANE := Vector3(1.55, 0.62, 0.12)  # the light behind a hut's window
const UPRIGHT := Transform3D(Vector3(0.7071068, 0, -0.7071068), Vector3.UP, Vector3(0.7071068, 0, 0.7071068), Vector3.ZERO).basis  # as Fx3D.FACE

var changed := false  # a chunk has come: what is felled in it must go (FelledTrees)
var _trees := {}  # cell -> {what, stands: where, chunk ...}: what stands on the cells of trees
var _gone := {}  # cells whose tree is not drawn
var _jobs := {}  # chunk -> {next, sets, lamps, decks, trees}
var _nodes := {}  # chunk -> {node, lamps, decks}
var _decks := {}  # cell -> height of the boards, in units
var _small := InPicture.new()  # all that does not fade before the hero
var _candle: QuadMesh
var _sheets: Array[MeshInstance3D] = []
var _goal := 0.0
var _look := 0.0
var _boards: Array[Mesh] = []
var _spark: QuadMesh
var _card: QuadMesh
var _spark_stuff: ShaderMaterial


static func life() -> Dictionary:
	return RollingHills.data().swamp_life


func setup(the_view: World3DView) -> void:
	super(the_view)
	add_child(_small)
	_candle = QuadMesh.new()
	_candle.size = Fx3D.CANDLE * 2.0
	_spark = QuadMesh.new()
	_spark.size = Vector2(2, 2)
	_card = QuadMesh.new()
	_spark_stuff = ShaderMaterial.new()
	_spark_stuff.shader = preload("res://shaders/world3d/spores.gdshader")
	_spark_stuff.render_priority = 7
	for i in 3:
		var mi := MeshInstance3D.new()
		mi.name = "Mist%d" % i
		var plane := PlaneMesh.new()
		plane.size = Vector2.ONE * Water3D.WIDE
		mi.mesh = plane
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.visible = false
		var m := ShaderMaterial.new()
		m.shader = preload("res://shaders/world3d/mist.gdshader")
		if view.ground != null:
			for k: String in ["noise", "heights"]:
				m.set_shader_parameter(k, view.ground.material.get_shader_parameter(k))
		m.set_shader_parameter("far", i * 0.37)
		m.render_priority = 2 + i
		mi.material_override = m
		add_child(mi)
		_sheets.append(mi)


## The light of the day where so much of the land about is swamp.
static func dim(d: Dictionary, bog: float) -> Dictionary:
	if bog <= 0.0:
		return d
	var l := life()
	var sky := Vector3(l.sky[0], l.sky[1], l.sky[2])
	var sun := Vector3(l.sun[0], l.sun[1], l.sun[2])
	var night := clampf(1.0 - (d.sky as Vector3).y / 0.4, 0.0, 1.0) * float(l.night)
	d.sky = (d.sky as Vector3).lerp(sky * (1.0 - night), bog)
	d.sun = (d.sun as Vector3).lerp(sun * (1.0 - night), bog)
	d.lift = (d.lift as Vector3).lerp(Vector3(0.0, 0.006, 0.012), bog)
	d.gain = (d.gain as Vector3).lerp(Vector3(0.97, 1.0, 1.0), bog)
	d.lamps = lerpf(d.lamps, 1.0, bog)
	return d


## The height of the boards on a cell (units), or far down where there are none.
func deck_at(cell: Vector2i) -> float:
	return _decks.get(cell, -INF)


# --- what grows ---------------------------------------------------------------------------------------------------------

func load_chunk(chunk: Vector2i) -> bool:
	var n := world.chunk_size
	var from := chunk * n
	var gen := world.generator
	if not _jobs.has(chunk):
		free_chunk(chunk)
		if absi(from.x) > 45000:
			return true
		var any := false
		for o: Vector2i in [Vector2i.ZERO, Vector2i(n - 1, 0), Vector2i(0, n - 1), Vector2i(n - 1, n - 1), Vector2i(n / 2, n / 2)]:
			any = any or gen.biome_at(from + o) == WorldGenerator.Biome.SWAMP
		if not any:
			return true
		_jobs[chunk] = {"next": 0, "sets": {}, "lamps": [], "decks": [], "trees": {}}
		return false
	var job: Dictionary = _jobs[chunk]
	if job.next < n * n:
		for i in range(job.next, job.next + CELLS):
			var c := from + Vector2i(i % n, i / n)
			if gen.biome_at(c) == WorldGenerator.Biome.SWAMP:
				_cell(c, Vector2(c - from), job)
		job.next += CELLS
		return false
	_jobs.erase(chunk)
	_show(chunk, job)
	return true


func _cell(c: Vector2i, at: Vector2, job: Dictionary) -> void:
	var gen := world.generator
	var tile := world.view_tile(c)
	var l := life()
	if tile == WorldGenerator.Tile.ROAD:
		_path(c, at, job)
		return
	if tile == WorldGenerator.Tile.OUTCROP:
		_hut(c, at, job)
		return
	if tile not in [WorldGenerator.Tile.TREE, WorldGenerator.Tile.GRASS, WorldGenerator.Tile.TALL_GRASS, WorldGenerator.Tile.MARSH, WorldGenerator.Tile.SAND]:
		return
	if TerrainArt.town_at(gen, c) != null:
		return
	var r := gen.cell_random(c, 71)
	var size := gen.cell_random(c, 72)
	var turn := Basis(Vector3.UP, gen.cell_random(c, 75) * TAU)
	if tile == WorldGenerator.Tile.TREE:
		_tree(c, at, r, size, turn, job)
		return
	var off := Vector2(gen.cell_random(c, 73) - 0.5, gen.cell_random(c, 74) - 0.5) * 0.6
	var place := Vector3(at.x + off.x, _ground(c, off), at.y + off.y)
	var foot := place - Vector3(0, 0.05, 0)
	var grove := _grove(c)
	if tile == WorldGenerator.Tile.MARSH or tile == WorldGenerator.Tile.SAND:
		var shore := _near(c, 1, func(o: Vector2i) -> bool: return world.view_tile(o) not in WET)
		if shore and r < float(l.reeds):
			_put(job, ["reeds", int(size * 99.0) % 3], Transform3D(turn.scaled(Vector3.ONE * lerpf(0.9, 1.35, size)), foot))
			if r < float(l.cattails):
				_put(job, ["cattails", Vector3.ZERO], Transform3D(turn.scaled(Vector3.ONE * lerpf(1.0, 1.5, size)), foot))
		elif tile == WorldGenerator.Tile.MARSH and _thick(c + Vector2i(400, 0)) > 0.18 and r < 0.55:
			var up := -float(RollingHills.data().water) * Iso3D.up_of_px(Heights.level_px()) + 0.012
			_put(job, ["lily", int(size * 99.0) % 3], Transform3D(turn.scaled(Vector3.ONE * lerpf(0.8, 1.4, size)), Vector3(place.x, up, place.z)))
		return
	var path := 9  # how far the next path is, up to 2 cells
	for y in range(-2, 3):
		for x in range(-2, 3):
			if world.view_tile(c + Vector2i(x, y)) == WorldGenerator.Tile.ROAD:
				path = mini(path, maxi(absi(x), absi(y)))
	if path <= 1:
		if r < 0.10:
			_put(job, ["reeds", 0], Transform3D(turn.scaled(Vector3.ONE * 0.55), foot))
		return
	var thick := _thick(c)
	if path == 2:  # growth lines the paths
		thick += 0.20
	if tile == WorldGenerator.Tile.TALL_GRASS or _near(c, 1, func(o: Vector2i) -> bool: return world.view_tile(o) == WorldGenerator.Tile.TREE):
		thick += 0.35
	if _near(c, 1, func(o: Vector2i) -> bool: return world.view_tile(o) in WET):
		thick += 0.30
		if r < 0.6 and thick > 0.2:
			_put(job, ["reeds", int(size * 99.0) % 3], Transform3D(turn.scaled(Vector3.ONE * lerpf(0.8, 1.25, size)), foot))
			return
	if grove[1] < GROVE_WIDE * 0.8 and r > 1.0 - float(l.patch) * 3.0:  # small lights at the feet of the great ones, in the grove's colour
		var g: Vector3 = SwampKit.TREES[grove[0][0]][1]
		_put(job, ["patch" if size < 0.5 else "glowplant", g], Transform3D(turn.scaled(Vector3.ONE * lerpf(0.5, 0.9, size)), foot))
		job.lamps.append([Vector2(place.x, place.z), g * 1.1, 4.0, 0.8, 0.45, 0.3])
		return
	if thick > 0.12 and r < 0.35 + thick:
		var what := "shrub" if size < 0.42 else ("fern" if size < 0.70 else "reeds")
		var high := lerpf(0.65, 1.15, fposmod(size * 7.0, 1.0)) * clampf(0.7 + thick, 0.7, 1.25)
		_put(job, [what, Vector3.ZERO if what == "fern" else int(size * 999.0) % 3], Transform3D(turn.scaled(Vector3(1.0, 0.7, 1.0) * high * 1.3 if what == "fern" else Vector3.ONE * high), foot))
	elif r > 0.985:
		_put(job, ["spark", Vector3.ZERO], Transform3D(Basis(), place + Vector3(0, 0.4, 0)))


const GROVE := 17  # cells: one grove in each square of this size
const GROVE_WIDE := 7.5
## The colours of a grove: kinds of SwampKit.TREES that go together. Teal and blue mostly.
const HUES := [[2, 3, 4], [1, 5, 4], [2, 3, 4], [0, 6, 0], [1, 5, 3], [0, 6, 2], [8, 8, 8], [7, 7, 7]]
const HUE_SHARES := [0.24, 0.44, 0.58, 0.72, 0.82, 0.88, 0.96, 1.0]

var _noise: FastNoiseLite
var _groves := {}  # square -> [hues, middle]


## The grove whose middle is the nearest: [its kinds, how far that is in cells].
func _grove(c: Vector2i) -> Array:
	var square := Vector2i((Vector2(c) / GROVE).floor())
	var best: Array = []
	var far := INF
	for y in range(-1, 2):
		for x in range(-1, 2):
			var q := square + Vector2i(x, y)
			if not _groves.has(q):
				var gen := world.generator
				var d := gen.cell_random(q, 111)
				var hue := 0
				while hue < HUES.size() - 1 and d > HUE_SHARES[hue]:
					hue += 1
				_groves[q] = [HUES[hue], _middle_of(gen, q)]
			var to: float = (_groves[q][1] as Vector2).distance_to(Vector2(c))
			if to < far:
				far = to
				best = _groves[q][0]
	return [best, far]


static func _middle_of(gen: WorldGenerator, square: Vector2i) -> Vector2:
	return (Vector2(square) + Vector2(0.2 + 0.6 * gen.cell_random(square, 112), 0.2 + 0.6 * gen.cell_random(square, 113))) * GROVE


## How far the nearest grove's middle is, in cells.
static func grove_far(gen: WorldGenerator, c: Vector2i) -> float:
	var square := Vector2i((Vector2(c) / GROVE).floor())
	var far := INF
	for y in range(-1, 2):
		for x in range(-1, 2):
			far = minf(far, _middle_of(gen, square + Vector2i(x, y)).distance_to(Vector2(c)))
	return far


## How thick the undergrowth is: thickets (above 0) and clearings.
func _thick(c: Vector2i) -> float:
	if _noise == null:
		_noise = FastNoiseLite.new()
		_noise.seed = 31
		_noise.frequency = 0.085
		_noise.fractal_octaves = 2
	return _noise.get_noise_2dv(Vector2(c)) * 1.5


func _near(c: Vector2i, far: int, is_it: Callable) -> bool:
	for y in range(-far, far + 1):
		for x in range(-far, far + 1):
			if (x != 0 or y != 0) and is_it.call(c + Vector2i(x, y)):
				return true
	return false


## A bog hut on its stilts; where a path has taken a part of its place, a thicket.
func _hut(c: Vector2i, at: Vector2, job: Dictionary) -> void:
	var hills := world.generator.hills
	if hills == null or not hills.is_hut(c):
		return
	var h := hills.hut_of(Vector2i((Vector2(c) / RollingHills.HUTS).floor()))
	var whole := true
	for y in range(-1, 2):
		for x in range(-1, 3):
			whole = whole and world.view_tile(h + Vector2i(x, y)) == WorldGenerator.Tile.OUTCROP
	if not whole:
		for i in 2:
			_put(job, ["shrub", i], Transform3D(Basis(Vector3.UP, i * 2.0 + c.x).scaled(Vector3.ONE * 1.25), Vector3(at.x + i * 0.4 - 0.2, _ground(c), at.y)))
		return
	if c != h:
		return
	var floor_ := Vector3(at.x, world.generator.land_level(Vector2(c)) * Iso3D.up_of_px(Heights.level_px()) + 0.42, at.y)
	_put(job, ["hut", int(world.generator.cell_random(c, 120) * 2.0)], Transform3D(Basis(), floor_))
	_put(job, ["pane", 0], Transform3D(Basis(), floor_))
	_put(job, ["flame", 0], Transform3D(UPRIGHT, floor_ + SwampKit.PORCH))
	_put(job, ["air", SwampKit.FIRE * 0.11], Transform3D(_to_camera().scaled(Vector3.ONE * 1.9), floor_ + SwampKit.PORCH + TO_CAMERA * 0.6))
	job.lamps.append([Vector2(at.x + 2.2, at.y + 0.8), SwampKit.FIRE, 4.4, 1.0])
	job.lamps.append([Vector2(at.x, at.y + 2.1), SwampKit.FIRE * 0.8, 3.4, 0.9])


## What stands on a tree's cell. No cap grows through another: the great ones keep GREAT_APART cells from each other, the middling ones
## MIDDLE_APART, and under and between them only small ones stand.
func _tree(c: Vector2i, at: Vector2, r: float, size: float, turn: Basis, job: Dictionary) -> void:
	var gen := world.generator
	var l := life()
	job.get_or_add("trees", {})
	var rank := rank_of(gen, c)
	var place := Vector3(at.x, _ground(c), at.y)
	var grove := _grove(c)
	var in_grove: bool = grove[1] < GROVE_WIDE
	if rank > 0 and is_dead(r, in_grove):
		var high := lerpf(4.6, 6.0, size) if rank == 2 else lerpf(2.4, 3.2, size)
		_put(job, ["dead", int(size * 997.0) % 4], Transform3D(turn.scaled(Vector3.ONE * high / 6.0), place - Vector3(0, 0.15, 0)))
		job.trees[c] = {"what": ["dead", int(size * 997.0) % 4], "i": job.sets[["dead", int(size * 997.0) % 4]].size() - 1}
		return
	if not in_grove and rank < 2 or rank == 0 and r < 0.55:  # a thicket
		for i in 3:
			var a := (gen.cell_random(c, 94 + i) + i) * TAU / 3.0
			var s := lerpf(0.85, 1.35, gen.cell_random(c, 97 + i))
			_put_low(c, job, ["shrub" if i < 2 else "reeds", (i + int(size * 99.0)) % 3], Transform3D(turn.rotated(Vector3.UP, i * 2.0).scaled(Vector3(s, s * 1.15, s)), place + Vector3(cos(a), -0.05, sin(a)) * Vector3(0.26, 1, 0.26)))
		return
	var kind: int = grove[0][int(gen.cell_random(c, 76) * 2.999)]
	var span: Array = [l.tiny, l.small, l.great][rank]
	var tall := lerpf(span[0], span[1], size)
	if rank == 0:  # (a little group fills the cell)
		for i in 3:
			var a := (gen.cell_random(c, 91 + i) + i) * TAU / 3.0
			var part: float = tall * [1.0, 0.72, 0.52][i]
			var foot: Vector3 = place + Vector3(cos(a), 0, sin(a)) * float([0.10, 0.36, 0.40][i])
			_put_low(c, job, ["sprout", kind], Transform3D(turn.rotated(Vector3.UP, i * 2.1).scaled(Vector3.ONE * part), foot - Vector3(0, 0.03, 0)))
		return
	_put(job, ["tree", kind], Transform3D(turn.scaled(Vector3.ONE * tall), place - Vector3(0, 0.03 * tall, 0)))
	if tall > LAMPED:
		var glow: Vector3 = SwampKit.TREES[kind][1]
		job.lamps.append([Vector2(place.x, place.z), glow * SHINE * tall / 6.0, 1.5 + tall * 1.6, 0.3 + tall * 0.29, GLOW_AT, STEM])
		_put(job, ["air", glow * 0.16], Transform3D(_to_camera().scaled(Vector3.ONE * tall * 0.95), place + Vector3(0, tall * 0.5, 0) + TO_CAMERA * 0.6))


const GREAT_APART := 5.6
const MIDDLE_APART := 2.5


## What stands on the cell of a tree: 2 = a great mushroom or dead tree, 1 = a middling one, 0 = a thicket. The same for whoever asks (Gathering).
static func rank_of(gen: WorldGenerator, c: Vector2i) -> int:
	var rank := _rank(gen, c)
	if rank == 2 and not _wins(gen, c, 2, GREAT_APART):
		rank = 1
	if rank == 1 and not _wins(gen, c, 1, MIDDLE_APART):
		rank = 0
	return 0 if rank > 0 and gen.hills != null and gen.hills.hut_within(c, 6.0) else rank  # (no cap through a roof)


static func is_dead(r: float, in_grove: bool) -> bool:
	return r < float(life().dead) if in_grove else r < 0.45


## Is the tree of this cell a high mushroom? Nobody chops those (the owner, 2027-01-01).
static func is_mushroom(gen: WorldGenerator, c: Vector2i) -> bool:
	if gen.biome_at(c) != WorldGenerator.Biome.SWAMP or gen.tile_at(c) != WorldGenerator.Tile.TREE:
		return false
	var rank := rank_of(gen, c)
	if rank == 0:
		return false
	var in_grove := grove_far(gen, c) < GROVE_WIDE
	return (in_grove or rank == 2) and not is_dead(gen.cell_random(c, 71), in_grove)


## 2: may become great, 1: middling, 0: small.
static func _rank(gen: WorldGenerator, c: Vector2i) -> int:
	var d := gen.cell_random(c, 77)
	var l := life()
	return 2 if d < float(l.giants) else (1 if d < float(l.giants) + float(l.middling) else 0)


## Does a cell outdo all others of its rank round it? (The same answer from whichever chunk one asks.)
static func _wins(gen: WorldGenerator, c: Vector2i, rank: int, apart: float) -> bool:
	var mine := gen.cell_random(c, 90)
	var far := ceili(apart)
	for y in range(-far, far + 1):
		for x in range(-far, far + 1):
			var o := c + Vector2i(x, y)
			if o == c or x * x + y * y >= apart * apart:
				continue
			var other := _rank(gen, o)
			var beaten := other >= rank and gen.cell_random(o, 90) > mine
			if rank == 1 and other == 2 and x * x + y * y < 4.5:  # (no room at a great one's roots)
				beaten = true
			if beaten and gen.tile_at(o) == WorldGenerator.Tile.TREE:
				return false
	return true


func _ground(c: Vector2i, off := Vector2.ZERO) -> float:
	var place := Vector2(c) + Vector2(0.5, 0.5) + off
	if view.ground != null and view.ground.kind_drawn(c) != Ground3D.NOTHING:
		return view.ground.height_at(place)
	return world.generator.land_level(Vector2(c) + off) * Iso3D.up_of_px(Heights.level_px())


## A path: boards where it runs between water, now and then a lantern beside it.
func _path(c: Vector2i, at: Vector2, job: Dictionary) -> void:
	var gen := world.generator
	if TerrainArt.town_at(gen, c) != null:
		return
	var wet := 0
	for y in range(-1, 2):
		for x in range(-1, 2):
			wet += int(world.view_tile(c + Vector2i(x, y)) in WET)
	var along_x := world.view_tile(c + Vector2i(1, 0)) == WorldGenerator.Tile.ROAD and world.view_tile(c + Vector2i(-1, 0)) == WorldGenerator.Tile.ROAD
	if wet >= 2:
		var up := -float(RollingHills.data().water) * Iso3D.up_of_px(Heights.level_px()) + DECK
		job.decks.append([c, up + 0.03])
		for i in 4:
			var dice := gen.cell_random(c, 80 + i)
			if dice < float(life().gone):
				continue
			var s := (i - 1.5) * 0.25
			var sunk := 0.05 * gen.cell_random(c, 84 + i)
			var lean := Basis.from_euler(Vector3((dice - 0.6) * 0.10, (0.0 if along_x else PI * 0.5) + (dice - 0.6) * 0.16, 0.0))
			_put(job, ["board", int(dice * 997.0) % 4], Transform3D(lean, Vector3(at.x + (s if along_x else 0.0), up - sunk, at.y + (0.0 if along_x else s))))
	if gen.cell_random(c, 78) < float(life().lantern) and gen.pois.poi_at(c).get("type", "") != "swamp_grotto":  # (braziers burn there)
		for d: Vector2i in Ground3D.AROUND:
			var t := world.view_tile(c + d)
			if t == WorldGenerator.Tile.GRASS or t == WorldGenerator.Tile.TALL_GRASS or t == WorldGenerator.Tile.MARSH:
				var turn := Basis(Vector3.UP, atan2(d.y, -d.x))
				var foot := Vector3(at.x + d.x * 0.85, _ground(c + d), at.y + d.y * 0.85)
				_put(job, ["lantern", 0], Transform3D(turn, foot))
				var lamp := foot + turn * SwampKit.LAMP
				_put(job, ["flame", 0], Transform3D(UPRIGHT, lamp))
				_put(job, ["air", SwampKit.FIRE * 0.11], Transform3D(_to_camera().scaled(Vector3.ONE * 1.9), lamp + TO_CAMERA * 0.6))
				job.lamps.append([Vector2(lamp.x, lamp.z), SwampKit.FIRE, 4.4, 1.0])
				return


const TO_CAMERA := Vector3(0.6123724, 0.5, 0.6123724)


static func _to_camera() -> Basis:
	return Basis.looking_at(-TO_CAMERA, Vector3.UP)


## A part of the thicket of a cell.
static func _put_low(c: Vector2i, job: Dictionary, what: Array, at: Transform3D) -> void:
	if not job.trees.has(c):
		job.trees[c] = {"what": ["low"], "parts": []}
	job.trees[c].parts.append([what[0], at.origin])
	_put(job, what, at)


static func _put(job: Dictionary, what: Array, at: Transform3D) -> void:
	if not job.sets.has(what):
		job.sets[what] = []
	job.sets[what].append(at)


## Four worn boards, lying across x.
func _board(i: int) -> Mesh:
	if _boards.is_empty():
		var rng := RandomNumberGenerator.new()
		rng.seed = 9
		for k in 4:
			var st := SwampKit.start()
			SwampKit._box(st, Transform3D(), Vector3(0.21, 0.07, rng.randf_range(1.0, 1.3)), SwampKit.ROTTEN.lerp(SwampKit.MOSSY, k * 0.2), 11, 1.4, rng, 0.022)
			for z: float in [-0.42, 0.42]:
				SwampKit._box(st, Transform3D(Basis(), Vector3(0, -0.34, z)), Vector3(0.12, 0.62, 0.12), SwampKit.ROTTEN * 0.7, 8, 1.2, rng, 0.015)
			_boards.append(st.commit())
	return _boards[i]


func _show(chunk: Vector2i, job: Dictionary) -> void:
	var node := Node3D.new()
	var from := chunk * world.chunk_size
	node.position = Iso3D.place(from, 0.0)
	for what: Array in job.sets:
		var list: Array = job.sets[what]
		var mesh: Mesh
		var more := PackedFloat32Array()
		var stuff: Material = RockLayer.stuff()
		var shadow := true
		match what[0]:
			"tree":
				var t: Array = SwampKit.TREES[what[1]]
				mesh = SwampKit.model(t[0])
				stuff = SwampKit.glowing(t[0], t[1], t[2])
			"sprout":  # (small: its lighter form)
				var t: Array = SwampKit.TREES[what[1]]
				mesh = SwampKit.model(t[0] + "_small")
				stuff = SwampKit.glowing(t[0], t[1], t[2])
			"reeds", "shrub", "lily":
				mesh = SwampKit.growth(what[0], what[1])
				stuff = SwampKit.glowing(what[0], Vector3.ZERO, Vector3.ZERO, 0.0, 0.0, 0.0 if what[0] == "lily" else 0.7)
				shadow = false
			"dead":
				mesh = SwampKit.dead_tree(what[1])
			"air":
				mesh = _card
				stuff = SwampKit.air(what[1])
				shadow = false
			"spark":
				mesh = _spark
				stuff = _spark_stuff
				shadow = false
			"board":
				mesh = _board(what[1])
			"hut":
				mesh = SwampKit.hut(what[1])
			"lantern":
				mesh = SwampKit.lantern()
			"flame":
				mesh = _candle
				stuff = Fx3D.candle()
				shadow = false
			"pane":
				mesh = SwampKit.pane()
				stuff = SwampKit.pane_light()
				shadow = false
			_:
				mesh = SwampKit.model(what[0])
				stuff = SwampKit.glowing(what[0], what[1], Vector3.ZERO, 0.0, {"patch": 0.5, "glowplant": 0.55}.get(what[0], 0.0), 0.0 if what[0] == "patch" else 1.0)
				shadow = false
		if what[0] == "spark":
			for i in list.size():
				var g: Vector3 = [SwampKit.TEAL, SwampKit.GREEN, SwampKit.BLUE, SwampKit.AMBER][i % 4]
				var o: Vector3 = list[i].origin
				more.append_array([g.x, g.y, g.z, 1.0, fposmod(o.x * 3.7, 1.0), fposmod(o.z * 5.1, 1.0), fposmod(o.x * 9.3 + o.z, 1.0), fposmod(o.z * 7.7, 1.0)])
		if not what[0] in ["tree", "dead", "hut", "pane"]:
			_small.add(chunk, from, what[0], mesh, stuff, shadow, list, more)
			continue
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = mesh
		mm.instance_count = list.size()
		for i in list.size():
			mm.set_instance_transform(i, list[i])
		var mi := MultiMeshInstance3D.new()
		mi.name = str(what[0])
		mi.multimesh = mm
		mi.material_override = stuff
		if not shadow:
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		view.front.add(mi, list, SwampKit.hut(0) if what[0] == "pane" else null)  # (goes see-through before the hero; a window with its hut)
		for t: Dictionary in job.trees.values():
			if t.what == what:
				t.merge({"list": list, "mi": mi, "stands": list[t.i]})
		node.add_child(mi)
	add_child(node)
	var lamps: Array[int] = []
	var fires := []  # [number, colour, dice]
	var breaths := []  # the same for what grows
	var o := Vector2(node.position.x, node.position.z)
	for l: Array in job.lamps:
		var c: Vector3 = l[1]
		lamps.append(view.grid.add(o + l[0], Color(c.x, c.y, c.z), l[2], l[3], float(l[4]) if l.size() > 4 else LightGrid.LAMP))
		if l.size() > 5:
			view.grid.stand(lamps[-1], float(l[5]))
			breaths.append([lamps[-1], Color(c.x, c.y, c.z), LampKeeper.dice_of(Vector2i(l[0].floor()))])
		if absf(c.y / maxf(c.x, 0.01) - SwampKit.FIRE.y / SwampKit.FIRE.x) < 0.01:  # (a lantern or a hut; the glowing plants are no fire)
			fires.append([lamps[-1], Color(c.x, c.y, c.z), LampKeeper.dice_of(Vector2i(l[0].floor()))])
	for c: Vector2i in job.trees:
		var t: Dictionary = job.trees[c]
		t.merge({"chunk": chunk, "from": from, "node": node})
		_trees[c] = t
	for d: Array in job.decks:
		_decks[d[0]] = d[1]
	_nodes[chunk] = {"node": node, "fires": fires, "breaths": breaths, "lamps": lamps, "decks": job.decks, "trees": job.trees.keys()}
	changed = true


func free_chunk(chunk: Vector2i) -> void:
	_jobs.erase(chunk)
	if not _nodes.has(chunk):
		return
	var n: Dictionary = _nodes[chunk]
	n.node.queue_free()
	_small.drop(chunk)
	for l: int in n.lamps:
		view.grid.remove(l)
	for d: Array in n.decks:
		_decks.erase(d[0])
	for c: Vector2i in n.trees:
		_trees.erase(c)
		_gone.erase(c)
	_nodes.erase(chunk)


func is_ready(chunk: Vector2i) -> bool:
	return not _jobs.has(chunk)


# --- what is felled -----------------------------------------------------------------------------------------------------

## As Plants3D.tree_on: the dead tree of a cell: [its name for FelledTrees, how it stands in the scene], or [].
func tree_on(cell: Vector2i) -> Array:
	var t: Dictionary = _trees.get(cell, {})
	if not t.has("stands") or not is_instance_valid(t.node):
		return []
	return ["sw_%s_%d" % t.what, Transform3D((t.stands as Transform3D).basis, (t.stands as Transform3D).origin + (t.node as Node3D).position)]


## Does a thicket stand there: shrubs and reeds, or a group of low mushrooms? Where, or INF.
func thicket_on(cell: Vector2i) -> Vector3:
	var t: Dictionary = _trees.get(cell, {})
	return (t.node as Node3D).position + t.parts[0][1] if t.has("parts") and is_instance_valid(t.node) else Vector3.INF


## These cells' trees are not drawn from now on.
func leave_out(cells: Dictionary) -> void:
	for cell: Vector2i in _gone.keys() + cells.keys():
		var away := cells.has(cell)
		if away != _gone.has(cell) and _trees.has(cell):
			_take(_trees[cell], away)
			if away:
				_gone[cell] = true
			else:
				_gone.erase(cell)


func _take(t: Dictionary, away: bool) -> void:
	if t.has("parts"):
		for p: Array in t.parts:
			_small.hide_at(t.chunk, t.from, p[0], p[1], away)
	elif is_instance_valid(t.mi):
		t.list[t.i] = Transform3D(Basis.from_scale(Vector3.ONE * 0.0001), (t.stands as Transform3D).origin + Vector3.DOWN * 4.0) if away else t.stands
		for i in t.list.size():  # (the front layer sorts them anew when it looks)
			t.mi.multimesh.set_instance_transform(i, t.list[i])
		t.mi.multimesh.visible_instance_count = -1
		view.front.again()


# --- every frame --------------------------------------------------------------------------------------------------------

func shift(by: Vector3) -> void:
	super(by)
	_small.again()


func step(delta: float) -> void:
	if view.rig != null and view.rig.camera.is_inside_tree():
		var picture := view.rig.camera.get_viewport().get_visible_rect().size
		_small.look(view.rig.camera, picture.x / maxf(picture.y, 1.0))
	var t := Time.get_ticks_msec() / 1000.0
	for m: ShaderMaterial in [SwampKit.pane_light(), SeeThrough.inside(SwampKit.pane_light())]:
		m.set_shader_parameter("tone", PANE * FireLight.at(t, 0.37, false))
	for chunk: Vector2i in _nodes:
		for f: Array in _nodes[chunk].fires:
			view.grid.tint(f[0], f[1] * FireLight.at(t, f[2], false))
			view.grid.burn(f[0], FireLight.size(t, f[2]), FireLight.shake(t, f[2]))
		for f: Array in _nodes[chunk].breaths:  # no fire: the light swells and sinks slowly, by 5%
			var breath := 1.0 + 0.05 * sin(t * 0.8 + float(f[2]) * TAU)
			view.grid.tint(f[0], f[1] * breath)
			view.grid.burn(f[0], breath)
	_look -= delta
	if _look <= 0.0:
		_look = 0.4
		_goal = swampy(World3DView.ground_of(hero.cell)) if not hero.in_dungeon() else 0.0
		if view.hour < 0.0:
			here = _goal
	here = move_toward(here, _goal, delta / 5.0)
	var at := view.place_of(hero)
	for i in 3:
		var s := _sheets[i]
		s.visible = here > 0.01
		if s.visible:
			s.position = Vector3(at.x, [0.0, 0.5, 1.3][i], at.z)
			var o := Iso3D.origin
			(s.material_override as ShaderMaterial).set_shader_parameter("origin", Vector2(posmod(o.x, 768), posmod(o.y, 768)))
			(s.material_override as ShaderMaterial).set_shader_parameter("thick", float(life().mist[i]) * here)


## How much of the land round a cell is swamp, 0 to 1.
func swampy(cell: Vector2i) -> float:
	if absi(cell.x) > 45000:
		return 0.0
	var n := 0
	for i in 8:
		var way := Vector2.from_angle(TAU * i / 8.0)
		for far: float in [5.0, 12.0]:
			n += int(world.generator.biome_at(cell + Vector2i((way * far).round())) == WorldGenerator.Biome.SWAMP)
	return smoothstep(0.25, 0.85, n / 16.0)
