class_name MineLayout
extends RefCounted
## Deterministic level generator for mines and plain caves: 4-6 organic caverns (one large hall)
## joined by winding 2-3 wide tunnels, side pockets and dead-end drifts. No stairs: level 1 starts
## at a tunnel mouth on the level's edge, every level but the last ends in a sloping tunnel down
## (the "decline"). Prototype (not wired in); tunables in data/mine_layout.json.
##
## generate(seed, kind, level, levels, size) -> Dictionary (cells are LOCAL: 0..size-1):
##   floor_cells {Vector2i: true}, rooms [Rect2i] (hall first), caverns [{center, radius, hall, rect}],
##   up (entry cell), entry_dir (Vector2i, walking into the level), entry_cells [Vector2i],
##   down (decline bottom cell; absent on the last level), decline_dir, decline_cells,
##   track [Vector2i] (entry -> decline, or -> last cavern), ores {cell: ore id} (on WALL cells),
##   pillars [Vector2i] (blocking, floor), timbers [{cell, along}], torches [{cell (rock), face}], crystals {cell: id} (rock), pillar_groups,
##   smelter (cell; level 1 of a mine), blocking_cells {cell: true}, miner_spots [Vector2i],
##   size, kind, level, levels, violations (0 when the shape rules hold), attempts.

const CONFIG_PATH := "res://data/mine_layout.json"
const D4: Array[Vector2i] = [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]
const D8: Array[Vector2i] = [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1),
		Vector2i(1, 1), Vector2i(-1, -1), Vector2i(1, -1), Vector2i(-1, 1)]

static var _config: Dictionary = {}


static func config() -> Dictionary:
	if _config.is_empty():
		var f := FileAccess.open(CONFIG_PATH, FileAccess.READ)
		if f != null:
			var parsed: Variant = JSON.parse_string(f.get_as_text())
			if parsed is Dictionary:
				_config = parsed
	return _config


static func kind_config(kind: String) -> Dictionary:
	var cfg := config()
	var out: Dictionary = (cfg.get("common", {}) as Dictionary).duplicate(true)
	out.merge((cfg.get("kinds", {}) as Dictionary).get(kind, {}), true)
	return out


static func default_size(kind: String) -> Vector2i:
	var a: Array = (config().get("default_size", {}) as Dictionary).get(kind, [72, 72])
	return Vector2i(int(a[0]), int(a[1]))


static func generate(seed_value: int, kind: String, level: int, levels: int, size: Vector2i = Vector2i.ZERO) -> Dictionary:
	var cfg := kind_config(kind)
	if size == Vector2i.ZERO:
		size = default_size(kind)
	var lay := {}
	for attempt in int(cfg.get("max_attempts", 12)):
		lay = _build(seed_value, kind, level, levels, size, cfg, attempt)
		lay["attempts"] = attempt + 1
		if int(lay["violations"]) == 0:
			break
	return lay


# ---------------------------------------------------------------- small helpers

static func _ri(rng: RandomNumberGenerator, a: Array) -> int:
	return rng.randi_range(int(a[0]), int(a[1]))


static func _rf(rng: RandomNumberGenerator, a: Array) -> float:
	return rng.randf_range(float(a[0]), float(a[1]))


static func _f(fl: PackedByteArray, w: int, h: int, x: int, y: int) -> int:
	if x < 0 or y < 0 or x >= w or y >= h:
		return 0
	return fl[y * w + x]


static func _xf(c: Vector2i, mode: int, w: int, h: int) -> Vector2i:
	var x := c.x
	var y := c.y
	if mode & 4:
		var t := x
		x = y
		y = t
	if mode & 1:
		x = w - 1 - x
	if mode & 2:
		y = h - 1 - y
	return Vector2i(x, y)


static func _xd(d: Vector2i, mode: int) -> Vector2i:
	var x := d.x
	var y := d.y
	if mode & 4:
		var t := x
		x = y
		y = t
	if mode & 1:
		x = -x
	if mode & 2:
		y = -y
	return Vector2i(x, y)


static func _stamp(fl: PackedByteArray, w: int, h: int, p: Vector2, r: float) -> void:
	for y in range(int(floor(p.y - r)), int(ceil(p.y + r)) + 1):
		for x in range(int(floor(p.x - r)), int(ceil(p.x + r)) + 1):
			if x < 0 or y < 0 or x >= w or y >= h:
				continue
			var dx := float(x) - p.x
			var dy := float(y) - p.y
			if dx * dx + dy * dy <= r * r:
				fl[y * w + x] = 1


static func _blob(fl: PackedByteArray, w: int, h: int, c: Vector2, r: float, rng: RandomNumberGenerator, cfg: Dictionary, is_boss: bool = false) -> void:
	var amps: Array = cfg.get("boss_blob_noise", cfg["blob_noise"]) if is_boss else cfg["blob_noise"]
	var asp: Array = cfg.get("boss_aspect", cfg["cavern_aspect"]) if is_boss else cfg["cavern_aspect"]
	var ax := rng.randf_range(float(asp[0]), float(asp[1]))
	var ay := 1.0 / ax
	var p0 := rng.randf() * TAU
	var p1 := rng.randf() * TAU
	var p2 := rng.randf() * TAU
	var a0 := float(amps[0])
	var a1 := float(amps[1])
	var a2 := float(amps[2])
	var ext := int(ceil(r * (1.0 + a0 + a1 + a2) * maxf(ax, ay))) + 1
	for y in range(int(c.y) - ext, int(c.y) + ext + 1):
		for x in range(int(c.x) - ext, int(c.x) + ext + 1):
			if x < 0 or y < 0 or x >= w or y >= h:
				continue
			var dx := (float(x) - c.x) / ax
			var dy := (float(y) - c.y) / ay
			var th := atan2(dy, dx)
			var rt := r * (1.0 + a0 * sin(2.0 * th + p0) + a1 * sin(3.0 * th + p1) + a2 * sin(5.0 * th + p2))
			if sqrt(dx * dx + dy * dy) <= rt:
				fl[y * w + x] = 1


