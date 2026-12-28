class_name DesertDunes
extends RefCounted
## Continuous asymmetric sinuous desert dune heightfield (tuned in data/desert.json).
## Sampled by DuneMeshView, WorldGenerator.surface_level(), Walker.visual, and lifted desert props.
## Also carves negative sunken lakebed depressions (-0.88..-1.12 levels) underneath desert oasis pools
## AND smooth dry downhill crater bowls (-1.25 levels) with continuous scorch weights around Corrupted Oasis POIs.

const FLAT_CACHE_MAX := 65536
const CRATER_BOWL_OFFSET := Vector2(-0.5, -6.5)  # geometric center of 12x12 crater_pit relative to front portal lip `center`
const CRATER_INNER_R := 7.0  # flat sunken pit floor radius (12x12 circular crater_pit + front portal lip at r=6.52)
const CRATER_OUTER_R := 28.0  # outer bowl rim radius where elevation smoothly returns to 0.0
const CRATER_DEPTH_MAX := 1.65  # smooth downhill crater depression in levels (~53 px at level_px = 32)
const CRATER_FLAT_R := 29.5  # dunes stay flat at 0.0 inside this radius before rising out to CRATER_FLAT_OUTER_R
const CRATER_FLAT_OUTER_R := 36.5

var _gen_ref: WeakRef
var _seed: int
var _max_levels := 2.0
var _wavelength := 16.0
var _cos_a := 0.8829
var _sin_a := 0.4695
var _warp_freq := 0.032
var _warp_amp := 5.2
var _warp_octaves := 3
var _secondary_freq := 0.065
var _secondary_amp := 0.16
var _asymmetry := 0.48
var _crest_sharpness := 1.25
var _flatten_border := 6.0
var _flatten_oasis := 5.5
var _flatten_ruin := 5.0
var _flatten_road := 4.0
var _uphill_cost := 0.25

var _warp := FastNoiseLite.new()
var _secondary := FastNoiseLite.new()
var _macro := FastNoiseLite.new()
var _flat_cache: Dictionary = {}  # Vector2i cell -> float in [0, 1]
var _lock := Mutex.new()
var _wide := 0.0  # the winding dunes: cells from crest to crest,
var _wide_high := 2.3  # levels
var _wide_bend := 6.5


func _init(gen: WorldGenerator) -> void:
	_gen_ref = weakref(gen)
	_seed = gen.world_seed
	var cfg: Dictionary = DesertOases.data().get("dunes", {})
	_max_levels = GameData.num(cfg, "max_levels", 2.0)
	_wavelength = maxf(8.0, GameData.num(cfg, "ridge_wavelength", 16.0))
	var ang := deg_to_rad(GameData.num(cfg, "ridge_angle_deg", 28.0))
	_cos_a = cos(ang)
	_sin_a = sin(ang)
	_warp_freq = GameData.num(cfg, "warp_freq", 0.032)
	_warp_amp = GameData.num(cfg, "warp_amp", 5.2)
	_warp_octaves = int(cfg.get("warp_octaves", 3))
	_secondary_freq = GameData.num(cfg, "secondary_freq", 0.065)
	_secondary_amp = GameData.num(cfg, "secondary_amp", 0.16)
	_asymmetry = clampf(GameData.num(cfg, "asymmetry", 0.48), 0.0, 0.85)
	_crest_sharpness = maxf(0.5, GameData.num(cfg, "crest_sharpness", 1.25))
	_flatten_border = maxf(1.0, GameData.num(cfg, "flatten_border", 6.0))
	_flatten_oasis = maxf(1.0, GameData.num(cfg, "flatten_oasis", 5.5))
	_flatten_ruin = maxf(1.0, GameData.num(cfg, "flatten_ruin", 5.0))
	_flatten_road = maxf(1.0, GameData.num(cfg, "flatten_road", 4.0))
	_uphill_cost = GameData.num(cfg, "uphill_cost", 0.25)

	_warp.seed = _seed + 81001
	_warp.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	_warp.frequency = _warp_freq
	_warp.fractal_type = FastNoiseLite.FRACTAL_FBM
	_warp.fractal_octaves = _warp_octaves

	_secondary.seed = _seed + 82009
	_secondary.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	_secondary.frequency = _secondary_freq
	_secondary.fractal_type = FastNoiseLite.FRACTAL_FBM
	_secondary.fractal_octaves = 2

	_macro.seed = _seed + 83003
	_macro.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	_macro.frequency = 0.0065
	_macro.fractal_type = FastNoiseLite.FRACTAL_FBM
	_macro.fractal_octaves = 2


