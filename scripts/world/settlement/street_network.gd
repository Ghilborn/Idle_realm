class_name StreetNetwork
extends RefCounted
## Main-street routing for SettlementLayout: A* over a terrain-cost grid (gentle value noise
## so streets wander, water dear (bridges), level changes dear (few ramps), the wall dear
## (crossed once, at a gate), rock, buildings, towers and water gates solid, steps of more than one level never),
## and a square brush that paints a route `width` tiles wide. Later routes prefer existing
## main streets, so the network grows like a tree into the market.

const K := SettlementLayout.Kind

var lay: SettlementLayout
var astar := AStarGrid2D.new()
var _cost: Dictionary


func _init(layout: SettlementLayout, noise_seed: int, cost_cfg: Dictionary) -> void:
	lay = layout
	_cost = cost_cfg
	astar.region = Rect2i(Vector2i.ZERO, lay.size)
	astar.cell_size = Vector2.ONE
	astar.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	astar.default_compute_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	astar.default_estimate_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	astar.update()
	var noise := FastNoiseLite.new()
	noise.seed = noise_seed
	noise.frequency = float(_cost.get("noise_freq", 0.05))
	var noise_k := float(_cost.get("noise", 2.0))
	var band := int(_cost.get("level_band", 2))
	var level_cost := float(_cost.get("level_change", 12.0))
	var w := lay.size.x
	var h := lay.size.y
	# Cells on a level change (edge), and cells next to a jump of 2+ levels (solid).
	var edge := PackedByteArray()
	edge.resize(w * h)
	edge.fill(0)
	for y in h - 1:
		for x in w - 1:
			var i := y * w + x
			var ki := lay.kind[i]
			if ki == K.ROCK or ki == K.WATER:
				continue
			var hh := int(lay.height[i])
			for qi in [i + 1, i + w, i + w + 1]:
				var kq := lay.kind[qi]
				if kq == K.ROCK or kq == K.WATER:
					continue
				var dh := absi(int(lay.height[qi]) - hh)
				if dh > 1:
					astar.set_point_solid(Vector2i(x, y), true)
					astar.set_point_solid(Vector2i(qi % w, qi / w), true)
				elif dh == 1:
					edge[i] = 1
					edge[qi] = 1
	# Widen the edge band (separable dilation) so routes cross level changes, not follow them.
	var tmp := edge.duplicate()
	for y in h:
		for x in w:
			if edge[y * w + x] == 1:
				for dx in range(-band, band + 1):
					if x + dx >= 0 and x + dx < w:
						tmp[y * w + x + dx] = 1
	var near := tmp.duplicate()
	for y in h:
		for x in w:
			if tmp[y * w + x] == 1:
				for dy in range(-band, band + 1):
					if y + dy >= 0 and y + dy < h:
						near[(y + dy) * w + x] = 1
	for y in h:
		for x in w:
			var i := y * w + x
			var c := Vector2i(x, y)
			var k := lay.kind[i]
			if k == K.ROCK or k == K.BUILDING or k == K.TOWER or k == K.WATER_GATE:
				astar.set_point_solid(c, true)
				continue
			var weight := 1.0 + (noise.get_noise_2d(x, y) * 0.5 + 0.5) * noise_k
			if near[i] == 1:
				weight += level_cost
			if k == K.WATER:
				weight = float(_cost.get("water", 30.0))
			elif k == K.WALL:
				weight += float(_cost.get("wall", 60.0))
			elif k == K.PLAZA:
				weight = 0.5
			astar.set_point_weight_scale(c, weight)


## Cheapest route from `a` to `b`, or an empty array.
func route(a: Vector2i, b: Vector2i) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	if astar.is_point_solid(a) or astar.is_point_solid(b):
		return out
	out.assign(astar.get_id_path(a, b))
	return out


## Paints `path` `width` tiles wide as street kind `street_kind` (walls become gates, water
## becomes bridge). Cells that were not street yet take the height of the route's centre
## line, so a street climbs one level at a time and the change is a clean ramp across it.
func paint(path: Array[Vector2i], street_kind: int, width: int) -> void:
	var lo := -int((width - 1) / 2.0)
	var hi := lo + width - 1
	var cheap := float(_cost.get("existing_main", 0.3))
	var fresh := {}  # cell index -> squared distance to the centre-line cell it took its height from
	var ground := PackedByteArray()  # the centre line's own heights, before the brush touches them
	for p in path:
		ground.append(lay.height[lay.idx(p)])
	for pi in path.size():
		var p := path[pi]
		var ph := ground[pi]
		for dy in range(lo, hi + 1):
			for dx in range(lo, hi + 1):
				var q := p + Vector2i(dx, dy)
				if not lay.has(q):
					continue
				var qi := lay.idx(q)
				var k := lay.kind[qi]
				if k == K.BUILDING or k == K.PLAZA or k == K.ROCK or k == K.MINE or k == K.TOWER or k == K.WATER_GATE:
					continue
				# Painted earlier on this route: take the height of the nearer centre-line cell.
				if fresh.has(qi):
					var d2 := dx * dx + dy * dy
					if d2 <= int(fresh[qi]):
						fresh[qi] = d2
						lay.height[qi] = ph
					continue
				if not SettlementLayout.is_street_kind(k):
					fresh[qi] = dx * dx + dy * dy
				if k == K.WALL or k == K.GATE:
					lay.kind[qi] = K.GATE
					lay.height[qi] = ph
				elif k == K.WATER or k == K.BRIDGE:
					lay.kind[qi] = K.BRIDGE
					lay.height[qi] = ph
				elif SettlementLayout.is_street_kind(k):
					if street_kind == K.MAIN:
						lay.kind[qi] = K.MAIN
				else:
					lay.kind[qi] = street_kind
					lay.height[qi] = ph
				if not astar.is_point_solid(q):
					astar.set_point_weight_scale(q, cheap)
