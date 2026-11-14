extends SceneTree
## Headless test runner. Usage:
##   Godot_console.exe --headless --path . --script res://tests/run_tests.gd
## Exits with code 1 if any test fails.

var _failures := 0
var _checks := 0
var _current := ""
var _world_cfg: Dictionary
var _hero_cfg: Dictionary
var _town_cfg: Dictionary


func _initialize() -> void:
	_world_cfg = GameData.load_json("res://data/world_gen.json")
	_hero_cfg = GameData.load_json("res://data/hero.json")
	_town_cfg = GameData.load_json("res://data/town.json")

	_run("data files load", _test_data_loads)
	_run("generator is deterministic", _test_determinism)
	_run("different seeds give different worlds", _test_seeds_differ)
	_run("spawn area is clear", _test_spawn_clear)
	_run("terrain has variety and is mostly walkable", _test_variety)
	_run("pathfinder returns valid paths", _test_pathfinder)
	_run("pathfinder rejects blocked targets", _test_pathfinder_blocked)
	_run("chunks load and unload around a point", _test_chunks)
	_run("biomes all appear and spawn is grassland", _test_biomes)
	_run("danger comes from biomes; rare biomes are dangerous", _test_danger)
	_run("starting town has every building and reachable doors", _test_town)
	_run("town NPCs wander and stay in town", _test_npcs)
	_run("direction sliders steer exploring", _test_explore_directions)
	_run("exploration remembers revealed cells", _test_exploration)
	_run("hero explores and never steps on blocked tiles", _test_hero_wanders)
	_run("terrain and hero art build", _test_art_builds)
	_run("movement picks the right facing", _test_directions)

	print("")
	if _failures == 0:
		print("ALL TESTS PASSED (%d checks)" % _checks)
	else:
		print("%d CHECK(S) FAILED out of %d" % [_failures, _checks])
	quit(1 if _failures > 0 else 0)


# --- helpers ----------------------------------------------------------------

func _run(test_name: String, fn: Callable) -> void:
	_current = test_name
	var before := _failures
	fn.call()
	print(("  PASS  " if _failures == before else "  FAIL  ") + test_name)


func _check(cond: bool, msg: String) -> void:
	_checks += 1
	if not cond:
		_failures += 1
		printerr("    [%s] %s" % [_current, msg])


func _gen(seed_value: int) -> WorldGenerator:
	return WorldGenerator.new(seed_value, _world_cfg)


func _make_world(gen: WorldGenerator) -> WorldMap:
	var world := WorldMap.new()
	world.setup(gen, _world_cfg)
	root.add_child(world)
	return world


# --- tests ------------------------------------------------------------------

func _test_data_loads() -> void:
	_check(not _world_cfg.is_empty(), "world_gen.json is empty or missing")
	_check(not _hero_cfg.is_empty(), "hero.json is empty or missing")
	_check(not _town_cfg.is_empty(), "town.json is empty or missing")


func _test_determinism() -> void:
	var a := _gen(1234)
	var b := _gen(1234)
	var mismatches := 0
	for y in range(-40, 40):
		for x in range(-40, 40):
			if a.tile_at(Vector2i(x, y)) != b.tile_at(Vector2i(x, y)):
				mismatches += 1
	_check(mismatches == 0, "%d cells differ for the same seed" % mismatches)


func _test_seeds_differ() -> void:
	var a := _gen(1)
	var b := _gen(2)
	var diffs := 0
	for y in range(100, 160):
		for x in range(100, 160):
			if a.tile_at(Vector2i(x, y)) != b.tile_at(Vector2i(x, y)):
				diffs += 1
	_check(diffs > 300, "only %d of 3600 cells differ between seeds 1 and 2" % diffs)


func _test_spawn_clear() -> void:
	for s in [1, 99, 424242]:
		var g := _gen(s)
		var spawn := g.town.spawn_cell
		_check(g.town.plaza.has_point(spawn), "seed %d: spawn %s is not in the plaza" % [s, spawn])
		for y in range(-2, 3):
			for x in range(-2, 3):
				_check(g.is_walkable(spawn + Vector2i(x, y)), "seed %d: cell next to spawn is blocked" % s)


