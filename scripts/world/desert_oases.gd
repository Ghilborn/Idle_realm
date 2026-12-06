class_name DesertOases
extends RefCounted
## Deterministic placement of rare lush oases (with sunken lakebeds and gradual organic
## greenery transitions), sparse iconic Joshua trees, and occasional sunken sandstone ruins
## inside deep Desert regions (tuned in data/desert.json). Pure, seeded, thread-safe and
## lazy-cached per macro grid cell so querying any world cell is O(1).

const DATA_PATH := "res://data/desert.json"
const CACHE_MAX := 16384

static var _data: Dictionary = {}

var _gen_ref: WeakRef
var _seed: int
var _oasis_spacing := 76
var _oasis_chance := 0.24
var _oasis_border_margin := 14
var _oasis_water_margin := 22.0
var _min_water_tiles := 75
var _pool_r_min := 4.2
var _pool_r_max := 6.4
var _pool_aspect_min := 0.68
var _pool_aspect_max := 1.0
var _pool_lobe_amp := 0.20
var _lakebed_depth_min := 0.88
var _lakebed_depth_max := 1.12
var _wet_bank_width := 0.45
var _turf_rim_min := 3.2
var _turf_rim_max := 4.6
var _turf_warp_amp := 1.55
var _palm_min := 7
var _palm_max := 11
var _palm_spacing := 2.5
var _palm_ring_min := 0.75
var _palm_ring_max := 4.2
var _joshua_halo_min_count := 1
var _joshua_halo_max_count := 3
var _joshua_halo_r_min := 5.2
var _joshua_halo_r_max := 10.8
var _joshua_spacing := 6.5
var _joshua_basin_spacing := 26
var _joshua_basin_chance := 0.16
var _reed_water_chance := 0.56
var _reed_bank_chance := 0.24
var _reed_fringe_chance := 0.06
var _fern_chance := 0.36
var _fern_sand_chance := 0.15

var _ruin_spacing := 65
var _ruin_chance := 0.20
var _ruin_border_margin := 12
var _ruin_oasis_margin := 16.0
var _ruin_water_margin := 18.0
var _ruin_types: Dictionary = {}
var _palm_weights: Dictionary = {}
var _joshua_weights: Dictionary = {}
var _undergrowth_weights: Dictionary = {}

var _moisture_warp := FastNoiseLite.new()
var _patch_noise := FastNoiseLite.new()

var _oasis_cache: Dictionary = {}  # Vector2i grid -> Dictionary (empty if none)
var _oasis_nb_cache: Dictionary = {}  # Vector2i grid -> Array of non-empty oases in its 3x3 grid neighbourhood
var _ruin_cache: Dictionary = {}  # Vector2i grid -> Dictionary (empty if none)
var _ruin_nb_cache: Dictionary = {}  # Vector2i grid -> Array of non-empty ruins in its 3x3 grid neighbourhood
var _joshua_basin_cache: Dictionary = {}  # Vector2i block -> Vector2i cell (or Vector2i(9999999, 0))
var _lock := Mutex.new()


static func data() -> Dictionary:
	if _data.is_empty():
		_data = GameData.load_json(DATA_PATH)
	return _data


static func reload_data() -> void:
	_data = GameData.load_json(DATA_PATH)


