class_name Ground3D
extends WorldLayer3D
## The ground of the world as one surface without tiles (docs/plans/world_rebuild/GUIDE.md 5.4, stages/stage_2.md S2-04).
## In the game it is a layer of World3DView, which calls it. Beside the game: setup_world(world) and then work(cell) every frame, or
## setup_made() with functions of your own (scenes/ground_look.tscn, tests).
## What lies on each cell goes into a small picture that wraps round every 256 cells (`map`), its height into a second one
## (`heights`, half cells); one mesh a chunk is bent and painted by shaders/world3d/ground.gdshader from the two.
## It follows Iso3D.origin by itself.

const FILE := "res://data/world3d/ground.json"
const SHADER := preload("res://shaders/world3d/ground.gdshader")
const N := 256  # cells along one side of the window. A chunk may be loaded at most N / 2 cells from the hero
const PERIOD := 768  # every pattern of the shader repeats after this many cells, so the moving origin shows no jump
const CHUNK := 16
const TURF := 0.05  # units: so much higher grass stands than what lies beside it (as ground_lies.gdshaderinc has it)
const LEVEL := 0.002  # levels: land that differs less is level
const SMOOTH := 0.045  # levels: land that bends less between the corners of its cells needs no points there
const READY_USEC := 15000  # script time a call behind a loading screen
const REACH := 2  # cells from which a wall darkens the ground
const DARK := [0.10, 0.24, 0.32, 0.24, 0.10]  # how a wall's shade spreads: about 1.5 cells to each side
const MAX_KINDS := 32
## How a kind is laid: two copies of its picture, one of them turned or only shifted; one picture; or a tile of the existing
## game with real stones or blades (tools/world3d/ground_tiles.py; the kind names it as "tile").
const COPIES := ["turned", "combed", "whole", "stones", "blades"]
const TILE := "res://assets/world3d/ground/tiles_%s.png"
const TILES := {"town": [0, 6.0], "town_sand": [0, 6.0], "lawn": [1, 4.8], "path": [2, 8.0], "soil": [3, 8.0], "sand": [4, 8.0], "moss": [6, 8.0], "mud": [7, 8.0], "litter": [8, 4.0]}  # layer, units across: as ground_tiles.py has them
## The colours of the stones of a paving with their shares, as the old tiles had them (tools/blender/roads4_setts.py).
const STONES := {
	"town": {"b4b7bd": 4, "aeb2ba": 3, "babbbd": 2, "b1b4bb": 2, "b8b5af": 2, "a8abb3": 2, "92949b": 1},
	"town_sand": {"c9b48e": 4, "c4ae88": 3, "d0bd9a": 2, "c0a880": 2, "cdb78f": 2, "b89f78": 2, "a89070": 1},  # (the same stones in a desert city: DesertCity)
}
const VIVID := 1.5  # the old tiles were lit by white light; under a warm sun and a blue sky their colours would run together
const STREET := -1.0
const NONE := Vector2i(1 << 30, 1 << 30)
const PLAIN := GroundBlend.GRASS
## Kinds of our own, after those of GroundBlend.
const MAIN_STREET := 17
const SIDE_STREET := 18
const YARD := 19
const MARKET := 20
const STONE_FLOOR := 21
const PLANKS := 22
const NOTHING := 23
const DESERT_STREETS: Array[int] = [25, 26, 27]  # main street, side street and market of a desert city (DesertCity)
const DESERT_LANE := 28
const WOOD_FLOOR := 29  # leaves and needles under trees that stand close (WoodLayer)
const HOUSE_FLOOR := 24  # boards like PLANKS, but they end inside the walls: what lies round the house wins the border

signal kerb_known(chunk: Vector2i)  ## the kerb of a chunk of a town can be laid (again)

var budget_usec := 500  # script time a frame for new ground while the hero walks
var spent_usec := 0  # script time of the last step
var sent_usec := 0  # of it: handing the two pictures to the graphics chip
var material: ShaderMaterial
var kerb: KerbLines  # where the kerb of the towns runs: paving and loose land end at it (Kerb3D lays the stones)
var low := 0.0  # height of level ground. (A finished set has its floors 0.1 over the ground: it stands that much higher, or this is -0.1.)

var grass: Grass3D  # the blades that stand on it
var length_at := Callable()  # (cell) -> which grass grows there (Grass3D.LAWN...)

var _kind_at := Callable()  # (cell) -> kind
var _solid_at := Callable()  # (cell) -> 0 to 1: how much the thing on the cell keeps the sky off; STREET on a street
var _ragged_at := Callable()  # (cell) -> 0 to 1: how much its borders wander
var _relief_at := Callable()  # (cell) -> relief byte (Heights)
var _has_relief := Callable()  # (Rect2i) -> bool
var built_at := Callable()  # (cell) -> does a building stand there? Not set: nowhere
var land_at := Callable()  # (place in cells) -> levels: hills and valleys. Set it before setup_world() or setup_made()

var _map := PackedByteArray()  # r: kind, g: openness, b: how far inside a street, a: how ragged borders are
var _high := PackedFloat32Array()  # in levels (Heights): the land's own shape, terraces and dips; a level is level_high units
var _side := PackedByteArray()  # r: which side of the kerb a corner point of the half cells is on (above 0.5: the road's), g: is there a kerb near
var _side_image: Image
var _side_texture: ImageTexture
var _side_new := false
var _ask_anew := false  # the map is out of date
var _kerb_chunk := NONE  # the chunk whose kerb is worked out: its kinds are in the map
var _side_slots := {}  # places of the window that hold a kerb
var _map_image: Image
var _wet := PackedByteArray()  # 255 where clear water lies: its smaller copies (mipmaps) say how far the shore is
var _wet_texture: ImageTexture
var _damp := PackedByteArray()  # four to a cell: how near a great river's water is (255: in it, 0: three cells off), how high the land beside it lies (levels / 4), how much of the water is the river's own and not the sea's
var _damp_texture: ImageTexture
var _high_image: Image
var _map_texture: ImageTexture
var _high_texture: ImageTexture
var _crest := PackedFloat32Array()  # two a half cell: DesertDunes.crest_at
var _crest_image: Image
var _crest_texture: ImageTexture
var _crest_new := false
var _crest_is_at := Callable()  # (place in cells) -> DesertDunes.crest_at
var _map_new := false
var _high_new := false
var _chunks := {}  # chunk -> MeshInstance3D
var _todo := {}  # chunk -> null (not begun) or {row, solid, raised}
var _held := {}  # chunks that the view is having done (load_chunk): work() leaves them alone
var _coarse := {}  # chunk -> true: drawn with the few corners of level land
var _done: Array = []  # [chunk, raised]: finished, shown as soon as their pictures are sent
var _owner := {}  # place in the window -> the chunk whose heights and kinds lie there now
var _rough := {}  # chunks at the rim of the loaded land, done without a look at what is beyond it
var _origin := Vector2i(1 << 30, 0)
var _level_high := 0.8165

static var _about: Array = []
static var _turfs := PackedByteArray()  # kind -> 1 = grass with blades
static var _noise: Array[ImageTexture] = []
static var _flat_mesh: ArrayMesh
static var _fine_points := PackedVector3Array()
static var _fine_mesh: ArrayMesh


func _init() -> void:
	_level_high = Iso3D.up_of_px(Heights.level_px())
	_map.resize(N * N * 4)
	_high.resize(N * N * 4)
	_crest.resize(N * N * 8)
	_crest_image = Image.create_from_data(N * 2, N * 2, false, Image.FORMAT_RGF, _crest.to_byte_array())
	_crest_texture = ImageTexture.create_from_image(_crest_image)
	_map_image = Image.create_from_data(N, N, false, Image.FORMAT_RGBA8, _map)
	_high_image = Image.create_from_data(N * 2, N * 2, false, Image.FORMAT_RF, _high.to_byte_array())
	_map_texture = ImageTexture.create_from_image(_map_image)
	_high_texture = ImageTexture.create_from_image(_high_image)
	material = make_material()
	material.set_shader_parameter("map", _map_texture)
	material.set_shader_parameter("map_soft", _map_texture)
	material.set_shader_parameter("heights", _high_texture)
	material.set_shader_parameter("dunes", _crest_texture)
	_wet.resize(N * N)
	_wet_texture = ImageTexture.create_from_image(_wet_image())
	material.set_shader_parameter("shoal", _wet_texture)
	if LandBrooks.to_sea():
		_damp.resize(N * N * 4)
		_damp_texture = ImageTexture.create_from_image(Image.create_from_data(N, N, false, Image.FORMAT_RGBA8, _damp))
		material.set_shader_parameter("streams", _damp_texture)
	material.set_shader_parameter("water_up", -float(RollingHills.data().water) * _level_high)
	material.set_shader_parameter("thin_turf", float(LandBrooks.to_sea()))
	material.set_shader_parameter("surf", 1.0 if Water3D.surf() else 0.0)
	_side.resize(N * N * 8)
	_side_image = Image.create_from_data(N * 2, N * 2, false, Image.FORMAT_RG8, _side)
	_side_texture = ImageTexture.create_from_image(_side_image)
	material.set_shader_parameter("kerbs", _side_texture)
	material.set_shader_parameter("level_high", _level_high)
	grass = Grass3D.new(self)
	add_child(grass)
	for k: String in ["map", "map_soft", "kerbs", "heights", "level_high", "noise", "drifts", "look", "tone", "edge"]:
		grass.material.set_shader_parameter(k, material.get_shader_parameter(k))