func _test_variety() -> void:
	for s in [7, 2024, 987654]:
		var g := _gen(s)
		var counts := {}
		var walkable := 0
		var total := 0
		for y in range(-150, 150, 2):
			for x in range(-150, 150, 2):
				var c := Vector2i(x, y)
				var t := g.tile_at(c)
				counts[t] = counts.get(t, 0) + 1
				total += 1
				if g.is_walkable(c):
					walkable += 1
		var frac := float(walkable) / total
		_check(counts.size() >= 5, "seed %d: only %d tile types appear" % [s, counts.size()])
		_check(frac > 0.5 and frac < 0.97, "seed %d: walkable fraction %.2f is out of range" % [s, frac])


func _test_biomes() -> void:
	for s in [11, 4040, 777777]:
		var g := _gen(s)
		var n := WorldGenerator.BIOME_NAMES.size()
		var counts: Array[int] = []
		counts.resize(n)
		var total := 0
		for y in range(-1500, 1500, 12):
			for x in range(-1500, 1500, 12):
				counts[g.biome_at(Vector2i(x, y))] += 1
				total += 1
		for b in n:
			var share := float(counts[b]) / total
			var label := "seed %d: %s covers %.1f%% of the map" % [s, WorldGenerator.BIOME_NAMES[b], share * 100.0]
			if WorldGenerator.RARE_BIOMES.has(b):
				_check(share > 0.003 and share < 0.12, label + " (rare biomes should be 0.3-12%)")
			else:
				_check(share > 0.04, label + " (too little)")
		var gr := g.town_grassland_radius
		for y in range(-gr, gr + 1, 4):
			for x in range(-gr, gr + 1, 4):
				if x * x + y * y <= gr * gr:
					_check(g.biome_at(Vector2i(x, y)) == WorldGenerator.Biome.GRASSLAND, "seed %d: land around town (%d,%d) isn't grassland" % [s, x, y])
		# Biomes should actually look different: swamps wetter, forests denser, hills rockier.
		var water: Array[int] = []
		var trees: Array[int] = []
		var rocks: Array[int] = []
		var per: Array[int] = []
		for arr in [water, trees, rocks, per]:
			arr.resize(n)
		for y in range(-600, 600, 3):
			for x in range(-600, 600, 3):
				var c := Vector2i(x, y)
				var b := g.biome_at(c)
				var t := g.tile_at(c)
				per[b] += 1
				if t == WorldGenerator.Tile.WATER: water[b] += 1
				elif t == WorldGenerator.Tile.TREE: trees[b] += 1
				elif t == WorldGenerator.Tile.ROCK: rocks[b] += 1
		var G := WorldGenerator.Biome.GRASSLAND
		var share := func(arr: Array, b: int) -> float: return float(arr[b]) / maxf(1.0, per[b])
		_check(share.call(water, WorldGenerator.Biome.SWAMP) > share.call(water, G) * 1.5, "seed %d: swamp isn't wetter than grassland" % s)
		_check(share.call(trees, WorldGenerator.Biome.FOREST) > share.call(trees, G) * 1.5, "seed %d: forest isn't denser than grassland" % s)
		_check(share.call(rocks, WorldGenerator.Biome.HILLS) > share.call(rocks, G) * 2.0, "seed %d: hills aren't rockier than grassland" % s)


func _test_danger() -> void:
	var g := _gen(5)
	_check(g.danger_at(g.town.spawn_cell) == 0, "the town should be safe (danger 0)")
	for b in WorldGenerator.BIOME_NAMES.size():
		var d := g.biome_danger(b)
		_check(d >= 1 and d <= 5, "%s danger %d out of 1-5" % [WorldGenerator.BIOME_NAMES[b], d])
	for rare in WorldGenerator.RARE_BIOMES:
		_check(g.biome_danger(rare) > g.biome_danger(WorldGenerator.Biome.SWAMP), "rare biome %s should be more dangerous than common ones" % WorldGenerator.BIOME_NAMES[rare])
	# Danger depends on the biome, not distance: a rare biome can be found fairly close to town.
	var nearest := INF
	for y in range(-600, 600, 6):
		for x in range(-600, 600, 6):
			if WorldGenerator.RARE_BIOMES.has(g.biome_at(Vector2i(x, y))):
				nearest = minf(nearest, Vector2(x, y).length())
	_check(nearest < 400.0, "no rare biome within 400 tiles of town (nearest %.0f)" % nearest)


