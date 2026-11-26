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


## A dungeon outside the wall, the hero inside it: the trip to the entrance (a portal) goes by a gate, not
## straight at the wall (seen: a hero stuck in a pocket of the wall, a long way-round search every step).
func dungeon_from_inside() -> void:
	for s in [2, 7]:
		var h: Array = runner.call("_spawn_hero", s, Vector2i.ZERO, {}, [], {}, true)
		var world: WorldMap = h[0]
		var hero: Hero = h[1]
		hero.skills.values["magery"] = 0.0
		var town := world.generator.town
		var dungeons := world.generator.dungeons
		var best := {}
		for p: Dictionary in world.generator.pois.pois_in_rect(Rect2i(town.wall_rect.get_center() - Vector2i(400, 400), Vector2i(800, 800))):
			var d: Dictionary = p.get("dungeon", {})
			if not d.is_empty() and not town.inside_walls(d["entrance"]) and (best.is_empty() or Vector2(d["entrance"] - town.spawn_cell).length() < Vector2(best["dungeon"]["entrance"] - town.spawn_cell).length()):
				best = p
		if best.is_empty():
			world.free()
			continue
		var first := dungeons.level(best["id"], 1)
		hero.teleport(town.spawn_cell)
		var why: Array[String] = ["test"]
		var plan := hero.brain._plan(Brain.Act.ENTER, first["up"], first["up"], 1.0, "Test dungeon", why, 0.0, "")
		hero._start(plan)
		var t := 0.0
		var allowed := 120.0 + 6.0 * Vector2(best["dungeon"]["entrance"] - hero.cell).length() / hero.move_speed_tiles
		var t0 := Time.get_ticks_msec()
		while t < allowed and not hero.in_dungeon():
			hero.step(0.1)
			t += 0.1
			if hero.plan.is_empty():
				hero._start(plan)
		_check(hero.in_dungeon(), "seed %d: from the city to %s at %s: stuck at %s after %.0f s" % [s, best["name"], best["dungeon"]["entrance"], hero.cell, t])
		_check(Time.get_ticks_msec() - t0 < 60000, "seed %d: the trip took %d ms to simulate" % [s, Time.get_ticks_msec() - t0])
		world.free()
