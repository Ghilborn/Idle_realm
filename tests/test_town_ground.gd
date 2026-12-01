extends SceneTree
## Town ground (tier 3): setts by district grade, ragged street edges, lanes in villages, trade-road cobble outside settlements,
## stone under the castle and the walls, and the kerb along main streets. Standalone:
##   Godot --headless --path . --script res://tests/test_town_ground.gd
## tests/run_tests.gd runs check_ground() too.


func _init() -> void:
	var fails := check_ground()
	for f in fails.slice(0, 30):
		print("  FAIL ", f)
	print("town ground: %s (%d failures)" % ["PASS" if fails.is_empty() else "FAIL", fails.size()])
	quit(0 if fails.is_empty() else 1)


static func _is_paving(at: Vector2i) -> bool:
	return TerrainArt.COBBLE.has(at) or TerrainArt.MARKET_COBBLE.has(at) or TerrainArt.ROUGH_COBBLE.has(at) or TerrainArt.PAVE_MASKS.has(at)


static func check_ground(gen: WorldGenerator = null) -> Array[String]:
	var fails: Array[String] = []
	if gen == null:
		gen = WorldCache.shared(7, GameData.load_json("res://data/world_gen.json"))
	TerrainArt.build_tile_set()  # (sets the rendered flag the ground rules read)
	var town: SettlementTown = gen.town
	var grades := {}
	var streets := 0
	var spurs := 0
	var masked := 0
	var stone := 0
	var b: Rect2i = town.bounds
	for y in range(b.position.y, b.end.y):
		for x in range(b.position.x, b.end.x):
			var c := Vector2i(x, y)
			var t := gen.tile_at(c)
			var at := TerrainArt.ground_tile(gen, c, t)
			if t == WorldGenerator.Tile.ROAD and town.street_class(c) != "alley" and town.street_class(c) != Settlement.STREET_NONE:
				streets += 1
				if TerrainArt.ROAD_DIRT.has(at):
					spurs += 1  # a one-wide spur, a dead end or a step edge: beaten earth (see street_paving)
				elif not _is_paving(at):
					fails.append("street cell %s has ground %s, not setts" % [c, at])
				if TerrainArt.PAVE_MASKS.has(at):
					masked += 1
				grades[TerrainArt.paving_grade(gen, c)] = true
			if (t == WorldGenerator.Tile.WALL or (t == WorldGenerator.Tile.BUILDING and town.district_type_at(c) == "castle")) and not TerrainArt.in_building(gen, c):
				if TerrainArt.DIRT.has(at) or TerrainArt.ROAD_DIRT.has(at):
					fails.append("castle or wall cell %s has bare earth %s, not stone" % [c, at])
				else:
					stone += 1
	# owner rule: a main street keeps the fine setts along its whole length (and a footpath through the bounds is no street)
	var main_cells := 0
	for kc2: Vector2i in town.street_kerbs:
		main_cells += 1
		if TerrainArt.paving_grade(gen, kc2) != 0:
			fails.append("kerbed main street cell %s has grade %d, not the fine setts" % [kc2, TerrainArt.paving_grade(gen, kc2)])
			break
	if main_cells == 0:
		fails.append("no kerbed main street cells")
	for y in range(b.position.y, b.end.y):
		for x in range(b.position.x, b.end.x):
			var pc := Vector2i(x, y)
			if gen.tile_at(pc) == WorldGenerator.Tile.ROAD and town.street_class(pc) == Settlement.STREET_NONE and gen.roads.kind_at(pc) > 0:
				if _is_paving(TerrainArt.ground_tile(gen, pc, WorldGenerator.Tile.ROAD)):
					fails.append("road through the bounds at %s (none of the town's streets) has setts" % pc)
					break
	if spurs * 12 > streets:
		fails.append("%d of %d street cells are spur dirt: too many" % [spurs, streets])
	if streets < 200:
		fails.append("only %d street cells seen" % streets)
	if masked < 20:
		fails.append("only %d street cells beside grass got the ragged edge tile" % masked)
	if grades.size() < 2:
		fails.append("the home city shows %d paving grades, expected the fine set and at least one more" % grades.size())
	if stone == 0:
		fails.append("no castle or wall cells seen")
	if town.street_kerbs.is_empty():
		fails.append("no kerb along the main streets")
	for kc: Vector2i in town.street_kerbs:
		if town.street_class(kc) != "main":
			fails.append("kerb on a cell that is not a main street: %s" % kc)
			break
	# a trade road cell outside every settlement: the road kit's cobble; a village street: a lane
	var seen_trade := false
	for i in 4000:
		var c := Vector2i(300 + i % 60, 300 + i / 60 * 3)
		if gen.tile_at(c) == WorldGenerator.Tile.ROAD and TerrainArt.town_at(gen, c) == null and gen.roads.kind_at(c) >= Roads.KIND_ROAD:
			seen_trade = true
			if not TerrainArt.TRADE_COBBLE.has(TerrainArt.ground_tile(gen, c, WorldGenerator.Tile.ROAD)):
				fails.append("trade road cell %s is not the road kit's cobble" % c)
				break
	if not seen_trade:
		print("  (no trade-road cell found in the scan window; skipped)")
	return fails
