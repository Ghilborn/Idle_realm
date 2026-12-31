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
## Cost of a step through marsh (set from data/world_gen.json "marsh" by WorldGenerator).
static var marsh_cost := 2.0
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
			elif t == WorldGenerator.Tile.MARSH:
				scale = marsh_cost  # wading: slow going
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
##
## Blocks are read lazily (only those the search reaches) and remembered between calls
## (_CoarseCache), and the search is a weighted A* with a cap on expansions, so a call costs a few
## ms and a hopeless one (a goal walled in) gives up early instead of filling the whole region.
const COARSE_MAX_BLOCKS := 60000  # (the region, in blocks; larger is refused)
const COARSE_MAX_EXPANSIONS := 600  # blocks the search may close before it gives up
const COARSE_WEIGHT := 2.0  # heuristic weight (>1: far fewer expansions, a route a little longer than the best)
const COARSE_CACHE_MAX := 150000


static func coarse_waypoint(gen: WorldGenerator, from: Vector2i, to: Vector2i, ahead: float,
		block: int = 4, margin_blocks: int = 24) -> Vector2i:
	var none := Vector2i(-99999, -99999)
	var a := Vector2i(floori(float(from.x) / block), floori(float(from.y) / block))
	var b := Vector2i(floori(float(to.x) / block), floori(float(to.y) / block))
	var min_c := Vector2i(mini(a.x, b.x), mini(a.y, b.y)) - Vector2i(margin_blocks, margin_blocks)
	var max_c := Vector2i(maxi(a.x, b.x), maxi(a.y, b.y)) + Vector2i(margin_blocks, margin_blocks)
	var region := Rect2i(min_c, max_c - min_c + Vector2i.ONE)
	if region.get_area() > COARSE_MAX_BLOCKS:
		return none
	var half := block / 2
	var cpath := _coarse_search(gen, region, a, b, block)
	if cpath.size() < 2:
		return none
	var cs := clampi(int(ahead / block), 1, cpath.size() - 1)
	if cs == cpath.size() - 1:
		return to
	# (the block's middle cell, or the nearest earlier block's that is open ground; the land itself is
	# looked at, not the roads and locations, which would lay out far-off regions just for this)
	for k in range(cs, 0, -1):
		var cc: Vector2i = cpath[k] * block + Vector2i(half, half)
		if _coarse_walkable(gen, cc) and (gen.ponds == null or gen.ponds.pond_at(cc, 0.0) == null and (gen.ponds.brooks == null or not gen.ponds.brooks.is_deep(cc))):
			return cc
	return none


## What the coarse grid knows of blocks, per block size, kept between calls on the generator
## (dropped whenever NavGrid drops chunks: structures built, interiors changed, a new provider).
## A value holds bit 0 open (middle cell walkable), bit 1 known, bits 2+ the relief byte (level,
## with COARSE_JOINS if a ramp or stairs lies in the block).
class _CoarseCache:
	var stamp := -1
	var by_block: Dictionary = {}  # int key -> Dictionary(Vector2i -> int)
	var count := 0


static func _coarse_cache(gen: WorldGenerator) -> _CoarseCache:
	var nav := NavGrid.of(gen)
	var c: _CoarseCache
	if gen.has_meta("coarse_cache"):
		c = gen.get_meta("coarse_cache")
	else:
		c = _CoarseCache.new()
		gen.set_meta("coarse_cache", c)
	var hp := gen.height_provider.get_instance_id() if gen.height_provider != null else 0
	var stamp := nav.drops * 7919 + (gen.interiors.get_instance_id() & 0xffffff) + hp
	if c.stamp != stamp or c.count > COARSE_CACHE_MAX:
		c.by_block.clear()
		c.count = 0
		c.stamp = stamp
	return c


## Reads one block: bit 0 open, bits 2+ relief (see _CoarseCache).
static func _coarse_block(gen: WorldGenerator, bc: Vector2i, block: int, half: int, with_relief: bool) -> int:
	var mid := bc * block + Vector2i(half, half)
	var v := 2
	if _coarse_walkable(gen, mid):
		v |= 1
	if with_relief:
		var area := Rect2i(bc * block, Vector2i(block, block))
		if _coarse_relief_in(gen, area):
			var joins := false
			for yy in block:
				for xx in block:
					if gen.connector_at(area.position + Vector2i(xx, yy)) != Heights.Connector.NONE:
						joins = true
						break
				if joins:
					break
			v |= (gen.height_at(mid) | (COARSE_JOINS if joins else 0)) << 2
	return v


