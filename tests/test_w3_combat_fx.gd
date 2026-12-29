extends RefCounted
## Headless unit tests for CombatFx (task S5-22): data loading, all 8 reusable spell kinds,
## weapon trails, material hit sparks, fall dust, LightGrid allocation and zero-leak cleanup,
## max-3 full-size effect cap, visual shake/hit-stop toggles, and shift().

var _t: SceneTree


func _init(runner: SceneTree) -> void:
	_t = runner


func cases() -> Array:
	return [
		["world3d: CombatFx - spells3d.json lists 7 reusable kinds, fireball and 6 hit materials", _cfg_loads],
		["world3d: CombatFx - fire bolt spawns light, flies, flares on impact and removes light", _bolt_lifecycle_and_lights],
		["world3d: CombatFx - all 7 reusable spell kinds run full lifecycle with zero leaked lights", _all_seven_kinds_lifecycle],
		["world3d: CombatFx - weapon trail, 6 hit spark materials and fall dust spawn and expire cleanly", _melee_blows_and_materials],
		["world3d: CombatFx - at most 3 full-size combat effects run at once", _max_three_full_size],
		["world3d: CombatFx - shift, shake toggle and hit-stop work cleanly", _shift_shake_and_clear],
	]


func _cfg_loads() -> void:
	CombatFx.reload_cfg()
	var data := CombatFx.cfg()
	_t.call("_check", not data.is_empty(), "spells3d.json did not load")
	var kinds: Dictionary = data.get("kinds", {})
	for k: String in ["bolt", "burst", "ground_ring", "beam", "shield", "rain", "heal"]:
		_t.call("_check", kinds.has(k), "missing reusable kind %s" % k)
	_t.call("_check", not kinds.has("summon"), "summon should be removed per owner decision")
	var mats: Dictionary = data.get("materials", {})
	for m: String in ["metal", "stone", "wood", "flesh", "bone", "magic"]:
		_t.call("_check", mats.has(m), "missing hit material %s" % m)
	var fb := CombatFx.spec_for("fireball")
	_t.call("_check", String(fb.get("kind", "")) == "bolt" and bool(fb.get("is_fire", false)), "fireball spec wrong: %s" % [fb])


func _bolt_lifecycle_and_lights() -> void:
	var grid := LightGrid.new()
	var fx := CombatFx.new()
	fx.setup_standalone(grid, func(_p: Vector2) -> float: return 0.0, 42)

	var from := Vector3(1.0, 1.05, 2.0)
	var to := Vector3(7.0, 1.05, 2.0)
	var e := fx.spawn_spell("fireball", from, to)
	_t.call("_check", e.full_size and e.light_id >= 0, "bolt did not acquire full size and light")
	_t.call("_check", grid.lamps().size() == 1, "expected 1 light in grid, got %d" % grid.lamps().size())

	fx.step(e.fly_time * 0.5)
	_t.call("_check", not e.impacted and e.pos.x > from.x + 1.5 and e.pos.x < to.x, "bolt did not fly cleanly: %s" % e.pos)
	var mid_lamp: Dictionary = grid.lamps()[0]
	_t.call("_check", (mid_lamp.at as Vector2).distance_to(Vector2(e.pos.x, e.pos.z)) < 0.05, "light did not track bolt")

	fx.step(e.fly_time * 0.6)
	_t.call("_check", e.impacted, "bolt should have impacted")
	_t.call("_check", not e.impact_ground_mark, "fire bolt explosion should not leave ground effect")
	_t.call("_check", e.light_id >= 0 and grid.lamps().size() == 1, "impact flare light should still be glowing right after hit")

	for _i in 30:
		fx.step(0.1)
	_t.call("_check", fx.active_count() == 0, "effect did not expire: %d left" % fx.active_count())
	_t.call("_check", fx.active_light_count() == 0 and grid.lamps().is_empty(), "leaked lights after bolt ended: %d" % grid.lamps().size())

	fx.free()
	grid.free()


func _all_seven_kinds_lifecycle() -> void:
	var grid := LightGrid.new()
	var fx := CombatFx.new()
	fx.setup_standalone(grid, func(_p: Vector2) -> float: return 0.0, 17)

	var samples := [
		["fireball", "bolt"],
		["flamestroke", "burst"],
		["frost_nova", "ground_ring"],
		["lightning_bolt", "beam"],
		["mage_armour", "shield"],
		["meteor_rain", "rain"],
		["heal", "heal"],
	]
	for pair: Array in samples:
		var sid: String = pair[0]
		var expected_kind: String = pair[1]
		var opts := {"life": 1.6} if sid == "mage_armour" else {}
		var e := fx.spawn_spell(sid, Vector3(0.0, 1.05, 0.0), Vector3(4.0, 1.05, 1.5), opts)
		_t.call("_check", e.kind == expected_kind, "spell %s resolved to %s (want %s)" % [sid, e.kind, expected_kind])
		_t.call("_check", e.light_id >= 0 and grid.lamps().size() == 1, "spell %s did not spawn LightGrid lamp" % sid)
		fx.step(0.25)
		_t.call("_check", fx.active_count() == 1, "spell %s vanished too early" % sid)
		for _step in 32:
			fx.step(0.1)
		_t.call("_check", fx.active_count() == 0, "spell %s did not expire cleanly" % sid)
		_t.call("_check", grid.lamps().is_empty(), "spell %s leaked a LightGrid light!" % sid)

	# Verify persistent Mage Armour stays on Hero for its full 60s duration and tracks follow_fn!
	var hero_state := {"pos": Vector3(1.0, 0.0, 2.0)}
	var sh := fx.spawn_spell("mage_armour", hero_state.pos, hero_state.pos, {"follow_fn": func() -> Vector3: return hero_state.pos})
	_t.call("_check", sh.life >= 59.0, "mage_armour should persist for full duration, got %.1fs" % sh.life)
	hero_state.pos = Vector3(5.5, 0.0, -2.0)
	fx.step(0.5)
	_t.call("_check", sh.pos.distance_to(hero_state.pos) < 0.01 and fx.active_count() == 1, "mage_armour did not follow hero")
	fx.clear_effects()
	_t.call("_check", grid.lamps().is_empty(), "mage_armour clear leaked light")

	fx.free()
	grid.free()


