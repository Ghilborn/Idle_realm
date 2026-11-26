extends SceneTree
## dev: godot --headless --path . --script res://tools/shape_count.gd -- [--seeds=7,1,42] : rect/L/T/U/other counts with the roof nudge on and off
const DIR_NAMES := ["N", "E", "S", "W"]
const OC := preload("res://tests/test_open_cities.gd")

func _count(sd: int) -> Dictionary:
	OC._cache = {}
	var lay: SettlementLayout = OC.layout(sd, "home")
	var out := {"rect": 0, "L": 0, "T": 0, "U": 0, "other": 0, "n": 0}
	for b: Dictionary in lay.buildings:
		if String(b["type"]) in ["plot_for_sale", "castle"] or bool(b.get("landmark", false)):
			continue
		out["n"] += 1
		var s := String(b.get("shape", "")) if BuildingShape.is_shaped(b) else "rect"
		out[s if out.has(s) else "other"] += 1
		if s == "rect" and OS.get_environment("WHY") != "":
			var al: Array = Settlement.type_info(String(b["type"])).get("shapes", [])
			var r := Rect2i(b["rect"])
			var fi := DIR_NAMES.find(String(b["facing"]))
			print("  rect ", b["type"], " ", r.size, " facing ", b["facing"], " allowed ", al, " local ", BuildingShape.local_size(r, maxi(0, fi)))
	return out

func _init() -> void:
	var seeds: Array = [7, 1, 42]
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seeds="):
			seeds = Array(a.substr(8).split(",")).map(func(x: String) -> int: return int(x))
	for chk in [true, false]:
		BuildingShape.roof_check = chk
		var tot := {"rect": 0, "L": 0, "T": 0, "U": 0, "other": 0, "n": 0}
		for sd in seeds:
			var t0 := Time.get_ticks_msec()
			var c := _count(sd)
			print("nudge ", chk, " seed ", sd, " ", c, " rect%% %.0f  (%d ms)" % [100.0 * c["rect"] / c["n"], Time.get_ticks_msec() - t0])
			for k in tot:
				tot[k] += c[k]
		print("nudge ", chk, " TOTAL ", tot, " rect%% %.1f" % (100.0 * tot["rect"] / tot["n"]))
	quit()
