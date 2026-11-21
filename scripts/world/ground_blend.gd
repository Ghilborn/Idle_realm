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
## Tall grass ground: a lush, deeper green with blades in it. Drawn as soft round blobs round
## every tall-grass cell, melted together (like shores), on that cell and the grass about it, so a
## patch of tall grass reads as one rounded field rather than a staircase of diamonds. To
## everything else (roads, dirt...) it counts as GRASS.
const MEADOW := 6
const SELF := 512  # meadow mask bit: this cell itself is meadow (bits 0-7: the DIRS neighbours)
const BLOB := 1024  # mask flag: a meadow blob picture
## Biome grounds drawn the same way (melted round blobs over the cell and round about it):
## the vivid, flower-flecked green of the Meadows, and the sand of the Desert.
const BLOOM := 7
const SAND := 8
## Overlay kinds, in drawing order (lowest first).
const OVERLAYS: Array[int] = [SAND, BLOOM, MEADOW]

## Neighbour offsets: the 4 edges, then the 4 corners (bit i = DIRS[i]).
const DIRS: Array[Vector2i] = [
	Vector2i(1, 0), Vector2i(0, 1), Vector2i(-1, 0), Vector2i(0, -1),
	Vector2i(1, 1), Vector2i(-1, 1), Vector2i(-1, -1), Vector2i(1, -1),
]
## For each corner, the two edges beside it.
const CORNER_EDGES := [[0, 1], [2, 1], [2, 3], [0, 3]]

## Fringe tile size in texture pixels: 64 x 32 times the terrain sheet scale
## (TerrainArt.sheet_scale(); set by reset()).
static var W := 64
static var H := 32
const WIDTH := 0.55  # how far into the cell a fringe reaches (cell = 1)
const RAGGED := 0.24  # amplitude of the edge noise
const FIRST_SOURCE := 100
const SHORE := 256  # mask flag: the fringe lies on water (round, smooth shores)
const SHORE_WIDTH := 0.66
const SHORE_RAGGED := 0.12
const SHORE_SOFT := 0.16  # how much neighbouring blobs melt into one round shape

static var _weights: Array[PackedFloat32Array] = []  # per direction, per pixel: how far from that edge (in fringe widths)
static var _shore_weights: Array[PackedFloat32Array] = []  # the same for water shores
static var _self_weights := PackedFloat32Array()  # shore-style distance from this cell's own centre
static var _inside := PackedByteArray()  # 1 where the pixel is inside the diamond
static var _kind_px: Dictionary = {}  # kind -> PackedByteArray (RGBA 64x32)
static var _sources: Dictionary = {}  # (kind << 8 | mask) -> source id
static var _tile_set: TileSet


## Forgets made fringes (call when a new TileSet is built).
static func reset(ts: TileSet) -> void:
	_tile_set = ts
	_sources.clear()
	_kind_px.clear()
	var tp := TerrainArt.tile_px()
	if tp.x != W or tp.y != H:  # the terrain sheet's scale changed: redo the per-pixel tables
		W = tp.x
		H = tp.y
		_weights.clear()
		_shore_weights.clear()
		_self_weights = PackedFloat32Array()
		_inside = PackedByteArray()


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
	if TerrainArt.WATER.has(at) or TerrainArt.WATER_LIGHT.has(at) or TerrainArt.WATER_SWAMP.has(at):
		return WATER
	return NONE


## The fringes to draw on a cell of kind `own` whose 8 neighbours (DIRS order) have kinds
## `around`: [[kind, mask], ...], lowest priority first (draw in this order). A mask carries bit 8 (SHORE)
## when `own` is water: shores get their own, rounder shape.
static func fringes(own: int, around: Array[int]) -> Array:
	var out: Array = []
	if own == NONE:
		return out
	if own == MEADOW:
		own = GRASS
	var norm: Array[int] = []
	for k in around:
		norm.append(GRASS if k == MEADOW else k)
	around = norm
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
			out.append([k, mask | (SHORE if own == WATER else 0)])
	out.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	return out


