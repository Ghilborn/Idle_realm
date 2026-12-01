extends RefCounted
## Swamp dungeon & Bog Witch boss tests: bog_witch stats/loot/name_height, monochrome SpellFx,
## deterministic void_nova & cursed_mire AoE telegraphs/zones/cleanup, and bog_cave / swamp_grotto
## schema & 3-level dungeon generation.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func all() -> void:
	_test_bog_witch_def_and_fx()
	_test_bog_witch_ranged_and_aoe()
	_test_bog_cave_schema_and_gen()


func _test_bog_witch_def_and_fx() -> void:
	var monsters: Dictionary = Combat.monster_data().get("monsters", {})
	_check(monsters.has("bog_witch"), "data/monsters.json missing bog_witch")
	if not monsters.has("bog_witch"):
		return
	var raw: Dictionary = monsters["bog_witch"]
	var wolf: Dictionary = monsters.get("undead_wolf", {})
	_check(String(raw.get("name", "")) == "Bog Witch", "bog_witch name should be 'Bog Witch', got %s" % [raw.get("name")])
	_check(raw.get("body", []) == ["bog_witch"], "bog_witch body should be ['bog_witch'], got %s" % [raw.get("body")])
	_check(float(raw.get("name_height", 0.0)) >= 240.0, "bog_witch name_height should be >= 240.0, got %s" % [raw.get("name_height")])
	_check(float(raw.get("attack_range", 1.0)) >= 5.0, "bog_witch attack_range should be >= 5.0, got %s" % [raw.get("attack_range")])
	_check(String(raw.get("projectile", "")) == "void_hex_bolt", "bog_witch projectile should be 'void_hex_bolt', got %s" % [raw.get("projectile")])

	# Scaled tougher than Meadow Crypt's Undead Wolf (danger 6 vs danger 3).
	_check(float(raw.get("hp", 0)) > float(wolf.get("hp", 0)), "bog_witch HP should exceed undead_wolf")
	_check(float(raw.get("skill", 0)) > float(wolf.get("skill", 0)), "bog_witch skill should exceed undead_wolf")
	_check(float(raw.get("armor", 0)) >= float(wolf.get("armor", 0)), "bog_witch armor should be >= undead_wolf")
	var bw_dmg: Array = raw.get("damage", [0, 0])
	var wolf_dmg: Array = wolf.get("damage", [0, 0])
	_check(float(bw_dmg[1]) > float(wolf_dmg[1]), "bog_witch max damage should exceed undead_wolf")

	# On-hit curse DoT.
	var dot: Dictionary = raw.get("on_hit_dot", {})
	_check(String(dot.get("kind", "")) == "hex_curse" and is_equal_approx(float(dot.get("dps", 0.0)), 6.0) and is_equal_approx(float(dot.get("seconds", 0.0)), 5.0),
		"bog_witch on_hit_dot should be hex_curse (6.0 dps, 5.0s), got %s" % [dot])

	# Data-driven AoE spells schema: void_nova + cursed_mire.
	var spells: Array = raw.get("aoe_spells", [])
	_check(spells.size() >= 2, "bog_witch should define >= 2 aoe_spells, got %d" % spells.size())
	var by_id := {}
	for sp in spells:
		if sp is Dictionary:
			by_id[String((sp as Dictionary).get("id", ""))] = sp
	_check(by_id.has("void_nova") and by_id.has("cursed_mire"), "bog_witch aoe_spells must include void_nova and cursed_mire, got %s" % [by_id.keys()])
	if by_id.has("void_nova"):
		var nova: Dictionary = by_id["void_nova"]
		_check(String(nova.get("kind", "")) == "nova", "void_nova kind must be 'nova'")
		_check(is_equal_approx(float(nova.get("radius", 0.0)), 4.5), "void_nova radius must be 4.5")
		_check(is_equal_approx(float(nova.get("telegraph", 0.0)), 1.4), "void_nova telegraph must be 1.4")
		_check(is_equal_approx(float(nova.get("cooldown", 0.0)), 7.5), "void_nova cooldown must be 7.5")
		_check(is_equal_approx(float(nova.get("damage_mult", 0.0)), 1.65), "void_nova damage_mult must be 1.65")
		var ndot: Dictionary = nova.get("dot", {})
		_check(String(ndot.get("kind", "")) == "hex_curse" and is_equal_approx(float(ndot.get("dps", 0.0)), 8.0) and is_equal_approx(float(ndot.get("seconds", 0.0)), 5.0),
			"void_nova dot should be hex_curse (8.0 dps, 5.0s), got %s" % [ndot])
	if by_id.has("cursed_mire"):
		var mire: Dictionary = by_id["cursed_mire"]
		_check(String(mire.get("kind", "")) == "mire", "cursed_mire kind must be 'mire'")
		_check(is_equal_approx(float(mire.get("radius", 0.0)), 3.5), "cursed_mire radius must be 3.5")
		_check(is_equal_approx(float(mire.get("telegraph", 0.0)), 1.2), "cursed_mire telegraph must be 1.2")
		_check(is_equal_approx(float(mire.get("duration", 0.0)), 6.0), "cursed_mire duration must be 6.0")
		_check(is_equal_approx(float(mire.get("tick", 0.0)), 0.75), "cursed_mire tick must be 0.75")
		_check(is_equal_approx(float(mire.get("cooldown", 0.0)), 11.0), "cursed_mire cooldown must be 11.0")
		_check(is_equal_approx(float(mire.get("damage_mult", 0.0)), 0.55), "cursed_mire damage_mult must be 0.55")
		var mdot: Dictionary = mire.get("dot", {})
		_check(String(mdot.get("kind", "")) == "hex_curse" and is_equal_approx(float(mdot.get("dps", 0.0)), 6.0) and is_equal_approx(float(mdot.get("seconds", 0.0)), 4.0),
			"cursed_mire dot should be hex_curse (6.0 dps, 4.0s), got %s" % [mdot])

	# Boss loot table validity.
	var loot: Dictionary = raw.get("loot", {})
	var gold: Array = loot.get("gold", [0, 0])
	_check(int(gold[0]) >= 150 and int(gold[1]) > int(gold[0]), "bog_witch loot gold should be rich boss tier, got %s" % [gold])
	var items: Dictionary = loot.get("items", {})
	_check(items.size() >= 6, "bog_witch should have rich boss loot items, got %d" % items.size())
	for item_id: String in items:
		_check(not Inventory.item_def(item_id).is_empty(), "bog_witch loot item '%s' has no item definition" % item_id)

	# Monochrome SpellFx registry & null-parent safety.
	for fx_kind: String in ["void_hex_bolt", "void_telegraph", "void_nova", "cursed_mire"]:
		_check(SpellFx.LIFE.has(fx_kind), "SpellFx.LIFE missing %s" % fx_kind)
	_check("void_telegraph" in SpellFx.LASTING and "cursed_mire" in SpellFx.LASTING,
		"void_telegraph and cursed_mire must be in SpellFx.LASTING")
	_check(SpellFx.spawn(null, "void_nova", Vector2.ZERO, [4.5], Color.WHITE) == null,
		"SpellFx.spawn(null, ...) must return null safely without crashing")


