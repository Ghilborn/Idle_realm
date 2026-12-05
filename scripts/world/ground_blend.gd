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
const PEBBLE := 4  # shores: pebbly and sandy banks
const BANK := 5
const WET := 6
const GRASS := 7
## Tall grass ground: a lush, deeper green with blades in it. Drawn as soft round blobs round
## every tall-grass cell, melted together (like shores), on that cell and the grass about it, so a
## patch of tall grass reads as one rounded field rather than a staircase of diamonds. To
## everything else (roads, dirt...) it counts as GRASS.
const MEADOW := 8
const SELF := 512  # meadow mask bit: this cell itself is meadow (bits 0-7: the DIRS neighbours)
const BLOB := 1024  # mask flag: a meadow blob picture
## Biome grounds drawn the same way (melted round blobs over the cell and round about it):
## the vivid, flower-flecked green of the Meadows, and the sand of the Desert.
const BLOOM := 9
const SAND := 10
const SWAMP_WATER := 11  # (only as a picture: the swamp's water drawn over its banks)
## Overlay kinds, in drawing order (lowest first).
const OVERLAYS: Array[int] = [SAND, BLOOM, MEADOW, OASIS_TURF]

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
const PAGE_COLS := 8
const PAGE_TILES := 64
const PAGE_GAP := 2  # clear pixels between the tiles of a page
const START_PAGES := 8
const SWAMP_BANK := 14  # (only as a picture: the swamp's mossy mud bank, painted beyond the coast rim on its water cells)
const DESERT_SAND := 15  # desert open sand (reuses existing terrain.png SHORE_SAND pixels directly)
const OASIS_TURF := 16  # lush desert oasis turf ring (reuses existing terrain.png GRASS pixels directly)
const TURF := 12  # (only as a picture: grass with its blades, grown over the edge of a bank)
## (only as a picture: a trade road's setts up to the smooth curve of TerrainArt.road_field, drawn over the grass and its
## carpet on WorldMap's RoadOver layer; the mask carries the field and the cell's setts phase)
const PAVED := 13
const PAVED_EDGE := 0.5  # the field value where the setts end
const PAVED_RIM := Color(0.34, 0.27, 0.18)  # worn earth just outside them
const SHORE := 256  # mask flag: a coastline picture (see _make_shore)
const VARIANT := 2048  # coastlines: times 0-3, for the cell's place in the 2x2 pattern of the wobble
const MURKY := 8192  # coastlines: a swamp's (hardly any foam)
const TURF_EDGE := 0.2  # how little grass round a pixel is enough for it: the line lies on the bank's side
const SHORE_WOBBLE := 0.16
const SHORE_RAGGED := 0.12
const SHORE_SOFT := 0.16  # how much neighbouring blobs melt into one round shape

static var _weights: Array[PackedFloat32Array] = []  # per direction, per pixel: how far from that edge (in fringe widths)
static var _shore_weights: Array[PackedFloat32Array] = []  # the same for water shores
static var _self_weights := PackedFloat32Array()  # shore-style distance from this cell's own centre
static var _inside := PackedByteArray()  # 1 where the pixel is inside the diamond
static var _kind_px: Dictionary = {}  # kind -> PackedByteArray (RGBA 64x32)
static var _tiles: Dictionary = {}  # (kind << 14 | mask) -> (source id, atlas x, atlas y)
static var _held: Dictionary = {}  # place -> cells showing it
static var _idle: Dictionary = {}  # place -> key of fringes shown before but not now: their tiles get reused
static var _pages: Array[Dictionary] = []  # {"image", "texture"} per page (source FIRST_SOURCE + index)
static var _dirty_pages: Dictionary = {}  # pages painted on since they were last sent to the GPU
static var _used := 0  # tiles given out
static var _jobs: Array[Dictionary] = []  # fringes being made on worker threads
## Make new fringes on worker threads (while playing), or at once (tests, tools).
static var threaded := false
static var _tile_set: TileSet
static var _atlas_imgs: Dictionary = {}  # source id -> decompressed sheet


## True while fringes are being made.
static func busy() -> bool:
	return not _jobs.is_empty()


