class_name LandBrooks
extends RefCounted
## The running water of the green country (S4-07; owner, 31 December: "water should travel downhill, potentially even having waterfalls", "Water can also run
## out of mountains"): each river rises at the foot of a mountain or among stones on a hill, runs down the way the land falls, growing as it goes, leaps
## over a ledge where the land is steep, and ends in a pond (LandPonds). It cuts its own valley into the hills (carve). Knee-deep: whoever comes to one wades
## through it, but for its falls, so no way is ever cut and no bridge is needed. Laid after everything else on bare ground; a pure function of the seed.
## --brooks=0 switches them off.

const CHANCE := 0.75  # of a pond having one, if there is room
const TRIES := 9
const MOST := 88  # cells along it
const OUT := 62.0  # cells: no further from its pond
const LEAST := 17  # a shorter one is none
const BANK := 0.85  # cells of pebbles beside the water
const FREE := 2.2  # cells beside the water where nothing else may stand
const VIEW := 4  # cells: no tree stands so near on the side of the camera
const DEEP := 0.80  # how far its bed lies under the land beside it, in levels
const LOOP := 17  # cells along it: two places further from each other than this
const APART := 9.0  # lie at least so far apart, in cells
const FORD := 13  # cells along it: over a road it runs no longer than this, as a ford
const VALLEY := 7.5  # cells from the water until the land is as it would be without it
const LOWER := 1.1  # levels: so much deeper the river cuts in below a fall, at the most
const HIGHER := 2.7  # and so much the land rises above it
const SIZES := Vector2(0.80, 1.14)  # how small and how large a fall of a kind may stand
const KIT := "res://assets/world3d/pieces/wf_kit.json"  # the falls (tools/world3d/pieces/falls.py)
const TO_VIEW := Vector2(0.7071, 0.7071)
const PART := 8
const GREAT := 4.7  # half the breadth of a river that reaches the sea: too much water for a pond
const DEEPEST := 1.32  # how far its bed lies under the land in the channel, in levels: to the hip
const SHALLOWS := 19.0  # cells along it from one of its shallows, where it can be waded, to the next (owner, 31 December: "cross at shallows only")
const WADE := 0.90  # where its bed lies no deeper than this, in levels, one can walk


## A waterfall: one of the pieces of falls.py, on its place.
class Fall:
	var kind := ""
	var at := Vector2.ZERO  # its lip, in the middle of the river
	var way := Vector2.ONE  # down the river
	var size := 1.0
	var spring := false  # it comes out of a mountain
	var info := {}
	var _wings := []

	## Across it (to the right as one looks at it) and down the river from its lip, in cells.
	func side(p: Vector2) -> Vector2:
		var d := p - at
		return Vector2(d.x * way.y - d.y * way.x, d.dot(way))

	func turn() -> float:
		return atan2(way.x, way.y)

	## The rocks with which its cliff runs out into the hill on both sides, lower and lower, each a little further back: [piece, where (x, z of its own space,
	## before its size), size, mirrored]. None with --fallhill=0.
	func wings() -> Array:
		if not LandBrooks.hugged():
			return []
		if _wings.is_empty():
			var rng := RandomNumberGenerator.new()
			rng.seed = hash(Vector2i(at.round())) + 31
			var tall := clampf(float(info.high) / 3.0, 0.62, 1.35)
			for hand: float in [-1.0, 1.0]:
				var x := float(info.wide) * 0.5 - 0.55
				var z := reach_at(hand) * (0.30 if spring else 0.42)
				for k: Array in ([["mk_outcrop_a", 0.66, 1.5], ["mk_outcrop_a", 0.42, 1.25], ["mk_boulder_b", 1.15, 0.9], ["mk_boulder_c", 0.95, 0.0]] if spring else [["mk_outcrop_a", 0.52, 1.25], ["mk_outcrop_a", 0.34, 1.05], ["mk_boulder_a", 0.95, 0.85], ["mk_boulder_c", 0.85, 0.0]]):
					var much: float = k[1] * tall * rng.randf_range(0.90, 1.12)
					_wings.append([k[0], Vector2(hand * (x + rng.randf_range(-0.1, 0.1)), z + rng.randf_range(-0.12, 0.12)), much, rng.randf() < 0.5])
					x += float(k[2]) * lerpf(1.0, tall, 0.7) * rng.randf_range(0.95, 1.15)
					z -= (0.85 if spring else 0.42) * rng.randf_range(0.7, 1.3)
		return _wings

	## How far its rock comes forward at its end (hand: -1 left, 1 right).
	func reach_at(hand: float) -> float:
		return (float(info.reach[1]) + float(info.reach[2])) * 0.5 if hand < 0.0 else (float(info.reach[14]) + float(info.reach[13])) * 0.5

	## Does its rock stand on this place?
	func holds(p: Vector2) -> bool:
		var s := side(p) / size
		for w: Array in ([wings()[0], wings()[4]] if not wings().is_empty() else []):  # (the largest on each side; over the others one steps, or the way round the fall would be shut)
			if ((s - (w[1] as Vector2)) / Vector2(2.1, 1.3) / float(w[2])).length() < 1.0:
				return true
		var x := (s.x / float(info.wide) + 0.5) * 16.0
		if x < 0.4 or x >= 15.6 or s.y < (-3.2 if spring else -1.1):
			return false
		return s.y < float(info.reach[int(x)]) - 0.10

	## Its outline on the land, where no water runs: [place in cells, the way out], a step of about `gap` between them.
	func rim(gap := 0.5) -> Array:
		var out := []
		var half: float = info.wide * 0.5 - 0.3
		var mouth: float = info.half + 0.55
		var back := -0.7 if spring else -1.0
		var turns := [Vector2(-mouth, back), Vector2(-half, back)] if not spring else [Vector2(-half, back)]
		for i in range(1, 15):
			turns.append(Vector2(lerpf(-half, half, (i - 0.5) / 14.0), float(info.reach[i]) - 0.25))
		turns.append(Vector2(half, back))
		if not spring:
			turns.append(Vector2(mouth, back))
		for i in turns.size() - 1:
			var a: Vector2 = turns[i]
			var b: Vector2 = turns[i + 1]
			var many := maxi(1, roundi(a.distance_to(b) * size / gap))
			for k in many:
				var p := a.lerp(b, (k + 0.5) / many)
				if absf(p.x) < mouth + 0.3 and p.y > 0.0:
					continue  # (the pool)
				var away := (b - a).orthogonal().normalized()  # to the left of the way round: outwards
				if away.dot(p - Vector2(0.0, 0.8)) < 0.0:
					away = -away
				out.append([at + _turned(p * size), _turned(away)])
		return out

	func _turned(s: Vector2) -> Vector2:
		return Vector2(way.y, -way.x) * s.x + way * s.y


