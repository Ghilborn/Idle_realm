class_name SettlementWalls
extends RefCounted
## Fortifications for SettlementLayout. The town wall and the castle's curtain wall are
## axis-aligned polygons: straight runs along the two grid axes, no curves and no diagonal
## staircases. Towers stand at every corner and at intervals along the runs, gatehouses flank
## the gates, and a river passing through the wall does so under water gates.

const K := SettlementLayout.Kind
const TOWN := 1
const CASTLE := 2

var lay: SettlementLayout


func _init(layout: SettlementLayout) -> void:
	lay = layout


## Joins `points` (in order round `centre`) into an axis-aligned polygon: each step between
## two points is an L whose corner lies nearer the wanted outline (`radius_at(angle)`: the
## result stays roughly round), unless `avoid` rejects that corner (it would stand in the
## sea) and accepts the other.
static func orthogonal_polygon(points: Array[Vector2i], centre: Vector2, avoid: Callable, radius_at: Callable) -> Array[Vector2i]:
	var verts: Array[Vector2i] = []
	var n := points.size()
	for k in n:
		var a := points[k]
		var b := points[(k + 1) % n]
		verts.append(a)
		if a.x == b.x or a.y == b.y:
			continue
		var c1 := Vector2i(b.x, a.y)
		var c2 := Vector2i(a.x, b.y)
		var e1 := absf((Vector2(c1) - centre).length() - float(radius_at.call((Vector2(c1) - centre).angle())))
		var e2 := absf((Vector2(c2) - centre).length() - float(radius_at.call((Vector2(c2) - centre).angle())))
		var pick := c1 if e1 <= e2 else c2
		var other := c2 if pick == c1 else c1
		if bool(avoid.call(pick)) and not bool(avoid.call(other)):
			pick = other
		verts.append(pick)
	return simplify(verts)


## Drops repeated and collinear vertices.
static func simplify(verts: Array[Vector2i]) -> Array[Vector2i]:
	var out: Array[Vector2i] = verts.duplicate()
	var changed := true
	while changed and out.size() > 4:
		changed = false
		for k in out.size():
			var a := out[(k - 1 + out.size()) % out.size()]
			var v := out[k]
			var b := out[(k + 1) % out.size()]
			if v == a or (a.x == v.x and v.x == b.x) or (a.y == v.y and v.y == b.y):
				out.remove_at(k)
				changed = true
				break
	return out


## [boundary, interior] masks of an axis-aligned polygon: the cells on its edges, and the
## cells strictly inside.
func rasterize(verts: Array[Vector2i]) -> Array[PackedByteArray]:
	var w := lay.size.x
	var h := lay.size.y
	var boundary := PackedByteArray()
	boundary.resize(w * h)
	boundary.fill(0)
	var interior := boundary.duplicate()
	var ymin := 1 << 30
	var ymax := -(1 << 30)
	for k in verts.size():
		var a := verts[k]
		var b := verts[(k + 1) % verts.size()]
		ymin = mini(ymin, a.y)
		ymax = maxi(ymax, a.y)
		var step := (b - a).sign()
		var p := a
		while true:
			if lay.has(p):
				boundary[p.y * w + p.x] = 1
			if p == b:
				break
			p += step
	for y in range(maxi(0, ymin), mini(h, ymax + 1)):
		var xs: Array[int] = []
		for k in verts.size():
			var a := verts[k]
			var b := verts[(k + 1) % verts.size()]
			if a.x == b.x and mini(a.y, b.y) <= y and y < maxi(a.y, b.y):
				xs.append(a.x)
		xs.sort()
		for j in range(0, xs.size() - 1, 2):
			for x in range(maxi(0, xs[j]), mini(w - 1, xs[j + 1]) + 1):
				if boundary[y * w + x] == 0:
					interior[y * w + x] = 1
	return [boundary, interior]