# --- As a layer of World3DView ---------------------------------------------------------------------------------------

func setup(the_view: World3DView) -> void:
	super(the_view)
	if the_view.world.generator.hills != null:
		land_at = func(place: Vector2) -> float: return world.generator.land_level(place - Vector2(0.5, 0.5))
		if Mountains3D.wanted():
			land_at = func(place: Vector2) -> float: return world.generator.land_level(place - Vector2(0.5, 0.5)) + the_view.mountains.rise(place) / _level_high
			if world.generator.desert_dunes != null:
				_crest_is_at = func(place: Vector2) -> Vector2: return world.generator.desert_dunes.crest_at(place - Vector2(0.5, 0.5))
	_is_desert = func(cell: Vector2i) -> bool: return world.generator.biome_at(cell) == WorldGenerator.Biome.DESERT
	_look_into(world)


func load_chunk(chunk: Vector2i) -> bool:
	if not _held.has(chunk):
		_held[chunk] = true
		_ask(chunk)
	if not _work(chunk):
		return false
	_held.erase(chunk)
	return true


func free_chunk(chunk: Vector2i) -> void:
	_drop(chunk)


func refresh(_chunk: Vector2i, rect: Rect2i) -> void:
	changed(rect)


## Behind a loading screen or a fade a chunk of a town is ready when its kerb lies too: a first look at the rim of the loaded land has none.
func is_ready(chunk: Vector2i) -> bool:
	if not _chunks.has(chunk):
		return false
	if (_rough.has(chunk) or _todo.has(chunk)) and not _held.has(chunk) and _has_neighbours(chunk) and _in_town(chunk * CHUNK):
		if not _todo.has(chunk):
			_todo[chunk] = null
		var t0 := Time.get_ticks_usec()
		while _todo.has(chunk) and Time.get_ticks_usec() - t0 < READY_USEC:
			_work(chunk)
		_at_rim = false
		_town_near = true
		if not _todo.has(chunk):
			_send()
		return not _todo.has(chunk) and not _rough.has(chunk)
	return true


## The chunks round these that have to be loaded before the ground of a town is whole in them.
func round_them(chunks: Array[Vector2i]) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	for chunk in chunks:
		if _has_neighbours(chunk) or not _in_town(chunk * CHUNK):
			continue
		for y in range(-1, 2):
			for x in range(-1, 2):
				var c := chunk + Vector2i(x, y)
				if not world.is_chunk_loaded(c) and not c in out:
					out.append(c)
	return out


func shift(_by: Vector3) -> void:
	_move()  # (it reckons its places anew)


func step(_delta: float) -> void:
	work(Vector2(World3DView.ground_of(hero.cell)))


# --- By itself -------------------------------------------------------------------------------------------------------

## A world without the view: chunks come and go with its signals.
func setup_world(the_world: WorldMap) -> void:
	world = the_world
	_look_into(world)
	world.chunk_loaded.connect(_ask)
	world.chunk_unloaded.connect(_drop)
	world.cells_changed.connect(changed)
	for c: Vector2i in world.loaded_chunks():
		_ask(c)


func _look_into(the_world: WorldMap) -> void:
	assert(the_world.chunk_size == CHUNK, "Ground3D is made for chunks of 16 cells")
	_kind_at = world_kind
	_solid_at = world_solid
	_ragged_at = world_ragged
	length_at = func(c: Vector2i) -> int: return Grass3D.NONE if Mountains3D.wanted() and view != null and view.mountains.is_steep(c) else Grass3D.world_length(the_world, c)
	_relief_at = the_world.generator.relief_at
	built_at = world_built
	_has_relief = the_world.generator.has_relief_in
	kerb = KerbLines.of_world(the_world.generator, func(c: Vector2i) -> int:
		var chunk := _chunk_of(c)
		if not _ask_anew and (_chunks.has(chunk) or chunk == _kerb_chunk) and not _rough.has(chunk) and _owner.get(_slot(chunk)) == chunk:  # (known already)
			return _map[_index(c)]
		_town_near = true
		_at_rim = false
		return world_kind(c))


## Ground without a world, for scenes and tests: kind_at(cell) -> int, solid_at(cell) -> 0 to 1 or STREET, relief_at(cell) -> relief byte.
func setup_made(chunks: Rect2i, kind_at: Callable, solid_at := Callable(), relief_at := Callable()) -> void:
	_kind_at = kind_at
	_solid_at = solid_at if solid_at.is_valid() else func(_c: Vector2i) -> float: return 0.0
	_ragged_at = func(_c: Vector2i) -> float: return 1.0
	if not length_at.is_valid():
		length_at = func(_c: Vector2i) -> int: return Grass3D.LAWN
	_relief_at = relief_at if relief_at.is_valid() else func(_c: Vector2i) -> int: return 0
	_has_relief = func(_r: Rect2i) -> bool: return relief_at.is_valid()
	for y in range(chunks.position.y, chunks.end.y):
		for x in range(chunks.position.x, chunks.end.x):
			_ask(Vector2i(x, y))


## Every frame. `middle`: the hero's place in cells. `budget`: script time for new ground, -1 = as budget_usec says, 0 = until all is done.
func work(middle: Vector2, budget := -1) -> void:
	var t0 := Time.get_ticks_usec()
	if _origin != Iso3D.origin:
		_move()
	position = Vector3(0.0, low, 0.0)  # (whoever shifts all children of the view with the origin does not shift this one twice)
	if budget < 0:
		budget = budget_usec
	while _todo.size() > _held.size():
		var best := _nearest(middle)
		if best == NONE:
			break
		if budget == budget_usec and _far(best, middle) < 18.0 and not _chunks.has(best):
			budget *= 4  # (soon to be seen)
		var done := _work(best)
		while not done and (budget == 0 or Time.get_ticks_usec() - t0 < budget):
			done = _work(best)
		if budget > 0 and Time.get_ticks_usec() - t0 >= budget:
			break
	_at_rim = false
	_town_near = true
	_send()
	if budget == 0 or Time.get_ticks_usec() - t0 < budget_usec:
		grass.work(middle, 0 if budget == 0 else 250)
	spent_usec = Time.get_ticks_usec() - t0


## The kerb's lines of a scene of one's own (setup_made): paving and loose land end at them.
func set_kerb(lines: KerbLines) -> void:
	kerb = lines
	for c: Vector2i in _chunks:
		_todo[c] = null


static func _slot(chunk: Vector2i) -> Vector2i:
	return Vector2i(posmod(chunk.x, N / CHUNK), posmod(chunk.y, N / CHUNK))


## Is the middle of a kerb's stones within about 0.4 of a place (cells)? A quick look at the picture.
func by_kerb(place: Vector2) -> bool:
	var p := Vector2i((place * 2.0).round())
	var i := ((p.y & (N * 2 - 1)) * N * 2 + (p.x & (N * 2 - 1))) * 2
	return _side[i + 1] == 255 and absi(_side[i] - 128) < 56  # (0.4 and what the nearest corner point may be off)


## Eight rows of a chunk's part of the picture. False: it has no kerb.
func _sides(chunk: Vector2i, far: PackedFloat32Array, first: int) -> bool:
	const M := CHUNK * 2
	if far.is_empty():
		if _side_slots.has(_slot(chunk)):
			_no_sides(chunk)
		return false
	var from := _slot(chunk) * M
	for y in range(first, first + 8):
		var i := ((from.y + y) * N * 2 + from.x) * 2
		var j := y * (M + 1)
		for x in M:
			var v := far[j + x]
			var there := v < KerbLines.FAR
			_side[i] = clampi(roundi(127.5 + v * 70.0), 0, 255) if there else 128
			_side[i + 1] = 255 if there else 0
			i += 2
	_side_slots[_slot(chunk)] = true
	_side_new = true
	return true


const ROAD_BLUR := 1.1  # cells: enough to melt the staircase of a road that crosses the cells at a slant
const ROAD_LINE := 100  # in the kerb picture's second channel: no kerb, but a smooth line where the paving of a country road ends (whose())
static var _road_w: Array[PackedFloat32Array] = []  # [0: a corner of cells, 1: the middle of one]: the shares of the cells from 3 before it on


