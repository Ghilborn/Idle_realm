class_name GridPathfinder
extends RefCounted
## A* pathfinding over the infinite world. Builds a temporary grid covering
## just the start, the goal and a margin around them.
##
## Height levels (roadmap 14.2): AStarGrid2D only knows solid cells, not closed edges, so a
## search region that touches raised ground (WorldGenerator.has_relief_in) runs a small A* of
## our own (_edge_search) that asks the movement rule (Heights.edge_open) for every step:
## cliffs are gone round, ramps and stairs climbed. Flat regions (the whole world without a
## height provider) keep the AStarGrid2D search exactly as before, so they cost nothing more.


const ROAD_COST := 0.45  # walking on a road or trail costs this much of an ordinary step
const WOODS_COST := 0.16  # extra cost per tree beside a cell (thick forest is slow going)
## A search grid bigger than this is refused (it would take a great deal of memory). The longest
## ordinary walk is a few hundred tiles a side.
const MAX_SEARCH_CELLS := 400000
## Tests: run the edge-aware search even on flat ground (to compare it with AStarGrid2D).
static var force_edge_search := false


## Returns the cells to walk through from `from` to `to`, excluding `from`.
## Returns an empty array if `to` is blocked or unreachable within the search area.
static func find_path(gen: WorldGenerator, from: Vector2i, to: Vector2i, margin: int = 10) -> Array[Vector2i]:
	if not profile:
		return _find_path(gen, from, to, margin)
	var t0 := Time.get_ticks_usec()
	var out := _find_path(gen, from, to, margin)
	var us := Time.get_ticks_usec() - t0
	prof_calls += 1
	prof_usec += us
	prof_samples.append(us)
	return out


## Dev profiling (tools/prof_nav.gd): find_path calls and the microseconds each took.
static var profile := false
static var prof_calls := 0
static var prof_usec := 0
static var prof_samples := PackedInt64Array()
static var prof_edge := 0  # calls that ran the edge-aware search
static var prof_cells := 0  # search region cells, summed
static var prof_build_usec := 0  # time spent reading the region (and, for flat ground, filling the AStarGrid2D)


static func _find_path(gen: WorldGenerator, from: Vector2i, to: Vector2i, margin: int) -> Array[Vector2i]:
	var result: Array[Vector2i] = []
	if from == to or not gen.is_walkable(to):
		return result
	if gen.interiors.locked_goal(from, to):
		return result  # inside a building locked for the night (Interiors)

	var region := search_region(from, to, margin)
	if region.size.x * region.size.y > MAX_SEARCH_CELLS:
		return result  # (two far-apart places, or two spaces such as a dungeon and the surface: no walk between them)
	if profile:
		prof_cells += region.get_area()
	if NavGrid.enabled and cacheable(region):
		return _cached_search(gen, from, to, region)
	if force_edge_search or gen.has_relief_in(region):
		if profile:
			prof_edge += 1
		return _edge_search(gen, from, to, region)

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


## The cells find_path searches: the box round `from` and `to`, `margin` cells bigger each way.
static func search_region(from: Vector2i, to: Vector2i, margin: int) -> Rect2i:
	var min_c := Vector2i(mini(from.x, to.x), mini(from.y, to.y)) - Vector2i(margin, margin)
	var max_c := Vector2i(maxi(from.x, to.x), maxi(from.y, to.y)) + Vector2i(margin, margin)
	return Rect2i(min_c, max_c - min_c + Vector2i.ONE)


## True when find_path reads `region` from NavGrid: not too big, and on the surface (dungeon and
## upstairs space are read directly).
static func cacheable(region: Rect2i) -> bool:
	return region.get_area() <= MAX_SEARCH_CELLS and not Dungeons.is_dungeon(Vector2i(region.end.x, region.position.y)) 			and not Upstairs.is_upstairs(region.position)


