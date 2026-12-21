extends SceneTree
## Kit v4 check (owner 2026-12-19: "make sure the L shape is built using the existing game building process"): runs the
## game's own BuildingKit.assemble on an L-shaped house and writes the pieces it lays out (sheet, id, u, v, z, order,
## part, role) to JSON, so tools/blender/kit4_game_house.py can draw them with the kit v4 sheets. Changes nothing.
##
##     Godot --headless --path . --script res://tools/kit4_game_l.gd -- --out=build/k4/game_L.json [--storeys=2]
##         [--shape=L|rect] [--sid=N: the building's id, which seeds the game's window and roof picks]
##
## The house: a back block 4 x 3 cells and a wing 2 x 2 in front of its low-x half (front = +x and +y, the faces the
## camera sees), so its inside corner at (2, 3) faces the camera; the door is on the block's +y face beside the wing.
## Its look is fixed to the common walls and roof with no add-ons, so only the kit's walls, posts and roof are drawn.


func _init() -> void:
	var out_path := "build/k4/game_L.json"
	var storeys := 2
	var shape := "L"
	var sid := 4242
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="):
			out_path = a.trim_prefix("--out=")
		elif a.begins_with("--storeys="):
			storeys = int(a.trim_prefix("--storeys="))
		elif a.begins_with("--sid="):
			sid = int(a.trim_prefix("--sid="))
		elif a.begins_with("--shape="):
			shape = a.trim_prefix("--shape=")
	BuildingShape.layout_version = 6
	BuildingKit.reset()
	var parts: Array = [Rect2i(0, 0, 4, 3), Rect2i(0, 3, 2, 2)] if shape == "L" else [Rect2i(0, 0, 4, 4)]
	var rect := Rect2i(0, 0, 4, 5) if shape == "L" else Rect2i(0, 0, 4, 4)
	var b := {"rect": rect, "parts": parts if parts.size() > 1 else [], "sid": sid, "vseed": 0, "type": "house",
		"district": "common", "stories": storeys, "door": Vector2i(3, 2), "door_front": Vector2i(3, 3), "door_side": "+y",
		"placeholder": true}
	var lk := BuildingKit.look(b)
	# a plain house: the common walls and roof, no add-ons (the look is cached, so assemble reads these)
	lk["vary"] = true
	lk["wall_set"] = "common"
	lk["roof_set"] = "common"
	lk["storeys"] = storeys
	for k in ["hip", "dormer", "chimney", "jetty", "balcony", "flower_box", "ivy", "vine", "porch", "shop", "bay", "boards",
			"lantern", "joists", "awning", "cart_door", "barn", "barn_roof"]:
		lk[k] = false
	lk["lean_to"] = ""
	lk["sign"] = "none"
	lk["dressing"] = []
	lk["mid2"] = 0.0
	lk["plain3"] = 0.0
	lk["chimney_var"] = 0
	lk["dice"] = 1
	lk["cart_pick"] = 0
	var pieces := BuildingKit.assemble(b, {"mode": "full"})
	var plan: Object = BuildingKit.steep_plan(b, lk, BuildingShape.parts_of(b))
	var rows: Array = []
	for p in pieces:
		rows.append({"sheet": p["sheet"], "id": p["id"], "u": p["u"], "v": p["v"], "z": p["z"], "order": p["order"],
			"part": p["part"], "role": p["role"]})
	var res := {"rect": [rect.position.x, rect.position.y, rect.size.x, rect.size.y],
		"parts": parts.map(func(r: Rect2i) -> Array: return [r.position.x, r.position.y, r.size.x, r.size.y]),
		"storeys": storeys, "roof_family": String(plan.family) if plan != null else "", "roof_sheet": String(plan.sheet) if plan != null else "",
		"step_px": float(BuildingKit.sheet_top(String(plan.sheet)).get("step_px", 0.0)) if plan != null else 0.0,
		"pieces": rows}
	var f := FileAccess.open(out_path, FileAccess.WRITE)
	f.store_string(JSON.stringify(res, "\t"))
	f.close()
	print("kit4_game_l: %d pieces, roof %s (family %s) -> %s" % [rows.size(), res["roof_sheet"], res["roof_family"], out_path])
	quit(0)
