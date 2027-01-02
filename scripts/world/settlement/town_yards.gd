class_name TownYards
extends RefCounted
## Yards and gardens of the new towns (world rebuild S3-11; layout version 9): each house has a yard on the side of it that the camera sees, with
## what its people leave there; yards near each other have another theme and another enclosure. Every enclosure has a gate or a gap, and all free ground behind it can be walked to from there. The cells that carry
## something block, for the walking as for the drawing. Lists and numbers: data/world3d/yards.json.

const FILE := "res://data/world3d/yards.json"
const KINDS := ["plot_fence", "yard_thing"]

const STONE := {"panel": "st_wall_low", "pitch": 1.0, "gate": "", "gap": 1}

static var _cfg := {}


static func cfg() -> Dictionary:
	if _cfg.is_empty():
		_cfg = GameData.load_json(FILE)
	return _cfg


## Says which houses have a yard and where (b.fenced), before anything is planted: SettlementPlanting sets no tree in a yard or before one.
static func choose(town: SettlementTown) -> void:
	town.layout.yards = []
	var lights := {}  # (the light plan's places stay free)
	for l: Dictionary in town.layout.lights + town.layout.lamps:
		lights[Vector2i(l.get("stand", l.cell)) + town.origin] = true
	var hidden := LightPlan.hidden(town.layout)
	var gone := {}  # cells of other yards and their rims, and all of every building's place (a villa's own garden is open ground too)
	for b: Dictionary in town.buildings:
		for cy in range(b.rect.position.y, b.rect.end.y):
			for cx in range(b.rect.position.x, b.rect.end.x):
				gone[Vector2i(cx, cy)] = true
	for b: Dictionary in town.buildings:
		if not b.has("lot") or not b.has("door_front") or (cfg().no_yard as Array).has(String(b.type)):
			continue
		var y := plan(town, b, lights.merged(gone), hidden)
		if y.is_empty():
			continue
		b["fenced"] = y
		town.layout.yards.append(Rect2i((y.rect as Rect2i).position - town.origin, y.rect.size))
		var r := (y.rect as Rect2i).grow(1)
		for cy in range(r.position.y, r.end.y):
			for cx in range(r.position.x, r.end.x):
				gone[Vector2i(cx, cy)] = true


## Fences and fills the yards of `town`. taken: cells that other things may not come near (TownDressing).
static func add(town: SettlementTown, taken: Dictionary) -> void:
	if town.planting == null:
		choose(town)
	BarnWagon.lay(town)
	var before: Array = []  # yards that stand: [middle, theme, enclosure]
	for b: Dictionary in town.buildings:
		if b.has("fenced"):
			var rng := RandomNumberGenerator.new()
			rng.seed = hash([town.layout.seed_value, "yard", (b.rect as Rect2i).position - town.origin])
			var types: Dictionary = cfg().types
			var middle := (b.fenced.rect as Rect2i).get_center()
			b.fenced["theme"] = _unlike(types.get(String(b.type), types.get(b.get("yard_kind", "storage"), types.storage)), before, middle, 1, rng)
			b.fenced["round"] = _unlike(cfg().themes[b.fenced.theme].round, before, middle, 2, rng)
			before.append([middle, b.fenced.theme, b.fenced.round])
			_lay(town, b, b.fenced, taken, rng)


## One of `names` that no yard near has, else the one whose like is farthest away.
static func _unlike(names: Array, before: Array, at: Vector2i, which: int, rng: RandomNumberGenerator) -> String:
	var best := String(names[0])
	var most := -1.0
	var from := rng.randi() % names.size()
	for k in names.size():
		var name := String(names[(from + k) % names.size()])
		var far := float(cfg().near)
		for o: Array in before:
			if o[which] == name:
				far = minf(far, Vector2(o[0]).distance_to(Vector2(at)))
		if far > most:
			most = far
			best = name
	return best


