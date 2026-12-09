class_name Mountains
extends RefCounted
## Mountain massifs: a few huge, distinct mountains (150-250 tiles across, two or three
## times the home town) rather than scattered rocks. One smooth large-scale noise field
## decides where they are; wherever it passes a threshold the ground is solid mountain
## (Tile.ROCK, impassable, mined at its faces). The same field gives the height of the
## mountain at any point, which MountainMesh draws as one continuous surface: sheer
## cliffs at the edge rising to ridges and peaks. Narrow valleys notch into the
## flanks; caves and mines open at the foot of the cliffs (see Pois).
##
## Everything here is a pure function of the world seed (no tile lookups), so it can be
## used by the generator, the POI placer and the renderer without any cycles.

var threshold := 0.3  # field value where mountain starts
var town_clear := 190.0  # no mountains within this many tiles of the home town
var valley_width := 0.035
var valley_depth := 0.3  # valleys only notch the flanks (field below threshold + this)
var foothill := 0.11  # the Hills biome reaches this far (in field units) below the threshold
var core := 0.38  # field above threshold + this is the Stone Peaks
var cliff := 100.0  # height of the cliff band at the mountain's edge (screen pixels)
var rise := 280.0  # how much further it climbs to the core
var core_span := 0.5  # field range over which it climbs
var max_town_distance := 400.0  # every home town has a mountain within this many tiles (about two or three minutes' walk)
var _bump_at := Vector2.ZERO  # a mountain added near the town when the noise left none close
var _bump_on := false
var continent: ContinentLayout = null

# Biome scale 2 (new worlds): winding mountain bands instead of blobs (see _depth). Saves from before keep the blobs.
var _ranges := false
var _unit := 150.0  # tiles of depth per field unit
var _bump_dir := Vector2.RIGHT
var _bump_half := 330.0
var _bump_reach := 0.0
var _bump_reach2 := 0.0  # (squared) distance from the bump's centre beyond which it cannot be rock
var _bump_hw := 70.0

var _massif := FastNoiseLite.new()
var _ridge := FastNoiseLite.new()
var _rough := FastNoiseLite.new()
var _valley := FastNoiseLite.new()
var _crag := FastNoiseLite.new()


func _init(world_seed: int, cfg: Dictionary, p_continent: ContinentLayout = null) -> void:
	continent = p_continent
	threshold = GameData.num(cfg, "threshold", threshold)
	town_clear = GameData.num(cfg, "town_clear", town_clear)
	valley_width = GameData.num(cfg, "valley_width", valley_width)
	valley_depth = GameData.num(cfg, "valley_depth", valley_depth)
	foothill = GameData.num(cfg, "foothill", foothill)
	core = GameData.num(cfg, "core", core)
	cliff = GameData.num(cfg, "cliff", cliff)
	rise = GameData.num(cfg, "rise", rise)
	core_span = GameData.num(cfg, "core_span", core_span)
	_setup(_massif, world_seed + 424243, GameData.num(cfg, "frequency", 0.0032), int(cfg.get("octaves", 4)), FastNoiseLite.TYPE_SIMPLEX_SMOOTH)
	_setup(_ridge, world_seed + 8191, GameData.num(cfg, "ridge_frequency", 0.035), 3, FastNoiseLite.TYPE_SIMPLEX_SMOOTH)
	_setup(_rough, world_seed + 1237, GameData.num(cfg, "rough_frequency", 0.22), 2, FastNoiseLite.TYPE_SIMPLEX)
	_setup(_valley, world_seed + 77377, GameData.num(cfg, "valley_frequency", 0.007), 2, FastNoiseLite.TYPE_SIMPLEX_SMOOTH)
	_setup(_crag, world_seed + 5557, GameData.num(cfg, "crag_frequency", 0.085), 3, FastNoiseLite.TYPE_SIMPLEX_SMOOTH)
	max_town_distance = GameData.num(cfg, "max_town_distance", max_town_distance)
	if continent != null and (cfg.has("continent_ranges") or cfg.has("ranges")):
		_setup_continent_ranges(world_seed, cfg)
	elif WorldGenerator.biome_scale >= 2 and cfg.has("ranges"):
		_setup_ranges(world_seed, cfg)
	_ensure_near_mountain(world_seed)


