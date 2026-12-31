class_name WorldGenerator
extends RefCounted
## Pure, deterministic terrain generation. The same seed always gives the same world.
## Has no scene-tree dependencies, so it can be tested headless and reused by the
## offline-progress simulation later.
##
## Per cell: the home city (if the cell is in it, see SettlementTown) overrides everything. Otherwise
## layers of noise pick the biome (rarity, moisture, ruggedness), then the terrain
## (water/sand by height, trees by forest noise, rocks/tall grass by detail noise)
## using that biome's settings. Each biome has a danger level (1-5) for monsters.

enum Tile { GRASS, TALL_GRASS, SAND, WATER, TREE, ROCK, ROAD, BUILDING, WALL, VOID, FLOOR, OUTCROP, MARSH }
enum Biome { MEADOW, SWAMP, DESERT }

const TILE_NAMES := ["Grass", "Tall grass", "Sand", "Water", "Tree", "Rock", "Road", "Building", "Wall", "Void", "Floor", "Outcrop", "Marsh"]
const BIOME_NAMES := ["Meadows", "Swamp", "Desert"]
const BIOME_KEYS := ["meadow", "swamp", "desert"]
const RARE_BIOMES: Array[int] = [Biome.DESERT]
const BLOCKING: Array[int] = [Tile.WATER, Tile.TREE, Tile.ROCK, Tile.BUILDING, Tile.WALL, Tile.VOID, Tile.OUTCROP]


## Terrain settings for one biome.
class BiomeParams:
	var danger: int
	var water_level: float
	var sand_level: float
	var forest_threshold: float
	var tree_density_in_forest: float
	var tree_density_outside: float
	var rock_threshold: float
	var tall_grass_threshold: float

	func _init(defaults: Dictionary, overrides: Dictionary) -> void:
		var d := defaults.duplicate()
		d.merge(overrides, true)
		danger = int(d.get("danger", 1))
		water_level = GameData.num(d, "water_level", -0.3)
		sand_level = GameData.num(d, "sand_level", -0.22)
		forest_threshold = GameData.num(d, "forest_threshold", 0.15)
		tree_density_in_forest = GameData.num(d, "tree_density_in_forest", 0.4)
		tree_density_outside = GameData.num(d, "tree_density_outside", 0.012)
		rock_threshold = GameData.num(d, "rock_threshold", 0.7)
		tall_grass_threshold = GameData.num(d, "tall_grass_threshold", 0.45)


var world_seed: int
## The home city at the world origin, seen through the old town API (SettlementTown wraps the
## procedural Settlement; roadmap 14.3). Villages have their own, in their location (pois).
var town: SettlementTown
## Height levels of the home city and the villages (the default height provider).
var relief: SettlementRelief
var pois: Pois  # cemeteries, forts, camps, huts, shrines, villages, extra cities
## Where the extra cities go and what kind each village is (roadmap 14.10).
var sites: WorldSites
var roads: Roads  # roads and paths between settlements, dungeons and other places
var dungeons: Dungeons  # instanced dungeon levels (their own part of the grid)
var upstairs: Upstairs  # upper floors of tall buildings (their own part of the grid too)
## Settlement interiors in play (roadmap 14.4): furniture, room walls, stairs, night locks.
var interiors := Interiors.new()
var waystones: Waystones  # portal circles for travelling between known ones
var town_grassland_radius: int
## Things built into the world after generation (the hero's house): cell -> Tile.
var structures: Dictionary = {}
## Extra safe zones (around the hero's house).
var safe_rects: Array[Rect2i] = []
## The hero's fenced land and the cell before the house door (Land, Housing): short grass there, no wild plants, and
## nothing growing over the front steps.
var hero_lot := Rect2i()
var hero_doorstep := Vector2i(1 << 29, 0)

## Biome region size: 1 = small patches (saves made before roadmap biome scale), 2 = regions
## ~1,600 tiles across, 3 = the same plus big lakes and rivers and few ponds (WaterSystem; scale-2 worlds keep their many small lakes). Saved with the world (SaveGame sets it when reading, like the city layout).
const BIOME_SCALE_CURRENT := 3
static var biome_scale: int = BIOME_SCALE_CURRENT

const CONTINENT_VERSION_CURRENT := 1
const WORLD_SIZE_DEFAULT := 2000
static var continent_version: int = CONTINENT_VERSION_CURRENT
static var world_size: int = WORLD_SIZE_DEFAULT
static var _last_home_mode := Vector3i(-1, -1, -1)

var continent: ContinentLayout = null
var _continent_version := 0
var _world_size := 0
var _layout_version := 0  # the settlements' layout version when this world was made (its cache is kept under it)

var _height := FastNoiseLite.new()
var _forest := FastNoiseLite.new()
var _detail := FastNoiseLite.new()
var _moisture := FastNoiseLite.new()
var _rugged := FastNoiseLite.new()
var _rarity := FastNoiseLite.new()
var mountains: Mountains
var cache_used := false  # made from a WorldCache
var water: WaterSystem  # biome scale 3: big lakes and rivers
var desert_oases: DesertOases  # rare lush oases & occasional sunken sandstone ruins in deep desert
var desert_dunes: DesertDunes  # dual-mode (smooth / stepped) desert dune heightfield
var ponds: LandPonds  # the ponds of the green country, laid after all else (null: none)
var hills: RollingHills  # the 3D view's rolling land (main.gd), null: level
var _bank_width := 3.0
var _raw_lo := 0.0  # raw_wet: below this height every biome has water (see there)
var _raw_hi := 0.0  # ...and above this none has
var _pond_shift := 0.0  # biome scale 3: ponds need this much lower ground (fewer, smaller)

var _rare_threshold: float
var _swamp_moisture: float
var _params: Array[BiomeParams] = []

var _quarry_region := 72
var _quarry_chance := 0.3
var _quarry_radius := Vector2i(4, 7)
var _quarry_ring_rock := 0.7
var _quarry_inner_rock := 0.1
var _quarry_town_margin := 20
var _quarry_cache: Dictionary = {}  # region -> {center, radius} or {}


## `cache`: the tables of a valid WorldCache for this seed (read ahead on a worker), or {}.
## The home city's layout as made (SettlementLayout.snapshot), kept in the world cache.
var home_layout := PackedByteArray()
var home_relief := PackedByteArray()  # its height levels and ramps (SettlementTown._make_relief)
var home_fields := {}  # its walk fields to the services (SettlementTown._svc_fields)