class Brook:
	var path := PackedVector2Array()  # from the pond up to the spring, a point a cell; (0, 0) is the middle of cell 0, 0
	var half := PackedFloat32Array()  # how wide the water is there, from the middle
	var land := PackedFloat32Array()  # how high the land beside it lies there, in levels (the water stands RollingHills "water" lower)
	var ford := PackedFloat32Array()  # 1 where a road runs through it
	var box := Rect2()
	var parts: Array[Rect2] = []  # of PART stretches each
	var dice := 0.0
	var fall := -1  # it leaps down from point fall + 1 to point fall (-1: nowhere)
	var falls: Array[Fall] = []  # that one, and the one it springs from
	var rock := false  # it comes out of a mountain
	var edge := 4.7  # so far up it the water of its pond begins
	var sea := false  # it runs over a beach into the sea: a great river, many times as broad as a brook
	var broad := 0.0  # so much further than a brook's its water reaches from the middle, at the most
	var up := Vector2.ZERO  # the way into that
	var deep := {}  # the cells of a great river where nobody can stand
	var fords := {}  # its shallows that lead across: number (LandBrooks.number) -> true

	## [how far off the edge of its water a place lies (in it: less than 0), how far up from the pond, how far to the side of its middle (its right looking up: more than 0), how wide the half of it is there]
	func field(p: Vector2, reach := 4.5) -> Vector4:
		var best := Vector4(INF, 0.0, 0.0, 1.0)
		if not box.grow(reach + broad).has_point(p):
			return best
		var near := INF
		for k in parts.size():
			if not parts[k].grow(reach + broad).has_point(p):
				continue
			for i in range(k * PART, mini((k + 1) * PART, path.size() - 1)):
				var a := path[i]
				var b := path[i + 1] - a
				var t := clampf((p - a).dot(b) / b.length_squared(), 0.0, 1.0)
				var d := p - a - b * t
				var far := d.length_squared()
				if far < near:
					near = far
					var w := lerpf(half[i], half[i + 1], t)
					best = Vector4(sqrt(far) - w, i + t, sqrt(far) * signf(b.cross(d)), w)
		return best

	## The same for a river that reaches the sea, whose bed runs on under it: beyond its end `how far up` is less than 0.
	func field_out(p: Vector2) -> Vector4:
		var f := field(p, 12.0)
		if f.x > 12.0 or f.y > 0.02:
			return f
		var way := (path[4] - path[0]).normalized()
		var s := (p - path[0]).dot(way)
		if s >= 0.0:
			return f
		var z := way.cross(p - path[0])
		return Vector4(absf(z) - half[0] + 0.12 * s + maxf(0.0, -9.0 - s), s, z, half[0])

	static func along(a: PackedFloat32Array, s: float) -> float:
		var i := clampi(int(s), 0, a.size() - 2)
		return lerpf(a[i], a[i + 1], clampf(s - i, 0.0, 1.0))

	func place(s: float) -> Vector2:
		var i := clampi(int(s), 0, path.size() - 2)
		return path[i].lerp(path[i + 1], s - i)


static var on := -1

var _gen: WeakRef
var _ponds: WeakRef
var _skirts := {}  # square -> {cell: how far from the rock of a fall}
var _of := {}  # a pond's square -> Brook or null
var _springs := {}  # square -> the river from a mountain, or null
var _cells := {}  # square -> {cell -> 1 water, 2 its bank}
var _lock := Mutex.new()
var _laying := Mutex.new()
var _open := {}  # while one is laid: cell -> what stands there
var _hills: RollingHills  # the land as it would be without rivers


## Do some of them reach the sea? On since the owner approved them (31 December: "1 approved"); --mouths=0 leaves them out.
static var _sea := -1


static func to_sea() -> bool:
	if _sea < 0:
		_sea = int(not "--mouths=0" in OS.get_cmdline_user_args())
	return _sea == 1


## Does the hill run into the cliffs of the falls? Approved by the owner on 1 January 2027 ("Waterfalls approved"); --fallhill=0 leaves it out.
static var _hug := -1


static func hugged() -> bool:
	if _hug < 0:
		_hug = int(not "--fallhill=0" in OS.get_cmdline_user_args())
	return _hug == 1


static func wanted() -> bool:
	if on < 0:
		on = int(not "--brooks=0" in OS.get_cmdline_user_args())
	return on == 1 and LandPonds.wanted()


func _init(gen: WorldGenerator, ponds: LandPonds) -> void:
	_gen = weakref(gen)
	_ponds = weakref(ponds)
	_hills = RollingHills.new(gen)
	_hills.bare = true


## 1 = in a brook, 2 = on its bank, 0 = neither.
func at(c: Vector2i) -> int:
	return cells_in(Vector2i((Vector2(c) / LandPonds.SQUARE).floor())).get(c, 0)


func is_near(c: Vector2i, far: int) -> bool:
	for b in round_(Rect2(Vector2(c), Vector2.ZERO).grow(far)):
		if b.field(Vector2(c)).x < far:
			return true
	return false


