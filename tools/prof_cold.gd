extends SceneTree
## Dev: what a cold far region costs. Godot --headless --path . --script res://tools/prof_cold.gd -- --seed=2
func _initialize() -> void:
	var cfg := GameData.load_json("res://data/world_gen.json")
	var gen := WorldGenerator.new(2, cfg)
	var dest := Vector2i(-979, -727)
	var t0 := Time.get_ticks_msec()
	var r := gen.pois.region_of(dest)
	var n := 0
	var reach := 4
	for dy in range(-reach, reach + 1):
		for dx in range(-reach, reach + 1):
			var rr := r + Vector2i(dx, dy)
			var guard := 0
			while not gen.pois.village_ready(rr) and guard < 100000:
				OS.delay_msec(1)
				guard += 1
			n += 1
	print("COLD villages ready (reach 4, %d regions): %d ms" % [n, Time.get_ticks_msec() - t0])
	t0 = Time.get_ticks_msec()
	gen.roads.warm_around(dest, 0)
	print("COLD roads ring0 after villages: %d ms" % [Time.get_ticks_msec() - t0])
	t0 = Time.get_ticks_msec()
	gen.roads.warm_around(dest, 1)
	print("COLD roads ring1 more: %d ms" % [Time.get_ticks_msec() - t0])
	gen.pois.finish_village_job()
	quit()
