extends RefCounted
## Roof planner (scripts/world/roof_plan.gd): every layout version 5 building of the home city on seeds 7, 1 and 42
## has one dominant ridge, no parallel pair of similar length, every other roof lower, the footprint covered, the rise
## capped, and every piece it asks for is in the roofs_steep sheet. Run from tests/run_tests.gd.

const RP := preload("res://scripts/world/roof_plan.gd")
const OC := preload("res://tests/test_open_cities.gd")
const COVER := preload("res://tests/roof_cover.gd")
const SEEDS: Array[int] = [7, 1, 42]

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func _cfg() -> Dictionary:
	return (GameData.load_json("res://data/building_kit.json") as Dictionary).get("roofs", {})


func rules() -> void:
	var oc: RefCounted = OC.new(runner)
	var total := 0
	for sd in SEEDS:
		var lay: SettlementLayout = oc.layout(sd, "home")
		for b: Dictionary in lay.buildings:
			if String(b["type"]) == "plot_for_sale" or (_cfg().get("skip_types", []) as Array).has(String(b["type"])):
				continue  # (the castle keeps its flat battlemented deck)
			var parts := BuildingShape.parts_of(b)
			var plan: RefCounted = RP.make(parts, String(b["type"]), hash([sd, b["id"]]), String(b.get("door_side", "+y")), _cfg())
			total += 1
			for problem: String in plan.check():
				_check(false, "seed %d %s %s: %s" % [sd, b["type"], parts, problem])
			var dominant_n := 0
			for k in plan.prims.size():
				if plan.top_of(k) >= plan.top_of(plan.dominant) - 0.001 and plan.ridge_length(k) >= plan.ridge_length(plan.dominant):
					dominant_n += 1
				_check(plan.top_of(k) <= float(plan.cfg["hmax"]) + 0.001, "seed %d %s: rise over the cap" % [sd, b["type"]])
			for k in plan.prims.size():  # owner rule (gate 2): no secondary ridge parallel to the main one, at all
				if k != plan.dominant:
					_check(int(plan.prims[k]["axis"]) != int(plan.prims[plan.dominant]["axis"]), "seed %d %s %s: roof %d is parallel to the main ridge" % [sd, b["type"], parts, k])
			_check(not plan.has_deck() or (_cfg().get("skip_types", []) as Array).has(String(b["type"])), "seed %d %s %s: a flat deck (sheet %s)" % [sd, b["type"], parts, plan.sheet])
			_check(dominant_n == 1 or plan.prims.size() == 1, "seed %d %s %s: %d dominant ridges" % [sd, b["type"], parts, dominant_n])
			_check(plan.supported, "seed %d %s %s: not drawable: %s" % [sd, b["type"], parts, plan.unsupported])
	_check(total > 150, "planned %d buildings" % total)
	# data/roof_ok.json (tools/roof_ok_table.gd) agrees with the live planner for the shaped buildings of these cities
	var shaped: Array = []
	for sd in SEEDS:
		for b: Dictionary in (oc.layout(sd, "home") as SettlementLayout).buildings:
			if BuildingShape.is_shaped(b):
				shaped.append(BuildingShape.parts_of(b))
	BuildingShape._roof_ok = {}
	var from_table: Array = []
	for sp: Array in shaped:
		var tp: Array[Rect2i] = []
		for r in sp:
			tp.append(r)
		from_table.append(BuildingShape.roofs_ok(tp))
	BuildingShape._roof_ok = {}
	BuildingShape.compute_roofs = true
	var stale := 0
	for i in shaped.size():
		var tp2: Array[Rect2i] = []
		for r in shaped[i]:
			tp2.append(r)
		if BuildingShape.roofs_ok(tp2) != from_table[i]:
			stale += 1
	BuildingShape.compute_roofs = false
	BuildingShape._roof_ok = {}
	_check(stale == 0 and shaped.size() > 30, "roof_ok.json is stale for %d of %d shaped buildings: run tools/roof_ok_table.gd" % [stale, shaped.size()])


