class_name WaterSystem
extends RefCounted
## Big lakes and the rivers between them (biome scale 3, new worlds only; tuned in
## data/world_gen.json "water_v2").
##
## The world is a lattice of `cell` tiles; each lattice cell may hold one lake (jittered position,
## 300-600 tiles across, an ellipse bent by a few low harmonics, so no two look alike). Lakes are
## rejected where they would touch mountain rock, a range's margin or the home city. Each lake
## has at most one river to a lake of LOWER rank nearby (rank = a hash of its lattice cell), so
## the lakes and rivers form a forest: no loops, nothing is walled in, and every river system is
## finite (it ends in a lake, or, for the lakes at a tree's root, in a swamp). Rivers wind (two
## sine waves across the straight line), are 4-10 tiles wide, and are WATER (deep: crossable only
## by a bridge or a road). Everything is a pure function of the seed, built per lattice cell and
## per 128-tile block on first use (order independent), cached under a mutex (the generator is read
## from worker threads).

const NONE := -1.0e9

var _gen: WorldGenerator
var _seed: int
var _lock := Mutex.new()

var _cell := 1100
var _jitter := 170.0
var _chance := 0.8
var _desert_chance := 0.6
var _r_min := 150.0
var _r_max := 300.0
var _aspect_min := 0.65
var _harm: Array = [0.10, 0.08, 0.06, 0.05]
var _tries := 5
var _origin_clear := 400.0
var _rock_margin := 40.0
var _river_range := 2
var _river_tries := 3
var _w_min := 4.0
var _w_max := 10.0
var _swamp_chance := 0.3
var _swamp_reach := 1500.0
var _step := 40.0
var _bank := 3.0

var _lakes: Dictionary = {}   # cell key -> lake Dictionary ({} = none)
var _rivers: Dictionary = {}  # cell key -> PackedFloat32Array of x, y, width points ([] = none)
var _river_boxes: Dictionary = {}  # cell key -> bounding Rect2 of its river
var _blocks: Dictionary = {}  # block key -> [key, lakes, segs, empty]
var _last: Array = []
const BLOCK := 128
const BLOCKS_MAX := 6000


func _init(gen: WorldGenerator, seed_value: int, cfg: Dictionary) -> void:
	_gen = gen
	_seed = seed_value
	_cell = int(cfg.get("cell", _cell))
	_jitter = GameData.num(cfg, "jitter", _jitter)
	_chance = GameData.num(cfg, "chance", _chance)
	_desert_chance = GameData.num(cfg, "desert_chance", _desert_chance)
	var rr: Array = cfg.get("radius", [_r_min, _r_max])
	_r_min = float(rr[0])
	_r_max = float(rr[1])
	_aspect_min = GameData.num(cfg, "aspect_min", _aspect_min)
	_harm = cfg.get("harmonics", _harm)
	_tries = int(cfg.get("tries", _tries))
	_origin_clear = GameData.num(cfg, "origin_clear", _origin_clear)
	_rock_margin = GameData.num(cfg, "rock_margin", _rock_margin)
	_river_range = int(cfg.get("river_range", _river_range))
	_river_tries = int(cfg.get("river_tries", _river_tries))
	var rw: Array = cfg.get("river_width", [_w_min, _w_max])
	_w_min = float(rw[0])
	_w_max = float(rw[1])
	_swamp_chance = GameData.num(cfg, "swamp_chance", _swamp_chance)
	_swamp_reach = GameData.num(cfg, "swamp_reach", _swamp_reach)
	_step = GameData.num(cfg, "river_step", _step)
	_bank = GameData.num(cfg, "bank", _bank)


# --- Lookup (hot path) ----------------------------------------------------------------------------