## The paved roads of the country (owner, 1 December: they wind instead of stepping): how far inside one each half cell lies, 0.5 at its edge.
## False: none runs here.
func _road_sides(chunk: Vector2i) -> bool:
	if world == null or world.generator.roads == null:
		return false
	const M := CHUNK * 2
	const R := 4  # cells round the chunk
	const W := CHUNK + R * 2
	var roads := world.generator.roads
	var from := chunk * CHUNK - Vector2i.ONE * R
	var paved := PackedFloat32Array()
	for c: Vector2i in roads.cells_in(Rect2i(from, Vector2i.ONE * W)):
		if roads.kind_at(c) >= Roads.KIND_ROAD:
			if paved.is_empty():
				paved.resize(W * W)
			paved[(c.y - from.y) * W + c.x - from.x] = 1.0
	if paved.is_empty():
		return false
	if _road_w.is_empty():
		for half in 2:
			var row := PackedFloat32Array()
			var sum := 0.0
			for k in 7:
				var d := k - 3 + 0.5 - half * 0.5
				row.append(exp(-d * d / (2.0 * ROAD_BLUR * ROAD_BLUR)))
				sum += row[k]
			for k in 7:
				row[k] /= sum
			_road_w.append(row)
	var across := PackedFloat32Array()  # first along x, then along y
	across.resize(M * W)
	for y in W:
		for x in M:
			var w := _road_w[x & 1]
			var i := y * W + (x >> 1) + R - 3
			var v := 0.0
			for k in 7:
				v += paved[i + k] * w[k]
			across[y * M + x] = v
	var to := _slot(chunk) * M
	for y in M:
		var w := _road_w[y & 1]
		var i := ((to.y + y) * N * 2 + to.x) * 2
		for x in M:
			var j := ((y >> 1) + R - 3) * M + x
			var v := 0.0
			for k in 7:
				v += across[j + k * M] * w[k]
			_side[i] = roundi(v * 255.0)
			_side[i + 1] = ROAD_LINE
			i += 2
	_side_slots[_slot(chunk)] = true
	_side_new = true
	return true


func _no_sides(chunk: Vector2i) -> void:
	const M := CHUNK * 2
	var from := _slot(chunk) * M
	for y in M:
		var i := ((from.y + y) * N * 2 + from.x) * 2
		for x in M:
			_side[i + x * 2 + 1] = 0
	_side_slots.erase(_slot(chunk))
	_side_new = true


## Is all the ground within `reach` cells of a place there?
func ready_round(middle: Vector2, reach := 20.0) -> bool:
	for c: Vector2i in _todo:
		if not _chunks.has(c) and _far(c, middle) <= reach:
			return false
	return true


## The height of the ground (3D units, as drawn) at a place in cells, where cell (x, y) reaches from x to x + 1.
func height_at(place: Vector2) -> float:
	var p := place * 2.0
	var i := Vector2i(p.floor())
	var f := p - p.floor()
	var a := lerpf(_high_of(i), _high_of(i + Vector2i(1, 0)), f.x)
	var b := lerpf(_high_of(i + Vector2i(0, 1)), _high_of(i + Vector2i.ONE), f.x)
	return low + (lerpf(a, b, f.y) + _over_corners(i, f)) * _level_high


## How much higher a dune is drawn at a place than a straight line between the four corners round it: its edge lies between them.
func _over_corners(i: Vector2i, f: Vector2) -> float:
	var q := Vector2.ZERO
	var straight := 0.0
	var first := 0.0
	for k in 4:
		var at := (((i.y + (k >> 1)) & (N * 2 - 1)) * N * 2 + ((i.x + (k & 1)) & (N * 2 - 1))) * 2
		var high := _crest[at + 1]
		if high == 0.0:
			return 0.0
		var share := (f.x if k & 1 else 1.0 - f.x) * (f.y if k > 1 else 1.0 - f.y)
		var d := _crest[at]
		straight += DesertDunes.profile(d) * high * share
		if k == 0:
			first = d
		q += Vector2(d + roundf(first - d), high) * share
	return DesertDunes.profile(wrapf(q.x, -DesertDunes.LONG_SIDE, 1.0 - DesertDunes.LONG_SIDE)) * q.y - straight


func _high_of(p: Vector2i) -> float:
	return _high[(p.y & (N * 2 - 1)) * N * 2 + (p.x & (N * 2 - 1))]


## The kind of ground that is drawn at a cell (NOTHING where no chunk is).
func kind_drawn(cell: Vector2i) -> int:
	var chunk := _chunk_of(cell)
	return int(_map[_index(cell)]) if _chunks.has(chunk) and _owner.get(_slot(chunk)) == chunk else NOTHING


## Is the ground of this cell there, and will it stay as it is? (A chunk at the rim of the loaded land is made once more when more land comes.)
func is_settled(cell: Vector2i) -> bool:
	return kind_drawn(cell) != NOTHING and not _rough.has(_chunk_of(cell)) and not _todo.has(_chunk_of(cell))


## Does grass grow on this cell?
func is_turf(cell: Vector2i) -> bool:
	return bool(_turfs[kind_drawn(cell)])


## The openness that is drawn at a cell, 0.45 beside walls to 1 in the open.
func open_drawn(cell: Vector2i) -> float:
	return _map[_index(cell) + 1] / 255.0


## Something was built or taken away on these cells.
func changed(rect: Rect2i) -> void:
	_loose.clear()
	_sandy.clear()
	_dune_at.clear()
	_beachy.clear()
	_built.clear()
	_ask_anew = true
	var near := rect.grow(KerbLines.SMOOTH + 3 if kerb != null and kerb.forget(rect) else REACH)
	_ask_anew = false
	var a := _chunk_of(near.position)
	var b := _chunk_of(near.end - Vector2i.ONE)
	for y in range(a.y, b.y + 1):
		for x in range(a.x, b.x + 1):
			if _chunks.has(Vector2i(x, y)):
				_todo[Vector2i(x, y)] = null


const HALVES: Array[Vector2i] = [Vector2i(0, 0), Vector2i(1, 0), Vector2i(0, 1), Vector2i(1, 1)]
const DIP_WIDE := 2.3  # over so many cells the grass comes down to what lies lower (land.json, "dips")
var _loose := {}  # cell -> how much lower it lies than the grass, in levels
var _sandy := {}  # cells of beach sand
var _dune_at := {}
var _built := {}  # cell -> does a building stand there?
var _built_for := Rect2i()  # the hero's house when they were looked up
var _dune_noise: FastNoiseLite
var _is_desert := Callable()  # (cell) -> bool
var _dips := PackedFloat32Array()  # kind -> the same
var _dip_all := PackedFloat32Array()  # half -> the weight of all the cells round it


func _in_brook(c: Vector2i) -> bool:
	return world != null and world.generator.ponds != null and world.generator.ponds.brooks != null and world.generator.ponds.brooks.at(c) > 0


## What lies at the foot of a waterfall's cliff: earth, washed bare here and there down to its pebbles. NOTHING: what lay there before.
static func _by_fall(gen: WorldGenerator, c: Vector2i) -> int:
	if gen.ponds == null or gen.ponds.brooks == null:
		return NOTHING
	var far := gen.ponds.brooks.skirt(c)
	if far > 0.30 + 1.15 * gen.cell_random(c, 167):
		return NOTHING
	return GroundBlend.PEBBLE if gen.region_value(c * 3, 13) > 0.66 else GroundBlend.BANK


## How far the ground lies lower at a place: worn paths in a shallow hollow with soft shoulders, water in its bed. A street stays level.
## `half`: which half of the cell (HALVES) the place is. Only cells that lie lower are looked at (_low_cells).
func _dip(place: Vector2, half: int, low_cells: PackedFloat32Array) -> float:
	var deep := 0.0
	var sum := 0.0
	var bog: float = _dips[GroundBlend.SWAMP_WATER]
	var bent := place + _wander(place)  # (a swamp's bank winds: it never follows the lines of the cells)
	for i in range(0, low_cells.size(), 3):
		var from := bent if low_cells[i + 2] == bog else place
		var dx := low_cells[i] - from.x
		if dx >= DIP_WIDE or dx <= -DIP_WIDE:
			continue
		var dy := low_cells[i + 1] - from.y
		var d := (dx * dx + dy * dy) / (DIP_WIDE * DIP_WIDE)
		if d >= 1.0:
			continue
		var w := (1.0 - d) * (1.0 - d)
		deep += w * low_cells[i + 2]
		sum += w
	return deep / sum * smoothstep(0.0, 1.0, sum / _dip_all[half]) if sum > 0.0 else 0.0


## How far the bank of a swamp has moved at a place, in cells: wide bays and small ones, at most about WANDER.
const WANDER := 0.95
var _bays: FastNoiseLite


func _wander(place: Vector2) -> Vector2:
	if _bays == null:
		_bays = FastNoiseLite.new()
		_bays.seed = 911
		_bays.frequency = 0.17
		_bays.fractal_octaves = 2
	return (Vector2(_bays.get_noise_2dv(place), _bays.get_noise_2dv(place + Vector2(531.0, 77.0))) * 1.9).limit_length(WANDER)


const HELD := Vector2(0.4, 1.8)  # so near a building the ground lies level with its foot, and so far off it dips and rises as it likes


## The cells round a row of a chunk where buildings stand: x, y of the corner.
func _built_cells(corner: Vector2i, y: int) -> PackedVector2Array:
	var out := PackedVector2Array()
	if not built_at.is_valid():
		return out
	var own := world.generator.upstairs.hero_house() if world != null else Rect2i()
	if own != _built_for:  # (he has built a house, or a bigger one)
		_built_for = own
		_built.clear()
	for cy in range(y - 2, y + 3):
		for cx in range(corner.x - 2, corner.x + CHUNK + 3):
			var c := Vector2i(cx, cy)
			if not _built.has(c):
				_built[c] = built_at.call(c)
			if _built[c]:
				out.append(Vector2(c))
	if _built.size() > 8192:
		_built.clear()
	return out


