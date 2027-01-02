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
const DIR3 := "res://assets/rendered/buildings3/"
## Kit v4 (owner-approved 2026-12-19, docs/art/building_kit_v4.md): voxelised 3D pieces in five wall styles, read from
## assets/rendered/kit4/. Their sheet names carry the K4 prefix ("kit4/walls4_timber"), so the kit v4 roof sheets
## (roofs_steep_clay...) never mix with the kit v3 ones of the same name. data/building_kit.json "kit4".
const DIR4 := "res://assets/rendered/kit4/"
const K4 := "kit4/"
const STOREY := 84.0
const HALF_H := 16.0  # half a tile's screen height
const ROOF_BASE := 100000.0
const SIGN_ORDER := 900000.0
const SIGN4_OUT := 0.85  # how far a kit v4 hanging sign reaches out over the street (map units)
const CRENEL_ORDER := 800000.0
## Kit v2 add-ons draw above the ground storey and below the next one (jetty: above the upper one).
const ADDON_ORDER := 500.0
const JETTY_ORDER := 1000.5
## Kit v4 porches and lean-tos: after the main roof in a slab they share (their roofs sit under its eave and
## stand out in front of it: drawn before it, its eave board showed through them).
const K4_ROOFED_ADDON_ORDER := 700000.0

static var _index: Dictionary = {}  # sheet -> {id: meta}
static var _pages: Dictionary = {}  # page path -> Texture2D (or null when missing)
static var _omitted: Dictionary = {}  # sheet -> {id: true} of ids the sheet leaves out on purpose (kit v3 "omitted")
static var _sheet_top: Dictionary = {}  # sheet -> its top-level JSON keys other than "pieces" (ground_shift...)
static var _sheet_dir: Dictionary = {}  # sheet -> the folder its file was read from (kit v3 falls back to v2 per sheet)
static var _cfg: Dictionary = {}
static var _shadowed: Dictionary = {}  # building rect -> it has cast shadow sprites (kit v3)
static var _looks: Dictionary = {}  # building key -> its look (the variety picks)
static var _plans: Dictionary = {}  # building key -> its RoofPlan (or null: the old roof rows)
static var flat_corners: Array = []  # styles whose flat roof turns every inside corner: the 3D view's (KitHouse.begin); the 2D sheets have one corner only
static var _lock := Mutex.new()  # held while the tables above are read or filled: the 3D view plans its houses on other threads (KitHouse)


## The looks and roofs are reckoned anew: the land of the houses is known now (DesertCity.begin).
static func forget_looks() -> void:
	_lock.lock()
	_plans.clear()
	_looks.clear()
	_lock.unlock()


## Tests and tools: use this config instead of data/building_kit.json (and forget the looks).
static func use_config(c: Dictionary) -> void:
	_lock.lock()
	_plans.clear()
	_cfg = c
	_looks.clear()
	_shadowed.clear()
	_lock.unlock()


## Tests: pretend these sheets are there ({sheet: {id: meta}}), e.g. the v2 catalogue before it is
## rendered. `reset()` goes back to the files.
static func use_index(idx: Dictionary) -> void:
	_lock.lock()
	_index = idx
	_sheet_dir.clear()
	_omitted.clear()
	_sheet_top.clear()
	_looks.clear()
	_shadowed.clear()
	_lock.unlock()


static func reset() -> void:
	_lock.lock()
	_plans.clear()
	_cfg = {}
	_index = {}
	_sheet_dir.clear()
	_omitted.clear()
	_sheet_top.clear()
	_looks.clear()
	_shadowed.clear()
	_lock.unlock()


static func kit_version() -> int:
	return int(cfg().get("kit_version", 1))


## True when the building asks the v2 variety pass (data/building_kit.json "variety"): kit v2 only,
## so kit v1 draws exactly as before.
static func varied() -> bool:
	var v: Dictionary = cfg().get("variety", {})
	return bool(v.get("enabled", false)) and kit_version() >= int(v.get("min_kit_version", 2))


static func has_piece(sheet_name: String, id: String) -> bool:
	return sheet(sheet_name).has(id)


## Heights in pixels of a kit v2/v3 district ("common", "barn"...) from data/building_kit.json "kit2_dims"
## (kit v3: "kit3_dims" when present): {"pl": plinth, "top": the ground storey's top, "storey": an upper
## storey's height (top - pl)}. Kit v1 has no such table: every storey is STOREY and there is no plinth.
static func dims(dims_set: String) -> Dictionary:
	var d: Dictionary = cfg().get("kit3_dims", {}) if kit_version() >= 3 and cfg().has("kit3_dims") else cfg().get("kit2_dims", {})
	var k := float(d.get("px_per_voxel", 1.7814))
	var e: Dictionary = d.get(dims_set, d.get("common", {"pl": 7, "top": 54}))
	return {"pl": float(e["pl"]) * k, "top": float(e["top"]) * k, "storey": float(int(e["top"]) - int(e["pl"])) * k}


## The dims set of a look's walls (the barn has its own) and of its roof.
static func wall_dims(lk: Dictionary) -> Dictionary:
	if lk.has("k4"):
		return dims("common")  # (kit v4 pieces are modelled to the common heights, whatever the base set)
	return dims("barn" if bool(lk.get("barn", false)) else String(lk["wall_set"]))


static func roof_dims(lk: Dictionary) -> Dictionary:
	if lk.has("k4"):
		return dims("common")
	return dims("barn" if bool(lk.get("barn_roof", false)) else String(lk["roof_set"]))


## World z (px) of the base of storey `st` (0 = ground) and of the top of the highest of `stories` storeys.
## Kit v2 walls are modelled in place: the ground wall stands on its plinth and is `top` tall, and each upper
## storey (anchored at its own base) stacks on the top of the one below.
static func storey_z(lk: Dictionary, st: int) -> float:
	if kit_version() < 2:
		return st * STOREY
	if st <= 0:
		return 0.0
	var d := wall_dims(lk)
	return float(d["top"]) + (st - 1) * float(d["storey"])


static func wall_top(lk: Dictionary, stories: int) -> float:
	if kit_version() < 2:
		return stories * STOREY
	return storey_z(lk, stories - 1) + (float(wall_dims(lk)["top"]) if stories == 1 else float(wall_dims(lk)["storey"]))


## z of the roof pieces: kit v2 roofs are modelled in place for a one-storey wall of their own set (eaves at
## that set's `top`), so the roof is lifted by the wall top minus that.
static func roof_z(lk: Dictionary, stories: int) -> float:
	if kit_version() < 2:
		return stories * STOREY
	return wall_top(lk, stories) - float(roof_dims(lk)["top"])


## The sheet folder of the configured kit version (buildings/, buildings2/, buildings3/). Kit v3 sheets
## that are not rendered yet are read from buildings2/ instead (see sheet()).
static func dir() -> String:
	var v := int(cfg().get("kit_version", 1))
	return DIR3 if v >= 3 else (DIR2 if v == 2 else DIR)


## The folders to look for a sheet's file in, in order. Kit v3: buildings3/, then buildings2/ (each sheet
## carries its own scale, so a mixed town draws). A "_glow" or "_shadow" twin stays with its base sheet's
## folder: v2 glow art does not fit v3 pieces and the other way round.
static func _dirs_for(sheet_name: String) -> Array[String]:
	if sheet_name.begins_with(K4):
		return [DIR4]
	if kit_version() < 3:
		return [dir()]
	for suffix: String in ["_glow", "_shadow"]:
		if sheet_name.ends_with(suffix):
			sheet(sheet_name.trim_suffix(suffix))
			var base_dir := String(_sheet_dir.get(sheet_name.trim_suffix(suffix), ""))
			return [base_dir] if base_dir != "" else []
	return [DIR3, DIR2]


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
	if not _cfg.is_empty():
		return _cfg  # (read once and never changed: the game asks every frame and must not wait for a thread that plans a house)
	_lock.lock()
	if _cfg.is_empty():
		_cfg = GameData.load_json("res://data/building_kit.json")
	var out := _cfg
	_lock.unlock()
	return out


## The pieces of one sheet ({} when the sheet isn't there).
static func sheet(sheet_name: String) -> Dictionary:
	_lock.lock()
	var out: Variant = _sheet_now(sheet_name)
	_lock.unlock()
	return out


static func _sheet_now(sheet_name: String) -> Dictionary:
	if not _index.has(sheet_name):
		var d: Dictionary = {}
		for folder: String in _dirs_for(sheet_name):
			var path := folder + sheet_name.trim_prefix(K4) + ".json"
			if not FileAccess.file_exists(path):
				continue
			var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
			if parsed is Dictionary:
				d = (parsed as Dictionary).get("pieces", {})
				var top: Dictionary = (parsed as Dictionary).duplicate()
				top.erase("pieces")
				_sheet_top[sheet_name] = top
				var om := {}
				for oid: Variant in (parsed as Dictionary).get("omitted", []):
					om[String(oid)] = true
				_omitted[sheet_name] = om
				var sc := ArtScale.sheet_scale(parsed)
				for k: String in d:
					(d[k] as Dictionary)["dir"] = folder
					if sc != 1.0 and not (d[k] as Dictionary).has("scale"):
						(d[k] as Dictionary)["scale"] = sc
				_sheet_dir[sheet_name] = folder
				break
		_index[sheet_name] = d
	return _index[sheet_name]


## True for an id the sheet leaves out on purpose (its "omitted" list): draw nothing, no placeholder.
static func is_omitted(sheet_name: String, id: String) -> bool:
	_lock.lock()
	var out: Variant = _is_omitted_now(sheet_name, id)
	_lock.unlock()
	return out


static func _is_omitted_now(sheet_name: String, id: String) -> bool:
	sheet(sheet_name)
	return (_omitted.get(sheet_name, {}) as Dictionary).has(id)


## [sx, sy] map px a ground shadow moves per px of lift (top-level "ground_shift" of a shadow sheet).
static func ground_shift(shadow_sheet: String) -> Vector2:
	_lock.lock()
	var out: Variant = _ground_shift_now(shadow_sheet)
	_lock.unlock()
	return out


static func _ground_shift_now(shadow_sheet: String) -> Vector2:
	sheet(shadow_sheet)
	var a: Array = (_sheet_top.get(shadow_sheet, {}) as Dictionary).get("ground_shift", [1.1527, -0.1547])
	return Vector2(float(a[0]), float(a[1]))


static func meta(p: Dictionary) -> Dictionary:
	var m: Dictionary = sheet(String(p["sheet"])).get(String(p["id"]), {})
	if p.has("clip") and not m.is_empty():
		return _clipped(m, float(p["clip"]))
	return m


## A vertex piece cut off above `top` map px over its anchor (the posts of a cut-away wall: stub height).
static func _clipped(m: Dictionary, top: float) -> Dictionary:
	var k := float(m.get("scale", 1.0))
	var r: Array = m["rect"]
	var a: Array = m["anchor"]
	var cut := maxi(0, int(float(a[1]) - top * k))  # sheet rows above `top`
	if cut <= 0:
		return m
	cut = mini(cut, int(r[3]) - 1)
	var c := m.duplicate()
	c["rect"] = [r[0], int(r[1]) + cut, r[2], int(r[3]) - cut]
	c["anchor"] = [a[0], int(a[1]) - cut]
	return c


## Loads every sheet's index and page now (while the game loads), so the first building drawn in each
## style does not stop a frame for it (tens of ms a page).
static func warm_up() -> void:
	if DisplayServer.get_name() == "headless":
		return  # (tests and boot checks draw nothing: no need to hold every page)
	for f: String in _warm_sheets():
		var pieces := sheet(f)
		var seen := {}
		for id: String in pieces:
			var m: Dictionary = pieces[id]
			var pg := String(m.get("page", ""))
			if pg != "" and not seen.has(pg):
				seen[pg] = true
				page(m)


## warm_up() cut into pieces for CityArtLoader: one step per sheet, its pages loaded on the engine's
## loader threads.
static func warm_steps() -> Array[Callable]:
	var out: Array[Callable] = []
	if DisplayServer.get_name() == "headless":
		return out
	for f: String in _warm_sheets():
		out.append(func() -> Callable:
			var wanted := {}  # path -> true
			var pieces := sheet(f)
			for id: String in pieces:
				var m: Dictionary = pieces[id]
				var path := String(m.get("dir", dir())) + String(m.get("page", ""))
				if String(m.get("page", "")) != "" and not _pages.has(path) and ResourceLoader.exists(path):
					wanted[path] = true
			for path: String in wanted:
				ResourceLoader.load_threaded_request(path)
			return func() -> bool:
				for path: String in wanted:
					if ResourceLoader.load_threaded_get_status(path) == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
						return false
				for path: String in wanted:
					var tex := ResourceLoader.load_threaded_get(path) as Texture2D
					if not _pages.has(path):
						_pages[path] = tex
				return true)
	return out


