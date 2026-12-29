class_name WaterSystem
extends RefCounted
## Big lakes and the rivers between them (biome scale 3, new worlds only; tuned in
## data/world_gen.json "water_v2").
##
## Lakes: the world is cut into `cell`-tile squares; each has `slots` chances of a lake at a random place
## in it, the chance following a low-frequency "wetness" noise (so some country has lake chains and some
## is dry). A lake has a size class (small 150-250 across, usual 300-600, long thin and curved, with bays
## (2-4 offset blobs), big up to ~900) and is a union of blobs: ellipses bent by a few harmonics (and
## curved by `bend`). Candidates that touch mountain rock, a range's margin or the home city are dropped,
## and of two that would overlap the one with the lower random priority goes.
## Rivers: each lake has at most one river to a lake of LOWER rank nearby (rank = a hash), so lakes and
## rivers form a forest (no loops, nothing walled in); a lake at a tree's root (or by chance any lake)
## reaches towards a swamp; some lakes also have a tributary from a spring out in the land (a river-only
## stretch). Rivers wind, are 6-14 tiles wide and are WATER (deep: crossable only by a bridge or a road).
## Everything is a pure function of the seed, built per cell and per 128-tile block on first use (order
## independent), cached under a mutex (the generator is read from worker threads).

const NONE := -1.0e9
const BLOCK := 128
const BLOCKS_MAX := 6000

var _gen_ref: WeakRef  # weak: the generator owns this system (a strong ref would leak both at exit)
var _seed: int
var _lock := Mutex.new()
var _wet := FastNoiseLite.new()
var _lobe := FastNoiseLite.new()  # lobes and bays of the lakes (one noise, each lake reads it at its own scale and offset)

var _cell := 700
var _slots := 3
var _p_max := 0.4
var _wet_from := -0.25
var _wet_to := 0.3
var _desert_mult := 0.55
var _origin_clear := 400.0
var _rock_margin := 40.0
var _gap := 60.0
var _harm: Array = [0.10, 0.08, 0.06, 0.05]
var _tries := 3
var _river_cells := 3
var _river_tries := 3
var _w_min := 6.0
var _w_max := 14.0
var _swamp_chance := 0.3
var _swamp_reach := 2200.0
var _spring_chance := 0.3
var _spring_len := [500.0, 1300.0]
var _step := 40.0
var _bank := 3.0
var _classes: Array = []
var _lobe_amp := [0.25, 0.5]  # how far the noise moves the shore, in radii
var _lobe_scale := 0.7  # lobe size in radii
var _trib_max := 3

var _cand: Dictionary = {}    # cell key -> Array of valid candidate lakes
var _lakes: Dictionary = {}   # cell key -> Array of kept lakes
var _rivers: Dictionary = {}  # lake id -> Array of PackedFloat32Array polylines (x, y, width per point)
var _river_boxes: Dictionary = {}  # lake id -> Rect2
var _blocks: Dictionary = {}  # block key -> [key, blobs, segs, empty]
var _last: Array = []  # of the main thread alone: two threads that set and read it at once crash the game
var _main := OS.get_main_thread_id()


