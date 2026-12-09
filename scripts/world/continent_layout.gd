class_name ContinentLayout
extends RefCounted
## Finite ocean-framed continent layout (V3 approved math):
## - 4 non-circular continental archetypes: CRESCENT_GULF, PINCHED_ISTHMUS,
##   DIAGONAL_PENINSULAS, BROKEN_TRIDENT
## - Single connected mainland via 8-connected flood-fill + 2-pass Chamfer signed
##   distance field on a compact 256x256 coarse grid with sub-tile coastal detail
## - Data-driven macro-biomes (`macro_biomes` in data/world_gen.json) with 3-layer
##   organic domain warp + Home Meadow halo around (0, 0)
## - Coastal Home City harbor anchored at (0, 0) (`18..34%` ocean share in 240x240 box)
## - Guaranteed Starter Mountain & Mine `<= 100` tiles from Home City gate
## - 2 non-home major cities (Desert in North, Swamp in South)

const SQRT2 := 1.41421356237
const GRID_N := 256

const BIOME_MEADOW := 0
const BIOME_SWAMP := 1
const BIOME_DESERT := 2

const ARCHETYPE_NAMES: Array[String] = [
	"CRESCENT_GULF",
	"PINCHED_ISTHMUS",
	"DIAGONAL_PENINSULAS",
	"BROKEN_TRIDENT",
]

# --- Public contract (used by WorldGenerator, Mountains, WaterSystem, Wave 2a & 2b) ---
var seed_val: int
var world_size: int
var bounds: Rect2i
var continent_center: Vector2i
var archetype: String
## Unit vector pointing from Home City (0, 0) out into the open harbor/sea (`-home_sea_dir` points inland).
var home_sea_dir: Vector2

var starter_mountain_center: Vector2i
var starter_mountain_radius: float
var starter_mine_cell: Vector2i

## Non-home major cities: [{ "id": String, "biome": int, "cell": Vector2i }]
var major_cities: Array[Dictionary] = []

# Diagnostics / extra metadata
var starter_mountain_angle := 0.0
var starter_mine_gate_dist := 0.0
var home_box_ocean_share := 0.0
var init_ms := 0.0

# Internal geometry & config
var _half_w := 1000.0
var _radius_r := 920.0
var _ocean_margin_tiles := 106.0
var _grid_step := 7.8125
var _skel_bias := 0.0
var _biome_warp_scale := 1.0

var _beach_w_min := 12.0
var _beach_w_max := 18.0
var _swamp_beach_w_min := 6.0
var _swamp_beach_w_max := 11.0
var _ocean_shelf_tiles := 90.0
var _home_meadow_radius := 260.0

# Capsule lobes & negative gulf carves in continent (lon, lat) space
var _cap_ax := PackedFloat32Array()
var _cap_ay := PackedFloat32Array()
var _cap_bx := PackedFloat32Array()
var _cap_by := PackedFloat32Array()
var _cap_ra := PackedFloat32Array()
var _cap_rb := PackedFloat32Array()

var _gulf_ax := PackedFloat32Array()
var _gulf_ay := PackedFloat32Array()
var _gulf_bx := PackedFloat32Array()
var _gulf_by := PackedFloat32Array()
var _gulf_ra := PackedFloat32Array()
var _gulf_rb := PackedFloat32Array()
var _gulf_strength := PackedFloat32Array()

# Coarse 256x256 single-mainland mask & Chamfer signed distance grid (continent-local [-half_w..half_w]^2)
var _mainland_mask := PackedByteArray()
var _detached_islet_mask := PackedByteArray()
var _suppressed_mask := PackedByteArray()
var _mainland_sdf_grid := PackedFloat32Array()

# Macro-biome flat lookup arrays
var _mb_lon := PackedFloat32Array()
var _mb_lat := PackedFloat32Array()
var _mb_inv_w := PackedFloat32Array()
var _mb_biome := PackedInt32Array()

# FastNoiseLite fields (pure, thread-safe read-only after _init)
var _warp_x: FastNoiseLite
var _warp_y: FastNoiseLite
var _coast_fbm: FastNoiseLite
var _coast_fine: FastNoiseLite
var _beach_noise: FastNoiseLite

var _biome_macro_x: FastNoiseLite
var _biome_macro_y: FastNoiseLite
var _biome_mid_x: FastNoiseLite
var _biome_mid_y: FastNoiseLite
var _biome_fine_x: FastNoiseLite
var _biome_fine_y: FastNoiseLite
var _halo_noise: FastNoiseLite

var _islet_cell: FastNoiseLite
var _islet_mask: FastNoiseLite
var _islet_shape: FastNoiseLite
var _islet_threshold := 0.12
var _starter_mtn_noise: FastNoiseLite


