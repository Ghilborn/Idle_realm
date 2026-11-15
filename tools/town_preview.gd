extends SceneTree
## Writes a top-down picture of the home town layout (one pixel block per tile) for
## checking the town generator:  Godot --headless --path . --script res://tools/town_preview.gd -- --seed=7 --out=C:/tmp/town.png

func _init() -> void:
	var seed_value := 7
	var out := "user://town_preview.png"
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seed="):
			seed_value = int(a.trim_prefix("--seed="))
		elif a.begins_with("--out="):
			out = a.trim_prefix("--out=")
	var gen := WorldGenerator.new(seed_value, GameData.load_json("res://data/world_gen.json"), GameData.load_json("res://data/town.json"))
	var area := gen.town.clearing.grow(6)
	var scale := 6
	var img := Image.create(area.size.x * scale, area.size.y * scale, false, Image.FORMAT_RGB8)
	var colors := {
		WorldGenerator.Tile.GRASS: Color("4f7a3a"), WorldGenerator.Tile.TALL_GRASS: Color("6a9a3a"),
		WorldGenerator.Tile.SAND: Color("b59a5a"), WorldGenerator.Tile.WATER: Color("2a5a9a"),
		WorldGenerator.Tile.TREE: Color("2a4a24"), WorldGenerator.Tile.ROCK: Color("777777"),
		WorldGenerator.Tile.ROAD: Color("a08a6a"), WorldGenerator.Tile.BUILDING: Color("8a3a2a"),
	}
	for y in area.size.y:
		for x in area.size.x:
			var cell := area.position + Vector2i(x, y)
			var col: Color = colors.get(gen.tile_at(cell), Color.BLACK)
			if gen.town.kind_at(cell) == Town.Kind.PLAZA:
				col = Color("c8b48a")
			elif gen.town.kind_at(cell) == Town.Kind.PROP:
				col = Color("e0e0e0")
			img.fill_rect(Rect2i(x * scale, y * scale, scale, scale), col)
	for b in gen.town.buildings:
		var f: Vector2i = b["door_front"] - area.position
		img.fill_rect(Rect2i(f.x * scale + 1, f.y * scale + 1, scale - 2, scale - 2), Color("ffd040") if b["id"] != "house" else Color("ffffff"))
	img.save_png(out)
	print("town preview: ", out, " (", gen.town.buildings.size(), " buildings, exits ", gen.town.exits.size(), ")")
	quit()