## Waits for the fringes being made and paints them in (when the world is left).
static func finish_jobs() -> void:
	for job in _jobs:
		ThreadJobs.wait(job["task"])
		_put_job(job)
	_jobs.clear()


## Forgets made fringes (call when a new TileSet is built).
static func reset(ts: TileSet) -> void:
	finish_jobs()
	_tile_set = ts
	_tiles.clear()
	_held.clear()
	_idle.clear()
	_pages.clear()
	_dirty_pages.clear()
	_used = 0
	_kind_px.clear()
	_atlas_imgs.clear()
	_warm_i = 0
	var tp := TerrainArt.tile_px()
	if tp.x != W or tp.y != H:  # the terrain sheet's scale changed: redo the per-pixel tables
		W = tp.x
		H = tp.y
		_weights.clear()
		_shore_weights.clear()
		_self_weights = PackedFloat32Array()
		_inside = PackedByteArray()
	for i in START_PAGES:
		_add_page()


## Ground kind of an atlas tile from TerrainArt, or NONE.
static func kind_of_tile(at: Vector2i) -> int:
	if TerrainArt.GRASS.has(at):
		return GRASS
	if TerrainArt.WET_GRASS.has(at):
		return WET
	if TerrainArt.DIRT.has(at):
		return DIRT
	if TerrainArt.SHORE_SAND.has(at):
		return BANK
	if TerrainArt.ROAD_DIRT.has(at):
		return ROAD
	if TerrainArt.COBBLE.has(at) or TerrainArt.MARKET_COBBLE.has(at) or TerrainArt.ROUGH_COBBLE.has(at) or TerrainArt.TRADE_COBBLE.has(at):
		return COBBLE
	if TerrainArt.WATER.has(at) or TerrainArt.WATER_LIGHT.has(at) or TerrainArt.WATER_SWAMP.has(at):
		return WATER
	return NONE


## The fringes to draw on a cell of kind `own` whose 8 neighbours (DIRS order) have kinds
## `around`: [[kind, mask], ...], lowest priority first (draw in this order). Water has none: see shore().
static func fringes(own: int, around: Array[int], cell: Vector2i = Vector2i.ZERO) -> Array:
	var out: Array = []
	if own == NONE:
		return out
	if own == MEADOW:
		own = GRASS
	if own == WATER:
		return out  # (see shore_mask)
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
		if k == GRASS and (own == BANK or own == PEBBLE or own == DESERT_SAND):  # one smooth line, like the coast's
			for i in 8:
				if around[i] == k:
					mask |= 1 << i
			out.append([TURF, mask | SHORE | (VARIANT * ((cell.x & 1) + 2 * (cell.y & 1)))])
			continue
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


## The coastline on a cell: [kind to paint, mask], or [] away from any shore. `own` and `around` (DIRS order)
## as in fringes(). On water the land's own ground is painted in, on land the water, both up to the
## same smooth line, so it flows on from cell to cell.
static func shore(cell: Vector2i, own: int, around: Array[int], swamp: bool = false) -> Array:
	if own == NONE:
		return []
	if WaterView.active and CoastField.probe.is_valid():
		return _shore_field(cell, own, around, swamp)
	var mask := 0
	var bank := NONE
	for i in 8:
		if around[i] != WATER and (around[i] != NONE or own != WATER):  # (a building or dock: whatever this cell is)
			mask |= 1 << i
			if around[i] != NONE and (bank == NONE or _bank_rank(around[i]) < _bank_rank(bank)):
				bank = around[i]
	if (own == WATER and (mask == 0 or bank == NONE)) or (own != WATER and mask == 255):
		return []
	mask |= SHORE | (VARIANT * ((cell.x & 1) + 2 * (cell.y & 1))) | (MURKY if swamp else 0)
	if own == WATER:
		return [GRASS if bank == MEADOW else bank, mask]
	return [SWAMP_WATER if swamp else WATER, mask]