## How much of the water at a place is still the river's own where it runs out into the sea: 1 up in the river, 0 out at sea, softly from one to the other
## along it and to its sides. What is left is the sea's (Ground3D hands it to both sheets of water).
static func own_water(b: Brook, p: Vector2) -> float:
	if not b.sea:
		return 0.0
	var f := b.field(p, 14.0)
	if f.x > 14.0:
		return 0.0
	var way := (b.path[4] - b.path[0]).normalized()
	var s := f.y if f.y > 0.05 else minf(0.0, (p - b.path[0]).dot(way))
	var side := f.x if s >= 0.0 else absf((p - b.path[0]).cross(way)) - b.half[0]
	return smoothstep(-7.0, 9.0, s) * (1.0 - smoothstep(-2.4, 1.8, side - 0.10 * maxf(-s, 0.0)))


## The brooks that reach into a stretch of land.
func round_(land: Rect2) -> Array[Brook]:
	var out: Array[Brook] = []
	var a := Vector2i((land.position / LandPonds.SQUARE).floor()) - Vector2i.ONE
	var b := Vector2i((land.end / LandPonds.SQUARE).floor()) + Vector2i.ONE
	for y in range(a.y, b.y + 1):
		for x in range(a.x, b.x + 1):
			var it := brook_of(Vector2i(x, y))
			if it != null and it.box.grow(VALLEY).intersects(land, true):
				out.append(it)
	return out


## The land at a place where it would lie `h` levels high without a river.
func carve(p: Vector2, h: float) -> float:
	for b in round_(Rect2(p, Vector2.ZERO)):
		var f := b.field(p, VALLEY + 2.0)
		if f.x < VALLEY:
			var land := Brook.along(b.land, f.y)
			if b.fall >= 0 and absf(f.y - b.fall) < 7.0:  # behind the rock of a fall the land is a wall, further to its sides a slope
				var s := b.falls[0].side(p)
				var wide := lerpf(1.0, 11.0, smoothstep(3.4, 5.4, absf(s.x)))
				var much := smoothstep(6.5, 4.5, absf(f.y - b.fall))
				var from := -0.42
				if hugged():  # on both sides the hill comes forward round the rock: its end lies in the slope, and only its crest looks out of the grass
					var it := b.falls[0]
					var x := absf(s.x) / it.size
					var end := float(it.info.wide) * 0.5
					var out := smoothstep(float(it.info.half) + 1.0, end + 1.0, x)
					var ahead := it.reach_at(signf(s.x))
					from = lerpf(-0.42, 0.45 * ahead + 0.30 * sin(s.x * 0.9 + b.dice * 40.0), out)
					wide = lerpf(lerpf(1.0, 2.0 + 2.0 * ahead, out), 11.0, smoothstep(end + 1.5, end + 5.0, x))
				land = lerpf(land, lerpf(b.land[b.fall + 1], b.land[b.fall], smoothstep(-0.5, 0.5, (s.y - from * b.falls[0].size) / wide)), much)
			h = lerpf(h, land, 1.0 - smoothstep(0.7, VALLEY, f.x))
	return h


## Do the rocks of a waterfall stand on this cell, or its water come down there? Nobody climbs it.
func is_cliff(c: Vector2i) -> bool:
	for b in round_(Rect2(Vector2(c), Vector2.ZERO)):
		for f in b.falls:
			if f.holds(Vector2(c)):
				return true
	return false


## How far a cell lies from the rock of a waterfall, in cells (9: far): there the land is bare and strewn with stones, then overgrown.
func skirt(c: Vector2i) -> float:
	var square := Vector2i((Vector2(c) / LandPonds.SQUARE).floor())
	_lock.lock()
	var known: Variant = _skirts.get(square)
	_lock.unlock()
	if known == null:
		known = {}
		var land := Rect2(Vector2(square * LandPonds.SQUARE), Vector2.ONE * (LandPonds.SQUARE - 1))
		for b in round_(land.grow(12.0)):
			for f in b.falls:
				for r: Array in f.rim():
					var mid := Vector2i((r[0] as Vector2).round())
					for y in range(-3, 4):
						for x in range(-3, 4):
							var q := mid + Vector2i(x, y)
							if land.has_point(Vector2(q)) or land.end.x == q.x or land.end.y == q.y:
								known[q] = minf(known.get(q, 9.0), Vector2(q).distance_to(r[0]))
		_lock.lock()
		_skirts[square] = known
		_lock.unlock()
	return known.get(c, 9.0)


## Would a tree here stand before a waterfall?
func hides_fall(c: Vector2i) -> bool:
	for b in round_(Rect2(Vector2(c), Vector2.ZERO).grow(4.0)):
		for f in b.falls:
			var s := f.side(Vector2(c)) / f.size
			if absf(s.x) < 5.4 and s.y > -1.6 and s.y < 10.5:
				return true
	return false


## How far the land lies lower at a place because of a brook, in levels (its water stands at RollingHills "water").
func dip(p: Vector2, some: Array[Brook]) -> float:
	var out := 0.0
	for b in some:
		var f := b.field_out(p) if b.sea else b.field(p)
		if f.x > 1.7:
			continue
		var shelf := 0.0
		var pool := 0.0  # deep where a fall strikes
		for it in b.falls:
			pool = maxf(pool, smoothstep(3.6, 1.6, absf(it.side(p).y - float(it.info.foot[2]) * it.size)))
			var z := it.side(p).y / it.size
			if not it.spring and z > -2.4 and z < 0.6:  # before the lip its own rock is the bed
				shelf = smoothstep(-2.4, -1.45, z)
		var riffle := 0.5 + 0.5 * sin(f.y * 0.62 + b.dice * 40.0)  # pools and shallows by turns
		var bed := maxf(lerpf(0.60, DEEP, riffle), 1.05 * pool) * (1.0 if b.rock else lerpf(0.86, 1.0, smoothstep(0.0, 2.5, b.path.size() - 1.0 - f.y)))
		bed = maxf(bed, 1.20 * shelf)
		bed = lerpf(bed, 0.55, minf(1.0, Brook.along(b.ford, f.y) * 1.5))
		if b.sea:
			out = maxf(out, _great_bed(b, f))
			continue
		out = maxf(out, bed * (1.0 - smoothstep(-1.0, 1.25, f.x)))
	return out


