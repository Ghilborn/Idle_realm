extends SceneTree
## Town ground (tier 3): the setts' edge along a trade road is smooth. (The grade, street-edge, castle-stone and
## kerb checks were removed 2026-12-11: the town now uses one paving stone.) Standalone:
##   Godot --headless --path . --script res://tests/test_town_ground.gd
## tests/run_tests.gd runs check_road_field() too.


func _init() -> void:
	var fails := check_road_field()
	for f in fails.slice(0, 30):
		print("  FAIL ", f)
	print("town ground: %s (%d failures)" % ["PASS" if fails.is_empty() else "FAIL", fails.size()])
	quit(0 if fails.is_empty() else 1)


## The setts' edge across a trade road's cells is smooth: a picture's field joins its neighbour's along their shared
## edge (same samples), and a staircase of cells comes out as one straight-ish curve, not steps.
static func check_road_field() -> Array[String]:
	var fails: Array[String] = []
	var gen := WorldCache.shared(7, GameData.load_json("res://data/world_gen.json"))
	TerrainArt.build_tile_set()
	var checked := 0
	for i in 4000:
		var c := Vector2i(300 + i % 60, 300 + i / 60 * 3)
		var a := TerrainArt.road_field(gen, c)
		var b := TerrainArt.road_field(gen, c + Vector2i(1, 0))
		if a <= 0 or b <= 0:
			continue
		checked += 1
		for k in 3:  # my +x column (samples 2, 5, 8) is my neighbour's -x column (0, 3, 6)
			if (a >> (5 * (k * 3 + 2))) & 31 != (b >> (5 * (k * 3))) & 31:
				fails.append("road field of %s and its +x neighbour differ on their shared edge" % c)
				return fails
	if checked == 0:
		fails.append("no neighbouring trade-road edge cells found")
	return fails