func _init(gen: WorldGenerator, seed_value: int, cfg: Dictionary) -> void:
	_gen_ref = weakref(gen)
	_seed = seed_value
	_cell = int(cfg.get("cell", _cell))
	_slots = int(cfg.get("slots", _slots))
	_p_max = GameData.num(cfg, "p_max", _p_max)
	_wet_from = GameData.num(cfg, "wet_from", _wet_from)
	_wet_to = GameData.num(cfg, "wet_to", _wet_to)
	_desert_mult = GameData.num(cfg, "desert_mult", _desert_mult)
	_origin_clear = GameData.num(cfg, "origin_clear", _origin_clear)
	_rock_margin = GameData.num(cfg, "rock_margin", _rock_margin)
	_gap = GameData.num(cfg, "gap", _gap)
	_harm = cfg.get("harmonics", _harm)
	_tries = int(cfg.get("tries", _tries))
	_river_cells = int(cfg.get("river_cells", _river_cells))
	_river_tries = int(cfg.get("river_tries", _river_tries))
	var rw: Array = cfg.get("river_width", [_w_min, _w_max])
	_w_min = float(rw[0])
	_w_max = float(rw[1])
	_swamp_chance = GameData.num(cfg, "swamp_chance", _swamp_chance)
	_swamp_reach = GameData.num(cfg, "swamp_reach", _swamp_reach)
	_spring_chance = GameData.num(cfg, "spring_chance", _spring_chance)
	_spring_len = cfg.get("spring_len", _spring_len)
	_step = GameData.num(cfg, "river_step", _step)
	_bank = GameData.num(cfg, "bank", _bank)
	_classes = cfg.get("classes", [])
	_lobe_amp = cfg.get("lobe_amp", _lobe_amp)
	_lobe_scale = GameData.num(cfg, "lobe_scale", _lobe_scale)
	_trib_max = int(cfg.get("tributaries", _trib_max))
	_wet.seed = seed_value + 5551212
	_wet.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	_wet.frequency = GameData.num(cfg, "wet_freq", 0.0006)
	_wet.fractal_type = FastNoiseLite.FRACTAL_FBM
	_wet.fractal_octaves = 2
	_lobe.seed = seed_value + 7070707
	_lobe.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	_lobe.frequency = 1.0
	_lobe.fractal_type = FastNoiseLite.FRACTAL_FBM
	_lobe.fractal_octaves = 2
	_lobe.fractal_lacunarity = 2.0
	_lobe.fractal_gain = 0.3


# --- Lookup (hot path) ----------------------------------------------------------------------------

## The lakes and river pieces near a cell: [key, blobs, segments, none of them].
func _block(key: int, x: int, y: int) -> Array:
	_lock.lock()
	var v: Variant = _blocks.get(key)
	if v == null:
		var d := _build_block(x >> 7, y >> 7)
		v = [key, d["blobs"], d["segs"], d["blobs"].is_empty() and (d["segs"] as PackedFloat32Array).is_empty()]
		if _blocks.size() > BLOCKS_MAX:
			_blocks.clear()
		_blocks[key] = v
	_lock.unlock()
	return v


## Signed depth into big water at a cell: > 0 is lake or river (tiles in from the shore), <= 0 is
## outside (the nearer the shore, the closer to 0), NONE when no water is near. `h` is the cell's
## height noise (-1..1), which roughens the shore.
func depth(x: int, y: int, h: float) -> float:
	var g := _g()
	if g != null and g.continent != null and g.is_ocean(Vector2i(x, y)):
		return 0.0
	var key := (y >> 7) * 65536 + (x >> 7)
	var main := OS.get_thread_caller_id() == _main
	var blk: Array = _last if main else []  # (the block of the last call: neighbouring cells are asked one after another; never changed once made)
	if blk.is_empty() or blk[0] != key:
		blk = _block(key, x, y)
		if main:
			_last = blk
	if blk[3]:
		return NONE
	var blobs: Array = blk[1]
	var segs: PackedFloat32Array = blk[2]
	var best := NONE
	var fx := float(x)
	var fy := float(y)
	for lk: PackedFloat32Array in blobs:
		var dx := fx - lk[0]
		var dy := fy - lk[1]
		var e := lk[2]  # max radius
		if dx * dx + dy * dy > e * e:
			continue
		var c := cos(lk[3])
		var s := sin(lk[3])
		var u := (dx * c + dy * s) / lk[4]
		var v2 := (-dx * s + dy * c) / lk[5] + lk[15] * u * u
		var th := atan2(v2, u)
		var edge := 1.0 + lk[6] * cos(2.0 * th + lk[7]) + lk[8] * cos(3.0 * th + lk[9]) + lk[10] * cos(4.0 * th + lk[11]) + lk[12] * cos(5.0 * th + lk[13]) + lk[17] * _lobe.get_noise_2d(fx * lk[16] + lk[18], fy * lk[16] + lk[19])
		var d := (edge - sqrt(u * u + v2 * v2)) * lk[14] + h * 5.0
		if d > best:
			best = d
	var n := segs.size()
	var i := 0
	while i < n:
		var ax := segs[i]
		var ay := segs[i + 1]
		var abx := segs[i + 2] - ax
		var aby := segs[i + 3] - ay
		var apx := fx - ax
		var apy := fy - ay
		var l2 := abx * abx + aby * aby
		var t := clampf((apx * abx + apy * aby) / l2, 0.0, 1.0) if l2 > 0.0 else 0.0
		var px := apx - abx * t
		var py := apy - aby * t
		var dist2 := px * px + py * py
		var half := lerpf(segs[i + 4], segs[i + 5], t) * 0.5
		if dist2 < (half + 12.0) * (half + 12.0):
			var dd := half - sqrt(dist2) + h * 2.0
			if dd > best:
				best = dd
		i += 6
	return best


