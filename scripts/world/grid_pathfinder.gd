class_name GridPathfinder
extends RefCounted
## A* pathfinding over the infinite world. Builds a temporary grid covering
## just the start, the goal and a margin around them.


## Returns the cells to walk through from `from` to `to`, excluding `from`.
## Returns an empty array if `to` is blocked or unreachable within the search area.
static func find_path(gen: WorldGenerator, from: Vector2i, to: Vector2i, margin: int = 10) -> Array[Vector2i]:
	var result: Array[Vector2i] = []
	if from == to or not gen.is_walkable(to):
		return result

	var min_c := Vector2i(mini(from.x, to.x), mini(from.y, to.y)) - Vector2i(margin, margin)
	var max_c := Vector2i(maxi(from.x, to.x), maxi(from.y, to.y)) + Vector2i(margin, margin)
	var region := Rect2i(min_c, max_c - min_c + Vector2i.ONE)

	var astar := AStarGrid2D.new()
	astar.region = region
	astar.cell_size = Vector2.ONE
	astar.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	astar.default_compute_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	astar.default_estimate_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	astar.update()
	for y in range(region.position.y, region.end.y):
		for x in range(region.position.x, region.end.x):
			var cell := Vector2i(x, y)
			if not gen.is_walkable(cell):
				astar.set_point_solid(cell, true)

	if astar.is_point_solid(from):
		return result  # standing on a blocked cell; shouldn't happen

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
	if region.get_area() > 40000:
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
