class_name BuildingKit
extends RefCounted
## The modular building kit in play (roadmap 14.11): turns a settlement building's dict into the
## list of kit pieces that draw it, with map positions, and knows the rendered sheets
## (assets/rendered/buildings/<sheet>.png + <sheet>.json, spec docs/art/building_kit.md).
## Pure logic apart from the texture cache, so it is tested headless (tests/test_building_kit.gd);
## Building draws what it returns. Plan: docs/plans/14_11_ingame.md. Tunables: data/building_kit.json.
##
## A piece is {sheet, id, u, v, z, part, order, role, cell, dir}:
##   - u, v: map position of its anchor (cell centres at whole numbers; an edge piece sits on the
##     edge midpoint, a vertex piece on the grid vertex, a roof slice on its row's centre line);
##   - z: screen px above the building's ground (storeys at +84);
##   - part: "back" (the back part, behind people inside) or "front";
##   - order: paint order within the part;
##   - role: wall | door | stub | interior | post | roof | crenel | chimney | sign;
##   - cell, dir: for edge pieces of the outline, the inside cell and the outward step.
##
## Views (`view.mode`): "full" (outside), "occluded" (stands in front of the hero's building:
## every wall a stub), "inside" (the hero is in it: far walls as interior faces, near walls a stub
## where `view.cut(cell, dir)` says so, one storey, no roof). `view.door_open` picks the open door.

const DIR := "res://assets/rendered/buildings/"
const DIR2 := "res://assets/rendered/buildings2/"
const STOREY := 84.0
const ROOF_BASE := 100000.0
const SIGN_ORDER := 900000.0
const CRENEL_ORDER := 800000.0

static var _index: Dictionary = {}  # sheet -> {id: meta}
static var _pages: Dictionary = {}  # page file -> Texture2D (or null when missing)
static var _cfg: Dictionary = {}


## The sheet folder: kit v2 (buildings2/) when data/building_kit.json says "kit_version": 2.
static func dir() -> String:
	return DIR2 if int(cfg().get("kit_version", 1)) == 2 else DIR


## Where a piece's art is drawn: its anchor-relative rect at map-pixel position `at`. Sheet
## pixels are divided by the sheet's scale (ArtScale), so a 1.5x sheet covers the same world area.
static func dest_rect(m: Dictionary, at: Vector2) -> Rect2:
	var r: Array = m["rect"]
	var a: Array = m["anchor"]
	var k := 1.0 / float(m.get("scale", 1.0))
	return Rect2(at - Vector2(float(a[0]), float(a[1])) * k, Vector2(float(r[2]), float(r[3])) * k)


## The page region (sheet pixels) of a piece.
static func src_rect(m: Dictionary) -> Rect2:
	var r: Array = m["rect"]
	return Rect2(float(r[0]), float(r[1]), float(r[2]), float(r[3]))


static func cfg() -> Dictionary:
	if _cfg.is_empty():
		_cfg = GameData.load_json("res://data/building_kit.json")
	return _cfg


## The pieces of one sheet ({} when the sheet isn't there).
static func sheet(sheet_name: String) -> Dictionary:
	if not _index.has(sheet_name):
		var d: Dictionary = {}
		var path := dir() + sheet_name + ".json"
		if FileAccess.file_exists(path):
			var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
			if parsed is Dictionary:
				d = (parsed as Dictionary).get("pieces", {})
				var sc := ArtScale.sheet_scale(parsed)
				if sc != 1.0:
					for k: String in d:
						(d[k] as Dictionary)["scale"] = sc
		_index[sheet_name] = d
	return _index[sheet_name]


static func meta(p: Dictionary) -> Dictionary:
	return sheet(String(p["sheet"])).get(String(p["id"]), {})


## The texture of a piece's page (null when it can't be loaded).
static func page(m: Dictionary) -> Texture2D:
	var file := String(m.get("page", ""))
	if not _pages.has(file):
		var path := dir() + file
		_pages[file] = load(path) as Texture2D if file != "" and ResourceLoader.exists(path) else null
	return _pages[file]


## Ids (sheet/id) of pieces the index doesn't have.
static func missing(pieces: Array[Dictionary]) -> Array[String]:
	var out: Array[String] = []
	for p in pieces:
		if meta(p).is_empty():
			out.append("%s/%s" % [p["sheet"], p["id"]])
	return out