static func _setup(n: FastNoiseLite, s: int, freq: float, octaves: int, kind: int) -> void:
	n.seed = s
	n.noise_type = kind
	n.frequency = freq
	n.fractal_type = FastNoiseLite.FRACTAL_FBM
	n.fractal_octaves = octaves


## The large-scale massif field at a point (cell-centre coordinates). Above `threshold`
## is mountain.
func field(x: float, y: float) -> float:
	if _ranges:
		return threshold + _depth(x, y) / _unit
	var n := _massif.get_noise_2d(x, y)
	var d := sqrt(x * x + y * y)
	if d < town_clear:
		n -= sqrt(1.0 - d / town_clear) * 1.6 + 0.05  # a smooth clearing round the home town
	if _bump_on:
		var bd := Vector2(x, y) - _bump_at
		n += (threshold + 0.7) * exp(-bd.length_squared() / (2.0 * 62.0 * 62.0))
	return n


## True for biome scale 2 worlds (winding ranges instead of blobs).
func is_ranged() -> bool:
	return _ranges


## Is this cell solid mountain?
func is_rock(cell: Vector2i) -> bool:
	if _ranges:
		return _depth(float(cell.x), float(cell.y)) > 0.0
	return _rock(cell)


## The cell is solid rock (a pure function of the seed).
func _rock(cell: Vector2i, _unused: bool = true) -> bool:
	var x := float(cell.x)
	var y := float(cell.y)
	var f := field(x, y)
	if f <= threshold:
		return false
	if f < threshold + valley_depth and absf(_valley.get_noise_2d(x, y)) < valley_width:
		return false
	return true


## Is this cell in or beside a range (within `margin` tiles of its edge)? Ground there is kept dry, so a lake cannot
## close an inlet or a pass. Always false for the old blobs.
func near_range(cell: Vector2i, margin: float = 24.0) -> bool:
	return _ranges and _depth(float(cell.x), float(cell.y)) > -margin


## How far into mountain country a cell is: 0 = open land, 1 = Hills foothills, 2 = the
## mountain itself, 3 = the Stone Peaks (core).
func zone(cell: Vector2i) -> int:
	var f := field(float(cell.x), float(cell.y))
	if f > threshold + core:
		return 3
	if f > threshold:
		return 2
	if f > threshold - foothill:
		return 1
	return 0


## Height of the mountain at a point, in screen pixels (before masking out valleys, the
## hero's own clearings and so on: the mesh does that with the real tile data).
func height(x: float, y: float) -> float:
	var mm := field(x, y) - threshold
	if mm <= 0.0:
		return 0.0
	var base := cliff * pow(smoothstep(0.0, 0.025, mm), 0.8) + rise * pow(clampf(mm / core_span, 0.0, 1.0), 0.85)
	var crest := 1.0 - absf(_ridge.get_noise_2d(x, y))  # sharp ridge lines
	crest = pow(crest, 1.3)
	var h := base * (0.72 + 0.5 * crest)  # rounded massifs with ridges, as in the approved voxel mountain
	# Crags: medium-scale broken rock, strongest on the heights.
	var crag := 1.0 - absf(_crag.get_noise_2d(x, y))
	h += (crag * crag - 0.5) * 34.0 * smoothstep(0.0, 0.08, mm)
	h += _rough.get_noise_2d(x, y) * 10.0 * smoothstep(0.0, 0.06, mm)
	return maxf(0.0, h)