static func _smax(a: float, b: float, k: float = 0.085) -> float:
	var h := clampf(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
	return lerpf(a, b, h) + k * h * (1.0 - h)


static func _make_simplex(s: int, freq: float, octaves: int = 3, gain: float = 0.5) -> FastNoiseLite:
	var n := FastNoiseLite.new()
	n.seed = s
	n.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	n.fractal_type = FastNoiseLite.FRACTAL_FBM
	n.frequency = freq
	n.fractal_octaves = octaves
	n.fractal_lacunarity = 2.05
	n.fractal_gain = gain
	return n


func _init(p_seed: int, p_world_size: int = 2000, cfg: Dictionary = {}) -> void:
	var t0 := Time.get_ticks_usec()
	seed_val = p_seed
	world_size = maxi(600, p_world_size if p_world_size > 0 else int(cfg.get("world_size", 2000)))
	_half_w = float(world_size) * 0.5
	_radius_r = float(world_size) * 0.46
	_ocean_margin_tiles = maxf(106.0, 0.053 * float(world_size))
	_grid_step = float(world_size) / float(GRID_N)

	_beach_w_min = float(cfg.get("beach_width_min", 12.0))
	_beach_w_max = maxf(_beach_w_min, float(cfg.get("beach_width_max", 18.0)))
	_swamp_beach_w_min = float(cfg.get("swamp_beach_width_min", 6.0))
	_swamp_beach_w_max = maxf(_swamp_beach_w_min, float(cfg.get("swamp_beach_width_max", 11.0)))
	_ocean_shelf_tiles = maxf(16.0, float(cfg.get("ocean_shelf_tiles", 90.0)))
	_home_meadow_radius = maxf(160.0, float(cfg.get("home_meadow_radius", 260.0)))

	var rng := RandomNumberGenerator.new()
	rng.seed = int(p_seed) * 1103515245 + 12345

	_init_noises(p_seed)
	_init_archetype_skeleton(rng, p_seed)
	_build_single_mainland_and_sdf()
	_init_biomes(rng, p_seed, cfg)
	_place_home_city(p_seed)
	_ensure_biome_contiguity()
	_calibrate_islets()
	_place_starter_mountain_and_mine()
	_place_major_cities()
	init_ms = float(Time.get_ticks_usec() - t0) / 1000.0


# --- Public O(1) Spatial Queries ---------------------------------------------------------------

func in_bounds(cell: Vector2i) -> bool:
	return bounds.has_point(cell)


func clamp_cell(cell: Vector2i) -> Vector2i:
	return Vector2i(
		clampi(cell.x, bounds.position.x, bounds.end.x - 1),
		clampi(cell.y, bounds.position.y, bounds.end.y - 1)
	)


## Signed distance to single connected mainland shoreline in approx tiles (>0 mainland, <=0 ocean & offshore islets).
func mainland_sdf(x: float, y: float) -> float:
	return _mainland_sdf_local(x - float(continent_center.x), y - float(continent_center.y))


## Signed distance to nearest land shoreline (including offshore islets) in approx tiles (>0 land, <=0 ocean).
func coast_sdf(x: float, y: float) -> float:
	var msdf := _mainland_sdf_local(x - float(continent_center.x), y - float(continent_center.y))
	if msdf > 0.0 or msdf <= -135.0:
		return msdf
	var isl := _islet_sdf_world(x, y, msdf)
	return maxf(msdf, isl)


func is_ocean(cell: Vector2i) -> bool:
	return coast_sdf(float(cell.x), float(cell.y)) <= 0.0


func is_mainland(cell: Vector2i) -> bool:
	return mainland_sdf(float(cell.x), float(cell.y)) > 0.0


func is_beach(cell: Vector2i) -> bool:
	var fx := float(cell.x)
	var fy := float(cell.y)
	var d := coast_sdf(fx, fy)
	if d <= 0.0 or d > _beach_w_max:
		return false
	var b := biome_at(cell)
	var t := clampf(0.5 + 0.5 * _beach_noise.get_noise_2d(fx, fy), 0.0, 1.0)
	var bw := lerpf(_swamp_beach_w_min, _swamp_beach_w_max, t) if b == BIOME_SWAMP else lerpf(_beach_w_min, _beach_w_max, t)
	return d <= bw


## 0.0 on land; smooth 0..1 depth ramp over 0..ocean_shelf_tiles offshore (for WaterView shelf shading).
func ocean_shelf_depth(x: float, y: float) -> float:
	var d := coast_sdf(x, y)
	if d >= 0.0:
		return 0.0
	var t := clampf(-d / _ocean_shelf_tiles, 0.0, 1.0)
	return t * (2.0 - t)


## Macro-biome at `cell` (0 = Meadow, 1 = Swamp, 2 = Desert, or custom biome IDs in data/world_gen.json).
func biome_at(cell: Vector2i) -> int:
	return _biome_at_xy(float(cell.x), float(cell.y))


## Signed rock depth (in tiles) for the guaranteed Starter Mountain near Home City (>0 solid rock, <=0 clear).
## Explicitly keeps `starter_mine_cell` and its front approach pad clear (`<= -3.0`).
func starter_mountain_sdf(x: float, y: float) -> float:
	var cx := float(starter_mountain_center.x)
	var cy := float(starter_mountain_center.y)
	var rx0 := x - cx
	var ry0 := y - cy
	var max_r := starter_mountain_radius * 1.45 + 6.0
	if rx0 * rx0 + ry0 * ry0 > max_r * max_r:
		return -60.0
	# Never intrude into Home City core or near ocean shore.
	if x * x + y * y < 96.0 * 96.0:
		return -30.0
	if mainland_sdf(x, y) < 16.0:
		return -30.0
	# Guarantee `starter_mine_cell` and `starter_mine_cell + (0, 1)` (plus front yard) are never rock.
	var mx := float(starter_mine_cell.x)
	var my := float(starter_mine_cell.y)
	if x >= mx - 2.5 and x <= mx + 2.5 and y >= my - 0.35 and y <= my + 4.5:
		return -6.0
	return _raw_starter_mountain_sdf(x, y)


func _raw_starter_mountain_sdf(x: float, y: float) -> float:
	var rel_x := x - float(starter_mountain_center.x)
	var rel_y := y - float(starter_mountain_center.y)
	var max_r := starter_mountain_radius * 1.45 + 6.0
	if rel_x * rel_x + rel_y * rel_y > max_r * max_r:
		return -60.0
	var ca := cos(starter_mountain_angle)
	var sa := sin(starter_mountain_angle)
	var rx := rel_x * ca + rel_y * sa
	var ry := -rel_x * sa + rel_y * ca
	var bend := ry + 0.008 * rx * rx - 2.5
	var ax := rx / (starter_mountain_radius * 1.12)
	var ay := bend / (starter_mountain_radius * 0.88)
	var d := sqrt(ax * ax + ay * ay)
	var crag := _starter_mtn_noise.get_noise_2d(x, y) * 0.17
	return (1.0 - d + crag) * starter_mountain_radius


# --- Internal Initialization & Math ------------------------------------------------------------

func _init_noises(s: int) -> void:
	var inv_scale := 2000.0 / float(world_size)
	var fwd_scale := float(world_size) / 2000.0

	_warp_x = _make_simplex(s + 11, 1.25, 3, 0.50)
	_warp_y = _make_simplex(s + 23, 1.25, 3, 0.50)
	_coast_fbm = _make_simplex(s + 71, 5.6, 4, 0.54)
	_coast_fine = _make_simplex(s + 89, 19.0, 3, 0.50)
	_beach_noise = _make_simplex(s + 103, 0.014 * inv_scale, 2)

	_biome_macro_x = _make_simplex(s + 131, 1.05, 2, 0.50)
	_biome_macro_y = _make_simplex(s + 149, 1.05, 2, 0.50)
	_biome_mid_x = _make_simplex(s + 167, 2.85, 2, 0.50)
	_biome_mid_y = _make_simplex(s + 181, 2.85, 2, 0.50)
	_biome_fine_x = _make_simplex(s + 197, 7.80, 2, 0.50)
	_biome_fine_y = _make_simplex(s + 211, 7.80, 2, 0.50)
	_halo_noise = _make_simplex(s + 229, 0.016 * inv_scale, 2)

	_islet_cell = FastNoiseLite.new()
	_islet_cell.seed = s + 251
	_islet_cell.noise_type = FastNoiseLite.TYPE_CELLULAR
	_islet_cell.cellular_distance_function = FastNoiseLite.DISTANCE_EUCLIDEAN
	_islet_cell.cellular_return_type = FastNoiseLite.RETURN_DISTANCE
	_islet_cell.cellular_jitter = 0.82
	_islet_cell.frequency = 1.0 / 96.0
	_islet_mask = _make_simplex(s + 269, 1.0 / (245.0 * fwd_scale), 2)
	_islet_shape = _make_simplex(s + 283, 1.0 / 22.0, 3)

	_starter_mtn_noise = _make_simplex(s + 307, 1.0 / 16.0, 3)


func _add_capsule(ax: float, ay: float, bx: float, by: float, ra: float, rb: float) -> void:
	_cap_ax.append(ax); _cap_ay.append(ay)
	_cap_bx.append(bx); _cap_by.append(by)
	_cap_ra.append(ra); _cap_rb.append(rb)


func _add_gulf(ax: float, ay: float, bx: float, by: float, ra: float, rb: float, strength: float = 0.34) -> void:
	_gulf_ax.append(ax); _gulf_ay.append(ay)
	_gulf_bx.append(bx); _gulf_by.append(by)
	_gulf_ra.append(ra); _gulf_rb.append(rb)
	_gulf_strength.append(strength)


func _init_archetype_skeleton(rng: RandomNumberGenerator, s: int) -> void:
	_cap_ax.clear(); _cap_ay.clear(); _cap_bx.clear(); _cap_by.clear(); _cap_ra.clear(); _cap_rb.clear()
	_gulf_ax.clear(); _gulf_ay.clear(); _gulf_bx.clear(); _gulf_by.clear(); _gulf_ra.clear(); _gulf_rb.clear(); _gulf_strength.clear()

	var arch_idx := posmod(int(s / 101) - 1, 4) if (s in [101, 202, 303, 404]) else posmod(s, 4)
	archetype = ARCHETYPE_NAMES[arch_idx]
	var jx := rng.randf_range(-0.03, 0.03)
	var jy := rng.randf_range(-0.03, 0.03)

	match arch_idx:
		0:
			# CRESCENT_GULF: C-shaped landmass curving around a wide dramatic Western Gulf
			_add_capsule(-0.56 + jx, -0.34 + jy, 0.16 + jx, -0.66 + jy, 0.22, 0.30)
			_add_capsule(0.14 + jx, -0.64 + jy, 0.56 + jx, -0.26 + jy, 0.30, 0.28)
			_add_capsule(0.32 + jx, -0.28 + jy, 0.36 + jx, 0.32 + jy, 0.32, 0.32)
			_add_capsule(0.40 + jx, -0.06 + jy, 0.86 + jx, -0.18 + jy, 0.22, 0.13)
			_add_capsule(0.34 + jx, 0.32 + jy, -0.12 + jx, 0.66 + jy, 0.32, 0.30)
			_add_capsule(-0.14 + jx, 0.64 + jy, -0.64 + jx, 0.38 + jy, 0.28, 0.16)
			_add_gulf(-0.98, -0.02, 0.02, 0.02, 0.32, 0.19, 0.42)
			_add_gulf(0.86, -0.52, 0.42, -0.34, 0.18, 0.10, 0.28)
		1:
			# PINCHED_ISTHMUS: Twin Northern & Southern Massifs joined by a narrower winding Meadows Neck
			_add_capsule(-0.56 + jx, -0.54 + jy, 0.48 + jx, -0.50 + jy, 0.30, 0.32)
			_add_capsule(-0.46 + jx, -0.52 + jy, -0.78 + jx, -0.22 + jy, 0.20, 0.12)
			_add_capsule(0.06 + jx, -0.38 + jy, -0.06 + jx, 0.38 + jy, 0.25, 0.25)
			_add_capsule(-0.04 + jx, -0.06 + jy, 0.30 + jx, 0.06 + jy, 0.22, 0.17)
			_add_capsule(-0.54 + jx, 0.52 + jy, 0.46 + jx, 0.56 + jy, 0.32, 0.30)
			_add_capsule(0.38 + jx, 0.52 + jy, 0.80 + jx, 0.26 + jy, 0.20, 0.12)
			_add_gulf(-1.02, 0.04, -0.26, 0.02, 0.30, 0.17, 0.44)
			_add_gulf(1.02, -0.14, 0.32, -0.12, 0.28, 0.16, 0.42)
		2:
			# DIAGONAL_PENINSULAS: NW-to-SE Diagonal Spine + 3 Bold High-Aspect Peninsulas & Fjords
			_add_capsule(-0.66 + jx, -0.60 + jy, 0.02 + jx, -0.02 + jy, 0.34, 0.31)
			_add_capsule(-0.02 + jx, -0.02 + jy, 0.60 + jx, 0.56 + jy, 0.31, 0.30)
			_add_capsule(-0.14 + jx, -0.44 + jy, 0.68 + jx, -0.58 + jy, 0.30, 0.16)
			_add_capsule(-0.04 + jx, 0.04 + jy, -0.78 + jx, 0.28 + jy, 0.24, 0.14)
			_add_capsule(0.20 + jx, 0.36 + jy, -0.22 + jx, 0.82 + jy, 0.28, 0.15)
			_add_gulf(0.90, -0.10, 0.24, -0.10, 0.24, 0.13, 0.40)
			_add_gulf(-0.92, -0.12, -0.36, -0.08, 0.21, 0.11, 0.34)
			_add_gulf(-0.62, 0.72, -0.22, 0.36, 0.22, 0.12, 0.36)
		_:
			# BROKEN_TRIDENT: Asymmetric Continent Split by a Deep Branching Eastern Inland Sound + 3 Tails
			_add_capsule(-0.48 + jx, -0.46 + jy, 0.34 + jx, -0.58 + jy, 0.30, 0.29)
			_add_capsule(0.28 + jx, -0.50 + jy, 0.82 + jx, -0.18 + jy, 0.23, 0.13)
			_add_capsule(-0.34 + jx, -0.28 + jy, -0.38 + jx, 0.46 + jy, 0.31, 0.32)
			_add_capsule(-0.28 + jx, 0.02 + jy, 0.16 + jx, 0.08 + jy, 0.27, 0.22)
			_add_capsule(-0.42 + jx, 0.42 + jy, 0.04 + jx, 0.68 + jy, 0.30, 0.24)
			_add_capsule(0.06 + jx, 0.42 + jy, 0.68 + jx, 0.58 + jy, 0.23, 0.13)
			_add_gulf(0.96, 0.18, 0.18, 0.16, 0.28, 0.16, 0.45)
			_add_gulf(0.32, 0.16, 0.08, -0.16, 0.15, 0.10, 0.30)
			_add_gulf(-0.96, -0.12, -0.58, -0.06, 0.20, 0.12, 0.30)


func _raw_skeleton_local(dx: float, dy: float) -> float:
	var max_abs := maxf(absf(dx), absf(dy))
	var edge_rem := _half_w - max_abs
	if edge_rem <= _ocean_margin_tiles * 0.85:
		return -0.25

	var inv := 1.0 / (SQRT2 * _radius_r)
	var lon := (dx - dy) * inv
	var lat := (dx + dy) * inv

	var wlon := lon + _warp_x.get_noise_2d(lon, lat) * 0.205
	var wlat := lat + _warp_y.get_noise_2d(lon, lat) * 0.205

	var skel := -9.0
	var nc := _cap_ax.size()
	for i in nc:
		var ax := _cap_ax[i]; var ay := _cap_ay[i]
		var vx := _cap_bx[i] - ax; var vy := _cap_by[i] - ay
		var wx := wlon - ax; var wy := wlat - ay
		var len2 := maxf(1e-6, vx * vx + vy * vy)
		var t := clampf((wx * vx + wy * vy) / len2, 0.0, 1.0)
		var qx := wx - vx * t
		var qy := wy - vy * t
		var r := lerpf(_cap_ra[i], _cap_rb[i], t) + _skel_bias
		var val := r - sqrt(qx * qx + qy * qy)
		skel = val if i == 0 else _smax(skel, val, 0.085)

	var ng := _gulf_ax.size()
	for j in ng:
		var ax := _gulf_ax[j]; var ay := _gulf_ay[j]
		var vx := _gulf_bx[j] - ax; var vy := _gulf_by[j] - ay
		var wx := wlon - ax; var wy := wlat - ay
		var len2 := maxf(1e-6, vx * vx + vy * vy)
		var t := clampf((wx * vx + wy * vy) / len2, 0.0, 1.0)
		var qx := wx - vx * t
		var qy := wy - vy * t
		var r := maxf(0.04, lerpf(_gulf_ra[j], _gulf_rb[j], t))
		var d_norm := (qx * qx + qy * qy) / (r * r)
		if d_norm < 9.0:
			skel -= _gulf_strength[j] * exp(-0.55 * d_norm)

	var coast_atten := 1.0 / (1.0 + absf(skel) * 3.5)
	skel += (_coast_fbm.get_noise_2d(lon, lat) * 0.085 + _coast_fine.get_noise_2d(lon, lat) * 0.026) * coast_atten

	var edge_ratio := max_abs / _half_w
	if edge_ratio > 0.84:
		var margin_ratio := 1.0 - (_ocean_margin_tiles / _half_w)
		var t_edge := clampf((edge_ratio - 0.84) / maxf(0.02, margin_ratio - 0.84), 0.0, 1.0)
		var s_edge := t_edge * t_edge * (3.0 - 2.0 * t_edge)
		skel = lerpf(skel - s_edge * 0.22, -0.20, s_edge)
	return skel


func _build_single_mainland_and_sdf() -> void:
	# 1. Calibrate _skel_bias on a 48x48 preview so mainland coverage lands cleanly in ~43-47.5%
	var lo := -0.10
	var hi := 0.12
	var cal_step := float(world_size) / 48.0
	for _it in 6:
		var mid := 0.5 * (lo + hi)
		_skel_bias = mid
		var land_c := 0
		for gy in 48:
			var dy := -_half_w + (float(gy) + 0.5) * cal_step
			for gx in 48:
				var dx := -_half_w + (float(gx) + 0.5) * cal_step
				if _raw_skeleton_local(dx, dy) > 0.0:
					land_c += 1
		var pct := 100.0 * float(land_c) / float(48 * 48)
		if pct >= 43.0 and pct <= 47.5:
			break
		if pct < 43.0:
			lo = mid
		else:
			hi = mid

	# 2. Sample GRID_N x GRID_N (256x256) and run allocation-free 8-connected flood-fill
	var n2 := GRID_N * GRID_N
	var raw_pos := PackedByteArray()
	raw_pos.resize(n2)
	for gy in GRID_N:
		var dy := -_half_w + (float(gy) + 0.5) * _grid_step
		var row := gy * GRID_N
		for gx in GRID_N:
			var dx := -_half_w + (float(gx) + 0.5) * _grid_step
			raw_pos[row + gx] = 1 if _raw_skeleton_local(dx, dy) > 0.0 else 0

	var comp_id := PackedInt32Array()
	comp_id.resize(n2)
	comp_id.fill(-1)
	var queue := PackedInt32Array()
	queue.resize(n2)
	var comp_sizes := PackedInt32Array()
	var largest_id := -1
	var largest_sz := 0

	for start in n2:
		if raw_pos[start] == 0 or comp_id[start] >= 0:
			continue
		var cid := comp_sizes.size()
		comp_id[start] = cid
		queue[0] = start
		var head := 0
		var tail := 1
		while head < tail:
			var cur := queue[head]
			head += 1
			@warning_ignore("integer_division")
			var cy := cur / GRID_N
			var cx := cur - cy * GRID_N
			var y0 := maxi(0, cy - 1)
			var y1 := mini(GRID_N - 1, cy + 1)
			var x0 := maxi(0, cx - 1)
			var x1 := mini(GRID_N - 1, cx + 1)
			for ny in range(y0, y1 + 1):
				var nrow := ny * GRID_N
				for nx in range(x0, x1 + 1):
					var nidx := nrow + nx
					if raw_pos[nidx] == 1 and comp_id[nidx] < 0:
						comp_id[nidx] = cid
						queue[tail] = nidx
						tail += 1
		comp_sizes.append(tail)
		if tail > largest_sz:
			largest_sz = tail
			largest_id = cid

	_mainland_mask.resize(n2)
	_detached_islet_mask.resize(n2)
	var raw_supp := PackedByteArray()
	raw_supp.resize(n2)
	var max_islet_cells := maxi(2, int(roundf(2800.0 / (_grid_step * _grid_step))))
	var min_islet_cells := maxi(1, int(roundf(140.0 / (_grid_step * _grid_step))))
	for i in n2:
		var cid := comp_id[i]
		if cid == largest_id:
			_mainland_mask[i] = 1
			_detached_islet_mask[i] = 0
			raw_supp[i] = 0
		elif cid >= 0:
			_mainland_mask[i] = 0
			var csz := comp_sizes[cid]
			if csz >= min_islet_cells and csz <= max_islet_cells:
				_detached_islet_mask[i] = 1
				raw_supp[i] = 0
			else:
				_detached_islet_mask[i] = 0
				raw_supp[i] = 1
		else:
			_mainland_mask[i] = 0
			_detached_islet_mask[i] = 0
			raw_supp[i] = 0

	# Dilate non-mainland detached blobs by 2 grid cells so sub-grid shore refinement stays 100% single-mainland
	_suppressed_mask.resize(n2)
	_suppressed_mask.fill(0)
	for gy in GRID_N:
		var row := gy * GRID_N
		for gx in GRID_N:
			var idx := row + gx
			if raw_supp[idx] == 1 or _detached_islet_mask[idx] == 1:
				var y0 := maxi(0, gy - 2)
				var y1 := mini(GRID_N - 1, gy + 2)
				var x0 := maxi(0, gx - 2)
				var x1 := mini(GRID_N - 1, gx + 2)
				for ny in range(y0, y1 + 1):
					var nrow := ny * GRID_N
					for nx in range(x0, x1 + 1):
						_suppressed_mask[nrow + nx] = 1

	# 3. Exact 2-pass Chamfer Signed Distance Transform on _mainland_mask (in tiles)
	var d_in := PackedFloat32Array()
	var d_out := PackedFloat32Array()
	d_in.resize(n2)
	d_out.resize(n2)
	var inf := 1e6
	for i in n2:
		if _mainland_mask[i] == 1:
			d_in[i] = inf
			d_out[i] = 0.0
		else:
			d_in[i] = 0.0
			d_out[i] = inf

	var w_orth := _grid_step
	var w_diag := _grid_step * SQRT2
	for gy in GRID_N:
		var row := gy * GRID_N
		for gx in GRID_N:
			var idx := row + gx
			var vi := d_in[idx]
			var vo := d_out[idx]
			if gx > 0:
				vi = minf(vi, d_in[idx - 1] + w_orth)
				vo = minf(vo, d_out[idx - 1] + w_orth)
			if gy > 0:
				var up := idx - GRID_N
				vi = minf(vi, d_in[up] + w_orth)
				vo = minf(vo, d_out[up] + w_orth)
				if gx > 0:
					vi = minf(vi, d_in[up - 1] + w_diag)
					vo = minf(vo, d_out[up - 1] + w_diag)
				if gx + 1 < GRID_N:
					vi = minf(vi, d_in[up + 1] + w_diag)
					vo = minf(vo, d_out[up + 1] + w_diag)
			d_in[idx] = vi
			d_out[idx] = vo

	for gy_rev in GRID_N:
		var gy := GRID_N - 1 - gy_rev
		var row := gy * GRID_N
		for gx_rev in GRID_N:
			var gx := GRID_N - 1 - gx_rev
			var idx := row + gx
			var vi := d_in[idx]
			var vo := d_out[idx]
			if gx + 1 < GRID_N:
				vi = minf(vi, d_in[idx + 1] + w_orth)
				vo = minf(vo, d_out[idx + 1] + w_orth)
			if gy + 1 < GRID_N:
				var dn := idx + GRID_N
				vi = minf(vi, d_in[dn] + w_orth)
				vo = minf(vo, d_out[dn] + w_orth)
				if gx > 0:
					vi = minf(vi, d_in[dn - 1] + w_diag)
					vo = minf(vo, d_out[dn - 1] + w_diag)
				if gx + 1 < GRID_N:
					vi = minf(vi, d_in[dn + 1] + w_diag)
					vo = minf(vo, d_out[dn + 1] + w_diag)
			d_in[idx] = vi
			d_out[idx] = vo

	_mainland_sdf_grid.resize(n2)
	for i in n2:
		_mainland_sdf_grid[i] = (d_in[i] - 0.5 * _grid_step) if _mainland_mask[i] == 1 else -(d_out[i] - 0.5 * _grid_step)


func _mainland_sdf_local(dx: float, dy: float) -> float:
	var max_abs := maxf(absf(dx), absf(dy))
	if max_abs >= _half_w:
		return -(_ocean_margin_tiles + (max_abs - _half_w))
	var fx := clampf((dx + _half_w) / _grid_step - 0.5, 0.0, float(GRID_N - 1) - 0.001)
	var fy := clampf((dy + _half_w) / _grid_step - 0.5, 0.0, float(GRID_N - 1) - 0.001)
	var x0 := int(fx)
	var y0 := int(fy)
	var tx := fx - float(x0)
	var ty := fy - float(y0)
	var r0 := y0 * GRID_N + x0
	var r1 := r0 + GRID_N
	var sdf := lerpf(
		lerpf(_mainland_sdf_grid[r0], _mainland_sdf_grid[r0 + 1], tx),
		lerpf(_mainland_sdf_grid[r1], _mainland_sdf_grid[r1 + 1], tx),
		ty
	)
	var blend_band := _grid_step * 1.25
	if absf(sdf) < blend_band:
		var near_mainland := (_mainland_mask[r0] | _mainland_mask[r0 + 1] | _mainland_mask[r1] | _mainland_mask[r1 + 1]) != 0
		if near_mainland and _suppressed_mask[r0] == 0 and _suppressed_mask[r1 + 1] == 0:
			var fine_tiles := _raw_skeleton_local(dx, dy) * _radius_r * 0.82
			return lerpf(fine_tiles, sdf, clampf(absf(sdf) / blend_band, 0.0, 1.0))
	return sdf


func _islet_sdf_world(x: float, y: float, msdf: float) -> float:
	var dx := x - float(continent_center.x)
	var dy := y - float(continent_center.y)
	if maxf(absf(dx), absf(dy)) > _half_w - 92.0:
		return -200.0
	# Keep a 150-tile shipping-lane clearance seaward of Home City (0, 0)
	if x * x + y * y < 150.0 * 150.0:
		return -200.0
	var along_sea := x * home_sea_dir.x + y * home_sea_dir.y
	var perp_sea := absf(x * home_sea_dir.y - y * home_sea_dir.x)
	if along_sea > -20.0 and along_sea < 260.0 and perp_sea < 95.0:
		return -200.0

	# Small <=30t detached cape bits become natural scenic islets
	var gx := int((dx + _half_w) / _grid_step)
	var gy := int((dy + _half_w) / _grid_step)
	if gx >= 0 and gx < GRID_N and gy >= 0 and gy < GRID_N:
		if _detached_islet_mask[gy * GRID_N + gx] == 1:
			var d_isl := _raw_skeleton_local(dx, dy) * _radius_r * 0.65
			if d_isl > -30.0:
				return d_isl

	if msdf <= -125.0 or msdf >= -18.0:
		return -200.0
	var mask_v := _islet_mask.get_noise_2d(x, y)
	if mask_v < _islet_threshold - 0.08:
		return -200.0
	var cell_d := _islet_cell.get_noise_2d(x, y) + 1.0
	if cell_d > 0.48:
		return -200.0
	var fbm := _islet_shape.get_noise_2d(x, y)
	var spot_norm := (0.24 + 0.05 * clampf((mask_v - _islet_threshold) * 2.2, 0.0, 1.0)) + fbm * 0.055
	var shelf_t := clampf((msdf - (-115.0)) / (-26.0 - (-115.0)), 0.0, 1.0)
	var mask_gate := clampf((mask_v - (_islet_threshold - 0.08)) / 0.08, 0.0, 1.0)
	return (spot_norm * sin(shelf_t * PI) * mask_gate - cell_d) * 95.0


func _init_biomes(rng: RandomNumberGenerator, s: int, cfg: Dictionary) -> void:
	var sweep_sign := -1.0 if (posmod(int(s / 101), 2) == 1) else 1.0
	var raw_list: Array = cfg.get("macro_biomes", [])
	_mb_lon.clear(); _mb_lat.clear(); _mb_inv_w.clear(); _mb_biome.clear()

	if raw_list.is_empty():
		var des_lon := sweep_sign * rng.randf_range(0.16, 0.28)
		var swp_lon := clampf(-des_lon * 0.85 + rng.randf_range(-0.08, 0.08), -0.28, 0.28)
		raw_list = [
			{"id": "desert", "biome": BIOME_DESERT, "lat": -0.58, "lon": des_lon, "weight": 1.0},
			{"id": "meadow", "biome": BIOME_MEADOW, "lat": 0.0, "lon": rng.randf_range(-0.06, 0.06), "weight": 1.06},
			{"id": "swamp", "biome": BIOME_SWAMP, "lat": 0.58, "lon": swp_lon, "weight": 1.0},
		]
		for m: Dictionary in raw_list:
			_mb_lon.append(float(m["lon"]))
			_mb_lat.append(float(m["lat"]))
			_mb_inv_w.append(1.0 / maxf(0.05, float(m.get("weight", 1.0))))
			_mb_biome.append(int(m["biome"]))
		return

	var des_seeded_lon := sweep_sign * rng.randf_range(0.16, 0.28)
	for entry: Variant in raw_list:
		if not (entry is Dictionary):
			continue
		var m := entry as Dictionary
		var b_id := int(m.get("biome", BIOME_MEADOW))
		var base_lon := float(m.get("lon", 0.0))
		var jitter := float(m.get("lon_jitter", 0.0))
		var lon_val := base_lon
		if jitter > 0.0:
			if b_id == BIOME_DESERT and is_zero_approx(base_lon):
				lon_val = clampf(des_seeded_lon, -jitter * 1.3, jitter * 1.3)
			elif b_id == BIOME_SWAMP and is_zero_approx(base_lon):
				lon_val = clampf(-des_seeded_lon * 0.85 + rng.randf_range(-0.08, 0.08), -jitter * 1.3, jitter * 1.3)
			else:
				lon_val = base_lon + rng.randf_range(-jitter, jitter)
		_mb_lon.append(lon_val)
		_mb_lat.append(float(m.get("lat", 0.0)))
		_mb_inv_w.append(1.0 / maxf(0.05, float(m.get("weight", 1.0))))
		_mb_biome.append(b_id)


func _biome_at_xy(x: float, y: float) -> int:
	var d2 := x * x + y * y
	var max_halo := _home_meadow_radius + 26.0
	if d2 < max_halo * max_halo:
		var halo_r := _home_meadow_radius + _halo_noise.get_noise_2d(x, y) * 24.0
		if d2 <= halo_r * halo_r:
			return BIOME_MEADOW
	var dx := x - float(continent_center.x)
	var dy := y - float(continent_center.y)
	var inv := 1.0 / (SQRT2 * _radius_r)
	var lon := (dx - dy) * inv
	var lat := (dx + dy) * inv
	var ws := _biome_warp_scale
	var wlon := lon + (
		_biome_macro_x.get_noise_2d(lon, lat) * 0.26 +
		_biome_mid_x.get_noise_2d(lon, lat) * 0.11 +
		_biome_fine_x.get_noise_2d(lon, lat) * 0.035
	) * ws
	var wlat := lat + (
		_biome_macro_y.get_noise_2d(lon, lat) * 0.26 +
		_biome_mid_y.get_noise_2d(lon, lat) * 0.11 +
		_biome_fine_y.get_noise_2d(lon, lat) * 0.035
	) * ws
	var best_b := BIOME_MEADOW
	var best_d := 1e9
	var nm := _mb_lon.size()
	for i in nm:
		var dlon := wlon - _mb_lon[i]
		var dlat := wlat - _mb_lat[i]
		var d := sqrt(dlon * dlon + dlat * dlat) * _mb_inv_w[i]
		if d < best_d:
			best_d = d
			best_b = _mb_biome[i]
	return best_b


func _ensure_biome_contiguity() -> void:
	for scale_try: float in [1.0, 0.86, 0.72, 0.58]:
		_biome_warp_scale = scale_try
		if _min_biome_contiguity_pct() >= 96.0:
			return


func _min_biome_contiguity_pct() -> float:
	var n := 88
	var step := float(world_size) / float(n)
	var n2 := n * n
	var grid := PackedInt32Array()
	grid.resize(n2)
	grid.fill(-1)
	var totals := {}
	for gy in n:
		var wy := float(bounds.position.y) + (float(gy) + 0.5) * step
		var row := gy * n
		for gx in n:
			var wx := float(bounds.position.x) + (float(gx) + 0.5) * step
			if mainland_sdf(wx, wy) > 0.0:
				var b := _biome_at_xy(wx, wy)
				grid[row + gx] = b
				totals[b] = int(totals.get(b, 0)) + 1

	var visited := PackedByteArray()
	visited.resize(n2)
	var queue := PackedInt32Array()
	queue.resize(n2)
	var best_comp := {}
	for start in n2:
		var b := grid[start]
		if b < 0 or visited[start] != 0:
			continue
		visited[start] = 1
		queue[0] = start
		var head := 0
		var tail := 1
		while head < tail:
			var cur := queue[head]
			head += 1
			@warning_ignore("integer_division")
			var cy := cur / n
			var cx := cur - cy * n
			var y0 := maxi(0, cy - 1)
			var y1 := mini(n - 1, cy + 1)
			var x0 := maxi(0, cx - 1)
			var x1 := mini(n - 1, cx + 1)
			for ny in range(y0, y1 + 1):
				var nrow := ny * n
				for nx in range(x0, x1 + 1):
					var nidx := nrow + nx
					if visited[nidx] == 0 and grid[nidx] == b:
						visited[nidx] = 1
						queue[tail] = nidx
						tail += 1
		if tail > int(best_comp.get(b, 0)):
			best_comp[b] = tail

	var min_pct := 100.0
	for b_key: int in totals:
		var tot_b := int(totals[b_key])
		if tot_b > 0:
			min_pct = minf(min_pct, 100.0 * float(int(best_comp.get(b_key, 0))) / float(tot_b))
	return min_pct


func _local_to_lonlat(dx: float, dy: float) -> Vector2:
	var inv := 1.0 / (SQRT2 * _radius_r)
	return Vector2((dx - dy) * inv, (dx + dy) * inv)


func _sea_normal_local(dx: float, dy: float) -> Vector2:
	var h := 14.0
	var gx := _mainland_sdf_local(dx + h, dy) - _mainland_sdf_local(dx - h, dy)
	var gy := _mainland_sdf_local(dx, dy + h) - _mainland_sdf_local(dx, dy - h)
	var g := Vector2(gx, gy)
	if g.length_squared() < 1e-10:
		return Vector2(dx, dy).normalized()
	return (-g).normalized()


func _place_home_city(s: int) -> void:
	# Extract shoreline crossings directly from the 256x256 Chamfer SDF grid (O(N^2) array scan, <1ms)
	var shore_pts: Array[Vector2] = []
	for gy in range(4, GRID_N - 4):
		var dy := -_half_w + (float(gy) + 0.5) * _grid_step
		var row := gy * GRID_N
		for gx in range(4, GRID_N - 4):
			var idx := row + gx
			var d0 := _mainland_sdf_grid[idx]
			var dx := -_half_w + (float(gx) + 0.5) * _grid_step
			var d_right := _mainland_sdf_grid[idx + 1]
			if (d0 <= 0.0 and d_right > 0.0) or (d0 > 0.0 and d_right <= 0.0):
				var t := d0 / (d0 - d_right)
				var sx := dx + t * _grid_step
				if absf(_local_to_lonlat(sx, dy).y) < 0.34:
					shore_pts.append(Vector2(sx, dy))
			var d_down := _mainland_sdf_grid[idx + GRID_N]
			if (d0 <= 0.0 and d_down > 0.0) or (d0 > 0.0 and d_down <= 0.0):
				var ty := d0 / (d0 - d_down)
				var sy := dy + ty * _grid_step
				if absf(_local_to_lonlat(dx, sy).y) < 0.34:
					shore_pts.append(Vector2(dx, sy))

	var prefer_side := -1.0 if (posmod(int(s / 101), 2) == 1) else 1.0
	var best_score := -1e9
	var best_cand := Vector2.ZERO
	var best_n_sea := Vector2(1.0, 0.0)

	var stride := maxf(1.0, float(shore_pts.size()) / 240.0)
	# Tier 0: strict V3 rules; Tier 1: curved bay-mouth ray; Tier 2: relaxed fallback
	for tier in 3:
		var idx_f := 0.0
		while int(idx_f) < shore_pts.size():
			var p_shore := shore_pts[int(idx_f)]
			idx_f += stride
			var max_lat := 0.22 if tier < 2 else 0.34
			if absf(_local_to_lonlat(p_shore.x, p_shore.y).y) >= max_lat:
				continue
			var n_sea := _sea_normal_local(p_shore.x, p_shore.y)
			for d_inland: float in [75.0, 80.0, 86.0, 92.0]:
				var cand := (p_shore - n_sea * d_inland).round()
				var score := _evaluate_home_candidate(cand, p_shore, n_sea, prefer_side, tier)
				if score > best_score:
					best_score = score
					best_cand = cand
					best_n_sea = n_sea
		if best_score > -1e8:
			break

	continent_center = Vector2i(int(roundf(-best_cand.x)), int(roundf(-best_cand.y)))
	@warning_ignore("integer_division")
	var half_i := world_size / 2
	bounds = Rect2i(continent_center - Vector2i(half_i, half_i), Vector2i(world_size, world_size))
	home_sea_dir = best_n_sea.normalized()

	var ocean_cnt := 0
	var total_cnt := 0
	for yy in range(-120, 121, 4):
		for xx in range(-120, 121, 4):
			total_cnt += 1
			if mainland_sdf(float(xx), float(yy)) <= 0.0:
				ocean_cnt += 1
	home_box_ocean_share = float(ocean_cnt) / maxf(1.0, float(total_cnt))


func _evaluate_home_candidate(cand: Vector2, p_shore: Vector2, n_sea: Vector2, prefer_side: float, tier: int) -> float:
	var ll := _local_to_lonlat(cand.x, cand.y)
	var max_lat := 0.22 if tier < 2 else 0.34
	if absf(ll.y) >= max_lat:
		return -1e9

	if _mainland_sdf_local(cand.x, cand.y) < 74.0:
		return -1e9
	for r: float in [24.0, 48.0, 72.0]:
		for k in 16:
			var a := TAU * float(k) / 16.0
			if _mainland_sdf_local(cand.x + cos(a) * r, cand.y + sin(a) * r) <= 2.0:
				return -1e9

	# Harbor exit to open sea
	var open_sea := false
	var angles: Array = [0.0] if tier == 0 else ([0.0, 0.25, -0.25, 0.48, -0.48] if tier == 1 else [0.0, 0.35, -0.35, 0.70, -0.70])
	for ang_off: float in angles:
		var rdir := n_sea.rotated(ang_off)
		var ray_ok := true
		var ray_d := 14.0
		while ray_d < _half_w * 1.5:
			var rp := p_shore + rdir * ray_d
			if maxf(absf(rp.x), absf(rp.y)) >= _half_w * 0.94:
				break
			if _mainland_sdf_local(rp.x, rp.y) > 0.0:
				ray_ok = false
				break
			ray_d += 18.0
		if ray_ok:
			open_sea = true
			break
	if not open_sea and tier < 2:
		return -1e9

	# Inland dry corridor
	var inland := -n_sea
	var req_inland := 220.0 if tier < 2 else 150.0
	var inland_ok := false
	for in_ang: float in [0.0, 0.24, -0.24, 0.45, -0.45]:
		var idir := inland.rotated(in_ang)
		var ok_ray := true
		var idist := 16.0
		while idist <= req_inland:
			var ip := cand + idir * idist
			if _mainland_sdf_local(ip.x, ip.y) <= 0.0:
				ok_ray = false
				break
			idist += 18.0
		if ok_ray:
			inland_ok = true
			break
	if not inland_ok and tier < 2:
		return -1e9

	if tier < 2:
		for deg: float in [0.0, 55.0, -55.0]:
			var gp := cand + inland.rotated(deg_to_rad(deg)) * 72.0
			if _mainland_sdf_local(gp.x, gp.y) <= 0.0:
				return -1e9
		var has_mtn_room := false
		for deg: float in [-42.0, 0.0, 42.0]:
			var mp := cand + inland.rotated(deg_to_rad(deg)) * 145.0
			if _mainland_sdf_local(mp.x, mp.y) >= 38.0:
				has_mtn_room = true
				break
		if not has_mtn_room:
			return -1e9

	# 240x240 Home City box ocean share in [0.12, 0.24], with largest contiguous sea component >= 11.5%
	# so SettlementLayout._find_sea() (which requires a single >10% component) always finds the sea.
	const BOX_N := 21
	var sea_grid := PackedByteArray()
	sea_grid.resize(BOX_N * BOX_N)
	var sea_cnt := 0
	for gy in BOX_N:
		var by := -120 + gy * 12
		for gx in BOX_N:
			var bx := -120 + gx * 12
			if _mainland_sdf_local(cand.x + float(bx), cand.y + float(by)) <= 0.0:
				sea_grid[gy * BOX_N + gx] = 1
				sea_cnt += 1
	var tot_cnt := BOX_N * BOX_N
	var sea_share := float(sea_cnt) / float(tot_cnt)
	var min_sea := 0.12 if tier < 2 else 0.115
	var max_sea := 0.24 if tier < 2 else 0.28
	if sea_share < min_sea or sea_share > max_sea:
		return -1e9
	var max_comp := 0
	var vis := PackedByteArray()
	vis.resize(tot_cnt)
	for s_idx in tot_cnt:
		if sea_grid[s_idx] == 0 or vis[s_idx] == 1:
			continue
		vis[s_idx] = 1
		var q: Array[int] = [s_idx]
		var qh := 0
		while qh < q.size():
			var cur := q[qh]
			qh += 1
			var cx := cur % BOX_N
			var cy := cur / BOX_N
			if cx > 0 and sea_grid[cur - 1] == 1 and vis[cur - 1] == 0:
				vis[cur - 1] = 1
				q.append(cur - 1)
			if cx + 1 < BOX_N and sea_grid[cur + 1] == 1 and vis[cur + 1] == 0:
				vis[cur + 1] = 1
				q.append(cur + 1)
			if cy > 0 and sea_grid[cur - BOX_N] == 1 and vis[cur - BOX_N] == 0:
				vis[cur - BOX_N] = 1
				q.append(cur - BOX_N)
			if cy + 1 < BOX_N and sea_grid[cur + BOX_N] == 1 and vis[cur + BOX_N] == 0:
				vis[cur + BOX_N] = 1
				q.append(cur + BOX_N)
		if q.size() > max_comp:
			max_comp = q.size()
	if float(max_comp) / float(tot_cnt) < 0.115:
		return -1e9

	var tang := Vector2(-n_sea.y, n_sea.x)
	var flank_l := _mainland_sdf_local(p_shore.x + tang.x * 85.0 + n_sea.x * 24.0, p_shore.y + tang.y * 85.0 + n_sea.y * 24.0) / _radius_r
	var flank_r := _mainland_sdf_local(p_shore.x - tang.x * 85.0 + n_sea.x * 24.0, p_shore.y - tang.y * 85.0 + n_sea.y * 24.0) / _radius_r
	var concavity := clampf((flank_l + flank_r) * 5.0, -0.8, 1.8)
	var lat_score := 1.0 - clampf(absf(ll.y) / 0.18, 0.0, 1.4)
	var lon_pen := maxf(0.0, absf(ll.x) - 0.52) * 4.5
	var share_score := 1.0 - absf(sea_share - 0.17) * 8.0
	var side_score := 0.40 if (ll.x * prefer_side > 0.0) else 0.0
	return concavity * 2.2 + lat_score * 1.9 + share_score * 1.6 + side_score - lon_pen


func _calibrate_islets() -> void:
	# Quick shelf calibration on coarse shelf samples so offshore islet count lands near ~8..12
	var shelf_pts := PackedVector2Array()
	var step := maxf(16.0, float(world_size) / 110.0)
	var y := float(bounds.position.y) + 96.0
	var y_end := float(bounds.end.y) - 96.0
	var x_start := float(bounds.position.x) + 96.0
	var x_end := float(bounds.end.x) - 96.0
	while y <= y_end:
		var x := x_start
		while x <= x_end:
			var msdf := mainland_sdf(x, y)
			if msdf > -115.0 and msdf < -26.0:
				shelf_pts.append(Vector2(x, y))
			x += step
		y += step

	if shelf_pts.is_empty():
		_islet_threshold = 0.12
		return

	# Target ~3.5% of shelf samples inside islets (~8-12 scenic islets)
	var lo := -0.45
	var hi := 0.55
	for _it in 6:
		var mid := 0.5 * (lo + hi)
		_islet_threshold = mid
		var hits := 0
		for p in shelf_pts:
			if _islet_sdf_world(p.x, p.y, mainland_sdf(p.x, p.y)) > 0.0:
				hits += 1
		var frac := float(hits) / float(shelf_pts.size())
		if frac >= 0.025 and frac <= 0.055:
			break
		if frac > 0.055:
			lo = mid
		else:
			hi = mid


## The home city's real gates are only known once it is laid out (after this layout): WorldGenerator
## calls this with them when the mine placed from the guessed gates ended up too far from every one.
func refit_starter_mine(real_gates: Array[Vector2i]) -> void:
	_place_starter_mountain_and_mine(real_gates)


func _place_starter_mountain_and_mine(real_gates: Array[Vector2i] = []) -> void:
	var home_inland := -home_sea_dir
	var gates: Array[Vector2i] = []
	for deg: float in [-18.0, 0.0, 18.0]:
		gates.append(Vector2i((home_inland.rotated(deg_to_rad(deg)) * 68.0).round()))
	if not real_gates.is_empty():
		gates = real_gates

	var best_score := -1e9
	var best_center := Vector2i(int(roundf(home_inland.x * 124.0)), int(roundf(home_inland.y * 124.0)))
	var best_ang := home_inland.angle() + PI * 0.5
	var best_rad := 26.0
	var best_mine := best_center + Vector2i(0, 26)
	var best_dist := 999.0

	for tier in 2:
		for deg: float in [-45.0, -35.0, -24.0, -12.0, 0.0, 12.0, 24.0, 35.0, 45.0]:
			var dir := home_inland.rotated(deg_to_rad(deg))
			for dist_c: float in [120.0, 128.0, 136.0, 144.0, 152.0, 160.0, 168.0, 178.0]:
				for rad: float in [24.0, 27.0, 30.0]:
					var cand_c := Vector2i((dir * dist_c).round())
					starter_mountain_center = cand_c
					starter_mountain_radius = rad
					starter_mountain_angle = dir.angle() + PI * 0.5

					if _raw_starter_mountain_sdf(float(cand_c.x), float(cand_c.y)) <= 2.0:
						continue

					var footprint_ok := true
					var bound := int(rad * 1.4) + 3
					for yy in range(cand_c.y - bound, cand_c.y + bound + 1, 5):
						for xx in range(cand_c.x - bound, cand_c.x + bound + 1, 5):
							if _raw_starter_mountain_sdf(float(xx), float(yy)) > 0.0:
								if xx * xx + yy * yy < 96 * 96:
									footprint_ok = false
									break
								if mainland_sdf(float(xx), float(yy)) < 16.0 or _biome_at_xy(float(xx), float(yy)) != BIOME_MEADOW:
									footprint_ok = false
									break
						if not footprint_ok:
							break
					if not footprint_ok:
						continue

					# Step +y out of the mountain's south-facing cliff to locate `starter_mine_cell`
					var mc := cand_c
					var safety := 0
					while _raw_starter_mountain_sdf(float(mc.x), float(mc.y)) > 0.0 and safety < 80:
						mc.y += 1
						safety += 1
					if _raw_starter_mountain_sdf(float(mc.x), float(mc.y)) > 0.0:
						continue
					if _raw_starter_mountain_sdf(float(mc.x), float(mc.y - 1)) <= 0.0:
						continue

					# Require outside 240x240 Home City box (+20t margin on Tier 0) so POI never overlaps home town
					var min_box := 140 if tier == 0 else 128
					var outside_city_box := maxi(absi(mc.x), absi(mc.y)) >= min_box
					if not outside_city_box:
						continue

					var pad_ok := true
					for py in range(mc.y, mc.y + 4):
						for px in range(mc.x - 2, mc.x + 3):
							if _raw_starter_mountain_sdf(float(px), float(py)) > 0.0:
								pad_ok = false
								break
							if mainland_sdf(float(px), float(py)) < 16.0 or _biome_at_xy(float(px), float(py)) != BIOME_MEADOW or px * px + py * py < 96 * 96:
								pad_ok = false
								break
						if not pad_ok:
							break
					if not pad_ok:
						continue

					var near_d := 1e9
					for g in gates:
						near_d = minf(near_d, Vector2(mc - g).length())
					var max_gate_d := 76.0 if tier == 0 else 86.0
					if near_d > max_gate_d or near_d < 30.0:
						continue

					# Gently prefer spots away from 96x96 POI region seams so the mine yard sits wholly inside its region
					var rx_rem := posmod(mc.x, 96)
					var ry_rem := posmod(mc.y, 96)
					var seam_bonus := 8.0 if (rx_rem >= 10 and rx_rem <= 85 and ry_rem >= 10 and ry_rem <= 85) else 0.0
					var box_bonus := 25.0 if outside_city_box else 0.0
					var score := 100.0 - absf(near_d - 58.0) - absf(deg) * 0.6 + seam_bonus + box_bonus
					if score > best_score:
						best_score = score
						best_center = cand_c
						best_ang = starter_mountain_angle
						best_rad = rad
						best_mine = mc
						best_dist = near_d
		if best_score > -1e8:
			break

	starter_mountain_center = best_center
	starter_mountain_angle = best_ang
	starter_mountain_radius = best_rad
	starter_mine_cell = best_mine
	starter_mine_gate_dist = best_dist


func _biome_border_clearance(x: float, y: float, target_biome: int, min_req: float) -> float:
	var r := 16.0
	while r <= 132.0:
		for k in 12:
			var a := TAU * float(k) / 12.0
			var px := x + cos(a) * r
			var py := y + sin(a) * r
			if mainland_sdf(px, py) <= 0.0 or _biome_at_xy(px, py) != target_biome:
				return r - 8.0
		if r > min_req + 32.0:
			return r
		r += 16.0
	return 132.0


func _find_major_city(target_biome: int) -> Vector2i:
	var min_home_dist := maxf(550.0, 0.32 * float(world_size))
	var pref_coast := maxf(180.0, 0.08 * float(world_size))
	var step := maxi(16, int(world_size / 110))

	var reqs := [
		[pref_coast, 88.0, min_home_dist],
		[145.0, 80.0, min_home_dist],
		[100.0, 56.0, maxf(400.0, 0.24 * float(world_size))],
		[40.0, 24.0, 260.0],
	]
	for req: Array in reqs:
		var req_coast: float = req[0]
		var req_border: float = req[1]
		var req_home: float = req[2]
		var best_score := -1e9
		var best_cell := Vector2i.ZERO
		var pad := int(world_size * 0.05)
		var y := bounds.position.y + pad
		var y_end := bounds.end.y - pad
		var x_start := bounds.position.x + pad
		var x_end := bounds.end.x - pad
		while y <= y_end:
			var fy := float(y)
			var x := x_start
			while x <= x_end:
				var fx := float(x)
				var d_home := sqrt(fx * fx + fy * fy)
				if d_home >= req_home and _biome_at_xy(fx, fy) == target_biome:
					var coast_d := mainland_sdf(fx, fy)
					if coast_d >= req_coast:
						var border_d := _biome_border_clearance(fx, fy, target_biome, req_border)
						if border_d >= req_border:
							var score := minf(coast_d, 360.0) * 1.2 + border_d * 1.3 + minf(d_home - req_home, 300.0) * 0.35
							if score > best_score:
								best_score = score
								best_cell = Vector2i(x, y)
				x += step
			y += step
		if best_score > -1e8:
			return best_cell

	return continent_center


func _place_major_cities() -> void:
	major_cities.clear()
	var has_desert := false
	var has_swamp := false
	for i in _mb_biome.size():
		if _mb_biome[i] == BIOME_DESERT:
			has_desert = true
		elif _mb_biome[i] == BIOME_SWAMP:
			has_swamp = true
	if has_desert:
		major_cities.append({
			"id": "desert_city",
			"biome": BIOME_DESERT,
			"cell": _find_major_city(BIOME_DESERT),
		})
	if has_swamp:
		major_cities.append({
			"id": "swamp_city",
			"biome": BIOME_SWAMP,
			"cell": _find_major_city(BIOME_SWAMP),
		})
