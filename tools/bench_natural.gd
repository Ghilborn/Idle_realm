extends SceneTree
## natural_tile cost: Godot --headless --path . --script res://tools/bench_natural.gd -- --biome-scale=2|3 [--seed=7]
func _init() -> void:
	var seed_value := 7
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seed="): seed_value = int(a.trim_prefix("--seed="))
		elif a.begins_with("--biome-scale="): WorldGenerator.biome_scale = int(a.trim_prefix("--biome-scale="))
	var g := WorldGenerator.new(seed_value, GameData.load_json("res://data/world_gen.json"))
	var cells: Array[Vector2i] = []
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	for i in 200000:
		cells.append(Vector2i(rng.randi_range(-4000, 4000), rng.randi_range(-4000, 4000)))
	for pass_i in 3:
		var t0 := Time.get_ticks_usec()
		for c in cells:
			g.natural_tile(c)
		print("scale %d pass %d: %.2f us per natural_tile" % [WorldGenerator.biome_scale, pass_i, float(Time.get_ticks_usec() - t0) / cells.size()])
	quit()
