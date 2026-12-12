extends SceneTree
## Non-rectangular buildings (roadmap 14.12 B1), standalone:
##   Godot --headless --path . --script res://tests/test_building_shape.gd [-- --seed=7 --verbose]
## tests/run_tests.gd runs the same static checks (each returns a list of failures).

## Layout hashes of the seed-7 city and village made with rectangles only (layout version 1),
## recorded before shapes existed.
const GOLDEN_CITY_7 := 3428710187
const GOLDEN_VILLAGE_7 := 2649880390


func _init() -> void:
	var seed_value := 7
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seed="):
			seed_value = int(a.trim_prefix("--seed="))
	var fails: Array[String] = []
	var t0 := Time.get_ticks_msec()
	fails.append_array(check_helper())
	fails.append_array(check_determinism(seed_value))
	fails.append_array(check_rectangles_unchanged())
	fails.append_array(check_layout(seed_value))
	fails.append_array(check_interiors(seed_value))
	fails.append_array(check_kit(seed_value))
	fails.append_array(check_save())
	if OS.get_cmdline_user_args().has("--verbose"):
		print(stats(seed_value))
	for f in fails.slice(0, 40):
		print("  FAIL ", f)
	print("building shape: %s (%d failures, %d ms)" % ["PASS" if fails.is_empty() else "FAIL", fails.size(), Time.get_ticks_msec() - t0])
	quit(0 if fails.is_empty() else 1)


static func _layout(seed_value: int, tier: String) -> SettlementLayout:
	var data := GameData.load_json("res://data/settlements.json")
	var site := SettlementSite.synthetic("plain", SettlementLayout.site_size_for(tier, data), seed_value)
	return SettlementLayout.generate(seed_value, tier, site, data)


static func _town(seed_value: int) -> SettlementTown:
	return WorldCache.shared(seed_value, GameData.load_json("res://data/world_gen.json")).town


