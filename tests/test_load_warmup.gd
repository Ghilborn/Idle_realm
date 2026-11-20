extends RefCounted
## Background city layout (roadmap 14.5/14.10 load hitches): a city laid out on a worker thread
## by WorldSites.prefetch is identical to one laid out on the spot.
## Wire in tests/run_tests.gd:
##   _run("load warm-up: a city laid out on a worker thread matches one laid out on the spot", load("res://tests/test_load_warmup.gd").new(_check, _world_cfg, root).threaded_city_matches)
## or just this: Godot --headless --path . --script res://tests/run_tests.gd -- --only="load warm-up"

var _check: Callable
var _cfg: Dictionary
var _root: Node


func _init(check: Callable, world_cfg: Dictionary, root: Node) -> void:
	_check = check
	_cfg = world_cfg
	_root = root


func _ok(cond: bool, msg: String) -> void:
	_check.call(cond, msg)


static func _signature(t: SettlementTown) -> String:
	var parts: Array = [t.town_name, t.origin, t.bounds, t.spawn_cell, t.buildings.size(), t.npc_specs.size(), t.props.size()]
	for b: Dictionary in t.buildings:
		parts.append([b.get("type", ""), b.get("rect", Rect2i()), b.get("door", Vector2i.ZERO)])
	for s: Dictionary in t.npc_specs:
		parts.append([s.get("name", ""), s.get("home", Vector2i.ZERO), s.get("body", [])])
	return str(hash(parts))


func threaded_city_matches() -> void:
	var gen := WorldGenerator.new(7, _cfg)
	var plans := gen.sites.cities_near(Vector2i.ZERO, 4000)
	_ok(not plans.is_empty(), "seed 7 has an extra city to lay out")
	if plans.is_empty():
		return
	var plan: Dictionary = plans[0]
	gen.sites.prefetch(plan)
	var t0 := Time.get_ticks_msec()
	var frames := 0
	while not gen.sites.prefetch_done(plan) and Time.get_ticks_msec() - t0 < 60000:
		OS.delay_msec(20)
		frames += 1
	var ta := Time.get_ticks_usec()
	var threaded := gen.sites.town_for(plan)
	_ok(Time.get_ticks_usec() - ta < 20000, "taking a finished background city costs no layout time (%d us)" % (Time.get_ticks_usec() - ta))
	var gen2 := WorldGenerator.new(7, _cfg)
	var plan2: Dictionary = gen2.sites.cities_near(Vector2i.ZERO, 4000)[0]
	var direct := gen2.sites.town_for(plan2)
	_ok(_signature(threaded) == _signature(direct), "the threaded city equals the one laid out on the spot")
	_ok(threaded.buildings.size() > 20, "the city has its buildings (%d)" % threaded.buildings.size())
	gen.sites.prefetch(plan)  # delivered cities are not started again
	_ok(not gen.sites.prefetch_done(plan), "prefetching a delivered city is a no-op")
