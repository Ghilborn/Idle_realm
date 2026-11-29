extends SceneTree
## Home-city exits: for each seed, the trade roads out of the home city, the first town on each, and whether the owner rule
## (a lakefront and a mining town as first stops) holds; "stamped" = no shore or foot to be had, so the site got a pond or rock face.
##   Godot --headless --path . --script res://tools/home_links.gd -- --seeds=1,2,3
func _init() -> void:
	var seeds: PackedStringArray = ["7"]
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seeds="):
			seeds = a.trim_prefix("--seeds=").split(",", false)
	BuildingShape.set_layout_version(BuildingShape.CURRENT)
	var total := {"lake": 0, "mine": 0, "stamped": 0, "seeds": 0, "bad": 0}
	for s in seeds:
		var t0 := Time.get_ticks_msec()
		var g := WorldGenerator.new(int(s), GameData.load_json("res://data/world_gen.json"))
		var home := g.sites.home_node()
		var line := ""
		var lake := false
		var mine := false
		var stamped := false
		var n := 0
		for hp in g.sites.highway_partners(home):
			n += 1
			var other: Dictionary = hp["other"]
			var plans := g.sites.pair_towns(home, other)
			plans.sort_custom(func(p: Dictionary, q: Dictionary) -> bool: return Vector2((p["center"] as Vector2i)).length() < Vector2((q["center"] as Vector2i)).length())
			var parts: Array[String] = []
			for p in plans:
				parts.append("%s@%d%s" % [p["shape"], int(Vector2((p["center"] as Vector2i)).length()), "*" if bool(p.get("stamp", false)) else ""])
			if not plans.is_empty():
				var first: Dictionary = plans[0]
				lake = lake or first["shape"] == "lakefront"
				mine = mine or first["shape"] == "mining"
				stamped = stamped or bool(first.get("stamp", false))
			line += "  to %s (%d): %s\n" % [other["name"], int(Vector2((other["center"] as Vector2i)).length()), parts]
		total["seeds"] += 1
		total["lake"] += 1 if lake else 0
		total["mine"] += 1 if mine else 0
		total["stamped"] += 1 if stamped else 0
		total["bad"] += 0 if (lake and mine) else 1
		print("SEED %s: %d home roads, lakefront %s mining %s stamped %s (%d ms)\n%s" % [s, n, lake, mine, stamped, Time.get_ticks_msec() - t0, line])
	print("TOTAL ", total)
	quit()
