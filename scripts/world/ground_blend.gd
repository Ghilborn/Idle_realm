class_name GroundBlend
extends RefCounted
## Soft, ragged edges between kinds of ground, so roads, dirt, cobbles and shores don't
## show the tile grid. Each kind has a priority; a cell bordered by a higher-priority kind
## gets that kind drawn over it as a fringe, fully opaque at the shared edge and fading
## out irregularly toward the cell's middle.
##
## A fringe depends only on which of the 8 neighbours have that kind (an 8-bit mask), so
## fringe tiles are made on first use and shared. The raggedness is a noise that repeats
## every cell, so neighbouring fringes along the same edge line up without seams.

const NONE := -1
## Kinds, in priority order (higher spills over lower).
const WATER := 0
const COBBLE := 1
const ROAD := 2
const DIRT := 3
const WET := 4
const GRASS := 5

## Neighbour offsets: the 4 edges, then the 4 corners (bit i = DIRS[i]).
const DIRS: Array[Vector2i] = [
	Vector2i(1, 0), Vector2i(0, 1), Vector2i(-1, 0), Vector2i(0, -1),
	Vector2i(1, 1), Vector2i(-1, 1), Vector2i(-1, -1), Vector2i(1, -1),
]
## For each corner, the two edges beside it.
const CORNER_EDGES := [[0, 1], [2, 1], [2, 3], [0, 3]]

const W := 64
const H := 32
const WIDTH := 0.55  # how far into the cell a fringe reaches (cell = 1)
const RAGGED := 0.24  # amplitude of the edge noise
const FIRST_SOURCE := 100

static var _weights: Array[PackedFloat32Array] = []  # per direction, per pixel
static var _inside := PackedByteArray()  # 1 where the pixel is inside the diamond
static var _kind_px: Dictionary = {}  # kind -> PackedByteArray (RGBA 64x32)
static var _sources: Dictionary = {}  # (kind << 8 | mask) -> source id
static var _tile_set: TileSet


## Forgets made fringes (call when a new TileSet is built).
static func reset(ts: TileSet) -> void:
	_tile_set = ts
	_sources.clear()
	_kind_px.clear()


## Ground kind of an atlas tile from TerrainArt, or NONE.
static func kind_of_tile(at: Vector2i) -> int:
	if TerrainArt.GRASS.has(at):
		return GRASS
	if TerrainArt.WET_GRASS.has(at):
		return WET
	if TerrainArt.DIRT.has(at):
		return DIRT
	if TerrainArt.ROAD_DIRT.has(at):
		return ROAD
	if TerrainArt.COBBLE.has(at):
		return COBBLE
	if TerrainArt.WATER.has(at):
		return WATER
	return NONE


## The fringes to draw on a cell of kind `own` whose 8 neighbours (DIRS order) have kinds
## `around`: [[kind, mask], ...], lowest priority first (draw in this order).
static func fringes(own: int, around: Array[int]) -> Array:
	var out: Array = []
	if own == NONE:
		return out
	var seen := {}
	for k in around:
		if k <= own or seen.has(k):
			continue
		seen[k] = true
		var mask := 0
		for i in 4:
			if around[i] == k:
				mask |= 1 << i
		for c in 4:
			var e: Array = CORNER_EDGES[c]
			if around[4 + c] == k and around[e[0]] != k and around[e[1]] != k:
				mask |= 1 << (4 + c)
		if mask != 0:
			out.append([k, mask])
	out.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	return out


## Atlas source id holding the fringe of `kind` for neighbour `mask` (made on first use).
static func source_for(kind: int, mask: int) -> int:
	var key := (kind << 8) | mask
	if _sources.has(key):
		return _sources[key]
	var id := FIRST_SOURCE + key
	var src := TileSetAtlasSource.new()
	src.texture = ImageTexture.create_from_image(_make(kind, mask))
	src.texture_region_size = Vector2i(W, H)
	src.create_tile(Vector2i.ZERO)
	if _tile_set.has_source(id):
		_tile_set.remove_source(id)
	_tile_set.add_source(src, id)
	_sources[key] = id
	return id