## The pieces drawn cover the whole roof silhouette (tests/roof_cover.gd): no see-through holes. A sample of the buildings
## (every 7th); all of them with IDLE_ROOF_COVER_FULL=1.
func cover() -> void:
	var every := 1 if OS.get_environment("IDLE_ROOF_COVER_FULL") != "" else 7
	var oc: RefCounted = OC.new(runner)
	var n := 0
	var idx := 0
	for sd in SEEDS:
		var lay: SettlementLayout = oc.layout(sd, "home")
		for b: Dictionary in lay.buildings:
			if String(b["type"]) == "plot_for_sale" or (_cfg().get("skip_types", []) as Array).has(String(b["type"])):
				continue
			idx += 1
			if idx % every != 0:
				continue
			var parts := BuildingShape.parts_of(b)
			var plan: RefCounted = RP.make(parts, String(b["type"]), hash([sd, b["id"]]), String(b.get("door_side", "+y")), _cfg())
			if not plan.supported:
				continue
			n += 1
			var r := COVER.analyze(plan, false)
			_check(int(r["holes"]) <= 8, "seed %d %s %s: %d silhouette pixels without a roof piece (sheet %s, family %s)" % [sd, b["type"], parts, r["holes"], plan.sheet, plan.family])
	_check(n >= 10, "roof cover checked %d buildings" % n)
	# the two-part shapes that once left holes (a wing next to a taller main roof: its tiles must keep their own height) and
	# a main roof with a wing on either side, in every roof family
	var shapes: Array = [[Rect2i(85, 78, 9, 4), Rect2i(87, 75, 7, 3)], [Rect2i(0, 0, 4, 9), Rect2i(-2, 2, 2, 7)], [Rect2i(0, 0, 4, 12), Rect2i(-3, 2, 3, 8)],
		[Rect2i(162, 87, 9, 4), Rect2i(164, 85, 7, 2)], [Rect2i(0, 0, 7, 3), Rect2i(3, 3, 4, 3)], [Rect2i(0, 0, 6, 5), Rect2i(0, 5, 4, 2)]]
	for sh: Array in shapes:
		var sp: Array[Rect2i] = []
		for r: Rect2i in sh:
			sp.append(r)
		for fam in RP.FAMILIES:
			OS.set_environment("IDLE_ROOF_FAMILY", fam)
			for door in ["+y", "+x"]:
				var plan: RefCounted = RP.make(sp, "house", 5, door, _cfg())
				if not plan.supported:
					continue
				var res := COVER.analyze(plan, true)
				_check(int(res["holes"]) <= 8, "shape %s family %s door %s: %d holes (sheet %s)" % [sp, fam, door, res["holes"], plan.sheet])
				_check(int(res["pokes"]) <= COVER.POKE_LIMIT, "shape %s family %s door %s: %d poke-out pixels (sheet %s): %s" % [sp, fam, door, res["pokes"], plan.sheet, res["poke_by"]])
	OS.set_environment("IDLE_ROOF_FAMILY", "")


func pieces_in_sheet() -> void:
	var sheets := {}
	for nm in ["roofs_steep", "roofs_shallow"]:
		sheets[nm] = (JSON.parse_string(FileAccess.get_file_as_string("res://assets/rendered/buildings3/%s.json" % nm)) as Dictionary).get("pieces", {})
		_check(not (sheets[nm] as Dictionary).is_empty(), "the sheet %s is there" % nm)
	var oc: RefCounted = OC.new(runner)
	var used := {}
	for sd in SEEDS:
		var lay: SettlementLayout = oc.layout(sd, "home")
		for b: Dictionary in lay.buildings:
			if String(b["type"]) == "plot_for_sale":
				continue
			var plan: RefCounted = RP.make(BuildingShape.parts_of(b), String(b["type"]), hash([sd, b["id"]]), String(b.get("door_side", "+y")), _cfg())
			if not plan.supported or (_cfg().get("skip_types", []) as Array).has(String(b["type"])):
				continue
			for p: Dictionary in plan.pieces:
				used["%s/%s" % [plan.sheet, p["id"]]] = true
	for key: String in used:
		var parts_k := key.split("/")
		if parts_k[1] != "chimney":
			_check((sheets[parts_k[0]] as Dictionary).has(parts_k[1]), "the sheet has roof piece %s" % key)
	# the thatch and shingle sheets (roof sets farm and slum) carry the same piece ids as the slate ones
	for suffix: String in ((_cfg().get("set_suffix", {}) as Dictionary).values() as Array):
		for nm in ["roofs_steep", "roofs_shallow"]:
			var path := "res://assets/rendered/buildings3/%s%s.json" % [nm, suffix]
			_check(FileAccess.file_exists(path), "the sheet %s%s is there" % [nm, suffix])
			if not FileAccess.file_exists(path):
				continue
			var other: Dictionary = (JSON.parse_string(FileAccess.get_file_as_string(path)) as Dictionary).get("pieces", {})
			for id: String in (sheets[nm] as Dictionary):
				_check(other.has(id), "the sheet %s%s has roof piece %s" % [nm, suffix, id])


func hand_made_plans() -> void:
	# a 9x7 rectangle: one ridge along x; 7 wide would rise 3.5 steps, more than the steep sheet's 3: the shallow sheet, no deck
	var parts: Array[Rect2i] = [Rect2i(0, 0, 9, 7)]
	var plan: RefCounted = RP.make(parts, "house", 1, "+y", _cfg())
	_check(plan.prims.size() == 1 and int(plan.prims[0]["axis"]) == 0, "one ridge along the long side")
	_check(plan.check().is_empty(), "the rectangle roof is sound: %s" % [plan.check()])
	_check(plan.sheet == "roofs_shallow" and absf(plan.height_at(4.0, -3.0) - 3.5) < 0.01 and not plan.has_deck(), "a wide roof rises to a real ridge: %.2f on %s" % [plan.height_at(4.0, -3.0), plan.sheet])
	# an L: the arm is the lower roof, perpendicular, and the footprint is covered
	var l: Array[Rect2i] = [Rect2i(0, 0, 4, 8), Rect2i(4, 3, 4, 5)]
	plan = RP.make(l, "house", 1, "+y", _cfg())
	_check(plan.check().is_empty(), "the L roof is sound: %s" % [plan.check()])
	_check(plan.prims.size() == 2 and plan.top_of(plan.dominant) > plan.top_of(1 - plan.dominant), "the arm of the L is lower")