## The district material set a building is drawn in: slum | common | wealthy | civic | castle.
static func set_for(b: Dictionary) -> String:
	var c := cfg()
	var d := String(b.get("district", ""))
	var t := String(b.get("type", ""))
	var s := String(c.get("default_set", "common"))
	var dt: Dictionary = c.get("district_type_sets", {})
	var ts: Dictionary = c.get("type_sets", {})
	var ds: Dictionary = c.get("district_sets", {})
	if dt.has(d + ":" + t):
		s = String(dt[d + ":" + t])
	elif ts.has(t):
		s = String(ts[t])
	elif ds.has(d):
		s = String(ds[d])
	# A roof row must fit the set's spans: too narrow for civic/castle slices -> common.
	var rect: Rect2i = b["rect"]
	var spans: Array = (c.get("spans", {}) as Dictionary).get(s, [2, 3, 4])
	if mini(rect.size.x, rect.size.y) < int(spans.min()):
		s = String(c.get("default_set", "common"))
	return s


## Splits a roof's width across the ridge into as few rows as possible, each a span the set has
## (spans are a run of whole numbers), as even as possible. [] when it can't be done.
static func split_span(w: int, spans: Array) -> Array[int]:
	var out: Array[int] = []
	var lo := int(spans.min())
	var hi := int(spans.max())
	for n in range(1, w + 1):
		if n * lo <= w and w <= n * hi:
			var base := w / n
			var extra := w % n
			for i in n:
				out.append(base + (1 if i < extra else 0))
			return out
	return out


## Per-room cut-away (roadmap 14.4): true when the wall on the edge between cell `a` and `a + d`
## stands in front of a room with cells `room` (on its viewer side, over its cells on screen).
## `d` is a unit step (either side of the wall may be given).
static func cut_for_room(room: Dictionary, a: Vector2i, d: Vector2i) -> bool:
	if room.is_empty():
		return false
	if d.x < 0 or d.y < 0:
		a += d
		d = -d
	var centre := float(a.x - a.y) + (0.5 if d.x > 0 else -0.5)  # the wall face, across the screen
	for r: Vector2i in room:
		if a.x + a.y >= r.x + r.y and absf(centre - float(r.x - r.y)) < 1.0:
			return true
	return false


## The outline edges on the viewer side: +y (facing L) then +x (facing R).
static func near_edges(rect: Rect2i) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for i in rect.size.x:
		var x := rect.position.x + i
		out.append({"cell": Vector2i(x, rect.end.y - 1), "dir": Vector2i(0, 1), "u": float(x), "v": rect.end.y - 0.5,
			"f": "L", "i": i, "n": rect.size.x})
	for i in rect.size.y:
		var y := rect.position.y + i
		out.append({"cell": Vector2i(rect.end.x - 1, y), "dir": Vector2i(1, 0), "u": rect.end.x - 0.5, "v": float(y),
			"f": "R", "i": i, "n": rect.size.y})
	return out


## The outline edges at the back: -y (an L-facing inner face) then -x (R).
static func far_edges(rect: Rect2i) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for i in rect.size.x:
		var x := rect.position.x + i
		out.append({"cell": Vector2i(x, rect.position.y), "dir": Vector2i(0, -1), "u": float(x),
			"v": rect.position.y - 0.5, "f": "L", "i": i, "n": rect.size.x})
	for i in rect.size.y:
		var y := rect.position.y + i
		out.append({"cell": Vector2i(rect.position.x, y), "dir": Vector2i(-1, 0), "u": rect.position.x - 0.5,
			"v": float(y), "f": "R", "i": i, "n": rect.size.y})
	return out


static func _frac(seed_value: int, salt: Variant) -> float:
	return float(posmod(hash([seed_value, salt]), 10000)) / 10000.0


static func _add(out: Array[Dictionary], sheet_name: String, id: String, u: float, v: float, z: float, part: String,
		order: float, role: String, e: Dictionary = {}) -> void:
	var p := {"sheet": sheet_name, "id": id, "u": u, "v": v, "z": z, "part": part, "order": order, "role": role}
	if not e.is_empty():
		p["cell"] = e["cell"]
		p["dir"] = e["dir"]
	out.append(p)


static func _is_window(e: Dictionary, storey: int, seed_value: int) -> bool:
	var i: int = e["i"]
	if i == 0 or i == int(e["n"]) - 1:
		return false
	return posmod(i + storey + (seed_value & 1), 2) == 1


