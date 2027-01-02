class_name FishLife
extends RefCounted
## How the fish of the waters move (shown by FishLayer): in a river they stand with their heads against the current and drift from one place to the next, in still water they go about in
## schools; near the hero's feet or where his float strikes they bend and dart off, and come back when it is quiet. Only to look at: the game knows nothing of them, and what he catches
## is not one of these. Numbers in data/world3d/fish.json. Places are in cells of the world, where cell (x, y) reaches from x to x + 1.

const ABOUT := "res://data/world3d/fish.json"
const GRID := 2.0  # places to a cell where the water is sounded
const CALM := 0.9  # cells a second

static var _about := {}


class Fish:
	var kind := ""
	var water := ""  # river, stream, lake ...
	var at := Vector2.ZERO
	var head := 0.0  # which way it looks, radians (0 = along x, as Vector2.from_angle)
	var speed := 0.0  # through the water
	var size := 1.0  # its length
	var beat := 0.0  # of its tail, radians
	var swing := 0.0  # how hard it beats, 0 to 1
	var bend := 0.0  # which way it is bent, -1 to 1
	var low := 0.5  # how far down between the face and the bed it likes to be
	var up := 0.0  # height of its middle
	var under := 0.0  # water over its back
	var there := 0.0  # 0 to 1: how far it has come up out of the deep
	var goal := Vector2.ZERO
	var school := 0
	var slot := Vector2.ZERO  # its place in the school: behind the first of them, and to its side
	var fright := 0.0  # seconds left
	var wait := 0.0
	var dice := 0.0
	var gone := false
	var leap := 0.0  # seconds since it left the water
	var fly := 0.0  # how fast it rises
	var pitch := 0.0
	var splash := 0.0  # it breaks the face just now (FishLayer makes the drops)


var fish: Array[Fish] = []
var sound := Callable()  # (place) -> [height of the face, water over the bed, current (Vector2), kind of water], [] on land
var in_the_way := Callable()  # (place) -> bool: a stone
var rng := RandomNumberGenerator.new()
var _known := {}  # Vector2i (place x GRID) -> what `sound` said
var _look := 0.0
var _schools := 0
var _mid := Vector2.INF
var _want := 0  # how many there are to be here
var _drawn_at := Vector2.INF  # where that was drawn


static func about() -> Dictionary:
	if _about.is_empty():
		_about = JSON.parse_string(FileAccess.get_file_as_string(ABOUT))
	return _about


func water_at(p: Vector2) -> Array:
	var k := Vector2i((p * GRID).floor())
	var known: Variant = _known.get(k)
	if known == null:
		known = sound.call((Vector2(k) + Vector2(0.5, 0.5)) / GRID)
		if not (known as Array).is_empty() and in_the_way.is_valid() and in_the_way.call((Vector2(k) + Vector2(0.5, 0.5)) / GRID):
			known = []
		_known[k] = known
	return known


func forget() -> void:
	_known.clear()


## `mid`: where the picture's middle is; `seen`: (place) -> bool, is it in the picture (new ones come from outside, or rise slowly); `feared`: places they keep away from: [place, how far, how hard]
func step(delta: float, mid: Vector2, feared: Array, at_once := false) -> void:
	var a := about()
	if _mid == Vector2.INF or mid.distance_to(_mid) > 30.0:
		fish.clear()
		_known.clear()
		at_once = true
		_look = 0.0
	elif _known.size() > 6000:
		_known.clear()
	_mid = mid
	_look -= delta
	if _look <= 0.0:
		_look = 0.6
		_settle(mid, at_once)
	for f in fish:
		_swim(f, delta, feared, a)
		if off_picture(f.at - mid) > 1.3:  # (well out of the picture: nobody sees one go)
			f.gone = true
	fish = fish.filter(func(f: Fish) -> bool: return not f.gone)


## The picture of a phone is narrow and looks far over the ground: how far out a place lies in it, 1 = at the end of where they live.
static func off_picture(d: Vector2) -> float:
	var r: Array = about().reach
	return Vector2((d.x - d.y) * 0.7071 / float(r[0]), (d.x + d.y) * 0.7071 / float(r[1])).length()


static func _out(p: Vector2) -> Vector2:
	var r: Array = about().reach
	return Vector2(p.x * float(r[0]) + p.y * float(r[1]), p.y * float(r[1]) - p.x * float(r[0])) * 0.7071