## Carves a winding tunnel a -> b (Catmull-Rom through jittered points); its centre cells are protected.
static func _tunnel(fl: PackedByteArray, prot: PackedByteArray, w: int, h: int, a: Vector2, b: Vector2,
		rng: RandomNumberGenerator, cfg: Dictionary, wander: float, paths: Array) -> void:
	var m := int(cfg["margin"])
	var dist := a.distance_to(b)
	var n := maxi(1, int(round(dist / float(cfg["tunnel_step"]))))
	var dir := (b - a).normalized() if dist > 0.01 else Vector2.RIGHT
	var nrm := Vector2(-dir.y, dir.x)
	var wd: Array = cfg["tunnel_width"]
	var base_w := _rf(rng, wd)
	var pts := PackedVector2Array([a])
	var wid := PackedFloat32Array([base_w])
	var off := 0.0
	for k in range(1, n):
		var t := float(k) / float(n)
		off = clampf(off + rng.randf_range(-wander, wander), -wander * 1.8, wander * 1.8)
		var p := a.lerp(b, t) + nrm * off * sin(PI * t)
		p.x = clampf(p.x, m + 1.5, w - m - 2.5)
		p.y = clampf(p.y, m + 1.5, h - m - 2.5)
		pts.append(p)
		wid.append(clampf(base_w + rng.randf_range(-0.4, 0.4), float(wd[0]), float(wd[1])))
	pts.append(b)
	wid.append(base_w)
	paths.append(pts)
	for i in pts.size() - 1:
		var p0 := pts[maxi(i - 1, 0)]
		var p1 := pts[i]
		var p2 := pts[i + 1]
		var p3 := pts[mini(i + 2, pts.size() - 1)]
		var steps := maxi(2, int(ceil(p1.distance_to(p2) / 0.5)))
		for s in steps + 1:
			var t := float(s) / float(steps)
			var t2 := t * t
			var t3 := t2 * t
			var q := 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)
			_stamp(fl, w, h, q, lerpf(wid[i], wid[i + 1], t) * 0.5)
			var qi := Vector2i(roundi(q.x), roundi(q.y))
			if qi.x >= 0 and qi.y >= 0 and qi.x < w and qi.y < h:
				prot[qi.y * w + qi.x] = 1


static func _disk_empty(fl: PackedByteArray, w: int, h: int, c: Vector2, r: float) -> bool:
	var ri := int(ceil(r))
	for y in range(int(c.y) - ri, int(c.y) + ri + 1):
		for x in range(int(c.x) - ri, int(c.x) + ri + 1):
			if Vector2(x, y).distance_to(c) <= r and _f(fl, w, h, x, y) == 1:
				return false
	return true


## Caverns in the canonical frame (entry west, decline east), sorted by x: [{c: Vector2, r: float, hall: bool, boss: bool}].
## On a final boss level when `cfg` defines `boss_cavern_radius`, places ONE extremely large open boss
## cavern on the far eastern half of the level plus 2-3 approach caverns leading into it from the entry.
static func _place_caverns(rng: RandomNumberGenerator, cfg: Dictionary, w: int, h: int, is_boss_level: bool = false) -> Array:
	var m := int(cfg["margin"])
	var stub := int(cfg["stub_length"])
	if is_boss_level and cfg.has("boss_cavern_radius"):
		var boss_r := _rf(rng, cfg["boss_cavern_radius"])
		var b_pad := boss_r * 1.24 + float(m) + 2.0
		var bx_hi := float(w) - 1.0 - b_pad
		var bx_lo := maxf(float(m + stub) + 14.0 + boss_r, bx_hi - 5.0)
		var by_lo := maxf(b_pad, float(h) * 0.42)
		var by_hi := minf(float(h) - 1.0 - b_pad, float(h) * 0.58)
		var boss_c := Vector2(rng.randf_range(minf(bx_lo, bx_hi), bx_hi), rng.randf_range(minf(by_lo, by_hi), maxf(by_lo, by_hi)))
		var placed: Array = [{"c": boss_c, "r": boss_r, "hall": true, "boss": true}]
		var extra_n := _ri(rng, cfg.get("boss_caverns", [2, 3]))
		var west_hi := boss_c.x - boss_r * 1.15 - 5.0
		for _i in extra_n:
			var ar := rng.randf_range(4.2, 6.4)
			var lo_x := float(m + stub) + 3.0 + ar
			var hi_x := maxf(lo_x, west_hi - ar)
			var lo_y := float(m) + 3.0 + ar
			var hi_y := float(h) - 1.0 - float(m) - 3.0 - ar
			for _try in 80:
				var p := Vector2(rng.randf_range(lo_x, hi_x), rng.randf_range(lo_y, maxf(lo_y, hi_y)))
				var clear := true
				for q: Dictionary in placed:
					var min_d := ar + float(q["r"]) + (4.5 if bool(q.get("boss", false)) else 4.0)
					if p.distance_to(q["c"]) < min_d:
						clear = false
						break
				if clear:
					placed.append({"c": p, "r": ar, "hall": false, "boss": false})
					break
		placed.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return (a["c"] as Vector2).x < (b["c"] as Vector2).x)
		return placed

	var n := _ri(rng, cfg["caverns"])
	var gap := float(cfg["cavern_gap"])
	var radii: Array[float] = [_rf(rng, cfg["hall_radius"])]
	for i in n - 1:
		radii.append(_rf(rng, cfg["cavern_radius"]))
	var scale := 1.0
	for _round in 8:
		var placed: Array = []
		var ok := true
		for i in n:
			var r := radii[i] * scale
			var lo_x := m + stub + 3.0 + r
			var hi_x := w - 1.0 - m - stub - 3.0 - r
			var lo_y := m + 2.0 + r
			var hi_y := h - 1.0 - m - 2.0 - r
			var found := false
			for _try in 120:
				var p := Vector2(rng.randf_range(lo_x, maxf(lo_x, hi_x)), rng.randf_range(lo_y, maxf(lo_y, hi_y)))
				var clear := true
				for q: Dictionary in placed:
					if p.distance_to(q["c"]) < r + float(q["r"]) + gap:
						clear = false
						break
				if clear:
					placed.append({"c": p, "r": r, "hall": i == 0, "boss": false})
					found = true
					break
			if not found:
				ok = false
				break
		if ok:
			placed.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return (a["c"] as Vector2).x < (b["c"] as Vector2).x)
			return placed
		scale *= 0.9
	return []


