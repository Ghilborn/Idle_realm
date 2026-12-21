extends SceneTree
## The kit v2 variety pass (BuildingKit.look, data/building_kit.json "variety" / "type_looks" /
## "dressing"), standalone and verbose:
##   Godot --headless --path . --script res://tests/test_building_variety.gd [-- --seed=7 --verbose]
## tests/run_tests.gd runs the same static checks (each returns a list of failures).
##
## The v2 sheets are not rendered yet, so the checks use the v2 catalogue's id list
## (tests/data/kit2_catalog_ids.json, dumped from tools/blender/kit2_families.py CATALOG) as the
## sheet index. Every check puts the kit back on its files afterwards (BuildingKit.reset()).

const CATALOG := "res://tests/data/kit2_catalog_ids.json"
const SEEDS: Array[int] = [7, 3, 11]
static var _ids: Dictionary = {}
static var _towns: Dictionary = {}


func _init() -> void:
	var seed_value := 7
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seed="):
			seed_value = int(a.trim_prefix("--seed="))
	var fails: Array[String] = []
	var t0 := Time.get_ticks_msec()
	fails.append_array(check_v1_unchanged())
	fails.append_array(check_pick())
	fails.append_array(check_deterministic(seed_value))
	fails.append_array(check_weights(seed_value))
	fails.append_array(check_type_looks())
	fails.append_array(check_dressing())
	fails.append_array(check_shapes(seed_value))
	fails.append_array(check_assembles(seed_value))
	fails.append_array(check_combinations(seed_value))
	fails.append_array(check_seating(seed_value))
	fails.append_array(check_glow())
	if OS.get_cmdline_user_args().has("--verbose"):
		print(stats(seed_value))
	for f in fails.slice(0, 40):
		print("  FAIL ", f)
	print("building variety: %s (%d failures, %d ms)" % ["PASS" if fails.is_empty() else "FAIL", fails.size(), Time.get_ticks_msec() - t0])
	quit(0 if fails.is_empty() else 1)


# --- setup ----------------------------------------------------------------------------------------

static func _town(seed_value: int) -> SettlementTown:
	if not _towns.has(seed_value):
		_towns[seed_value] = WorldCache.shared(seed_value, GameData.load_json("res://data/world_gen.json")).town
	return _towns[seed_value]


static func _drawn(town: SettlementTown) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for b: Dictionary in town.buildings:
		if bool(b.get("placeholder", false)) and not bool(b.get("plot", false)):
			out.append(b)
	return out


## Sheet -> {id: meta} from the v2 catalogue's id list (a piece's art is not needed, only that it exists).
static func catalogue() -> Dictionary:
	if _ids.is_empty():
		var raw: Dictionary = GameData.load_json(CATALOG)
		for sh: String in raw:
			var d := {}
			for id: String in raw[sh]:
				d[id] = {"page": sh + ".png", "rect": [0, 0, 16, 16], "anchor": [8, 8]}
			_ids[sh] = d
	return _ids


## Kit v2 on the catalogue; `mod` may change the config first (it gets a deep copy).
static func use_v2(mod: Callable = Callable()) -> void:
	var c: Dictionary = GameData.load_json("res://data/building_kit.json").duplicate(true)
	c["kit_version"] = 2
	if mod.is_valid():
		mod.call(c)
	BuildingKit.use_config(c)
	BuildingKit.use_index((catalogue() as Dictionary).duplicate(false))


static func _tag(b: Dictionary) -> String:
	return "%s #%d %s" % [b["type"], int(b.get("sid", -1)), b["rect"]]


static func _is_addon(p: Dictionary) -> bool:
	return String(p["role"]) in ["addon", "dressing"]


# --- kit v1 --------------------------------------------------------------------------------------