## Is the cell in a lake (not a river)? For roads, which go round lakes and may cross rivers.
func in_lake(x: int, y: int) -> bool:
	var g := _g()
	if g != null and g.continent != null and g.is_ocean(Vector2i(x, y)):
		return false
	var key := (y >> 7) * 65536 + (x >> 7)
	var main := OS.get_thread_caller_id() == _main
	var blk: Array = _last if main else []
	if blk.is_empty() or blk[0] != key:
		blk = _block(key, x, y)
		if main:
			_last = blk
	if blk.is_empty() or blk[3]:
		return false
	var fx := float(x)
	var fy := float(y)
	for lk: PackedFloat32Array in blk[1]:
		var dx := fx - lk[0]
		var dy := fy - lk[1]
		var e := lk[2]
		if dx * dx + dy * dy > e * e:
			continue
		var c := cos(lk[3])
		var s := sin(lk[3])
		var u := (dx * c + dy * s) / lk[4]
		var v2 := (-dx * s + dy * c) / lk[5] + lk[15] * u * u
		var th := atan2(v2, u)
		var edge := 1.0 + lk[6] * cos(2.0 * th + lk[7]) + lk[8] * cos(3.0 * th + lk[9]) + lk[10] * cos(4.0 * th + lk[11]) + lk[12] * cos(5.0 * th + lk[13]) + lk[17] * _lobe.get_noise_2d(fx * lk[16] + lk[18], fy * lk[16] + lk[19])
		if edge > sqrt(u * u + v2 * v2) - 3.0 / lk[14]:  # (a little beyond the shore: the sand line is a lake's too)
			return true
	return false


# --- Hashing --------------------------------------------------------------------------------------

func _rand(i: int, j: int, salt: int) -> float:
	var hh := (_seed * 73856093) ^ (i * 19349663) ^ (j * 83492791) ^ (salt * 40503 + 7919)
	hh = ((hh >> 13) ^ hh) & 0xffffffff
	hh = (hh * 1274126177) & 0xffffffff
	hh = ((hh >> 16) ^ hh) & 0xffffffff
	hh = (hh * 2654435761) & 0xffffffff
	return float(hh % 1000003) / 1000003.0


static func _key(i: int, j: int) -> int:
	return (j + 32768) * 65536 + (i + 32768)


# --- Lakes ----------------------------------------------------------------------------------------

## The kept lakes of lattice cell (i, j) (cached; call with the lock held).
func lakes_of(i: int, j: int) -> Array:
	var k := _key(i, j)
	var v: Variant = _lakes.get(k)
	if v != null:
		return v
	var out: Array = []
	var mine: Array = _candidates(i, j)
	if not mine.is_empty():
		# of two lakes that would overlap, the lower priority goes (neighbours up to 4 cells away: a big lake is ~1000 across)
		var near: Array = []
		for dj in range(-3, 4):
			for di in range(-3, 4):
				near.append_array(_candidates(i + di, j + dj))
		for a: Dictionary in mine:
			var ok := true
			for b: Dictionary in near:
				if int(b["id"]) == int(a["id"]):
					continue
				if float(b["prio"]) > float(a["prio"]) and (a["c"] as Vector2).distance_to(b["c"]) < float(a["ext"]) + float(b["ext"]) + _gap:
					ok = false
					break
			if ok:
				out.append(a)
	_lakes[k] = out
	return out