## The sheets warm_up() loads: every sheet of the kit version's folder, and the kit v4 ones when kit v4 is on.
static func _warm_sheets() -> Array[String]:
	var out: Array[String] = []
	for f: String in DirAccess.get_files_at(dir()):
		if f.ends_with(".json"):
			out.append(f.trim_suffix(".json"))
	if k4_on():
		for f: String in DirAccess.get_files_at(DIR4):
			if f.ends_with(".json"):
				out.append(K4 + f.trim_suffix(".json"))
	return out


## The texture of a piece's page (null when it can't be loaded).
static func page(m: Dictionary) -> Texture2D:
	var file := String(m.get("page", ""))
	var path := String(m.get("dir", dir())) + file
	if not _pages.has(path):
		_pages[path] = load(path) as Texture2D if file != "" and ResourceLoader.exists(path) else null
	return _pages[path]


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
	if kit_version() >= 2 and c.has("type_sets_v2"):
		ts = ts.duplicate()
		ts.merge(c["type_sets_v2"], true)  # (barns and farmhouses in the farm set)
	var ds: Dictionary = c.get("district_sets", {})
	if dt.has(d + ":" + t):
		s = String(dt[d + ":" + t])
	elif ts.has(t):
		s = String(ts[t])
	elif ds.has(d):
		s = String(ds[d])
	# A roof row must fit the set's spans: too narrow for civic/castle slices -> common.
	var spans: Array = (c.get("spans", {}) as Dictionary).get(s, [2, 3, 4])
	var side := 1 << 20
	for pr in BuildingShape.parts_of(b):
		side = mini(side, mini(pr.size.x, pr.size.y))
	if side < int(spans.min()):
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


## The outline edges on the viewer side: +y (facing L) then +x (facing R). `shape` is a Rect2i or the
## parts of a building (Array[Rect2i]); "i" and "n" count along a straight run of edges.
static func near_edges(shape: Variant) -> Array[Dictionary]:
	return _edges(_parts_arg(shape), true)


## The outline edges at the back: -y (an L-facing inner face) then -x (R).
static func far_edges(shape: Variant) -> Array[Dictionary]:
	return _edges(_parts_arg(shape), false)


static func _parts_arg(shape: Variant) -> Array[Rect2i]:
	if shape is Rect2i:
		return [shape as Rect2i]
	var out: Array[Rect2i] = []
	for r in (shape as Array):
		out.append(Rect2i(r))
	return out


static func _edges(parts: Array[Rect2i], near: bool) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var dy := Vector2i(0, 1 if near else -1)
	var dx := Vector2i(1 if near else -1, 0)
	var cells := BuildingShape.cells(parts)
	for pass_i in 2:
		var d := dy if pass_i == 0 else dx
		var found: Array[Vector2i] = []
		for c in cells:
			if not BuildingShape.contains(parts, c + d):
				found.append(c)
		# Runs: along x for a y-facing edge (same y), along y for an x-facing one, in order.
		found.sort_custom(func(a: Vector2i, b: Vector2i) -> bool:
			return (a.y < b.y or (a.y == b.y and a.x < b.x)) if pass_i == 0 else (a.x < b.x or (a.x == b.x and a.y < b.y)))
		var k := 0
		while k < found.size():
			var e := k
			while e + 1 < found.size() and _next_in_run(found[e], found[e + 1], pass_i):
				e += 1
			var n := e - k + 1
			for t in n:
				var c := found[k + t]
				if pass_i == 0:
					out.append({"cell": c, "dir": d, "u": float(c.x), "v": c.y + 0.5 * d.y, "f": "L", "i": t, "n": n})
				else:
					out.append({"cell": c, "dir": d, "u": c.x + 0.5 * d.x, "v": float(c.y), "f": "R", "i": t, "n": n})
			k = e + 1
	return out


static func _next_in_run(a: Vector2i, b: Vector2i, pass_i: int) -> bool:
	return (b.y == a.y and b.x == a.x + 1) if pass_i == 0 else (b.x == a.x and b.y == a.y + 1)


## Corner posts of the near outline: both ends of every run of near edges (the 3 corners of a rectangle).
static func _near_verts(near: Array[Dictionary]) -> Array[Vector2]:
	var seen := {}
	var out: Array[Vector2] = []
	for e in near:
		if int(e["i"]) != 0 and int(e["i"]) != int(e["n"]) - 1:
			continue
		var u: float = e["u"]
		var v: float = e["v"]
		var ends: Array[Vector2] = []
		if String(e["f"]) == "L":
			ends = [Vector2(u - 0.5, v), Vector2(u + 0.5, v)]
		else:
			ends = [Vector2(u, v - 0.5), Vector2(u, v + 0.5)]
		# (u, v are the edge midpoint: the post sits at the run's end, and u, v are cell-centred along it)
		var at: Vector2 = ends[0] if int(e["i"]) == 0 else ends[1]
		if int(e["n"]) == 1:
			for p in ends:
				if not seen.has(p):
					seen[p] = true
					out.append(p)
		elif not seen.has(at):
			seen[at] = true
			out.append(at)
	return out


static func _frac(seed_value: int, salt: Variant) -> float:
	return float(posmod(hash([seed_value, salt]), 10000)) / 10000.0


static func _add(out: Array[Dictionary], sheet_name: String, id: String, u: float, v: float, z: float, part: String,
		order: float, role: String, e: Dictionary = {}) -> void:
	if is_omitted(sheet_name, id):
		return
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


## The look of a building: where its walls and roof come from, how many storeys it shows, the roof
## form and every add-on. Kit v1 (or "variety" off): the plain look (wall set = roof set = set_for,
## the box storeys, nothing added), which assemble() draws exactly as it always did. Kit v2: weighted
## picks from data/building_kit.json "variety" (per base material set) and "type_looks" (per type),
## all dice from hash([vseed, "variety", sid]) so no other stream moves. Cached per building.
static func look(b: Dictionary) -> Dictionary:
	_lock.lock()
	var out: Variant = _look_now(b)
	_lock.unlock()
	return out


static func _look_now(b: Dictionary) -> Dictionary:
	var rect: Rect2i = b["rect"]
	var stories := maxi(1, int(b.get("box_stories", b.get("stories", 1))))
	var key := hash([int(b.get("vseed", 0)), int(b.get("sid", 0)), rect, String(b.get("type", "")), b.get("parts", []), stories,
		String(b.get("district", ""))])
	if _looks.has(key):
		return _looks[key]
	var base := set_for(b)
	var lk := {"vary": false, "base_set": base, "wall_set": base, "roof_set": base, "storeys": stories}
	if varied():
		lk = _pick_look(b, base, stories)
	if k4_on():
		_k4_look(b, lk)
	_looks[key] = lk
	return lk


## How many cells in front (+x, +y) of another building `b`'s roof can still cover it on screen
## (data/building_kit.json "occlusion"): from the drawn wall top plus the roof's rise.
static func occlude_reach(b: Dictionary) -> int:
	var o: Dictionary = cfg().get("occlusion", {})
	var h := wall_top(look(b), int(look(b)["storeys"])) + float(o.get("roof_px", 60.0))
	return maxi(int(o.get("min_cells", 3)), ceili(h / maxf(1.0, float(o.get("px_per_cell", 32.0)))))


## --- Cut low when a building covers the hero (open cities) ---------------------------------------
## Map x/y are in cells (a cell centre is an integer, a building's edges are half cells out), z in
## pixels. One cell step in both x and y moves a point 32 px up the screen, exactly what one step of
## height z does, so the view ray from a point toward the camera is (x + t, y + t, z + 32 t). A
## building covers the hero when that ray, from the hero's body (data "occlusion" `hero_z`), runs into
## the building's footprint (any part of an L/T/U) below the building's drawn top.
const RAY_PX_PER_CELL := 32.0


## Drawn height of a building for the cover test: the wall top plus a little of the roof's eave.
static func cover_height(b: Dictionary) -> float:
	var o: Dictionary = cfg().get("occlusion", {})
	var lk := look(b)
	return wall_top(lk, int(lk["storeys"])) + float(o.get("cover_roof_px", 16.0))


## True when building `b` hides the hero standing on `hero` (a cell outside it). `grow` > 0 is the
## hysteresis for a building that is cut already: its footprint and height count a bit bigger.
static func hides_hero(b: Dictionary, hero: Vector2i, grow := 0.0) -> bool:
	var o: Dictionary = cfg().get("occlusion", {})
	var parts := BuildingShape.parts_of(b)
	for r in parts:
		if r.has_point(hero):
			return false  # the hero is inside it: the inside view handles that
	var max_t := float(o.get("max_cells", 8.0)) + grow
	var h := -1.0
	var zs: Array = o.get("hero_z", [34.0])
	var street: Array = o.get("street_cells", [[1, 0], [0, 1], [1, 1]])
	var street_z := float(o.get("street_z", 6.0))
	for r in parts:
		var x0 := float(r.position.x) - 0.5 - grow
		var y0 := float(r.position.y) - 0.5 - grow
		var x1 := float(r.end.x) - 0.5 + grow
		var y1 := float(r.end.y) - 0.5 + grow
		var tries: Array = []  # [hero x, hero y, z]
		for z in zs:
			tries.append([float(hero.x), float(hero.y), float(z)])
		for d in street:
			tries.append([float(hero.x + int(d[0])), float(hero.y + int(d[1])), street_z])
		for t3: Array in tries:
			var tin := maxf(maxf(x0 - float(t3[0]), y0 - float(t3[1])), 0.0)
			var tout := minf(x1 - float(t3[0]), y1 - float(t3[1]))
			if tout <= tin or tin > max_t:
				continue
			if h < 0.0:
				h = cover_height(b) + grow * float(o.get("release_px", 24.0))
			if float(t3[2]) + RAY_PX_PER_CELL * tin <= h:
				return true
	return false


## The rects of the buildings that hide the hero now, from the ones that did (`current`: rect ->
## true; those are judged with the hysteresis `release_cells`). `buildings` are building dicts.
static func update_cover(buildings: Array, hero: Vector2i, current: Dictionary) -> Dictionary:
	var out := {}
	var o: Dictionary = cfg().get("occlusion", {})
	var release := float(o.get("release_cells", 0.6))
	var near := float(o.get("max_cells", 8.0)) + release + 6.0
	for b: Dictionary in buildings:
		var r: Rect2i = b["rect"]
		# (cheap reject: only a building on the +x/+y side, within reach, can stand in front of the hero)
		if r.end.x < hero.x or r.end.y < hero.y or r.position.x > hero.x + near or r.position.y > hero.y + near:
			continue
		if hides_hero(b, hero, release if current.has(r) else 0.0):
			out[r] = true
	return out


## A weighted pick (weights: key -> weight) with the dice `h` and a salt; `fallback` when no weight.
static func _pick(weights: Dictionary, h: int, salt: String, fallback: String) -> String:
	var keys: Array = weights.keys()
	keys.sort()
	var total := 0.0
	for k in keys:
		total += maxf(0.0, float(weights[k]))
	if total <= 0.0:
		return fallback
	var roll := _frac(h, salt) * total
	var last := fallback
	for k in keys:
		var w := maxf(0.0, float(weights[k]))
		if w <= 0.0:
			continue
		last = String(k)
		roll -= w
		if roll < 0.0:
			return last
	return last


## The spans (ridge-to-eave widths in cells) a roof set has; barn thatch has its own.
static func spans_of(set_name: String) -> Array:
	return (cfg().get("spans", {}) as Dictionary).get(set_name, [2, 3, 4])


## Rows for a width `w` the spans cannot tile exactly (a 5-wide barn with spans 3 and 4): the fewest rows
## of the widest span that cover it, trimmed to the narrowest span that still does.
static func _overshoot_rows(w: int, spans: Array) -> Array[int]:
	var out: Array[int] = []
	var hi := int(spans.max())
	var n := maxi(1, ceili(float(w) / float(hi)))
	var each := maxi(int(spans.min()), ceili(float(w) / float(n)))
	for i in n:
		out.append(each)
	return out


## True when every part's roof can be split into rows the set has.
static func roof_fits(spans: Array, parts: Array[Rect2i]) -> bool:
	for pr in parts:
		if split_span(mini(pr.size.x, pr.size.y), spans).is_empty():
			return false
	return true


