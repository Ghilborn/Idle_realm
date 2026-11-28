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

## Biome region size: 1 = small patches (saves made before roadmap biome scale), 2 = regions
## ~1,600 tiles across. Saved with the world (SaveGame sets it when reading, like the city layout).
const BIOME_SCALE_CURRENT := 2
static var biome_scale: int = BIOME_SCALE_CURRENT

var _height := FastNoiseLite.new()
var _forest := FastNoiseLite.new()
var _detail := FastNoiseLite.new()
var _moisture := FastNoiseLite.new()
var _rugged := FastNoiseLite.new()
var _rarity := FastNoiseLite.new()
var mountains: Mountains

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


func _init(seed_value: int, cfg: Dictionary) -> void:
	world_seed = seed_value
	mountains = Mountains.new(seed_value, cfg.get("mountains", {}))
	town_grassland_radius = int(cfg.get("town_grassland_radius", 40))
	var dry: Dictionary = cfg.get("city_dry", {})
	_dry_core = GameData.num(dry, "core", 60.0)
	_dry_fade = maxf(1.0, GameData.num(dry, "fade", 50.0))
	_configure_noise(_height, cfg.get("height", {}), seed_value)
	_configure_noise(_forest, cfg.get("forest", {}), seed_value + 1013)
	_configure_noise(_detail, cfg.get("detail", {}), seed_value + 7919)
	_configure_noise(_moisture, cfg.get("moisture", {}), seed_value + 31337)
	_configure_noise(_rugged, cfg.get("rugged", {}), seed_value + 65521)
	_configure_noise(_rarity, cfg.get("rarity", {}), seed_value + 99991)
	_scale = biome_scale  # (this world's biome scale, fixed when it is made)
	_marsh_cost = maxf(1.0, GameData.num(cfg.get("marsh", {}), "cost", 2.0))
	GridPathfinder.marsh_cost = _marsh_cost
	_setup_regions(cfg.get("biome_regions", {}), seed_value)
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
	sites = WorldSites.new(self)  # (before the home city: dry_weight asks it)
	# The home city is laid out on the land itself (its site is sampled from the noise above),
	# so it comes after the noise; the locations, roads and the rest ask it questions.
	town = SettlementTown.home(self)
	pois = Pois.new(self)
	roads = Roads.new(self)
	dungeons = Dungeons.new(self)
	upstairs = Upstairs.new(self)
	waystones = Waystones.new(self)
	relief = SettlementRelief.new(self)
	set_height_provider(relief)


func _configure_noise(noise: FastNoiseLite, cfg: Dictionary, noise_seed: int) -> void:
	noise.seed = noise_seed
	noise.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	noise.frequency = GameData.num(cfg, "frequency", 0.02)
	noise.fractal_type = FastNoiseLite.FRACTAL_FBM
	noise.fractal_octaves = int(cfg.get("octaves", 3))


## Which biome a cell is in. The land around the town is always Meadows.
## Rare biomes (Desert) can appear anywhere else in the world; mountains span all 3 biomes.
func biome_at(cell: Vector2i) -> int:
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

var _scale := 2
var _marsh_cost := 2.0
var _reg_spacing := 1700.0
var _reg_jitter := 130.0
var _reg_block := Vector2i(5, 2)
var _reg_deal: Array[int] = [4, 3, 3]
var _reg_warp_amp := 70.0
var _warp_x := FastNoiseLite.new()
var _warp_y := FastNoiseLite.new()
var _sites: Dictionary = {}  # Vector2i (i, j) -> Vector3(x, y, biome)
var _blocks: Dictionary = {}  # Vector2i block -> PackedInt32Array of classes
var _sites_lock := Mutex.new()


func _setup_regions(rc: Dictionary, seed_value: int) -> void:
	_reg_spacing = GameData.num(rc, "spacing", 1700.0)
	_reg_jitter = GameData.num(rc, "jitter", 130.0)
	var b: Array = rc.get("block", [5, 2])
	_reg_block = Vector2i(int(b[0]), int(b[1]))
	var dl: Array = rc.get("deal", [4, 3, 3])
	_reg_deal = [int(dl[0]), int(dl[1]), int(dl[2])]
	_reg_warp_amp = GameData.num(rc, "warp_amp", 70.0)
	_reg_safe = 30.0 + 23.0 * (1.0 + _reg_warp_amp * GameData.num(rc, "warp_freq", 0.006) * 6.0)
	for n: FastNoiseLite in [_warp_x, _warp_y]:
		n.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
		n.frequency = GameData.num(rc, "warp_freq", 0.006)
		n.fractal_type = FastNoiseLite.FRACTAL_FBM
		n.fractal_octaves = 2
	_warp_x.seed = seed_value + 424243
	_warp_y.seed = seed_value + 848489


