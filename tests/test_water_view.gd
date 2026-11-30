extends RefCounted
## WaterView's baked field (docs/plans/ground_redesign.md, water): the wide coast's land fraction, depth and swamp.
## Each check returns a list of failure messages (tests/run_tests.gd runs it).


static func _grid(n: int, wet_if: Callable) -> Array:
	var wet := PackedFloat32Array()
	var depth := PackedFloat32Array()
	var swamp := PackedFloat32Array()
	wet.resize(n * n)
	depth.resize(n * n)
	swamp.resize(n * n)
	for y in n:
		for x in n:
			if wet_if.call(x, y):
				wet[y * n + x] = 1.0
				depth[y * n + x] = 0.5
	return [wet, depth, swamp]


static func check() -> Array[String]:
	var fails: Array[String] = []
	var n := 22
	var size := (n - 4) * WaterView.TEXELS
	# No water: nothing to draw.
	var g0 := _grid(n, func(_x: int, _y: int) -> bool: return false)
	if WaterView.build_field(g0[0], g0[1], g0[2], n) != null:
		fails.append("a dry chunk should give no field")
	# Water in the left half (cells 0..10): a straight shore lies on the cell edge, half way between texels 35 and 36.
	var g1 := _grid(n, func(x: int, _y: int) -> bool: return x < 11)
	var img := WaterView.build_field(g1[0], g1[1], g1[2], n)
	if img == null or img.get_width() != size or img.get_height() != size:
		fails.append("the field is (n - 4) cells of TEXELS texels")
		return fails
	var y := 36
	var deep := img.get_pixel(8, y)
	var land := img.get_pixel(size - 8, y)
	var at_a := img.get_pixel(35, y)
	var at_b := img.get_pixel(36, y)
	if deep.r > 0.02:
		fails.append("inland water has no land in it (R), got %.2f" % deep.r)
	if land.r < 0.98:
		fails.append("inland land is all land (R), got %.2f" % land.r)
	if absf((at_a.r + at_b.r) * 0.5 - 0.5) > 0.12 or at_a.r >= at_b.r:
		fails.append("a straight shore reads about a half on its line, rising to the land, got %.2f / %.2f" % [at_a.r, at_b.r])
	if deep.a < 0.99 or land.a > 0.01:
		fails.append("the wetness (A) is 1 in water, 0 on land, got %.2f / %.2f" % [deep.a, land.a])
	if absf(deep.g - 0.5) > 0.02:
		fails.append("depth should come through in inland water (0.5), got %.2f" % deep.g)
	if deep.b > 0.01:
		fails.append("no swamp here")
	# The coast is smooth: along a straight shore the line stays put from row to row (no cell steps).
	var xs: Array[float] = []
	for yy in [20, 24, 28, 32, 36, 40]:
		var best := 0
		for xx in range(30, 42):
			if img.get_pixel(xx, yy).r >= 0.5:
				best = xx
				break
		xs.append(best)
	if xs.max() - xs.min() > 2.0:
		fails.append("a straight shore should not step from row to row: %s" % [xs])
	# A one-cell nub is eroded (the wide coast melts it), a pond of several cells is not.
	var g2 := _grid(n, func(x: int, y: int) -> bool: return x == 11 and y == 11)
	var one := WaterView.build_field(g2[0], g2[1], g2[2], n)
	if one == null or one.get_pixel(36, 36).a < 0.1:
		fails.append("a single wet cell should leave a faint wetness")
	var g3 := _grid(n, func(x: int, y: int) -> bool: return x >= 8 and x < 14 and y >= 8 and y < 14)
	var pond := WaterView.build_field(g3[0], g3[1], g3[2], n)
	if pond == null or pond.get_pixel(40, 40).r > 0.3:
		fails.append("a pond of 6x6 cells has water in its middle")
	# Pond depth: 0.5 in a cell next to land, growing toward the middle.
	var dist := WaterView.shore_distance(g3[0], n)
	if absf(dist[8 * n + 10] - 0.5) > 0.01 or dist[10 * n + 10] < 1.5 or dist[2 * n + 2] != 0.0:
		fails.append("shore distance should be 0 on land, 0.5 at the edge and grow inward, got %.1f / %.1f" % [dist[8 * n + 10], dist[10 * n + 10]])
	return fails