# ---------------------------------------------------------------- cleanup

static func _smooth(fl: PackedByteArray, prot: PackedByteArray, w: int, h: int) -> void:
	var src := fl.duplicate()
	for y in range(1, h - 1):
		for x in range(1, w - 1):
			var i := y * w + x
			if prot[i] == 1:
				continue
			var cnt := 0
			for d: Vector2i in D8:
				cnt += src[(y + d.y) * w + x + d.x]
			if src[i] == 1 and cnt <= 2:
				fl[i] = 0
			elif src[i] == 0 and cnt >= 5:
				fl[i] = 1


## Enforces the wall-art rules: no 1-cell rock spikes or islands, no one-cell-thick rock between
## floor, no diagonal-only floor contacts, no 1-cell floor stubs. Only fills (except stubs).
static func _fixup(fl: PackedByteArray, prot: PackedByteArray, w: int, h: int, m: int) -> void:
	for _it in 60:
		var changed := false
		for y in range(m, h - m):
			for x in range(m, w - m):
				var i := y * w + x
				if fl[i] == 1:
					continue
				var l := _f(fl, w, h, x - 1, y)
				var r := _f(fl, w, h, x + 1, y)
				var u := _f(fl, w, h, x, y - 1)
				var d := _f(fl, w, h, x, y + 1)
				if l + r + u + d >= 3 or (l == 1 and r == 1) or (u == 1 and d == 1):
					fl[i] = 1
					changed = true
		for y in range(m, h - m - 1):
			for x in range(m, w - m - 1):
				var a := fl[y * w + x]
				var b := fl[y * w + x + 1]
				var c := fl[(y + 1) * w + x]
				var d := fl[(y + 1) * w + x + 1]
				if a == 1 and d == 1 and b == 0 and c == 0:
					fl[y * w + x + 1] = 1
					changed = true
				elif b == 1 and c == 1 and a == 0 and d == 0:
					fl[y * w + x] = 1
					changed = true
		for y in range(m, h - m):
			for x in range(m, w - m):
				var i := y * w + x
				if fl[i] == 1 and prot[i] == 0:
					if _f(fl, w, h, x - 1, y) + _f(fl, w, h, x + 1, y) + _f(fl, w, h, x, y - 1) + _f(fl, w, h, x, y + 1) <= 1:
						fl[i] = 0
						changed = true
		if not changed:
			break


## Labels 4-connected floor components. Returns {labels: PackedInt32Array (-1 = wall), sizes: Array[int]}.
static func _components(fl: PackedByteArray, w: int, h: int) -> Dictionary:
	var labels := PackedInt32Array()
	labels.resize(w * h)
	labels.fill(-1)
	var sizes: Array[int] = []
	var stack := PackedInt32Array()
	for s in w * h:
		if fl[s] == 0 or labels[s] != -1:
			continue
		var id := sizes.size()
		var count := 0
		stack.clear()
		stack.append(s)
		labels[s] = id
		while not stack.is_empty():
			var i := stack[stack.size() - 1]
			stack.resize(stack.size() - 1)
			count += 1
			var x := i % w
			var y := i / w
			for d: Vector2i in D4:
				var nx := x + d.x
				var ny := y + d.y
				if nx < 0 or ny < 0 or nx >= w or ny >= h:
					continue
				var ni := ny * w + nx
				if fl[ni] == 1 and labels[ni] == -1:
					labels[ni] = id
					stack.append(ni)
		sizes.append(count)
	return {"labels": labels, "sizes": sizes}


static func _keep_largest(fl: PackedByteArray, w: int, h: int) -> void:
	var comp := _components(fl, w, h)
	var sizes: Array = comp["sizes"]
	if sizes.size() <= 1:
		return
	var best := 0
	for i in sizes.size():
		if int(sizes[i]) > int(sizes[best]):
			best = i
	var labels: PackedInt32Array = comp["labels"]
	for i in w * h:
		if fl[i] == 1 and labels[i] != best:
			fl[i] = 0


## Shape-rule counts of a floor mask: {islands, spikes, saddles, gaps, parts (extra components), total}.
static func shape_report(fl: PackedByteArray, w: int, h: int) -> Dictionary:
	var islands := 0
	var spikes := 0
	var saddles := 0
	var gaps := 0
	for y in h:
		for x in w:
			if fl[y * w + x] == 0:
				var l := _f(fl, w, h, x - 1, y)
				var r := _f(fl, w, h, x + 1, y)
				var u := _f(fl, w, h, x, y - 1)
				var d := _f(fl, w, h, x, y + 1)
				var s := l + r + u + d
				if s == 4:
					islands += 1
				elif s == 3:
					spikes += 1
				if (l == 1 and r == 1) or (u == 1 and d == 1):
					gaps += 1
			if x < w - 1 and y < h - 1:
				var a := fl[y * w + x]
				var b := fl[y * w + x + 1]
				var c := fl[(y + 1) * w + x]
				var e := fl[(y + 1) * w + x + 1]
				if (a == 1 and e == 1 and b == 0 and c == 0) or (b == 1 and c == 1 and a == 0 and e == 0):
					saddles += 1
	var parts: int = maxi(0, (_components(fl, w, h)["sizes"] as Array).size() - 1)
	return {"islands": islands, "spikes": spikes, "saddles": saddles, "gaps": gaps, "parts": parts,
			"total": islands + spikes + saddles + gaps + parts}


