extends SceneTree
## Draw order of walkers against kit buildings (roadmap 14.12 layering), standalone:
##   Godot --headless --path . --script res://tests/test_draw_order.gd [-- --seed=7 --count=40]
## tests/run_tests.gd runs the same static checks (each returns a list of failures).
##
## A kit building part cuts its pieces into screen columns on Y-sorted slabs (Building._draw_kit); a
## walker sorts by its feet. For sample city buildings (kit v1 and kit v3) and walkers on every cell
## around them, wherever an opaque pixel of a piece covers the walker's body, the slab's sort must agree
## with the isometric depth rule (A is in front of B when it is nearer the camera on both map axes):
##   - walls, posts and roofs (pieces on the building's own ground): a walker behind the building (some
##     building cell is in front of it, none behind it) is covered, one in front of it covers them;
##   - add-ons that stand out from the walls (awnings, porches, lean-tos, dressing): the same rule
##     against the piece's own ground box (BuildingKit.footprint).
## Walkers beside a building or beside the piece's own ground box (neither in front of nor behind it:
## e.g. diagonally past a gable's overhang where two parts of an L meet) have no rule.

const HALF_W := 32.0
const HALF_H := 16.0
const RING := 3  # cells around the footprint where walkers are tried
## The part of a standing person that must be layered right (feet at the bottom middle, ~65 px tall).
const BODY := Rect2(-12, -58, 24, 54)


func _init() -> void:
	var seed_value := 7
	var count := 40
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seed="):
			seed_value = int(a.trim_prefix("--seed="))
		if a.begins_with("--count="):
			count = int(a.trim_prefix("--count="))
	var t0 := Time.get_ticks_msec()
	var fails := check_all(seed_value, count)
	for f in fails.slice(0, 40):
		print("  FAIL ", f)
	print("draw order: %s (%d failures, %d ms)" % ["PASS" if fails.is_empty() else "FAIL", fails.size(), Time.get_ticks_msec() - t0])
	quit(0 if fails.is_empty() else 1)


static func check_all(seed_value: int = 7, count: int = 24) -> Array[String]:
	var fails: Array[String] = []
	fails.append_array(check_order(seed_value, count, 1))
	fails.append_array(check_order(seed_value, count, 3))
	fails.append_array(check_indoors())
	return fails


static func _iso(u: float, v: float) -> Vector2:
	return Vector2((u - v) * HALF_W, (u + v) * HALF_H)


static var _images: Dictionary = {}  # texture -> Image (for opaque pixel tests)


static func _image(tex: Texture2D) -> Image:
	if not _images.has(tex):
		var img: Image = tex.get_image()
		if img != null and img.is_compressed():
			img.decompress()
		_images[tex] = img
	return _images[tex]


## True if an opaque pixel of the item (texture, dest rect, src rect) lies inside `area` (all in the
## same screen space).
static func _covers(it: Array, area: Rect2) -> bool:
	var dest: Rect2 = it[1]
	var hit := dest.intersection(area)
	if not hit.has_area():
		return false
	var img := _image(it[0])
	if img == null:
		return true  # (no pixels to look at: the rect decides)
	var src: Rect2 = it[2]
	var k := src.size / dest.size
	var y := hit.position.y + 0.5
	while y < hit.end.y:
		var x := hit.position.x + 0.5
		while x < hit.end.x:
			var sp := src.position + (Vector2(x, y) - dest.position) * k
			var px := Vector2i(clampi(int(sp.x), 0, img.get_width() - 1), clampi(int(sp.y), 0, img.get_height() - 1))
			if img.get_pixelv(px).a > 0.6:
				return true
			x += 2.0
		y += 2.0
	return false


## A building drawn in isolation at its map place: the holder with its two kit parts, slabs made.
static func _make(b: Dictionary) -> Building:
	var rect: Rect2i = b["rect"]
	var anchor := rect.end - Vector2i.ONE
	var holder := Building.new()
	holder.info = b
	holder.position = _iso(anchor.x, anchor.y)
	for which: String in ["back", "front"]:
		var p := Building.new()
		p._init_part(b, which, (_iso(rect.position.x, rect.position.y) - holder.position) if which == "back" else Vector2.ZERO)
		holder.add_child(p)
		if which == "front":
			p._draw_kit()  # (the back part's blob shadow needs a draw call; its slabs are not looked at)
	return holder


## +1: the walker at `c` is in front of the building, -1: behind it, 0: beside it / both (no rule).
static func _side(b: Dictionary, c: Vector2i) -> int:
	var parts := BuildingShape.parts_of(b)
	var front := false
	var behind := false
	for q in BuildingShape.cells(parts):
		if q.x <= c.x and q.y <= c.y:
			front = true
		if q.x >= c.x and q.y >= c.y:
			behind = true
	if front == behind:
		return 0
	return 1 if front else -1


