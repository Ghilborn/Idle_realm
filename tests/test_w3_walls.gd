extends RefCounted
## World rebuild: the walls, towers and gates of cities in stone (WallLayer, S3-09), on unless --walls3d=0. Found by tests/run_tests.gd.

const SEEDS := [7, 3]

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func cases() -> Array:
	return [["world3d: city walls join without gaps and every piece of wall has its parts", joined],
		["world3d: towers and gates of city walls stand where the layout has them and leave the way through free", towers],
		["world3d: city walls are on, and with --walls3d=0 nothing of them is there", off]]


static func town_of(seed_value: int) -> SettlementTown:
	var g := WorldCache.shared(seed_value, GameData.load_json("res://data/world_gen.json"))
	return g.town


## Every open side of every cell of wall has a face, a foot and an edge on its walk; where two cells follow each other the stones go on; the parts exist.
func joined() -> void:
	var known := WallLayer.numbers()
	for s: int in SEEDS:
		var town := town_of(s)
		var kind := func(c: Vector2i) -> String: return WallLayer.drawn_at(town, c)
		var bad: Array[String] = []
		var cells := 0
		for p: Dictionary in town.wall_pieces:
			if p.kind != "wall":
				continue
			var castle: bool = p.owner == "castle"
			var out := func(c: Vector2i) -> bool: return WallLayer.outside(town, c, castle)
			var cell: Vector2i = p.rect.position
			cells += 1
			for light: bool in [true, false]:
				var list := WallLayer.pieces(cell, kind, out, light)
				for q: Array in list:
					if not known.has(q[0]):
						bad.append("no model %s" % q[0])
				for i in 2:
					var d: Vector2i = WallLayer.SIDES[i]
					var open := not String(kind.call(cell + d)) in ["wall", "tower"]
					var faces := list.filter(func(q: Array) -> bool: return q[1] == i and (String(q[0]).begins_with("out_") or String(q[0]).begins_with("in_")) and not String(q[0]).contains("lead"))
					var edges := list.filter(func(q: Array) -> bool: return q[1] == i and (String(q[0]).begins_with("rim_") or String(q[0]).begins_with("kerb_")))
					if faces.size() != int(open) or edges.size() != int(open):
						bad.append("%s side %d: open %s, %d faces, %d edges" % [cell, i, open, faces.size(), edges.size()])
					var right := WallLayer.EAST if i == 0 else WallLayer.NORTH
					if WallLayer.number(cell + right, i) != posmod(WallLayer.number(cell, i) + 1, WallLayer.LONG):
						bad.append("%s side %d: the stones don't go on" % [cell, i])
					if light and open:  # a stone that goes over the border is all there: on the left cell, or cut and led in
						var on_: bool = kind.call(cell + right) == "wall" and not String(kind.call(cell + right + d)) in ["wall", "tower"] and out.call(cell + right + d) == out.call(cell + d)
						if String(faces[0][0]).contains("_cut") == on_:
							bad.append("%s side %d: a stone ends in the air" % [cell, i])
				if list.filter(func(q: Array) -> bool: return String(q[0]).begins_with("walk_")).size() != 1:
					bad.append("%s has no walk" % cell)
		_check(cells > 100, "seed %d has only %d cells of wall" % [s, cells])
		_check(bad.is_empty(), "seed %d: %s" % [s, bad.slice(0, 6)])


func towers() -> void:
	var known := WallLayer.numbers()
	for s: int in SEEDS:
		var town := town_of(s)
		var pl := WallLayer.plan(town)
		var bad: Array[String] = []
		for p: Dictionary in town.wall_pieces:
			if not p.kind in ["tower", "gatehouse"]:
				continue
			for y in range(p.rect.position.y, p.rect.end.y):
				for x in range(p.rect.position.x, p.rect.end.x):
					var c := Vector2i(x, y)
					if not pl.at.has(c) and WallLayer.drawn_at(town, c) != "wall":
						bad.append("nothing stands on %s" % c)
		for t: Dictionary in pl.towers:
			for light: bool in [true, false]:
				for q: Array in WallLayer.tower_parts(town, t, light):
					if not known.has(q[0]):
						bad.append("no model %s" % q[0])
			_check(not WallLayer.tower_shade(t, Vector3.ZERO).is_empty(), "a tower throws no shadow")
		var spanned := 0  # (a gate that the layout bends round a corner, or gives no two towers, stays an open gap: seed 3's castle)
		for g: Dictionary in town.layout.gates:
			if g.type in ["gate", "castle_gate"] and straight(town, g):
				spanned += 1
		_check(spanned >= 4 and pl.gates.size() == spanned, "seed %d: %d of %d straight gates have an arch" % [s, pl.gates.size(), spanned])
		for g: Dictionary in pl.gates:
			for q: Array in WallLayer.gate_parts(town, g, true) + WallLayer.gate_parts(town, g, false):
				if not known.has(q[0]):
					bad.append("no model %s" % q[0])
				elif String(q[0]).begins_with("gate_"):  # nothing below the walkers' heads where they go
					for v: Vector3 in (q[1] as Transform3D) * (known[q[0]].arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array):
						var inside := Rect2(Vector2.ZERO, g.rect.size).grow(-0.45)
						if v.y > 0.02 and v.y < 2.0 and inside.has_point(Vector2(v.x, v.z)):
							bad.append("%s stands in the way at %s" % [q[0], v])
							break
			for i in g.ends.size():
				var hangs := WallLayer.hangs_at_gate(town, pl.towers[g.ends[i]])
				_check(hangs.size() == 2, "nothing hangs at a gatehouse")
		_check(bad.is_empty(), "seed %d: %s" % [s, bad.slice(0, 6)])


## Do the cells of this gate lie in one row, with a tower of the layout at either end?
static func straight(town: SettlementTown, g: Dictionary) -> bool:
	var cells: Array = g.members.map(func(j: int) -> Vector2i: return town.layout.cell(j) + town.origin)
	var r := Rect2i(cells[0], Vector2i.ONE)
	for c: Vector2i in cells:
		r = r.merge(Rect2i(c, Vector2i.ONE))
	if mini(r.size.x, r.size.y) != 1:
		return false
	var way := Vector2i(1, 0) if r.size.x > 1 else Vector2i(0, 1)
	return [r.position - way, r.end - Vector2i.ONE + way].all(func(c: Vector2i) -> bool:
		return town.wall_pieces.any(func(p: Dictionary) -> bool: return p.kind in ["tower", "gatehouse"] and (p.rect as Rect2i).has_point(c)))


func off() -> void:
	var was := WallLayer.on
	WallLayer.on = -1
	_check(WallLayer.wanted(), "city walls are off")
	WallLayer.on = 0
	var layer := WallLayer.new()
	_check(not layer.wants("wall"), "the layer takes the walls though it is off")
	var g := WorldCache.shared(7, GameData.load_json("res://data/world_gen.json"))
	_check(WallLayer.flames(g, g.town.wall_pieces[0]).is_empty(), "torches burn at walls that are not there")
	layer.step(0.1)
	_check(layer.is_ready(Vector2i.ZERO) and layer.get_child_count() == 0, "the layer does something though it is off")
	layer.free()
	WallLayer.on = 1
	var lit := 0
	for p: Dictionary in g.town.wall_pieces:
		lit += WallLayer.flames(g, p).size()
	_check(lit > 10, "only %d torches in the whole town" % lit)
	WallLayer.on = was