static func _wall_dist(fl: PackedByteArray, w: int, h: int) -> PackedInt32Array:
	var dist := PackedInt32Array()
	dist.resize(w * h)
	dist.fill(-1)
	var queue := PackedInt32Array()
	for i in w * h:
		if fl[i] == 0:
			dist[i] = 0
			queue.append(i)
	var head := 0
	while head < queue.size():
		var i := queue[head]
		head += 1
		var x := i % w
		var y := i / w
		for d: Vector2i in D8:
			var nx := x + d.x
			var ny := y + d.y
			if nx < 0 or ny < 0 or nx >= w or ny >= h:
				continue
			var ni := ny * w + nx
			if dist[ni] == -1:
				dist[ni] = dist[i] + 1
				queue.append(ni)
	return dist


# ---------------------------------------------------------------- build

static func _build(seed_value: int, kind: String, level: int, levels: int, size: Vector2i, cfg: Dictionary, attempt: int) -> Dictionary:
	var w := size.x
	var h := size.y
	var m := int(cfg["margin"])
	var stub := int(cfg["stub_length"])
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([seed_value, kind, level, attempt, "mine_layout"])
	var has_decline := level < levels
	var fl := PackedByteArray()
	fl.resize(w * h)
	var prot := PackedByteArray()
	prot.resize(w * h)
	var paths: Array = []

	var is_boss_level := (level == levels) and cfg.has("boss_cavern_radius")
	var caverns := _place_caverns(rng, cfg, w, h, is_boss_level)
	var out := {"kind": kind, "level": level, "levels": levels, "size": size, "violations": 999}
	if caverns.is_empty():
		return out
	for cv: Dictionary in caverns:
		_blob(fl, w, h, cv["c"], float(cv["r"]), rng, cfg, bool(cv.get("boss", false)))
		var ci := Vector2i(roundi((cv["c"] as Vector2).x), roundi((cv["c"] as Vector2).y))
		prot[ci.y * w + ci.x] = 1
	var wander := float(cfg["tunnel_wander"])
	var first: Vector2 = (caverns[0] as Dictionary)["c"]
	var last: Vector2 = (caverns[caverns.size() - 1] as Dictionary)["c"]
	var entry_y := clampi(roundi(first.y + rng.randf_range(-2.0, 2.0)), m + 2, h - m - 3)
	var entry := Vector2i(m, entry_y)
	_tunnel(fl, prot, w, h, Vector2(entry), Vector2(m + stub, entry_y), rng, cfg, 0.0, paths)
	_tunnel(fl, prot, w, h, Vector2(m + stub, entry_y), first, rng, cfg, wander * 0.6, paths)
	for i in caverns.size() - 1:
		_tunnel(fl, prot, w, h, (caverns[i] as Dictionary)["c"], (caverns[i + 1] as Dictionary)["c"], rng, cfg, wander, paths)
	if caverns.size() >= 4 and rng.randf() < float(cfg["loop_chance"]):
		var li := rng.randi_range(0, caverns.size() - 3)
		_tunnel(fl, prot, w, h, (caverns[li] as Dictionary)["c"], (caverns[li + 2] as Dictionary)["c"], rng, cfg, wander, paths)
	var decl := Vector2i(-1, -1)
	if has_decline:
		# canonical frame: entry on the west edge, decline on the NORTH edge, so after the
		# orientation (identity or transpose) both open into back walls (-x / -y screen-up sides)
		var dec_x := clampi(roundi(last.x + rng.randf_range(-2.0, 2.0)), m + 2, w - m - 3)
		decl = Vector2i(dec_x, m)
		var dstart := Vector2(dec_x, m + stub)
		_tunnel(fl, prot, w, h, last, dstart, rng, cfg, wander * 0.6, paths)
		_tunnel(fl, prot, w, h, dstart, Vector2(decl), rng, cfg, 0.0, paths)
	var main_paths := paths.size()
	for _k in _ri(rng, cfg["pockets"]):
		for _try in 10:
			var path: PackedVector2Array = paths[rng.randi_range(0, main_paths - 1)]
			if path.size() < 3:
				continue
			var t := rng.randi_range(1, path.size() - 2)
			var side := -1.0 if rng.randf() < 0.5 else 1.0
			var pr := _rf(rng, cfg["pocket_radius"])
			var dir := (path[t + 1] - path[t - 1]).normalized()
			var c := path[t] + Vector2(-dir.y, dir.x) * side * (3.5 + pr)
			if c.x < m + pr + 2 or c.y < m + pr + 2 or c.x > w - m - pr - 3 or c.y > h - m - pr - 3:
				continue
			if not _disk_empty(fl, w, h, c, pr + 2.0):
				continue
			_blob(fl, w, h, c, pr, rng, cfg)
			_tunnel(fl, prot, w, h, path[t], c, rng, cfg, 0.5, paths)
			break
	for _k in _ri(rng, cfg["drifts"]):
		for _try in 12:
			var cv: Dictionary = caverns[rng.randi_range(0, caverns.size() - 1)]
			var ang := rng.randf() * TAU
			var len := float(_ri(rng, cfg["drift_length"]))
			var a: Vector2 = (cv["c"] as Vector2) + Vector2.from_angle(ang) * float(cv["r"]) * 0.7
			var b := a + Vector2.from_angle(ang + rng.randf_range(-0.5, 0.5)) * (len + float(cv["r"]) * 0.4)
			if b.x < m + 5 or b.y < m + 5 or b.x > w - m - 6 or b.y > h - m - 6:
				continue
			if not _disk_empty(fl, w, h, b, 4.5):
				continue
			_tunnel(fl, prot, w, h, a, b, rng, cfg, wander * 0.5, paths)
			_blob(fl, w, h, b, rng.randf_range(2.0, 3.0), rng, cfg)
			break
	for y in h:
		for x in w:
			if x < m or y < m or x > w - 1 - m or y > h - 1 - m:
				fl[y * w + x] = 0
	for _p in int(cfg["smooth_passes"]):
		_smooth(fl, prot, w, h)
	for _round in 3:
		_fixup(fl, prot, w, h, m)
		_keep_largest(fl, w, h)
	_fixup(fl, prot, w, h, m)

	# orient: identity or (square levels) the diagonal transpose; mirrors would put a mouth on a front wall
	var mode := 4 if (w == h and rng.randf() < 0.5) else 0
	var nf := PackedByteArray()
	nf.resize(w * h)
	for y in h:
		for x in w:
			if fl[y * w + x] == 1:
				var q := _xf(Vector2i(x, y), mode, w, h)
				nf[q.y * w + q.x] = 1
	var report := shape_report(nf, w, h)
	var up := _xf(entry, mode, w, h)
	var in_main := nf[up.y * w + up.x] == 1
	if has_decline:
		var dd := _xf(decl, mode, w, h)
		in_main = in_main and nf[dd.y * w + dd.x] == 1
	var violations: int = int(report["total"]) + (0 if in_main else 1)
	if violations == 0:
		# the entry and decline must be one piece: re-check with the labels
		var lab: PackedInt32Array = _components(nf, w, h)["labels"]
		if has_decline:
			var dd2 := _xf(decl, mode, w, h)
			if lab[up.y * w + up.x] != lab[dd2.y * w + dd2.x]:
				violations += 1

	var floor_cells := {}
	for i in w * h:
		if nf[i] == 1:
			floor_cells[Vector2i(i % w, i / w)] = true
	out["floor_cells"] = floor_cells
	out["violations"] = violations
	out["shape"] = report
	out["up"] = up
	out["entry_dir"] = _xd(Vector2i(1, 0), mode)
	var entry_cells: Array[Vector2i] = []
	for i in stub + 1:
		entry_cells.append(_xf(Vector2i(m + i, entry_y), mode, w, h))
	out["entry_cells"] = entry_cells
	out["entry_kind"] = "mouth" if level == 1 else "decline_bottom"
	if has_decline:
		out["down"] = _xf(decl, mode, w, h)
		out["decline_dir"] = _xd(Vector2i(0, -1), mode)
		var dcells: Array[Vector2i] = []
		for i in stub + 1:
			dcells.append(_xf(Vector2i(decl.x, m + stub - i), mode, w, h))
		out["decline_cells"] = dcells
	var cav_out: Array[Dictionary] = []
	var rooms: Array[Rect2i] = []
	var hall_c := Vector2i.ZERO
	for cv: Dictionary in caverns:
		var cc := _xf(Vector2i(roundi((cv["c"] as Vector2).x), roundi((cv["c"] as Vector2).y)), mode, w, h)
		var rr := int(ceil(float(cv["r"])))
		var rect := Rect2i(cc - Vector2i(rr, rr), Vector2i(rr * 2 + 1, rr * 2 + 1))
		var entry_d := {"center": cc, "radius": float(cv["r"]), "hall": bool(cv["hall"]), "boss": bool(cv.get("boss", false)), "rect": rect}
		if bool(cv["hall"]):
			rooms.push_front(rect)
			cav_out.push_front(entry_d)
			hall_c = cc
		else:
			rooms.append(rect)
			cav_out.append(entry_d)
	out["caverns"] = cav_out
	out["rooms"] = rooms
	if violations != 0:
		return out
	var spot_rng := RandomNumberGenerator.new()
	spot_rng.seed = hash([seed_value, kind, level, "mine_spots"])
	_place_spots(out, nf, w, h, cfg, spot_rng)
	return out


