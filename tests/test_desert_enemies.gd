extends RefCounted
## Desert enemies: biome roster & weights, skeleton preserved, quests cleaned,
## Dune Walker body_variants, Ophidian Slinger/Shaman ranged engagement, and
## Giant Scorpion/Ophidian Shaman venom DoT ticking on Hero. Registered in tests/run_tests.gd.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func all() -> void:
	_test_roster_and_quests()
	_test_body_variants()
	_test_ranged_engagement()
	_test_venom_dot()


func _test_roster_and_quests() -> void:
	var mdata := Combat.monster_data()
	var desert: Dictionary = (mdata.get("biomes", {}) as Dictionary).get("desert", {})
	var expected := {
		"giant_scorpion": 3,
		"dune_walker": 3,
		"ophidian_warrior": 2,
		"ophidian_pixellab": 2,
		"ophidian_slinger": 2,
		"ophidian_shaman": 1,
	}
	# (ophidian_pixellab has no kill quest yet: the quest checks keep to the other five)
	var quest_kinds: Array = expected.keys().filter(func(k: String) -> bool: return k != "ophidian_pixellab")
	_check(desert.size() == expected.size(), "biomes.desert should have %d enemies, got %s" % [expected.size(), desert])
	for k: String in expected:
		_check(int(desert.get(k, -1)) == int(expected[k]), "biomes.desert[%s] should be %d, got %s" % [k, expected[k], desert.get(k)])
	var monsters: Dictionary = mdata.get("monsters", {})
	for k: String in expected:
		_check(monsters.has(k), "monsters.json missing %s" % k)
	_check(monsters.has("skeleton"), "skeleton must remain defined in monsters.json")
	_check(not monsters.has("dune_reaver"), "dune_reaver must be removed from monsters.json")
	_check(not monsters.has("sand_witch"), "sand_witch must be removed from monsters.json")
	_check(Combat.is_animal("giant_scorpion"), "giant_scorpion should have animal=true")
	_check(int((monsters["ophidian_slinger"] as Dictionary).get("attack_range", 1)) == 5, "ophidian_slinger attack_range == 5")
	_check(int((monsters["ophidian_shaman"] as Dictionary).get("attack_range", 1)) == 5, "ophidian_shaman attack_range == 5")

	# Quests: no stale dune_reaver or sand_witch in quests.json or Quests.KILL_KINDS.
	var qdata := Quests.data()
	var q_kills: Array = qdata.get("kill_kinds", [])
	_check(not q_kills.has("dune_reaver") and not q_kills.has("sand_witch"), "data/quests.json kill_kinds must not contain stale desert enemies")
	for k: String in quest_kinds:
		_check(q_kills.has(k), "data/quests.json kill_kinds should include %s" % k)
	var flat_kills: Array = []
	for tier in Quests.KILL_KINDS:
		for mk in tier:
			flat_kills.append(mk)
	_check(not flat_kills.has("dune_reaver") and not flat_kills.has("sand_witch"), "Quests.KILL_KINDS must not contain stale desert enemies")
	for k: String in quest_kinds:
		_check(flat_kills.has(k), "Quests.KILL_KINDS should include %s" % k)


func _test_body_variants() -> void:
	var h: Array = runner.call("_spawn_hero", 4242, Vector2i(140, 140), {}, [], {}, false)
	var world: WorldMap = h[0]
	var hero: Hero = h[1]
	var seen := {}
	var allowed := ["dune_walker_nomad", "dune_walker_stalker", "dune_walker_raider"]
	for seed_i in range(1, 40):
		var m := Monster.new()
		world.add_child(m)
		m.setup(world, "dune_walker", hero.cell + Vector2i(2, 0), hero, seed_i)
		_check(m.body_layers.size() == 1 and allowed.has(m.body_layers[0]), "dune_walker body_layers unexpected: %s" % [m.body_layers])
		seen[m.body_layers[0]] = true
		m.free()
	_check(seen.size() == 3, "dune_walker should spawn all 3 variants across seeds (got %s)" % [seen.keys()])
	# Determinism: same seed gives same variant.
	var m1 := Monster.new()
	var m2 := Monster.new()
	world.add_child(m1)
	world.add_child(m2)
	m1.setup(world, "dune_walker", hero.cell + Vector2i(2, 0), hero, 12345)
	m2.setup(world, "dune_walker", hero.cell + Vector2i(2, 0), hero, 12345)
	_check(m1.body_layers == m2.body_layers, "dune_walker body_variants must be deterministic for the same seed")
	m1.free()
	m2.free()
	world.free()


