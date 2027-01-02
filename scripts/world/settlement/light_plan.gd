class_name LightPlan
extends RefCounted
## Light first (docs/plans/world_rebuild/stages/stage_3.md, S3-06; GUIDE.md 6.1 "One light wins"): where the eye goes in each picture that the phone
## shows of a town's streets. Every few cells of street are one view; the plan sets strong lights so that as many views as can be have exactly one of
## them. It is made twice: before the lots are given out it says where a lit door would be good (`wishes`), and when the houses stand it takes the
## doors as they are, fills up with pieces and then puts weak street lamps where it is still dark. Numbers: data/settlement/light_plan.json.

const FILE := "res://data/settlement/light_plan.json"
const ROOT := 0.70710678
const BUCKET := 20

static var _cfg := {}

var lay: SettlementLayout
var views: Array[Vector2i] = []
var counts := PackedInt32Array()  # view -> how many strong lights it shows
var _buckets := {}
var _half := Vector2.ZERO


static func cfg() -> Dictionary:
	if _cfg.is_empty():
		_cfg = GameData.load_json(FILE)
	return _cfg


func _init(the_layout: SettlementLayout) -> void:
	lay = the_layout
	_half = Vector2(cfg().view[0], cfg().view[1])


## Does the view from `v` show the cell `c`? The screen's axes lie across the cells.
func shows(v: Vector2i, c: Vector2i) -> bool:
	var d := c - v
	return absf(d.x - d.y) * ROOT <= _half.x and absf(d.x + d.y) * ROOT <= _half.y


## The views: street cells a step apart, near what `near` (cell -> true, in coarse cells of 8) marks.
func look(near: Dictionary, rng: RandomNumberGenerator, step: float) -> void:
	views.clear()
	_buckets.clear()
	var cells := PackedInt32Array()
	for i in lay.kind.size():
		if lay.is_street_kind(lay.kind[i]) and lay.kind[i] != SettlementLayout.Kind.DOCK and near.has(lay.cell(i) / 8):
			cells.append(i)
	var taken := {}  # coarse cell of one step -> the view in it
	var start := rng.randi() % maxi(1, cells.size())
	for k in cells.size():
		var c := lay.cell(cells[(start + k * 7919) % cells.size()])  # (all of them, in a scattered order: 7919 is a prime)
		var at := Vector2i((Vector2(c) / step).floor())
		var free := true
		for y in range(-1, 2):
			for x in range(-1, 2):
				var o: Variant = taken.get(at + Vector2i(x, y))
				if o != null and Vector2(o).distance_squared_to(Vector2(c)) < step * step:
					free = false
		if free:
			taken[at] = c
			var b := c / BUCKET
			if not _buckets.has(b):
				_buckets[b] = PackedInt32Array()
			var list: PackedInt32Array = _buckets[b]
			list.append(views.size())
			_buckets[b] = list
			views.append(c)
	counts.resize(views.size())
	counts.fill(0)


func seen_from(c: Vector2i) -> PackedInt32Array:
	var out := PackedInt32Array()
	var b := c / BUCKET
	for y in range(-1, 2):
		for x in range(-1, 2):
			for i: int in _buckets.get(b + Vector2i(x, y), PackedInt32Array()):
				if shows(views[i], c):
					out.append(i)
	return out


static func _worth(n: int) -> float:
	return 1.0 if n == 1 else (-1.0 if n > 2 else 0.0)


## The share of views with exactly one strong light.
func score() -> float:
	return float(counts.count(1)) / maxf(1.0, counts.size())


## The same for lights at `strong`, from views that this plan was not made with.
static func judge(layout: SettlementLayout, near: Dictionary, strong: Array[Vector2i], salt: int) -> float:
	var p := LightPlan.new(layout)
	p.look(near, layout._rng("light_judge_%d" % salt), float(cfg().step))
	for c in strong:
		for i in p.seen_from(c):
			p.counts[i] += 1
	return p.score()