func _test_town() -> void:
	for s in [3, 1234, 99999]:
		var g := WorldGenerator.new(s, _world_cfg, _town_cfg)
		var town := g.town
		var ids := {}
		var houses := 0
		for b in town.buildings:
			ids[b["id"]] = true
			if b["id"] == "house":
				houses += 1
		for spec: Dictionary in _town_cfg["buildings"]:
			_check(ids.has(spec["id"]), "seed %d: town is missing the %s" % [s, spec["name"]])
		_check(houses >= 5, "seed %d: only %d houses" % [s, houses])
		# Buildings don't overlap, are solid, and every door is reachable from the plaza.
		var used := {}
		for b in town.buildings:
			var rect: Rect2i = b["rect"]
			_check(town.bounds.encloses(rect), "seed %d: %s pokes out of town" % [s, b["name"]])
			for y in range(rect.position.y, rect.end.y):
				for x in range(rect.position.x, rect.end.x):
					var c := Vector2i(x, y)
					_check(not used.has(c), "seed %d: buildings overlap at %s" % [s, c])
					used[c] = true
					_check(not g.is_walkable(c), "seed %d: building cell %s is walkable" % [s, c])
			var front: Vector2i = b["door_front"]
			_check(g.is_walkable(front), "seed %d: %s door is blocked" % [s, b["name"]])
			var path := GridPathfinder.find_path(g, town.spawn_cell, front, 30)
			_check(not path.is_empty() or front == town.spawn_cell, "seed %d: can't walk from the plaza to the %s" % [s, b["name"]])
		# Same seed, same town; the NPC list includes every trade.
		var again := WorldGenerator.new(s, _world_cfg, _town_cfg).town
		_check(again.buildings.size() == town.buildings.size() and again.buildings[0]["rect"] == town.buildings[0]["rect"], "seed %d: town layout isn't repeatable" % s)
		var roles := {}
		for spec in town.npc_specs:
			roles[spec["role"]] = true
		for r in ["banker", "merchant", "blacksmith", "carpenter", "tailor", "healer", "guard", "resident"]:
			_check(roles.has(r), "seed %d: no %s in town" % [s, r])
	var a := WorldGenerator.new(1, _world_cfg, _town_cfg).town
	var b2 := WorldGenerator.new(2, _world_cfg, _town_cfg).town
	_check(a.building_named("bank")["rect"] != b2.building_named("bank")["rect"] or a.building_named("tailor")["rect"] != b2.building_named("tailor")["rect"], "different seeds should shuffle the town")


func _test_npcs() -> void:
	var g := WorldGenerator.new(77, _world_cfg, _town_cfg)
	var world := _make_world(g)
	world.add_buildings(g.town)
	_check(world.get_children().filter(func(n: Node) -> bool: return n is Building).size() == g.town.buildings.size(), "not every building got a node")
	var list: Array[Npc] = []
	for i in g.town.npc_specs.size():
		var npc := Npc.new()
		world.add_child(npc)
		npc.setup(world, g.town.npc_specs[i], 500 + i)
		list.append(npc)
	var starts := list.map(func(n: Npc) -> Vector2i: return n.cell)
	var bad := 0
	for frame in 30 * 90:
		for npc in list:
			npc.step(1.0 / 30.0)
			if not g.is_walkable(npc.cell) or not g.town.bounds.has_point(npc.cell):
				bad += 1
	_check(bad == 0, "%d NPC steps left town or hit a wall" % bad)
	var moved := 0
	for i in list.size():
		if list[i].cell != starts[i]:
			moved += 1
	_check(moved >= list.size() / 2, "only %d of %d NPCs moved in 90 seconds" % [moved, list.size()])
	_check(Building._texture("stone") != null and Building._texture("thatch") != null, "building materials failed")
	world.free()