## The coast from CoastField (WaterView on): its picture is made from the nine values of the baked field round
## the cell, the same ones the water is masked by.
static func _shore_field(cell: Vector2i, own: int, around: Array[int], swamp: bool) -> Array:
	var sandy := own == BANK or own == SAND or own == PEBBLE or own == DESERT_SAND
	if own != WATER and not sandy:  # (grass and the like: the bed is painted over the water side and the rim)
		var mb := CoastField.mask_for(cell, false)
		if mb == 0:
			return []
		return [SWAMP_WATER if swamp else WATER, mb]
	# Water and bank cells: the land's grass is painted over what lies beyond the rim contour (the rim itself is the bed).
	var land := NONE
	var bank := NONE
	for i in 8:
		var k := around[i]
		if k == WATER or k == NONE:
			continue
		if k == BANK or k == SAND or k == PEBBLE or k == DESERT_SAND:
			bank = k
		elif land == NONE:
			land = k
	if land == NONE:
		land = GRASS if (own == BANK or (own == WATER and bank == BANK)) else (bank if own == WATER else NONE)
	if land == NONE:
		return []
	var m := CoastField.mask_for(cell, true)
	if m == 0:
		return []
	if swamp and own == WATER and land != GRASS and land != MEADOW and TerrainArt.swamp_bank_ready():
		land = SWAMP_BANK  # (not the pale dirt or sand of the bank cells' own ground)
	return [GRASS if (land == MEADOW or land == OASIS_TURF) else land, m]


## Which ground a coast is made of when several meet there: sand or pebbles first.
static func _bank_rank(kind: int) -> int:
	return 0 if kind == BANK else (1 if kind == PEBBLE else 2 + kind)


## Where the fringe of `kind` for neighbour `mask` is in the TileSet: (source id, atlas x, atlas y).
## A new fringe takes the next free tile of a page and is painted into it, on a worker thread when
## `threaded` (it then shows up once flush() has fetched it). The TileSet itself doesn't change: a changed
## TileSet makes every layer rebuild all its tiles, which shows as a stutter.
static func tile_for(kind: int, mask: int) -> Vector3i:
	var key := key_of(kind, mask)
	if _tiles.has(key):
		return _tiles[key]
	var at := Vector3i.ZERO
	if _used >= _pages.size() * PAGE_TILES and not _idle.is_empty():
		for old: Vector3i in _idle:  # (the one unused longest)
			at = old
			break
		_tiles.erase(_idle[at])
		_idle.erase(at)
		(_pages[at.x - FIRST_SOURCE]["image"] as Image).fill_rect(Rect2i(_spot(at), Vector2i(W, H)), Color(0, 0, 0, 0))
		_dirty_pages[at.x - FIRST_SOURCE] = true
	else:
		if _used >= _pages.size() * PAGE_TILES:
			_add_page()  # (rare: one rebuild for a whole page more of fringes)
		var in_page := _used % PAGE_TILES
		at = Vector3i(FIRST_SOURCE + _used / PAGE_TILES, in_page % PAGE_COLS, in_page / PAGE_COLS)
		_used += 1
	_tiles[key] = at
	_prepare()
	var px := _paved_pixels(((mask >> TerrainArt.ROAD_PHASE_SHIFT) & 15) + (16 if (mask & TerrainArt.ROAD_DIRT_FLAG) != 0 else 0)) if kind == PAVED else _kind_pixels(kind)
	if not threaded:
		_put(at, _make(kind, mask, px))
		flush()
		return at
	var job := {"at": at, "key": key, "image": null}
	job["task"] = ThreadJobs.start(func() -> void: job["image"] = _make(kind, mask, px))
	_jobs.append(job)
	return at


## A cell shows the fringe at `at` / shows it no longer. The key is needed to take its tile for another.
static func hold(at: Vector3i) -> void:
	_held[at] = int(_held.get(at, 0)) + 1
	_idle.erase(at)


static func release(at: Vector3i, key: int) -> void:
	if not _held.has(at):
		return  # (of a world since replaced)
	var n := int(_held[at]) - 1
	if n > 0:
		_held[at] = n
	else:
		_held.erase(at)
		_idle[at] = key


static func key_of(kind: int, mask: int) -> int:
	return (kind << 56) | mask


