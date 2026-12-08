extends SceneTree
## The modular building kit in play (roadmap 14.11), standalone and verbose:
##   Godot --headless --path . --script res://tests/test_building_kit.gd [-- --seed=7 --verbose]
## tests/run_tests.gd runs the same static checks (each returns a list of failures).

const HALF_W := 32.0
const HALF_H := 16.0


func _init() -> void:
	var seed_value := 7
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seed="):
			seed_value = int(a.trim_prefix("--seed="))
	var fails: Array[String] = []
	var t0 := Time.get_ticks_msec()
	fails.append_array(check_city(seed_value))
	fails.append_array(check_anchors(seed_value))
	fails.append_array(check_cutaway(seed_value))
	fails.append_array(check_walls(seed_value))
	if OS.get_cmdline_user_args().has("--verbose"):
		print(stats(seed_value))
	for f in fails.slice(0, 40):
		print("  FAIL ", f)
	print("building kit: %s (%d failures, %d ms)" % ["PASS" if fails.is_empty() else "FAIL", fails.size(), Time.get_ticks_msec() - t0])
	quit(0 if fails.is_empty() else 1)


static func _town(seed_value: int) -> SettlementTown:
	return WorldCache.shared(seed_value, GameData.load_json("res://data/world_gen.json")).town


static func _drawn(town: SettlementTown) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for b: Dictionary in town.buildings:
		if bool(b.get("placeholder", false)) and not bool(b.get("plot", false)):
			out.append(b)
	return out


## Every building of the city assembles in every view with no missing piece, and the pieces add
## up: one near-wall piece per outline cell per storey, a roof whose rows cover the width.
## Kit v1 tests: the shipped config with kit_version 1 (the game ships kit v3 since 2026-11-22).
static func pin_v1() -> void:
	BuildingKit.reset()
	var c: Dictionary = GameData.load_json("res://data/building_kit.json").duplicate(true)
	c["kit_version"] = 1
	BuildingKit.use_config(c)


static func check_city(seed_value: int) -> Array[String]:
	pin_v1()
	var fails: Array[String] = []
	var town := _town(seed_value)
	var list := _drawn(town)
	if list.size() < (50 if town.layout.open_city else 100):  # (open cities: about 70 buildings)
		fails.append("only %d buildings in the seed-%d city" % [list.size(), seed_value])
	for b in list:
		var tag := "%s #%d %s" % [b["type"], int(b.get("sid", -1)), b["rect"]]
		var rect: Rect2i = b["rect"]
		var stories := maxi(1, int(b.get("box_stories", b.get("stories", 1))))
		for view: Dictionary in [{"mode": "full"}, {"mode": "full", "door_open": true}, {"mode": "inside"}, {"mode": "occluded"}]:
			var ps := BuildingKit.assemble(b, view)
			var miss := BuildingKit.missing(ps)
			if not miss.is_empty():
				fails.append("%s %s: missing %s" % [tag, view["mode"], miss])
		if not Building.kit_ready(b):
			fails.append("%s: not kit-ready (drawn as a box)" % tag)
		var full := BuildingKit.assemble(b, {"mode": "full"})
		var walls := full.filter(func(p: Dictionary) -> bool: return p["role"] in ["wall", "door"])
		var shaped := BuildingShape.is_shaped(b)
		var near_n := BuildingKit.near_edges(BuildingShape.parts_of(b)).size()  # (rect.size.x + rect.size.y for a rectangle)
		if not shaped and near_n != rect.size.x + rect.size.y:
			fails.append("%s: %d near edges for a %s rectangle" % [tag, near_n, rect.size])
		if walls.size() != near_n * stories:
			fails.append("%s: %d wall pieces, want %d" % [tag, walls.size(), near_n * stories])
		var doors := full.filter(func(p: Dictionary) -> bool: return p["role"] == "door")
		var out_dir: Vector2i = (b["door_front"] as Vector2i) - (b["door"] as Vector2i)
		if doors.size() != (1 if (out_dir.x > 0 or out_dir.y > 0) else 0):
			fails.append("%s: %d door pieces for a door on %s" % [tag, doors.size(), b.get("door_side")])
		var roof := full.filter(func(p: Dictionary) -> bool: return p["role"] == "roof")
		if roof.is_empty():
			fails.append("%s: no roof" % tag)
		if shaped:
			continue  # (a roof per part: checked in tests/test_building_shape.gd)
		var spans := BuildingKit.split_span(mini(rect.size.x, rect.size.y), (BuildingKit.cfg()["spans"] as Dictionary)[BuildingKit.set_for(b)])
		var sum := 0
		for s in spans:
			sum += s
		if sum != mini(rect.size.x, rect.size.y) and rect.size.x != rect.size.y:
			fails.append("%s: roof rows %s don't cover the width" % [tag, spans])
	BuildingKit.reset()
	return fails


