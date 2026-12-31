class_name StreetNetwork
extends RefCounted
## Main-street routing for SettlementLayout: A* over a terrain-cost grid (gentle value noise
## so streets wander, water dear (bridges), level changes dear (few ramps), the wall dear
## (crossed once, at a gate), rock, buildings, towers and water gates solid, steps of more than one level never),
## and a square brush that paints a route `width` tiles wide. Later routes prefer existing
## main streets, so the network grows like a tree into the market.
##
## Main streets are reshaped before they are painted (plan settlement_8dir.md §2, owner
## decision 2026-11-19: buildings stay axis-aligned, so streets should be long axis runs with
## few bends): choose() compares L and Z shapes and the A* route snapped to axis segments
## (straighten()) by a cheap frontage score. Diagonal stretches remain only where the terrain
## forces them (the snapped route would keep too many raw route cells), and are painted with
## a rotated brush so their edges are clean staircases along x±y = c. Pieces that could not
## be snapped keep the route's own cells (fallback pieces). Tunables: settlements.json
## "street_snap".

const K := SettlementLayout.Kind
## Facings 0..7 = N, NE, E, SE, S, SW, W, NW.
const DIR8: Array[Vector2i] = [Vector2i(0, -1), Vector2i(1, -1), Vector2i(1, 0), Vector2i(1, 1),
	Vector2i(0, 1), Vector2i(-1, 1), Vector2i(-1, 0), Vector2i(-1, -1)]
## Layout meta key: Array of {path, segments, shape, candidates} for every reshaped main street,
## in paint order. segments: Array of {from, to, dir (0..7), length (steps), fallback (bool:
## kept route cells, diagonal or short end pieces)}; shape: the winning candidate (L_x, L_y,
## Z_x, Z_y, snap, snap_diag, route); candidates: their scores, for tools.
## (SettlementLayout does not copy segments into streets[] yet; segments_of() finds them.)
const SEGMENTS_META := &"street_segments"
const SNAP_DEFAULTS := {"enabled": true, "shapes": true, "min_segment": 8, "corridor": 3.5,
	"wide_corridor": 6.5, "elbow_max": 3, "segment_cost": 1.0, "fallback_cost": 2.0, "diag_step_cost": 0.3,
	"diag_dirs": [1, 3, 5, 7], "max_axis_ratio": 1.4, "max_fallback_share": 0.15, "diag_width_scale": 1.41,
	"sliver_radius": 10, "hug_radius": 3,
	"score": {"axis": 1.0, "diag": 2.0, "bend": 4.0, "sliver": 0.5, "hug": 1.0, "relief": 0.5}}

const CASTLE_CORNER := 6  # cells from a corner of the castle's wall where no street breaks through
const WALL_STRAIGHT := 6  # cells that the town's wall runs straight on to both sides of a street through it: half a gate and a tower

var lay: SettlementLayout
var astar := AStarGrid2D.new()
var _cost: Dictionary
var _snap: Dictionary
var _band: PackedByteArray  # cells near a level change (the A* cost band)
var _solid := PackedByteArray()  # 1 where the A* grid is solid
var _w := 0
var _corridor_cells: Array[int] = []  # the cells the last _corridor() call marked
## Segments of the main street painted last (empty for other kinds).
var last_segments: Array[Dictionary] = []


