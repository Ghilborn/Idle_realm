extends SceneTree
## Top-down mock-up of a SettlementLayout as a PNG (one block of pixels per tile, legend below):
##   Godot --headless --path . --script res://tools/map_settlement.gd -- --seed=1 --tier=city
##       --site=plain|river|coast|hill|mountain --out=A:/IdleRealm/docs/mockups/towns/x.png --scale=4
##   --verbose: timings, districts, coverage, unbuilt share, main-street frontage, mud by distance.
##   --layout=9: the towns of that layout version.
##   --light: the light plan of version 9 (LightPlan): strong lights as rings, the square white, weak ones small, street lamps as dots.
##   --value: land value overlay (SettlementLayout.land_value: dark = cheap, bright = prime).
##   --site=world: the home city of world seed --seed as the game lays it out (its site sampled
##   from the world, SiteSampler); with --tier=village, the nearest village to the origin.
## --site=overview [--size=5600 --px=3]: the world with its trade roads (orange), cities (squares by kind,
## the home city white) and towns (white squares with a red centre), written to --out.
## Tiers: city, village, town (--axis=x|y: the road's direction through a synthetic site; --site=world
## shows the nearest planned town to the origin, or --town=N the N-th, its axis from the trade road). Small maps are scaled up so the picture is at least 760 px wide.

const K := SettlementLayout.Kind

const GRASS := Color8(92, 138, 66)
const STREET_COLOURS := {
	K.WATER: Color8(48, 96, 168), K.ROCK: Color8(112, 102, 92), K.WALL: Color8(48, 48, 54),
	K.GATE: Color8(214, 120, 34), K.MAIN: Color8(232, 206, 150), K.SIDE: Color8(204, 182, 140),
	K.ALLEY: Color8(150, 128, 98), K.PLAZA: Color8(196, 196, 186), K.DOCK: Color8(120, 78, 40),
	K.BRIDGE: Color8(150, 100, 54), K.MINE: Color8(15, 15, 15), K.TOWER: Color8(86, 82, 92),
	K.WATER_GATE: Color8(36, 52, 84),
}
const GARDEN := Color8(64, 170, 70)
const MUD := Color8(122, 96, 64)
const PORCH := Color8(226, 160, 92)
const GATEHOUSE := Color8(255, 150, 40)
const CROPS := {"wheat": Color8(222, 192, 84), "corn": Color8(176, 196, 60), "vegetables": Color8(70, 150, 72)}
const DISTRICT_COLOURS := {
	"castle": Color8(170, 120, 224), "market": Color8(244, 170, 56), "guilds": Color8(84, 160, 234),
	"professions": Color8(206, 108, 66), "smelly": Color8(140, 104, 36), "garden": Color8(80, 210, 120),
	"residential": Color8(210, 184, 170), "slums": Color8(120, 100, 90), "docks": Color8(30, 180, 150),
	"mine": Color8(96, 110, 128), "village": Color8(214, 178, 120), "farmland": Color8(200, 190, 110),
}
const LANDMARK := Color8(236, 40, 200)
const DOOR := Color8(255, 240, 60)
const HITCH := Color8(200, 20, 20)
const FOUNTAIN := Color8(60, 226, 236)
const OUTLINE := Color8(24, 18, 18)

## 3x5 pixel font.
const GLYPHS := {
	"A": "010101111101101", "B": "110101110101110", "C": "011100100100011", "D": "110101101101110",
	"E": "111100110100111", "F": "111100110100100", "G": "011100101101011", "H": "101101111101101",
	"I": "111010010010111", "J": "001001001101010", "K": "101101110101101", "L": "100100100100111",
	"M": "101111111101101", "N": "110101101101101", "O": "010101101101010", "P": "110101110100100",
	"Q": "010101101110011", "R": "110101110101101", "S": "011100010001110", "T": "111010010010010",
	"U": "101101101101111", "V": "101101101101010", "W": "101101111111101", "X": "101101010101101",
	"Y": "101101010010010", "Z": "111001010100111", "0": "111101101101111", "1": "010110010010111",
	"2": "110001010100111", "3": "110001010001110", "4": "101101111001001", "5": "111100110001110",
	"6": "011100111101111", "7": "111001010010010", "8": "111101111101111", "9": "111101111001110",
	"-": "000000111000000", ".": "000000000000010", "/": "001001010100100", ":": "000010000010000",
	"=": "000111000111000", "(": "010100100100010", ")": "010001001001010", "+": "000010111010000",
	" ": "000000000000000",
}