func _init(gen: WorldGenerator) -> void:
	_gen_ref = weakref(gen)
	_seed = gen.world_seed
	var cfg := data()
	var oc: Dictionary = cfg.get("oases", {})
	_oasis_spacing = maxi(32, int(oc.get("grid_spacing", 76)))
	_oasis_chance = GameData.num(oc, "chance", 0.24)
	_oasis_border_margin = int(oc.get("border_margin", 14))
	_oasis_water_margin = GameData.num(oc, "water_margin", 22.0)
	_min_water_tiles = int(oc.get("min_water_tiles", 75))
	var pr: Array = oc.get("pool_radius", [4.2, 6.4])
	_pool_r_min = float(pr[0])
	_pool_r_max = float(pr[1])
	var pa: Array = oc.get("pool_aspect", [0.68, 1.0])
	_pool_aspect_min = float(pa[0])
	_pool_aspect_max = float(pa[1])
	_pool_lobe_amp = GameData.num(oc, "pool_lobe_amp", 0.20)
	var ld: Array = oc.get("lakebed_depth", [0.88, 1.12])
	_lakebed_depth_min = float(ld[0])
	_lakebed_depth_max = float(ld[1])
	_wet_bank_width = GameData.num(oc, "wet_bank_width", 0.45)
	var tr: Array = oc.get("turf_rim", [3.2, 4.6])
	_turf_rim_min = float(tr[0])
	_turf_rim_max = float(tr[1])
	_turf_warp_amp = GameData.num(oc, "turf_warp_amp", 1.55)
	var pc: Array = oc.get("palm_count", [7, 11])
	_palm_min = int(pc[0])
	_palm_max = int(pc[1])
	_palm_spacing = GameData.num(oc, "palm_min_spacing", 2.5)
	_palm_ring_min = GameData.num(oc, "palm_ring_min", 0.75)
	_palm_ring_max = GameData.num(oc, "palm_ring_max", 4.2)
	var jc: Array = oc.get("joshua_halo_count", [1, 3])
	_joshua_halo_min_count = int(jc[0])
	_joshua_halo_max_count = int(jc[1])
	_joshua_halo_r_min = GameData.num(oc, "joshua_halo_min", 5.2)
	_joshua_halo_r_max = GameData.num(oc, "joshua_halo_max", 10.8)
	_joshua_spacing = GameData.num(oc, "joshua_min_spacing", 6.5)
	_joshua_basin_spacing = maxi(16, int(oc.get("joshua_basin_spacing", 26)))
	_joshua_basin_chance = GameData.num(oc, "joshua_basin_chance", 0.16)
	_reed_water_chance = GameData.num(oc, "reed_water_chance", 0.56)
	_reed_bank_chance = GameData.num(oc, "reed_bank_chance", 0.24)
	_reed_fringe_chance = GameData.num(oc, "reed_fringe_chance", 0.06)
	_fern_chance = GameData.num(oc, "fern_chance", 0.36)
	_fern_sand_chance = GameData.num(oc, "fern_sand_chance", 0.15)

	_moisture_warp.seed = _seed + 72001
	_moisture_warp.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	_moisture_warp.frequency = GameData.num(oc, "turf_warp_freq", 0.17)
	_moisture_warp.fractal_type = FastNoiseLite.FRACTAL_FBM
	_moisture_warp.fractal_octaves = 2

	_patch_noise.seed = _seed + 72017
	_patch_noise.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	_patch_noise.frequency = GameData.num(oc, "turf_patch_freq", 0.44)
	_patch_noise.fractal_type = FastNoiseLite.FRACTAL_FBM
	_patch_noise.fractal_octaves = 2

	var rc: Dictionary = cfg.get("ruins", {})
	_ruin_spacing = maxi(32, int(rc.get("grid_spacing", 65)))
	_ruin_chance = GameData.num(rc, "chance", 0.20)
	_ruin_border_margin = int(rc.get("border_margin", 12))
	_ruin_oasis_margin = GameData.num(rc, "oasis_margin", 16.0)
	_ruin_water_margin = GameData.num(rc, "water_margin", 18.0)
	_ruin_types = rc.get("types", {
		"ruin_tower": {"weight": 1.2, "footprint": [2, 2]},
		"ruin_arch_gate": {"weight": 1.1, "footprint": [3, 2]},
		"ruin_pyramid": {"weight": 0.9, "footprint": [3, 3]},
		"ruin_colonnade": {"weight": 1.0, "footprint": [3, 2]},
		"ruin_fallen_shrine": {"weight": 1.15, "footprint": [3, 2]},
	}).duplicate(true)
	# Also dynamically include any extra frames present in desert_ruins.json.
	if FileAccess.file_exists(TerrainArt.DESERT_RUIN_JSON):
		var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(TerrainArt.DESERT_RUIN_JSON))
		if parsed is Dictionary and (parsed as Dictionary).has("frames"):
			for k: String in parsed["frames"]:
				if not _ruin_types.has(k):
					_ruin_types[k] = {"weight": 1.0, "footprint": [2, 2]}
	var fc: Dictionary = cfg.get("flora", {})
	_palm_weights = fc.get("palms", {"palm_tall_a": 1.4, "palm_tall_b": 1.4, "palm_med": 1.2, "palm_short": 1.0})
	_joshua_weights = fc.get("joshua", {"joshua_a": 1.1, "joshua_b": 1.0})
	_undergrowth_weights = fc.get("oasis_undergrowth", {"fern": 2.0, "fern_b1": 1.6, "fern_b2": 1.4, "fern_b3": 1.4, "fiddlehead": 0.9, "bog_leaf": 1.0})


func _g() -> WorldGenerator:
	return _gen_ref.get_ref() as WorldGenerator


func _rand(key: Vector2i, salt: int) -> float:
	var h := hash([_seed, salt, key.x, key.y])
	return float(posmod(h, 1_000_003)) / 1_000_003.0


