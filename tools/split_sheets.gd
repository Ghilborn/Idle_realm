extends SceneTree
## One-off repack of the three sheets that were over 4096 px (HANDOVER_tile_sheets.md step 4). Byte exact, no colour conversion.
##   terrain.png (20 x 39 cells) -> terrain.png rows 0-31 + terrain_2.png rows 32-38 (TerrainArt.SPLIT_ROW, SOURCE_B)
##   tall_grass.png (8 x 40 cells, 20 slots of 2 rows) and swamp_reeds.png (8 x 36, 18 slots) -> two side by side blocks of slots
##   (TerrainArt.fold_tall: slot s -> block s / per, row (s % per) * 2, column + 8 * block)
## Godot --headless --path . --script res://tools/split_sheets.gd -- --dir=assets/rendered [--cell=128]
func _initialize() -> void:
	var dir := "assets/rendered"
	var cell := 128
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--dir="): dir = a.substr(6)
		elif a.begins_with("--cell="): cell = int(a.substr(7))
	var ok := _terrain(dir, cell) and _blocks(dir + "/tall_grass.png", cell, 10) and _blocks(dir + "/swamp_reeds.png", cell, 9)
	quit(0 if ok else 1)


func _load(path: String) -> Image:
	var img := Image.load_from_file(path)
	if img != null:
		img.convert(Image.FORMAT_RGBA8)
	return img


func _terrain(dir: String, cell: int) -> bool:
	var img := _load(dir + "/terrain.png")
	if img == null or img.get_height() <= 4096:
		push_error("split_sheets: terrain.png missing or already split")
		return false
	var split := 32 * cell
	var top := img.get_region(Rect2i(0, 0, img.get_width(), split))
	var bot := img.get_region(Rect2i(0, split, img.get_width(), img.get_height() - split))
	top.save_png(dir + "/terrain.png")
	bot.save_png(dir + "/terrain_2.png")
	print("terrain -> %dx%d + %dx%d" % [top.get_width(), top.get_height(), bot.get_width(), bot.get_height()])
	return true


func _blocks(path: String, cell: int, per: int) -> bool:
	var img := _load(path)
	if img == null or img.get_width() != 4 * cell * 2 or img.get_height() <= 4096:
		push_error("split_sheets: %s missing or already folded" % path)
		return false
	var slot_h := 2 * cell
	var n := img.get_height() / slot_h
	var blocks := (n + per - 1) / per
	var out := Image.create(img.get_width() * blocks, per * slot_h, false, Image.FORMAT_RGBA8)
	for s in n:
		out.blit_rect(img, Rect2i(0, s * slot_h, img.get_width(), slot_h), Vector2i((s / per) * img.get_width(), (s % per) * slot_h))
	out.save_png(path)
	print("%s -> %dx%d" % [path, out.get_width(), out.get_height()])
	return true
