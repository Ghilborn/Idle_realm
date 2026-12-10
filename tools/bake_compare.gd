extends SceneTree
## Bakes the default male look on the GPU (SpriteBaker) and puts a few frames beside the same frames of the
## Blender sheets (base + shirt + legs + hair layers composed like HeroSprites does), into
## build/mockups/bake/compare.png. Columns: Blender | baked | difference (x4). Also prints the timing.
##
##   Godot_console.exe --path . --script res://tools/bake_compare.gd [-- --msaa=4 --unpremult --skip-cache]
## Needs a window (not --headless): it renders.

const OUT_DIR := "res://build/mockups/bake"
const CASES := [["stance", 5, 0], ["stance", 5, 4], ["stance", 0, 0], ["fish_wait", 5, 0], ["fish_wait", 0, 2], ["fish_wait", 6, 1]]
const CROP := Rect2i(48, 24, 160, 190)
const ZOOM := 3

var _r: SpriteBaker.Renderer
var _sheet: Dictionary = {}
var _stats: Dictionary = {}


func _initialize() -> void:
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 0
	var args := OS.get_cmdline_user_args()
	for a in args:
		if a.begins_with("--yawoff="):
			SpriteBaker.yaw_offset = float(a.get_slice("=", 1))
		if a.begins_with("--yawsign="):
			SpriteBaker.yaw_sign = float(a.get_slice("=", 1))
	var t0 := Time.get_ticks_usec()
	var bake := SpriteBaker.data()
	print("load data: %.1f ms (%d parts)" % [(Time.get_ticks_usec() - t0) / 1000.0, bake.parts.size()])
	_r = SpriteBaker.Renderer.new()
	_r.unpremultiply = args.has("--unpremult")
	root.add_child(_r)
	_r.setup(bake)
	print("setup (meshes + viewports): %.1f ms" % _r.stats["setup_ms"])
	_r.done.connect(func(s: Dictionary, st: Dictionary) -> void:
		_sheet = s
		_stats = st)
	_r.start(bake, SpriteBaker.ANIM_ORDER)


func _process(_delta: float) -> bool:
	if _sheet.is_empty():
		return false
	_report()
	quit()
	return true


func _report() -> void:
	var n := int(_stats["frames"])
	var wall := float(_stats["wall_us"]) / 1000.0
	print("frames baked: %d  wall %.0f ms  = %.2f ms/frame wall (%d ticks per frame, vsync off, this PC, desktop GPU)" % [n, wall, wall / n, 3])
	print("  main-thread per frame: pose %.2f ms, readback %.2f ms, trim %.2f ms" % [_stats["pose_us"] / 1000.0 / n, _stats["read_us"] / 1000.0 / n, _stats["pack_us"] / 1000.0 / n])
	var images: Array = _sheet["images"]
	var px := 0
	for im: Image in images:
		px += im.get_width() * im.get_height()
	print("sheet: %d page(s), %d px, anims %s" % [images.size(), px, str((_sheet["anims"] as Dictionary).keys())])
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT_DIR))
	var cell := Vector2i(CROP.size.x * ZOOM, CROP.size.y * ZOOM)
	var out := Image.create(cell.x * 3 + 8, cell.y * CASES.size() + 4 * CASES.size(), false, Image.FORMAT_RGBA8)
	out.fill(Color(0.42, 0.47, 0.36))
	var stats_lines: PackedStringArray = []
	for k in CASES.size():
		var c: Array = CASES[k]
		var a := _blender_frame(String(c[0]), int(c[1]), int(c[2]))
		var b := _baked_frame(String(c[0]), int(c[1]), int(c[2]))
		var d := _diff(a, b)
		var y := k * (cell.y + 4)
		for j in 3:
			var im: Image = [a, b, d][j]
			var crop := im.get_region(CROP)
			crop.resize(cell.x, cell.y, Image.INTERPOLATE_NEAREST)
			out.blend_rect(crop, Rect2i(Vector2i.ZERO, cell), Vector2i(j * (cell.x + 4), y))
		stats_lines.append("%s row %d frame %d: %s" % [c[0], c[1], c[2], _compare_stats(a, b)])
	out.save_png(ProjectSettings.globalize_path(OUT_DIR + "/compare.png"))
	for l in stats_lines:
		print(l)
	print("wrote ", ProjectSettings.globalize_path(OUT_DIR + "/compare.png"))
	# also the raw pages
	for i in images.size():
		(images[i] as Image).save_png(ProjectSettings.globalize_path(OUT_DIR + "/baked_page_%d.png" % i))