## 1 = no building near, 0 = at its wall: no hollow of a path and no dune of a beach goes under a house.
static func _off_buildings(place: Vector2, built: PackedVector2Array) -> float:
	var least := HELD.y
	for b in built:
		var d := (place - b - Vector2(0.5, 0.5)).abs() - Vector2(0.5, 0.5)
		if d.x < least and d.y < least:
			least = minf(least, d.maxf(0.0).length())
	return smoothstep(HELD.x, HELD.y, least)


## The cells round a row of a chunk that lie lower than the grass: x, y of the middle, how much, one after the other.
func _low_cells(corner: Vector2i, y: int) -> PackedFloat32Array:
	if _dips.is_empty():
		_dips.resize(MAX_KINDS)
		var d: Dictionary = RollingHills.data().dips
		for k: Array in [[GroundBlend.ROAD, d.path], [GroundBlend.DIRT, d.path], [DESERT_LANE, d.path], [GroundBlend.BANK, d.bank], [GroundBlend.PEBBLE, d.bank], [GroundBlend.WATER, d.water], [GroundBlend.SWAMP_WATER, d.bog]]:
			_dips[k[0]] = float(k[1])
		for h in HALVES:
			var all := 0.0
			for dy in range(-3, 4):
				for dx in range(-3, 4):
					var r := (Vector2(dx, dy) + Vector2(0.5, 0.5) - Vector2(h) * 0.5).length_squared() / (DIP_WIDE * DIP_WIDE)
					all += (1.0 - r) * (1.0 - r) if r < 1.0 else 0.0
			_dip_all.append(all)
	var out := PackedFloat32Array()
	for cy in range(y - 3, y + 5):  # (DIP_WIDE and WANDER)
		for cx in range(corner.x - 4, corner.x + CHUNK + 5):
			var c := Vector2i(cx, cy)
			var v: float
			if _loose.has(c):
				v = _loose[c]
			else:
				var kind := int(_kind_at.call(c))
				v = _dips[kind] if kind == GroundBlend.WATER or not _in_brook(c) else 0.0  # (a brook cuts its own bed: LandBrooks.dip)
				_loose[c] = v
				if kind == GroundBlend.SAND:
					_sandy[c] = true
			if v > 0.0:
				out.append(cx + 0.5)
				out.append(cy + 0.5)
				out.append(v)
	if _loose.size() > 8192:
		_loose.clear()
		_sandy.clear()
	return out


static func _index(cell: Vector2i) -> int:
	return ((cell.y & (N - 1)) * N + (cell.x & (N - 1))) * 4


static func _chunk_of(cell: Vector2i) -> Vector2i:
	return Vector2i(cell.x >> 4, cell.y >> 4)


static func _far(chunk: Vector2i, middle: Vector2) -> float:
	var q := chunk * CHUNK
	return maxf(maxf(q.x - middle.x, middle.x - q.x - CHUNK), maxf(q.y - middle.y, middle.y - q.y - CHUNK))


func _ask(chunk: Vector2i) -> void:
	_todo[chunk] = null
	for y in range(-1, 2):
		for x in range(-1, 2):
			var c := chunk + Vector2i(x, y)
			if _rough.has(c) and _has_neighbours(c):  # now it can be done properly
				_todo[c] = null


func _drop(chunk: Vector2i) -> void:
	_todo.erase(chunk)
	_held.erase(chunk)
	_rough.erase(chunk)
	_done = _done.filter(func(d: Array) -> bool: return d[0] != chunk)
	grass.drop(chunk)
	_coarse.erase(chunk)
	if _chunks.has(chunk):
		_chunks[chunk].queue_free()
		_chunks.erase(chunk)


## What to do next: what is begun, else the nearest chunk that has all its neighbours, else the nearest one at the rim.
func _nearest(middle: Vector2) -> Vector2i:
	var best := NONE
	var least := INF
	for c: Vector2i in _todo:
		if _held.has(c):
			continue
		var d := (Vector2(c * CHUNK) + Vector2(8, 8)).distance_squared_to(middle)
		if _todo[c] != null:
			return c
		if world != null and not _has_neighbours(c):
			d += 1e9
		if d < least:
			least = d
			best = c
	return best


## A chunk whose neighbours are not loaded is done roughly first: its rim needs them, and to ask for land beyond can take 70 ms.
func _has_neighbours(chunk: Vector2i) -> bool:
	for y in range(-1, 2):
		for x in range(-1, 2):
			if not world.is_chunk_loaded(chunk + Vector2i(x, y)):
				return false
	return true


func _move() -> void:
	_origin = Iso3D.origin
	material.set_shader_parameter("origin", Vector2(posmod(_origin.x, PERIOD), posmod(_origin.y, PERIOD)))
	grass.material.set_shader_parameter("origin", material.get_shader_parameter("origin"))
	grass.move()
	for c: Vector2i in _chunks:
		_place(_chunks[c], c)


func _place(node: MeshInstance3D, chunk: Vector2i) -> void:
	var p := chunk * CHUNK - _origin
	node.position = Vector3(p.x, 0.0, p.y)


# --- Filling ---------------------------------------------------------------------------------------------------------

const SIDE := CHUNK + REACH * 2


## Does a small piece of a chunk: a row of its walls, then four cells of its kinds at a time, then a row of its heights. True when the
## chunk is done.
func _work(chunk: Vector2i) -> bool:
	var job: Variant = _todo[chunk]
	var corner := chunk * CHUNK
	if job == null:
		var solid := PackedFloat32Array()
		solid.resize(SIDE * SIDE)
		job = {"row": -SIDE, "solid": solid, "any": false, "x": 0, "shade": PackedFloat32Array(), "raised": land_at.is_valid() or _has_relief.call(Rect2i(corner, Vector2i.ONE * CHUNK).grow(1))}
		_todo[chunk] = job
		_owner[_slot(chunk)] = chunk
		if world != null:
			job["town"] = _in_town(corner)
			job["rough"] = not _has_neighbours(chunk)
		return false
	_town_near = job.get("town", true)
	_at_rim = job.get("rough", false)
	var row: int = job.row
	if row >= 0 and row < CHUNK:
		_cells(corner, row, job)
		return false
	job.row = row + 1
	if row < 0:
		var y := row + SIDE
		var solid: PackedFloat32Array = job.solid
		for x in SIDE:
			if _at_rim and (x < REACH or y < REACH or x >= SIDE - REACH or y >= SIDE - REACH):
				continue
			var v: float = _solid_at.call(corner + Vector2i(x - REACH, y - REACH))
			if v != 0.0:
				solid[y * SIDE + x] = v
				job.any = true
		job.solid = solid
		return false
	if job.raised and row <= CHUNK * 2:  # (one row and column more: the far edge does not hang down while nothing lies beyond it)
		_raise(corner, row - CHUNK)
		return false
	if kerb != null and job.get("town", true) and not job.get("rough", false):  # where the kerb runs: a row of it at a time, then its picture
		if not job.has("kerb"):
			job["kerb"] = kerb.begin_sides(corner, CHUNK * 2 + 1)
			job["written"] = 0
		_kerb_chunk = chunk
		if not job.get("marked", false):
			job["marked"] = kerb.go_on(job.kerb)
			return false
		if job.written < CHUNK * 2 and _sides(chunk, job.kerb.out, job.written):
			job.written += 8
			return false
		_kerb_chunk = NONE
		kerb_known.emit(chunk)
	elif not _road_sides(chunk) and _side_slots.has(_slot(chunk)):  # what an earlier chunk left in the window goes
		_no_sides(chunk)
	_todo.erase(chunk)
	if _at_rim:
		_rough[chunk] = true
	else:
		_rough.erase(chunk)
	_map_new = true
	_high_new = _high_new or job.raised
	var bumpy: bool = job.raised and not _is_level(chunk)
	_done.append([chunk, bumpy])
	if bumpy:
		_coarse.erase(chunk)
	else:
		_coarse[chunk] = true
	for d: Vector2i in [Vector2i(-1, 0), Vector2i(0, -1), Vector2i(-1, -1), Vector2i(1, 0), Vector2i(0, 1), Vector2i(1, 1), Vector2i(1, -1), Vector2i(-1, 1)]:
		if _coarse.has(chunk + d) and not _rim_level(chunk + d):  # (level until this one lay beside it)
			_done.append([chunk + d, true])
			_coarse.erase(chunk + d)
	return true


## Is a raised chunk as level as a table, with a step round it? In a town nearly all are: they need no more corners than flat land.
func _is_level(chunk: Vector2i) -> bool:
	var own := _high_of(chunk * CHUNK * 2)
	for y in CHUNK * 2 + 1:
		var row := ((chunk.y * CHUNK * 2 + y) & (N * 2 - 1)) * N * 2 + ((chunk.x * CHUNK * 2) & (N * 2 - 1))
		for x in CHUNK * 2:
			if absf(_high[row + x] - own) > LEVEL:
				return false
	return _rim_level(chunk)