func _init(layout: SettlementLayout, noise_seed: int, cost_cfg: Dictionary) -> void:
	lay = layout
	_cost = cost_cfg
	_snap = SNAP_DEFAULTS.duplicate()
	_snap.merge(lay.cfg.get("street_snap", {}), true)
	if lay.curved:
		_snap.merge(lay.open_cfg.get("street_snap", {}), true)
	var score_w: Dictionary = (SNAP_DEFAULTS.score as Dictionary).duplicate()
	score_w.merge(_snap.score, true)
	_snap.score = score_w
	_w = lay.size.x
	_solid.resize(lay.kind.size())
	_solid.fill(0)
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
	var wall_d := _wall_distance(int(lay.open_cfg.get("street_wall_clear", 6))) if lay.curved else PackedByteArray()
	var wall_clear := float(lay.open_cfg.get("street_wall_clear", 6))
	var wall_near := float(lay.open_cfg.get("street_wall_cost", 5.0))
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
					_solid[i] = 1
					_solid[qi] = 1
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
			if lay.curved and k == K.WALL and _tower_near(x, y, 3):
				# A gate is a clean opening: never beside (or round) a wall tower.
				astar.set_point_solid(c, true)
				_solid[i] = 1
				continue
			if k == K.WALL and int(lay.wall_owner[i]) == SettlementWalls.CASTLE and _castle_corner_near(c) or k == K.WALL and _wall_bends_near(c):
				astar.set_point_solid(c, true)
				_solid[i] = 1
				continue
			if k == K.ROCK or k == K.BUILDING or k == K.TOWER or k == K.WATER_GATE:
				astar.set_point_solid(c, true)
				_solid[i] = 1
				continue
			var weight := 1.0 + (noise.get_noise_2d(x, y) * 0.5 + 0.5) * noise_k
			if near[i] == 1:
				weight += level_cost
			if not wall_d.is_empty() and k != K.WALL and k != K.GATE and wall_d[i] <= int(wall_clear):
				# Open cities: streets cross the wall, they do not run along it.
				weight += wall_near * (wall_clear + 1.0 - float(wall_d[i])) / wall_clear
			if k == K.WATER:
				weight = float(_cost.get("water", 30.0))
			elif k == K.WALL:
				weight += float(_cost.get("wall", 60.0))
			elif k == K.PLAZA:
				weight = 0.5
			astar.set_point_weight_scale(c, weight)
	_band = near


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
## A MAIN street is reshaped first (see choose()): `path` is replaced IN PLACE by the chosen
## centre line, and its segments go to `last_segments` and to the layout's SEGMENTS_META
## list (segments_of() reads them back).
@warning_ignore("integer_division")
func paint(path: Array[Vector2i], street_kind: int, width: int) -> void:
	if lay.curved and street_kind == K.MAIN and bool(_snap.enabled):
		paint_open(path, width)
		return
	last_segments = []
	# Per centre cell: bit 0 square brush, bit 1 brush along (1,1), bit 2 brush along (1,-1).
	var modes := PackedByteArray()
	if street_kind == K.MAIN and bool(_snap.enabled) and path.size() > 1:
		var res := choose(path)
		path.assign(res.path)
		last_segments.assign(res.segments)
		modes = res.modes
		var all: Array = lay.get_meta(SEGMENTS_META, [])
		all.append({"path": path.duplicate(), "segments": last_segments, "shape": res.shape, "candidates": res.note})
		lay.set_meta(SEGMENTS_META, all)
	else:
		modes.resize(path.size())
		modes.fill(1)
	var lo := -int((width - 1) / 2.0)
	var hi := lo + width - 1
	var square: Array[Vector2i] = []
	for dy in range(lo, hi + 1):
		for dx in range(lo, hi + 1):
			square.append(Vector2i(dx, dy))
	# Rotated brushes: one cell on each of k diagonals across the street (u), at the parity
	# (v in {0, 1}) that makes them a solid band as the centre steps along the diagonal.
	var k := maxi(width, roundi(width * float(_snap.diag_width_scale)))
	var ulo := -int((k - 1) / 2.0)
	var diag_a: Array[Vector2i] = []  # along (1,1): u = dx - dy, v = dx + dy
	var diag_b: Array[Vector2i] = []  # along (1,-1): u = dx + dy, v = dx - dy
	for u in range(ulo, ulo + k):
		var v := posmod(u, 2)
		diag_a.append(Vector2i((u + v) / 2, (v - u) / 2))
		var ub := u + lo + hi  # the square brush is centred at ((lo+hi)/2, (lo+hi)/2)
		var vb := posmod(ub, 2)
		diag_b.append(Vector2i((ub + vb) / 2, (ub - vb) / 2))
	var cheap := float(_cost.get("existing_main", 0.3))
	var fresh := {}  # cell index -> squared distance to the centre-line cell it took its height from
	var ground := PackedByteArray()  # the centre line's own heights, before the brush touches them
	for p in path:
		ground.append(lay.height[lay.idx(p)])
	for pi in path.size():
		var p := path[pi]
		var ph := ground[pi]
		var m := modes[pi]
		var offs: Array[Vector2i] = []
		if m & 1:
			offs.append_array(square)
		if m & 2:
			offs.append_array(diag_a)
		if m & 4:
			offs.append_array(diag_b)
		for o in offs:
			var q := p + o
			if not lay.has(q):
				continue
			var qi := lay.idx(q)
			var kq := lay.kind[qi]
			if kq == K.BUILDING or kq == K.PLAZA or kq == K.ROCK or kq == K.MINE or kq == K.TOWER or kq == K.WATER_GATE:
				continue
			var d2 := o.x * o.x + o.y * o.y
			# Painted earlier on this route: take the height of the nearer centre-line cell.
			if fresh.has(qi):
				if d2 <= int(fresh[qi]):
					fresh[qi] = d2
					lay.height[qi] = ph
				continue
			if not SettlementLayout.is_street_kind(kq):
				fresh[qi] = d2
			if kq == K.WALL or kq == K.GATE:
				lay.kind[qi] = K.GATE
				lay.height[qi] = ph
			elif kq == K.WATER or kq == K.BRIDGE:
				lay.kind[qi] = K.BRIDGE
				lay.height[qi] = ph
			elif SettlementLayout.is_street_kind(kq):
				if street_kind == K.MAIN:
					lay.kind[qi] = K.MAIN
			else:
				lay.kind[qi] = street_kind
				lay.height[qi] = ph
			if not astar.is_point_solid(q):
				astar.set_point_weight_scale(q, cheap)


## A reshaped centre line: cells, brush modes, which cells are snapped axis street, segments.
class Built:
	extends RefCounted
	var path: Array[Vector2i] = []
	var modes := PackedByteArray()
	var snap := PackedByteArray()  # 1: the step into this cell is part of an axis segment
	var segments: Array[Dictionary] = []
	var fallback_cells := 0
	var shape := ""
	var score := 0.0
	var note := ""

	func _init(start: Vector2i) -> void:
		path.append(start)
		modes.append(1)
		snap.append(0)