## gen.has_relief_in for the coarse map, without laying out villages nobody has seen: the home city,
## settlements already generated, and the dev patch (a village far off is found when the hero gets
## near it, by the ordinary search).
static func _coarse_relief_in(gen: WorldGenerator, rect: Rect2i) -> bool:
	var hp := gen.height_provider
	if hp == null:
		return false
	var r := rect.grow(1)
	if not (hp is SettlementRelief):
		return hp.has_relief_in(r)
	if (hp as SettlementRelief).extra != null and (hp as SettlementRelief).extra.has_relief_in(r):
		return true
	if gen.town != null and gen.town.has_relief_in(r):
		return true
	if gen.pois == null or Dungeons.is_dungeon(r.position) or Upstairs.is_upstairs(r.position):
		return false
	for p in gen.pois.cached_pois_in_rect(r):
		var t: Variant = p.get("town")
		if t != null and (t as SettlementTown).has_relief_in(r):
			return true
	return false


## Whether a block's middle cell is open ground for the coarse map: the land itself (natural_tile:
## no roads, locations or quarries, whose lazy set-up cost seconds on a first look at far-off
## regions), except in the home city and wherever something was built.
static func _coarse_walkable(gen: WorldGenerator, cell: Vector2i) -> bool:
	if Dungeons.is_dungeon(cell) or Upstairs.is_upstairs(cell) or gen.town.contains(cell) 			or (not gen.structures.is_empty() and gen.structures.has(cell)):
		return gen.is_walkable(cell)
	return not WorldGenerator.BLOCKING.has(gen.natural_tile(cell))


## The coarse search: a weighted A* over the region's blocks, reading blocks as it reaches them.
## Height levels count when the region has any relief (a block takes the level of its middle cell,
## and a block holding a ramp or stairs may join a neighbour one level away). Returns the block
## cells from a to b inclusive, or [] (no way found, or the expansion cap reached).
static func _coarse_search(gen: WorldGenerator, region: Rect2i, a: Vector2i, b: Vector2i, block: int) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	var rw := region.size.x
	var rh := region.size.y
	var half := block / 2
	var with_relief := force_edge_search or _coarse_relief_in(gen, Rect2i(region.position * block, region.size * block))
	var cache := _coarse_cache(gen)
	var key := block + (100000 if with_relief else 0)
	var known: Dictionary = cache.by_block.get(key, {})
	cache.by_block[key] = known
	var n := rw * rh
	var cells := PackedInt32Array()  # per block: -1 unread, else the cached value
	cells.resize(n)
	cells.fill(-1)
	var g := PackedFloat32Array()
	g.resize(n)
	g.fill(INF)
	var parent := PackedInt32Array()
	parent.resize(n)
	parent.fill(-1)
	var closed := PackedByteArray()
	closed.resize(n)
	var origin := region.position
	var si := (a.y - origin.y) * rw + (a.x - origin.x)
	var gi := (b.y - origin.y) * rw + (b.x - origin.x)
	var goal := b - origin
	var heap := _Heap.new()
	g[si] = 0.0
	heap.push(COARSE_WEIGHT * _octile(a - origin, goal), si)
	var expansions := 0
	var reached := false
	while heap.size > 0:
		var ci := heap.pop()
		if closed[ci] == 1:
			continue
		if ci == gi:
			reached = true
			break
		closed[ci] = 1
		expansions += 1
		if expansions > COARSE_MAX_EXPANSIONS:
			break
		var cx := ci % rw
		var cy := ci / rw
		var ra := _coarse_cell(gen, cells, known, cache, ci, cx, cy, origin, block, half, with_relief, si, gi) >> 2
		for d in STEPS:
			var nx := cx + d.x
			var ny := cy + d.y
			if nx < 0 or ny < 0 or nx >= rw or ny >= rh:
				continue
			var ni := ny * rw + nx
			if closed[ni] == 1:
				continue
			var vb := _coarse_cell(gen, cells, known, cache, ni, nx, ny, origin, block, half, with_relief, si, gi)
			if (vb & 1) == 0:
				continue
			var diag := d.x != 0 and d.y != 0
			var rb := vb >> 2
			var mult := 1.0
			if diag:
				var v1 := _coarse_cell(gen, cells, known, cache, cy * rw + nx, nx, cy, origin, block, half, with_relief, si, gi)
				var v2 := _coarse_cell(gen, cells, known, cache, ny * rw + cx, cx, ny, origin, block, half, with_relief, si, gi)
				if (v1 & 1) == 0 or (v2 & 1) == 0:
					continue
				if with_relief and not _coarse_open(ra, rb, true, v1 >> 2, v2 >> 2):
					continue
			elif with_relief:
				if not _coarse_open(ra, rb, false, 0, 0):
					continue
				if (ra & 3) != (rb & 3):
					mult = 1.4
			var ng: float = g[ci] + (DIAG if diag else 1.0) * mult
			if ng < g[ni]:
				g[ni] = ng
				parent[ni] = ci
				heap.push(ng + COARSE_WEIGHT * _octile(Vector2i(nx, ny), goal), ni)
	if not reached:
		return out
	var at := gi
	while at != -1:
		out.append(origin + Vector2i(at % rw, at / rw))
		at = parent[at]
	out.reverse()
	return out