func _wetness(c: Vector2) -> float:
	return smoothstep(_wet_from, _wet_to, _wet.get_noise_2d(c.x, c.y))


## Candidate lakes of cell (i, j) that are on dry enough ground (cached).
func _candidates(i: int, j: int) -> Array:
	var k := _key(i, j)
	var v: Variant = _cand.get(k)
	if v != null:
		return v
	var out: Array = []
	var g := _g()
	if g != null and g.continent != null:
		var cell_mid := Vector2i(i * _cell + _cell / 2, j * _cell + _cell / 2)
		if not g.continent.bounds.grow(_cell).has_point(cell_mid):
			_cand[k] = out
			return out
	var wet := _wetness(Vector2((i + 0.5) * _cell, (j + 0.5) * _cell))
	for slot in _slots:
		var salt := 100 + slot * 100
		if _rand(i, j, salt) >= _p_max * wet:
			continue
		for attempt in _tries:
			var s := salt + 10 + attempt * 10
			var c := Vector2((i + _rand(i, j, s)) * _cell, (j + _rand(i, j, s + 1)) * _cell)
			if g != null and g.continent != null and g.continent.mainland_sdf(c.x, c.y) < 45.0:
				continue
			var lake := _shape(i, j, s + 2, c, slot)
			if lake.is_empty():
				continue
			var origin_clear := 210.0 if (g != null and g.continent != null) else _origin_clear
			if c.length() < float(lake["ext"]) + origin_clear:
				continue
			if g != null and g.continent != null:
				var coast_ok := true
				for b: PackedFloat32Array in lake["blobs"]:
					if g.continent.mainland_sdf(b[0], b[1]) < b[2] + 24.0:
						coast_ok = false
						break
				if not coast_ok:
					continue
				var city_ok := true
				for mc: Dictionary in g.continent.major_cities:
					if c.distance_to(Vector2(mc["cell"] as Vector2i)) < float(lake["ext"]) + 150.0:
						city_ok = false
						break
				if not city_ok:
					continue
			if g.biome_at(Vector2i(c)) == WorldGenerator.Biome.DESERT and _rand(i, j, s + 90) >= _desert_mult:
				continue
			if _touches_rock(lake):
				continue
			out.append(lake)
			break
	_cand[k] = out
	return out


## A lake of a random size class at `c`: blobs (ellipses with harmonics) round the main one.
func _shape(i: int, j: int, s: int, c: Vector2, slot: int) -> Dictionary:
	var pick := _rand(i, j, s)
	var cls: Dictionary = {}
	var acc := 0.0
	for k: Dictionary in _classes:
		acc += float(k["share"])
		if pick < acc:
			cls = k
			break
	if cls.is_empty():
		cls = _classes[_classes.size() - 1]
	var rr: Array = cls["radius"]
	var ar: Array = cls["aspect"]
	var blobs: Array = []
	var r := lerpf(float(rr[0]), float(rr[1]), _rand(i, j, s + 1))
	var aspect := lerpf(float(ar[0]), float(ar[1]), _rand(i, j, s + 2))
	var rot := _rand(i, j, s + 3) * PI
	var bend := 0.0
	if cls.has("bend"):
		bend = (_rand(i, j, s + 4) * 2.0 - 1.0) * float(cls["bend"])
	blobs.append(_blob(i, j, s + 10, c, r, aspect, rot, bend))
	var nb := int(cls.get("blobs", 1))
	var extra := nb - 1 + (1 if _rand(i, j, s + 5) < float(cls.get("extra_chance", 0.0)) else 0)
	for q in extra:
		var ang := _rand(i, j, s + 20 + q) * TAU
		var off := Vector2.from_angle(ang) * r * lerpf(0.6, 1.0, _rand(i, j, s + 30 + q))
		var r2 := r * lerpf(0.4, 0.75, _rand(i, j, s + 40 + q))
		blobs.append(_blob(i, j, s + 50 + q * 12, c + off, r2, lerpf(0.55, 1.0, _rand(i, j, s + 45 + q)), _rand(i, j, s + 46 + q) * PI, 0.0))
	var ext := 0.0
	for b: PackedFloat32Array in blobs:
		ext = maxf(ext, Vector2(b[0] - c.x, b[1] - c.y).length() + b[2])
	return {"c": c, "ext": ext, "blobs": blobs, "prio": _rand(i, j, s + 6), "rank": _rand(i, j, s + 7), "id": _key(i, j) * 8 + slot, "span": 2.0 * ext, "cls": String(cls.get("name", ""))}


