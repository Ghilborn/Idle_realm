extends SceneTree
## Overview picture of the road network of a seed (data/roads.json): the land, the cities, and every
## road cell by kind. Routes every region of the picture, so it takes a while.
##   Godot --headless --path . --script res://tools/map_roads.gd -- --seed=7 [--size=4400] [--px=2] [--out=path.png]
## Colours: trade roads orange (3 wide), roads yellow (2), paths cyan (1); cities squares by kind
## (port blue, mining orange-brown, market magenta), the home city a white square.

const CITY_COL := {"port": Color(0.25, 0.45, 1.0), "mining": Color(1.0, 0.55, 0.1), "market": Color(0.95, 0.3, 0.95)}
const BIOME_COL := [Color("6f9a4a"), Color("3f6b34"), Color("8a8a5a"), Color("4f6a55"), Color("5a5048"), Color("777777"), Color("8fb85a"), Color("c8b47a")]
const KIND_COL := [Color(0, 0, 0), Color(0.2, 0.95, 1.0), Color(1.0, 0.95, 0.2), Color(1.0, 0.45, 0.05)]


func _init() -> void:
	var seed_value := 7
	var size := 4400
	var px := 2
	var out := "res://docs/plans/img/roads_seed7.png"
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seed="): seed_value = int(a.trim_prefix("--seed="))
		elif a.begins_with("--size="): size = int(a.trim_prefix("--size="))
		elif a.begins_with("--px="): px = maxi(1, int(a.trim_prefix("--px=")))
		elif a.begins_with("--out="): out = a.trim_prefix("--out=")
	var t0 := Time.get_ticks_msec()
	var g := WorldGenerator.new(seed_value, GameData.load_json("res://data/world_gen.json"))
	var n := size / px
	var half := size / 2
	var img := Image.create(n, n, false, Image.FORMAT_RGB8)
	var step := maxi(px, 4)
	for y in range(0, n, maxi(1, step / px)):
		for x in range(0, n, maxi(1, step / px)):
			var c := Vector2i(x * px - half, y * px - half)
			var col: Color
			match g.natural_ground(c):
				WorldGenerator.Tile.WATER: col = Color("2f5f9f")
				WorldGenerator.Tile.ROCK: col = Color("4a4a4a")
				_: col = BIOME_COL[g.biome_at(c)].darkened(0.25)
			for dy in maxi(1, step / px):
				for dx in maxi(1, step / px):
					if x + dx < n and y + dy < n:
						img.set_pixel(x + dx, y + dy, col)
	var size_r := g.pois.region
	var r0 := g.pois.region_of(Vector2i(-half, -half))
	var r1 := g.pois.region_of(Vector2i(half - 1, half - 1))
	var counts := [0, 0, 0, 0]
	for ry in range(r0.y, r1.y + 1):
		for rx in range(r0.x, r1.x + 1):
			var rect := Rect2i(Vector2i(rx, ry) * size_r, Vector2i(size_r, size_r))
			for c in g.roads.cells_in(rect):
				var k := g.roads.kind_at(c)
				if k == 0:
					continue
				counts[k] += 1
	# Paint after everything is routed (so the cells of neighbouring regions are all there).
	for ry in range(r0.y, r1.y + 1):
		for rx in range(r0.x, r1.x + 1):
			var rect := Rect2i(Vector2i(rx, ry) * size_r, Vector2i(size_r, size_r))
			for c in g.roads.cells_in(rect):
				var k := g.roads.kind_at(c)
				if k > 0:
					var p := (c + Vector2i(half, half)) / px
					if p.x >= 0 and p.y >= 0 and p.x < n and p.y < n and (k >= 3 or img.get_pixelv(p) != KIND_COL[3]):
						img.set_pixelv(p, KIND_COL[k])
	for cp in g.sites.city_plans_in(Rect2i(-half, -half, size, size)):
		_box(img, ((cp["rect"] as Rect2i).position + Vector2i(half, half)) / px, ((cp["rect"] as Rect2i).end + Vector2i(half, half)) / px, CITY_COL[cp["kind"]])
	_box(img, (g.town.clearing.position + Vector2i(half, half)) / px, (g.town.clearing.end + Vector2i(half, half)) / px, Color.WHITE)
	var path := ProjectSettings.globalize_path(out) if out.begins_with("res://") else out
	DirAccess.make_dir_recursive_absolute(path.get_base_dir())
	img.save_png(path)
	var kinds := {}
	for l in g.roads.links:
		kinds[l["kind"]] = int(kinds.get(l["kind"], 0)) + 1
	print("Roads, seed %d, %d x %d tiles (1 px = %d tiles): cells path %d road %d trade %d; links %s -> %s (%d ms)" % [
		seed_value, size, size, px, counts[1], counts[2], counts[3], kinds, path, Time.get_ticks_msec() - t0])
	quit()


static func _box(img: Image, a: Vector2i, b: Vector2i, col: Color) -> void:
	for y in range(a.y, b.y + 1):
		for x in range(a.x, b.x + 1):
			if x >= 0 and y >= 0 and x < img.get_width() and y < img.get_height() and (x <= a.x + 1 or x >= b.x - 1 or y <= a.y + 1 or y >= b.y - 1):
				img.set_pixel(x, y, col)
