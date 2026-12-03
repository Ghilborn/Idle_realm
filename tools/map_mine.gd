extends SceneTree
## Pictures and self-checks of ML.
##   Godot --headless --path . --script res://tools/map_mine.gd -- --seed=7 --kind=mine --levels=3
##   ... -- --all    (the four deliverable maps, the sheet, 20-seed checks, timing)
const ML := preload("res://scripts/world/mine_layout.gd")
const OUT_DIR := "res://build/mockups/mine_v2/maps"
const PX := 8

const ROCK := Color(0.12, 0.10, 0.09)
const FLOOR := Color(0.76, 0.65, 0.46)
const TRACK := Color(0.45, 0.27, 0.10)
const ENTRY := Color(0.15, 0.85, 0.25)
const DECLINE := Color(0.2, 0.4, 0.95)
const ORE := Color(1.0, 0.55, 0.05)
const PILLAR := Color(0.5, 0.5, 0.52)
const SUPPORT := Color(0.33, 0.2, 0.08)
const TORCH := Color(1.0, 0.95, 0.2)
const CAMP := Color(0.9, 0.12, 0.1)
const SPOT := Color(1, 1, 1)


func _init() -> void:
	var seed_value := 7
	var kind := "mine"
	var levels := 3
	var all := false
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seed="): seed_value = int(a.trim_prefix("--seed="))
		elif a.begins_with("--kind="): kind = a.trim_prefix("--kind=")
		elif a.begins_with("--levels="): levels = int(a.trim_prefix("--levels="))
		elif a == "--all": all = true
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT_DIR))
	if all:
		_all()
	else:
		var name := "%s_s%d" % [kind, seed_value]
		_picture(seed_value, kind, levels).save_png(ProjectSettings.globalize_path("%s/%s.png" % [OUT_DIR, name]))
		print("wrote ", name)
	quit()


func _all() -> void:
	var files: Array[String] = []
	for spec: Array in [[7, "mine"], [9, "mine"], [23, "mine"], [7, "cave"]]:
		var name := "%s_s%d" % [spec[1], spec[0]]
		var img := _picture(int(spec[0]), String(spec[1]), 3)
		img.save_png(ProjectSettings.globalize_path("%s/%s.png" % [OUT_DIR, name]))
		files.append(name)
		print("wrote ", name)
	var imgs: Array[Image] = []
	var sw := 0
	var sh := 0
	for f in files:
		var im := Image.load_from_file(ProjectSettings.globalize_path("%s/%s.png" % [OUT_DIR, f]))
		imgs.append(im)
		sw = maxi(sw, im.get_width())
		sh += im.get_height() + 12
	var sheet := Image.create(sw, sh, false, Image.FORMAT_RGBA8)
	sheet.fill(Color(0.05, 0.05, 0.06))
	var y := 0
	for im in imgs:
		sheet.blit_rect(im, Rect2i(Vector2i.ZERO, im.get_size()), Vector2i(0, y))
		y += im.get_height() + 12
	sheet.save_png(ProjectSettings.globalize_path(OUT_DIR + "/maps_sheet.png"))
	print("wrote maps_sheet")
	_checks()


func _checks() -> void:
	var viol := 0
	var fails := 0
	var count := 0
	var total_us := 0
	var worst_us := 0
	var retries := 0
	for kind in ["mine", "cave"]:
		for seed_value in range(1, 21):
			var levels := 1 + seed_value % 3 + (1 if seed_value % 5 == 0 else 0)
			for lvl in range(1, levels + 1):
				var t0 := Time.get_ticks_usec()
				var lay := ML.generate(seed_value, kind, lvl, levels)
				var dt := Time.get_ticks_usec() - t0
				total_us += dt
				worst_us = maxi(worst_us, dt)
				count += 1
				retries += int(lay["attempts"]) - 1
				var rep := {}
				if lay.has("floor_cells"):
					rep = ML.check(lay)
				var v := int(rep.get("total", 999))
				viol += v
				var again := ML.generate(seed_value, kind, lvl, levels)
				var same := str(again) == str(lay)
				if v != 0 or not same:
					fails += 1
					print("FAIL ", kind, " seed=", seed_value, " level=", lvl, "/", levels, " violations=", rep, " deterministic=", same)
	print("checked %d levels (mine+cave, seeds 1-20): violations=%d, failing levels=%d, regenerations=%d" % [count, viol, fails, retries])
	print("generation: %.1f ms per level avg, %.1f ms worst" % [total_us / 1000.0 / count, worst_us / 1000.0])


