extends SceneTree
## Overview picture of the road network of a seed (data/roads.json): the land, the cities, and every
## road cell by kind. Routes every region of the picture, so it takes a while.
##   Godot --headless --path . --script res://tools/map_roads.gd -- --seed=7 [--size=4400] [--px=2] [--out=path.png]
## Colours: trade roads orange (3 wide), roads yellow (2), paths cyan (1); cities squares by kind
## (port blue, mining orange-brown, market magenta), the home city a white square.
## --preview: the world overview for the owner: biomes (muted), mountains grey, lakes and rivers blue (marsh teal,
## sand pale), roads as above, cities as squares and the towns (towns v2) as round markers coloured by shape, with
## a legend and a 1,600-tile scale bar.
##   ... -- --seed=7 --size=8000 --px=4 --preview --out=res://docs/plans/img/world_preview_seed7.png
##   zoom: --size=2000 --px=1 --preview --centre=0,0 (the markers and lines are drawn bigger)

const CITY_COL := {"port": Color(0.25, 0.45, 1.0), "mining": Color(1.0, 0.55, 0.1), "market": Color(0.95, 0.3, 0.95)}
const BIOME_COL := [Color("6f9a4a"), Color("3f6b34"), Color("8a8a5a"), Color("4f6a55"), Color("5a5048"), Color("777777"), Color("8fb85a"), Color("c8b47a")]
const PREVIEW_BIOME := [Color("86a85c"), Color("4d7078"), Color("d2bf86")]
const TOWN_COL := {"trader": Color(1.0, 0.9, 0.2), "crossroads": Color(1.0, 0.25, 0.25), "tjunction": Color(0.75, 0.3, 1.0), "yjunction": Color(0.15, 1.0, 0.6), "lakefront": Color(0.3, 0.95, 1.0), "mining": Color(1.0, 0.55, 0.1)}
const TOWN_NAMES := {"trader": "trader", "crossroads": "crossroads", "tjunction": "T-junction", "yjunction": "Y-junction", "lakefront": "lakefront", "mining": "mining"}
const KIND_COL := [Color(0, 0, 0), Color(0.2, 0.95, 1.0), Color(1.0, 0.95, 0.2), Color(1.0, 0.45, 0.05)]


