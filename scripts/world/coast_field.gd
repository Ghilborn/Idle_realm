class_name CoastField
extends RefCounted
## The visual coast of lakes and rivers: one smooth field that both GroundBlend's shore pictures and WaterView's water
## mask are drawn from, so they always agree. Visual only: cell types, walkability and the world do not change.
##
## Per chunk (window: the chunk, a one cell border for the tiles and the blur's reach round it):
##   1. cells are water or land (the probe),
##   2. a 2-pass chamfer signed distance in cells, positive on land, 0.5 in the first land cell, capped at +-CAP,
##   3. a Gaussian blur of it (sigma in data/water.json "coast"), which rounds every corner of two cells or more,
##   4. low-frequency world-space noise added (organic wobble),
##   5. clamped to +-clamp cells of the unblurred value (no walkable cell looks drowned),
## and quantised to 5 bits (so a cell's picture can be keyed by its nine values). The coast is where the value
## crosses 0; the sand rim is the land-side band 0..w, w another smooth noise.
## Cells are read through `probe` (cell -> true when water), set by WaterView.

const CAP := 3.0  # distances beyond this many cells are the same
const BORDER := 2  # cells of the field round the chunk (the baked image uses 1, a cell's picture reads 1 more)
const WIDE_FLAG := 1 << 50  # GroundBlend mask flag: a coast cell's picture is made from this field
const QMAX := 31  # 5 bits over -1.5..1.5
const S_RANGE := 1.5

static var probe := Callable()
static var chunk_size := 16
static var sigma := 1.2
static var noise_amp := 0.35
static var noise_period := 4.0
static var rim_min := 0.15
static var rim_max := 0.5
static var rim_period := 3.0
static var clamp_cells := 0.45
static var _cache: Dictionary = {}  # chunk -> {"q": PackedInt32Array, "w": PackedInt32Array}
static var _jobs: Dictionary = {}  # chunk -> {task, result}: fields being made on a worker thread
static var _dropped: Dictionary = {}  # chunks that went while their field was being made


static func configure(cfg: Dictionary, chunk: int) -> void:
	chunk_size = chunk
	sigma = float(cfg.get("sigma", 1.2))
	noise_amp = float(cfg.get("noise_amp", 0.35))
	noise_period = float(cfg.get("noise_period", 4.0))
	rim_min = float(cfg.get("rim_min", 0.15))
	rim_max = float(cfg.get("rim_max", 0.5))
	rim_period = float(cfg.get("rim_period", 3.0))
	clamp_cells = float(cfg.get("clamp", 0.45))
	_cache.clear()


static func forget(chunk: Vector2i) -> void:
	_cache.erase(chunk)
	if _jobs.has(chunk):
		_dropped[chunk] = true


static func size() -> int:
	return chunk_size + 2 * BORDER


## The quantised field of a chunk: {"q": per cell of the window (size() squared, row = y, window starts BORDER cells
## before the chunk) the quantised signed distance, "w": the quantised rim width (0..7), "water": any water in it}.
static func field_of(chunk: Vector2i) -> Dictionary:
	if _cache.has(chunk):
		return _cache[chunk]
	if not _jobs.has(chunk):
		# The cell types are read here (cheap), the field itself is made on a worker thread (about 8 ms of work).
		var origin := chunk * chunk_size - Vector2i.ONE * BORDER
		var n := size()
		var m := _window(n)
		var o := origin - Vector2i.ONE * _shift()
		var bytes := PackedByteArray()
		bytes.resize(m * m)
		for y in m:
			for x in m:
				if probe.call(o + Vector2i(x, y)):
					bytes[y * m + x] = 1
		var job := {"result": {}}
		job["task"] = ThreadJobs.start(func() -> void: job["result"] = build_bytes(origin, n, bytes))
		_jobs[chunk] = job
	return {}


## Fields whose worker has finished since the last call are cached; returns their chunks (the ones still wanted).
static func poll() -> Array[Vector2i]:
	var done: Array[Vector2i] = []
	for chunk: Vector2i in _jobs.keys():
		var job: Dictionary = _jobs[chunk]
		if ThreadJobs.is_done(job["task"]):
			ThreadJobs.wait(job["task"])
			_jobs.erase(chunk)
			if _dropped.has(chunk):
				_dropped.erase(chunk)
			else:
				_cache[chunk] = job["result"]
				done.append(chunk)
	return done