func _init(seed_value: int, cfg: Dictionary, cache: Dictionary = {}) -> void:
	var t_init := Time.get_ticks_usec()
	LoadDetail.note("World: continents and mountains")
	world_seed = seed_value
	_scale = biome_scale  # (this world's biome scale, fixed when it is made)
	_continent_version = continent_version
	_world_size = world_size
	_layout_version = BuildingShape.layout_version
	if _continent_version >= 1 and _world_size > 0 and _scale >= 3:
		continent = ContinentLayout.new(seed_value, _world_size, cfg.get("continent", {}))
	var home_mode := Vector3i(_scale, _continent_version if continent != null else 0, _world_size if continent != null else 0)
	if home_mode != _last_home_mode:
		_last_home_mode = home_mode
		SettlementTown.clear_caches()
	mountains = Mountains.new(seed_value, cfg.get("mountains", {}), continent)
	town_grassland_radius = int(cfg.get("town_grassland_radius", 40))
	if BuildingShape.layout_version >= SettlementLayout.NEW_LOTS:  # (its city stands on a wider site)
		town_grassland_radius = maxi(town_grassland_radius, SettlementLayout.site_size_for("city", GameData.load_json(Settlement.LAYOUT_DATA_PATH)).x / 2)
	var dry: Dictionary = cfg.get("city_dry", {})
	_dry_core = GameData.num(dry, "core", 60.0)
	_dry_fade = maxf(1.0, GameData.num(dry, "fade", 50.0))
	_configure_noise(_height, cfg.get("height", {}), seed_value)
	_configure_noise(_forest, cfg.get("forest", {}), seed_value + 1013)
	_configure_noise(_detail, cfg.get("detail", {}), seed_value + 7919)
	_configure_noise(_moisture, cfg.get("moisture", {}), seed_value + 31337)
	_configure_noise(_rugged, cfg.get("rugged", {}), seed_value + 65521)
	_configure_noise(_rarity, cfg.get("rarity", {}), seed_value + 99991)
	_marsh_cost = maxf(1.0, GameData.num(cfg.get("marsh", {}), "cost", 2.0))
	_min_pond = int(cfg.get("min_pond_tiles", 0))
	GridPathfinder.marsh_cost = _marsh_cost
	LoadDetail.note("World: biome regions")
	_setup_regions(cfg.get("biome_regions_v3", cfg.get("biome_regions", {})) if _scale >= 3 else cfg.get("biome_regions", {}), seed_value)
	_rare_threshold = GameData.num(cfg, "rare_threshold", 0.34)
	_swamp_moisture = GameData.num(cfg, "swamp_moisture", 0.12)

	var qc: Dictionary = cfg.get("quarries", {})
	_quarry_region = int(qc.get("region", 72))
	_quarry_chance = GameData.num(qc, "chance", 0.3)
	var qr: Array = qc.get("radius", [4, 7])
	_quarry_radius = Vector2i(int(qr[0]), int(qr[1]))
	_quarry_ring_rock = GameData.num(qc, "ring_rock", 0.7)
	_quarry_inner_rock = GameData.num(qc, "inner_rock", 0.1)
	_quarry_town_margin = int(qc.get("town_margin", 20))

	var defaults: Dictionary = cfg.get("defaults", {})
	var biomes: Dictionary = cfg.get("biomes", {})
	for key: String in BIOME_KEYS:
		_params.append(BiomeParams.new(defaults, biomes.get(key, {})))
	if _scale >= 3:
		var wc: Dictionary = cfg.get("water_v2", {})
		_pond_shift = GameData.num(wc, "pond_shift", 0.12)
		_bank_width = GameData.num(wc, "bank", 3.0)
		LoadDetail.note("World: rivers and lakes")
		water = WaterSystem.new(self, seed_value, wc)
		var thr: Array[float] = []
		for b in _params.size():
			thr.append(_params[b].water_level - (0.0 if b == Biome.SWAMP else _pond_shift))
		_raw_lo = thr.min() - 0.0001
		_raw_hi = thr.max() + 0.0001
	var gp := _gprof("noise+water", t_init)
	LoadDetail.note("World: where the cities and villages go")
	sites = WorldSites.new(self)  # (before the home city: dry_weight asks it)
	desert_oases = DesertOases.new(self)
	desert_dunes = DesertDunes.new(self)
	cache_used = not cache.is_empty()
	if cache_used:
		WorldCache.apply(self, cache, false)
	gp = _gprof("sites", gp)
	# The home city is laid out on the land itself (its site is sampled from the noise above),
	# so it comes after the noise; the locations, roads and the rest ask it questions.
	LoadDetail.note("World: the home city")
	town = SettlementTown.home(self)
	_refit_starter_mine()
	gp = _gprof("home town", gp)
	LoadDetail.note("World: places and roads")
	pois = Pois.new(self)
	roads = Roads.new(self)
	if cache_used:
		WorldCache.apply(self, cache, true)
	LoadDetail.note("World: dungeons, stairs and waystones")
	dungeons = Dungeons.new(self)
	upstairs = Upstairs.new(self)
	waystones = Waystones.new(self)
	relief = SettlementRelief.new(self)
	set_height_provider(relief)
	if LandPonds.wanted():
		ponds = LandPonds.new(self)
	_gprof("pois..relief", gp)


## The continent guesses the home city's gates before the city exists; when its starter mine ends up
## over `STARTER_MINE_REACH` from every real gate or exit, place it again from the real ones.
const STARTER_MINE_REACH := 100.0
func _refit_starter_mine() -> void:
	if continent == null or town == null:
		return
	var real: Array[Vector2i] = []
	for gc in town.gates:
		real.append(gc)
	for ex: Dictionary in town.exits:
		real.append(ex["cell"])
	if real.is_empty():
		return
	var near := 1e9
	for gc in real:
		near = minf(near, Vector2(continent.starter_mine_cell - gc).length())
	if near <= STARTER_MINE_REACH:
		return
	continent.refit_starter_mine(real)
	_base_cache.clear()
	_class3_cache.clear()
	_quarry_cache.clear()
	_pond_cache.clear()


## Dev: GENPROF=1 prints how long each part of making the world took (microseconds in, now out).
func _gprof(what: String, t0: int) -> int:
	var now := Time.get_ticks_usec()
	if OS.has_environment("GENPROF"):
		print("GENPROF %-14s %7.1f ms" % [what, (now - t0) / 1000.0])
	return now


func _configure_noise(noise: FastNoiseLite, cfg: Dictionary, noise_seed: int) -> void:
	noise.seed = noise_seed
	noise.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	noise.frequency = GameData.num(cfg, "frequency", 0.02)
	noise.fractal_type = FastNoiseLite.FRACTAL_FBM
	noise.fractal_octaves = int(cfg.get("octaves", 3))


static func _is_offmap_space(cell: Vector2i) -> bool:
	return cell.x >= Dungeons.BASE_X or cell.x <= Upstairs.UP_X


func is_finite_continent() -> bool:
	return continent != null


func is_ocean(cell: Vector2i) -> bool:
	return continent != null and not _is_offmap_space(cell) and continent.is_ocean(cell)


func is_mainland(cell: Vector2i) -> bool:
	if _is_offmap_space(cell):
		return false
	return continent.is_mainland(cell) if continent != null else true


func world_bounds() -> Rect2i:
	return continent.bounds if continent != null else Rect2i()


## Which biome a cell is in. The land around the town is always Meadows.
## Rare biomes (Desert) can appear anywhere else in the world; mountains span all 3 biomes.
func biome_at(cell: Vector2i) -> int:
	if continent != null:
		return Biome.MEADOW if _is_offmap_space(cell) else continent.biome_at(cell)
	if cell.length_squared() <= town_grassland_radius * town_grassland_radius:
		return Biome.MEADOW
	if _scale >= 2:
		return _region_biome(cell)
	var x := float(cell.x)
	var y := float(cell.y)
	if _rarity.get_noise_2d(x, y) > _rare_threshold:
		return Biome.DESERT
	if _moisture.get_noise_2d(x, y) > _swamp_moisture:
		return Biome.SWAMP
	return Biome.MEADOW


# --- Biome regions (biome scale 2) ---------------------------------------------------------------
# Irregular regions of varied size. The sites are those of a hex lattice (spacing ~`spacing`; a hex lattice can be
# 3-coloured so no two neighbours share a biome), thrown about by a big jitter and each given its own size (a
# multiplicative weight, so cells are arcs not straight edges), and the point asked about is first pushed around by a
# strong multi-octave warp (so the borders wander at every scale). The biome is that of the site with the smallest
# distance / size. The meadow's sites are bigger (40 / 30 / 30 shares), the home site at the origin is always meadow.

