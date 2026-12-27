class_name KerbLines
extends RefCounted
## Where the kerb of a town runs (docs/plans/world_rebuild/stages/stage_2.md S2-41): pure reckoning, no nodes.
## Every border between paving and loose land has one, and every grass island has its own ring. The line goes along the borders of the
## cells; where two borders meet at a corner it goes round in a curve, so the staircase of a slanting street becomes one smooth line.
## It is cut into spans, one for each corner point of the cells it passes, so a chunk can be made without its neighbours. A span knows
## its joints with the spans before and after it, which is why there is never a gap.
## Kerb3D lays the stones; Ground3D asks sides() which side of the line a place is on, so that the paving ends at the stones.
## Places are in cells: cell (x, y) reaches from x to x + 1. The road is always on the left of a line (its side is (d.y, -d.x)).

const FILE := "res://data/world3d/kerb.json"
const NEAR := 1.7  # how far from the line sides() still answers
const FAR := 9.0
const SMOOTH := 3  # borders before and after one that even out the steps of a slanting street

## What a cell is to a kerb.
enum {LOOSE, PAVED, LANE, STOP}
## What a border is.
enum {NONE, KERB, LOW}

var _kind_at := Callable()  # (cell) -> LOOSE, PAVED, LANE or STOP
var _path_at := Callable()  # (cell) -> bool: people walk over this loose cell to a door or a gate
var _kinds := {}
var _new_rings: Array[PackedVector2Array] = []
var _rings: Array[Dictionary] = []  # of the islands: {box, line: {at, along, long}}
var _spans := {}  # corner point -> spans
var _meets := {}  # corner point -> what meets there
var _middles := {}  # border -> where the line crosses it
var _eased := {}  # border -> is that not simply its middle

static var _cfg := {}


static func cfg() -> Dictionary:
	if _cfg.is_empty():
		_cfg = JSON.parse_string(FileAccess.get_file_as_string(FILE))
	return _cfg


func _init(kind_at: Callable, path_at := Callable()) -> void:
	_kind_at = kind_at
	_path_at = path_at


## The lines of all towns of a world. `ground`: Ground3D.world_kind, the kind of ground of a cell. A town is taken in when one of its cells
## is first asked for.
static func of_world(gen: WorldGenerator, ground: Callable) -> KerbLines:
	var known := {}
	var doors := {}
	var rings: Array[PackedVector2Array] = []
	var kind_at := func(c: Vector2i) -> int:
		var town := TerrainArt.town_at(gen, c)
		if town == null:
			return STOP if gen.tile_at(c) == WorldGenerator.Tile.ROAD else LOOSE  # (a road goes on out of the town)
		if not known.has(town):
			known[town] = true
			_take_in(town, doors, rings)
		return _town_kind(town, gen, ground, c)
	var me := KerbLines.new(kind_at, func(c: Vector2i) -> bool: return doors.has(c))
	me._new_rings = rings
	return me


static func _take_in(town: SettlementTown, doors: Dictionary, rings: Array[PackedVector2Array]) -> void:
	for b: Dictionary in town.buildings:
		if bool(b.get("plot", false)) or not b.get("door") is Vector2i:
			continue
		for i in range(1, 4):
			doors[(b.door as Vector2i) + _way_out(b) * i] = true
	if town.layout == null:
		return
	for island: Dictionary in town.layout.islands:
		var ring := PackedVector2Array()
		for p: Vector2 in island.get("outline", []):
			ring.append(p + Vector2(town.origin) + Vector2(0.5, 0.5))
		if ring.size() > 2:
			rings.append(ring)


static func _way_out(b: Dictionary) -> Vector2i:
	var r: Rect2i = b.rect
	var d: Vector2i = b.door
	if d.y >= r.end.y - 1:
		return Vector2i(0, 1)
	if d.x >= r.end.x - 1:
		return Vector2i(1, 0)
	return Vector2i(0, -1) if d.y <= r.position.y else Vector2i(-1, 0)


