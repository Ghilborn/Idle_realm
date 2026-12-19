extends RefCounted
## Kit v3 in play (data/building_kit.json "kit_version": 3, sheets in assets/rendered/buildings3/ at
## scale 2.0): heights from "kit3_dims", per-sheet fallback to the v2 sheets, cast shadow sprites
## (multiply), glow sprites (additive, by night and indoors), the dusk tint, ART_SCALE 2.0 zoom.
## Each check returns a list of failures; tests/run_tests.gd runs `check_all()`. The shipped data stays
## kit v1 / art scale 1.0, so every check puts that back (BuildingKit.reset(), ArtScale, Lighting).

const VARIETY := "res://tests/test_building_variety.gd"


static func check_all() -> Array[String]:
	var fails: Array[String] = []
	fails.append_array(check_seating(7))
	fails.append_array(check_barns(7))
	fails.append_array(check_fallback())
	fails.append_array(check_shadows())
	fails.append_array(check_glow())
	fails.append_array(check_dusk())
	fails.append_array(check_art_scale())
	fails.append_array(check_occlusion(7))
	fails.append_array(check_shopfront(7))
	return fails


## A shop shut for the night (view "closed") swaps its shop_open/shop_bay front for shop_closed and takes its
## awning in; open again, the open front and the awning are back. Buildings with no shop front are unchanged.
static func check_shopfront(seed_value: int) -> Array[String]:
	var fails: Array[String] = []
	use_v3()
	var v = load(VARIETY)
	var shops := 0
	for b in v._drawn(v._town(seed_value)):
		var open_ids: Array = []
		var open_awn := 0
		for p in BuildingKit.assemble(b, {"mode": "full"}):
			var id := String(p["id"])
			if id.begins_with("shop_open_") or id.begins_with("shop_bay_"):
				open_ids.append(id)
			if id.begins_with("awning"):
				open_awn += 1
		var shut: Array[Dictionary] = BuildingKit.assemble(b, {"mode": "full", "closed": true})
		var closed_ids := 0
		var closed_awn := 0
		var still_open := 0
		for p in shut:
			var id := String(p["id"])
			if id.begins_with("shop_closed_"):
				closed_ids += 1
			if id.begins_with("shop_open_") or id.begins_with("shop_bay_"):
				still_open += 1
			if id.begins_with("awning"):
				closed_awn += 1
		if open_ids.is_empty():
			if closed_ids != 0:
				fails.append("shopfront: %s has no open front but shows a closed one" % b["id"])
			continue
		shops += 1
		if closed_ids != open_ids.size() or still_open != 0:
			fails.append("shopfront: %s closed shows %d closed / %d open fronts, expected %d closed" % [b["id"], closed_ids, still_open, open_ids.size()])
		if open_awn > 0 and closed_awn != 0:
			fails.append("shopfront: %s keeps its awning when closed" % b["id"])
	if shops == 0:
		fails.append("shopfront: seed %d has no shop with an open front" % seed_value)
	BuildingKit.reset()
	return fails