## Everything that draws building `b` in `view` (see the class notes), sorted by part and order.
static func assemble(b: Dictionary, view: Dictionary = {}) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var c := cfg()
	var mode := String(view.get("mode", "full"))
	var cut: Callable = view.get("cut", Callable())
	var door_open := bool(view.get("door_open", false))
	var s := set_for(b)
	var ws := "walls_" + s
	var rect: Rect2i = b["rect"]
	var stories := maxi(1, int(b.get("box_stories", b.get("stories", 1))))
	var door: Vector2i = b.get("door", Vector2i(-999999, -999999))
	var out_dir: Vector2i = (b.get("door_front", door) as Vector2i) - door
	var seed_value := hash([int(b.get("sid", 0)), rect])
	var shop := s == "common" and (c.get("shop_types", []) as Array).has(String(b.get("type", "")))
	var plain2 := float(c.get("plain2_chance", 0.3))
	var near := near_edges(rect)
	var far := far_edges(rect)

	if mode == "occluded":
		for e in near:
			var hit: bool = e["cell"] == door and e["dir"] == out_dir
			_add(out, ws, ("stub_door_" if hit else "stub_plain_") + String(e["f"]), e["u"], e["v"], 0.0, "front",
				float(e["u"]) + float(e["v"]), "stub", e)
		for e in far:
			var hit: bool = e["cell"] == door and e["dir"] == out_dir
			_add(out, ws, ("stub_door_" if hit else "stub_plain_") + String(e["f"]), e["u"], e["v"], 0.0, "back",
				float(e["u"]) + float(e["v"]), "stub", e)
		return _sorted(out)

	if mode == "inside":
		for e in far:
			var hit: bool = e["cell"] == door and e["dir"] == out_dir
			var id := "interior_door_" if hit else ("interior_window_" if _is_window(e, 0, seed_value) else "interior_plain_")
			_add(out, ws, id + String(e["f"]), e["u"], e["v"], 0.0, "back", float(e["u"]) + float(e["v"]), "interior", e)
		for e in near:
			var hit: bool = e["cell"] == door and e["dir"] == out_dir
			var is_cut := true if not cut.is_valid() else bool(cut.call(e["cell"], e["dir"]))
			if is_cut:
				_add(out, ws, ("stub_door_" if hit else "stub_plain_") + String(e["f"]), e["u"], e["v"], 0.0, "front",
					float(e["u"]) + float(e["v"]), "stub", e)
			else:
				_add(out, ws, _wall_id(s, e, 0, door, out_dir, door_open, shop, seed_value, plain2), e["u"], e["v"], 0.0,
					"front", float(e["u"]) + float(e["v"]), "door" if hit else "wall", e)
		return _sorted(out)

	# Full: every storey of the near walls, corner posts, the roof and the extras.
	var verts: Array[Vector2] = [Vector2(rect.end.x - 0.5, rect.position.y - 0.5), Vector2(rect.position.x - 0.5, rect.end.y - 0.5),
		Vector2(rect.end.x - 0.5, rect.end.y - 0.5)]
	for st in stories:
		var z := st * STOREY
		for e in near:
			var hit: bool = st == 0 and e["cell"] == door and e["dir"] == out_dir
			_add(out, ws, _wall_id(s, e, st, door, out_dir, door_open, shop, seed_value, plain2), e["u"], e["v"], z, "front",
				st * 1000.0 + float(e["u"]) + float(e["v"]), "door" if hit else "wall", e)
		for p in verts:
			_add(out, ws, "post_outer", p.x, p.y, z, "front", st * 1000.0 + p.x + p.y + 0.3, "post")
	var top := stories * STOREY
	_roof(out, b, s, rect, top, seed_value)
	if s == "castle":
		for e in near:
			_add(out, ws, "crenel_" + String(e["f"]), e["u"], e["v"], top, "front",
				CRENEL_ORDER + float(e["u"]) + float(e["v"]), "crenel", e)
		_add(out, ws, "crenel_corner", rect.end.x - 0.5, rect.end.y - 0.5, top, "front", CRENEL_ORDER + 9999.0, "crenel")
	_sign(out, b, rect, door, out_dir)
	return _sorted(out)


static func _sorted(out: Array[Dictionary]) -> Array[Dictionary]:
	out.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a["order"]) < float(b["order"]))
	return out