## A cheap grain value (-1..1) for colouring rock.
func grain(x: float, y: float, z: float) -> float:
	return _rough.get_noise_3d(x * 1.7, y * 1.7, z * 0.05)


## The nearest mountain cell to `from` within `max_dist`, sampled coarsely (the hero
## "has heard of" mountains in that direction). Returns (99999, 99999) if none.
## `accept` (optional, cell -> bool) skips rock that doesn't suit (e.g. rock on a town's land).
func nearest_rock(from: Vector2i, max_dist: int = 500, step: int = 8, accept: Callable = Callable()) -> Vector2i:
	var best := Vector2i(99999, 99999)
	var best_d := INF
	for r in range(step, max_dist, step):
		if float(r) > best_d + step:
			break
		var n := maxi(8, int(TAU * r / step))
		for i in n:
			var a := TAU * i / n
			var c := from + Vector2i(roundi(cos(a) * r), roundi(sin(a) * r))
			if is_rock(c) and (not accept.is_valid() or bool(accept.call(c))):
				var d := Vector2(c - from).length()
				if d < best_d:
					best_d = d
					best = c
	return best


## If the noise puts no mountain within `max_town_distance` of the home town, raise one in a
## seed-chosen direction just beyond the cleared ring, so no hero has a long trek to the hills.
func _ensure_near_mountain(world_seed: int) -> void:
	if continent != null:
		_bump_at = Vector2(continent.starter_mountain_center)
		_bump_on = false  # Starter Mountain is stamped directly via continent.starter_mountain_sdf()
		return
	var r := nearest_rock(Vector2i.ZERO, int(max_town_distance), 8)
	if r != Vector2i(99999, 99999):
		return
	var rng := RandomNumberGenerator.new()
	rng.seed = world_seed * 7919 + 13
	var ang := rng.randf() * TAU
	if _ranges:
		for _try in 24:  # a direction where the bump does not run into a natural range
			_bump_at = Vector2(cos(ang), sin(ang)) * (town_clear + 130.0)
			_bump_dir = Vector2(-sin(ang), cos(ang)).rotated((rng.randf() - 0.5) * 0.8)  # runs across the line of sight
			var clear := true
			for k in range(-9, 10):
				for off: float in [-220.0, -110.0, 0.0, 110.0, 220.0]:
					var pt: Vector2 = _bump_at + _bump_dir * (k * 36.0) + _bump_dir.orthogonal() * off
					if _depth(pt.x, pt.y) > -90.0:
						clear = false
			if clear:
				break
			ang = rng.randf() * TAU
		_bump_reach = _bump_half + _bump_hw + 10.0
		_bump_reach2 = _bump_reach * _bump_reach
		_bump_on = true
		return
	_bump_at = Vector2(cos(ang), sin(ang)) * (town_clear + 75.0)
	_bump_on = true


## Distance from the home town to the nearest mountain (tests and tools).
func town_distance() -> float:
	var r := nearest_rock(Vector2i.ZERO, 3000, 8)
	return 99999.0 if r == Vector2i(99999, 99999) else Vector2(r).length()


# --- Ranges (biome scale 2) ---------------------------------------------------------------------------------
# Winding bands from noise, no features to search. Two low-frequency, domain-warped noises L1 and L2 each give a
# network of winding lines (their zero contours); a band is where |L| is small, so it follows the line, bends,
# and forks and crosses where lines meet at saddles or L1's and L2's bands cross. A mask noise M thins the bands out
# to nothing in places (so the network falls apart into separate chains; L1 lives where M is high, L2 where it is low)
# and widens or narrows them. A higher octave roughens the edges into lobes. A gap noise G cuts a pass wherever it
# crosses zero, which happens every ~1000 tiles along any line. Depth is in tiles (positive in rock, about a signed
# distance near the edge); the old `field`, `zone` and `height` read it through `threshold + depth / _unit`.

