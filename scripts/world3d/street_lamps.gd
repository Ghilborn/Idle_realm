class_name StreetLamps
extends WorldLayer3D
## Where the lampposts of a town stand (owner, 2026-12-26: "on a curb or against a wall, they shouldn't just be randomly in the middle of the
## street"): on the loose strip right behind a kerb, or at the corner of a house that stands on the paving, the lantern's arm over the
## street; clear of doors, their paths, windows, stalls, trees and bushes. Nobody lists them: whether a place has one follows from the
## places round it alone, so every chunk comes to the same lamps, in every town. It draws nothing: PieceLayer and LampKeeper are told of
## them as of any prop.

const ROWS := 2  # rows of corner points looked at in one go
const FEW := 10  # places settled in one go

var _chunks := {}  # chunk -> Array of items
var _jobs := {}  # chunk -> {row, spots, open, at}

static var _spots := {}  # corner point of the cells -> Array of spots there; ring -> its spots
static var _shelf := {}  # a square of 8 x 8 cells -> the things of the town near it
static var _shelf_of := []
static var _of: WorldGenerator  # ... of this world


static func cfg() -> Dictionary:
	return PieceLayer.cfg().street_lamps


func load_chunk(chunk: Vector2i) -> bool:
	if view.ground == null or view.ground.kerb == null or world.generator == null:
		return true
	if not _jobs.has(chunk):
		_jobs[chunk] = begin(chunk, world.chunk_size)
	if not go_on(world.generator, view.ground.kerb, _jobs[chunk]):
		return false
	var out: Array = []
	for s: Dictionary in _jobs[chunk].out:
		out.append(world.item_3d("prop", s.cell, _data(s)))
	out.append_array(_strong(chunk))
	_jobs.erase(chunk)
	_forget(chunk)
	_chunks[chunk] = out
	for item: Dictionary in out:
		view._on_item_made(chunk, item)
	return true


func free_chunk(chunk: Vector2i) -> void:
	_jobs.erase(chunk)
	_forget(chunk)


func _forget(chunk: Vector2i) -> void:
	for item: Dictionary in _chunks.get(chunk, []):
		view._on_item_freed(chunk, item)
	_chunks.erase(chunk)


## A house was built or a street laid there.
func refresh(chunk: Vector2i, rect: Rect2i) -> void:
	for y in range(rect.position.y - 3, rect.end.y + 4):
		for x in range(rect.position.x - 3, rect.end.x + 4):
			_spots.erase(Vector2i(x, y))
	while not load_chunk(chunk):
		pass


## The thing PieceLayer sets down: its post stands a little behind the middle of the model, `post` in things.json.
static func _data(s: Dictionary) -> Dictionary:
	var c := cfg()
	var middle: Vector2 = s.at + s.out * float(c.post)
	var off := middle - Vector2(s.cell) - Vector2(0.5, 0.5)
	return {"kind": "lantern", "cell": s.cell, "x": off.x, "z": off.y, "turn": rad_to_deg(atan2(s.out.x, s.out.y)), "power": float(s.get("power", c.power)), "weak": bool(s.get("weak", false)), "flame": s.at + s.out * float(c.arm)}.merged(s.get("pool", {}))


## The strong lights of a town with a light plan (LightPlan, layout version 9): lampposts at the corners of houses, and
## braziers, beside a door or gate too, until ## the pieces of the square and the yards are made.
func _strong(chunk: Vector2i) -> Array:
	var out: Array = []
	var town := planned(world.generator, chunk * world.chunk_size + Vector2i.ONE * (world.chunk_size / 2))
	if town == null:
		return out
	var rect := Rect2i(chunk * world.chunk_size, Vector2i.ONE * world.chunk_size)
	var t: Array = LightPlan.cfg().tint
	var pool := {"wide": float(LightPlan.cfg().wide), "farther": float(LightPlan.cfg().farther), "tint": Color(t[0], t[1], t[2])}
	for l: Dictionary in town.layout.lights:
		var c := Vector2i(l.get("stand", l.cell)) + town.origin
		if int(l.rank) != 2 or not rect.has_point(c):
			continue
		if l.has("out"):  # (a lamppost at the corner of a house)
			var way := Vector2(l.out)
			var foot := Vector2(c) + Vector2(0.5, 0.5) + Vector2(l.along) * 0.3 - way * (0.5 - float(cfg().from_wall))
			out.append(world.item_3d("prop", c, _data({"cell": c, "at": foot, "out": way, "power": float(LightPlan.cfg().strong) * 1.3})))
			out[-1].data.merge(pool)
		else:
			out.append(world.item_3d("prop", c, {"kind": "brazier", "cell": c, "power": float(LightPlan.cfg().strong)}.merged(pool)))
	return out


