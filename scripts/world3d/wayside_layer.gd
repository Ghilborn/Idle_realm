class_name WaysideLayer
extends WorldLayer3D
## What stands beside the roads of the green country (S4-06, step 4): every 25 to 40 cells one thing that leads the eye on: a shrine whose candle burns
## day and night, a milestone, a signpost, an old standing stone. Always on the far side of the road, its face to the traveller.
## Only in the 3D world; --wayside=0 switches them off. Its cell is a BUILDING to the game: nobody walks through it (WorldGenerator._base_tile asks stands_on).

const SQUARE := 28  # cells: at most one thing in each square of this size
const PICTURES: Array[String] = ["models_wayside"]
const KINDS := [["wo_shrine", 0.36, 1.12], ["wo_milestone", 0.70, 1.0], ["st_signpost", 0.90, 0.92], ["st_standing_stone", 1.01, 0.72]]  # piece, up to which dice, size
const CANDLE := Vector3(0.0, 1.41, 0.06)  # where the shrine's flame stands, seen from its foot, for size 1
const SPAN := SQUARE - 8
const NONE := Vector2i(1 << 30, 0)

static var on := -1
static var _found := {}  # [world, layout, square] -> cell or NONE
static var _choosing := false

var _here := {}  # chunk -> [node, numbers of its lights]
var _held := false
var _flame: QuadMesh
var _time := 0.0
var folk: RoadFolk  # who travels the trade roads


static func wanted() -> bool:
	if on < 0:
		on = int(World3DView.wanted() and not "--wayside=0" in OS.get_cmdline_user_args())
	return on == 1


func setup(the_view: World3DView) -> void:
	super(the_view)
	if RoadFolk.wanted():
		folk = RoadFolk.new()
		add_child(folk)
		folk.setup(self)
	if wanted():
		SetLibrary.ask(PICTURES)
		_flame = QuadMesh.new()
		_flame.size = Fx3D.CANDLE * 1.25


## The cell of the thing that stands in a square, or NONE.
static func place_in(gen: WorldGenerator, square: Vector2i) -> Vector2i:
	var key := [gen.get_instance_id(), square]
	if not _found.has(key):
		var best := NONE
		var least := 2.0
		var most := SPAN * SPAN if near_road(gen, square) else 0
		_choosing = true  # (the tiles that it looks at must not ask for it in turn)
		for i in most:  # (4 cells free on every side: no two stand together)
			var c := square * SQUARE + Vector2i(4 + i % SPAN, 4 + i / SPAN)
			var r := gen.cell_random(c, 171)
			if r < least and gen.roads.is_road(c + Vector2i.RIGHT) and fits(gen, c):
				best = c
				least = r
		_choosing = false
		gen.forget_tile(best)
		if _found.size() > 4000:
			_found.clear()
		_found[key] = best
	return _found[key]


## Does one of them stand on this cell?
static func stands_on(gen: WorldGenerator, c: Vector2i) -> bool:
	return not _choosing and absi(c.x) < 45000 and place_in(gen, Vector2i((Vector2(c) / SQUARE).floor())) == c


## Does a road run through this square at all? (One look at the list spares four hundred.)
static func near_road(gen: WorldGenerator, square: Vector2i) -> bool:
	return not gen.roads.cells_in(Rect2i(square * SQUARE, Vector2i(SQUARE, SQUARE))).is_empty()


static func fits(gen: WorldGenerator, c: Vector2i) -> bool:
	if gen.roads.is_road(c) or not (gen.roads.is_road(c + Vector2i.RIGHT) or gen.roads.is_road(c + Vector2i.DOWN)):
		return false
	if gen.tile_at(c) != WorldGenerator.Tile.GRASS or gen.biome_at(c) != WorldGenerator.Biome.MEADOW or TerrainArt.town_at(gen, c) != null:
		return false
	for o: Vector2i in [Vector2i.LEFT, Vector2i.UP, -Vector2i.ONE]:
		if gen.tile_at(c + o) != WorldGenerator.Tile.GRASS and gen.tile_at(c + o) != WorldGenerator.Tile.TALL_GRASS:
			return false
	return Foraging.plant_at(gen, c) == ""