## New ones where there is water for them.
func _settle(mid: Vector2, at_once: bool) -> void:
	var a := about()
	if _drawn_at == Vector2.INF or mid.distance_to(_drawn_at) > 16.0:
		_drawn_at = mid
		_want = mini(int(a.often[rng.randi() % (a.often as Array).size()]), int(a.most))
	for t in (140 if at_once else 4):
		if fish.size() >= _want:
			return
		var p := mid + _out(Vector2.from_angle(rng.randf() * TAU) * sqrt(rng.randf()) * (1.0 if at_once else 1.2))
		var w := water_at(p)
		if w.is_empty() or not a.waters.has(w[3]) or _crowded(p, float(a.waters[w[3]].get("apart", a.apart))):  # (the schools keep away from each other)
			continue
		var here: Dictionary = a.waters[w[3]]
		if float(w[1]) > float(here.get("shelf", 9.0)) and rng.randf() < 0.75:  # (by the sea they keep to the light water before the beach)
			continue
		var many := 0
		for f in fish:
			many += int(f.water == w[3])
		if many >= int(here.many):
			continue
		var kind := _one_of(here.kinds, float(w[1]))
		if kind == "":
			continue
		var s: Dictionary = a.species[kind]
		_schools += 1
		var head := (-(w[2] as Vector2)).angle() if (w[2] as Vector2).length() > 0.05 else rng.randf() * TAU
		for i in rng.randi_range(int(s.school[0]), int(s.school[1])):
			var q := p if i == 0 else p + Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(0.5, 1.5) * (0.6 + 0.6 * float(s.long))
			var v := water_at(q)
			if v.is_empty() or float(v[1]) < float(s.deep) or fish.size() >= _want or many >= int(here.many) or _crowded(q, float(s.long) * 0.55):
				continue
			many += 1
			var f := Fish.new()
			f.kind = kind
			f.water = w[3]
			f.at = q
			f.goal = q
			f.head = head + rng.randf_range(-0.35, 0.35)
			f.size = float(s.long) * float(here.get("size", 1.0)) * rng.randf_range(0.80, 1.10)
			f.low = float(s.low) * rng.randf_range(0.9, 1.0) if s.has("low") else rng.randf_range(0.25, 0.60)
			f.beat = rng.randf() * TAU
			f.dice = rng.randf()
			f.school = _schools
			f.slot = Vector2(-0.55 * ((i + 1) / 2) - 0.15 * rng.randf(), (0.42 + 0.12 * rng.randf()) * ((i + 1) / 2) * (1 if i % 2 == 0 else -1)) * f.size if i < 5 else Vector2(-0.6 * ((i + 1) / 2 - 2) - 0.3, rng.randf_range(-0.5, 0.5)) * f.size
			f.wait = rng.randf_range(0.5, 4.0)
			f.there = 1.0 if at_once else 0.0
			f.up = _depth_of(f, v)
			fish.append(f)


func _crowded(p: Vector2, far: float) -> bool:
	return fish.any(func(f: Fish) -> bool: return f.at.distance_to(p) < far)


func _one_of(kinds: Dictionary, deep: float) -> String:
	var sum := 0.0
	for f in fish:  # (what is not there yet comes sooner)
		if kinds.has(f.kind):
			kinds = kinds.duplicate()
			kinds[f.kind] = float(kinds[f.kind]) * 0.6 if float(kinds[f.kind]) > 0.5 else 0.0  # (one of the rare ones is enough)
	for k: String in kinds:
		sum += float(kinds[k]) if deep >= float(about().species[k].deep) else 0.0
	var dice := rng.randf() * sum
	for k: String in kinds:
		if deep >= float(about().species[k].deep):
			dice -= float(kinds[k])
			if dice <= 0.0:
				return k
	return ""


func _depth_of(f: Fish, w: Array) -> float:
	var half := f.size * float(about().species[f.kind].half)
	var deep := float(w[1])
	f.under = clampf(lerpf(half + 0.03, maxf(deep - half, half + 0.03), f.low), half + 0.03, maxf(half + 0.03, float(about().waters[f.water].get("down", 0.48))))
	return float(w[0]) - f.under


