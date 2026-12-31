class_name BrookDress
## What lies and grows along a brook (LandBrooks), placed once for each: stones in heaps on its bank and in its bed, stepping stones across, boulders where it
## rises, reeds and cattails on the slow stretches, ferns. Pieces of the approved hills, ponds and swamps only. ShoreLayer draws them.

static var _of := {}  # Brook -> Array of [what, place, turn, size (Vector3), how far over the ground (INF: over the water)]


static func things(b: LandBrooks.Brook) -> Array:
	if _of.has(b):
		return _of[b]
	var rng := RandomNumberGenerator.new()
	rng.seed = int(b.dice * 1e9)
	var out := []
	var long := b.path.size() - 1.0
	var from := 13.0 if b.sea else 6.0  # (the pond has its own stones, a beach none)
	var s := from
	while s < long:
		var heap := 0.5 + 0.5 * sin(s * 0.83 + b.dice * 70.0) * sin(s * 0.31 + b.dice * 20.0)  # here they lie thick, there hardly any
		for side: float in [-1.0, 1.0]:
			var much := heap if side > 0.0 else 0.5 + 0.5 * sin(s * 0.71 + b.dice * 130.0)
			for i in 1 + int(much * 2.2):
				if rng.randf() > 0.30 + 0.55 * much:
					continue
				var size := lerpf(0.10, 0.34, pow(rng.randf(), 2.0)) if rng.randf() < 0.84 else rng.randf_range(0.38, 0.85) * (0.6 + 0.5 * much)
				_stone(out, rng, _place(b, s + rng.randf_range(-0.3, 0.3), side, rng.randf_range(-0.42, 0.62) + size * 0.2), size)
		if rng.randf() < 0.20:  # one in the bed
			_stone(out, rng, _place(b, s, 1.0, rng.randf_range(-1.6, -0.5)), rng.randf_range(0.28, 0.72))
		s += 0.42
	for at: float in ([] if b.sea else [0.42] if long < 30.0 else [0.34, 0.72]):  # stepping stones
		var mid := lerpf(from, long, at)
		var w := _half(b, mid)
		var x := -w - 0.25
		while x < w + 0.45:
			var p := _place(b, mid + rng.randf_range(-0.10, 0.10), 1.0, x - w)
			var size := rng.randf_range(0.56, 0.70)
			out.append([["stone", rng.randi() % 4], p, rng.randf() * TAU, Vector3(size, size * 0.62, size * rng.randf_range(0.85, 1.0)), INF])
			x += rng.randf_range(0.58, 0.68)
	for number: int in b.fords:  # a great river is crossed at its shallows: the current has laid a rib of stones along their lower edge, and boulders stand where one steps in
		var mid := (number + 0.5) * LandBrooks.SHALLOWS - b.dice * 7.0
		if mid < 3.0 or mid > long - 1.0:
			continue
		var half := _half(b, mid)
		var x := -half - 0.2
		while x < half + 0.2:
			var aslant := -clampf(x / half, -1.0, 1.0) * 1.4
			for row in 3:
				if rng.randf() < [0.86, 0.50, 0.30][row]:
					var size: float = rng.randf_range(0.26, 0.62) * [1.0, 0.75, 0.6][row]
					_stone(out, rng, _place(b, clampf(mid + aslant - 1.55 - row * 0.42 + rng.randf_range(-0.22, 0.22), 1.0, long), 1.0, x - half), size)
			x += rng.randf_range(0.36, 0.62)
		for side: float in [-1.0, 1.0]:  # and where its gravel comes out of the water it lies loose, thinner and thinner, up on the sand
			for i in 64:
				var off := (rng.randf() + rng.randf() + rng.randf()) * 1.1 - 2.2 + (1.6 * rng.randf() if rng.randf() < 0.22 else 0.0)
				var at := clampf(mid - side * 1.4 + (rng.randf() + rng.randf() - 1.0) * (3.3 - 0.45 * maxf(off, 0.0)), 1.0, long)
				_stone(out, rng, _place(b, at, side, off), lerpf(0.15, 0.44, pow(rng.randf(), 1.9)) * (1.0 if off < 0.6 else 0.8))
			for up: float in [-2.6, 2.4]:
				var at := clampf(mid - side * 1.4 + up, 1.0, long)
				_stone(out, rng, _place(b, at, side, rng.randf_range(0.15, 0.55)), rng.randf_range(0.62, 0.90))
				_stone(out, rng, _place(b, at + signf(up) * 0.7, side, rng.randf_range(-0.1, 0.8)), rng.randf_range(0.28, 0.46))
	for i in (0 if b.rock else 9):  # where it rises: boulders in a half ring, water between them
		var turn := (b.path[-1] - b.path[-3]).angle() + lerpf(-1.9, 1.9, i / 8.0)
		var size := rng.randf_range(0.45, 1.15) * (1.15 if absi(i - 4) < 2 else 0.8)
		_stone(out, rng, b.path[-1] + Vector2.from_angle(turn) * (0.75 + size * 0.35 + rng.randf_range(0.0, 0.25)), size)
	for i in (0 if b.rock else 5):
		out.append([["fern", 0], b.path[-1] + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(1.7, 2.3), rng.randf() * TAU, Vector3.ONE * rng.randf_range(0.6, 0.95), 0.0])
	s = from + 1.0
	while s < long - 2.0:  # what grows there, in patches
		var stand := sin(s * 0.37 + b.dice * 50.0)
		var side := 1.0 if sin(s * 0.19 + b.dice * 11.0) > 0.0 else -1.0
		if stand > 0.45:
			out.append([["reeds", rng.randi() % 3], _place(b, s, side, rng.randf_range(-0.25, 0.30)), rng.randf() * TAU, Vector3.ONE * rng.randf_range(0.9, 1.5), -0.03])
			if rng.randf() < 0.17 and s < long * 0.55:
				out.append([["cattails", 0], _place(b, s, side, rng.randf_range(-0.35, 0.0)), rng.randf() * TAU, Vector3.ONE * rng.randf_range(0.75, 0.95), -0.05])
		elif stand < -0.55 and rng.randf() < 0.45:
			out.append([["fern", 0], _place(b, s, side, rng.randf_range(0.75, 1.2)), rng.randf() * TAU, Vector3.ONE * rng.randf_range(0.5, 0.8), 0.0])
		s += 0.7
	var by_rock := []  # ferns in the shelter of a waterfall's cliff
	for it in b.falls:
		for r: Array in it.rim(1.0):
			if rng.randf() < 0.06:
				by_rock.append([["fern", 0], r[0] + r[1] * rng.randf_range(0.35, 1.2), rng.randf() * TAU, Vector3.ONE * rng.randf_range(0.55, 0.95), 0.0])
	if _of.size() > 64:
		_of.clear()
	var kept := []
	for t: Array in out:
		var f := b.field(t[1], 6.0)
		if b.falls.any(func(it: LandBrooks.Fall) -> bool: return _at_fall(it, t[1])):  # (its own stones lie there)
			continue
		t.append(LandBrooks.Brook.along(b.land, f.y))
		kept.append(t)
	for t: Array in by_rock:
		t.append(LandBrooks.Brook.along(b.land, b.field(t[1], 9.0).y))
		kept.append(t)
	_of[b] = kept
	return kept


