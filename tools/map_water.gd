extends SceneTree
## Lakes and rivers overview + numbers:
##   Godot --headless --path . --script res://tools/map_water.gd -- --seed=7 --size=8000 --step=4 --biome-scale=3 --png=res://docs/plans/img/lakes_rivers_seed7.png
## Colours as in map_mountains (biomes muted, mountains grey, home city red, 1,600-tile scale bar), water blue, marsh teal.
## Prints the water share, the small-water share (components under --small tiles^2) and the land components.
func _init() -> void:
	var seed_value := 7
	var size := 8000
	var step := 4
	var png := ""
	var small := 40000
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seed="): seed_value = int(a.trim_prefix("--seed="))
		elif a.begins_with("--size="): size = int(a.trim_prefix("--size="))
		elif a.begins_with("--step="): step = int(a.trim_prefix("--step="))
		elif a.begins_with("--png="): png = a.trim_prefix("--png=")
		elif a.begins_with("--small="): small = int(a.trim_prefix("--small="))
		elif a.begins_with("--biome-scale="): WorldGenerator.biome_scale = int(a.trim_prefix("--biome-scale="))
	var g := WorldGenerator.new(seed_value, GameData.load_json("res://data/world_gen.json"))
	var n := size / step
	var t0 := Time.get_ticks_msec()
	var tiles := PackedByteArray()
	tiles.resize(n * n)
	var img := Image.create(n, n, false, Image.FORMAT_RGB8)
	var cols := [Color("86a85c"), Color("4d7078"), Color("d2bf86")]
	for y in n:
		for x in n:
			var c := Vector2i(x * step - size / 2, y * step - size / 2)
			var t := g.natural_tile(c)
			tiles[y * n + x] = t
			var col: Color = cols[g.biome_at(c)]
			var z := g.mountains.zone(c)
			if z >= 1:
				col = col.darkened(0.25)
			match t:
				WorldGenerator.Tile.ROCK:
					col = Color("5a5a5e") if z < 3 else Color("8a8a90")
				WorldGenerator.Tile.WATER:
					col = Color("2f5e9a")
				WorldGenerator.Tile.MARSH:
					col = Color("3f8a8a")
				WorldGenerator.Tile.SAND:
					col = col.lerp(Color("e8dca8"), 0.5)
			img.set_pixel(x, y, col)
	var ms := Time.get_ticks_msec() - t0
	var counts := {}
	for v in tiles:
		counts[v] = int(counts.get(v, 0)) + 1
	var area := float(step * step)
	var water := int(counts.get(WorldGenerator.Tile.WATER, 0))
	# Water components (4-connected on the sample grid).
	var comp := _components(tiles, n, [WorldGenerator.Tile.WATER])
	var small_area := 0.0
	var big_area := 0.0
	var small_n := 0
	var big_n := 0
	var sizes: Array[float] = []
	for c: Dictionary in comp:
		var a: float = c["count"] * area
		if a < small:
			small_area += a
			small_n += 1
		else:
			big_area += a
			big_n += 1
			sizes.append(2.0 * sqrt(a / PI))
	sizes.sort()
	print("seed %d scale %d: %d x %d tiles (step %d), %d natural_tile calls in %d ms (%.1f us each)" % [seed_value, WorldGenerator.biome_scale, size, size, step, n * n, ms, 1000.0 * ms / (n * n)])
	print("  water %.2f%% of tiles, marsh %.2f%%, sand %.2f%%, rock %.2f%%" % [100.0 * water / (n * n), 100.0 * int(counts.get(WorldGenerator.Tile.MARSH, 0)) / (n * n), 100.0 * int(counts.get(WorldGenerator.Tile.SAND, 0)) / (n * n), 100.0 * int(counts.get(WorldGenerator.Tile.ROCK, 0)) / (n * n)])
	print("  water bodies under %d tiles^2: %d (%.0f tiles^2 = %.2f%% of the map); larger: %d (equivalent diameters %s)" % [small, small_n, small_area, 100.0 * small_area / (size * size), big_n, sizes.map(func(v: float) -> int: return int(v))])
	# Land (not water, not rock) components.
	var land := _components(tiles, n, [WorldGenerator.Tile.GRASS, WorldGenerator.Tile.TALL_GRASS, WorldGenerator.Tile.SAND, WorldGenerator.Tile.TREE, WorldGenerator.Tile.MARSH, WorldGenerator.Tile.OUTCROP])
	var big_land := []
	for c: Dictionary in land:
		if c["count"] * area >= 60000.0:
			big_land.append(int(c["count"] * area / 1000.0))
	big_land.sort()
	print("  land components >= 60,000 tiles^2: %d (k tiles^2: %s); home component holds %.1f%% of those" % [big_land.size(), big_land, _home_share(land, n, area)])
	# Land pieces other than the home one: where, how big, and what walls them in (water or rock).
	for c: Dictionary in land:
		if c["count"] * area < 60000.0 or (c["cells"] as PackedInt32Array).has((n / 2) * n + n / 2):
			continue
		var cells: PackedInt32Array = c["cells"]
		var sum := Vector2.ZERO
		var wet := 0
		var dry := 0
		for i in cells:
			sum += Vector2(i % n, i / n)
			for nb in [i - 1, i + 1, i - n, i + n]:
				if nb >= 0 and nb < n * n:
					if tiles[nb] == WorldGenerator.Tile.WATER:
						wet += 1
					elif tiles[nb] == WorldGenerator.Tile.ROCK:
						dry += 1
		var mid := sum / cells.size()
		print("  island: %.0f k tiles^2 at (%d, %d), walled by water %d / rock %d sample edges" % [cells.size() * area / 1000.0, int(mid.x * step - size / 2), int(mid.y * step - size / 2), wet, dry])
	if png != "":
		for dy in range(-3, 4):
			for dx in range(-3, 4):
				img.set_pixel(n / 2 + dx, n / 2 + dy, Color("e02020"))
		for x in range(20, 20 + 1600 / step):
			for t in 4:
				img.set_pixel(x, n - 24 + t, Color.BLACK)
		var path := ProjectSettings.globalize_path(png) if png.begins_with("res://") else png
		DirAccess.make_dir_recursive_absolute(path.get_base_dir())
		img.save_png(path)
		print("  -> " + path)
	quit()


