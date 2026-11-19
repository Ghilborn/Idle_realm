extends SceneTree
## Top-down mock-up of one building's interior (InteriorLayout, roadmap 14.4) as a PNG, floors side by side:
##   Godot --headless --path . --script res://tools/map_interior.gd -- --seed=1 --type=tavern
##       [--pick=largest|first|<n>] [--floors=2] [--scale=32] [--out=A:/IdleRealm/docs/mockups/interiors/x.png]
##       [--size=10x8 --stories=2 --facing=S]  (a synthetic building of that size instead of one from the city)
## The building comes from the seed's city (plain site, like tests/test_interiors.gd). --pick=largest
## (default) takes the biggest building of the type; --floors=2 only considers ones with an upper floor.
## Rooms are tinted and labelled, room walls are dark lines, doors yellow gaps (the street door orange),
## stairs striped with an arrow up, the opening above them black, furniture labelled blocks with a notch
## on the side they face, NPC anchors red dots.

const Interior := preload("res://scripts/world/settlement/interior_layout.gd")
const OUT_DIR := "res://docs/mockups/interiors/"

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
	"(": "010100100100010", ")": "010001001001010", "+": "000010111010000", " ": "000000000000000",
}
const ROLE_COLOURS := {
	"seat": Color8(70, 130, 220), "bed": Color8(190, 80, 160), "workstation": Color8(230, 120, 30),
	"counter": Color8(40, 160, 90), "": Color8(140, 110, 80),
}
const WALL := Color8(40, 38, 44)
const ROOM_LINE := Color8(30, 26, 26)
const DOOR := Color8(250, 220, 60)
const STREET_DOOR := Color8(255, 140, 30)
const BG := Color8(24, 24, 28)

var img: Image
var s := 32


func _init() -> void:
	var seed_value := 1
	var type := "tavern"
	var pick := "largest"
	var min_floors := 1
	var out := ""
	var size := Vector2i.ZERO
	var stories := 1
	var facing := "S"
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--size="):
			var p := a.trim_prefix("--size=").split("x")
			size = Vector2i(int(p[0]), int(p[1]))
		elif a.begins_with("--stories="):
			stories = int(a.trim_prefix("--stories="))
		elif a.begins_with("--facing="):
			facing = a.trim_prefix("--facing=")
		if a.begins_with("--seed="):
			seed_value = int(a.trim_prefix("--seed="))
		elif a.begins_with("--type="):
			type = a.trim_prefix("--type=")
		elif a.begins_with("--pick="):
			pick = a.trim_prefix("--pick=")
		elif a.begins_with("--floors="):
			min_floors = int(a.trim_prefix("--floors="))
		elif a.begins_with("--scale="):
			s = maxi(12, int(a.trim_prefix("--scale=")))
		elif a.begins_with("--out="):
			out = a.trim_prefix("--out=")
	if size != Vector2i.ZERO:
		var rect := Rect2i(Vector2i.ZERO, size)
		var door: Vector2i = {"N": Vector2i(size.x / 2, 0), "S": Vector2i(size.x / 2, size.y - 1),
			"W": Vector2i(0, size.y / 2), "E": Vector2i(size.x - 1, size.y / 2)}[facing]
		var sb := {"id": 9000, "type": type, "rect": rect, "door": door, "facing": facing, "stories": stories, "district": 0}
		var sres := Interior.generate(sb, seed_value)
		if out == "":
			DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT_DIR))
			out = ProjectSettings.globalize_path(OUT_DIR + "%s_%dx%d_seed%d.png" % [type, size.x, size.y, seed_value])
		_finish(sb, sres, seed_value, out)
		return
	var data := GameData.load_json("res://data/settlements.json")
	var site := SettlementSite.synthetic("plain", SettlementLayout.site_size_for("city", data), seed_value)
	var lay := SettlementLayout.generate(seed_value, "city", site, data)
	var found: Array = []
	for b: Dictionary in lay.buildings:
		if b.type != type:
			continue
		var res := Interior.generate(b, seed_value)
		if res.empty or res.floors.size() < min_floors:
			continue
		found.append([b, res])
	if found.is_empty():
		print("no %s with %d+ floors in the seed %d city" % [type, min_floors, seed_value])
		quit(1)
		return
	var chosen: Array = found[0]
	if pick == "largest":
		for f: Array in found:
			if Rect2i(f[0].rect).get_area() > Rect2i(chosen[0].rect).get_area():
				chosen = f
	elif pick.is_valid_int():
		chosen = found[clampi(int(pick), 0, found.size() - 1)]
	var b: Dictionary = chosen[0]
	var res: Dictionary = chosen[1]
	if out == "":
		DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT_DIR))
		out = ProjectSettings.globalize_path(OUT_DIR + "%s_seed%d.png" % [type, seed_value])
	_finish(b, res, seed_value, out)


