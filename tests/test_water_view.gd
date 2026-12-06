extends RefCounted
## CoastField (the visual coast) and WaterView's baked field (docs/plans/ground_redesign.md, water).
## Each check returns a list of failure messages (tests/run_tests.gd runs it).


static func _s(f: Dictionary, n: int, ox: int, oy: int, cell: Vector2i) -> float:
	return CoastField.dequant((f["q"] as PackedInt32Array)[(cell.y - oy) * n + (cell.x - ox)])


static func check() -> Array[String]:
	var fails: Array[String] = []
	CoastField.configure({"noise_amp": 0.0}, 16)
	var n := 20
	# A straight shore (water for x < 0): negative in the water, positive on land, a half cell either side of the line.
	var half := func(c: Vector2i) -> bool: return c.x < 0
	var f1 := CoastField.build(Vector2i(-10, -10), n, half)
	var sw := _s(f1, n, -10, -10, Vector2i(-1, 0))
	var sl := _s(f1, n, -10, -10, Vector2i(0, 0))
	if sw >= -0.05 or sl <= 0.05 or absf(sw + sl) > 0.5:
		fails.append("a straight shore: water side negative, land side positive, got %.2f / %.2f" % [sw, sl])
	if _s(f1, n, -10, -10, Vector2i(-8, 0)) > -1.0 or _s(f1, n, -10, -10, Vector2i(8, 0)) < 1.0:
		fails.append("far from the shore the field is well inside")
	# The same cell read from two windows gives the same value (no seams between chunks).
	var f2 := CoastField.build(Vector2i(-6, -12), n, half)
	for cell in [Vector2i(-1, 0), Vector2i(0, 1), Vector2i(2, -3)]:
		var a := _s(f1, n, -10, -10, cell)
		var b := _s(f2, n, -6, -12, cell)
		if absf(a - b) > 0.001:
			fails.append("window-independent: %s read %.3f and %.3f" % [cell, a, b])
	# A corner (water for x < 0 or y < 0 ... land only in the quarter x >= 0, y >= 0) is rounded: on the corner cell the
	# coast is further from the cell than for a straight line, and no value is more than the clamp from the plain distance.
	var quarter := func(c: Vector2i) -> bool: return c.x < 0 or c.y < 0
	var f3 := CoastField.build(Vector2i(-10, -10), n, quarter)
	var corner := _s(f3, n, -10, -10, Vector2i(0, 0))
	if corner >= sl - 0.05:
		fails.append("a convex land corner is rounded off (nearer the coast than a straight edge): %.2f vs %.2f" % [corner, sl])
	# Nothing to draw without water.
	var f4 := CoastField.build(Vector2i(-10, -10), n, func(_c: Vector2i) -> bool: return false)
	if f4["water"] or f4["coast"]:
		fails.append("a dry window has no water and no coast")

	# The baked field of WaterView: R is (s + 1.5) / 3, a half at the coast.
	var nn := 22
	var wet := PackedFloat32Array()
	var depth := PackedFloat32Array()
	var swamp := PackedFloat32Array()
	wet.resize(nn * nn)
	depth.resize(nn * nn)
	swamp.resize(nn * nn)
	var ox := -3  # (the chunk's first cell is 0)
	for y in nn:
		for x in nn:
			if x + ox < 8:
				wet[y * nn + x] = 1.0
				depth[y * nn + x] = 0.5
	var f5 := CoastField.build(Vector2i(-2, -2), nn - 2, func(c: Vector2i) -> bool: return c.x < 8)
	var img := WaterView.build_field(wet, depth, swamp, nn, f5["q"])
	var size := (nn - 4) * WaterView.TEXELS
	if img == null or img.get_width() != size:
		fails.append("the field is (n - 4) cells of TEXELS texels")
		return fails
	var y := 36
	if img.get_pixel(4, y).r >= 0.5 or img.get_pixel(size - 4, y).r <= 0.5:
		fails.append("water side below a half, land side above")
	if img.get_pixel(4, y).a < 0.99 or img.get_pixel(size - 4, y).a > 0.01:
		fails.append("the wetness (A) is 1 in water, 0 on land")
	if absf(img.get_pixel(4, y).g - 0.5) > 0.02:
		fails.append("depth comes through in inland water")
	var dry := PackedFloat32Array()
	dry.resize(nn * nn)
	if WaterView.build_field(dry, depth, swamp, nn, f5["q"]) != null:
		fails.append("no water, no field")
	# Pond depth: 0.5 in a cell next to land, growing toward the middle.
	var pond := PackedFloat32Array()
	pond.resize(nn * nn)
	for yy in range(8, 14):
		for xx in range(8, 14):
			pond[yy * nn + xx] = 1.0
	var dist := WaterView.shore_distance(pond, nn)
	if absf(dist[8 * nn + 10] - 0.5) > 0.01 or dist[10 * nn + 10] < 1.5 or dist[2 * nn + 2] != 0.0:
		fails.append("shore distance should be 0 on land, 0.5 at the edge and grow inward")
	# The sunk bed's distance from the shore: land below 0, growing inward, never past BED_REACH.
	var sn := 16 + 2 * WaterView.GRID_MARGIN
	var sea := PackedFloat32Array()
	sea.resize(sn * sn)
	for yy in sn:
		for xx in sn:
			sea[yy * sn + xx] = 1.0 if xx - WaterView.GRID_MARGIN < 10 else 0.0
	var cf := CoastField.build(Vector2i(-2, -2), 20, func(c: Vector2i) -> bool: return c.x < 10)
	var inland := WaterView.inland_distances(sea, sn, cf["q"], 16)
	var row := 8 * 16
	if inland[row + 13] >= 0.0 or inland[row + 9] <= 0.0 or inland[row + 7] <= inland[row + 9] or absf(inland[row + 2] - WaterView.BED_REACH) > 0.01:
		fails.append("bed distance: below 0 on land, growing from the shore to BED_REACH, got %.2f %.2f %.2f %.2f" % [inland[row + 13], inland[row + 9], inland[row + 7], inland[row + 2]])
	return fails