## Atlas source id holding the fringe of `kind` for neighbour `mask` (made on first use).
static func source_for(kind: int, mask: int) -> int:
	var key := (kind << 11) | mask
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
	if (mask & BLOB) != 0:
		return _make_blob(kind, mask)
	var shore := (mask & SHORE) != 0
	var px := _kind_pixels(kind)
	var data := PackedByteArray()
	data.resize(W * H * 4)
	var dirs: Array[int] = []
	for i in 8:
		if mask & (1 << i):
			dirs.append(i)
	var t_sets: Array[PackedFloat32Array] = _shore_weights if shore else _weights
	var soft := SHORE_SOFT if shore else 0.0
	for p in W * H:
		if _inside[p] == 0:
			continue
		# How far the pixel is from the nearest neighbouring kind: the nearest edge, or,
		# on shores, a smooth blend of all of them (so corners round off like a pond).
		var t := 1.0e9
		for i in dirs:
			t = minf(t, t_sets[i][p])
		if soft > 0.0 and dirs.size() > 1:
			var sum := 0.0
			for i in dirs:
				sum += exp(-(t_sets[i][p] - t) / soft)
			t = t - soft * log(sum)
		var w := 1.0 - smoothstep(0.35, 1.0, t)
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
	if kind == MEADOW:
		_kind_px[kind] = _meadow_pixels(_kind_pixels(GRASS))
		return _kind_px[kind]
	if kind == BLOOM:
		_kind_px[kind] = _bloom_pixels(_kind_pixels(GRASS))
		return _kind_px[kind]
	if kind == SAND:
		_kind_px[kind] = _sand_pixels(_kind_pixels(DIRT))
		return _kind_px[kind]
	var at := TerrainArt.kind_tile(kind)
	var src := _tile_set.get_source(TerrainArt.SOURCE) as TileSetAtlasSource
	var img := src.texture.get_image()
	if img.is_compressed():
		img.decompress()
	img.convert(Image.FORMAT_RGBA8)
	var region := img.get_region(Rect2i(at.x * TerrainArt.cell_px(), at.y * TerrainArt.cell_px() + TerrainArt.cell_px() - H, W, H))
	_kind_px[kind] = region.get_data()
	return _kind_px[kind]


## Per-pixel distances (in fringe widths) from each direction's edge, computed once.
static func _prepare() -> void:
	if not _weights.is_empty():
		return
	_inside.resize(W * H)
	_self_weights.resize(W * H)
	for set_i in 2:
		for i in 8:
			var arr := PackedFloat32Array()
			arr.resize(W * H)
			(_shore_weights if set_i == 1 else _weights).append(arr)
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
			_self_weights[p] = (Vector2(u - 0.5, v - 0.5).length() - 0.45 + _noise(u, v) * SHORE_RAGGED * 0.4) / 0.5
			var n := _noise(u, v) + _grain(x, y) * 0.35
			var d := [1.0 - u, 1.0 - v, u, v,
				Vector2(1.0 - u, 1.0 - v).length(), Vector2(u, 1.0 - v).length(),
				Vector2(u, v).length(), Vector2(1.0 - u, v).length()]
			for i in 8:
				# The noise fades out at the shared edge, so the fringe is always solid there.
				var di := float(d[i])
				_weights[i][p] = (di + n * RAGGED * minf(di / 0.12, 1.0)) / WIDTH
				# Shores: a round blob around each neighbouring cell's centre (radius about a
				# cell), so straight shores come out smooth and stair-steps fill in to curves.
				var off: Vector2i = DIRS[i]
				var dist := Vector2(u - (0.5 + off.x), v - (0.5 + off.y)).length()
				_shore_weights[i][p] = (dist - 0.45 + _noise(u, v) * SHORE_RAGGED * 0.4) / 0.5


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


## The meadow blob mask for a cell: which of itself (SELF) and its 8 neighbours (DIRS bits) are
## meadow, plus BLOB; 0 when none are (nothing to draw).
static func meadow_mask(own: int, around: Array[int]) -> int:
	var has: Array[bool] = []
	for k in around:
		has.append(k == MEADOW)
	return blob_mask(own == MEADOW, has)


## The blob mask for an overlay kind: whether this cell (SELF) and each of its 8 neighbours
## (DIRS bits) has it, plus BLOB; 0 when none do.
static func blob_mask(here: bool, around: Array[bool]) -> int:
	var mask := SELF if here else 0
	for i in 8:
		if around[i]:
			mask |= 1 << i
	return (mask | BLOB) if mask != 0 else 0


