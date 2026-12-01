extends SceneTree
## Every cell of a building's footprint (outer wall line and the cells under the walls included) has floor ground:
## never grass, dirt or paving. Standalone:
##   Godot --headless --path . --script res://tests/test_building_floor.gd
## tests/run_tests.gd runs check_floor() too.


func _init() -> void:
	var fails := check_floor()
	for f in fails.slice(0, 30):
		print("  FAIL ", f)
	print("building floor: %s (%d failures)" % ["PASS" if fails.is_empty() else "FAIL", fails.size()])
	quit(0 if fails.is_empty() else 1)


static func check_floor(gen: WorldGenerator = null) -> Array[String]:
	var fails: Array[String] = []
	if gen == null:
		gen = WorldCache.shared(7, GameData.load_json("res://data/world_gen.json"))
	TerrainArt.build_tile_set()  # (sets the rendered flag the ground rules read)
	var seen := 0
	for b: Dictionary in gen.town.buildings:
		if bool(b.get("plot", false)):
			continue
		for c: Vector2i in BuildingShape.cells(BuildingShape.parts_of(b)):
			seen += 1
			var at := TerrainArt.ground_tile(gen, c, gen.tile_at(c))
			if not TerrainArt.FLOOR.has(at):
				fails.append("building %s cell %s has ground %s, not floor" % [b.get("id", "?"), c, at])
				if fails.size() > 40:
					return fails
	# outside the outer wall line (front, back and both sides, two cells deep) the ground is never the floor
	var all := {}
	for b: Dictionary in gen.town.buildings:
		if not bool(b.get("plot", false)):
			for c: Vector2i in BuildingShape.cells(BuildingShape.parts_of(b)):
				all[c] = true
	var outside := 0
	var types := {}
	for b: Dictionary in gen.town.buildings:
		if bool(b.get("plot", false)):
			continue
		types[String(b.get("type", ""))] = true
		for c: Vector2i in BuildingShape.cells(BuildingShape.parts_of(b)):
			for dy in range(-2, 3):
				for dx in range(-2, 3):
					var o := c + Vector2i(dx, dy)
					if all.has(o) or gen.tile_at(o) == WorldGenerator.Tile.FLOOR:
						continue  # (another building, or a quay / porch / bridge, which has its own planks)
					outside += 1
					if TerrainArt.FLOOR.has(TerrainArt.ground_tile(gen, o, gen.tile_at(o))):
						fails.append("cell %s outside building %s has floor ground" % [o, b.get("id", "?")])
						if fails.size() > 40:
							return fails
	if outside == 0 or types.size() < 3:
		fails.append("outside check saw %d cells, %d building types" % [outside, types.size()])
	if seen == 0:
		fails.append("no building cells found")
	return fails