## The town at `cell` if its lights are planned, else null.
static func planned(gen: WorldGenerator, cell: Vector2i) -> SettlementTown:
	var town := TerrainArt.town_at(gen, cell)
	return town if town != null and not town.layout.lamps.is_empty() else null


## In a town with a light plan a lamppost stands only where the plan wants one: of all places near a planned lamp the nearest one.
static func _as_planned(town: SettlementTown, rect: Rect2i, all: Array) -> Array:
	var out: Array = []
	var own := _of_stage(town, rect, all)
	if not own.is_empty() and rect.has_point(own.cell):
		out.append(own)
	for l: Dictionary in town.layout.lamps:
		var want := Vector2(Vector2i(l.cell) + town.origin) + Vector2(0.5, 0.5)
		if not rect.grow(5).has_point(Vector2i(want)):
			continue
		var best := {}
		var least := 4.0
		for s: Dictionary in all:
			var d := want.distance_to(s.at)
			if d < least or d == least and not best.is_empty() and float(s.dice) < float(best.dice):
				least = d
				best = s
		if not best.is_empty() and rect.has_point(best.cell) and not out.any(func(o: Dictionary) -> bool: return o.at == best.at) and (own.is_empty() or (own.at as Vector2).distance_to(best.at) > 4.0):
			out.append(best.merged({"weak": true, "power": float(LightPlan.cfg().lamp) * float(l.power) / float((LightPlan.cfg().weak as Array)[0])}))
	return out


## The lamppost over the minstrel in the square: a strong one, at the kerb beside them.
static func _of_stage(town: SettlementTown, rect: Rect2i, all: Array) -> Dictionary:
	var c: Vector2i = town.stage.get("lamp", SettlementTown.NO_CELL)
	if c == SettlementTown.NO_CELL or not rect.grow(8).has_point(c):
		return {}
	var seat := Vector2(town.stage.cell) + Vector2(0.5, 0.5)
	var best := {}
	var least := 5.0
	for s: Dictionary in all:
		var d := (s.at as Vector2) - seat
		var off := d.length() + maxf(0.0, -0.5 - (d.x + d.y) * 0.7071) * 2.0 + maxf(0.0, 1.2 - d.length()) * 4.0  # (not behind their back)
		if off < least:
			least = off
			best = s
	var t: Array = LightPlan.cfg().tint
	return {} if best.is_empty() else best.merged({"power": float(LightPlan.cfg().strong) * float(cfg().stage), "pool": {"wide": float(LightPlan.cfg().wide), "farther": float(LightPlan.cfg().farther), "tint": Color(t[0], t[1], t[2])}})


# --- the rule --------------------------------------------------------------------------------------------------------------

## The work for one chunk, for go_on(); then `out` has its lamps: {at: the post's foot in cells, out: towards the street, cell, wall}.
static func begin(chunk: Vector2i, n: int) -> Dictionary:
	var rect := Rect2i(chunk * n, Vector2i(n, n))
	return {"rect": rect, "row": 0, "all": [], "open": null, "out": []}


static func go_on(gen: WorldGenerator, kerb: KerbLines, job: Dictionary) -> bool:
	if _of != gen or _spots.size() > 60000:
		_of = gen
		_spots.clear()
	var apart := float(cfg().apart)
	var rect: Rect2i = job.rect
	var wide := rect.grow(ceili(apart) + 1)
	if job.row < wide.size.y:
		for y in range(wide.position.y + int(job.row), mini(wide.position.y + int(job.row) + ROWS, wide.end.y)):
			for x in range(wide.position.x, wide.end.x):
				job.all.append_array(_at_corner(gen, kerb, Vector2i(x, y)))
		job.row += ROWS
		return false
	if job.open == null:
		for line in kerb.rings_in(Rect2(wide)):
			job.all.append_array(_on_ring(gen, line))
		job.open = (job.all as Array).filter(func(s: Dictionary) -> bool: return rect.has_point(s.cell))
		var town := planned(gen, rect.get_center())
		if town != null:
			job.out = _as_planned(town, rect, job.all)
			return true
		return false
	for i in FEW:
		if (job.open as Array).is_empty():
			return true
		var s: Dictionary = job.open.pop_back()
		var best := true
		for o: Dictionary in job.all:
			if o.dice < s.dice and (o.at as Vector2).distance_squared_to(s.at) < apart * apart:
				best = false
				break
		if best:
			job.out.append(s)
	return false


