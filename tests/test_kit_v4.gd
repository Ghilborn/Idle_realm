extends RefCounted
## Kit v4 in the game (owner-approved 2026-12-19, docs/art/building_kit_v4.md; BuildingKit "kit4"): voxelised wall
## styles picked per building, their pitched roofs (covering per style, 3D gable walls with the roof over them drawn
## after) and flat roofs with parapets, inside corners drawn after the walls beside them.


static func _house(parts: Array, rect: Rect2i, sid: int, stories := 2, type := "house") -> Dictionary:
	return {"rect": rect, "parts": parts if parts.size() > 1 else [], "sid": sid, "vseed": 0, "type": type,
		"district": "residential", "stories": stories, "box_stories": stories, "door": Vector2i(rect.position.x + 1, rect.end.y - 1),
		"door_front": Vector2i(rect.position.x + 1, rect.end.y), "door_side": "+y", "placeholder": true}


## The shipped config with every common building in one style, flat roofs always or never.
static func _use(style: String, flat: bool) -> void:
	var c: Dictionary = GameData.load_json("res://data/building_kit.json").duplicate(true)
	var k4: Dictionary = c["kit4"]
	(k4["set_styles"] as Dictionary)["common"] = {style: 1.0}
	k4["flat_chance"] = {style: 1.0 if flat else 0.0}
	BuildingKit.use_config(c)


static func check_city(seed_value: int) -> Array[String]:
	var fails: Array[String] = []
	BuildingKit.reset()
	if not BuildingKit.k4_on():
		return ["kit v4 is not on in data/building_kit.json"]
	var town: SettlementTown = WorldCache.shared(seed_value, GameData.load_json("res://data/world_gen.json")).town
	var styles := {}
	var flats := 0
	for b: Dictionary in town.buildings:
		if not bool(b.get("placeholder", false)) or bool(b.get("plot", false)):
			continue
		var lk := BuildingKit.look(b)
		if lk.has("k4"):
			styles[lk["k4"]] = true
			if bool(lk.get("k4_flat", false)):
				flats += 1
		else:
			fails.append("%s #%d: drawn in kit v3 (%s)" % [b["type"], int(b.get("sid", 0)), lk.get("wall_set", "?")])
		for p: Dictionary in BuildingKit.assemble(b, {"mode": "full"}):
			if String(p["id"]).begins_with("shop_") or String(p["id"]).begins_with("awning"):
				fails.append("%s #%d: open shop front piece %s (owner 2026-12-20: none)" % [b["type"], int(b.get("sid", 0)), p["id"]])
				break
		for view: Dictionary in [{"mode": "full"}, {"mode": "inside"}, {"mode": "occluded"}]:
			var miss := BuildingKit.missing(BuildingKit.assemble(b, view))
			if not miss.is_empty():
				fails.append("%s #%d %s: missing %s" % [b["type"], int(b.get("sid", 0)), view["mode"], miss])
	if styles.size() < 4:
		fails.append("seed %d: only kit v4 styles %s" % [seed_value, styles.keys()])
	if flats == 0:
		fails.append("seed %d: no flat roof" % seed_value)
	BuildingKit.reset()
	return fails