var _scale := 2
var _marsh_cost := 2.0
var _reg_spacing := 1900.0
var _reg_jitter := 450.0
var _reg_size := 0.3  # sizes are 1 +- this
var _reg_meadow := 1.15  # meadow sites are this much bigger
var _reg_swap := false  # which of the other two colours is the swamp (from the seed)
var _reg_warp_amp := 300.0
var _reg_lip := 4.0  # how far a step of one tile can move the warped point (an upper bound)
var _reg_margin := 250.0  # a block whose centre scores this much better than every site of another biome is all one biome
var _warp_x := FastNoiseLite.new()
var _warp_y := FastNoiseLite.new()
var _big_amp := 0.0
var _fine_amp := 0.0  # biome scale 3: a small, fast warp that makes borders lobed and fingered
var _fine_x := FastNoiseLite.new()
var _fine_y := FastNoiseLite.new()
var _big_x := FastNoiseLite.new()
var _big_y := FastNoiseLite.new()
var _sites: Dictionary = {}  # Vector2i (i, j) -> Vector4(x, y, size, biome)
# Biome scale 3: random sites instead of the hex lattice. Each `_v3_cell` square holds 0-2 candidate sites (`counts` =
# the chances of 0, 1, 2) at random places; a candidate stays unless a candidate within `min_dist` has a higher random
# priority (a Matern thinning: random, yet never two sites close together). The biome is picked at random by `shares`.
# The site at the origin is always there (a meadow, the biggest size).
var _v3_cell := 1500.0
var _v3_counts := PackedFloat32Array([0.25, 0.5, 0.25])
var _v3_min := 650.0
var _v3_shares := PackedFloat32Array([0.4, 0.3, 0.3])
var _v3_adjacent := 2100.0
var _class3_cache: Dictionary = {}
var _nb3: Dictionary = {}  # Vector2i cell -> the kept sites of the 5 x 5 cells round it (see _nb3_of)
var _sites3: Dictionary = {}  # Vector2i cell -> PackedFloat32Array rows (x, y, size, biome)
var _cands3: Dictionary = {}  # Vector2i cell -> PackedFloat32Array rows (x, y, size, biome, priority)
var _sites_lock := Mutex.new()


func _setup_regions(rc: Dictionary, seed_value: int) -> void:
	_reg_spacing = GameData.num(rc, "spacing", 1900.0)
	_reg_jitter = GameData.num(rc, "jitter", 450.0)
	_reg_size = clampf(GameData.num(rc, "size_spread", 0.3), 0.0, 0.6)
	_reg_meadow = GameData.num(rc, "meadow_size", 1.15)
	_reg_swap = hash([seed_value, "biome_swap"]) % 2 == 0
	if _scale >= 3:
		_v3_cell = GameData.num(rc, "cell", 1500.0)
		var cn: Array = rc.get("counts", [0.25, 0.5, 0.25])
		_v3_counts = PackedFloat32Array([float(cn[0]), float(cn[1]), float(cn[2])])
		_v3_min = GameData.num(rc, "min_dist", 650.0)
		_v3_adjacent = GameData.num(rc, "adjacent", 2100.0)
		var sh: Array = rc.get("shares", [0.4, 0.3, 0.3])
		_v3_shares = PackedFloat32Array([float(sh[0]), float(sh[1]), float(sh[2])])
	_reg_warp_amp = GameData.num(rc, "warp_amp", 300.0)
	var freq := GameData.num(rc, "warp_freq", 0.001)
	var octaves := int(rc.get("warp_octaves", 3))
	_big_amp = GameData.num(rc, "big_warp_amp", 0.0)
	var big_freq := GameData.num(rc, "big_warp_freq", 0.00015)
	var big_octaves := int(rc.get("big_warp_octaves", 2))
	for n: FastNoiseLite in [_warp_x, _warp_y, _big_x, _big_y]:
		var big := n == _big_x or n == _big_y
		n.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
		n.frequency = big_freq if big else freq
		n.fractal_type = FastNoiseLite.FRACTAL_FBM
		n.fractal_octaves = big_octaves if big else octaves
	_fine_amp = GameData.num(rc, "fine_warp_amp", 0.0)
	var fine_freq := GameData.num(rc, "fine_warp_freq", 0.0015)
	var fine_oct := int(rc.get("fine_warp_octaves", 2))
	for n: FastNoiseLite in [_fine_x, _fine_y]:
		n.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
		n.frequency = fine_freq
		n.fractal_type = FastNoiseLite.FRACTAL_FBM
		n.fractal_octaves = fine_oct
	_fine_x.seed = seed_value + 2121212
	_fine_y.seed = seed_value + 3131313
	_warp_x.seed = seed_value + 424243
	_warp_y.seed = seed_value + 848489
	_big_x.seed = seed_value + 1272727
	_big_y.seed = seed_value + 1696969
	# Bound on the warp's slope (measured: a component's slope is below about 2 x frequency x octaves). The warp must
	# not fold the map (amp x slope near 1 or less), or speckles of other biomes appear.
	var slope := _reg_warp_amp * freq * 2.1 * float(octaves) + _big_amp * big_freq * 2.1 * float(big_octaves) + _fine_amp * fine_freq * 2.1 * float(fine_oct)
	_reg_lip = 1.0 + 1.4143 * slope
	# half a block's diagonal, times that, times the two sites' (1 / size) slopes
	_reg_margin = 2.0 / (1.0 - _reg_size) * 22.7 * _reg_lip


## The site (i, j) of the hex lattice: its position, size and biome. The home site (0, 0) sits exactly at the origin
## (a meadow, the biggest size), so the home city lies well inside a meadow region.
func _site(i: int, j: int) -> Vector4:
	var key := Vector2i(i, j)
	_sites_lock.lock()
	var s: Variant = _sites.get(key)
	if s == null:
		var row := _reg_spacing * 0.8660254
		var x := i * _reg_spacing + (_reg_spacing * 0.5 if (j & 1) != 0 else 0.0)
		var y := j * row
		var size := 1.0 + (cell_random(key, 703) * 2.0 - 1.0) * _reg_size
		if i != 0 or j != 0:
			x += (cell_random(key, 701) * 2.0 - 1.0) * _reg_jitter
			y += (cell_random(key, 702) * 2.0 - 1.0) * _reg_jitter
		else:
			size = 1.0 + _reg_size
		var q := i - (j - (j & 1)) / 2  # axial coordinates: every neighbour has another colour of (q - r) mod 3
		var color := posmod(q - j, 3)
		var cls := Biome.MEADOW if color == 0 else ((Biome.SWAMP if color == 1 else Biome.DESERT) if not _reg_swap else (Biome.DESERT if color == 1 else Biome.SWAMP))
		if cls == Biome.MEADOW:
			size *= _reg_meadow
		s = Vector4(x, y, size, float(cls))
		if _sites.size() > 20000:
			_sites.clear()
		_sites[key] = s
	_sites_lock.unlock()
	return s


## Candidate sites of a scale-3 cell: rows of (x, y, base size, 0, priority). Call with `_sites_lock` held.
func _cands3_of(i: int, j: int) -> PackedFloat32Array:
	var key := Vector2i(i, j)
	var v: Variant = _cands3.get(key)
	if v != null:
		return v
	var out := PackedFloat32Array()
	var r := cell_random(key, 801)
	var n := 0 if r < _v3_counts[0] else (1 if r < _v3_counts[0] + _v3_counts[1] else 2)
	for q in n:
		var x := (i + cell_random(key, 810 + q * 10)) * _v3_cell
		var y := (j + cell_random(key, 811 + q * 10)) * _v3_cell
		var size := 1.0 + (cell_random(key, 812 + q * 10) * 2.0 - 1.0) * _reg_size
		out.append_array(PackedFloat32Array([x, y, size, 0.0, cell_random(key, 814 + q * 10)]))
	if i == 0 and j == 0:
		out.append_array(PackedFloat32Array([0.0, 0.0, 1.0 + _reg_size, 0.0, 10.0]))
	if _cands3.size() > 20000:
		_cands3.clear()
	_cands3[key] = out
	return out


## The kept sites of the 5 x 5 cells round (ci, cj) as rows (x, y, size, biome), in the order the cells are read (rows then
## columns): every block of biome_at asks for these, so they are put together once. Call with `_sites_lock` held.
func _nb3_of(ci: int, cj: int) -> PackedFloat32Array:
	var key := Vector2i(ci, cj)
	var v: Variant = _nb3.get(key)
	if v != null:
		return v
	var out := PackedFloat32Array()
	for j in range(cj - 2, cj + 3):
		for i in range(ci - 2, ci + 3):
			out.append_array(_sites3_of(i, j))
	if _nb3.size() > 20000:
		_nb3.clear()
	_nb3[key] = out
	return out