## All lamps of a stretch of land at once (tests, tools).
static func all_in(gen: WorldGenerator, kerb: KerbLines, chunk: Vector2i, n := 16) -> Array:
	var job := begin(chunk, n)
	while not go_on(gen, kerb, job):
		pass
	return job.out


## The places at one corner point of the cells: behind the kerb that passes it, and at the corner of a house.
static func _at_corner(gen: WorldGenerator, kerb: KerbLines, v: Vector2i) -> Array:
	if _spots.has(v):
		return _spots[v]
	var out: Array = []
	_spots[v] = out
	var a := kerb.kind(v)
	var b := kerb.kind(v + Vector2i(-1, -1))
	var c := kerb.kind(v + Vector2i(0, -1))
	var d := kerb.kind(v + Vector2i(-1, 0))
	if not KerbLines.PAVED in [a, b, c, d]:
		return out
	var town := TerrainArt.town_at(gen, v)
	if town == null:
		return out
	if KerbLines.LOOSE in [a, b, c, d]:
		var high := float(KerbLines.cfg().high)
		for s: Dictionary in kerb.spans_at(v):
			if minf(s.tall[0], s.tall[1]) < high or s.ends[0] or s.ends[1]:
				continue
			var on := KerbLines.place(s, float(s.long) * 0.5)
			var in_ := Vector2(-on[1].y, on[1].x)
			var p: Vector2 = on[0] + in_ * float(cfg().behind)
			var loose := func(q: Vector2) -> bool: return kerb.kind(Vector2i(q.floor())) == KerbLines.LOOSE
			if loose.call(p) and loose.call(p + in_ * 0.3) and loose.call(p + on[1] * 0.45) and loose.call(p - on[1] * 0.45) and is_clear(gen, town, p, -in_):
				out.append(_spot(gen, p, -in_, false))
	elif KerbLines.STOP in [a, b, c, d]:
		for e: Array in [[Vector2i(-1, -1), Vector2(0, 1), Vector2(1, 0)], [Vector2i(0, -1), Vector2(0, 1), Vector2(-1, 0)], [Vector2i(-1, -1), Vector2(1, 0), Vector2(0, 1)], [Vector2i(-1, 0), Vector2(1, 0), Vector2(0, -1)]]:
			var wall: Vector2i = v + e[0]  # the last cell of a wall whose outside is `e[1]` and that ends at v; e[2]: on from there
			var way := Vector2i(e[1])
			var on := Vector2i(e[2])
			if town.building_at(wall).is_empty() or not town.building_at(wall + on).is_empty() or not town.building_at(wall + way).is_empty():
				continue
			if [wall + way, wall + way * 2, wall + way + on, wall + on].any(func(q: Vector2i) -> bool: return kerb.kind(q) != KerbLines.PAVED):
				continue
			var p: Vector2 = Vector2(v) + (e[1] as Vector2) * float(cfg().from_wall)
			if is_clear(gen, town, p, e[1]):
				out.append(_spot(gen, p, e[1], true))
	return out


static func _on_ring(gen: WorldGenerator, line: Dictionary) -> Array:
	var key: Vector2 = line.at[0]
	if _spots.has(key):
		return _spots[key]
	var out: Array = []
	_spots[key] = out
	for i in int(line.long / 0.7):
		var on := KerbLines.place(line, i * 0.7)
		var in_ := Vector2(-on[1].y, on[1].x)
		var p: Vector2 = on[0] + in_ * float(cfg().behind)
		var town := TerrainArt.town_at(gen, Vector2i(p.floor()))
		if town != null and town.is_island(Vector2i((p + in_ * 0.3).floor())) and is_clear(gen, town, p, -in_):
			out.append(_spot(gen, p, -in_, false))
	return out