func _test_explore_directions() -> void:
	var cases := {"n": Vector2(-1, -1), "e": Vector2(1, -1), "s": Vector2(1, 1), "w": Vector2(-1, 1)}
	for dir: String in cases:
		var g := _gen(2468)
		var world := _make_world(g)
		var hero := Hero.new()
		world.add_child(hero)
		var cfg := _hero_cfg.duplicate(true)
		cfg["explore_directions"] = {dir: 100}
		hero.setup(world, Vector2i(200, 200), cfg, 3)
		world.on_hero_moved(hero.cell, hero.reveal_radius)
		hero.cell_changed.connect(func(c: Vector2i) -> void: world.on_hero_moved(c, hero.reveal_radius))
		for i in 30 * 120:
			hero.step(1.0 / 30.0)
		var moved := Vector2(hero.cell - Vector2i(200, 200))
		var along := moved.dot((cases[dir] as Vector2).normalized())
		_check(along > 30.0, "with %s at 100 the hero only went %.0f tiles that way in 2 minutes" % [dir.to_upper(), along])
		world.free()
	# Opposite directions cancel out.
	var h := Hero.new()
	h.set_direction_priority("n", 100)
	h.set_direction_priority("s", 100)
	_check(h.preferred_direction().length() < 0.01, "north + south should cancel out")
	h.free()


func _test_exploration() -> void:
	var e := Exploration.new(16)
	_check(not e.is_explored(Vector2i.ZERO), "fresh map should have nothing explored")
	var fresh := e.reveal(Vector2i.ZERO, 5)
	_check(fresh.size() == e.explored_count, "reveal count mismatch")
	_check(e.is_explored(Vector2i(5, 0)) and e.is_explored(Vector2i(0, -5)), "edge of reveal circle not explored")
	_check(not e.is_explored(Vector2i(5, 5)), "corner outside the circle got explored")
	_check(e.is_explored(Vector2i(-3, -2)), "negative coordinates not stored correctly")
	_check(e.reveal(Vector2i.ZERO, 5).is_empty(), "revealing the same area twice should reveal nothing new")
	var before := e.unexplored_near(Vector2i(10, 0), 6)
	e.reveal(Vector2i(10, 0), 6)
	_check(e.unexplored_near(Vector2i(10, 0), 6) == 0, "area should be fully explored after reveal")
	_check(before > 0, "unexplored_near should count unexplored cells")
	# Far apart, across chunk boundaries, including negative chunks.
	e.reveal(Vector2i(-1000, 999), 1)
	_check(e.is_explored(Vector2i(-1000, 999)) and not e.is_explored(Vector2i(-1000, 1001)), "distant reveal wrong")


func _test_pathfinder() -> void:
	var g := _gen(555)
	var rng := RandomNumberGenerator.new()
	rng.seed = 1
	var found := 0
	for i in 40:
		var to := Vector2i(rng.randi_range(-15, 15), rng.randi_range(-15, 15))
		var path := GridPathfinder.find_path(g, Vector2i.ZERO, to, 10)
		if path.is_empty():
			continue
		found += 1
		_check(path[path.size() - 1] == to, "path to %s ends at %s" % [to, path[path.size() - 1]])
		var prev := Vector2i.ZERO
		for c in path:
			_check(g.is_walkable(c), "path goes through blocked cell %s" % c)
			_check(maxi(absi(c.x - prev.x), absi(c.y - prev.y)) == 1, "path jumps from %s to %s" % [prev, c])
			prev = c
	_check(found >= 15, "only %d of 40 random targets near spawn were reachable" % found)


func _test_pathfinder_blocked() -> void:
	var g := _gen(555)
	var blocked := Vector2i(9999, 9999)
	for y in range(-60, 60):
		for x in range(-60, 60):
			if not g.is_walkable(Vector2i(x, y)):
				blocked = Vector2i(x, y)
				break
		if blocked.x != 9999:
			break
	_check(blocked.x != 9999, "no blocked cell found to test with")
	_check(GridPathfinder.find_path(g, Vector2i.ZERO, blocked).is_empty(), "path returned to blocked cell %s" % blocked)
	_check(GridPathfinder.find_path(g, Vector2i.ZERO, Vector2i.ZERO).is_empty(), "path to own cell should be empty")