static func _at_fall(it: LandBrooks.Fall, p: Vector2) -> bool:
	var s := it.side(p) / it.size
	return it.holds(p) or absf(s.x) < float(it.info.half) + 0.6 and s.y > -1.6 and s.y < float(it.info.foot[2]) + 1.4


static func _stone(out: Array, rng: RandomNumberGenerator, p: Vector2, size: float) -> void:
	out.append([["stone" if size > 0.46 else "pebble", rng.randi() % 4], p, rng.randf() * TAU, Vector3(size, size * rng.randf_range(0.7, 1.0), size * rng.randf_range(0.75, 1.0)), size * 0.06])


static func _half(b: LandBrooks.Brook, s: float) -> float:
	var i := clampi(int(s), 0, b.path.size() - 2)
	return lerpf(b.half[i], b.half[i + 1], clampf(s - i, 0.0, 1.0))


## A place so far up the brook, on one side of it, so far from the water's edge (into it: less than 0).
static func _place(b: LandBrooks.Brook, s: float, side: float, off: float) -> Vector2:
	var i := clampi(int(s), 0, b.path.size() - 2)
	var way := (b.path[i + 1] - b.path[i]).normalized()
	return b.path[i].lerp(b.path[i + 1], clampf(s - i, 0.0, 1.0)) + Vector2(-way.y, way.x) * side * (_half(b, s) + off)