## The bed of a great river: a channel that swings from side to side, banks of gravel on the inside of its bends (of sand on the beach) that rise out of the
## water, shallows between them that can be waded, and a bar before its mouth on which the sea breaks.
static func _great_bed(b: Brook, f: Vector4) -> float:
	var broad := smoothstep(1.8, 3.6, f.w)
	var swing := sin(f.y * 0.105 + b.dice * 90.0)
	var across := f.z / maxf(f.w, 0.1)  # -1 to 1
	var ragged := 0.10 * sin(f.y * 0.9 + b.dice * 40.0) + 0.07 * sin(f.y * 2.1 + f.z * 1.3)
	var bed := lerpf(0.66, DEEPEST, smoothstep(-0.5, -2.6, f.x))
	bed = lerpf(bed, 0.80, 1.0 - broad)
	bed = lerpf(bed, 0.50 + 0.035 * sin(f.y * 2.3 + b.dice * 60.0) * cos(f.z * 1.9), minf(1.0, shallow(b, f) * 1.08))
	bed = lerpf(bed, 0.55, minf(1.0, Brook.along(b.ford, f.y) * 1.5))
	var bar := smoothstep(0.34, 0.80, across * signf(swing) + ragged) * smoothstep(0.25, 0.75, absf(swing)) * broad * smoothstep(9.0, 16.0, f.y)
	bed = lerpf(bed, 0.26, bar)
	if f.y < 18.0:  # over the beach: a bank of sand parts it, and where it meets the waves it drops what it has carried
		var bend := 0.30 * signf(b.dice - 0.5)
		var isle := Vector2((f.y - 9.0) / 5.4, (across - bend - 0.022 * signf(bend) * pow(f.y - 9.0, 2.0) * 0.35 - 0.04 * sin(f.y * 1.3 + 2.0)) / (0.21 - 0.012 * absf(f.y - 7.5)))
		bed = lerpf(bed, 0.24, smoothstep(1.35, 0.35, isle.length() + 0.10 * sin(f.y * 1.1 + f.z * 0.9)))
		var small := Vector2((f.y - 14.5) / 2.0, (across + bend * 1.2) / 0.13)
		bed = lerpf(bed, 0.405, smoothstep(1.5, 0.2, small.length()))
		# before the sea a flat of sand, combed by threads of water that part and meet again; the river itself goes out on one side of it
		var flat := exp(-pow((f.y - 5.2 - 0.9 * sin(f.z * 0.6 + b.dice * 9.0)) / 2.5, 4.0)) * smoothstep(0.02, 0.50, across * signf(bend) + 0.05 * sin(f.y * 0.8))
		var thread := sin(f.z * 1.75 + 1.5 * sin(f.y * 0.75 + b.dice * 30.0) + 0.7 * sin(f.y * 1.9 + f.z * 0.4))
		bed = lerpf(bed, lerpf(0.350, 0.500, smoothstep(-0.15, 0.80, thread)) + 0.020 * sin(f.y * 2.7 + f.z * 1.1) + 0.030 * maxf(5.2 - f.y, 0.0), flat)
	return bed * (1.0 - smoothstep(-0.75, lerpf(1.25, 1.7, smoothstep(16.0, 6.0, f.y)), f.x))


## How near a place lies to one of the shallows of a great river, 0 to 1: a bar of gravel that runs across it a little aslant.
static func shallow(b: Brook, f: Vector4) -> float:
	return exp(-pow(from_shallow(b, f) / 3.0, 2.0)) * smoothstep(1.8, 3.6, f.w) * smoothstep(-0.5, 2.5, f.y)


## How far up or down the river from the middle of the nearest one it lies, in cells.
static func from_shallow(b: Brook, f: Vector4) -> float:
	return fposmod(f.y + b.dice * 7.0, SHALLOWS) - SHALLOWS * 0.5 + clampf(f.z / maxf(f.w, 0.1), -1.6, 1.6) * 1.4


static func number(b: Brook, s: float) -> int:
	return floori((s + b.dice * 7.0) / SHALLOWS)


## Is its bed gravel here: a shallow that leads over a great river? (Near the sea all is sand.)
func is_ford(c: Vector2i) -> bool:
	if not to_sea():
		return false
	for b in round_(Rect2(Vector2(c), Vector2.ZERO)):
		if b.sea and not b.fords.is_empty():
			var f := b.field(Vector2(c))
			if f.x < -0.6 and _great_bed(b, f) > 0.475 and f.y > 15.0 and b.fords.has(number(b, f.y)) and shallow(b, f) > 0.62 + 0.25 * _gen.get_ref().cell_random(c, 168):
				return true
	return false


## Does sand rise out of its water here, before its mouth?
func is_spit(c: Vector2i) -> bool:
	for b in round_(Rect2(Vector2(c), Vector2.ZERO)):
		if b.sea:
			var f := b.field(Vector2(c))
			if f.x < 0.0 and f.y < 16.0 and _great_bed(b, f) < 0.375:
				return true
	return false


## Is this cell in the deep of a great river? Nobody walks there (its tile is water).
func is_deep(c: Vector2i) -> bool:
	if not to_sea():
		return false
	for b in round_(Rect2(Vector2(c), Vector2.ZERO)):
		if b.deep.has(c):
			return true
	return false


