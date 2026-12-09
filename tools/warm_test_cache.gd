extends SceneTree
## Dev (tools/check.ps1 runs it): makes the worlds of the given seeds the long way and puts them in the test world
## cache (env IDLEREALM_TEST_CACHE), so that the tests, which share worlds through WorldCache.shared, start from them.
## A seed whose cache file is already there and valid is skipped.
##   IDLEREALM_TEST_CACHE=dir Godot --headless --path . --script res://tools/warm_test_cache.gd -- --seeds=4242,7
func _initialize() -> void:
	var seeds: Array = [4242]
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seeds="):
			seeds = Array(a.substr(8).split(",")).map(func(s: String) -> int: return int(s))
	if WorldCache.test_dir == "":
		printerr("ERROR: IDLEREALM_TEST_CACHE is not set")
		quit(1)
		return
	var cfg := GameData.load_json("res://data/world_gen.json")
	for s: int in seeds:
		var t := Time.get_ticks_msec()
		var data := WorldCache.read(WorldCache.test_file(s), s)
		if not data.is_empty():
			print("seed %d is warm already" % s)  # (the cache is kept between runs: only new data or world scripts re-make it)
			continue
		var gen := WorldGenerator.new(s, cfg, data)
		var at := gen.town.spawn_cell
		for y in range(-40, 40):
			for x in range(-40, 40):
				gen.tile_at(at + Vector2i(x, y))
		var guard := 0
		while not gen.roads.warm_step(at, 60000) and guard < 100000:
			guard += 1
		WorldCache.save_shared(gen)
		print("warmed seed %d in %d ms" % [s, Time.get_ticks_msec() - t])
	ThreadJobs.finish_all()
	quit()