func _init() -> void:
	var seed_value := 7
	var size := 4400
	var px := 2
	var out := "res://docs/plans/img/roads_seed7.png"
	var preview := false
	var centre := Vector2i.ZERO
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seed="): seed_value = int(a.trim_prefix("--seed="))
		elif a.begins_with("--size="): size = int(a.trim_prefix("--size="))
		elif a.begins_with("--px="): px = maxi(1, int(a.trim_prefix("--px=")))
		elif a.begins_with("--out="): out = a.trim_prefix("--out=")
		elif a == "--preview": preview = true
		elif a.begins_with("--centre="):
			var cc := a.trim_prefix("--centre=").split(",")
			centre = Vector2i(int(cc[0]), int(cc[1]))
	BuildingShape.set_layout_version(BuildingShape.CURRENT)
	var t0 := Time.get_ticks_msec()
	var g := WorldGenerator.new(seed_value, GameData.load_json("res://data/world_gen.json"))
	var n := size / px
	var half := size / 2
	var img := Image.create(n, n, false, Image.FORMAT_RGB8)
	var step := maxi(px, 2 if preview else 4)
	for y in range(0, n, maxi(1, step / px)):
		for x in range(0, n, maxi(1, step / px)):
			var c := Vector2i(x * px - half, y * px - half) + centre
			var col: Color
			if preview:
				col = _land(g, c)
			else:
				match g.natural_ground(c):
					WorldGenerator.Tile.WATER: col = Color("2f5f9f")
					WorldGenerator.Tile.ROCK: col = Color("4a4a4a")
					_: col = BIOME_COL[g.biome_at(c)].darkened(0.25)
			for dy in maxi(1, step / px):
				for dx in maxi(1, step / px):
					if x + dx < n and y + dy < n:
						img.set_pixel(x + dx, y + dy, col)
	var size_r := g.pois.region
	var r0 := g.pois.region_of(Vector2i(-half, -half) + centre)
	var r1 := g.pois.region_of(Vector2i(half - 1, half - 1) + centre)
	var counts := [0, 0, 0, 0]
	for ry in range(r0.y, r1.y + 1):
		for rx in range(r0.x, r1.x + 1):
			var rect := Rect2i(Vector2i(rx, ry) * size_r, Vector2i(size_r, size_r))
			for c in g.roads.cells_in(rect):
				var k := g.roads.kind_at(c)
				if k == 0:
					continue
				counts[k] += 1
	# Paint after everything is routed (so the cells of neighbouring regions are all there). The preview draws the
	# lines thicker so that they show at 4 tiles to a pixel.
	var thick := 1 if (not preview or px <= 1) else 2
	for ry in range(r0.y, r1.y + 1):
		for rx in range(r0.x, r1.x + 1):
			var rect := Rect2i(Vector2i(rx, ry) * size_r, Vector2i(size_r, size_r))
			for c in g.roads.cells_in(rect):
				var k := g.roads.kind_at(c)
				if k > 0:
					var p := (c - centre + Vector2i(half, half)) / px
					if p.x >= 0 and p.y >= 0 and p.x < n and p.y < n and (k >= 3 or img.get_pixelv(p) != KIND_COL[3]):
						if preview and k < 2 and px > 1:
							continue  # (paths are too fine for the 8,000-tile overview)
						for dy in thick:
							for dx in thick:
								if p.x + dx < n and p.y + dy < n:
									img.set_pixel(p.x + dx, p.y + dy, KIND_COL[k])
	var area := Rect2i(Vector2i(-half, -half) + centre, Vector2i(size, size))
	for cp in g.sites.city_plans_in(area):
		_box(img, ((cp["rect"] as Rect2i).position - centre + Vector2i(half, half)) / px, ((cp["rect"] as Rect2i).end - centre + Vector2i(half, half)) / px, CITY_COL[cp["kind"]], 3 if preview else 2)
	_box(img, (g.town.clearing.position - centre + Vector2i(half, half)) / px, (g.town.clearing.end - centre + Vector2i(half, half)) / px, Color.WHITE, 3 if preview else 2)
	var shown := {}
	if preview:
		var r := 7 if px > 1 else 12
		for tp in g.sites.town_plans_in(area):
			var sh := String(tp.get("shape", "trader"))
			shown[sh] = int(shown.get(sh, 0)) + 1
			var p := ((tp["center"] as Vector2i) - centre + Vector2i(half, half)) / px
			_disc(img, p, r, Color.BLACK)
			_disc(img, p, r - 2, TOWN_COL.get(sh, Color.WHITE))
		_legend(img, shown, px)
		for x in range(20, 20 + 1600 / px):
			for t in 4:
				img.set_pixel(x, n - 24 + t, Color.BLACK)
	var path := ProjectSettings.globalize_path(out) if out.begins_with("res://") else out
	DirAccess.make_dir_recursive_absolute(path.get_base_dir())
	img.save_png(path)
	var kinds := {}
	for l in g.roads.links:
		kinds[l["kind"]] = int(kinds.get(l["kind"], 0)) + 1
	print("Roads, seed %d, %d x %d tiles (1 px = %d tiles): cells path %d road %d trade %d; links %s; towns %s -> %s (%d ms)" % [
		seed_value, size, size, px, counts[1], counts[2], counts[3], kinds, shown, path, Time.get_ticks_msec() - t0])
	quit()


## The land for the preview: biome colour, water, marsh, sand, mountains.
static func _land(g: WorldGenerator, c: Vector2i) -> Color:
	var t := g.natural_tile(c)
	var col: Color = PREVIEW_BIOME[g.biome_at(c)]
	var z := g.mountains.zone(c)
	if z >= 1:
		col = col.darkened(0.25)
	match t:
		WorldGenerator.Tile.ROCK:
			return Color("5a5a5e") if z < 3 else Color("8a8a90")
		WorldGenerator.Tile.WATER:
			return Color("2f5e9a")
		WorldGenerator.Tile.MARSH:
			return Color("3f8a8a")
		WorldGenerator.Tile.SAND:
			return col.lerp(Color("e8dca8"), 0.5)
	return col


static func _disc(img: Image, p: Vector2i, r: int, col: Color) -> void:
	for dy in range(-r, r + 1):
		for dx in range(-r, r + 1):
			if dx * dx + dy * dy <= r * r and p.x + dx >= 0 and p.y + dy >= 0 and p.x + dx < img.get_width() and p.y + dy < img.get_height():
				img.set_pixel(p.x + dx, p.y + dy, col)