static func _pick_look(b: Dictionary, base: String, stories: int) -> Dictionary:
	var c := cfg()
	var root: Dictionary = c["variety"]
	var vc: Dictionary = root.get(base, root.get("common", {}))
	var type := String(b.get("type", ""))
	var h := hash([int(b.get("vseed", 0)), "variety", int(b.get("sid", 0))])
	var parts := BuildingShape.parts_of(b)
	var lk := {"vary": true, "base_set": base}
	# Walls and roof: a set whose sheet is not there, or whose spans do not fit, is the base set.
	var tl: Dictionary = {}
	if (c.get("shop_types", []) as Array).has(type):
		tl.merge(c.get("shop_looks", {}), true)
	tl.merge((c.get("type_looks", {}) as Dictionary).get(type, {}), true)
	var ws := _pick(vc.get("wall_sets", {}), h, "wall", base)
	if sheet("walls_" + ws).is_empty():
		ws = base
	if String(tl.get("lean_to", "")) != "" and not has_piece("walls_" + ws, "lean_roof_L") and has_piece("walls_" + base, "lean_roof_L"):
		ws = base  # (a lean-to needs the slum, common or farm walls)
	var rs := _pick(vc.get("roof_sets", {}), h, "roof", base)
	if sheet("roofs_" + rs).is_empty() or not roof_fits(spans_of(rs), parts):
		rs = base
	# A type with its own set (the barn: farm walls and roof, never the farmhouse's whitewash and thatch).
	var forced_w := String((root.get("type_wall_set", {}) as Dictionary).get(type, ""))
	if forced_w != "" and not sheet("walls_" + forced_w).is_empty():
		ws = forced_w
	var forced_r := String((root.get("type_roof_set", {}) as Dictionary).get(type, ""))
	if forced_r != "" and not sheet("roofs_" + forced_r).is_empty():
		rs = forced_r
	lk["wall_set"] = ws
	lk["roof_set"] = rs
	# Storeys shown: never fewer than the interior has, one more at most (an unenterable loft).
	var vis := stories
	var weights: Dictionary = vc.get("storeys", {})
	if not (root.get("fixed_storey_types", []) as Array).has(type) and not weights.is_empty():
		var want := int(_pick(weights, h, "storeys", str(stories)))
		vis = clampi(want, stories, maxi(stories, mini(stories + int(root.get("extra_storeys_max", 1)), 3)))
	if (root.get("single_storey_types", []) as Array).has(type):
		vis = 1  # (the barn: one storey under its own roof, no visual loft; the interior has one floor too)
	lk["storeys"] = vis
	# What the type adds.
	var chance := func(k: String) -> float: return float(tl.get(k, vc.get(k, 0.0)))
	lk["hip"] = _pick(vc.get("roof_forms", {}), h, "form", "gable") == "hip" and (c.get("hip_sets", []) as Array).has(rs)
	lk["dormer"] = _frac(h, "dormer") < chance.call("dormer_chance")
	lk["chimney"] = bool(tl.get("chimney", false)) or ((root.get("chimney_types", []) as Array).has(type) \
		and _frac(h, "chimney") < chance.call("chimney_chance"))
	lk["chimney_var"] = posmod(hash([h, "chimney_var"]), 3)
	lk["jetty"] = vis >= 2 and _frac(h, "jetty") < chance.call("jetty_chance")
	lk["balcony"] = vis >= 2 and _frac(h, "balcony") < chance.call("balcony_chance")
	lk["flower_box"] = _frac(h, "flower") < chance.call("flower_box_chance")
	lk["ivy"] = _frac(h, "ivy") < chance.call("ivy_chance")
	lk["vine"] = _frac(h, "vine") < float((c.get("greenery", {}) as Dictionary).get("vine_share", 0.25))
	lk["porch"] = bool(tl.get("porch", false))
	lk["lean_to"] = String(tl.get("lean_to", ""))
	lk["shop"] = String(tl.get("shop_front", "")) in ["open", "bay"]
	lk["bay"] = String(tl.get("shop_front", "")) == "bay"
	lk["boards"] = ws == "slum" and _frac(h, "boards") < chance.call("boards_chance")
	lk["lantern"] = bool(tl.get("lantern", false)) or _frac(h, "lantern") < chance.call("lantern_chance")
	lk["joists"] = _frac(h, "joists") < chance.call("joists_chance")
	lk["awning"] = bool(lk["shop"]) and bool(tl.get("awning", false))
	lk["cart_door"] = bool(tl.get("cart_door", false))
	lk["cart_pick"] = posmod(hash([h, "cart"]), 2)
	lk["sign"] = String(tl.get("sign", "hanging"))
	lk["dressing"] = (tl.get("dressing", []) as Array).duplicate()
	lk["mid2"] = float(vc.get("mid2_chance", 0.0))
	lk["plain3"] = float(vc.get("plain3_chance", 0.0))
	lk["dice"] = h
	lk["barn"] = type == "barn" and ws == "farm"
	if lk["barn"] and not has_piece("walls_farm", "barn_wall_plain3_L"):
		lk["plain3"] = 0.0  # (no third weathering variant in the barn set: never the farmhouse's)
	lk["barn_roof"] = type == "barn" and rs == "farm" and not sheet("roofs_farm").is_empty() and has_piece("roofs_farm", String((root.get("type_roof_prefix", {}) as Dictionary).get(type, "barn_")) + "roof_x3_mid")
	return lk


## Everything that draws building `b` in `view` (see the class notes), sorted by part and order.
static func assemble(b: Dictionary, view: Dictionary = {}) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var c := cfg()
	var mode := String(view.get("mode", "full"))
	var cut: Callable = view.get("cut", Callable())
	var door_open := bool(view.get("door_open", false))
	var closed := bool(view.get("closed", false))  # a shop shut for the night: its shop_closed front
	var lk := look(b)
	var s := String(lk["wall_set"])
	var ws := wall_sheet(lk)
	var rect: Rect2i = b["rect"]
	var parts := BuildingShape.parts_of(b)
	var stories := int(lk["storeys"])
	var door: Vector2i = b.get("door", Vector2i(-999999, -999999))
	var out_dir: Vector2i = (b.get("door_front", door) as Vector2i) - door
	var seed_value := hash([int(b.get("sid", 0)), rect])
	var vary := bool(lk["vary"])
	var shop: bool = bool(lk["shop"]) if vary else (s == "common" and (c.get("shop_types", []) as Array).has(String(b.get("type", ""))))
	if shop and not has_piece(ws, "shop_open_L"):
		shop = false  # (kit v4 has no shop fronts yet: the shop's front is an ordinary wall)
	var plain2 := float(c.get("plain2_chance", 0.3))
	var near := near_edges(parts)
	var far := far_edges(parts)
	var cart_cell := _cart_cell(lk, near, door, out_dir) if vary and bool(lk["cart_door"]) else Vector2i(-999999, -999999)

	if mode == "occluded":
		_stub_parts(out, ws, lk, near, far, Callable(), "occluded", door, out_dir)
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
		_stub_parts(out, ws, lk, near, far, Callable(), "inside", door, out_dir)  # (hero inside: every near wall is cut to a stub, not only those before his room)
		for e in far:
			var hit: bool = e["cell"] == door and e["dir"] == out_dir
			var id := "interior_door_" if hit else ("interior_window_" if _is_window(e, 0, seed_value) else "interior_plain_")
			_add(out, ws, id + String(e["f"]), e["u"], e["v"], 0.0, "back", float(e["u"]) + float(e["v"]), "interior", e)
		for e in near:
			var hit: bool = e["cell"] == door and e["dir"] == out_dir
			var is_cut := true  # (hero inside: every near wall is a stub, not only those before his room; owner 2026-12-07)
			if is_cut:
				_add(out, ws, ("stub_door_" if hit else "stub_plain_") + String(e["f"]), e["u"], e["v"], 0.0, "front",
					float(e["u"]) + float(e["v"]), "stub", e)
			else:
				_add(out, ws, _wall_id(lk, s, e, 0, door, out_dir, door_open, shop, cart_cell, seed_value, plain2, closed), e["u"], e["v"], 0.0,
					"front", float(e["u"]) + float(e["v"]), "door" if hit else "wall", e)
		return _sorted(out)

	# Full: every storey of the near walls, corner posts, the roof and the extras.
	var verts := _near_verts(near)
	var window_edges: Array[Dictionary] = []  # ground-floor windows (flower boxes)
	var plain_edges: Array[Dictionary] = []  # ground-floor walls with nothing on them (ivy, lean-to)
	var plinth := kit_version() >= 2 and has_piece(ws, "plinth_L")
	var pl_px := float(wall_dims(lk)["pl"]) if kit_version() >= 2 else 0.0
	var k4 := lk.has("k4")
	var inner := inside_verts(parts) if k4 else {}
	for st in stories:
		var z := storey_z(lk, st)
		if k4 and st > 0:
			# (kit v4: an upper storey sits a hair lower, so its foot covers the whole top of the wall below: the lower
			# wall's light cap showed as a storey line, owner 2026-12-20)
			z -= float(k4_cfg().get("upper_sink_px", 0.0))
		if st == 0 and plinth:
			for e in near:
				if e["cell"] == door and e["dir"] == out_dir:
					continue  # (no plinth stones across the doorway)
				_add(out, ws, _pfx(ws, "plinth_" + String(e["f"]), bool(lk.get("barn", false))), e["u"], e["v"], 0.0, "front",
					float(e["u"]) + float(e["v"]) - 0.1, "plinth", e)
			for p in verts:
				if inner.has(p) and has_piece(ws, "plinth_corner_inner"):
					# (kit v4: an inside corner is drawn after the two wall pieces beside it, or their run ends cover it)
					_add(out, ws, "plinth_corner_inner", p.x, p.y, 0.0, "front", float(p.x) + float(p.y) + 0.5, "plinth")
					continue
				_add(out, ws, "plinth_corner", p.x, p.y, 0.0, "front", float(p.x) + float(p.y) + 0.25, "plinth")
		for e in near:
			var hit: bool = st == 0 and e["cell"] == door and e["dir"] == out_dir
			var id := _wall_id(lk, s, e, st, door, out_dir, door_open, shop, cart_cell, seed_value, plain2, closed)
			var shown := _boards(ws, id) if bool(lk.get("boards", false)) else id
			_add(out, ws, _pfx(ws, shown, bool(lk.get("barn", false))), e["u"], e["v"], z, "front",
				st * 1000.0 + float(e["u"]) + float(e["v"]), "door" if hit else "wall", e)
			if st == 0 and vary:
				if id.begins_with("wall_window_"):
					window_edges.append(e)
				elif id.begins_with("wall_plain") and not hit:
					plain_edges.append(e)
				elif id.begins_with("shop_") and bool(lk["awning"]) and not closed:  # (the awning is taken in at night)
					var cols: Array = (cfg().get("greenery", {}) as Dictionary).get("awning_colours", ["red"])
					var col := String(cols[posmod(hash([lk["dice"], "awning", e["cell"]]), cols.size())])
					if not _add_opt(out, "props", "awning1_%s_%s" % [col, e["f"]], e["u"], e["v"], 0.0, ADDON_ORDER + float(e["u"]) + float(e["v"]), "addon", e):
						_add_opt(out, "props", "awning_" + String(e["f"]), e["u"], e["v"], 0.0, ADDON_ORDER + float(e["u"]) + float(e["v"]), "addon", e)
		for p in verts:
			if k4:
				# kit v4: an upper post is anchored at its storey's base like the upper walls; an inside corner has its own
				# post, drawn after the wall pieces beside it
				var pid := ("post_inner" if inner.has(p) else "post_outer") + ("_upper" if st > 0 else "")
				_add(out, ws, pid, p.x, p.y, z, "front", st * 1000.0 + p.x + p.y + (0.55 if inner.has(p) else 0.3), "post")
				continue
			# (the v2 post is modelled with its foot on the plinth top, so upper posts start a plinth lower)
			_add(out, ws, _pfx(ws, "post_outer", bool(lk.get("barn", false))), p.x, p.y, z - (pl_px if st > 0 else 0.0), "front",
				st * 1000.0 + p.x + p.y + 0.3, "post")
	var top := wall_top(lk, stories)
	_roof(out, b, lk, parts, roof_z(lk, stories), seed_value, view.get("roofs", ROOF_PLAN))
	if s == "castle" and not lk.has("k4"):
		for e in near:
			_add(out, ws, "crenel_" + String(e["f"]), e["u"], e["v"], top, "front",
				CRENEL_ORDER + float(e["u"]) + float(e["v"]), "crenel", e)
		_add(out, ws, "crenel_corner", rect.end.x - 0.5, rect.end.y - 0.5, top, "front", CRENEL_ORDER + 9999.0, "crenel")
	if not vary or String(lk["sign"]) != "none":
		_sign(out, b, lk, parts, door, out_dir)
	if vary:
		_addons(out, b, lk, parts, near, window_edges, plain_edges, door, out_dir, stories)
	return _sorted(out)