## Kit v1: no look beyond the plain one, no add-ons, and the seed-7 layout of layout version 1 is the
## rectangles it was (hash recorded before shapes existed).
static func check_v1_unchanged() -> Array[String]:
	var fails: Array[String] = []
	load("res://tests/test_building_kit.gd").pin_v1()
	if BuildingKit.kit_version() != 1 or BuildingKit.varied():
		fails.append("kit v1 config: variety must be off for v1")
		return fails
	var n := 0
	for b in _drawn(_town(7)):
		var lk := BuildingKit.look(b)
		if bool(lk["vary"]) or lk["wall_set"] != lk["roof_set"] or int(lk["storeys"]) != maxi(1, int(b.get("box_stories", 1))):
			fails.append("%s: a varied look under kit v1" % _tag(b))
			break
		n += 1
		if n > 40:
			break
	fails.append_array(load("res://tests/test_building_shape.gd").check_rectangles_unchanged())
	return fails


# --- the dice ------------------------------------------------------------------------------------

## Weighted picks follow their weights, never pick a zero weight, and fall back when empty.
static func check_pick() -> Array[String]:
	var fails: Array[String] = []
	var w := {"common": 0.55, "wealthy": 0.2, "farm": 0.15, "slum": 0.1, "civic": 0.0}
	var count := {}
	var n := 6000
	for i in n:
		var k := BuildingKit._pick(w, hash([7, "variety", i]), "wall", "common")
		count[k] = int(count.get(k, 0)) + 1
	for k: String in w:
		var share := float(count.get(k, 0)) / n
		if absf(share - float(w[k])) > 0.03:
			fails.append("pick %s: %.3f, weight %.2f" % [k, share, w[k]])
	if BuildingKit._pick({}, 5, "x", "fallback") != "fallback" or BuildingKit._pick({"a": 0.0}, 5, "x", "fallback") != "fallback":
		fails.append("an empty weight table does not give the fallback")
	return fails


## The same building has the same look however often and in whatever order it is asked, and a look
## does not depend on any other building (each has its own dice).
static func check_deterministic(seed_value: int) -> Array[String]:
	var fails: Array[String] = []
	use_v2()
	var list := _drawn(_town(seed_value))
	var first := {}
	for b in list:
		first[b["sid"]] = BuildingKit.look(b).duplicate(true)
	BuildingKit.use_config(BuildingKit.cfg())  # forget the cache
	var rev := list.duplicate()
	rev.reverse()
	for b: Dictionary in rev:
		if BuildingKit.look(b) != first[b["sid"]]:
			fails.append("%s: the look changed with the order of asking" % _tag(b))
			break
	# Another seed's dice give another look to some buildings (the dice come from vseed and sid).
	var differs := 0
	for b: Dictionary in list.slice(0, 60):
		var o := b.duplicate()
		o["vseed"] = int(b.get("vseed", 0)) + 1
		if BuildingKit.look(o) != first[b["sid"]]:
			differs += 1
	if differs < 10:
		fails.append("a different world seed changed only %d of 60 looks" % differs)
	BuildingKit.reset()
	return fails


# --- shares --------------------------------------------------------------------------------------