var _n1 := FastNoiseLite.new()
var _n2 := FastNoiseLite.new()
var _nm := FastNoiseLite.new()
var _ng := FastNoiseLite.new()
var _nr := FastNoiseLite.new()
var _w1 := 0.1  # band half width in noise units at full mask, L1 and L2
var _w2 := 0.1
var _k1 := 3000.0  # tiles per noise unit (so a band is about 2 * w * k wide)
var _k2 := 3000.0
var _m0 := -0.2  # mask: bands start to exist where M passes this, and are full 'mask_span' later
var _ms := 0.6
var _g_half := 0.05  # pass half width in G units
var _kg := 1500.0
var _rough_amp := 50.0
var _edge_margin := 130.0
var _drop := 160.0  # tiles the depth sinks where the mask has switched a line off (no hairline of foothills along it)
var _slope := 5.0  # most depth changes per tile of distance (bounds the far-block shortcut in _depth)
## The last 64-tile block asked about, as block key * 2 + is-far. One int on purpose: threads share it, and
## swapping an array between them could free it under a reader (a crash).
var _far_memo := 1 << 62


func _setup_ranges(world_seed: int, cfg: Dictionary) -> void:
	var rc: Dictionary = cfg.get("ranges", {})
	_ranges = true
	_unit = GameData.num(rc, "depth_unit", _unit)
	foothill = GameData.num(rc, "foothill", foothill)
	core = GameData.num(rc, "core", core)
	var wf := GameData.num(rc, "warp_freq", 0.0003)
	var wa := GameData.num(rc, "warp_amp", 700.0)
	_setup(_n1, world_seed + 90051, GameData.num(rc, "line_freq", 0.00022), int(rc.get("line_octaves", 2)), FastNoiseLite.TYPE_SIMPLEX_SMOOTH)
	_setup(_n2, world_seed + 90052, GameData.num(rc, "line_freq2", 0.00027), int(rc.get("line_octaves", 2)), FastNoiseLite.TYPE_SIMPLEX_SMOOTH)
	for n in [_n1, _n2]:
		var nn: FastNoiseLite = n
		nn.fractal_gain = 0.45
		nn.domain_warp_enabled = true
		nn.domain_warp_type = FastNoiseLite.DOMAIN_WARP_SIMPLEX
		nn.domain_warp_amplitude = wa
		nn.domain_warp_frequency = wf
		nn.domain_warp_fractal_type = FastNoiseLite.DOMAIN_WARP_FRACTAL_PROGRESSIVE
		nn.domain_warp_fractal_octaves = int(rc.get("warp_octaves", 2))
	_nm.seed = world_seed + 90053
	_setup(_nm, world_seed + 90053, GameData.num(rc, "mask_freq", 0.00017), 1, FastNoiseLite.TYPE_SIMPLEX_SMOOTH)
	_setup(_ng, world_seed + 90054, GameData.num(rc, "gap_freq", 0.0007), 1, FastNoiseLite.TYPE_SIMPLEX_SMOOTH)
	_setup(_nr, world_seed + 90055, GameData.num(rc, "rough_freq", 0.002), 3, FastNoiseLite.TYPE_SIMPLEX_SMOOTH)
	_nr.fractal_lacunarity = 2.6
	_nr.fractal_gain = 0.55
	_w1 = GameData.num(rc, "width1", _w1)
	_w2 = GameData.num(rc, "width2", _w2)
	_k1 = GameData.num(rc, "scale1", _k1)
	_k2 = GameData.num(rc, "scale2", _k2)
	_m0 = GameData.num(rc, "mask_start", _m0)
	_ms = GameData.num(rc, "mask_span", _ms)
	_g_half = GameData.num(rc, "gap_half", _g_half)
	_kg = GameData.num(rc, "gap_scale", _kg)
	_rough_amp = GameData.num(rc, "rough", _rough_amp)
	_slope = GameData.num(rc, "slope_bound", _slope)
	_drop = GameData.num(rc, "mask_drop", _drop)