## Raised land: a cell that runs straight from corner to corner is one square, any other four, and its neighbours meet its points. The rim
## of the chunk has all the points of the other meshes.
func _bent_mesh(chunk: Vector2i) -> ArrayMesh:
	mesh(true)  # (its points)
	const M := CHUNK + 2
	const M2 := CHUNK * 2
	var first := chunk * M2
	var bent := PackedByteArray()
	bent.resize(M * M)
	bent.fill(1)  # (round it all: what lies beside the rim may be bent)
	var straight := 0
	for y in CHUNK:
		for x in CHUNK:
			var p := first + Vector2i(x, y) * 2
			var a := _high_of(p)
			var b := _high_of(p + Vector2i(2, 0))
			var c := _high_of(p + Vector2i(0, 2))
			var d := _high_of(p + Vector2i(2, 2))
			if absf(_high_of(p + Vector2i(1, 0)) - (a + b) * 0.5) < SMOOTH and absf(_high_of(p + Vector2i(0, 1)) - (a + c) * 0.5) < SMOOTH and absf(_high_of(p + Vector2i(1, 1)) - (a + d) * 0.5) < SMOOTH and absf(_high_of(p + Vector2i(2, 1)) - (b + d) * 0.5) < SMOOTH and absf(_high_of(p + Vector2i(1, 2)) - (c + d) * 0.5) < SMOOTH:
				bent[(y + 1) * M + x + 1] = 0
				straight += 1
	if straight < CHUNK:
		return mesh(true)
	var idx := PackedInt32Array()
	const W := M2 + 1  # (the points lie as in the fine mesh)
	for y in CHUNK:
		for x in CHUNK:
			var i := y * 2 * W + x * 2
			var k := (y + 1) * M + x + 1
			if bent[k]:
				for z: Vector2i in HALVES:  # (each split along the higher of its two ways across, or a crest that runs aslant shows teeth)
					var o := i + z.y * W + z.x
					var q := first + Vector2i(x, y) * 2 + z
					if _high_of(q + Vector2i(1, 0)) + _high_of(q + Vector2i(0, 1)) > _high_of(q) + _high_of(q + Vector2i.ONE) + 0.001:
						idx.append_array([o, o + 1, o + W, o + 1, o + W + 1, o + W])
					else:
						idx.append_array([o, o + 1, o + W + 1, o, o + W + 1, o + W])
			elif not (bent[k - M] or bent[k + 1] or bent[k + M] or bent[k - 1]):
				idx.append_array([i, i + 2, i + W * 2 + 2, i, i + W * 2 + 2, i + W * 2])
			else:  # a fan round its middle
				var round_ := [i]
				if bent[k - M]:
					round_.append(i + 1)
				round_.append(i + 2)
				if bent[k + 1]:
					round_.append(i + W + 2)
				round_.append(i + W * 2 + 2)
				if bent[k + M]:
					round_.append(i + W * 2 + 1)
				round_.append(i + W * 2)
				if bent[k - 1]:
					round_.append(i + W)
				for n in round_.size():
					idx.append_array([i + W + 1, round_[n], round_[(n + 1) % round_.size()]])
	return _made(_fine_points, idx)


func _rim_level(chunk: Vector2i) -> bool:
	const M := CHUNK * 2 + 1
	var at := chunk * CHUNK * 2
	var own := _high_of(at)
	for i in range(-1, M + 1):
		for p: Vector2i in [Vector2i(i, M - 1), Vector2i(M - 1, i), Vector2i(i, -1), Vector2i(i, M), Vector2i(-1, i), Vector2i(M, i)]:
			if absf(_high_of(at + p) - own) > LEVEL and ((mini(p.x, p.y) >= 0 and maxi(p.x, p.y) < M) or _chunks.has(_chunk_of(Vector2i((at.x + p.x) >> 1, (at.y + p.y) >> 1)))):
				return false
	return true


func _great_rivers(corner: Vector2i) -> Array:
	var ponds := world.generator.ponds if world != null else null
	if ponds == null or ponds.brooks == null or absi(corner.x) > 45000:
		return []
	return ponds.brooks.round_(Rect2(Vector2(corner), Vector2.ONE * CHUNK).grow(14.0)).filter(func(b: LandBrooks.Brook) -> bool: return b.sea)


func _cells(corner: Vector2i, row: int, job: Dictionary) -> void:
	var from: int = job.x
	var any: bool = job.any
	var y := corner.y + row
	if from == 0 and row == 0 and _damp_texture != null:
		job["great"] = _great_rivers(corner)
	if from == 0 and any:  # what the walls in the five rows round this one keep off
		var solid: PackedFloat32Array = job.solid
		var sum := PackedFloat32Array()
		sum.resize(SIDE * 2)  # (walls, streets)
		for j in 5:
			var first := (row + j) * SIDE
			var w: float = DARK[j]
			for x in SIDE:
				var v := solid[first + x]
				if v > 0.0:
					sum[x] += v * w
				elif v < 0.0:
					sum[SIDE + x] += w
		job.shade = sum
	var shade: PackedFloat32Array = job.shade
	for x in range(from, from + 4):
		var cell := Vector2i(corner.x + x, y)
		var i := _index(cell)
		_map[i] = _kind_at.call(cell)
		_wet[i / 4] = 255 if _map[i] == GroundBlend.WATER else 0
		if _damp_texture != null:
			var near := 0.0
			var land := 0.0
			var own := 0.0
			for b: LandBrooks.Brook in job.great:
				own = maxf(own, LandBrooks.own_water(b, Vector2(cell)))
				var f := b.field(Vector2(cell), 5.0)
				if f.x < 5.0:
					near = maxf(near, 1.0 - maxf(f.x, 0.0) / 3.0)
					land = LandBrooks.Brook.along(b.land, f.y)
			_damp[i] = int(near * 255.0)
			_damp[i + 1] = int(clampf(land * 0.25, 0.0, 1.0) * 255.0)
			_damp[i + 2] = roundi(own * 255.0)
			if own > 0.0 and _wet[i / 4] == 0 and _in_brook(cell) and world.generator.ponds.brooks.is_open(cell):
				_wet[i / 4] = 255  # (to the sea its mouth is water, not land)
		var dark := 0.0
		var street := 0.0
		if any:
			for j in 5:
				dark += shade[x + j] * DARK[j]
				street += shade[SIDE + x + j] * DARK[j]
		_map[i + 1] = roundi(255.0 * (1.0 - 0.55 * minf(1.0, dark * 1.9)))
		_map[i + 2] = mini(255, roundi(255.0 * street))
		_map[i + 3] = roundi(255.0 * float(_ragged_at.call(cell)))
	job.x = from + 4
	if job.x < CHUNK:
		return
	job.x = 0
	job.row = row + 1
	if not job.raised:  # flat: what an earlier chunk left in the window goes
		var h := (y & (N - 1)) * 2 * N * 2 + (corner.x & (N - 1)) * 2
		for k in CHUNK * 2:
			if _high[h + k] != 0.0 or _high[h + N * 2 + k] != 0.0:
				_high[h + k] = 0
				_high[h + N * 2 + k] = 0
				_high_new = true