func _test_bog_witch_ranged_and_aoe() -> void:
	var h: Array = runner.call("_spawn_hero", 4242, Vector2i(140, 140), {"combat": 0.0, "explore": 0.0, "gather": 0.0}, [], {}, false)
	var world: WorldMap = h[0]
	var hero: Hero = h[1]
	world.on_hero_moved(hero.cell, 14)
	hero.max_hp = 5000.0
	hero.hp = 5000.0
	hero._hp_regen = 0.0
	hero._rest_hp_regen = 0.0
	hero.skills.values["defense"] = 0.0
	hero.skills.values["parrying"] = 0.0

	var boss_cell := hero.cell + Vector2i(3, 0)
	var boss := Monster.new()
	world.add_child(boss)
	boss.setup(world, "bog_witch", boss_cell, hero, 303, 3)
	boss.is_boss = true
	boss.visible = true
	_check(boss.name_top_y() <= -200.0, "bog_witch name_top_y() should be <= -200.0, got %.1f" % boss.name_top_y())

	# Start active boss battle so Monster._think() engages.
	hero.start_boss_event(boss)
	hero.commence_boss()
	_check(hero.is_boss_battle_with(boss), "hero should be in active boss battle with bog_witch")

	var prev_muted := FloatingText.muted
	FloatingText.muted = false

	# 1. Ranged void_hex_bolt + hex_curse on-hit DoT.
	hero.clear_dot()
	var bolt_hit := false
	for _try in 20:
		boss._attack()
		if hero.has_dot():
			bolt_hit = true
			break
	_check(bolt_hit, "bog_witch ranged _attack() should apply hex_curse on-hit DoT")
	_check(hero._dot_kind == "hex_curse", "bog_witch on-hit DoT kind should be 'hex_curse', got '%s'" % hero._dot_kind)
	var hex_fx := _find_fx(world, "void_hex_bolt")
	_check(hex_fx != null, "bog_witch._attack() should spawn SpellFx 'void_hex_bolt'")
	_free_all_fx(world)

	# 2. Void Nova: telegraph -> detonation -> hits hero inside radius & applies hex_curse DoT.
	hero.clear_dot()
	hero.hp = 5000.0
	hero.cell = boss.cell + Vector2i(3, 0)  # distance 3.0 <= 4.5
	hero.position = world.map_to_local(hero.cell)
	boss._aoe_cd.clear()
	boss._aoe_global_cd = 0.0
	boss.step(0.1)
	_check(boss.is_casting_aoe(), "bog_witch should begin telegraphing void_nova when hero is within radius")
	_check(String((boss._aoe_cast["spell"] as Dictionary).get("id", "")) == "void_nova",
		"first AoE cast at close range should be void_nova")
	var tele_fx := _find_fx(world, "void_telegraph")
	_check(tele_fx != null and tele_fx.z_index == 2, "void_telegraph FX should spawn with z_index == 2")
	# Step through telegraph (1.4s total; 0.1s already elapsed -> step 1.5s in 0.1s increments).
	var hp_before_nova := hero.hp
	for _i in 15:
		boss.step(0.1)
	_check(not boss.is_casting_aoe(), "void_nova telegraph should complete after 1.4s")
	_check(_find_fx(world, "void_nova") != null, "void_nova blast FX should spawn on detonation")
	_check(hero.hp < hp_before_nova, "void_nova should damage hero inside radius (before=%.1f, after=%.1f)" % [hp_before_nova, hero.hp])
	_check(hero.has_dot() and hero._dot_kind == "hex_curse", "void_nova should apply hex_curse DoT inside radius")
	_check(float(boss._aoe_cd.get("void_nova", 0.0)) > 5.0, "void_nova should enter cooldown after detonating")
	_free_all_fx(world)

	# 3. Void Nova: hero steps outside radius during telegraph -> detonation misses cleanly.
	hero.clear_dot()
	hero.hp = 5000.0
	hero.cell = boss.cell + Vector2i(2, 0)
	hero.position = world.map_to_local(hero.cell)
	boss._aoe_cd.clear()
	boss._aoe_global_cd = 0.0
	boss.step(0.1)
	_check(boss.is_casting_aoe() and String((boss._aoe_cast["spell"] as Dictionary).get("id", "")) == "void_nova",
		"bog_witch should start void_nova telegraph before dodge test")
	# Move hero outside radius (7.0 > 4.5) before detonation!
	hero.cell = boss.cell + Vector2i(7, 0)
	hero.position = world.map_to_local(hero.cell)
	var hp_outside := hero.hp
	for _i in 15:
		boss.step(0.1)
	_check(not boss.is_casting_aoe(), "void_nova telegraph should finish even if hero dodges out")
	_check(is_equal_approx(hero.hp, hp_outside), "void_nova should miss hero outside radius (before=%.1f, after=%.1f)" % [hp_outside, hero.hp])
	_check(not hero.has_dot(), "void_nova should not apply DoT to hero outside radius")
	_free_all_fx(world)

	# 4. Cursed Mire: telegraph -> spawns lingering hazard zone -> ticks damage + DoT -> misses outside -> expires cleanly.
	hero.clear_dot()
	hero.hp = 5000.0
	hero.cell = boss.cell + Vector2i(4, 0)
	hero.position = world.map_to_local(hero.cell)
	boss._aoe_cd = {"void_nova": 7.5}
	boss._aoe_global_cd = 0.0
	boss.step(0.1)
	_check(boss.is_casting_aoe() and String((boss._aoe_cast["spell"] as Dictionary).get("id", "")) == "cursed_mire",
		"bog_witch should telegraph cursed_mire when void_nova is on cooldown")
	var mire_center: Vector2i = boss._aoe_cast["center_cell"]
	_check(mire_center == hero.cell, "cursed_mire telegraph should center on hero.cell")
	# Step past 1.2s telegraph to spawn the lingering mire zone.
	var hp_before_mire := hero.hp
	for _i in 13:
		boss.step(0.1)
	_check(boss.active_aoe_zones().size() == 1, "cursed_mire should spawn 1 active ground hazard zone (got %d)" % boss.active_aoe_zones().size())
	var mire_fx := _find_fx(world, "cursed_mire")
	_check(mire_fx != null and mire_fx.z_index == 2, "cursed_mire FX should spawn with z_index == 2")
	_check(hero.hp < hp_before_mire and hero.has_dot() and hero._dot_kind == "hex_curse",
		"cursed_mire eruption should damage hero inside radius and apply hex_curse DoT")
	# Hold hero inside mire for ~1.6s (2 more ticks at 0.75s cadence) while preventing another nova/attack.
	boss._aoe_cd = {"void_nova": 30.0, "cursed_mire": 30.0}
	boss._attack_left = 30.0
	var hp_mid_mire := hero.hp
	for _i in 16:
		boss.step(0.1)
	_check(hero.hp < hp_mid_mire, "cursed_mire should keep ticking damage while hero stands inside (mid=%.1f, now=%.1f)" % [hp_mid_mire, hero.hp])
	# Step hero outside mire radius (6.0 > 3.5) and verify no mire ticks hit while letting duration expire.
	hero.cell = mire_center + Vector2i(6, 0)
	hero.position = world.map_to_local(hero.cell)
	var hp_safe_mire := hero.hp
	for _i in 50:
		boss._aoe_cd = {"void_nova": 30.0, "cursed_mire": 30.0}
		boss._attack_left = 30.0
		boss.step(0.1)
	_check(is_equal_approx(hero.hp, hp_safe_mire), "cursed_mire should not damage hero outside its radius")
	_check(boss.active_aoe_zones().is_empty(), "cursed_mire zone should expire cleanly after 6.0s duration")
	_free_all_fx(world)

	# 5. Cleanup on boss death: active mire zone + FX cleaned up immediately.
	hero.cell = boss.cell + Vector2i(3, 0)
	hero.position = world.map_to_local(hero.cell)
	boss._aoe_cd = {"void_nova": 30.0}
	boss._aoe_global_cd = 0.0
	for _i in 15:
		boss.step(0.1)
	_check(boss.active_aoe_zones().size() == 1, "expected active cursed_mire zone before death cleanup test")
	var live_mire_fx: SpellFx = boss.active_aoe_zones()[0].get("fx") if not boss.active_aoe_zones().is_empty() else null
	boss.take_hit(hero, 999999)
	_check(not boss.is_alive(), "bog_witch should be dead after lethal hit")
	_check(boss.active_aoe_zones().is_empty() and not boss.is_casting_aoe(),
		"dying bog_witch must clear all active AoE casts and hazard zones")
	if live_mire_fx != null and is_instance_valid(live_mire_fx):
		_check(live_mire_fx.is_queued_for_deletion(), "cursed_mire FX node should be queued for deletion on boss death")

	FloatingText.muted = prev_muted
	boss.free()
	world.free()