var img: Image
var s := 4
var lay: SettlementLayout
var value_overlay := false
var light_overlay := false
var extra_label := ""


func _init() -> void:
	var seed_value := 1
	var tier := "city"
	var site_kind := "plain"
	var out := ""
	var axis := "x"
	var town_nth := 0
	var shape := "trader"
	var side := 1
	var fwd := 1
	var pick_shape := ""
	var plan_area := 9000
	var label := ""
	var size_world := 5600
	var px_world := 3
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seed="):
			seed_value = int(a.trim_prefix("--seed="))
		elif a.begins_with("--layout="):
			BuildingShape.set_layout_version(int(a.trim_prefix("--layout=")))
		elif a.begins_with("--tier="):
			tier = a.trim_prefix("--tier=")
		elif a.begins_with("--site="):
			site_kind = a.trim_prefix("--site=")
		elif a.begins_with("--out="):
			out = a.trim_prefix("--out=")
		elif a.begins_with("--axis="):
			axis = a.trim_prefix("--axis=")
		elif a.begins_with("--size="):
			size_world = int(a.trim_prefix("--size="))
		elif a.begins_with("--px="):
			px_world = maxi(1, int(a.trim_prefix("--px=")))
		elif a.begins_with("--shape="):
			shape = a.trim_prefix("--shape=")
		elif a.begins_with("--side="):
			side = int(a.trim_prefix("--side="))
		elif a.begins_with("--fwd="):
			fwd = int(a.trim_prefix("--fwd="))
		elif a.begins_with("--area="):
			plan_area = int(a.trim_prefix("--area="))
		elif a.begins_with("--pick="):
			pick_shape = a.trim_prefix("--pick=")
		elif a.begins_with("--label="):
			label = a.trim_prefix("--label=")
		elif a.begins_with("--town="):
			town_nth = int(a.trim_prefix("--town="))
		elif a == "--value":
			value_overlay = true
		elif a == "--light":
			light_overlay = true
		elif a.begins_with("--scale="):
			s = maxi(1, int(a.trim_prefix("--scale=")))
	if out == "":
		out = "user://settlement_%s_%s_%d.png" % [tier, site_kind, seed_value]
	var data := GameData.load_json("res://data/settlements.json")
	if tier == "town":
		data = SettlementLayout.town_data(data, {"axis": axis, "shape": shape, "side": side, "fwd": fwd})
	if site_kind == "overview":
		_overview(seed_value, size_world, px_world, out)
		quit()
		return
	if site_kind == "world" and tier == "town":
		var g := WorldGenerator.new(seed_value, GameData.load_json("res://data/world_gen.json"))
		var plans := g.sites.town_plans_in(Rect2i(-plan_area, -plan_area, plan_area * 2, plan_area * 2))
		plans.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return Vector2(a["center"]).length() < Vector2(b["center"]).length())
		if plans.is_empty():
			print("no town planned within 9000 tiles of the origin")
			quit(1)
			return
		if pick_shape != "":
			plans = plans.filter(func(p: Dictionary) -> bool: return String(p.get("shape", "trader")) == pick_shape)
			if plans.is_empty():
				print("no %s town planned within 9000 tiles of the origin" % pick_shape)
				quit(1)
				return
		var plan: Dictionary = plans[mini(town_nth, plans.size() - 1)]
		print("town %s at %s (axis %s, shape %s, pair %s)" % [plan["name"], plan["center"], plan["axis"], plan.get("shape", "trader"), plan["pair"]])
		if label == "":
			label = "%s (%s) at %s" % [plan["name"], plan.get("shape", "trader"), plan["center"]]
		lay = g.sites.town_for_plan(plan).layout
	elif site_kind == "world":
		var g := WorldGenerator.new(seed_value, GameData.load_json("res://data/world_gen.json"))
		var t := g.town
		if tier == "village":
			for r in range(200, 3000, 200):
				var found := g.pois.pois_in_rect(Rect2i(-r, -r, r * 2, r * 2)).filter(func(p: Dictionary) -> bool: return p["type"] == "village")
				if not found.is_empty():
					t = found[0]["town"]
					break
		lay = t.layout
	else:
		var site := SettlementSite.synthetic(site_kind, SettlementLayout.site_size_for(tier, data), seed_value)
		lay = SettlementLayout.generate(seed_value, tier, site, data)
	s = maxi(s, ceili(760.0 / lay.size.x))
	extra_label = label
	_render(tier, site_kind, seed_value)
	var err := img.save_png(out)
	print("%s %s seed %d: %d buildings, %d gates, %d posts, %d fields, %.0f ms -> %s (%s)" % [tier, site_kind, seed_value,
		lay.buildings.size(), lay.gates.size(), lay.hitching_posts.size(), lay.fields.size(), lay.build_ms, out, error_string(err)])
	for p in lay.problems:
		print("  problem: ", p)
	if OS.get_cmdline_user_args().has("--verbose"):
		print("  timings: ", lay.timings)
		var per := {}
		for d in lay.districts:
			per[d.type] = per.get(d.type, 0) + 1
		print("  districts: ", per)
		var bt := {}
		for b in lay.buildings:
			var t := lay.district_type(int(b.district))
			bt[t] = bt.get(t, 0) + 1
		print("  buildings by district: ", bt)
		var bs: Dictionary = lay.block_stats
		if not bs.is_empty():
			var mb: Array = bs.get("mud_bands", [0.0, 0.0, 0.0])
			print("  coverage %.1f%%, unbuilt %.1f%%, main-street frontage built %.1f%% (%d cells), porch cells %d, mud by distance from main streets 0-4 / 5-12 / 13+: %.1f%% / %.1f%% / %.1f%%" % [
				float(bs.coverage) * 100.0, lay.leftover_fraction() * 100.0, float(bs.get("main_front_share", 0.0)) * 100.0,
				int(bs.get("main_front_cells", 0)), int(bs.get("porch_cells", 0)), float(mb[0]) * 100.0, float(mb[1]) * 100.0, float(mb[2]) * 100.0])
	quit()