static func _put_job(job: Dictionary) -> void:
	if _tiles.get(job["key"]) == job["at"]:  # (else its tile has gone to another)
		_put(job["at"], job["image"])


## Shows the fringes made since the last call (main thread, once a frame).
static func flush() -> void:
	for i in range(_jobs.size() - 1, -1, -1):
		var job: Dictionary = _jobs[i]
		if not ThreadJobs.is_done(job["task"]):
			continue
		ThreadJobs.wait(job["task"])
		_put_job(job)
		_jobs.remove_at(i)
	for p: int in _dirty_pages:
		# (Straight to the server: ImageTexture.update would announce a change.)
		RenderingServer.texture_2d_update((_pages[p]["texture"] as ImageTexture).get_rid(), _pages[p]["image"], 0)
	_dirty_pages.clear()


## The picture at a place tile_for() gave (for tests).
static func picture_at(at: Vector3i) -> Image:
	return (_pages[at.x - FIRST_SOURCE]["image"] as Image).get_region(Rect2i(_spot(at), Vector2i(W, H)))


static func _spot(at: Vector3i) -> Vector2i:
	return Vector2i(at.y * (W + PAGE_GAP), at.z * (H + PAGE_GAP))


static func _put(at: Vector3i, img: Image) -> void:
	var p := at.x - FIRST_SOURCE
	(_pages[p]["image"] as Image).blit_rect(img, Rect2i(0, 0, W, H), _spot(at))
	_dirty_pages[p] = true


static func _add_page() -> void:
	var rows := PAGE_TILES / PAGE_COLS
	var img := Image.create(PAGE_COLS * (W + PAGE_GAP), rows * (H + PAGE_GAP), false, Image.FORMAT_RGBA8)
	var src := TileSetAtlasSource.new()
	src.use_texture_padding = false  # (the gaps do; a padded copy would not see the repaints)
	src.separation = Vector2i(PAGE_GAP, PAGE_GAP)
	src.texture_region_size = Vector2i(W, H)
	src.texture = ImageTexture.create_from_image(img)
	for y in rows:
		for x in PAGE_COLS:
			src.create_tile(Vector2i(x, y))
	_tile_set.add_source(src, FIRST_SOURCE + _pages.size())
	_pages.append({"image": img, "texture": src.texture})


static func _make(kind: int, mask: int, px: PackedByteArray) -> Image:
	if kind == PAVED:
		return _make_paved(mask, px)
	if (mask & CoastField.WIDE_FLAG) != 0:
		return _make_coast(kind, mask, px)
	if (mask & BLOB) != 0:
		return _make_blob(kind, mask, px)
	if (mask & SHORE) != 0:
		return _make_shore(kind, mask, px)
	var data := PackedByteArray()
	data.resize(W * H * 4)
	var dirs: Array[int] = []
	for i in 8:
		if mask & (1 << i):
			dirs.append(i)
	var t_sets: Array[PackedFloat32Array] = _weights
	for p in W * H:
		if _inside[p] == 0:
			continue
		# How far the pixel is from the nearest neighbouring kind.
		var t := 1.0e9
		for i in dirs:
			t = minf(t, t_sets[i][p])
		var w := 1.0 - smoothstep(0.35, 1.0, t)
		if w <= 0.0:
			continue
		var o := p * 4
		data[o] = px[o]
		data[o + 1] = px[o + 1]
		data[o + 2] = px[o + 2]
		data[o + 3] = int(px[o + 3] * w)
	return Image.create_from_data(W, H, false, Image.FORMAT_RGBA8, data)


