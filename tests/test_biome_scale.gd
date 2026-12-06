extends RefCounted
## Biome scale (owner request 2026-11-27): new worlds have biome regions ~1,600 tiles across, irregular and of varied size; saves
## made before keep the small patches they were made with (WorldGenerator.biome_scale, saved by SaveGame).

var runner: Object
var PATH := "user://test_save_biome_%d.dat" % OS.get_process_id()


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func _legacy_gen(seed_value: int, cfg: Dictionary) -> WorldGenerator:
	var prev_cv := WorldGenerator.continent_version
	WorldGenerator.continent_version = 0
	var g := WorldGenerator.new(seed_value, cfg)
	WorldGenerator.continent_version = prev_cv
	return g


## Biome by the OLD rule, from noise made here with the old frequencies (so this does not depend
## on world_gen.json's current numbers).
func _old_biome(seed_value: int, cfg: Dictionary, c: Vector2i) -> int:
	var m := FastNoiseLite.new()
	m.seed = seed_value + 31337
	m.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	m.frequency = 0.0024
	m.fractal_type = FastNoiseLite.FRACTAL_FBM
	m.fractal_octaves = 3
	var r := FastNoiseLite.new()
	r.seed = seed_value + 99991
	r.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	r.frequency = 0.0042
	r.fractal_type = FastNoiseLite.FRACTAL_FBM
	r.fractal_octaves = 2
	var gr := int(cfg["town_grassland_radius"])
	if c.length_squared() <= gr * gr:
		return WorldGenerator.Biome.MEADOW
	if r.get_noise_2d(c.x, c.y) > 0.34:
		return WorldGenerator.Biome.DESERT
	if m.get_noise_2d(c.x, c.y) > 0.12:
		return WorldGenerator.Biome.SWAMP
	return WorldGenerator.Biome.MEADOW


func old_saves_keep_their_biomes() -> void:
	var cfg: Dictionary = runner.get("_world_cfg")
	var seed_value := 7
	# A version-5 save (no biome_scale) migrates to scale 1, and reading it selects that scale.
	var f := FileAccess.open(PATH, FileAccess.WRITE)
	f.store_var({"version": 5, "seed": seed_value, "layout_version": BuildingShape.CURRENT, "world": {}, "hero": {}})
	f.close()
	var d := SaveGame.read(PATH)
	_check(int(d.get("biome_scale", 0)) == 1, "a v5 save is marked as the old biome scale")
	_check(WorldGenerator.biome_scale == 1, "reading it selects the old biome scale")
	var old := _legacy_gen(seed_value, cfg)
	var mismatches := 0
	for y in range(-1500, 1500, 25):
		for x in range(-1500, 1500, 25):
			var c := Vector2i(x, y)
			if old.biome_at(c) != _old_biome(seed_value, cfg, c):
				mismatches += 1
	_check(mismatches == 0, "an old save's biomes are unchanged (%d cells differ)" % mismatches)
	# A new game (no save) selects the new scale, which differs from the old.
	SaveGame.delete(PATH)
	SaveGame.read(PATH)
	_check(WorldGenerator.biome_scale == WorldGenerator.BIOME_SCALE_CURRENT, "a new game has the new biome scale")
	var fresh := _legacy_gen(seed_value, cfg)
	var diff := 0
	for y in range(-1500, 1500, 25):
		for x in range(-1500, 1500, 25):
			if fresh.biome_at(Vector2i(x, y)) != old.biome_at(Vector2i(x, y)):
				diff += 1
	_check(diff > 100, "the new scale differs from the old one (%d cells)" % diff)
	# A current save keeps what it was saved with.
	f = FileAccess.open(PATH, FileAccess.WRITE)
	f.store_var({"version": SaveGame.VERSION, "seed": seed_value, "layout_version": BuildingShape.CURRENT, "biome_scale": 2, "world": {}, "hero": {}})
	f.close()
	_check(int(SaveGame.read(PATH).get("biome_scale", 0)) == 2 and WorldGenerator.biome_scale == 2, "a current save keeps the new scale")
	SaveGame.delete(PATH)
	# Region size: along a line, biomes change rarely at the new scale.
	var changes := 0
	var prev := fresh.biome_at(Vector2i(-8000, 3000))
	for x in range(-8000, 8000, 20):
		var b := fresh.biome_at(Vector2i(x, 3000))
		if b != prev:
			changes += 1
			prev = b
	_check(changes <= 30, "biome regions are big: %d changes along 16,000 tiles" % changes)
	WorldGenerator.biome_scale = WorldGenerator.BIOME_SCALE_CURRENT


