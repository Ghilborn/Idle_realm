extends RefCounted
## World rebuild S3-11: the yards of the new towns (TownYards, layout version 9). Run from tests/run_tests.gd.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func cases() -> Array:
	return [["world3d: a yard shuts no door and no ground in", open_ways], ["world3d: only the new towns have yards", old_towns]]


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


static func _town(version: int, seed_value: int) -> SettlementTown:
	BuildingShape.set_layout_version(version)
	var data := GameData.load_json("res://data/settlements.json")
	var site := SettlementSite.synthetic("river", SettlementLayout.site_size_for("city", data), seed_value)
	var town := SettlementTown.new(Settlement.new(SettlementLayout.generate(seed_value, "city", site, data), Vector2i(-100, 40)), "Test", false, 5)
	BuildingShape.set_layout_version(BuildingShape.CURRENT)
	return town


const SHUT := [SettlementTown.Kind.PROP, SettlementTown.Kind.BUILDING, SettlementTown.Kind.WATER, SettlementTown.Kind.WALL, SettlementTown.Kind.ROCK]


func open_ways() -> void:
	var town := _town(SettlementLayout.NEW_LOTS, 7)
	var yards := town.buildings.filter(func(b: Dictionary) -> bool: return b.has("fenced"))
	_check(yards.size() >= 12, "only %d yards" % yards.size())
	# Everything that can be walked to from the square.
	var from: Vector2i = town.buildings.filter(func(b: Dictionary) -> bool: return b.has("door_front"))[0].door_front
	var seen := {from: true}
	var todo: Array[Vector2i] = [from]
	while not todo.is_empty():
		var c: Vector2i = todo.pop_back()
		for d: Vector2i in SettlementLayout.DIRS:
			var n := c + d
			if town.contains(n) and not seen.has(n) and not (town.kind_at(n) in SHUT):
				seen[n] = true
				todo.append(n)
	for b: Dictionary in town.buildings:
		if b.has("door_front"):
			_check(seen.has(b.door_front), "the door of the %s at %s is shut in" % [b.type, b.rect])
	for b: Dictionary in yards:
		var y: Dictionary = b.fenced
		var r: Rect2i = y.rect
		_check(not r.has_point(b.door_front), "the fence of the %s at %s stands before its own door" % [b.type, b.rect])
		_check(seen.has(y.gate), "nobody gets to the gate of the %s at %s" % [b.type, b.rect])
		var full := 0
		for cy in range(r.position.y, r.end.y):
			for cx in range(r.position.x, r.end.x):
				var c := Vector2i(cx, cy)
				var shut := town.kind_at(c) in SHUT
				_check(shut or seen.has(c), "shut in: %s in the yard of the %s at %s" % [c, b.type, b.rect])
				full += int(shut)
				_check(not SettlementLayout.is_street_kind(town.layout.kind[town.layout.idx(c - town.origin)]), "a yard on the street at %s" % c)
		_check(full < r.get_area(), "no free cell in the yard at %s" % r)
		for o: Dictionary in town.buildings:
			_check(is_same(o, b) or not (o.rect as Rect2i).intersects(r), "the yard at %s reaches into the %s" % [r, o.type])
	for l: Dictionary in town.layout.lights:
		var c := Vector2i(l.get("stand", l.cell)) + town.origin
		_check(not yards.any(func(b: Dictionary) -> bool: return (b.fenced.rect as Rect2i).has_point(c)), "a yard on the place of a light at %s" % c)
	for p: Dictionary in town.props:
		if p.has("pieces"):
			for piece: Array in p.pieces:
				_check(ResourceLoader.exists("res://assets/world3d/pieces/%s.glb" % piece[0]), "no piece %s" % piece[0])
	var again := _town(SettlementLayout.NEW_LOTS, 7)
	_check(str(again.props) == str(town.props), "other yards the second time")


func old_towns() -> void:
	var town := _town(BuildingShape.CURRENT, 7)
	_check(not town.buildings.any(func(b: Dictionary) -> bool: return b.has("fenced")), "a town of version 8 has a fenced yard")