func _blob(i: int, j: int, s: int, c: Vector2, r: float, aspect: float, rot: float, bend: float) -> PackedFloat32Array:
	var amps: Array[float] = []
	var sum := 0.0
	for q in 4:
		amps.append(float(_harm[q]) * (0.35 + 0.65 * _rand(i, j, s + q)))
		sum += amps[q]
	var lobe := lerpf(_lobe_amp[0], _lobe_amp[1], _rand(i, j, s + 8))
	var ext := r * (1.0 + sum + lobe * 1.1) + r * aspect * absf(bend) * 1.1
	return PackedFloat32Array([c.x, c.y, ext, rot, r, r * aspect,
		amps[0], _rand(i, j, s + 4) * TAU, amps[1], _rand(i, j, s + 5) * TAU, amps[2], _rand(i, j, s + 6) * TAU, amps[3], _rand(i, j, s + 7) * TAU,
		r * (0.5 + 0.5 * aspect), bend,
		1.0 / (r * _lobe_scale), lobe, _rand(i, j, s + 9) * 1000.0, _rand(i, j, s + 10) * 1000.0])


func _touches_rock(lake: Dictionary) -> bool:
	var m := _g().mountains
	var c: Vector2 = lake["c"]
	for b: PackedFloat32Array in lake["blobs"]:
		var bc := Vector2(b[0], b[1])
		var radius := b[2] + _rock_margin
		if m.near_range(Vector2i(bc)):  # (near_range includes the rock itself)
			return true
		for f in [0.5, 0.85, 1.0]:
			for a in 16:
				if m.near_range(Vector2i(bc + Vector2.from_angle(TAU * a / 16.0 + f) * radius * f)):
					return true
	return false


# --- Rivers ---------------------------------------------------------------------------------------

## The rivers of a lake: [main (to a lower-ranked lake or a swamp, maybe empty), then tributaries], each a flat array of
## (x, y, width) points. A tributary runs from a spring in the land and ends exactly on a vertex of the main river or of an
## earlier tributary (so the rivers branch like the veins of a leaf; the first of them ends in the lake itself if there is
## no main river). More of them in wet country (call with the lock held).
func rivers_of(lake: Dictionary) -> Array:
	var id := int(lake["id"])
	var v: Variant = _rivers.get(id)
	if v != null:
		return v
	var box := Rect2(lake["c"], Vector2.ZERO)
	var out: Array = [_make_main_river(lake)]
	_add_tributaries(lake, out)
	for p: PackedFloat32Array in out:
		for q in p.size() / 3:
			box = box.expand(Vector2(p[q * 3], p[q * 3 + 1]))
	_rivers[id] = out
	_river_boxes[id] = box.grow(20.0)
	return out


func _nearby_lakes(lake: Dictionary, cells: int) -> Array:
	var ci := floori((lake["c"] as Vector2).x / _cell)
	var cj := floori((lake["c"] as Vector2).y / _cell)
	var out: Array = []
	for dj in range(-cells, cells + 1):
		for di in range(-cells, cells + 1):
			for b: Dictionary in lakes_of(ci + di, cj + dj):
				if int(b["id"]) != int(lake["id"]):
					out.append(b)
	return out