## Counts per set over the city: roof sets, wall sets, visual storeys. The common district shows at
## least three roof sets and three wall sets, the shares are near the weights, storeys stay within
## [box, box + 1] and never change for the fixed types.
static func check_weights(seed_value: int) -> Array[String]:
	var fails: Array[String] = []
	use_v2()
	var root: Dictionary = BuildingKit.cfg()["variety"]
	var base_n := {}
	var walls := {}
	var roofs := {}
	var extra := 0
	var common_n := 0
	for b in _drawn(_town(seed_value)):
		var lk := BuildingKit.look(b)
		var base := String(lk["base_set"])
		base_n[base] = int(base_n.get(base, 0)) + 1
		var box := maxi(1, int(b.get("box_stories", 1)))
		var vis := int(lk["storeys"])
		if vis < box or vis > maxi(box, mini(box + int(root["extra_storeys_max"]), 3)):
			fails.append("%s: shows %d storeys over %d" % [_tag(b), vis, box])
		if vis > box:
			extra += 1
			if (root["fixed_storey_types"] as Array).has(String(b["type"])):
				fails.append("%s: a fixed-storey type got a loft" % _tag(b))
		if base == "common":
			common_n += 1
			var wk := String(lk["wall_set"])
			var rk := String(lk["roof_set"])
			walls[wk] = int(walls.get(wk, 0)) + 1
			roofs[rk] = int(roofs.get(rk, 0)) + 1
	if common_n < (25 if BuildingShape.layout_version >= 5 else 80):
		fails.append("only %d common-set buildings" % common_n)
	if walls.size() < 3:
		fails.append("the common district shows %d wall sets: %s" % [walls.size(), walls])
	if roofs.size() < 3:
		fails.append("the common district shows %d roof sets: %s" % [roofs.size(), roofs])
	var cw: Dictionary = (root["common"] as Dictionary)["wall_sets"]
	var cr: Dictionary = (root["common"] as Dictionary)["roof_sets"]
	for k: String in cw:
		var share := float(walls.get(k, 0)) / maxi(1, common_n)
		if absf(share - float(cw[k])) > 0.18:
			fails.append("common walls %s: %.2f, weight %.2f" % [k, share, cw[k]])
	for k: String in cr:
		var share := float(roofs.get(k, 0)) / maxi(1, common_n)
		if absf(share - float(cr[k])) > 0.18:
			fails.append("common roofs %s: %.2f, weight %.2f" % [k, share, cr[k]])
	if extra < 10:
		fails.append("only %d buildings show an extra storey" % extra)
	BuildingKit.reset()
	return fails


# --- type looks ----------------------------------------------------------------------------------

## What the pieces of `b` say about its add-ons: the ids of every add-on / dressing piece.
static func _addon_ids(b: Dictionary) -> Array[String]:
	var out: Array[String] = []
	for p in BuildingKit.assemble(b, {"mode": "full"}):
		if _is_addon(p):
			out.append("%s/%s" % [p["sheet"], p["id"]])
	return out


static func _has_prefix(ids: Array[String], prefix: String) -> bool:
	for i in ids:
		if i.contains("/" + prefix):
			return true
	return false


