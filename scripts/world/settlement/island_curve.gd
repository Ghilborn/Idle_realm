class_name IslandCurve
extends RefCounted
## The smooth, rounded outline of a planted island of an open city (pure geometry, no nodes).
##
## The island's cells (the blocking unit) are traced into closed boundary loops; every boundary edge's
## middle (moved `inset` into the island) is a corner of a polygon that is then rounded by Chaikin
## corner cutting, so a staircase of cells becomes one continuous curve. Any point the smoothing
## pushed out of the blocked cells is pulled back, so the curve always stays inside them.
## The kerb is a ring of constant `width` along the curve. Coordinates are in cell units (a cell
## spans centre +- 0.5), x to the right and y down, like the layout; loops run with the island on
## their right-hand side (so `inward` of a point is the tangent turned right).
##
## `build` returns {cell: {"segs": [PackedVector2Array(a_out, b_out, b_in, a_in)], "grass": [polygon]}}
## for every cell that holds a piece of kerb or is an edge cell of the island (8-neighbourhood), with
## all points relative to that cell's centre; the grass polygons are the part of the island's curve
## that falls in the cell. Tunables: data/settlement/island_kerb.json.

const PATH := "res://data/settlement/island_kerb.json"

static var _cfg: Dictionary = {}


static func cfg() -> Dictionary:
	if _cfg.is_empty():
		_cfg = GameData.load_json(PATH)
	return _cfg


## The curve loops of an island, outer boundaries only: [{"outer": PackedVector2Array, "inner": PackedVector2Array}]
## (same length and order; the inner one is the kerb's inner edge).
static func loops(cells: Array) -> Array[Dictionary]:
	var c := cfg()
	var inside := {}
	for cell in cells:
		inside[cell] = true
	var out: Array[Dictionary] = []
	for lp in _boundary(inside):
		var a := _area(lp)
		if a < 0.5:  # (a loop the other way round is a hole in the island: left alone)
			continue
		var poly := _midpoints(lp, float(c.get("inset", 0.1)))
		for r in int(c.get("rounds", 3)):
			poly = _chaikin(poly)
			_pull_inside(poly, inside)
		for r in int(c.get("smooth", 6)):  # (rounds off what is left of the cell steps)
			poly = _relax(poly)
			_pull_inside(poly, inside)
		var inner := PackedVector2Array()
		var w := float(c.get("width", 0.22))
		var n := poly.size()
		for i in n:
			var t := (poly[(i + 1) % n] - poly[(i - 1 + n) % n]).normalized()
			inner.append(poly[i] + Vector2(-t.y, t.x) * w)
		out.append({"outer": poly, "inner": inner})
	return out


## Pieces per cell (see the class comment).
static func build(cells: Array) -> Dictionary:
	var pieces := {}
	var inside := {}
	for cell in cells:
		inside[cell] = true
	for cell in cells:  # edge cells: any of the eight neighbours outside
		for dy in range(-1, 2):
			for dx in range(-1, 2):
				if not inside.has(cell + Vector2i(dx, dy)):
					_piece(pieces, cell)
	var curves := loops(cells)
	for cv in curves:
		var o: PackedVector2Array = cv["outer"]
		var inner: PackedVector2Array = cv["inner"]
		var n := o.size()
		for i in n:
			var j := (i + 1) % n
			var mid := (o[i] + o[j]) * 0.5
			var cell := _cell_of(mid, inside)
			var at := Vector2(cell)
			var seg := PackedVector2Array([o[i] - at, o[j] - at, inner[j] - at, inner[i] - at])
			(_piece(pieces, cell)["segs"] as Array).append(seg)
	for cell: Vector2i in pieces:
		var at := Vector2(cell)
		var sq := PackedVector2Array([at + Vector2(-0.5, -0.5), at + Vector2(0.5, -0.5), at + Vector2(0.5, 0.5), at + Vector2(-0.5, 0.5)])
		for cv in curves:
			for part in Geometry2D.intersect_polygons(cv["outer"], sq):
				var rel := PackedVector2Array()
				for p in part:
					rel.append(p - at)
				if rel.size() >= 3:
					(pieces[cell]["grass"] as Array).append(rel)
	return pieces


static func _piece(pieces: Dictionary, cell: Vector2i) -> Dictionary:
	if not pieces.has(cell):
		pieces[cell] = {"segs": [], "grass": []}
	return pieces[cell]


