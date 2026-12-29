class_name TownDressing
extends RefCounted
## What people leave outside in a town or village (S2-11, 2026-12-26): a signpost where a road comes in, washing lines and privies behind the
## homes, a rowing boat drawn up on the shore, flower tubs beside the doors of fine houses. Never in a street: each stands on open grass with
## free cells all round it, so no way is closed by it; a tub stands against the wall. Numbers: data/settlements.json "dressing".

const HOMES := ["house", "shack", "farmhouse", "miners_hut"]
const POOR := ["shack", "farmhouse", "miners_hut"]
const FINE := ["inn", "villa", "manor", "bank"]
const CIVIC := ["temple", "library", "mages_guild", "school", "town_hall", "castle", "barracks", "bank", "manor", "villa", "warriors_guild", "rangers_guild", "hospital"]
## What leans or stands against a plain wall: which houses have it (none: any), and how far its middle stands out from the middle of its cell.
const AT_WALL := {"ladder": [["carpenter", "farmhouse", "house", "barn", "general_store", "provisioner", "miners_hut"], 0.18], "broom": [["inn", "tavern", "house", "baker", "general_store", "provisioner", "brewer"], -0.06],
	"sack": [["baker", "general_store", "provisioner", "brewer", "farmhouse", "granary", "mill", "warehouse"], -0.24], "bucket": [["inn", "tavern", "stables", "house", "dyer", "farmhouse"], -0.26]}
const MILL := Vector2i(5, 5)  # cells
const SIDES: Array[Vector2i] = [Vector2i(-1, 0), Vector2i(0, -1), Vector2i(1, 0), Vector2i(0, 1)]
const KINDS := ["signpost", "laundry", "outhouse", "boat", "flower_tub", "coop", "low_wall", "statue", "statue_scholar", "ladder", "broom", "sack", "bucket", "notice_board", "cart", "windmill", "scarecrow"]  # PoiManager shows them in towns


static func add(town: SettlementTown) -> void:
	var cfg: Dictionary = town.layout.cfg.get("dressing", {})
	if cfg.is_empty():
		return
	var many: Dictionary = cfg.village if town.is_village else cfg.town
	var taken := {}
	if BuildingShape.layout_version >= SettlementLayout.NEW_LOTS:
		_windmills(town, int(many.get("windmill", 0)), taken)
		TownYards.add(town, taken)
		_scarecrows(town)
	_signposts(town, int(many.signpost), taken)
	if town.is_village and BuildingShape.layout_version >= SettlementLayout.NEW_LOTS:
		_lane_lanterns(town, taken)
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
	var coops := 0
	var walls := 0
	for b: Dictionary in homes:
		if coops < int(many.coop) and String(b.type) != "miners_hut" and _by_house(town, b, "coop", Vector2i(2, 2), 2, taken):
			coops += 1
		elif walls < int(many.low_wall) and _by_house(town, b, "low_wall", Vector2i(3, 1), 3, taken):
			walls += 1
	_statues(town, int(many.statue))
	_at_walls(town, many)
	var tubs := 0
	for b: Dictionary in town.buildings:
		if tubs < int(many.flower_tub) and String(b.type) in FINE and b.has("door_front"):
			tubs += _tubs(town, b)


## Outside the ring of houses, on open grass that a lane can be seen from, far from each other (the owner, 28 December). Their sails
## all look to the lower left of the picture.
static func _windmills(town: SettlementTown, many: int, taken: Dictionary) -> void:
	var middle := Vector2(town.plaza.get_center())
	var up: Array[Vector2] = []
	for m in town.layout.mills:  # (a new village keeps their places free)
		var r := Rect2i(m.position + town.origin, m.size)
		_put(town, r, "windmill", 0.0, taken)  # (all look into the wind, to the lower left of the picture)
	for n in many if town.layout.mills.is_empty() else 0:
		var best := Rect2i()
		var most := -INF
		for y in range(7, town.layout.size.y - 7, 2):
			for x in range(7, town.layout.size.x - 7, 2):
				var r := Rect2i(town.origin + Vector2i(x - 3, y - 3), MILL)
				var at := Vector2(r.get_center())
				var house := INF
				for b: Dictionary in town.buildings:
					house = minf(house, _apart(r, b.rect))
				if house < 5.0 or up.any(func(q: Vector2) -> bool: return q.distance_to(at) < 34.0) or not _fits(town, r.grow(1), taken):
					continue
				var s := -absf(at.distance_to(middle) - 27.0) * 0.5 - absf(house - 8.0) * 0.3 + _dice(town, r.position, 9) / 100000.0
				if s > most:
					most = s
					best = r
		if most == -INF:
			return
		up.append(Vector2(best.get_center()))
		_put(town, best, "windmill", 0.0, taken)


