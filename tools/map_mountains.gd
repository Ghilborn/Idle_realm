extends SceneTree
## ASCII overview of the mountains: Godot --headless --path . --script res://tools/map_mountains.gd -- --seed=7 --size=1400 --step=14
func _init() -> void:
	var seed_value := 7
	var size := 1400
	var step := 14
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seed="): seed_value = int(a.trim_prefix("--seed="))
		elif a.begins_with("--size="): size = int(a.trim_prefix("--size="))
		elif a.begins_with("--step="): step = int(a.trim_prefix("--step="))
	var m := Mountains.new(seed_value, GameData.load_json("res://data/world_gen.json").get("mountains", {}))
	var rock := 0
	var total := 0
	for y in range(-size / 2, size / 2, step):
		var line := ""
		for x in range(-size / 2, size / 2, step):
			var c := Vector2i(x, y)
			total += 1
			var z := m.zone(c)
			if m.is_rock(c):
				rock += 1
			line += "H" if absi(x) < step and absi(y) < step else (" " if z == 0 else ("." if z == 1 else ("#" if z == 2 else "A")))
		print(line)
	print("mountain share: %.1f%% of %d x %d tiles (each char = %d tiles)" % [100.0 * rock / total, size, size, step])
	quit()
