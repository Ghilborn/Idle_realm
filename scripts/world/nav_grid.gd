class_name NavGrid
extends RefCounted
## Cached path data per chunk (roadmap 14.5, docs/plans/14_5_nav.md): for each chunk of cells the
## cost scale of entering a cell (0 = blocked; roads cheap, trees beside a cell and tall grass slow,
## as GridPathfinder weighs them), its relief byte and its permanent closed exits (Interiors' room
## walls and stair sides). GridPathfinder assembles a search region from whole chunk rows instead
## of asking the world about every cell, which was ~90% of a city path's time.
##
## One per WorldGenerator (NavGrid.of). Chunks are built on first use and dropped when what they
## were read from changes:
##   - Interiors.changed (a building's interior activated): the chunks round that building;
##   - WorldMap._refresh_rect (structures built, cleared, rocks mined or back): round those cells;
##   - a new height provider, a new Interiors or a replaced `structures` dictionary (a loaded save):
##     everything.
## Night locks are not cached: they change with the time of day and with who asks (townsfolk have
## keys), so they are laid over the assembled walls at query time (Interiors.lock_overlay).
## Dungeon and upstairs space is not cached (GridPathfinder reads it directly).

const PATH := "res://data/nav.json"
const NONE := Vector2i(-2147483647, -2147483647)

## False makes GridPathfinder read every region directly, as before 14.5 (tests; `-- --nocache` on
## any run, to compare).
static var enabled := not OS.get_cmdline_user_args().has("--nocache")
static var _data: Dictionary = {}

var size := 16
var max_chunks := 3000
var builds := 0  # chunks built (stats)
var drops := 0  # chunks dropped by invalidation (stats)
var _chunks: Dictionary = {}  # Vector2i chunk -> _Chunk
var _provider: HeightProvider = null
var _structures: Dictionary = {}
var _interiors: Interiors = null


class _Chunk:
	var tiles := PackedByteArray()
	var scales := PackedFloat32Array()
	var relief := PackedByteArray()
	var walls := PackedByteArray()


static func data() -> Dictionary:
	if _data.is_empty():
		_data = GameData.load_json(PATH)
	return _data


## The NavGrid of a world generator (made on first use).
static func of(gen: WorldGenerator) -> NavGrid:
	if gen.has_meta("nav_grid"):
		return gen.get_meta("nav_grid")
	var g := NavGrid.new()
	gen.set_meta("nav_grid", g)
	return g


func _init() -> void:
	size = maxi(4, int(GameData.num(data(), "chunk", 16)))
	max_chunks = maxi(16, int(GameData.num(data(), "max_chunks", 3000)))


func chunk_count() -> int:
	return _chunks.size()


func clear() -> void:
	drops += _chunks.size()
	_chunks.clear()


## Drops the cached chunks that hold any cell of `rect` or a neighbour of one (a cell's cost
## depends on the trees round it).
func invalidate(rect: Rect2i) -> void:
	if _chunks.is_empty():
		return
	var r := rect.grow(1)
	for ky in range(floori(float(r.position.y) / size), floori(float(r.end.y - 1) / size) + 1):
		for kx in range(floori(float(r.position.x) / size), floori(float(r.end.x - 1) / size) + 1):
			if _chunks.erase(Vector2i(kx, ky)):
				drops += 1


func _on_interiors_changed(rect: Rect2i) -> void:
	invalidate(rect)


## Clears everything when the world was swapped under us (height provider, structures, interiors).
func _sync(gen: WorldGenerator) -> void:
	if gen.interiors != _interiors:
		if _interiors != null and _interiors.changed.is_connected(_on_interiors_changed):
			_interiors.changed.disconnect(_on_interiors_changed)
		_interiors = gen.interiors
		_interiors.changed.connect(_on_interiors_changed)
		clear()
	if gen.height_provider != _provider or not is_same(gen.structures, _structures):
		_provider = gen.height_provider
		_structures = gen.structures
		clear()


func _chunk(gen: WorldGenerator, k: Vector2i) -> _Chunk:
	var c: _Chunk = _chunks.get(k)
	if c != null:
		return c
	if _chunks.size() >= max_chunks:
		clear()
	c = _build(gen, k)
	_chunks[k] = c
	return c


func _build(gen: WorldGenerator, k: Vector2i) -> _Chunk:
	builds += 1
	var n := size
	var o := k * n
	var w := n + 2
	var ring := PackedByteArray()  # tiles of the chunk and a one-cell ring round it
	ring.resize(w * w)
	for y in w:
		for x in w:
			ring[y * w + x] = gen.tile_at(o + Vector2i(x - 1, y - 1))
	var c := _Chunk.new()
	c.tiles.resize(n * n)
	c.scales.resize(n * n)
	var road := WorldGenerator.Tile.ROAD
	var floor_t := WorldGenerator.Tile.FLOOR
	var tree := WorldGenerator.Tile.TREE
	var tall := WorldGenerator.Tile.TALL_GRASS
	var marsh := WorldGenerator.Tile.MARSH
	for y in n:
		for x in n:
			var t := ring[(y + 1) * w + x + 1]
			var i := y * n + x
			c.tiles[i] = t
			if WorldGenerator.BLOCKING.has(t):
				continue
			if t == road or t == floor_t:
				c.scales[i] = GridPathfinder.ROAD_COST
				continue
			if t == marsh:
				c.scales[i] = GridPathfinder.marsh_cost  # wading: slow going (as GridPathfinder._cell_scales)
				continue
			var trees := 0
			for dy in 3:
				var row := (y + dy) * w + x
				for dx in 3:
					if ring[row + dx] == tree:
						trees += 1
			c.scales[i] = 1.0 + GridPathfinder.WOODS_COST * trees + (0.15 if t == tall else 0.0)
	c.relief.resize(n * n)
	if gen.height_provider != null:
		for y in n:
			for x in n:
				c.relief[y * n + x] = gen.relief_at(o + Vector2i(x, y))
	c.walls.resize(n * n)
	var ins := gen.interiors
	if ins.has_edges_in(Rect2i(o, Vector2i(n, n))):
		for y in n:
			for x in n:
				c.walls[y * n + x] = ins.base_wall_mask(o + Vector2i(x, y))
	return c