## Area, containment, outline edges and joins of every shape, in every facing and several sizes.
static func check_helper() -> Array[String]:
	var fails: Array[String] = []
	if BuildingShape.parts_of({"rect": Rect2i(3, 4, 5, 6)}) != [Rect2i(3, 4, 5, 6)]:
		fails.append("a building without parts is its rect")
	var made := 0
	var was_check := BuildingShape.roof_check
	BuildingShape.roof_check = false  # (the geometry of every shape; which ones the roof planner allows is tested in the roof plan tests)
	for shape in BuildingShape.SHAPES:
		var m := BuildingShape.min_size(shape)
		for extra in [Vector2i(0, 0), Vector2i(1, 2), Vector2i(3, 1), Vector2i(2, 4)]:
			for f in 4:
				var ls: Vector2i = m + extra
				var r := Rect2i(10, 20, ls.x, ls.y) if f % 2 == 0 else Rect2i(10, 20, ls.y, ls.x)
				for seed_i in 3:
					var rng := RandomNumberGenerator.new()
					rng.seed = seed_i * 17 + f
					var door_cell: Vector2i = BuildingShape.to_world(Rect2i(ls.x / 2, 0, 1, 1), r, f).position  # (the plus needs it inside its front arm)
					var s := BuildingShape.make(r, f, [shape], rng, door_cell, false)
					var tag := "%s %s facing %d seed %d" % [shape, r, f, seed_i]
					if s.is_empty():
						fails.append("%s: no shape made at its minimum size" % tag)
						continue
					made += 1
					var parts: Array[Rect2i] = []
					parts.assign(s["parts"])
					var notches: Array[Rect2i] = []
					notches.assign(s["notches"])
					var notch_area := BuildingShape.area(notches)
					if BuildingShape.area(parts) != r.get_area() - notch_area or notch_area <= 0:
						fails.append("%s: area %d, want %d - %d" % [tag, BuildingShape.area(parts), r.get_area(), notch_area])
					var cells := BuildingShape.cells(parts)
					var seen := {}
					for c in cells:
						if seen.has(c) or not r.has_point(c):
							fails.append("%s: cell %s doubled or outside the rect" % [tag, c])
							break
						seen[c] = true
						if BuildingShape.contains(notches, c):
							fails.append("%s: part cell %s is in a notch" % [tag, c])
							break
					if BuildingShape.bounds(parts) != r:
						fails.append("%s: parts do not span the rect" % tag)
					for c in BuildingShape.cells(notches):
						if BuildingShape.contains(parts, c):
							fails.append("%s: notch cell %s is in a part" % [tag, c])
							break
					# The front row (the street side) is whole.
					var v: Vector2i = BuildingShape.DIRS[f]
					var front := 0
					for c in cells:
						if not r.has_point(c + v):
							front += 1
					if shape == "plus":
						if not BuildingShape.contains(parts, door_cell):
							fails.append("%s: the door cell %s is not in the front arm" % [tag, door_cell])
					elif front != (r.size.x if f % 2 == 0 else r.size.y):
						fails.append("%s: front row has %d cells" % [tag, front])
					# Edges: each is a part cell stepping out; their count is the perimeter.
					var edges := BuildingShape.edges(parts)
					for e in edges:
						if BuildingShape.contains(parts, e["cell"] + BuildingShape.DIRS[e["dir"]]):
							fails.append("%s: edge %s leads into the building" % [tag, e])
							break
					# (a notch in a corner keeps the perimeter; the U's gap adds its sides, the court's hole its ring)
					var perimeter := 2 * (r.size.x + r.size.y)
					if shape in ["L", "T"] and edges.size() != perimeter:
						fails.append("%s: %d edges, want %d" % [tag, edges.size(), perimeter])
					if shape == "U":
						var gap_sides := 2 * (notches[0].size.x if f % 2 == 1 else notches[0].size.y)
						if edges.size() != perimeter + gap_sides:
							fails.append("%s: U has %d edges, want %d" % [tag, edges.size(), perimeter + gap_sides])
					if shape == "court":
						var hole := notches[0]
						if edges.size() != perimeter + 2 * (hole.size.x + hole.size.y):
							fails.append("%s: court has %d edges, want %d" % [tag, edges.size(), perimeter + 2 * (hole.size.x + hole.size.y)])
						if r.grow(-1).intersection(hole) != hole:
							fails.append("%s: the court is not inside" % tag)
					# Joins: parts touch, every part is joined to another.
					var joins := BuildingShape.inner_joins(parts)
					var linked := {}
					for j in joins:
						linked[j["pa"]] = true
						linked[j["pb"]] = true
					if linked.size() != parts.size():
						fails.append("%s: %d of %d parts joined" % [tag, linked.size(), parts.size()])
					var want_parts: int = {"L": 2, "T": 2, "U": 3, "court": 4, "Z": 3, "plus": 3, "offset": 2}[shape]
					if parts.size() != want_parts:
						fails.append("%s: %d parts, want %d" % [tag, parts.size(), want_parts])
					# Walls and rooms stand inside: the inner parts are building cells too.
					for ir in BuildingShape.inner_region(r, notches):
						for c in BuildingShape.cells([ir]):
							if not BuildingShape.contains(parts, c):
								fails.append("%s: inner cell %s is outside the building" % [tag, c])
								break
					# Too small: nothing made.
					if not BuildingShape.make(Rect2i(0, 0, 4, 4), 2, [shape], rng, Vector2i(2, 3), false).is_empty():
						fails.append("%s: a shape on a 4x4 lot" % tag)
	if made < 100:
		fails.append("only %d shapes made" % made)
	BuildingShape.roof_check = was_check
	return fails


static func check_determinism(seed_value: int) -> Array[String]:
	var fails: Array[String] = []
	var a := _layout(seed_value, "city")
	var b := _layout(seed_value, "city")
	if a.layout_hash() != b.layout_hash():
		fails.append("the seed-%d city differs between two runs" % seed_value)
	var rng1 := RandomNumberGenerator.new()
	var rng2 := RandomNumberGenerator.new()
	rng1.seed = 99
	rng2.seed = 99
	if BuildingShape.make(Rect2i(0, 0, 11, 11), 1, ["U", "court", "L"], rng1) != BuildingShape.make(Rect2i(0, 0, 11, 11), 1, ["U", "court", "L"], rng2):
		fails.append("BuildingShape.make is not deterministic")
	return fails


## With layout version 1 (old saves) the seed-7 city and village are the rectangles they were.
static func check_rectangles_unchanged() -> Array[String]:
	var fails: Array[String] = []
	var was := BuildingShape.layout_version
	BuildingShape.set_layout_version(1)
	var city := _layout(7, "city")
	var village := _layout(7, "village")
	BuildingShape.set_layout_version(was)
	if city.layout_hash() != GOLDEN_CITY_7:
		fails.append("seed-7 city with rectangles only: hash %d, was %d" % [city.layout_hash(), GOLDEN_CITY_7])
	if village.layout_hash() != GOLDEN_VILLAGE_7:
		fails.append("seed-7 village with rectangles only: hash %d, was %d" % [village.layout_hash(), GOLDEN_VILLAGE_7])
	for b in city.buildings:
		if b.has("parts"):
			fails.append("version 1 made a shaped building")
			break
	return fails