func is_smooth() -> bool:
	return true


func max_levels() -> float:
	return _max_levels


func uphill_cost() -> float:
	return _uphill_cost


func _g() -> WorldGenerator:
	return _gen_ref.get_ref() as WorldGenerator


## Pure continuous asymmetric dune height in [0, max_levels] before flattening.
## Windward slope rises gently toward (+cos_a, -sin_a) so its normal faces upper-left sunlight;
## leeward slip-face drops steeply into rich golden-amber shade.
func raw_dune_height(p: Vector2) -> float:
	var g := _g()
	if g != null and g.hills != null:
		return _winding_height(p)
	# u increases away from the upper-left sun: (+cos_a, -sin_a)
	var u := p.x * _cos_a - p.y * _sin_a
	var w := _warp.get_noise_2d(p.x, p.y) * _warp_amp
	var phi := (u + w) * (TAU / _wavelength)
	# Phase skew: gentle rise (windward, sunlit), steeper drop (leeward slip-face, shaded).
	var skewed := phi - _asymmetry * sin(phi)
	var wave := 0.5 + 0.5 * sin(skewed)
	var ridge := pow(clampf(wave, 0.0, 1.0), _crest_sharpness)
	var swell := (_secondary.get_noise_2d(p.x, p.y) * 0.5 + 0.5) * _secondary_amp
	var macro_mod := 0.62 + 0.38 * clampf(_macro.get_noise_2d(p.x, p.y) * 0.5 + 0.5, 0.0, 1.0)
	var h := (ridge * (1.0 - _secondary_amp * 0.5) + swell) * macro_mod * _max_levels
	return clampf(h, 0.0, _max_levels)


const SEA_WAYS: Array[Vector2] = [Vector2(1, 0), Vector2(0.71, 0.71), Vector2(0, 1), Vector2(-0.71, 0.71), Vector2(-1, 0), Vector2(-0.71, -0.71), Vector2(0, -1), Vector2(0.71, -0.71)]
const LONG_SIDE := 0.60  # the share of a dune that the wind blows up,
const STEEP_SIDE := 0.27  # and the one its sand slides down; the rest is the flat between two


## The dunes of the 3D world (it alone has hills), after the owner's picture: long unbroken backs that wind side by side, gentle towards
## the wind and the light, with an edge like a knife's, steep and in shade behind it (data/desert.json "winding").
func _winding_height(p: Vector2) -> float:
	var q := _winding(p)
	return profile(q.x) * q.y


## How high a dune is at `d`, its share of the way from the crest (below 0: before it), as shaders/world3d/ground.gdshader has it.
static func profile(d: float) -> float:
	if d < 0.0:
		var k := maxf(1.0 + d / LONG_SIDE, 0.0)
		return k * k * (2.0 - k)
	var m := maxf(1.0 - d / STEEP_SIDE, 0.0)
	return 1.3 * m * m / (m + 0.3)  # (it runs out softly at its foot)