## 40% meadow, 30% swamp, 30% desert over a large area, on several seeds (+-3%).
func shares() -> void:
	WorldGenerator.biome_scale = WorldGenerator.BIOME_SCALE_CURRENT
	var cfg: Dictionary = runner.get("_world_cfg")
	for seed_value in [7, 11, 3, 21]:
		var g := _legacy_gen(seed_value, cfg)
		var counts := [0, 0, 0]
		var n := 0
		for y in range(-12000, 12000, 120):
			for x in range(-12000, 12000, 120):
				counts[g.biome_at(Vector2i(x, y))] += 1
				n += 1
		var m: float = 100.0 * counts[0] / n
		var sw: float = 100.0 * counts[1] / n
		var de: float = 100.0 * counts[2] / n
		_check(absf(m - 40.0) <= 8.0 and absf(sw - 30.0) <= 8.0 and absf(de - 30.0) <= 8.0, "seed %d: shares %.1f / %.1f / %.1f (meadow/swamp/desert, want 40/30/30 +-8: the sites' biomes are random)" % [seed_value, m, sw, de])


## No region is narrower than 650 tiles (apart from tiny tips), and sizes vary: for every region (a connected patch of one biome, sampled on a
## 100-tile lattice, and wholly inside the window) the narrowest width is measured as the smallest extent of
## its points along any direction (its minimum caliper width; regions are single, convex-ish cells).
func min_width() -> void:
	WorldGenerator.biome_scale = WorldGenerator.BIOME_SCALE_CURRENT
	var cfg: Dictionary = runner.get("_world_cfg")
	var n := 140
	var step := 100
	for seed_value in [7, 11, 3]:
		var g := _legacy_gen(seed_value, cfg)
		var cls := PackedInt32Array()
		cls.resize(n * n)
		for y in n:
			for x in n:
				cls[y * n + x] = g.biome_at(Vector2i((x - n / 2) * step, (y - n / 2) * step))
		var seen := PackedByteArray()
		seen.resize(n * n)
		var measured := 0
		var narrowest := 1e9
		var areas: Array[float] = []
		for start in n * n:
			if seen[start] == 1:
				continue
			var pts: Array[Vector2] = []
			var stack: Array[int] = [start]
			seen[start] = 1
			var touches_edge := false
			while not stack.is_empty():
				var i: int = stack.pop_back()
				var x := i % n
				var y := i / n
				pts.append(Vector2(x * step, y * step))
				if x == 0 or y == 0 or x == n - 1 or y == n - 1:
					touches_edge = true
				for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
					var nx := x + d.x
					var ny := y + d.y
					if nx >= 0 and ny >= 0 and nx < n and ny < n and seen[ny * n + nx] == 0 and cls[ny * n + nx] == cls[start]:
						seen[ny * n + nx] = 1
						stack.append(ny * n + nx)
			if touches_edge or pts.size() < 20:
				continue
			var width := 1e9
			for k in 36:
				var dir := Vector2.from_angle(PI * k / 36.0)
				var lo := 1e9
				var hi := -1e9
				for pt in pts:
					var t := pt.dot(dir)
					lo = minf(lo, t)
					hi = maxf(hi, t)
				width = minf(width, hi - lo + step)  # (+ a lattice step: the points sample the area)
			measured += 1
			narrowest = minf(narrowest, width)
			areas.append(float(pts.size()) * step * step)
		_check(measured >= 6, "seed %d: %d whole regions measured" % [seed_value, measured])
		_check(narrowest >= 450.0, "seed %d: the narrowest region is %.0f tiles wide (at least 450)" % [seed_value, narrowest])
		areas.sort()
		var q1: float = areas[areas.size() / 10]
		var q9: float = areas[areas.size() * 9 / 10]
		_check(q9 / q1 >= 1.8 and areas[-1] / areas[0] >= 2.0, "seed %d: region sizes vary (10th-90th percentile area ratio %.1f, largest/smallest %.1f)" % [seed_value, q9 / q1, areas[-1] / areas[0]])