## The heights of one row of cells: at each cell's north corner, the middles of its two far edges, and its own middle. Where a cliff stands
## the higher side wins, so the lower ground climbs to it over half a cell (S4-08 puts rock there).
func _raise(corner: Vector2i, row: int) -> void:
	var y := corner.y + row
	var low_cells := _low_cells(corner, y) if land_at.is_valid() else PackedFloat32Array()
	var any_low := not low_cells.is_empty()
	var built := _built_cells(corner, y) if land_at.is_valid() else PackedVector2Array()
	var ponds := world.generator.ponds if world != null else null
	var brooks: Array[LandBrooks.Brook] = []
	if ponds != null and ponds.brooks != null and absi(corner.x) < 45000:
		brooks = ponds.brooks.round_(Rect2(corner.x - 1, y - 1, CHUNK + 2, 2))
	var great := brooks.any(func(b: LandBrooks.Brook) -> bool: return b.sea)
	var known := -1  # the column that `own` and `up` were asked for last: the next one's left and both
	var own: Variant
	var up: Variant
	for x in CHUNK + 1:
		var cell := Vector2i(corner.x + x, y)
		if (row == CHUNK or x == CHUNK) and _chunks.has(_chunk_of(cell)):
			continue
		var left: Variant = own if known == x - 1 and x > 0 else _corners(cell + Vector2i(-1, 0))
		var both: Variant = up if known == x - 1 and x > 0 else _corners(cell + Vector2i(-1, -1))
		own = _corners(cell)
		up = _corners(cell + Vector2i(0, -1))
		known = x
		var h := (y & (N - 1)) * 2 * N * 2 + (cell.x & (N - 1)) * 2
		_high[h] = (maxf(maxf(own[0], left[1]), maxf(up[3], both[2])))
		_high[h + 1] = (maxf((own[0] + own[1]) * 0.5, (up[3] + up[2]) * 0.5))
		_high[h + N * 2] = (maxf((own[0] + own[3]) * 0.5, (left[1] + left[2]) * 0.5))
		_high[h + N * 2 + 1] = ((own[0] + own[1] + own[2] + own[3]) * 0.25)
		if _crest_is_at.is_valid():
			var sandy := bool(_is_desert.call(cell))
			for i in 4:
				var k := HALVES[i]
				var at := (h + k.y * N * 2 + k.x) * 2
				var q: Vector2 = _crest_is_at.call(Vector2(cell) + Vector2(k) * 0.5) if sandy else Vector2.ZERO
				if q.x != _crest[at] or q.y != _crest[at + 1]:
					_crest[at] = q.x
					_crest[at + 1] = q.y
					_crest_new = true
		if land_at.is_valid():
			var dune: Array[float] = [0.0, 0.0, 0.0, 0.0]
			var any_sea := world != null and Water3D.surf() and world.generator.continent != null and absi(cell.x) < 45000 and world.generator.continent.coast_sdf(cell.x, cell.y) < BEACH + 3.0
			if _sandy.has(cell):
				dune = [_dune(cell), _dune(cell + Vector2i(1, 0)), _dune(cell + Vector2i(0, 1)), _dune(cell + Vector2i(1, 1))]
				dune = [dune[0], (dune[0] + dune[1]) * 0.5, (dune[0] + dune[2]) * 0.5, (dune[0] + dune[1] + dune[2] + dune[3]) * 0.25]
			for i in 4:
				var k := HALVES[i]
				var place := Vector2(cell) + Vector2(k) * 0.5
				var own_shape := dune[i] - (_dip(place, i, low_cells) if any_low else 0.0)
				if not brooks.is_empty():
					var dip := ponds.brooks.dip(place - Vector2(0.5, 0.5), brooks)
					own_shape = minf(own_shape, dune[i] * (smoothstep(0.34, 0.0, dip) if great else 1.0) - dip)  # (no dune lies in the bed of a great river)
				if any_sea:
					own_shape = _shore(place, dune[i], own_shape)
					if not brooks.is_empty():  # (a river cuts its bed through the beach)
						own_shape = minf(own_shape, -ponds.brooks.dip(place - Vector2(0.5, 0.5), brooks))
				if own_shape != 0.0 and not built.is_empty():
					own_shape *= _off_buildings(place, built)
				_high[h + k.y * N * 2 + k.x] += float(land_at.call(place)) + own_shape


## A beach goes down into the sea in one long, easy slope and on under the water (owner, 30 December: "a natural, beach slope"): its height in levels from how far the
## coast is, wherever there is only sand and sea about; at a street, a lawn or a quay the ground keeps the shape it had.
const BEACH := 10.0  # cells from the grass to the water's edge
const SHELF := 9.0  # and from there until the sea is deep
var _beachy := {}  # corner -> _beach_about()


func _shore(place: Vector2, dune: float, was: float) -> float:
	var gen := world.generator
	var corner := Vector2i(place.floor())
	var f := place - Vector2(corner)
	var about := _beach_about(corner)
	if f.x > 0.0:
		about = (about + _beach_about(corner + Vector2i.RIGHT)) * 0.5
	if f.y > 0.0:
		var next := _beach_about(corner + Vector2i.DOWN)
		about = (about + (next if f.x == 0.0 else (next + _beach_about(corner + Vector2i.ONE)) * 0.5)) * 0.5
	if about.x <= 0.0:
		return was
	var far := 0.0  # (its small bays rounded: the middle of five places)
	for o: Vector2 in [Vector2(-0.5, -0.5), Vector2(0.4, -0.5), Vector2(-1.4, -0.5), Vector2(-0.5, 0.4), Vector2(-0.5, -1.4)]:
		far += clampf(gen.continent.coast_sdf(place.x + o.x, place.y + o.y), -about.y, about.y) * 0.2
	var level := float(RollingHills.data().water)
	var h := 0.0
	if far >= 0.0:
		far += 0.35 * minf(far * 4.0, 1.0)  # (a narrow tongue of sand does not lie level with the sea)
		var t := minf(far / BEACH, 1.0)
		h = -level * pow(1.0 - t, 1.55) + dune * smoothstep(0.15, 0.9, t)
	else:
		var t := minf(-far / SHELF, 1.0)
		h = -level - (1.35 - level) * (1.0 - pow(1.0 - t, 1.35))
	return lerpf(was, h, smoothstep(0.0, 1.0, about.x))


## Round a corner: how much of the ground is beach or sea (0 to 1), and how far off the other of the two is at most, in cells (the continent's own measure
## of its coast leaps where an islet has been cut off).
func _beach_about(corner: Vector2i) -> Vector2:
	if _beachy.has(corner):
		return _beachy[corner]
	var gen := world.generator
	var n := 0
	for y in range(-2, 2):
		for x in range(-2, 2):
			var c := corner + Vector2i(x, y)
			var kind := int(_kind_at.call(c))
			n += int(kind == GroundBlend.SAND or kind == GroundBlend.WATER and gen.is_ocean(c))
	var out := Vector2(clampf((n - 9) / 7.0, 0.0, 1.0), 10.0)
	if out.x > 0.0:
		var wet := gen.continent.coast_sdf(corner.x - 0.5, corner.y - 0.5) <= 0.0
		for far: float in [1.0, 2.0, 4.0, 7.0]:
			for i in 8:
				var q := Vector2.from_angle(i * TAU / 8.0) * far
				if (gen.continent.coast_sdf(corner.x - 0.5 + q.x, corner.y - 0.5 + q.y) <= 0.0) != wet:
					out.y = far
					break
			if out.y < 10.0:
				break
	if _beachy.size() > 8192:
		_beachy.clear()
	_beachy[corner] = out
	return out


## A beach has no dunes (owner, 28 December): only low, wide swells, in levels, flat towards the water and the grass. Only drawn: walkers
## are set on them (World3DView.settle).
func _dune(corner: Vector2i) -> float:
	if _dune_at.has(corner):
		return _dune_at[corner]
	var sand := 0
	for y in [-2, -1, 0, 1]:
		for x in [-2, -1, 0, 1]:
			var c := corner + Vector2i(x, y)
			if not _loose.has(c):
				var kind := int(_kind_at.call(c))
				_loose[c] = _dips[kind] if kind == GroundBlend.WATER or not _in_brook(c) else 0.0
				if kind == GroundBlend.SAND:
					_sandy[c] = true
			sand += int(_sandy.has(c))
	var h := 0.0
	if sand > 4:
		var p := Vector2(corner)
		if _dune_noise == null:
			_dune_noise = FastNoiseLite.new()
			_dune_noise.seed = 77
			_dune_noise.frequency = 0.05
		h = (0.5 + _dune_noise.get_noise_2dv(p * 1.6)) * 0.22 * smoothstep(0.25, 1.0, sand / 16.0)
	if _dune_at.size() > 8192:
		_dune_at.clear()
	_dune_at[corner] = maxf(h, 0.0)
	return _dune_at[corner]


func _corners(cell: Vector2i) -> PackedFloat32Array:
	var r: int = _relief_at.call(cell)
	return Heights.corner_levels(r, int(_relief_at.call(cell + Heights.dir_of(r))) & 3 if r >= 4 else 0)




func _wet_image() -> Image:
	var im := Image.create_from_data(N, N, false, Image.FORMAT_L8, _wet)
	im.generate_mipmaps()
	return im


func _show(chunk: Vector2i, raised: bool) -> void:
	var node: MeshInstance3D = _chunks.get(chunk)
	if node == null:
		node = MeshInstance3D.new()
		node.material_override = material
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(node)
		_chunks[chunk] = node
		_place(node, chunk)
	node.mesh = _bent_mesh(chunk) if raised else mesh(false)
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF  # (the shade of a dune is worked out in the shader: a clean edge)
	if Mountains3D.wanted():
		node.custom_aabb = AABB(Vector3(0, -0.5, 0), Vector3(CHUNK, 32.0, CHUNK))


func _send() -> void:
	var t0 := Time.get_ticks_usec()
	for d: Array in _done:
		_show(d[0], d[1])
		grass.ask(d[0])
	_done.clear()
	if _map_new:
		_map_image.set_data(N, N, false, Image.FORMAT_RGBA8, _map)
		_map_texture.update(_map_image)
		_wet_texture.update(_wet_image())
		if _damp_texture != null:
			_damp_texture.update(Image.create_from_data(N, N, false, Image.FORMAT_RGBA8, _damp))
	if _side_new:
		_side_image.set_data(N * 2, N * 2, false, Image.FORMAT_RG8, _side)
		_side_texture.update(_side_image)
		_side_new = false
		_map_new = false
	if _high_new:
		_high_image.set_data(N * 2, N * 2, false, Image.FORMAT_RF, _high.to_byte_array())
		_high_texture.update(_high_image)
		_high_new = false
	if _crest_new:
		_crest_image.set_data(N * 2, N * 2, false, Image.FORMAT_RGF, _crest.to_byte_array())
		_crest_texture.update(_crest_image)
		_crest_new = false
	sent_usec = Time.get_ticks_usec() - t0


# --- What lies on a cell of the world --------------------------------------------------------------------------------

const AROUND: Array[Vector2i] = [Vector2i(0, 1), Vector2i(1, 0), Vector2i(0, -1), Vector2i(-1, 0)]