## The Blender layers composed for one frame onto a 256x256 canvas (anchor (128, 196)), over a flat backdrop
## of nothing: alpha is kept.
func _blender_frame(anim: String, row: int, i: int) -> Image:
	var img := Image.create(SpriteBaker.FRAME, SpriteBaker.FRAME, false, Image.FORMAT_RGBA8)
	for layer in SpriteBaker.DEFAULT_LOOK:
		var m: Dictionary = HeroSprites._meta(layer)
		var rows: Array = (m["anims"][anim] as Array)[row]
		var e: Array = rows[mini(i, rows.size() - 1)]
		if int(e[3]) == 0:
			continue
		var src: Image = (m["images"] as Array)[int(e[0])]
		img.blend_rect(src, Rect2i(int(e[1]), int(e[2]), int(e[3]), int(e[4])), Vector2i(SpriteBaker.ANCHOR.x + int(e[5]), SpriteBaker.ANCHOR.y + int(e[6])))
	return img


func _baked_frame(anim: String, row: int, i: int) -> Image:
	var img := Image.create(SpriteBaker.FRAME, SpriteBaker.FRAME, false, Image.FORMAT_RGBA8)
	var rows: Array = ((_sheet["anims"] as Dictionary)[anim] as Array)[row]
	var e: Array = rows[i]
	if int(e[3]) == 0:
		return img
	var src: Image = (_sheet["images"] as Array)[int(e[0])]
	img.blend_rect(src, Rect2i(int(e[1]), int(e[2]), int(e[3]), int(e[4])), Vector2i(SpriteBaker.ANCHOR.x + int(e[5]), SpriteBaker.ANCHOR.y + int(e[6])))
	return img


func _diff(a: Image, b: Image) -> Image:
	var d := Image.create(a.get_width(), a.get_height(), false, Image.FORMAT_RGBA8)
	for y in a.get_height():
		for x in a.get_width():
			var p := a.get_pixel(x, y)
			var q := b.get_pixel(x, y)
			var e := (absf(p.r - q.r) + absf(p.g - q.g) + absf(p.b - q.b)) / 3.0 * minf(p.a, q.a) + absf(p.a - q.a)
			d.set_pixel(x, y, Color(minf(e * 4.0, 1.0), minf(e * 4.0, 1.0), minf(e * 4.0, 1.0), 1.0))
	return d


func _compare_stats(a: Image, b: Image) -> String:
	var na := 0
	var nb := 0
	var both := 0
	var sa := Vector3.ZERO
	var sb := Vector3.ZERO
	var err := 0.0
	var sil := 0
	for y in a.get_height():
		for x in a.get_width():
			var p := a.get_pixel(x, y)
			var q := b.get_pixel(x, y)
			var pa := p.a > 0.5
			var qa := q.a > 0.5
			na += int(pa)
			nb += int(qa)
			if pa != qa:
				sil += 1
			if pa and qa:
				both += 1
				sa += Vector3(p.r, p.g, p.b)
				sb += Vector3(q.r, q.g, q.b)
				err += (absf(p.r - q.r) + absf(p.g - q.g) + absf(p.b - q.b)) / 3.0
	var bbox_a := a.get_used_rect()
	var bbox_b := b.get_used_rect()
	return "opaque px blender %d baked %d, silhouette mismatch %d, mean rgb blender (%.3f %.3f %.3f) baked (%.3f %.3f %.3f), mean abs colour err %.3f, bbox %s vs %s" % [
		na, nb, sil, sa.x / both, sa.y / both, sa.z / both, sb.x / both, sb.y / both, sb.z / both, err / maxf(both, 1), bbox_a, bbox_b]
