extends SceneTree
func _init() -> void:
	var a := OS.get_cmdline_user_args()
	var im := Image.load_from_file(a[0])
	var r := Rect2i(int(a[2]), int(a[3]), int(a[4]), int(a[5]))
	var c := im.get_region(r)
	var f := int(a[6])
	c.resize(r.size.x * f, r.size.y * f, Image.INTERPOLATE_NEAREST)
	c.save_png(a[1])
	quit()