## x: how far a place is from the crest of its dune, in dunes (-LONG_SIDE to 1 - LONG_SIDE), y: how high that crest is, in levels.
func _winding(p: Vector2) -> Vector2:
	if _wide == 0.0:
		var cfg: Dictionary = (DesertOases.data().get("dunes", {}) as Dictionary).get("winding", {})
		_wide_high = GameData.num(cfg, "levels", 3.3)
		_wide_bend = GameData.num(cfg, "bend", 9.0)
		_wide = GameData.num(cfg, "wide", 13.0)
	var bend := _macro.get_noise_2d(p.x * 2.4 + 300.0, p.y * 5.2) * _wide_bend + _warp.get_noise_2d(p.x * 0.7, p.y * 1.7) * 1.3
	var s := (p.x * 0.99 + p.y * 0.12 + bend) / _wide
	var n := floorf(s)
	# (each back has its own height along its crest; it hands over to the next one in the flat between them)
	var tall := clampf(0.86 + 0.42 * _secondary.get_noise_2d(n * 91.0 + p.x * 0.1, p.y * 0.40 + n * 37.0), 0.55, 1.0)
	return Vector2(s - n - LONG_SIDE, tall * _wide_high)


## _winding as it stands in the land: flat where dunes may not be. For Ground3D, which draws the edge finer than its corners lie.
func crest_at(p: Vector2) -> Vector2:
	var c := Vector2i(p.floor())
	var f := p - p.floor()
	var w := lerpf(lerpf(flat_weight(c), flat_weight(c + Vector2i(1, 0)), f.x), lerpf(flat_weight(c + Vector2i(0, 1)), flat_weight(c + Vector2i.ONE), f.x), f.y)
	if w <= 0.0001:
		return Vector2.ZERO
	var q := _winding(p)
	return Vector2(q.x, q.y * w)


## Smooth flatten multiplier in [0, 1] at an integer cell: 0 at non-desert borders, oases,
## ruins, roads, settlements, mountains, and big lakes; 1 deep inside open desert dunes.
func flat_weight(cell: Vector2i) -> float:
	var g := _g()
	if g == null or g._scale < 3:
		return 0.0
	if Dungeons.is_dungeon(cell) or Upstairs.is_upstairs(cell):
		return 0.0
	if g.biome_at(cell) != WorldGenerator.Biome.DESERT:
		return 0.0
	_lock.lock()
	var cached: Variant = _flat_cache.get(cell)
	_lock.unlock()
	if cached != null:
		return float(cached)
	var w := _compute_flat_weight(g, cell)
	_lock.lock()
	if _flat_cache.size() >= FLAT_CACHE_MAX:
		_flat_cache.clear()
	_flat_cache[cell] = w
	_lock.unlock()
	return w