## Shaped buildings in the layout: parts inside the lot, notches left as yard, the door on an outer
## edge of the front part, every door still reaching a gate.
static func check_layout(seed_value: int) -> Array[String]:
	var fails: Array[String] = []
	var n := 0
	var kinds := {}
	for tier in ["city", "village"]:
		var lay := _layout(seed_value, tier)
		for p in lay.problems:
			fails.append("%s: %s" % [tier, p])
		for b in lay.buildings:
			if not BuildingShape.is_shaped(b):
				continue
			n += 1
			kinds[b["shape"]] = int(kinds.get(b["shape"], 0)) + 1
			var tag := "%s %s #%d %s" % [tier, b["type"], int(b["id"]), b["rect"]]
			var rect: Rect2i = b["rect"]
			var parts: Array[Rect2i] = BuildingShape.parts_of(b)
			if not (Settlement.type_info(String(b["type"])).get("shapes", []) as Array).has(b["shape"]) and not (BuildingShape.layout_version >= 5 and BuildingShape.EXTRA_SHAPES.has(b["shape"])):
				fails.append("%s: shape %s is not allowed for the type" % [tag, b["shape"]])
			for pr in parts:
				if not rect.encloses(pr):
					fails.append("%s: part %s outside the lot" % [tag, pr])
			for c in BuildingShape.cells(parts):
				if lay.kind[lay.idx(c)] != SettlementLayout.Kind.BUILDING or lay.occupant[lay.idx(c)] != int(b["id"]) + 1:
					fails.append("%s: part cell %s is not this building's" % [tag, c])
					break
			for c in BuildingShape.notch_cells(b):
				var k := lay.kind[lay.idx(c)]
				if k != SettlementLayout.Kind.YARD or lay.occupant[lay.idx(c)] != 0:
					fails.append("%s: notch cell %s is %s" % [tag, c, SettlementLayout.KIND_NAMES[k]])
					break
			var door: Vector2i = b["door"]
			var front := lay.door_front(b)
			if not BuildingShape.contains(parts, door) or BuildingShape.contains(parts, front):
				fails.append("%s: the door %s is not on an outer edge" % [tag, door])
	var reach_fail := false
	for tier in ["city", "village"]:
		reach_fail = reach_fail or not _layout(seed_value, tier).validate().is_empty()
	if reach_fail:
		fails.append("a door cannot reach a gate")
	if n < 20:
		fails.append("only %d shaped buildings in seed %d" % [n, seed_value])
	if not (kinds.has("L") and (kinds.has("T") or kinds.has("U"))):
		fails.append("L and T both appear in seed %d: %s" % [seed_value, kinds])
	return fails


## Rooms cover every inside cell of a shaped building (the stair flight is the rest), join doors
## connect the parts, and nothing is laid out in a notch or a wall.
static func check_interiors(seed_value: int) -> Array[String]:
	var fails: Array[String] = []
	var checked := 0
	for b in _town(seed_value).buildings:
		if not BuildingShape.is_shaped(b) or not Interiors.handles(b):
			continue
		var lay := Interiors.layout_of(b)
		var tag := "%s #%d %s" % [b["type"], int(b.get("sid", -1)), b["rect"]]
		if lay.is_empty():
			fails.append("%s: no interior layout" % tag)
			continue
		checked += 1
		var inner := {}
		for ir: Rect2i in b["inner_parts"]:
			for c in BuildingShape.cells([ir]):
				inner[c] = true
		var f0: Dictionary = lay["floors"][0]
		var covered := {}
		for room: Dictionary in f0["rooms"]:
			for c: Vector2i in room["cells"]:
				covered[c] = room["id"]
				if not inner.has(c):
					fails.append("%s: room cell %s is outside the walls" % [tag, c])
		for st: Dictionary in f0["stairs"]:
			for c: Vector2i in st["cells"]:
				covered[c] = -2
		for c: Vector2i in inner:
			if not covered.has(c):
				fails.append("%s: inside cell %s is in no room" % [tag, c])
				break
		# Rooms connect through doors (the street door is the root).
		var ids := {}
		for room: Dictionary in f0["rooms"]:
			ids[room["id"]] = true
		var reach := {}
		var queue: Array = [(f0["doors"][0]["between"] as Array)[0]]
		reach[queue[0]] = true
		while not queue.is_empty():
			var cur = queue.pop_back()
			for d: Dictionary in f0["doors"]:
				if d["kind"] != "interior":
					continue
				var bt: Array = d["between"]
				for k in 2:
					if bt[k] == cur and ids.has(bt[1 - k]) and not reach.has(bt[1 - k]):
						reach[bt[1 - k]] = true
						queue.append(bt[1 - k])
		if reach.size() != ids.size():
			fails.append("%s: %d of %d rooms reachable by doors" % [tag, reach.size(), ids.size()])
		# Hard layout problems (a soft one: a tight lot lacking a bed).
		for p: String in lay["problems"]:
			if p.contains("could not be laid out"):
				fails.append("%s: %s" % [tag, p])
	if checked < 10:
		fails.append("only %d shaped interiors checked" % checked)
	return fails


