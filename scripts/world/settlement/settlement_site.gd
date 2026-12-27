class_name SettlementSite
extends RefCounted
## The land a settlement is laid out on: a W x H patch with a height level (0-3) per cell, a
## water mask and a rock mask (1 = water / rock). SettlementLayout only reads these arrays,
## so a site can come from `synthetic()` (mock-ups, tests) or, later, be sampled from the
## real world generator and filled in with `set_cell()`.

var size: Vector2i
var height := PackedByteArray()
var water := PackedByteArray()
var rock := PackedByteArray()
## Which way rivers run (downstream), or zero when there is no river. Smelly trades go there.
var flow := Vector2.ZERO
var kind := "plain"
var desert := false  # it lies in the desert (asked for from layout version 9 on)


func _init(site_size: Vector2i) -> void:
	size = site_size
	var n := size.x * size.y
	height.resize(n)
	height.fill(0)
	water.resize(n)
	water.fill(0)
	rock.resize(n)
	rock.fill(0)


func idx(c: Vector2i) -> int:
	return c.y * size.x + c.x


func has(c: Vector2i) -> bool:
	return c.x >= 0 and c.y >= 0 and c.x < size.x and c.y < size.y


func is_land(i: int) -> bool:
	return water[i] == 0 and rock[i] == 0


func set_cell(c: Vector2i, level: int, is_water: bool, is_rock: bool) -> void:
	var i := idx(c)
	height[i] = clampi(level, 0, 3)
	water[i] = 1 if is_water else 0
	rock[i] = 1 if is_rock else 0


## A made-up site for mock-ups and tests. `site_kind`: plain (a low mound), river (a river
## crossing north to south), coast (sea along the east), hill (a terraced hill up to level 3),
## mountain (a rock wall along the north, land rising towards it).
static func synthetic(site_kind: String, site_size: Vector2i, seed_value: int) -> SettlementSite:
	var s := SettlementSite.new(site_size)
	s.kind = site_kind
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([seed_value, "site", site_kind])
	var noise := FastNoiseLite.new()
	noise.seed = rng.randi()
	noise.frequency = 0.03
	noise.fractal_octaves = 3
	var w := site_size.x
	var h := site_size.y
	var sc := float(mini(w, h))
	var c := Vector2(w, h) * 0.5
	var mound := c + Vector2.from_angle(rng.randf() * TAU) * sc * rng.randf_range(0.12, 0.2)
	var mound_r := sc * 0.09
	var mound_h := 1.7
	var river_x := w * rng.randf_range(0.4, 0.6)
	var river_phase := rng.randf() * TAU
	var river_w := maxf(4.0, sc * 0.035)
	var shore := w * 0.8
	match site_kind:
		"hill":
			mound = c + Vector2.from_angle(rng.randf() * TAU) * sc * 0.1
			mound_r = sc * 0.26
			mound_h = 6.0
		"coast":
			mound = Vector2(shore - sc * 0.14, c.y + rng.randf_range(-0.15, 0.15) * sc)
			mound_r = sc * 0.1
			mound_h = 2.6
		"river":
			s.flow = Vector2(0, 1)
			# keep the castle mound on one bank
			mound = Vector2(river_x + (sc * 0.17 if rng.randf() < 0.5 else -sc * 0.17), c.y + rng.randf_range(-0.1, 0.1) * sc)
		"mountain":
			mound_h = 0.0
	for y in h:
		for x in w:
			var i := y * w + x
			var p := Vector2(x, y)
			var n := noise.get_noise_2d(x, y)
			var f := maxf(0.0, 1.0 - p.distance_to(mound) / mound_r) * mound_h + n * 0.35
			if site_kind == "hill":
				f = minf(f, 3.5)  # a flat top: the plateau
			match site_kind:
				"river":
					var rx := river_x + sin(y * 6.0 / sc + river_phase) * sc * 0.07 + n * sc * 0.03
					if absf(x - rx) < river_w * 0.5:
						s.water[i] = 1
				"coast":
					if x > shore + n * sc * 0.08:
						s.water[i] = 1
				"mountain":
					var t := 1.0 - float(y) / h
					f = (t - 0.45) * 6.0 + n * 0.6
					if y < h * 0.15 + n * h * 0.06:
						s.rock[i] = 1
			if s.water[i] == 1:
				s.height[i] = 0
			elif s.rock[i] == 1:
				s.height[i] = 3
			else:
				s.height[i] = clampi(int(floor(f)), 0, 3)
	return s