func _setup_continent_ranges(world_seed: int, cfg: Dictionary) -> void:
	var rc: Dictionary = cfg.get("continent_ranges", cfg.get("ranges", {}))
	_ranges = true
	var fwd_scale := float(continent.world_size) / 2000.0
	var inv_scale := 2000.0 / float(continent.world_size)
	_unit = GameData.num(rc, "depth_unit", 65.0) * fwd_scale
	foothill = GameData.num(rc, "foothill", foothill)
	core = GameData.num(rc, "core", core)
	var wf := GameData.num(rc, "warp_freq", 0.00135) * inv_scale
	var wa := GameData.num(rc, "warp_amp", 215.0) * fwd_scale
	_setup(_n1, world_seed + 90051, GameData.num(rc, "line_freq", 0.00105) * inv_scale, int(rc.get("line_octaves", 2)), FastNoiseLite.TYPE_SIMPLEX_SMOOTH)
	_setup(_n2, world_seed + 90052, GameData.num(rc, "line_freq2", 0.00128) * inv_scale, int(rc.get("line_octaves", 2)), FastNoiseLite.TYPE_SIMPLEX_SMOOTH)
	for n in [_n1, _n2]:
		var nn: FastNoiseLite = n
		nn.fractal_gain = 0.45
		nn.domain_warp_enabled = true
		nn.domain_warp_type = FastNoiseLite.DOMAIN_WARP_SIMPLEX
		nn.domain_warp_amplitude = wa
		nn.domain_warp_frequency = wf
		nn.domain_warp_fractal_type = FastNoiseLite.DOMAIN_WARP_FRACTAL_PROGRESSIVE
		nn.domain_warp_fractal_octaves = int(rc.get("warp_octaves", 2))
	_nm.seed = world_seed + 90053
	_setup(_nm, world_seed + 90053, GameData.num(rc, "mask_freq", 0.00088) * inv_scale, 1, FastNoiseLite.TYPE_SIMPLEX_SMOOTH)
	_setup(_ng, world_seed + 90054, GameData.num(rc, "gap_freq", 0.00245) * inv_scale, 1, FastNoiseLite.TYPE_SIMPLEX_SMOOTH)
	_setup(_nr, world_seed + 90055, GameData.num(rc, "rough_freq", 0.0075) * inv_scale, 3, FastNoiseLite.TYPE_SIMPLEX_SMOOTH)
	_nr.fractal_lacunarity = 2.5
	_nr.fractal_gain = 0.55
	_w1 = GameData.num(rc, "width1", 0.096)
	_w2 = GameData.num(rc, "width2", 0.096)
	_k1 = GameData.num(rc, "scale1", 680.0) * fwd_scale
	_k2 = GameData.num(rc, "scale2", 680.0) * fwd_scale
	_m0 = GameData.num(rc, "mask_start", -0.22)
	_ms = GameData.num(rc, "mask_span", 0.60)
	_g_half = GameData.num(rc, "gap_half", 0.055)
	_kg = GameData.num(rc, "gap_scale", 460.0) * fwd_scale
	_rough_amp = GameData.num(rc, "rough", 24.0) * fwd_scale
	_slope = GameData.num(rc, "slope_bound", 5.5)
	_drop = GameData.num(rc, "mask_drop", 95.0) * fwd_scale
	_edge_margin = maxf(46.0, 48.0 * fwd_scale)


