extends SceneTree
## Overview picture of where settlements go (roadmap 14.10): the land (water, mountains, biomes),
## the home city, the extra cities (squares, by kind) and the planned villages (dots, by kind),
## from plans only (nothing is laid out). Writes docs/mockups/world_sites.png by default.
##   Godot --headless --path . --script res://tools/map_world_sites.gd -- --seed=7 [--size=8000] [--px=16] [--out=path.png]
## Colours: villages fishing = cyan, mining = red, farming = yellow, crossroads = white
## (extra villages have a dark ring); cities port = blue, mining = orange, market = magenta;
## home city = big white square.

const KIND_COL := {"fishing": Color(0.3, 0.95, 1.0), "mining": Color(1.0, 0.3, 0.25), "farming": Color(1.0, 0.9, 0.3), "crossroads": Color(1, 1, 1)}
const CITY_COL := {"port": Color(0.25, 0.45, 1.0), "mining": Color(1.0, 0.55, 0.1), "market": Color(0.95, 0.3, 0.95)}
const BIOME_COL := [Color("6f9a4a"), Color("3f6b34"), Color("8a8a5a"), Color("4f6a55"), Color("5a5048"), Color("777777"), Color("8fb85a"), Color("c8b47a")]


func _init() -> void:
	var seed_value := 7
	var size := 8000
	var px := 16
	var out := "res://docs/mockups/world_sites.png"
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seed="): seed_value = int(a.trim_prefix("--seed="))
		elif a.begins_with("--size="): size = int(a.trim_prefix("--size="))
		elif a.begins_with("--px="): px = maxi(2, int(a.trim_prefix("--px=")))
		elif a.begins_with("--out="): out = a.trim_prefix("--out=")
	var t0 := Time.get_ticks_msec()
	var g := WorldGenerator.new(seed_value, GameData.load_json("res://data/world_gen.json"))
	var n := size / px
	var img := Image.create(n, n, false, Image.FORMAT_RGB8)
	var half := size / 2
	for y in n:
		for x in n:
			var c := Vector2i(x * px - half, y * px - half)
			var col: Color
			match g.natural_ground(c):
				WorldGenerator.Tile.WATER: col = Color("2f5f9f")
				WorldGenerator.Tile.ROCK: col = Color("4a4a4a")
				_: col = BIOME_COL[g.biome_at(c)]
			img.set_pixel(x, y, col)
	var to_px := func(c: Vector2i) -> Vector2i: return (c + Vector2i(half, half)) / px
	# Villages, from the regions' plans.
	var region := g.pois.region
	var kinds := {}
	var extra := 0
	var r0 := g.pois.region_of(Vector2i(-half, -half))
	var r1 := g.pois.region_of(Vector2i(half - 1, half - 1))
	for ry in range(r0.y, r1.y + 1):
		for rx in range(r0.x, r1.x + 1):
			var r := Vector2i(rx, ry)
			if g.pois._near_city(r) or r == g.pois.beginner_region():
				continue
			var ro := g.pois.rolled(r)
			var v := {}
			if ro["type"] == "village":
				v = {"center": ro["center"], "kind": g.sites.village_kind(ro["center"]), "extra": false}
				if v["kind"] == "":
					v["kind"] = "crossroads"
			elif bool(ro["nothing"]):
				var ev := g.pois._extra_village_site(r)
				if not ev.is_empty():
					v = {"center": ev["center"], "kind": ev["kind"], "extra": true}
			if v.is_empty():
				continue
			kinds[v["kind"]] = int(kinds.get(v["kind"], 0)) + 1
			if v["extra"]:
				extra += 1
			var p: Vector2i = to_px.call(v["center"])
			_dot(img, p, 3 if px <= 16 else 2, Color(0.1, 0.1, 0.1) if v["extra"] else KIND_COL[v["kind"]])
			_dot(img, p, 2 if px <= 16 else 1, KIND_COL[v["kind"]])
	# Cities.
	var cities := g.sites.city_plans_in(Rect2i(-half, -half, size, size))
	var ck := {}
	for cp in cities:
		ck[cp["kind"]] = int(ck.get(cp["kind"], 0)) + 1
		var rect: Rect2i = cp["rect"]
		_box(img, to_px.call(rect.position), to_px.call(rect.end), CITY_COL[cp["kind"]])
	# Highways (straight lines between the joined cities, from plans; the real roads wind).
	var hw_n := 0
	for hw in g.sites.highways_near(Rect2i(-half, -half, size, size)):
		var pa: Vector2i = to_px.call(hw["a"]["center"])
		var pb: Vector2i = to_px.call(hw["b"]["center"])
		var steps := maxi(absi(pb.x - pa.x), absi(pb.y - pa.y))
		for i in steps + 1:
			var q := Vector2i(Vector2(pa).lerp(Vector2(pb), float(i) / maxf(1.0, steps)).round())
			if q.x >= 0 and q.y >= 0 and q.x < n and q.y < n:
				img.set_pixelv(q, Color(1, 1, 1))
		hw_n += 1
	print("  %d highways" % hw_n)
	_box(img, to_px.call(g.town.clearing.position), to_px.call(g.town.clearing.end), Color(1, 1, 1))
	var path := ProjectSettings.globalize_path(out) if out.begins_with("res://") else out
	DirAccess.make_dir_recursive_absolute(path.get_base_dir())
	img.save_png(path)
	print("World sites, seed %d, %d x %d tiles (1 px = %d tiles): %d extra cities %s, %d villages %s (%d extra) -> %s (%d ms)" % [
		seed_value, size, size, px, cities.size(), ck, int(kinds.values().reduce(func(a, b): return a + b, 0)), kinds, extra, path, Time.get_ticks_msec() - t0])
	for cp in cities:
		print("  %s (%s) at %s, %.0f tiles from home" % [cp["name"], cp["kind"], cp["center"], Vector2(cp["center"] as Vector2i).length()])
	quit()


static func _dot(img: Image, p: Vector2i, r: int, col: Color) -> void:
	for dy in range(-r, r + 1):
		for dx in range(-r, r + 1):
			var q := p + Vector2i(dx, dy)
			if dx * dx + dy * dy <= r * r and q.x >= 0 and q.y >= 0 and q.x < img.get_width() and q.y < img.get_height():
				img.set_pixelv(q, col)


static func _box(img: Image, a: Vector2i, b: Vector2i, col: Color) -> void:
	for y in range(a.y, b.y + 1):
		for x in range(a.x, b.x + 1):
			if x >= 0 and y >= 0 and x < img.get_width() and y < img.get_height() and (x <= a.x + 1 or x >= b.x - 1 or y <= a.y + 1 or y >= b.y - 1):
				img.set_pixel(x, y, col)
