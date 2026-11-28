extends SceneTree
## Biome region sizes: Godot --headless --path . --script res://tools/measure_biomes.gd -- --scale=1|2 --seed=7 [--size=24000 --step=40]
## Prints area-weighted mean region width (sqrt of area), mean chord length, min/max and share.
func _init() -> void:
	var seed_value := 7
	var size := 24000
	var step := 40
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seed="): seed_value = int(a.trim_prefix("--seed="))
		elif a.begins_with("--size="): size = int(a.trim_prefix("--size="))
		elif a.begins_with("--step="): step = int(a.trim_prefix("--step="))
		elif a.begins_with("--scale="): WorldGenerator.biome_scale = int(a.trim_prefix("--scale="))
	var png := ""
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--png="): png = a.trim_prefix("--png=")
	var g := WorldGenerator.new(seed_value, GameData.load_json("res://data/world_gen.json"))
	var n := size / step
	var cls := PackedInt32Array()
	cls.resize(n * n)
	for y in n:
		for x in n:
			cls[y * n + x] = g.biome_at(Vector2i(x * step - size / 2, y * step - size / 2))
	if png != "":
		var img := Image.create(n, n, false, Image.FORMAT_RGB8)
		var cols := [Color("6f9a4a"), Color("2f5a64"), Color("c8b47a")]
		for y in n:
			for x in n:
				img.set_pixel(x, y, cols[cls[y * n + x]])
		img.save_png(png)
	var seen := PackedByteArray()
	seen.resize(n * n)
	var wsum := 0.0
	var asum := 0.0
	var areas: Array[float] = []
	var widths: Array[float] = []
	for start in n * n:
		if seen[start] == 1:
			continue
		var stack: Array[int] = [start]
		seen[start] = 1
		var cnt := 0
		var edge := false
		var pts: Array[Vector2] = []
		while not stack.is_empty():
			var i: int = stack.pop_back()
			cnt += 1
			var x := i % n
			var y := i / n
			pts.append(Vector2(x * step, y * step))
			if x == 0 or y == 0 or x == n - 1 or y == n - 1:
				edge = true
			for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
				var nx := x + d.x
				var ny := y + d.y
				if nx >= 0 and ny >= 0 and nx < n and ny < n and seen[ny * n + nx] == 0 and cls[ny * n + nx] == cls[start]:
					seen[ny * n + nx] = 1
					stack.append(ny * n + nx)
		var area := float(cnt) * step * step
		wsum += sqrt(area) * area
		asum += area
		if not edge and area < 200000.0 and OS.get_cmdline_user_args().has("--dbg"):
			print("small ", area, " at ", pts[0], " biome ", cls[start])
		if not edge:
			areas.append(area)
			var width := 1e9
			for k in 36:
				var dir := Vector2.from_angle(PI * k / 36.0)
				var lo := 1e9
				var hi := -1e9
				for pt in pts:
					var t := pt.dot(dir)
					lo = minf(lo, t)
					hi = maxf(hi, t)
				width = minf(width, hi - lo + step)
			widths.append(width)
	# chord length (area weighted): runs along rows
	var l2 := 0.0
	var l1 := 0.0
	for y in n:
		var run := 1
		for x in range(1, n):
			if cls[y * n + x] == cls[y * n + x - 1]:
				run += 1
			else:
				l2 += float(run * step) * float(run * step)
				l1 += float(run * step)
				run = 1
		l2 += float(run * step) * float(run * step)
		l1 += float(run * step)
	areas.sort()
	var counts := [0, 0, 0]
	for v in cls:
		counts[v] += 1
	print("scale %d seed %d: width(sqrt area, area-weighted) %.0f, chord(area-weighted) %.0f, whole regions %d" % [WorldGenerator.biome_scale, seed_value, wsum / asum, l2 / l1, areas.size()])
	if areas.size() > 0:
		print("  whole-region sqrt(area): min %.0f median %.0f max %.0f; area ratio max/min %.1f" % [sqrt(areas[0]), sqrt(areas[areas.size() / 2]), sqrt(areas[-1]), areas[-1] / areas[0]])
	if areas.size() > 0:
		var tot := 0.0
		for a in areas:
			tot += a
		widths.sort()
		print("  whole regions: mean area %.2fM (sqrt %.0f), min caliper width %.0f, 10th pct %.0f, median %.0f" % [tot / areas.size() / 1e6, sqrt(tot / areas.size()), widths[0], widths[widths.size() / 10], widths[widths.size() / 2]])
		print("  area quartiles (M): %.2f %.2f %.2f %.2f %.2f" % [areas[0] / 1e6, areas[areas.size() / 4] / 1e6, areas[areas.size() / 2] / 1e6, areas[areas.size() * 3 / 4] / 1e6, areas[-1] / 1e6])
	print("  shares %.1f / %.1f / %.1f" % [100.0 * counts[0] / (n * n), 100.0 * counts[1] / (n * n), 100.0 * counts[2] / (n * n)])
	quit()