## What the kit's wall pieces rely on and the inside and occluded views used to leave out (owner report 2026-11-30:
## outside paving between the back wall and the room, floor outside the front wall's foot, a see-through slit at a
## corner). Every wall, stub and interior piece is modelled from the plinth top up (kit3_dims "pl": 12.5 map px in the
## common set) and its body stops about 4 px short of each vertex, where a post stands. So a view needs the plinth
## stones under its walls and a post at every outline vertex; without them the wall floats and the ground behind it
## shows through the gap and the slit. A back wall seen from inside gets the same plinth sprite (its +y or +x face is
## the one that faces the room). `cut`: whether a near wall is a cut-away stub; posts where only stubs meet are cut
## to the stub's height (stubs are 16 px of wall above the plinth).
static func _stub_parts(out: Array[Dictionary], ws: String, lk: Dictionary, near: Array[Dictionary], far: Array[Dictionary],
		cut: Callable, mode: String, door := Vector2i(-999999, -999999), out_dir := Vector2i.ZERO) -> void:
	if kit_version() < 2:
		return
	var barn := bool(lk.get("barn", false))
	var plinth := has_piece(ws, "plinth_L")
	var all: Array[Dictionary] = []
	all.append_array(near)
	all.append_array(far)
	# per vertex: does any wall of it stand full height, does any of them sit on the near side
	var verts := {}
	for e in all:
		var is_near: bool = near.has(e)
		var full: bool = not is_near or (mode == "inside" and cut.is_valid() and not bool(cut.call(e["cell"], e["dir"])))
		if mode == "occluded":
			full = false
		var u: float = e["u"]
		var v: float = e["v"]
		var ends: Array[Vector2] = []
		if String(e["f"]) == "L":
			ends.assign([Vector2(u - 0.5, v), Vector2(u + 0.5, v)])
		else:
			ends.assign([Vector2(u, v - 0.5), Vector2(u, v + 0.5)])
		for w in ends:
			var rec: Array = verts.get(w, [false, false, []])
			rec[0] = rec[0] or full
			rec[1] = rec[1] or is_near
			(rec[2] as Array).append(String(e["f"]) + str(e["dir"]))  # (the two edges of a joint inside a straight run say the same)
			verts[w] = rec
		if plinth and not (e["cell"] == door and e["dir"] == out_dir):  # (no plinth stones across the doorway)
			_add(out, ws, _pfx(ws, "plinth_" + String(e["f"]), barn), u, v, 0.0, "front" if is_near else "back",
				u + v - 0.1, "plinth", e)
	var stub_top := 0.0
	if has_piece(ws, "stub_plain_L"):
		var sm: Dictionary = sheet(ws).get("stub_plain_L", {})
		stub_top = float((sm["anchor"] as Array)[1]) / float(sm.get("scale", 1.0)) - HALF_H - 1.0  # (the stub's top at its end: the sprite's top row less the slope of its edge)
	for w: Vector2 in verts:
		var rec: Array = verts[w]
		var keys: Array = rec[2]
		if keys.size() == 2 and keys[0] == keys[1]:
			continue  # (the joint between two pieces of one straight run: their bodies meet, no post)
		var part := "front" if rec[1] else "back"
		if plinth:
			_add(out, ws, "plinth_corner", w.x, w.y, 0.0, part, w.x + w.y + 0.25, "plinth")
		if has_piece(ws, "post_outer"):
			_add(out, ws, _pfx(ws, "post_outer", barn), w.x, w.y, 0.0, part, w.x + w.y + 0.3, "post")
			if not rec[0] and stub_top > 0.0:
				out[out.size() - 1]["clip"] = stub_top


## The board-clad slum variant of a wall id (boards_plain, boards_window, boards_door, upper_boards...), when the sheet has it.
static func _boards(ws: String, id: String) -> String:
	var f := id.substr(id.length() - 1)
	var base := id.trim_suffix("_" + f)
	var to := {"wall_plain": "boards_plain", "wall_plain2": "boards_plain", "wall_plain3": "boards_plain", "wall_window": "boards_window",
		"wall_door_closed": "boards_door", "upper_plain": "upper_boards", "upper_window": "upper_boards_window"}
	if to.has(base) and has_piece(ws, "%s_%s" % [to[base], f]):
		return "%s_%s" % [to[base], f]
	return id


## Draw sort (layering): the ground box a piece stands on or covers, [u0, v0, u1, v1] in map units (cell
## centres at whole numbers). Building cuts every piece into screen columns and sorts each column by the
## front-most point of this box in it (front_at), so a walker is drawn in front of a piece where it stands
## nearer the camera than the piece's footprint in its own column, and behind it elsewhere. Walls are the
## line of their edge, things hung on a wall stand a little out from it, porches and lean-tos cover the
## ground in front, a post is its grid vertex, a roof (and its chimney) its part's rectangle ("fp").
static func footprint(p: Dictionary) -> Array:
	if p.has("fp"):
		return p["fp"]
	var u := float(p["u"])
	var v := float(p["v"])
	var d: Vector2i = p.get("dir", Vector2i.ZERO)
	if not p.has("cell") or d == Vector2i.ZERO:
		if String(p["sheet"]).begins_with("walls_") or String(p["sheet"]).begins_with(K4 + "walls4_") \
				or String(p["role"]) in ["post", "plinth", "crenel"]:
			return [u, v, u, v]  # a vertex piece
		return [u - 0.4, v - 0.4, u + 0.4, v + 0.4]  # dressing standing on a cell
	var id := String(p["id"])
	var out := 0.0
	var along := 1
	if id.begins_with("lean_"):
		out = 1.0
		along = maxi(1, int(id.trim_prefix("lean_to").left(1))) if id.begins_with("lean_to") else 1
	elif id.begins_with("porch_"):
		out = 0.3  # (steps and porch roof: a walker on the door's front cell is in front of them)
		along = maxi(1, int(id.trim_prefix("porch_long").left(1))) if id.begins_with("porch_long") else 1
	elif not String(p["role"]) in ["wall", "door", "plinth", "stub", "interior", "crenel"]:
		# Hung on the wall: flat things just off it, the ones that stand out (awnings, jetties, balconies,
		# racks) a little further (under 0.31, so a walker in front still covers them over its width).
		out = 0.1 if id.begins_with("flower_box") or id.begins_with("ivy") or id.begins_with("vine") 			or id.begins_with("lantern") or id.begins_with("sign") else 0.3
	if d.y != 0:  # an L edge (along u)
		var vo := v + out * float(d.y)
		return [u - 0.5, minf(v, vo), u - 0.5 + along, maxf(v, vo)]
	var uo := u + out * float(d.x)
	return [minf(u, uo), v - 0.5, maxf(u, uo), v - 0.5 + along]


## The depth (u + v) of the front-most point of box `fp` on screen column t = u - v (clamped into the box's
## columns). A walker at cell c is in front of that point when c.x + c.y is larger (on its own column).
static func front_at(fp: Array, t: float) -> float:
	var u0 := float(fp[0])
	var v0 := float(fp[1])
	var u1 := float(fp[2])
	var v1 := float(fp[3])
	t = clampf(t, u0 - v1, u1 - v0)
	return 2.0 * minf(v1, u1 - t) + t


static func _sorted(out: Array[Dictionary]) -> Array[Dictionary]:
	out.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a["order"]) < float(b["order"]))
	return out


## `id` with the barn_ prefix when the building is a barn and the sheet has the barn piece.
static func _pfx(sheet_name: String, id: String, barn: bool) -> String:
	return "barn_" + id if barn and has_piece(sheet_name, "barn_" + id) else id


## An optional piece (add-ons, dressing): only added when the sheet has it, so kit v1 and a partly
## rendered v2 skip it instead of failing the whole building.
static func _add_opt(out: Array[Dictionary], sheet_name: String, id: String, u: float, v: float, z: float, order: float,
		role: String, e: Dictionary = {}) -> bool:
	if not has_piece(sheet_name, id):
		return false
	_add(out, sheet_name, id, u, v, z, "front", order, role, e)
	return true


## The cell of the wall edge beside the street door that the cart door replaces ("cart_pick" chooses the
## side, the other when that one is not a wall of the building).
static func _cart_cell(lk: Dictionary, near: Array[Dictionary], door: Vector2i, out_dir: Vector2i) -> Vector2i:
	if out_dir.x < 0 or out_dir.y < 0 or out_dir == Vector2i.ZERO:
		return Vector2i(-999999, -999999)
	var along := Vector2i(absi(out_dir.y), absi(out_dir.x))
	var sides: Array = [along, -along] if int(lk["cart_pick"]) == 0 else [-along, along]
	for sd: Vector2i in sides:
		for e in near:
			if e["cell"] == door + sd and e["dir"] == out_dir:
				return door + sd
	return Vector2i(-999999, -999999)


static func _wall_id(lk: Dictionary, s: String, e: Dictionary, st: int, door: Vector2i, out_dir: Vector2i, door_open: bool,
		shop: bool, cart_cell: Vector2i, seed_value: int, plain2: float, closed: bool = false) -> String:
	var f := String(e["f"])
	var cell: Vector2i = e["cell"]
	var wsn := wall_sheet(lk)
	if st == 0 and cell == door and e["dir"] == out_dir:
		return "wall_door_%s_%s" % ["open" if door_open else "closed", f]
	if st == 0 and cell == cart_cell and e["dir"] == out_dir and has_piece(wsn, "cart_door_" + f):
		return "cart_door_" + f
	if st == 0 and shop and e["dir"] == out_dir and (cell - door).length_squared() == 1:
		if closed and has_piece(wsn, "shop_closed_" + f):
			return "shop_closed_" + f
		return ("shop_bay_" if bool(lk.get("bay", false)) and has_piece(wsn, "shop_bay_" + f) else "shop_open_") + f
	var upper_sets: Array = _opt("upper_sets", ["wealthy"])
	var upper := st > 0 and (upper_sets.has(s) or (lk.has("k4") and has_piece(wsn, "upper_plain_" + f)))
	if _is_window(e, st, seed_value):
		return ("upper_window_" if upper else "wall_window_") + f
	if upper:
		return "upper_plain_" + f
	var fr := _frac(seed_value, [cell, st])
	if fr < plain2:
		return "wall_plain2_" + f
	if bool(lk.get("vary", false)) and fr >= 1.0 - float(lk.get("plain3", 0.0)) and has_piece(wsn, "wall_plain3_" + f):
		return "wall_plain3_" + f
	return "wall_plain_" + f


## Config entry `key`, or its "<key>_v2" twin when kit v2 is in use.
static func _opt(key: String, default: Variant) -> Variant:
	var c := cfg()
	if kit_version() >= 2 and c.has(key + "_v2"):
		return c[key + "_v2"]
	return c.get(key, default)


## The roof: rows of one-cell slices along the ridge (far, mid..., near), or hip ends.
static func _roof(out: Array[Dictionary], b: Dictionary, lk: Dictionary, parts: Array[Rect2i], z: float, seed_value: int, planner: GDScript = ROOF_PLAN) -> void:
	if bool(lk.get("k4_flat", false)):
		_flat_roof(out, lk, parts, wall_top(lk, int(lk["storeys"])))
		return
	var plan: Object = steep_plan(b, lk, parts, planner)
	if plan == null and String(b.get("type", "")) == "castle" 			and String(lk["roof_set"]) == "castle" and has_piece("terrain", "floor_ashlar_1"):
		_castle_deck(out, parts, wall_top(lk, int(lk["storeys"])))  # (owner approved, 2026-11-25)
		return
	if plan != null:
		_steep_roof(out, lk, plan, parts, z + float(roof_dims(lk)["top"]) - float(dims("common")["top"]))
		return
	if parts.size() == 1:
		_part_roof(out, b, lk, parts[0], z, seed_value, 0, true)
		return
	# One roof per part (a plain slab each, the seam between them is the gable of the neighbour until
	# the valley pieces exist); nearer parts are drawn later. The longest part carries the chimney.
	var longest := 0
	for k in parts.size():
		if maxi(parts[k].size.x, parts[k].size.y) > maxi(parts[longest].size.x, parts[longest].size.y):
			longest = k
	var order: Array[int] = []
	for k in parts.size():
		order.append(k)
	order.sort_custom(func(a: int, c2: int) -> bool:
		var ca := parts[a].position + parts[a].end
		var cb := parts[c2].position + parts[c2].end
		return (ca.x + ca.y) < (cb.x + cb.y))
	for rank in order.size():
		var k: int = order[rank]
		_part_roof(out, b, lk, parts[k], z, hash([seed_value, k]), rank * 40000, k == longest)