func _picture(seed_value: int, kind: String, levels: int) -> Image:
	var size := ML.default_size(kind)
	var gap := 2
	var wpx := levels * (size.x * PX) + (levels + 1) * gap * PX
	var hpx := size.y * PX + 5 * PX
	var img := Image.create(wpx, hpx, false, Image.FORMAT_RGBA8)
	img.fill(Color(0.05, 0.05, 0.06))
	for lvl in range(1, levels + 1):
		var lay := ML.generate(seed_value, kind, lvl, levels)
		var ox := gap * PX + (lvl - 1) * (size.x + gap) * PX
		_draw_level(img, lay, Vector2i(ox, gap * PX / 2))
		print("%s s%d L%d/%d: %d floor cells, %d caverns, %d ores, %d pillars, %d timbers, %d torches, attempts %d, violations %d" % [
				kind, seed_value, lvl, levels, (lay["floor_cells"] as Dictionary).size(), (lay["caverns"] as Array).size(),
				(lay["ores"] as Dictionary).size(), (lay["pillars"] as Array).size(), (lay["timbers"] as Array).size(),
				(lay["torches"] as Array).size(), lay["attempts"], ML.check(lay)["total"]])
	# scale bar: 10 cells, alternating, 1-cell ticks
	for i in 10:
		img.fill_rect(Rect2i(gap * PX + i * PX, hpx - 3 * PX, PX, PX), Color.WHITE if i % 2 == 0 else Color(0.35, 0.35, 0.38))
	return img


func _cell(img: Image, o: Vector2i, c: Vector2i, col: Color, inset: int = 0) -> void:
	img.fill_rect(Rect2i(o.x + c.x * PX + inset, o.y + c.y * PX + inset, PX - inset * 2, PX - inset * 2), col)


func _draw_level(img: Image, lay: Dictionary, o: Vector2i) -> void:
	var size: Vector2i = lay["size"]
	img.fill_rect(Rect2i(o.x, o.y, size.x * PX, size.y * PX), ROCK)
	for c: Vector2i in lay["floor_cells"].keys():
		_cell(img, o, c, FLOOR)
	for c: Vector2i in lay["entry_cells"]:
		_cell(img, o, c, FLOOR.lerp(ENTRY, 0.35))
	for c: Vector2i in lay.get("decline_cells", []):
		_cell(img, o, c, FLOOR.lerp(DECLINE, 0.35))
	for c: Vector2i in lay["track"]:
		_cell(img, o, c, TRACK, 3)
	for c: Vector2i in lay["ores"].keys():
		_cell(img, o, c, ORE)
	for c: Vector2i in lay["pillars"]:
		_cell(img, o, c, PILLAR)
	for t: Dictionary in lay["timbers"]:
		_cell(img, o, t["cell"], SUPPORT, 1)
	for t: Dictionary in lay["torches"]:
		_cell(img, o, t["cell"], TORCH, 2)
	if lay.has("smelter"):
		_cell(img, o, lay["smelter"], CAMP)
	for c: Vector2i in lay["miner_spots"]:
		_cell(img, o, c, SPOT, 3)
	_cell(img, o, lay["up"], ENTRY)
	if lay.has("down"):
		_cell(img, o, lay["down"], DECLINE)