## Picks the main street's shape for building density (owner decision 2026-11-19: buildings
## stay axis-aligned, so long straight axis runs with few bends pack best). Candidates, all
## from the route's start to its end: an L turning on x first, an L turning on y first, a Z
## bent halfway along x, a Z bent halfway along y (each checked cell by cell: passable, wall
## crossed about as often as the route did, water only where the route bridged it, no more
## level changes than the route, at most max_axis_ratio times the route's length), and the
## A* route snapped to axis segments (straighten()). Only when none of those is acceptable
## (the snapped route keeps more than max_fallback_share of its cells) is the route snapped
## with diagonals too. The best frontage score wins (_score()); ties go to the earlier one.
@warning_ignore("integer_division")
func choose(path: Array[Vector2i]) -> Built:
	var n := path.size()
	var a := path[0]
	var b := path[n - 1]
	var on_path := {}
	var changes := 0
	var walls := 0
	var length := 0.0
	for i in n:
		var ci := lay.idx(path[i])
		on_path[ci] = i
		if lay.kind[ci] == K.WALL or lay.kind[ci] == K.GATE:
			walls += 1
		if i > 0:
			var pi := lay.idx(path[i - 1])
			changes += 1 if lay.height[ci] != lay.height[pi] else 0
			length += 1.0 if path[i].x == path[i - 1].x or path[i].y == path[i - 1].y else 1.41421356
	var cands: Array[Built] = []
	if bool(_snap.shapes):
		var mx := (a.x + b.x) / 2
		var my := (a.y + b.y) / 2
		var shapes := {"L_x": [Vector2i(b.x, a.y)], "L_y": [Vector2i(a.x, b.y)],
			"Z_x": [Vector2i(mx, a.y), Vector2i(mx, b.y)], "Z_y": [Vector2i(a.x, my), Vector2i(b.x, my)]}
		var max_steps := float(_snap.max_axis_ratio) * length
		for sname: String in shapes:
			var bt := _shape(a, shapes[sname], b, on_path, changes, maxi(walls, 1) + 1)
			if bt != null and bt.path.size() - 1 <= max_steps:
				bt.shape = sname
				cands.append(bt)
	var axes: Array[int] = [0, 2, 4, 6]
	# The A* route as it is (cheap; it only wins when nothing else fits).
	var raw := Built.new(a)
	for i in range(1, n):
		_emit(raw, Vector2i(DIR8.find(path[i] - path[i - 1]), 1), true, true)
	raw.shape = "route"
	cands.append(raw)
	# Snapping the route is the slow part: only when no shape fits.
	var acceptable := cands.size() > 1
	if not acceptable:
		var snapped := straighten(path, axes)
		snapped.shape = "snap"
		cands.append(snapped)
		acceptable = snapped.fallback_cells <= float(_snap.max_fallback_share) * (n - 1) \
			and snapped.path.size() - 1 <= float(_snap.max_axis_ratio) * length
	if not acceptable:
		var dirs: Array[int] = axes.duplicate()
		for dv in _snap.diag_dirs:
			dirs.append(int(dv))
		var diag := straighten(path, dirs)
		diag.shape = "snap_diag"
		cands.append(diag)
	var best: Built = null
	var notes: PackedStringArray = []
	for bt in cands:
		if bt == raw and cands.size() > 1:
			notes.append("route -")
			continue  # all wedge: never better than a shape or a snap
		bt.score = _score(bt)
		notes.append("%s %.0f" % [bt.shape, bt.score])
		if best == null or bt.score > best.score:
			best = bt
	best.note = ", ".join(notes)
	return best


## An axis polyline through `corners`, checked cell by cell, or null.
func _shape(a: Vector2i, corners: Array, b: Vector2i, on_path: Dictionary, max_changes: int, max_walls: int) -> Built:
	var min_seg := int(_snap.min_segment)
	var pts: Array[Vector2i] = [a]
	pts.assign([a] + corners + [b])
	var runs: Array[Vector2i] = []
	for k in range(1, pts.size()):
		var dl := pts[k] - pts[k - 1]
		if dl == Vector2i.ZERO:
			continue
		var d := DIR8.find(dl.sign())
		var steps := absi(dl.x) + absi(dl.y)
		if not runs.is_empty() and runs[-1].x == d:
			runs[-1] = Vector2i(d, runs[-1].y + steps)
		else:
			runs.append(Vector2i(d, steps))
	for k in runs.size():
		if runs[k].y < min_seg and k != 0 and k != runs.size() - 1:
			return null
	var q := a
	var ch := 0
	var wl := 0
	var none := PackedByteArray()
	for run in runs:
		for t in run.y:
			var c := _step_changes(q, run.x, on_path, none, true)
			if c < 0:
				return null
			ch += c
			q += DIR8[run.x]
			var kq := lay.kind[lay.idx(q)]
			if kq == K.WALL or kq == K.GATE:
				wl += 1
	if ch > max_changes or wl > max_walls:
		return null
	var bt := Built.new(a)
	for run in runs:
		_emit(bt, run, run.y < min_seg, false)
	return bt