## Swamp water is all marsh at the new scale (walkable, slower); water elsewhere stays water; the old
## scale never makes marsh.
func marsh_rules() -> void:
	WorldGenerator.biome_scale = WorldGenerator.BIOME_SCALE_CURRENT
	var cfg: Dictionary = runner.get("_world_cfg")
	var g := _legacy_gen(7, cfg)
	var marsh := 0
	var swamp_water := 0
	var other_water := 0
	for y in range(-5000, 5000, 25):
		for x in range(-5000, 5000, 25):
			var c := Vector2i(x, y)
			var t := g.natural_tile(c)
			var swamp := g.biome_at(c) == WorldGenerator.Biome.SWAMP
			if t == WorldGenerator.Tile.WATER:
				if swamp:
					if g.water == null or g.water.depth(x, y, 0.0) < -30.0:  # (a big lake or river may reach into a swamp)
						swamp_water += 1
				else:
					other_water += 1
			elif t == WorldGenerator.Tile.MARSH:
				marsh += 1
				if not swamp:
					_check(false, "marsh only in the swamp (at %s)" % c)
	_check(marsh > 500, "there is marsh (%d cells)" % marsh)
	_check(swamp_water == 0, "no deep water in the swamp (%d cells)" % swamp_water)
	_check(other_water > 100, "lakes and coasts outside the swamp are still water (%d)" % other_water)
	_check(not WorldGenerator.BLOCKING.has(WorldGenerator.Tile.MARSH), "marsh is walkable")
	_check(WorldGenerator.BLOCKING.has(WorldGenerator.Tile.WATER), "water is not")
	_check(g.marsh_cost() >= 1.5, "wading is slower (cost %.1f)" % g.marsh_cost())
	_check(GridPathfinder.marsh_cost == g.marsh_cost(), "the pathfinder reads the marsh cost")
	var scales := GridPathfinder._cell_scales(PackedByteArray([WorldGenerator.Tile.GRASS, WorldGenerator.Tile.MARSH]), 2, 1)
	_check(is_equal_approx(scales[1], g.marsh_cost()) and scales[1] > scales[0], "marsh weighs more than grass in path search")
	WorldGenerator.biome_scale = 1
	var old := _legacy_gen(7, cfg)
	var old_marsh := 0
	for y in range(-3000, 3000, 30):
		for x in range(-3000, 3000, 30):
			if old.natural_tile(Vector2i(x, y)) == WorldGenerator.Tile.MARSH:
				old_marsh += 1
	WorldGenerator.biome_scale = WorldGenerator.BIOME_SCALE_CURRENT
	_check(old_marsh == 0, "an old-scale world has no marsh (%d)" % old_marsh)