static func _town_kind(town: SettlementTown, gen: WorldGenerator, ground: Callable, cell: Vector2i) -> int:
	if town.is_island(cell) or not town.building_at(cell).is_empty():
		return STOP
	match gen.tile_at(cell):
		WorldGenerator.Tile.WATER, WorldGenerator.Tile.MARSH, WorldGenerator.Tile.WALL, WorldGenerator.Tile.VOID:
			return STOP
	var k: int = ground.call(cell)
	if k in [GroundBlend.COBBLE, GroundBlend.PAVED, Ground3D.MAIN_STREET, Ground3D.SIDE_STREET, Ground3D.MARKET] or k in Ground3D.DESERT_STREETS:
		return PAVED
	return LANE if k == GroundBlend.ROAD or k == Ground3D.DESERT_LANE or k == Ground3D.PLANKS or k == Ground3D.HOUSE_FLOOR else LOOSE


## A closed line of its own, the road outside it. `line` runs with the island on its right.
func add_ring(line: PackedVector2Array) -> void:
	var around := line.duplicate()
	if _area(around) < 0.0:
		around.reverse()
	var half := float(cfg().wide) * 0.5
	var pts := PackedVector2Array()
	var n := around.size()
	for i in n:
		var t := (around[(i + 1) % n] - around[(i - 1 + n) % n]).normalized()
		pts.append(around[i] + Vector2(-t.y, t.x) * half)  # (the outline is the outer side of the stones)
	pts.append(pts[0])
	var box := Rect2(pts[0], Vector2.ZERO)
	for p in pts:
		box = box.expand(p)
	_rings.append({"box": box, "line": _measured(pts, true)})


static func _area(p: PackedVector2Array) -> float:
	var a := 0.0
	for i in p.size():
		a += p[i].cross(p[(i + 1) % p.size()])
	return a * 0.5


func kind(cell: Vector2i) -> int:
	if not _kinds.has(cell):
		_kinds[cell] = _kind_at.call(cell)
	return _kinds[cell]


## Something was built or taken away on these cells. True: the kerb runs otherwise now.
func forget(rect: Rect2i) -> bool:
	var other := false
	for y in range(rect.position.y - 1, rect.end.y + 1):
		for x in range(rect.position.x - 1, rect.end.x + 1):
			var c := Vector2i(x, y)
			if _kinds.has(c):
				var now: int = _kind_at.call(c)
				other = other or now != _kinds[c]
				_kinds[c] = now
	if other:
		_spans.clear()
		_meets.clear()
		_middles.clear()
		_eased.clear()
	return other


## The border between a paved cell and the one beside it.
func border(road: Vector2i, beside: Vector2i) -> int:
	if kind(road) != PAVED:
		return NONE
	match kind(beside):
		LOOSE:
			return LOW if _path_at.is_valid() and _path_at.call(beside) else KERB
		LANE:
			return LOW
	return NONE


## The spans at a corner point of the cells: {at: points, along: length at each, long, tall: height at both ends,
## from, to: the way it runs there, ends: [is it a loose end, ...], dice}
func spans_at(v: Vector2i) -> Array:
	if not _spans.has(v):
		_spans[v] = _find(v)
	return _spans[v]


func _find(v: Vector2i) -> Array:
	var out: Array = []
	for p: Array in _meet(v):
		out.append(_span(v, p[0], p[1]))
	return out


## The borders that meet at a corner point, in pairs: [the way one comes in, the way it goes on], Vector2i.ZERO where it begins or ends here.
func _meet(v: Vector2i) -> Array:
	if _meets.has(v):
		return _meets[v]
	var a := v + Vector2i(-1, -1)
	var b := v + Vector2i(0, -1)
	var c := v
	var d := v + Vector2i(-1, 0)
	var comes: Array[Vector2i] = []
	var goes: Array[Vector2i] = []
	for q: Array in [[a, b, Vector2i(0, -1)], [b, c, Vector2i(1, 0)], [c, d, Vector2i(0, 1)], [d, a, Vector2i(-1, 0)]]:  # the cell to the left of the way out, the one to the right, the way out
		if border(q[0], q[1]) != NONE:
			goes.append(q[2])
		elif border(q[1], q[0]) != NONE:
			comes.append(-(q[2] as Vector2i))
	var out: Array = []
	for i in maxi(comes.size(), goes.size()):
		var one := comes[i] if i < comes.size() else Vector2i.ZERO
		var two := goes[i] if i < goes.size() else Vector2i.ZERO
		if comes.size() == 2 and goes.size() == 2:  # two roads touch at a corner: each line keeps to its own road
			two = goes[0] if Vector2(one).cross(goes[0]) < 0.0 else goes[1]
		out.append([one, two])
	_meets[v] = out
	return out