## The kind of ground of a cell: TerrainArt.ground_kind said it for the old pictures, but only once those are loaded; this asks the world
## itself, and tells streets, squares and yards apart.
## _town_near spares the search for a town on every cell of the wild.
var _town_near := true
var _at_rim := false  # this chunk is done roughly


## Is some cell of the chunk a settlement's? (None is narrower than the steps.)
func _in_town(corner: Vector2i) -> bool:
	for y in range(0, CHUNK, 5):
		for x in range(0, CHUNK, 5):
			if TerrainArt.town_at(world.generator, corner + Vector2i(x, y)) != null:
				return true
	return false


## Does a building of a settlement or of a place (a fort's barracks, a crypt) stand on this cell?
func world_built(cell: Vector2i) -> bool:
	var gen := world.generator
	if Dungeons.is_dungeon(cell) or Upstairs.is_upstairs(cell):
		return false
	var town := TerrainArt.town_at(gen, cell)
	if town != null:
		return not town.building_at(cell).is_empty()
	if gen.upstairs.hero_house().has_point(cell):
		return true
	for b: Dictionary in gen.pois.poi_at(cell).get("buildings", []):
		if (b.get("rect", Rect2i()) as Rect2i).has_point(cell):
			return true
	return false


func world_kind(cell: Vector2i) -> int:
	return _kind(cell, world.view_tile(cell), true)


var _green := false  # (asking what a desert town's cell would be in green country)


func _kind(cell: Vector2i, tile: int, look_round: bool) -> int:
	var gen := world.generator
	if Dungeons.is_dungeon(cell):
		return _kind_below(gen, cell, tile)
	if Upstairs.is_upstairs(cell):
		return NOTHING
	var biome := gen.biome_at(cell)
	var town := TerrainArt.town_at(gen, cell) if _town_near else null
	if town != null and not _green and DesertCity.at(gen, cell):
		_green = true
		var here := DesertCity.ground(_kind(cell, tile, look_round))
		_green = false
		return here
	if town != null and tile != WorldGenerator.Tile.ROAD and (town.plant_at(cell) > 0 or town.is_island(cell)):
		return GroundBlend.TURF  # gardens, and the planted beds with a kerb round them
	if town != null and town.mud_props.has(cell):
		return GroundBlend.ROAD  # trodden earth like the lanes', whatever land the town lies in
	if town != null and town.grass_props.has(cell):
		tile = WorldGenerator.Tile.GRASS
	match tile:
		WorldGenerator.Tile.WATER, WorldGenerator.Tile.MARSH:
			if _in_brook(cell) and not (gen.is_finite_continent() and gen.is_ocean(cell)) and (biome == WorldGenerator.Biome.MEADOW or tile == WorldGenerator.Tile.WATER or gen.ponds.brooks.is_sandy(cell)):  # (its water is RiverLayer's)
				return GroundBlend.SAND if gen.ponds.brooks.is_sandy(cell) and not gen.ponds.brooks.is_ford(cell) else GroundBlend.PEBBLE
			return GroundBlend.SWAMP_WATER if biome == WorldGenerator.Biome.SWAMP else GroundBlend.WATER
		WorldGenerator.Tile.ROAD:
			return _street(gen, town, cell)
		WorldGenerator.Tile.FLOOR:
			if town != null and town.kind_at(cell) == SettlementTown.Kind.DOCK:
				if Pier3D.harbour():  # the street or the grass goes on under the ramp
					for d in AROUND:
						if world.view_tile(cell + d) == WorldGenerator.Tile.ROAD:
							return _kind(cell + d, WorldGenerator.Tile.ROAD, false)
				return PLANKS
			return HOUSE_FLOOR if (not town.building_at(cell).is_empty() if town != null else gen.upstairs.hero_house().has_point(cell)) else YARD
		WorldGenerator.Tile.BUILDING, WorldGenerator.Tile.WALL:
			if not town.building_at(cell).is_empty() if town != null else gen.upstairs.hero_house().has_point(cell):
				return HOUSE_FLOOR  # seen where it is cut open before the hero (set_lit.gdshader)
			if look_round and not _at_rim:  # a well, a stall, a fence, a town wall: what lies round it goes on under it
				for far in range(1, 5):
					for d in AROUND:
						var t := world.view_tile(cell + d * far)
						if t != WorldGenerator.Tile.BUILDING and t != WorldGenerator.Tile.WALL:
							return _kind(cell + d * far, t, false)
			return GroundBlend.DESERT_SAND if biome == WorldGenerator.Biome.DESERT else GroundBlend.DIRT
		WorldGenerator.Tile.VOID:
			return NOTHING
		WorldGenerator.Tile.SAND:
			if gen.ponds != null and gen.ponds.brooks != null and gen.ponds.brooks.is_sandy(cell):
				return GroundBlend.SAND  # (where a river runs out over the beach)
			return _bare(gen, cell, biome)
		WorldGenerator.Tile.ROCK:
			if Mountains3D.wanted() and view != null and biome != WorldGenerator.Biome.DESERT and not view.mountains.is_steep(cell):
				return GroundBlend.BLOOM
			return GroundBlend.DESERT_SAND if biome == WorldGenerator.Biome.DESERT else GroundBlend.DIRT
	var bare := _by_fall(gen, cell) if tile == WorldGenerator.Tile.GRASS or tile == WorldGenerator.Tile.TALL_GRASS else NOTHING
	if bare != NOTHING:
		return bare
	if (tile == WorldGenerator.Tile.GRASS or tile == WorldGenerator.Tile.OUTCROP) and _in_brook(cell):
		return GroundBlend.PEBBLE if tile == WorldGenerator.Tile.OUTCROP or gen.region_value(cell * 3, 13) > 0.52 else GroundBlend.BANK  # (heaps of pebbles, and bare earth between them)
	if town != null and town.kind_at(cell) == SettlementTown.Kind.YARD and town.plant_at(cell) == 0:
		return YARD
	if town != null and town.feather(cell) > 0.5:
		return GroundBlend.GRASS
	match biome:
		WorldGenerator.Biome.SWAMP:
			return GroundBlend.WET
		WorldGenerator.Biome.DESERT:
			return GroundBlend.OASIS_TURF if _is_oasis_green(gen, cell) else GroundBlend.DESERT_SAND
	if WoodLayer.wanted() and town == null and WoodLayer.is_floor(gen, cell):
		return WOOD_FLOOR
	return GroundBlend.MEADOW if tile == WorldGenerator.Tile.TALL_GRASS else GroundBlend.BLOOM


static func _is_oasis_green(gen: WorldGenerator, cell: Vector2i) -> bool:
	if OasisLayer.wanted():
		return OasisLayer.is_green(gen, cell)
	return gen.desert_oases != null and gen.desert_oases.is_oasis_turf(cell)


func _street(gen: WorldGenerator, town: SettlementTown, cell: Vector2i) -> int:
	if town == null and not Dungeons.is_dungeon(cell) and gen.biome_at(cell) == WorldGenerator.Biome.DESERT and TerrainArt.road_style(gen, cell) != TerrainArt.ROAD_TRADE:
		return GroundBlend.SAND  # (trodden sand; the dark earth of the green country lay on the dunes like tar)
	match TerrainArt.road_style(gen, cell):
		TerrainArt.ROAD_TRADE:
			return GroundBlend.COBBLE
		TerrainArt.ROAD_DIRT_STYLE:
			return GroundBlend.ROAD
	if town == null:
		return GroundBlend.ROAD
	var square := town.kind_at(cell) == SettlementTown.Kind.PLAZA
	# Villages and towns have lanes of earth. (As TerrainArt.paving_grade says it, without its look at 25 cells round about.)
	if not town.is_kerbed_main(cell) and not (square and town.planting != null) and TerrainArt._grade_raw(gen, town, cell) < 0:
		return GroundBlend.ROAD
	if square:
		return MARKET if town.district_type_at(cell) == "market" else MAIN_STREET
	return MAIN_STREET if town.street_class(cell) == "main" else SIDE_STREET


## Tile.SAND: fields, quarries, beaches, the banks of lakes and rivers.
func _bare(gen: WorldGenerator, cell: Vector2i, biome: int) -> int:
	if TerrainArt.field_tile(gen, cell) != TerrainArt.NONE:
		return GroundBlend.GRASS  # (its earth lies on the lawn: Crops3D)
	if gen.is_quarry(cell):
		return GroundBlend.DIRT
	if gen.is_finite_continent() and gen.continent.is_beach(cell):
		return GroundBlend.SAND
	match biome:
		WorldGenerator.Biome.DESERT:
			return GroundBlend.OASIS_TURF if _is_oasis_green(gen, cell) else GroundBlend.DESERT_SAND
		WorldGenerator.Biome.SWAMP:
			return GroundBlend.SWAMP_BANK
	return GroundBlend.PEBBLE if gen.region_value(cell, 9) > 0.55 else GroundBlend.BANK