func _deep_desert(g: WorldGenerator, center: Vector2i, margin: int) -> bool:
	if g.biome_at(center) != WorldGenerator.Biome.DESERT:
		return false
	if g.dry_weight(center) > 0.05:
		return false
	if g.mountains != null and (g.mountains.is_rock(center) or g.mountains.near_range(center)):
		return false
	for d: Vector2i in [
		Vector2i(margin, 0), Vector2i(-margin, 0), Vector2i(0, margin), Vector2i(0, -margin),
		Vector2i(margin, margin), Vector2i(-margin, margin), Vector2i(margin, -margin), Vector2i(-margin, -margin),
	]:
		var c := center + d
		if g.biome_at(c) != WorldGenerator.Biome.DESERT:
			return false
		if g.mountains != null and g.mountains.is_rock(c):
			return false
	return true


func _oasis_in_grid(grid: Vector2i) -> Dictionary:
	_lock.lock()
	var cached: Variant = _oasis_cache.get(grid)
	_lock.unlock()
	if cached != null:
		return cached as Dictionary
	var g := _g()
	if g == null or g._scale < 3:
		return {}
	var res := {}
	if _rand(grid, 7101) < _oasis_chance:
		var margin := 14
		var span := maxi(1, _oasis_spacing - margin * 2)
		var ox := margin + int(_rand(grid, 7102) * span)
		var oy := margin + int(_rand(grid, 7103) * span)
		var center := grid * _oasis_spacing + Vector2i(ox, oy)
		if _deep_desert(g, center, _oasis_border_margin):
			var clear_water := g.water == null or g.water.depth(center.x, center.y, 0.0) < -_oasis_water_margin
			if clear_water and (g.town == null or not g.town.contains(center)):
				res = _build_oasis(grid, center)
	_lock.lock()
	if _oasis_cache.size() > CACHE_MAX:
		_oasis_cache.clear()
	_oasis_cache[grid] = res
	_lock.unlock()
	return res


func _build_oasis(grid: Vector2i, center: Vector2i) -> Dictionary:
	var pool_r := lerpf(_pool_r_min, _pool_r_max, _rand(grid, 7110))
	var aspect := lerpf(_pool_aspect_min, _pool_aspect_max, _rand(grid, 7111))
	var angle := _rand(grid, 7112) * PI
	var lobe_p1 := _rand(grid, 7113) * TAU
	var lobe_p2 := _rand(grid, 7114) * TAU
	var turf_rim := lerpf(_turf_rim_min, _turf_rim_max, _rand(grid, 7115))
	var lakebed_depth := lerpf(_lakebed_depth_min, _lakebed_depth_max, _rand(grid, 7116))
	# A pool of fewer than min_water_tiles tiles is widened until it has them.
	var shape := {"center": center, "pool_r": pool_r, "aspect": aspect, "cos_a": cos(angle), "sin_a": sin(angle), "lobe_p1": lobe_p1, "lobe_p2": lobe_p2}
	while _water_tiles(shape) < _min_water_tiles:
		shape["pool_r"] = float(shape["pool_r"]) * 1.03
	pool_r = shape["pool_r"]
	var outer_r := pool_r * (1.0 + _pool_lobe_amp * 1.4) + _wet_bank_width + turf_rim
	var o := {
		"grid": grid,
		"center": center,
		"pool_r": pool_r,
		"aspect": aspect,
		"cos_a": cos(angle),
		"sin_a": sin(angle),
		"lobe_p1": lobe_p1,
		"lobe_p2": lobe_p2,
		"lakebed_depth": lakebed_depth,
		"wet_bank": _wet_bank_width,
		"turf_rim": turf_rim,
		"outer_r": outer_r,
		"palms": {},
		"joshuas": {},
	}
	o["palms"] = _place_palms(grid, o)
	o["joshuas"] = _place_halo_joshuas(grid, o)
	return o


## How many tiles of a pool are water.
func _water_tiles(o: Dictionary) -> int:
	var c: Vector2i = o["center"]
	var r := ceili(float(o["pool_r"]) * (1.0 + _pool_lobe_amp)) + 1
	var count := 0
	for dy in range(-r, r + 1):
		for dx in range(-r, r + 1):
			if _shore_dist(o, Vector2(c + Vector2i(dx, dy))) < 0.0:
				count += 1
	return count


## Signed distance (in cells) from the oasis pool shoreline: <= 0 inside water, > 0 outside.
func _shore_dist(o: Dictionary, p: Vector2) -> float:
	var c: Vector2i = o["center"]
	var d := p - Vector2(c)
	var ca: float = o["cos_a"]
	var sa: float = o["sin_a"]
	var rx := d.x * ca + d.y * sa
	var ry := (-d.x * sa + d.y * ca) / float(o["aspect"])
	var r := sqrt(rx * rx + ry * ry)
	var ang := atan2(ry, rx)
	var lobe := 1.0 + _pool_lobe_amp * (0.65 * cos(2.0 * ang + float(o["lobe_p1"])) + 0.35 * cos(3.0 * ang + float(o["lobe_p2"])))
	return r - float(o["pool_r"]) * lobe