## The classes of one block of sites: exactly `deal` of each, shuffled from the seed. The block that
## holds the home site (0, 0) has a meadow there (swapped in, so the counts stay exact).
func _block_classes(bk: Vector2i) -> PackedInt32Array:
	var cached: Variant = _blocks.get(bk)
	if cached != null:
		return cached
	var arr := PackedInt32Array()
	for k in 3:
		for _n in _reg_deal[k]:
			arr.append(k)
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([world_seed, "biome_block", bk.x, bk.y])
	for i in range(arr.size() - 1, 0, -1):
		var j := rng.randi_range(0, i)
		var t := arr[i]
		arr[i] = arr[j]
		arr[j] = t
	if bk == Vector2i(0, 0):
		if arr[0] != Biome.MEADOW:
			var m := arr.find(Biome.MEADOW)
			arr[m] = arr[0]
			arr[0] = Biome.MEADOW
	_blocks[bk] = arr
	return arr


## The site (i, j) of the hex lattice: its position and biome. The home site (0, 0) sits exactly
## at the origin, so the home city lies well inside a meadow region.
func _site(i: int, j: int) -> Vector3:
	var key := Vector2i(i, j)
	_sites_lock.lock()
	var s: Variant = _sites.get(key)
	if s == null:
		var row := _reg_spacing * 0.8660254
		var x := i * _reg_spacing + (_reg_spacing * 0.5 if (j & 1) != 0 else 0.0)
		var y := j * row
		if i != 0 or j != 0:
			x += (cell_random(key, 701) * 2.0 - 1.0) * _reg_jitter
			y += (cell_random(key, 702) * 2.0 - 1.0) * _reg_jitter
		var bk := Vector2i(floori(float(i) / _reg_block.x), floori(float(j) / _reg_block.y))
		var cls := _block_classes(bk)
		s = Vector3(x, y, float(cls[posmod(j, _reg_block.y) * _reg_block.x + posmod(i, _reg_block.x)]))
		if _sites.size() > 20000:
			_sites.clear()
		_sites[key] = s
	_sites_lock.unlock()
	return s


const _REG_BLOCK := 32  # tiles per cache block
var _reg_safe := 140.0  # a block whose middle is this far from any border is all one biome (set from the wobble)
var _region_blocks: Dictionary = {}  # block key -> biome, or -1 for a block a border crosses


## Biome scale 2: the biome of the nearest site, the point first nudged by a gentle wobble. Blocks
## well away from every border are answered from a cache (biome_at is asked for every tile).
func _region_biome(cell: Vector2i) -> int:
	var bx := cell.x >> 5
	var by := cell.y >> 5
	var key := (bx << 24) ^ by  # (block coordinates stay far below 2^23)
	_sites_lock.lock()
	var cached: Variant = _region_blocks.get(key)
	_sites_lock.unlock()
	if cached == null:
		var mid := _region_probe(Vector2(bx * _REG_BLOCK + _REG_BLOCK / 2, by * _REG_BLOCK + _REG_BLOCK / 2))
		cached = int(mid.x) if mid.y > _reg_safe else -1
		_sites_lock.lock()
		if _region_blocks.size() > 40000:
			_region_blocks.clear()
		_region_blocks[key] = cached
		_sites_lock.unlock()
	if int(cached) >= 0:
		return int(cached)
	return int(_region_probe(Vector2(cell)).x)