func _render(tier: String, site_kind: String, seed_value: int) -> void:
	var w := lay.size.x
	var h := lay.size.y
	var width := maxi(w * s, 760)
	var legend := _legend_entries()
	var per_row := maxi(1, width / 126)
	var legend_h := 22 + ((legend.size() + per_row - 1) / per_row) * 14 + 6
	img = Image.create(width, h * s + legend_h, false, Image.FORMAT_RGB8)
	img.fill(Color8(30, 30, 34))
	for y in h:
		for x in w:
			var i := y * w + x
			var col := _cell_colour(i, x, y)
			if value_overlay and lay.land_value.size() == lay.kind.size():
				var lk := lay.kind[i]
				if lk == K.YARD or lk == K.MUD or lk == K.BUILDING or lk == K.PORCH or lk == K.GARDEN:
					var v := lay.land_value[i]
					col = col.darkened(0.55).lerp(Color8(255, 220, 60), v * 0.75) if lay.land_value[i] > 0.0 else col.darkened(0.55)
			img.fill_rect(Rect2i(x * s, y * s, s, s), col)
			if lay.ramp[i] == 1 and s >= 3:
				for k in s:
					img.set_pixel(x * s + k, y * s + (s - 1 - k), _cell_colour(i, x, y).darkened(0.3))
	# Cliffs: dark edges between levels where no ramp joins them.
	var cliff := Color8(30, 36, 22)
	for y in h:
		for x in w:
			var i := y * w + x
			if x + 1 < w and lay.height[i] != lay.height[i + 1] and not (lay.ramp[i] == 1 and lay.ramp[i + 1] == 1) and _is_ground(i) and _is_ground(i + 1):
				img.fill_rect(Rect2i(x * s + s - 1, y * s, 1, s), cliff)
			if y + 1 < h and lay.height[i] != lay.height[i + w] and not (lay.ramp[i] == 1 and lay.ramp[i + w] == 1) and _is_ground(i) and _is_ground(i + w):
				img.fill_rect(Rect2i(x * s, y * s + s - 1, s, 1), cliff)
	for f in lay.fields:
		_outline(f.rect, Color(CROPS.get(f.crop, GRASS)).darkened(0.45))
	if not lay.motte.is_empty() and lay.motte.man_made:
		_outline(Rect2i(lay.motte.rect).grow(1), Color8(170, 150, 120))  # the retaining wall
	for t in lay.towers:
		_outline(t.rect, GATEHOUSE if t.type == "gatehouse" else Color8(20, 20, 24))
	for b in lay.buildings:
		var r: Rect2i = b.rect
		if b.type == "plot_for_sale":
			_hatch(r, Color8(250, 250, 250))
			_outline(r, Color8(250, 250, 250))
		else:
			for pr in BuildingShape.parts_of(b):  # (L/T/U/court buildings: one outline per part)
				_outline(pr, OUTLINE)
		if b.type != "plot_for_sale" and not b.landmark:
			var lab := String(SHORT.get(b.type, String(b.type).substr(0, 2).to_upper()))
			if lab != "":
				_text(Vector2i((r.position + r.size / 2) * s) - Vector2i(8, 5), lab, Color8(10, 10, 10))
		if b.get("throne_room", false):
			var tr: Rect2i = b.throne_rect
			img.fill_rect(Rect2i(tr.position * s, tr.size * s), Color8(250, 200, 40))
		# Door tick: a bar on the street side of the door cell, poking into the street.
		var d: Vector2i = b.door
		var v: Vector2i = SettlementLayout.FACINGS[b.facing]
		var px := d * s + Vector2i(s / 2, s / 2)
		for t in range(0, s):
			var p := px + v * t
			for o in range(-1, 1):
				var q := p + Vector2i(-v.y, v.x) * o
				if q.x >= 0 and q.y >= 0 and q.x < w * s and q.y < h * s:
					img.set_pixelv(q, DOOR)
	if not lay.fence.is_empty():
		var fcol := Color8(40, 110, 40) if lay.fence["style"] == "hedge" else Color8(120, 82, 46)
		for c: Vector2i in lay.fence["cells"]:
			img.fill_rect(Rect2i(c * s + Vector2i(s / 3, s / 3), Vector2i(maxi(2, s / 3), maxi(2, s / 3))), fcol)
	for lm in lay.landmarks:
		var r: Rect2i = lm.rect
		var col: Color = FOUNTAIN if lm.type == "fountain" or lm.type == "well" else (Color8(200, 30, 30) if lm.type == "gallows" else (Color8(110, 84, 56) if lm.type == "spoil_heap" else (Color8(150, 120, 80) if lm.type == "ore_yard" else (Color8(230, 200, 120) if lm.type == "fishing_boat" else (Color8(190, 120, 60) if lm.type == "net_rack" else Color8(240, 120, 150))))))
		img.fill_rect(Rect2i(r.position * s + Vector2i.ONE, r.size * s - Vector2i(2, 2)), col)
		if lm.type == "gallows":
			_outline(r, Color8(0, 0, 0))
	for m in lay.mills:
		img.fill_rect(Rect2i(m.position * s, m.size * s), Color8(200, 40, 40))
		_text(Vector2i((m.position + m.size / 2) * s) - Vector2i(8, 5), "WM", Color8(255, 255, 255))
	for d in lay.docks:
		_outline(d.rect, Color8(70, 40, 20))
	for p in lay.hitching_posts:
		var c: Vector2i = p.cell
		img.fill_rect(Rect2i(c * s + Vector2i(s / 4, s / 4), Vector2i(maxi(2, s / 2), maxi(2, s / 2))), HITCH)
	if not lay.mine_entrance.is_empty():
		var c: Vector2i = lay.mine_entrance.cell
		_outline(Rect2i(c - Vector2i(1, 1), Vector2i(3, 3)), Color8(255, 60, 60))
	for g in lay.gates:
		if g.main:
			var c: Vector2i = g.cell
			_outline(Rect2i(c - Vector2i(3, 3), Vector2i(7, 7)), Color8(255, 255, 255))
	if light_overlay:
		for i in img.get_width() * h * s:
			var q := Vector2i(i % img.get_width(), i / img.get_width())
			img.set_pixelv(q, img.get_pixelv(q).darkened(0.55))
		for l in lay.lamps:
			img.fill_rect(Rect2i(Vector2i(l.cell) * s, Vector2i(s, s)), Color8(230, 150, 60))
		for l in lay.lights:
			var strong := int(l.rank) <= 2
			var o: Vector2i = Vector2i(l.cell) * s + Vector2i(s / 2, s / 2)
			var wide := (3 if strong else 1) * s
			for y in range(-wide, wide + 1):
				for x in range(-wide, wide + 1):
					var q := o + Vector2i(x, y)
					if Vector2(x, y).length() <= wide and Rect2i(0, 0, img.get_width(), h * s).has_point(q):
						img.set_pixelv(q, Color.WHITE if int(l.rank) == 1 else (Color8(255, 210, 90) if strong else Color8(200, 90, 40)))
	# Legend.
	var y0 := h * s + 4
	var counts := "%s %s SEED %d  %dX%d  BUILDINGS %d  DISTRICTS %d  GATES %d  ISLANDS %d  POSTS %d  FIELDS %d  FOR SALE %d  %d MS" % [
		tier, site_kind, seed_value, w, h, lay.buildings.size(), lay.districts.size(), lay.gates.size(), lay.islands.size(),
		lay.hitching_posts.size(), lay.fields.size(), lay.count_type("plot_for_sale"), int(lay.build_ms)]
	if light_overlay:
		counts += "  ONE LIGHT IN %d OF 100 VIEWS" % roundi(lay.light_score * 100.0)
	if value_overlay:
		counts += "  LAND VALUE OVERLAY"
	if extra_label != "":
		counts = extra_label.to_upper() + "  " + counts
	_text(Vector2i(4, y0), counts.to_upper(), Color8(240, 240, 240))
	for k in legend.size():
		var col: Color = legend[k][1]
		var px := Vector2i(4 + (k % per_row) * 126, y0 + 18 + (k / per_row) * 14)
		if legend[k][0] == "gatehouse":
			img.fill_rect(Rect2i(px - Vector2i.ONE, Vector2i(14, 12)), GATEHOUSE)
		img.fill_rect(Rect2i(px, Vector2i(12, 10)), col)
		if legend[k].size() > 2:
			img.fill_rect(Rect2i(px + Vector2i(3, 3), Vector2i(6, 4)), legend[k][2])
		_text(px + Vector2i(16, 0), String(legend[k][0]).to_upper(), Color8(220, 220, 220))