func _place_palms(grid: Vector2i, o: Dictionary) -> Dictionary:
	var palms: Dictionary = {}
	var target := _palm_min + int(_rand(grid, 7120) * float(_palm_max - _palm_min + 1))
	var center: Vector2i = o["center"]
	var search_r := ceili(float(o["outer_r"]) + 1.0)
	var cands: Array[Vector2i] = []
	for dy in range(-search_r, search_r + 1):
		for dx in range(-search_r, search_r + 1):
			var c := center + Vector2i(dx, dy)
			var sd := _shore_dist(o, Vector2(c))
			if sd >= _palm_ring_min and sd <= minf(_palm_ring_max, float(o["wet_bank"]) + float(o["turf_rim"])):
				cands.append(c)
	# Prefer inner moisture zone slightly so core palms frame the pool while a few outer palms straggle onto sandy fringe.
	cands.sort_custom(func(a: Vector2i, b: Vector2i) -> bool:
		var sa := _shore_dist(o, Vector2(a))
		var sb := _shore_dist(o, Vector2(b))
		return (_rand(a, 7131) + sa * 0.14) < (_rand(b, 7131) + sb * 0.14))
	var placed: Array[Vector2i] = []
	var min_d2 := _palm_spacing * _palm_spacing
	for c in cands:
		if placed.size() >= target:
			break
		var ok := true
		for p in placed:
			if Vector2(c - p).length_squared() < min_d2:
				ok = false
				break
		if not ok:
			continue
		placed.append(c)
		palms[c] = _pick_weighted(_palm_weights, _rand(c, 7133))
	return palms


## Places 1..3 sparse, well-spaced iconic Joshua trees in the outer sandy transition halo of an oasis.
func _place_halo_joshuas(grid: Vector2i, o: Dictionary) -> Dictionary:
	var joshuas: Dictionary = {}
	var target := _joshua_halo_min_count + int(_rand(grid, 7160) * float(_joshua_halo_max_count - _joshua_halo_min_count + 1))
	var center: Vector2i = o["center"]
	var search_r := ceili(float(o["outer_r"]) + _joshua_halo_r_max)
	var cands: Array[Vector2i] = []
	for dy in range(-search_r, search_r + 1):
		for dx in range(-search_r, search_r + 1):
			var c := center + Vector2i(dx, dy)
			var sd := _shore_dist(o, Vector2(c))
			if sd >= _joshua_halo_r_min and sd <= _joshua_halo_r_max:
				cands.append(c)
	cands.sort_custom(func(a: Vector2i, b: Vector2i) -> bool:
		return _rand(a, 7161) < _rand(b, 7161))
	var placed: Array[Vector2i] = []
	var min_d2 := _joshua_spacing * _joshua_spacing
	for c in cands:
		if placed.size() >= target:
			break
		var ok := true
		for p in placed:
			if Vector2(c - p).length_squared() < min_d2:
				ok = false
				break
		if not ok:
			continue
		placed.append(c)
		joshuas[c] = _pick_weighted(_joshua_weights, _rand(c, 7163))
	return joshuas


## Returns the oasis covering `cell` (within its outer turf rim + `pad` cells), or {}.
func oasis_near(cell: Vector2i, pad: float = 0.0) -> Dictionary:
	var g := _g()
	if g == null or g._scale < 3:
		return {}
	var grid := Vector2i(floori(float(cell.x) / float(_oasis_spacing)), floori(float(cell.y) / float(_oasis_spacing)))
	_lock.lock()
	var nbs: Variant = _oasis_nb_cache.get(grid)
	_lock.unlock()
	if nbs == null:
		var list: Array = []
		for dy in range(-1, 2):
			for dx in range(-1, 2):
				var o := _oasis_in_grid(Vector2i(grid.x + dx, grid.y + dy))
				if not o.is_empty():
					list.append(o)
		_lock.lock()
		if _oasis_nb_cache.size() > CACHE_MAX:
			_oasis_nb_cache.clear()
		_oasis_nb_cache[grid] = list
		_lock.unlock()
		nbs = list
	for o: Dictionary in (nbs as Array):
		var c: Vector2i = o["center"]
		var lim: float = float(o["outer_r"]) + pad
		if Vector2(cell - c).length_squared() <= lim * lim:
			return o
	return {}