func _compute_flat_weight(g: WorldGenerator, cell: Vector2i) -> float:
	if g.dry_weight(cell) > 0.05:
		return 0.0
	if g.town != null and g.town.clearing.grow(8).has_point(cell):
		return 0.0
	if g.mountains != null and g.mountains.is_rock(cell):
		return 0.0

	var w := 1.0

	# 1. Smooth flatten near non-desert biome borders and mountain edges.
	var fb := ceili(_flatten_border)
	var min_border := _flatten_border + 1.0
	for r in [2, 4, fb]:
		if float(r) >= min_border:
			break
		for d: Vector2i in [
			Vector2i(r, 0), Vector2i(-r, 0), Vector2i(0, r), Vector2i(0, -r),
			Vector2i(r, r), Vector2i(-r, r), Vector2i(r, -r), Vector2i(-r, -r),
		]:
			var nb := cell + d
			if g.biome_at(nb) != WorldGenerator.Biome.DESERT or (g.mountains != null and g.mountains.is_rock(nb)):
				min_border = minf(min_border, Vector2(d).length())
	if min_border <= _flatten_border:
		w = minf(w, smoothstep(1.0, _flatten_border, min_border))
		if w <= 0.001:
			return 0.0

	# 2. Smooth flatten near big lakes / rivers.
	if g.water != null:
		var wd := g.water.depth(cell.x, cell.y, 0.0)
		var far := -16.0 if g.hills != null else -8.0  # (the 3D world: no dunes along a shore, the owner, 28 December)
		if wd > far:
			w = minf(w, smoothstep(far * 0.45 if g.hills != null else -2.0, far, wd))
			if w <= 0.001:
				return 0.0

	if g.hills != null and g.continent != null:  # (the sea has no depth outside its own cells: looked for)
		for r: int in [3, 5, 7, 9, 11, 13]:
			if SEA_WAYS.any(func(d: Vector2) -> bool: return g.is_ocean(cell + Vector2i((d * r).round()))):
				w = minf(w, smoothstep(4.0, 14.0, float(r)))
				break
		if w <= 0.001:
			return 0.0

	# 3. Smooth flatten inside and around oases (water + organic moisture fringe).
	if g.desert_oases != null:
		var oa := g.desert_oases.oasis_near(cell, _flatten_oasis + 1.0)
		if not oa.is_empty():
			var d_center := Vector2(cell - (oa["center"] as Vector2i)).length()
			var outer_r := float(oa["outer_r"])
			w = minf(w, smoothstep(outer_r - 0.5, outer_r + _flatten_oasis, d_center))
			if w <= 0.001:
				return 0.0

		# 4. Smooth flatten around sunken sandstone ruins (nested in a sand cradle).
		var ru := g.desert_oases.ruin_near(cell, ceili(_flatten_ruin) + 1)
		if not ru.is_empty():
			var rr: Rect2i = ru["rect"]
			var dx := maxf(float(rr.position.x - cell.x), maxf(0.0, float(cell.x - (rr.end.x - 1))))
			var dy := maxf(float(rr.position.y - cell.y), maxf(0.0, float(cell.y - (rr.end.y - 1))))
			var dist := sqrt(dx * dx + dy * dy)
			w = minf(w, smoothstep(1.0, _flatten_ruin, dist))
			if w <= 0.001:
				return 0.0

	# 5. Smooth flatten around POIs / settlements (using cached/lightweight lookup).
	if g.pois != null:
		var p_here := g.pois.poi_at(cell)
		if not p_here.is_empty():
			if String(p_here.get("type", "")) == "corrupted_oasis":
				var co_here_ctr: Vector2i = p_here["center"]
				var d_here := (Vector2(cell) - (Vector2(co_here_ctr) + CRATER_BOWL_OFFSET)).length()
				if d_here <= CRATER_FLAT_R:
					return 0.0
				if d_here < CRATER_FLAT_OUTER_R:
					w = minf(w, smoothstep(CRATER_FLAT_R, CRATER_FLAT_OUTER_R, d_here))
					if w <= 0.001:
						return 0.0
			else:
				return 0.0
		# Corrupted Oasis craters carve a smooth 2x sunken bowl (r <= 28..29.5, flat_weight = 0),
		# then transition smoothly onto surrounding normal golden desert dunes (r = 29.5..36.5).
		var co_near := _nearest_corrupted_oasis_center(g, cell, 44)
		if co_near.x != 9999999:
			var d_co := (Vector2(cell) - (Vector2(co_near) + CRATER_BOWL_OFFSET)).length()
			if d_co <= CRATER_FLAT_R:
				return 0.0
			if d_co < CRATER_FLAT_OUTER_R:
				w = minf(w, smoothstep(CRATER_FLAT_R, CRATER_FLAT_OUTER_R, d_co))
				if w <= 0.001:
					return 0.0
		var fr := ceili(_flatten_road)
		for d: Vector2i in [Vector2i(fr, 0), Vector2i(-fr, 0), Vector2i(0, fr), Vector2i(0, -fr)]:
			var pn := g.pois.poi_at(cell + d)
			if not pn.is_empty() and String(pn.get("type", "")) != "corrupted_oasis":
				var pr: Rect2i = pn.get("rect", Rect2i(pn["center"], Vector2i.ONE))
				var dx := maxf(float(pr.position.x - cell.x), maxf(0.0, float(cell.x - (pr.end.x - 1))))
				var dy := maxf(float(pr.position.y - cell.y), maxf(0.0, float(cell.y - (pr.end.y - 1))))
				w = minf(w, smoothstep(0.5, _flatten_road, sqrt(dx * dx + dy * dy)))

	# 6. Smooth flatten around roads (only if roads are already routed here; never trigger routing).
	if g.roads != null and not g.roads._busy and g.roads.is_warm(cell):
		if g.roads.is_road(cell):
			return 0.0
		var min_rd := _flatten_road + 1.0
		var fr := ceili(_flatten_road)
		for r in [1, 2, fr]:
			if float(r) >= min_rd:
				break
			for d: Vector2i in [Vector2i(r, 0), Vector2i(-r, 0), Vector2i(0, r), Vector2i(0, -r)]:
				if g.roads.is_road(cell + d):
					min_rd = minf(min_rd, float(r))
		if min_rd <= _flatten_road:
			w = minf(w, smoothstep(1.0, _flatten_road, min_rd))

	return clampf(w, 0.0, 1.0)