## The sites kept in a scale-3 cell (rows of x, y, size, biome). Call with `_sites_lock` held.
func _sites3_of(i: int, j: int) -> PackedFloat32Array:
	var key := Vector2i(i, j)
	var v: Variant = _sites3.get(key)
	if v != null:
		return v
	var out := PackedFloat32Array()
	var mine := _cands3_of(i, j)
	for a in range(0, mine.size(), 5):
		if not _kept3(i, j, a):
			continue
		var cls := _class3(i, j, a)
		var size := mine[a + 2] * (_reg_meadow if cls == Biome.MEADOW else 1.0)
		out.append_array(PackedFloat32Array([mine[a], mine[a + 1], size, float(cls)]))
	if _sites3.size() > 20000:
		_sites3.clear()
	_sites3[key] = out
	return out


func _kept3(i: int, j: int, a: int) -> bool:
	var mine := _cands3_of(i, j)
	for dj in range(-1, 2):
		for di in range(-1, 2):
			var other := _cands3_of(i + di, j + dj)
			for b in range(0, other.size(), 5):
				if other[b + 4] > mine[a + 4] and Vector2(other[b] - mine[a], other[b + 1] - mine[a + 1]).length() < _v3_min:
					return false
	return true


## The biome of kept candidate `a` of cell (i, j): random by `shares`, but never one that a stronger site within
## `adjacent` tiles already has (so neighbouring regions mostly differ, as on the lattice, yet at random places).
## The recursion follows strictly rising priorities, so it ends.
func _class3(i: int, j: int, a: int) -> int:
	var key := Vector3i(i, j, a)
	var v: Variant = _class3_cache.get(key)
	if v != null:
		return int(v)
	var mine := _cands3_of(i, j)
	var used := [false, false, false]
	if i == 0 and j == 0 and mine[a + 4] >= 10.0:
		_class3_cache[key] = Biome.MEADOW
		return Biome.MEADOW
	for dj in range(-2, 3):
		for di in range(-2, 3):
			var other := _cands3_of(i + di, j + dj)
			for b in range(0, other.size(), 5):
				if other[b + 4] > mine[a + 4] and Vector2(other[b] - mine[a], other[b + 1] - mine[a + 1]).length() < _v3_adjacent and _kept3(i + di, j + dj, b):
					used[_class3(i + di, j + dj, b)] = true
	var w := [_v3_shares[0], _v3_shares[1], _v3_shares[2]]
	var total := 0.0
	for c in 3:
		if used[c]:
			w[c] = 0.0
		total += w[c]
	if total <= 0.0:
		w = [_v3_shares[0], _v3_shares[1], _v3_shares[2]]
		total = 1.0
	var pick := cell_random(Vector2i(i, j), 830 + a) * total
	var cls := 2
	var acc := 0.0
	for c in 3:
		acc += w[c]
		if pick < acc:
			cls = c
			break
	if _class3_cache.size() > 20000:
		_class3_cache.clear()
	_class3_cache[key] = cls
	return cls


const _REG_BLOCK := 32  # tiles per cache block
var _region_small: Dictionary = {}  # the same for 8-tile blocks inside mixed ones
var _region_blocks: Dictionary = {}  # block key -> biome (int), or the PackedFloat32Array of the sites that may win in it


func _warped(at: Vector2) -> Vector2:
	var p := Vector2(at.x + _warp_x.get_noise_2d(at.x, at.y) * _reg_warp_amp, at.y + _warp_y.get_noise_2d(at.x, at.y) * _reg_warp_amp)
	if _big_amp > 0.0:
		p += Vector2(_big_x.get_noise_2d(at.x, at.y), _big_y.get_noise_2d(at.x, at.y)) * _big_amp
	if _fine_amp > 0.0:
		p += Vector2(_fine_x.get_noise_2d(at.x, at.y), _fine_y.get_noise_2d(at.x, at.y)) * _fine_amp
	return p


## Biome scale 2: the biome of the best-scoring site. Blocks of cells are answered from a cache (biome_at is asked for
## every tile): a block is one biome when its centre beats every site of another biome by more than the margin; else
## only the few sites that can win somewhere in it are kept, and each cell chooses between those.
func _region_biome(cell: Vector2i) -> int:
	var bx := cell.x >> 5
	var by := cell.y >> 5
	var key := (bx << 24) ^ by  # (block coordinates stay far below 2^23)
	var cached: Variant = _region_cache_get(key)
	if cached == null:
		var trb := Time.get_ticks_usec()
		cached = _region_block(bx, by)
		Prof.add("biome.block", trb)
		_region_cache_put(key, cached)
	if cached is int:
		return cached
	# a mixed block: the same again for the 8-tile block inside it, from the few sites that can win in the big one
	var sx := cell.x >> 3
	var sy := cell.y >> 3
	var skey := (sx << 24) ^ sy
	var sub: Variant = _region_cache_get(skey, true)
	if sub == null:
		sub = _region_narrow(cached as PackedFloat32Array, sx, sy)
		_region_cache_put(skey, sub, true)
	if sub is int:
		return sub
	return _region_pick(sub as PackedFloat32Array, _warped(Vector2(cell)))


func _region_cache_get(key: int, small := false) -> Variant:
	_sites_lock.lock()
	var v: Variant = (_region_small if small else _region_blocks).get(key)
	_sites_lock.unlock()
	return v


func _region_cache_put(key: int, v: Variant, small := false) -> void:
	_sites_lock.lock()
	var d: Dictionary = _region_small if small else _region_blocks
	if d.size() > 120000:
		d.clear()
	d[key] = v
	_sites_lock.unlock()


## The biome of the best-scoring site among a flat list of (x, y, size, biome) rows, at a warped point.
func _region_pick(cands: PackedFloat32Array, p: Vector2) -> int:
	var best := INF
	var cls := 0
	for k in range(0, cands.size(), 4):
		var f := sqrt((cands[k] - p.x) * (cands[k] - p.x) + (cands[k + 1] - p.y) * (cands[k + 1] - p.y)) / cands[k + 2]
		if f < best:
			best = f
			cls = int(cands[k + 3])
	return cls


## The 8-tile block (sx, sy) inside a mixed 32-tile one: its biome (int) when one site of its candidates (by the
## 8-tile margin) wins all over it, else the candidate rows that may win somewhere in it.
func _region_narrow(cands: PackedFloat32Array, sx: int, sy: int) -> Variant:
	var p := _warped(Vector2(sx * 8 + 4, sy * 8 + 4))
	var best := INF
	var cls := 0
	var fs := PackedFloat32Array()
	for k in range(0, cands.size(), 4):
		var f := sqrt((cands[k] - p.x) * (cands[k] - p.x) + (cands[k + 1] - p.y) * (cands[k + 1] - p.y)) / cands[k + 2]
		fs.append(f)
		if f < best:
			best = f
			cls = int(cands[k + 3])
	var margin := _reg_margin * 0.25  # (an 8-tile block has a quarter of the radius)
	var out := PackedFloat32Array()
	var mixed := false
	for i in fs.size():
		if fs[i] <= best + margin:
			for m in 4:
				out.append(cands[i * 4 + m])
			if int(cands[i * 4 + 3]) != cls:
				mixed = true
	if not mixed:
		return cls
	return out


## The sites near a warped point as (x, y, size, biome, score) rows, flat; score = distance / size.
func _region_scores(p: Vector2) -> PackedFloat32Array:
	if _scale >= 3:
		var out3 := PackedFloat32Array()
		var ci := floori(p.x / _v3_cell)
		var cj := floori(p.y / _v3_cell)
		_sites_lock.lock()
		var nb: PackedFloat32Array = _nb3_of(ci, cj)
		_sites_lock.unlock()
		out3.resize(nb.size() / 4 * 5)
		var o := 0
		for k in range(0, nb.size(), 4):
			out3[o] = nb[k]
			out3[o + 1] = nb[k + 1]
			out3[o + 2] = nb[k + 2]
			out3[o + 3] = nb[k + 3]
			out3[o + 4] = sqrt((nb[k] - p.x) * (nb[k] - p.x) + (nb[k + 1] - p.y) * (nb[k + 1] - p.y)) / nb[k + 2]
			o += 5
		return out3
	var row := _reg_spacing * 0.8660254
	var j0 := floori(p.y / row)
	var out := PackedFloat32Array()
	for j in range(j0 - 3, j0 + 5):
		var off := _reg_spacing * 0.5 if (j & 1) != 0 else 0.0
		var ic := floori((p.x - off) / _reg_spacing)
		for i in range(ic - 3, ic + 5):
			var s := _site(i, j)
			out.append(s.x)
			out.append(s.y)
			out.append(s.z)
			out.append(s.w)
			out.append(sqrt((s.x - p.x) * (s.x - p.x) + (s.y - p.y) * (s.y - p.y)) / s.z)
	return out


