extends RefCounted
## Unit tests for the Desert Overhaul:
## - data/desert.json loading & full 30-model desert_flora.json contract wiring (no stepped-dune leftovers)
## - Unique GroundBlend kind IDs (0..16), OASIS_TURF soft blob overlay & sunlit pixel generation
## - Sunken oasis lakebed continuous negative heightfield (-0.85..-1.15 levels) & DuneMeshView basin draw order
## - Gradual organic oasis-to-desert greenery blend (irregular turf, sparse tufts, stray ferns on sand, radial flora buildup)
## - Choppable oasis palms, sparse iconic Joshua trees (never dense groves), and sunken sandstone ruins
## - Smooth-only continuous desert dunes: flattening at borders/oases/ruins, bare crests, traversable pathfinding.

const EXPECTED_30_FLORA: Array[String] = [
	"palm_tall_a", "palm_tall_b", "palm_med", "palm_short",
	"joshua_a", "joshua_b",
	"saguaro_a", "prickly_pear_a", "prickly_pear_b", "prickly_pear_c",
	"barrel_pink", "barrel_orange", "barrel_blue", "barrel_red",
	"shrub_sage", "shrub_straw", "shrub_olive", "shrub_twig", "dry_grass_tuft",
	"desert_branch", "desert_log",
	"rock_spire_red", "rock_fin_tilt", "rock_cluster_tan", "rock_cluster_red",
	"rock_cluster_ochre", "rock_blocks_gold", "rock_pebbles", "rock_rubble_mound", "rock_eroded",
]

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func all() -> void:
	_check_ground_blend_ids()
	_check_desert_data()
	_check_oases_and_ruins()
	_check_smooth_dunes()


func _check_ground_blend_ids() -> void:
	var G := GroundBlend
	var ids := [
		G.WATER, G.COBBLE, G.ROAD, G.DIRT, G.PEBBLE, G.BANK, G.WET, G.GRASS,
		G.MEADOW, G.BLOOM, G.SAND, G.SWAMP_WATER, G.TURF, G.PAVED, G.SWAMP_BANK,
		G.DESERT_SAND, G.OASIS_TURF,
	]
	var seen := {}
	var dupes := 0
	for id: int in ids:
		if seen.has(id):
			dupes += 1
		seen[id] = true
	_check(dupes == 0 and G.DESERT_SAND == 15 and G.OASIS_TURF == 16,
		"GroundBlend kind IDs must be unique (DESERT_SAND=15, OASIS_TURF=16; dupes=%d)" % dupes)
	_check(G.OVERLAYS.has(G.OASIS_TURF), "OASIS_TURF must be in GroundBlend.OVERLAYS for soft melted blending")
	var ts := TerrainArt.build_tile_set()
	_check(TerrainArt.SOURCE_B == 7 and TerrainArt.MINE_SOURCE == 8 and TerrainArt.DESERT_FLORA_SOURCE == 9 and TerrainArt.DESERT_RUIN_SOURCE == 10,
		"TerrainArt.SOURCE_B (7) and MINE_SOURCE (8) must not clash with DESERT_FLORA_SOURCE (9) or DESERT_RUIN_SOURCE (10)")
	GroundBlend.reset(ts)
	_check(G.picture_at(G.tile_for(G.DESERT_SAND, 1)) != null, "DESERT_SAND fringe picture builds from reused SHORE_SAND")
	_check(G.picture_at(G.tile_for(G.OASIS_TURF, 1)) != null, "OASIS_TURF fringe picture builds with sunlit oasis tint")
	_check(G.picture_at(G.tile_for(G.OASIS_TURF, G.SELF | G.BLOB)) != null, "OASIS_TURF soft blob overlay builds cleanly")