func _test_chunks() -> void:
	var g := _gen(42)
	var world := _make_world(g)
	var r := world.load_radius_chunks
	world.update_around(Vector2i.ZERO)
	var side := 2 * r + 1
	_check(world.loaded_chunk_count() == side * side, "expected %d chunks, got %d" % [side * side, world.loaded_chunk_count()])
	_check(world.ground.get_used_cells().is_empty(), "nothing should be drawn before anything is explored")
	world.reveal(Vector2i.ZERO, 30)
	_check(world.ground.get_cell_source_id(Vector2i(3, 3)) == TerrainArt.SOURCE, "cell near spawn has no ground tile")
	# Fog: cells just past the explored circle are fogged, cells far beyond are not drawn.
	var edge := Vector2i(31, 0)
	_check(world.is_fog_edge(edge), "cell %s should be a fog edge" % edge)
	_check(world.fog.get_cell_source_id(edge) == TerrainArt.FOG_SOURCE, "fog edge cell has no fog tile")
	_check(world.objects.get_cell_source_id(edge) == -1, "fogged cell should not show objects")
	_check(world.ground.get_cell_source_id(Vector2i(45, 0)) == -1, "unexplored cell far from the edge is drawn")
	_check(world.fog.get_cell_source_id(Vector2i(5, 5)) == -1, "explored cell is fogged")
	# Every loaded cell's ground and object tiles match what the generator says.
	var mismatches := 0
	for y in range(-20, 20):
		for x in range(-20, 20):
			var c := Vector2i(x, y)
			var t := g.tile_at(c)
			if world.ground.get_cell_atlas_coords(c) != TerrainArt.ground_tile(g, c, t):
				mismatches += 1
			var expected_obj := TerrainArt.object_tile(g, c, t)
			var actual_obj := world.objects.get_cell_atlas_coords(c) if world.objects.get_cell_source_id(c) != -1 else TerrainArt.NONE
			if actual_obj != expected_obj:
				mismatches += 1
			# Blocking cells must show a tree or rock, so the player can see why.
			if not g.is_walkable(c) and t != WorldGenerator.Tile.WATER and t != WorldGenerator.Tile.BUILDING and actual_obj == TerrainArt.NONE:
				mismatches += 1
	_check(mismatches == 0, "%d drawn cells don't match the generator" % mismatches)

	# Move far away: the old chunks unload, new ones load.
	var far := Vector2i(world.chunk_size * 20, 0)
	world.update_around(far)
	_check(not world.is_chunk_loaded(Vector2i.ZERO), "chunk at spawn still loaded after moving away")
	_check(world.is_chunk_loaded(world.cell_to_chunk(far)), "chunk at new position not loaded")
	_check(world.ground.get_cell_source_id(Vector2i(3, 3)) == -1, "unloaded cell still has a tile")
	_check(world.objects.get_used_cells().all(func(c: Vector2i) -> bool: return world.is_chunk_loaded(world.cell_to_chunk(c))), "objects left behind in unloaded chunks")
	_check(world.loaded_chunk_count() == side * side, "chunk count grew to %d" % world.loaded_chunk_count())
	_check(world.cell_to_chunk(Vector2i(-1, -1)) == Vector2i(-1, -1), "negative cells map to the wrong chunk")
	world.free()


func _test_hero_wanders() -> void:
	var g := _gen(31337)
	var world := _make_world(g)
	var hero := Hero.new()
	world.add_child(hero)
	hero.setup(world, Vector2i.ZERO, _hero_cfg, 7)
	world.on_hero_moved(hero.cell, hero.reveal_radius)
	hero.cell_changed.connect(func(c: Vector2i) -> void: world.on_hero_moved(c, hero.reveal_radius))
	var start_explored := world.exploration.explored_count
	var farthest := 0.0

	var visited := {}
	var bad_steps := 0
	var walked := 0
	# Simulate 3 minutes of game time at 30 fps.
	for i in 30 * 180:
		var before := hero.cell
		hero.step(1.0 / 30.0)
		if hero.cell != before:
			walked += 1
			visited[hero.cell] = true
			if not g.is_walkable(hero.cell):
				bad_steps += 1
			if maxi(absi(hero.cell.x - before.x), absi(hero.cell.y - before.y)) > 1:
				bad_steps += 1
			farthest = maxf(farthest, Vector2(hero.cell).length())
	_check(walked > 100, "hero only took %d steps in 3 minutes" % walked)
	var gained := world.exploration.explored_count - start_explored
	_check(gained > 1500, "hero only revealed %d new tiles in 3 minutes" % gained)
	_check(farthest > 30.0, "hero never got more than %.0f tiles from spawn while exploring" % farthest)
	_check(world.exploration.is_explored(hero.cell), "the hero's own cell isn't explored")
	_check(visited.size() > 40, "hero only visited %d distinct cells" % visited.size())
	_check(bad_steps == 0, "%d invalid steps (blocked tile or jump)" % bad_steps)
	# Mid-step the hero can be up to one step away; an E-W grid diagonal is 64px on screen.
	_check(hero.position.distance_to(world.map_to_local(hero.cell)) <= 64.5, "hero sprite drifted away from its cell")
	world.free()  # also frees the hero