## Signed depth into big water at a cell: > 0 is lake or river (tiles in from the shore), <= 0 is
## outside (the nearer the shore, the closer to 0), NONE when no water is near. `h` is the cell's
## height noise (-1..1), which roughens the shore.
func depth(x: int, y: int, h: float) -> float:
	var key := (y >> 7) * 65536 + (x >> 7)
	var blk: Array = _last  # (the block of the last call: neighbouring cells are asked one after another; the array is never changed once made)
	if blk.is_empty() or blk[0] != key:
		_lock.lock()
		var v: Variant = _blocks.get(key)
		if v == null:
			var d := _build_block(x >> 7, y >> 7)
			v = [key, d["lakes"], d["segs"], d["lakes"].is_empty() and (d["segs"] as PackedFloat32Array).is_empty()]
			if _blocks.size() > BLOCKS_MAX:
				_blocks.clear()
			_blocks[key] = v
		_lock.unlock()
		blk = v
		_last = blk
	if blk[3]:
		return NONE
	var lakes: Array = blk[1]
	var segs: PackedFloat32Array = blk[2]
	var best := NONE
	var fx := float(x)
	var fy := float(y)
	for lk: PackedFloat32Array in lakes:
		var dx := fx - lk[0]
		var dy := fy - lk[1]
		var e := lk[2]  # max radius
		if dx * dx + dy * dy > e * e:
			continue
		var c := cos(lk[3])
		var s := sin(lk[3])
		var u := (dx * c + dy * s) / lk[4]
		var v := (-dx * s + dy * c) / lk[5]
		var th := atan2(v, u)
		var edge := 1.0 + lk[6] * cos(2.0 * th + lk[7]) + lk[8] * cos(3.0 * th + lk[9]) + lk[10] * cos(4.0 * th + lk[11]) + lk[12] * cos(5.0 * th + lk[13])
		var d := (edge - sqrt(u * u + v * v)) * lk[14] + h * 7.0
		if d > best:
			best = d
	var n := segs.size()
	var i := 0
	while i < n:
		var ax := segs[i]
		var ay := segs[i + 1]
		var bx := segs[i + 2]
		var by := segs[i + 3]
		var abx := bx - ax
		var aby := by - ay
		var apx := fx - ax
		var apy := fy - ay
		var l2 := abx * abx + aby * aby
		var t := clampf((apx * abx + apy * aby) / l2, 0.0, 1.0) if l2 > 0.0 else 0.0
		var px := apx - abx * t
		var py := apy - aby * t
		var dist2 := px * px + py * py
		var half := lerpf(segs[i + 4], segs[i + 5], t) * 0.5
		if dist2 < (half + 12.0) * (half + 12.0):
			var dd := half - sqrt(dist2) + h * 1.5
			if dd > best:
				best = dd
		i += 6
	return best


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

## The lake of lattice cell (i, j), or {} (cached; call with the lock held).
func lake_of(i: int, j: int) -> Dictionary:
	var k := _key(i, j)
	var v: Variant = _lakes.get(k)
	if v != null:
		return v
	var lake := _make_lake(i, j)
	_lakes[k] = lake
	return lake


func _make_lake(i: int, j: int) -> Dictionary:
	if _rand(i, j, 1) >= _chance:
		return {}
	for attempt in _tries:
		var salt := 10 + attempt * 20
		var c := Vector2((i + 0.5 + (_rand(i, j, salt) - 0.5) * 2.0 * _jitter / _cell) * _cell, (j + 0.5 + (_rand(i, j, salt + 1) - 0.5) * 2.0 * _jitter / _cell) * _cell)
		var r := lerpf(_r_min, _r_max, _rand(i, j, salt + 2))
		var aspect := lerpf(_aspect_min, 1.0, _rand(i, j, salt + 3))
		var rot := _rand(i, j, salt + 4) * PI
		var amps: Array[float] = []
		var sum := 0.0
		for q in 4:
			amps.append(float(_harm[q]) * (0.35 + 0.65 * _rand(i, j, salt + 5 + q)))
			sum += amps[q]
		var ext := r * (1.0 + sum)
		if c.length() < ext + _origin_clear:
			continue
		if _gen.biome_at(Vector2i(c)) == WorldGenerator.Biome.DESERT and _rand(i, j, salt + 15) >= _desert_chance / _chance:
			continue
		if _touches_rock(c, ext + _rock_margin):
			continue
		var lk := PackedFloat32Array([c.x, c.y, ext, rot, r, r * aspect,
			amps[0], _rand(i, j, salt + 9) * TAU, amps[1], _rand(i, j, salt + 10) * TAU, amps[2], _rand(i, j, salt + 11) * TAU, amps[3], _rand(i, j, salt + 12) * TAU,
			r * (0.5 + 0.5 * aspect)])
		return {"c": c, "ext": ext, "data": lk, "rank": _rand(i, j, 3), "i": i, "j": j, "id": _key(i, j)}
	return {}