func _region_block(bx: int, by: int) -> Variant:
	var sc := _region_scores(_warped(Vector2(bx * _REG_BLOCK + _REG_BLOCK / 2, by * _REG_BLOCK + _REG_BLOCK / 2)))
	var best := INF
	var cls := 0
	for k in range(4, sc.size(), 5):
		if sc[k] < best:
			best = sc[k]
			cls = int(sc[k - 1])
	var cands := PackedFloat32Array()
	var mixed := false
	for k in range(0, sc.size(), 5):
		if sc[k + 4] <= best + _reg_margin:
			for m in 4:
				cands.append(sc[k + m])
			if int(sc[k + 3]) != cls:
				mixed = true
	if not mixed:
		return cls
	return cands


## (biome, the lead of the best site over the best site of another biome, in score units) for a point; the full
## computation the block cache must agree with.
func _region_probe(at: Vector2) -> Vector2:
	var sc := _region_scores(_warped(at))
	var best := INF
	var cls := 0
	for k in range(4, sc.size(), 5):
		if sc[k] < best:
			best = sc[k]
			cls = int(sc[k - 1])
	var second := INF
	for k in range(4, sc.size(), 5):
		if int(sc[k - 1]) != cls and sc[k] < second:
			second = sc[k]
	return Vector2(float(cls), second - best)


## True in the home town and in peaceful locations (villages, huts, shrines):
## no monsters spawn there and they won't chase the hero in.
func is_safe(cell: Vector2i) -> bool:
	if Dungeons.is_dungeon(cell):
		return false
	if not waystones.at(cell).is_empty():
		return true  # monsters keep away from the stones
	if Upstairs.is_upstairs(cell):
		return true  # indoors, upstairs
	if town.contains(cell):
		return true
	for r in safe_rects:
		if r.has_point(cell):
			return true
	var p := pois.poi_at(cell)
	return not p.is_empty() and bool(p["safe"])


## Monster danger level (1-5) of the biome at a cell. The town is safe (0).
func danger_at(cell: Vector2i) -> int:
	if Dungeons.is_dungeon(cell):
		return dungeons.danger_at(cell)
	if is_safe(cell):
		return 0
	return _params[biome_at(cell)].danger


func biome_danger(biome: int) -> int:
	return _params[biome].danger


## The quarry covering `cell` ({center, radius}), or an empty Dictionary.
## Each square region of the world may hold one quarry, placed from the world seed.
func quarry_at(cell: Vector2i) -> Dictionary:
	var region := Vector2i(floori(float(cell.x) / _quarry_region), floori(float(cell.y) / _quarry_region))
	var q := _region_quarry(region)
	if q.is_empty():
		return q
	var d := Vector2(cell - (q["center"] as Vector2i)).length()
	return q if d <= float(q["radius"]) else {}


func is_quarry(cell: Vector2i) -> bool:
	return not quarry_at(cell).is_empty()


func _region_quarry(region: Vector2i) -> Dictionary:
	if _quarry_cache.has(region):
		return _quarry_cache[region]
	var q := {}
	var r := float(posmod(hash([world_seed, "quarry", region.x, region.y]), 1_000_003)) / 1_000_003.0
	if r < _quarry_chance:
		var rr := Vector2(posmod(hash([world_seed, "qx", region.x, region.y]), 1000), posmod(hash([world_seed, "qy", region.x, region.y]), 1000)) / 1000.0
		var radius := _quarry_radius.x + int(rr.x * (_quarry_radius.y - _quarry_radius.x + 1))
		var inset := radius + 2
		var span := _quarry_region - inset * 2
		var center := region * _quarry_region + Vector2i(inset + int(rr.x * span), inset + int(rr.y * span))
		var clear := town.clearing.grow(_quarry_town_margin + radius) if town != null else Rect2i()
		if not clear.has_point(center):
			q = {"center": center, "radius": radius}
	_quarry_cache[region] = q
	return q


## Returns the Tile type at a world cell.
var _base_cache: Dictionary = {}  # cell -> generated tile (the land itself never changes)
const BASE_CACHE_MAX := 150000
var hedges: Dictionary = {}  # cell with a town's hedge on it (Hedges3D) -> the tile of the ground under it; filled as the tiles are asked for


func tile_at(cell: Vector2i) -> int:
	if Dungeons.is_dungeon(cell):
		return dungeons.tile_at(cell)
	if Upstairs.is_upstairs(cell):
		return upstairs.tile_at(cell)
	if not structures.is_empty() and structures.has(cell):
		return int(structures[cell])
	var inside := interiors.tile_override(cell)
	if inside >= 0:
		return inside
	return land_tile(cell)


## tile_at above ground without what was built, felled or opened since the world began.
func land_tile(cell: Vector2i) -> int:
	var cached: Variant = _base_cache.get(cell)
	if cached != null:
		return int(cached)
	if _base_cache.size() >= BASE_CACHE_MAX:
		_base_cache.clear()
	var t := _base_tile(cell)
	_base_cache[cell] = t
	return t


## The tile as generated, before anything built or mined away (see `structures`).
func _base_tile(cell: Vector2i) -> int:
	if town.contains(cell):
		var t := town.tile_kind(cell)
		if t >= 0:
			return t
		if roads.is_road(cell):
			return Tile.ROAD  # a road crossing the open ground round the city
		return _cleared_ground(cell, town.feather(cell))

	var ws := waystones.at(cell)
	if not ws.is_empty():
		var wt := int((ws["cells"] as Dictionary).get(cell, Tile.GRASS))  # a waystone's cleared circle
		return Tile.ROAD if wt == Tile.GRASS and roads.is_road(cell) else wt  # (a road runs on across its grass)
	var poi := pois.poi_at(cell)
	if not poi.is_empty():
		var placed := int((poi["cells"] as Dictionary).get(cell, -1))
		if placed != -1 and (bool(poi.get("anchored", false)) or not mountains.is_rock(cell)):
			return placed  # (a camp or shrine that lands on a mountain range leaves the rock alone, so no walled-in clearing; mine and cave yards are cut into the rock on purpose)
		if bool(poi.get("natural_edge", false)):
			var vt: SettlementTown = poi["town"]
			if vt.contains(cell):
				var vk := town_ground(vt, cell, poi["type"] == "city" or poi["type"] == "town")
				if not vt.hedge_row.is_empty() and Hedges3D.stands_at(self, vt, cell, vk):
					hedges[cell] = vk
					return Tile.BUILDING  # a hedge blocks the way like a fence
				return vk
		elif String(poi.get("type", "")) != "shipwreck" and not bool(poi.get("anchored", false)) and not mountains.is_rock(cell):
			return Tile.GRASS
		# (a cave or mine in a mountainside leaves the mountain as it is)

	if roads.is_road(cell):
		return Tile.ROAD

	var quarry := quarry_at(cell)
	if not quarry.is_empty() and not (continent != null and not _is_offmap_space(cell) and (continent.is_ocean(cell) or continent.is_beach(cell))):
		# Dirt floor, a broken ring of rock around the rim, a few boulders inside.
		var d := Vector2(cell - (quarry["center"] as Vector2i)).length()
		var rim := d >= float(quarry["radius"]) - 1.5
		var chance := _quarry_ring_rock if rim else _quarry_inner_rock
		if d > 1.5 and cell_random(cell, 12) < chance:
			return Tile.ROCK
		return Tile.SAND
	var t := natural_tile(cell)
	if ponds != null and (t == Tile.GRASS or t == Tile.TALL_GRASS or t == Tile.TREE):
		t = ponds.tile(cell, t)
	elif t == Tile.SAND and LandBrooks.to_sea() and ponds != null and ponds.brooks != null and ponds.brooks.at(cell) == 1:
		t = Tile.WATER if ponds.brooks.is_deep(cell) else Tile.MARSH  # (a river runs out over the beach)
	if t == Tile.TREE and WoodLayer.wanted() and biome_at(cell) == Biome.MEADOW and WoodLayer.clears(self, cell):
		t = Tile.GRASS  # (woods a little lighter)
	if hills != null and (t == Tile.GRASS or t == Tile.TALL_GRASS or t == Tile.TREE) and (hills.is_ledge(cell) or hills.is_hut(cell)):
		return Tile.OUTCROP
	if t == Tile.GRASS and WaysideLayer.wanted() and WaysideLayer.stands_on(self, cell):
		return Tile.BUILDING  # a shrine or a milestone by the road
	if (t == Tile.GRASS or t == Tile.SAND) and OasisLayer.wanted() and OasisLayer.stands_on(self, cell):
		return Tile.BUILDING  # a tent at an oasis
	if (t == Tile.GRASS or t == Tile.SAND) and OasisLayer.wanted() and OasisLayer.palm_at(self, cell) != "":
		return Tile.TREE
	return t


