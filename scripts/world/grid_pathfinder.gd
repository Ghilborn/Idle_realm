class_name GridPathfinder
extends RefCounted
## A* pathfinding over the infinite world. Builds a temporary grid covering
## just the start, the goal and a margin around them.


const ROAD_COST := 0.45  # walking on a road or trail costs this much of an ordinary step
const WOODS_COST := 0.16  # extra cost per tree beside a cell (thick forest is slow going)
## A search grid bigger than this is refused (it would take a great deal of memory). The longest
## ordinary walk is a few hundred tiles a side.
const MAX_SEARCH_CELLS := 400000


## Returns the cells to walk through from `from` to `to`, excluding `from`.
## Returns an empty array if `to` is blocked or unreachable within the search area.
static func find_path(gen: WorldGenerator, from: Vector2i, to: Vector2i, margin: int = 10) -> Array[Vector2i]:
	var result: Array[Vector2i] = []
	if from == to or not gen.is_walkable(to):
		return result

	var min_c := Vector2i(mini(from.x, to.x), mini(from.y, to.y)) - Vector2i(margin, margin)
	var max_c := Vector2i(maxi(from.x, to.x), maxi(from.y, to.y)) + Vector2i(margin, margin)
	var region := Rect2i(min_c, max_c - min_c + Vector2i.ONE)
	if region.size.x * region.size.y > MAX_SEARCH_CELLS:
		return result  # (two far-apart places, or two spaces such as a dungeon and the surface: no walk between them)

	var astar := AStarGrid2D.new()
	astar.region = region
	astar.cell_size = Vector2.ONE
	astar.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	astar.default_compute_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	astar.default_estimate_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	astar.update()
	var rw := region.size.x
	var tiles := PackedByteArray()
	tiles.resize(rw * region.size.y)
	for y in range(region.position.y, region.end.y):
		for x in range(region.position.x, region.end.x):
			var cell := Vector2i(x, y)
			var t := gen.tile_at(cell)
			tiles[(y - region.position.y) * rw + (x - region.position.x)] = t
			if WorldGenerator.BLOCKING.has(t):
				astar.set_point_solid(cell, true)

	if astar.is_point_solid(from):
		return result  # standing on a blocked cell; shouldn't happen

	# Roads and trails are the easy way to go; thick woods and tall grass are slow going.
	for ry in region.size.y:
		for rx in rw:
			var t := tiles[ry * rw + rx]
			if WorldGenerator.BLOCKING.has(t):
				continue
			var scale := 1.0
			if t == WorldGenerator.Tile.ROAD or t == WorldGenerator.Tile.FLOOR:
				scale = ROAD_COST
			else:
				var trees := 0
				for dy in range(-1, 2):
					var yy := ry + dy
					if yy < 0 or yy >= region.size.y:
						continue
					for dx in range(-1, 2):
						var xx := rx + dx
						if xx >= 0 and xx < rw and tiles[yy * rw + xx] == WorldGenerator.Tile.TREE:
							trees += 1
				scale = 1.0 + WOODS_COST * trees + (0.15 if t == WorldGenerator.Tile.TALL_GRASS else 0.0)
			if scale != 1.0:
				astar.set_point_weight_scale(region.position + Vector2i(rx, ry), scale)

	var path := astar.get_id_path(from, to)
	for i in range(1, path.size()):
		result.append(path[i])
	return result


## A rough long-range route on a coarse grid (blocks of `block` cells, a block open if
## its middle cell is walkable), for getting around mountain ranges and lakes too big for
## a normal search. Returns a walkable cell about `ahead` tiles along that route, or
## (-99999, -99999) if there's no way within `margin_blocks` blocks of the trip.
static func coarse_waypoint(gen: WorldGenerator, from: Vector2i, to: Vector2i, ahead: float,
		block: int = 4, margin_blocks: int = 24) -> Vector2i:
	var none := Vector2i(-99999, -99999)
	var a := Vector2i(floori(float(from.x) / block), floori(float(from.y) / block))
	var b := Vector2i(floori(float(to.x) / block), floori(float(to.y) / block))
	var min_c := Vector2i(mini(a.x, b.x), mini(a.y, b.y)) - Vector2i(margin_blocks, margin_blocks)
	var max_c := Vector2i(maxi(a.x, b.x), maxi(a.y, b.y)) + Vector2i(margin_blocks, margin_blocks)
	var region := Rect2i(min_c, max_c - min_c + Vector2i.ONE)
	if region.get_area() > 60000:
		return none
	var astar := AStarGrid2D.new()
	astar.region = region
	astar.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	astar.default_compute_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	astar.default_estimate_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	astar.update()
	var half := block / 2
	for y in range(region.position.y, region.end.y):
		for x in range(region.position.x, region.end.x):
			if not gen.is_walkable(Vector2i(x * block + half, y * block + half)):
				astar.set_point_solid(Vector2i(x, y), true)
	astar.set_point_solid(a, false)
	astar.set_point_solid(b, false)
	var path := astar.get_id_path(a, b)
	if path.size() < 2:
		return none
	var steps := clampi(int(ahead / block), 1, path.size() - 1)
	var c: Vector2i = path[steps] * block + Vector2i(half, half)
	if steps == path.size() - 1:
		return to
	return c if gen.is_walkable(c) else none
