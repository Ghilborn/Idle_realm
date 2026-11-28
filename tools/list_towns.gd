extends SceneTree
## Lists the planned towns of some world seeds with their shapes (towns v2). No layout, no road routing.
##   Godot --headless --path . --script res://tools/list_towns.gd -- --seeds=7,12,31 [--area=6000]
func _init() -> void:
	var seeds: PackedStringArray = ["7"]
	var area := 6000
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seeds="):
			seeds = a.trim_prefix("--seeds=").split(",", false)
		elif a.begins_with("--area="):
			area = int(a.trim_prefix("--area="))
	BuildingShape.set_layout_version(BuildingShape.CURRENT)
	for s in seeds:
		var t0 := Time.get_ticks_msec()
		var g := WorldGenerator.new(int(s), GameData.load_json("res://data/world_gen.json"))
		var plans := g.sites.town_plans_in(Rect2i(-area, -area, area * 2, area * 2))
		var counts := {}
		for p in plans:
			var sh := String(p.get("shape", "trader"))
			counts[sh] = int(counts.get(sh, 0)) + 1
			print("seed %s: %s %s at %s axis %s fwd %s side %s join %s" % [s, sh, p["name"], p["center"], p["axis"], p.get("fwd"), p.get("side"), p.get("join", "")])
		print("seed %s: %d towns %s (%d ms)" % [s, plans.size(), counts, Time.get_ticks_msec() - t0])
	quit()