## Types get the add-ons their type_looks list, and no type gets a porch, lean-to or cart door it
## does not list.
static func check_type_looks() -> Array[String]:
	var fails: Array[String] = []
	use_v2()
	var looks: Dictionary = BuildingKit.cfg()["type_looks"]
	var seen := {}
	for sd in SEEDS:
		for b in _drawn(_town(sd)):
			var t := String(b["type"])
			var lk := BuildingKit.look(b)
			var tl: Dictionary = looks.get(t, {})
			var ids := _addon_ids(b)
			var visible_door: bool = (b["door_front"] as Vector2i).x >= (b["door"] as Vector2i).x and (b["door_front"] as Vector2i).y >= (b["door"] as Vector2i).y
			if bool(tl.get("porch", false)) != bool(lk["porch"]):
				fails.append("%s: porch look %s, type says %s" % [_tag(b), lk["porch"], tl.get("porch", false)])
			if _has_prefix(ids, "porch_") and not bool(tl.get("porch", false)):
				fails.append("%s: a porch the type does not have" % _tag(b))
			if _has_prefix(ids, "lean_") and String(tl.get("lean_to", "")) == "":
				fails.append("%s: a lean-to the type does not have" % _tag(b))
			if _has_prefix(ids, "awning") and not (BuildingKit.cfg()["shop_types"] as Array).has(t):
				fails.append("%s: an awning on a non-shop" % _tag(b))
			for p in BuildingKit.assemble(b, {"mode": "full"}):
				if String(p["id"]).begins_with("cart_door_") and not bool(tl.get("cart_door", false)):
					fails.append("%s: a cart door the type does not have" % _tag(b))
					break
				if String(p["role"]) == "dressing":
					var base := String(p["id"]).trim_suffix("_L").trim_suffix("_R")
					if not (tl.get("dressing", []) as Array).has(base):
						fails.append("%s: dressing %s is not in the type's list" % [_tag(b), p["id"]])
			if visible_door:
				if bool(tl.get("porch", false)) and not _has_prefix(ids, "porch_"):
					fails.append("%s: no porch over its door" % _tag(b))
				if bool(lk["awning"]) and not _has_prefix(ids, "awning"):
					# (shop_open pieces need a wall beside the door)
					var full := BuildingKit.assemble(b, {"mode": "full"})
					var shops := full.filter(func(p: Dictionary) -> bool: return String(p["id"]).begins_with("shop_open_"))
					if not shops.is_empty():
						fails.append("%s: shop front without an awning" % _tag(b))
			for k in ["porch_", "lean_", "awning", "cart_door_", "keg_stack", "anvil_out", "log_pile", "cloth_bolts", "herbs_hanging", "trough_out", "jetty_", "flower_box_", "ivy_", "vine_", "balcony_", "chimney"]:
				var hit := _has_prefix(ids, k)
				if k == "cart_door_":
					hit = BuildingKit.assemble(b, {"mode": "full"}).any(func(p: Dictionary) -> bool: return String(p["id"]).begins_with("cart_door_"))
				if k == "chimney":
					hit = BuildingKit.assemble(b, {"mode": "full"}).any(func(p: Dictionary) -> bool: return String(p["role"]) == "chimney")
				if hit:
					seen[k] = int(seen.get(k, 0)) + 1
					seen[t + ":" + k] = int(seen.get(t + ":" + k, 0)) + 1
	for k in ["porch_", "lean_", "awning", "cart_door_", "jetty_", "flower_box_", "ivy_", "balcony_", "chimney"]:
		if int(seen.get(k, 0)) == 0:
			fails.append("no building in seeds %s shows %s" % [SEEDS, k])
	for k in ["tavern:porch_", "blacksmith:anvil_out", "tavern:keg_stack"]:  # (no forge lean-to: owner 2026-12-20)
		if int(seen.get(k, 0)) == 0 and not (k == "tavern:porch_" and int(seen.get("inn:porch_", 0)) > 0):  # (an open city has one tavern and one inn: either may carry the porch)
			fails.append("no %s in seeds %s" % [k, SEEDS])
	BuildingKit.reset()
	return fails


# --- dressing ------------------------------------------------------------------------------------

## Dressing stands on free yard cells beside a near wall: never on a street, a door-front cell or
## inside the building, never two on one cell; and blocking every dressing cell leaves every door
## reachable from the gates (the dressing is decoration only, but it must not matter if it were not).
static func check_dressing() -> Array[String]:
	var fails: Array[String] = []
	use_v2()
	var total := 0
	for sd in SEEDS:
		var town := _town(sd)
		var lay := town.layout
		var origin := town.origin
		var fronts := {}
		for b in town.buildings:
			fronts[b["door_front"]] = true
		var blocked := {}
		for b in _drawn(town):
			var parts := BuildingShape.parts_of(b)
			var yard: Array = b.get("yard", [])
			var used := {}
			for q: Vector2i in yard:
				var li := lay.idx(q - origin)
				if lay.kind[li] != SettlementLayout.Kind.YARD or lay.occupant[li] != 0:
					fails.append("%s: yard cell %s is %s" % [_tag(b), q, SettlementLayout.KIND_NAMES[lay.kind[li]]])
				if fronts.has(q) or BuildingShape.contains(parts, q):
					fails.append("%s: yard cell %s is a door front or inside the building" % [_tag(b), q])
				if not (BuildingShape.contains(parts, q - Vector2i(0, 1)) or BuildingShape.contains(parts, q - Vector2i(1, 0))):
					fails.append("%s: yard cell %s is not beside a near wall" % [_tag(b), q])
			for p in BuildingKit.assemble(b, {"mode": "full"}):
				if String(p["role"]) != "dressing" or not p.has("cell"):
					continue
				total += 1
				var q := Vector2i(roundi(float(p["u"])), roundi(float(p["v"])))
				if (p["dir"] as Vector2i) != Vector2i.ZERO:
					q = (p["cell"] as Vector2i) + (p["dir"] as Vector2i)  # (an edge piece: the cell it stands against)
					if not yard.has(q):
						continue  # (hung on a wall beside the street: stands on the wall, no ground cell)
				elif not yard.has(q):
					fails.append("%s: dressing %s on %s, not a yard cell" % [_tag(b), p["id"], q])
					continue
				if used.has(q):
					fails.append("%s: two dressing pieces on %s" % [_tag(b), q])
				used[q] = true
				blocked[q] = true
		fails.append_array(_reach_check(lay, origin, blocked, "seed %d" % sd))
	if total < 20:
		fails.append("only %d dressing pieces in seeds %s" % [total, SEEDS])
	BuildingKit.reset()
	return fails


