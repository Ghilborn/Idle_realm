extends SceneTree
func _init() -> void:
	BuildingShape.set_layout_version(9)
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--set="):
			for q in a.trim_prefix("--set=").split(","): 
				if false: pass
				elif q.begins_with("behind"): LightPlan.cfg()["behind"] = [float(q.get_slice(":", 1)), 2.5, float(q.get_slice(":", 1))]
				else: LightPlan.cfg()[q.get_slice(":", 0)] = float(q.get_slice(":", 1))
	for a in OS.get_cmdline_user_args():
		if not a.begins_with("--seeds="): continue
		for x in a.get_slice("=", 1).split(","):
			var l: SettlementLayout = WorldGenerator.new(int(x), GameData.load_json("res://data/world_gen.json")).town.settlement.layout
			var sum := 0.0
			for k in l.timings: sum += float(l.timings[k])
			var tt: Array = []
			for k in l.timings: tt.append([int(l.timings[k]), String(k)])
			tt.sort(); tt.reverse()
			print("TOP %s %s" % [x, tt.slice(0, 4)])

			print("L %s score %.3f lights %d (doors %d) lamps %d, wish %.0f ms settle %.0f ms of %.0f, problems %s" % [x, l.light_score, l.lights.size(), l.lights.filter(func(q: Dictionary) -> bool: return q.what in ["door", "gate"] and int(q.rank) == 2).size(), l.lamps.size(), l.timings.get("_wish_lights", 0), l.timings.get("_settle_lights", 0), sum, l.problems])
	quit()
