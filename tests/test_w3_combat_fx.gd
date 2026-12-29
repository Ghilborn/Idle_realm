extends RefCounted
## Headless unit tests for CombatFx (task S5-22): data loading, fire bolt lifecycle,
## LightGrid allocation and cleanup, max-3 full-size effect cap, and deterministic seeds.

var _t: SceneTree


func _init(runner: SceneTree) -> void:
	_t = runner


func cases() -> Array:
	return [
		["world3d: spells3d.json lists 8 reusable kinds and fireball", _cfg_loads],
		["world3d: fire bolt spawns light, flies, flares on impact and removes light", _bolt_lifecycle_and_lights],
		["world3d: at most 3 full-size combat effects run at once", _max_three_full_size],
		["world3d: CombatFx shift moves active bolt and clears lights cleanly", _shift_and_clear],
	]


func _cfg_loads() -> void:
	CombatFx.reload_cfg()
	var data := CombatFx.cfg()
	_t.call("_check", not data.is_empty(), "spells3d.json did not load")
	var kinds: Dictionary = data.get("kinds", {})
	for k: String in ["bolt", "burst", "ground_ring", "beam", "shield", "rain", "summon", "heal"]:
		_t.call("_check", kinds.has(k), "missing reusable kind %s" % k)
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

	# Step partway through flight: position advances toward target and light follows.
	fx.step(e.fly_time * 0.5)
	_t.call("_check", not e.impacted and e.pos.x > from.x + 1.5 and e.pos.x < to.x, "bolt did not fly cleanly: %s" % e.pos)
	var mid_lamp: Dictionary = grid.lamps()[0]
	_t.call("_check", (mid_lamp.at as Vector2).distance_to(Vector2(e.pos.x, e.pos.z)) < 0.05, "light did not track bolt")

	# Step past impact: bolt impacts with no ground explosion mark, light flares briefly then is removed cleanly.
	fx.step(e.fly_time * 0.6)
	_t.call("_check", e.impacted, "bolt should have impacted")
	_t.call("_check", not e.impact_ground_mark, "fire bolt explosion should not leave ground effect")
	_t.call("_check", e.light_id >= 0 and grid.lamps().size() == 1, "impact flare light should still be glowing right after hit")

	# Step past total life: effect finishes and LightGrid has ZERO leaked lights.
	for _i in 30:
		fx.step(0.1)
	_t.call("_check", fx.active_count() == 0, "effect did not expire: %d left" % fx.active_count())
	_t.call("_check", fx.active_light_count() == 0 and grid.lamps().is_empty(), "leaked lights after bolt ended: %d" % grid.lamps().size())

	fx.free()
	grid.free()


func _max_three_full_size() -> void:
	var grid := LightGrid.new()
	var fx := CombatFx.new()
	fx.setup_standalone(grid, func(_p: Vector2) -> float: return 0.0, 99)

	var e1 := fx.spawn_spell("fireball", Vector3(0, 1, 0), Vector3(8, 1, 0))
	var e2 := fx.spawn_spell("fireball", Vector3(0, 1, 1), Vector3(8, 1, 1))
	var e3 := fx.spawn_spell("fireball", Vector3(0, 1, 2), Vector3(8, 1, 2))
	var e4 := fx.spawn_spell("fireball", Vector3(0, 1, 3), Vector3(8, 1, 3))

	_t.call("_check", e1.full_size and e2.full_size and e3.full_size, "first 3 effects must be full-size")
	_t.call("_check", not e4.full_size and e4.scale < 0.9, "4th concurrent effect must spawn compact, got scale %.2f" % e4.scale)
	_t.call("_check", fx.full_size_count() == 3, "expected 3 full-size effects, got %d" % fx.full_size_count())

	fx.clear_effects()
	_t.call("_check", grid.lamps().is_empty(), "clear_effects left lights in LightGrid")
	fx.free()
	grid.free()


func _shift_and_clear() -> void:
	var grid := LightGrid.new()
	var fx := CombatFx.new()
	fx.setup_standalone(grid, func(_p: Vector2) -> float: return 0.0, 7)
	var e := fx.spawn_spell("fireball", Vector3(2, 1, 3), Vector3(6, 1, 3))
	fx.shift(Vector3(-10.0, 0.0, 5.0))
	_t.call("_check", is_equal_approx(e.from.x, -8.0) and is_equal_approx(e.to.z, 8.0), "shift did not move endpoints")
	fx.clear_effects()
	_t.call("_check", fx.active_count() == 0 and grid.lamps().is_empty(), "clear_effects did not clean up")
	fx.free()
	grid.free()