static func _apart(a: Rect2i, b: Rect2i) -> float:
	return Vector2(maxi(0, maxi(b.position.x - a.end.x, a.position.x - b.end.x)), maxi(0, maxi(b.position.y - a.end.y, a.position.y - b.end.y))).length()


## On the lawns of the streets' islands, the nearest to a civic house that has no tree within a step; each house has one of them.
static func _statues(town: SettlementTown, many: int) -> void:
	if many == 0 or town.planting == null:
		return
	var lay := town.layout
	var lawns: Array[Vector2i] = []
	for y in range(2, lay.size.y - 2):
		for x in range(2, lay.size.x - 2):
			var free := true
			for k in 9:
				var i := lay.idx(Vector2i(x + k % 3 - 1, y + k / 3 - 1))
				free = free and lay.island[i] != 0 and not SettlementPlanting.is_blocking(town.planting.codes[i])
			if free:
				lawns.append(Vector2i(x, y) + town.origin)
	var up: Array[Vector2i] = []
	var civic: Array = town.buildings.filter(func(q: Dictionary) -> bool: return String(q.type) in CIVIC and q.has("door_front"))
	for b: Dictionary in civic:
		if up.size() >= many:
			return
		var best := Vector2i(1 << 20, 0)
		for c in lawns:
			if (c - b.door_front).length_squared() < (best - b.door_front).length_squared() and not up.any(func(q: Vector2i) -> bool: return (q - c).length() < 14.0) \
					and not town.props.any(func(q: Dictionary) -> bool: return (q.cell - c).length_squared() < 9):
				best = c
		if (best - b.door_front).length() < 26.0:
			up.append(best)
			town.statues.append(best)
			town.props.append({"cell": best, "kind": "statue" if up.size() % 2 == 1 else "statue_scholar", "turn": 0.0})


## Against plain walls that the camera sees, each house one thing: never by its door or a neighbour's, under a porch, before a window or beside another thing.
static func _at_walls(town: SettlementTown, many: Dictionary) -> void:
	var left := {}
	for kind: String in AT_WALL:
		left[kind] = int(many.get(kind, 0))
	var ways := {}
	for b: Dictionary in town.buildings:
		if b.has("door_front"):
			for q in SettlementLayout.way_to_door(b.door_front, b.door_front - b.door):
				ways[q] = true
	var houses: Array = town.buildings.filter(func(b: Dictionary) -> bool: return b.has("door_front") and not b.has("set") and not bool(b.get("plot", false)))
	houses.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return _dice(town, a.rect.position, 6) < _dice(town, b.rect.position, 6))
	for b: Dictionary in houses:
		var want: Array = left.keys().filter(func(k: String) -> bool: return left[k] > 0 and String(b.type) in AT_WALL[k][0])
		if want.is_empty():
			continue
		want.sort_custom(func(k: String, l: String) -> bool: return left[k] > left[l])
		var spots: Array = []
		var busy: Array = []  # [cell, wall's way] with something on or before them
		var view := BuildingKit.assemble(b, {"mode": "full"})
		for p: Dictionary in view:
			if p.get("dir") is Vector2i and p.role in ["door", "sign", "addon", "dressing"] and float(p.z) < 190.0:
				for k in (int(String(p.id).trim_prefix("porch_long").trim_prefix("lean_to").left(1)) if String(p.id).begins_with("porch_long") or String(p.id).begins_with("lean_to") else 1):
					busy.append([Vector2i(p.cell) + Vector2i(absi(p.dir.y), absi(p.dir.x)) * k if p.get("cell") is Vector2i else Vector2i(1 << 20, 0), p.dir])
		for p: Dictionary in view:
			if p.role != "wall" or p.z >= 1.0 or not String(p.id).begins_with("wall_plain") or not p.get("dir") is Vector2i or p.dir.x + p.dir.y <= 0:
				continue
			var cell: Vector2i = p.cell
			var c: Vector2i = cell + p.dir
			if busy.any(func(q: Array) -> bool: return q[1] == p.dir and q[0] == cell) or ways.has(c) or not town.building_at(c).is_empty():
				continue
			if town.kind_at(c) in [SettlementTown.Kind.PROP, SettlementTown.Kind.WATER, SettlementTown.Kind.BUILDING, SettlementTown.Kind.WALL] or town.props.any(func(q: Dictionary) -> bool: return (q.cell - c).length_squared() <= 2):
				continue
			spots.append([c, p.dir])
		if spots.is_empty():
			continue
		var s: Array = spots[_dice(town, b.rect.position, 7) % spots.size()]
		var out: float = AT_WALL[want[0]][1]
		town.props.append({"cell": s[0], "kind": want[0], "turn": 90.0 if s[1].x != 0 else 0.0, "x": s[1].x * out, "z": s[1].y * out})
		left[want[0]] -= 1