func _finish(b: Dictionary, res: Dictionary, seed_value: int, out: String) -> void:
	var type: String = b.type
	_render(b, res, seed_value)
	var err := img.save_png(out)
	print("%s #%d %s stories %d: %d floor(s), %.2f ms, dropped %s, problems %s -> %s (%s)" % [type, b.id, Rect2i(b.rect).size,
		b.stories, res.floors.size(), res.ms, res.dropped_rooms, res.problems, out, error_string(err)])
	for f: Dictionary in res.floors:
		var rooms: Array = []
		for r: Dictionary in f.rooms:
			rooms.append("%s(%d)" % [r.type, r.cells.size()])
		var tags: Array = []
		for p: Dictionary in f.furniture:
			tags.append(p.tag)
		print("  floor %d: rooms %s, doors %d, furniture %s" % [f.level, rooms, f.doors.size(), tags])
	var roles: Array = []
	for a: Dictionary in res.npc_anchors:
		roles.append("%s@%s" % [a.role, a.at])
	print("  anchors: ", roles)
	quit()


func _render(b: Dictionary, res: Dictionary, seed_value: int) -> void:
	var rect: Rect2i = b.rect
	var floors: Array = res.floors
	var gap := s
	var fw := rect.size.x * s
	var fh := rect.size.y * s
	var w := maxi(floors.size() * (fw + gap) + gap, 520)
	var h := fh + 2 * gap + 70
	img = Image.create(w, h, false, Image.FORMAT_RGB8)
	img.fill(BG)
	_text(Vector2i(gap, 8), ("%s #%d  seed %d  %dx%d  stories %d  facing %s" % [b.type, b.id, seed_value, rect.size.x, rect.size.y,
		b.stories, b.facing]).to_upper(), Color8(240, 240, 240), 2)
	for fi in floors.size():
		var org := Vector2i(gap + fi * (fw + gap), gap + 16)
		_draw_floor(floors[fi], rect, org, res)
		_text(org + Vector2i(0, fh + 6), ("floor %d" % floors[fi].level).to_upper(), Color8(220, 220, 220), 2)
	# Legend.
	var y := fh + gap + 40
	var x := gap
	for k: String in ["seat", "bed", "workstation", "counter", ""]:
		img.fill_rect(Rect2i(x, y, 14, 14), ROLE_COLOURS[k])
		var label := "plain" if k == "" else k
		_text(Vector2i(x + 18, y + 2), label.to_upper(), Color8(220, 220, 220), 1)
		x += 18 + label.length() * 4 + 16
	img.fill_rect(Rect2i(x, y, 14, 14), DOOR)
	_text(Vector2i(x + 18, y + 2), "DOOR", Color8(220, 220, 220), 1)
	x += 50
	img.fill_rect(Rect2i(x + 4, y + 4, 6, 6), Color8(230, 30, 30))
	_text(Vector2i(x + 18, y + 2), "NPC ANCHOR", Color8(220, 220, 220), 1)


