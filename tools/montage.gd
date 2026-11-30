extends SceneTree
## Dev: tiles PNG frames side by side (optionally cropped) into one image:
##   Godot --headless --path . --script res://tools/montage.gd -- --out=a.png --crop=x,y,w,h --scale=0.5 f1.png f2.png ...
## Frames are placed in order, `--cols=N` per row (default all in one row). Prefix a name with `rowbreak` to start a new row.


func _initialize() -> void:
	var out := "montage.png"
	var crop := Rect2i()
	var scale := 1.0
	var cols := 0
	var files: Array[String] = []
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="):
			out = a.trim_prefix("--out=")
		elif a.begins_with("--crop="):
			var p := a.trim_prefix("--crop=").split(",")
			crop = Rect2i(int(p[0]), int(p[1]), int(p[2]), int(p[3]))
		elif a.begins_with("--scale="):
			scale = float(a.trim_prefix("--scale="))
		elif a.begins_with("--cols="):
			cols = int(a.trim_prefix("--cols="))
		else:
			files.append(a)
	var imgs: Array[Image] = []
	for f in files:
		var im := Image.load_from_file(f)
		if im == null:
			push_error("cannot read " + f)
			continue
		im.convert(Image.FORMAT_RGBA8)
		if crop.size != Vector2i.ZERO:
			im = im.get_region(crop)
		if scale != 1.0:
			im.resize(int(im.get_width() * scale), int(im.get_height() * scale), Image.INTERPOLATE_LANCZOS)
		imgs.append(im)
	if imgs.is_empty():
		quit(1)
		return
	if cols <= 0:
		cols = imgs.size()
	var w := imgs[0].get_width()
	var h := imgs[0].get_height()
	var rows := ceili(float(imgs.size()) / cols)
	var sheet := Image.create(w * cols + 4 * (cols - 1), h * rows + 4 * (rows - 1), false, Image.FORMAT_RGBA8)
	sheet.fill(Color(0.1, 0.1, 0.1))
	for i in imgs.size():
		sheet.blit_rect(imgs[i], Rect2i(Vector2i.ZERO, imgs[i].get_size()), Vector2i((i % cols) * (w + 4), (i / cols) * (h + 4)))
	sheet.save_png(out)
	print("saved ", out, " ", sheet.get_size())
	quit()