func _check_desert_data() -> void:
	DesertOases.reload_data()
	var cfg := DesertOases.data()
	_check(cfg.has("dunes") and cfg.has("oases") and cfg.has("ruins") and cfg.has("flora"),
		"data/desert.json must define dunes, oases, ruins, and flora sections")
	var dunes: Dictionary = cfg.get("dunes", {})
	_check(not dunes.has("default_mode") and not dunes.has("stepped_thresholds") and not dunes.has("stepped_colors"),
		"obsolete stepped-dune keys must be removed from data/desert.json")
	var fc: Dictionary = cfg.get("flora", {})
	_check(not fc.has("sandstone_rock_tint"), "obsolete Meadow sandstone_rock_tint must be removed from data/desert.json")
	var wired := {}
	for pool_key: String in ["palms", "joshua", "oasis_inner_fringe", "oasis_outer_halo", "trough_scrub", "basin_scatter"]:
		var pool: Dictionary = fc.get(pool_key, {})
		for k: String in pool:
			wired[k] = true
	var missing: Array[String] = []
	for k in EXPECTED_30_FLORA:
		if not wired.has(k):
			missing.append(k)
	_check(missing.is_empty(), "all 30 desert_flora.json sprite names must be wired in data/desert.json (missing: %s)" % [missing])