## Frontage score of a candidate: new axis street cells (straight frontage for axis buildings)
## minus diagonal / fallback cells (wedges), bends, cells running alongside another main
## street (slivers between them) or hugging the town wall, and cells on a level-change band.
func _score(bt: Built) -> float:
	var w: Dictionary = _snap.score
	var sliver_r := int(_snap.sliver_radius)
	var hug_r := int(_snap.hug_radius)
	var axis := 0
	var other := 0
	var sliver := 0
	var hug := 0
	var band := 0
	for t in range(1, bt.path.size()):
		var c := bt.path[t]
		var ci := lay.idx(c)
		if SettlementLayout.is_main_kind(lay.kind[ci]):
			continue  # shared with an earlier main street: no new frontage, no new wedges
		if _band[ci] == 1:
			band += 1
		if bt.snap[t] == 0:
			other += 1
			continue
		axis += 1
		var dl := c - bt.path[t - 1]
		var perp := Vector2i(-dl.y, dl.x)
		for sgn in [1, -1]:
			for kk in range(1, sliver_r + 1):
				var q: Vector2i = c + perp * kk * sgn
				if not lay.has(q):
					break
				var kq := lay.kind[lay.idx(q)]
				if kk <= hug_r and (kq == K.WALL or kq == K.TOWER):
					hug += 1
					break
				if kk >= 3 and kq == K.MAIN:
					sliver += 1
					break
	return float(w.axis) * axis - float(w.diag) * other - float(w.bend) * maxi(0, bt.segments.size() - 1) \
		- float(w.sliver) * sliver - float(w.hug) * hug - float(w.relief) * band


## Appends `run` (Vector2i(dir, steps)) to `bt`. Diagonal runs are fallback pieces (kept only
## where the terrain forces them); `square` paints them with the square brush (raw A* steps).
func _emit(bt: Built, run: Vector2i, fallback: bool, square: bool) -> void:
	var a: Vector2i = bt.path[-1]
	var step := DIR8[run.x]
	var diag := step.x != 0 and step.y != 0
	var bit := 0
	if diag and not square:
		bit = 2 if step.x == step.y else 4
	var last := bt.modes.size() - 1
	bt.modes[last] = bt.modes[last] | bit
	for t in range(1, run.y + 1):
		bt.path.append(a + step * t)
		bt.modes.append(bit if t < run.y and bit != 0 else bit | 1)
		bt.snap.append(0 if fallback or diag else 1)
	if fallback or diag:
		bt.fallback_cells += run.y
	_add_segment(bt.segments, a, a + step * run.y, run.x, run.y, fallback or diag)


## Snaps an A* route to straight segments in `dirs`. A shortest-path search over the route's
## cells: from route cell i either take one fallback step to cell i+1 (cost fallback_cost,
## the original cell is kept) or a straight segment to a later route cell j at least
## min_segment steps away, or an elbow of two such segments (cost segment_cost each, plus
## diag_step_cost per diagonal step), whose cells are all passable, inside the corridor
## (wide_corridor for axis elbows), and change level no more often than the route did
## between i and j. Consecutive segments turn by 45° or 90° at most; a fallback step resets
## that. Short segments are allowed only as the first or last piece. Diagonal segments and
## short ones count as fallback.
func straighten(path: Array[Vector2i], dirs: Array[int]) -> Built:
	var n := path.size()
	var min_seg := int(_snap.min_segment)
	var seg_cost := float(_snap.segment_cost)
	var fb_cost := float(_snap.fallback_cost)
	var diag_cost := float(_snap.diag_step_cost)
	var on_path := {}
	for i in n:
		on_path[lay.idx(path[i])] = i
	var pidx := PackedInt32Array()  # route index of each cell, -1 off the route
	pidx.resize(lay.kind.size())
	pidx.fill(-1)
	for i in n:
		pidx[lay.idx(path[i])] = i
	var near := _corridor(path, float(_snap.corridor))
	var rays := _rays(near, on_path, pidx, dirs)
	var axes: Array[int] = []
	for d in dirs:
		if d % 2 == 0:
			axes.append(d)
	var wide := float(_snap.wide_corridor)
	var rays_wide := _rays(_corridor(path, wide), on_path, pidx, axes) if wide > float(_snap.corridor) else []
	var lc := PackedInt32Array([0])  # level changes along the route up to cell i
	for i in range(1, n):
		lc.append(lc[i - 1] + (1 if lay.height[lay.idx(path[i])] != lay.height[lay.idx(path[i - 1])] else 0))
	const S := 9  # state per cell: direction of the run that arrived (0..7), 8 = free
	var cost := PackedFloat64Array()
	cost.resize(n * S)
	cost.fill(INF)
	var back := PackedInt32Array()
	back.resize(n * S)
	back.fill(-1)
	var back_edge := []
	back_edge.resize(n * S)
	cost[8] = 0.0
	for i in n - 1:
		var edges := _edges_from(path, i, pidx, rays, dirs, lc, min_seg)
		if not rays_wide.is_empty():
			edges.append_array(_elbows(path, i, pidx, rays_wide, axes, lc, min_seg, true))
		for s in S:
			var c := cost[i * S + s]
			if c == INF:
				continue
			var fi := (i + 1) * S + 8
			if c + fb_cost < cost[fi]:
				cost[fi] = c + fb_cost
				back[fi] = i * S + s
				back_edge[fi] = null
			for e: Array in edges:
				if s != 8:
					var t := absi(int(e[1]) - s)
					if mini(t, 8 - t) > 2:
						continue
				var ec := 0.0
				for run: Vector2i in e[3]:
					ec += seg_cost
					if run.x % 2 == 1:
						ec += diag_cost * run.y
					if run.y < min_seg:
						ec += fb_cost * run.y * 0.5
				var ti := int(e[0]) * S + int(e[2])
				if c + ec < cost[ti]:
					cost[ti] = c + ec
					back[ti] = i * S + s
					back_edge[ti] = e
	var best := (n - 1) * S
	for s in S:
		if cost[(n - 1) * S + s] < cost[best]:
			best = (n - 1) * S + s
	var chain: Array[int] = []
	var at := best
	while at >= 0:
		chain.push_front(at)
		at = back[at]
	var bt := Built.new(path[0])
	for ci in range(1, chain.size()):
		@warning_ignore("integer_division")
		var ib: int = chain[ci] / S
		var e = back_edge[chain[ci]]
		if e == null:
			_emit(bt, Vector2i(DIR8.find(path[ib] - bt.path[-1]), 1), true, true)
			continue
		for run: Vector2i in e[3]:
			_emit(bt, run, run.y < min_seg, false)
	return bt