## Where a great river is too deep to stand. A bank of sand that only deep water leads to counts with it: nobody would get off it again. And if none of its
## shallows led from one bank to the other, it could be waded anywhere.
static func _sound(b: Brook) -> void:
	const NEXT: Array[Vector2i] = [Vector2i.RIGHT, Vector2i.DOWN, Vector2i.LEFT, Vector2i.UP]
	var land := {}  # beside it: cell -> on which side
	var ford := {}
	for y in range(floori(b.box.position.y), ceili(b.box.end.y) + 1):
		for x in range(floori(b.box.position.x), ceili(b.box.end.x) + 1):
			var c := Vector2i(x, y)
			var f := b.field(Vector2(c))
			if f.x >= 1.7:
				continue
			if f.x >= 0.15:
				if f.y > 2.0:  # (before that there is the sea)
					land[c] = signf(f.z)
			elif _great_bed(b, f) > WADE:
				b.deep[c] = true
			else:
				ford[c] = true
	var across := 0
	while not ford.is_empty():  # one stretch of shallow water after another
		var way: Array[Vector2i] = [ford.keys()[0]]
		var been := way.duplicate()
		ford.erase(way[0])
		var banks := {}
		while not way.is_empty():
			var c: Vector2i = way.pop_back()
			for d in NEXT:
				if ford.erase(c + d):
					way.append(c + d)
					been.append(c + d)
				elif land.has(c + d):
					banks[land[c + d]] = true
		if banks.is_empty():
			for c in been:
				b.deep[c] = true
		if banks.has(1.0) and banks.has(-1.0):
			across += 1
			for c in been:
				var f := b.field(Vector2(c))
				if shallow(b, f) > 0.9:
					b.fords[number(b, f.y)] = true
	if across == 0:
		b.deep.clear()


## Is this water where a river runs out into the sea?
func is_open(c: Vector2i) -> bool:
	for b in round_(Rect2(Vector2(c), Vector2.ZERO)):
		if b.sea:
			var f := b.field(Vector2(c))
			if f.x < 0.15 and f.y < 14.0 and _great_bed(b, f) > 0.42:
				return true
	return false


## Near the sea its bed and its banks are sand: does this cell lie there?
func is_sandy(c: Vector2i) -> bool:
	if not to_sea():
		return false
	for b in round_(Rect2(Vector2(c), Vector2.ZERO)):
		if b.sea:
			var f := b.field(Vector2(c))
			if f.x < 0.3 or f.x < BANK and f.y < 19.0 + 5.0 * sin(c.x * 0.7 + c.y * 1.1):
				return true
	return false


func cells_in(square: Vector2i) -> Dictionary:
	_lock.lock()
	var known: Variant = _cells.get(square)
	_lock.unlock()
	if known != null:
		return known
	var gen: WorldGenerator = _gen.get_ref()
	if gen.roads == null or gen.roads._busy:
		return {}
	var out := {}
	var land := Rect2(Vector2(square * LandPonds.SQUARE), Vector2.ONE * (LandPonds.SQUARE - 1))
	for b in round_(land):
		var some := b.box.intersection(land.grow(0.01))
		for y in range(ceili(some.position.y), floori(some.end.y) + 1):
			for x in range(ceili(some.position.x), floori(some.end.x) + 1):
				var c := Vector2i(x, y)
				var d := b.field(Vector2(c)).x
				if d < BANK and out.get(c, 3) > (1 if d < 0.15 else 2):
					out[c] = 1 if d < 0.15 else 2
	_lock.lock()
	if _cells.size() > 4096:
		_cells.clear()
	_cells[square] = out
	_lock.unlock()
	return out


## The brook that runs into the pond of a square, or null.
func brook_of(square: Vector2i) -> Brook:
	_lock.lock()
	var had := _of.has(square)
	var known: Brook = _of.get(square)
	_lock.unlock()
	if had:
		return known
	var gen: WorldGenerator = _gen.get_ref()
	var ponds: LandPonds = _ponds.get_ref()
	if gen.roads == null or gen.roads._busy:
		return null
	_laying.lock()
	var p := ponds.pond_of(square)
	if p == null and to_sea():
		p = _mouth(gen, square)
		for y in range(-2, 3):  # a stretch of coast has one great river
			for x in range(-2, 3):
				if p != null and (x != 0 or y != 0) and _dice_of(gen, square + Vector2i(x, y)) > _dice_of(gen, square):
					var other := _mouth(gen, square + Vector2i(x, y))
					if other != null and Vector2(other.at).distance_to(Vector2(p.at)) < 80.0:
						p = null
	var out: Brook = null
	if p != null:
		var others: Array[Brook] = []  # those from mountains near by go before all else
		for y in range(-2, 3):
			for x in range(-2, 3):
				var it := _from_mountain(gen, ponds, square + Vector2i(x, y)) if x != 0 or y != 0 else null
				if it != null:
					others.append(it)
		out = _from_mountain(gen, ponds, square)
		if out != null and others.any(func(o: Brook) -> bool: return o.dice > out.dice and _meet(o, out)):
			out = null
		if out == null and gen.cell_random(square, 1101) < CHANCE:
			var best := 0.0
			for i in TRIES:
				var b := _lay(gen, ponds, p, square, i, Vector2.INF)
				if b == null or others.any(func(o: Brook) -> bool: return _meet(o, b)):
					continue
				var worth := _worth(b)
				if worth > best:
					best = worth
					out = b
	if out != null and out.sea:
		_sound(out)
	_open.clear()
	_laying.unlock()
	_lock.lock()
	if _of.size() > 8192:
		_of.clear()
	_of[square] = out
	_lock.unlock()
	return out


static func _worth(b: Brook) -> float:
	return 1.0 + b.land[-1] + 6.0 * float(b.rock) + (2.0 + b.falls[0].size * float(b.falls[0].info.high) * 0.4 if b.fall >= 0 else 0.0) + b.path.size() * 0.02


## Would two rivers come too close to each other?
static func _meet(a: Brook, b: Brook) -> bool:
	if not a.box.grow(4.0).intersects(b.box):
		return false
	for i in range(0, a.path.size(), 3):
		if b.field(a.path[i], 9.0).x < 7.5:
			return true
	return false


static func _dice_of(gen: WorldGenerator, square: Vector2i) -> float:
	return gen.cell_random(square, 4190)


