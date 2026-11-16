extends SceneTree
## Headless timing of time away played out for real (OfflineProgress):
##   Godot --headless --path . --script res://tools/sim_away.gd -- --hours=2 --seed=7

func _init() -> void:
	var hours := 2.0
	var seed_value := 7
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--hours="):
			hours = float(a.trim_prefix("--hours="))
		elif a.begins_with("--seed="):
			seed_value = int(a.trim_prefix("--seed="))
	var world_cfg := GameData.load_json("res://data/world_gen.json")
	var gen := WorldGenerator.new(seed_value, world_cfg, GameData.load_json("res://data/town.json"))
	var world := WorldMap.new()
	world.setup(gen, world_cfg)
	root.add_child(world)
	world.add_buildings(gen.town)
	world.reveal_rect(gen.town.clearing)
	var hero := Hero.new()
	world.add_child(hero)
	hero.setup(world, gen.town.spawn_cell, GameData.load_json("res://data/hero.json"), seed_value)
	var spawner := MonsterSpawner.new()
	root.add_child(spawner)
	spawner.setup(world, hero)
	hero.spawner = null if OS.get_cmdline_user_args().has("--nomonsters") else spawner
	world.on_hero_moved(hero.cell, hero.reveal_radius())
	hero.cell_changed.connect(func(c: Vector2i) -> void: world.on_hero_moved(c, hero.reveal_radius()))
	var start := hero.cell
	var t0 := Time.get_ticks_msec()
	var s := OfflineProgress.simulate(hero, hours * 3600.0)
	print("took %d ms for %.1f h away; ended %d tiles from start" % [Time.get_ticks_msec() - t0, hours, roundi(Vector2(hero.cell - start).length())])
	print("chunks loaded ", world.loaded_chunk_count(), " ground cells drawn ", world.ground.get_used_cells().size(), " hero ", hero.cell, " catching_up ", world.catching_up)
	for l in OfflineProgress.summary_lines(hero, s):
		print("  ", l)
	world.free()
	spawner.free()
	quit()
