extends SceneTree
## Headless soak test for housing: lets a hero with the Build slider up play on their own
## for a few game hours and reports when the deed, the house and upgrades arrive.
##   Godot --headless --path . --script res://tools/sim_house.gd -- --hours=4 --seed=7 [--gold=3000]

func _init() -> void:
	var hours := 4.0
	var seed_value := 7
	var start_gold := 0
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--hours="):
			hours = float(a.trim_prefix("--hours="))
		elif a.begins_with("--seed="):
			seed_value = int(a.trim_prefix("--seed="))
		elif a.begins_with("--gold="):
			start_gold = int(a.trim_prefix("--gold="))  # (start with this much gold in the bank: a quick way to the house)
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
	hero.bank_gold = start_gold
	for k in {"build": 80.0, "gather": 70.0, "craft": 20.0, "combat": 20.0, "explore": 30.0}:
		hero.priorities[k] = {"build": 80.0, "gather": 70.0, "craft": 20.0, "combat": 20.0, "explore": 30.0}[k]
	var spawner := MonsterSpawner.new()
	root.add_child(spawner)
	spawner.setup(world, hero)
	hero.spawner = spawner
	world.on_hero_moved(hero.cell, hero.reveal_radius())
	hero.cell_changed.connect(func(c: Vector2i) -> void: world.on_hero_moved(c, hero.reveal_radius()))
	hero.adventure_log.entry_added.connect(func(e: Dictionary) -> void:
		if String(e["event"]) in ["deed", "deed_crafted", "station_built", "house_built", "house_upgraded", "home", "death", "plot_bought"]:
			print("  [%5.1f h] %s" % [hero.clock / 3600.0, e["text"]]))
	print("Hero %s: %s" % [hero.hero_name, ", ".join(hero.personality.traits.map(func(t: Dictionary) -> String: return t["name"]))])
	var dt := 0.5
	var t0 := Time.get_ticks_msec()
	var next_report := 3600.0
	while hero.clock < hours * 3600.0:
		hero.world().generator.interiors.follow(hero.world().generator, hero.cell, String(hero.life.phase()["name"]) == "Night", 24)  # (interiors as streamed in the game, 14.4)
		hero.step(dt)
		spawner._process(dt)
		for n in world.get_children():
			if n is Monster:
				(n as Monster).step(dt)
		if hero.clock >= next_report:
			next_report += 3600.0
			print("  %d h: gold %d+%d, carpentry %.1f, house %s, acts %s" % [roundi(hero.clock / 3600.0), hero.gold, hero.bank_gold,
				hero.skills.value("carpentry"), hero.house.kind_name() if hero.house != null else "none", hero.activity])
	print("Done in %.1f s real time. House: %s%s. Stats: %s" % [(Time.get_ticks_msec() - t0) / 1000.0,
		hero.house.title(hero.hero_name) if hero.house != null else "none",
		(" on city plot %d" % int(hero.city_plot["sid"])) if not hero.city_plot.is_empty() else "", str(hero.stats)])
	world.free()
	spawner.free()
	quit()
