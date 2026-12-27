class_name Hedges3D
## Hedges laid along rows of cells (tools/world3d/pieces/hedges_town.py): one piece for each cell, every row with a round end, corners where two meet.
## Nobody plans a T or a crossing: there is no piece for one. The hedges of the towns are solid
## (WorldGenerator.hedge_at) on exactly the cells where they are drawn; things.json "town_hedges" switches both.

const STRAIGHT := ["tr_bush_hedge", "tr_bush_hedge_b"]
const CORNER := "tr_bush_hedge_corner"
const END := "tr_bush_hedge_end"
## Which piece stands where, by the neighbours that are hedge too (1 west, 2 south, 4 east, 8 north): [corner or end, turn in degrees].
const BENT := {3: [CORNER, 0.0], 6: [CORNER, 90.0], 12: [CORNER, 180.0], 9: [CORNER, 270.0], 1: [END, 0.0], 2: [END, 90.0], 4: [END, 180.0], 8: [END, 270.0]}
const OPEN: Array[int] = [WorldGenerator.Tile.GRASS, WorldGenerator.Tile.TALL_GRASS, WorldGenerator.Tile.SAND]  # what a hedge can grow on
const GAP := 3  # cells
const ROOM := 8  # cells: nobody lives in less
const UNKNOWN := -1  # in SettlementTown.hedge_row: nobody has asked for this cell yet; then 1 or 0
const AROUND: Array[Vector2i] = [Vector2i(-1, -1), Vector2i(0, -1), Vector2i(1, -1), Vector2i(-1, 0), Vector2i(1, 0), Vector2i(-1, 1), Vector2i(0, 1), Vector2i(1, 1)]
const ROUND: Array[Vector2i] = [Vector2i.LEFT, Vector2i.DOWN, Vector2i.RIGHT, Vector2i.UP]

static var _put := -1


## {cell: [piece, turn in degrees]}
static func plan(cells: Dictionary) -> Dictionary:
	var out := {}
	for c: Vector2i in cells:
		var beside := 0
		for i in 4:
			beside |= int(cells.has(c + ROUND[i])) << i
		if BENT.has(beside):
			out[c] = BENT[beside]
		else:
			out[c] = [STRAIGHT[(c.x + c.y) & 1], (90.0 if beside & 10 and not beside & 5 else 0.0) + 180.0 * ((c.x + c.y) >> 1 & 1)]
	return out


## Do hedges stand round the towns? Drawn and solid, or neither. Only with the 3D view (the old one draws none, and nobody may walk into
## something unseen), and the same for the whole run of the game, as SetCatalogue.in_towns.
static func on() -> bool:
	return bool(PieceLayer.cfg().town_hedges) and (SetCatalogue.in_towns() if _put < 0 else _put == 1)


## For tests: 1, 0, or -1 = ask again. A town already laid out needs lay() again, its world the tiles forgotten.
static func put(how: int) -> void:
	_put = how


## Notes where the hedge of a town may stand (SettlementTown.hedge_row), when its plan asks for one (SettlementLayout.fence): not in streets or
## ways to doors or within a cell of them, nor where something stands. No ground is shut in: where the row closes some off, it gets a gap.
static func lay(town: SettlementTown) -> void:
	town.hedge_row = {}
	town._walk_open = PackedByteArray()
	town._svc_fields = {}
	if not on() or String(town.layout.fence.get("style", "")) != "hedge":
		return
	var free := {}
	for b: Dictionary in town.layout.buildings:
		var front := town.layout.door_front(b)
		for c: Vector2i in SettlementLayout.way_to_door(front, front - Vector2i(b.door)) + [front]:
			free[c + town.origin] = true
	for p: Dictionary in town.props:
		free[p.cell] = true
	var row := {}
	for c: Vector2i in town.layout.fence.cells:
		var at := c + town.origin
		if town.tile_kind(at) in [-1] + OPEN and not free.has(at) and not AROUND.any(func(w: Vector2i) -> bool: return town.is_street(at + w) or free.has(at + w)):
			row[at] = UNKNOWN
	_open_gaps(town, row)
	town.hedge_row = row


