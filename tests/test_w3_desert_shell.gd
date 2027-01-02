extends RefCounted
## World rebuild: finished houses in the coat of the desert (DesertShell, S5-36). Found by tests/run_tests.gd.

const CITY := [7, Vector2i(-116, -631)]

var runner: Object
var _world: WorldGenerator  # (DesertCity holds it only weakly)


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func cases() -> Array:
	return [["world3d: desert shell: every green house has a coat of clay or stone, and its own rooms", coats], ["world3d: desert shell: one house is seen at a time", turns],
		["world3d: desert shell: rooms of clay by their surface alone", rooms]]


func _begin(how: int) -> SettlementTown:
	BuildingShape.set_layout_version(9)
	BuildingKit.flat_corners = ["castlestone"]
	BuildingKit.forget_looks()
	SetCatalogue.put_in_towns(0)  # (the home city is not what is looked at)
	var g := WorldGenerator.new(CITY[0], runner.get("_world_cfg"))
	SetCatalogue.put_in_towns(1)
	DesertCity.on = 1
	DesertShell.on = how
	_world = g
	DesertCity.begin(g)
	var site := g.sites.cities_near(CITY[1], 60)
	var t := SettlementTown.city(g, site[0].center, site[0].id, String(site[0].name))
	return t


func _end(was: int) -> void:
	DesertShell.on = -1
	DesertCity.on = -1
	DesertCity._gen = null
	_world = null
	SetCatalogue.put_in_towns(-1)
	BuildingKit.forget_looks()
	BuildingShape.set_layout_version(was)


func coats() -> void:
	var was := BuildingShape.layout_version
	KitHouse.read_sheets()
	var t := _begin(1)
	var n := 0
	for b: Dictionary in t.buildings:
		if not b.has("set"):
			continue
		_check(DesertShell.wears(b) or not DesertShell.is_green(String(b.set)), "%s stands there as in green country" % b.set)
		if not DesertShell.wears(b):
			continue
		n += 1
		var c := DesertShell.coat(b)
		var lk := BuildingKit.look(c)
		_check(String(lk.get("k4", "")) in ["adobe", "sandstone", "fieldstone", "castlestone"], "%s wears %s" % [b.set, lk.get("k4")])
		_check(int(lk.storeys) == maxi(1, int(b.get("box_stories", 1))), "%s has %d storeys outside" % [b.set, lk.storeys])
		_check(KitHouse.lacks(c).is_empty(), "the kit lacks %s for %s" % [KitHouse.lacks(c), b.set])
		_check(not c.has("set") and b.has("set") and c.door == b.door and c.rect == b.rect, "the coat of %s has another door or place" % b.set)
	_check(n > 40, "only %d houses of the city have a coat" % n)
	var castles := t.buildings.filter(func(b: Dictionary) -> bool: return DesertCastle.hues(b))
	_check(castles.size() == 1 and not DesertShell.wears(castles[0]), "the castle is not rehued")
	var clay := t.buildings.filter(func(b: Dictionary) -> bool: return DesertShell.tiles(b))
	_check(clay.size() > 0 and clay.all(func(b: Dictionary) -> bool: return b.type == "tavern" and not DesertShell.wears(b)), "clay tiles for %s" % [clay.map(func(b: Dictionary) -> String: return b.set)])
	DesertShell.on = 0
	_check(not t.buildings.any(func(b: Dictionary) -> bool: return DesertShell.wears(b)), "houses wear coats though they are switched off")
	DesertShell.on = 1
	var home := {"set": "lane_house", "type": "house", "rect": Rect2i(0, 0, 10, 9), "door": Vector2i(2, 8)}
	_check(not DesertShell.wears(home) and not DesertCastle.hues({"set": "castle_court", "type": "castle", "rect": Rect2i(0, 0, 21, 18)}), "the green country wears the desert")
	_end(was)