## What the border is that leaves a corner point in this way.
func _what(v: Vector2i, way: Vector2i) -> int:
	match way:
		Vector2i(0, -1):
			return border(v + Vector2i(-1, -1), v + Vector2i(0, -1))
		Vector2i(1, 0):
			return border(v + Vector2i(0, -1), v)
		Vector2i(0, 1):
			return border(v, v + Vector2i(-1, 0))
	return border(v + Vector2i(-1, 0), v + Vector2i(-1, -1))


func _after(v: Vector2i, way: Vector2i) -> Vector2i:
	for p: Array in _meet(v + way):
		if p[0] == way:
			return p[1]
	return Vector2i.ZERO


func _before(v: Vector2i, way: Vector2i) -> Vector2i:
	for p: Array in _meet(v):
		if p[1] == way:
			return p[0]
	return Vector2i.ZERO


## Where the line crosses the border that leaves corner point `v` in this way: its middle, but on a slanting street, whose edge is a stair of
## cells, the mean of the borders before and after it. A true corner stays where it is.
func _middle(v: Vector2i, way: Vector2i) -> Vector2:
	var key := Vector3i(v.x, v.y, way.x * 2 + way.y)
	if _middles.has(key):
		return _middles[key]
	const L := SMOOTH + 1
	var ways: Array[Vector2i] = []
	var from: Array[Vector2i] = []
	ways.resize(L * 2 + 1)
	from.resize(L * 2 + 1)
	ways.fill(Vector2i.ZERO)
	ways[L] = way
	from[L] = v
	for i in range(L + 1, L * 2 + 1):
		ways[i] = _after(from[i - 1], ways[i - 1])
		from[i] = from[i - 1] + ways[i - 1]
		if ways[i] == Vector2i.ZERO:
			break
	for i in range(L - 1, -1, -1):
		ways[i] = _before(from[i + 1], ways[i + 1])
		from[i] = from[i + 1] - ways[i]
		if ways[i] == Vector2i.ZERO:
			break
	var reach := 0
	while reach < SMOOTH and _goes_on(ways, L + reach) and _goes_on(ways, L - reach - 1):
		reach += 1
	var sum := Vector2.ZERO
	var all := 0.0
	for i in range(-reach, reach + 1):
		var w := float(reach + 1 - absi(i))
		sum += (Vector2(from[L + i]) + Vector2(ways[L + i]) * 0.5) * w
		all += w
	_middles[key] = sum / all
	_eased[key] = reach > 0
	return _middles[key]


## Is there no true corner between border i and the next one? A step of one cell, that turns one way and at once back again, is none.
static func _goes_on(ways: Array[Vector2i], i: int) -> bool:
	var a := ways[i]
	var b := ways[i + 1]
	if a == Vector2i.ZERO or b == Vector2i.ZERO:
		return false
	if a == b:
		return true
	var turn := Vector2(a).cross(b)
	if i + 2 < ways.size() and ways[i + 2] != Vector2i.ZERO and Vector2(b).cross(ways[i + 2]) * turn < 0.0:
		return true
	return i > 0 and ways[i - 1] != Vector2i.ZERO and Vector2(ways[i - 1]).cross(a) * turn < 0.0


## The way the line runs there.
func _way(v: Vector2i, way: Vector2i) -> Vector2:
	_middle(v, way)
	if not _eased[Vector3i(v.x, v.y, way.x * 2 + way.y)]:
		return way
	var after := _after(v, way)
	var before := _before(v, way)
	return (_middle(v + way, after) - _middle(v - before, before)).normalized()