static func check_pieces() -> Array[String]:
	var fails: Array[String] = []
	var was := BuildingShape.layout_version
	BuildingShape.layout_version = 6
	# an L: block 4 x 3 at the back, a wing 2 x 2 in front of its low-x half (its inside corner faces the camera)
	var l_parts: Array = [Rect2i(0, 0, 4, 3), Rect2i(0, 3, 2, 2)]
	for style: String in ["timber", "fieldstone", "sandstone", "log", "adobe"]:
		_use(style, false)
		var b := _house(l_parts, Rect2i(0, 0, 4, 5), 4242)
		var lk := BuildingKit.look(b)
		if String(lk.get("k4", "")) != style or bool(lk.get("k4_flat", false)):
			fails.append("%s: look %s, flat %s" % [style, lk.get("k4", "-"), lk.get("k4_flat", false)])
			continue
		var ps := BuildingKit.assemble(b, {"mode": "full"})
		var miss := BuildingKit.missing(ps)
		if not miss.is_empty():
			fails.append("%s L: missing %s" % [style, miss])
		var by_id := {}
		for p in ps:
			(by_id.get_or_add(String(p["id"]), []) as Array).append(p)
		# the inside corner at (1.5, 2.5): its post and plinth drawn after the wall pieces beside it
		for pid: String in ["post_inner", "post_inner_upper", "plinth_corner_inner"]:
			var got: Array = by_id.get(pid, [])
			if got.size() != 1 or Vector2(float(got[0]["u"]), float(got[0]["v"])) != Vector2(1.5, 2.5):
				fails.append("%s L: %d %s, want one at the inside corner" % [style, got.size(), pid])
		for p in ps:
			if String(p["id"]) == "post_inner":
				for q in ps:
					if String(q["role"]) in ["wall", "door"] and float(q["z"]) == 0.0 and absf(float(q["u"]) + float(q["v"]) - 4.0) <= 0.5 \
							and float(q["order"]) > float(p["order"]):
						fails.append("%s L: post_inner drawn before the wall %s at (%s, %s)" % [style, q["id"], q["u"], q["v"]])
		# upper posts at their storey's base (sunk by upper_sink_px into the storey below: no light line at the join)
		var top := BuildingKit.storey_z(lk, 1) - float(BuildingKit.k4_cfg().get("upper_sink_px", 0.0))
		for p: Dictionary in by_id.get("post_outer_upper", []):
			if absf(float(p["z"]) - top) > 0.01:
				fails.append("%s L: post_outer_upper at z %.1f, want %.1f" % [style, p["z"], top])
		if (by_id.get("post_outer", []) as Array).any(func(p: Dictionary) -> bool: return float(p["z"]) > 0.0):
			fails.append("%s L: a ground post above the ground" % style)
		# gable columns: the style's 3D wall, then the roof over it from the covering sheet
		var gables := ps.filter(func(p: Dictionary) -> bool: return String(p["sheet"]).contains("_gables_"))
		if gables.is_empty():
			fails.append("%s L: no gable wall column" % style)
		for g: Dictionary in gables:
			if not String(g["sheet"]).ends_with("_gables_" + style):
				fails.append("%s L: gable %s from %s" % [style, g["id"], g["sheet"]])
			var rims: Array = by_id.get(String(g["id"]) + "_rim", [])
			if rims.filter(func(r: Dictionary) -> bool: return float(r["u"]) == float(g["u"]) and float(r["v"]) == float(g["v"]) \
					and float(r["order"]) > float(g["order"])).is_empty():
				fails.append("%s L: no roof drawn over gable %s" % [style, g["id"]])
		if not ps.any(func(p: Dictionary) -> bool: return String(p["sheet"]).begins_with(BuildingKit.K4 + "walls4_" + style)):
			fails.append("%s L: no walls4_%s piece" % [style, style])
	# flat roofs: a rectangle and the L (camera-facing inside corner) take one; an L turned away does not
	for style: String in ["fieldstone", "sandstone", "adobe"]:
		_use(style, true)
		var sh := BuildingKit.K4 + "roofs_flat_" + style
		var l_typed: Array[Rect2i] = [Rect2i(0, 0, 4, 3), Rect2i(0, 3, 2, 2)]
		if not BuildingKit.flat_fits(l_typed, sh):
			fails.append("%s: the L does not take a flat roof" % style)
		var away: Array[Rect2i] = [Rect2i(0, 2, 4, 3), Rect2i(2, 0, 2, 2)]
		if BuildingKit.flat_fits(away, sh):
			fails.append("%s: an L with its inside corner away from the camera takes a flat roof" % style)
		var b := _house([], Rect2i(0, 0, 4, 3), 77, 1)
		var lk := BuildingKit.look(b)
		if not bool(lk.get("k4_flat", false)):
			fails.append("%s: a 4 x 3 house has no flat roof" % style)
			continue
		var ps := BuildingKit.assemble(b, {"mode": "full"})
		var miss := BuildingKit.missing(ps)
		if not miss.is_empty():
			fails.append("%s flat: missing %s" % [style, miss])
		var count := func(prefix: String) -> int: return ps.filter(func(p: Dictionary) -> bool: return String(p["id"]).begins_with(prefix)).size()
		if count.call("flat_deck") != 12 or count.call("parapet_back_") != 7 or count.call("pier_") != 4 \
				or count.call("parapet_L") != 4 or count.call("parapet_R") != 3:
			fails.append("%s flat: %d decks, %d back parapets, %d front L, %d front R, %d piers" % [style, count.call("flat_deck"),
				count.call("parapet_back_"), count.call("parapet_L"), count.call("parapet_R"), count.call("pier_")])
		var front := ps.filter(func(p: Dictionary) -> bool: return String(p["id"]) == "pier_front")
		if front.size() != 1 or Vector2(float(front[0]["u"]), float(front[0]["v"])) != Vector2(3.5, 2.5):
			fails.append("%s flat: pier_front not at the +x +y corner" % style)
		if ps.any(func(p: Dictionary) -> bool: return String(p["role"]) == "chimney"):
			fails.append("%s flat: a chimney on a flat roof" % style)
	BuildingShape.layout_version = was
	BuildingKit.reset()
	return fails