## (biome, distance to the nearest border at least) for a point, after the wobble.
func _region_probe(at: Vector2) -> Vector2:
	var px := at.x + _warp_x.get_noise_2d(at.x, at.y) * _reg_warp_amp
	var py := at.y + _warp_y.get_noise_2d(at.x, at.y) * _reg_warp_amp
	var row := _reg_spacing * 0.8660254
	var j0 := floori(py / row)
	var ds := PackedFloat32Array()
	var cs := PackedInt32Array()
	var best := INF
	var cls := 0
	for j in range(j0, j0 + 2):
		var off := _reg_spacing * 0.5 if (j & 1) != 0 else 0.0
		var ic := floori((px - off) / _reg_spacing)
		for i in range(ic - 1, ic + 3):
			var s := _site(i, j)
			var d := (s.x - px) * (s.x - px) + (s.y - py) * (s.y - py)
			ds.append(d)
			cs.append(int(s.z))
			if d < best:
				best = d
				cls = int(s.z)
	var second := INF  # the nearest site of another biome: the border is at least half the gap away
	for k in ds.size():
		if cs[k] != cls and ds[k] < second:
			second = ds[k]
	return Vector2(float(cls), (sqrt(second) - sqrt(best)) * 0.5 if second < INF else 1e9)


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
		if placed != -1:
			return placed
		if bool(poi.get("natural_edge", false)):
			var vt: SettlementTown = poi["town"]
			if vt.contains(cell):
				var vk := vt.tile_kind(cell)  # (a village's are in its cells; a city's are asked here)
				if vk >= 0:
					if (vk == Tile.GRASS or vk == Tile.TALL_GRASS) and poi["type"] == "city" and roads.is_road(cell):
						return Tile.ROAD  # a highway crossing a city's lawn or garden ground
					return vk
				if poi["type"] == "city" and roads.is_road(cell):
					return Tile.ROAD  # a road crossing the open ground round a city
				return _cleared_ground(cell, vt.feather(cell))
		elif not bool(poi.get("anchored", false)):
			return Tile.GRASS
		# (a cave or mine in a mountainside leaves the mountain as it is)

	if roads.is_road(cell):
		return Tile.ROAD

	var quarry := quarry_at(cell)
	if not quarry.is_empty():
		# Dirt floor, a broken ring of rock around the rim, a few boulders inside.
		var d := Vector2(cell - (quarry["center"] as Vector2i)).length()
		var rim := d >= float(quarry["radius"]) - 1.5
		var chance := _quarry_ring_rock if rim else _quarry_inner_rock
		if d > 1.5 and cell_random(cell, 12) < chance:
			return Tile.ROCK
		return Tile.SAND
	return natural_tile(cell)


## The land itself at a cell (water, sand, trees, rocks, grass), ignoring towns,
## locations, quarries and roads.
func natural_tile(cell: Vector2i) -> int:
	if mountains.is_rock(cell):
		return Tile.ROCK  # a mountain (they rise over lakes, too)
	var p := _params[biome_at(cell)]
	var x := float(cell.x)
	var y := float(cell.y)
	var h := _height.get_noise_2d(x, y)
	# The city's core is built on dry land: lift low ground near the origin above the water,
	# fading out so lakes and coasts may reach its outskirts (docks) and beyond.
	var near_town := dry_weight(cell)
	if near_town > 0.0:
		h = lerpf(h, maxf(h, 0.05), near_town)
	if h < p.water_level:
		return Tile.MARSH if _scale >= 2 and p == _params[Biome.SWAMP] else Tile.WATER  # (the swamp's water is knee-deep: wade it)
	if h < p.sand_level:
		return Tile.SAND

	if near_town <= 0.0 and _is_outcrop(cell):
		return Tile.OUTCROP  # a grassy knoll of cut earth and rock, standing up out of the land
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


## The level someone standing in the middle of the cell is at: its level, or half way to the
## level it joins for a ramp or stairs.
func surface_level(cell: Vector2i) -> float:
	var r := relief_at(cell)
	if r < 4:
		return float(r & 3) + interiors.lift_at(cell)  # (a stair step indoors is raised too)
	return (float(r & 3) + float(relief_at(cell + Heights.dir_of(r)) & 3)) * 0.5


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
func raw_height(cell: Vector2i) -> float:
	return _height.get_noise_2d(float(cell.x), float(cell.y))


## What the land is at a cell, as far as building on it goes: Tile.WATER, Tile.ROCK or
## Tile.GRASS (anything else). The same water rule as natural_tile, without the trees.
func natural_ground(cell: Vector2i) -> int:
	if mountains.is_rock(cell):
		return Tile.ROCK
	var p := _params[biome_at(cell)]
	var h := raw_height(cell)
	var w := dry_weight(cell)
	if w > 0.0:
		h = lerpf(h, maxf(h, 0.05), w)
	return Tile.WATER if h < p.water_level else Tile.GRASS



## The ground of cleared land: plain grass well inside, and toward the edge the wild
## creeping back in (trees thin out, then the lakes and shores of the area return).
func _cleared_ground(cell: Vector2i, f: float) -> int:
	if f >= 1.0:
		return Tile.GRASS
	var nat := natural_tile(cell)
	if nat == Tile.TREE:
		return nat if cell_random(cell, 41) > f else Tile.GRASS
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