## Fast region-cached lookup for the nearest surface `corrupted_oasis` POI center within `max_pad`
## cells of `cell`, or Vector2i(9999999, 0) if none.
func _nearest_corrupted_oasis_center(g: WorldGenerator, cell: Vector2i, max_pad: int = 24) -> Vector2i:
	if g == null or g.pois == null or g._scale < 3:
		return Vector2i(9999999, 0)
	if Dungeons.is_dungeon(cell) or Upstairs.is_upstairs(cell):
		return Vector2i(9999999, 0)
	var base_reg := g.pois.region_of(cell)
	var rsz := g.pois.region
	var local_x := posmod(cell.x, rsz)
	var local_y := posmod(cell.y, rsz)
	var rx_min := -1 if local_x < max_pad else 0
	var rx_max := 1 if local_x > rsz - max_pad else 0
	var ry_min := -1 if local_y < max_pad else 0
	var ry_max := 1 if local_y > rsz - max_pad else 0
	var best := Vector2i(9999999, 0)
	var best_d2 := float(max_pad * max_pad)
	for dry in range(ry_min, ry_max + 1):
		for drx in range(rx_min, rx_max + 1):
			var rr := base_reg + Vector2i(drx, dry)
			var co_ctr := g.pois.maw_of(rr)  # (not rolled(): a town may have its land)
			if co_ctr != Pois.NO_MAW:
				var d2 := (Vector2(cell) - (Vector2(co_ctr) + CRATER_BOWL_OFFSET)).length_squared()
				if d2 < best_d2:
					best_d2 = d2
					best = co_ctr
	return best


## Smooth C1-continuous downhill depression (positive levels, subtracted from height) inside a
## Corrupted Oasis empty-lakebed crater bowl: 0.0 outside r ≈ 27..29, sloping smoothly downhill
## across r = 28 -> 7.0 down to CRATER_DEPTH_MAX (1.65 levels = ~53 px lower) across the 12x12 pit floor!
func crater_depth_at(p: Vector2) -> float:
	var g := _g()
	if g == null or g.pois == null or g._scale < 3:
		return 0.0
	var cell := Vector2i(roundi(p.x), roundi(p.y))
	var co_ctr := _nearest_corrupted_oasis_center(g, cell, 38)
	if co_ctr.x == 9999999:
		return 0.0
	var bowl_ctr := Vector2(co_ctr) + CRATER_BOWL_OFFSET
	var dp := p - bowl_ctr
	var r := dp.length()
	if r >= CRATER_FLAT_R:
		return 0.0
	var ang := atan2(dp.y, dp.x)
	var r_rim := CRATER_OUTER_R + 0.70 * sin(ang * 3.0 + float(co_ctr.x) * 0.17) + 0.45 * cos(ang * 5.0 - float(co_ctr.y) * 0.13)
	if r >= r_rim:
		return 0.0
	if r <= CRATER_INNER_R:
		return CRATER_DEPTH_MAX
	var t := clampf((r_rim - r) / maxf(r_rim - CRATER_INNER_R, 1.0), 0.0, 1.0)
	var s := t * t * (3.0 - 2.0 * t)
	return s * CRATER_DEPTH_MAX


