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

var _massif := FastNoiseLite.new()
var _ridge := FastNoiseLite.new()
var _rough := FastNoiseLite.new()
var _valley := FastNoiseLite.new()
var _crag := FastNoiseLite.new()


func _init(world_seed: int, cfg: Dictionary) -> void:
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
	var n := _massif.get_noise_2d(x, y)
	var d := sqrt(x * x + y * y)
	if d < town_clear:
		n -= sqrt(1.0 - d / town_clear) * 1.6 + 0.05  # a smooth clearing round the home town
	if _bump_on:
		var bd := Vector2(x, y) - _bump_at
		n += (threshold + 0.7) * exp(-bd.length_squared() / (2.0 * 62.0 * 62.0))
	return n


## Is this cell solid mountain?
func is_rock(cell: Vector2i) -> bool:
	var x := float(cell.x)
	var y := float(cell.y)
	var f := field(x, y)
	if f <= threshold:
		return false
	if f < threshold + valley_depth and absf(_valley.get_noise_2d(x, y)) < valley_width:
		return false
	return true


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
func nearest_rock(from: Vector2i, max_dist: int = 500, step: int = 8) -> Vector2i:
	var best := Vector2i(99999, 99999)
	var best_d := INF
	for r in range(step, max_dist, step):
		if float(r) > best_d + step:
			break
		var n := maxi(8, int(TAU * r / step))
		for i in n:
			var a := TAU * i / n
			var c := from + Vector2i(roundi(cos(a) * r), roundi(sin(a) * r))
			if is_rock(c):
				var d := Vector2(c - from).length()
				if d < best_d:
					best_d = d
					best = c
	return best


## If the noise puts no mountain within `max_town_distance` of the home town, raise one in a
## seed-chosen direction just beyond the cleared ring, so no hero has a long trek to the hills.
func _ensure_near_mountain(world_seed: int) -> void:
	var r := nearest_rock(Vector2i.ZERO, int(max_town_distance), 8)
	if r != Vector2i(99999, 99999):
		return
	var rng := RandomNumberGenerator.new()
	rng.seed = world_seed * 7919 + 13
	var ang := rng.randf() * TAU
	_bump_at = Vector2(cos(ang), sin(ang)) * (town_clear + 75.0)
	_bump_on = true


## Distance from the home town to the nearest mountain (tests and tools).
func town_distance() -> float:
	var r := nearest_rock(Vector2i.ZERO, 3000, 8)
	return 99999.0 if r == Vector2i(99999, 99999) else Vector2(r).length()
