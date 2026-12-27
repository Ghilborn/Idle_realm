extends SceneTree
## Headless trace of a mining hero: where does the ore go?
##   Godot --headless --path . --script res://tools/sim_miner.gd -- --hours=2 --seed=7

func _init() -> void:
	var hours := 2.0
	var seed_value := 7
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--hours="):
			hours = float(a.trim_prefix("--hours="))
		elif a.begins_with("--layout="):
			BuildingShape.set_layout_version(int(a.trim_prefix("--layout=")))
		elif a.begins_with("--seed="):
			seed_value = int(a.trim_prefix("--seed="))
	var world_cfg := GameData.load_json("res://data/world_gen.json")
	var hero_cfg := GameData.load_json("res://data/hero.json")
	var gen := WorldGenerator.new(seed_value, world_cfg)
	var world := WorldMap.new()
	world.setup(gen, world_cfg)
	root.add_child(world)
	world.reveal_rect(gen.town.clearing)
	var hero := Hero.new()
	world.add_child(hero)
	hero.setup(world, gen.town.spawn_cell, hero_cfg, seed_value)
	hero.bag.add("pickaxe")
	hero.skills.values["mining"] = 50.0
	var pr := {"gather": 80.0, "mining": 100.0, "lumberjacking": 0.0, "craft": 30.0, "combat": 10.0, "explore": 20.0}
	for k in pr:
		hero.priorities[k] = pr[k]
	var spawner := MonsterSpawner.new()
	root.add_child(spawner)
	spawner.setup(world, hero)
	hero.spawner = spawner
	world.on_hero_moved(hero.cell, hero.reveal_radius())
	hero.cell_changed.connect(func(c: Vector2i) -> void: world.on_hero_moved(c, hero.reveal_radius()))
	hero.adventure_log.entry_added.connect(func(e: Dictionary) -> void:
		print("  [%5.2f h] %s: %s" % [hero.clock / 3600.0, e["event"], e["text"]]))
	var last_act := ""
	var dt := 0.5
	var next_report := 600.0
	while hero.clock < hours * 3600.0:
		hero.world().generator.interiors.follow(hero.world().generator, hero.cell, String(hero.life.phase()["name"]) == "Night", 24)  # (interiors as streamed in the game, 14.4)
		hero.step(dt)
		spawner._process(dt)
		for n in world.get_children():
			if n is Monster:
				(n as Monster).step(dt)
		if hero.activity != last_act:
			last_act = hero.activity
			print("  [%5.2f h] activity: %s  at %s town=%s" % [hero.clock / 3600.0, last_act, hero.cell, gen.town.contains(hero.cell)])
		if hero.clock >= next_report:
			next_report += 600.0
			print("  == %d min: bag %s | bank %s | gold %d+%d" % [roundi(hero.clock / 60.0), hero.bag.items, hero.bank.items, hero.gold, hero.bank_gold])
	world.free()
	spawner.free()
	quit()
