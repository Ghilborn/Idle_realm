extends RefCounted
## World rebuild: the green at the foot of house walls (WallGreen, S2-36). Found by tests/run_tests.gd.

const SEED := 7
const VILLAGE := Vector2i(-157, -476)  # in the desert
const BOG_VILLAGE := Vector2i(290, 331)  # in the swamp
const LIST := "res://data/world3d/pieces/bushes_town.json"
const HOUSES := 14  # of the city and of the village
const MOST := 700.0  # triangles of the green on one cell of free wall, at the lighter mesh

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func cases() -> Array:
	return [["world3d: the green at house walls is on and names pieces that there are", numbers],
		["world3d: green grows close to the walls, clear of doors, porches and shop fronts", places]]


func numbers() -> void:
	_check(WallGreen.wanted(), "nothing grows at the walls")
	var c: Dictionary = PieceLayer.cfg().walls
	var known: Dictionary = GameData.load_json(LIST)
	for ground: String in ["lawn", "earth", "paved"]:
		var all := 0.0
		var rows: Array = [c[ground].at_corner]
		for m: Array in c[ground].mixes:
			all += float(m[0])
			rows.append_array(m.slice(1))
		_check(absf(all - 1.0) < 0.001, "the shares of %s come to %.2f" % [ground, all])
		for r: Array in rows:
			_check(known.has(r[0]) and PieceLayer.cfg().foot.has(r[0]) and not Plants3D.is_tree(r[0]), "%s is no plant for a wall" % r[0])
			_check(r[0] in PieceLayer._ids(), "nobody loads %s" % r[0])


func places() -> void:
	var known: Dictionary = GameData.load_json(LIST)
	var g := WorldCache.shared(SEED, runner.get("_world_cfg"))
	for town: SettlementTown in [g.town, TerrainArt.town_at(g, VILLAGE), TerrainArt.town_at(g, BOG_VILLAGE)]:
		_check(town != null, "a town of this world is gone")
		if town == null:
			continue
		var many := 0
		var seen := 0
		for b: Dictionary in town.buildings:
			if seen == HOUSES:
				break
			if b.has("set") or bool(b.get("plot", false)) or not b.has("door_front"):
				continue
			seen += 1
			var view := KitHouse.put_right(BuildingKit.assemble(b, {"mode": "full"}), b.type, BuildingKit.cfg().get("shop_types", []), 0)
			var rect := (b.rect as Rect2i).grow(3)
			var into := {}
			var again := {}
			WallGreen.plant(g, town, b, view, rect, into)
			WallGreen.plant(g, town, b, view, rect, again)
			_check(into == again, "other green the second time")
			var weight := 0
			for id: String in into:
				for t: Transform3D in into[id]:
					many += 1
					weight += int(known[id].lod[1])
					_look(g, town, b, view, id, Vector2(rect.position) + Vector2(t.origin.x + 0.5, t.origin.z + 0.5))
			var long := 3.0
			for r: Dictionary in WallGreen.runs(view):
				long += float(r.long)
			_check(weight <= MOST * long, "%.0f triangles on each cell of the walls of the %s at %s" % [weight / long, b.type, b.rect])
		_check(many > seen * 2, "only %d plants at %d houses of %s" % [many, seen, town.town_name if "town_name" in town else "a town"])


func _look(g: WorldGenerator, town: SettlementTown, b: Dictionary, view: Array, id: String, p: Vector2) -> void:
	var name_ := "%s of the %s at %s: %s" % [p, b.type, b.rect, id]
	var cell := Vector2i(p.floor())
	_check(town.building_at(cell).is_empty(), name_ + " grows in a house")
	_check(not town.buildings.any(func(o: Dictionary) -> bool: return o.get("door_front") == cell), name_ + " grows before a door")
	_check(town.props.all(func(o: Dictionary) -> bool: return p.distance_to(Vector2(o.cell) + Vector2(0.5, 0.5)) >= 0.84), name_ + " pokes out of a thing")
	_check([Vector2i.RIGHT, Vector2i.DOWN].any(func(w: Vector2i) -> bool: return not town.building_at(cell - w).is_empty() and g.is_walkable(cell + w)), name_ + " fills a lane of one cell")
	var near := INF
	for part: Rect2i in BuildingShape.parts_of(b):
		near = minf(near, p.distance_to(p.clamp(Vector2(part.position), Vector2(part.end))))
	_check(near > 0.05 and near < 0.75, name_ + " stands %.2f from the wall" % near)
	for o: Dictionary in view:
		var id_ := String(o.id)
		if o.z >= 1.0 or not (o.get("dir") is Vector2i):
			continue
		var far := p - Vector2(o.u, o.v) - Vector2(0.5, 0.5)
		var way := Vector2(o.dir)
		var along := far.dot(Vector2(way.y, way.x))
		if absf(far.dot(way)) > 1.1:
			continue
		if o.role == "door" or id_.begins_with("shop_open"):
			_check(absf(along) > 0.55, name_ + " stands before " + id_)
		elif id_.begins_with("porch_long"):
			_check(along < -0.5 or along > int(id_.trim_prefix("porch_long").left(1)) - 0.5, name_ + " stands in the porch " + id_)