## find_path's search over a region assembled from NavGrid's cached chunks (roadmap 14.5): the
## same arrays the old per-cell reading built, so the same two searches give the same paths.
static func _cached_search(gen: WorldGenerator, from: Vector2i, to: Vector2i, region: Rect2i) -> Array[Vector2i]:
	var result: Array[Vector2i] = []
	var tb := Time.get_ticks_usec()
	var edge := force_edge_search or gen.has_relief_in(region)
	var walls := edge and gen.interiors.has_edges_in(region)
	var arr := NavGrid.of(gen).region_arrays(gen, region, edge, walls)
	var scales: PackedFloat32Array = arr[0]
	var rw := region.size.x
	var rh := region.size.y
	if edge:
		if profile:
			prof_edge += 1
			prof_build_usec += Time.get_ticks_usec() - tb
		var epath := _search(rw, rh, scales, arr[1], from - region.position, to - region.position, false, arr[2])
		for i in range(1, epath.size()):
			result.append(region.position + epath[i])
		return result
	if scales[(from.y - region.position.y) * rw + (from.x - region.position.x)] <= 0.0:
		return result  # standing on a blocked cell; shouldn't happen
	var astar := AStarGrid2D.new()
	astar.region = region
	astar.cell_size = Vector2.ONE
	astar.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	astar.default_compute_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	astar.default_estimate_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	astar.update()
	var i := 0
	for ry in rh:
		for rx in rw:
			var sc := scales[i]
			if sc <= 0.0:
				astar.set_point_solid(region.position + Vector2i(rx, ry), true)
			elif sc != 1.0:
				astar.set_point_weight_scale(region.position + Vector2i(rx, ry), sc)
			i += 1
	if profile:
		prof_build_usec += Time.get_ticks_usec() - tb
	var path := astar.get_id_path(from, to)
	for j in range(1, path.size()):
		result.append(path[j])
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
	var half := block / 2
	if force_edge_search or gen.has_relief_in(Rect2i(region.position * block, region.size * block)):
		var cpath := _coarse_edge_search(gen, region, a, b, block)
		if cpath.size() < 2:
			return none
		var cs := clampi(int(ahead / block), 1, cpath.size() - 1)
		if cs == cpath.size() - 1:
			return to
		var cc: Vector2i = cpath[cs] * block + Vector2i(half, half)
		return cc if gen.is_walkable(cc) else none
	var astar := AStarGrid2D.new()
	astar.region = region
	astar.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	astar.default_compute_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	astar.default_estimate_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	astar.update()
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


# --- Edge-aware search (height levels) --------------------------------------------------------

## The cost scale of entering each cell of a region (as the AStarGrid2D search weighs it:
## roads cheap, woods and tall grass slow); 0 for blocked cells.
static func _cell_scales(tiles: PackedByteArray, rw: int, rh: int) -> PackedFloat32Array:
	var scales := PackedFloat32Array()
	scales.resize(rw * rh)
	for ry in rh:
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
					if yy < 0 or yy >= rh:
						continue
					for dx in range(-1, 2):
						var xx := rx + dx
						if xx >= 0 and xx < rw and tiles[yy * rw + xx] == WorldGenerator.Tile.TREE:
							trees += 1
				scale = 1.0 + WOODS_COST * trees + (0.15 if t == WorldGenerator.Tile.TALL_GRASS else 0.0)
			scales[ry * rw + rx] = scale
	return scales


## find_path for a region with height levels: the same costs and diagonal rule as the
## AStarGrid2D search, plus the per-step height rule and the ramp/stairs cost.
static func _edge_search(gen: WorldGenerator, from: Vector2i, to: Vector2i, region: Rect2i) -> Array[Vector2i]:
	var result: Array[Vector2i] = []
	var tb := Time.get_ticks_usec()
	var rw := region.size.x
	var rh := region.size.y
	var tiles := PackedByteArray()
	tiles.resize(rw * rh)
	var relief := PackedByteArray()
	relief.resize(rw * rh)
	var walls := PackedByteArray()  # closed exits per cell (Interiors: room walls, stair sides, night locks)
	var ins := gen.interiors
	var any_walls := ins.has_edges_in(region)
	if any_walls:
		walls.resize(rw * rh)
	for y in rh:
		for x in rw:
			var cell := region.position + Vector2i(x, y)
			tiles[y * rw + x] = gen.tile_at(cell)
			relief[y * rw + x] = gen.relief_at(cell)
			if any_walls:
				walls[y * rw + x] = ins.wall_mask(cell)
	var scales := _cell_scales(tiles, rw, rh)
	if profile:
		prof_build_usec += Time.get_ticks_usec() - tb
	var path := _search(rw, rh, scales, relief, from - region.position, to - region.position, false, walls)
	for i in range(1, path.size()):
		result.append(region.position + path[i])
	return result