## Returns the oasis if `cell` lies within its basin (water, wet shore, or moisture rim), else {}.
func oasis_at(cell: Vector2i) -> Dictionary:
	return oasis_near(cell, 1.0)


## Signed distance from the nearest oasis pool shoreline within `max_pad` cells, or 999.0 if far.
func oasis_shore_dist_at(cell: Vector2i, max_pad: float = 12.0) -> float:
	var o := oasis_near(cell, max_pad)
	if o.is_empty():
		return 999.0
	return _shore_dist(o, Vector2(cell))


## Positive water depth inside an oasis pool (in cells from shore), <= 0 outside.
func water_depth_at(cell: Vector2i) -> float:
	var o := oasis_near(cell, 0.0)
	if o.is_empty():
		return -1.0
	return -_shore_dist(o, Vector2(cell))


## Continuous sunken lakebed depression (in positive height levels, 0 at shoreline/outside,
## smoothly carving down to lakebed_depth ~0.88..1.12 levels at pool center). C1-smooth at the rim.
func basin_depth_at(p: Vector2) -> float:
	var cell := Vector2i(roundi(p.x), roundi(p.y))
	var o := oasis_near(cell, 1.5)
	if o.is_empty():
		return 0.0
	var sd := _shore_dist(o, p)
	if sd >= 0.25:
		return 0.0
	var r_eff := maxf(float(o["pool_r"]) * 0.90, 1.8)
	var t := clampf((0.25 - sd) / (r_eff + 0.25), 0.0, 1.0)
	var s := t * t * (3.0 - 2.0 * t)
	var bowl := 1.0 - (1.0 - s) * (1.0 - s)
	return bowl * float(o["lakebed_depth"])


func is_oasis_water(cell: Vector2i) -> bool:
	return water_depth_at(cell) > 0.0


func is_oasis_shore(cell: Vector2i) -> bool:
	var o := oasis_near(cell, 0.0)
	if o.is_empty():
		return false
	var sd := _shore_dist(o, Vector2(cell))
	return sd >= 0.0 and sd <= float(o["wet_bank"])


## Organic, noise-warped & patchy oasis moisture weight in [0, 1].
## Replaces any sharp solid oval border: forms irregular fingers right near the shoreline (0..2.2 cells)
## and breaks apart into sparse detached grassy tufts & patches (2.2..4.4 cells) with golden sand tonguing between!
func turf_weight_at(cell: Vector2i) -> float:
	var o := oasis_near(cell, 2.0)
	if o.is_empty():
		return 0.0
	var sd := _shore_dist(o, Vector2(cell))
	if sd <= 0.0:
		return 0.0
	var rim := float(o["turf_rim"])
	var max_reach := float(o["wet_bank"]) + rim + 1.2
	if sd >= max_reach:
		return 0.0
	var finger := _moisture_warp.get_noise_2d(float(cell.x), float(cell.y))  # -1..1
	var patch := _patch_noise.get_noise_2d(float(cell.x), float(cell.y)) * 0.5 + 0.5  # 0..1
	# Warp effective shoreline distance strongly so greenery forms organic fingers and coves.
	var warped_sd := sd - finger * _turf_warp_amp
	# Core moisture decay: strong in 0..2.2 cells, tapering smoothly through 2.2..4.5 cells.
	var base := 1.0 - smoothstep(0.6, rim + 0.7, warped_sd)
	# Break outer fringe into detached patchy tufts while keeping inner damp shore organic.
	var outer_t := smoothstep(1.2, 3.4, sd)
	var breakup := lerpf(0.75 + 0.25 * patch, smoothstep(0.32, 0.76, patch), outer_t)
	# Leave occasional small sandy cove kisses right at the water edge where finger < -0.55.
	var shore_sand := 1.0 - smoothstep(-0.45, -0.78, finger) * (1.0 - smoothstep(0.0, 1.3, sd))
	return clampf(base * breakup * shore_sand, 0.0, 1.0)


## Smooth monotonic radial moisture field in [0, 1] for continuous per-pixel shader dissolve
## (1.0 inside/along the shoreline, tapering smoothly to 0.0 well inside the padded oasis_grass halo).
func smooth_moisture_at(cell: Vector2i) -> float:
	var o := oasis_near(cell, 2.5)
	if o.is_empty():
		return 0.0
	var sd := _shore_dist(o, Vector2(cell))
	if sd <= 0.35:
		return 1.0
	var max_reach := float(o["wet_bank"]) + float(o["turf_rim"]) + 1.2
	if sd >= max_reach:
		return 0.0
	return 1.0 - smoothstep(0.35, max_reach, sd)


