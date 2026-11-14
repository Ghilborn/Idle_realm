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
