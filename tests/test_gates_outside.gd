extends RefCounted
## Walled town: a hero outside the wall going to another spot outside it (the wall between) gets
## there, however the gates and lakes lie (the hero may need a while to find out that the way round is
## shut, then goes through the city by its gates). Registered in tests/run_tests.gd.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func outside_to_outside() -> void:
	for s in [3, 17, 41]:
		var h: Array = runner.call("_spawn_hero", s, Vector2i.ZERO, {}, [], {}, true)
		var world: WorldMap = h[0]
		var hero: Hero = h[1]
		hero.skills.values["magery"] = 0.0
		var town := world.generator.town
		var wr := town.wall_rect
		var c := wr.get_center()
		var r := wr.size.x / 2 + 6
		var spots: Array[Vector2i] = []
		for d: Vector2i in [Vector2i(0, 1), Vector2i(0, -1), Vector2i(-1, 0), Vector2i(1, 0)]:
			var p: Vector2i = hero.nearest_walkable(c + d * r, 3)
			if not town.inside_walls(p) and world.is_walkable(p):
				spots.append(p)
		for i in spots.size():
			var a := spots[i]
			var b := spots[(i + 2) % spots.size()]  # the opposite side
			hero.teleport(a)
			var t := 0.0
			var reached := false
			var why: Array[String] = ["test"]
			var allowed := 60.0 + 6.0 * Vector2(a - b).length() / hero.move_speed_tiles
			hero._start(hero.brain._plan(Brain.Act.EXPLORE, b, b, 1.0, "Test trip", why, 0.0, ""))
			while t < allowed:
				hero.step(0.1)
				t += 0.1
				if Vector2(hero.cell - b).length() <= 2.0:
					reached = true
					break
				if hero.plan.is_empty() or hero.plan.get("dest", b) != b:
					hero._start(hero.brain._plan(Brain.Act.EXPLORE, b, b, 1.0, "Test trip", why, 0.0, ""))
			_check(reached, "seed %d: outside %s -> outside %s: stuck at %s after %.0f s" % [s, a, b, hero.cell, t])
		world.free()