## Round 3 (owner 2026-12-19/20): castles in castlestone, barns and farmhouses in log, the voxel signs hung on the
## trades that have one (out from the wall by its style), each kit v4 style's floor inside.
static func check_round3(seed_value: int) -> Array[String]:
	var fails: Array[String] = []
	BuildingKit.reset()
	var town: SettlementTown = WorldCache.shared(seed_value, GameData.load_json("res://data/world_gen.json")).town
	var k4 := BuildingKit.k4_cfg()
	var signs: Dictionary = k4.get("signs", {})
	var floors: Dictionary = k4.get("floors", {})
	var castles := 0
	var signed := 0
	for b: Dictionary in town.buildings:
		if not bool(b.get("placeholder", false)) or bool(b.get("plot", false)):
			continue
		var lk := BuildingKit.look(b)
		var t := String(b.get("type", ""))
		if (t == "castle" or String(lk.get("wall_set", "")) == "castle") and lk.has("k4"):   # (the castle set: keep,
			# barracks, jail, armoury; a manor in the castle grounds keeps its own set)
			castles += 1
			if String(lk["k4"]) != "castlestone":
				fails.append("%s #%d of the castle set: %s, not castlestone" % [t, int(b.get("sid", 0)), lk["k4"]])
		if t in ["barn", "farmhouse"] and String(lk.get("k4", "")) != "log":
			fails.append("%s #%d: %s, not log" % [t, int(b.get("sid", 0)), lk.get("k4", "kit3")])
		for p: Dictionary in BuildingKit.assemble(b, {"mode": "full"}):
			if String(p["sheet"]) == BuildingKit.K4 + "signs4":
				signed += 1
				if String(p["id"]) != "sign_%s_%s" % [signs.get(t, "?"), String(p["id"]).right(1)]:
					fails.append("%s #%d: sign %s" % [t, int(b.get("sid", 0)), p["id"]])
			elif String(p["role"]) == "sign" and signs.has(t):
				fails.append("%s #%d: the old small sign %s, not the voxel one" % [t, int(b.get("sid", 0)), p["id"]])
		var want: Variant = floors.get(String(lk.get("k4", "kit3")), "")
		var got := InteriorView.floor_of(b)
		if got == "" or not (want is Array and (want as Array).has(got) or String(want) == got):
			fails.append("%s #%d (%s): floor %s, config %s" % [t, int(b.get("sid", 0)), lk.get("k4", "kit3"), got, want])
	if castles == 0:
		fails.append("seed %d: no castle building in kit v4" % seed_value)
	if signed < 4:
		fails.append("seed %d: only %d voxel signs hung" % [seed_value, signed])
	BuildingKit.reset()
	return fails