## Continuous rim-collar cover weight in [0, 1] bridging the Corrupted Oasis sunken bowl
## (r <= CRATER_OUTER_R) seamlessly across the flat crater shoulder (r = 27..31.5) onto
## the surrounding raised dunes so DuneMeshView never leaves a hollow un-meshed ring.
func crater_collar_weight_at(p: Vector2) -> float:
	var g := _g()
	if g == null or g.pois == null or g._scale < 3:
		return 0.0
	var cell := Vector2i(roundi(p.x), roundi(p.y))
	var co_ctr := _nearest_corrupted_oasis_center(g, cell, 44)
	if co_ctr.x == 9999999:
		return 0.0
	var bowl_ctr := Vector2(co_ctr) + CRATER_BOWL_OFFSET
	var r := (p - bowl_ctr).length()
	if r >= CRATER_FLAT_R + 4.5:
		return 0.0
	if r <= CRATER_FLAT_R + 2.0:
		return 1.0
	return 1.0 - smoothstep(CRATER_FLAT_R + 2.0, CRATER_FLAT_R + 4.5, r)


## Smooth organic scorched-earth weight in [0, 1] around every Corrupted Oasis crater (2x scale):
##   - ~1.0 solidly across the entire inner bowl (r <= ~20..22)
##   - noise-modulated organic feather across r = 19..29 into normal sunlit golden desert
##   - strictly 0.0 outside r >= 31.0.
func scorch_weight_at(p: Vector2) -> float:
	var g := _g()
	if g == null or g.pois == null or g._scale < 3:
		return 0.0
	var cell := Vector2i(roundi(p.x), roundi(p.y))
	var co_ctr := _nearest_corrupted_oasis_center(g, cell, 40)
	if co_ctr.x == 9999999:
		return 0.0
	var bowl_ctr := Vector2(co_ctr) + CRATER_BOWL_OFFSET
	var dp := p - bowl_ctr
	var r := dp.length()
	if r >= 31.0:
		return 0.0
	if r <= 17.5:
		return 1.0
	var ang := atan2(dp.y, dp.x)
	var lobe := 1.45 * sin(ang * 5.0 + float(co_ctr.x) * 0.13) + 1.05 * cos(ang * 3.0 - float(co_ctr.y) * 0.17)
	var n_warp := _secondary.get_noise_2d(p.x * 0.9, p.y * 0.9) * 2.4 + _warp.get_noise_2d(p.x * 1.6, p.y * 1.6) * 1.3
	var r_eff := r - (lobe + n_warp) * smoothstep(17.5, 22.5, r)
	var raw := 1.0 - smoothstep(20.5, 28.5, r_eff)
	var env := 1.0 - smoothstep(28.0, 31.0, r)
	return clampf(raw * env, 0.0, 1.0)


## Continuous height (in height levels) at any floating-point cell position:
##   - [0, max_levels] across open desert dunes
##   - 0.0 at biome borders, oasis rims, ruins, roads, and non-desert biomes
##   - negative (-0.88..-1.12 at pool center) inside sunken oasis lakebeds
##   - negative (down to -1.25 levels at pit floor) inside Corrupted Oasis crater bowls!
func dune_height(cell_f: Vector2) -> float:
	var ix := floori(cell_f.x)
	var iy := floori(cell_f.y)
	var fx := cell_f.x - float(ix)
	var fy := cell_f.y - float(iy)
	var w00 := flat_weight(Vector2i(ix, iy))
	var w10 := flat_weight(Vector2i(ix + 1, iy)) if fx > 0.0001 else w00
	var w01 := flat_weight(Vector2i(ix, iy + 1)) if fy > 0.0001 else w00
	var w11 := flat_weight(Vector2i(ix + 1, iy + 1)) if (fx > 0.0001 and fy > 0.0001) else w00
	var fw := lerpf(lerpf(w00, w10, fx), lerpf(w01, w11, fx), fy)
	var h := raw_dune_height(cell_f) * fw if fw > 0.0001 else 0.0
	var g := _g()
	if g != null and fw < 0.05:
		var bd := g.desert_oases.basin_depth_at(cell_f) if g.desert_oases != null else 0.0
		var cd := crater_depth_at(cell_f)
		var dep := maxf(bd, cd)
		if dep > 0.0:
			h -= dep
	return h