static func _shift() -> int:
	return ceili(3.0 * sigma) + int(CAP)


static func _window(n: int) -> int:
	return n + 2 * _shift()


## Pure (given the probe): the field of an n x n window of cells whose first cell is `origin` (synchronous: tests).
static func build(origin: Vector2i, n: int, wet: Callable) -> Dictionary:
	var m := _window(n)
	var o := origin - Vector2i.ONE * _shift()
	var bytes := PackedByteArray()
	bytes.resize(m * m)
	for y in m:
		for x in m:
			if wet.call(o + Vector2i(x, y)):
				bytes[y * m + x] = 1
	return build_bytes(origin, n, bytes)


## The field from the water/land bytes of the window (m x m, first cell origin - shift). Thread-safe.
static func build_bytes(origin: Vector2i, n: int, is_water: PackedByteArray) -> Dictionary:
	var rad := ceili(3.0 * sigma)
	var m := _window(n)
	var any_w := false
	var any_l := false
	for i in m * m:
		if is_water[i] == 1:
			any_w = true
		else:
			any_l = true
	var q := PackedInt32Array()
	var w := PackedInt32Array()
	q.resize(n * n)
	w.resize(n * n)
	var out := {"q": q, "w": w, "water": any_w, "coast": any_w and any_l}
	if not any_w or not any_l:
		for i in n * n:
			q[i] = 0 if any_w else QMAX  # (all water: 1.5 cells out in the water; all land: 1.5 on the land)
		return out
	var t := _chamfer(is_water, m)
	# Gaussian blur (separable) of the capped distance.
	var k := PackedFloat32Array()
	var ksum := 0.0
	for i in range(-rad, rad + 1):
		var g := exp(-0.5 * float(i * i) / (sigma * sigma))
		k.append(g)
		ksum += g
	for i in k.size():
		k[i] /= ksum
	var tmp := PackedFloat32Array()
	tmp.resize(m * m)
	for y in m:
		for x in m:
			var a := 0.0
			for i in range(-rad, rad + 1):
				a += t[y * m + clampi(x + i, 0, m - 1)] * k[i + rad]
			tmp[y * m + x] = a
	var shift := rad + int(CAP)
	for y in n:
		for x in n:
			var cy := y + shift
			var cx := x + shift
			var a := 0.0
			for i in range(-rad, rad + 1):
				a += tmp[clampi(cy + i, 0, m - 1) * m + cx] * k[i + rad]
			var cell := origin + Vector2i(x, y)
			var s := a + noise_amp * (_noise(cell, noise_period, 0.0) * 2.0 - 1.0)
			var tt := t[cy * m + cx]
			s = clampf(s, tt - clamp_cells, tt + clamp_cells)
			q[y * n + x] = clampi(roundi((clampf(s, -S_RANGE, S_RANGE) + S_RANGE) / (2.0 * S_RANGE) * QMAX), 0, QMAX)
			w[y * n + x] = clampi(roundi(_noise(cell, rim_period, 37.0) * 7.0), 0, 7)
	return out


