class_name IslandShape
extends RefCounted
## True outlines of planted islands (open cities), pure geometry in layout cell units (a cell spans centre
## +- 0.5, x right, y down). The outline is the design; the blocked cells are picked FROM it (`cells_of`).
## Polygons run clockwise on screen (increasing angle, y down), so the island is on the right of the walk.
##
##   arc_band: a band of constant thickness bent round a centre (the fountain): convex apart from one gentle
##             inner curve (a kidney), with round ends of the band's half thickness.
##   capsule:  a stadium (two half circles and straight sides) for islands in the middle of a wide street.

const STEP := 0.3  # about this far apart along the outline (the corner radius is 0.8 or more: the chords are within 0.014)


## Band between radii `r_mid - half` and `r_mid + half` round `ctr` from angle a0 to a1 (a1 > a0), round ends.
static func arc_band(ctr: Vector2, r_mid: float, half: float, a0: float, a1: float) -> PackedVector2Array:
	var pts := PackedVector2Array()
	var ro := r_mid + half
	var ri := r_mid - half
	var n := maxi(2, ceili((a1 - a0) * ro / STEP))
	for i in n + 1:
		pts.append(ctr + Vector2.from_angle(lerpf(a0, a1, float(i) / n)) * ro)
	var e1 := ctr + Vector2.from_angle(a1) * r_mid
	var cap := maxi(4, ceili(PI * half / STEP))
	for i in range(1, cap):
		pts.append(e1 + Vector2.from_angle(a1 + PI * i / cap) * half)
	for i in n + 1:
		pts.append(ctr + Vector2.from_angle(lerpf(a1, a0, float(i) / n)) * ri)
	var e0 := ctr + Vector2.from_angle(a0) * r_mid
	for i in range(1, cap):
		pts.append(e0 + Vector2.from_angle(a0 + PI + PI * i / cap) * half)
	return pts


## Stadium centred on `c`, its straight part `half_len` each way along angle `ang`, end radius `radius`.
static func capsule(c: Vector2, ang: float, half_len: float, radius: float) -> PackedVector2Array:
	var pts := PackedVector2Array()
	var d := Vector2.from_angle(ang)
	var cap := maxi(4, ceili(PI * radius / STEP))
	for i in cap + 1:
		pts.append(c + d * half_len + Vector2.from_angle(ang - PI * 0.5 + PI * i / cap) * radius)
	for i in cap + 1:
		pts.append(c - d * half_len + Vector2.from_angle(ang + PI * 0.5 + PI * i / cap) * radius)
	return pts


## The cells the outline touches: {"cells": [Vector2i] (rows, then columns), "min_cover": the least share of a
## touched cell the shape covers}. A caller wanting no thin slivers shrinks the shape until min_cover is enough.
static func cells_of(poly: PackedVector2Array) -> Dictionary:
	var lo := Vector2(INF, INF)
	var hi := Vector2(-INF, -INF)
	for p in poly:
		lo = lo.min(p)
		hi = hi.max(p)
	var cells: Array[Vector2i] = []
	var least := 1.0
	# Only cells the outline passes through need the exact area: its points are closer together (STEP) than
	# a cell is wide, so such a cell holds a point of it, or lies within STEP of one; all others are in or out.
	var edge := {}
	for p in poly:
		for dy in [-1, 0, 1]:
			for dx in [-1, 0, 1]:
				var c := Vector2i(roundi(p.x) + dx, roundi(p.y) + dy)
				if absf(p.x - c.x) <= 0.5 + STEP and absf(p.y - c.y) <= 0.5 + STEP:
					edge[c] = true
	for y in range(roundi(lo.y) - 1, roundi(hi.y) + 2):
		for x in range(roundi(lo.x) - 1, roundi(hi.x) + 2):
			var cell := Vector2i(x, y)
			var cover := 1.0
			if edge.has(cell):
				var sq := PackedVector2Array([Vector2(x - 0.5, y - 0.5), Vector2(x + 0.5, y - 0.5), Vector2(x + 0.5, y + 0.5), Vector2(x - 0.5, y + 0.5)])
				cover = 0.0
				for part in Geometry2D.intersect_polygons(poly, sq):
					cover += absf(area(part))
			elif not Geometry2D.is_point_in_polygon(Vector2(x, y), poly):
				continue
			if cover > 0.000001:
				cells.append(cell)
				least = minf(least, cover)
	return {"cells": cells, "min_cover": least}