## One in each field, near its middle, looking more or less towards the watcher (the owner's yes, 28 December). A field too small for one has none.
static func _scarecrows(town: SettlementTown) -> void:
	for f: Dictionary in town.layout.fields:
		var r := Rect2i(Rect2i(f.rect).position + town.origin, Rect2i(f.rect).size)
		if mini(r.size.x, r.size.y) < 4:
			continue
		var middle := r.position + r.size / 2 - Vector2i(_dice(town, r.position, 11) % 2, _dice(town, r.position, 12) % 2)
		var whole := true  # (crops all round it: where a trail or a house bites into the field there is none)
		for y in range(-1, 2):
			for x in range(-1, 2):
				whole = whole and town.kind_at(middle + Vector2i(x, y)) == SettlementTown.Kind.FIELD
		if whole:
			town.props.append({"cell": middle, "kind": "scarecrow", "turn": 20.0 + _dice(town, middle, 13) % 50})
			town.block(middle)


## One lantern beside each lane where it comes into a new village: the first light that a traveller sees at night.
static func _lane_lanterns(town: SettlementTown, taken: Dictionary) -> void:
	for st: Dictionary in town.layout.streets.slice(0, town.layout.gates.size()):  # (the lanes in; a pier's comes after them)
		var path: Array = st.path
		var from_out := town.exits.any(func(e: Dictionary) -> bool: return Vector2(e.cell - town.origin - path[0]).length() < 8.0)
		var done := false
		for k in range(6, mini(path.size(), 34)):
			var c: Vector2i = town.origin + (path[k] if from_out else path[path.size() - 1 - k])
			for n in 12:  # (the lane is three or four cells wide)
				var at := c + SIDES[n % 4] * (2 + n / 4)
				if done or taken.has(at) or not _open(town, at, true) or SIDES.any(func(d: Vector2i) -> bool: return _on_road(town, at + d)):
					continue
				_put(town, Rect2i(at, Vector2i.ONE), "lantern", 0.0, taken)
				done = true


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
		if (c - last).length() < 14 or (BuildingShape.layout_version >= SettlementLayout.NEW_LOTS and _water_round(town, p) < 30):  # (a puddle has no boat)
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


static func _water_round(town: SettlementTown, p: Vector2i) -> int:
	var n := 0
	for y in range(p.y - 5, p.y + 6):
		for x in range(p.x - 5, p.x + 6):
			n += int(town.layout.has(Vector2i(x, y)) and int(town.layout.kind[town.layout.idx(Vector2i(x, y))]) == SettlementLayout.Kind.WATER)
	return n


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