func load_chunk(chunk: Vector2i) -> bool:
	if not wanted() or absi(chunk.x * world.chunk_size) > 45000:
		return true
	if not _held:
		SetLibrary.hold(PICTURES)
		_held = true
	free_chunk(chunk)
	var n := world.chunk_size
	var area := Rect2i(chunk * n, Vector2i(n, n))
	var from := Vector2i((Vector2(area.position) / SQUARE).floor())
	var to := Vector2i((Vector2(area.end - Vector2i.ONE) / SQUARE).floor())
	for y in range(from.y, to.y + 1):
		for x in range(from.x, to.x + 1):
			var c := place_in(world.generator, Vector2i(x, y))
			if c != NONE and area.has_point(c):
				_stand(chunk, c)
	return true


func _stand(chunk: Vector2i, c: Vector2i) -> void:
	var gen := world.generator
	var dice := gen.cell_random(c, 172)
	var kind: Array = KINDS[0]
	for k: Array in KINDS:
		kind = k
		if dice < float(k[1]):
			break
	var node := Node3D.new()
	node.position = Iso3D.place(c, 0.0)
	node.position.y = view.foot_at(Vector2(c) + Vector2(0.5, 0.5))
	var turn := 45.0 + (gen.cell_random(c, 173) - 0.5) * 24.0  # (its face to the camera)
	var it := PieceLayer.piece(kind[0], Vector3.ZERO, turn, kind[2])
	node.add_child(it)
	var dark := MeshInstance3D.new()
	dark.mesh = PieceLayer.flat()
	dark.material_override = PieceLayer.spot()
	var size := it.mesh.get_aabb().size * float(kind[2])
	dark.scale = Vector3(size.x + 0.5, 1.0, size.z + 0.5)
	dark.position.y = PieceLayer.LIFT
	dark.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.add_child(dark)
	var lights: Array[int] = []
	if kind[0] == "wo_shrine":
		var at := (CANDLE * float(kind[2])).rotated(Vector3.UP, deg_to_rad(turn))
		for i in 3:
			var flame := MeshInstance3D.new()
			flame.mesh = _flame
			flame.material_override = Fx3D.candle()
			flame.position = at + Vector3([0.02, -0.095, 0.118][i], [0.0, -0.085, -0.05][i], 0.0).rotated(Vector3.UP, deg_to_rad(turn)) * float(kind[2])
			flame.scale = Vector3.ONE * [1.0, 0.7, 0.6][i]
			flame.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			node.add_child(flame)
		var ahead := Vector2(node.position.x + 0.55, node.position.z + 0.55)
		lights.append(view.grid.add(ahead, Color(1.0, 0.52, 0.18) * 1.15, 5.2, 0.9, 1.3))
	add_child(node)
	if not _here.has(chunk):
		_here[chunk] = []
	_here[chunk].append([node, lights])


func free_chunk(chunk: Vector2i) -> void:
	for h: Array in _here.get(chunk, []):
		(h[0] as Node3D).queue_free()
		for l: int in h[1]:
			view.grid.remove(l)
	_here.erase(chunk)


func shift(by: Vector3) -> void:
	super(by)
	if folk != null:
		folk.position = Vector3.ZERO  # (they reckon their places anew every frame)
		folk.shift(by)


func step(delta: float) -> void:
	_time += delta
	if folk != null:
		folk.step(delta)
	for list: Array in _here.values():
		for h: Array in list:
			for l: int in h[1]:
				view.grid.burn(l, 1.0 + 0.06 * sin(_time * 7.3 + l) + 0.04 * sin(_time * 12.7))