func _swim(f: Fish, delta: float, feared: Array, a: Dictionary) -> void:
	var s: Dictionary = a.species[f.kind]
	var w := water_at(f.at)
	if w.is_empty():  # (the land changed, or it was pushed out)
		f.gone = true
		return
	f.there = minf(1.0, f.there + delta / 1.6)
	if f.leap > 0.0:
		_leap(f, delta, w)
		return
	if s.has("leaps") and f.fright <= 0.0 and f.there >= 1.0 and rng.randf() < delta * float(s.leaps) / 60.0 and float(w[1]) > float(s.deep) + 0.1:  # leaps: how often in a minute
		var way := Vector2.from_angle(f.head)
		var end := water_at(f.at + way * 1.2)
		if not end.is_empty() and float(end[1]) >= float(s.deep):
			f.leap = 0.001
			f.fly = 2.3 + 0.5 * f.dice
			f.speed = 1.5
	var current: Vector2 = w[2]
	# what frightens it
	for q: Array in feared:
		var off: Vector2 = f.at - q[0]
		var far := off.length() / float(a.waters[f.water].get("fear", 1.0))
		if far < float(q[1]) and (f.fright <= 0.0 or far < float(q[1]) * 0.5 and f.speed < 1.2):
			var way := off.normalized() if off.length() > 0.05 else Vector2.from_angle(f.head)
			f.goal = _flight(f.at, way, 3.6 + 1.5 * f.dice)
			f.fright = rng.randf_range(a.startled[0], a.startled[1])
			f.speed = maxf(f.speed, float(a.dart) * float(q[2]) * (0.8 + 0.4 * f.dice))
			f.wait = 0.0
	f.fright = maxf(0.0, f.fright - delta)
	f.wait -= delta
	var to := f.goal - f.at
	var still := current.length() < 0.05
	var pace := float(s.pace) * (0.75 + 0.5 * f.dice)
	if f.fright <= 0.0 and (to.length() < 0.25 + f.size * 0.25 or f.wait < -14.0):  # there: it stays a while, or goes on
		if f.wait < 0.0:
			f.goal = _next(f, s, current)
			f.wait = rng.randf_range(0.3, 1.5) if still else rng.randf_range(2.0, 7.0)
			to = f.goal - f.at
	# where it looks and how fast it goes
	var want := 0.0
	var aim := f.head
	if f.fright > 0.0 and to.length() > 0.3:
		want = float(a.dart) * 0.35 * smoothstep(0.0, 0.8, f.fright)
		aim = to.angle()
	elif still:
		want = pace if to.length() > 0.2 else pace * 0.25
		aim = to.angle() if to.length() > 0.2 else f.head
		var first := _first_of(f)
		if first != null and first.fright <= 0.0:  # with the one that leads them
			var place := first.at + f.slot.rotated(first.head) - f.at
			var behind := place.dot(Vector2.from_angle(first.head))
			want = clampf(first.speed + behind * 0.9, pace * 0.15, pace * 1.9)
			aim = lerp_angle(first.head, place.angle(), clampf(place.length() * 0.9 - 0.15, 0.0, 0.85) if behind > -0.3 else 0.0)
			f.goal = f.at
			f.wait = 1.0
	else:  # in a river: as fast as the water to stay, a little faster or slower to go up or down, across with its nose still into the current
		var hold := -current + to.limit_length(1.0) * pace
		want = hold.length()
		aim = hold.angle()
	# its school: near the others, not on top of them, the same way
	var push := Vector2.ZERO
	for g in fish:
		if g == f:
			continue
		var off := f.at - g.at
		var far := off.length()
		var room := (f.size + g.size) * 0.40
		if far < room and far > 0.001:
			push += off / far * (1.0 - far / room) * 0.9
	# no farther than the water goes
	var ahead := Vector2.from_angle(f.head)
	for k: float in [0.55, 1.1]:
		var n := water_at(f.at + ahead * (f.size * 0.5 + k * (0.5 + f.speed * 0.25)))
		if n.is_empty() or float(n[1]) < float(s.deep):
			var l := water_at(f.at + ahead.rotated(-0.9) * (f.size * 0.5 + k))
			var r := water_at(f.at + ahead.rotated(0.9) * (f.size * 0.5 + k))
			var dl := 0.0 if l.is_empty() else float(l[1])
			var dr := 0.0 if r.is_empty() else float(r[1])
			aim = f.head + (1.3 if dr > dl else -1.3)
			if f.fright <= 0.0:
				f.goal = _next(f, s, current)
			want = maxf(want * 0.7, pace * 0.8)
			break
	var turn := wrapf(aim - f.head, -PI, PI)
	var quick := (15.0 if f.fright > 0.0 else 2.2) / (0.6 + 0.5 * f.size)
	var turned := clampf(turn, -quick * delta, quick * delta) if absf(turn) > 0.02 else 0.0
	f.head = wrapf(f.head + turned * clampf(absf(turn) * 2.0, 0.15, 1.0), -PI, PI)
	f.bend = lerpf(f.bend, clampf(turn * 1.1, -1.0, 1.0), 1.0 - exp(-delta * (14.0 if f.fright > 0.0 else 4.0)))
	f.speed = lerpf(f.speed, want, 1.0 - exp(-delta * (1.6 if f.speed > want else 3.0)))
	var go := (Vector2.from_angle(f.head) * f.speed * (1.0 if f.fright <= 0.0 else clampf(1.3 - absf(turn) * 0.6, 0.15, 1.0)) + current + push * 0.5) * delta  # (first it bends round, then it is off)
	var n := water_at(f.at + go)
	if n.is_empty() or float(n[1]) < float(s.deep) * 0.8:  # along the edge instead
		go = Vector2.ZERO
		for side: float in [0.7, -0.7, 1.4, -1.4]:
			var q := Vector2.from_angle(f.head + side) * f.speed * 0.5 * delta
			var m := water_at(f.at + q)
			if not m.is_empty() and float(m[1]) >= float(w[1]) * 0.98:
				go = q
				break
		f.speed *= exp(-delta * 4.0)
	f.at += go
	var hard := clampf(f.speed / maxf(f.size, 0.3) / 2.2, 0.0, 1.0)
	f.swing = lerpf(f.swing, 0.20 + 0.80 * hard, 1.0 - exp(-delta * 5.0))
	f.beat = fmod(f.beat + delta * (3.2 + 15.0 * hard) / (0.7 + 0.4 * f.size), TAU * 64.0)
	f.pitch = lerpf(f.pitch, 0.0, 1.0 - exp(-delta * 5.0))
	f.up = lerpf(f.up, _depth_of(f, water_at(f.at) if not n.is_empty() else w), 1.0 - exp(-delta * 2.0))