func _is_ground(i: int) -> bool:
	var k := lay.kind[i]
	return k != K.WATER and k != K.ROCK


func _grass(level: int) -> Color:
	return GRASS.lightened(0.14 * level)


func _district_colour(id: int) -> Color:
	if id <= 0 or id > lay.districts.size():
		return GRASS
	var d: Dictionary = lay.districts[id - 1]
	if d.smelly:
		return DISTRICT_COLOURS.smelly
	return DISTRICT_COLOURS.get(d.type, GRASS)


func _cell_colour(i: int, x: int, y: int) -> Color:
	var k := lay.kind[i]
	var lvl := int(lay.height[i])
	match k:
		K.GRASS:
			return _grass(lvl)
		K.YARD:
			return _grass(lvl).lerp(_district_colour(lay.district[i]), 0.45)
		K.MUD:
			return MUD.lightened(0.06 * lvl)
		K.PORCH:
			return PORCH.lightened(0.06 * lvl) if (x + y) % 2 == 0 else PORCH.lightened(0.06 * lvl).darkened(0.12)
		K.GARDEN:
			if lay.island.size() == lay.kind.size() and lay.island[i] != 0:
				return Color8(20, 110, 40) if lay.island[i] == 1 else Color8(235, 235, 120)  # planted island / its kerb
			return GARDEN.lightened(0.08 * lvl).darkened(0.25) if (x + y) % 3 == 0 else GARDEN.lightened(0.08 * lvl)
		K.WATER_GATE:
			return STREET_COLOURS[k] if x % 2 == 0 and y % 2 == 0 else Color8(20, 20, 26)
		K.BUILDING:
			var b: Dictionary = lay.buildings[lay.occupant[i] - 1]
			if b.landmark:
				return Color8(150, 60, 210) if b.type == "castle" else LANDMARK
			if b.get("back", false):
				return _district_colour(lay.district[i]).darkened(0.5)
			if b.type == "plot_for_sale":
				return _district_colour(lay.district[i]).darkened(0.25)
			return _role_colour(String(b.type))  # (by role: ring-1 trade, ring-2 trade, other trade, home)
		K.FIELD:
			for f in lay.fields:
				if Rect2i(f.rect).has_point(Vector2i(x, y)):
					var c: Color = CROPS.get(f.crop, GRASS)
					return c.darkened(0.18) if y % 2 == 0 else c
			return GRASS
		K.MAIN, K.SIDE, K.ALLEY, K.PLAZA, K.GATE, K.BRIDGE, K.DOCK:
			return Color(STREET_COLOURS[k]).lightened(0.06 * lvl)
	return STREET_COLOURS.get(k, Color.MAGENTA)


