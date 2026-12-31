extends RefCounted
## World rebuild, S2-15: the buildings of the running game (SetLayer) and the camera in a room (CameraRig3D). Run from tests/run_tests.gd
## (cases() lists the tests).

const SEED := 7

var runner: Object
var world: WorldMap
var hero: Hero
var view: World3DView
var _origin := Vector2i.ZERO


func _init(the_runner: Object) -> void:
	runner = the_runner


func cases() -> Array:
	return [
		["world3d: a name does not hang over the roof that hides its owner", names],
		["world3d: the houses of the town stand, open for the hero and shut behind him", in_and_out],
		["world3d: a finished tavern stands a little higher and gives way before the smithy", finished_set],
		["world3d: windows go dark house by house, but no street altogether", night],
		["world3d: supper downstairs, a light in the bedroom, dark, and the smith is up early", evening],
		["world3d: in a room the camera comes nearer, and the player's own zoom wins", framing],
	]


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func _open(at: Callable) -> void:
	var g := WorldCache.shared(SEED, runner.get("_world_cfg"))
	world = WorldMap.new()
	world.draws = false
	var cfg: Dictionary = (runner.get("_world_cfg") as Dictionary).duplicate()
	cfg["load_radius_chunks"] = 1
	world.setup(g, cfg)
	(runner.get("root") as Node).add_child(world)
	hero = Hero.new()
	world.add_child(hero)
	hero.setup(world, at.call(g), (runner.get("_hero_cfg") as Dictionary).duplicate(true), 5, Personality.from_ids([]))
	var cam := Camera2D.new()
	hero.add_child(cam)
	_origin = Iso3D.origin
	view = World3DView.new()
	view.setup(world, hero, cam)
	view.grid._make_views()  # (the runner has nothing in the tree)
	world.on_hero_moved(hero.cell, hero.reveal_radius())
	var city := SettlementStreamer.new()
	view.add_child(city)
	city.setup(world, g.town)
	view.listen(city)
	city.flush()
	for i in 400:
		view.work(100000)
		if not view._jobs.is_empty():
			OS.delay_msec(5)  # (houses are worked out on other threads)
	_wait()


func _shut() -> void:
	world.view_3d = null
	for l in view.layers:
		l.finish()
	view.free()
	world.free()
	Iso3D.origin = _origin
	Npc.phase = "Midday"
	Grey3D.drop_material()


func _houses() -> SetLayer:
	return view.get_node("SetLayer")


func _wait() -> void:
	for i in 2000:
		_houses().step(0.0)
		if _houses().houses.all(func(h: SetLayer.Lot) -> bool: return h.node != null):
			return
		OS.delay_msec(5)


func _run(seconds: float) -> void:
	for i in int(seconds * 20.0):
		_houses().step(0.05)


func _go(to: Vector2i) -> void:
	hero.cell = to
	hero.position = world.map_to_local(to)


func _of(type: String) -> SetLayer.Lot:
	for h in _houses().houses:
		if String(h.b.get("type", "")) == type:
			return h
	return null


func _smithy(g: WorldGenerator) -> Vector2i:
	for b: Dictionary in g.town.buildings:
		if b.type == "blacksmith":
			return b.door_front
	return g.town.spawn_cell


func names() -> void:
	_open(_smithy)
	var layer := _houses()
	var smithy := _of("blacksmith")
	var r := smithy.rect
	_go(r.end + Vector2i(6, 6))
	_run(1.0)
	var mid := (r.position + r.end) / 2
	var one_house: Array[SetLayer.Lot] = [smithy]
	layer.houses = one_house
	_check(layer.hidden(Iso3D.at(Vector2i(mid.x, r.position.y - 1))) or layer.hidden(Iso3D.at(Vector2i(r.position.x - 1, mid.y))), "a name hangs over the roof before its owner")
	_check(not layer.hidden(Iso3D.at(Vector2i(mid.x, r.end.y + 1))), "somebody before the house has no name")
	_check(not layer.hidden(Iso3D.at(mid)), "somebody in the house has no name")
	_check(not layer.hidden(Iso3D.at(r.position - Vector2i(12, 12))), "somebody far behind has no name")
	var close := Vector2i(mid.x, r.position.y - 1)
	if layer.hidden(Iso3D.at(close)):
		_go(close)
		_run(1.0)
		_check(smithy.hole == 1.0 and not layer.hidden(Iso3D.at(close + Vector2i(-1, 0))), "somebody beside the hero, in the hole, has no name")
	_shut()