## Inner sunlit oasis turf core (soft melted oasis turf ground undertone strictly inside the dense grass core).
func is_oasis_turf(cell: Vector2i) -> bool:
	return turf_weight_at(cell) >= 0.62


## Outer detached sparse grass tufts zone (used for stray fern/scrub placement and test verification).
func is_oasis_sparse_tuft(cell: Vector2i) -> bool:
	var w := turf_weight_at(cell)
	return w >= 0.22 and w < 0.62


func is_oasis_palm(cell: Vector2i) -> bool:
	var o := oasis_near(cell, 1.0)
	if o.is_empty():
		return false
	return (o["palms"] as Dictionary).has(cell)


func oasis_palm_name(cell: Vector2i) -> String:
	var o := oasis_near(cell, 1.0)
	if o.is_empty():
		return ""
	return String((o["palms"] as Dictionary).get(cell, ""))


## Solitary basin Joshua tree cell for a macro block (or sentinel Vector2i(9999999, 0) if none).
func _joshua_in_basin_block(block: Vector2i) -> Vector2i:
	_lock.lock()
	var cached: Variant = _joshua_basin_cache.get(block)
	_lock.unlock()
	if cached != null:
		return cached as Vector2i
	var res := Vector2i(9999999, 0)
	var g := _g()
	if g != null and g._scale >= 3 and _rand(block, 7171) < _joshua_basin_chance:
		var pad := 4
		var span := maxi(1, _joshua_basin_spacing - pad * 2)
		var cell := block * _joshua_basin_spacing + Vector2i(pad + int(_rand(block, 7172) * span), pad + int(_rand(block, 7173) * span))
		if g.biome_at(cell) == WorldGenerator.Biome.DESERT and g.dry_weight(cell) <= 0.05 \
				and (g.mountains == null or not g.mountains.is_rock(cell)) \
				and (g.water == null or g.water.depth(cell.x, cell.y, 0.0) < -6.0) \
				and oasis_near(cell, 11.0).is_empty() and ruin_near(cell, 4).is_empty():
			# Only place on low flat desert basins (pure noise check; zero circular dependency).
			var flat_ok := g.desert_dunes == null or g.desert_dunes.raw_dune_height(Vector2(cell)) <= 0.28
			if flat_ok:
				res = cell
	_lock.lock()
	if _joshua_basin_cache.size() > CACHE_MAX:
		_joshua_basin_cache.clear()
	_joshua_basin_cache[block] = res
	_lock.unlock()
	return res


## True for sparse iconic Joshua trees (outer oasis halo & flat desert basins; never dense groves).
func is_joshua_tree(cell: Vector2i) -> bool:
	var o := oasis_near(cell, _joshua_halo_r_max + 1.0)
	if not o.is_empty() and (o["joshuas"] as Dictionary).has(cell):
		return true
	var b := Vector2i(floori(float(cell.x) / float(_joshua_basin_spacing)), floori(float(cell.y) / float(_joshua_basin_spacing)))
	return _joshua_in_basin_block(b) == cell


func joshua_tree_name(cell: Vector2i) -> String:
	var o := oasis_near(cell, _joshua_halo_r_max + 1.0)
	if not o.is_empty() and (o["joshuas"] as Dictionary).has(cell):
		return String((o["joshuas"] as Dictionary)[cell])
	var b := Vector2i(floori(float(cell.x) / float(_joshua_basin_spacing)), floori(float(cell.y) / float(_joshua_basin_spacing)))
	if _joshua_in_basin_block(b) == cell:
		return _pick_weighted(_joshua_weights, _rand(cell, 7175))
	return ""


## Reused swamp reeds along oasis shallows, wet bank, and occasional strays on damp sandy fringe.
func is_oasis_reed(cell: Vector2i) -> bool:
	var o := oasis_near(cell, 2.0)
	if o.is_empty():
		return false
	if (o["palms"] as Dictionary).has(cell):
		return false
	var sd := _shore_dist(o, Vector2(cell))
	if sd < 0.0 and sd >= -1.35:
		return _rand(cell, 7141) < _reed_water_chance
	if sd >= 0.0 and sd <= 1.35:
		return _rand(cell, 7141) < _reed_bank_chance
	if sd > 1.35 and sd <= 2.9:
		return _rand(cell, 7141) < _reed_fringe_chance
	return false