## Analytical-style finite-difference normal of the dune / basin surface (z up, in cell units).
func dune_normal(cell_f: Vector2) -> Vector3:
	const EPS := 0.25
	var hx := (dune_height(cell_f + Vector2(EPS, 0.0)) - dune_height(cell_f - Vector2(EPS, 0.0))) / (2.0 * EPS)
	var hy := (dune_height(cell_f + Vector2(0.0, EPS)) - dune_height(cell_f - Vector2(0.0, EPS))) / (2.0 * EPS)
	# Scale vertical height in levels (~0.85 cells per level visually) for crisp Cycles-matched shading.
	return Vector3(-hx * 1.45, -hy * 1.45, 1.0).normalized()


func clear_cache() -> void:
	_lock.lock()
	_flat_cache.clear()
	_lock.unlock()


## Immutable scalar parameter snapshot for worker-thread LocalEval (zero shared state).
func export_params() -> Dictionary:
	return {
		"seed": _seed,
		"max_levels": _max_levels,
		"wavelength": _wavelength,
		"cos_a": _cos_a,
		"sin_a": _sin_a,
		"warp_freq": _warp_freq,
		"warp_amp": _warp_amp,
		"warp_octaves": _warp_octaves,
		"secondary_freq": _secondary_freq,
		"secondary_amp": _secondary_amp,
		"asymmetry": _asymmetry,
		"crest_sharpness": _crest_sharpness,
	}


## Thread-isolated dune math evaluator with its own local FastNoiseLite instances.
class LocalEval extends RefCounted:
	var _max_levels: float
	var _wavelength: float
	var _cos_a: float
	var _sin_a: float
	var _warp_amp: float
	var _secondary_amp: float
	var _asymmetry: float
	var _crest_sharpness: float
	var _warp := FastNoiseLite.new()
	var _secondary := FastNoiseLite.new()
	var _macro := FastNoiseLite.new()

	func _init(p: Dictionary) -> void:
		var sd: int = p["seed"]
		_max_levels = float(p["max_levels"])
		_wavelength = float(p["wavelength"])
		_cos_a = float(p["cos_a"])
		_sin_a = float(p["sin_a"])
		_warp_amp = float(p["warp_amp"])
		_secondary_amp = float(p["secondary_amp"])
		_asymmetry = float(p["asymmetry"])
		_crest_sharpness = float(p["crest_sharpness"])
		_warp.seed = sd + 81001
		_warp.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
		_warp.frequency = float(p["warp_freq"])
		_warp.fractal_type = FastNoiseLite.FRACTAL_FBM
		_warp.fractal_octaves = int(p["warp_octaves"])
		_secondary.seed = sd + 82009
		_secondary.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
		_secondary.frequency = float(p["secondary_freq"])
		_secondary.fractal_type = FastNoiseLite.FRACTAL_FBM
		_secondary.fractal_octaves = 2
		_macro.seed = sd + 83003
		_macro.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
		_macro.frequency = 0.0065
		_macro.fractal_type = FastNoiseLite.FRACTAL_FBM
		_macro.fractal_octaves = 2

	func raw_height(px: float, py: float) -> float:
		var u := px * _cos_a - py * _sin_a
		var w := _warp.get_noise_2d(px, py) * _warp_amp
		var phi := (u + w) * (TAU / _wavelength)
		var skewed := phi - _asymmetry * sin(phi)
		var wave := 0.5 + 0.5 * sin(skewed)
		var ridge := pow(clampf(wave, 0.0, 1.0), _crest_sharpness)
		var swell := (_secondary.get_noise_2d(px, py) * 0.5 + 0.5) * _secondary_amp
		var macro_mod := 0.62 + 0.38 * clampf(_macro.get_noise_2d(px, py) * 0.5 + 0.5, 0.0, 1.0)
		var h := (ridge * (1.0 - _secondary_amp * 0.5) + swell) * macro_mod * _max_levels
		return clampf(h, 0.0, _max_levels)
