extends RefCounted
## Swamp night glow (SwampGlow) and choppable swamp trees (owner decisions 2026-12-01).

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


## Every swamp TREE cell is a lumberjacking node that can be chopped, and keeps drawing swamp art afterwards.
func chop_swamp_trees() -> void:
	var cfg := GameData.load_json("res://data/world_gen.json")
	var gen := WorldCache.shared(7, cfg)
	TerrainArt.build_tile_set()
	var res := ResourceNodes.new(gen)
	var n := 0
	var bad := 0
	for y in range(-1500, 1500, 5):
		for x in range(-1500, 1500, 5):
			var c := Vector2i(x, y)
			if gen.tile_at(c) != WorldGenerator.Tile.TREE or gen.biome_at(c) != WorldGenerator.Biome.SWAMP:
				continue
			n += 1
			if Gathering.in_settlement(gen, c):
				continue
			if n % 40 != 0 and bad == 0:
				_check(Gathering.kind_at(gen, c) == "lumberjacking", "swamp tree %s is not a lumberjacking node" % c)
			var units := res.initial_units(c)
			_check(units > 0, "swamp tree %s starts with no wood" % c)
			if n % 40 == 0:
				var got := res.take(c, 0.0, units)
				_check(got == units and not res.available(c, 1.0), "chopping the swamp tree %s should empty it" % c)
				_check(res.available(c, 1.0e6), "an emptied swamp tree %s should regrow" % c)
				_check(gen.tile_at(c) == WorldGenerator.Tile.TREE, "a chopped swamp tree stays a tree cell (it grows back)")
				var o := TerrainArt.object_tile(gen, c, WorldGenerator.Tile.TREE)
				_check(TerrainArt.object_source(gen, c, WorldGenerator.Tile.TREE) == TerrainArt.SWAMP_SOURCE and TerrainArt.swamp_names.has(o) and String(TerrainArt.swamp_names[o]) in TerrainArt.SWAMP_TREES, "a chopped swamp tree at %s draws swamp art" % c)
			if n >= 400:
				break
		if n >= 400:
			break
	_check(n >= 100, "found only %d swamp trees" % n)


## Glow plants get a red glow sprite and light at night, none by day, and the count is capped.
func glow_at_night() -> void:
	var cfg := GameData.load_json("res://data/world_gen.json")
	var gen := WorldCache.shared(7, cfg)
	var world := WorldMap.new()
	world.setup(gen, cfg)
	runner.get("root").add_child(world)
	_check(world.swamp_glow != null, "the world has no SwampGlow")
	var g := world.swamp_glow
	var mush := TerrainArt.swamp_cell("glow_mushroom")
	var reed := TerrainArt.swamp_cell("glow_reed")
	world.objects.set_cell(Vector2i(2, 2), TerrainArt.SWAMP_SOURCE, mush)
	world.objects.set_cell(Vector2i(3, 3), TerrainArt.SWAMP_SOURCE, reed)
	world.objects.set_cell(Vector2i(4, 4), TerrainArt.SWAMP_SOURCE, TerrainArt.swamp_cell("fern"))
	Lighting.night = 0.0
	g._process(0.1)
	_check(g.plant_count() == 0, "no glow sprites by day")
	Lighting.night = 0.9
	Lighting.ambient = Color(0.15, 0.17, 0.3)
	g._process(2.0)
	_check(g.plant_count() == 2, "two glowing plants should glow at night, got %d" % g.plant_count())
	var lights := 0
	for s: Node in world.objects.get_children():
		for k: Node in s.get_children():
			if k is LightGlow:
				lights += 1
				_check((k as LightGlow).color.r > (k as LightGlow).color.b, "the plant light should be red")
	_check(lights == 2, "each glow plant has one light, got %d" % lights)
	Lighting.night = 0.0
	g._process(0.1)
	_check(g.plant_count() == 0, "glow sprites are freed by day")
	world.free()