## A place in the sea before a green coast where a river could end, in a square without a pond, or null.
static func _mouth(gen: WorldGenerator, square: Vector2i) -> LandPonds.Pond:
	if gen.continent == null or absi(square.x) * LandPonds.SQUARE > 44000:
		return null
	for i in 60:
		var c := square * LandPonds.SQUARE + Vector2i(int(gen.cell_random(square, 4200 + i) * LandPonds.SQUARE), int(gen.cell_random(square, 4300 + i) * LandPonds.SQUARE))
		if not gen.is_ocean(c):
			continue
		for k in 8:
			var way := Vector2.from_angle(k * TAU / 8.0)
			for far in range(3, 13):
				var q := Vector2i((Vector2(c) + way * far).round())
				if gen.is_ocean(q):
					continue
				var land := 0  # so many cells of beach
				while land < 11 and gen.natural_tile(Vector2i((Vector2(q) + way * land).round())) == WorldGenerator.Tile.SAND:
					land += 1
				if land < 9 and LandPonds._free(gen, Vector2i((Vector2(q) + way * (land + 5.0)).round())) and LandPonds._free(gen, Vector2i((Vector2(q) + way * (land + 10.0)).round())):
					var p := LandPonds.Pond.new()
					p.at = Vector2i((Vector2(q) - way * 3.0).round())
					p.wide = land + 9.0  # (to where no sand is near any more)
					p.turn = way.angle()
					p.dice = 0.0
					p.sea = true
					return p
				break
	return null


## The river that comes down to the pond of a square from a mountain, whatever else runs there, or null.
func _from_mountain(gen: WorldGenerator, ponds: LandPonds, square: Vector2i) -> Brook:
	if _springs.has(square):
		return _springs[square]
	var out: Brook = null
	if has_mountain(gen, square):
		var p := ponds.pond_of(square)
		if p != null:
			var i := TRIES
			for to in mountains(gen, p):
				var b := _lay(gen, ponds, p, square, i, to)
				i += 1
				if b != null and b.rock and (out == null or _worth(b) > _worth(out)):
					out = b
	if _springs.size() > 8192:
		_springs.clear()
	_springs[square] = out
	return out


## Is there a mountain behind a square of the ponds, as the viewer sees it?
static func has_mountain(gen: WorldGenerator, square: Vector2i) -> bool:
	if gen.mountains == null:
		return false
	var at_ := Vector2(square * LandPonds.SQUARE)
	for y in range(-50, 40, 9):
		for x in range(-50, 40, 9):
			if gen.mountains.field(at_.x + x, at_.y + y) > gen.mountains.threshold:
				return true
	return false


## Where solid mountain begins behind a pond, as the viewer sees it: up to three places a river could come from, those first to which the way lies open
## (`clear`: only those).
static func mountains(gen: WorldGenerator, p: LandPonds.Pond, clear := false) -> Array[Vector2]:
	var out: Array[Vector2] = []
	var shut: Array[Vector2] = []
	if gen.mountains == null:
		return out
	for k: int in [0, 1, -1, 2, -2, 3, -3]:
		var way := (-TO_VIEW).rotated(k * 0.22)
		var some := false
		for far in range(16, int(OUT), 12):  # (nothing but a look whether any mountain is about)
			var q := Vector2(p.at) + way * far
			some = some or gen.mountains.field(q.x, q.y) > gen.mountains.threshold - 0.25
		if not some:
			continue
		var open_ := true
		for far in range(int(p.wide) + 3, int(OUT), 2):
			var q := Vector2(p.at) + way * far
			var c := Vector2i(q.round())
			if gen.natural_tile(c) == WorldGenerator.Tile.ROCK:
				if far > p.wide + LEAST:
					(out if open_ else shut).append(q)
				break
			if open_ and not (LandPonds._free(gen, c, true) or gen.natural_tile(Vector2i((q + way * 4.0).round())) == WorldGenerator.Tile.ROCK):
				open_ = false
				if clear:
					break
	if not clear:
		out.append_array(shut)
	return out.slice(0, 3)