static func _part_roof(out: Array[Dictionary], b: Dictionary, lk: Dictionary, rect: Rect2i, z: float, seed_value: int, order_off: int, main: bool) -> void:
	var c := cfg()
	var vary := bool(lk["vary"])
	var s := String(lk["roof_set"])
	var barn := vary and bool(lk.get("barn_roof", false))
	var spans: Array = spans_of("barn" if barn else s)
	var ridge_x: bool
	if rect.size.x != rect.size.y:
		ridge_x = rect.size.x > rect.size.y
	else:
		ridge_x = String(b.get("door_side", "+y")) in ["+x", "-x"]
	var length := rect.size.x if ridge_x else rect.size.y
	var across := rect.size.y if ridge_x else rect.size.x
	var rows := split_span(across, spans)
	if rows.is_empty() and barn:
		rows = _overshoot_rows(across, spans)  # (a width the barn spans do not tile: rows that overhang a little)
	var sh := "roofs_" + s
	var r := "x" if ridge_x else "y"
	var pre := "barn_" if barn else ""
	var hip: bool
	var chimney: bool
	if vary:
		hip = bool(lk["hip"])
		chimney = main and bool(lk["chimney"]) and has_piece(sh, "chimney")
	else:
		hip = (c.get("hip_sets", []) as Array).has(s) and _frac(seed_value, "hip") < float(c.get("hip_chance", 0.5))
		chimney = main and (c.get("chimney_sets", []) as Array).has(s) and String(b.get("type", "")) in ["house", "shack", "farmhouse", "manor"] \
			and _frac(seed_value, "chimney") < float(c.get("chimney_chance", 0.5))
	var a0 := float(rect.position.y if ridge_x else rect.position.x) - 0.5
	var l0 := float(rect.position.x if ridge_x else rect.position.y) - 0.5
	var chimney_at := floorf(length * 0.5)
	# Draw sort: every piece of this roof covers the whole part (Building sorts it per screen column by
	# the part's front line there, so slices of one column keep their order and overhangs sort with it).
	var fp := [float(rect.position.x) - 0.5, float(rect.position.y) - 0.5, float(rect.end.x) - 0.5, float(rect.end.y) - 0.5]
	var ri := 0
	for span in rows:
		var mid := a0 + span * 0.5
		a0 += span
		var base := ROOF_BASE + order_off + ri * 1000.0
		var put := func(id: String, along: float) -> void:
			var u := along if ridge_x else mid
			var v := mid if ridge_x else along
			_add(out, sh, pre + id, u, v, z, "front", base + (along - l0), "roof")
			if not out.is_empty() and String(out[-1]["id"]) == pre + id:
				out[-1]["fp"] = fp  # (draw sort: see footprint())
		var row_hip := hip and length >= span and has_piece(sh, "%ship_%s%d_far" % [pre, r, span]) and has_piece(sh, "%ship_%s%d_near" % [pre, r, span])
		# Dormers: on the viewer's row of a 3-wide gable (the only width the sheets have one for).
		var dormers: Array[int] = []
		if vary and bool(lk["dormer"]) and main and span == 3 and ri == rows.size() - 1 and not row_hip and not barn \
				and has_piece(sh, "roof_%s3_dormer" % r) and length >= 3:
			dormers.append(1)
			if length >= 7:
				dormers.append(length - 2)
		if row_hip:
			put.call("hip_%s%d_far" % [r, span], l0 + span * 0.5)
			for k in range(length - span):
				put.call(_mid_id(lk, sh, pre, r, span, k, seed_value), l0 + span * 0.5 + 0.5 + k)
			put.call("hip_%s%d_near" % [r, span], l0 + length - span * 0.5)
		else:
			for k in length:
				var part := "far" if k == 0 else ("near" if k == length - 1 else "mid")
				if part == "mid":
					put.call("roof_%s3_dormer" % r if dormers.has(k) and k != int(chimney_at) else _mid_id(lk, sh, pre, r, span, k, seed_value), l0 + 0.5 + k)
				else:
					put.call("roof_%s%d_%s" % [r, span, part], l0 + 0.5 + k)
		if chimney and ri == 0:
			var along := l0 + chimney_at + 0.5
			var off := 0.25  # just behind the ridge
			var u := along if ridge_x else mid - off
			var v := mid - off if ridge_x else along
			var cid := "chimney"
			if vary:
				var alt := "chimney%d" % (int(lk["chimney_var"]) + 1)
				cid = alt if int(lk["chimney_var"]) > 0 and has_piece(sh, alt) else "chimney"
			_add(out, sh, cid, u, v, z, "front", base + (along - l0) + 0.01, "chimney")
			if not out.is_empty() and String(out[-1]["id"]) == cid:
				out[-1]["fp"] = fp
		ri += 1


## The keep's roof: one flat stone deck, an ashlar floor cell of the terrain sheet at the wall top on every footprint cell (the battlements
## are the wall tops' crenel pieces).
static func _castle_deck(out: Array[Dictionary], parts: Array[Rect2i], z: float) -> void:
	for r in parts:
		var fp := [float(r.position.x) - 0.5, float(r.position.y) - 0.5, float(r.end.x) - 0.5, float(r.end.y) - 0.5]
		for x in range(r.position.x, r.end.x):
			for y in range(r.position.y, r.end.y):
				var id := "floor_ashlar_%d" % (1 + posmod(x * 7 + y * 3, 2))
				_add(out, "terrain", id, float(x), float(y), z, "front", ROOF_BASE + float(x - r.position.x + y - r.position.y), "roof")
				if not out.is_empty() and String(out[-1]["id"]) == id:
					out[-1]["fp"] = fp


## A mid slice: the mid2 weathering variant on some (kit v2 only).
static func _mid_id(lk: Dictionary, sh: String, pre: String, r: String, span: int, k: int, seed_value: int) -> String:
	var id := "roof_%s%d_mid" % [r, span]
	if bool(lk["vary"]) and _frac(seed_value, ["mid2", k]) < float(lk["mid2"]) and has_piece(sh, "%s%s2" % [pre, id]):
		return id + "2"
	return id


# --- kit v2 add-ons -----------------------------------------------------------------------------

## Jetties, balcony, flower boxes, ivy, porch, lean-to and dressing for a varied building (all optional
## pieces; the ones the sheets lack are skipped). Decoration only: nothing here blocks a cell.
static func _addons(out: Array[Dictionary], b: Dictionary, lk: Dictionary, parts: Array[Rect2i], near: Array[Dictionary],
		window_edges: Array[Dictionary], plain_edges: Array[Dictionary], door: Vector2i, out_dir: Vector2i, stories: int) -> void:
	var ws := addon_sheet(lk)  # (kit v4: addons4_<style>, owner 2026-12-20)
	var h: int = lk["dice"]
	var gc: Dictionary = cfg().get("greenery", {})
	var door_visible := out_dir.x >= 0 and out_dir.y >= 0 and out_dir != Vector2i.ZERO
	var used_edges := {}  # [cell, dir] -> true: edges that already carry an add-on

	# Jetty: the beam under the upper floor on every near wall (a slum deck on posts for the slum set).
	if bool(lk["jetty"]):
		var jid := "jetty_posts" if String(lk["wall_set"]) == "slum" and has_piece(ws, "jetty_posts_L") else "jetty"
		# kit v4: the band runs to the grid vertex; at an inside corner its end stops at the other wall's face
		# (jetty_lo / _hi / _lohi: the low or high end along the run, in u for L and v for R), and every other run
		# end gets a corner block (jetty_corner) that closes the band round the corner
		var inner := inside_verts(parts) if lk.has("k4") else {}
		for e in near:
			var jn := jid
			if lk.has("k4"):
				var lo := Vector2(float(e["u"]) - 0.5, float(e["v"])) if String(e["f"]) == "L" else Vector2(float(e["u"]), float(e["v"]) - 0.5)
				var hi := Vector2(float(e["u"]) + 0.5, float(e["v"])) if String(e["f"]) == "L" else Vector2(float(e["u"]), float(e["v"]) + 0.5)
				var trim := ("lo" if inner.has(lo) else "") + ("hi" if inner.has(hi) else "")
				if trim != "" and has_piece(ws, "%s_%s_%s" % [jid, trim, e["f"]]):
					jn = "%s_%s" % [jid, trim]
			_add_opt(out, ws, "%s_%s" % [jn, e["f"]], e["u"], e["v"], 0.0, JETTY_ORDER + float(e["u"]) + float(e["v"]), "addon", e)
			if bool(lk["joists"]):
				_add_opt(out, ws, "jetty_joists_" + String(e["f"]), e["u"], e["v"], 0.0, JETTY_ORDER + 0.05 + float(e["u"]) + float(e["v"]), "addon", e)
		if lk.has("k4") and has_piece(ws, "jetty_corner"):
			for p in _near_verts(near):
				if not inner.has(p):
					if _add_opt(out, ws, "jetty_corner", p.x, p.y, 0.0, JETTY_ORDER + 0.1 + p.x + p.y, "addon"):
						out[-1]["fp"] = [p.x, p.y, p.x + 0.3, p.y + 0.3]
	# Balcony: one deck at the upper floor, over a wall beside the street door.
	if bool(lk["balcony"]):
		var cands: Array[Dictionary] = []
		for e in near:
			if not (e["cell"] == door and e["dir"] == out_dir) and int(e["i"]) > 0 and int(e["i"]) < int(e["n"]) - 1:
				cands.append(e)
		if not cands.is_empty():
			var e: Dictionary = cands[posmod(hash([h, "balcony"]), cands.size())]
			if _add_opt(out, ws, "balcony_" + String(e["f"]), e["u"], e["v"], 0.0, JETTY_ORDER + 0.2 + float(e["u"]) + float(e["v"]), "addon", e):
				used_edges[[e["cell"], e["dir"]]] = true
	# Flower boxes under ground-floor windows.
	if bool(lk["flower_box"]):
		var cols: Array = gc.get("flower_box", ["red", "gold"])
		for e in window_edges:
			if _frac(h, ["flower", e["cell"], e["dir"]]) < float(gc.get("flower_box_cover", 0.6)):
				var col := String(cols[posmod(hash([h, "col", e["cell"]]), cols.size())])
				_add_opt(out, "greenery", "flower_box_%s_%s" % [col, e["f"]], e["u"], e["v"], 0.0,
					ADDON_ORDER + 0.1 + float(e["u"]) + float(e["v"]), "addon", e)
	# Ivy (or flowering vine) over some plain wall edges, tall enough for the storeys.
	if bool(lk["ivy"]):
		var kind := "vine" if bool(lk["vine"]) else "ivy"
		var lvl := clampi(stories + 1 - posmod(hash([h, "lvl"]), 2) * (1 if stories == 1 else 0), 1, 3)
		for e in plain_edges:
			if _frac(h, ["ivy", e["cell"], e["dir"]]) < float(gc.get("ivy_cover", 0.4)):
				_add_opt(out, "greenery", "%s_%d_%s" % [kind, lvl, e["f"]], e["u"], e["v"], 0.0,
					(stories - 1) * 1000.0 + 600.0 + float(e["u"]) + float(e["v"]), "addon", e)
	# Porch: a long roof (2-4 cells, the door under it, never in its last cell) or else a roof and steps over the street door.
	if bool(lk["porch"]) and door_visible:
		for e in near:
			if e["cell"] == door and e["dir"] == out_dir:
				var o := (K4_ROOFED_ADDON_ORDER if lk.has("k4") else ADDON_ORDER) + float(e["u"]) + float(e["v"])
				var f := String(e["f"])
				var run := _run_from(near, e, ws, "porch_long", int(lk["dice"]), "porch")
				if not run.is_empty():
					_add_opt(out, ws, "porch_long%d_%s" % [run["n"], f], run["e"]["u"], run["e"]["v"], 0.0, o + 0.2, "addon", run["e"])
				else:
					_add_opt(out, ws, "porch_roof_" + f, e["u"], e["v"], 0.0, o + 0.2, "addon", e)
				_add_opt(out, ws, "porch_steps_" + f, e["u"], e["v"], 0.0, o + 0.1, "addon", e)
				used_edges[[e["cell"], e["dir"]]] = true
	# Lantern beside the street door (the side the trade sign does not take).
	if bool(lk["lantern"]) and door_visible:
		var along := Vector2i(absi(out_dir.y), absi(out_dir.x))
		var sign_side := Vector2i.ZERO
		for sd: Vector2i in [along, -along]:
			if BuildingShape.contains(parts, door + sd) and String((cfg().get("signs", {}) as Dictionary).get(String(b.get("type", "")), "")) != "":
				sign_side = sd
				break
		for sd: Vector2i in [-along, along]:
			if sd == sign_side:
				continue
			var done := false
			for e in near:
				if e["cell"] == door + sd and e["dir"] == out_dir and not used_edges.has([e["cell"], e["dir"]]):
					done = _add_opt(out, "props", "lantern_wall_" + String(e["f"]), e["u"], e["v"], 0.0, ADDON_ORDER + 0.3 + float(e["u"]) + float(e["v"]), "addon", e)
					break
			if done:
				break
	# A tree in the middle of a courtyard.
	if String(b.get("shape", "")) == "court":
		for n: Rect2i in b.get("notches", []):
			var cx := float(n.position.x) + float(n.size.x - 1) * 0.5
			var cy := float(n.position.y) + float(n.size.y - 1) * 0.5
			_add_opt(out, "greenery", "tree_court", cx, cy, 0.0, ADDON_ORDER + cx + cy, "addon")
	# Yard cells: the lean-to's cell first, then the dressing.
	var yard: Array[Vector2i] = []
	yard.assign(b.get("yard", []))
	var yard_set := {}
	for q in yard:
		yard_set[q] = true
	var lean_cell := Vector2i(-999999, -999999)
	var lean_extra: Array[Vector2i] = []
	if String(lk["lean_to"]) != "" and (has_piece(ws, "lean_roof_L") or has_piece(ws, "lean_to2_L")):
		var best := -1
		var pick: Dictionary = {}
		for e in near:
			var q: Vector2i = (e["cell"] as Vector2i) + (e["dir"] as Vector2i)
			if not yard_set.has(q) or used_edges.has([e["cell"], e["dir"]]) or (e["cell"] == door and e["dir"] == out_dir):
				continue
			var sc := posmod(hash([h, "lean", e["cell"], e["dir"]]), 1000)
			if sc > best:
				best = sc
				pick = e
		if best >= 0:
			var e: Dictionary = pick
			lean_cell = (e["cell"] as Vector2i) + (e["dir"] as Vector2i)
			var o := (K4_ROOFED_ADDON_ORDER if lk.has("k4") else ADDON_ORDER) + float(e["u"]) + float(e["v"])
			var d: Vector2i = e["dir"]
			var f := String(e["f"])
			var along_v := Vector2i(1, 0) if f == "L" else Vector2i(0, 1)
			# The longest lean-to (3, 2 cells) whose edges all have a free yard cell outside.
			var span := 1
			for n in [3, 2]:
				var ok := true
				for k in range(1, n):
					var c2: Vector2i = (e["cell"] as Vector2i) + along_v * k
					var found := false
					for e2 in near:
						if e2["cell"] == c2 and e2["dir"] == d and yard_set.has(c2 + d) and not (c2 == door and d == out_dir):
							found = true
					ok = ok and found
				if ok and has_piece(ws, "lean_to%d_%s_%s" % [n, "forge", f] if String(lk["lean_to"]) == "forge" else "lean_to%d_%s" % [n, f]):
					span = n
					break
			if span > 1:
				var lid := "lean_to%d_forge_%s" % [span, f] if String(lk["lean_to"]) == "forge" and has_piece(ws, "lean_to%d_forge_%s" % [span, f]) else "lean_to%d_%s" % [span, f]
				_add_opt(out, ws, lid, e["u"], e["v"], 0.0, o + 0.2, "addon", e)
				for k in range(1, span):
					lean_extra.append(lean_cell + along_v * k)
			else:
				_add_opt(out, ws, "lean_roof_" + f, e["u"], e["v"], 0.0, o + 0.2, "addon", e)
				var along := Vector2(1, 0) if f == "L" else Vector2(0, 1)
				_add_opt(out, ws, "lean_post", float(e["u"]) + 0.5 * along.x + d.x, float(e["v"]) + 0.5 * along.y + d.y, 0.0,
					o + 0.3 + float(d.x + d.y), "addon")
	_dressing(out, lk, parts, near, door, out_dir, yard, lean_cell, used_edges, lean_extra)


