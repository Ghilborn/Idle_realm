extends RefCounted
## World rebuild: the repeated homes wear other walls and roofs (HomeCoat, S6-108). Found by tests/run_tests.gd.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func cases() -> Array:
	return [["world3d: home coats: homes of one shape look different, and keep their rooms", coats]]


func coats() -> void:
	var was := BuildingShape.layout_version
	BuildingShape.set_layout_version(9)
	SetCatalogue.put_in_towns(1)
	HomeCoat.on = 1
	var t := WorldGenerator.new(7, runner.get("_world_cfg")).town
	var alike := {}
	var homes: Array = t.buildings.filter(func(b: Dictionary) -> bool: return String(b.get("set", "")) in HomeCoat.HOMES)
	for b: Dictionary in homes:
		var look := "%s %s" % [b.set, b.get("coat", "")]
		alike[look] = int(alike.get(look, 0)) + 1
		for o: Dictionary in homes:
			if o != b and o.set == b.set and o.get("coat", "") == b.get("coat", ""):
				_check((b.rect as Rect2i).get_center().distance_to((o.rect as Rect2i).get_center()) > 12.0, "two %s side by side at %s" % [look, b.rect])
	_check(homes.size() > 12, "only %d homes" % homes.size())
	_check((alike.values().max() as int) <= 3, "too many alike: %s" % alike)
	for b: Dictionary in t.buildings:
		if String(b.get("set", "")) not in HomeCoat.HOMES:
			_check(not b.has("coat"), "%s has a coat" % b.type)
	for part: String in ["in_walls", "up_in_room", "front_wall_b", "in_props_h"]:
		_check(HomeCoat.material("brick", "lane_house", "front", false, part) == null, "%s is changed too" % part)
	HomeCoat.on = -1
	SetCatalogue.put_in_towns(-1)
	BuildingShape.set_layout_version(was)