## coarse_waypoint's grid with height levels: a block takes the level of its middle cell, and
## a block holding any ramp or stairs may join a neighbouring block one level away.
static func _coarse_edge_search(gen: WorldGenerator, region: Rect2i, a: Vector2i, b: Vector2i, block: int) -> Array[Vector2i]:
	var rw := region.size.x
	var rh := region.size.y
	var half := block / 2
	var scales := PackedFloat32Array()
	scales.resize(rw * rh)
	var relief := PackedByteArray()
	relief.resize(rw * rh)
	for y in rh:
		for x in rw:
			var bc := region.position + Vector2i(x, y)
			var mid := bc * block + Vector2i(half, half)
			var i := y * rw + x
			if gen.is_walkable(mid) or bc == a or bc == b:
				scales[i] = 1.0
			var area := Rect2i(bc * block, Vector2i(block, block))
			if not gen.has_relief_in(area):
				continue
			var r := gen.height_at(mid)
			var joins := false
			for yy in block:
				for xx in block:
					if gen.connector_at(area.position + Vector2i(xx, yy)) != Heights.Connector.NONE:
						joins = true
						break
				if joins:
					break
			relief[i] = r | (COARSE_JOINS if joins else 0)
	var path := _search(rw, rh, scales, relief, a - region.position, b - region.position, true)
	var out: Array[Vector2i] = []
	for p in path:
		out.append(region.position + p)
	return out


const COARSE_JOINS := 0x40  # (coarse relief: this block holds a ramp or stairs)
const DIAG := 1.41421356
const STEPS: Array[Vector2i] = [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1),
		Vector2i(1, 1), Vector2i(-1, -1), Vector2i(1, -1), Vector2i(-1, 1)]