## A stretch of coast. How much land there is about a pixel is a smooth (quadratic B-spline) blend of the
## nine cells round it, which runs on unbroken into the next cell; the coast is where that is a half, a
## little wobbled (the wobble repeats every 2 cells). Going out: dry land, wet land, foam, shallows, deep water.
static func _make_shore(kind: int, mask: int, px: PackedByteArray) -> Image:
	var data := PackedByteArray()
	data.resize(W * H * 4)
	var turf := kind == TURF
	var on_land := kind == WATER or kind == SWAMP_WATER
	var variant := (mask / VARIANT) & 3
	var murky := (mask & MURKY) != 0
	var du := float(variant & 1)
	var dv := float(variant >> 1)
	for y in H:
		for x in W:
			var p := y * W + x
			if _inside[p] == 0:
				continue
			var sx := (x + 0.5 - W / 2.0) / (W / 2.0)
			var sy := (y + 0.5) / (H / 2.0)
			var u := (sx + sy) / 2.0
			var v := (sy - sx) / 2.0
			var bu := [0.5 * (1.0 - u) * (1.0 - u), 0.5 + u - u * u, 0.5 * u * u]  # cells -1, 0, +1
			var bv := [0.5 * (1.0 - v) * (1.0 - v), 0.5 + v - v * v, 0.5 * v * v]
			var f := float(bu[1] * bv[1]) if on_land else 0.0
			for i in 8:
				if mask & (1 << i):
					f += float(bu[DIRS[i].x + 1] * bv[DIRS[i].y + 1])
			# (world-continuous: whole waves every 2 cells)
			var a := (u + du) * PI
			var b := (v + dv) * PI
			var wob := 0.5 * sin(a + 2.0 * b + 0.8) + 0.4 * sin(3.0 * a - b + 2.2) + 0.25 * sin(5.0 * a + 4.0 * b + 0.3) + 0.12 * sin(13.0 * a - 11.0 * b)
			f += wob * SHORE_WOBBLE * 4.0 * f * (1.0 - f)
			if turf:
				f += 0.035 * sin(23.0 * a + 17.0 * b) * sin(19.0 * a - 29.0 * b) if f > 0.0 else 0.0  # blades
				var grown := smoothstep(TURF_EDGE - 0.015, TURF_EDGE + 0.015, f)
				var shade := 0.4 * smoothstep(TURF_EDGE - 0.09, TURF_EDGE, f)  # its shadow on the bank
				var q := p * 4
				var al2 := grown + shade * (1.0 - grown)
				for k in 3:
					data[q + k] = int(px[q + k] * grown / maxf(al2, 0.001))
				data[q + 3] = int(al2 * 255.0)
				continue
			var land := smoothstep(0.48, 0.52, f)
			# The water's side: its own picture (on land cells), shallows, and foam in dashes.
			var o := p * 4
			var wc := Color(px[o] / 255.0, px[o + 1] / 255.0, px[o + 2] / 255.0, 1.0) if on_land else Color(0, 0, 0, 0)
			if land < 1.0 and not WaterView.active:  # (WaterView draws the water, foam and all, over the same line)
				wc = wc.blend(Color(0.46, 0.60, 0.58, 0.42 * smoothstep(0.12, 0.5, f)))
				var dash := sin(7.0 * a + 5.0 * b) + 0.7 * sin(5.0 * a - 9.0 * b + 1.0)
				var foam := smoothstep(0.40, 0.45, f) * smoothstep(0.0, 0.5, dash + 0.2)
				wc = wc.blend(Color(0.90, 0.95, 0.96, (0.25 if murky else 0.6) * foam))
			# The land's side: its ground (on water cells), darker where it is wet.
			var lc := Color(0, 0, 0, 0) if on_land else Color(px[o] / 255.0, px[o + 1] / 255.0, px[o + 2] / 255.0, 1.0)
			if land > 0.0 and not WaterView.active:
				lc = lc.blend(Color(0.10, 0.07, 0.04, 0.38 * (1.0 - smoothstep(0.52, 0.70, f))))
			var c := wc.lerp(lc, land)
			if land > 0.0 and land < 1.0 and c.a > 0.0:
				var al := c.a  # (mixed by how much of each shows)
				for k in 3:
					c[k] = (wc[k] * wc.a * (1.0 - land) + lc[k] * lc.a * land) / al
			data[o] = int(clampf(c.r, 0.0, 1.0) * 255.0)
			data[o + 1] = int(clampf(c.g, 0.0, 1.0) * 255.0)
			data[o + 2] = int(clampf(c.b, 0.0, 1.0) * 255.0)
			data[o + 3] = int(clampf(c.a, 0.0, 1.0) * 255.0)
	return Image.create_from_data(W, H, false, Image.FORMAT_RGBA8, data)