## Signed chamfer distance (cells) positive on land: land cell +(distance to the nearest water cell - 0.5), water cell
## -(distance to the nearest land cell - 0.5), capped at +-CAP.
static func _chamfer(is_water: PackedByteArray, m: int) -> PackedFloat32Array:
	var big := 1000.0
	var to_water := PackedFloat32Array()  # distance from each cell to the nearest water cell
	var to_land := PackedFloat32Array()
	to_water.resize(m * m)
	to_land.resize(m * m)
	for i in m * m:
		to_water[i] = 0.0 if is_water[i] == 1 else big
		to_land[i] = big if is_water[i] == 1 else 0.0
	for d: PackedFloat32Array in [to_water, to_land]:
		for y in m:
			for x in m:
				var b := d[y * m + x]
				if x > 0:
					b = minf(b, d[y * m + x - 1] + 1.0)
				if y > 0:
					b = minf(b, d[(y - 1) * m + x] + 1.0)
					if x > 0:
						b = minf(b, d[(y - 1) * m + x - 1] + 1.414)
					if x < m - 1:
						b = minf(b, d[(y - 1) * m + x + 1] + 1.414)
				d[y * m + x] = b
		for y in range(m - 1, -1, -1):
			for x in range(m - 1, -1, -1):
				var b := d[y * m + x]
				if x < m - 1:
					b = minf(b, d[y * m + x + 1] + 1.0)
				if y < m - 1:
					b = minf(b, d[(y + 1) * m + x] + 1.0)
					if x < m - 1:
						b = minf(b, d[(y + 1) * m + x + 1] + 1.414)
					if x > 0:
						b = minf(b, d[(y + 1) * m + x - 1] + 1.414)
				d[y * m + x] = b
	var out := PackedFloat32Array()
	out.resize(m * m)
	for i in m * m:
		if is_water[i] == 1:
			out[i] = -minf(to_land[i] - 0.5, CAP)
		else:
			out[i] = minf(to_water[i] - 0.5, CAP)
	return out


## Smooth value noise 0..1 of a cell, one lattice point every `period` cells.
static func _noise(cell: Vector2i, period: float, salt: float) -> float:
	var x := float(cell.x) / period + salt * 0.137
	var y := float(cell.y) / period - salt * 0.291
	var ix := floori(x)
	var iy := floori(y)
	var fx := x - ix
	var fy := y - iy
	fx = fx * fx * (3.0 - 2.0 * fx)
	fy = fy * fy * (3.0 - 2.0 * fy)
	var a := _hash(ix, iy, salt)
	var b := _hash(ix + 1, iy, salt)
	var c := _hash(ix, iy + 1, salt)
	var d := _hash(ix + 1, iy + 1, salt)
	return lerpf(lerpf(a, b, fx), lerpf(c, d, fx), fy)


static func _hash(x: int, y: int, salt: float) -> float:
	var h := (x * 374761393 + y * 668265263 + int(salt) * 2246822519) & 0x7fffffff
	h = ((h ^ (h >> 13)) * 1274126177) & 0x7fffffff
	return float((h ^ (h >> 16)) & 0xffff) / 65535.0


static func dequant(q: int) -> float:
	return float(q) / QMAX * 2.0 * S_RANGE - S_RANGE


static func rim_of(wq: int) -> float:
	return lerpf(rim_min, rim_max, float(wq) / 7.0)


## What GroundBlend needs to draw the coast on a cell: the nine quantised values round it (5 bits each, bits 0-44,
## row-major from the top-left), the rim width (bits 45-47) and `on_water` (bit 48), or 0 when nothing of the coast
## is in the cell: a water cell the coast does not enter, or a land cell wholly beyond the rim.
static func mask_for(cell: Vector2i, on_water: bool) -> int:  # (on_water: a water or bank cell, painted with the land beyond the rim)
	if not probe.is_valid():
		return 0
	var chunk := Vector2i(floori(float(cell.x) / chunk_size), floori(float(cell.y) / chunk_size))
	var f := field_of(chunk)
	if f.is_empty() or not f["coast"]:
		return 0  # (not made yet: WaterView redraws the chunk's coast when it is)
	var n := size()
	var lx := cell.x - chunk.x * chunk_size + BORDER
	var ly := cell.y - chunk.y * chunk_size + BORDER
	var q: PackedInt32Array = f["q"]
	var mask := 0
	var lo := 99.0
	var hi := -99.0
	for j in 3:
		for i in 3:
			var qq := q[(ly + j - 1) * n + lx + i - 1]
			mask |= qq << ((j * 3 + i) * 5)
			var s := dequant(qq)
			lo = minf(lo, s)
			hi = maxf(hi, s)
	var wq: int = (f["w"] as PackedInt32Array)[ly * n + lx]
	var rim := rim_of(wq)
	if on_water:
		if hi <= rim - 0.02:
			return 0  # (all of it is water side or sand rim)
	elif lo >= rim + 0.1:
		return 0
	mask |= wq << 45
	if on_water:
		mask |= 1 << 48
	return mask | (1 << 50)