## Roof occlusion reaches as far as the neighbour's drawn height (data "occlusion"): on seed 7 the jail
## south-east of the inn cuts away over the hero in the inn; a low building far away does not, and the same
## spot is occluded by a tall building but not by a one-storey one.
static func check_occlusion(seed_value: int) -> Array[String]:
	var fails: Array[String] = []
	use_v3()
	var v = load(VARIETY)
	var list: Array[Dictionary] = v._drawn(v._town(seed_value))
	var inn := {}
	var jail := {}
	for b in list:
		if String(b["type"]) == "jail" and jail.is_empty():
			jail = b
	for b in list:  # (the tavern nearest the jail)
		if String(b["type"]) == "inn" and not jail.is_empty() and (inn.is_empty()
				or ((b["rect"] as Rect2i).position - (jail["rect"] as Rect2i).position).length_squared() < ((inn["rect"] as Rect2i).position - (jail["rect"] as Rect2i).position).length_squared()):
			inn = b
	if inn.is_empty() or jail.is_empty():
		fails.append("occlusion: seed %d has no inn or no jail" % seed_value)
	else:
		# (open cities stand apart: the jail and the inn are no longer neighbours, so the cut-away is tried on
		# the ground just behind the jail, up-screen of it, as well as the inn)
		var jr: Rect2i = jail["rect"]
		var behind := Rect2i(jr.position - Vector2i(3, 3), Vector2i(3, 3))
		if not Building._occludes(jail, behind):
			fails.append("occlusion: the jail %s does not cut away over the ground behind it %s" % [jail["rect"], behind])
		if (inn["rect"] as Rect2i).position.distance_to(Vector2(jr.position)) < 14.0 and not Building._occludes(jail, inn["rect"]):
			fails.append("occlusion: the jail %s does not cut away over the inn %s" % [jail["rect"], inn["rect"]])
		var low := jail.duplicate()
		low["box_stories"] = 1
		low["stories"] = 1
		var far := Rect2i((inn["rect"] as Rect2i).end + Vector2i(30, 30), Vector2i(3, 3))
		low["rect"] = far
		if Building._occludes(low, inn["rect"]):
			fails.append("occlusion: a low building 30 cells away cuts away over the inn")
		var tall := low.duplicate()
		var near_r := Rect2i((inn["rect"] as Rect2i).end + Vector2i(5, 5), Vector2i(3, 3))
		low["rect"] = near_r
		tall["rect"] = near_r
		tall["box_stories"] = 4
		tall["stories"] = 4
		if BuildingKit.occlude_reach(tall) <= BuildingKit.occlude_reach(low):
			fails.append("occlusion: reach does not grow with height")
	BuildingKit.reset()
	return fails


## Kit v3 on the v2 catalogue's ids; `mod` may change the (deep-copied) config first.
static func use_v3(mod: Callable = Callable()) -> Dictionary:
	var c: Dictionary = GameData.load_json("res://data/building_kit.json").duplicate(true)
	c["kit_version"] = 3
	c.erase("kit4")  # (these are kit v3 checks: kit v4 has its own, tests/test_kit_v4.gd)
	if float((c["kit3_dims"] as Dictionary)["px_per_voxel"]) == float((c["kit2_dims"] as Dictionary)["px_per_voxel"]):
		(c["kit3_dims"] as Dictionary)["px_per_voxel"] = 0.5  # (kit3_dims is its own table, not kit2_dims)
	if mod.is_valid():
		mod.call(c)
	BuildingKit.use_config(c)
	var idx: Dictionary = (load(VARIETY).catalogue() as Dictionary).duplicate(true)
	BuildingKit.use_index(idx)
	return c


static func _dims_of(c: Dictionary, set_name: String) -> Dictionary:
	var d: Dictionary = c["kit3_dims"]
	var e: Dictionary = d[set_name]
	var k := float(d["px_per_voxel"])
	return {"pl": float(e["pl"]) * k, "top": float(e["top"]) * k, "storey": float(int(e["top"]) - int(e["pl"])) * k}