## How far (in cells) a coast picture reaches past its diamond, so neighbouring pictures overlap with no seam.
const COAST_OVERLAP := 0.06


## A coast cell's picture from the baked field (see CoastField.mask_for): bilinear between the nine values, the coast
## where it is 0, the sand rim 0..w beyond it. On a land cell the bed is painted over the water side and the rim
## (alpha 1 up to w, soft after); on a water cell the land's ground over what lies beyond the rim.
static func _make_coast(kind: int, mask: int, px: PackedByteArray) -> Image:
	var data := PackedByteArray()
	data.resize(W * H * 4)
	var vals := PackedFloat32Array()
	vals.resize(9)
	for k in 9:
		vals[k] = CoastField.dequant((mask >> (k * 5)) & 31)
	var rim := CoastField.rim_of((mask >> 45) & 7)
	var on_water := (mask & (1 << 48)) != 0
	var duck := kind == SWAMP_WATER and TerrainArt.swamp_bank_ready()
	for y in H:
		for x in W:
			var p := y * W + x
			var sx := (x + 0.5 - W / 2.0) / (W / 2.0)
			var sy := (y + 0.5) / (H / 2.0)
			var gx := (sx + sy) / 2.0 - 0.5  # -0.5..0.5 from the cell's centre
			var gy := (sy - sx) / 2.0 - 0.5
			if absf(gx) > 0.5 + COAST_OVERLAP or absf(gy) > 0.5 + COAST_OVERLAP:
				continue  # (a little past the diamond: the page is half the ground sheet's resolution, and its soft edge left the ground showing as a line)
			var ix := 0 if gx >= 0.0 else -1
			var iy := 0 if gy >= 0.0 else -1
			var tx := gx - ix
			var ty := gy - iy
			var i0 := (iy + 1) * 3 + ix + 1
			var s0 := lerpf(vals[i0], vals[i0 + 1], tx)
			var s1 := lerpf(vals[i0 + 3], vals[i0 + 4], tx)
			var s := lerpf(s0, s1, ty)
			var a := 0.0
			if on_water:
				a = smoothstep(rim, rim + 0.06, s)
			else:
				a = 1.0 - smoothstep(rim - 0.06, rim, s)
			if a <= 0.0:
				continue
			var o := p * 4
			var cr := float(px[o])
			var cg := float(px[o + 1])
			var cb := float(px[o + 2])
			if duck and not on_water:  # duckweed hugging the water: a broken green film on the first stretch of the bank
				var near := 1.0 - smoothstep(0.02, rim * 0.62, s)
				var speck := 0.5 + 0.5 * sin(41.0 * gx + 17.0 * gy) * sin(37.0 * gy - 23.0 * gx + 1.3)
				var film := clampf(near * (0.35 + 0.9 * speck) - 0.1, 0.0, 0.85)
				cr = lerpf(cr, 92.0, film)
				cg = lerpf(cg, 168.0, film)
				cb = lerpf(cb, 52.0, film)
			data[o] = int(cr)
			data[o + 1] = int(cg)
			data[o + 2] = int(cb)
			data[o + 3] = int(px[o + 3] * a)
	return Image.create_from_data(W, H, false, Image.FORMAT_RGBA8, data)

