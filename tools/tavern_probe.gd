extends SceneTree
## Lists what the taverns of a world hold: python-free probe for the big-tavern work.
## Godot --headless --path . --script res://tools/tavern_probe.gd -- --seed=7
func _init() -> void:
	var seed_v := 7
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seed="):
			seed_v = int(a.get_slice("=", 1))
	var gen := WorldGenerator.new(seed_v, GameData.load_json("res://data/world_gen.json"))
	var towns: Array = [gen.town]
	for p in gen.pois.pois_in_rect(Rect2i(-3000, -3000, 6000, 6000)):
		var t: Variant = p.get("town", null)
		if t is SettlementTown and t != gen.town:
			towns.append(t)
	for t: SettlementTown in towns:
		for b: Dictionary in t.buildings:
			if String(b["type"]) != "tavern":
				continue
			var lay := Interiors.layout_of(b)
			var f0: Dictionary = lay["floors"][0] if not lay.is_empty() and not (lay["floors"] as Array).is_empty() else {}
			var counts := {}
			var tap := -1
			var tcells := 0
			for rm: Dictionary in f0.get("rooms", []):
				if String(rm["type"]) == "taproom":
					tap = int(rm["id"])
					tcells = (rm["cells"] as Array).size()
			counts["_taproom_cells"] = tcells
			for p: Dictionary in f0.get("furniture", []):
				if int(p["room"]) != tap:
					continue
				counts[p["tag"]] = int(counts.get(p["tag"], 0)) + 1
			print("%s %s rect=%s seats=%d problems=%s %s" % ["village" if t.is_village else "city/town", b.get("name", ""), b["rect"], (b.get("seats", []) as Array).size(), lay.get("problems", []), counts])
	quit()