const RING1: Array[String] = ["bank", "general_store", "provisioner", "tavern", "inn", "baker", "jeweler", "tailor", "blacksmith", "bowyer", "carpenter"]
const RING2: Array[String] = ["weaver", "cooper", "mason", "butcher", "scribe", "alchemist", "dyer", "tanner"]
const HOMES: Array[String] = ["miners_hut", "house", "villa", "shack", "farmhouse", "barn"]
const SHORT := {"bank": "BK", "general_store": "GS", "provisioner": "PV", "tavern": "TV", "inn": "IN", "baker": "BA", "jeweler": "JW",
	"tailor": "TL", "blacksmith": "SM", "bowyer": "BW", "carpenter": "CP", "weaver": "WV", "cooper": "CO", "mason": "MS",
	"butcher": "BT", "trader_yard": "YD", "hospital": "HS", "stables": "ST", "stable": "ST", "scribe": "SC", "alchemist": "AL", "dyer": "DY", "tanner": "TN", "smelter": "SL", "fishmonger": "FM", "shipwright": "SW", "miners_hut": "", "house": "", "villa": "", "shack": "", "farmhouse": "", "barn": ""}
const ROLE_RING1 := Color8(255, 214, 0)
const ROLE_RING2 := Color8(255, 130, 30)
const ROLE_TRADE := Color8(70, 130, 220)
const ROLE_HOME := Color8(226, 206, 196)