## Cells within `radius` of the route.
func _corridor(path: Array[Vector2i], radius: float) -> PackedByteArray:
	var near := PackedByteArray()
	near.resize(lay.kind.size())
	near.fill(0)
	var r := ceili(radius)
	var r2 := radius * radius
	var offs: Array[Vector2i] = []
	for dy in range(-r, r + 1):
		for dx in range(-r, r + 1):
			if dx * dx + dy * dy <= r2:
				offs.append(Vector2i(dx, dy))
	_corridor_cells = []
	for p in path:
		for o in offs:
			var q := p + o
			if q.x >= 0 and q.y >= 0 and q.x < _w and q.y < lay.size.y:
				var qi := q.y * _w + q.x
				if near[qi] == 0:
					near[qi] = 1
					_corridor_cells.append(qi)
	return near


## For each direction d in `dirs`: [ray, chg, hit], where ray[c] = how many valid steps (see
## _step_changes) a straight run can take from cell c, chg[c] = level changes along that
## whole run (so a run of t steps from c changes level chg[c] - chg[c + t*step] times), and
## hit[c] = steps to the next route cell along the run (0: none).
func _rays(near: PackedByteArray, on_path: Dictionary, pidx: PackedInt32Array, dirs: Array[int]) -> Array:
	var out := []
	out.resize(8)
	var cells: Array[int] = _corridor_cells
	for d in dirs:
		var ray := PackedInt32Array()
		ray.resize(near.size())
		ray.fill(-1)
		var chg := PackedInt32Array()
		chg.resize(near.size())
		chg.fill(0)
		var hit := PackedInt32Array()
		hit.resize(near.size())
		hit.fill(0)
		var off := DIR8[d].y * _w + DIR8[d].x
		for ci in cells:
			if ray[ci] >= 0:
				continue
			var stack: Array[int] = []
			var chs: Array[int] = []
			var c := ci
			while ray[c] < 0:
				var ch := _step_i(c, d, on_path, near, false)
				if ch < 0:
					ray[c] = 0
					break
				stack.append(c)
				chs.append(ch)
				c += off
			var nxt := c
			for k in range(stack.size() - 1, -1, -1):
				ray[stack[k]] = ray[nxt] + 1
				chg[stack[k]] = chg[nxt] + chs[k]
				hit[stack[k]] = 1 if pidx[nxt] >= 0 else (hit[nxt] + 1 if hit[nxt] > 0 else 0)
				nxt = stack[k]
		out[d] = [ray, chg, hit]
	return out


## Pieces from route cell i that end on a later route cell j: [j, first dir, last dir, runs],
## runs = Array of Vector2i(dir, steps): one run for a straight segment, two for an elbow.
func _edges_from(path: Array[Vector2i], i: int, pidx: PackedInt32Array, rays: Array,
		dirs: Array[int], lc: PackedInt32Array, min_seg: int) -> Array:
	var out := []
	var n := path.size()
	var p0 := path[i]
	var i0 := lay.idx(p0)
	for d in dirs:
		var ray: PackedInt32Array = rays[d][0]
		var chg: PackedInt32Array = rays[d][1]
		var hit: PackedInt32Array = rays[d][2]
		var step := DIR8[d]
		var t := hit[i0]
		var qi := i0
		while t > 0 and t <= ray[i0]:
			qi = lay.idx(p0 + step * t)
			var j := pidx[qi]
			if j > i and (t >= min_seg or i == 0 or j == n - 1) and chg[i0] - chg[qi] <= lc[j] - lc[i]:
				out.append([j, d, d, [Vector2i(d, t)]])
			if hit[qi] == 0:
				break
			t += hit[qi]
	out.append_array(_elbows(path, i, pidx, rays, dirs, lc, min_seg, false))
	return out