var _open_of: Array[PackedInt32Array] = []  # view -> the places that it shows
var _seen: Array[PackedInt32Array] = []  # place -> the views that show it
var _gains := PackedFloat32Array()  # place -> what a light there would help now
var _liked := 0
var _extra := 0.0
var _help := 0.0  # what all changes since it was last set to 0 were worth


## Puts out or lights the place `k`.
func _turn(on: Dictionary, k: int, lit: bool) -> void:
	if lit:
		on[k] = true
	else:
		on.erase(k)
	if k < _liked:
		_help += _extra if lit else -_extra
	_light(_seen[k], 1 if lit else -1)


func _light(seen: PackedInt32Array, by: int) -> void:
	for i in seen:
		var n := counts[i]
		var less := _worth(n + by + 1) - _worth(n + by) - _worth(n + 1) + _worth(n)
		counts[i] = n + by
		_help += _worth(n + by) - _worth(n)
		if less != 0.0:
			for k in _open_of[i]:
				_gains[k] += less


## Strong lights at the best of `open` beside those that stand already (`given`): the best one is added as long as it helps, then each is moved to
## where it helps more, and a few times some are taken away together and set anew. The first `liked` places of `open` (lit doors, gates) are taken
## before others that help hardly more.
func choose(given: Array[Vector2i], open: Array[Vector2i], liked: int, rng: RandomNumberGenerator) -> Array[Vector2i]:
	_liked = liked
	_extra = float(cfg().liked)
	_open_of.clear()
	_seen.clear()
	_gains.resize(open.size())
	_gains.fill(0.0)
	for i in views.size():
		_open_of.append(PackedInt32Array())
	for c in given:
		_light(seen_from(c), 1)
	for k in open.size():
		var seen := seen_from(open[k])
		_seen.append(seen)
		for i in seen:
			_open_of[i].append(k)
			_gains[k] += _worth(counts[i] + 1) - _worth(counts[i])
	var on := {}  # place -> true
	var all := PackedInt32Array(range(open.size()))
	_fill(on, all)
	_move(on, on.keys(), all)
	var wide := float(cfg().kick_wide)
	var parts := {}  # coarse cell -> the places round it
	for k in open.size():
		var b := Vector2i((Vector2(open[k]) / wide).floor())
		for y in range(-1, 2):
			for x in range(-1, 2):
				if not parts.has(b + Vector2i(x, y)):
					parts[b + Vector2i(x, y)] = [] as Array[int]
				(parts[b + Vector2i(x, y)] as Array[int]).append(k)
	for b: Vector2i in parts:
		parts[b] = PackedInt32Array(parts[b])
	var before := on.duplicate()
	for kick in int(cfg().kicks):
		var at := open[on.keys()[rng.randi() % on.size()]]
		var here: PackedInt32Array = parts[Vector2i((Vector2(at) / wide).floor())]
		var was: Array = on.keys().filter(func(k: int) -> bool: return Vector2(open[k]).distance_to(Vector2(at)) < wide)
		_help = 0.0
		for k: int in was:
			_turn(on, k, false)
		for n in 3:  # (others than before, one after the other)
			var k := here[rng.randi() % here.size()]
			if not on.has(k) and _gains[k] > 0.0:
				_turn(on, k, true)
		_fill(on, here)
		_move(on, on.keys().filter(func(k: int) -> bool: return here.has(k)), here)
		if _help < -0.0001:  # worse than before: all as it was
			for k: int in on.keys():
				if before.has(k):
					continue
				_turn(on, k, false)
			for k: int in before:
				if not on.has(k):
					_turn(on, k, true)
		else:
			before = on.duplicate()
	var out: Array[Vector2i] = []
	for k: int in before:
		out.append(open[k])
	return out


func _fill(on: Dictionary, among: PackedInt32Array) -> void:
	while true:
		var k := _best(on, among)
		if k < 0:
			return
		_turn(on, k, true)


func _move(on: Dictionary, these: Array, among: PackedInt32Array) -> void:
	for turn in int(cfg().turns):
		var moved := false
		for n in these.size():
			var was: int = these[n]
			if not on.has(was):
				continue
			_turn(on, was, false)
			var k := _best(on, among)
			if k >= 0:
				_turn(on, k, true)
				these[n] = k
			moved = moved or k != was
		if not moved:
			return


