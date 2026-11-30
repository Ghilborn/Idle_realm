extends RefCounted
## WaterView's field image (docs/plans/ground_redesign.md, water): the softened wetness, depth and swamp channels.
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
	var n := 20
	# No water: nothing to draw.
	var g0 := _grid(n, func(_x: int, _y: int) -> bool: return false)
	if WaterView.build_field(g0[0], g0[1], g0[2], n) != null:
		fails.append("a dry chunk should give no field")
	# Water in the left half: a straight shore is 0.75 / 0.25 either side of the cell edge, whole water 1, land 0.
	var g1 := _grid(n, func(x: int, _y: int) -> bool: return x < 10)
	var img := WaterView.build_field(g1[0], g1[1], g1[2], n)
	if img == null or img.get_width() != n - 2 or img.get_height() != n - 2:
		fails.append("the field is two texels smaller than the grid (its border is the blur's)")
		return fails
	# Output texel x is raw cell x + 1; raw cells 0..9 are water, so texels 0..8 are water and 9.. are land.
	var deep := img.get_pixel(3, 8)
	var wet_edge := img.get_pixel(8, 8)
	var dry_edge := img.get_pixel(9, 8)
	var land := img.get_pixel(14, 8)
	if deep.a < 0.99:
		fails.append("inland water should be fully wet, got %.2f" % deep.a)
	if absf(wet_edge.a - 0.75) > 0.02 or absf(dry_edge.a - 0.25) > 0.02:
		fails.append("a straight shore should read 0.75 / 0.25 either side, got %.2f / %.2f" % [wet_edge.a, dry_edge.a])
	if land.a > 0.01:
		fails.append("inland land should be dry, got %.2f" % land.a)
	if absf(deep.g - 0.5) > 0.02:
		fails.append("depth should come through in inland water (0.5), got %.2f" % deep.g)
	if deep.r < 0.99 or dry_edge.r > 0.01:
		fails.append("R is the raw cell: wet 1, dry 0")
	if deep.b > 0.01:
		fails.append("no swamp here")
	# A lone wet cell still leaves a faint field (below the shore line, so it fades rather than pops).
	var g2 := _grid(n, func(x: int, y: int) -> bool: return x == 10 and y == 10)
	var one := WaterView.build_field(g2[0], g2[1], g2[2], n)
	if one == null or one.get_pixel(9, 9).a < 0.2:
		fails.append("a single wet cell should leave a faint field")
	# Pond depth: 0.5 in a cell next to land, growing toward the middle.
	var g3 := _grid(n, func(x: int, y: int) -> bool: return x >= 4 and x < 16 and y >= 4 and y < 16)
	var dist := WaterView.shore_distance(g3[0], n)
	if absf(dist[4 * n + 8] - 0.5) > 0.01 or dist[10 * n + 10] < 4.0 or dist[2 * n + 2] != 0.0:
		fails.append("shore distance should be 0 on land, 0.5 at the edge and grow inward, got %.1f / %.1f" % [dist[4 * n + 8], dist[10 * n + 10]])
	return fails