## Elbows from route cell i: a segment of at least min_segment, then one turning 45 or 90
## degrees (only 90 if `square`), ending on a later route cell. Legs come from `rays`.
func _elbows(path: Array[Vector2i], i: int, pidx: PackedInt32Array, rays: Array, dirs: Array[int],
		lc: PackedInt32Array, min_seg: int, square: bool) -> Array:
	var out := []
	var n := path.size()
	var p0 := path[i]
	var i0 := lay.idx(p0)
	var budget := lc[n - 1] - lc[i]
	var elbow_max := min_seg * int(_snap.elbow_max)
	var seen := {}
	for d in dirs:
		var ray: PackedInt32Array = rays[d][0]
		var chg: PackedInt32Array = rays[d][1]
		var step := DIR8[d]
		for t in range(min_seg, mini(ray[i0], elbow_max) + 1):
			var q := p0 + step * t
			var qi := lay.idx(q)
			var ch1 := chg[i0] - chg[qi]
			if ch1 > budget:
				break
			for d2 in dirs:
				var turn := absi(d2 - d)
				turn = mini(turn, 8 - turn)
				if turn == 0 or turn > 2 or (square and turn != 2):
					continue
				var ray2: PackedInt32Array = rays[d2][0]
				var chg2: PackedInt32Array = rays[d2][1]
				var hit2: PackedInt32Array = rays[d2][2]
				var step2 := DIR8[d2]
				var lim := mini(ray2[qi], elbow_max)
				var t2 := hit2[qi]
				while t2 > 0 and t2 <= lim:
					var ri := lay.idx(q + step2 * t2)
					var j2 := pidx[ri]
					if j2 > i and (t2 >= min_seg or j2 == n - 1) and ch1 + chg2[qi] - chg2[ri] <= lc[j2] - lc[i]:
						var key := (j2 * 8 + d) * 8 + d2
						if not seen.has(key):
							seen[key] = true
							out.append([j2, d, d2, [Vector2i(d, t), Vector2i(d2, t2)]])
					if hit2[ri] == 0:
						break
					t2 += hit2[ri]
	return out


## Stepping from `q` in direction `d`: -1 if blocked (off the map, outside `near` when that is
## not empty, not passable, a jump of 2+ levels, a diagonal squeezing past an obstacle), else
## 1 on a level change, 0 if flat.
func _step_changes(q: Vector2i, d: int, on_path: Dictionary, near: PackedByteArray, walls_ok: bool = false) -> int:
	return _step_i(q.y * _w + q.x, d, on_path, near, walls_ok)


## _step_changes() on cell indices (the hot loop of the snap search). A reshaped street may
## cross water only where the route did (bridges), and walls only there too unless
## `walls_ok` (the caller then limits how many wall cells it crosses).
func _step_i(qi: int, d: int, on_path: Dictionary, near: PackedByteArray, walls_ok: bool) -> int:
	var step := DIR8[d]
	@warning_ignore("integer_division")
	var qy := qi / _w
	var qx := qi - qy * _w
	var nx := qx + step.x
	var ny := qy + step.y
	if nx < 0 or ny < 0 or nx >= _w or ny >= lay.size.y:
		return -1
	var ni := ny * _w + nx
	if _solid[ni] == 1 or (not near.is_empty() and near[ni] == 0):
		return -1
	var kind := lay.kind
	var k := kind[ni]
	if (k == K.WATER or k == K.MINE or (k == K.WALL and not walls_ok)) and not on_path.has(ni):
		return -1
	var height := lay.height
	var qh := int(height[qi])
	var nh := int(height[ni])
	var dh := absi(nh - qh)
	if dh > 1:
		return -1
	if step.x != 0 and step.y != 0:
		var s1 := qy * _w + nx
		var s2 := ny * _w + qx
		if _solid[s1] == 1 or _solid[s2] == 1:
			return -1
		var h1 := int(height[s1])
		var h2 := int(height[s2])
		if absi(h1 - qh) > 1 or absi(h1 - nh) > 1 or absi(h2 - qh) > 1 or absi(h2 - nh) > 1:
			return -1
	return dh


func _add_segment(segs: Array[Dictionary], a: Vector2i, b: Vector2i, dir: int, steps: int, fallback: bool) -> void:
	if not segs.is_empty():
		var last: Dictionary = segs[-1]
		if last.dir == dir and last.fallback == fallback and last.to == a:
			last.to = b
			last.length = int(last.length) + steps
			return
	segs.append({"from": a, "to": b, "dir": dir, "length": steps, "fallback": fallback})


## The segments recorded for main street `path` (as stored in layout.streets), or [].
static func segments_of(layout: SettlementLayout, path: Array) -> Array:
	for e: Dictionary in layout.get_meta(SEGMENTS_META, []):
		if e.path == path:
			return e.segments
	return []


# --- open cities (layout version >= 5): curved main streets -------------------------------------

## Open cities keep one centre line per main street: a new route ends where it meets an earlier
## street (or a plaza), so the network is a tree and never runs beside itself.
var _centres := {}  # cell index -> true: centre-line cells painted so far
## false for the street to the castle: it may run over the ground of earlier streets all the way.
var join_streets := true


func _tower_near(x: int, y: int, r: int) -> bool:
	for t in lay.towers:
		var tr: Rect2i = t.rect
		if x >= tr.position.x - r and x < tr.end.x + r and y >= tr.position.y - r and y < tr.end.y + r:
			return true
	return false