func _kind_below(gen: WorldGenerator, cell: Vector2i, tile: int) -> int:
	if tile == WorldGenerator.Tile.VOID or tile == WorldGenerator.Tile.WALL or tile == WorldGenerator.Tile.ROCK:
		return NOTHING
	if tile == WorldGenerator.Tile.WATER or tile == WorldGenerator.Tile.MARSH:
		return GroundBlend.SWAMP_WATER
	match gen.dungeons.style_at(cell):
		"cave", "swamp_cave":
			return GroundBlend.DIRT
		"corrupted_oasis":
			return GroundBlend.DESERT_SAND
	return STONE_FLOOR


## How much what stands on a cell keeps the sky off the ground round it.
func world_solid(cell: Vector2i) -> float:
	match world.view_tile(cell):
		WorldGenerator.Tile.ROAD:
			return STREET
		WorldGenerator.Tile.WALL, WorldGenerator.Tile.VOID:
			return 1.0
		WorldGenerator.Tile.ROCK when Mountains3D.wanted():
			return 0.0 if view != null and view.mountains.is_ledge(cell) else 0.55
		WorldGenerator.Tile.ROCK, WorldGenerator.Tile.OUTCROP:
			return 0.7
		WorldGenerator.Tile.TREE:
			return 0.3
		WorldGenerator.Tile.FLOOR, WorldGenerator.Tile.BUILDING:
			if Dungeons.is_dungeon(cell) or Upstairs.is_upstairs(cell):
				return 0.0
			if Land.fence_at(cell):
				return 0.15
			var town := TerrainArt.town_at(world.generator, cell) if _town_near else null
			if town != null and not town.building_at(cell).is_empty():
				return 1.0
			return 0.35 if world.view_tile(cell) == WorldGenerator.Tile.BUILDING else 0.0
	return 0.0


## Beside a kerb the ground ends in a straight line.
func world_ragged(cell: Vector2i) -> float:
	var town := TerrainArt.town_at(world.generator, cell) if _town_near else null
	if town == null or town.street_kerbs.is_empty():
		return 1.0
	for y in range(-1, 2):
		for x in range(-1, 2):
			var c := cell + Vector2i(x, y)
			if town.street_kerbs.has(c) or town.island_pieces.has(c):
				return 0.0
	return 1.0


# --- Shared things ---------------------------------------------------------------------------------------------------

## The rows of ground.json, one per kind.
static func kinds() -> Array:
	if _about.is_empty():
		_turfs.clear()
		_about = (JSON.parse_string(FileAccess.get_file_as_string(FILE)) as Dictionary).kinds
		for k: Dictionary in _about:
			_turfs.append(1 if k.copies == "blades" and float(k.rank) > 0.07 else 0)
	return _about


static func make_material() -> ShaderMaterial:
	var spans := {}
	var lib: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://assets/world3d/library/library.json"))
	for k: String in lib:
		spans[int(lib[k].layer)] = float(lib[k].span)
	var look: Array[Vector4] = []
	var tone: Array[Vector4] = []
	var spots: Array[Vector4] = []
	var edge: Array[Vector4] = []
	for i in MAX_KINDS:
		var k: Dictionary = kinds()[i if i < kinds().size() else PLAIN]
		if k.has("tile"):
			var tile: Array = TILES[k.tile]
			look.append(Vector4(tile[0], STONES.keys().find(k.tile) * 16, 1.0 / float(tile[1]), _first_like(k)))
		else:
			look.append(Vector4(k.layer, k.second, 1.0 / float(k.get("span", spans[int(k.layer)])), 1.0 / float(k.get("second_span", spans[int(k.second)]))))
		tone.append(Vector4(k.tint[0], k.tint[1], k.tint[2], k.rank))
		spots.append(Vector4(k.second_tint[0], k.second_tint[1], k.second_tint[2], k.patch))
		edge.append(Vector4(k.wet, k.soft, float(COPIES.find(k.copies)), k.get("bumps", 1.0)))
	var m := ShaderMaterial.new()
	m.shader = SHADER
	for k: String in ["albedo", "nrm"]:
		m.set_shader_parameter("lib_" + k, load(SetLibrary.LIBRARY % ("library_%s.png" % k)))
	for p: Array in [["tiles", "shape"], ["tiles_albedo", "albedo"], ["stones", "stone"]]:
		m.set_shader_parameter(p[0], load(TILE % p[1]))
	m.set_shader_parameter("hues", _hues())
	for p: Array in [["look", look], ["tone", tone], ["spots", spots], ["edge", edge]]:
		m.set_shader_parameter(p[0], p[1])
	m.set_shader_parameter("noise", _noises()[0])
	m.set_shader_parameter("drifts", _noises()[1])
	return m


## The first kind with the same tile, tint, rank and wetness: to the ground's borders they are one.
static func _first_like(kind: Dictionary) -> int:
	for k: Dictionary in kinds():
		if ["tile", "tint", "rank", "wet"].all(func(w: String) -> bool: return k.get(w) == kind[w]):
			return int(k.number)
	return int(kind.number)


static func _hues() -> PackedVector3Array:
	var out := PackedVector3Array()
	for paving: String in STONES:
		for hex: String in STONES[paving]:
			var c := Color(hex).srgb_to_linear()
			var grey := (c.r + c.g + c.b) / 3.0
			for i: int in STONES[paving][hex]:
				out.append(Vector3(grey, grey, grey) + (Vector3(c.r, c.g, c.b) - Vector3(grey, grey, grey)) * VIVID)
	out.resize(64)
	return out


## Two soft random pictures that repeat without a seam: `noise` has 16 waves and finer across it and is read every 24 cells, `drifts` has 8 and
## finer, in half floats: a slow drift in 8 bits has steps that show as stairs.
static func _noises() -> Array[ImageTexture]:
	if _noise.is_empty():
		var a := _waves(256, 16.0, 2, 3.0, 0.34, Image.FORMAT_RG8, 0.5)
		a.generate_mipmaps()
		_noise.append(ImageTexture.create_from_image(a))
		_noise.append(ImageTexture.create_from_image(_waves(128, 8.0, 3, 2.2, 0.45, Image.FORMAT_RGH, 0.0)))
	return _noise


static func _waves(size: int, waves: float, octaves: int, finer: float, weaker: float, format: Image.Format, mean: float) -> Image:
	var im := Image.create(size, size, false, format)
	const RIM := 0.15  # the part of the picture that is faded into its other side
	var two: Array[FastNoiseLite] = []
	for c in 2:
		var n := FastNoiseLite.new()
		n.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
		n.seed = 11 + c * 7 + size
		n.frequency = waves / size
		n.fractal_octaves = octaves
		n.fractal_lacunarity = finer
		n.fractal_gain = weaker
		two.append(n)
	var rim := size * RIM
	for y in size:
		var v := maxf(0.0, 1.0 - y / rim)
		v = v * v * (3.0 - 2.0 * v)
		for x in size:
			var u := maxf(0.0, 1.0 - x / rim)
			u = u * u * (3.0 - 2.0 * u)
			var q := Vector2.ZERO
			for c in 2:
				var n := two[c]
				var w := n.get_noise_2d(x, y)
				if u > 0.0:
					w = lerpf(w, n.get_noise_2d(x + size, y), u)
				if v > 0.0:
					var w2 := n.get_noise_2d(x, y + size)
					if u > 0.0:
						w2 = lerpf(w2, n.get_noise_2d(x + size, y + size), u)
					w = lerpf(w, w2, v)
				q[c] = w * 0.5 + mean
			im.set_pixel(x, y, Color(q.x, q.y, 0.0))
	return im


## One chunk: 2 x 2 squares a cell, or for level ground only its rim with one point in the middle (the rim has the same points, so
## neighbours meet without a crack).
static func mesh(fine: bool) -> ArrayMesh:
	if _fine_mesh == null:
		var at := PackedVector3Array()
		var idx := PackedInt32Array()
		const M := CHUNK * 2 + 1
		for z in M:
			for x in M:
				at.append(Vector3(x * 0.5, 0.0, z * 0.5))
		for z in M - 1:
			for x in M - 1:
				var i := z * M + x
				idx.append_array([i, i + 1, i + M + 1, i, i + M + 1, i + M])
		_fine_mesh = _made(at, idx)
		_fine_points = at
		var rim := PackedVector3Array()
		var fan := PackedInt32Array()
		for side: Array in [[Vector3(0, 0, 0), Vector3(1, 0, 0)], [Vector3(CHUNK, 0, 0), Vector3(0, 0, 1)], [Vector3(CHUNK, 0, CHUNK), Vector3(-1, 0, 0)], [Vector3(0, 0, CHUNK), Vector3(0, 0, -1)]]:
			for i in CHUNK * 2:
				rim.append(side[0] + side[1] * i * 0.5)
		rim.append(Vector3(CHUNK, 0, CHUNK) * 0.5)
		var n := rim.size() - 1
		for i in n:
			fan.append_array([n, i, (i + 1) % n])
		_flat_mesh = _made(rim, fan)
	return _fine_mesh if fine else _flat_mesh


static func _made(at: PackedVector3Array, idx: PackedInt32Array) -> ArrayMesh:
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = at
	a[Mesh.ARRAY_INDEX] = idx
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	m.custom_aabb = AABB(Vector3(0, -0.5, 0), Vector3(CHUNK, 4.5, CHUNK))  # (the shader lifts it by up to three levels)
	return m
