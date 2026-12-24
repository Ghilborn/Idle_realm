extends RefCounted
## World rebuild: the tavern from kit pieces (KitHouse). Run from tests/run_tests.gd.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


## Every piece id and every furniture tag of the plan has a model that is there.
func every_id_has_a_model() -> void:
	var plan: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(KitHouse.PLAN))
	var kit: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(KitHouse.KIT))
	var names := {}
	for view: String in plan.views:
		for p: Dictionary in plan.views[view]:
			_check(kit.pieces.has(p.id), "no model for the piece " + String(p.id))
			var m: Variant = kit.pieces.get(p.id, {}).get("mesh", "")
			for one: Variant in (m if m is Array else [m]):
				names[one] = true
	for f: Dictionary in plan.layout.floors[0].furniture:
		_check(kit.furniture.has(f.tag), "no model for the furniture " + String(f.tag))
		names[kit.furniture.get(f.tag, {}).get("mesh", "")] = true
	for n: String in names:
		_check(ResourceLoader.exists(KitHouse.FILES % n), "no file for " + n)


func opens_like_a_set() -> void:
	var k := KitHouse.new()
	k.by_itself = false
	k.setup(Vector2i(100, 100), 3)
	_check(k.door() == Vector2i(108, 111) and k.inside() == Vector2i(108, 110) and k.outside() == Vector2i(108, 112), "door %s" % k.door())
	k.step(0.1)
	_check(k.gone("roof_0") == 0.0 and k.gone("in_floor") == 1.0, "closed: the roof shows and the room does not")
	k.open("in")
	_check(k.busy(), "nothing moves")
	k.step(0.2)
	_check(k.gone("roof_0") > k.gone("roof_5"), "the roof does not go row by row")
	k.step(2.0)
	_check(not k.busy() and k.gone("roof_5") == 1.0 and k.gone("in_floor") == 0.0 and k.gone("stub") == 0.0, "open: the room does not show")
	var solid: Dictionary = {}
	for f: Dictionary in k.floors()[0].furniture:
		if String(f.tag) in ["carpet", "room_wall", "bar_gate"]:
			continue
		for y in f.size.y:
			for x in f.size.x:
				var c: Vector2i = f.cell + Vector2i(x, y)
				_check(not solid.has(c), "%s stands in %s at %s" % [f.tag, solid.get(c, ""), c])
				solid[c] = f.tag
	k.free()
