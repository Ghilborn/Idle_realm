extends SceneTree
## Roof cover detector over the home city (tests/roof_cover.gd): godot --headless --path . --script res://tools/roof_cover.gd -- --seed=7 [--full] [--pokes] [--dump=n]
const OC := preload("res://tests/test_open_cities.gd")
const RP := preload("res://scripts/world/roof_plan.gd")
const RC := preload("res://tests/roof_cover.gd")

func _init() -> void:
	var seeds: Array[int] = [7, 1, 42]
	var pokes := false
	var dump := -1
	var every := 1
	var variants := 1
	var types: Array = []
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seed="):
			seeds = [int(a.substr(7))]
		if a == "--pokes":
			pokes = true
		if a.begins_with("--dump="):
			dump = int(a.substr(7))
		if a.begins_with("--variants="):
			variants = int(a.substr(11))
		if a.begins_with("--types="):
			types = a.substr(8).split(",")
		if a.begins_with("--every="):
			every = int(a.substr(8))
	var cfg: Dictionary = (GameData.load_json("res://data/building_kit.json") as Dictionary).get("roofs", {})
	var n := 0
	var bad := 0
	var bad_pokes := 0
	var idx := 0
	var long_a := 0
	var dormered := 0
	for sd in seeds:
		var lay: SettlementLayout = OC.layout(sd, "home")
		for b: Dictionary in lay.buildings:
			if String(b["type"]) == "plot_for_sale" or (cfg.get("skip_types", []) as Array).has(String(b["type"])):
				continue
			idx += 1
			if idx % every != 0:
				continue
			if not types.is_empty() and not types.has(String(b["type"])):
				continue
			for k in variants:
				var rs: int = hash([sd, b["id"]]) if k == 0 else hash([sd, b["id"], k])
				var plan: RefCounted = RP.make(BuildingShape.parts_of(b), String(b["type"]), rs, String(b.get("door_side", "+y")), cfg)
				if not plan.supported:
					continue
				n += 1
				if (plan.family == "A" or plan.family == "D") and plan.ridge_length(plan.dominant) >= 5:
					long_a += 1
					dormered += 1 if plan.dormers > 0 else 0
				var r := RC.analyze(plan, pokes, dump == idx)
				if int(r["holes"]) > 8 or int(r["pokes"]) > RC.POKE_LIMIT:
					bad += 1 if int(r["holes"]) > 8 else 0
					bad_pokes += 1 if int(r["pokes"]) > RC.POKE_LIMIT else 0
					print("seed %d #%d v%d %s %s fam %s sheet %s holes %d pokes %d %s" % [sd, idx, k, b["type"], BuildingShape.parts_of(b), plan.family, plan.sheet, r["holes"], r["pokes"], r.get("poke_by", {})])
				if dump == idx and k == 0 and r.has("image"):
					(r["image"] as Image).save_png("A:/IdleRealm/build/mockups/roofs/work3/cover_%d.png" % idx)
	print("buildings %d with holes %d with pokes %d; family A/D with ridge >= 5: %d, with dormers: %d" % [n, bad, bad_pokes, long_a, dormered])
	quit()
