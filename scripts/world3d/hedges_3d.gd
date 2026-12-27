class_name Hedges3D
## Hedges laid along rows of cells (tools/world3d/pieces/hedges_town.py): one piece for each cell, every row with a round end, corners where two meet.
## Nobody plans a T or a crossing: there is no piece for one. The game draws them where things.json says "town_hedges".

const STRAIGHT := ["tr_bush_hedge", "tr_bush_hedge_b"]
const CORNER := "tr_bush_hedge_corner"
const END := "tr_bush_hedge_end"
## Which piece stands where, by the neighbours that are hedge too (1 west, 2 south, 4 east, 8 north): [corner or end, turn in degrees].
const BENT := {3: [CORNER, 0.0], 6: [CORNER, 90.0], 12: [CORNER, 180.0], 9: [CORNER, 270.0], 1: [END, 0.0], 2: [END, 90.0], 4: [END, 180.0], 8: [END, 270.0]}
const OPEN: Array[int] = [WorldGenerator.Tile.GRASS, WorldGenerator.Tile.TALL_GRASS, WorldGenerator.Tile.SAND]  # what a hedge can grow on
const ROUND: Array[Vector2i] = [Vector2i.LEFT, Vector2i.DOWN, Vector2i.RIGHT, Vector2i.UP]


## {cell: [piece, turn in degrees]}
static func plan(cells: Dictionary) -> Dictionary:
	var out := {}
	for c: Vector2i in cells:
		var beside := 0
		for i in 4:
			beside |= int(cells.has(c + ROUND[i])) << i
		if BENT.has(beside):
			out[c] = BENT[beside]
		else:
			out[c] = [STRAIGHT[(c.x + c.y) & 1], (90.0 if beside & 10 and not beside & 5 else 0.0) + 180.0 * ((c.x + c.y) >> 1 & 1)]
	return out


## The hedge round a town whose plan asks for one (SettlementLayout.fence), as plan() lays it, in cells of the world: {} for a town with a fence
## or nothing. It leaves out streets, roads, the cells before doors and whatever stands there already (a tree, water, rock); a cell left alone
## between two gaps gets nothing.
static func of_town(gen: WorldGenerator, town: SettlementTown) -> Dictionary:
	if town == null or town.layout == null or String(town.layout.fence.get("style", "")) != "hedge":
		return {}
	var doors := {}
	for b: Dictionary in town.layout.buildings:
		doors[town.layout.door_front(b) + town.origin] = true
	var cells := {}
	for c: Vector2i in town.layout.fence.cells:
		var at := c + town.origin
		if not doors.has(at) and not town.is_street(at) and not gen.roads.is_road(at) and gen.tile_at(at) in OPEN:
			cells[at] = true
	for at: Vector2i in cells.keys():
		if not ROUND.any(func(w: Vector2i) -> bool: return cells.has(at + w)):
			cells.erase(at)
	return plan(cells)