func _best(on: Dictionary, among: PackedInt32Array) -> int:
	var best := -1
	var most := 0.01
	for k in among:
		var g := _gains[k]
		if k < _liked and g > 0.0:
			g += _extra
		if g > most and not on.has(k):
			most = g
			best = k
	return best


# --- the two times it is made ----------------------------------------------------------------------------------------------

## Before the lots: where strong lights would be good, in a city.
static func wishes(layout: SettlementLayout) -> Array[Vector2i]:
	var p := LightPlan.new(layout)
	var near := {}
	for i in layout.ward_of.size():
		if layout.ward_of[i] >= 0:
			near[layout.cell(i) / 8] = true
	var rng := layout._rng("light_wishes")
	p.look(near, rng, float(cfg().step))
	var fixed := _fixed(layout)
	var given: Array[Vector2i] = []
	var open: Array[Vector2i] = []
	for l in fixed:
		(given if int(l.rank) == 1 else open).append(l.cell)
	var gates := open.size()
	open.append_array(p._beside_streets(near, rng.randi(), {}))
	return p.choose(given, open, gates, rng).filter(func(c: Vector2i) -> bool: return open.find(c) >= gates)


## When all stands: {lights: [{cell, rank, what, b}], lamps: [{cell, power}], score: the share of views with exactly one strong light}.
static func settle(layout: SettlementLayout) -> Dictionary:
	var fixed := _fixed(layout)
	var near := {}
	for b in layout.buildings:
		if (cfg().doors as Array).has(String(b.type)) and String(b.facing) in ["S", "E"]:  # (the camera sees no other doors)
			fixed.append({"cell": layout.door_front(b), "rank": 2, "what": "door", "b": int(b.id)})
		if b.type == "farmhouse" or b.type == "barn":
			continue
		var r := Rect2i(b.rect).grow(10)
		for y in range(maxi(0, r.position.y / 8), r.end.y / 8 + 1):
			for x in range(maxi(0, r.position.x / 8), r.end.x / 8 + 1):
				near[Vector2i(x, y)] = true
	var shut := {}
	for b in layout.buildings:
		for q in layout.door_way(b):
			shut[q] = true
	for h in layout.hitching_posts:
		shut[Vector2i(h.cell)] = true
	var shut_or_hidden := hidden(layout)
	shut_or_hidden.merge(shut)
	var given: Array[Vector2i] = []
	var liked: Array[Vector2i] = []
	for l in fixed:
		(given if int(l.rank) == 1 else liked).append(l.cell)
	var rng := layout._rng("lights")
	var p := LightPlan.new(layout)
	p.look(near, rng, float(cfg().fine))
	var open := liked.duplicate()
	open.append_array(p._beside_streets(near, rng.randi(), shut_or_hidden))
	var walls := _fronts(layout, shut_or_hidden)
	for c: Vector2i in walls:
		if near.has(c / 8) and not open.has(c):
			open.append(c)
	var more := p.choose(given, open, liked.size(), rng)
	var dice := layout._rng("light_pieces")
	var lights := fixed.duplicate()
	for l in lights:
		if int(l.rank) > 1 and not more.has(l.cell):
			l.rank = 3  # (a stronger light is near: this door or gate has only a weak one)
		elif int(l.rank) == 2:
			l["stand"] = _beside(layout, l.cell, shut_or_hidden)
			if l.stand == l.cell:  # (no green near: a lamppost at the nearest corner of a house)
				var least := 100.0
				for c: Vector2i in walls:
					if not walls[c][2] and Vector2(c).distance_to(Vector2(l.cell)) < least:
						least = Vector2(c).distance_to(Vector2(l.cell))
						l.merge({"stand": c, "out": walls[c][0], "along": walls[c][1]}, true)
	for c: Vector2i in more:
		if not liked.has(c) and walls.has(c) and walls[c][2]:  # (at a plot that is still for sale there is no wall yet: a brazier on the nearest green)
			var green := _beside(layout, c, shut_or_hidden)
			if green != c and lights.all(func(l: Dictionary) -> bool: return Vector2i(l.get("stand", l.cell)) != green):
				lights.append({"cell": green, "rank": 2, "what": "brazier", "b": -1})
		elif not liked.has(c):
			lights.append({"cell": c, "rank": 2, "what": "wall" if walls.has(c) else _piece(dice.randf()), "b": -1})
			if walls.has(c):
				lights[-1].merge({"out": walls[c][0], "along": walls[c][1]})
	var strong: Array[Vector2i] = []
	for l in lights:
		if int(l.rank) <= 2:
			strong.append(l.cell)
	return {"lights": lights, "lamps": p._lamps(near, lights, shut), "score": (judge(layout, near, strong, 0) + judge(layout, near, strong, 1) + judge(layout, near, strong, 2)) / 3.0}


