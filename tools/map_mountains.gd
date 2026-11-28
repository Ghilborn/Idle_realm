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
	var png := ""
	var px := 24
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--png="): png = a.trim_prefix("--png=")
		elif a.begins_with("--px="): px = int(a.trim_prefix("--px="))
		elif a.begins_with("--biome-scale="): WorldGenerator.biome_scale = int(a.trim_prefix("--biome-scale="))
	if png != "":
		_picture(seed_value, size, px, png)
		return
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


## --png=path [--size=12000 --px=24]: the biomes (muted) with the mountains over them (grey, peaks lighter), the home city
## in red, a 1,600-tile scale bar bottom left.
func _picture(seed_value: int, size: int, px: int, out: String) -> void:
	var g := WorldGenerator.new(seed_value, GameData.load_json("res://data/world_gen.json"))
	var n := size / px
	var img := Image.create(n, n, false, Image.FORMAT_RGB8)
	var cols := [Color("86a85c"), Color("4d7078"), Color("d2bf86")]
	var rock := 0
	for y in n:
		for x in n:
			var c := Vector2i(x * px - size / 2, y * px - size / 2)
			var col: Color = cols[g.biome_at(c)]
			var z := g.mountains.zone(c)
			if z >= 1:
				col = col.darkened(0.25)
			if g.mountains.is_rock(c):
				col = Color("5a5a5e") if z < 3 else Color("8a8a90")
				rock += 1
			img.set_pixel(x, y, col)
	for dy in range(-3, 4):
		for dx in range(-3, 4):
			img.set_pixel(n / 2 + dx, n / 2 + dy, Color("e02020"))
	for x in range(20, 20 + 1600 / px):
		for t in 4:
			img.set_pixel(x, n - 24 + t, Color.BLACK)
	var path := ProjectSettings.globalize_path(out) if out.begins_with("res://") else out
	DirAccess.make_dir_recursive_absolute(path.get_base_dir())
	img.save_png(path)
	print("Mountains over biomes, seed %d, %d tiles (1 px = %d): mountain share %.1f%% -> %s" % [seed_value, size, px, 100.0 * rock / (n * n), path])
	quit()