## Round blobs of meadow about each meadow cell in the mask, melted into one another.
static func _make_blob(kind: int, mask: int) -> Image:
	var px := _kind_pixels(kind)
	var data := PackedByteArray()
	data.resize(W * H * 4)
	var sets: Array[PackedFloat32Array] = []
	for i in 8:
		if mask & (1 << i):
			sets.append(_shore_weights[i])
	if mask & SELF:
		sets.append(_self_weights)
	var soft := SHORE_SOFT * 1.5
	for p in W * H:
		if _inside[p] == 0:
			continue
		var t := 1.0e9
		for s in sets:
			t = minf(t, s[p])
		if sets.size() > 1:
			var sum := 0.0
			for s in sets:
				sum += exp(-(s[p] - t) / soft)
			t = t - soft * log(sum)
		var w := (1.0 - smoothstep(0.35, 1.0, t)) * (0.7 if kind == MEADOW else 1.0)  # tall grass ground: a softer tint
		if w <= 0.0:
			continue
		var o := p * 4
		data[o] = px[o]
		data[o + 1] = px[o + 1]
		data[o + 2] = px[o + 2]
		data[o + 3] = int(px[o + 3] * w)
	return Image.create_from_data(W, H, false, Image.FORMAT_RGBA8, data)

## Meadow from grass: deeper and richer, with short dark and light blades streaked through.
static func _meadow_pixels(grass: PackedByteArray) -> PackedByteArray:
	var out := grass.duplicate()
	for y in H:
		for x in W:
			var o := (y * W + x) * 4
			if out[o + 3] == 0:
				continue
			var c := Color8(out[o], out[o + 1], out[o + 2])
			c = Color(c.r * 0.78, c.g * 0.92, c.b * 0.62)  # lusher, a touch yellow-green
			# Blades: thin near-vertical streaks, a few pixels long, repeating with the cell.
			var g := _grain(x, (y / 3) * 3)
			if g > 0.55:
				c = c.darkened(0.22)
			elif g < -0.7:
				c = c.lightened(0.16)
			out[o] = int(clampf(c.r, 0.0, 1.0) * 255.0)
			out[o + 1] = int(clampf(c.g, 0.0, 1.0) * 255.0)
			out[o + 2] = int(clampf(c.b, 0.0, 1.0) * 255.0)
	return out


## Meadows: grass made vivid (brighter, more saturated) and flecked with wildflowers.
static func _bloom_pixels(grass: PackedByteArray) -> PackedByteArray:
	var out := grass.duplicate()
	var petals := [Color("f2e04a"), Color("f4f0f0"), Color("e86a9a"), Color("b48ae8"), Color("f0a040")]
	for y in H:
		for x in W:
			var o := (y * W + x) * 4
			if out[o + 3] == 0:
				continue
			var c := Color8(out[o], out[o + 1], out[o + 2])
			c = Color(c.r * 0.92, minf(1.0, c.g * 1.22), c.b * 0.7)  # a fresh, vivid green
			var g := _grain(x * 3 + 11, y * 5 + 7)
			if g > 0.93:
				c = petals[int((g - 0.93) * 1000.0) % petals.size()]
			elif _grain(x, y) > 0.6:
				c = c.lightened(0.12)
			out[o] = int(clampf(c.r, 0.0, 1.0) * 255.0)
			out[o + 1] = int(clampf(c.g, 0.0, 1.0) * 255.0)
			out[o + 2] = int(clampf(c.b, 0.0, 1.0) * 255.0)
	return out


## Desert sand from dirt: pale and warm, with faint wind ripples.
static func _sand_pixels(dirt: PackedByteArray) -> PackedByteArray:
	var out := dirt.duplicate()
	for y in H:
		for x in W:
			var o := (y * W + x) * 4
			if out[o + 3] == 0:
				continue
			var c := Color8(out[o], out[o + 1], out[o + 2])
			var v := c.get_luminance()
			c = Color("d8bf86").lerp(Color("b89a5e"), clampf(1.0 - v * 1.6, 0.0, 1.0))
			# Ripples: soft bands across the map's x axis.
			var u := (x + 0.5) / W
			var w := (y + 0.5) / H
			var ripple := sin((u * 2.0 + w * 3.0) * TAU * 2.0 + _grain(x, y) * 0.6)
			c = c.lightened(0.05) if ripple > 0.55 else (c.darkened(0.05) if ripple < -0.6 else c)
			out[o] = int(clampf(c.r, 0.0, 1.0) * 255.0)
			out[o + 1] = int(clampf(c.g, 0.0, 1.0) * 255.0)
			out[o + 2] = int(clampf(c.b, 0.0, 1.0) * 255.0)
	return out