## Reused swamp ferns clustering around palms/turf AND spilling directly onto golden sand out to ~5.8 cells
## so greenery feathers organically out into the desert!
func is_oasis_fern(cell: Vector2i) -> bool:
	var o := oasis_near(cell, 3.5)
	if o.is_empty():
		return false
	if is_oasis_palm(cell) or is_oasis_reed(cell):
		return false
	var sd := _shore_dist(o, Vector2(cell))
	if sd <= 0.05 or sd > 5.8:
		return false
	var g := _g()
	if g != null:
		var t := g.tile_at(cell)
		if t != WorldGenerator.Tile.GRASS and t != WorldGenerator.Tile.SAND:
			return false
	var tw := turf_weight_at(cell)
	var chance := 0.0
	if tw >= 0.62:
		chance = _fern_chance
	elif sd <= 5.8:
		# Stray ferns growing directly out of golden sand, tapering gently outward!
		var falloff := 1.0 - smoothstep(1.2, 5.8, sd)
		chance = lerpf(_fern_sand_chance * falloff, _fern_chance * 0.72, clampf(tw / 0.62, 0.0, 1.0))
	# Cluster boost right beside palm trunks.
	var palms: Dictionary = o["palms"]
	for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
		if palms.has(cell + d):
			chance = minf(0.68, chance + 0.18)
			break
	return _rand(cell, 7151) < chance


func oasis_fern_name(cell: Vector2i) -> String:
	return _pick_weighted(_undergrowth_weights, _rand(cell, 7152))


## Finds the nearest valid oasis to `from` within `max_radius` cells (for CLI dev helpers & tests).
func nearest_oasis(from: Vector2i, max_radius: int = 3600) -> Dictionary:
	var gx0 := floori(float(from.x) / float(_oasis_spacing))
	var gy0 := floori(float(from.y) / float(_oasis_spacing))
	var max_rings := maxi(1, ceili(float(max_radius) / float(_oasis_spacing)))
	var best := {}
	var best_d2 := INF
	for r in range(0, max_rings + 1):
		for dy in range(-r, r + 1):
			for dx in range(-r, r + 1):
				if r > 0 and absi(dx) != r and absi(dy) != r:
					continue
				var o := _oasis_in_grid(Vector2i(gx0 + dx, gy0 + dy))
				if o.is_empty():
					continue
				var d2 := Vector2((o["center"] as Vector2i) - from).length_squared()
				if d2 < best_d2:
					best_d2 = d2
					best = o
		if not best.is_empty() and float(r * _oasis_spacing) * float(r * _oasis_spacing) > best_d2:
			break
	return best


# --- Occasional Sunken Sandstone Ruins ------------------------------------------------------------

func _ruin_in_grid(grid: Vector2i) -> Dictionary:
	_lock.lock()
	var cached: Variant = _ruin_cache.get(grid)
	_lock.unlock()
	if cached != null:
		return cached as Dictionary
	var g := _g()
	if g == null or g._scale < 3:
		return {}
	var res := {}
	if _rand(grid, 7301) < _ruin_chance:
		var margin := 10
		var span := maxi(1, _ruin_spacing - margin * 2)
		var ox := margin + int(_rand(grid, 7302) * span)
		var oy := margin + int(_rand(grid, 7303) * span)
		var anchor := grid * _ruin_spacing + Vector2i(ox, oy)
		if _deep_desert(g, anchor, _ruin_border_margin):
			var clear_water := g.water == null or g.water.depth(anchor.x, anchor.y, 0.0) < -_ruin_water_margin
			var clear_oasis := oasis_near(anchor, _ruin_oasis_margin).is_empty()
			var clear_corrupted := _clear_of_corrupted_oasis(g, anchor, 48.5)
			if clear_water and clear_oasis and clear_corrupted and (g.town == null or not g.town.contains(anchor)):
				var kind := _pick_ruin_type(_rand(grid, 7304))
				var spec: Dictionary = _ruin_types.get(kind, {})
				var fp_arr: Array = spec.get("footprint", [2, 2])
				var fp := Vector2i(maxi(1, int(fp_arr[0])), maxi(1, int(fp_arr[1])))
				var rect := Rect2i(anchor - Vector2i(fp.x / 2, fp.y / 2), fp)
				res = {"grid": grid, "anchor": anchor, "type": kind, "footprint": fp, "rect": rect}
	_lock.lock()
	if _ruin_cache.size() > CACHE_MAX:
		_ruin_cache.clear()
	_ruin_cache[grid] = res
	_lock.unlock()
	return res