## Like _side, against a ground box [u0, v0, u1, v1].
static func _box_side(fp: Array, c: Vector2i) -> int:
	var front := float(fp[0]) <= c.x and float(fp[1]) <= c.y
	var behind := float(fp[2]) >= c.x and float(fp[3]) >= c.y
	if front == behind:
		return 0
	return 1 if front else -1


static func check_order(seed_value: int, count: int, kit: int) -> Array[String]:
	var fails: Array[String] = []
	BuildingKit.reset()
	var c: Dictionary = GameData.load_json("res://data/building_kit.json").duplicate(true)
	c["kit_version"] = kit
	BuildingKit.use_config(c)
	Building._inside = Rect2i()
	Building._set_room(-1)
	var town := WorldGenerator.new(seed_value, GameData.load_json("res://data/world_gen.json")).town
	if town == null:
		fails.append("no seed-%d city" % seed_value)
		BuildingKit.reset()
		return fails
	var list: Array[Dictionary] = []
	for b: Dictionary in town.buildings:
		if bool(b.get("placeholder", false)) and not bool(b.get("plot", false)) and Building.kit_ready(b):
			list.append(b)
	if list.size() < 10:
		fails.append("kit %d: only %d kit-ready buildings" % [kit, list.size()])
		BuildingKit.reset()
		return fails
	# A spread of buildings, the shaped (L/T/U/court) ones first.
	list.sort_custom(func(a: Dictionary, d: Dictionary) -> bool:
		return int(BuildingShape.is_shaped(a)) > int(BuildingShape.is_shaped(d)))
	var step := maxi(1, list.size() / maxi(1, count))
	var tried := 0
	var overlaps := 0
	var bad := 0
	for i in range(0, list.size(), step):
		if tried >= count:
			break
		tried += 1
		var b := list[i]
		var rect: Rect2i = b["rect"]
		var holder := _make(b)
		var front: Building = holder.get_child(1)
		var slabs := front.slab_rects_items()
		for y in range(rect.position.y - RING, rect.end.y + RING):
			for x in range(rect.position.x - RING, rect.end.x + RING):
				var cell := Vector2i(x, y)
				if Building.covers(rect, cell):
					continue
				var side := _side(b, cell)
				var feet := _iso(x, y)
				var body := Rect2(feet + BODY.position, BODY.size)
				for s: Array in slabs:
					var sort_y: float = s[0]
					for it: Array in s[1]:
						var want := side
						var fp: Array = it[4]
						var inside: bool = fp[0] >= rect.position.x - 0.51 and fp[1] >= rect.position.y - 0.51 							and fp[2] <= rect.end.x - 0.49 and fp[3] <= rect.end.y - 0.49
						var own := _box_side(fp, cell)
						if not inside or own == 0:
							want = own  # (stands out from the walls; or beside the piece's own ground: no rule)
						if want == 0 or not _covers(it, body):
							continue
						overlaps += 1
						var walker_front := feet.y > sort_y
						if walker_front != (want > 0):
							bad += 1
							if bad <= 12:
								fails.append("kit %d %s #%d %s: walker at %s (%s) is drawn %s a piece at %s (slab y %.1f, feet y %.1f)" % [kit,
									b.get("type", ""), int(b.get("sid", -1)), rect, cell, "in front" if want > 0 else "behind",
									"behind" if want > 0 else "in front of", "%s %s" % [it[3], it[1]], sort_y, feet.y])
							break
		holder.free()
	if overlaps < 50:
		fails.append("kit %d: only %d walker/piece overlaps looked at (the sample is too thin)" % [kit, overlaps])
	if bad > 12:
		fails.append("kit %d: %d wrong walker/piece orders in all" % [kit, bad])
	BuildingKit.reset()
	return fails


## Townsfolk inside a building the hero is not in are hidden (they would show over its walls and
## roof); in the hero's (cut-away) building they show.
static func check_indoors() -> Array[String]:
	var fails: Array[String] = []
	var r := Rect2i(100, 100, 4, 3)
	var had_inside := Building._inside
	Building._with_interior.append(r)
	Building._inside = Rect2i()
	var v0 := Building.indoors_version
	if not Building.hidden_indoors(Vector2i(101, 101)):
		fails.append("a walker inside a closed building is shown")
	if Building.hidden_indoors(Vector2i(99, 101)) or Building.hidden_indoors(Vector2i(104, 101)):
		fails.append("a walker beside a building is hidden")
	var tree := Engine.get_main_loop() as SceneTree
	if tree != null:
		Building.note_hero_cell(tree, Vector2i(102, 101))
		if Building.indoors_version == v0:
			fails.append("indoors_version not bumped when the hero went in")
	else:
		Building._inside = r  # (standalone: no tree yet)
	if Building.hidden_indoors(Vector2i(101, 101)):
		fails.append("a walker inside the hero's own (cut-away) building is hidden")
	if tree != null:
		Building.note_hero_cell(tree, Vector2i(-50, -50))
	Building._with_interior.erase(r)
	Building._inside = had_inside
	return fails