## A tile that was asked for before all was known that stands on it.
func forget_tile(cell: Vector2i) -> void:
	_base_cache.erase(cell)
## The tile of a cell on the land of a village, town or extra city, before a hedge is planted on it (`crossed`: roads run over its lawns).
func town_ground(vt: SettlementTown, cell: Vector2i, crossed: bool) -> int:
	var vk := vt.tile_kind(cell)  # (a village's are in its cells; a city's are asked here)
	if vk >= 0:
		if (vk == Tile.GRASS or vk == Tile.TALL_GRASS) and crossed and roads.is_road(cell):
			return Tile.ROAD  # a highway crossing a city's lawn or garden ground
		return vk
	if crossed and roads.is_road(cell):
		return Tile.ROAD  # a road crossing the open ground round a city
	return _cleared_ground(cell, vt.feather(cell))


## Does a town's hedge stand on this cell? The one answer for walking (its tile is BUILDING) and for drawing (PieceLayer).
func hedge_at(cell: Vector2i) -> bool:
	return tile_at(cell) == Tile.BUILDING and hedges.has(cell) and not structures.has(cell)


## The land itself at a cell (water, sand, trees, rocks, grass), ignoring towns,
## locations, quarries and roads.
func natural_tile(cell: Vector2i) -> int:
	var has_continent := continent != null and not _is_offmap_space(cell)
	if has_continent and continent.is_ocean(cell):
		return Tile.WATER  # ocean takes precedence over city_dry, swamp marsh, oases, and trees
	if mountains.is_rock(cell):
		return Tile.ROCK  # a mountain (they rise over lakes, too)
	var on_beach := has_continent and continent.is_beach(cell)
	var biome := biome_at(cell)
	if not on_beach and biome == Biome.DESERT and desert_oases != null and _scale >= 3:
		if desert_oases.ruin_blocks(cell):
			return Tile.BUILDING
		var oa := desert_oases.oasis_at(cell)
		if not oa.is_empty():
			if desert_oases.is_oasis_water(cell):
				return Tile.WATER
			if desert_oases.is_oasis_palm(cell):
				return Tile.TREE
			if desert_oases.is_oasis_shore(cell):
				return Tile.SAND
			if desert_oases.is_oasis_turf(cell):
				return Tile.GRASS
		if desert_oases.is_joshua_tree(cell):
			return Tile.TREE
	var p := _params[biome]
	var x := float(cell.x)
	var y := float(cell.y)
	var h := _height.get_noise_2d(x, y)
	var h0 := h
	var wl := p.water_level
	var sl := p.sand_level
	var swamp := p == _params[Biome.SWAMP]
	if _pond_shift > 0.0 and not swamp:
		wl -= _pond_shift  # (biome scale 3: only the deepest hollows hold a pond)
		sl -= _pond_shift
	# The city's core is built on dry land: lift low ground near the origin above the water,
	# fading out so lakes and coasts may reach its outskirts (docks) and beyond.
	var near_town := dry_weight(cell)
	if near_town > 0.0:
		h = lerpf(h, maxf(h, 0.05), near_town)
	var bank := false
	if water != null and near_town < 0.5:
		var dw := water.depth(cell.x, cell.y, h0)  # (a big lake or a river: always deep water, even in a swamp)
		if dw > 0.0:
			return Tile.WATER
		bank = dw > -(_bank_width + 2.0 * h0)
	if h < sl and mountains.near_range(cell):
		h = maxf(h, 0.05)  # (no lake in an inlet or a pass of a range)
	# Ponds under min_pond_tiles are dry land (swamp pools and desert water stay).
	var ponds_cut := not swamp and biome != Biome.DESERT
	if h < wl:
		if swamp:
			return Tile.MARSH if _scale >= 2 else Tile.WATER  # (the swamp's water is knee-deep: wade it)
		if not ponds_cut or _pond_kept(cell):
			return Tile.WATER
	elif on_beach or bank or (h < sl and not (ponds_cut and _only_small_ponds_by(cell))):
		return Tile.SAND

	if near_town <= 0.0 and _is_outcrop(cell):
		return Tile.OUTCROP  # a grassy knoll of cut earth and rock, standing up out of the land
	# Desert trees (date palms) grow strictly around oases (handled above); never spawn dry-desert tree groves.
	if biome != Biome.DESERT:
		var f := _forest.get_noise_2d(x, y)
		# Trees grow in groves: thick clumps inside the woods with grassy glades between, and the odd
		# copse out on the open land.
		var grove := region_value(cell, 3)
		var density := p.tree_density_outside
		if f > p.forest_threshold:
			density = minf(0.45, p.tree_density_in_forest * 1.4) if grove > 0.42 else 0.0
		elif grove > 0.7:
			density = 0.32
		if cell_random(cell, 1) < density:
			return Tile.TREE

	var d := _detail.get_noise_2d(x, y)
	if d > p.tall_grass_threshold:
		return Tile.TALL_GRASS
	return Tile.GRASS


# --- Small ponds ------------------------------------------------------------------------------

const POND_CACHE_MAX := 200000
const POND_BANK_REACH := 3  # cells round a sandy cell in which its water is looked for
var _min_pond := 0  # world_gen.json "min_pond_tiles": water bodies smaller than this are left dry
var _pond_cache: Dictionary = {}  # noise-water cell -> true when its body is big enough to stay
var _pond_lock := Mutex.new()


## What water the land holds at a cell before small ponds are taken away: 0 none, 1 low ground
## (a pond or a swamp pool), 2 a big lake or a river. The same rules as natural_tile.
func _pond_wet(cell: Vector2i) -> int:
	if continent != null and not _is_offmap_space(cell) and continent.is_ocean(cell):
		return 2
	if mountains.is_rock(cell):
		return 0
	var p := _params[biome_at(cell)]
	var h := _height.get_noise_2d(float(cell.x), float(cell.y))
	var h0 := h
	var wl := p.water_level
	var sl := p.sand_level
	if _pond_shift > 0.0 and p != _params[Biome.SWAMP]:
		wl -= _pond_shift
		sl -= _pond_shift
	var near_town := dry_weight(cell)
	if near_town > 0.0:
		h = lerpf(h, maxf(h, 0.05), near_town)
	if water != null and near_town < 0.5 and water.depth(cell.x, cell.y, h0) > 0.0:
		return 2
	if h < sl and mountains.near_range(cell):
		h = maxf(h, 0.05)
	return 1 if h < wl else 0


