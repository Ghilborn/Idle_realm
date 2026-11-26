extends SceneTree
## dev: godot --headless --script res://tools/roof_one.gd -- --parts=85,78,9,4;87,75,7,3 [--door=+y] [--type=villa] [--seed=n] [--family=A]
const RP := preload("res://scripts/world/roof_plan.gd")
const RC := preload("res://tests/roof_cover.gd")

func _init() -> void:
	var parts: Array[Rect2i] = []
	var door := "+y"
	var type := "villa"
	var sd := 5
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--parts="):
			for s in a.substr(8).split(";"):
				var f := s.split(",")
				parts.append(Rect2i(int(f[0]), int(f[1]), int(f[2]), int(f[3])))
		if a.begins_with("--door="):
			door = a.substr(7)
		if a.begins_with("--type="):
			type = a.substr(7)
		if a.begins_with("--seed="):
			sd = int(a.substr(7))
	var cfg: Dictionary = (GameData.load_json("res://data/building_kit.json") as Dictionary).get("roofs", {})
	if OS.get_cmdline_user_args().has("--hips"):
		cfg["hips"] = true
	var plan: RefCounted = RP.make(parts, type, sd, door, cfg)
	print("sheet ", plan.sheet, " fam ", plan.family, " supported ", plan.supported, " problems ", plan.problems, " dom ", plan.dominant, " check ", plan.check())
	for k in plan.prims.size():
		var pr: Dictionary = plan.prims[k]
		print(" prim ", k, " own ", pr["own"], " dom ", pr["dom"], " axis ", pr["axis"], " hmax ", pr["hmax"], " hip ", pr["hip_lo"], pr["hip_hi"])
	print("classes ", plan.class_map)
	for pc in plan.pieces:
		print("  ", pc["id"], " cell ", pc["cell"], " u ", pc["u"], " v ", pc["v"], " m ", pc["m"])
	var r := RC.analyze(plan, true, true)
	print("poke_by ", r["poke_by"])
	print("holes ", r["holes"], " pokes ", r["pokes"], " pts ", r.get("hole_pts"))
	(r["image"] as Image).save_png("A:/IdleRealm/build/mockups/roofs/work4/one.png")
	quit()