func _check_oases_and_ruins() -> void:
	var g := WorldGenerator.new(7, runner.get("_world_cfg"))

	var oa := g.desert_oases.nearest_oasis(Vector2i.ZERO, 5000)
	_check(not oa.is_empty(), "seed 7 should contain at least one desert oasis within 5000 tiles")
	if not oa.is_empty():
		var ctr: Vector2i = oa["center"]
		_check(g.biome_at(ctr) == WorldGenerator.Biome.DESERT, "oasis center must be in Desert")
		_check(g.tile_at(ctr) == WorldGenerator.Tile.WATER, "oasis pool center should be Tile.WATER")
		_check(g.desert_oases.water_depth_at(ctr) > 0.0, "oasis center should have positive water depth")

		# Sunken oasis lakebed continuous negative heightfield (-0.85..-1.15 at center, 0 at outer rim).
		var center_h := g.desert_dunes.dune_height(Vector2(ctr))
		var center_bd := g.desert_oases.basin_depth_at(Vector2(ctr))
		_check(center_bd >= 0.85 and center_bd <= 1.15,
			"oasis center basin_depth should carve 0.85..1.15 levels (got %.3f)" % center_bd)
		_check(center_h <= -0.80 and center_h >= -1.20,
			"oasis center dune_height must dip smoothly negative into sunken lakebed (got %.3f)" % center_h)
		_check(g.surface_level(ctr) >= -0.351, "WorldGenerator.surface_level clamps cleanly across submerged cells")

		# Palms & halo Joshua trees.
		var palms: Dictionary = oa["palms"]
		_check(palms.size() >= 4, "oasis should have multiple palms (got %d)" % palms.size())
		var choppable := 0
		for pc: Vector2i in palms:
			if g.tile_at(pc) == WorldGenerator.Tile.TREE and Gathering.kind_at(g, pc) == "lumberjacking":
				choppable += 1
		_check(choppable == palms.size(), "all oasis palms must be choppable lumberjacking trees (%d/%d)" % [choppable, palms.size()])
		var joshuas: Dictionary = oa.get("joshuas", {})
		_check(joshuas.size() >= 1 and joshuas.size() <= 4,
			"oasis outer transition halo should place 1..3 sparse Joshua trees (got %d)" % joshuas.size())
		for jc: Vector2i in joshuas:
			_check(g.desert_oases.is_joshua_tree(jc), "halo Joshua cell must register in is_joshua_tree()")

		# Gradual organic greenery transition: inner turf, sparse tufts, stray ferns on golden sand, and zero Meadow grass ground.
		var turf_cells := 0
		var sparse_cells := 0
		var sand_ferns := 0
		var bad_meadow_ground := 0
		var r := ceili(float(oa["outer_r"]) + 2.0)
		for dy in range(-r, r + 1):
			for dx in range(-r, r + 1):
				var c := ctr + Vector2i(dx, dy)
				var is_t := g.desert_oases.is_oasis_turf(c)
				if is_t:
					turf_cells += 1
					if TerrainArt._rendered and not TerrainArt.SHORE_SAND.has(TerrainArt.ground_tile(g, c, g.tile_at(c))):
						bad_meadow_ground += 1
				elif g.desert_oases.is_oasis_sparse_tuft(c):
					sparse_cells += 1
				if not is_t and g.desert_oases.is_oasis_fern(c):
					sand_ferns += 1
		_check(turf_cells >= 12, "oasis should have organic inner turf patches (%d cells)" % turf_cells)
		_check(sparse_cells >= 6, "oasis fringe should break into sparse detached grass tufts (%d cells)" % sparse_cells)
		_check(sand_ferns >= 1, "stray oasis ferns should grow directly out of golden sand in moisture fringe (%d found)" % sand_ferns)
		_check(bad_meadow_ground == 0, "oasis turf cells should use golden sand base ground + soft OASIS_TURF overlay (not dark Meadow grass squares)")

		# DuneMeshView builds a sunken basin mesh for the oasis chunk and WorldMap puts dune_basins below WaterView!
		var wm := WorldMap.new()
		wm.setup(g, runner.get("_world_cfg"))
		var oasis_chunk := wm.cell_to_chunk(ctr)
		var nodes := DuneMeshView.build(wm, oasis_chunk)
		var has_basin_node := false
		for n in nodes:
			if n.get_meta("is_basin", false):
				has_basin_node = true
			n.free()
		_check(has_basin_node, "DuneMeshView must generate an is_basin=true sunken lakebed mesh for the oasis chunk")
		_check(wm.dune_basins != null and wm.dune_basins.z_index == -2, "WorldMap.dune_basins must sit at z_index = -2")
		_check(wm.dune_basins.get_index() < wm.blends[0].get_index(), "dune_basins must draw before coast blends (and before WaterView)")
		_check(wm.dune_low != null and wm.dune_low.z_index == -1, "WorldMap.dune_low must sit at z_index = -1 (below walkers & oasis grass)")
		_check(wm.dune_low.get_index() < wm.oasis_grass.get_index(), "dune_low must draw before oasis_grass")
		_check(wm.oasis_grass != null and wm.oasis_grass.z_index == -1, "WorldMap.oasis_grass must exist at z_index = -1")
		var omat := wm.oasis_grass.material as ShaderMaterial
		_check(omat != null and float(omat.get_shader_parameter("oasis_mask_on")) > 0.5 and omat.get_shader_parameter("oasis_mask_tex") != null,
			"oasis_grass material must bind smooth world-space oasis_mask_tex for zero-diamond-border dissolve")
		_check(g.desert_oases.smooth_moisture_at(ctr) >= 0.99, "smooth_moisture_at is 1.0 at oasis pool")
		wm.free()

	var ru := g.desert_oases.nearest_ruin(Vector2i.ZERO, 5000)
	_check(not ru.is_empty(), "seed 7 should contain at least one sunken desert ruin within 5000 tiles")
	if not ru.is_empty():
		var anc: Vector2i = ru["anchor"]
		var rect: Rect2i = ru["rect"]
		_check(g.biome_at(anc) == WorldGenerator.Biome.DESERT, "ruin must be in Desert")
		_check(not g.is_walkable(anc) and g.desert_oases.ruin_blocks(anc), "ruin footprint must block movement")
		_check(absf(g.desert_dunes.dune_height(Vector2(anc))) < 0.001, "dunes must flatten into a cradle at ruin anchor")
		var walk_around := 0
		var ring := rect.grow(1)
		for y in range(ring.position.y, ring.end.y):
			for x in range(ring.position.x, ring.end.x):
				var c := Vector2i(x, y)
				if not rect.has_point(c) and g.is_walkable(c):
					walk_around += 1
		_check(walk_around >= 6, "ground around a sunken ruin should be walkable (%d cells)" % walk_around)


