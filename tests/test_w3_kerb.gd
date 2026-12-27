extends RefCounted
## World rebuild: the kerb of the town roads (KerbLines, Kerb3D; stages/stage_2.md S2-41). Run from tests/run_tests.gd.

const SEED := 7
var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func cases() -> Array:
	return [["world3d: the kerb turns corners without a gap", corners], ["world3d: the kerb lines the city's roads", city],
		["world3d: after a jump the kerb lies as it does after a fresh start", jump]]


## A made-up street: corners both ways, a slanting edge, two roads that touch at a corner, a door.
func corners() -> void:
	var rows := ["............", ".#########..", ".#######....", ".###..###...", ".###.....##.", ".###......#.", "............"]
	var kind_at := func(c: Vector2i) -> int:
		if c.y < 0 or c.y >= rows.size() or c.x < 0 or c.x >= 12:
			return KerbLines.LOOSE
		return KerbLines.PAVED if String(rows[c.y])[c.x] == "#" else KerbLines.LOOSE
	var lines := KerbLines.new(kind_at, func(c: Vector2i) -> bool: return c == Vector2i(3, 0))
	_check(lines.border(Vector2i(3, 1), Vector2i(3, 0)) == KerbLines.LOW, "no lowered stone at the door")
	_check(lines.border(Vector2i(4, 1), Vector2i(4, 0)) == KerbLines.KERB, "no kerb beside the door")
	_check(lines.border(Vector2i(2, 2), Vector2i(3, 2)) == KerbLines.NONE, "a kerb in the middle of the road")
	_closed(lines, Rect2i(-1, -1, 15, 10), "the made-up street")
	_check(absf(KerbLines.nearest(lines, Vector2(6.5, 1.0)).x) < 0.05 and KerbLines.nearest(lines, Vector2(6.5, 1.0)).y > 0.1, "nobody steps up onto the kerb: %s" % KerbLines.nearest(lines, Vector2(6.5, 1.0)))
	_check(KerbLines.nearest(lines, Vector2(3.5, 1.0)).y < 0.1, "the lowered stone is high")
	_check(KerbLines.nearest(lines, Vector2(5.5, 2.5)).x > 0.4, "a step up in the middle of the road")
	# A cell is paved over: the line follows, and only then.
	_check(not lines.forget(Rect2i(0, 0, 12, 7)), "the kerb is laid anew though nothing changed")
	rows[2] = ".########..."
	_check(lines.forget(Rect2i(8, 2, 1, 1)), "a new piece of road gets no kerb")
	_closed(lines, Rect2i(-1, -1, 15, 10), "the changed street")
	var side := lines.sides(Vector2i(0, 0), 25)
	for y in 7:
		for x in 12:
			var v := side[(y * 2 + 1) * 25 + x * 2 + 1]  # the middle of the cell
			var road: bool = kind_at.call(Vector2i(x, y)) == KerbLines.PAVED
			_check(v == KerbLines.FAR or (v > 0.0) == road, "cell %d, %d lies on the wrong side of the kerb (%.2f)" % [x, y, v])


## Every span ends where the next one begins, and runs the same way there: no gap between their stones.
func _closed(lines: KerbLines, rect: Rect2i, what: String) -> int:
	var starts := {}
	var stops := {}
	var many := 0
	for y in range(rect.position.y, rect.end.y):
		for x in range(rect.position.x, rect.end.x):
			for s: Dictionary in lines.spans_at(Vector2i(x, y)):
				many += 1
				if not s.ends[0]:
					starts[(s.at[0] as Vector2).snappedf(0.001)] = s.from
				if not s.ends[1]:
					stops[(s.at[-1] as Vector2).snappedf(0.001)] = s.to
				var j := KerbLines.joints(s, s.dice)
				for i in range(1, j.size()):
					_check(j[i] - j[i - 1] > 0.12 and j[i] - j[i - 1] < 0.75, "%s: a stone of %.2f at %d, %d" % [what, j[i] - j[i - 1], x, y])
	var inside := Rect2(rect).grow(-2.0)
	for p: Vector2 in stops:
		_check(not inside.has_point(p) or (starts.has(p) and (starts[p] as Vector2).is_equal_approx(stops[p])), "%s: the kerb is broken at %s" % [what, p])
	return many