static func _wall_id(s: String, e: Dictionary, st: int, door: Vector2i, out_dir: Vector2i, door_open: bool, shop: bool,
		seed_value: int, plain2: float) -> String:
	var f := String(e["f"])
	var cell: Vector2i = e["cell"]
	if st == 0 and cell == door and e["dir"] == out_dir:
		return "wall_door_%s_%s" % ["open" if door_open else "closed", f]
	if st == 0 and shop and e["dir"] == out_dir and (cell - door).length_squared() == 1:
		return "shop_open_" + f
	var upper := st > 0 and s == "wealthy"
	if _is_window(e, st, seed_value):
		return ("upper_window_" if upper else "wall_window_") + f
	if upper:
		return "upper_plain_" + f
	return ("wall_plain2_" if _frac(seed_value, [cell, st]) < plain2 else "wall_plain_") + f


## The roof: rows of one-cell slices along the ridge (far, mid..., near), or hip ends.
static func _roof(out: Array[Dictionary], b: Dictionary, s: String, rect: Rect2i, z: float, seed_value: int) -> void:
	var c := cfg()
	var spans: Array = (c.get("spans", {}) as Dictionary).get(s, [2, 3, 4])
	var ridge_x: bool
	if rect.size.x != rect.size.y:
		ridge_x = rect.size.x > rect.size.y
	else:
		ridge_x = String(b.get("door_side", "+y")) in ["+x", "-x"]
	var length := rect.size.x if ridge_x else rect.size.y
	var across := rect.size.y if ridge_x else rect.size.x
	var rows := split_span(across, spans)
	var sh := "roofs_" + s
	var r := "x" if ridge_x else "y"
	var hip := (c.get("hip_sets", []) as Array).has(s) and _frac(seed_value, "hip") < float(c.get("hip_chance", 0.5))
	var a0 := float(rect.position.y if ridge_x else rect.position.x) - 0.5
	var l0 := float(rect.position.x if ridge_x else rect.position.y) - 0.5
	var chimney := (c.get("chimney_sets", []) as Array).has(s) and String(b.get("type", "")) in ["house", "shack", "farmhouse", "manor"] \
		and _frac(seed_value, "chimney") < float(c.get("chimney_chance", 0.5))
	var ri := 0
	for span in rows:
		var mid := a0 + span * 0.5
		a0 += span
		var base := ROOF_BASE + ri * 1000.0
		var put := func(id: String, along: float) -> void:
			var u := along if ridge_x else mid
			var v := mid if ridge_x else along
			_add(out, sh, id, u, v, z, "front", base + (along - l0), "roof")
		if hip and length >= span:
			put.call("hip_%s%d_far" % [r, span], l0 + span * 0.5)
			for k in range(length - span):
				put.call("roof_%s%d_mid" % [r, span], l0 + span * 0.5 + 0.5 + k)
			put.call("hip_%s%d_near" % [r, span], l0 + length - span * 0.5)
		else:
			for k in length:
				var part := "far" if k == 0 else ("near" if k == length - 1 else "mid")
				put.call("roof_%s%d_%s" % [r, span, part], l0 + 0.5 + k)
		if chimney and ri == 0:
			var along := l0 + floorf(length * 0.5) + 0.5
			var off := 0.25  # just behind the ridge
			var u := along if ridge_x else mid - off
			var v := mid - off if ridge_x else along
			_add(out, sh, "chimney", u, v, z, "front", base + (along - l0) + 0.01, "chimney")
		ri += 1


## A trade sign on an iron bracket beside the street door, when the door is on a visible wall.
static func _sign(out: Array[Dictionary], b: Dictionary, rect: Rect2i, door: Vector2i, out_dir: Vector2i) -> void:
	var trade := String((cfg().get("signs", {}) as Dictionary).get(String(b.get("type", "")), ""))
	if trade == "" or out_dir.x < 0 or out_dir.y < 0 or out_dir == Vector2i.ZERO:
		return
	var along := Vector2i(absi(out_dir.y), absi(out_dir.x))
	for side: Vector2i in [along, -along]:
		var c := door + side
		if rect.has_point(c):
			var f := "L" if out_dir.y > 0 else "R"
			var u := float(c.x) if out_dir.y > 0 else rect.end.x - 0.5
			var v := rect.end.y - 0.5 if out_dir.y > 0 else float(c.y)
			_add(out, "props", "sign_%s_%s" % [trade, f], u, v, 0.0, "front", SIGN_ORDER, "sign",
				{"cell": c, "dir": out_dir})
			return
