extends SceneTree
## Kit v4 check: lays out every building of a city with the game's own BuildingKit (the shipped config, kit v4 on),
## counts the kit v4 styles and flat roofs, lists any missing piece in every view, and writes the full-view pieces
## of every building to JSON, so tools/blender/kit4_city_shot.py can draw a street of them. Changes nothing.
##
##     Godot --headless --path . --script res://tools/kit4_city.gd -- --seed=7 --out=build/k4/city7.json


func _init() -> void:
	var seed_value := 7
	var out_path := "build/k4/city.json"
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seed="):
			seed_value = int(a.trim_prefix("--seed="))
		elif a.begins_with("--out="):
			out_path = a.trim_prefix("--out=")
	BuildingKit.reset()
	var town: SettlementTown = WorldCache.shared(seed_value, GameData.load_json("res://data/world_gen.json")).town
	var styles := {}
	var flats := 0
	var missing := {}
	var rows: Array = []
	for b: Dictionary in town.buildings:
		if not bool(b.get("placeholder", false)) or bool(b.get("plot", false)):
			continue
		var lk := BuildingKit.look(b)
		var st := String(lk.get("k4", "kit3:" + String(lk["wall_set"])))
		styles[st] = int(styles.get(st, 0)) + 1
		if bool(lk.get("k4_flat", false)):
			flats += 1
		for view: Dictionary in [{"mode": "full"}, {"mode": "full", "door_open": true}, {"mode": "inside"}, {"mode": "occluded"}]:
			for m in BuildingKit.missing(BuildingKit.assemble(b, view)):
				missing[m] = int(missing.get(m, 0)) + 1
		var ps: Array = []
		for p in BuildingKit.assemble(b, {"mode": "full"}):
			var row := {"sheet": p["sheet"], "id": p["id"], "u": p["u"], "v": p["v"], "z": p["z"], "order": p["order"],
				"role": p["role"]}
			if p.has("foot"):
				row["foot"] = (p["foot"] as Array).map(func(f: Vector3) -> Array: return [f.x, f.y, f.z])
			ps.append(row)
		for p in BuildingKit.shadow_pieces(BuildingKit.assemble(b, {"mode": "full"})):
			if String(p["role"]) == "shadow_ground":
				ps.append({"sheet": p["sheet"], "id": p["id"], "u": p["u"], "v": p["v"], "z": p["z"], "order": -1.0,
					"role": "shadow_ground", "ground_z": p.get("ground_z", 0.0)})
			else:  # (a shadow on the building's own surfaces: the game draws it after every piece of its column)
				ps.append({"sheet": p["sheet"], "id": p["id"], "u": p["u"], "v": p["v"], "z": p["z"], "order": 1e12,
					"role": "shadow", "of": p["sheet"]})
		var r: Rect2i = b["rect"]
		rows.append({"sid": b.get("sid", 0), "type": b.get("type", ""), "district": b.get("district", ""),
			"rect": [r.position.x, r.position.y, r.size.x, r.size.y], "style": st, "flat": bool(lk.get("k4_flat", false)),
			"pieces": ps})
	print("styles ", styles)
	print("flat roofs ", flats)
	print("missing ", missing)
	var f := FileAccess.open(out_path, FileAccess.WRITE)
	f.store_string(JSON.stringify({"seed": seed_value, "buildings": rows}))
	f.close()
	print("saved ", out_path, " ", rows.size(), " buildings")
	quit()