## A trade road's setts over an edge cell: the field's 9 samples (corners, edge middles, centre) joined by a
## quadratic through each row and column, so the edge curves smoothly across the cell and runs on into the next one
## (neighbours share their edge samples). A light ragged wobble, and a thin rim of worn earth outside the setts.
static func _make_paved(mask: int, px: PackedByteArray) -> Image:
	var data := PackedByteArray()
	data.resize(W * H * 4)
	var vals := PackedFloat32Array()
	vals.resize(9)
	for k in 9:
		vals[k] = float((mask >> (5 * k)) & 31) / 31.0
	for y in H:
		for x in W:
			var sx := (x + 0.5 - W / 2.0) / (W / 2.0)
			var sy := (y + 0.5) / (H / 2.0)
			var u := (sx + sy) / 2.0
			var v := (sy - sx) / 2.0
			if u < -0.03 or u > 1.03 or v < -0.03 or v > 1.03:
				continue
			var lu := [2.0 * (u - 0.5) * (u - 1.0), -4.0 * u * (u - 1.0), 2.0 * u * (u - 0.5)]
			var lv := [2.0 * (v - 0.5) * (v - 1.0), -4.0 * v * (v - 1.0), 2.0 * v * (v - 0.5)]
			var f := 0.0
			for j in 3:
				f += float(lv[j]) * (vals[j * 3] * float(lu[0]) + vals[j * 3 + 1] * float(lu[1]) + vals[j * 3 + 2] * float(lu[2]))
			f += _noise(u, v) * 0.03 + _grain(x, y) * 0.012
			var a := smoothstep(PAVED_EDGE - 0.025, PAVED_EDGE + 0.025, f)
			var inside := u >= 0.0 and u <= 1.0 and v >= 0.0 and v <= 1.0  # (the rim only in the diamond: overlapping ones darkened its edges)
			var rim := 0.32 * smoothstep(PAVED_EDGE - 0.13, PAVED_EDGE - 0.02, f) * (1.0 - a) if inside else 0.0
			var o := (y * W + x) * 4
			var sa := a * px[o + 3] / 255.0
			var al := sa + rim * (1.0 - sa)
			if al <= 0.003:
				continue
			for k in 3:
				data[o + k] = int(clampf((px[o + k] / 255.0 * sa + PAVED_RIM[k] * rim * (1.0 - sa)) / al, 0.0, 1.0) * 255.0)
			data[o + 3] = int(al * 255.0)
	return Image.create_from_data(W, H, false, Image.FORMAT_RGBA8, data)


## The setts of a trade road in phase `phase` (TerrainArt._tp's index) as RGBA bytes.
static func _paved_pixels(phase: int) -> PackedByteArray:
	var key := 1000 + phase
	if _kind_px.has(key):
		return _kind_px[key]
	var at: Vector2i = TerrainArt.ROAD_DIRT[clampi(phase - 16, 0, 8)] if phase >= 16 else TerrainArt.MARKET_COBBLE[clampi(phase, 0, 8)]
	var img := _atlas_image(TerrainArt.SOURCE)
	var region := img.get_region(Rect2i(at.x * TerrainArt.cell_px(), at.y * TerrainArt.cell_px() + TerrainArt.cell_px() - H, W, H))
	_kind_px[key] = region.get_data()
	return _kind_px[key]


## Meadow and bloom grounds keep the grass tone (their tints made steps under the carpet).
const USE_CARPET_TONE := true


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
	if kind == TURF:
		_kind_px[kind] = _turf_pixels()
		return _kind_px[kind]
	if kind == OASIS_TURF:
		_kind_px[kind] = _oasis_turf_pixels(_kind_pixels(GRASS))
		return _kind_px[kind]
	var at := TerrainArt.kind_tile(kind)
	var img := _atlas_image(TerrainArt.SOURCE)
	if (kind == SWAMP_WATER or kind == SWAMP_BANK) and TerrainArt.swamp_bank_ready():  # the swamp's rim is its mossy mud bank, not the pale lakebed sand
		at = TerrainArt.grass_cell(TerrainArt.SWAMP_BANK_FIRST)
		img = _atlas_image(TerrainArt.GRASS_SOURCE)
	var region := img.get_region(Rect2i(at.x * TerrainArt.cell_px(), at.y * TerrainArt.cell_px() + TerrainArt.cell_px() - H, W, H))
	_kind_px[kind] = region.get_data()
	return _kind_px[kind]


## A TileSet source's sheet as RGBA8, decompressed once (it is big: doing it per ground kind was a hitch).
static func _atlas_image(source: int) -> Image:
	if not _atlas_imgs.has(source):
		var img := (_tile_set.get_source(source) as TileSetAtlasSource).texture.get_image()
		if img.is_compressed():
			img.decompress()
		img.convert(Image.FORMAT_RGBA8)
		_atlas_imgs[source] = img
	return _atlas_imgs[source]