func _test_ranged_engagement() -> void:
	var h: Array = runner.call("_spawn_hero", 4242, Vector2i(140, 140), {"combat": 0.0, "explore": 0.0, "gather": 0.0}, [], {}, false)
	var world: WorldMap = h[0]
	var hero: Hero = h[1]
	# Ensure hero is outside safe zone and visible area covers nearby cells.
	world.on_hero_moved(hero.cell, 12)
	for kind: String in ["ophidian_slinger", "ophidian_shaman"]:
		# Place at Chebyshev distance 4 (within attack_range 5, beyond melee 1).
		var pos := hero.cell + Vector2i(4, 0)
		var m := Monster.new()
		world.add_child(m)
		m.setup(world, kind, pos, hero, 77)
		m.visible = true
		m.mode = Monster.Mode.CHASE
		m._think(0.1)
		_check(m.mode == Monster.Mode.FIGHT, "%s at dist 4 should enter Mode.FIGHT (got %s)" % [kind, m.mode])
		_check(m.cell == pos, "%s should fight from range without closing to melee" % kind)
		# Place at Chebyshev distance 7 (within aggro 8, beyond attack_range 5) -> CHASE.
		m.cell = hero.cell + Vector2i(7, 0)
		m.mode = Monster.Mode.CHASE
		m._think(0.1)
		_check(m.mode == Monster.Mode.CHASE, "%s at dist 7 (> attack_range 5) should CHASE (got %s)" % [kind, m.mode])
		m.free()
	world.free()


func _test_venom_dot() -> void:
	var h: Array = runner.call("_spawn_hero", 4242, Vector2i(140, 140), {"combat": 0.0, "explore": 0.0, "gather": 0.0}, [], {}, false)
	var world: WorldMap = h[0]
	var hero: Hero = h[1]
	hero.max_hp = 200.0
	hero.hp = 200.0
	hero._hp_regen = 0.0
	hero._rest_hp_regen = 0.0

	# Direct apply_dot ticks down over 4 seconds and expires cleanly.
	hero.apply_dot(2.0, 4.0, "venom")
	_check(hero.has_dot(), "hero should have active venom DoT after apply_dot")
	var hp_before := hero.hp
	for _i in 45:
		hero._tick_dot(0.1)
	_check(hero.hp < hp_before - 5.0, "venom DoT should deal damage over 4s (before=%.1f, after=%.1f)" % [hp_before, hero.hp])
	_check(not hero.has_dot(), "venom DoT should expire cleanly after duration")

	# Monster on_hit_dot from giant_scorpion and ophidian_shaman applies venom DoT on hit.
	hero.skills.values["defense"] = 0.0
	for kind: String in ["giant_scorpion", "ophidian_shaman"]:
		hero.clear_dot()
		hero.hp = 200.0
		var m := Monster.new()
		world.add_child(m)
		m.setup(world, kind, hero.cell + Vector2i(1, 0), hero, 99)
		var applied := false
		for _try in 20:
			m._attack()
			if hero.has_dot():
				applied = true
				break
		_check(applied, "%s attacks should apply venom DoT to hero" % kind)
		var dot_hp := hero.hp
		for _t in 12:
			hero._tick_dot(0.1)
		_check(hero.hp < dot_hp, "%s venom DoT should tick damage on hero (before=%.1f, after=%.1f)" % [kind, dot_hp, hero.hp])
		m.free()

	# Resurrect/clear_dot cleans up active DoTs.
	hero.apply_dot(2.0, 4.0, "venom")
	hero._resurrect()
	_check(not hero.has_dot(), "resurrect should clear active DoTs on hero")
	world.free()
