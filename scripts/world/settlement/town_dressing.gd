class_name TownDressing
extends RefCounted
## What people leave outside in a town or village (S2-11, 2026-12-26): a signpost where a road comes in, washing lines and privies behind the
## homes, a rowing boat drawn up on the shore, flower tubs beside the doors of fine houses. Never in a street: each stands on open grass with
## free cells all round it, so no way is closed by it; a tub stands against the wall. Numbers: data/settlements.json "dressing".

const HOMES := ["house", "shack", "farmhouse", "miners_hut"]
const POOR := ["shack", "farmhouse", "miners_hut"]
const FINE := ["inn", "villa", "manor", "bank"]
const KINDS := ["signpost", "laundry", "outhouse", "boat", "flower_tub"]  # for PoiManager


static func add(town: SettlementTown) -> void:
	var cfg: Dictionary = town.layout.cfg.get("dressing", {})
	if cfg.is_empty():
		return
	var many: Dictionary = cfg.village if town.is_village else cfg.town
	var taken := {}
	_signposts(town, int(many.signpost), taken)
	_boats(town, int(many.boat), taken)
	var homes: Array = town.buildings.filter(func(b: Dictionary) -> bool: return b.has("door_front") and String(b.type) in HOMES)
	homes.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return _dice(town, a.rect.position, 1) < _dice(town, b.rect.position, 1))
	var lines := 0
	var huts := 0
	for b: Dictionary in homes:
		if huts < int(many.outhouse) and String(b.type) in POOR and _by_house(town, b, "outhouse", Vector2i(1, 1), 2, taken):
			huts += 1
		if lines < int(many.laundry) and _by_house(town, b, "laundry", Vector2i(3, 1), 2, taken):
			lines += 1
	var tubs := 0
	for b: Dictionary in town.buildings:
		if tubs < int(many.flower_tub) and String(b.type) in FINE and b.has("door_front"):
			tubs += _tubs(town, b)


static func _dice(town: SettlementTown, c: Vector2i, salt: int) -> int:
	return posmod(hash([town.layout.seed_value, "dressing", c - town.origin, salt]), 100000)


## Open grass where nothing is planted or built.
static func _open(town: SettlementTown, c: Vector2i, bare: bool) -> bool:
	if not town.layout.has(c - town.origin):
		return false
	var i := town.layout.idx(c - town.origin)
	var k := int(town.layout.kind[i])
	if town.kind_at(c) in [SettlementTown.Kind.PROP, SettlementTown.Kind.BUILDING, SettlementTown.Kind.WATER, SettlementTown.Kind.WALL, SettlementTown.Kind.ROCK]:
		return false
	if not bare:
		return true
	return k in [SettlementLayout.Kind.GRASS, SettlementLayout.Kind.YARD, SettlementLayout.Kind.GARDEN] and town.layout.island[i] == 0 and (town.planting == null or town.planting.codes[i] == 0)


## Can a thing lie on `r` (cells of the world)? Its own cells bare and level, those round it free to walk.
static func _fits(town: SettlementTown, r: Rect2i, taken: Dictionary) -> bool:
	var level := -1
	for y in range(r.position.y - 1, r.end.y + 1):
		for x in range(r.position.x - 1, r.end.x + 1):
			var c := Vector2i(x, y)
			if taken.has(c) or not _open(town, c, r.has_point(c)):
				return false
			var h := int(town.layout.height[town.layout.idx(c - town.origin)])
			if level >= 0 and h != level:
				return false
			level = h
	return true


static func _put(town: SettlementTown, r: Rect2i, kind: String, turn: float, taken: Dictionary) -> void:
	town.props.append({"cell": r.position + r.size / 2, "kind": kind, "turn": turn})
	for y in range(r.position.y - 1, r.end.y + 1):
		for x in range(r.position.x - 1, r.end.x + 1):
			taken[Vector2i(x, y)] = true
			if r.has_point(Vector2i(x, y)):
				town.block(Vector2i(x, y))


## On the grass beside the road, a few steps in from where it comes into the place.
static func _signposts(town: SettlementTown, many: int, taken: Dictionary) -> void:
	var n := 0
	for e: Dictionary in town.exits:
		if n >= many:
			return
		var way: Vector2i = -(e.dir as Vector2i)
		var side := Vector2i(way.y, way.x)
		var found := false
		for along in range(3, 26):
			for off in range(2, 6):
				for s: int in [1, -1]:
					var c: Vector2i = e.cell + way * along + side * off * s
					if found or not _on_road(town, c - side * s * 2) or not _fits(town, Rect2i(c, Vector2i.ONE), taken):
						continue
					_put(town, Rect2i(c, Vector2i.ONE), "signpost", 0.0 if way.x != 0 else 90.0, taken)
					found = true
			if found:
				break
		n += int(found)