# ---------------------------------------------------------------- spots

## Would blocking `extra` (besides `blocking`) split the floor into more than one piece?
static func _cuts_level(fl: PackedByteArray, w: int, h: int, blocking: Dictionary, extra: Array) -> bool:
	var fl2 := fl.duplicate()
	for c: Vector2i in blocking.keys():
		fl2[c.y * w + c.x] = 0
	for c: Vector2i in extra:
		fl2[c.y * w + c.x] = 0
	return (_components(fl2, w, h)["sizes"] as Array).size() > 1


## Floor cells in the (2r+1)^2 square round c.
static func _open_count(fl: PackedByteArray, w: int, h: int, c: Vector2i, r: int) -> int:
	var n := 0
	for y in range(c.y - r, c.y + r + 1):
		for x in range(c.x - r, c.x + r + 1):
			n += _f(fl, w, h, x, y)
	return n


static func _cell_ok(fl: PackedByteArray, w: int, h: int, c: Vector2i) -> bool:
	return _f(fl, w, h, c.x, c.y) == 1


static func _place_spots(lay: Dictionary, fl: PackedByteArray, w: int, h: int, cfg: Dictionary, rng: RandomNumberGenerator) -> void:
	var dist := _wall_dist(fl, w, h)
	var up: Vector2i = lay["up"]
	var has_down: bool = lay.has("down")
	var down: Vector2i = lay.get("down", Vector2i(-9999, -9999))
	var caverns: Array = lay["caverns"]
	var level: int = int(lay["level"])

	# cart track: cheapest walk entry -> decline (or the far cavern), keeping off the walls
	var goal := down
	if not has_down:
		goal = (caverns[caverns.size() - 1] as Dictionary)["center"]
		for cv: Dictionary in caverns:
			if bool(cv["hall"]):
				continue
		# the farthest cavern from the entry
		var far := 0.0
		for cv: Dictionary in caverns:
			var dd := Vector2(cv["center"]).distance_to(Vector2(up))
			if dd > far:
				far = dd
				goal = cv["center"]
	var track: Array[Vector2i] = _track(fl, dist, w, h, up, goal, int(cfg["track_wall_penalty"]))
	var on_track := {}
	for c in track:
		on_track[c] = true
	if bool(cfg.get("track", false)):
		lay["track"] = track
	else:
		lay["track"] = [] as Array[Vector2i]

	# ores: veins on wall cells touching floor
	var cand: Array[Vector2i] = []
	var cand_set := {}
	for y in range(1, h - 1):
		for x in range(1, w - 1):
			if fl[y * w + x] == 0 and (_f(fl, w, h, x - 1, y) + _f(fl, w, h, x + 1, y) + _f(fl, w, h, x, y - 1) + _f(fl, w, h, x, y + 1)) >= 1:
				cand.append(Vector2i(x, y))
				cand_set[Vector2i(x, y)] = true
	var ores := {}
	var seeds: Array[Vector2i] = []
	var types: Array = []
	var total_w := 0
	for t: Dictionary in cfg["ore_types"]:
		if level >= int(t["min_level"]):
			types.append(t)
			total_w += int(t["weight"])
	for _v in _ri(rng, cfg["ore_veins"]):
		for _try in 30:
			if cand.is_empty():
				break
			var s := cand[rng.randi_range(0, cand.size() - 1)]
			if ores.has(s) or maxi(absi(s.x - up.x), absi(s.y - up.y)) < 4 or (has_down and maxi(absi(s.x - down.x), absi(s.y - down.y)) < 4):
				continue
			var near := false
			for q in seeds:
				if maxi(absi(s.x - q.x), absi(s.y - q.y)) < int(cfg["vein_spacing"]):
					near = true
					break
			if near:
				continue
			seeds.append(s)
			var pick := rng.randi_range(0, total_w - 1)
			var ore_id := "iron_ore"
			for t: Dictionary in types:
				pick -= int(t["weight"])
				if pick < 0:
					ore_id = String(t["id"])
					break
			var cur := s
			ores[cur] = ore_id
			for _g in _ri(rng, cfg["vein_length"]) - 1:
				var opts: Array[Vector2i] = []
				for d: Vector2i in D8:
					var n := cur + d
					if cand_set.has(n) and not ores.has(n):
						opts.append(n)
				if opts.is_empty():
					break
				cur = opts[rng.randi_range(0, opts.size() - 1)]
				ores[cur] = ore_id
			break
	lay["ores"] = ores

	# crystals: a few rare, small clusters in wall cells beside the floor (never on the floor)
	var crystals := {}
	for _v in _ri(rng, cfg["crystal_veins"]):
		for _try in 30:
			if cand.is_empty():
				break
			var cs := cand[rng.randi_range(0, cand.size() - 1)]
			if ores.has(cs) or crystals.has(cs) or maxi(absi(cs.x - up.x), absi(cs.y - up.y)) < 4 or (has_down and maxi(absi(cs.x - down.x), absi(cs.y - down.y)) < 4):
				continue
			var near_ore := false
			for q: Vector2i in ores.keys():
				if maxi(absi(cs.x - q.x), absi(cs.y - q.y)) < 2:
					near_ore = true
					break
			if near_ore:
				continue
			crystals[cs] = "crystal"
			for _g in _ri(rng, cfg["crystal_length"]) - 1:
				var copts: Array[Vector2i] = []
				for d: Vector2i in D8:
					var n := cs + d
					if cand_set.has(n) and not ores.has(n) and not crystals.has(n):
						copts.append(n)
				if copts.is_empty():
					break
				crystals[copts[rng.randi_range(0, copts.size() - 1)]] = "crystal"
			break
	lay["crystals"] = crystals

	# camp in the hall (mines): smelter + campfire on open floor, off the track
	var blocking := {}
	var hall: Dictionary = caverns[0]
	var camp_cells := {}
	if bool(cfg.get("camp", false)) and level == 1:  # (the smelter: level 1 only; no campfires anywhere)
		var best := Vector2i(-1, -1)
		var best_score := -1.0
		var hc: Vector2i = hall["center"]
		var hr := int(ceil(float(hall["radius"])))
		for y in range(hc.y - hr, hc.y + hr + 1):
			for x in range(hc.x - hr, hc.x + hr + 1):
				var c := Vector2i(x, y)
				if not _cell_ok(fl, w, h, c) or dist[y * w + x] < 3:
					continue
				var td := 99.0
				for t in track:
					td = minf(td, Vector2(t - c).length())
				if td < 3.0:
					continue
				var sc := minf(td, 6.0) * 2.0 - Vector2(c - hc).length() * 0.3 + rng.randf() * 0.5
				if sc > best_score:
					best_score = sc
					best = c
		if best.x >= 0:
			lay["smelter"] = best
			blocking[best] = true
			camp_cells[best] = true
			for d: Vector2i in D8:
				camp_cells[best + d] = true

	# pillars: only well inside big caverns
	var pillars: Array[Vector2i] = []
	var pw: Array = cfg["pillar_wall_dist"]
	var per_cavern: Array = []
	for ci in caverns.size():
		var cv: Dictionary = caverns[ci]
		if bool(cv.get("boss", false)):
			per_cavern.append([0, [] as Array[Vector2i]])
			continue
		var want := _ri(rng, cfg["pillars_hall"] if bool(cv["hall"]) else cfg["pillars_other"])
		var pc: Vector2i = cv["center"]
		var pr := int(ceil(float(cv["radius"])))
		var opts: Array[Vector2i] = []
		for y in range(pc.y - pr, pc.y + pr + 1):
			for x in range(pc.x - pr, pc.x + pr + 1):
				var c := Vector2i(x, y)
				if x < 0 or y < 0 or x >= w or y >= h or dist[y * w + x] < int(pw[0]) or dist[y * w + x] > int(pw[1]) or camp_cells.has(c):
					continue
				if not _cell_ok(fl, w, h, c) or _open_count(fl, w, h, c, 2) < int(cfg["pillar_open_cells"]):
					continue
				var near_track := false
				for d: Vector2i in D8:
					if on_track.has(c + d):
						near_track = true
				if near_track or on_track.has(c):
					continue
				if maxi(absi(c.x - up.x), absi(c.y - up.y)) < 4 or (has_down and maxi(absi(c.x - down.x), absi(c.y - down.y)) < 4):
					continue
				opts.append(c)
		per_cavern.append([want, opts])
	for e: Array in per_cavern:
		var opts2: Array = e[1]
		var placed := 0
		for _try in 40:
			if placed >= int(e[0]) or opts2.is_empty():
				break
			var c: Vector2i = opts2[rng.randi_range(0, opts2.size() - 1)]
			var okp := true
			for q in pillars:
				if maxi(absi(q.x - c.x), absi(q.y - c.y)) < int(cfg["pillar_spacing"]):
					okp = false
					break
			if okp and not _cuts_level(fl, w, h, blocking, [c]):
				pillars.append(c)
				blocking[c] = true
				placed += 1
	# rare small groups (2-4) out on the open floor of a cavern: off the track, away from the ways in and out
	var groups: Array = []
	for cv: Dictionary in caverns:
		if bool(cv.get("boss", false)) or rng.randf() >= float(cfg["pillar_group_chance"]):
			continue
		var gc: Vector2i = cv["center"]
		var gr := int(ceil(float(cv["radius"])))
		var gopts: Array[Vector2i] = []
		for y in range(gc.y - gr, gc.y + gr + 1):
			for x in range(gc.x - gr, gc.x + gr + 1):
				var c := Vector2i(x, y)
				if x < 0 or y < 0 or x >= w or y >= h or dist[y * w + x] < 3 or camp_cells.has(c) or _open_count(fl, w, h, c, 2) < 25:
					continue
				var bad := false
				for t: Vector2i in track:
					if maxi(absi(t.x - c.x), absi(t.y - c.y)) <= 2:
						bad = true
						break
				if bad or maxi(absi(c.x - up.x), absi(c.y - up.y)) < 9 or (has_down and maxi(absi(c.x - down.x), absi(c.y - down.y)) < 9):
					continue
				gopts.append(c)
		if gopts.is_empty():
			continue
		var seed_c: Vector2i = gopts[rng.randi_range(0, gopts.size() - 1)]
		var grp: Array[Vector2i] = [seed_c]
		for _k in _ri(rng, cfg["pillar_group_size"]) - 1:
			for _try in 12:
				var n := seed_c + Vector2i(rng.randi_range(-2, 2), rng.randi_range(-2, 2))
				var okg := gopts.has(n) and not grp.has(n) and not pillars.has(n)
				if okg:
					for q: Vector2i in grp:
						if maxi(absi(q.x - n.x), absi(q.y - n.y)) < 2:
							okg = false
					for q: Vector2i in pillars:
						if maxi(absi(q.x - n.x), absi(q.y - n.y)) < 2:
							okg = false
				if okg:
					grp.append(n)
					break
		if grp.size() >= 2:
			if _cuts_level(fl, w, h, blocking, grp):
				continue  # (it would cut the level in two)
			for c: Vector2i in grp:
				pillars.append(c)
				blocking[c] = true
			groups.append(grp)
	lay["pillar_groups"] = groups
	lay["pillars"] = pillars

	# timber supports: on the floor cell touching the rock, beside the track, never mid-floor
	var timbers: Array[Dictionary] = []
	var edge_used := {}
	if bool(cfg.get("timber", false)) and track.size() > 12:
		var last_i := -999
		for i in range(4, track.size() - 4):
			if i - last_i < int(cfg["timber_spacing"]) or timbers.size() >= int(cfg["timber_max"]):
				continue
			var c := track[i]
			if maxi(absi(c.x - up.x), absi(c.y - up.y)) < 4 or (has_down and maxi(absi(c.x - down.x), absi(c.y - down.y)) < 4):
				continue
			var tdir := track[i + 3] - track[i - 3]
			var horiz := absi(tdir.x) >= absi(tdir.y)
			var across := Vector2i(0, 1) if horiz else Vector2i(1, 0)
			var run := 1
			var edges: Array[Vector2i] = []
			for s in [1, -1]:
				var k := 1
				while _cell_ok(fl, w, h, c + across * s * k) and k < 8:
					run += 1
					k += 1
				edges.append(c + across * s * (k - 1))
			if run <= int(cfg["timber_max_width"]):
				var pick := rng.randi_range(0, 1)
				var e: Vector2i = edges[pick]
				if e != c and not blocking.has(e) and not camp_cells.has(e) and not edge_used.has(e):
					edge_used[e] = true
					timbers.append({"cell": e, "along": Vector2i(1, 0) if horiz else Vector2i(0, 1), "dir": across * (1 if pick == 0 else -1)})
					last_i = i
	lay["timbers"] = timbers

	# torches: iron brackets on the rock face beside the track: wall cells {cell, face}, face = the way
	# out of the rock toward the floor. Back faces (rock at -x / -y of the floor, so face +x / +y) first.
	var torches: Array[Dictionary] = []
	if bool(cfg.get("torches", false)) and track.size() > 6:
		var torch_used := {}
		var last_t := -999
		for i in range(2, track.size() - 1):
			if i - last_t < int(cfg["torch_spacing"]):
				continue
			var c := track[i]
			if maxi(absi(c.x - up.x), absi(c.y - up.y)) < 3 or (has_down and maxi(absi(c.x - down.x), absi(c.y - down.y)) < 3):
				continue
			var found := false
			for pass_i in 2:
				for d: Vector2i in [Vector2i(-1, 0), Vector2i(0, -1), Vector2i(1, 0), Vector2i(0, 1)]:
					if found or (pass_i == 0 and d.x + d.y > 0):
						continue
					var k := 1
					while k <= 3 and _cell_ok(fl, w, h, c + d * k):
						k += 1
					var wc := c + d * k
					if k <= 3 and wc.x > 0 and wc.y > 0 and wc.x < w - 1 and wc.y < h - 1 and not _cell_ok(fl, w, h, wc) \
							and not ores.has(wc) and not crystals.has(wc) and not torch_used.has(wc):
						torch_used[wc] = true
						torches.append({"cell": wc, "face": -d})
						found = true
			if found:
				last_t = i
	lay["torches"] = torches

	# miner spots: floor beside ore, spaced out
	var spots: Array[Vector2i] = []
	var spot_opts: Array[Vector2i] = []
	for oc: Vector2i in ores.keys():
		for d: Vector2i in D4:
			var c: Vector2i = oc + d
			if _cell_ok(fl, w, h, c) and not blocking.has(c) and not on_track.has(c) and not camp_cells.has(c):
				spot_opts.append(c)
	for _try in 60:
		if spots.size() >= _ri(rng, cfg["miner_spots"]) or spot_opts.is_empty():
			break
		var c: Vector2i = spot_opts[rng.randi_range(0, spot_opts.size() - 1)]
		var okm := true
		for q in spots:
			if maxi(absi(q.x - c.x), absi(q.y - c.y)) < int(cfg["miner_spacing"]):
				okm = false
				break
		if okm:
			spots.append(c)
	lay["miner_spots"] = spots
	lay["blocking_cells"] = blocking