## A run of 2-4 (dice) consecutive near edges on the wall of edge `e` that includes it, for a span piece
## "<prefix><n>_<f>" whose origin is the run's first edge: {"n", "e": the origin edge} or {}.
static func _run_from(near: Array[Dictionary], e: Dictionary, ws: String, prefix: String, h: int, salt: String) -> Dictionary:
	var f := String(e["f"])
	var along := Vector2i(1, 0) if f == "L" else Vector2i(0, 1)
	var have := {}
	for e2 in near:
		if e2["dir"] == e["dir"]:
			have[e2["cell"]] = e2
	var options: Array[Dictionary] = []
	for n in [2, 3, 4]:
		if not has_piece(ws, "%s%d_%s" % [prefix, n, f]):
			continue
		for start in range(2 - n, 1):  # the origin cell is door + along * start; the run goes on past the door on the side of the
			# viewer (+along), or the post at its end would stand before the door as the camera sees it
			var ok := true
			for k in n:
				ok = ok and have.has((e["cell"] as Vector2i) + along * (start + k))
			if ok:
				options.append({"n": n, "e": have[(e["cell"] as Vector2i) + along * start]})
	if options.is_empty():
		return {}
	return options[posmod(hash([h, salt]), options.size())]


## Dressing on free yard cells beside the near walls (the lean-to's cell first). Edge pieces (tool racks,
## hanging herbs and hides) stand against the wall the yard cell touches; the ones in dressing.street_ok may
## instead hang on any plain wall beside the street. Each id once, at most dressing.max_items, one per cell.
static func _dressing(out: Array[Dictionary], lk: Dictionary, parts: Array[Rect2i], near: Array[Dictionary], door: Vector2i,
		out_dir: Vector2i, yard: Array[Vector2i], lean_cell: Vector2i, used_edges: Dictionary, lean_extra: Array[Vector2i] = []) -> void:
	var dc: Dictionary = cfg().get("dressing", {})
	var edge_ids: Array = dc.get("edge_ids", [])
	var street_ok: Array = dc.get("street_ok", [])
	var left := int(dc.get("max_items", 4))
	var h: int = lk["dice"]
	var cells: Array[Vector2i] = []
	if lean_cell != Vector2i(-999999, -999999):
		cells.append(lean_cell)
		cells.append_array(lean_extra)
	for q in yard:
		if q != lean_cell and not lean_extra.has(q):
			cells.append(q)
	var taken := {}
	for id: String in lk["dressing"]:
		if left <= 0:
			break
		var placed := false
		if edge_ids.has(id):
			# Hung on a wall beside the street (the door's own edge stays clear).
			if street_ok.has(id):
				var wall: Array[Dictionary] = []
				for e in near:
					if not (e["cell"] == door and e["dir"] == out_dir) and not used_edges.has([e["cell"], e["dir"]]):
						wall.append(e)
				if not wall.is_empty():
					var e: Dictionary = wall[posmod(hash([h, "hang", id]), wall.size())]
					placed = _add_opt(out, "dressing", "%s_%s" % [id, e["f"]], e["u"], e["v"], 0.0,
						ADDON_ORDER + 0.4 + float(e["u"]) + float(e["v"]), "dressing", e)
					if placed:
						used_edges[[e["cell"], e["dir"]]] = true
						taken[(e["cell"] as Vector2i) + (e["dir"] as Vector2i)] = true
			else:
				for q in cells:
					if taken.has(q):
						continue
					var hit := false
					for e in near:
						if (e["cell"] as Vector2i) + (e["dir"] as Vector2i) == q:
							placed = _add_opt(out, "dressing", "%s_%s" % [id, e["f"]], e["u"], e["v"], 0.0,
								ADDON_ORDER + 0.4 + float(e["u"]) + float(e["v"]), "dressing", e)
							if placed:
								taken[q] = true
							hit = true
							break
					if hit:
						break
		else:
			if has_piece("dressing", id):
				for q in cells:
					if not taken.has(q):
						taken[q] = true
						_add(out, "dressing", id, float(q.x), float(q.y), 0.0, "front", ADDON_ORDER + 0.5 + float(q.x) + float(q.y), "dressing",
							{"cell": q, "dir": Vector2i.ZERO})
						placed = true
						break
		if placed:
			left -= 1


## The night glow overlays of lit pieces: for every piece whose sheet has a "<sheet>_glow" twin with
## "<id>_glow" (emissive panes, fire; kit v2 also "<id>_pool", soft light on the ground), the overlay
## pieces at the same place. An alias piece uses its target's sprite. Draw them additively at night and
## inside.
static func glow_pieces(pieces: Array[Dictionary]) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for p in pieces:
		var gs := String(p["sheet"]) + "_glow"
		var ids: Array[String] = [String(p["id"])]
		var alias := String(meta(p).get("alias_of", ""))
		if alias != "":
			ids.append(alias)
		for suffix: String in ["_glow", "_pool"]:
			if suffix == "_pool" and kit_version() >= 3:
				break
			for base: String in ids:
				var gid := base + suffix
				if has_piece(gs, gid):
					var g := p.duplicate()
					g["sheet"] = gs
					g["id"] = gid
					g["role"] = "glow"
					g["order"] = float(p["order"]) + (0.05 if suffix == "_glow" else 0.04)
					out.append(g)
					break
	return out


## True when the building has cast shadow sprites in its full view (so the old blob shadow is not drawn).
static func has_shadows(b: Dictionary) -> bool:
	if kit_version() < 3:
		return false
	var rect: Rect2i = b["rect"]
	if not _shadowed.has(rect):
		_shadowed[rect] = not shadow_pieces(assemble(b, {"mode": "full"})).is_empty()
	return _shadowed[rect]


## The cast shadows of pieces (kit v3): for every piece whose meta has "shadow": true and whose sheet has a
## "<sheet>_shadow" twin, up to two pieces at the caster's place: role "shadow" (id = the caster's id: on the
## building's own surfaces, drawn like the piece) and role "shadow_ground" (id = "<id>_ground": a decal on the
## ground; carries "lift" = the caster's z and "ground_z" from the sprite's meta). Aliases use their target's.
static func shadow_pieces(pieces: Array[Dictionary]) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for p in pieces:
		var m := meta(p)
		var ss := String(p["sheet"]) + "_shadow"
		var tid := String(p["id"])
		var alias := String(m.get("alias_of", ""))
		if not bool(m.get("shadow", false)):
			if alias == "" or not bool(sheet(String(p["sheet"])).get(alias, {}).get("shadow", false)):
				continue
		for base: String in ([tid, alias] if alias != "" else [tid]):
			if has_piece(ss, base):
				var g := p.duplicate()
				g["sheet"] = ss
				g["id"] = base
				g["role"] = "shadow"
				out.append(g)
				break
		for base: String in ([tid, alias] if alias != "" else [tid]):
			if has_piece(ss, base + "_ground"):
				var g := p.duplicate()
				g["sheet"] = ss
				g["id"] = base + "_ground"
				g["role"] = "shadow_ground"
				g["lift"] = float(p["z"])
				g["ground_z"] = float(sheet(ss)[base + "_ground"].get("ground_z", 0.0))
				out.append(g)
				break
	return out


## A trade sign on an iron bracket beside the street door, when the door is on a visible wall.
static func _sign(out: Array[Dictionary], b: Dictionary, lk: Dictionary, parts: Array[Rect2i], door: Vector2i,
		out_dir: Vector2i) -> void:
	var btype := String(b.get("type", ""))
	var trade := String((cfg().get("signs", {}) as Dictionary).get(btype, ""))
	# kit v4 (owner 2026-12-19): the voxel hanging signs (kit4/signs4, tools/blender/signs) for the trades that have one,
	# on any building of that type; the old small signs for the rest
	var sign4 := String((k4_cfg().get("signs", {}) as Dictionary).get(btype, "")) if k4_on() else ""
	if (trade == "" and sign4 == "") or out_dir.x < 0 or out_dir.y < 0 or out_dir == Vector2i.ZERO:
		return
	var along := Vector2i(absi(out_dir.y), absi(out_dir.x))
	for side: Vector2i in [along, -along]:
		var c := door + side
		if BuildingShape.contains(parts, c):
			var f := "L" if out_dir.y > 0 else "R"
			var u := float(c.x) if out_dir.y > 0 else c.x + 0.5
			var v := c.y + 0.5 if out_dir.y > 0 else float(c.y)
			var id4 := "sign_%s_%s" % [sign4, f]
			if sign4 != "" and has_piece(K4 + "signs4", id4):
				# (rendered on the thinnest wall's face: moved out by the rest of this wall's half thickness)
				var o := float((k4_cfg().get("sign_out", {}) as Dictionary).get(String(lk.get("k4", "")), 0.0))
				var p := {"sheet": K4 + "signs4", "id": id4, "u": u + (o if f == "R" else 0.0), "v": v + (o if f == "L" else 0.0),
					"z": 0.0, "part": "front", "order": SIGN_ORDER, "role": "sign", "cell": c, "dir": out_dir}
				# (it hangs out over the street: a walker under the board is behind it)
				p["fp"] = [c.x - 0.5, v, c.x + 0.5, v + SIGN4_OUT] if f == "L" else [u, c.y - 0.5, u + SIGN4_OUT, c.y + 0.5]
				out.append(p)
				return
			if trade == "" or k4_on():
				return  # (owner 2026-12-20: the old small signs are gone with kit v4; a trade without a voxel sign has none)
			_add(out, "props", "sign_%s_%s" % [trade, f], u, v, 0.0, "front", SIGN_ORDER, "sign",
				{"cell": c, "dir": out_dir})
			return