## Roof base meets the top of the wall, each upper storey sits on the one below: kit3_dims, every wall
## set x roof set x storeys x hip/gable.
static func check_seating(seed_value: int) -> Array[String]:
	var fails: Array[String] = []
	var v = load(VARIETY)
	var list: Array[Dictionary] = v._drawn(v._town(seed_value))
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
					var c := use_v3(func(c: Dictionary) -> void:
						var vr: Dictionary = c["variety"]
						for base: String in sets:
							var vc: Dictionary = vr[base]
							vc["wall_sets"] = {wsn: 1.0}
							vc["roof_sets"] = {rsn: 1.0}
							vc["storeys"] = {str(storeys): 1.0}
							vc["roof_forms"] = {"hip": 1.0, "gable": 0.0} if hip else {"gable": 1.0, "hip": 0.0}
						vr["fixed_storey_types"] = [])
					for b in pick:
						var lk := BuildingKit.look(b)
						var n := int(lk["storeys"])
						var wd: Dictionary = _dims_of(c, "barn" if bool(lk.get("barn", false)) else String(lk["wall_set"]))
						var rd: Dictionary = _dims_of(c, "barn" if bool(lk.get("barn_roof", false)) else String(lk["roof_set"]))
						if absf(float(BuildingKit.wall_dims(lk)["top"]) - float(wd["top"])) > 0.01:
							fails.append("kit v3 wall dims do not come from kit3_dims")
							BuildingKit.reset()
							return fails
						var zs := {}
						var roof_z := {}
						for p in BuildingKit.assemble(b, {"mode": "full"}):
							var role := String(p["role"])
							if role == "wall" or role == "door":
								zs[snappedf(float(p["z"]), 0.01)] = true
							elif role == "roof":
								roof_z[snappedf(float(p["z"]), 0.01)] = true
						var levels: Array = zs.keys()
						levels.sort()
						var tag := "%s #%d walls %s roofs %s storeys %d hip %s" % [b["type"], int(b.get("sid", -1)), wsn, rsn, n, hip]
						if levels.size() != n:
							fails.append("%s: %d wall levels %s" % [tag, levels.size(), levels])
							continue
						if absf(float(levels[0])) > 1.0:
							fails.append("%s: ground wall z %s" % [tag, levels[0]])
						var below_top := float(wd["top"])
						for k in range(1, n):
							if absf(float(levels[k]) - below_top) > 1.0:
								fails.append("%s: storey %d at z %.1f, the one below ends at %.1f" % [tag, k, float(levels[k]), below_top])
							below_top = float(levels[k]) + float(wd["storey"])
						var deck: bool = String(b["type"]) == "castle" and rsn == "castle" and BuildingShape.layout_version >= 5  # (the keep's flat deck sits on the wall top)
						if BuildingKit.steep_plan(b, lk, BuildingShape.parts_of(b)) != null:
							# a planned roof (open cities) has pieces at every height step; its sheet is modelled over the common wall top
							var low: float = roof_z.keys().min()
							if absf(low + float(_dims_of(c, "common")["top"]) - below_top) > 1.0:
								fails.append("%s: planned roof base %.1f vs wall top %.1f" % [tag, low, below_top])
							continue
						if roof_z.size() != 1:
							fails.append("%s: roof z values %s" % [tag, roof_z.keys()])
							continue
						var rz: float = roof_z.keys()[0]
						if absf(rz + (0.0 if deck else float(rd["top"])) - below_top) > 1.0:
							fails.append("%s: roof base %.1f (+eave %.1f) vs wall top %.1f" % [tag, rz, float(rd["top"]), below_top])
						if fails.size() > 20:
							BuildingKit.reset()
							return fails
	BuildingKit.reset()
	return fails