## Flood from the gates over streets and lot ground (4-neighbour): every door front reachable with
## nothing blocked stays reachable with the dressing cells blocked.
static func _reach_check(lay: SettlementLayout, origin: Vector2i, blocked: Dictionary, tag: String) -> Array[String]:
	var fails: Array[String] = []
	var open_kinds := [SettlementLayout.Kind.YARD, SettlementLayout.Kind.PORCH, SettlementLayout.Kind.GARDEN, SettlementLayout.Kind.MUD]
	var walk := func(c: Vector2i) -> bool:
		if not lay.has(c):
			return false
		var k := int(lay.kind[lay.idx(c)])
		return SettlementLayout.is_street_kind(k) or open_kinds.has(k)
	var flood := func(block: Dictionary) -> Dictionary:
		var seen := {}
		var queue: Array[Vector2i] = []
		for gi in lay.gate_cells():
			var gc := Vector2i(gi % lay.size.x, gi / lay.size.x)
			seen[gc] = true
			queue.append(gc)
		while not queue.is_empty():
			var cur: Vector2i = queue.pop_back()
			for d in SettlementLayout.DIRS:
				var nx: Vector2i = cur + d
				if not seen.has(nx) and not block.has(nx) and walk.call(nx):
					seen[nx] = true
					queue.append(nx)
		return seen
	var base: Dictionary = flood.call({})
	var local := {}
	for q: Vector2i in blocked:
		local[q - origin] = true
	var with: Dictionary = flood.call(local)
	var lost := 0
	for b in lay.buildings:
		var f := lay.door_front(b)
		if base.has(f) and not with.has(f):
			lost += 1
	if lost > 0:
		fails.append("%s: %d doors lose their way to a gate with the dressing blocked" % [tag, lost])
	if base.size() < 200:
		fails.append("%s: the gate flood reached only %d cells (the check is empty)" % [tag, base.size()])
	return fails


# --- shapes --------------------------------------------------------------------------------------

## 30-40% of the city's buildings are L, T, U or courtyard shaped, with at least one U or court.
static func check_shapes(seed_value: int) -> Array[String]:
	var fails: Array[String] = []
	var n := 0
	var shaped := 0
	var kinds := {}
	for b in _drawn(_town(seed_value)):
		n += 1
		if BuildingShape.is_shaped(b):
			shaped += 1
			kinds[b["shape"]] = int(kinds.get(b["shape"], 0)) + 1
	var share := float(shaped) / maxi(1, n)
	var open := BuildingShape.layout_version >= 5  # open cities: bigger lots, so more shapes, and no courtyards
	if share < 0.30 or (share > 0.40 and not open):
		fails.append("%d of %d buildings are shaped (%.1f%%), want 30-40%% (open cities: 30%%+)" % [shaped, n, share * 100.0])
	if int(kinds.get("L", 0)) + int(kinds.get("T", 0)) + int(kinds.get("U", 0)) + int(kinds.get("court", 0)) < 1 or (not open and int(kinds.get("U", 0)) + int(kinds.get("court", 0)) < 1):
		fails.append("no U or court in seed %d: %s" % [seed_value, kinds])
	return fails


# --- assembling ----------------------------------------------------------------------------------

