extends SceneTree
## Dev: how long each frame's share of writing the world cache takes on the main thread (WorldCache.Writer.step), for the
## cache of a saved character: Godot --headless --path . --script res://tools/prof_cache_steps.gd -- --seed=7 --tag=c
func _initialize() -> void:
	var seed_value := 7
	var tag := "c"
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seed="):
			seed_value = int(a.substr(7))
		elif a.begins_with("--tag="):
			tag = a.substr(6)
	var path := "user://prof_load_%s%d.dat" % [tag, seed_value]
	SaveGame.read(path)
	var cache := WorldCache.read(WorldCache.path_for(path), seed_value)
	var gen := WorldGenerator.new(seed_value, GameData.load_json("res://data/world_gen.json"), cache)
	print("STEPS cache tables: ", cache.size(), " used: ", gen.cache_used)
	var w := WorldCache.Writer.new(gen, "user://prof_steps.world")
	var worst := 0.0
	var i := 0
	while not w.done:
		var t := Time.get_ticks_usec()
		w.step()
		var ms := (Time.get_ticks_usec() - t) / 1000.0
		if ms > 2.0:
			print("STEPS step %d: %.1f ms" % [i, ms])
		worst = maxf(worst, ms)
		i += 1
		OS.delay_msec(1)
	w.release()
	DirAccess.remove_absolute("user://prof_steps.world")
	print("STEPS worst main-thread step %.1f ms over %d calls" % [worst, i])
	quit()