## The town wall: a roughly round polygon of 8-16 corners round the core, bulged to hold the
## castle compound and the market, kept back from the sea. Returns false if it failed.
func build_town_wall(rng: RandomNumberGenerator) -> bool:
	var t := lay.tcfg
	var samples := 180
	var r := PackedFloat32Array()
	r.resize(samples)
	var wobble := float(t.get("wall_wobble", 0.08))
	var harmonics: Array[Vector3] = []
	for k in range(2, 5):
		harmonics.append(Vector3(k, rng.randf_range(0.4, 1.0) * wobble * 2.0 / k, rng.randf() * TAU))
	var centre := lay.centre
	var cap := minf(centre.x, centre.y) - 8.0
	for a in samples:
		var th := a * TAU / samples
		var f := 1.0
		for hm in harmonics:
			f += hm.y * sin(hm.x * th + hm.z)
		r[a] = lay.radius * f
	var min_r := PackedFloat32Array()
	min_r.resize(samples)
	for rect in [lay.compound_rect.grow(4), lay.market_rect.grow(6)]:
		for corner in [rect.position, Vector2i(rect.end.x, rect.position.y), rect.end, Vector2i(rect.position.x, rect.end.y)]:
			var v := Vector2(corner) - centre
			var ang := fposmod(v.angle(), TAU)
			var dist := v.length() + 3.0
			for a in samples:
				var delta := absf(angle_difference(a * TAU / samples, ang))
				if delta < 0.6:
					var req := dist * (1.0 - delta * delta * 0.5)
					r[a] = maxf(r[a], req)
					min_r[a] = maxf(min_r[a], req)
	# Stay back from the sea: the strip between is the harbour, but never pull back into the
	# castle compound or market square.
	var margin := float(t.get("sea_margin", 8))
	for a in samples:
		var dir := Vector2.from_angle(a * TAU / samples)
		var tt := 0.0
		while tt < r[a]:
			var c := Vector2i((centre + dir * tt).round())
			if lay.has(c) and lay.sea[lay.idx(c)] == 1:
				r[a] = maxf(maxf(lay.radius * 0.45, min_r[a]), tt - margin)
				break
			tt += 1.0
		r[a] = minf(r[a], cap)
	var mr := lay._vr("wall_points", [5, 7])
	var cr := lay._vr("wall_corners", [8, 16])
	var m := rng.randi_range(mr.x, mr.y)
	var base := rng.randf() * TAU
	var jit: Array[float] = []
	for k in 16:
		jit.append(rng.randf_range(-0.15, 0.15))
	var keep_out_c := lay.compound_rect.grow(3)
	var keep_out_m := lay.market_rect.grow(3)
	var avoid := func(c: Vector2i) -> bool:
		return (lay.has(c) and lay.sea[lay.idx(c)] == 1) or keep_out_c.has_point(c) or keep_out_m.has_point(c)
	var grow := 1.0
	var verts: Array[Vector2i] = []
	var masks: Array[PackedByteArray] = []
	var ok := false
	for attempt in 12:
		var pts: Array[Vector2i] = []
		for k in m:
			var th := base + (k + jit[k]) * TAU / m
			var fa := fposmod(th, TAU) / TAU * samples
			var a0 := int(fa) % samples
			var rr := lerpf(r[a0], r[(a0 + 1) % samples], fa - floorf(fa)) * grow
			var p := Vector2i((centre + Vector2.from_angle(th) * minf(rr, cap)).round())
			pts.append(Vector2i(clampi(p.x, 4, lay.size.x - 5), clampi(p.y, 4, lay.size.y - 5)))
		var g := grow  # (lambdas capture by value)
		var radius_at := func(th: float) -> float:
			var fa := fposmod(th, TAU) / TAU * samples
			var a0 := int(fa) % samples
			return lerpf(r[a0], r[(a0 + 1) % samples], fa - floorf(fa)) * g
		verts = orthogonal_polygon(pts, centre, avoid, radius_at)
		if verts.size() < cr.x and m < 12:
			m += 1
			continue
		if verts.size() > cr.y and m > 3:
			m -= 1
			continue
		masks = rasterize(verts)
		if _rect_inside(masks[1], lay.compound_rect.grow(2)) and _rect_inside(masks[1], lay.market_rect.grow(2)):
			ok = true
			break
		grow *= 1.06
	if masks.is_empty():
		masks = rasterize(verts)
	var boundary := masks[0]
	var interior := masks[1]
	var n := boundary.size()
	for i in n:
		if boundary[i] == 1:
			if lay.kind[i] == K.GRASS:
				lay.kind[i] = K.WALL
				lay.wall_owner[i] = TOWN
			elif lay.kind[i] == K.WATER and lay.sea[i] == 0:
				lay.kind[i] = K.WATER_GATE
				lay.wall_owner[i] = TOWN
		elif interior[i] == 1 and lay.kind[i] == K.GRASS:
			lay.inside[i] = 1
	# Where the city still meets the sea, a sea wall along the shore.
	var w := lay.size.x
	for i in n:
		if lay.inside[i] == 0 or lay._on_border(i):
			continue
		for o in [-w - 1, -w, -w + 1, -1, 1, w - 1, w, w + 1]:
			if lay.sea[i + o] == 1:
				lay.kind[i] = K.WALL
				lay.wall_owner[i] = TOWN
				lay.inside[i] = 0
				break
	lay.wall_polygon = verts
	add_towers(verts, interior, TOWN, lay._vr("tower_spacing", [12, 16]), rng)
	return ok