## True when the body of water at a (wet) cell has at least `_min_pond` tiles, or joins a lake or
## river. Which cells connect is a fact of the land, so the answer never depends on who asked first.
func _pond_kept(cell: Vector2i) -> bool:
	if _min_pond <= 1:
		return true
	_pond_lock.lock()
	var known: Variant = _pond_cache.get(cell)
	_pond_lock.unlock()
	if known != null:
		return known
	var seen := {cell: true}
	var todo: Array[Vector2i] = [cell]
	var kept := false
	var i := 0
	while i < todo.size() and not kept:
		var c := todo[i]
		i += 1
		for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			var n := c + d
			if seen.has(n):
				continue
			var w := _pond_wet(n)
			if w == 0:
				continue
			_pond_lock.lock()
			var k: Variant = _pond_cache.get(n)
			_pond_lock.unlock()
			seen[n] = true
			todo.append(n)
			if w == 2 or k == true:
				kept = true
		if seen.size() >= _min_pond:
			kept = true
	_pond_lock.lock()
	if _pond_cache.size() > POND_CACHE_MAX:
		_pond_cache.clear()
	for c: Vector2i in seen:
		_pond_cache[c] = kept
	_pond_lock.unlock()
	return kept


## True for a sandy shore whose water has all been taken away (it is grass then).
func _only_small_ponds_by(cell: Vector2i) -> bool:
	var gone := false
	for y in range(-POND_BANK_REACH, POND_BANK_REACH + 1):
		for x in range(-POND_BANK_REACH, POND_BANK_REACH + 1):
			var c := cell + Vector2i(x, y)
			var w := _pond_wet(c)
			if w == 0:
				continue
			var b := biome_at(c)
			if w == 2 or b == Biome.SWAMP or b == Biome.DESERT or _pond_kept(c):
				return false
			gone = true
	return gone


func is_walkable(cell: Vector2i) -> bool:
	return not BLOCKING.has(tile_at(cell))


# --- Height levels (roadmap 14.2; see Heights) ------------------------------------------------

## Where height levels come from: the settlements' relief (SettlementRelief) by default; the
## --demo=heights patch and tests set others. null: every cell is level 0, no connectors.
var height_provider: HeightProvider = null
## Relief bytes cached per square block of cells (a parallel buffer to the tiles: tile ids
## never change meaning). Filled from the provider on first use; an empty buffer marks a block
## the provider says is flat.
var _relief_blocks: Dictionary = {}  # Vector2i block -> PackedByteArray
var _relief_block := 16
const RELIEF_CACHE_MAX := 4096


## Sets (or with null, clears) the height provider.
func set_height_provider(p: HeightProvider) -> void:
	height_provider = p
	_relief_blocks.clear()
	_relief_block = maxi(4, int(Heights.data().get("cache_chunk", 16)))
	if p != null and p.is_flat():
		height_provider = null  # a flat provider: nothing to ask


## True if some cell of `rect` may have a height or connector (false everywhere without a provider).
func has_relief_in(rect: Rect2i) -> bool:
	return (height_provider != null and height_provider.has_relief_in(rect.grow(1))) or interiors.has_edges_in(rect)


## The relief byte of a cell (see Heights): level in bits 0-1, connector kind and direction above.
func relief_at(cell: Vector2i) -> int:
	if height_provider == null:
		return 0
	var bs := _relief_block
	var block := Vector2i(floori(float(cell.x) / bs), floori(float(cell.y) / bs))
	var buf: Variant = _relief_blocks.get(block)
	if buf == null:
		if _relief_blocks.size() >= RELIEF_CACHE_MAX:
			_relief_blocks.clear()
		var origin := block * bs
		var fresh := PackedByteArray()
		if height_provider.has_relief_in(Rect2i(origin, Vector2i(bs, bs))):
			fresh.resize(bs * bs)
			for y in bs:
				for x in bs:
					fresh[y * bs + x] = height_provider.relief_at(origin + Vector2i(x, y))
		_relief_blocks[block] = fresh
		buf = fresh
	var arr: PackedByteArray = buf
	if arr.is_empty():
		return 0
	return arr[posmod(cell.y, bs) * bs + posmod(cell.x, bs)]


## Height level 0-3 of a cell.
func height_at(cell: Vector2i) -> int:
	return relief_at(cell) & 3


## Heights.Connector at a cell (NONE, RAMP or STAIRS).
func connector_at(cell: Vector2i) -> int:
	return Heights.kind_of(relief_at(cell))


## True on a cell of a big pier (docs/plans/docks.md): walkable planks (FLOOR) standing over water.
func is_pier(cell: Vector2i) -> bool:
	var tn := TerrainArt.town_at(self, cell)
	return tn != null and tn.is_pier(cell)


## True on a pier cell or its landing on the shore: walkers there stand on the deck.
func is_deck(cell: Vector2i) -> bool:
	var tn := TerrainArt.town_at(self, cell)
	return tn != null and tn.is_deck(cell)


## The level someone standing in the middle of the cell is at: its level, or half way to the
## level it joins for a ramp or stairs (or continuous smooth dune/basin height in the desert).
func surface_level(cell: Vector2i) -> float:
	var r := relief_at(cell)
	if r < 4:
		var base := float(r & 3) + interiors.lift_at(cell)  # (a stair step indoors is raised too)
		if r == 0 and base == 0.0 and desert_dunes != null \
				and not Dungeons.is_dungeon(cell) and not Upstairs.is_upstairs(cell):
			var dh := desert_dunes.dune_height(Vector2(cell)) + (hills.height(Vector2(cell)) if hills != null else 0.0)
			if desert_oases != null and desert_oases.basin_depth_at(Vector2(cell)) > 0.001:
				return maxf(dh, -0.35)
			return maxf(dh, -1.85)
		return base
	return (float(r & 3) + float(relief_at(cell + Heights.dir_of(r)) & 3)) * 0.5


## The height of open land at a place (cell middles at whole numbers), in levels: hills and dunes. Only the 3D view draws it.
func land_level(p: Vector2) -> float:
	var h := hills.height(p) if hills != null else 0.0
	if desert_dunes != null and absf(p.x) < 45000.0 and biome_at(Vector2i(p.round())) == Biome.DESERT:
		h += desert_dunes.dune_height(p)
	return h


## The four corner levels [N, E, S, W] of a cell's top (sloped for a ramp or stairs).
func corner_levels(cell: Vector2i) -> PackedFloat32Array:
	var r := relief_at(cell)
	return Heights.corner_levels(r, relief_at(cell + Heights.dir_of(r)) & 3 if r >= 4 else 0)


## The height part of the movement rule: may someone step from `a` to the neighbouring `b`
## as far as levels go (cliffs, ramps, stairs)? Walkability is not checked. Always true
## without heights; also used for "next to each other" (melee reach, work spots).
func relief_allows(a: Vector2i, b: Vector2i) -> bool:
	if not interiors.edge_open(a, b):
		return false  # a room wall, the side of a stair flight, a door locked for the night
	if height_provider == null:
		return true
	var d := b - a
	if maxi(absi(d.x), absi(d.y)) != 1:
		return false
	return Heights.edge_open(relief_at(a), relief_at(b), d, relief_at(Vector2i(b.x, a.y)), relief_at(Vector2i(a.x, b.y)))


## The movement rule (roadmap 14.2): a step from `a` to its neighbour `b` is allowed when both
## cells are walkable and either they are at the same level (a diagonal also needs its two
## corner cells at that level) or they are orthogonal neighbours one level apart joined by a
## ramp or stairs (see Heights.edge_open).
func can_step(a: Vector2i, b: Vector2i) -> bool:
	var d := b - a
	if maxi(absi(d.x), absi(d.y)) != 1:
		return false
	return is_walkable(a) and is_walkable(b) and relief_allows(a, b)


## A repeatable pseudo-random number in [0, 1) for a cell. `salt` gives independent streams.
func cell_random(cell: Vector2i, salt: int) -> float:
	var h := hash([world_seed, salt, cell.x, cell.y])
	return float(posmod(h, 1_000_003)) / 1_000_003.0


