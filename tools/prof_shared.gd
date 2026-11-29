extends SceneTree
## Dev: how much a world cache saves a test: cold world + first look, write the cache, then again from it.
func _initialize() -> void:
	var cfg := GameData.load_json("res://data/world_gen.json")
	var path := "user://prof_shared.world"
	for pass_i in 2:
		var t := Time.get_ticks_msec()
		var cache := WorldCache.read(path, 4242)
		var t_read := Time.get_ticks_msec() - t
		var gen := WorldGenerator.new(4242, cfg, cache)
		var t_new := Time.get_ticks_msec() - t
		for y in range(-40, 40):
			for x in range(-40, 40):
				gen.tile_at(Vector2i(x, y))
		print("PROFSH pass %d cache=%s read %d ms, new %d ms, +tiles total %d ms" % [pass_i, not cache.is_empty(), t_read, t_new, Time.get_ticks_msec() - t])
		if pass_i == 0:
			t = Time.get_ticks_msec()
			var w := WorldCache.Writer.new(gen, path)
			while not w.step():
				OS.delay_msec(1)
			w.release()
			print("PROFSH write %d ms, %d bytes" % [Time.get_ticks_msec() - t, FileAccess.get_file_as_bytes(path).size()])
	quit()