func in_and_out() -> void:
	_open(_smithy)
	var layer := _houses()
	_check(layer.houses.size() > 5, "only %d houses round the smithy" % layer.houses.size())
	for h in layer.houses:
		_check(h.kind == "kit", "%s is a %s" % [h.b.type, h.kind])
	var smithy := _of("blacksmith")
	if smithy == null:
		_shut()
		return
	var parts := smithy.node.get_child_count()
	for i in 10:
		_go(smithy.b.inside)
		for k in 400:  # (its rooms are made on another thread)
			layer.step(0.02)
			if layer.open_house == smithy:
				break
			OS.delay_msec(5)
		_run(1.2)
		_check(layer.open_house == smithy and smithy.node.state == "in" and not smithy.node.busy(), "time %d: the smithy is not open" % i)
		_check(view.rig.room == smithy.rect, "the camera does not know the room")
		_go((smithy.b.door_front as Vector2i) + ((smithy.b.door_front as Vector2i) - (smithy.b.door as Vector2i)) * 3)
		_run(1.2)
		_check(layer.open_house == null and smithy.node.state == "closed" and not smithy.node.busy(), "time %d: the smithy is not shut" % i)
		_check(layer.houses.all(func(h: SetLayer.Lot) -> bool: return h.veil == 0.0), "a neighbour stays faint")
	_run(KitHouse.DROP_AFTER + 1.0)
	_check(smithy.node._parts.has("whole"), "shut for long, and still in parts")
	_go(smithy.rect.position - Vector2i(2, 2))  # behind it
	_run(1.0)
	_check(smithy.hole == 1.0, "he is behind the smithy, and it does not open")
	_go(smithy.rect.end + Vector2i(2, 2))
	_run(1.0)
	_check(smithy.hole == 0.0, "he is in front of the smithy, and it has a hole")
	print("    slowest house put up: %.1f ms, children %d then %d" % [layer.slowest_ms, parts, smithy.node.get_child_count()])
	# Its chunk goes: it stays until the hero is 8 cells further.
	var item := smithy.item
	var chunk: Vector2i = item.chunk
	view._here.erase(chunk)
	layer.drop_item(item, smithy)
	_run(0.1)
	_check(layer.houses.has(smithy), "gone as soon as its chunk")
	_check(layer.add_item(item) == smithy and smithy.gone_at < 0.0, "it is not taken back")
	layer.drop_item(item, smithy)
	_go(hero.cell + Vector2i(12, 12))
	_run(0.1)
	_check(not layer.houses.has(smithy) and layer.house_at(smithy.b.inside) == null, "it stays for ever")
	_shut()


func finished_set() -> void:
	_open(_smithy)
	var layer := _houses()
	var smithy := _of("blacksmith")
	if smithy == null:
		_shut()
		return
	var b := SetCatalogue.building_dict("tavern_hearth", "S", smithy.rect.position + Vector2i(1, 7), 77, "residential")
	for h: SetLayer.Lot in layer.houses.duplicate():  # (room for it)
		if h != smithy and (b.rect as Rect2i).intersects(h.rect):
			layer._free(h)
	var item := world.item_3d("building", (b.rect as Rect2i).end - Vector2i.ONE, b)
	var tavern: SetLayer.Lot = layer.add_item(item)
	_wait()
	_check(tavern.kind == "set" and tavern.node is SetNode, "the tavern is a %s" % tavern.kind)
	_check(absf(view.floor_place(b.inside).y - 0.1) < 0.001 and view.floor_place(smithy.b.inside).y == 0.0, "the floors lie at %.2f and %.2f" % [view.floor_place(b.inside).y, view.floor_place(smithy.b.inside).y])
	_check(absf(tavern.node.position.y - 0.1) < 0.001, "the tavern stands at %.2f" % tavern.node.position.y)
	_go(smithy.b.inside)
	for k in 400:
		layer.step(0.02)
		if layer.open_house == smithy:
			break
		OS.delay_msec(5)
	_run(1.0)
	_check(is_equal_approx(tavern.veil, SetNode.VEILED), "the tavern before the smithy is gone by %.2f" % tavern.veil)
	_go(b.inside)
	_run(1.0)
	_check(layer.open_house == tavern and tavern.veil == 0.0 and tavern.node.gone("in_floor") == 0.0, "the tavern does not open")
	_shut()