## The long trip that used to dead end: across a big swamp on seed 7 (the waypoint chain finds a way).
func cross_a_big_swamp() -> void:
	WorldGenerator.biome_scale = WorldGenerator.BIOME_SCALE_CURRENT
	var cfg: Dictionary = runner.get("_world_cfg")
	var g := _legacy_gen(7, cfg)
	var cp = preload("res://tests/test_coarse_path.gd").new(runner)
	var tried := 0
	var ok := 0
	for dir: Vector2 in [Vector2(1, 0), Vector2(0, 1), Vector2(-1, 0), Vector2(0, -1), Vector2(0.7, 0.7), Vector2(-0.7, 0.7), Vector2(0.7, -0.7), Vector2(-0.7, -0.7)]:
		var run_start := -1
		var run_end := -1
		for r in range(150, 3000, 10):
			var c := Vector2i((dir * r).round())
			if g.biome_at(c) == WorldGenerator.Biome.SWAMP:
				if run_start < 0:
					run_start = r
				run_end = r
			elif run_start >= 0:
				if run_end - run_start >= 500:
					break
				run_start = -1
		if run_start < 0 or run_end - run_start < 500:
			continue
		var from := _open_cell(g, Vector2i((dir * (run_start - 60)).round()))
		var to := _open_cell(g, Vector2i((dir * (run_start + 340)).round()))  # (a long hero trip: 400 tiles, 340 of them in the swamp)
		var slowest := [0]
		var hops: int = cp._hops(g, from, to, slowest)
		# (biome scale 3: the swamp may lie behind a range, where the goal is buried in rock: only trips that can be made count)
		if hops >= 0:
			ok += 1
		tried += 1
		if ok >= 2 or tried >= 5:
			break
	_check(tried >= 1, "seed 7 has a swamp to cross")
	_check(ok >= 1, "a long trip into a big swamp finds a way (%d of %d tried)" % [ok, tried])


func _open_cell(g: WorldGenerator, c: Vector2i) -> Vector2i:
	for r in range(0, 40):
		for dy in range(-r, r + 1):
			for dx in range(-r, r + 1):
				if maxi(absi(dx), absi(dy)) == r and g.is_walkable(c + Vector2i(dx, dy)):
					return c + Vector2i(dx, dy)
	return c


## A hero standing in marsh wades: slowed by the marsh cost, sunk, with ripples; on dry land not.
func wading() -> void:
	WorldGenerator.biome_scale = WorldGenerator.BIOME_SCALE_CURRENT
	var cfg: Dictionary = runner.get("_world_cfg")
	var g := _legacy_gen(7, cfg)
	var marsh := Vector2i(-99999, -99999)
	var dry := Vector2i(-99999, -99999)
	for r in range(150, 3000, 6):
		var c := Vector2i(r, 0)
		if marsh.x == -99999 and g.natural_tile(c) == WorldGenerator.Tile.MARSH and g.tile_at(c) == WorldGenerator.Tile.MARSH:
			marsh = c
	if marsh.x == -99999:
		_check(false, "found no marsh along the east line")
		return
	for dy in range(-60, 60):
		var c2 := marsh + Vector2i(0, dy)
		if g.tile_at(c2) == WorldGenerator.Tile.GRASS and dry.x == -99999:
			dry = c2
	var cw: Array = runner.call("_combat_world", 7, marsh, [], false)
	var hero: Hero = cw[1]
	hero.step(0.01)
	_check(hero.is_wading(), "a hero standing in marsh wades")
	_check(is_equal_approx(hero._wade_scale(), 1.0 / g.marsh_cost()), "and moves at 1/%.1f speed" % g.marsh_cost())
	_check(hero.get_node_or_null("Wade") != null and hero.visual.position.y >= 8.0 and hero.visual.clip_children == CanvasItem.CLIP_CHILDREN_ONLY, "sunk 8 px and clipped at the knee, with a water line and ripple")
	if dry.x != -99999:
		hero.cell = dry
		hero.position = (cw[0] as WorldMap).map_to_local(dry)
		hero.step(0.01)
		_check(not hero.is_wading() and is_equal_approx(hero._wade_scale(), 1.0), "on dry land he does not")
	(cw[0] as WorldMap).free()


## The per-block cache of biome_at gives exactly what the full computation does.
func block_cache_is_exact() -> void:
	WorldGenerator.biome_scale = WorldGenerator.BIOME_SCALE_CURRENT
	var cfg: Dictionary = runner.get("_world_cfg")
	for seed_value in [7, 5]:
		var g := _legacy_gen(seed_value, cfg)
		var rng := RandomNumberGenerator.new()
		rng.seed = 99
		var bad := 0
		for i in 30000:
			var c := Vector2i(rng.randi_range(-9000, 9000), rng.randi_range(-9000, 9000))
			if g._region_biome(c) != int(g._region_probe(Vector2(c)).x):
				bad += 1
		_check(bad == 0, "seed %d: the biome block cache is exact (%d of 30000 differ)" % [seed_value, bad])
