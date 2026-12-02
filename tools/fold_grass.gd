extends SceneTree
## Folds a grass.png strip (one row of 128 px carpet cells) into the sheet the game reads: TerrainArt.GRASS_COLS cells to a
## row, in index order (TerrainArt.grass_cell). Byte exact (no colour conversion). Already folded input is refused.
##   Godot --headless --path . --script res://tools/fold_grass.gd -- --in=<strip.png> --out=<folded.png> [--cell=128]
func _initialize() -> void:
	var src := ""
	var dst := ""
	var cell := 128
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--in="): src = a.substr(5)
		elif a.begins_with("--out="): dst = a.substr(6)
		elif a.begins_with("--cell="): cell = int(a.substr(7))
	var img := Image.load_from_file(src)
	if img == null or img.get_height() != cell:
		push_error("fold_grass: %s is not a strip of %d px cells" % [src, cell])
		quit(1)
		return
	img.convert(Image.FORMAT_RGBA8)
	var n := img.get_width() / cell
	var cols := 32
	var rows := (n + cols - 1) / cols
	var out := Image.create(cols * cell, rows * cell, false, Image.FORMAT_RGBA8)
	for i in n:
		out.blit_rect(img, Rect2i(i * cell, 0, cell, cell), Vector2i((i % cols) * cell, (i / cols) * cell))
	out.save_png(dst)
	print("folded %d cells -> %s (%dx%d)" % [n, dst, out.get_width(), out.get_height()])
	quit(0)