func _role_colour(type: String) -> Color:
	if RING1.has(type):
		return ROLE_RING1
	if RING2.has(type):
		return ROLE_RING2
	if HOMES.has(type):
		return ROLE_HOME
	return ROLE_TRADE


func _outline(r: Rect2i, col: Color) -> void:
	r = r.intersection(Rect2i(Vector2i.ZERO, lay.size))  # never over the legend
	if r.size.x <= 0 or r.size.y <= 0:
		return
	var p := r.position * s
	var sz := r.size * s
	img.fill_rect(Rect2i(p, Vector2i(sz.x, 1)), col)
	img.fill_rect(Rect2i(p + Vector2i(0, sz.y - 1), Vector2i(sz.x, 1)), col)
	img.fill_rect(Rect2i(p, Vector2i(1, sz.y)), col)
	img.fill_rect(Rect2i(p + Vector2i(sz.x - 1, 0), Vector2i(1, sz.y)), col)


func _hatch(r: Rect2i, col: Color) -> void:
	var p := r.position * s
	var sz := r.size * s
	for y in sz.y:
		for x in sz.x:
			if (x + y) % 4 == 0:
				img.set_pixel(p.x + x, p.y + y, col)


func _text(at: Vector2i, text: String, col: Color) -> void:
	var x := at.x
	for ch in text:
		var g: String = GLYPHS.get(ch, GLYPHS[" "])
		for r in 5:
			for c in 3:
				if g[r * 3 + c] == "1":
					img.fill_rect(Rect2i(x + c * 2, at.y + r * 2, 2, 2), col)
		x += 8
		if x > img.get_width() - 8:
			return