func _lay(gen: WorldGenerator, ponds: LandPonds, p: LandPonds.Pond, square: Vector2i, i: int, to: Vector2) -> Brook:  # to: the mountain it shall come from (INF: from wherever the land rises)
	var dice := gen.cell_random(square, 1110 + i)
	var way := (gen.cell_random(square, 1120) + i * 0.382) * TAU if to == Vector2.INF else (to - Vector2(p.at)).angle()
	var b := Brook.new()
	b.dice = dice
	if p.sea:  # straight up the beach
		way = p.turn + (dice - 0.5) * 0.5
	b.sea = p.sea
	var at_ := Vector2(p.at) + Vector2.from_angle(way) * (0.0 if p.sea else p.wide * 0.45)
	var high := PackedFloat32Array()
	var top := 0.0
	var wade := 0  # so many points a road has lain in its way
	for s in MOST:
		var turn := way + (0.70 * sin(s * 0.23 + dice * 90.0) + 0.35 * sin(s * 0.41 + dice * 210.0)) * smoothstep(0.0, 9.0, s)
		var w := maxf(1.50 - 0.012 * s, 0.72) + 0.16 * sin(s * 0.55 + dice * 33.0)
		if p.sea:  # it swings in wide bends
			turn = way + 0.62 * sin(s * 0.105 + dice * 90.0) * smoothstep(4.0, 16.0, s)
			w = GREAT + 0.45 * sin(s * 0.21 + dice * 33.0)
		var inside := p.depth(Vector2i(at_.round())) > -2.0
		if inside and s > (p.wide + 6.0 if p.sea else 12.0) or at_.distance_to(p.at) > OUT:
			break
		var back := false  # it has turned back to where it runs lower already: the land between could only be a wall
		for k in s - LOOP:
			back = back or b.path[k].distance_squared_to(at_) < APART * APART
		if back:
			break
		var road := false
		if not inside and not _free(gen, ponds, p, at_, w + FREE, false, 7.0 if to == Vector2.INF else -40.0):
			road = _free(gen, ponds, p, at_, w + FREE, true, 7.0 if to == Vector2.INF else -40.0) and s > 8
		if road:
			wade += 1
			if wade > (FORD * 2 if p.sea else FORD):
				break
		elif not inside and not _free(gen, ponds, p, at_, w + FREE, false, 7.0 if to == Vector2.INF else -40.0):
			b.up = _to_rock(gen, at_) if s >= LEAST else Vector2.ZERO
			b.rock = b.up != Vector2.ZERO
			break
		var h := _hills.slope(at_)
		if h < top - (0.35 if to == Vector2.INF else 1.6) and s > LEAST:  # (over the hill)
			break
		top = maxf(top, h)
		b.path.append(at_)
		b.half.append(w + (2.0 * smoothstep(12.0, 1.0, s) if p.sea else 0.0))  # (it spreads over the beach)
		b.ford.append(float(road))
		wade = wade if road else 0
		high.append(h)
		var next := at_ + Vector2.from_angle(turn)
		if p.sea and p.depth(Vector2i(next.round())) <= -2.0:  # (it finds its way round what stands before it)
			for off: float in [0.0, 0.3, -0.3, 0.6, -0.6, 0.9, -0.9]:
				var q := at_ + Vector2.from_angle(turn + off)
				if _free(gen, ponds, p, q + Vector2.from_angle(turn + off) * 2.0, w + FREE):
					next = q
					way += off * 0.6
					break
		at_ = next
		# it is followed up the way the land climbs
		var up := Vector2(_hills.slope(at_ + Vector2(2.5, 0.0)) - _hills.slope(at_ - Vector2(2.5, 0.0)), _hills.slope(at_ + Vector2(0.0, 2.5)) - _hills.slope(at_ - Vector2(0.0, 2.5)))
		if gen.mountains != null:
			up += Vector2(gen.mountains.field(at_.x + 3.0, at_.y) - gen.mountains.field(at_.x - 3.0, at_.y), gen.mountains.field(at_.x, at_.y + 3.0) - gen.mountains.field(at_.x, at_.y - 3.0)) * 4.0
		if p.sea and s > 5:  # (far hills draw it too)
			up += Vector2(_hills.slope(at_ + Vector2(9.0, 0.0)) - _hills.slope(at_ - Vector2(9.0, 0.0)), _hills.slope(at_ + Vector2(0.0, 9.0)) - _hills.slope(at_ - Vector2(0.0, 9.0))) * 0.5
		if to != Vector2.INF:
			way += clampf(angle_difference(way, (to - at_).angle()), -0.12, 0.12)
		elif up.length() > 0.02 and s > 5:
			way += clampf(angle_difference(way, up.angle()), -0.16, 0.16)
	var n := b.path.size()
	if b.ford.size() > 0 and b.ford[n - 1] > 0.0:  # (it does not end in a road)
		b.rock = false
		while n > 0 and b.ford[n - 1] > 0.0:
			n -= 1
		b.path.resize(n)
		high.resize(n)
	if not b.rock:  # (it met something: its spring lies a little before that, on the highest place)
		while n > 0 and (n > b.path.size() - 2 or high[n - 1] < top - 0.12):
			n -= 1
	if n < (30 if p.sea else LEAST + int(p.wide * 0.5)):
		return null
	b.path.resize(n)
	b.half.resize(n)
	b.ford.resize(n)
	high.resize(n)
	var low := INF
	for k in range(n - 1, -1, -1):  # it never runs uphill
		low = minf(low, high[k])
		high[k] = low * smoothstep(3.0, 8.0, k)
	if p.sea:
		for round_ in 14:  # wide bends, no corners
			var was := b.path.duplicate()
			for k in range(1, n - 1):
				b.path[k] = was[k] * 0.5 + (was[k - 1] + was[k + 1]) * 0.25
		for k in range(1, n):  # it comes down slowly
			high[k] = minf(high[k], maxf(high[k - 1], 0.055 * maxf(k - 9.0, 0.0)))
		for k in n:  # it has gathered its water on the way
			b.half[k] *= lerpf(0.26, 1.0, smoothstep(0.0, minf(26.0, n * 0.5), n - 1.0 - k))
			b.broad = maxf(b.broad, b.half[k] - 1.6)
	else:
		_leap(gen, ponds, p, b, high)
	b.land = high
	_spring(gen, b)
	n = b.path.size()
	for k in (0 if p.sea else mini(n, 12)):
		if p.depth(Vector2i(b.path[k].round())) <= 0.0:
			b.edge = k
			break
	b.box = Rect2(b.path[0], Vector2.ZERO)
	for k in n:
		b.box = b.box.expand(b.path[k])
		if k % PART == 0 and k < n - 1:
			b.parts.append(Rect2(b.path[k], Vector2.ZERO))
		if b.parts.size() > 0:
			b.parts[-1] = b.parts[-1].expand(b.path[k])
			if k % PART == 0 and b.parts.size() > 1:
				b.parts[-2] = b.parts[-2].expand(b.path[k])
	b.box = b.box.grow(4.5 + b.broad)
	return b


static var _kit := {}


static func kit() -> Dictionary:
	if _kit.is_empty():
		_kit = JSON.parse_string(FileAccess.get_file_as_string(KIT))
	return _kit


static func _fall(kind: String, at_: Vector2, way: Vector2, size: float) -> Fall:
	var f := Fall.new()
	f.kind = kind
	f.at = at_
	f.way = way
	f.size = size
	f.info = kit()[kind]
	return f