func turns() -> void:
	var s := SetNode.new()
	s.setup("lane_house", "S", Vector2i.ZERO, 3)
	s.in_shell(true)
	for p: String in s._parts:
		_check(not (s._parts[p] as MeshInstance3D).visible, "%s is seen in the closed shell" % p)
	s.open("in")
	for i in 30:
		s.step(0.1)
	_check(s._parts.in_floor.visible and s._parts.in_walls.visible and not s._parts.roof_0.visible, "the finished rooms do not open")
	s.open("closed")
	for i in 30:
		s.step(0.1)
	_check(not s._parts.values().any(func(m: MeshInstance3D) -> bool: return m.visible), "the finished house stands in its shell when it is shut")
	s.free()
	var k := KitHouse.new()
	k.shell = true
	_check(k._goal("whole") == 0.0 and k._goal(DesertShapes.YARD) == 0.0, "the shell is not there when it is shut")
	k.state = "in"
	_check(k._goal("whole") == 1.0 and k._goal(DesertShapes.YARD) == 0.0, "the shell stands before the open rooms")
	k.free()


func rooms() -> void:
	var s := SetNode.new()
	s.setup("light_temple", "S", Vector2i.ZERO, 3)
	var kept := {}
	for p: String in s._parts:
		kept[p] = [(s._parts[p] as MeshInstance3D).mesh, (s._parts[p] as MeshInstance3D).material_override]
	s.in_shell(false)
	for p: String in s._parts:
		var mi: MeshInstance3D = s._parts[p]
		_check(mi.mesh == kept[p][0], "%s has another shape there" % p)
		_check((mi.material_override != kept[p][1]) == (p in DesertShell.OUTER + DesertShell.ROOMS + DesertShell.FLOORS), "the surface of %s" % p)
	var worn := func(part: String, layer: int) -> int: return (s._parts[part].material_override as ShaderMaterial).get_shader_parameter("skin")[layer]
	_check(worn.call("in_walls", 0) == DesertShell.CLAY and worn.call("front_wall", 2) == DesertShell.SANDSTONE, "clay inside, sandstone outside")
	_check(worn.call("front_wall", 14) == 15 and worn.call("in_floor", 25) == 25, "clay tiles for slates, marble stays")
	var was: ShaderMaterial = kept.in_walls[1] if kept.in_walls[1] != null else SetLibrary.material("light_temple", s.plan, s.swap, "in_walls")
	for what: String in ["light_a", "light_b", "range_a", "range_b"]:
		_check(s._parts.in_walls.material_override.get_shader_parameter(what) == was.get_shader_parameter(what), "its stored light %s" % what)
	s.free()
	var t := SetNode.new()
	t.setup("tavern_gable", "S", Vector2i.ZERO, 3)
	t.wear("adobe")
	t.in_desert()
	var framed: Mesh = t._parts.front_wall.mesh
	t._take_floors(true)
	var of := func(m: Mesh) -> int: return Array(m.surface_get_arrays(0)[Mesh.ARRAY_COLOR]).filter(func(c: Color) -> bool: return int(c.a * 64.0) == 8).size()
	_check(of.call(framed) > 1000 and of.call(t._parts.front_wall.mesh) == 0 and of.call(t._parts.up_front.mesh) == 0, "the clay tavern keeps its timber frame")
	_check((t._parts.roof_0.material_override as ShaderMaterial).get_shader_parameter("skin")[14] == 15, "the clay tavern keeps its slates")
	for part: String in ["front_wall", "up_front"]:
		var drawn: PackedInt32Array = (t._parts[part].material_override as ShaderMaterial).get_shader_parameter("skin")
		_check(drawn[8] == DesertShell.CLAY and drawn[9] == 9, "%s shows timber" % part)
	_check((t._parts.in_walls.material_override as ShaderMaterial).get_shader_parameter("skin")[0] == DesertShell.CLAY, "the clay tavern loses its walls")
	t.free()