func _make_main_river(a: Dictionary) -> PackedFloat32Array:
	var ac: Vector2 = a["c"]
	var others := _nearby_lakes(a, _river_cells + 1)
	var cands: Array = []
	for b: Dictionary in others:
		if (float(b["rank"]) < float(a["rank"]) or (float(b["rank"]) == float(a["rank"]) and int(b["id"]) < int(a["id"]))) and ac.distance_to(b["c"]) < float(_river_cells) * _cell + 600.0:
			cands.append(b)
	cands.sort_custom(func(p: Dictionary, q: Dictionary) -> bool: return ac.distance_squared_to(p["c"]) < ac.distance_squared_to(q["c"]))
	var tries := 0
	for b: Dictionary in cands:
		if tries >= _river_tries:
			break
		tries += 1
		var pts := _poly(ac, b["c"], int(a["id"]), 0, false)
		if _river_ok(pts, a, b, others):
			return pts
	# A root of its tree (or by chance any lake) reaches towards a swamp (or tapers to nearest coastline on a finite continent).
	var ai := int(a["id"])
	var g := _g()
	if cands.is_empty() or _rand(ai % 65536, ai / 65536, 4) < _swamp_chance:
		var hits: Array = []
		for q in 16:
			var dir := Vector2.from_angle(TAU * (q + _rand(ai % 65536, ai / 65536, 5)) / 16.0)
			var d := float(a["ext"]) + 40.0
			while d < _swamp_reach:
				var p := ac + dir * d
				if g.continent != null and g.continent.mainland_sdf(p.x, p.y) < 20.0:
					break
				if g.biome_at(Vector2i(p)) == WorldGenerator.Biome.SWAMP:
					hits.append([d, p + dir * 30.0])
					break
				d += 60.0
		hits.sort_custom(func(p: Array, q: Array) -> bool: return float(p[0]) < float(q[0]))
		var n := 0
		for h: Array in hits:
			if n >= 3:
				break
			n += 1
			var pts := _poly(ac, h[1], ai, 1, true)
			if _river_ok(pts, a, {}, others):
				return pts
	# On a finite continent, allow root rivers that cannot find a Swamp target to taper/empty cleanly toward the nearest coastline (estuary).
	if cands.is_empty() and g != null and g.continent != null:
		var coast_hits: Array = []
		var max_estuary := minf(_swamp_reach, float(g.continent.world_size) * 0.65)
		for q in 24:
			var dir := Vector2.from_angle(TAU * (q + _rand(ai % 65536, ai / 65536, 9)) / 24.0)
			var d := float(a["ext"]) + 28.0
			while d < max_estuary:
				var p := ac + dir * d
				if g.continent.mainland_sdf(p.x, p.y) <= 0.0:
					coast_hits.append([d, p + dir * 6.0])
					break
				d += 28.0
		coast_hits.sort_custom(func(p: Array, q: Array) -> bool: return float(p[0]) < float(q[0]))
		var tried_est := 0
		for ch: Array in coast_hits:
			if tried_est >= 4:
				break
			tried_est += 1
			var pts_est := _poly(ac, ch[1], ai, 1, true)
			if _river_ok(pts_est, a, {}, others, false, true):
				return pts_est
	return PackedFloat32Array()