func _check_smooth_dunes() -> void:
	var g := WorldGenerator.new(7, runner.get("_world_cfg"))

	_check(g.height_provider is SettlementRelief, "default height_provider remains SettlementRelief")
	_check(g.desert_dunes.is_smooth(), "smooth continuous dunes are the sole desert dune system")

	# Find a deep open desert cell away from oases, ruins, borders, and mountains.
	var spot := Vector2i(999999, 0)
	var oa := g.desert_oases.nearest_oasis(Vector2i.ZERO, 5000)
	var base := (oa["center"] as Vector2i) + Vector2i(28, 28) if not oa.is_empty() else Vector2i(600, 600)
	for dy in range(-60, 61, 4):
		for dx in range(-60, 61, 4):
			var c := base + Vector2i(dx, dy)
			if g.biome_at(c) == WorldGenerator.Biome.DESERT and g.is_walkable(c) and g.desert_dunes.flat_weight(c) > 0.95:
				spot = c
				break
		if spot.x != 999999:
			break
	_check(spot.x != 999999, "found open deep desert dune area for testing")
	if spot.x == 999999:
		return

	# Smooth dunes: heights stay in [0, max_levels], vary across ridges, no stepped relief, bare crests, no dense groves.
	var min_h := INF
	var max_h := -INF
	var max_lvl := g.desert_dunes.max_levels()
	var non_joshua_dry_trees := 0
	var joshua_count := 0
	var crest_clutter := 0
	var stepped_relief := 0
	for dy in range(-24, 25, 2):
		for dx in range(-24, 25, 2):
			var cc := spot + Vector2i(dx, dy)
			var h := g.desert_dunes.dune_height(Vector2(cc))
			min_h = minf(min_h, h)
			max_h = maxf(max_h, h)
			if g.relief_at(cc) != 0:
				stepped_relief += 1
			if g.biome_at(cc) == WorldGenerator.Biome.DESERT and g.tile_at(cc) == WorldGenerator.Tile.TREE:
				if g.desert_oases.is_joshua_tree(cc):
					joshua_count += 1
				elif not g.desert_oases.is_oasis_palm(cc):
					non_joshua_dry_trees += 1
			if h > 0.45 and not TerrainArt.desert_scatter(g, cc).is_empty():
				crest_clutter += 1
	_check(min_h >= 0.0 and max_h <= max_lvl + 0.001, "smooth dune heights stay in [0, %.1f] (got %.2f..%.2f)" % [max_lvl, min_h, max_h])
	_check(max_h - min_h >= 0.4, "smooth dunes exhibit clear undulating ridges (span %.2f levels)" % (max_h - min_h))
	_check(stepped_relief == 0, "open desert must have zero discrete stepped relief bytes (found %d)" % stepped_relief)
	_check(non_joshua_dry_trees == 0, "no non-palm, non-Joshua dry trees should spawn in desert (found %d)" % non_joshua_dry_trees)
	_check(joshua_count <= 4, "Joshua trees must stay sparse, never dense groves (found %d in 48x48)" % joshua_count)
	_check(crest_clutter == 0, "high dune crests (>0.45) should have zero flora clutter (found %d)" % crest_clutter)
	_check(g.desert_dunes.dune_height(Vector2(g.town.spawn_cell)) == 0.0, "non-desert meadow has 0 dune height")

	# Smooth mode walkability & pathfinding across dunes.
	var goal := spot + Vector2i(18, 12)
	while not g.is_walkable(goal):
		goal += Vector2i(1, 0)
	var smooth_path := GridPathfinder.find_path(g, spot, goal, 16)
	_check(not smooth_path.is_empty(), "pathfinder traverses smooth desert dunes cleanly")