## True when `anchor` lies at least `min_dist` cells away from every Corrupted Oasis POI center & crater bowl.
func _clear_of_corrupted_oasis(g: WorldGenerator, anchor: Vector2i, min_dist: float) -> bool:
	if g.pois == null:
		return true
	var base_reg := g.pois.region_of(anchor)
	var rsz := g.pois.region
	var pad := ceili(min_dist) + 12
	var lx := posmod(anchor.x, rsz)
	var ly := posmod(anchor.y, rsz)
	var rx_min := -1 if lx < pad else 0
	var rx_max := 1 if lx > rsz - pad else 0
	var ry_min := -1 if ly < pad else 0
	var ry_max := 1 if ly > rsz - pad else 0
	var d2 := min_dist * min_dist
	for dry in range(ry_min, ry_max + 1):
		for drx in range(rx_min, rx_max + 1):
			var ro := g.pois.rolled(base_reg + Vector2i(drx, dry))
			if String(ro.get("type", "")) == "corrupted_oasis":
				var co_ctr: Vector2i = ro["center"]
				var bowl_ctr := Vector2(co_ctr) + DesertDunes.CRATER_BOWL_OFFSET
				if Vector2(anchor - co_ctr).length_squared() < d2 or (Vector2(anchor) - bowl_ctr).length_squared() < d2:
					return false
	return true


func _pick_ruin_type(r: float) -> String:
	var total := 0.0
	for k: String in _ruin_types:
		total += float((_ruin_types[k] as Dictionary).get("weight", 1.0))
	var x := r * maxf(total, 0.001)
	var last := "ruin_tower"
	for k: String in _ruin_types:
		last = k
		x -= float((_ruin_types[k] as Dictionary).get("weight", 1.0))
		if x < 0.0:
			return k
	return last


## Returns the ruin covering `cell` within `rect.grow(pad)`, or {}.
func ruin_near(cell: Vector2i, pad: int = 0) -> Dictionary:
	var g := _g()
	if g == null or g._scale < 3:
		return {}
	var grid := Vector2i(floori(float(cell.x) / float(_ruin_spacing)), floori(float(cell.y) / float(_ruin_spacing)))
	_lock.lock()
	var nbs: Variant = _ruin_nb_cache.get(grid)
	_lock.unlock()
	if nbs == null:
		var list: Array = []
		for dy in range(-1, 2):
			for dx in range(-1, 2):
				var ru := _ruin_in_grid(Vector2i(grid.x + dx, grid.y + dy))
				if not ru.is_empty():
					list.append(ru)
		_lock.lock()
		if _ruin_nb_cache.size() > CACHE_MAX:
			_ruin_nb_cache.clear()
		_ruin_nb_cache[grid] = list
		_lock.unlock()
		nbs = list
	for ru: Dictionary in (nbs as Array):
		var r: Rect2i = (ru["rect"] as Rect2i).grow(pad)
		if r.has_point(cell):
			return ru
	return {}


## Returns the ruin dictionary if `cell` lies in its blocking footprint, else {}.
func ruin_at(cell: Vector2i) -> Dictionary:
	return ruin_near(cell, 0)


## Returns the ruin dictionary only on its single anchor cell (where the sprite draws), else {}.
func ruin_anchor_at(cell: Vector2i) -> Dictionary:
	var ru := ruin_near(cell, 0)
	if not ru.is_empty() and (ru["anchor"] as Vector2i) == cell:
		return ru
	return {}


func ruin_blocks(cell: Vector2i) -> bool:
	return not ruin_near(cell, 0).is_empty()


## Finds the nearest sunken sandstone ruin to `from` within `max_radius` cells.
## Optional `want_kind` restricts matches to a specific ruin frame (e.g. "ruin_fallen_shrine").
func nearest_ruin(from: Vector2i, max_radius: int = 3600, want_kind: String = "") -> Dictionary:
	var gx0 := floori(float(from.x) / float(_ruin_spacing))
	var gy0 := floori(float(from.y) / float(_ruin_spacing))
	var max_rings := maxi(1, ceili(float(max_radius) / float(_ruin_spacing)))
	var best := {}
	var best_d2 := INF
	for r in range(0, max_rings + 1):
		for dy in range(-r, r + 1):
			for dx in range(-r, r + 1):
				if r > 0 and absi(dx) != r and absi(dy) != r:
					continue
				var ru := _ruin_in_grid(Vector2i(gx0 + dx, gy0 + dy))
				if ru.is_empty():
					continue
				if want_kind != "" and String(ru.get("type", "")) != want_kind:
					continue
				var d2 := Vector2((ru["anchor"] as Vector2i) - from).length_squared()
				if d2 < best_d2:
					best_d2 = d2
					best = ru
		if not best.is_empty() and float(r * _ruin_spacing) * float(r * _ruin_spacing) > best_d2:
			break
	return best


static func _pick_weighted(weights: Dictionary, r: float) -> String:
	var total := 0.0
	for k: String in weights:
		total += float(weights[k])
	var x := r * maxf(total, 0.001)
	var last := ""
	for k: String in weights:
		last = k
		x -= float(weights[k])
		if x < 0.0:
			return k
	return last