## A* over a rw x rh grid. `scales[i]` is the cost scale of entering cell i (0 = blocked);
## `relief[i]` its relief byte. Diagonals need both corner cells open (as AStarGrid2D's
## DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES). Octile heuristic. Returns the cells from start to
## goal inclusive, or [] when there is no way. `walls` (optional, else empty) holds each cell's
## closed exits as bits in STEPS order (+x, -x, +y, -y): a diagonal needs the four edges round
## its corner open.
static func _search(rw: int, rh: int, scales: PackedFloat32Array, relief: PackedByteArray,
		start: Vector2i, goal: Vector2i, coarse: bool, walls := PackedByteArray()) -> Array[Vector2i]:
	var has_walls := not walls.is_empty()
	var out: Array[Vector2i] = []
	var n := rw * rh
	if start.x < 0 or start.y < 0 or start.x >= rw or start.y >= rh or goal.x < 0 or goal.y < 0 or goal.x >= rw or goal.y >= rh:
		return out
	var si := start.y * rw + start.x
	var gi := goal.y * rw + goal.x
	if scales[si] <= 0.0 or scales[gi] <= 0.0:
		return out
	var g := PackedFloat32Array()
	g.resize(n)
	g.fill(INF)
	var parent := PackedInt32Array()
	parent.resize(n)
	parent.fill(-1)
	var closed := PackedByteArray()
	closed.resize(n)
	var heap := _Heap.new()
	g[si] = 0.0
	heap.push(_octile(start, goal), si)
	var ramp := GameData.num(Heights.data(), "ramp_cost", 1.4)
	while heap.size > 0:
		var ci := heap.pop()
		if closed[ci] == 1:
			continue
		if ci == gi:
			break
		closed[ci] = 1
		var cx := ci % rw
		var cy := ci / rw
		var ra := relief[ci]
		for d in STEPS:
			var nx := cx + d.x
			var ny := cy + d.y
			if nx < 0 or ny < 0 or nx >= rw or ny >= rh:
				continue
			var ni := ny * rw + nx
			if closed[ni] == 1 or scales[ni] <= 0.0:
				continue
			var diag := d.x != 0 and d.y != 0
			var c1 := cy * rw + nx
			var c2 := ny * rw + cx
			if diag and (scales[c1] <= 0.0 or scales[c2] <= 0.0):
				continue
			if has_walls:
				var wa := walls[ci]
				if not diag:
					if (wa & _bit(d)) != 0:
						continue
				else:
					var bx := _bit(Vector2i(d.x, 0))
					var by := _bit(Vector2i(0, d.y))
					# a -> c1 (x step) then c1 -> b (y step); a -> c2 (y step) then c2 -> b (x step)
					if (wa & (bx | by)) != 0 or (walls[c1] & by) != 0 or (walls[c2] & bx) != 0:
						continue
			var rb := relief[ni]
			var mult := 1.0
			if ra != 0 or rb != 0 or (diag and (relief[c1] != 0 or relief[c2] != 0)):
				var r1 := relief[c1] if diag else 0
				var r2 := relief[c2] if diag else 0
				if coarse:
					if not _coarse_open(ra, rb, diag, r1, r2):
						continue
					if (ra & 3) != (rb & 3):
						mult = ramp
				else:
					if not Heights.edge_open(ra, rb, d, r1, r2):
						continue
					mult = Heights.step_cost(ra, rb)
			var ng := g[ci] + (DIAG if diag else 1.0) * scales[ni] * mult
			if ng < g[ni]:
				g[ni] = ng
				parent[ni] = ci
				heap.push(ng + _octile(Vector2i(nx, ny), goal), ni)
	if parent[gi] == -1:
		return out
	var at := gi
	while at != -1:
		out.append(Vector2i(at % rw, at / rw))
		at = parent[at]
	out.reverse()
	return out


static func _bit(d: Vector2i) -> int:
	return 1 if d.x > 0 else (2 if d.x < 0 else (4 if d.y > 0 else 8))


static func _coarse_open(ra: int, rb: int, diag: bool, rc1: int, rc2: int) -> bool:
	var la := ra & 3
	var lb := rb & 3
	if diag:
		return la == lb and (rc1 & 3) == la and (rc2 & 3) == la
	if la == lb:
		return true
	return absi(la - lb) == 1 and ((ra | rb) & COARSE_JOINS) != 0


static func _octile(a: Vector2i, b: Vector2i) -> float:
	var dx := absi(a.x - b.x)
	var dy := absi(a.y - b.y)
	return float(maxi(dx, dy)) + (DIAG - 1.0) * float(mini(dx, dy))


## A binary min-heap of (priority, cell index).
class _Heap:
	var keys := PackedFloat32Array()
	var ids := PackedInt32Array()
	var size := 0

	func push(key: float, id: int) -> void:
		if size == keys.size():
			keys.resize(maxi(64, size * 2))
			ids.resize(maxi(64, size * 2))
		var i := size
		size += 1
		while i > 0:
			var p := (i - 1) >> 1
			if keys[p] <= key:
				break
			keys[i] = keys[p]
			ids[i] = ids[p]
			i = p
		keys[i] = key
		ids[i] = id

	func pop() -> int:
		var top := ids[0]
		size -= 1
		if size > 0:
			var key := keys[size]
			var id := ids[size]
			var i := 0
			while true:
				var l := i * 2 + 1
				if l >= size:
					break
				var r := l + 1
				var m := r if r < size and keys[r] < keys[l] else l
				if keys[m] >= key:
					break
				keys[i] = keys[m]
				ids[i] = ids[m]
				i = m
			keys[i] = key
			ids[i] = id
		return top