## Anchors and rects agree: every piece sits on the footprint's outline (edges, vertices) or over
## it (roof), and the drawn sprites span the footprint's diamond on screen.
static func check_anchors(seed_value: int) -> Array[String]:
	pin_v1()
	var fails: Array[String] = []
	for b in _drawn(_town(seed_value)):
		var tag := "%s #%d %s" % [b["type"], int(b.get("sid", -1)), b["rect"]]
		var rect: Rect2i = b["rect"]
		var shaped := BuildingShape.is_shaped(b)
		var lo := Vector2(rect.position) - Vector2(0.5, 0.5)
		var hi := Vector2(rect.end) - Vector2(0.5, 0.5)
		var sx0 := INF
		var sx1 := -INF
		var sy1 := -INF
		for p in BuildingKit.assemble(b, {"mode": "full"}):
			var u: float = p["u"]
			var v: float = p["v"]
			if u < lo.x - 0.01 or u > hi.x + 0.01 or v < lo.y - 0.01 or v > hi.y + 0.01:
				fails.append("%s: %s at (%.1f, %.1f) is off the footprint" % [tag, p["id"], u, v])
			if shaped and p["role"] in ["wall", "door"]:
				# A shaped building: the wall stands on an outline edge of one of its parts.
				if not (p.has("cell") and BuildingShape.contains(b["parts"], p["cell"]) and not BuildingShape.contains(b["parts"], (p["cell"] as Vector2i) + (p["dir"] as Vector2i))):
					fails.append("%s: wall %s at (%.1f, %.1f) is not on the outline" % [tag, p["id"], u, v])
				continue
			if p["role"] in ["wall", "door"]:
				var on_edge := is_equal_approx(v, hi.y) or is_equal_approx(u, hi.x)
				if not on_edge:
					fails.append("%s: wall %s at (%.1f, %.1f) is not on a near edge" % [tag, p["id"], u, v])
				var m := BuildingKit.meta(p)
				var r: Array = m["rect"]
				var a: Array = m["anchor"]
				var at := Vector2((u - v) * HALF_W, (u + v) * HALF_H - float(p["z"]))
				sx0 = minf(sx0, at.x - float(a[0]))
				sx1 = maxf(sx1, at.x - float(a[0]) + float(r[2]))
				if float(p["z"]) == 0.0:
					sy1 = maxf(sy1, at.y - float(a[1]) + float(r[3]))
		if shaped:
			continue
		# The footprint's diamond: left vertex (lo.x, hi.y), right (hi.x, lo.y), bottom (hi.x, hi.y).
		var left := (lo.x - hi.y) * HALF_W
		var right := (hi.x - lo.y) * HALF_W
		var bottom := (hi.x + hi.y) * HALF_H
		if absf(sx0 - left) > 20.0 or absf(sx1 - right) > 20.0:
			fails.append("%s: walls span x %.0f..%.0f on screen, the footprint %.0f..%.0f" % [tag, sx0, sx1, left, right])
		if absf(sy1 - bottom) > 20.0:
			fails.append("%s: walls reach y %.0f, the footprint's front corner %.0f" % [tag, sy1, bottom])
	BuildingKit.reset()
	return fails