## Cheapest 4-step walk start -> goal over floor; cells near a wall cost more (bucket Dijkstra).
static func _track(fl: PackedByteArray, dist: PackedInt32Array, w: int, h: int, start: Vector2i, goal: Vector2i, pen: int) -> Array[Vector2i]:
	var inf := 1 << 29
	var best := PackedInt32Array()
	best.resize(w * h)
	best.fill(inf)
	var prev := PackedInt32Array()
	prev.resize(w * h)
	prev.fill(-1)
	var buckets: Array = []
	for _i in 16:
		buckets.append([])
	var si := start.y * w + start.x
	var gi := goal.y * w + goal.x
	best[si] = 0
	(buckets[0] as Array).append(si)
	var pending := 1
	var cur := 0
	while pending > 0:
		var bk: Array = buckets[cur & 15]
		var idx := 0
		while idx < bk.size():
			var i: int = bk[idx]
			idx += 1
			pending -= 1
			if best[i] != cur:
				continue
			if i == gi:
				pending = 0
				break
			var x := i % w
			var y := i / w
			for d: Vector2i in D4:
				var nx := x + d.x
				var ny := y + d.y
				if nx < 0 or ny < 0 or nx >= w or ny >= h:
					continue
				var ni := ny * w + nx
				if fl[ni] == 0:
					continue
				var cost := 1 + maxi(0, 3 - dist[ni]) * pen
				if cur + cost < best[ni]:
					best[ni] = cur + cost
					prev[ni] = i
					(buckets[(cur + cost) & 15] as Array).append(ni)
					pending += 1
			bk = buckets[cur & 15]  # (appended entries into this very bucket cannot happen: cost >= 1)
		(buckets[cur & 15] as Array).clear()
		cur += 1
		if cur > inf - 100:
			break
	var path: Array[Vector2i] = []
	if prev[gi] == -1 and gi != si:
		return path
	var n := gi
	while n != -1:
		path.append(Vector2i(n % w, n / w))
		n = prev[n]
	path.reverse()
	return path


