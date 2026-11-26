extends RefCounted
## Cost of streaming new ground (roadmap: no multi-second freezes far from the city):
## the ground-fringe tables warm up a step at a time, and Waystones.near looks at no more grid points than it must.
## Registered in tests/run_tests.gd.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func blend_prewarms_stepwise() -> void:
	var cfg := GameData.load_json("res://data/world_gen.json")
	var gen := WorldGenerator.new(7, cfg)
	var world := WorldMap.new()
	world.setup(gen, cfg)  # (builds the TileSet and resets GroundBlend)
	var steps := 0
	var slowest := 0
	while steps < 40:
		var t0 := Time.get_ticks_usec()
		var done := GroundBlend.prewarm_step()
		slowest = maxi(slowest, Time.get_ticks_usec() - t0)
		steps += 1
		if done:
			break
	_check(steps > 2 and steps < 40, "the fringe tables warm up over a few frames (%d steps)" % steps)
	_check(GroundBlend.prewarm_step(), "and stay done")
	# A fringe made afterwards equals one made cold (same pixels).
	var at := GroundBlend.tile_for(GroundBlend.ROAD, 0b00000011)
	GroundBlend.flush()
	var warm_img := GroundBlend.picture_at(at).get_data()
	world.free()
	world = WorldMap.new()
	world.setup(gen, cfg)
	var at2 := GroundBlend.tile_for(GroundBlend.ROAD, 0b00000011)
	GroundBlend.flush()
	_check(GroundBlend.picture_at(at2).get_data() == warm_img, "a fringe looks the same warmed or cold")
	world.free()


func waystones_near_is_complete() -> void:
	var cfg := GameData.load_json("res://data/world_gen.json")
	var gen := WorldGenerator.new(7, cfg)
	var ws := gen.waystones
	for cell: Vector2i in [Vector2i(-136, -8), Vector2i(300, 110), Vector2i(-219, 111), Vector2i(111, -331)]:
		var fast := ws.near(cell, 90.0)
		var slow: Array[Dictionary] = []
		for gy in range(-4, 5):
			for gx in range(-4, 5):
				var w := ws.at_grid(Vector2i(gx, gy))
				if not w.is_empty() and Vector2(w["center"] - cell).length() <= 90.0:
					slow.append(w)
		_check(fast.size() == slow.size(), "waystones near %s: %d found, %d by brute force" % [cell, fast.size(), slow.size()])