## The (cached) value of the block at region cell (x, y), index i; the start and goal blocks count as open.
static func _coarse_cell(gen: WorldGenerator, cells: PackedInt32Array, known: Dictionary, cache: _CoarseCache,
		i: int, x: int, y: int, origin: Vector2i, block: int, half: int, with_relief: bool, si: int, gi: int) -> int:
	var v := cells[i]
	if v >= 0:
		return v
	var bc := origin + Vector2i(x, y)
	var raw: Variant = known.get(bc)
	if raw == null:
		raw = _coarse_block(gen, bc, block, half, with_relief)
		known[bc] = raw
		cache.count += 1
	v = int(raw)
	if i == si or i == gi:
		v |= 1
	cells[i] = v
	return v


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
			elif t == WorldGenerator.Tile.MARSH:
				scale = marsh_cost  # wading: slow going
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
	var run := _Search.new(rw, rh, scales, relief, start, goal, coarse, walls)
	run.step(0)
	return run.path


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


# --- Resumable search (roadmap 14.5, PathQueue) -----------------------------------------------

## find_path as a job that can be worked on a little each frame: begin() does the early checks and
## reads the region, step() expands the A* until a deadline. The path is the very one find_path
## gives (the same arrays through the same search). Regions find_path reads another way (flat
## ground: AStarGrid2D; dungeons; NavGrid off) are answered at once by begin(), `done` already true.
class Job:
	var done := false
	var path: Array[Vector2i] = []
	var steps := 0  # step() calls (tests: how many slices a search took)
	var usec := 0  # (profiling: time spent in begin and step)
	var _origin := Vector2i.ZERO
	var _search: _Search = null

	## Works until `deadline_usec` (Time.get_ticks_usec; 0 = run to the end). Does at least one
	## batch of expansions per call. True when done.
	func step(deadline_usec: int) -> bool:
		if done:
			return true
		steps += 1
		var t0 := Time.get_ticks_usec() if GridPathfinder.profile else 0
		var fin := _search.step(deadline_usec)
		if GridPathfinder.profile:
			usec += Time.get_ticks_usec() - t0
			if fin:
				GridPathfinder._record(usec)
		if fin:
			for i in range(1, _search.path.size()):
				path.append(_origin + _search.path[i])
			_search = null
			done = true
		return done


## Starts a resumable find_path (same arguments and answer as find_path).
static func begin(gen: WorldGenerator, from: Vector2i, to: Vector2i, margin: int = 10) -> Job:
	var job := Job.new()
	var tb0 := Time.get_ticks_usec() if profile else 0
	if from != to and gen.is_walkable(to) and not gen.interiors.locked_goal(from, to) and NavGrid.enabled:
		var region := search_region(from, to, margin)
		if region.size.x * region.size.y <= MAX_SEARCH_CELLS and cacheable(region) \
				and (force_edge_search or gen.has_relief_in(region)):
			var tb := Time.get_ticks_usec()
			var walls := gen.interiors.has_edges_in(region)
			var arr := NavGrid.of(gen).region_arrays(gen, region, true, walls)
			job._origin = region.position
			job._search = _Search.new(region.size.x, region.size.y, arr[0], arr[1], from - region.position,
					to - region.position, false, arr[2])
			if profile:
				prof_edge += 1
				prof_cells += region.get_area()
				prof_build_usec += Time.get_ticks_usec() - tb
				job.usec = Time.get_ticks_usec() - tb0
			return job
	job.path = _find_path(gen, from, to, margin)
	job.done = true
	if profile:
		_record(Time.get_ticks_usec() - tb0)
	return job


static func _record(us: int) -> void:
	prof_calls += 1
	prof_usec += us
	prof_samples.append(us)