func _span(v: Vector2i, comes: Vector2i, goes: Vector2i) -> Dictionary:
	var c := cfg()
	var p := Vector2(v)
	var q := Vector2(v)
	var dp := Vector2(comes)
	var dq := Vector2(goes)
	if comes != Vector2i.ZERO:
		dp = _way(v - comes, comes)
		p = _middle(v - comes, comes) + dp * _shift(Vector2(v) - Vector2(comes) * 0.5)
	if goes != Vector2i.ZERO:
		dq = _way(v, goes)
		q = _middle(v, goes) + dq * _shift(Vector2(v) + Vector2(goes) * 0.5)
	if comes == Vector2i.ZERO:
		dp = dq
	if goes == Vector2i.ZERO:
		dq = dp
	var pts := PackedVector2Array([p])
	if dp.dot(dq) < 0.9999 or absf((q - p).cross(dp)) > 0.002:
		var pull := p.distance_to(q) * 1.15
		for i in range(1, 8):
			var t := i / 8.0
			var t2 := t * t
			var t3 := t2 * t
			pts.append(p * (2.0 * t3 - 3.0 * t2 + 1.0) + dp * pull * (t3 - 2.0 * t2 + t) + q * (3.0 * t2 - 2.0 * t3) + dq * pull * (t3 - t2))
	pts.append(q)
	var s := _measured(pts, false)
	var tall: Array[float] = [float(c.high), float(c.high)]
	if comes != Vector2i.ZERO and _what(v - comes, comes) == LOW:
		tall[0] = c.low
	if goes != Vector2i.ZERO and _what(v, goes) == LOW:
		tall[1] = c.low
	if comes == Vector2i.ZERO:
		tall[0] = tall[1]
	if goes == Vector2i.ZERO:
		tall[1] = tall[0]
	s["tall"] = tall
	s["from"] = dp
	s["to"] = dq
	s["ends"] = [comes == Vector2i.ZERO, goes == Vector2i.ZERO]
	s["dice"] = hash([v, comes, 41])
	return s


## The joint of two spans lies a little beside the middle of the border, the same for both.
static func _shift(middle: Vector2) -> float:
	return (_dice(hash([middle, 7])) - 0.5) * 0.24


static func _dice(seed_: int) -> float:
	return float(rand_from_seed(seed_)[0] & 0xffff) / 65535.0


static func _measured(pts: PackedVector2Array, closed: bool) -> Dictionary:
	var along := PackedFloat32Array([0.0])
	for i in range(1, pts.size()):
		along.append(along[i - 1] + pts[i].distance_to(pts[i - 1]))
	return {"at": pts, "along": along, "long": along[-1], "closed": closed}


## A place on a line and the way it runs there.
static func place(line: Dictionary, s: float) -> Array:
	var at: PackedVector2Array = line.at
	var along: PackedFloat32Array = line.along
	if line.closed:
		s = fposmod(s, line.long)
	var i := clampi(along.bsearch(s) - 1, 0, at.size() - 2)
	var part := (s - along[i]) / maxf(along[i + 1] - along[i], 1e-5)
	var way := (at[i + 1] - at[i]).normalized()
	if not line.closed:
		if s <= 0.001 and line.has("from"):
			way = line.from
		elif s >= line.long - 0.001 and line.has("to"):
			way = line.to
	# (smoother: towards the way of the neighbour)
	if part < 0.5 and (i > 0 or line.closed):
		var before := (at[i] - at[i - 1 if i > 0 else at.size() - 2]).normalized()
		way = way.lerp(before, 0.5 - part).normalized()
	elif part > 0.5 and (i < at.size() - 2 or line.closed):
		var after := (at[(i + 2) if i < at.size() - 2 else 1] - at[i + 1 if i < at.size() - 2 else 0]).normalized()
		way = way.lerp(after, part - 0.5).normalized()
	return [at[i].lerp(at[i + 1], part), way]


## The rings of islands near a rectangle of cells.
func rings_in(rect: Rect2) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	while not _new_rings.is_empty():
		add_ring(_new_rings.pop_back())
	for r in _rings:
		if (r.box as Rect2).grow(0.5).intersects(rect):
			out.append(r.line)
	return out


## x: how far the nearest line within a cell is from a place, y: how high its stones are there.
static func nearest(lines: KerbLines, p: Vector2) -> Vector2:
	var best := Vector2(FAR, 0.0)
	var c := Vector2i(p.floor())
	for y in 2:
		for x in 2:
			for s: Dictionary in lines.spans_at(c + Vector2i(x, y)):
				best = _nearer(best, p, s.at, s.tall[0], s.tall[1])
	for line in lines.rings_in(Rect2(p, Vector2.ZERO)):
		best = _nearer(best, p, line.at, cfg().high, cfg().high)
	return best