## Every building of the city in kit v2 assembles in all four views with every piece in the catalogue,
## full views carry a door piece and a roof, and the add-ons never carry the door's wall.
static func check_assembles(seed_value: int) -> Array[String]:
	var fails: Array[String] = []
	use_v2()
	var n := 0
	for b in _drawn(_town(seed_value)):
		n += 1
		for view: Dictionary in [{"mode": "full"}, {"mode": "full", "door_open": true}, {"mode": "inside"}, {"mode": "occluded"}]:
			var ps := BuildingKit.assemble(b, view)
			var miss := BuildingKit.missing(ps)
			if not miss.is_empty():
				fails.append("%s %s: missing %s" % [_tag(b), view["mode"], miss])
			if view["mode"] != "full":
				for p in ps:
					if _is_addon(p):
						fails.append("%s %s: an add-on in a cut-away view" % [_tag(b), view["mode"]])
						break
		var full := BuildingKit.assemble(b, {"mode": "full"})
		var lk := BuildingKit.look(b)
		var walls := full.filter(func(p: Dictionary) -> bool: return p["role"] in ["wall", "door"])
		var near_n := BuildingKit.near_edges(BuildingShape.parts_of(b)).size()
		if walls.size() != near_n * int(lk["storeys"]):
			fails.append("%s: %d wall pieces, want %d" % [_tag(b), walls.size(), near_n * int(lk["storeys"])])
		if full.filter(func(p: Dictionary) -> bool: return p["role"] == "roof").is_empty():
			fails.append("%s: no roof" % _tag(b))
		var out_dir: Vector2i = (b["door_front"] as Vector2i) - (b["door"] as Vector2i)
		var doors := full.filter(func(p: Dictionary) -> bool: return p["role"] == "door")
		if doors.size() != (1 if (out_dir.x > 0 or out_dir.y > 0) else 0):
			fails.append("%s: %d door pieces" % [_tag(b), doors.size()])
	if n < (50 if BuildingShape.layout_version >= 5 else 100):
		fails.append("only %d buildings assembled" % n)
	BuildingKit.reset()
	return fails


## Every wall set with every roof set, one to three storeys, hip and gable, every chance at 1.0, over a
## spread of the city's buildings (all types, shaped ones included): no piece missing in any view.
static func check_combinations(seed_value: int) -> Array[String]:
	var fails: Array[String] = []
	var list := _drawn(_town(seed_value))
	var pick: Array[Dictionary] = []
	var types := {}
	var want := ["tavern", "blacksmith", "stables", "barn", "farmhouse", "shop", "house", "manor", "warehouse", "alchemist", "tailor",
		"shack", "castle", "temple", "bank", "carpenter", "stable", "baker"]
	for b in list:  # one of each wanted type, plus a few shaped ones
		var t := String(b["type"])
		if want.has(t) and not types.has(t):
			types[t] = true
			pick.append(b)
	var shaped_n := 0
	for b in list:
		if shaped_n < 6 and BuildingShape.is_shaped(b) and not pick.has(b):
			pick.append(b)
			shaped_n += 1
	var sets := ["slum", "common", "wealthy", "civic", "castle", "farm"]
	var combos := 0
	for wsn in sets:
		for rsn in sets:
			for storeys in [1, 3]:
				for hip in ([false, true] if rsn in ["wealthy", "civic"] else [false]):
					use_v2(func(c: Dictionary) -> void:
						var v: Dictionary = c["variety"]
						for base: String in sets:
							var vc: Dictionary = v[base]
							vc["wall_sets"] = {wsn: 1.0}
							vc["roof_sets"] = {rsn: 1.0}
							vc["storeys"] = {str(storeys): 1.0}
							vc["roof_forms"] = {"hip": 1.0, "gable": 0.0} if hip else {"gable": 1.0, "hip": 0.0}
							for k: String in vc:
								if k.ends_with("_chance"):
									vc[k] = 1.0
						v["fixed_storey_types"] = [])
					var views: Array[Dictionary] = [{"mode": "full"}, {"mode": "full", "door_open": true}]
					if rsn == "slum" and storeys == 1:
						views.append_array([{"mode": "inside"}, {"mode": "occluded"}])  # (the roof does not matter there)
					for b in pick:
						combos += 1
						for view: Dictionary in views:
							var miss := BuildingKit.missing(BuildingKit.assemble(b, view))
							if not miss.is_empty():
								fails.append("%s walls %s roofs %s storeys %d hip %s %s: missing %s" % [_tag(b), wsn, rsn, storeys, hip, view["mode"], miss])
								if fails.size() > 20:
									BuildingKit.reset()
									return fails
	if combos < 90 * 15:
		fails.append("only %d combinations tried" % combos)
	BuildingKit.reset()
	return fails