func _touches_rock(c: Vector2, radius: float) -> bool:
	var m := _gen.mountains
	if m.near_range(Vector2i(c)):  # (near_range includes the rock itself)
		return true
	for f in [0.5, 0.85, 1.0]:
		for a in 20:
			if m.near_range(Vector2i(c + Vector2.from_angle(TAU * a / 20.0 + f) * radius * f)):
				return true
	return false


# --- Rivers ---------------------------------------------------------------------------------------

## The river of lake (i, j) as a flat array of (x, y, width) points, or [] (call with the lock held).
func river_of(i: int, j: int) -> PackedFloat32Array:
	var k := _key(i, j)
	var v: Variant = _rivers.get(k)
	if v != null:
		return v
	var pts := _make_river(i, j)
	_rivers[k] = pts
	var n := pts.size() / 3
	if n > 0:
		var box := Rect2(pts[0], pts[1], 0, 0)
		for q in n:
			box = box.expand(Vector2(pts[q * 3], pts[q * 3 + 1]))
		_river_boxes[k] = box.grow(12.0)
	return pts


func _make_river(i: int, j: int) -> PackedFloat32Array:
	var a := lake_of(i, j)
	if a.is_empty():
		return PackedFloat32Array()
	var ac: Vector2 = a["c"]
	var cands: Array = []
	var others: Array = []  # all lakes round here (a river must not pass through one)
	for dj in range(-_river_range, _river_range + 1):
		for di in range(-_river_range, _river_range + 1):
			if di == 0 and dj == 0:
				continue
			var b := lake_of(i + di, j + dj)
			if b.is_empty():
				continue
			others.append(b)
			if float(b["rank"]) < float(a["rank"]) or (float(b["rank"]) == float(a["rank"]) and int(b["id"]) < int(a["id"])):
				cands.append(b)
	cands.sort_custom(func(p: Dictionary, q: Dictionary) -> bool: return ac.distance_squared_to(p["c"]) < ac.distance_squared_to(q["c"]))
	var tries := 0
	for b: Dictionary in cands:
		if tries >= _river_tries:
			break
		tries += 1
		var pts := _poly(ac, b["c"], int(a["id"]), false)
		if _river_ok(pts, a, b, others):
			return pts
	# A root of its tree (or by chance any lake) reaches towards a swamp.
	if cands.is_empty() or _rand(i, j, 4) < _swamp_chance:
		var hits: Array = []
		for q in 16:
			var dir := Vector2.from_angle(TAU * (q + _rand(i, j, 5)) / 16.0)
			var d := float(a["ext"]) + 40.0
			while d < _swamp_reach:
				var p := ac + dir * d
				if _gen.biome_at(Vector2i(p)) == WorldGenerator.Biome.SWAMP:
					hits.append([d, p + dir * 30.0])
					break
				d += 60.0
		hits.sort_custom(func(p: Array, q: Array) -> bool: return float(p[0]) < float(q[0]))
		var n := 0
		for h: Array in hits:
			if n >= 3:
				break
			n += 1
			var pts := _poly(ac, h[1], int(a["id"]), true)
			if _river_ok(pts, a, {}, others):
				return pts
	return PackedFloat32Array()


## A winding line from `a` to `b` (x, y, width per point).
func _poly(a: Vector2, b: Vector2, id: int, taper: bool) -> PackedFloat32Array:
	var ln := a.distance_to(b)
	var n := maxi(3, int(ln / _step))
	var dir := (b - a) / maxf(1.0, ln)
	var perp := Vector2(-dir.y, dir.x)
	var ri := id % 65536
	var rj := id / 65536
	var amp := minf(ln * 0.12, 160.0) * (0.55 + 0.45 * _rand(ri, rj, 40))
	var f1 := maxf(1.0, roundf(ln / 700.0))
	var p1 := _rand(ri, rj, 41) * TAU
	var p2 := _rand(ri, rj, 42) * TAU
	var p3 := _rand(ri, rj, 43) * TAU
	var wb := lerpf(_w_min + 0.8, _w_max - 1.2, _rand(ri, rj, 44))
	var out := PackedFloat32Array()
	for k in n + 1:
		var t := float(k) / n
		var env := pow(sin(PI * t), 0.8)
		var off := amp * env * (0.65 * sin(TAU * f1 * t + p1) + 0.35 * sin(TAU * f1 * 2.3 * t + p2))
		var p := a.lerp(b, t) + perp * off
		var w := clampf(wb * (1.0 + 0.18 * sin(TAU * t * ln / 320.0 + p3)), _w_min, _w_max)
		if taper and t > 0.8:
			w = lerpf(w, _w_min, (t - 0.8) / 0.2)
		out.append(p.x)
		out.append(p.y)
		out.append(w)
	return out