const WARM_KINDS: Array[int] = [WATER, COBBLE, ROAD, DIRT, BANK, WET, GRASS, SWAMP_WATER, SWAMP_BANK, DESERT_SAND, OASIS_TURF, MEADOW, BLOOM, SAND, TURF]
static var _warm_i := 0


## Gets one more of the things a first fringe needs ready (the per-pixel tables, each ground kind's
## pixels), so none of it lands as a hitch when walking into new ground. Call once a frame; true when done.
static func prewarm_step() -> bool:
	if _tile_set == null:
		return true
	if _warm_i == 0:
		_prepare()
	elif _warm_i <= WARM_KINDS.size():
		_kind_pixels(WARM_KINDS[_warm_i - 1])
	elif _warm_i <= WARM_KINDS.size() + 9:
		_paved_pixels(_warm_i - WARM_KINDS.size() - 1)
	else:
		return true
	_warm_i += 1
	if _warm_i > WARM_KINDS.size() + 9:
		_atlas_imgs.clear()  # (big; every kind is cached now)
	return false


## The grass ground with the grass carpet's blades on it.
static func _turf_pixels() -> PackedByteArray:
	var ground := Image.create_from_data(W, H, false, Image.FORMAT_RGBA8, _kind_pixels(GRASS))
	if _tile_set.has_source(TerrainArt.GRASS_SOURCE):
		var img := _atlas_image(TerrainArt.GRASS_SOURCE)
		var c := TerrainArt.cell_px()
		for dy in [-H / 2, 0]:  # (the cells behind stand further up: their roots fill the top)
			for dx in [-W / 2, W / 2] if dy < 0 else [0]:
				ground.blend_rect(img, Rect2i(TerrainArt.grass_cell(int(TerrainArt.GRASS_SHORT[0])).x * c, TerrainArt.grass_cell(int(TerrainArt.GRASS_SHORT[0])).y * c + c - H, W, H), Vector2i(dx, dy))
	return ground.get_data()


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
static func _make_blob(kind: int, mask: int, px: PackedByteArray) -> Image:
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
		var w := (1.0 - smoothstep(0.35, 1.0, t)) * (0.7 if kind == MEADOW else (0.58 if kind == OASIS_TURF else 1.0))  # tall grass & oasis turf: soft blend into ground underneath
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
	if USE_CARPET_TONE:
		return out  # the voxel carpet is the lawn: no darker, yellower tint under it (it showed as shade steps)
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
	if USE_CARPET_TONE:
		return out  # (the flower carpet draws the blooms)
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


## Sunlit warm desert oasis turf: reuses Meadow GRASS texture lifted into warm sunlit olive-green
## so oasis greenery blends organically into golden sand instead of a dark Meadow cut-out.
static func _oasis_turf_pixels(grass: PackedByteArray) -> PackedByteArray:
	var out := grass.duplicate()
	var tt: Dictionary = DesertOases.data().get("oases", {}).get("turf_tint", {})
	var mul: Array = tt.get("mul", [1.18, 1.24, 0.90])
	var add: Array = tt.get("add", [0.04, 0.06, 0.00])
	var mr := float(mul[0])
	var mg := float(mul[1])
	var mb := float(mul[2])
	var ar := float(add[0])
	var ag := float(add[1])
	var ab := float(add[2])
	for y in H:
		for x in W:
			var o := (y * W + x) * 4
			if out[o + 3] == 0:
				continue
			var r := clampf(float(out[o]) / 255.0 * mr + ar, 0.0, 1.0)
			var g := clampf(float(out[o + 1]) / 255.0 * mg + ag, 0.0, 1.0)
			var b := clampf(float(out[o + 2]) / 255.0 * mb + ab, 0.0, 1.0)
			# Blend warmly with sunlit sand-olive tone so undertone is never darker than oasis_grass.
			r = lerpf(r, 0.72, 0.32)
			g = lerpf(g, 0.78, 0.24)
			b = lerpf(b, 0.42, 0.26)
			out[o] = int(clampf(r, 0.0, 1.0) * 255.0)
			out[o + 1] = int(clampf(g, 0.0, 1.0) * 255.0)
			out[o + 2] = int(clampf(b, 0.0, 1.0) * 255.0)
	return out
