extends SceneTree
## Clear gap between buildings (layout version 3), standalone:
##   Godot --headless --path . --script res://tests/test_building_gap.gd [-- --verbose]
## tests/run_tests.gd runs the same static checks (each returns a list of failures).

const SEEDS: Array[int] = [7, 12, 31]
## Layout hashes of the seed-7 city and village at layout version 2 (before the gap rule existed).
const GOLDEN_V2_CITY_7 := 4057426531
const GOLDEN_V2_VILLAGE_7 := 1962398139
const K := SettlementLayout.Kind


func _init() -> void:
	var fails: Array[String] = []
	var t0 := Time.get_ticks_msec()
	if OS.get_cmdline_user_args().has("--verbose"):
		for v in [2, 3]:
			BuildingShape.set_layout_version(v)
			var c := _layout(7, "city")
			var vi := _layout(7, "village")
			print("v%d hash city %d village %d; buildings city %d village %d" % [v, c.layout_hash(), vi.layout_hash(), c.buildings.size(), vi.buildings.size()])
		BuildingShape.set_layout_version(BuildingShape.CURRENT)
	fails.append_array(check_gap())
	fails.append_array(check_gap_cells())
	fails.append_array(check_old_versions())
	for f in fails.slice(0, 40):
		print("  FAIL ", f)
	print("building gap: %s (%d failures, %d ms)" % ["PASS" if fails.is_empty() else "FAIL", fails.size(), Time.get_ticks_msec() - t0])
	quit(0 if fails.is_empty() else 1)


static func _layout(seed_value: int, tier: String) -> SettlementLayout:
	var data := GameData.load_json("res://data/settlements.json")
	var site := SettlementSite.synthetic("plain", SettlementLayout.site_size_for(tier, data), seed_value)
	return SettlementLayout.generate(seed_value, tier, site, data)


static func _walkable(k: int) -> bool:
	return k != K.BUILDING and k != K.WALL and k != K.TOWER and k != K.WATER and k != K.ROCK


## Cells of different buildings are at least 2 apart (Chebyshev), and no building cell is within 1
## of a wall, tower or gate; every door still reaches a gate.
static func check_gap() -> Array[String]:
	var fails: Array[String] = []
	var was := BuildingShape.layout_version
	BuildingShape.set_layout_version(BuildingShape.CURRENT)
	for seed_value in SEEDS:
		for tier in ["city", "village"]:
			var lay := _layout(seed_value, tier)
			var tag := "%s seed %d" % [tier, seed_value]
			if lay.building_gap < 1:
				fails.append("%s: no building gap at layout version %d" % [tag, BuildingShape.layout_version])
			for p in lay.problems:
				fails.append("%s: %s" % [tag, p])
			var bad := 0
			var walls := 0
			for b in lay.buildings:
				var id1 := int(b.id) + 1
				var g := Rect2i(b.rect).grow(1)
				for y in range(g.position.y, g.end.y):
					for x in range(g.position.x, g.end.x):
						var q := Vector2i(x, y)
						if not lay.has(q):
							continue
						var qi := lay.idx(q)
						var o := lay.occupant[qi]
						if lay.kind[qi] == K.BUILDING and o != 0 and o != id1:
							bad += 1
						elif lay.kind[qi] in [K.WALL, K.TOWER, K.GATE, K.WATER_GATE]:
							walls += 1
			if bad > 0:
				fails.append("%s: %d building cells within 1 cell of another building" % [tag, bad])
			if walls > 0:
				fails.append("%s: %d wall cells within 1 cell of a building" % [tag, walls])
	BuildingShape.set_layout_version(was)
	return fails


## The cells around buildings are open ground, reachable from the gates (no sealed pockets).
static func check_gap_cells() -> Array[String]:
	var fails: Array[String] = []
	var was := BuildingShape.layout_version
	BuildingShape.set_layout_version(BuildingShape.CURRENT)
	for seed_value in SEEDS:
		var lay := _layout(seed_value, "city")
		var reach := lay.flood(lay.gate_cells(), false, true)
		var gaps := 0
		var sealed := 0
		for b in lay.buildings:
			var r: Rect2i = b.rect
			var g := r.grow(1)
			for y in range(g.position.y, g.end.y):
				for x in range(g.position.x, g.end.x):
					var q := Vector2i(x, y)
					if not lay.has(q) or r.has_point(q):
						continue
					var qi := lay.idx(q)
					if not _walkable(lay.kind[qi]):
						continue
					gaps += 1
					if reach[qi] == 0 and lay.inside[qi] == 1 and lay.kind[qi] in [K.YARD, K.MUD, K.PORCH]:
						sealed += 1
		if gaps == 0:
			fails.append("city seed %d: no gap cells found" % seed_value)
		if sealed > 0:
			fails.append("city seed %d: %d cells beside buildings inside the wall are sealed off from the gates" % [seed_value, sealed])
	BuildingShape.set_layout_version(was)
	return fails


## Layout versions 1 and 2 keep their layouts: no gap rule, the recorded v2 hashes (v1: building shape test).
static func check_old_versions() -> Array[String]:
	var fails: Array[String] = []
	var was := BuildingShape.layout_version
	for v in [1, 2]:
		BuildingShape.set_layout_version(v)
		var city := _layout(7, "city")
		var village := _layout(7, "village")
		if city.building_gap != 0 or village.building_gap != 0:
			fails.append("layout version %d has a building gap" % v)
		if v == 2:
			if city.layout_hash() != GOLDEN_V2_CITY_7:
				fails.append("seed-7 city at version 2: hash %d, was %d" % [city.layout_hash(), GOLDEN_V2_CITY_7])
			if village.layout_hash() != GOLDEN_V2_VILLAGE_7:
				fails.append("seed-7 village at version 2: hash %d, was %d" % [village.layout_hash(), GOLDEN_V2_VILLAGE_7])
	BuildingShape.set_layout_version(was)
	return fails