## Does the outline cover at least `need` of every cell it cuts across (the cells it holds whole are fine)?
## Stops at the first sliver, so a poor fit is quickly told.
static func no_slivers(poly: PackedVector2Array, need: float) -> bool:
	var edge := {}
	for p in poly:
		var c0 := Vector2i(roundi(p.x), roundi(p.y))
		for dy in [-1, 0, 1]:
			for dx in [-1, 0, 1]:
				var c := c0 + Vector2i(dx, dy)
				if absf(p.x - c.x) <= 0.5 + STEP and absf(p.y - c.y) <= 0.5 + STEP:
					edge[c] = true
	for c: Vector2i in edge:
		var sq := PackedVector2Array([Vector2(c.x - 0.5, c.y - 0.5), Vector2(c.x + 0.5, c.y - 0.5), Vector2(c.x + 0.5, c.y + 0.5), Vector2(c.x - 0.5, c.y + 0.5)])
		var cover := 0.0
		for part in Geometry2D.intersect_polygons(poly, sq):
			cover += absf(area(part))
		if cover > 0.000001 and cover < need:
			return false
	return true


## A quick, slightly generous guess of the cells the outline touches (no areas worked out): for rejecting early.
static func cells_near(poly: PackedVector2Array) -> Array[Vector2i]:
	var seen := {}
	var lo := Vector2(INF, INF)
	var hi := Vector2(-INF, -INF)
	for p in poly:
		lo = lo.min(p)
		hi = hi.max(p)
		for dy in [-1, 0, 1]:
			for dx in [-1, 0, 1]:
				var c := Vector2i(roundi(p.x) + dx, roundi(p.y) + dy)
				if absf(p.x - c.x) <= 0.5 + STEP and absf(p.y - c.y) <= 0.5 + STEP:
					seen[c] = true
	for y in range(roundi(lo.y), roundi(hi.y) + 1):
		for x in range(roundi(lo.x), roundi(hi.x) + 1):
			if not seen.has(Vector2i(x, y)) and Geometry2D.is_point_in_polygon(Vector2(x, y), poly):
				seen[Vector2i(x, y)] = true
	var out: Array[Vector2i] = []
	out.assign(seen.keys())
	return out


static func area(poly: PackedVector2Array) -> float:
	var s := 0.0
	for i in poly.size():
		var a := poly[i]
		var b := poly[(i + 1) % poly.size()]
		s += a.x * b.y - b.x * a.y
	return s * 0.5


## Distance from `p` to the outline.
static func edge_distance(poly: PackedVector2Array, p: Vector2) -> float:
	var best := INF
	for i in poly.size():
		var a := poly[i]
		var b := poly[(i + 1) % poly.size()]
		best = minf(best, p.distance_to(Geometry2D.get_closest_point_to_segment(p, a, b)))
	return best


## Is `p` inside the outline?
static func contains(poly: PackedVector2Array, p: Vector2) -> bool:
	return Geometry2D.is_point_in_polygon(p, poly)


## How often the outline's turning direction changes (straight stretches do not count), and its smallest
## radius of curvature, measured over about `span` tiles of outline: [changes, min_radius].
static func turning(poly: PackedVector2Array, span: float = 0.4) -> Array:
	var n := poly.size()
	var k := maxi(1, roundi(span / STEP))
	var last := 0
	var changes := 0
	var first := 0
	var radius := INF
	for i in n:
		var a := poly[(i - k + n) % n]
		var b := poly[i]
		var c := poly[(i + k) % n]
		var cr := (b - a).cross(c - b)
		var chord := a.distance_to(c)
		var side := (b - a).length() * (c - b).length() * chord
		if side > 0.0 and absf(cr) > 0.0005:
			radius = minf(radius, side / (2.0 * absf(cr)))
		var s := 0 if absf(cr) < 0.002 else (1 if cr > 0.0 else -1)
		if s == 0:
			continue
		if first == 0:
			first = s
		elif s != last:
			changes += 1
		last = s
	if first != 0 and last != first:
		changes += 1  # (round the start of the loop)
	return [changes, radius]