## Kit v2 seating: the roof's base meets the top of the highest wall piece and each upper storey sits on the
## storey below (same world z within 1 px), for every wall set x roof set x storeys (1-3) x hip/gable.
## Heights come from data/building_kit.json "kit2_dims" (the Blender catalogue's DISTRICTS).
static func check_seating(seed_value: int) -> Array[String]:
	var fails: Array[String] = []
	var list := _drawn(_town(seed_value))
	var pick: Array[Dictionary] = []
	var types := {}
	for b in list:
		var t := String(b["type"])
		if ["tavern", "barn", "house", "castle", "bank", "shack"].has(t) and not types.has(t):
			types[t] = true
			pick.append(b)
	var sets := ["slum", "common", "wealthy", "civic", "castle", "farm"]
	for wsn in sets:
		for rsn in sets:
			for storeys in [1, 2, 3]:
				for hip in [false, true]:
					use_v2(func(c: Dictionary) -> void:
						var v: Dictionary = c["variety"]
						for base: String in sets:
							var vc: Dictionary = v[base]
							vc["wall_sets"] = {wsn: 1.0}
							vc["roof_sets"] = {rsn: 1.0}
							vc["storeys"] = {str(storeys): 1.0}
							vc["roof_forms"] = {"hip": 1.0, "gable": 0.0} if hip else {"gable": 1.0, "hip": 0.0}
						v["fixed_storey_types"] = [])
					for b in pick:
						var lk := BuildingKit.look(b)
						var n := int(lk["storeys"])
						var wd := BuildingKit.wall_dims(lk)
						var rd := BuildingKit.roof_dims(lk)
						var zs := {}  # wall z -> true
						var roof_z := {}
						for p in BuildingKit.assemble(b, {"mode": "full"}):
							var role := String(p["role"])
							if role == "wall" or role == "door":
								zs[snappedf(float(p["z"]), 0.01)] = true
							elif role == "roof":
								roof_z[snappedf(float(p["z"]), 0.01)] = true
						var levels: Array = zs.keys()
						levels.sort()
						var tag := "%s walls %s roofs %s storeys %d hip %s" % [_tag(b), wsn, rsn, n, hip]
						if levels.size() != n:
							fails.append("%s: %d wall levels %s" % [tag, levels.size(), levels])
							continue
						if absf(float(levels[0])) > 1.0:
							fails.append("%s: ground wall z %s" % [tag, levels[0]])
						var below_top := float(wd["top"])  # the top of the ground storey
						for k in range(1, n):
							if absf(float(levels[k]) - below_top) > 1.0:
								fails.append("%s: storey %d at z %.1f, the one below ends at %.1f" % [tag, k, float(levels[k]), below_top])
							below_top = float(levels[k]) + float(wd["storey"])
						if roof_z.size() != 1:
							fails.append("%s: roof z values %s" % [tag, roof_z.keys()])
							continue
						var rz: float = roof_z.keys()[0]
						var deck: bool = String(b.get("type", "")) == "castle" and rsn == "castle" and BuildingShape.layout_version >= 5  # (the keep's flat battlemented deck sits on the wall top, no eave line)
						if absf(rz + (0.0 if deck else float(rd["top"])) - below_top) > 1.0:
							fails.append("%s: roof base %.1f (+eave %.1f) vs wall top %.1f" % [tag, rz, float(rd["top"]), below_top])
						if fails.size() > 20:
							BuildingKit.reset()
							return fails
	BuildingKit.reset()
	return fails