## A v3 sheet that is not rendered falls back to the v2 file; a rendered one wins. Twins stay with
## their base sheet's folder. Folder and scale ride in each piece's meta.
static func check_fallback() -> Array[String]:
	var fails: Array[String] = []
	var c: Dictionary = GameData.load_json("res://data/building_kit.json").duplicate(true)
	c["kit_version"] = 3
	BuildingKit.use_config(c)
	BuildingKit.use_index({})
	if BuildingKit.dir() != BuildingKit.DIR3:
		fails.append("kit v3 dir() is %s" % BuildingKit.dir())
	for sh: String in ["walls_common", "roofs_common", "props", "greenery"]:
		var in3 := FileAccess.file_exists(BuildingKit.DIR3 + sh + ".json")
		var in2 := FileAccess.file_exists(BuildingKit.DIR2 + sh + ".json")
		var d := BuildingKit.sheet(sh)
		if not in3 and not in2:
			continue
		if d.is_empty():
			fails.append("%s: neither v3 nor v2 sheet read" % sh)
			continue
		var want := BuildingKit.DIR3 if in3 else BuildingKit.DIR2
		var m: Dictionary = d[d.keys()[0]]
		if String(m.get("dir", "")) != want:
			fails.append("%s read from %s, want %s" % [sh, m.get("dir", ""), want])
		if BuildingKit.page(m) == null:
			fails.append("%s: its page does not load" % sh)
		if not in3:
			# The glow twin comes from the same (v2) folder; a v3 shadow twin never falls back.
			var g := BuildingKit.sheet(sh + "_glow")
			if not g.is_empty() and String((g[g.keys()[0]] as Dictionary).get("dir", "")) != BuildingKit.DIR2:
				fails.append("%s_glow not from the v2 folder" % sh)
			if not BuildingKit.sheet(sh + "_shadow").is_empty():
				fails.append("%s_shadow found though %s is a v2 sheet" % [sh, sh])
	if not BuildingKit.sheet("no_such_sheet").is_empty():
		fails.append("a missing sheet has pieces")
	# Kit v2 still reads buildings2 only.
	c["kit_version"] = 2
	BuildingKit.use_config(c)
	BuildingKit.use_index({})
	if BuildingKit.dir() != BuildingKit.DIR2:
		fails.append("kit v2 dir() is %s" % BuildingKit.dir())
	BuildingKit.reset()
	return fails


## A casting piece gets a shadow piece at its place; the layer that draws it multiplies.
static func check_shadows() -> Array[String]:
	var fails: Array[String] = []
	use_v3()
	var v = load(VARIETY)
	var b: Dictionary = v._drawn(v._town(7))[0]
	var pieces := BuildingKit.assemble(b, {"mode": "full"})
	var cast: Dictionary = {}
	for p in pieces:
		if String(p["role"]) == "wall" and String(p["part"]) == "front":
			cast = p
			break
	if cast.is_empty():
		fails.append("no wall piece to cast a shadow")
		BuildingKit.reset()
		return fails
	if not BuildingKit.shadow_pieces(pieces).is_empty():
		fails.append("shadow pieces without any shadow flag")
	var idx: Dictionary = BuildingKit._index
	((idx[String(cast["sheet"])] as Dictionary)[String(cast["id"])] as Dictionary)["shadow"] = true
	idx[String(cast["sheet"]) + "_shadow"] = {String(cast["id"]): {"page": "s.png", "rect": [0, 0, 40, 20], "anchor": [10, 5], "scale": 2.0}}
	var sh := BuildingKit.shadow_pieces(pieces)
	var same := 0
	for q in pieces:
		if String(q["sheet"]) == String(cast["sheet"]) and String(q["id"]) == String(cast["id"]):
			same += 1
	if sh.size() != same:
		fails.append("expected %d shadow pieces (one per casting piece), got %d" % [same, sh.size()])
	else:
		var s := sh[0]
		if String(s["sheet"]) != String(cast["sheet"]) + "_shadow" or String(s["id"]) != String(cast["id"]) \
				or float(s["u"]) != float(cast["u"]) or float(s["v"]) != float(cast["v"]) or float(s["z"]) != float(cast["z"]):
			fails.append("the shadow piece is not at its caster's place")
		if not BuildingKit.has_shadows(b):
			fails.append("has_shadows false for a building with a shadow piece")
		var bn := Building.new()
		bn._init_part(b, "front", Vector2.ZERO)
		var layer = bn._fx_layer("Shadows", "shadow")
		if not (layer.material is ShaderMaterial) or not (layer.material as ShaderMaterial).shader.code.contains("blend_mul") 				or not (layer.material as ShaderMaterial).shader.code.contains("mix(vec3(1.0)"):
			fails.append("the shadow layer does not multiply")
		var items: Array = []
		var m := BuildingKit.meta(s)
		if m.is_empty():
			fails.append("shadow piece meta missing")
		else:
			items.append([PlaceholderTexture2D.new(), BuildingKit.dest_rect(m, Vector2(100, 100)), BuildingKit.src_rect(m)])
			var dr: Rect2 = items[0][1]
			# scale 2.0: the 40x20 art px cover 20x10 world px, anchored at (10,5)/2 from the position
			if dr.size != Vector2(20, 10) or dr.position != Vector2(95, 97.5):
				fails.append("shadow rect %s" % dr)
		Lighting.night = 0.0
		layer.set_items(items, false)
		if not layer.visible:
			fails.append("shadows hidden by day")
		if absf(layer.modulate.a - 1.0) > 0.01:
			fails.append("shadows not full strength by day")
		Lighting.night = 1.0
		layer.set_items(items, false)
		if layer.modulate.a > 0.05:
			fails.append("shadows still drawn at night (%f)" % layer.modulate.a)
		Lighting.night = 0.0
		bn.free()
	BuildingKit.reset()
	return fails


