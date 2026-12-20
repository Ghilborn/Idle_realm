extends SceneTree
## Which two-storey settlement buildings get a stair flight (and which kind: turning or straight), and which lose
## their upper floor for want of room for one. Home city, a few towns, extra cities and villages. Changes nothing.
##
##     Godot --headless --path . --script res://tools/stair_survey.gd -- --seeds=7,9 [--area=3000] [--per=3]

var tall := 0
var turned := 0
var straight := 0
var lost := {}
var corners := {}  # where the turning stairs stand  # "type (inner w x h)" -> count


func _survey(town: SettlementTown, label: String) -> void:
	for b: Dictionary in town.buildings:
		if not Interiors.handles(b):
			continue
		if maxi(int(b.get("stories", 1)), int(b.get("box_stories", 1))) < 2:
			continue
		tall += 1
		var fl := Interiors.flight_of(b)
		if fl.is_empty():
			var r: Rect2i = b["rect"]
			var k := "%s (%dx%d%s)" % [b.get("type", ""), r.size.x - 2, r.size.y - 2, ", shaped" if BuildingShape.is_shaped(b) else ""]
			lost[k] = int(lost.get(k, 0)) + 1
			var t := {"rect": r, "door": b["door"], "facing": String(Interiors.FACING.get(String(b.get("door_side", "+y")), "S")),
				"shape": b.get("shape", ""), "parts": b.get("parts", []), "notches": b.get("notches", [])}
			var lay := Interiors.layout_of(b)
			print("  LOST %s: a corner fits %s, door %s facing %s; layout problems %s dropped %s" % [k, InteriorLayout.turn_stair_fits(t),
				b["door"] - r.position, t["facing"], lay.get("problems", []), lay.get("dropped_rooms", [])])
		elif fl.has("turn"):
			turned += 1
			var corner := "back corner (N and W walls)" if String(fl["dir"]) + String(fl["turn"]) in ["NE", "WS"] else "one back wall"
			corners[corner] = int(corners.get(corner, 0)) + 1
			if bool(fl.get("side_landing", false)):
				var r2: Rect2i = b["rect"]
				print("SIDE %s (%dx%d%s)" % [b.get("type", ""), r2.size.x - 2, r2.size.y - 2, ", shaped" if BuildingShape.is_shaped(b) else ""])
		else:
			straight += 1
	print("surveyed ", label)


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
		_survey(g.town, "seed %s home city" % s)
		var r := Rect2i(-area, -area, area * 2, area * 2)
		var n := 0
		for tp in g.sites.town_plans_in(r):
			if n >= per:
				break
			_survey(g.pois.town_poi(tp)["town"], "seed %s town %s" % [s, tp["name"]])
			n += 1
		n = 0
		for cp in g.sites.city_plans_in(r):
			if n >= per:
				break
			_survey(g.pois.city_poi(cp)["town"], "seed %s city %s" % [s, cp["name"]])
			n += 1
		n = 0
		for p in g.pois.pois_in_rect(r):
			if n >= per or String(p["type"]) != "village":
				continue
			var vt := SettlementTown.village(g, p["center"], p["id"], String(p["name"]), String(p.get("village_kind", "")))
			if vt.buildings.is_empty():
				continue
			_survey(vt, "seed %s village %s" % [s, p["name"]])
			n += 1
	print("TWO-STOREY %d: turning stair %d, straight %d, no stair (one floor) %d" % [tall, turned, straight, tall - turned - straight])
	print("CORNERS ", corners)
	var keys := lost.keys()
	keys.sort()
	for k in keys:
		print("  NO STAIR ", k, ": ", lost[k])
	quit()
