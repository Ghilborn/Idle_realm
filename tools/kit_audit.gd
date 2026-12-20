extends SceneTree
## Which pieces the game still draws from the old building kit (kit v3 and older sheets in assets/rendered/buildings/)
## rather than kit v4 (assets/rendered/kit4/): every building of the home city, a few towns, extra cities and villages,
## in every view. Groups the old pieces by sheet and piece family, with the building types that use them. Changes
## nothing.
##
##     Godot --headless --path . --script res://tools/kit_audit.gd -- --seeds=7,9 [--area=3000] [--per=3]

var fam := {}       # "sheet / family" -> {count, types}
var styles := {}    # style -> buildings
var nonk4 := {}     # "type (district)" -> count, buildings drawn wholly in the old kit


func _family(id: String) -> String:
	var parts := id.split("_")
	var out: Array[String] = []
	for p in parts:
		if p in ["L", "R", "N", "E", "S", "W", "x", "y"] or p.is_valid_int():
			continue
		out.append(p)
	return "_".join(out)


func _audit(town: SettlementTown, label: String) -> void:
	for b: Dictionary in town.buildings:
		if not bool(b.get("placeholder", false)) or bool(b.get("plot", false)):
			continue
		var lk := BuildingKit.look(b)
		var st := String(lk.get("k4", "kit3:" + String(lk.get("wall_set", "?"))))
		styles[st] = int(styles.get(st, 0)) + 1
		var t := "%s (%s)" % [b.get("type", ""), b.get("district", "")]
		if not lk.has("k4"):
			nonk4[t] = int(nonk4.get(t, 0)) + 1
		var seen := {}
		for view: Dictionary in [{"mode": "full"}, {"mode": "full", "door_open": true}, {"mode": "inside"}, {"mode": "occluded"}]:
			var ps := BuildingKit.assemble(b, view)
			for p in ps + BuildingKit.shadow_pieces(ps) + BuildingKit.glow_pieces(ps):
				var sh := String(p["sheet"])
				if sh.begins_with(BuildingKit.K4):
					continue
				var key := "%s / %s" % [sh, _family(String(p["id"]))]
				if seen.has(key):
					continue
				seen[key] = true
				var e: Dictionary = fam.get_or_add(key, {"count": 0, "types": {}, "k4": 0})
				e["count"] = int(e["count"]) + 1
				(e["types"] as Dictionary)[String(b.get("type", ""))] = true
				if lk.has("k4"):
					e["k4"] = int(e["k4"]) + 1
	print("audited ", label, " ", town.buildings.size(), " buildings")


func _init() -> void:
	var seeds: PackedStringArray = ["7"]
	var area := 3000
	var per := 3
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seeds="):
			seeds = a.trim_prefix("--seeds=").split(",", false)
		elif a.begins_with("--area="):
			area = int(a.trim_prefix("--area="))
		elif a.begins_with("--per="):
			per = int(a.trim_prefix("--per="))
	BuildingShape.set_layout_version(BuildingShape.CURRENT)
	var cfg := GameData.load_json("res://data/world_gen.json")
	for s in seeds:
		var g := WorldGenerator.new(int(s), cfg)
		_audit(g.town, "seed %s home city" % s)
		var r := Rect2i(-area, -area, area * 2, area * 2)
		var n := 0
		for tp in g.sites.town_plans_in(r):
			if n >= per:
				break
			_audit(g.pois.town_poi(tp)["town"], "seed %s town %s" % [s, tp["name"]])
			n += 1
		n = 0
		for cp in g.sites.city_plans_in(r):
			if n >= per:
				break
			_audit(g.pois.city_poi(cp)["town"], "seed %s city %s" % [s, cp["name"]])
			n += 1
		n = 0
		for p in g.pois.pois_in_rect(r):
			if n >= per or String(p["type"]) != "village":
				continue
			var vt := SettlementTown.village(g, p["center"], p["id"], String(p["name"]), String(p.get("village_kind", "")))
			if vt.buildings.is_empty():
				continue
			_audit(vt, "seed %s village %s" % [s, p["name"]])
			n += 1
	print("STYLES ", styles)
	print("WHOLLY OLD KIT (type, district: buildings):")
	for k in nonk4:
		print("  ", k, ": ", nonk4[k])
	print("OLD-KIT PIECES (sheet / family: buildings using it, of them in kit v4 style; types):")
	var keys := fam.keys()
	keys.sort()
	for k in keys:
		var e: Dictionary = fam[k]
		print("  %s: %d (%d k4) %s" % [k, e["count"], e["k4"], ", ".join(PackedStringArray((e["types"] as Dictionary).keys()))])
	quit()
