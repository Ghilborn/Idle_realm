extends RefCounted
## World rebuild: the farms outside a town (S6-108): approved farmhouses and barns, a wagon ready to go. Found by tests/run_tests.gd.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func cases() -> Array:
	return [["world3d: farms: finished houses, doors that are reached, wagons that face away", farms]]


func farms() -> void:
	var was := BuildingShape.layout_version
	BuildingShape.set_layout_version(9)
	SetCatalogue.put_in_towns(1)
	SettlementLayout.farm_sets = 1
	var g := WorldGenerator.new(7, runner.get("_world_cfg"))
	var t := g.town
	var seen := {t.spawn_cell: true}
	var todo: Array[Vector2i] = [t.spawn_cell]
	var box := t.bounds.grow(4)
	while not todo.is_empty():
		var c: Vector2i = todo.pop_back()
		for d: Vector2i in SettlementLayout.DIRS:
			if box.has_point(c + d) and not seen.has(c + d) and g.can_step(c, c + d):
				seen[c + d] = true
				todo.append(c + d)
	var houses := 0
	for b: Dictionary in t.buildings:
		if not String(b.type) in ["farmhouse", "barn"]:
			continue
		houses += 1
		_check(String(b.get("set", "")) != "", "%s at %s is no finished building" % [b.type, b.rect])
		_check(seen.has(b.door_front), "nobody gets to the door of the %s at %s" % [b.type, b.rect])
		if String(b.get("set", "")) in BarnWagon.SETS:
			_check(bool(b.get("wagon", false)), "the barn at %s has no wagon" % b.rect)
	_check(houses >= 6, "only %d farm buildings" % houses)
	var wagons := 0
	for p: Dictionary in t.props:
		if p.get("kind", "") != "yard_thing" or p.pieces[0][0] != "st_wagon_full":
			continue
		wagons += 1
		var way: float = deg_to_rad(p.turn + p.pieces[0][3])
		var out := Vector2i(roundi(sin(way)), roundi(cos(way)))
		for k in range(4, 7):
			_check(seen.has(Vector2i(p.cell) + out * k), "the shafts of the wagon at %s have no free ground before them" % p.cell)
	_check(wagons >= 2, "only %d wagons" % wagons)
	SettlementLayout.farm_sets = -1
	SetCatalogue.put_in_towns(-1)
	BuildingShape.set_layout_version(was)