func _legend_entries() -> Array:
	var e: Array = [
		["grass", _grass(0)], ["grass lvl 1", _grass(1)], ["grass lvl 2", _grass(2)], ["grass lvl 3", _grass(3)],
		["water", STREET_COLOURS[K.WATER]], ["rock", STREET_COLOURS[K.ROCK]], ["wall", STREET_COLOURS[K.WALL]],
		["gate", STREET_COLOURS[K.GATE]], ["main street", STREET_COLOURS[K.MAIN]], ["side street", STREET_COLOURS[K.SIDE]],
		["alley", STREET_COLOURS[K.ALLEY]], ["plaza", STREET_COLOURS[K.PLAZA]], ["bridge", STREET_COLOURS[K.BRIDGE]],
		["dock", STREET_COLOURS[K.DOCK]], ["mine", STREET_COLOURS[K.MINE], Color8(255, 60, 60)],
		["wheat", CROPS.wheat], ["corn", CROPS.corn], ["vegetables", CROPS.vegetables],
		["ring-1 trade", ROLE_RING1], ["ring-2 trade", ROLE_RING2], ["other trade", ROLE_TRADE], ["home", ROLE_HOME], ["landmark", LANDMARK], ["castle/throne", Color8(150, 60, 210), Color8(250, 200, 40)],
		["fence/hedge", Color8(120, 82, 46), Color8(40, 110, 40)], ["fountain/well", FOUNTAIN], ["gallows", Color8(200, 30, 30)], ["stall", Color8(240, 120, 150)],
		["door", DOOR], ["hitch post", HITCH], ["for sale", Color8(90, 90, 90), Color8(250, 250, 250)],
		["tower", STREET_COLOURS[K.TOWER]], ["gatehouse", STREET_COLOURS[K.TOWER]], ["water gate", STREET_COLOURS[K.WATER_GATE], Color8(20, 20, 26)],
		["garden", GARDEN], ["island", Color8(20, 110, 40), Color8(235, 235, 120)], ["mud yard", MUD], ["porch", PORCH], ["back bldg", Color8(105, 92, 85)], ["motte wall", Color8(170, 150, 120)],
	]
	for t in ["castle", "market", "guilds", "professions", "smelly", "garden", "residential", "slums", "docks", "mine", "village", "farmland"]:
		e.append(["d-" + t, DISTRICT_COLOURS[t]])
	return e