## The yard of a house: {rect: its cells with the fence, side: from the house to it, gate: the open cell of the fence}, in cells of the world; {} without.
static func plan(town: SettlementTown, b: Dictionary, lights: Dictionary, hidden: Dictionary) -> Dictionary:
	var house: Rect2i = b.rect
	var out: Vector2i = (b.door_front as Vector2i) - (b.door as Vector2i)
	var least: Array = cfg().least
	var best := {}
	for side: Vector2i in [Vector2i(0, 1), Vector2i(1, 0)]:  # (the two that the camera sees)
		if side == out:
			continue
		var long := house.size.x if side.x == 0 else house.size.y
		var reach := int(cfg().deep) + 3
		# The longest free run of columns along the house, for each depth.
		for deep in range(int(least[1]), reach + 1):
			var run := 0
			for u in long + 1:
				if u < long and _column(town, house, side, u, deep, lights):
					run += 1
					continue
				if run >= int(least[0]) and run * deep > int(best.get("size", 0)):
					var r := _strip(house, side, u - run, run, deep)
					var seen := 0
					for y in range(r.position.y, r.end.y):
						for x in range(r.position.x, r.end.x):
							seen += int(not hidden.has(Vector2i(x, y) - town.origin))
					if seen > int(best.get("size", 0)) and seen >= r.get_area() * float(cfg().seen):
						best = {"size": seen, "side": side, "rect": r}
				run = 0
	if best.is_empty():
		return {}
	best.gate = _gate(town, best)
	best.erase("size")
	return best if best.gate != Vector2i.MAX else {}


## Cells before the wall on this side: `n` long from `u` on, `deep` out.
static func _strip(house: Rect2i, side: Vector2i, u: int, n: int, deep: int) -> Rect2i:
	return Rect2i(house.position.x + u, house.end.y, n, deep) if side.x == 0 else Rect2i(house.end.x, house.position.y + u, deep, n)


## Is the ground free that far out, and one cell beyond it so that people get round the fence?
static func _column(town: SettlementTown, house: Rect2i, side: Vector2i, u: int, deep: int, lights: Dictionary) -> bool:
	var along := Vector2i(side.y, side.x)
	var from := (Vector2i(house.position.x, house.end.y) if side.x == 0 else Vector2i(house.end.x, house.position.y)) + along * u
	for v in deep:
		if lights.has(from + side * v) or not _ground(town, from + side * v):
			return false
	for s in [-1, 0, 1]:
		if not TownDressing._open(town, from + side * deep + along * s, false):
			return false
	return town.layout.height[town.layout.idx(from + side * (deep - 1) - town.origin)] == town.layout.height[town.layout.idx(from - town.origin)]


## Lawn, flowers or low bushes on which nothing stands: a yard may take it.
static func _ground(town: SettlementTown, c: Vector2i) -> bool:
	if not TownDressing._open(town, c, false):
		return false
	var i := town.layout.idx(c - town.origin)
	return int(town.layout.kind[i]) in [SettlementLayout.Kind.GRASS, SettlementLayout.Kind.YARD, SettlementLayout.Kind.GARDEN] and town.layout.island[i] == 0 \
			and (town.planting == null or not SettlementPlanting.is_blocking(town.planting.codes[i]))


## The cell of the fence that stays open: where the ground outside is a street or nearest to one.
static func _gate(town: SettlementTown, y: Dictionary) -> Vector2i:
	var best := Vector2i.MAX
	var least := 1 << 20
	for c: Vector2i in ring(y):
		var r: Rect2i = y.rect
		var ways: Array[Vector2i] = []
		if c.x == r.position.x: ways.append(Vector2i.LEFT)
		if c.x == r.end.x - 1: ways.append(Vector2i.RIGHT)
		if c.y == r.position.y: ways.append(Vector2i.UP)
		if c.y == r.end.y - 1: ways.append(Vector2i.DOWN)
		ways = ways.filter(func(w: Vector2i) -> bool: return w != -(y.side as Vector2i))
		if ways.size() != 1 or not TownDressing._open(town, c + ways[0], false):  # (no corner)
			continue
		var far := 0
		var q := c + ways[0]
		while far < 12 and town.layout.has(q - town.origin) and not SettlementLayout.is_street_kind(town.layout.kind[town.layout.idx(q - town.origin)]):
			far += 1
			q += ways[0]
		far = far * 100 + absi((c - r.get_center()).x) + absi((c - r.get_center()).y)
		if far < least:
			least = far
			best = c
	return best


