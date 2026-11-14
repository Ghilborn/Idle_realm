class_name WorldGenerator
extends RefCounted
## Pure, deterministic terrain generation. The same seed always gives the same world.
## Has no scene-tree dependencies, so it can be tested headless and reused by the
## offline-progress simulation later.
##
## Per cell: the starting town (if the cell is in it) overrides everything. Otherwise
## layers of noise pick the biome (rarity, moisture, ruggedness), then the terrain
## (water/sand by height, trees by forest noise, rocks/tall grass by detail noise)
## using that biome's settings. Each biome has a danger level (1-5) for monsters.

enum Tile { GRASS, TALL_GRASS, SAND, WATER, TREE, ROCK, ROAD, BUILDING }
enum Biome { GRASSLAND, FOREST, HILLS, SWAMP, DEADWOOD, PEAKS }

const TILE_NAMES := ["Grass", "Tall grass", "Sand", "Water", "Tree", "Rock", "Road", "Building"]
const BIOME_NAMES := ["Grassland", "Forest", "Hills", "Swamp", "Deadwood", "Stone Peaks"]
const BIOME_KEYS := ["grassland", "forest", "hills", "swamp", "deadwood", "peaks"]
const RARE_BIOMES: Array[int] = [Biome.DEADWOOD, Biome.PEAKS]
const BLOCKING: Array[int] = [Tile.WATER, Tile.TREE, Tile.ROCK, Tile.BUILDING]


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
var town: Town
var town_grassland_radius: int

var _height := FastNoiseLite.new()
var _forest := FastNoiseLite.new()
var _detail := FastNoiseLite.new()
var _moisture := FastNoiseLite.new()
var _rugged := FastNoiseLite.new()
var _rarity := FastNoiseLite.new()

var _rare_threshold: float
var _swamp_moisture: float
var _hills_rugged: float
var _forest_moisture: float
var _params: Array[BiomeParams] = []


func _init(seed_value: int, cfg: Dictionary, town_cfg: Dictionary = {}) -> void:
	world_seed = seed_value
	town = Town.new(seed_value, town_cfg)
	town_grassland_radius = int(cfg.get("town_grassland_radius", 40))
	_configure_noise(_height, cfg.get("height", {}), seed_value)
	_configure_noise(_forest, cfg.get("forest", {}), seed_value + 1013)
	_configure_noise(_detail, cfg.get("detail", {}), seed_value + 7919)
	_configure_noise(_moisture, cfg.get("moisture", {}), seed_value + 31337)
	_configure_noise(_rugged, cfg.get("rugged", {}), seed_value + 65521)
	_configure_noise(_rarity, cfg.get("rarity", {}), seed_value + 99991)
	_rare_threshold = GameData.num(cfg, "rare_threshold", 0.42)
	_swamp_moisture = GameData.num(cfg, "swamp_moisture", 0.28)
	_hills_rugged = GameData.num(cfg, "hills_rugged", 0.22)
	_forest_moisture = GameData.num(cfg, "forest_moisture", -0.02)

	var defaults: Dictionary = cfg.get("defaults", {})
	var biomes: Dictionary = cfg.get("biomes", {})
	for key: String in BIOME_KEYS:
		_params.append(BiomeParams.new(defaults, biomes.get(key, {})))


func _configure_noise(noise: FastNoiseLite, cfg: Dictionary, noise_seed: int) -> void:
	noise.seed = noise_seed
	noise.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	noise.frequency = GameData.num(cfg, "frequency", 0.02)
	noise.fractal_type = FastNoiseLite.FRACTAL_FBM
	noise.fractal_octaves = int(cfg.get("octaves", 3))


## Which biome a cell is in. The land around the town is always grassland.
## Rare biomes can appear anywhere else in the world.
func biome_at(cell: Vector2i) -> int:
	if cell.length_squared() <= town_grassland_radius * town_grassland_radius:
		return Biome.GRASSLAND
	var x := float(cell.x)
	var y := float(cell.y)
	var rugged := _rugged.get_noise_2d(x, y)
	if _rarity.get_noise_2d(x, y) > _rare_threshold:
		return Biome.PEAKS if rugged > 0.0 else Biome.DEADWOOD
	var m := _moisture.get_noise_2d(x, y)
	if m > _swamp_moisture:
		return Biome.SWAMP
	if rugged > _hills_rugged:
		return Biome.HILLS
	if m > _forest_moisture:
		return Biome.FOREST
	return Biome.GRASSLAND


## Monster danger level (1-5) of the biome at a cell. The town is safe (0).
func danger_at(cell: Vector2i) -> int:
	if town.contains(cell):
		return 0
	return _params[biome_at(cell)].danger


func biome_danger(biome: int) -> int:
	return _params[biome].danger


## Returns the Tile type at a world cell.
func tile_at(cell: Vector2i) -> int:
	if town.contains(cell):
		match town.kind_at(cell):
			Town.Kind.ROAD, Town.Kind.PLAZA:
				return Tile.ROAD
			Town.Kind.BUILDING:
				return Tile.BUILDING
		return Tile.GRASS

	var p := _params[biome_at(cell)]
	var x := float(cell.x)
	var y := float(cell.y)
	var h := _height.get_noise_2d(x, y)
	if h < p.water_level:
		return Tile.WATER
	if h < p.sand_level:
		return Tile.SAND

	var f := _forest.get_noise_2d(x, y)
	var density := p.tree_density_in_forest if f > p.forest_threshold else p.tree_density_outside
	if cell_random(cell, 1) < density:
		return Tile.TREE

	var d := _detail.get_noise_2d(x, y)
	if d > p.rock_threshold:
		return Tile.ROCK
	if d > p.tall_grass_threshold:
		return Tile.TALL_GRASS
	return Tile.GRASS


func is_walkable(cell: Vector2i) -> bool:
	return not BLOCKING.has(tile_at(cell))


## A repeatable pseudo-random number in [0, 1) for a cell. `salt` gives independent streams.
func cell_random(cell: Vector2i, salt: int) -> float:
	var h := hash([world_seed, salt, cell.x, cell.y])
	return float(posmod(h, 1_000_003)) / 1_000_003.0