## The cut-away hides the right pieces: inside, no roof, posts or upper storeys; near walls in
## front of the hero's room (Building.wall_cut) are stubs, and the rest
## stand; the far walls are interior faces in the back part. In front of the hero's building:
## stubs only.
static func check_cutaway(seed_value: int) -> Array[String]:
	var fails: Array[String] = []
	var n := 0
	for b in _drawn(_town(seed_value)):
		if not Interiors.handles(b):
			continue
		var lay := Interiors.layout_of(b)
		if lay.is_empty():
			continue
		var tag := "%s #%d %s" % [b["type"], int(b.get("sid", -1)), b["rect"]]
		var door: Vector2i = b["door"]
		var out_dir: Vector2i = (b["door_front"] as Vector2i) - door
		var interior: Rect2i = b["interior"]
		for rm: Dictionary in lay["floors"][0]["rooms"]:
			var room := {}
			for c: Vector2i in rm["cells"]:
				room[c] = true
			var cut := func(a: Vector2i, d: Vector2i) -> bool: return BuildingKit.cut_for_room(room, a, d)
			var ps := BuildingKit.assemble(b, {"mode": "inside", "cut": cut})
			n += 1
			for p in ps:
				if p["role"] in ["roof", "crenel", "chimney", "sign"] or float(p["z"]) > 0.0:  # (posts and plinths are the walls' own: tests/test_wall_geometry.gd)
					fails.append("%s room %d: %s shows while inside" % [tag, int(rm["id"]), p["id"]])
				if p["part"] == "back" and not ["interior", "plinth", "post"].has(String(p["role"])):
					fails.append("%s: back part has %s" % [tag, p["id"]])
				if p["part"] == "front" and p.has("cell") and p["role"] != "plinth":
					var want := true  # (hero inside: every near wall is a stub, owner 2026-12-07)
					var is_stub := String(p["id"]).begins_with("stub_")
					if want != is_stub:
						fails.append("%s room %d: %s at %s cut=%s" % [tag, int(rm["id"]), p["id"], p["cell"], want])
			# A room along the front of the interior is seen through cut walls: some near wall is a stub.
			var front_row := false
			for c: Vector2i in room:
				front_row = front_row or c.y == interior.end.y - 1 or c.x == interior.end.x - 1
			var stubs := ps.filter(func(p: Dictionary) -> bool: return p["part"] == "front" and String(p["id"]).begins_with("stub_"))
			if front_row and stubs.is_empty():
				fails.append("%s room %d: along the front, but no near wall is cut" % [tag, int(rm["id"])])
		for p in BuildingKit.assemble(b, {"mode": "occluded"}):
			if not String(p["id"]).begins_with("stub_") and not ["plinth", "post"].has(String(p["role"])):  # (the stubs stand on plinth stones and meet at posts)
				fails.append("%s occluded: %s" % [tag, p["id"]])
		if Building.wall_cut(door, out_dir):
			fails.append("Building.wall_cut cuts with no hero room")
	if n < 100:
		fails.append("only %d rooms checked" % n)
	return fails


## Every wall, tower and gatehouse of the city wall has kit art (water gates stay blocks).
static func check_walls(seed_value: int) -> Array[String]:
	var fails: Array[String] = []
	var town := _town(seed_value)
	var kinds := {}
	for w: Dictionary in town.wall_pieces:
		var p := w.duplicate()
		p.merge(WallBlock.kit_info(town, p))
		var ks := WallBlock.kit_pieces(p)
		if ks.is_empty() and String(p["kind"]) != "water_gate":
			fails.append("wall %s %s: no kit pieces" % [p["kind"], p["rect"]])
		for k in ks:
			kinds[k["id"]] = int(kinds.get(k["id"], 0)) + 1
			if BuildingKit.meta(k).is_empty():
				fails.append("wall %s: missing fort/%s" % [p["rect"], k["id"]])
	if not kinds.has("town_wall_outer_plain_L") and not kinds.has("town_wall_outer_plain_R"):
		fails.append("no outer town wall faces: %s" % kinds)
	fails.append_array(check_scale())
	return fails


## A piece from a sheet with scale 1.5 (1.5x pixels and anchor) covers the same world rect.
static func check_scale() -> Array[String]:
	var fails: Array[String] = []
	var m1 := {"rect": [10, 20, 102, 265], "anchor": [35, 230]}
	var m2 := {"rect": [15, 30, 153, 397.5], "anchor": [52.5, 345], "scale": 1.5}
	var at := Vector2(100, 50)
	var r1 := BuildingKit.dest_rect(m1, at)
	var r2 := BuildingKit.dest_rect(m2, at)
	if not (r1.position.is_equal_approx(r2.position) and r1.size.is_equal_approx(r2.size)):
		fails.append("scale 1.5 piece rect %s != scale 1 rect %s" % [r2, r1])
	if not is_equal_approx(ArtScale.sheet_scale({"scale": 1.5}), 1.5) or not is_equal_approx(ArtScale.sheet_scale({}), 1.0):
		fails.append("ArtScale.sheet_scale")
	return fails


static func stats(seed_value: int) -> String:
	var sets := {}
	var pieces := 0
	var list := _drawn(_town(seed_value))
	for b in list:
		var s := BuildingKit.set_for(b)
		sets[s] = int(sets.get(s, 0)) + 1
		pieces += BuildingKit.assemble(b, {"mode": "full"}).size()
	return "%d buildings, sets %s, %.1f pieces each" % [list.size(), sets, float(pieces) / maxf(1.0, list.size())]