static func _nearer(best: Vector2, p: Vector2, pts: PackedVector2Array, tall0: float, tall1: float) -> Vector2:
	for i in pts.size() - 1:
		var at := Geometry2D.get_closest_point_to_segment(p, pts[i], pts[i + 1])
		if p.distance_to(at) < best.x:
			var part := (i + at.distance_to(pts[i]) / maxf(pts[i].distance_to(pts[i + 1]), 1e-4)) / (pts.size() - 1)
			best = Vector2(p.distance_to(at), lerpf(tall0, tall1, smoothstep(0.15, 0.85, part)))
	return best


## Which side of the kerb the corner points of the half cells lie on: `count` x `count` points from `corner` (cells), half a cell apart.
## Distance to the middle of the stones, the road's side above 0; FAR where no kerb is within NEAR. Empty: there is none at all.
func sides(corner: Vector2i, count: int) -> PackedFloat32Array:
	var job := begin_sides(corner, count)
	while not go_on(job):
		pass
	return job.out


## The same in small pieces: go_on() until it says true, then the job's `out`.
func begin_sides(corner: Vector2i, count: int) -> Dictionary:
	return {"corner": corner, "count": count, "row": -2, "x": corner.x - 2, "near": [] as Array[PackedVector2Array], "out": PackedFloat32Array()}


func go_on(job: Dictionary) -> bool:
	var corner: Vector2i = job.corner
	var count: int = job.count
	var size := (count - 1) * 0.5
	var near: Array[PackedVector2Array] = job.near
	if job.row < ceili(size) + 3:
		var last := corner.x + ceili(size) + 2
		var from: int = job.x
		for x in range(from, mini(from + 6, last + 1)):
			for s: Dictionary in spans_at(Vector2i(x, corner.y + job.row)):
				near.append(s.at)
		job.x = from + 6
		if job.x <= last:
			return false
		job.x = corner.x - 2
		job.row += 1
		if job.row == ceili(size) + 3:
			for line in rings_in(Rect2(corner, Vector2(size, size)).grow(NEAR)):
				var at: PackedVector2Array = line.at
				for i in range(0, at.size() - 1, 8):
					near.append(at.slice(i, i + 9))
			if not near.is_empty():
				var all := PackedFloat32Array()
				all.resize(count * count)
				all.fill(FAR)
				job.out = all
		return false
	var out: PackedFloat32Array = job.out
	job.out = PackedFloat32Array()  # (so that writing into it makes no copy)
	for i in 2:
		if near.is_empty():
			break
		_mark(out, corner, count, near.pop_back())
	job.out = out
	return near.is_empty()


static func _mark(out: PackedFloat32Array, corner: Vector2i, count: int, pts: PackedVector2Array) -> void:
	for i in pts.size() - 1:
		var a := (pts[i] - Vector2(corner)) * 2.0
		var b := (pts[i + 1] - Vector2(corner)) * 2.0
		var d := b - a
		var l := d.length()
		if l < 1e-4:
			continue
		d /= l
		var low := a.min(b) - Vector2.ONE * NEAR * 2.0
		var top := a.max(b) + Vector2.ONE * NEAR * 2.0
		for y in range(maxi(0, ceili(low.y)), mini(count - 1, floori(top.y)) + 1):
			for x in range(maxi(0, ceili(low.x)), mini(count - 1, floori(top.x)) + 1):
				var p := Vector2(x, y) - a
				var t := p.dot(d)
				var off := p - d * clampf(t, 0.0, l)
				var far := off.length() * 0.5
				if far > NEAR:
					continue
				var side := p.dot(Vector2(d.y, -d.x)) * 0.5
				var old := absf(out[y * count + x])
				if far < old - 1e-4 or (far < old + 1e-4 and absf(side) > absf(out[y * count + x]) - 1e-4):
					out[y * count + x] = far if side >= 0.0 else -far


## The joints between the stones along a line: places from 0 to its length.
static func joints(line: Dictionary, dice: int) -> PackedFloat32Array:
	var c := cfg()
	var many := maxi(1, roundi(float(line.long) / float(c.stone)))
	var out := PackedFloat32Array()
	for i in many + 1:
		var s := float(line.long) * i / many
		if i > 0 and i < many:
			s += (_dice(hash([dice, i])) - 0.5) * 2.0 * float(c.vary) * float(line.long) / many
		out.append(s)
	return out