# --- open-city roofs (roof planner, scripts/world/roof_plan.gd, sheet roofs_steep) ----------------------------

## The top-level keys of a sheet's json (scale, "step_px", ...), {} when it is not there.
static func sheet_top(sheet_name: String) -> Dictionary:
	_lock.lock()
	var out: Variant = _sheet_top_now(sheet_name)
	_lock.unlock()
	return out


static func _sheet_top_now(sheet_name: String) -> Dictionary:
	sheet(sheet_name)
	return _sheet_top.get(sheet_name, {})


## The cell roof of a layout v5 building (RoofPlan), or null: villages, other roof sets, a missing piece and
## anything the planner cannot draw keep the old roof rows (no holes).
const ROOF_PLAN := preload("res://scripts/world/roof_plan.gd")


## `planner`: the 3D view has one of its own (JoinedRoof).
static func steep_plan(b: Dictionary, lk: Dictionary, parts: Array[Rect2i], planner: GDScript = ROOF_PLAN) -> Object:
	_lock.lock()
	var out: Variant = _steep_plan_now(b, lk, parts, planner)
	_lock.unlock()
	return out


static func _steep_plan_now(b: Dictionary, lk: Dictionary, parts: Array[Rect2i], planner: GDScript) -> Object:
	var rc: Dictionary = cfg().get("roofs", {})
	if not bool(rc.get("enabled", false)) or kit_version() < 3 or BuildingShape.layout_version < 5:
		return null
	if not bool(lk.get("vary", false)) or bool(lk.get("barn_roof", false)):
		return null
	if not (rc.get("sets", []) as Array).has(String(lk["roof_set"])):
		return null
	if not lk.has("k4") and ((rc.get("skip_districts", []) as Array).has(String(b.get("district", ""))) \
			or (rc.get("skip_types", []) as Array).has(String(b.get("type", "")))):
		return null  # (kit v4 roofs villages, farms, barns and castles with the planner too)
	var key := hash([int(b.get("sid", 0)), int(b.get("vseed", 0)), b["rect"], parts, lk["roof_set"], String(lk.get("k4", "")), String(lk.get("k4_cover", "")), planner.resource_path])
	if _plans.has(key):
		return _plans[key]
	_lock.unlock()  # (this takes up to a tenth of a second and shares nothing: the game may look things up meanwhile)
	var plan = planner.make(parts, String(b.get("type", "")), hash([int(b.get("sid", 0)), int(b.get("vseed", 0)), "roof"]),
		String(b.get("door_side", "+y")), rc)
	_lock.lock()
	# the roof set's own material (thatch for farm, wood shingle for slum): the same piece ids on their own sheets
	if lk.has("k4"):
		plan.sheet = K4 + String(plan.sheet) + ("_" + String(lk["k4_cover"]) if lk.has("k4_cover") else _k4_cover(String(lk["k4"]), String(plan.get_meta("cover_of", plan.sheet))))  # (kit v4: the style's covering)
	else:
		plan.sheet = String(plan.sheet) + String((rc.get("set_suffix", {}) as Dictionary).get(String(lk["roof_set"]), ""))
	var sh := String(plan.sheet)
	var ok: bool = plan.supported and not sheet(sh).is_empty()
	if ok:
		for p in plan.pieces:
			var id := String(p["id"])
			if id == "chimney":
				continue
			if not has_piece(sh, id):
				ok = false
				break
	_plans[key] = plan if ok else null
	if OS.get_environment("IDLE_ROOF_DEBUG") != "":
		print("roofplan sid %s %s %s ok=%s family=%s sheet=%s parts=%s seed=%d door=%s" % [b.get("sid"), b.get("type"), b["rect"], ok, plan.family, plan.sheet, parts, hash([int(b.get("sid", 0)), int(b.get("vseed", 0)), "roof"]), b.get("door_side", "+y")])
	return _plans[key]


const CAP_UNDERLAY_PX := 2.5


## Draws a plan: its cell pieces from roofs_steep, the chimney from the common roof sheet. `z` is the eave line.
static func _steep_roof(out: Array[Dictionary], lk: Dictionary, plan: Object, parts: Array[Rect2i], z: float) -> void:
	var first := out.size()
	var rc: Dictionary = cfg().get("roofs", {})
	var sh := String(plan.sheet)
	var step := float(sheet_top(sh).get("step_px", 39.19))
	if String(plan.family) == "C" and String(lk["lean_to"]) == "":
		lk["lean_to"] = "open"  # (family C: a lean-to on a side wall, the old pieces)
	if String(plan.family) == "D":
		lk["porch"] = true  # (family D: a porch over the street door)
	var cell_key := {}  # cell -> the highest draw key of its roof pieces (gable columns aside)
	if lk.has("k4"):
		for q in plan.pieces:
			if not String(q["id"]).begins_with("g") and String(q["id"]) != "chimney":
				cell_key[q["cell"]] = maxi(int(cell_key.get(q["cell"], -1)), int(q["key"]))
	for p in plan.pieces:
		var id := String(p["id"])
		var u := float(p["u"])
		var v := float(p["v"])
		var m := float(p["m"])
		var rim := ""
		var after := -1.0  # (kit v4: a gable column standing on another part's slope is drawn after that slope)
		var foot: Array = []  # (and cut off at that slope: [a, b] map points (u, v, z px) of its foot line)
		if id.begins_with("g") and lk.has("k4") and _hidden_gable(parts, id, p["cell"]):
			# The end of a lower roof that runs into a higher part's slope: its gable column stands on that slope, its
			# foot at the slope's height there. Kit v3 drew it before the slope in front, which covered the column and
			# left the lower roof's verge hanging over the slope. Drawn after the slope's cells beside it, it shows as
			# a small gable above the slope.
			var c0: Vector2i = p["cell"]
			after = float(cell_key.get(c0 + (Vector2i(1, 0) if id.begins_with("gx") else Vector2i(0, 1)), int(p["key"])))
			foot = _gable_foot(plan, id, u, v, z, step)
		if id.begins_with("g") and lk.has("k4"):
			# kit v4 gable end columns: the style's own 3D gable wall (roofs_<pitch>_gables_<style>), else the covering
			# sheet's column in the style's family (half-timbered _t, stone _s, plaster); then the roof over the column (<id>_rim), drawn after it
			var pitch := "roofs_shallow" if sh.begins_with(K4 + "roofs_shallow") else "roofs_steep"
			var gs := K4 + pitch + "_gables_" + String(lk["k4"])
			rim = id + "_rim"
			var gorder := ROOF_BASE + 4000.0 + ((maxf(float(p["key"]), after) + 8.0) * 10.0 + 9.0 if after >= 0.0 else float(p["key"]) * 10.0)
			if has_piece(gs, id):
				var cell0: Vector2i = p["cell"]
				_add(out, gs, id, u, v, z + m * step, "front", gorder, "roof")
				out[-1]["fp"] = _box_fp(parts, cell0)
				if not foot.is_empty():
					out[-1]["foot"] = foot
				if has_piece(sh, rim):
					_add(out, sh, rim, u, v, z + m * step, "front", gorder + 0.5, "roof")
					out[-1]["fp"] = _box_fp(parts, cell0)
					if not foot.is_empty():
						out[-1]["foot"] = foot
				continue
			var fam := String((_k4_style(String(lk["k4"]))).get("gable", ""))
			if fam != "" and has_piece(sh, id + fam):
				id += fam
		elif id.begins_with("g"):  # gable end columns: half-timbered or stone to match the walls (else plaster with an attic window)
			var ws := String(lk.get("wall_set", ""))
			if (rc.get("timber_sets", []) as Array).has(ws) and has_piece(sh, id + "_t"):
				id += "_t"
			elif (rc.get("stone_sets", []) as Array).has(ws) and has_piece(sh, id + "_s"):
				id += "_s"
		var cell: Vector2i = p["cell"]
		var box: Rect2i = parts[0]
		for r in parts:
			if r.has_point(cell):
				box = r
		var fp := [float(box.position.x) - 0.5, float(box.position.y) - 0.5, float(box.end.x) - 0.5, float(box.end.y) - 0.5]
		var order := ROOF_BASE + 4000.0 + float(p["key"]) * 10.0
		if after >= 0.0:
			order = ROOF_BASE + 4000.0 + (maxf(float(p["key"]), after) + 8.0) * 10.0 + 9.0
		if id == "chimney":
			# (kit v4, owner 2026-12-20: the brick chimneys of kit4/chimneys4, chimney3d.py, in place of kit v3's)
			var csh := chimney_sheet()
			var alt := "chimney%d" % (int(lk["chimney_var"]) + 1)
			var cid := alt if int(lk["chimney_var"]) > 0 and has_piece(csh, alt) else "chimney"
			if not has_piece(csh, cid):
				continue
			_add(out, csh, cid, u, v, z + (m - 0.4) * step, "front", order, "chimney")
			out[-1]["fp"] = fp
			continue
		if id.ends_with("_cap") or id.ends_with("_cap_end"):
			# The cap piece stands a little clear of the slopes and the sky showed through under it (owner 2026-12-20):
			# a second copy just below closes the line.
			_add(out, sh, id, u, v, z + m * step - CAP_UNDERLAY_PX, "front", order - 0.01, "roof")
			if not out.is_empty() and String(out[-1]["id"]) == id:
				out[-1]["fp"] = fp
		_add(out, sh, id, u, v, z + m * step, "front", order, "roof")
		if not out.is_empty() and String(out[-1]["id"]) == id:
			out[-1]["fp"] = fp
			if not foot.is_empty():
				out[-1]["foot"] = foot
		if rim != "" and has_piece(sh, rim):
			_add(out, sh, rim, u, v, z + m * step, "front", order + 0.5, "roof")
			out[-1]["fp"] = fp
			if not foot.is_empty():
				out[-1]["foot"] = foot
	if plan.has_meta("cover_of"):  # (a roof planned anew: KitHouse closes its wings' eaves beside the gable)
		for n in range(first, out.size()):
			out[n]["turned"] = true


# --- kit v4 (voxelised 3D pieces, five wall styles; data/building_kit.json "kit4") ----------------------------

static func k4_cfg() -> Dictionary:
	return cfg().get("kit4", {})


## True when kit v4 draws (some) buildings: "kit4" enabled on top of kit v3.
static func k4_on() -> bool:
	return bool(k4_cfg().get("enabled", false)) and kit_version() >= 3


static func _k4_style(style: String) -> Dictionary:
	return (k4_cfg().get("styles", {}) as Dictionary).get(style, {})


## The sheet city walls, towers, gatehouses and forts come from: kit v4's fort4 (fort3d.py: fieldstone and castlestone,
## owner 2026-12-20) when kit v4 is on and has it, else kit v3's fort.
static func fort_sheet() -> String:
	return K4 + "fort4" if k4_on() and has_piece(K4 + "fort4", "town_wall_outer_loop_L") \
		and has_piece(K4 + "fort4", "castle_tower_top") else "fort"


## The sheet chimneys come from: kit v4's brick chimneys when kit v4 is on and has them, else kit v3's.
static func chimney_sheet() -> String:
	return K4 + "chimneys4" if k4_on() and has_piece(K4 + "chimneys4", "chimney") else "roofs_common"


## The wall sheet a look draws from: kit v4 "kit4/walls4_<style>", else "walls_<set>".
static func wall_sheet(lk: Dictionary) -> String:
	if lk.has("k4"):
		return K4 + "walls4_" + String(lk["k4"])
	return "walls_" + String(lk["wall_set"])


