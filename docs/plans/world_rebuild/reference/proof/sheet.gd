extends SceneTree
func _init() -> void:
	var a := OS.get_cmdline_user_args(); var n := a.size() - 1; var w := 480; var im := Image.create(w * 3, w * int(ceil(n / 3.0)), false, Image.FORMAT_RGBA8)
	for i in n:
		var p := Image.load_from_file(a[i + 1]); p.convert(Image.FORMAT_RGBA8); p.resize(w, w, Image.INTERPOLATE_LANCZOS); im.blit_rect(p, Rect2i(0, 0, w, w), Vector2i(i % 3 * w, i / 3 * w))
	im.save_png(a[0]); quit()