func _components(tiles: PackedByteArray, n: int, kinds: Array) -> Array:
	var seen := PackedByteArray()
	seen.resize(n * n)
	var out: Array = []
	for start in n * n:
		if seen[start] == 1 or not kinds.has(int(tiles[start])):
			continue
		var stack := PackedInt32Array([start])
		seen[start] = 1
		var cnt := 0
		var cells := PackedInt32Array()
		while not stack.is_empty():
			var i: int = stack[stack.size() - 1]
			stack.resize(stack.size() - 1)
			cnt += 1
			cells.append(i)
			var x := i % n
			var y := i / n
			if x > 0 and seen[i - 1] == 0 and kinds.has(int(tiles[i - 1])):
				seen[i - 1] = 1
				stack.append(i - 1)
			if x < n - 1 and seen[i + 1] == 0 and kinds.has(int(tiles[i + 1])):
				seen[i + 1] = 1
				stack.append(i + 1)
			if y > 0 and seen[i - n] == 0 and kinds.has(int(tiles[i - n])):
				seen[i - n] = 1
				stack.append(i - n)
			if y < n - 1 and seen[i + n] == 0 and kinds.has(int(tiles[i + n])):
				seen[i + n] = 1
				stack.append(i + n)
		out.append({"count": cnt, "cells": cells})
	return out


func _home_share(land: Array, n: int, area: float) -> float:
	var home := (n / 2) * n + n / 2
	var total := 0.0
	var mine := 0.0
	for c: Dictionary in land:
		if c["count"] * area < 60000.0:
			continue
		total += c["count"]
		if (c["cells"] as PackedInt32Array).has(home):
			mine = c["count"]
	return 100.0 * mine / maxf(1.0, total)