## Glow overlays: additive, hidden by day, shown at night, always shown indoors.
static func check_glow() -> Array[String]:
	var fails: Array[String] = []
	use_v3()
	var v = load(VARIETY)
	var b: Dictionary = v._drawn(v._town(7))[0]
	var bn := Building.new()
	bn._init_part(b, "front", Vector2.ZERO)
	var layer = bn._fx_layer("Glow", "glow")
	if (layer.material as CanvasItemMaterial).blend_mode != CanvasItemMaterial.BLEND_MODE_ADD:
		fails.append("the glow layer is not additive")
	var items: Array = [[PlaceholderTexture2D.new(), Rect2(0, 0, 10, 10), Rect2(0, 0, 10, 10)]]
	var was := Lighting.night
	Lighting.night = 0.0
	layer.set_items(items, false)
	if layer.visible:
		fails.append("glow shown by day")
	layer.set_items(items, true)
	if not layer.visible:
		fails.append("glow hidden indoors by day")
	Lighting.night = 1.0
	Lighting.ambient = Color(0.15, 0.17, 0.3)
	layer.set_items(items, false)
	if not layer.visible or layer.modulate.a < 0.5:
		fails.append("glow not shown at night")
	Lighting.night = was
	Lighting.ambient = Color.WHITE
	bn.free()
	BuildingKit.reset()
	return fails


## The world tint: kit v1/v2 as before, kit v3 white -> dusk -> night.
static func check_dusk() -> Array[String]:
	var fails: Array[String] = []
	var night := Color(0.15, 0.17, 0.3)
	load("res://tests/test_building_kit.gd").pin_v1()
	var v1 := Lighting.ambient_color(0.5, night, false)
	if not v1.is_equal_approx(Color.WHITE.lerp(night, 0.5)):
		fails.append("kit v1 tint changed: %s" % v1)
	use_v3()
	var art: Dictionary = (GameData.load_json("res://data/art.json") as Dictionary).get("lighting", {})
	var dusk_at := float(art.get("dusk_at", 0.5))
	if not Lighting.ambient_color(0.0, night, false).is_equal_approx(Color.WHITE):
		fails.append("day is not white")
	var dusk := Lighting.ambient_color(dusk_at, night, false)
	var want: Array = art.get("dusk_tint", [0.65, 0.665, 0.8])
	if not dusk.is_equal_approx(Color(float(want[0]), float(want[1]), float(want[2]))):
		fails.append("dusk tint %s" % dusk)
	if Lighting.ambient_color(1.0, night, false).v > dusk.v - 0.2:
		fails.append("night is not much darker than dusk")
	var late := Lighting.ambient_color(0.8, night, false)
	if late.v > dusk.v or late.v < Lighting.ambient_color(1.0, night, false).v:
		fails.append("the tint does not fall steadily towards night")
	BuildingKit.reset()
	return fails