## Where a river comes down fast and towards the viewer it comes down at once, over a cliff. The land above it rises a little for that, and below it the
## river cuts in deeper. Which kind of fall it is goes by how much there is to fall, and by the dice.
func _leap(gen: WorldGenerator, ponds: LandPonds, p: LandPonds.Pond, b: Brook, high: PackedFloat32Array) -> void:
	const FAR := 7
	var level := Iso3D.up_of_px(Heights.level_px())
	var n := high.size()
	var best := 0.0
	var way := Vector2.ZERO
	var kinds := kit().keys().filter(func(k: String) -> bool: return k not in ["wf_spring", "wf_burst"])
	kinds.sort_custom(func(x: String, y: String) -> bool: return float(kit()[x].high) > float(kit()[y].high))
	var lowest := float(kit()[kinds[-1]].high) / level * SIZES.x
	for k in range(18, n - 5):
		var down := (b.path[k - 4] - b.path[k + 3]).normalized()
		var to_view := down.dot(TO_VIEW)
		if to_view < 0.80:
			continue
		var worth := (high[mini(k + FAR, n - 1)] - high[k - FAR] + 0.6) * to_view
		if worth <= best:
			continue
		var open_ := true
		for x in range(-5, 6):  # room for the cliff
			for z in range(-2, 5):
				var c := Vector2i((b.path[k] + Vector2(down.y, -down.x) * x + down * z).round())
				if open_ and not LandPonds._free(gen, c) or ponds.pond_at(c) != null:
					open_ = false
		if open_:
			best = worth
			b.fall = k
			way = _to_viewer(down)
	if b.fall < 0:
		return
	var k := b.fall
	var foot := high[k - FAR]
	var lip := high[mini(k + FAR, n - 1)]
	var room := lip - foot + HIGHER + minf(LOWER, foot)
	var fit := kinds.filter(func(x: String) -> bool: return float(kit()[x].high) / level * SIZES.x <= room)
	if fit.is_empty() or lowest > room:
		b.fall = -1
		return
	var kind: String = fit[int(fposmod(b.dice * 7.31, 1.0) * minf(fit.size(), 3.0))]
	var tall := float(kit()[kind].high) / level
	var size := lerpf(SIZES.x, minf(SIZES.y, room / tall), 0.45 + 0.55 * fposmod(b.dice * 13.7, 1.0))
	var more := tall * size - (lip - foot)
	if more > 0.0:
		foot -= minf(minf(more * 0.4, LOWER), foot)
	else:
		foot -= more * 0.5
	lip = foot + tall * size
	for i in n:
		high[i] = minf(high[i], foot) if i <= k - FAR else (foot if i <= k else maxf(high[i], lip))
	var f := _fall(kind, b.path[k] + way * 0.35, way, size)
	for i in range(k - 10, mini(k + 8, n)):  # it runs straight on to the fall and away from it
		b.path[i] = b.path[i].lerp(b.path[k] - way * (i - k), smoothstep(0.0, 1.0, minf((i - k + 10) / 5.0, (k + 8 - i) / 4.0)))
	_widen(b, f, k - 0.35)
	b.falls.append(f)


## A fall is made to be seen from the front: seen from the side its water would slant and end in the air.
static func _to_viewer(way: Vector2) -> Vector2:
	return TO_VIEW.rotated(clampf(TO_VIEW.angle_to(way), -0.27, 0.27))


## At a fall the water is as broad as its piece has it, in the pool below broader.
static func _widen(b: Brook, f: Fall, lip: float) -> void:
	var foot := float(f.info.foot[2]) * f.size
	for i in range(maxi(int(lip - foot - 7.0), 5), b.path.size()):
		var z := lip - i
		var want := float(f.info.half) * f.size + (0.9 * smoothstep(0.3, 1.4, z) if z > 0.0 else 0.05)
		b.half[i] = lerpf(b.half[i], want, smoothstep(foot + 6.0, foot + 1.5, z) * smoothstep(-5.0, -1.5, z))


## Where it comes out of a mountain that looks at the viewer it bursts out of a cleft, well over the ground, and falls.
func _spring(gen: WorldGenerator, b: Brook) -> void:
	if not b.rock:
		return
	var n := b.path.size()
	var way := -b.up
	if (b.path[n - 7] - b.path[n - 1]).normalized().dot(way) < 0.35 or b.fall > n - 16:
		b.rock = false
		return
	way = _to_viewer(way)
	var f := _fall("wf_burst" if b.fall >= 0 else "wf_spring", b.path[n - 1] - way * 0.8, way, lerpf(0.88, 1.15, fposmod(b.dice * 5.3, 1.0)))
	f.spring = true
	for i in range(n - 7, n):
		b.path[i] = b.path[i].lerp(b.path[n - 1] + way * (n - 1 - i), smoothstep(0.0, 1.0, (i - n + 7) / 3.0))
	_widen(b, f, n - 0.2)
	b.falls.append(f)


## The way to where solid mountain begins, close by and behind this place as the viewer sees it, or nothing.
static func _to_rock(gen: WorldGenerator, at_: Vector2) -> Vector2:
	for far: float in [2.5, 3.5, 4.5, 5.5]:
		for off: float in [0.0, 0.22, -0.22, 0.44, -0.44, 0.66, -0.66]:
			var way := (-TO_VIEW).rotated(off)
			if gen.natural_tile(Vector2i((at_ + way * far).round())) == WorldGenerator.Tile.ROCK and gen.natural_tile(Vector2i((at_ + way * (far + 2.0)).round())) == WorldGenerator.Tile.ROCK:
				return way
	return Vector2.ZERO


## Nothing but open ground within `far` cells of a place. roads: these may lie there.
func _free(gen: WorldGenerator, ponds: LandPonds, p: LandPonds.Pond, at_: Vector2, far: float, roads := false, edge := 7.0) -> bool:
	for y in range(floori(at_.y - far), ceili(at_.y + far) + 1):
		for x in range(floori(at_.x - far), ceili(at_.x + far) + 1):
			var c := Vector2i(x, y)
			if Vector2(c).distance_squared_to(at_) > far * far:
				continue
			var is_: Variant = _open.get(c)
			if is_ == null:  # 0 taken, 1 a road, 2 open, 3 the sand of a beach (each cell is looked at many times over)
				is_ = 2 if LandPonds._free(gen, c) else (1 if LandPonds._free(gen, c, true) else (3 if LandPonds._free(gen, c, false, true) else 0))
				_open[c] = is_
			if is_ == 0 or is_ == 1 and not roads or is_ == 3 and not p.sea:
				return false
	var near := Vector2(p.at).distance_squared_to(at_)  # each keeps to the land of its own pond, so no two rivers meet; one from a mountain up to the very border
	var square := Vector2i((at_ / LandPonds.SQUARE).floor())
	for y in range(-1, 2):
		for x in range(-1, 2):
			var other := ponds.pond_of(square + Vector2i(x, y))
			if other != null and other != p and (Vector2(other.at).distance_to(at_) < sqrt(near) + edge or Vector2(other.at).distance_to(at_) < other.wide * 1.35 + far + 3.0):
				return false
	return true