func _draw_floor(f: Dictionary, rect: Rect2i, org: Vector2i, res: Dictionary) -> void:
	var off := rect.position
	var px := func(c: Vector2i) -> Vector2i: return org + (c - off) * s
	img.fill_rect(Rect2i(org, rect.size * s), WALL)
	var room_of := {}
	for r: Dictionary in f.rooms:
		var col := _room_colour(r.type)
		for c: Vector2i in r.cells:
			room_of[c] = r.id
			img.fill_rect(Rect2i(px.call(c), Vector2i(s, s)), col)
		# Faint grid.
		for c: Vector2i in r.cells:
			var p: Vector2i = px.call(c)
			img.fill_rect(Rect2i(p, Vector2i(s, 1)), col.darkened(0.08))
			img.fill_rect(Rect2i(p, Vector2i(1, s)), col.darkened(0.08))
	# Stairs (floor 0) or the opening (floor 1).
	for st: Dictionary in f.stairs:
		var dv: Vector2i = {"N": Vector2i(0, -1), "E": Vector2i(1, 0), "S": Vector2i(0, 1), "W": Vector2i(-1, 0)}[st.dir]
		var cells: Array = st.cells
		for k in cells.size():
			var p: Vector2i = px.call(cells[k])
			if f.level == 0:
				img.fill_rect(Rect2i(p, Vector2i(s, s)), Color8(150, 120, 90).lightened(0.12 * k))
				# Treads across the rise direction.
				for t in range(0, s, 6):
					if dv.y != 0:
						img.fill_rect(Rect2i(p.x + 2, p.y + t, s - 4, 2), Color8(90, 70, 50))
					else:
						img.fill_rect(Rect2i(p.x + t, p.y + 2, 2, s - 4), Color8(90, 70, 50))
			else:
				img.fill_rect(Rect2i(p, Vector2i(s, s)), Color8(8, 8, 10))
				for t in range(0, s, 4):
					img.fill_rect(Rect2i(p.x + t, p.y + t, 2, 2), Color8(60, 60, 60))
		var a: Vector2i = px.call(cells[0]) + Vector2i(s / 2, s / 2)
		var bpt: Vector2i = px.call(cells[cells.size() - 1]) + Vector2i(s / 2, s / 2)
		_line(a, bpt, Color8(255, 255, 255))
		_arrow_head(bpt, dv, Color8(255, 255, 255))
		var end: Vector2i = st.foot if f.level == 0 else st.landing
		_outline(Rect2i(px.call(end) + Vector2i(2, 2), Vector2i(s - 4, s - 4)), Color8(255, 255, 255))
	# Room walls: edges between cells of different rooms (or a room and a non-room cell).
	var door_edges := {}
	for d: Dictionary in f.doors:
		if d.kind == "interior":
			door_edges[Vector4i(d.cell.x, d.cell.y, d.to.x, d.to.y)] = true
			door_edges[Vector4i(d.to.x, d.to.y, d.cell.x, d.cell.y)] = true
	for c: Vector2i in room_of:
		for dv: Vector2i in [Vector2i(1, 0), Vector2i(0, 1)]:
			var n: Vector2i = c + dv
			if not room_of.has(n) or room_of[n] == room_of[c]:
				continue
			var p: Vector2i = px.call(n)
			var door := door_edges.has(Vector4i(c.x, c.y, n.x, n.y))
			var col := DOOR if door else ROOM_LINE
			if dv.x == 1:
				img.fill_rect(Rect2i(p.x - 2, p.y, 4, s), ROOM_LINE)
				if door:
					img.fill_rect(Rect2i(p.x - 2, p.y + 5, 4, s - 10), col)
			else:
				img.fill_rect(Rect2i(p.x, p.y - 2, s, 4), ROOM_LINE)
				if door:
					img.fill_rect(Rect2i(p.x + 5, p.y - 2, s - 10, 4), col)
	for d: Dictionary in f.doors:
		if d.kind == "street":
			img.fill_rect(Rect2i(px.call(d.cell) + Vector2i(4, 4), Vector2i(s - 8, s - 8)), STREET_DOOR)
	# Furniture.
	for p: Dictionary in f.furniture:
		var r := Rect2i(px.call(p.cell) + Vector2i(3, 3), Vector2i(p.size) * s - Vector2i(6, 6))
		var col: Color = ROLE_COLOURS.get(p.role_anchor, ROLE_COLOURS[""])
		if not p.blocks:
			_outline(r, col.lightened(0.3))
			_outline(r.grow(-1), col.lightened(0.3))
		else:
			img.fill_rect(r, col)
			_outline(r, col.darkened(0.5))
			# Notch on the side it faces.
			var cx := r.position.x + r.size.x / 2
			var cy := r.position.y + r.size.y / 2
			match p.facing:
				"N": img.fill_rect(Rect2i(cx - 3, r.position.y, 6, 3), Color8(255, 255, 255))
				"S": img.fill_rect(Rect2i(cx - 3, r.end.y - 3, 6, 3), Color8(255, 255, 255))
				"W": img.fill_rect(Rect2i(r.position.x, cy - 3, 3, 6), Color8(255, 255, 255))
				"E": img.fill_rect(Rect2i(r.end.x - 3, cy - 3, 3, 6), Color8(255, 255, 255))
		if p.staff_cell != Vector2i(-1, -1):
			var sp: Vector2i = px.call(p.staff_cell)
			for t in range(4, s - 4, 4):
				img.fill_rect(Rect2i(sp.x + t, sp.y + s / 2, 2, 2), Color8(40, 160, 90))
		_label(r, String(p.tag))
	# NPC anchors on this floor.
	for a: Dictionary in res.npc_anchors:
		if a.floor == f.level:
			var p: Vector2i = px.call(a.cell)
			img.fill_rect(Rect2i(p + Vector2i(s - 9, 2), Vector2i(7, 7)), Color8(230, 30, 30))
	# Room names.
	for r: Dictionary in f.rooms:
		var rr: Rect2i = r.rect
		var name := String(r.type).replace("_", " ").to_upper()
		var p: Vector2i = px.call(rr.position) + Vector2i(3, Vector2i(rr.size * s).y - 9)
		_text(p, name, Color8(20, 20, 20), 1, rr.size.x * s - 6)