var _dry_core := 60.0
var _dry_fade := 50.0


## 1 on the dry core round the home city's centre (the origin), fading to 0 further out
## (world_gen.json "city_dry"). The city's site is sampled with the same rule, so water
## meets the city's edge seamlessly.
func dry_weight(cell: Vector2i) -> float:
	var r := Vector2(cell).length()
	if r <= _dry_core:
		return 1.0
	if r >= _dry_core + _dry_fade:
		return sites.dry_weight(cell) if sites != null else 0.0  # an extra city's core (14.10)
	return 1.0 - smoothstep(_dry_core, _dry_core + _dry_fade, r)


## Cost of a step through marsh (world_gen.json "marsh"): path cost, and walking speed is divided by it.
func marsh_cost() -> float:
	return _marsh_cost


## The water level of the biome at a cell (below it the raw height is water).
func water_level_at(cell: Vector2i) -> float:
	return _params[biome_at(cell)].water_level


func biome_water_level(biome: int) -> float:
	return _params[biome].water_level


## The raw height noise at a cell (-1..1), before any lifting (settlement sites read it).
func raw_height(cell: Vector2i, biome: int = -1) -> float:
	if continent != null and not _is_offmap_space(cell) and continent.is_ocean(cell):
		return -1.0
	var h := _height.get_noise_2d(float(cell.x), float(cell.y))
	if water != null:
		# (biome scale 3: read against water_level_at, big water is far below it and the raised ponds' level is
		# folded in, so settlement placement sees the same lakes as natural_tile)
		if water.depth(cell.x, cell.y, h) > 0.0:
			return -1.0
		if (biome if biome >= 0 else biome_at(cell)) != Biome.SWAMP:
			h += _pond_shift
	return h


## True when the raw ground (see raw_height) at a cell lies under its biome's water level; the same as
## `raw_height(cell) < biome_water_level(biome_at(cell))`, but the biome is only looked up where the height is near
## a level (every biome has water below `_raw_lo` and none above `_raw_hi`): most cells never ask for it.
func raw_wet(cell: Vector2i) -> bool:
	if continent != null and not _is_offmap_space(cell) and continent.is_ocean(cell):
		return true
	if water == null:
		return raw_height(cell) < _params[biome_at(cell)].water_level
	var h := _height.get_noise_2d(float(cell.x), float(cell.y))
	if water.depth(cell.x, cell.y, h) > 0.0:
		return true
	if h > _raw_hi:
		return false
	if h < _raw_lo:
		return true
	var biome := biome_at(cell)
	if biome != Biome.SWAMP:
		h += _pond_shift
	return h < _params[biome].water_level


## What the land is at a cell, as far as building on it goes: Tile.WATER, Tile.ROCK or
## Tile.GRASS (anything else). The same water rule as natural_tile, without the trees; in new worlds
## (layout 9) also without the ponds too small to stay, so no settlement holds a lake of a tile or two.
func natural_ground(cell: Vector2i) -> int:
	if continent != null and not _is_offmap_space(cell) and continent.is_ocean(cell):
		return Tile.WATER  # ocean precedes city_dry so Home City gets its harbor sea share (18..34%)
	if mountains.is_rock(cell):
		return Tile.ROCK
	var p := _params[biome_at(cell)]
	var h := _height.get_noise_2d(float(cell.x), float(cell.y))
	var w := dry_weight(cell)
	if water != null and w < 0.5 and water.depth(cell.x, cell.y, h) > 0.0:
		return Tile.WATER
	var wl := p.water_level
	var sl := p.sand_level
	if _pond_shift > 0.0 and p != _params[Biome.SWAMP]:
		wl -= _pond_shift
		sl -= _pond_shift
	if w > 0.0:
		h = lerpf(h, maxf(h, 0.05), w)
	if h < sl and mountains.near_range(cell):
		h = maxf(h, 0.05)
	if h < wl and BuildingShape.layout_version >= SettlementLayout.NEW_LOTS and not _pond_kept(cell):
		return Tile.GRASS
	return Tile.WATER if h < wl else Tile.GRASS


## The ground of cleared land: plain grass well inside, and toward the edge the wild
## creeping back in (trees thin out, then the lakes and shores of the area return).
func _cleared_ground(cell: Vector2i, f: float) -> int:
	if continent != null and not _is_offmap_space(cell) and continent.is_ocean(cell):
		return Tile.WATER
	if f >= 1.0:
		return Tile.GRASS
	var nat := natural_tile(cell)
	if nat == Tile.TREE:
		return nat if cell_random(cell, 41) > f else Tile.GRASS
	if nat == Tile.SAND and continent != null and not _is_offmap_space(cell) and continent.is_beach(cell):
		return Tile.SAND if f < 0.85 else Tile.GRASS
	if nat == Tile.WATER or nat == Tile.SAND or nat == Tile.MARSH:
		return nat if f < 0.45 else Tile.GRASS
	return nat


## A name for the home town (from the same name parts as villages, with a grander end).
func _home_town_name(seed_value: int) -> String:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([seed_value, "home_town_name"])
	var first: Array = ["Ash", "Brook", "Thorn", "Elder", "Wren", "Holly", "Stone", "Oak", "Raven", "Silver", "Kings", "Mill"]
	var second: Array = ["haven", "bridge", "ford", "march", "minster", "burgh", "port", "vale", "cross", "hold"]
	return String(first[rng.randi_range(0, first.size() - 1)]) + String(second[rng.randi_range(0, second.size() - 1)])


## The next portal (dungeon entrance or stairs, or a flight of stairs in a tall building) on the
## way from `from` to `to`: {portal, arrive}, or {} when they're in the same space.
func next_portal(from: Vector2i, to: Vector2i) -> Dictionary:
	if Dungeons.is_dungeon(from):
		return dungeons.next_portal(from, to)
	var up := upstairs.next_portal(from, to)
	if not up.is_empty():
		return up
	return dungeons.next_portal(from, to)


# --- Relief: grassy outcrops ------------------------------------------------------------------

static var _relief: FastNoiseLite
static var _relief_seed := -1
const OUTCROPS_ON := false  # (switched off for now: the user did not like the look)
const OUTCROP_BIOMES := {Biome.MEADOW: 0.62}


## Knolls of cut earth with grass on top (the approved voxel look's raised ground): patches
## where a slow noise runs high, thicker in the Hills.
func _is_outcrop(cell: Vector2i) -> bool:
	if not OUTCROPS_ON:
		return false
	var threshold: float = OUTCROP_BIOMES.get(biome_at(cell), 2.0)
	if threshold > 1.0:
		return false
	if _relief == null or _relief_seed != world_seed:
		_relief = FastNoiseLite.new()
		_relief.seed = world_seed + 977
		_relief.noise_type = FastNoiseLite.TYPE_SIMPLEX
		_relief.fractal_type = FastNoiseLite.FRACTAL_FBM
		_relief.fractal_octaves = 3
		_relief.frequency = 0.07
		_relief_seed = world_seed
	return _relief.get_noise_2d(float(cell.x), float(cell.y)) > threshold


static var _regions: Dictionary = {}  # "seed:salt" -> FastNoiseLite


## A smooth value in [0, 1] that drifts slowly across the land (regions ~15-25 tiles across), one
## independent field per `salt`: groves of trees, which kind of tree grows where, flower patches.
func region_value(cell: Vector2i, salt: int) -> float:
	var key := "%d:%d" % [world_seed, salt]
	var n: FastNoiseLite = _regions.get(key)
	if n == null:
		n = FastNoiseLite.new()
		n.seed = world_seed + 4111 * salt
		n.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
		n.fractal_type = FastNoiseLite.FRACTAL_FBM
		n.fractal_octaves = 2
		n.frequency = 0.06
		_regions[key] = n
	return clampf(n.get_noise_2d(float(cell.x), float(cell.y)) * 0.5 + 0.5, 0.0, 1.0)