## Glow overlays: a lit piece whose sheet has a "<sheet>_glow" twin gets its glow and pool pieces.
static func check_glow() -> Array[String]:
	var fails: Array[String] = []
	use_v2()
	var idx := BuildingKit._index
	idx["walls_common_glow"] = {"wall_window_L_glow": {"page": "g.png", "rect": [0, 0, 8, 8], "anchor": [4, 4]},
		"wall_window_L_pool": {"page": "g.png", "rect": [0, 0, 8, 8], "anchor": [4, 4]}}
	var p := {"sheet": "walls_common", "id": "wall_window_L", "u": 1.0, "v": 2.0, "z": 0.0, "part": "front", "order": 5.0, "role": "wall"}
	var q := {"sheet": "walls_common", "id": "wall_plain_L", "u": 1.0, "v": 2.0, "z": 0.0, "part": "front", "order": 5.0, "role": "wall"}
	var g := BuildingKit.glow_pieces([p, q] as Array[Dictionary])
	if g.size() != 2 or String(g[0]["sheet"]) != "walls_common_glow" or BuildingKit.missing(g).size() != 0:
		fails.append("glow pieces: %s" % [g])
	elif not (is_equal_approx(float(g[0]["u"]), 1.0) and is_equal_approx(float(g[0]["v"]), 2.0)):
		fails.append("a glow piece is not where its lit piece is")
	BuildingKit.reset()
	return fails


# --- report --------------------------------------------------------------------------------------

## Shares per roof set, wall set and storeys, shapes per kind and add-ons per type (a text report).
static func stats(seed_value: int) -> String:
	use_v2()
	var list := _drawn(_town(seed_value))
	var walls := {}
	var roofs := {}
	var storeys := {}
	var extra := 0
	var shapes := {}
	var shaped := 0
	var per_type := {}
	var base_n := {}
	for b in list:
		var lk := BuildingKit.look(b)
		walls[lk["wall_set"]] = int(walls.get(lk["wall_set"], 0)) + 1
		roofs[lk["roof_set"]] = int(roofs.get(lk["roof_set"], 0)) + 1
		storeys[lk["storeys"]] = int(storeys.get(lk["storeys"], 0)) + 1
		base_n[lk["base_set"]] = int(base_n.get(lk["base_set"], 0)) + 1
		if int(lk["storeys"]) > maxi(1, int(b.get("box_stories", 1))):
			extra += 1
		if BuildingShape.is_shaped(b):
			shaped += 1
			shapes[b["shape"]] = int(shapes.get(b["shape"], 0)) + 1
		var e: Dictionary = per_type.get(b["type"], {"n": 0})
		e["n"] += 1
		for id in _addon_ids(b):
			var k := String(id).split("/")[1].trim_suffix("_L").trim_suffix("_R")
			e[k] = int(e.get(k, 0)) + 1
		per_type[b["type"]] = e
	var n := list.size()
	var lines: Array[String] = ["seed %d: %d buildings, base sets %s" % [seed_value, n, base_n]]
	lines.append("walls  %s" % _shares(walls, n))
	lines.append("roofs  %s" % _shares(roofs, n))
	lines.append("storeys %s, %d show a loft" % [_shares(storeys, n), extra])
	lines.append("shaped %d (%.1f%%) %s" % [shaped, 100.0 * shaped / maxi(1, n), shapes])
	for t: String in per_type:
		lines.append("  %s %s" % [t, per_type[t]])
	BuildingKit.reset()
	return "\n".join(lines)


static func _shares(d: Dictionary, n: int) -> String:
	var parts: Array[String] = []
	var keys := d.keys()
	keys.sort()
	for k in keys:
		parts.append("%s %.0f%%" % [k, 100.0 * int(d[k]) / maxi(1, n)])
	return ", ".join(parts)