## A river may not reach a mountain or its margin, pass the home city or pass through a lake that is not its own ends.
func _river_ok(pts: PackedFloat32Array, a: Dictionary, b: Dictionary, others: Array) -> bool:
	var m := _gen.mountains
	var ac: Vector2 = a["c"]
	var n := pts.size() / 3
	for k in n:
		var p := Vector2(pts[k * 3], pts[k * 3 + 1])
		if p.length() < _origin_clear * 0.5:
			return false
		var inside_a := p.distance_to(ac) < float(a["ext"]) * 0.9
		var inside_b := not b.is_empty() and p.distance_to(b["c"]) < float(b["ext"]) * 0.9
		if not inside_a and not inside_b:
			for o: Dictionary in others:
				if not b.is_empty() and int(o["id"]) == int(b["id"]):
					continue
				if p.distance_to(o["c"]) < float(o["ext"]) + 20.0:
					return false
		if not inside_a and not inside_b:
			var cell := Vector2i(p)
			if m.near_range(cell, 40.0):
				return false
			# (and a bit to both sides: the banks)
			if k + 1 < n:
				var q := Vector2(pts[k * 3 + 3], pts[k * 3 + 4])
				var side := (q - p).orthogonal().normalized() * 14.0
				if m.near_range(Vector2i(p + side), 0.0) or m.near_range(Vector2i(p - side), 0.0):
					return false
	return true


# --- Blocks ---------------------------------------------------------------------------------------

## The lakes and river segments that can reach a 128-tile block (call with the lock held).
func _build_block(bx: int, by: int) -> Dictionary:
	var rect := Rect2(bx * BLOCK - 40, by * BLOCK - 40, BLOCK + 80, BLOCK + 80)
	var ci := floori(float(bx * BLOCK + BLOCK / 2) / _cell)
	var cj := floori(float(by * BLOCK + BLOCK / 2) / _cell)
	var lakes: Array = []
	var segs := PackedFloat32Array()
	var reach := _river_range + 2
	for dj in range(-reach, reach + 1):
		for di in range(-reach, reach + 1):
			var i := ci + di
			var j := cj + dj
			var lk := lake_of(i, j)
			if lk.is_empty():
				continue
			var c: Vector2 = lk["c"]
			var e: float = lk["ext"]
			if rect.grow(e).has_point(c):
				lakes.append(lk["data"])
			var pts := river_of(i, j)
			var n := pts.size() / 3
			if n < 2 or not rect.intersects(_river_boxes[_key(i, j)]):
				continue
			for k in range(n - 1):
				var ax := pts[k * 3]
				var ay := pts[k * 3 + 1]
				var bx2 := pts[k * 3 + 3]
				var by2 := pts[k * 3 + 4]
				var sr := Rect2(minf(ax, bx2) - 8.0, minf(ay, by2) - 8.0, absf(bx2 - ax) + 16.0, absf(by2 - ay) + 16.0)
				if rect.intersects(sr):
					segs.append_array(PackedFloat32Array([ax, ay, bx2, by2, pts[k * 3 + 2], pts[k * 3 + 5]]))
	return {"lakes": lakes, "segs": segs}


## Everything for tests and pictures: every lake in a lattice range, with its river.
func lakes_in(rect: Rect2) -> Array:
	var out: Array = []
	_lock.lock()
	for j in range(floori(rect.position.y / _cell) - 1, floori(rect.end.y / _cell) + 2):
		for i in range(floori(rect.position.x / _cell) - 1, floori(rect.end.x / _cell) + 2):
			var lk := lake_of(i, j)
			if not lk.is_empty() and rect.grow(float(lk["ext"])).has_point(lk["c"]):
				var d := lk.duplicate()
				d["river"] = river_of(i, j)
				out.append(d)
	_lock.unlock()
	return out
