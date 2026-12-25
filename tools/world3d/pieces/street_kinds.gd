extends SceneTree
## Which loose things do the settlements put outdoors, and has each its piece (stages/stage_2.md, S2-11)? Counts the props outside houses of the
## home city, the nearest other city, a town of each shape and all villages and places near the start.
##   godot --headless --path . --script res://tools/world3d/pieces/street_kinds.gd -- --seeds=7,9,12
## Ends in KINDS OK or KINDS FAIL.

const NEAR := 2600
const LIST := "res://data/world3d/things.json"

var town_kinds := {}  # kind -> how many
var place_kinds := {}  # kind -> {type of place -> how many}
var where := {}  # kind -> "seed cell" of the first


func _init() -> void:
	var seeds := PackedStringArray(["7", "9", "12"])
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seeds="):
			seeds = a.trim_prefix("--seeds=").split(",")
	for s in seeds:
		_count(int(s))
	quit(_report())


func _count(seed_value: int) -> void:
	var gen := WorldGenerator.new(seed_value, GameData.load_json("res://data/world_gen.json"))
	var area := Rect2i(-NEAR, -NEAR, NEAR * 2, NEAR * 2)
	_town(gen.town, seed_value)
	for plan: Dictionary in gen.sites.city_plans_in(area).slice(0, 1):
		_town(gen.sites.town_for(plan), seed_value)
	var shapes := {}
	for plan: Dictionary in gen.sites.town_plans_in(area):
		if not shapes.has(plan.get("shape", "")):
			shapes[plan.get("shape", "")] = true
			_town(gen.sites.town_for_plan(plan), seed_value)
	for p: Dictionary in gen.pois.pois_in_rect(Rect2i(-NEAR / 2, -NEAR / 2, NEAR, NEAR)):
		for pr: Dictionary in p.get("props", []):
			var kind := String(pr.kind)
			if not place_kinds.has(kind):
				place_kinds[kind] = {}
			var type := String(p.get("type", "?"))
			place_kinds[kind][type] = int(place_kinds[kind].get(type, 0)) + 1
			if not where.has(kind):
				where[kind] = "%d %s" % [seed_value, pr.cell]


func _town(town: SettlementTown, seed_value: int) -> void:
	for pr: Dictionary in town.props:
		if not town.building_at(pr.cell).is_empty() and not String(pr.kind).begins_with("sign"):
			continue
		var kind := String(pr.kind)
		town_kinds[kind] = int(town_kinds.get(kind, 0)) + 1
		if not where.has(kind):
			where[kind] = "%d %s size %s" % [seed_value, pr.cell, pr.get("size", "-")]
	town_kinds["(tied horse)"] = int(town_kinds.get("(tied horse)", 0)) + town.tied_horses.size()


func _report() -> int:
	var made: Dictionary = (JSON.parse_string(FileAccess.get_file_as_string(LIST)) as Dictionary).props
	var missing := 0
	var names := town_kinds.keys()
	names.sort_custom(func(a: String, b: String) -> bool: return town_kinds[a] > town_kinds[b])
	for k: String in names:
		var ok := made.has(k) or k.begins_with("(")
		missing += int(not ok)
		print("%s %-22s %5d  %s" % ["   " if ok else "NO ", k, town_kinds[k], where.get(k, "")])
	print("--- villages and places")
	for k: String in place_kinds:
		if not town_kinds.has(k):
			print("%s %-22s %s  %s" % ["   " if made.has(k) else "no ", k, place_kinds[k], where.get(k, "")])
		else:
			print("    %-22s %s" % [k, place_kinds[k]])
	print("KINDS OK" if missing == 0 else "KINDS FAIL: %d kinds of the towns have no piece" % missing)
	return int(missing > 0)