## The home city: every paved road is lined, no kerb runs through a house, and no chunk gets too heavy.
func city() -> void:
	var gen := WorldCache.shared(SEED, runner.get("_world_cfg"))
	var world := WorldMap.new()
	world.draws = false
	world.setup(gen, runner.get("_world_cfg"))
	(runner.get("root") as Node).add_child(world)
	var ground := Ground3D.new()
	ground.world = world
	var town := gen.town
	var lines := KerbLines.of_world(gen, ground.world_kind)
	var middle := Rect2i(town.spawn_cell - Vector2i(40, 40), Vector2i(80, 80))
	var many := _closed(lines, middle, "the city")
	_check(many > 300, "only %d pieces of kerb in the city" % many)
	var low := 0
	for y in range(middle.position.y, middle.end.y):
		for x in range(middle.position.x, middle.end.x):
			var c := Vector2i(x, y)
			for s: Dictionary in lines.spans_at(c):
				low += int(s.tall[0] < 0.1)
				for p: Vector2 in s.at:
					var there := town.building_at(Vector2i(p.floor()))
					var deep := minf(minf(fposmod(p.x, 1.0), 1.0 - fposmod(p.x, 1.0)), minf(fposmod(p.y, 1.0), 1.0 - fposmod(p.y, 1.0)))
					_check(there.is_empty() or deep < 0.13, "the kerb runs through %s at %s" % [there.get("type", "?"), p])
	_check(low > 0, "no lowered stones in the city")
	_check(town.layout.islands.is_empty() or lines.rings_in(Rect2(town.bounds)).size() == town.layout.islands.size(), "an island has no ring")
	var kerb := Kerb3D.new()
	kerb.lines = lines
	var chunk := Vector2i(town.spawn_cell.x >> 4, town.spawn_cell.y >> 4)
	var a := kerb.make(chunk)
	var b := kerb.make(chunk)
	_check(a != null and a.surface_get_array_index_len(0) / 3 < 3500, "too many triangles, or no kerb round the spawn")
	_check(a != null and a.surface_get_arrays(0)[Mesh.ARRAY_VERTEX] == b.surface_get_arrays(0)[Mesh.ARRAY_VERTEX], "the same chunk is laid differently the second time")
	kerb.free()
	ground.free()
	world.free()


## Two places of the city one after the other, as after a waystone: what the screen shows is only ready when its kerb is, and the first
## place leaves nothing wrong behind.
func jump() -> void:
	var origin := Iso3D.origin
	var gen := WorldCache.shared(SEED, runner.get("_world_cfg"))
	var world := WorldMap.new()
	world.draws = false
	world.setup(gen, runner.get("_world_cfg"))
	world.load_radius_chunks = 1
	(runner.get("root") as Node).add_child(world)
	var ground := Ground3D.new()
	(runner.get("root") as Node).add_child(ground)
	ground.world = world
	ground._look_into(world)
	var known := {}
	ground.kerb_known.connect(func(c: Vector2i) -> void: known[c] = true)
	var fresh := KerbLines.of_world(gen, ground.world_kind)
	var kerbs := 0
	for at: Vector2i in [Vector2i(50, -28), Vector2i(57, -24)]:
		Iso3D.origin = at
		world.update_around(at)
		var mid := world.cell_to_chunk(at)
		var seen: Array[Vector2i] = []
		for d: Vector2i in [Vector2i.ZERO, Vector2i(1, 0), Vector2i(0, 1), Vector2i(-1, 0), Vector2i(0, -1)]:
			seen.append(mid + d)
		for c in seen:  # (as the view does: first what is loaded, without a look at what lies beyond)
			while not ground._chunks.has(c) and not ground.load_chunk(c):
				pass
		ground._send()
		for c in ground.round_them(seen):
			world._load_chunk(c)
		_check(ground.round_them(seen).is_empty(), "the ground asks for ever more chunks round %s" % at)
		for c in seen:
			var tries := 0
			while not ground.is_ready(c) and tries < 5000:
				tries += 1
			_check(tries < 5000, "chunk %s is never ready" % c)
			if not ground._in_town(c * 16):
				continue
			_check(known.has(c) and not ground._rough.has(c), "chunk %s shows without its kerb" % c)
			for y in 16:
				for x in 16:
					var cell := c * 16 + Vector2i(x, y)
					var a := ground.kerb.spans_at(cell)
					var b := fresh.spans_at(cell)
					kerbs += b.size()
					_check(a.size() == b.size() and (a.is_empty() or a[0].at == b[0].at), "the kerb at %s is not that of a fresh start" % cell)
	_check(kerbs > 50, "only %d pieces of kerb were compared" % kerbs)
	ground.free()
	world.free()
	Iso3D.origin = origin