## The nearest free ground to the door or gate at `c` where its light can stand, else `c` itself.
static func _beside(layout: SettlementLayout, c: Vector2i, shut: Dictionary) -> Vector2i:
	var best := c
	var least := 36.1  # (6 cells)
	for y in range(-6, 7):
		for x in range(-6, 7):
			var q := c + Vector2i(x, y)
			if Vector2(x, y).length_squared() >= least or not layout.has(q) or shut.has(q):
				continue
			var i := layout.idx(q)
			if (layout.kind[i] == SettlementLayout.Kind.GRASS or layout.kind[i] == SettlementLayout.Kind.GARDEN) and layout.occupant[i] == 0 and not layout._on_border(i):
				least = Vector2(x, y).length_squared()
				best = q
	return best


static func _piece(roll: float) -> String:
	var all: Dictionary = cfg().pieces
	for what: String in all:
		roll -= float(all[what])
		if roll < 0.0:
			return what
	return String(all.keys()[0])


## The square is the one light of rank 1. The gates have lights too: strong ones where no stronger one is near.
static func _fixed(layout: SettlementLayout) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var m := Vector2i.ZERO
	for l in layout.landmarks:
		if l.type == "fountain" or l.type == "well" and out.is_empty():
			m = Rect2i(l.rect).get_center()
			out = [{"cell": m, "rank": 1, "what": String(l.type), "b": -1}]
	if out.is_empty() and layout.market_rect.has_area():
		out.append({"cell": layout.market_rect.get_center(), "rank": 1, "what": "square", "b": -1})
	for g in layout.gates:
		out.append({"cell": Vector2i(g.cell), "rank": 2, "what": "gate", "b": -1})
	return out


## The cells that the camera, which looks along (-1, -1), does not see for the houses and the city's wall before them.
static func hidden(layout: SettlementLayout) -> Dictionary:
	var out := {}
	for b in layout.buildings:
		var far := ceili(float(cfg().behind[0]) + float(cfg().behind[1]) * maxi(1, int(b.stories)))
		for part in BuildingShape.parts_of(b):
			for k in range(1, far + 1):
				for x in range(part.position.x, part.end.x):
					out[Vector2i(x, part.position.y) - Vector2i.ONE * k] = true
				for y in range(part.position.y, part.end.y):
					out[Vector2i(part.position.x, y) - Vector2i.ONE * k] = true
	for i in layout.kind.size():
		if layout.kind[i] == SettlementLayout.Kind.WALL or layout.kind[i] == SettlementLayout.Kind.TOWER:
			for k in range(1, int(cfg().behind[2]) + 1):
				out[layout.cell(i) - Vector2i.ONE * k] = true
	return out