## Out of the water in a bow and in again.
func _leap(f: Fish, delta: float, w: Array) -> void:
	var was := f.up
	f.leap += delta
	f.fly -= 6.5 * delta
	f.up += f.fly * delta
	var go := Vector2.from_angle(f.head) * f.speed * delta
	if not water_at(f.at + go).is_empty():
		f.at += go
	f.pitch = atan2(f.fly, f.speed)
	f.beat = fmod(f.beat + delta * 20.0, TAU * 64.0)
	f.swing = 0.7
	var face := float(w[0])
	if (was < face) != (f.up < face):
		f.splash = 1.0
	if f.fly < 0.0 and f.up < face - f.size * 0.2 - 0.05:
		f.leap = 0.0
		f.goal = f.at + go.normalized()
		f.wait = 1.0


## The one that leads its school (null: itself, or it has lost them).
func _first_of(f: Fish) -> Fish:
	for g in fish:
		if g.school == f.school:
			return g if g != f and g.at.distance_to(f.at) < 5.0 else null
	return null


## Away from there, where the water goes on.
func _flight(from: Vector2, way: Vector2, far: float) -> Vector2:
	var best := from + way
	var most := -1.0
	for k: float in [0.0, 0.5, -0.5, 1.0, -1.0, 1.5, -1.5]:
		var d := way.rotated(k)
		var got := 0.0
		while got < far:
			var w := water_at(from + d * (got + 0.5))
			if w.is_empty() or float(w[1]) < 0.22:
				break
			got += 0.5
		if got - absf(k) * 0.6 > most:
			most = got - absf(k) * 0.6
			best = from + d * maxf(got - 0.3, 0.2)
	return best


## Where it goes next: a few cells on, where it is deep enough; the others of its school the same way.
func _next(f: Fish, s: Dictionary, current: Vector2) -> Vector2:
	var mid := Vector2.ZERO
	var n := 0
	for g in fish:
		if g.school == f.school and g != f:
			mid += g.at
			n += 1
	var still := current.length() < 0.05
	var best := f.at
	var most := -INF
	for t in 7:
		var q := f.at + (Vector2.from_angle(f.head + rng.randf_range(-1.1, 1.1)) * rng.randf_range(1.5, 4.0) if still else Vector2.from_angle(rng.randf() * TAU) * rng.randf_range(0.5, 2.4))
		var w := water_at(q)
		if w.is_empty() or float(w[1]) < float(s.deep) or w[3] != f.water:
			continue
		var shelf := float(about().waters[f.water].get("shelf", 9.0))
		var score := minf(float(w[1]), 0.7) - maxf(0.0, float(w[1]) - shelf) * 5.0 + rng.randf() * 0.5 - (q.distance_to(mid / n) * 0.22 if n > 0 else 0.0) - maxf(0.0, off_picture(q - _mid) - 0.8) * 3.0
		if score > most:
			most = score
			best = q
	return best
