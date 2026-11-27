extends RefCounted
## A far goal with a mountain range behind the nearest gate (seed 2: the west gate looks like the way to a
## goal far to the south-west, but leads into a pocket): the hero must not walk out of the gate, back in and
## out again for ever; it takes the coarse route (out by the south gate) and arrives. Registered in tests/run_tests.gd.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func far_goal_past_dead_end_gate() -> void:
	var h: Array = runner.call("_spawn_hero", 7, Vector2i.ZERO, {}, [], {}, true)
	var world: WorldMap = h[0]
	var hero: Hero = h[1]
	hero.skills.values["magery"] = 0.0
	var dest := hero.nearest_walkable(Vector2i(-226, 248), 32)
	var why: Array[String] = ["test"]
	var t := 0.0
	var reached := false
	while t < 1500.0:
		if hero.plan.is_empty() or hero.plan.get("dest", dest) != dest:
			hero._start(hero.brain._plan(Brain.Act.EXPLORE, dest, dest, 1.0, "Far trip", why, 0.0, ""))
		hero.step(0.5)
		world.on_hero_moved(hero.cell, hero.reveal_radius())
		t += 0.5
		if Vector2(hero.cell - dest).length() <= 3.0:
			reached = true
			break
	_check(reached, "seed 2: far goal %s not reached after %.0f s (at %s)" % [dest, t, hero.cell])
	world.free()