## A chunk `region` needs that isn't built yet (NONE when all are there). PathQueue builds them
## one by one across frames before searching.
func missing_chunk(gen: WorldGenerator, region: Rect2i) -> Vector2i:
	_sync(gen)
	for ky in range(floori(float(region.position.y) / size), floori(float(region.end.y - 1) / size) + 1):
		for kx in range(floori(float(region.position.x) / size), floori(float(region.end.x - 1) / size) + 1):
			if not _chunks.has(Vector2i(kx, ky)):
				return Vector2i(kx, ky)
	return NONE


func build_chunk(gen: WorldGenerator, k: Vector2i) -> void:
	_sync(gen)
	_chunk(gen, k)


## The tile at a cell, from the cache.
func tile(gen: WorldGenerator, cell: Vector2i) -> int:
	var k := Vector2i(floori(float(cell.x) / size), floori(float(cell.y) / size))
	var c := _chunk(gen, k)
	return c.tiles[(cell.y - k.y * size) * size + (cell.x - k.x * size)]


## The search arrays for `region` (row by row): [scales, relief, walls]. Relief is empty unless
## `want_relief`, walls empty unless `want_walls` (night locks laid over them as they stand now).
## The scales of the region's border cells count only trees inside the region, as the old
## per-region reading did, so searches give exactly the same paths.
func region_arrays(gen: WorldGenerator, region: Rect2i, want_relief: bool, want_walls: bool) -> Array:
	_sync(gen)
	var n := size
	var x0 := region.position.x
	var x1 := region.end.x
	var kx0 := floori(float(x0) / n)
	var kx1 := floori(float(x1 - 1) / n)
	var ky0 := floori(float(region.position.y) / n)
	var ky1 := floori(float(region.end.y - 1) / n)
	# The row segments: for each chunk column, which cells of a chunk row fall in the region.
	var seg_a := PackedInt32Array()
	var seg_b := PackedInt32Array()
	for kx in range(kx0, kx1 + 1):
		seg_a.append(maxi(x0, kx * n) - kx * n)
		seg_b.append(mini(x1, kx * n + n) - kx * n)
	var scales := PackedFloat32Array()
	var relief := PackedByteArray()
	var walls := PackedByteArray()
	for ky in range(ky0, ky1 + 1):
		var row_chunks: Array[_Chunk] = []
		for kx in range(kx0, kx1 + 1):
			row_chunks.append(_chunk(gen, Vector2i(kx, ky)))
		var ly0 := maxi(region.position.y, ky * n) - ky * n
		var ly1 := mini(region.end.y, ky * n + n) - ky * n
		for ly in range(ly0, ly1):
			var base := ly * n
			for j in row_chunks.size():
				var c := row_chunks[j]
				var a := base + seg_a[j]
				var b := base + seg_b[j]
				scales.append_array(c.scales.slice(a, b))
				if want_relief:
					relief.append_array(c.relief.slice(a, b))
				if want_walls:
					walls.append_array(c.walls.slice(a, b))
	_clip_border(gen, region, scales)
	if want_walls:
		var locks := gen.interiors.lock_overlay()
		var rw := region.size.x
		for cell: Vector2i in locks:
			if region.has_point(cell):
				var i := (cell.y - region.position.y) * rw + (cell.x - region.position.x)
				walls[i] = walls[i] | int(locks[cell])
	return [scales, relief, walls]


const _TALL_ONLY := 1.15


## Region border cells next to trees: recount the trees inside the region only.
func _clip_border(gen: WorldGenerator, region: Rect2i, scales: PackedFloat32Array) -> void:
	var rw := region.size.x
	var rh := region.size.y
	var tall_only := PackedFloat32Array([_TALL_ONLY])[0]  # (as stored in float32)
	var marsh_s := PackedFloat32Array([GridPathfinder.marsh_cost])[0]  # (marsh keeps its own cost)
	for ry in rh:
		var step := 1 if (ry == 0 or ry == rh - 1) else maxi(1, rw - 1)
		var rx := 0
		while rx < rw:
			var i := ry * rw + rx
			var s := scales[i]
			if s > 1.0 and s != tall_only and s != marsh_s:  # (some tree beside it)
				var cell := region.position + Vector2i(rx, ry)
				var t := tile(gen, cell)
				var trees := 0
				for dy in range(-1, 2):
					for dx in range(-1, 2):
						var nb := cell + Vector2i(dx, dy)
						if region.has_point(nb) and tile(gen, nb) == WorldGenerator.Tile.TREE:
							trees += 1
				scales[i] = 1.0 + GridPathfinder.WOODS_COST * trees + (0.15 if t == WorldGenerator.Tile.TALL_GRASS else 0.0)
			rx += step
