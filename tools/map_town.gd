extends SceneTree
## ASCII map of a town's shape: Godot --headless --path . --script res://tools/map_town.gd -- --seed=7
func _init() -> void:
	var seed_value := 7
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seed="): seed_value = int(a.trim_prefix("--seed="))
	var g := WorldGenerator.new(seed_value, GameData.load_json("res://data/world_gen.json"), GameData.load_json("res://data/town.json"))
	var t := g.town
	for y in range(-105, 106, 3):
		var line := ""
		for x in range(-105, 106, 2):
			var c := Vector2i(x, y)
			var tile := g.tile_at(c)
			var ch := "."
			if tile == WorldGenerator.Tile.TREE: ch = "T"
			elif tile == WorldGenerator.Tile.WATER: ch = "~"
			elif tile == WorldGenerator.Tile.BUILDING: ch = "B"
			elif tile == WorldGenerator.Tile.ROAD: ch = "="
			elif tile == WorldGenerator.Tile.SAND: ch = ":"
			elif t.contains(c): ch = "." if t.feather(c) >= 1.0 else ","
			else: ch = " "
			line += ch
		print(line)
	quit()