## A small legend, top left: the towns' shapes (only those shown), the cities, the roads.
static func _legend(img: Image, shown: Dictionary, px: int) -> void:
	var rows: Array = []
	for sh: String in TOWN_NAMES:
		if shown.has(sh):
			rows.append([TOWN_COL[sh], "%s town (%d)" % [TOWN_NAMES[sh], shown[sh]], true])
	rows.append([Color.WHITE, "home city", false])
	rows.append([CITY_COL["port"], "port city", false])
	rows.append([CITY_COL["mining"], "mining city", false])
	rows.append([CITY_COL["market"], "market city", false])
	rows.append([KIND_COL[3], "trade road", false])
	rows.append([KIND_COL[2], "road", false])
	var f := ThemeDB.fallback_font
	var line_h := 22
	var w := 230
	var h := rows.size() * line_h + 12
	var bg := Color(0, 0, 0, 0.72)
	for y in range(8, 8 + h):
		for x in range(8, 8 + w):
			if x < img.get_width() and y < img.get_height():
				img.set_pixel(x, y, img.get_pixel(x, y).lerp(bg, 0.72))
	var yy := 20
	for r: Array in rows:
		if r[2]:
			_disc(img, Vector2i(24, yy), 7, Color.BLACK)
			_disc(img, Vector2i(24, yy), 5, r[0])
		else:
			for dy in range(-5, 6):
				for dx in range(-5, 6):
					img.set_pixel(19 + dx + 5, yy + dy, r[0])
		_text(img, f, Vector2i(42, yy + 5), String(r[1]))
		yy += line_h


## Draws a line of text into the image with the fallback font (glyph bitmaps via a temporary Image per character).
static func _text(img: Image, f: Font, at: Vector2i, text: String) -> void:
	# A tiny 5x7 bitmap font for the characters the legend needs.
	var x := at.x
	for ch in text.to_upper():
		var rows: Array = FONT.get(ch, [])
		if rows.is_empty():
			x += 4
			continue
		for ry in rows.size():
			for rx in 5:
				if (int(rows[ry]) >> (4 - rx)) & 1 == 1:
					var px_ := x + rx
					var py_ := at.y - 7 + ry
					if px_ < img.get_width() and py_ < img.get_height():
						img.set_pixel(px_, py_, Color.WHITE)
		x += 6


const FONT := {
	"A": [14, 17, 17, 31, 17, 17, 17], "B": [30, 17, 17, 30, 17, 17, 30], "C": [14, 17, 16, 16, 16, 17, 14], "D": [30, 17, 17, 17, 17, 17, 30],
	"E": [31, 16, 16, 30, 16, 16, 31], "F": [31, 16, 16, 30, 16, 16, 16], "G": [14, 17, 16, 23, 17, 17, 15], "H": [17, 17, 17, 31, 17, 17, 17],
	"I": [14, 4, 4, 4, 4, 4, 14], "J": [7, 2, 2, 2, 2, 18, 12], "K": [17, 18, 20, 24, 20, 18, 17], "L": [16, 16, 16, 16, 16, 16, 31],
	"M": [17, 27, 21, 21, 17, 17, 17], "N": [17, 25, 21, 19, 17, 17, 17], "O": [14, 17, 17, 17, 17, 17, 14], "P": [30, 17, 17, 30, 16, 16, 16],
	"Q": [14, 17, 17, 17, 21, 18, 13], "R": [30, 17, 17, 30, 20, 18, 17], "S": [15, 16, 16, 14, 1, 1, 30], "T": [31, 4, 4, 4, 4, 4, 4],
	"U": [17, 17, 17, 17, 17, 17, 14], "V": [17, 17, 17, 17, 17, 10, 4], "W": [17, 17, 17, 21, 21, 27, 17], "X": [17, 17, 10, 4, 10, 17, 17],
	"Y": [17, 17, 10, 4, 4, 4, 4], "Z": [31, 1, 2, 4, 8, 16, 31], "0": [14, 17, 19, 21, 25, 17, 14], "1": [4, 12, 4, 4, 4, 4, 14],
	"2": [14, 17, 1, 2, 4, 8, 31], "3": [30, 1, 1, 14, 1, 1, 30], "4": [2, 6, 10, 18, 31, 2, 2], "5": [31, 16, 30, 1, 1, 17, 14],
	"6": [6, 8, 16, 30, 17, 17, 14], "7": [31, 1, 2, 4, 8, 8, 8], "8": [14, 17, 17, 14, 17, 17, 14], "9": [14, 17, 17, 15, 1, 2, 12],
	"-": [0, 0, 0, 31, 0, 0, 0], "(": [2, 4, 8, 8, 8, 4, 2], ")": [8, 4, 2, 2, 2, 4, 8],
}


static func _box(img: Image, a: Vector2i, b: Vector2i, col: Color, thick: int = 2) -> void:
	for y in range(a.y, b.y + 1):
		for x in range(a.x, b.x + 1):
			if x >= 0 and y >= 0 and x < img.get_width() and y < img.get_height() and (x <= a.x + thick - 1 or x >= b.x - (thick - 1) or y <= a.y + thick - 1 or y >= b.y - (thick - 1)):
				img.set_pixel(x, y, col)