static func _make(kind: int, mask: int) -> Image:
	_prepare()
	var px := _kind_pixels(kind)
	var data := PackedByteArray()
	data.resize(W * H * 4)
	var dirs: Array[int] = []
	for i in 8:
		if mask & (1 << i):
			dirs.append(i)
	for p in W * H:
		if _inside[p] == 0:
			continue
		var w := 0.0
		for i in dirs:
			w = maxf(w, _weights[i][p])
		if w <= 0.0:
			continue
		var o := p * 4
		data[o] = px[o]
		data[o + 1] = px[o + 1]
		data[o + 2] = px[o + 2]
		data[o + 3] = int(px[o + 3] * w)
	return Image.create_from_data(W, H, false, Image.FORMAT_RGBA8, data)


## The ground picture of a kind (its first variant's diamond) as RGBA bytes.
static func _kind_pixels(kind: int) -> PackedByteArray:
	if _kind_px.has(kind):
		return _kind_px[kind]
	var at := TerrainArt.kind_tile(kind)
	var src := _tile_set.get_source(TerrainArt.SOURCE) as TileSetAtlasSource
	var img := src.texture.get_image()
	if img.is_compressed():
		img.decompress()
	img.convert(Image.FORMAT_RGBA8)
	var region := img.get_region(Rect2i(at.x * TerrainArt.CELL, at.y * TerrainArt.CELL + TerrainArt.CELL - H, W, H))
	_kind_px[kind] = region.get_data()
	return _kind_px[kind]


## Per-pixel fringe weights for each direction, computed once.
static func _prepare() -> void:
	if not _weights.is_empty():
		return
	_inside.resize(W * H)
	for i in 8:
		var arr := PackedFloat32Array()
		arr.resize(W * H)
		_weights.append(arr)
	for y in H:
		for x in W:
			var p := y * W + x
			var sx := (x + 0.5 - W / 2.0) / (W / 2.0)  # -1..1 across
			var sy := (y + 0.5) / (H / 2.0)  # 0..2 down
			# Cell-local map coordinates (0..1): +u toward map +x, +v toward map +y.
			var u := (sx + sy) / 2.0
			var v := (sy - sx) / 2.0
			if u < -0.02 or u > 1.02 or v < -0.02 or v > 1.02:
				continue
			_inside[p] = 1
			u = clampf(u, 0.0, 1.0)
			v = clampf(v, 0.0, 1.0)
			var n := _noise(u, v) + _grain(x, y) * 0.35
			var d := [1.0 - u, 1.0 - v, u, v,
				Vector2(1.0 - u, 1.0 - v).length(), Vector2(u, 1.0 - v).length(),
				Vector2(u, v).length(), Vector2(1.0 - u, v).length()]
			for i in 8:
				# The noise fades out at the shared edge, so the fringe is always solid there.
				var di := float(d[i])
				var t := (di + n * RAGGED * minf(di / 0.12, 1.0)) / WIDTH
				_weights[i][p] = 1.0 - smoothstep(0.35, 1.0, t)


## Smooth noise in -1..1 that repeats every cell (integer frequencies).
static func _noise(u: float, v: float) -> float:
	var tau := TAU
	return (0.45 * sin(tau * (u + 2.0 * v) + 1.3)
		+ 0.3 * sin(tau * (3.0 * u - v) + 0.4)
		+ 0.2 * sin(tau * (2.0 * u + 5.0 * v) + 2.1)
		+ 0.15 * sin(tau * (7.0 * u - 4.0 * v) + 0.7)
		+ 0.1 * sin(tau * (11.0 * u + 9.0 * v) + 4.2))


## Per-pixel grain in -1..1 for a crumbly edge.
static func _grain(x: int, y: int) -> float:
	var h := (x * 374761393 + y * 668265263) & 0x7fffffff
	h = ((h ^ (h >> 13)) * 1274126177) & 0x7fffffff
	return float(h % 2001) / 1000.0 - 1.0