## The cells of the fence: the yard's rim but for the side at the house.
static func ring(y: Dictionary) -> Array[Vector2i]:
	var r: Rect2i = y.rect
	var side: Vector2i = y.side
	var out: Array[Vector2i] = []
	for cy in range(r.position.y, r.end.y):
		for cx in range(r.position.x, r.end.x):
			var ends := (cx == r.position.x or cx == r.end.x - 1) if side.x == 0 else (cy == r.position.y or cy == r.end.y - 1)
			var far := cy == r.end.y - 1 if side.x == 0 else cx == r.end.x - 1
			if ends or far:
				out.append(Vector2i(cx, cy))
	return out


## What each cell of the enclosure carries, as lines of things.json.
static func _round(kind: String, fence: Dictionary, gate: Vector2i) -> Dictionary:
	if kind == "hedge":
		var row := Hedges3D.plan(fence)
		for c: Vector2i in row:
			row[c] = [[row[c][0], 0.0, 0.0, row[c][1], 1.0]]
		return row
	if kind == "wood":
		return Fences3D.plan(fence, Fences3D.WOOD, gate)
	return Fences3D.plan(fence, Fences3D.IRON if kind == "iron" else STONE, Vector2i(1 << 29, 0))  # (the gap stays open: no gate leaf)


static func _lay(town: SettlementTown, b: Dictionary, y: Dictionary, taken: Dictionary, rng: RandomNumberGenerator) -> void:
	var r: Rect2i = y.rect
	var fence := {}
	if y.round != "none":
		for c in ring(y):
			if c != y.gate and town.kind_at(c) != SettlementTown.Kind.PROP:
				fence[c] = true
	var pieces := _round(y.round, fence, y.gate)
	for c: Vector2i in fence:
		town.props.append({"cell": c, "kind": "plot_fence", "turn": 0.0, "pieces": pieces[c]})
		town.block(c)
	var inner := {}  # free cells within
	for cy in range(r.position.y, r.end.y):
		for cx in range(r.position.x, r.end.x):
			var c := Vector2i(cx, cy)
			if not fence.has(c) and town.kind_at(c) != SettlementTown.Kind.PROP:
				inner[c] = true
			taken[c] = true
			if town.planting != null:
				town.planting.codes[town.layout.idx(c - town.origin)] = SettlementPlanting.EMPTY  # (a mown lawn)
	for o: Dictionary in town.buildings:  # (what the houses' own pictures would set down there)
		if o.has("yard"):
			o["yard"] = (o["yard"] as Array).filter(func(c: Vector2i) -> bool: return not r.has_point(c))
	var all := inner.size()
	var theme: Dictionary = cfg().themes[y.theme]
	var most := int(theme.get("most_open", 1))
	var open: Array = theme.open
	var from := rng.randi() % maxi(1, open.size())
	for k in open.size():
		if most > 0 and _put(town, y, inner, open[(from + k) % open.size()], "open", rng):
			most -= 1
	for place: String in ["fence", "wall"]:
		for name: String in theme[place]:
			_put(town, y, inner, name, place, rng)
	for name: String in theme.again:
		if inner.size() > all * (1.0 - float(cfg().fill)):
			_put(town, y, inner, name, "fence", rng)


