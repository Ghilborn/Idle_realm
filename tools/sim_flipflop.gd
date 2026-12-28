extends SceneTree
## Hunts for a hero flip-flopping between two tasks: runs a hero headless under one order and
## reports every A -> B -> A -> B run of plan changes where each plan lasted under --short seconds.
##   Godot --headless --path . --script res://tools/sim_flipflop.gd -- --order=combat:dungeons --hours=1.5 --seed=7
## --order: free | combat:kill|dungeons|pois | scouting:roam|towns|dungeons|mines|pois | career:<name>
## Extra: --layout=9 (the towns of the world rebuild), --start=wild (out in the country), --gather-own, --gold=N, --class=fighter|archer|mage...  Env SIMLOG=1 (plans, log lines), SIMSLOW=1 (steps over 60 ms, by part).

func _init() -> void:
	var hours := 1.5
	var seed_value := 7
	var klass := "fighter"
	var order := "free"
	var gold := 300
	var gather_own := false
	var task := ""
	var short := 25.0
	var horse_breed := ""
	var start := ""
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--hours="):
			hours = float(a.trim_prefix("--hours="))
		elif a.begins_with("--seed="):
			seed_value = int(a.trim_prefix("--seed="))
		elif a.begins_with("--class="):
			klass = a.trim_prefix("--class=")
		elif a.begins_with("--order="):
			order = a.trim_prefix("--order=")
		elif a.begins_with("--gold="):
			gold = int(a.trim_prefix("--gold="))
		elif a.begins_with("--short="):
			short = float(a.trim_prefix("--short="))
		elif a.begins_with("--start="):
			start = a.trim_prefix("--start=")
		elif a.begins_with("--horse="):
			horse_breed = a.trim_prefix("--horse=")
		elif a == "--gather-own":
			gather_own = true
		elif a.begins_with("--layout="):
			BuildingShape.set_layout_version(int(a.trim_prefix("--layout=")))
		elif a.begins_with("--task="):
			task = a.trim_prefix("--task=")
	var world_cfg := GameData.load_json("res://data/world_gen.json")
	var hero_cfg := GameData.load_json("res://data/hero.json")
	var def := Archetypes.get_def(klass)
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
	world.defer_draws = true  # as main.gd: far chunks fill in a little a frame, fringes are made on worker threads
	GroundBlend.threaded = true
	world.on_hero_moved(hero.cell, hero.reveal_radius())
	hero.cell_changed.connect(func(c: Vector2i) -> void: world.on_hero_moved(c, hero.reveal_radius()))
	hero.life.autonomy = true
	# The order.
	var d := {"focus": "", "combat": "", "scouting": {}, "career": "", "gather_own": gather_own, "career_task": task}
	if order != "free":
		var f := order.get_slice(":", 0)
		var s := order.get_slice(":", 1)
		d["focus"] = f
		if f == "scouting":
			d["scouting"] = {s: true}
		else:
			d[f] = s
	hero.set_orders(d)
	if horse_breed != "":
		hero.buy_horse(horse_breed)
	if start == "wild":
		# Out in the country, 80-400 tiles from the city in a seeded direction (stuck hunts: not only town starts).
		var srng := RandomNumberGenerator.new()
		srng.seed = seed_value * 7919 + 13
		for _try in 40:
			var a := srng.randf() * TAU
			var r := srng.randf_range(80.0, 400.0)
			var c := hero.nearest_walkable(gen.town.spawn_cell + Vector2i(roundi(cos(a) * r), roundi(sin(a) * r)), 12)
			if c.x != 99999 and gen.is_walkable(c) and not gen.town.contains(c):
				hero.teleport(c)
				break
		print("Start %s" % [hero.cell])
	# Every adventure-log line, so the harness can spot an event repeating in a loop.
	hero.adventure_log.entry_added.connect(func(e: Dictionary) -> void:
		if OS.has_environment("SIMLOG"):
			print("EVENT %.1fs %s" % [hero.clock, String(e["text"])]))
	# A few places known (as a hero would after a little scouting), so every order has something.
	var area := Rect2i(gen.town.spawn_cell - Vector2i(500, 500), Vector2i(1000, 1000))
	for p: Dictionary in gen.pois.pois_in_rect(area):
		if hero.rng().randf() < 0.5:
			hero.discover_poi(p)
	print("Order %s, class %s, seed %d, %.1f h" % [order, klass, seed_value, hours])
	# Watch the plans.
	var history: Array = []  # [clock, key, label, reasons]
	hero.plan_changed.connect(func(p: Dictionary) -> void:
		var act := int(p.get("act", -1))
		var key := "%s|%s" % [Brain.ACT_NAMES[act] if act >= 0 else "?", String(p.get("label", ""))]
		history.append([hero.clock, key, String(p.get("label", "")), ", ".join(p.get("reasons", []))])
		if OS.has_environment("SIMLOG"):
			print("PLAN %.1fs %s cell %s dest %s act %s why %s" % [hero.clock, key, hero.cell, p.get("dest"), hero.activity, ", ".join(p.get("reasons", []))])
		if OS.has_environment("SIMWHY") and act in [Brain.Act.FLEE, Brain.Act.REST, Brain.Act.HEAL]:
			var near: Array[String] = []
			for m in spawner.monsters_near(hero.cell, 24.0):
				near.append("%s d%d %s home%d" % [m.kind, Monster._chebyshev(m.cell, hero.cell), ["idle", "chase", "fight", "ret"][int(m.mode)] if int(m.mode) < 4 else str(m.mode), Monster._chebyshev(m.cell, m.home)])
			print("WHY %.0fs %s hp%d%% safe %s: %s" % [hero.clock, key, roundi(hero.health_fraction() * 100), hero.world().generator.is_safe(hero.cell), ", ".join(near)]))
	var dt := 0.5
	var spent := {}
	while hero.clock < hours * 3600.0:
		var trace := OS.has_environment("SIMMEM") and hero.clock > 81.0
		if trace: printerr("STEP hero ", hero.clock, " ", hero.cell, " act ", hero.plan.get("act"), " state ", hero.state)
		var t_all := Time.get_ticks_usec()
		hero.world().generator.interiors.follow(hero.world().generator, hero.cell, String(hero.life.phase()["name"]) == "Night", 24)  # (interiors as streamed in the game, 14.4)
		var t_h := Time.get_ticks_usec()
		hero.step(dt)
		var t_s := Time.get_ticks_usec()
		if trace: printerr("STEP spawner")
		spawner._process(dt)
		world._process(dt)
		gen.sites.prefetch_near(hero.cell)
		gen.roads.prelink_step(hero.cell)
		var t_m := Time.get_ticks_usec()
		if trace: printerr("STEP monsters")
		for n in world.get_children():
			if n is Monster and not n.is_queued_for_deletion():  # (the engine never gets to free them inside this loop)
				(n as Monster).step(dt)
		var t_n := Time.get_ticks_usec()
		for npc in npcs:
			npc.step(dt)
		if OS.has_environment("SIMSLOW") and Time.get_ticks_usec() - t_all > 60000:  # (a slow step: which part)
			print("SLOW %.1fs %d ms: interiors %d, hero %d, spawner %d, monsters %d, npcs %d; cell %s" % [hero.clock, (Time.get_ticks_usec() - t_all) / 1000, (t_h - t_all) / 1000, (t_s - t_h) / 1000, (t_m - t_s) / 1000, (t_n - t_m) / 1000, (Time.get_ticks_usec() - t_n) / 1000, hero.cell])
		var act := int(hero.plan.get("act", -1))
		var nm := String(Brain.ACT_NAMES[act]) if act >= 0 else "(deciding)"
		spent[nm] = float(spent.get(nm, 0.0)) + dt
		if OS.has_environment("SIMLOG") and fmod(hero.clock, 30.0) < dt:
			# Where the hero is and a progress signature (gold, bag, skills, kills): the
			# harness flags long stretches with no progress in one spot or in a tight loop.
			print("POS %.1fs %d %d %s|%s prog %d/%d/%d/%d act %s" % [hero.clock, hero.cell.x, hero.cell.y, nm, String(hero.plan.get("label", "")),
				hero.gold + hero.bank_gold, hero.bag.count(), roundi(hero.skills.total() * 10.0),
				int(hero.stats.get("monsters_killed", 0)), hero.activity])
		if OS.has_environment("SIMMEM") and hero.clock > 55.0 and fmod(hero.clock, 1.0) < dt:
			print("MEM t=%.0f mem=%.0fMB plan=%s nodes=%d hist=%d" % [hero.clock, OS.get_static_memory_usage() / 1048576.0, str(hero.plan.get("label", "")) + " cell " + str(hero.cell) + " dun " + str(hero.in_dungeon()), world.get_child_count(), history.size()])
	# Flip-flops: A B A B with each stretch short.
	var pairs := {}
	for i in range(3, history.size()):
		var a: Array = history[i - 3]
		var b: Array = history[i - 2]
		var c: Array = history[i - 1]
		var e: Array = history[i]
		if a[1] == c[1] and b[1] == e[1] and a[1] != b[1] and float(e[0]) - float(a[0]) < short * 3.0:
			var k := "%s  <->  %s" % [a[1], b[1]]
			if not pairs.has(k):
				pairs[k] = {"n": 0, "at": float(a[0]), "why_a": a[3], "why_b": b[3]}
			pairs[k]["n"] = int(pairs[k]["n"]) + 1
	print("Plan changes: %d (%.1f per minute)" % [history.size(), history.size() / maxf(1.0, hours * 60.0)])
	if pairs.is_empty():
		print("FLIPFLOPS: none")
	else:
		var ks := pairs.keys()
		ks.sort_custom(func(x: String, y: String) -> bool: return int(pairs[x]["n"]) > int(pairs[y]["n"]))
		for k: String in ks:
			var pr: Dictionary = pairs[k]
			print("FLIPFLOP x%d  %s   (first at %.1f min)\n    A why: %s\n    B why: %s" % [int(pr["n"]), k, float(pr["at"]) / 60.0, pr["why_a"], pr["why_b"]])
	var keys := spent.keys()
	keys.sort_custom(func(x: String, y: String) -> bool: return float(spent[x]) > float(spent[y]))
	var line: Array[String] = []
	for k: String in keys.slice(0, 8):
		line.append("%s %d%%" % [k, roundi(100.0 * float(spent[k]) / (hours * 3600.0))])
	print("Time: " + ", ".join(line))
	print("Stats: kills %d, deaths %d, dungeons %d, deepest %d, gold %d, mule %s" % [int(hero.stats.get("monsters_killed", 0)), int(hero.stats.get("deaths", 0)),
		int(hero.stats.get("dungeons_entered", 0)), int(hero.stats.get("deepest_level", 0)), hero.gold + hero.bank_gold, hero.has_mule()])
	GroundBlend.finish_jobs()
	gen.roads.stop_prelink()
	world.free()
	spawner.free()
	quit()
