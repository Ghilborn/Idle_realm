extends RefCounted
## World rebuild: what makes a clay house a house of the desert (DesertShapes, S5-30). Found by tests/run_tests.gd.

const CITY := [7, Vector2i(-116, -631)]  # a city in the desert

static var _made: Array = []

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func cases() -> Array:
	return [["world3d: desert shapes: the same city twice, and none without the switch", twice], ["world3d: desert shapes: courts leave every way free", ways],
		["world3d: desert shapes: at least three kinds on every home of clay, each with its model", worn]]


## [the city with them, once more, without them].
func _cities() -> Array:
	if _made.is_empty():
		var before := BuildingShape.layout_version
		BuildingShape.set_layout_version(9)
		var g := WorldGenerator.new(CITY[0], runner.get("_world_cfg"))
		DesertCity.begin(g)
		for how: int in [1, 1, 0]:
			DesertShapes.on = how
			var site := g.sites.cities_near(CITY[1], 60)
			_made.append(SettlementTown.city(g, site[0].center, site[0].id, String(site[0].name)))
		_made.append(g)
		DesertShapes.on = -1
		BuildingShape.set_layout_version(before)
	return _made


func twice() -> void:
	var c := _cities()
	var n := 0
	for i: int in c[0].buildings.size():
		n += int(c[0].buildings[i].has("desert"))
		_check(c[0].buildings[i].get("desert") == c[1].buildings[i].get("desert"), "another court the second time: %s" % c[0].buildings[i].rect)
		_check(not c[2].buildings[i].has("desert"), "a court though it is switched off: %s" % c[2].buildings[i].rect)
	_check(n > 0, "no house has a court")


func ways() -> void:
	var t: SettlementTown = _cities()[0]
	var bare: SettlementTown = _cities()[2]
	for b: Dictionary in t.buildings:
		if b.has("door_front"):
			_check(HouseShapes.walks(t, b.door_front) or not HouseShapes.walks(bare, b.door_front), "something stands before the door of %s at %s" % [b.type, b.rect])
			_check(HouseShapes.walks(t, b.door_front * 2 - b.door) or not HouseShapes.walks(bare, b.door_front * 2 - b.door), "no way to the door of %s at %s" % [b.type, b.rect])
		var has: Dictionary = b.get("desert", {})
		for what: String in has:
			for c: Vector2i in has[what].cells:
				_check(HouseShapes.walks(bare, c) and (what == "ware" or not bare.is_street(c)) and not HouseShapes.walks(t, c), "the %s of %s takes %s" % [what, b.rect, c])
		if has.has("court"):  # (from the door out through the gate)
			var way: Vector2i = b.door_front - b.door
			for i in range(1, int(DesertShapes.book().court.deep) + 2):
				_check(HouseShapes.walks(t, b.door + way * i), "the gate of the court at %s is shut at %s" % [b.rect, b.door + way * i])


func worn() -> void:
	KitHouse.warm()
	DesertCity.begin(_cities()[3])
	DesertShapes.on = 1
	var n := 0
	for b: Dictionary in _cities()[0].buildings:
		if not DesertShapes.wears(b):
			continue
		n += 1
		var full := BuildingKit.assemble(b, {"mode": "full", "roofs": KitHouse.planner(KitHouse.style_of(b))})
		var plain := KitHouse.put_right(full, b.type, [], 1)
		var kinds := {}
		for p: Dictionary in DesertShapes.dress(KitHouse.put_right(full, b.type, [], 1, {}, DesertShapes.scenes(b)), b):
			if String(p.id).begins_with("ds_"):
				kinds[String(p.id).get_slice("_", 1)] = true
				_check(KitHouse._numbers.has(p.id) or ResourceLoader.exists(KitHouse.FILES % p.id), "no model for " + p.id)
		_check(kinds.size() >= (3 if b.type == "house" and KitHouse.style_of(b) == "adobe" else 1), "only %s on the %s at %s" % [kinds.keys(), b.type, b.rect])
		DesertShapes.on = 0
		_check(DesertShapes.dress(plain, b) == plain and DesertShapes.scenes(b).is_empty(), "it wears something though it is switched off")
		DesertShapes.on = 1
	DesertShapes.on = -1
	_check(n > 5, "%d houses of clay in a desert city" % n)