## Tributaries of a lake: each starts at a spring and ends on a vertex of a river already there (or in the lake).
func _add_tributaries(a: Dictionary, out: Array) -> void:
	var ai := int(a["id"])
	var ri := ai % 65536
	var rj := ai / 65536
	var ac: Vector2 = a["c"]
	var wet := _wetness(ac)
	var want := mini(_trib_max, int(wet * float(_trib_max + 1) * 0.9 + _rand(ri, rj, 60)))
	if want <= 0:
		return
	var others := _nearby_lakes(a, 3)
	for q in want:
		var done := false
		for t in 3:
			var sv := 61 + q * 11 + t * 3
			# where it joins: a vertex of a river of this lake (the lake's centre when it has none)
			var hosts: Array = []
			for r: PackedFloat32Array in out:
				if r.size() >= 12:
					hosts.append(r)
			var join: Vector2
			var join_w := _w_min
			if hosts.is_empty():
				join = ac
				join_w = _w_max
			else:
				var host: PackedFloat32Array = hosts[int(_rand(ri, rj, sv) * hosts.size()) % hosts.size()]
				var m := host.size() / 3
				var k := clampi(int(lerpf(0.15, 0.85, _rand(ri, rj, sv + 1)) * (m - 1)), 1, m - 2)
				join = Vector2(host[k * 3], host[k * 3 + 1])
				join_w = host[k * 3 + 2]
			var ang := _rand(ri, rj, sv + 2) * TAU
			var ln := lerpf(float(_spring_len[0]), float(_spring_len[1]), _rand(ri, rj, sv + 3))
			var src := join + Vector2.from_angle(ang) * ln
			var pts := _poly(src, join, ai, 2 + q * 3 + t, false)  # (flows from the spring into the river)
			# narrow at the spring, about half the host's width where it joins
			var n := pts.size() / 3
			for k in n:
				pts[k * 3 + 2] = clampf(lerpf(_w_min * 0.6, maxf(4.0, join_w * 0.6), smoothstep(0.0, 0.6, float(k) / (n - 1))), 3.6, _w_max)
			if _river_ok(pts, a, {}, others, true):
				out.append(pts)
				done = true
				break
		if not done:
			continue


## A winding line from `a` to `b` (x, y, width per point).
func _poly(a: Vector2, b: Vector2, id: int, variant: int, taper: bool) -> PackedFloat32Array:
	var ln := a.distance_to(b)
	var n := maxi(3, int(ln / _step))
	var dir := (b - a) / maxf(1.0, ln)
	var perp := Vector2(-dir.y, dir.x)
	var ri := id % 65536
	var rj := id / 65536
	var sv := 40 + variant * 7
	var amp := minf(ln * 0.13, 190.0) * (0.55 + 0.45 * _rand(ri, rj, sv))
	var f1 := maxf(1.0, roundf(ln / 650.0))
	var p1 := _rand(ri, rj, sv + 1) * TAU
	var p2 := _rand(ri, rj, sv + 2) * TAU
	var p3 := _rand(ri, rj, sv + 3) * TAU
	var wb := lerpf(_w_min + 1.0, _w_max - 2.0, _rand(ri, rj, sv + 4))
	var out := PackedFloat32Array()
	for k in n + 1:
		var t := float(k) / n
		var env := pow(sin(PI * t), 0.8)
		var off := amp * env * (0.65 * sin(TAU * f1 * t + p1) + 0.35 * sin(TAU * f1 * 2.3 * t + p2))
		var p := a.lerp(b, t) + perp * off
		var w := clampf(wb * (1.0 + 0.2 * sin(TAU * t * ln / 320.0 + p3)), _w_min, _w_max)
		if taper and t > 0.8:
			w = lerpf(w, _w_min, (t - 0.8) / 0.2)
		out.append(p.x)
		out.append(p.y)
		out.append(w)
	return out


func _inside_lake(p: Vector2, lake: Dictionary, shrink: float) -> bool:
	if p.distance_to(lake["c"]) > float(lake["ext"]):
		return false
	for b: PackedFloat32Array in lake["blobs"]:
		if p.distance_to(Vector2(b[0], b[1])) < b[5] * shrink:
			return true
	return false