static func _on_road(town: SettlementTown, c: Vector2i) -> bool:
	return town.layout.has(c - town.origin) and int(town.layout.kind[town.layout.idx(c - town.origin)]) in [SettlementLayout.Kind.MAIN, SettlementLayout.Kind.SIDE, SettlementLayout.Kind.GATE]


## Drawn up on the grass, its stern to the water.
static func _boats(town: SettlementTown, many: int, taken: Dictionary) -> void:
	var n := 0
	var size: Vector2i = town.layout.size
	var spots: Array[Vector2i] = []
	for y in range(3, size.y - 3, 2):
		for x in range(3, size.x - 3):
			if int(town.layout.kind[town.layout.idx(Vector2i(x, y))]) == SettlementLayout.Kind.WATER:
				for d: Vector2i in SettlementLayout.DIRS:
					var i := town.layout.idx(Vector2i(x, y) + d)
					if int(town.layout.kind[i]) == SettlementLayout.Kind.GRASS and not spots.has(Vector2i(x, y) + d):
						spots.append(Vector2i(x, y) + d)
	spots.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return _dice(town, a + town.origin, 2) < _dice(town, b + town.origin, 2))
	var last := Vector2i(-9999, 0)
	for p: Vector2i in spots:
		if n >= many:
			return
		var c := p + town.origin
		if (c - last).length() < 14:
			continue
		for d: Vector2i in SettlementLayout.DIRS:  # inland
			if town.kind_at(c - d) != SettlementTown.Kind.WATER:
				continue
			var r := Rect2i(c + d, Vector2i.ONE).merge(Rect2i(c + d * 3, Vector2i.ONE))
			if _fits(town, r, taken):
				_put(town, r, "boat", {Vector2i(1, 0): 0.0, Vector2i(0, -1): 90.0, Vector2i(-1, 0): 180.0, Vector2i(0, 1): 270.0}[d] + _dice(town, c, 3) % 21 - 10.0, taken)
				last = c
				n += 1
				break


## Beside or behind a house, on the side the camera sees when there is room, and never before its door.
static func _by_house(town: SettlementTown, b: Dictionary, kind: String, size: Vector2i, gap: int, taken: Dictionary) -> bool:
	var h: Rect2i = b.rect
	var out: Vector2i = (b.door_front as Vector2i) - (b.door as Vector2i)
	for d: Vector2i in [Vector2i(0, 1), Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, -1)]:
		if d == out:
			continue
		for far in range(gap, gap + (6 if d.x + d.y > 0 else 3)):
			var s := size if d.x == 0 else Vector2i(size.y, size.x)
			var from := h.position.x if d.x == 0 else h.position.y
			var room := (h.size.x - s.x) if d.x == 0 else (h.size.y - s.y)
			for k in maxi(room + 1, 1):
				var u := from + posmod(k + _dice(town, h.position, 4), maxi(room + 1, 1))
				var v := h.end.y + far - 1 if d.y > 0 else h.end.x + far - 1 if d.x > 0 else h.position.x - far - s.x + 1 if d.x < 0 else h.position.y - far - s.y + 1
				var r := Rect2i(Vector2i(u, v) if d.x == 0 else Vector2i(v, u), s)
				if _fits(town, r, taken):
					_put(town, r, kind, (0.0 if d.x == 0 else 90.0) if size.x > 1 else {Vector2i(0, 1): 0.0, Vector2i(1, 0): 90.0, Vector2i(-1, 0): 0.0, Vector2i(0, -1): 90.0}[d], taken)
					return true
	return false


## One on each side of a door that the camera sees, close to the wall; nothing is blocked. -> how many
static func _tubs(town: SettlementTown, b: Dictionary) -> int:
	var out: Vector2i = (b.door_front as Vector2i) - (b.door as Vector2i)
	if out.x + out.y <= 0:
		return 0
	var n := 0
	for s: int in [-1, 1]:
		var along := Vector2i(out.y, out.x) * s
		var c: Vector2i = b.door_front + along
		if not (b.rect as Rect2i).has_point(b.door + along) or town.kind_at(c) in [SettlementTown.Kind.PROP, SettlementTown.Kind.WATER, SettlementTown.Kind.BUILDING, SettlementTown.Kind.WALL]:
			continue
		if SettlementLayout.way_to_door(b.door_front, out).has(c) or town.props.any(func(p: Dictionary) -> bool: return (p.cell - c).length_squared() <= 1):
			continue
		town.props.append({"cell": c, "kind": "flower_tub", "turn": 0.0, "x": -out.x * 0.12 + along.x * 0.1, "z": -out.y * 0.12 + along.y * 0.1})
		n += 1
	return n