# ---------------------------------------------------------------- self check

## Everything that must hold for a finished layout. Returns {total, ...counts}.
static func check(lay: Dictionary) -> Dictionary:
	var size: Vector2i = lay["size"]
	var w := size.x
	var h := size.y
	var fl := PackedByteArray()
	fl.resize(w * h)
	for c: Vector2i in (lay["floor_cells"] as Dictionary).keys():
		fl[c.y * w + c.x] = 1
	var rep := shape_report(fl, w, h)
	var bad := 0
	var up: Vector2i = lay["up"]
	var lab: PackedInt32Array = _components(fl, w, h)["labels"]
	var main_label := lab[up.y * w + up.x]
	if main_label < 0:
		bad += 1
	if lay.has("down"):
		var d: Vector2i = lay["down"]
		if lab[d.y * w + d.x] != main_label:
			bad += 1
	var ores: Dictionary = lay.get("ores", {})
	for c: Vector2i in ores.keys():
		if fl[c.y * w + c.x] == 1 or (_f(fl, w, h, c.x - 1, c.y) + _f(fl, w, h, c.x + 1, c.y) + _f(fl, w, h, c.x, c.y - 1) + _f(fl, w, h, c.x, c.y + 1)) == 0:
			bad += 1
	var blocking: Dictionary = lay.get("blocking_cells", {})
	var fl2 := fl.duplicate()
	for c: Vector2i in blocking.keys():
		if fl[c.y * w + c.x] == 0:
			bad += 1
		fl2[c.y * w + c.x] = 0
	if (_components(fl2, w, h)["sizes"] as Array).size() > 1:
		bad += 1  # a pillar or the smelter cuts the level
	var track: Array = lay.get("track", [])
	for i in track.size():
		var c: Vector2i = track[i]
		if fl[c.y * w + c.x] == 0 or blocking.has(c) or (i > 0 and (track[i - 1] as Vector2i).distance_to(Vector2(c)) != 1.0):
			bad += 1
	for t: Dictionary in lay.get("torches", []):
		var c: Vector2i = t["cell"]
		if fl[c.y * w + c.x] == 1 or _f(fl, w, h, c.x + (t["face"] as Vector2i).x, c.y + (t["face"] as Vector2i).y) == 0:
			bad += 1  # a torch is fixed to a rock cell, on the face that borders floor
	for c: Vector2i in lay.get("crystals", {}):
		if fl[c.y * w + c.x] == 1 or (_f(fl, w, h, c.x - 1, c.y) + _f(fl, w, h, c.x + 1, c.y) + _f(fl, w, h, c.x, c.y - 1) + _f(fl, w, h, c.x, c.y + 1)) == 0:
			bad += 1
	for t: Dictionary in lay.get("timbers", []):
		var tc: Vector2i = t["cell"]
		if fl[tc.y * w + tc.x] == 0 or _f(fl, w, h, tc.x + (t["dir"] as Vector2i).x, tc.y + (t["dir"] as Vector2i).y) == 1:
			bad += 1  # a timber stands on floor with rock at its side
	for c: Vector2i in lay.get("pillars", []):
		if fl[c.y * w + c.x] == 0:
			bad += 1
	for c: Vector2i in lay.get("miner_spots", []):
		if fl[c.y * w + c.x] == 0 or blocking.has(c):
			bad += 1
	rep["spots"] = bad
	rep["total"] = int(rep["total"]) + bad
	return rep