## The state of one A* run over a rw x rh grid (see _search for the rules), kept between step()s.
class _Search:
	var path: Array[Vector2i] = []  # when done: the cells from start to goal inclusive, else empty
	var rw: int
	var rh: int
	var scales: PackedFloat32Array
	var relief: PackedByteArray
	var walls: PackedByteArray
	var coarse: bool
	var goal: Vector2i
	var gi := 0
	var ramp := 1.4
	var g := PackedFloat32Array()
	var parent := PackedInt32Array()
	var closed := PackedByteArray()
	var heap := GridPathfinder._Heap.new()
	var finished := false

	func _init(w: int, h: int, sc: PackedFloat32Array, rel: PackedByteArray, start: Vector2i, goal_cell: Vector2i,
			is_coarse: bool, wl: PackedByteArray) -> void:
		rw = w
		rh = h
		scales = sc
		relief = rel
		walls = wl
		coarse = is_coarse
		goal = goal_cell
		if start.x < 0 or start.y < 0 or start.x >= rw or start.y >= rh or goal.x < 0 or goal.y < 0 or goal.x >= rw or goal.y >= rh:
			finished = true
			return
		var si := start.y * rw + start.x
		gi = goal.y * rw + goal.x
		if scales[si] <= 0.0 or scales[gi] <= 0.0:
			finished = true
			return
		var n := rw * rh
		g.resize(n)
		g.fill(INF)
		parent.resize(n)
		parent.fill(-1)
		closed.resize(n)
		g[si] = 0.0
		heap.push(GridPathfinder._octile(start, goal), si)
		ramp = GameData.num(Heights.data(), "ramp_cost", 1.4)

	## Expands cells until the open set is empty, the goal is reached or `deadline_usec` passes
	## (checked every 64 cells, never before the first batch; 0 = no deadline). True when finished.
	func step(deadline_usec: int) -> bool:
		if finished:
			return true
		var has_walls := not walls.is_empty()
		var rw_ := rw
		var rh_ := rh
		var gi_ := gi
		var scales_ := scales
		var relief_ := relief
		var walls_ := walls
		var coarse_ := coarse
		var ramp_ := ramp
		# (moved into locals, so the writes below don't copy the arrays)
		var g_ := g
		g = PackedFloat32Array()
		var parent_ := parent
		parent = PackedInt32Array()
		var closed_ := closed
		closed = PackedByteArray()
		var goal_ := goal
		var batch := 0
		var reached := false
		while heap.size > 0:
			batch += 1
			if batch >= 64:
				batch = 0
				if deadline_usec > 0 and Time.get_ticks_usec() >= deadline_usec:
					break
			var ci := heap.pop()
			if closed_[ci] == 1:
				continue
			if ci == gi_:
				reached = true
				break
			closed_[ci] = 1
			var cx := ci % rw_
			var cy := ci / rw_
			var ra := relief_[ci]
			for d in GridPathfinder.STEPS:
				var nx := cx + d.x
				var ny := cy + d.y
				if nx < 0 or ny < 0 or nx >= rw_ or ny >= rh_:
					continue
				var ni := ny * rw_ + nx
				if closed_[ni] == 1 or scales_[ni] <= 0.0:
					continue
				var diag := d.x != 0 and d.y != 0
				var c1 := cy * rw_ + nx
				var c2 := ny * rw_ + cx
				if diag and (scales_[c1] <= 0.0 or scales_[c2] <= 0.0):
					continue
				if has_walls:
					var wa := walls_[ci]
					if not diag:
						if (wa & GridPathfinder._bit(d)) != 0:
							continue
					else:
						var bx := GridPathfinder._bit(Vector2i(d.x, 0))
						var by := GridPathfinder._bit(Vector2i(0, d.y))
						# a -> c1 (x step) then c1 -> b (y step); a -> c2 (y step) then c2 -> b (x step)
						if (wa & (bx | by)) != 0 or (walls_[c1] & by) != 0 or (walls_[c2] & bx) != 0:
							continue
				var rb := relief_[ni]
				var mult := 1.0
				if ra != 0 or rb != 0 or (diag and (relief_[c1] != 0 or relief_[c2] != 0)):
					var r1 := relief_[c1] if diag else 0
					var r2 := relief_[c2] if diag else 0
					if coarse_:
						if not GridPathfinder._coarse_open(ra, rb, diag, r1, r2):
							continue
						if (ra & 3) != (rb & 3):
							mult = ramp_
					else:
						if not Heights.edge_open(ra, rb, d, r1, r2):
							continue
						mult = Heights.step_cost(ra, rb)
				var ng := g_[ci] + (GridPathfinder.DIAG if diag else 1.0) * scales_[ni] * mult
				if ng < g_[ni]:
					g_[ni] = ng
					parent_[ni] = ci
					heap.push(ng + GridPathfinder._octile(Vector2i(nx, ny), goal_), ni)
		g = g_
		parent = parent_
		closed = closed_
		if not reached and heap.size > 0:
			return false  # out of time: carry on next call
		finished = true
		if parent_[gi_] != -1:
			var at := gi_
			while at != -1:
				path.append(Vector2i(at % rw_, at / rw_))
				at = parent_[at]
			path.reverse()
		g = PackedFloat32Array()
		parent = PackedInt32Array()
		closed = PackedByteArray()
		return true