func _room_colour(type: String) -> Color:
	var h := float(hash(type) % 1000) / 1000.0
	return Color.from_hsv(h, 0.22, 0.86)


func _label(r: Rect2i, tag: String) -> void:
	var t := tag.replace("_", " ").to_upper()
	var fits := maxi(1, (r.size.x - 4) / 4)
	if t.length() > fits:
		var words := t.split(" ")
		t = ""
		for wd in words:
			t += wd.substr(0, maxi(1, fits / words.size()))
		t = t.substr(0, fits)
	_text(r.position + Vector2i(3, maxi(2, r.size.y / 2 - 3)), t, Color8(255, 255, 255), 1)


func _text(at: Vector2i, text: String, col: Color, k: int, max_w: int = 100000) -> void:
	var x := at.x
	for ch in text:
		if x + 3 * k > at.x + max_w:
			return
		var g: String = GLYPHS.get(ch, GLYPHS[" "])
		for r in 5:
			for c in 3:
				if g[r * 3 + c] == "1":
					var q := Vector2i(x + c * k, at.y + r * k)
					if q.x >= 0 and q.y >= 0 and q.x + k <= img.get_width() and q.y + k <= img.get_height():
						img.fill_rect(Rect2i(q, Vector2i(k, k)), col)
		x += 4 * k


func _outline(r: Rect2i, col: Color) -> void:
	img.fill_rect(Rect2i(r.position, Vector2i(r.size.x, 1)), col)
	img.fill_rect(Rect2i(r.position + Vector2i(0, r.size.y - 1), Vector2i(r.size.x, 1)), col)
	img.fill_rect(Rect2i(r.position, Vector2i(1, r.size.y)), col)
	img.fill_rect(Rect2i(r.position + Vector2i(r.size.x - 1, 0), Vector2i(1, r.size.y)), col)


func _line(a: Vector2i, b: Vector2i, col: Color) -> void:
	var n := maxi(absi(b.x - a.x), absi(b.y - a.y))
	for t in n + 1:
		var p := Vector2(a).lerp(Vector2(b), float(t) / maxf(1.0, n))
		img.fill_rect(Rect2i(Vector2i(p) - Vector2i.ONE, Vector2i(2, 2)), col)


func _arrow_head(p: Vector2i, dv: Vector2i, col: Color) -> void:
	var side := Vector2i(-dv.y, dv.x)
	for t in 6:
		img.fill_rect(Rect2i(p - dv * t + side * t - Vector2i.ONE, Vector2i(2, 2)), col)
		img.fill_rect(Rect2i(p - dv * t - side * t - Vector2i.ONE, Vector2i(2, 2)), col)