## Every patch of open ground that the row cuts off from the streets and from the land outside gets a gap, GAP cells wide.
static func _open_gaps(town: SettlementTown, row: Dictionary) -> void:
	var lay_ := town.layout
	var w := lay_.size.x
	var n := lay_.kind.size()
	var part := PackedInt32Array()  # -1 blocked, 0 not seen, 1 reached, 2.. shut in
	part.resize(n)
	var kinds := {}  # how part begins: -1 blocked, 0 open, 1 a street
	for k: int in SettlementTown.Kind.values():
		kinds[k] = -1 if k in [SettlementTown.Kind.BUILDING, SettlementTown.Kind.PROP, SettlementTown.Kind.WALL, SettlementTown.Kind.WATER, SettlementTown.Kind.ROCK] else \
			1 if k in [SettlementTown.Kind.ROAD, SettlementTown.Kind.PLAZA, SettlementTown.Kind.ALLEY, SettlementTown.Kind.DOCK] else 0
	var seeds := PackedInt32Array()
	for i in n:
		part[i] = kinds[town._k[i]]
		if part[i] == 1 or (part[i] == 0 and (i < w or i >= n - w or i % w == 0 or i % w == w - 1)):
			seeds.append(i)
	for c: Vector2i in row:
		part[lay_.idx(c - town.origin)] = -1
	_fill(part, seeds, 1, w)
	var next := 2
	for i in n:
		if part[i] == 0:
			_fill(part, PackedInt32Array([i]), next, w)
			next += 1
	for id in range(2, next):
		var best := Vector2i.ZERO
		var most := -1
		for c: Vector2i in row:
			for d: Vector2i in ROUND:
				if _part(town, part, c + d) != id or _part(town, part, c - d) != 1:
					continue
				var side := Vector2i(d.y, d.x)
				var long := 0  # how far the row goes on to both sides: a gap in its middle, not at a corner
				while long < 12 and row.has(c + side * (long + 1)) and row.has(c - side * (long + 1)):
					long += 1
				if long > most:
					most = long
					best = c
		if most < 0:
			continue  # (shut in by something else)
		for x in range(-(GAP / 2), GAP / 2 + 1):
			for y in range(-(GAP / 2), GAP / 2 + 1):
				if row.erase(best + Vector2i(x, y)):
					part[lay_.idx(best + Vector2i(x, y) - town.origin)] = 1


static func _part(town: SettlementTown, part: PackedInt32Array, at: Vector2i) -> int:
	return part[town.layout.idx(at - town.origin)] if town.layout.has(at - town.origin) else 1


static func _fill(part: PackedInt32Array, seeds: PackedInt32Array, id: int, w: int) -> void:
	for i in seeds:
		part[i] = id
	while not seeds.is_empty():
		var i := seeds[seeds.size() - 1]
		seeds.resize(seeds.size() - 1)
		if i % w > 0 and part[i - 1] == 0:
			part[i - 1] = id
			seeds.append(i - 1)
		if i % w < w - 1 and part[i + 1] == 0:
			part[i + 1] = id
			seeds.append(i + 1)
		if i >= w and part[i - w] == 0:
			part[i - w] = id
			seeds.append(i - w)
		if i + w < part.size() and part[i + w] == 0:
			part[i + w] = id
			seeds.append(i + w)


## Does the town's hedge stand on this cell of the world, whose ground is `tile`? Asked by WorldGenerator alone, once a cell: everybody else
## asks WorldGenerator.hedge_at. A country road through the row opens it a cell wider on both sides; a cell left alone gets nothing.
static func stands_at(gen: WorldGenerator, town: SettlementTown, at: Vector2i, tile: int) -> bool:
	return town.hedge_row.has(at) and tile in OPEN and _grows(gen, town, at) and ROUND.any(func(w: Vector2i) -> bool: return _grows(gen, town, at + w))


static func _grows(gen: WorldGenerator, town: SettlementTown, at: Vector2i) -> bool:
	var known: int = town.hedge_row.get(at, 0)
	if known == UNKNOWN:
		known = int(gen.town_ground(town, at, true) in OPEN and gen.waystones.at(at).is_empty() and not AROUND.any(func(w: Vector2i) -> bool: return gen.roads.is_road(at + w)) \
			and not ROUND.any(func(w: Vector2i) -> bool: return _nook(gen, town, at + w, w)))
		town.hedge_row[at] = known
	return known == 1


## Is `from` an open spot beside the row with less than ROOM cells to walk on: a clearing between trees that the hedge would close? `ahead`: away from it.
static func _nook(gen: WorldGenerator, town: SettlementTown, from: Vector2i, ahead: Vector2i) -> bool:
	var seen := {from: true}
	var next: Array[Vector2i] = [from]
	var open := 0
	while not next.is_empty():
		var c: Vector2i = next.pop_back()
		if town.hedge_row.has(c):
			continue
		if not town.contains(c):
			return false
		if WorldGenerator.BLOCKING.has(gen.land_tile(c)):
			continue
		open += 1
		if open >= ROOM:
			return false
		for w: Vector2i in ROUND + [ahead]:  # (straight on first: the quickest way to an answer)
			if w == ahead and next.has(c + w):
				next.erase(c + w)
				next.append(c + w)
			elif not seen.has(c + w):
				seen[c + w] = true
				next.append(c + w)
	return open > 0


## The hedge round a town as plan() lays it, in cells of the world, on every cell that it blocks: {} for a town with a fence or nothing.
## `part`: only the cells in it (none: the whole town).
static func of_town(gen: WorldGenerator, town: SettlementTown, part := Rect2i()) -> Dictionary:
	if town == null or town.hedge_row.is_empty():
		return {}
	var cells := {}
	for at: Vector2i in town.hedge_row:
		if (not part.has_area() or part.grow(1).has_point(at)) and gen.hedge_at(at):
			cells[at] = true
	var laid := plan(cells)  # (one cell more all round: what a piece looks like depends on its neighbours)
	if part.has_area():
		for at: Vector2i in cells:
			if not part.has_point(at):
				laid.erase(at)
	return laid
