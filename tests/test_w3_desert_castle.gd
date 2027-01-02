extends RefCounted
## World rebuild: the castle of a desert city in the hue of sandstone (DesertCastle, S5-36). Found by tests/run_tests.gd.

const CITY := [7, Vector2i(-116, -631)]

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func cases() -> Array:
	return [["world3d: the desert's castle is of sandstone, all others stay grey", castles]]


func castles() -> void:
	var was := BuildingShape.layout_version
	BuildingShape.set_layout_version(9)
	SetCatalogue.put_in_towns(0)  # (the home city is not what is looked at)
	var g := WorldGenerator.new(CITY[0], runner.get("_world_cfg"))
	SetCatalogue.put_in_towns(1)
	DesertCity.on = 1
	DesertCastle.on = 1
	DesertCity.begin(g)
	var site: Dictionary = g.sites.cities_near(CITY[1], 60)[0]
	var t := SettlementTown.city(g, site.center, site.id, String(site.name))
	var there := t.buildings.filter(func(b: Dictionary) -> bool: return DesertCastle.hues(b))
	_check(there.size() == 1, "%d castles of the desert city are of sandstone" % there.size())
	_check(there.all(func(b: Dictionary) -> bool: return b.type == "castle"), "something else than a castle is rehued")
	_check(not DesertCastle.hues({"set": "castle_court", "type": "castle", "rect": Rect2i(0, 0, 21, 18)}), "a castle in green country is rehued")
	if not there.is_empty():
		var id := String(there[0].set)
		var s := SetNode.new()
		s.setup(id, "S", Vector2i.ZERO, 3)
		s.in_sandstone()
		var rooms := 0
		var walls := 0
		for p: String in s._parts:
			var m := (s._parts[p] as MeshInstance3D).material_override as ShaderMaterial
			var sandy: bool = m != null and m.get_shader_parameter("dressed") == true
			if p.begins_with("in_") or p.begins_with("up_in_"):
				rooms += int(sandy)
			else:
				walls += int(sandy)
			_check(not sandy or m != SetLibrary.material(id, s.plan, s.swap, p), "%s shares its stone with the castles of green country" % p)
		_check(rooms == 0 and walls > 0, "%d rooms and %d parts outside are rehued" % [rooms, walls])
		s.free()
	DesertCastle.on = -1
	DesertCity.on = -1
	DesertCity._gen = null
	SetCatalogue.put_in_towns(-1)
	BuildingKit.forget_looks()
	BuildingShape.set_layout_version(was)