## Sets down one thing. -> was there room
static func _put(town: SettlementTown, y: Dictionary, inner: Dictionary, name: String, place: String, rng: RandomNumberGenerator) -> bool:
	var t: Array = cfg().things[name]
	var spot := _spot(y, inner, t, place, rng)
	if spot.size == Vector2i.ZERO:
		return false
	for cy in range(spot.position.y, spot.end.y):
		for cx in range(spot.position.x, spot.end.x):
			inner.erase(Vector2i(cx, cy))
			town.block(Vector2i(cx, cy))
	var cell := spot.position + spot.size / 2
	var middle := Vector2(spot.position) + Vector2(spot.size) * 0.5 - Vector2(cell) - Vector2(0.5, 0.5)
	var lies := spot.size.x > spot.size.y or spot.size.x == spot.size.y and (y.side as Vector2i).x == 0
	var prop := {"cell": cell, "kind": "yard_thing", "x": middle.x, "z": middle.y, "pieces": t[3],
		"turn": (0.0 if lies else 90.0) + (180.0 if t[2] > 0 and rng.randf() < 0.5 else 0.0) + (rng.randf() - 0.5) * float(t[2])}
	if name == "wagon":
		prop["turn"] = _hitched(spot, inner, y, float(prop.turn))
	if (cfg().low as Array).has(name):
		prop["low"] = true
	town.props.append(prop)
	return true


## A wagon with its shafts to the open side: where more free ground lies before them, and of two alike where the gate is (the owner, 1 January 2027: "The
## wagon needs to face away from the house as well").
static func _hitched(spot: Rect2i, inner: Dictionary, y: Dictionary, turn: float) -> float:
	var along := Vector2i(1, 0) if spot.size.x > spot.size.y else Vector2i(0, 1)
	var best := turn
	var most := -INF
	for s: int in [1, -1]:
		var out := along * s
		var worth := -Vector2(y.gate).distance_to(Vector2(spot.get_center()) + Vector2(out) * 3.0) * 0.1
		for side in 2:  # (the wagon is two cells wide)
			var c := (spot.end - Vector2i.ONE if s > 0 else spot.position) + Vector2i(along.y, along.x) * (-side if s > 0 else side)
			for k in range(1, 5):
				if not inner.has(c + out * k) and c + out * k != y.gate:
					break
				worth += 1.0
		if worth > most:
			most = worth
			best = rad_to_deg(atan2(out.x, out.y)) - 90.0  # (the thing itself is turned by 90: shafts to the east)
	return best + fposmod(turn, 1.0)


## A free place of the yard for a thing, in a way that leaves the rest open to the gate; size ZERO: there is none.
static func _spot(y: Dictionary, inner: Dictionary, t: Array, place: String, rng: RandomNumberGenerator) -> Rect2i:
	var side: Vector2i = y.side
	var r: Rect2i = y.rect
	var found: Array[Rect2i] = []
	for turned in 2:
		var s := Vector2i(int(t[0]), int(t[1])) if turned == 0 else Vector2i(int(t[1]), int(t[0]))
		if turned == 1 and s.x == s.y:
			break
		if place != "open" and (s.x > s.y) != (side.x == 0) and s.x != s.y and place == "wall":
			continue  # (along the wall)
		for c: Vector2i in inner:
			var q := Rect2i(c, s)
			var at_wall := q.position.y == r.position.y if side.x == 0 else q.position.x == r.position.x
			var at_fence := q.end.y == r.end.y - 1 if side.x == 0 else q.end.x == r.end.x - 1
			if place == "wall" and not at_wall or place == "fence" and not at_fence:
				continue
			if q.has_point(y.gate) or q.grow(1).has_point(y.gate):
				continue
			var free := true
			for cy in range(q.position.y, q.end.y):
				for cx in range(q.position.x, q.end.x):
					free = free and inner.has(Vector2i(cx, cy))
			if free:
				found.append(q)
	while not found.is_empty():
		var k := rng.randi() % found.size()
		if _open_without(inner, y.gate, found[k]):
			return found[k]
		found[k] = found[-1]
		found.pop_back()
	return Rect2i()


## Can every free cell but those of `q` be walked to from the gate?
static func _open_without(inner: Dictionary, gate: Vector2i, q: Rect2i) -> bool:
	var seen := {gate: true}
	var todo: Array[Vector2i] = [gate]
	while not todo.is_empty():
		var c: Vector2i = todo.pop_back()
		for d: Vector2i in SettlementLayout.DIRS:
			var n := c + d
			if inner.has(n) and not seen.has(n) and not q.has_point(n):
				seen[n] = true
				todo.append(n)
	return seen.size() == inner.size() - q.get_area()