## A river may not reach a mountain or its margin, pass the home city or pass through a lake that is not its own ends.
func _river_ok(pts: PackedFloat32Array, a: Dictionary, b: Dictionary, others: Array, _free_start: bool = false, allow_estuary: bool = false) -> bool:
	var g := _g()
	var m := g.mountains
	var n := pts.size() / 3
	# (the other lakes and the two ends as flat arrays: this loop runs over every point of every try)
	var oc := PackedFloat64Array()  # x, y, (ext + 20)^2 of each lake the river must keep out of
	var bid := int(b["id"]) if not b.is_empty() else -1
	for o: Dictionary in others:
		if not b.is_empty() and int(o["id"]) == bid:
			continue
		var c: Vector2 = o["c"]
		var r := float(o["ext"]) + 20.0
		oc.append(c.x)
		oc.append(c.y)
		oc.append(r * r)
	var no := oc.size()
	var ends: Array = [a]
	if not b.is_empty():
		ends.append(b)
	var origin_r2 := (210.0 if g.continent != null else _origin_clear) * 0.5
	for k in n:
		var px := pts[k * 3]
		var py := pts[k * 3 + 1]
		var p := Vector2(px, py)
		if p.length() < origin_r2:
			return false
		if g.continent != null:
			for mc: Dictionary in g.continent.major_cities:
				if p.distance_to(Vector2(mc["cell"] as Vector2i)) < 130.0:
					return false
			if not (allow_estuary and k >= n - 3) and g.continent.mainland_sdf(px, py) < 10.0:
				return false
		var in_end := false
		for e: Dictionary in ends:
			if _inside_lake(p, e, 0.8):
				in_end = true
				break
		if in_end:
			continue
		var i := 0
		while i < no:
			var dx := px - oc[i]
			var dy := py - oc[i + 1]
			if dx * dx + dy * dy < oc[i + 2]:
				return false
			i += 3
		if m.near_range(Vector2i(p), 40.0):
			return false
		if k + 1 < n:
			var q := Vector2(pts[k * 3 + 3], pts[k * 3 + 4])
			var side := (q - p).orthogonal().normalized() * 16.0
			if m.near_range(Vector2i(p + side), 0.0) or m.near_range(Vector2i(p - side), 0.0):
				return false
	return true


# --- Blocks ---------------------------------------------------------------------------------------

## The lake blobs and river segments that can reach a 128-tile block (call with the lock held).
func _build_block(bx: int, by: int) -> Dictionary:
	var rect := Rect2(bx * BLOCK - 40, by * BLOCK - 40, BLOCK + 80, BLOCK + 80)
	var ci := floori(float(bx * BLOCK + BLOCK / 2) / _cell)
	var cj := floori(float(by * BLOCK + BLOCK / 2) / _cell)
	var blobs: Array = []
	var segs := PackedFloat32Array()
	var reach := _river_cells + 3
	for dj in range(-reach, reach + 1):
		for di in range(-reach, reach + 1):
			for lk: Dictionary in lakes_of(ci + di, cj + dj):
				var c: Vector2 = lk["c"]
				if rect.grow(float(lk["ext"])).has_point(c):
					for b: PackedFloat32Array in lk["blobs"]:
						if rect.grow(b[2]).has_point(Vector2(b[0], b[1])):
							blobs.append(b)
				var rv := rivers_of(lk)
				if not rect.intersects(_river_boxes[int(lk["id"])]):
					continue
				for pts: PackedFloat32Array in rv:
					var n := pts.size() / 3
					for k in range(n - 1):
						var ax := pts[k * 3]
						var ay := pts[k * 3 + 1]
						var bx2 := pts[k * 3 + 3]
						var by2 := pts[k * 3 + 4]
						var sr := Rect2(minf(ax, bx2) - 8.0, minf(ay, by2) - 8.0, absf(bx2 - ax) + 16.0, absf(by2 - ay) + 16.0)
						if rect.intersects(sr):
							segs.append_array(PackedFloat32Array([ax, ay, bx2, by2, pts[k * 3 + 2], pts[k * 3 + 5]]))
	return {"blobs": blobs, "segs": segs}


## Everything for tests and pictures: every lake in a rectangle, with its rivers ("river" = the main one).
func lakes_in(rect: Rect2) -> Array:
	var out: Array = []
	_lock.lock()
	for j in range(floori(rect.position.y / _cell) - 1, floori(rect.end.y / _cell) + 2):
		for i in range(floori(rect.position.x / _cell) - 1, floori(rect.end.x / _cell) + 2):
			for lk: Dictionary in lakes_of(i, j):
				if rect.has_point(lk["c"]):
					var d := lk.duplicate()
					var rv := rivers_of(lk)
					d["rivers"] = rv
					d["river"] = rv[0]
					out.append(d)
	_lock.unlock()
	return out


func _g() -> WorldGenerator:
	return _gen_ref.get_ref() as WorldGenerator