func _rect_inside(interior: PackedByteArray, r: Rect2i) -> bool:
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			if not lay.has(Vector2i(x, y)) or interior[y * lay.size.x + x] == 0:
				return false
	return true


## The castle's curtain wall round its compound (the motte), the bailey inside it.
func build_castle_wall(compound: Rect2i, rng: RandomNumberGenerator) -> void:
	var verts: Array[Vector2i] = [compound.position, Vector2i(compound.end.x - 1, compound.position.y),
		compound.end - Vector2i.ONE, Vector2i(compound.position.x, compound.end.y - 1)]
	var masks := rasterize(verts)
	for i in masks[0].size():
		if masks[0][i] == 1 and lay.kind[i] != K.WATER and lay.kind[i] != K.ROCK:
			lay.kind[i] = K.WALL
			lay.wall_owner[i] = CASTLE
			lay.inside[i] = 0
		elif masks[1][i] == 1:
			lay.kind[i] = K.PLAZA
			lay.inside[i] = 0
	lay.plazas.append({"type": "bailey", "rect": compound.grow(-1)})
	lay.castle_wall_polygon = verts
	add_towers(verts, masks[1], CASTLE, lay._vr("castle_tower_spacing", [10, 12]), rng)


## A 3x3 tower on every corner, and 2x2 towers jutting out from the runs every so often.
func add_towers(verts: Array[Vector2i], interior: PackedByteArray, owner: int, spacing: Vector2i, rng: RandomNumberGenerator) -> void:
	for v in verts:
		_tower(Rect2i(v - Vector2i.ONE, Vector2i(3, 3)), "corner", owner)
	for k in verts.size():
		var a := verts[k]
		var b := verts[(k + 1) % verts.size()]
		var dir := (b - a).sign()
		var length := absi(b.x - a.x) + absi(b.y - a.y)
		var out := Vector2i(-dir.y, dir.x)
		var mid := a + dir * (length / 2)
		var probe := mid + out
		if lay.has(probe) and interior[lay.idx(probe)] == 1:
			out = -out
		var t := rng.randi_range(spacing.x, spacing.y)
		while t < length - 4:
			var p := a + dir * t
			var q := p + dir + out
			_tower(Rect2i(Vector2i(mini(p.x, q.x), mini(p.y, q.y)), Vector2i(2, 2)), "wall", owner)
			t += rng.randi_range(spacing.x, spacing.y)