## The sheet of the porches, lean-tos, jetties and balconies on a building: kit v4's addons4_<style>, else its wall sheet.
static func addon_sheet(lk: Dictionary) -> String:
	if lk.has("k4"):
		return K4 + "addons4_" + String(lk["k4"])
	return wall_sheet(lk)


## The covering suffix of a kit v4 style's roof sheet of one pitch ("" slate, "_clay", "_thatch", "_log").
static func _k4_cover(style: String, pitch_sheet: String) -> String:
	var st := _k4_style(style)
	var cv := String(st.get("cover_shallow" if pitch_sheet == "roofs_shallow" else "cover", st.get("cover", "")))
	return "" if cv == "" or cv == "slate" else "_" + cv


## Picks a kit v4 style for a look (weighted per base set, "set_styles"), and whether it gets a flat roof. Leaves the
## look as it was (kit v3) for a set or type kit v4 does not cover, a missing sheet, or a roof it cannot draw: the
## planner's cell roof (steep_plan) or, for a style that has one, a flat roof the outline allows.
static func _k4_look(b: Dictionary, lk: Dictionary) -> void:
	var kc := k4_cfg()
	var type := String(b.get("type", ""))
	var district := String(b.get("district", ""))
	if (kc.get("skip_types", []) as Array).has(type) or (kc.get("skip_districts", []) as Array).has(district):
		return
	if bool(lk.get("shop", false)) and bool(kc.get("keep_v3_shops", false)):
		return  # (keep_v3_shops: a shop with an open front keeps its kit v3 look; off since the owner dropped shop fronts)
	# the style weights: by type (barns), else by district (villages, farmland), else by the base material set
	var weights: Dictionary = (kc.get("type_styles", {}) as Dictionary).get(type, {})
	if weights.is_empty():
		weights = (kc.get("district_styles", {}) as Dictionary).get(district, {})
	if weights.is_empty():
		weights = (kc.get("set_styles", {}) as Dictionary).get(String(lk["base_set"]), {})
	if weights.is_empty():
		return
	if b.has("style"):  # (layout version 9: data/world3d/placement.json)
		weights = {b["style"]: 1.0}
	var desert := DesertCity.is_house(b)
	if desert:
		weights = DesertCity.styles(weights)
	var h := hash([int(b.get("vseed", 0)), "kit4", int(b.get("sid", 0))])
	var style := _pick(weights, h, "style", "")
	if style == "" or sheet(K4 + "walls4_" + style).is_empty():
		return
	var parts := BuildingShape.parts_of(b)
	var flat_ok := not sheet(K4 + "roofs_flat_" + style).is_empty() and flat_fits(parts, K4 + "roofs_flat_" + style, flat_corners.has(style) or bool(b.get("any_corner", false)))
	var share := float((kc.get("flat_chance", {}) as Dictionary).get(style, 0.0))
	if desert:
		share = float((DesertCity.cfg().flat as Dictionary).get(style, share))
		lk["k4_cover"] = String(DesertCity.cfg().cover)
	var flat := flat_ok and _frac(h, "flat") < share
	lk["k4"] = style
	var barn := [lk.get("barn", false), lk.get("barn_roof", false)]
	lk["barn"] = false  # (a barn in kit v4 is an ordinary building of its style: no kit v3 barn pieces or heights)
	lk["barn_roof"] = false
	if flat:
		lk["k4_flat"] = true
	elif steep_plan(b, lk, parts) == null:
		if flat_ok:
			lk["k4_flat"] = true  # (a roof the planner can't draw: flat where the style has one)
		else:
			lk.erase("k4")
			lk["barn"] = barn[0]
			lk["barn_roof"] = barn[1]
			if BuildingShape.layout_version >= 9 and String(b.get("style", "")) != "fieldstone":
				_k4_look(b.merged({"style": "fieldstone"}, true), lk)  # (more than 12 deep, too much for a roof of ours: a hall of stone with a flat one, until its finished building is made)
			return
	# porches, lean-tos, jetties and balconies (owner 2026-12-20): kit v4's own, from addons4_<style> where it has them
	var ad := K4 + "addons4_" + style
	lk["porch"] = bool(lk.get("porch", false)) and has_piece(ad, "porch_roof_L")
	lk["lean_to"] = String(lk.get("lean_to", "")) if has_piece(ad, "lean_roof_L") and String(lk.get("lean_to", "")) != "forge" else ""  # (no forge lean-to in kit v4, owner 2026-12-20)
	lk["jetty"] = bool(lk.get("jetty", false)) and has_piece(ad, "jetty_L") and not bool(lk.get("k4_flat", false))
	lk["balcony"] = bool(lk.get("balcony", false)) and has_piece(ad, "balcony_L")
	lk["boards"] = false
	lk["shop"] = false  # (owner 2026-12-20: no open shop fronts, a shop's front is an ordinary wall)
	lk["bay"] = false
	lk["awning"] = false
	lk["flower_box"] = false  # (owner 2026-12-20: no flower boxes, ivy or vines on kit v4 buildings)
	lk["ivy"] = false


## Outline vertices (u, v at half cells) with three of their four cells inside the parts: the inside corners.
static func inside_verts(parts: Array[Rect2i]) -> Dictionary:
	var out := {}
	for c in BuildingShape.cells(parts):
		for d: Vector2i in [Vector2i(0, 0), Vector2i(1, 0), Vector2i(0, 1), Vector2i(1, 1)]:
			var w := Vector2(c.x + d.x - 0.5, c.y + d.y - 0.5)
			if out.has(w):
				continue
			if _corner_cells(parts, w) == 3:
				out[w] = true
	return out


## How many of the four cells round grid vertex `w` (u, v at half cells) are inside the parts.
static func _corner_cells(parts: Array[Rect2i], w: Vector2) -> int:
	var n := 0
	for dx: float in [-0.5, 0.5]:
		for dy: float in [-0.5, 0.5]:
			if BuildingShape.contains(parts, Vector2i(roundi(w.x + dx), roundi(w.y + dy))):
				n += 1
	return n


## True for a gable column (gx* faces +x, gy* faces +y) whose outward cell is inside the building: the end of one
## part's roof under another part's roof, where nothing of it shows.
static func _hidden_gable(parts: Array[Rect2i], id: String, cell: Vector2i) -> bool:
	return BuildingShape.contains(parts, cell + (Vector2i(1, 0) if id.begins_with("gx") else Vector2i(0, 1)))


## The foot line of a gable column that stands on another part's slope (_hidden_gable): where its plane meets that
## slope, as two map points [Vector3(u, v, z px)] at the column's ends. Building cuts the column's sprite off below it.
static func _gable_foot(plan: Object, id: String, u: float, v: float, z: float, step: float) -> Array:
	var gx := id.begins_with("gx")
	var out: Array = []
	for t: float in [-0.5, 0.5]:
		# (the roof planner's frame has y = -v; the slope is read just outside the column's plane)
		var h: float = plan.height_at(u + 0.05, -(v + t * 0.9)) if gx else plan.height_at(u + t * 0.9, -(v + 0.05))
		h = maxf(h, 0.0)
		out.append(Vector3(u, v + t, z + h * step) if gx else Vector3(u + t, v, z + h * step))
	return out


## A part's box as a draw-sort footprint (see footprint()): the part holding `cell`, else the first.
static func _box_fp(parts: Array[Rect2i], cell: Vector2i) -> Array:
	var box: Rect2i = parts[0]
	for r in parts:
		if r.has_point(cell):
			box = r
	return [float(box.position.x) - 0.5, float(box.position.y) - 0.5, float(box.end.x) - 0.5, float(box.end.y) - 0.5]


## The flat-roof deck piece of one cell: "flat_deck" + its open sides (ny = the front +y, py = the back -y, px = +x,
## nx = -x; one of each pair, front and +x first, as the pieces are cut).
static func _deck_id(parts: Array[Rect2i], c: Vector2i) -> String:
	var id := "flat_deck"
	if not BuildingShape.contains(parts, c + Vector2i(0, 1)):
		id += "_ny"
	elif not BuildingShape.contains(parts, c + Vector2i(0, -1)):
		id += "_py"
	if not BuildingShape.contains(parts, c + Vector2i(1, 0)):
		id += "_px"
	elif not BuildingShape.contains(parts, c + Vector2i(-1, 0)):
		id += "_nx"
	return id


## True when the flat-roof pieces of `sh` can cover the outline: every cell at least two deep both ways (a deck piece
## has one open side of each pair) and every inside corner facing the camera (the only inside parapet corner cut in 2D;
## any_corner: the 3D post looks the same from every side).
static func flat_fits(parts: Array[Rect2i], sh: String, any_corner := false) -> bool:
	for c in BuildingShape.cells(parts):
		if not BuildingShape.contains(parts, c + Vector2i(0, 1)) and not BuildingShape.contains(parts, c + Vector2i(0, -1)):
			return false
		if not BuildingShape.contains(parts, c + Vector2i(1, 0)) and not BuildingShape.contains(parts, c + Vector2i(-1, 0)):
			return false
		if not has_piece(sh, _deck_id(parts, c)):
			return false
	for w: Vector2 in inside_verts(parts):
		if not any_corner and BuildingShape.contains(parts, Vector2i(roundi(w.x + 0.5), roundi(w.y + 0.5))):
			return false  # (an inside corner facing away or sideways)
	for c in BuildingShape.cells(parts):
		for d: Vector2i in [Vector2i(0, 0), Vector2i(1, 0), Vector2i(0, 1), Vector2i(1, 1)]:
			var w := Vector2(c.x + d.x - 0.5, c.y + d.y - 0.5)
			if _corner_cells(parts, w) == 2:
				var a := BuildingShape.contains(parts, Vector2i(roundi(w.x - 0.5), roundi(w.y - 0.5)))
				var b2 := BuildingShape.contains(parts, Vector2i(roundi(w.x + 0.5), roundi(w.y + 0.5)))
				if a == b2:
					return false  # (two parts touching at one corner only)
	return true


## A flat roof with parapets (kit v4 roofs_flat_<style>, every piece anchored at the wall top `z`): the back
## parapets first (the deck is drawn over their foot), every deck cell, the front parapets in the walls' order, the
## inside corner after the runs beside it, then the corner piers (each redraws the parapet ends in front of it).
static func _flat_roof(out: Array[Dictionary], lk: Dictionary, parts: Array[Rect2i], z: float) -> void:
	var sh := K4 + "roofs_flat_" + String(lk["k4"])
	for e in far_edges(parts):
		_add(out, sh, "parapet_back_" + String(e["f"]), e["u"], e["v"], z, "front", ROOF_BASE + 500.0 + float(e["u"]) + float(e["v"]), "roof", e)
		out[-1]["fp"] = _box_fp(parts, e["cell"])
	for c in BuildingShape.cells(parts):
		_add(out, sh, _deck_id(parts, c), float(c.x), float(c.y), z, "front", ROOF_BASE + 1000.0 + c.x + c.y, "roof")
		out[-1]["fp"] = _box_fp(parts, c)
	for e in near_edges(parts):
		_add(out, sh, "parapet_" + String(e["f"]), e["u"], e["v"], z, "front", ROOF_BASE + 2000.0 + float(e["u"]) + float(e["v"]), "roof", e)
		out[-1]["fp"] = _box_fp(parts, e["cell"])
	var seen := {}
	for c in BuildingShape.cells(parts):
		for d: Vector2i in [Vector2i(0, 0), Vector2i(1, 0), Vector2i(0, 1), Vector2i(1, 1)]:
			var w := Vector2(c.x + d.x - 0.5, c.y + d.y - 0.5)
			if seen.has(w):
				continue
			seen[w] = true
			var n := _corner_cells(parts, w)
			var id := ""
			var order := ROOF_BASE + 3000.0 + w.x + w.y
			if n == 3:
				id = "parapet_inner"
				order = ROOF_BASE + 2000.0 + w.x + w.y + 0.55
			elif n == 1:
				var east := BuildingShape.contains(parts, Vector2i(roundi(w.x - 0.5), roundi(w.y - 0.5))) \
					or BuildingShape.contains(parts, Vector2i(roundi(w.x - 0.5), roundi(w.y + 0.5)))
				var south := BuildingShape.contains(parts, Vector2i(roundi(w.x - 0.5), roundi(w.y - 0.5))) \
					or BuildingShape.contains(parts, Vector2i(roundi(w.x + 0.5), roundi(w.y - 0.5)))
				# (the vertex's place on its part: the +x +y corner faces the camera)
				id = ("pier_front" if south else "pier_right") if east else ("pier_left" if south else "pier_back")
			if id == "":
				continue
			var inside := c
			_add(out, sh, id, w.x, w.y, z, "front", order, "roof")
			out[-1]["fp"] = _box_fp(parts, inside)