## Every shaped building assembles in all four views with no missing piece, with a roof per part.
static func check_kit(seed_value: int) -> Array[String]:
	var fails: Array[String] = []
	var n := 0
	for b in _town(seed_value).buildings:
		if not BuildingShape.is_shaped(b) or bool(b.get("plot", false)):
			continue
		n += 1
		var tag := "%s #%d %s" % [b["type"], int(b.get("sid", -1)), b["rect"]]
		for view: Dictionary in [{"mode": "full"}, {"mode": "full", "door_open": true}, {"mode": "inside"}, {"mode": "occluded"}]:
			var miss := BuildingKit.missing(BuildingKit.assemble(b, view))
			if not miss.is_empty():
				fails.append("%s %s: missing %s" % [tag, view["mode"], miss])
		if not Building.kit_ready(b):
			fails.append("%s: not kit-ready" % tag)
		var full := BuildingKit.assemble(b, {"mode": "full"})
		var roof_cells := {}
		for p in full:
			if p["role"] == "roof":
				roof_cells[Vector2i(roundi(float(p["u"])), roundi(float(p["v"])))] = true
		for c in BuildingShape.notch_cells(b):
			if roof_cells.has(c) and not _near_part(b, c):
				fails.append("%s: roof over the notch %s" % [tag, c])
				break
		var doors := full.filter(func(p: Dictionary) -> bool: return p["role"] == "door")
		var out_dir: Vector2i = (b["door_front"] as Vector2i) - (b["door"] as Vector2i)
		if doors.size() != (1 if (out_dir.x > 0 or out_dir.y > 0) else 0):
			fails.append("%s: %d door pieces" % [tag, doors.size()])
	if n < 10:
		fails.append("only %d shaped buildings assembled" % n)
	return fails


## (roof slices sit on the line between cells: rounding may land on a notch cell next to a part)
static func _near_part(b: Dictionary, c: Vector2i) -> bool:
	for d: Vector2i in BuildingShape.DIRS:
		if BuildingShape.contains(b["parts"], c + d):
			return true
	return false


## The layout version goes into a save and comes back; a save without one reads as version 1.
static func check_save() -> Array[String]:
	var fails: Array[String] = []
	var was := BuildingShape.layout_version
	var path := "user://b1_test_save.dat"
	BuildingShape.set_layout_version(BuildingShape.CURRENT)
	var d := {"version": SaveGame.VERSION, "saved_at": 0.0, "layout_version": BuildingShape.layout_version, "seed": 1, "world": {}, "hero": {}}
	SaveGame.write(d, path)
	BuildingShape.set_layout_version(1)
	var back := SaveGame.read(path)
	if int(back.get("layout_version", 0)) != BuildingShape.CURRENT or BuildingShape.layout_version != BuildingShape.CURRENT:
		fails.append("layout version %d did not come back from the save" % BuildingShape.layout_version)
	d.erase("layout_version")
	SaveGame.write(d, path)
	BuildingShape.set_layout_version(BuildingShape.CURRENT)
	SaveGame.read(path)
	if BuildingShape.layout_version != 1:
		fails.append("a save without a layout version must read as 1, got %d" % BuildingShape.layout_version)
	var gen_town_v1 := _layout(7, "city").layout_hash()
	if gen_town_v1 != GOLDEN_CITY_7:
		fails.append("a world loaded from an old save has shapes")
	SaveGame.delete(path)
	BuildingShape.set_layout_version(was)
	return fails


static func stats(seed_value: int) -> String:
	var out := ""
	for tier in ["city", "village"]:
		var counts := {}
		var lay := _layout(seed_value, tier)
		for b in lay.buildings:
			if BuildingShape.is_shaped(b):
				counts[b["shape"]] = int(counts.get(b["shape"], 0)) + 1
		out += "%s seed %d: %d buildings, shapes %s\n" % [tier, seed_value, lay.buildings.size(), counts]
	return out
