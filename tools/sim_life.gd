extends SceneTree
## Headless trace of a hero living their own life: where does the time go, what do they
## wish for, who do they befriend, how do they feel?
##   Godot --headless --path . --script res://tools/sim_life.gd -- --hours=3 --seed=7 --class=fighter --quiet

func _init() -> void:
	var hours := 3.0
	var seed_value := 7
	var klass := ""
	var quiet := false
	var gold := 0
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--hours="):
			hours = float(a.trim_prefix("--hours="))
		elif a.begins_with("--layout="):
			BuildingShape.set_layout_version(int(a.trim_prefix("--layout=")))
		elif a.begins_with("--seed="):
			seed_value = int(a.trim_prefix("--seed="))
		elif a.begins_with("--class="):
			klass = a.trim_prefix("--class=")
		elif a.begins_with("--gold="):
			gold = int(a.trim_prefix("--gold="))
		elif a == "--quiet":
			quiet = true
	var world_cfg := GameData.load_json("res://data/world_gen.json")
	var hero_cfg := GameData.load_json("res://data/hero.json")
	var def := Archetypes.get_def(klass) if klass != "" else {}
	hero_cfg = Archetypes.hero_config(hero_cfg, def)
	var gen := WorldGenerator.new(seed_value, world_cfg)
	var world := WorldMap.new()
	world.setup(gen, world_cfg)
	root.add_child(world)
	world.reveal_rect(gen.town.clearing)
	var hero := Hero.new()
	world.add_child(hero)
	hero.setup(world, gen.town.spawn_cell, hero_cfg, seed_value)
	Archetypes.apply(hero, def)
	hero.life.aspiration = ""
	hero.life.adopt_priorities()
	hero.gold = gold
	var npcs: Array[Npc] = []
	for i in gen.town.npc_specs.size():
		var npc := Npc.new()
		world.add_child(npc)
		npc.setup(world, gen.town.npc_specs[i], seed_value + 101 * (i + 1))
		npcs.append(npc)
	var spawner := MonsterSpawner.new()
	root.add_child(spawner)
	spawner.setup(world, hero)
	hero.spawner = spawner
	world.on_hero_moved(hero.cell, hero.reveal_radius())
	hero.cell_changed.connect(func(c: Vector2i) -> void: world.on_hero_moved(c, hero.reveal_radius()))
	hero.life.autonomy = true
	for k in ["explore", "gather", "mining", "lumberjacking", "fishing", "combat", "craft", "smithing", "woodworking", "tailoring", "scribing", "build"]:
		hero.life.interests[k] = true
	hero.life.apply()
	print("Hero %s, dream: %s. Traits: %s" % [hero.hero_name, hero.life.aspiration, ", ".join(hero.personality.traits.map(func(t: Dictionary) -> String: return String(t["name"])))])
	if not quiet:
		hero.adventure_log.entry_added.connect(func(e: Dictionary) -> void:
			print("  [%5.2f h] %s: %s" % [hero.clock / 3600.0, e["event"], e["text"]]))
	var spent := {}
	var mood_sum := 0.0
	var mood_n := 0
	var dt := 0.5
	var next_report := 1800.0
	var in_town := [0.0, 0.0]  # seconds in the home city: all, on the way
	var was := hero.position
	while hero.clock < hours * 3600.0:
		hero.step(dt)
		spawner._process(dt)
		for n in world.get_children():
			if n is Monster:
				(n as Monster).step(dt)
		for npc in npcs:
			npc.step(dt)
		if gen.town.contains(hero.cell):
			in_town[0] += dt
			in_town[1] += dt * float(hero.position.distance_to(was) > 0.5)
		was = hero.position
		var act := int(hero.plan.get("act", -1))
		var name := String(Brain.ACT_NAMES[act]) if act >= 0 else "(deciding)"
		spent[name] = float(spent.get(name, 0.0)) + dt
		mood_sum += hero.life.mood()
		mood_n += 1
		if hero.clock >= next_report:
			next_report += 1800.0
			var needs := []
			for k: String in Life.NEED_KEYS:
				needs.append("%s %.2f" % [k, float(hero.life.needs[k])])
			print("  == %.1f h (%s): mood %s %.2f | %s | wishes: %s | gold %d" % [hero.clock / 3600.0, hero.life.phase()["name"], hero.life.mood_word(), hero.life.mood(),
				", ".join(needs), "; ".join(hero.life.wants.map(func(w: Dictionary) -> String: return String(w["text"]))), hero.gold + hero.bank_gold])
	print("")
	print("Time spent over %.1f h (average mood %.2f):" % [hours, mood_sum / maxf(1.0, mood_n)])
	var keys := spent.keys()
	keys.sort_custom(func(a: String, b: String) -> bool: return float(spent[a]) > float(spent[b]))
	for k: String in keys:
		print("  %-16s %5.1f%%" % [k, 100.0 * float(spent[k]) / (hours * 3600.0)])
	print("In the home city %.1f%% of the time, on the way there %.1f%%." % [100.0 * in_town[0] / (hours * 3600.0), 100.0 * in_town[1] / (hours * 3600.0)])
	print("Wishes fulfilled: %d. Friends: %d (%s). House: %s. Kills %d, deaths %d, quests done %d." % [int(hero.stats.get("wishes_fulfilled", 0)), hero.life.friend_count(),
		", ".join(hero.life.friends.keys().map(func(n: String) -> String: return "%s %d" % [n, int(hero.life.friendship(n))])),
		(hero.house.kind_name() + " comfort %.1f" % hero.house.comfort()) if hero.house != null else "none",
		int(hero.stats.get("monsters_killed", 0)), int(hero.stats.get("deaths", 0)), int(hero.stats.get("quests_done", 0))])
	world.free()
	spawner.free()
	quit()