## Turns `r` into a tower if every cell is open ground or wall.
func _tower(r: Rect2i, type: String, owner: int, on_street := false) -> bool:
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			var c := Vector2i(x, y)
			if not lay.has(c) or lay._on_border(lay.idx(c)):
				return false
			var k := lay.kind[lay.idx(c)]
			if k != K.GRASS and k != K.WALL and k != K.TOWER and not (on_street and k in [K.MAIN, K.PLAZA]):
				return false
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			var i := lay.idx(Vector2i(x, y))
			lay.kind[i] = K.TOWER
			lay.wall_owner[i] = owner
			lay.inside[i] = 0
	lay.towers.append({"rect": r, "type": type, "wall": "town" if owner == TOWN else "castle"})
	return true


## Towers either side of a gate (the cells a street broke through the wall).
func add_gatehouse(members: Array[int], owner: int) -> void:
	var lo := Vector2i(1 << 30, 1 << 30)
	var hi := -lo
	for i in members:
		var c := lay.cell(i)
		lo = Vector2i(mini(lo.x, c.x), mini(lo.y, c.y))
		hi = Vector2i(maxi(hi.x, c.x), maxi(hi.y, c.y))
	var horizontal := hi.x - lo.x >= hi.y - lo.y
	var ends: Array[Vector2i] = []
	var dir := Vector2i(1, 0) if horizontal else Vector2i(0, 1)
	ends.append(lo - dir)
	ends.append(hi + dir)
	var perp := Vector2i(dir.y, dir.x)
	for e in ends:
		var away := -dir if e == lo - dir else dir
		var tries: Array[Rect2i] = []
		for shift in 3:
			var c: Vector2i = e + away * shift
			tries.append(Rect2i(c + away - Vector2i.ONE, Vector2i(3, 3)))
		for shift in 3:
			var c: Vector2i = e + away * shift
			for side in [perp, -perp]:
				var q: Vector2i = c + away + side
				tries.append(Rect2i(Vector2i(mini(c.x, q.x), mini(c.y, q.y)), Vector2i(2, 2)))
		if BuildingShape.layout_version >= SettlementLayout.NEW_LOTS and _beside_arch(e, away, perp, owner):
			continue
		for r in tries:
			if _tower(r, "gatehouse", owner):
				break


## New cities: a tower right at the end `e` of a gate, so that an arch spans it, also where the street bends before the wall: it then
## takes a strip of it, never its middle.
func _beside_arch(e: Vector2i, away: Vector2i, perp: Vector2i, owner: int) -> bool:
	var spots: Array[Rect2i] = [Rect2i(e + away - Vector2i.ONE, Vector2i(3, 3))]
	for side: Vector2i in [perp, -perp]:
		var q := e + away + side
		spots.append(Rect2i(Vector2i(mini(e.x, q.x), mini(e.y, q.y)), Vector2i(2, 2)))
	for on_street: bool in [false, true]:
		for r in spots:
			if on_street and lay.streets.any(func(st: Dictionary) -> bool: return (st.path as Array).any(func(c: Vector2i) -> bool: return r.grow(1).has_point(c))):
				continue
			if _tower(r, "gatehouse", owner, on_street):
				return true
	# A street that swings close past this end: a small tower that takes no cell of its middle line, on the side of the wall where no street is
	# (in the castle's yard) if it can be.
	for keep_street: bool in [true, false]:
		for r: Rect2i in spots.slice(1):
			var free := true
			for k in 4:
				var c := r.position + Vector2i(k % 2, k >> 1)
				free = free and lay.has(c) and not (keep_street and lay.kind[lay.idx(c)] == K.MAIN) and not lay.streets.any(func(st: Dictionary) -> bool: return (st.path as Array).has(c))
			if free and _tower(r, "gatehouse", owner, true):
				return true
	return false