## The cells at the corners of the two walls of each house that the camera sees, where a street lamp can stand (the owner's rule: at a
## kerb or the corner of a house, never before a window): cell -> [the way out of the wall, the way to the corner, whether
## it is a plot for sale, where no wall stands yet].
static func _fronts(layout: SettlementLayout, shut: Dictionary) -> Dictionary:
	var out := {}
	for b in layout.buildings:
		var parts := BuildingShape.parts_of(b)
		var bare: bool = b.type == "plot_for_sale"
		for part in parts:
			for x: int in [part.position.x, part.end.x - 1]:
				out[Vector2i(x, part.end.y)] = [Vector2i(0, 1), Vector2i(-1 if x == part.position.x else 1, 0), bare]
			for y: int in [part.position.y, part.end.y - 1]:
				out[Vector2i(part.end.x, y)] = [Vector2i(1, 0), Vector2i(0, -1 if y == part.position.y else 1), bare]
	for c: Vector2i in out.keys():
		if shut.has(c) or not layout.has(c) or layout.kind[layout.idx(c)] in [SettlementLayout.Kind.BUILDING, SettlementLayout.Kind.WALL, SettlementLayout.Kind.TOWER, SettlementLayout.Kind.WATER, SettlementLayout.Kind.ROCK]:
			out.erase(c)
	return out


## Free ground beside a street, thinned out.
func _beside_streets(near: Dictionary, salt: int, shut: Dictionary, thin := 0) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	var every := int(cfg().thin) if thin == 0 else thin
	var w := lay.size.x
	for i in lay.kind.size():
		var k := lay.kind[i]
		if (k != SettlementLayout.Kind.GRASS and k != SettlementLayout.Kind.GARDEN) or lay.occupant[i] != 0:
			continue
		var c := lay.cell(i)
		if posmod(c.x * 3 + c.y * 5 + salt, every) != 0 or lay._on_border(i) or shut.has(c) or not near.has(c / 8):
			continue
		for far in range(1, int(cfg().deep) + 1):
			if [c + Vector2i(far, 0), c - Vector2i(far, 0), c + Vector2i(0, far), c - Vector2i(0, far)].any(func(q: Vector2i) -> bool: return lay.has(q) and lay.is_street_kind(lay.kind[lay.idx(q)])):
				out.append(c)
				break
	return out


## Street lamps: weak ones, only where a street cell has no light within `far`, and none close to a strong light.
func _lamps(near: Dictionary, lights: Array[Dictionary], shut: Dictionary) -> Array[Dictionary]:
	var far := float(cfg().far)
	var clear := float(cfg().clear)
	var w := lay.size.x
	var lit := PackedByteArray()
	lit.resize(lay.kind.size())
	var mark := func(c: Vector2i) -> void:
		for y in range(maxi(0, c.y - int(far)), mini(lay.size.y, c.y + int(far) + 1)):
			for x in range(maxi(0, c.x - int(far)), mini(w, c.x + int(far) + 1)):
				if Vector2(x - c.x, y - c.y).length_squared() <= far * far:
					lit[y * w + x] = 1
	var strong := {}
	for l in lights:
		mark.call(l.cell)
		if int(l.rank) <= 2:
			strong[Vector2i(l.cell)] = true
	var places := {}
	for c in _beside_streets(near, 0, shut, 1):
		if strong.keys().all(func(s: Vector2i) -> bool: return Vector2(s).distance_to(Vector2(c)) >= clear):
			places[c] = true
	var out: Array[Dictionary] = []
	var weak: Array = cfg().weak
	for i in lay.kind.size():
		if lit[i] == 1 or not lay.is_street_kind(lay.kind[i]) or lay.kind[i] == SettlementLayout.Kind.DOCK or not near.has(lay.cell(i) / 8):
			continue
		var c := lay.cell(i)
		var best := Vector2i(-1, -1)
		var most := -100
		for y in range(-2, int(far)):  # (the cells are gone through row by row: what is still dark lies further on and below)
			for x in range(-4, int(far)):
				var q := c + Vector2i(x, y)
				if x + y > most and places.has(q) and Vector2(x, y).length() <= far - 1.0:
					most = x + y
					best = q
		if best.x < 0:
			lit[i] = 1  # (no room for a lamp there)
			continue
		out.append({"cell": best, "power": float(weak[out.size() % weak.size()])})
		mark.call(best)
		for y in range(-int(clear), int(clear) + 1):  # (nor two lamps side by side)
			for x in range(-int(clear), int(clear) + 1):
				if Vector2(x, y).length() < clear:
					places.erase(best + Vector2i(x, y))
	return out