## art_scale 2.0: the camera zoom (default and limits) is multiplied, and `--zoom` stays a multiplier.
static func check_art_scale() -> Array[String]:
	var fails: Array[String] = []
	var was: float = ArtScale._art
	ArtScale._art = 2.0
	if absf(ArtScale.zoom(1.0) - 2.0) > 0.001 or absf(ArtScale.zoom(2.6) - 5.2) > 0.001:
		fails.append("zoom not multiplied by art scale 2.0")
	if absf(ArtScale.draw_scale() - 0.5) > 0.001:
		fails.append("draw scale at art scale 2.0 is %f" % ArtScale.draw_scale())
	# A 2.0 sheet piece covers the same world area as a 1.0 one of half the pixels.
	var m1 := {"rect": [0, 0, 100, 50], "anchor": [50, 40]}
	var m2 := {"rect": [0, 0, 200, 100], "anchor": [100, 80], "scale": 2.0}
	if BuildingKit.dest_rect(m1, Vector2(10, 10)) != BuildingKit.dest_rect(m2, Vector2(10, 10)):
		fails.append("2.0 sheet piece covers another world area")
	ArtScale._art = was
	return fails


## Barns are one storey under a barn roof: farm walls (barn_ pieces) and farm roof (barn_roof_*) in all four
## views, nothing missing, no farmhouse thatch or whitewash, and one interior floor.
static func check_barns(seed_value: int) -> Array[String]:
	var fails: Array[String] = []
	var v = load(VARIETY)
	var n := 0
	use_v3()
	for b: Dictionary in v._drawn(v._town(seed_value)):
		if String(b.get("type", "")) != "barn":
			continue
		n += 1
		var tag: String = v._tag(b)
		var lk := BuildingKit.look(b)
		if int(lk["storeys"]) != 1:
			fails.append("%s: %d storeys" % [tag, int(lk["storeys"])])
		if String(lk["wall_set"]) != "farm" or String(lk["roof_set"]) != "farm" or not bool(lk["barn"]) or not bool(lk["barn_roof"]):
			fails.append("%s: not the barn walls and roof (%s)" % [tag, lk])
			continue
		var lay := Interiors.layout_of(b)
		if not lay.is_empty() and (lay["floors"] as Array).size() != 1:
			fails.append("%s: %d interior floors" % [tag, (lay["floors"] as Array).size()])
		for view: Dictionary in [{"mode": "full"}, {"mode": "full", "door_open": true}, {"mode": "inside"}, {"mode": "occluded"}]:
			var ps := BuildingKit.assemble(b, view)
			var miss := BuildingKit.missing(ps)
			if not miss.is_empty():
				fails.append("%s %s: missing %s" % [tag, view["mode"], miss])
			var roofs := 0
			for p in ps:
				var id := String(p["id"])
				var role := String(p["role"])
				if role == "roof":
					if id.begins_with("barn_roof_"):
						roofs += 1
					elif not id.begins_with("barn_") and not id.begins_with("chimney"):
						fails.append("%s: roof piece %s is not a barn roof" % [tag, id])
					if id.contains("thatch") or id.contains("dormer") or id.contains("hip_"):
						fails.append("%s: %s on a barn" % [tag, id])
				elif role == "wall" or role == "door":
					if String(p["sheet"]) != "walls_farm" or not (id.begins_with("barn_") or id.begins_with("wall_door") or id.begins_with("door")):
						fails.append("%s: wall piece %s/%s is not a barn piece" % [tag, p["sheet"], id])
					if float(p["z"]) > 1.0:
						fails.append("%s: wall piece %s on an upper storey (z %.1f)" % [tag, id, float(p["z"])])
			if roofs == 0 and String(view["mode"]) == "full":
				fails.append("%s: no barn_roof pieces" % tag)
	if n == 0:
		fails.append("no barns in seed %d" % seed_value)
	BuildingKit.reset()
	return fails