func night() -> void:
	_open(_smithy)
	var layer := _houses()
	Npc.phase = "Night"
	view.hour = 3.0
	layer._night_wait = 0.0
	_run(4.0)
	var dark := layer.houses.filter(func(h: SetLayer.Lot) -> bool: return h.node.strength.B == 0.0)
	var lit := layer.houses.filter(func(h: SetLayer.Lot) -> bool: return h.node.strength.B == 1.0)
	_check(not dark.is_empty(), "nobody sleeps")
	_check(dark.size() + lit.size() == layer.houses.size(), "some lamps hang between")
	for h: SetLayer.Lot in dark:
		_check(not String(h.b.type) in SetLayer.NIGHT_LIFE, "the %s is dark" % h.b.type)
		_check(lit.any(func(o: SetLayer.Lot) -> bool:
			var d := ((o.b.door as Vector2i) - (h.b.door as Vector2i)).abs()
			return maxi(d.x, d.y) <= SetLayer.LIT_EVERY), "no light within %d cells of the %s" % [SetLayer.LIT_EVERY, h.b.type])
	Npc.phase = "Midday"
	view.hour = 12.0
	layer._night_wait = 0.0
	_run(3.0)
	_check(layer.houses.all(func(h: SetLayer.Lot) -> bool: return h.node.strength.B == 1.0), "a household still sleeps at noon")
	_shut()


func evening() -> void:
	for dice: float in [0.0, 0.4, 0.99]:
		var supper := SetLayer.evening("house", 2, dice, 0.1, 1.0)
		_check(supper[0] and supper[1].x == 1.0, "no light downstairs at supper")
		var bed := SetLayer.evening("house", 2, dice, 1.0 + SetLayer.BED * 0.5, 1.0)
		_check(bed[0] and bed[1].x == 0.0 and bed[1].y > 0.5, "no light in the bedroom only")
		_check(not SetLayer.evening("house", 2, dice, 5.0, 1.0)[0] and not SetLayer.evening("house", 2, dice, 9.0, 1.0)[0], "a house is lit at one or at five")
		_check(not SetLayer.evening("blacksmith", 2, dice, 7.0, 1.0)[0] and SetLayer.evening("blacksmith", 2, dice, 9.0, 1.0)[0], "the smith sleeps till dawn, or not at all")
	_check(SetLayer.evening("house", 1, 0.5, 1.2, 1.0)[1].x > 0.0, "a house of one floor has no light at bedtime")


func framing() -> void:
	var rig := CameraRig3D.new()
	var cam := Camera2D.new()
	var seen := Vector2(720, 1280)
	var step := func(seconds: float) -> void:
		for i in int(seconds * 20.0):
			rig.frame(cam, Iso3D.at(Vector2i(2, 2)), seen, 0.05)
	cam.zoom = Vector2(1.43, 1.43)
	cam.offset = Vector2(0, 100)
	step.call(0.5)
	_check(is_equal_approx(cam.zoom.x, 1.43) and cam.offset.is_equal_approx(Vector2(0, 100)), "outdoors the camera is not the player's")
	rig.room = Rect2i(0, 0, 7, 6)
	step.call(0.4)
	_check(cam.zoom.x > 1.5 and cam.zoom.x < ArtScale.zoom(1.0), "it does not ease: %.2f after half the time" % cam.zoom.x)
	step.call(1.0)
	var near := cam.zoom.x
	_check(near >= ArtScale.zoom(1.0) and near <= ArtScale.zoom(1.6), "zoom %.2f in the room" % near)
	_check(cam.offset.y > 143.0 / near, "it does not lean to the middle of the room")
	rig.room = Rect2i()
	step.call(1.0)
	_check(is_equal_approx(cam.zoom.x, 1.43) and cam.offset.distance_to(Vector2(0, 100)) < 0.1, "back outdoors: zoom %.2f, offset %s" % [cam.zoom.x, cam.offset])
	rig.room = Rect2i(0, 0, 7, 6)
	step.call(0.4)
	cam.zoom = Vector2(3.5, 3.5)
	step.call(2.0)
	_check(is_equal_approx(cam.zoom.x, 3.5), "the player's zoom does not stay: %.2f" % cam.zoom.x)
	rig.room = Rect2i()
	step.call(0.4)
	_check(cam.zoom.x < 3.4 and cam.zoom.x > 1.5, "leaving does not ease")
	step.call(1.0)
	_check(is_equal_approx(cam.zoom.x, 1.43), "outdoors the zoom is %.2f" % cam.zoom.x)
	rig.free()
	cam.free()