## Boundary edges of the cell set as closed loops of corner points (cell units), island on the right.
static func _boundary(inside: Dictionary) -> Array[PackedVector2Array]:
	var next := {}  # corner (doubled coordinates) -> Array of corners the boundary goes on to
	for cell: Vector2i in inside:
		var x := cell.x * 2
		var y := cell.y * 2
		if not inside.has(cell + Vector2i(1, 0)):
			_edge(next, Vector2i(x + 1, y - 1), Vector2i(x + 1, y + 1))
		if not inside.has(cell + Vector2i(0, 1)):
			_edge(next, Vector2i(x + 1, y + 1), Vector2i(x - 1, y + 1))
		if not inside.has(cell + Vector2i(-1, 0)):
			_edge(next, Vector2i(x - 1, y + 1), Vector2i(x - 1, y - 1))
		if not inside.has(cell + Vector2i(0, -1)):
			_edge(next, Vector2i(x - 1, y - 1), Vector2i(x + 1, y - 1))
	var result: Array[PackedVector2Array] = []
	var starts: Array = next.keys()
	starts.sort()
	for start: Vector2i in starts:
		while next.has(start):
			var pts := PackedVector2Array()
			var cur := start
			while true:
				pts.append(Vector2(cur) * 0.5)
				if not next.has(cur):
					break
				var e: Array = next[cur]
				var to: Vector2i = e.pop_back()
				if e.is_empty():
					next.erase(cur)
				cur = to
				if cur == start:
					break
			if pts.size() >= 4:
				result.append(pts)
	return result


static func _edge(next: Dictionary, a: Vector2i, b: Vector2i) -> void:
	if not next.has(a):
		next[a] = []
	(next[a] as Array).append(b)


## Signed area of a loop (positive when the island is on its right, y down).
static func _area(lp: PackedVector2Array) -> float:
	var s := 0.0
	for i in lp.size():
		var a := lp[i]
		var b := lp[(i + 1) % lp.size()]
		s += a.x * b.y - b.x * a.y
	return s * 0.5


## The middle of every boundary edge, `inset` towards the inside.
static func _midpoints(lp: PackedVector2Array, inset: float) -> PackedVector2Array:
	var out := PackedVector2Array()
	for i in lp.size():
		var a := lp[i]
		var b := lp[(i + 1) % lp.size()]
		var d := (b - a).normalized()
		out.append((a + b) * 0.5 + Vector2(-d.y, d.x) * inset)
	return out


## Every point moves towards the middle of its two neighbours (a quarter of the way each side).
static func _relax(poly: PackedVector2Array) -> PackedVector2Array:
	var out := PackedVector2Array()
	var n := poly.size()
	for i in n:
		out.append(poly[(i - 1 + n) % n] * 0.25 + poly[i] * 0.5 + poly[(i + 1) % n] * 0.25)
	return out


static func _chaikin(poly: PackedVector2Array) -> PackedVector2Array:
	var out := PackedVector2Array()
	for i in poly.size():
		var a := poly[i]
		var b := poly[(i + 1) % poly.size()]
		out.append(a.lerp(b, 0.25))
		out.append(a.lerp(b, 0.75))
	return out


## Moves points that left the island's cells the shortest way back inside (into the nearest island cell,
## `pull_margin` from its edge).
static func _pull_inside(poly: PackedVector2Array, inside: Dictionary) -> void:
	var m := float(cfg().get("pull_margin", 0.03))
	for i in poly.size():
		var p := poly[i]
		var base := Vector2i(roundi(p.x), roundi(p.y))
		if inside.has(base):
			continue
		var best := p
		var bd := INF
		for dy in range(-1, 2):
			for dx in range(-1, 2):
				var q := base + Vector2i(dx, dy)
				if not inside.has(q):
					continue
				var c := Vector2(q)
				var on := Vector2(clampf(p.x, c.x - 0.5 + m, c.x + 0.5 - m), clampf(p.y, c.y - 0.5 + m, c.y + 0.5 - m))
				if p.distance_squared_to(on) < bd:
					bd = p.distance_squared_to(on)
					best = on
		poly[i] = best


## The island cell nearest to a point (the point's own cell when that is one).
static func _cell_of(p: Vector2, inside: Dictionary) -> Vector2i:
	var base := Vector2i(roundi(p.x), roundi(p.y))
	if inside.has(base):
		return base
	var best := base
	var bd := INF
	for dy in range(-1, 2):
		for dx in range(-1, 2):
			var q := base + Vector2i(dx, dy)
			if inside.has(q) and p.distance_squared_to(Vector2(q)) < bd:
				bd = p.distance_squared_to(Vector2(q))
				best = q
	return best