func _test_art_builds() -> void:
	var ts := TerrainArt.build_tile_set()
	_check(ts.tile_shape == TileSet.TILE_SHAPE_ISOMETRIC, "tile set is not isometric")
	_check(ts.tile_size == Vector2i(64, 32), "tile size should be 64x32")
	var src := ts.get_source(TerrainArt.SOURCE) as TileSetAtlasSource
	_check(src != null and src.texture != null, "terrain sheet failed to load")
	if src == null or src.texture == null:
		return
	var img := src.texture.get_image()
	var every: Array[Vector2i] = TerrainArt.all_object_tiles()
	for list: Array[Vector2i] in [TerrainArt.GRASS, TerrainArt.WET_GRASS, TerrainArt.DIRT, TerrainArt.WATER]:
		every.append_array(list)
	# Every tile referenced by the biome tables must exist too.
	for table: Dictionary in [TerrainArt.BIOME_TREES, TerrainArt.BIOME_DECOR]:
		for biome in table:
			for at: Vector2i in table[biome]:
				_check(every.has(at), "biome table uses unregistered tile %s" % at)
	_check(ts.has_source(TerrainArt.FOG_SOURCE), "fog tile missing")
	for at in every:
		_check(src.has_tile(at), "tile %s missing from atlas" % at)
		var size := src.get_tile_size_in_atlas(at)
		var region := Rect2i(at * TerrainArt.CELL, size * TerrainArt.CELL)
		_check(not img.get_region(region).is_invisible(), "tile %s is blank in the sheet" % at)
	# Ground tiles must have their diamond in the bottom half of the cell.
	for at in TerrainArt.GRASS + TerrainArt.WATER:
		_check(img.get_pixel(at.x * 64 + 32, at.y * 64 + 48).a > 0.9, "ground tile %s has no diamond centre" % at)

	var frames := HeroSprites.build(["clothes", "male_head1"] as Array[String], "longsword")
	_check(frames.get_animation_names().size() == HeroSprites.ANIMS.size() * 8, "wrong number of hero animations")
	_check(frames.get_frame_count("run_se") == 8, "run animation should have 8 frames")
	var f0 := frames.get_frame_texture("stance_s", 0) as AtlasTexture
	_check(f0.region.size == Vector2(128, 128), "hero frames should be 128x128")
	var used := f0.atlas.get_image().get_region(Rect2i(f0.region)).get_used_rect()
	_check(used.size.y > 40, "hero frame looks empty")
	_check(absf(used.end.y - HeroSprites.ANCHOR.y) < 12.0, "hero feet (%d) are far from the anchor" % used.end.y)


func _test_directions() -> void:
	# Map steps on the isometric grid should face the matching rendered direction.
	var ts := TerrainArt.build_tile_set()
	var layer := TileMapLayer.new()
	layer.tile_set = ts
	var expect := {
		Vector2i(1, 0): "se", Vector2i(0, 1): "sw", Vector2i(-1, 0): "nw", Vector2i(0, -1): "ne",
		Vector2i(1, 1): "s", Vector2i(-1, -1): "n", Vector2i(1, -1): "e", Vector2i(-1, 1): "w",
	}
	for step: Vector2i in expect:
		var delta := layer.map_to_local(step) - layer.map_to_local(Vector2i.ZERO)
		var got := HeroSprites.DIR_NAMES[HeroSprites.dir_for(delta)]
		_check(got == expect[step], "step %s faces %s, expected %s" % [step, got, expect[step]])
	layer.free()