## From layout version 9 on the castle's gate lies in a straight stretch of its wall: an arch cannot turn a corner. (In older towns a street may
## break through at the corner; they stay as they are.)
func _castle_corner_near(c: Vector2i) -> bool:
	if BuildingShape.layout_version < SettlementLayout.NEW_LOTS:
		return false
	return lay.castle_wall_polygon.any(func(v: Vector2i) -> bool: return maxi(absi(v.x - c.x), absi(v.y - c.y)) <= CASTLE_CORNER)


## The same for the town's own wall: it has corners without a tower too (along the shore, and where a tower found no room), so that not the
## towers but the wall itself is asked whether it runs straight on for WALL_STRAIGHT cells to both sides.
func _wall_bends_near(c: Vector2i) -> bool:
	if BuildingShape.layout_version < SettlementLayout.NEW_LOTS or int(lay.wall_owner[lay.idx(c)]) != SettlementWalls.TOWN:
		return false
	for way: Vector2i in [Vector2i(1, 0), Vector2i(0, 1)]:
		var straight := true
		for k in range(-WALL_STRAIGHT, WALL_STRAIGHT + 1):
			var q := c + way * k
			straight = straight and lay.has(q) and lay.kind[lay.idx(q)] in [K.WALL, K.TOWER]
		if straight:
			return false
	return true


## Cells within `limit` (8-neighbour steps) of the wall and its towers; 255 farther away.
@warning_ignore("integer_division")
func _wall_distance(limit: int) -> PackedByteArray:
	var d := PackedByteArray()
	d.resize(lay.kind.size())
	d.fill(255)
	var queue: Array[int] = []
	for i in lay.kind.size():
		if lay.kind[i] == K.WALL or lay.kind[i] == K.TOWER:
			d[i] = 0
			queue.append(i)
	var head := 0
	while head < queue.size():
		var i := queue[head]
		head += 1
		if int(d[i]) >= limit:
			continue
		var x := i % _w
		var y := i / _w
		for dy in range(-1, 2):
			for dx in range(-1, 2):
				var nx := x + dx
				var ny := y + dy
				if nx < 0 or ny < 0 or nx >= _w or ny >= lay.size.y:
					continue
				var ni := ny * _w + nx
				if d[ni] == 255:
					d[ni] = d[i] + 1
					queue.append(ni)
	return d


## Cuts the route short where it first meets an earlier main street or a plaza (and drops the
## part of a route that starts inside a plaza).
func _trim_route(path: Array[Vector2i]) -> Array[Vector2i]:
	var start := 0
	while start + 1 < path.size() and lay.kind[lay.idx(path[start + 1])] == K.PLAZA and lay.kind[lay.idx(path[start])] == K.PLAZA:
		start += 1
	var out: Array[Vector2i] = []
	for i in range(start, path.size()):
		var c := path[i]
		out.append(c)
		if i == start:
			continue
		if lay.kind[lay.idx(c)] == K.PLAZA:
			break
		var hit := Vector2i(-1, -1)
		var best := 99
		for dy in range(-2, 3):
			for dx in range(-2, 3):
				var q := c + Vector2i(dx, dy)
				if lay.has(q) and _centres.has(lay.idx(q)) and dx * dx + dy * dy < best:
					best = dx * dx + dy * dy
					hit = q
		if hit.x >= 0 and join_streets:
			if hit != c:
				out.append(hit)
			break
	return out


## Douglas-Peucker: the corners of a cell path.
func _simplify(pts: Array[Vector2i], eps: float) -> Array[Vector2i]:
	var keep := PackedByteArray()
	keep.resize(pts.size())
	keep.fill(0)
	keep[0] = 1
	keep[pts.size() - 1] = 1
	var stack: Array[Vector2i] = [Vector2i(0, pts.size() - 1)]
	while not stack.is_empty():
		var seg: Vector2i = stack.pop_back()
		var a := Vector2(pts[seg.x])
		var b := Vector2(pts[seg.y])
		var far := -1
		var far_d := eps
		for i in range(seg.x + 1, seg.y):
			var p := Vector2(pts[i])
			var d := p.distance_to(Geometry2D.get_closest_point_to_segment(p, a, b))
			if d > far_d:
				far_d = d
				far = i
		if far >= 0:
			keep[far] = 1
			stack.append(Vector2i(seg.x, far))
			stack.append(Vector2i(far, seg.y))
	var out: Array[Vector2i] = []
	for i in pts.size():
		if keep[i] == 1:
			out.append(pts[i])
	return out


## `v` as a smooth line: every corner is replaced by a quadratic curve that starts and ends up to
## `radius` before and after it (never more than half of either side).
func _rounded(v: Array[Vector2i], radius: float) -> PackedVector2Array:
	var out := PackedVector2Array()
	out.append(Vector2(v[0]))
	for i in range(1, v.size() - 1):
		var a := Vector2(v[i - 1])
		var b := Vector2(v[i])
		var c := Vector2(v[i + 1])
		var l1 := a.distance_to(b)
		var l2 := b.distance_to(c)
		var u1 := (b - a) / l1
		var u2 := (c - b) / l2
		var d := minf(radius, minf(l1, l2) * 0.5)
		if d < 1.5 or u1.dot(u2) > 0.98:
			out.append(b)
			continue
		var p0 := b - u1 * d
		var p2 := b + u2 * d
		var n := ceili(d * 2.0) + 2
		for k in n + 1:
			var t := float(k) / n
			out.append(p0 * ((1.0 - t) * (1.0 - t)) + b * (2.0 * (1.0 - t) * t) + p2 * (t * t))
	out.append(Vector2(v[v.size() - 1]))
	return out