static func _spot(gen: WorldGenerator, p: Vector2, way: Vector2, wall: bool) -> Dictionary:
	var c := cfg()
	# (first where there is a kerb; and rather where the camera sees the lantern hang before its post)
	var dice := gen.cell_random(Vector2i((p * 4.0).floor()), 330) + (1.0 if wall else 0.0) + (float(c.turned) if way.dot(Vector2(0.7071, 0.7071)) < -0.3 else 0.0)
	return {"at": p, "out": way.normalized(), "cell": Vector2i(p.floor()), "wall": wall, "dice": dice}


static func _shelf_at(cell: Vector2i) -> Vector2i:
	return Vector2i(cell.x >> 3, cell.y >> 3)


## The things of a town that lie near a cell. A town has hundreds of them, and every place for a lamp is asked about.
static func _props_by(town: SettlementTown, cell: Vector2i) -> Array:
	var key := [town.get_instance_id(), town.props.size()]
	if key != _shelf_of:
		_shelf_of = key
		_shelf.clear()
		for t: Dictionary in town.props:
			var far := ceili(float(PieceLayer.cfg().sized.get(t.kind, 1)) * 0.5) + 3  # (as far as is_clear keeps off, and a cell more)
			var from := _shelf_at(Vector2i(t.cell) - Vector2i.ONE * far)
			var to := _shelf_at(Vector2i(t.cell) + Vector2i.ONE * far)
			for y in range(from.y, to.y + 1):
				for x in range(from.x, to.x + 1):
					if not _shelf.has(Vector2i(x, y)):
						_shelf[Vector2i(x, y)] = []
					_shelf[Vector2i(x, y)].append(t)
	return _shelf.get(_shelf_at(cell), [])


## No door, stall, tree or bush in the way of a post there, whose arm points along `way`.
static func is_clear(gen: WorldGenerator, town: SettlementTown, p: Vector2, way: Vector2) -> bool:
	var c := cfg()
	var cell := Vector2i(p.floor())
	if not town.building_at(cell).is_empty() or not town.building_at(Vector2i((p + way * float(c.arm)).floor())).is_empty():
		return false
	for y in range(-1, 2):
		for x in range(-1, 2):
			var q := cell + Vector2i(x, y)
			var code := town.plant_at(q)
			var far := p.distance_to(Vector2(q) + Vector2(0.5, 0.5))
			if SettlementPlanting.is_blocking(code) and far < 1.3 or code in [SettlementPlanting.BUSH_SMALL, SettlementPlanting.BUSH_BERRY, SettlementPlanting.FERN] and far < 0.85:
				return false
	for b: Dictionary in town.buildings:
		var r: Rect2i = b.rect
		if not r.grow(3).has_point(cell):
			continue
		if HouseShapes.in_the_way(b, p):
			return false
		if b.get("door") is Vector2i:
			var door := Vector2(b.door) + Vector2(0.5, 0.5)
			var to := Vector2(KerbLines._way_out(b))
			for i in 4:
				if p.distance_to(door + to * i) < (2.2 if i < 2 else 1.3):
					return false
			if to.x + to.y > 0.0:  # nor between the door and the camera, which looks along (-1, -1)
				var out := (p - door).dot(to) - 0.5
				if out > 0.0 and out < 3.0 and absf((p - door).dot(Vector2(to.y, to.x)) - out) < 0.6:
					return false
	for t: Dictionary in _props_by(town, cell):
		var wide := float(PieceLayer.cfg().sized.get(t.kind, 1)) * 0.5
		if Vector2(t.cell).distance_to(p - Vector2(0.5, 0.5)) < wide + (1.4 if String(t.kind) == "stall" else 1.7 if String(t.kind).begins_with("statue") else 0.9):
			return false
	return true


## Is there a lamppost within `far` of a place? Known once its chunk came by.
func by_lamp(p: Vector2, far: float) -> bool:
	var chunk := Vector2i((p / world.chunk_size).floor())
	for item: Dictionary in _chunks.get(chunk, []):
		if p.distance_to(Vector2(item.data.cell) + Vector2(0.5 + float(item.data.get("x", 0.0)), 0.5 + float(item.data.get("z", 0.0)))) < far:
			return true
	return false