func _test_bog_cave_schema_and_gen() -> void:
	var dtypes: Dictionary = Dungeons.data().get("types", {})
	_check(dtypes.has("bog_cave"), "data/dungeons.json missing 'bog_cave' type")
	var ptypes: Dictionary = Pois.data().get("types", {})
	_check(ptypes.has("swamp_grotto"), "data/pois.json missing 'swamp_grotto' type")
	if not dtypes.has("bog_cave") or not ptypes.has("swamp_grotto"):
		return

	var spec: Dictionary = dtypes["bog_cave"]
	_check(String(spec.get("style", "")) == "swamp_cave", "bog_cave style should be 'swamp_cave', got %s" % [spec.get("style")])
	_check(bool(spec.get("mineable", true)) == false, "bog_cave mineable should be false")
	_check(String(spec.get("boss", "")) == "bog_witch", "bog_cave boss should be 'bog_witch', got %s" % [spec.get("boss")])
	var lvl_range: Array = spec.get("levels", [0, 0])
	_check(int(lvl_range[0]) == 3 and int(lvl_range[1]) == 3, "bog_cave levels should be [3, 3], got %s" % [lvl_range])
	_check(int(spec.get("danger", 0)) >= 5, "bog_cave danger should be >= 5, got %s" % [spec.get("danger")])

	var pspec: Dictionary = ptypes["swamp_grotto"]
	_check(String(pspec.get("dungeon", "")) == "bog_cave", "swamp_grotto dungeon should be 'bog_cave', got %s" % [pspec.get("dungeon")])
	var pbiomes: Dictionary = pspec.get("biomes", {})
	_check(pbiomes.has("swamp") and float(pbiomes["swamp"]) > 0.0, "swamp_grotto should spawn in swamp biome, got %s" % [pbiomes])

	# Locate a generated swamp_grotto POI across deterministic seeds and validate all 3 levels.
	var gen: WorldGenerator = null
	var grotto: Dictionary = {}
	for seed_val: int in [1618, 4242, 7, 99, 2024]:
		var g: WorldGenerator = runner.call("_gen", seed_val)
		for p: Dictionary in g.pois.pois_in_rect(Rect2i(-2400, -2400, 4800, 4800)):
			if String(p.get("type", "")) == "swamp_grotto":
				gen = g
				grotto = p
				break
		if not grotto.is_empty():
			break
	_check(not grotto.is_empty(), "expected at least one swamp_grotto POI in generated worlds")
	if grotto.is_empty():
		return

	var d: Dictionary = grotto.get("dungeon", {})
	_check(String(d.get("type", "")) == "bog_cave", "swamp_grotto dungeon instance type should be 'bog_cave'")
	_check(int(d.get("levels", 0)) == 3, "swamp_grotto dungeon should have 3 levels (got %s)" % [d.get("levels")])
	_check(gen.is_walkable(d["entrance"]), "swamp_grotto entrance %s must be walkable" % [d["entrance"]])

	# The cave mouth is 4x4 cells (twice the old 2x2), blocks, and its door cell (the threshold) is walkable.
	var gk: Dictionary = grotto.get("swamp_grotto_kit", {})
	_check(not gk.is_empty(), "swamp_grotto should carry a swamp_grotto_kit")
	if not gk.is_empty():
		var er: Rect2i = gk["entrance"]["rect"]
		_check(er.size == Vector2i(4, 4), "swamp_grotto entrance footprint should be 4x4 (got %s)" % [er.size])
		var ctr: Vector2i = grotto["center"]
		_check(er.end.y == ctr.y and er.has_point(Vector2i(ctr.x, ctr.y - 1)), "mouth sits right behind the threshold")
		_check(not gen.is_walkable(Vector2i(ctr.x, ctr.y - 1)), "mouth footprint should block")
		_check(gen.is_walkable(ctr), "swamp_grotto door cell %s must be walkable" % [ctr])
		for pr: Dictionary in gk.get("props", []):
			_check(not er.has_point(pr["cell"]), "grotto prop %s must stay off the mound" % [pr["kind"]])

	for lvl in range(1, 4):
		var lay := gen.dungeons.level(grotto["id"], lvl)
		_check(not lay.is_empty(), "bog_cave level %d layout missing" % lvl)
		if lay.is_empty():
			continue
		var up: Vector2i = lay["up"]
		_check(gen.is_walkable(up), "bog_cave level %d up stairs must be walkable" % lvl)
		var rooms: Array = lay["rooms"]
		_check(rooms.size() >= 4, "bog_cave level %d should have multiple rooms (got %d)" % [lvl, rooms.size()])
		_check(lay.has("down") == (lvl < 3), "bog_cave level %d down-stairs presence mismatch" % lvl)
		var goal: Vector2i = lay["down"] if lvl < 3 else (lay["boss_room"] as Rect2i).get_center()
		_check(not GridPathfinder.find_path(gen, up, goal, 90).is_empty() or up == goal,
			"bog_cave level %d must connect up stairs %s to %s" % [lvl, up, goal])
		for ri in rooms.size():
			var rc: Vector2i = (rooms[ri] as Rect2i).get_center()
			_check(not GridPathfinder.find_path(gen, up, rc, 90).is_empty() or up == rc,
				"bog_cave level %d room %d center %s must be reachable from up stairs" % [lvl, ri, rc])
		if lvl == 3:
			var boss_r: Rect2i = lay["boss_room"]
			_check(boss_r != Rect2i() and boss_r.get_area() > 0, "bog_cave floor 3 must have a boss_room")
			_check((lay["chests"] as Array).any(func(c: Dictionary) -> bool: return bool(c.get("boss", false))),
				"bog_cave floor 3 must include a boss chest")
			# Verify MonsterSpawner produces a bog_witch boss slot on floor 3.
			var world: WorldMap = runner.call("_make_world", gen)
			var spawner := MonsterSpawner.new()
			world.add_child(spawner)
			spawner.world = world
			var boss_chunk := world.cell_to_chunk(boss_r.get_center())
			var found_boss := false
			for s: Dictionary in spawner.slots_for_chunk(boss_chunk):
				if bool(s.get("boss", false)) and String(s.get("kind", "")) == "bog_witch":
					found_boss = true
					break
			_check(found_boss, "bog_cave floor 3 MonsterSpawner must emit a 'bog_witch' boss slot")
			spawner.free()
			world.free()


func _find_fx(world: WorldMap, fx_kind: String) -> SpellFx:
	for ch in world.get_children():
		if ch is SpellFx and not ch.is_queued_for_deletion() and (ch as SpellFx)._kind == fx_kind:
			return ch as SpellFx
	return null


func _free_all_fx(world: WorldMap) -> void:
	for ch in world.get_children():
		if ch is SpellFx:
			ch.free()