func _melee_blows_and_materials() -> void:
	var grid := LightGrid.new()
	var fx := CombatFx.new()
	fx.setup_standalone(grid, func(_p: Vector2) -> float: return 0.0, 23)

	var slash := fx.spawn_weapon_trail(Vector3(1.0, 1.05, 1.0), 0.7)
	_t.call("_check", slash.kind == "weapon_trail" and slash.light_id >= 0, "weapon trail did not spawn with glint light")

	for mat: String in ["metal", "stone", "wood", "flesh", "bone", "magic"]:
		var hs := fx.spawn_hit_sparks(Vector3(2.0, 1.0, 1.0), Vector3(-1.0, 0.2, 0.0), mat)
		_t.call("_check", hs.kind == "hit_sparks" and hs.material_id == mat, "hit sparks material wrong: %s" % hs.material_id)

	var dust := fx.spawn_fall_dust(Vector3(3.0, 0.0, 2.0), 1.1)
	_t.call("_check", dust.kind == "fall_dust" and dust.light_id == -1, "fall dust should not waste a LightGrid slot")

	for _i in 20:
		fx.step(0.1)
	_t.call("_check", fx.active_count() == 0, "melee effects did not expire: %d left" % fx.active_count())
	_t.call("_check", grid.lamps().is_empty(), "melee effects leaked LightGrid lights: %d" % grid.lamps().size())

	fx.free()
	grid.free()


func _max_three_full_size() -> void:
	var grid := LightGrid.new()
	var fx := CombatFx.new()
	fx.setup_standalone(grid, func(_p: Vector2) -> float: return 0.0, 99)

	var e1 := fx.spawn_spell("flamestroke", Vector3(0, 1, 0), Vector3(3, 1, 0))
	var e2 := fx.spawn_spell("frost_nova", Vector3(0, 1, 1), Vector3(3, 1, 1))
	var e3 := fx.spawn_spell("meteor_rain", Vector3(0, 1, 2), Vector3(3, 1, 2))
	var e4 := fx.spawn_spell("fireball", Vector3(0, 1, 3), Vector3(8, 1, 3))

	_t.call("_check", e1.full_size and e2.full_size and e3.full_size, "first 3 effects must be full-size")
	_t.call("_check", not e4.full_size and e4.scale < 0.9, "4th concurrent effect must spawn compact, got scale %.2f" % e4.scale)
	_t.call("_check", fx.full_size_count() == 3, "expected 3 full-size effects, got %d" % fx.full_size_count())

	fx.clear_effects()
	_t.call("_check", grid.lamps().is_empty(), "clear_effects left lights in LightGrid")
	fx.free()
	grid.free()


func _shift_shake_and_clear() -> void:
	var grid := LightGrid.new()
	var fx := CombatFx.new()
	fx.setup_standalone(grid, func(_p: Vector2) -> float: return 0.0, 7)
	var e := fx.spawn_spell("lightning_bolt", Vector3(2, 1, 3), Vector3(6, 1, 3))
	fx.shift(Vector3(-10.0, 0.0, 5.0))
	_t.call("_check", is_equal_approx(e.from.x, -8.0) and is_equal_approx(e.to.z, 8.0), "shift did not move endpoints")

	fx.trigger_shake(0.2, 0.16)
	fx.step(0.03)
	_t.call("_check", fx.shake_offset().length() > 0.001, "shake should produce offset when enabled")
	fx.screen_shake_enabled = false
	_t.call("_check", fx.shake_offset() == Vector2.ZERO, "shake must return zero when disabled")

	fx.trigger_hit_stop(0.08)
	_t.call("_check", fx.visual_time_scale() < 0.5, "hit-stop should slow visual time scale")
	fx.step(0.1)
	_t.call("_check", is_equal_approx(fx.visual_time_scale(), 1.0), "hit-stop should recover cleanly")

	fx.clear_effects()
	_t.call("_check", fx.active_count() == 0 and grid.lamps().is_empty(), "clear_effects did not clean up")
	fx.free()
	grid.free()