## `line` sampled every `step` tiles.
func _resample(line: PackedVector2Array, step: float) -> PackedVector2Array:
	var out := PackedVector2Array()
	out.append(line[0])
	var carry := 0.0
	for i in range(1, line.size()):
		var a := line[i - 1]
		var b := line[i]
		var seg := a.distance_to(b)
		if seg < 0.0001:
			continue
		var t := step - carry
		while t <= seg:
			out.append(a.lerp(b, t / seg))
			t += step
		carry = seg - (t - step)
	if out[out.size() - 1].distance_to(line[line.size() - 1]) > 0.01:
		out.append(line[line.size() - 1])
	return out


## Can a street's centre line run through these samples (passable, no 2-level jumps, water only
## where the reshaped route had a bridge)?
func _line_ok(samples: PackedVector2Array, orig: Dictionary) -> bool:
	var prev := Vector2i(-1, -1)
	for p in samples:
		var c := Vector2i(p.round())
		if not lay.has(c):
			return false
		if c == prev:
			continue
		var i := lay.idx(c)
		if _solid[i] == 1:
			return false
		if lay.kind[i] == K.WATER or lay.kind[i] == K.MINE:
			var near := false
			for dy in range(-3, 4):
				for dx in range(-3, 4):
					var q := c + Vector2i(dx, dy)
					if lay.has(q) and orig.has(lay.idx(q)):
						near = true
			if not near:
				return false
		if prev.x >= 0 and absi(int(lay.height[i]) - int(lay.height[lay.idx(prev)])) > 1:
			return false
		prev = c
	return true


## Main street of an open city: the usual axis-run shape (choose()), its corners rounded into
## curves, painted with a round brush so the street keeps its width round every bend. Walls
## turn into a gate only where the centre line itself crosses them.
func paint_open(path: Array[Vector2i], width: int) -> void:
	last_segments = []
	var trimmed := _trim_route(path)
	path.assign(trimmed)
	if path.size() < 2:
		return
	var res := choose(path)
	var orig := {}
	for c in res.path:
		orig[lay.idx(c)] = true
	var corners := _simplify(res.path, float(lay.open_cfg.get("street_simplify", 1.3)))
	var radius := float(lay.open_cfg.get("street_curve_radius", 9.0))
	var samples := PackedVector2Array()
	for r in [radius, radius * 0.6, 0.0]:
		var line := PackedVector2Array()
		if r > 0.0:
			line = _rounded(corners, r)
		else:
			for c in corners:
				line.append(Vector2(c))
		samples = _resample(line, 0.5)
		if r == 0.0 or _line_ok(samples, orig):
			break
	var cells: Array[Vector2i] = []
	var ground := PackedByteArray()
	var on_wall: Array[bool] = []
	var sample_cell: Array[Vector2i] = []
	for p in samples:
		var c := Vector2i(p.round())
		sample_cell.append(c)
		if cells.is_empty() or cells[cells.size() - 1] != c:
			cells.append(c)
		ground.append(lay.height[lay.idx(c)])
		var k0 := lay.kind[lay.idx(c)]
		on_wall.append(k0 == K.WALL or k0 == K.GATE)
	var brush := float(width) * 0.5 + float(lay.open_cfg.get("street_brush_extra", 0.2))
	var reach := ceili(brush)
	var fresh := {}
	var cheap := float(_cost.get("existing_main", 0.3))
	for si in samples.size():
		var p := samples[si]
		var c := sample_cell[si]
		var ph := ground[si]
		for dy in range(-reach, reach + 1):
			for dx in range(-reach, reach + 1):
				var q := c + Vector2i(dx, dy)
				if not lay.has(q) or Vector2(q).distance_to(p) > brush:
					continue
				var qi := lay.idx(q)
				var kq := lay.kind[qi]
				if kq == K.BUILDING or kq == K.PLAZA or kq == K.ROCK or kq == K.MINE or kq == K.TOWER or kq == K.WATER_GATE:
					continue
				if (kq == K.WALL or kq == K.GATE) and not on_wall[si]:
					continue
				var d2 := int(Vector2(q).distance_squared_to(p) * 4.0)
				if fresh.has(qi):
					if d2 <= int(fresh[qi]):
						fresh[qi] = d2
						lay.height[qi] = ph
					continue
				if not SettlementLayout.is_street_kind(kq):
					fresh[qi] = d2
				if kq == K.WALL or kq == K.GATE:
					lay.kind[qi] = K.GATE
					lay.height[qi] = ph
				elif kq == K.WATER or kq == K.BRIDGE:
					lay.kind[qi] = K.BRIDGE
					lay.height[qi] = ph
				elif SettlementLayout.is_street_kind(kq):
					lay.kind[qi] = K.MAIN
				else:
					lay.kind[qi] = K.MAIN
					lay.height[qi] = ph
	for c in cells:
		_centres[lay.idx(c)] = true
		for o in [Vector2i.ZERO, Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			var q: Vector2i = c + o
			if lay.has(q) and not astar.is_point_solid(q):
				astar.set_point_weight_scale(q, cheap)
	path.assign(cells)