## The land, the trade roads, the cities and the towns of world `seed_value` (routes every region of the
## picture, so it takes a while).
func _overview(seed_value: int, size: int, px: int, out: String) -> void:
	var t0 := Time.get_ticks_msec()
	var g := WorldGenerator.new(seed_value, GameData.load_json("res://data/world_gen.json"))
	var biome_col := [Color("6f9a4a"), Color("3f6b34"), Color("8a8a5a"), Color("4f6a55"), Color("5a5048"), Color("777777"), Color("8fb85a"), Color("c8b47a")]
	var city_col := {"port": Color(0.25, 0.45, 1.0), "mining": Color(1.0, 0.55, 0.1), "market": Color(0.95, 0.3, 0.95)}
	var n := size / px
	var half := size / 2
	var im := Image.create(n, n, false, Image.FORMAT_RGB8)
	for y in n:
		for x in n:
			var c := Vector2i(x * px - half, y * px - half)
			var col: Color
			match g.natural_ground(c):
				WorldGenerator.Tile.WATER: col = Color("2f5f9f")
				WorldGenerator.Tile.ROCK: col = Color("4a4a4a")
				_: col = (biome_col[g.biome_at(c)] as Color).darkened(0.25)
			im.set_pixel(x, y, col)
	var region := g.pois.region
	var r0 := g.pois.region_of(Vector2i(-half, -half))
	var r1 := g.pois.region_of(Vector2i(half - 1, half - 1))
	for ry in range(r0.y, r1.y + 1):
		for rx in range(r0.x, r1.x + 1):
			for c in g.roads.cells_in(Rect2i(Vector2i(rx, ry) * region, Vector2i(region, region))):
				var k := g.roads.kind_at(c)
				if k >= 2:
					var p := (c + Vector2i(half, half)) / px
					if p.x >= 0 and p.y >= 0 and p.x < n and p.y < n:
						im.set_pixelv(p, Color(1.0, 0.45, 0.05) if k >= 3 else Color(1.0, 0.95, 0.2))
	var area := Rect2i(-half, -half, size, size)
	for cp in g.sites.city_plans_in(area):
		_box(im, (cp["rect"] as Rect2i).position + Vector2i(half, half), (cp["rect"] as Rect2i).end + Vector2i(half, half), px, city_col[cp["kind"]], false)
	_box(im, g.town.clearing.position + Vector2i(half, half), g.town.clearing.end + Vector2i(half, half), px, Color.WHITE, false)
	var towns := g.sites.town_plans_in(area)
	var shape_col := {"trader": Color(1, 1, 1), "crossroads": Color(1, 0.15, 0.15), "tjunction": Color(1, 0, 1), "yjunction": Color(0.4, 1, 0.2),
		"lakefront": Color(0, 1, 1), "mining": Color(0.75, 0.5, 0.15)}
	var shape_n := {}
	for tp in towns:
		var sh := String(tp.get("shape", "trader"))
		shape_n[sh] = int(shape_n.get(sh, 0)) + 1
		var r: Rect2i = tp["rect"]
		var lo := (r.position + Vector2i(half, half)) / px
		var hi := (r.end + Vector2i(half, half)) / px
		var centre := (lo + hi) / 2
		im.fill_rect(Rect2i(centre - Vector2i(5, 5), Vector2i(11, 11)), Color(0, 0, 0))
		im.fill_rect(Rect2i(centre - Vector2i(4, 4), Vector2i(9, 9)), shape_col.get(sh, Color.WHITE))
	# Title and legend, drawn on the map's top left.
	img = im
	var names := ["trader", "crossroads", "tjunction", "yjunction", "lakefront", "mining"]
	im.fill_rect(Rect2i(0, 0, 330, 24 + names.size() * 14), Color(0.08, 0.08, 0.1))
	_text(Vector2i(6, 4), "TOWNS V2 SEED %d  %d TOWNS" % [seed_value, towns.size()], Color(1, 1, 1))
	for k in names.size():
		im.fill_rect(Rect2i(8, 22 + k * 14, 10, 10), shape_col[names[k]])
		_text(Vector2i(24, 21 + k * 14), ("%s %d" % [names[k], int(shape_n.get(names[k], 0))]).to_upper(), Color(0.9, 0.9, 0.9))
	var path := ProjectSettings.globalize_path(out) if out.begins_with("res://") else out
	DirAccess.make_dir_recursive_absolute(path.get_base_dir())
	im.save_png(path)
	print("overview seed %d, %d tiles (1 px = %d): %d towns -> %s (%d ms)" % [seed_value, size, px, towns.size(), path, Time.get_ticks_msec() - t0])


static func _box(im: Image, a: Vector2i, b: Vector2i, px: int, col: Color, filled: bool) -> void:
	var lo := a / px
	var hi := b / px
	for y in range(lo.y, hi.y + 1):
		for x in range(lo.x, hi.x + 1):
			if x < 0 or y < 0 or x >= im.get_width() or y >= im.get_height():
				continue
			if filled:
				im.set_pixel(x, y, Color(0.85, 0.1, 0.1) if (x - lo.x > 1 and hi.x - x > 1 and y - lo.y > 1 and hi.y - y > 1) else col)
			elif x <= lo.x + 1 or x >= hi.x - 1 or y <= lo.y + 1 or y >= hi.y - 1:
				im.set_pixel(x, y, col)