## Signed depth in tiles: positive inside a range, negative outside (about -1000 when far from any). A pure
## function of the seed.
func _depth(x: float, y: float) -> float:
	if continent != null and (x >= float(Dungeons.BASE_X) or x <= float(Upstairs.UP_X)):
		return -1000.0
	var coast_d := 1000.0
	if continent != null:
		coast_d = continent.coast_sdf(x, y)
		if coast_d < -40.0:
			return -1000.0

	var depth := -1000.0
	var bk := (floori(x) >> 6) * 262144 + (floori(y) >> 6)
	var memo := _far_memo
	var far: bool
	if memo == bk * 2 or memo == bk * 2 + 1:
		far = memo == bk * 2 + 1
	else:
		var cx := float((floori(x) >> 6) * 64 + 32)
		var cy := float((floori(y) >> 6) * 64 + 32)
		var cub := maxf((_w1 - absf(_n1.get_noise_2d(cx, cy))) * _k1, (_w2 - absf(_n2.get_noise_2d(cx, cy))) * _k2)
		far = cub < -(_edge_margin + 46.0 * _slope)
		_far_memo = bk * 2 + int(far)
	if not far:
		var l1 := _n1.get_noise_2d(x, y)
		var l2 := _n2.get_noise_2d(x, y)
		var ub := maxf((_w1 - absf(l1)) * _k1, (_w2 - absf(l2)) * _k2)
		if ub > -_edge_margin:
			var m := _nm.get_noise_2d(x, y)
			var f1 := smoothstep(_m0, _m0 + _ms, m)
			var f2 := smoothstep(_m0, _m0 + _ms, -m)
			depth = maxf((_w1 * f1 - absf(l1)) * _k1 - _drop * (1.0 - f1), (_w2 * f2 - absf(l2)) * _k2 - _drop * (1.0 - f2))
			if depth > -_edge_margin:
				depth = minf(depth, (absf(_ng.get_noise_2d(x, y)) - _g_half) * _kg)
				var fade := 1.0 - smoothstep(_edge_margin * 0.5, _edge_margin, absf(depth))
				if fade > 0.0:
					depth += _nr.get_noise_2d(x, y) * _rough_amp * fade
			else:
				depth = -_edge_margin
	if _bump_on and (x - _bump_at.x) * (x - _bump_at.x) + (y - _bump_at.y) * (y - _bump_at.y) < _bump_reach2:
		var p := Vector2(x, y) - _bump_at
		var tb := clampf(p.dot(_bump_dir), -_bump_half, _bump_half)
		depth = maxf(depth, _bump_hw - (p - _bump_dir * tb).length())
	var d2 := x * x + y * y
	if d2 < (town_clear + 60.0) * (town_clear + 60.0):
		depth -= 300.0 * (1.0 - smoothstep(town_clear, town_clear + 60.0, sqrt(d2)))
		if continent != null and d2 < town_clear * town_clear:
			depth = minf(depth, -8.0)
	if continent != null:
		# Suppress natural mountain rock in ocean and within 16t of the ocean coast
		if coast_d < 34.0:
			depth -= (1.0 - smoothstep(16.0, 34.0, coast_d)) * 180.0
		if coast_d < 16.0:
			depth = minf(depth, coast_d - 20.0)
		# Clear 135t around the 2 non-home major cities (Desert & Swamp)
		for mc: Dictionary in continent.major_cities:
			var cc: Vector2i = mc["cell"]
			var cdx := x - float(cc.x)
			var cdy := y - float(cc.y)
			var cd2 := cdx * cdx + cdy * cdy
			if cd2 < 180.0 * 180.0:
				var cd := sqrt(cd2)
				depth -= 300.0 * (1.0 - smoothstep(135.0, 180.0, cd))
				if cd < 135.0:
					depth = minf(depth, -8.0)
		# Stamp guaranteed Starter Mountain near Home City (`<= 100t` from gate) while keeping `starter_mine_cell` and `+(0,1)` clear
		if coast_d >= 16.0:
			var sm := continent.starter_mountain_sdf(x, y)
			if sm > -50.0:
				depth = maxf(depth, sm)
		var mcell := continent.starter_mine_cell
		if x >= float(mcell.x) - 2.5 and x <= float(mcell.x) + 2.5 and y >= float(mcell.y) - 0.35 and y <= float(mcell.y) + 4.5:
			depth = minf(depth, -6.0)
	return depth
