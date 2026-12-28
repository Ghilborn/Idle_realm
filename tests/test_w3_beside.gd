extends RefCounted
## World rebuild: the 3D view beside the game (World3DView, GUIDE.md 3.1). Run from tests/run_tests.gd (cases() lists the tests).

const SEED := 7
const STEPS := 40  # cells the hero walks

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func cases() -> Array:
	return [
		["world3d: the 3D view lies under the 2D one", lies_under],
		["world3d: the hours of the short night", hours],
	]


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func hours() -> void:
	for h: float in [5.5, 8.0, 12.0, 16.0, 19.75, 20.0, 22.0, 1.0, 5.4]:
		_check(absf(World3DView.hour_of(World3DView.share_of(h)) - h) < 0.001, "hour %.2f comes back as %.2f" % [h, World3DView.hour_of(World3DView.share_of(h))])
	_check(absf(World3DView.hour_of(0.0) - 5.5) < 0.001, "the game's day starts at dawn")
	_check(World3DView.hour_of(0.9) > 20.0 or World3DView.hour_of(0.9) < 5.5, "the game's night is night")


## Everything the game told of is shown once and goes again; the two worlds agree on the screen while the hero walks.
func lies_under() -> void:
	var root: Node = runner.get("root")
	var g := WorldCache.shared(SEED, runner.get("_world_cfg"))
	var world := WorldMap.new()
	world.draws = false
	var cfg: Dictionary = (runner.get("_world_cfg") as Dictionary).duplicate()
	cfg["load_radius_chunks"] = 1
	world.setup(g, cfg)
	root.add_child(world)
	var hero := Hero.new()
	world.add_child(hero)
	hero.setup(world, g.town.spawn_cell, (runner.get("_hero_cfg") as Dictionary).duplicate(true), 5, Personality.from_ids([]))
	var cam := Camera2D.new()
	hero.add_child(cam)
	var origin := Iso3D.origin
	var view := World3DView.new()
	view.setup(world, hero, cam)
	root.add_child(view)
	var city := SettlementStreamer.new()
	root.add_child(city)
	city.setup(world, g.town)
	view.listen(city)
	hero.cell_changed.connect(func(c: Vector2i) -> void: world.on_hero_moved(c, hero.reveal_radius()))
	world.on_hero_moved(hero.cell, hero.reveal_radius())
	city.flush()
	var chunks: Array[Vector2i] = []
	chunks.assign(world.loaded_chunks())
	_check(not view.view_ready(chunks), "nothing is built yet, but the view says it is ready")
	_settle(world, view, chunks)
	_same(world, city, view, "at the start")
	var path: Array[Vector2i] = []
	for b in g.town.buildings:
		if b.has("door_front") and (b["door_front"] - hero.cell).length() > STEPS:
			path = GridPathfinder.find_path(g, hero.cell, b["door_front"], 60)
			if path.size() > STEPS:
				break
	_check(path.size() > STEPS, "no path to walk")
	hero.follow(path)
	var from := hero.cell
	var worst := 0.0
	for i in 400:
		(hero as Walker)._walk(0.1)
		world._process(0.1)
		city.step()
		_step(view)
		worst = maxf(worst, _apart(view, 0.7 + 0.8 * absf(sin(i * 0.05)), 60.0 * sin(i * 0.11)))
		if (hero.cell - from).length() > STEPS or hero.state != Walker.State.WALKING:
			break
	print("    walked %s -> %s: 2D and 3D at most %.5f px apart; slowest piece of work %s" % [from, hero.cell, worst, view.max_job])
	_check(hero.cell != from, "the hero did not walk")
	_check(worst < 0.05, "2D and 3D are %.4f px apart" % worst)
	chunks.assign(world.loaded_chunks())
	_settle(world, view, chunks)
	_same(world, city, view, "after the walk")
	# Something is built and taken away again.
	world.cells_changed.emit(Rect2i(hero.cell - Vector2i(9, 9), Vector2i(18, 18)))
	_check(not view.view_ready(chunks), "changed cells wait for nothing")
	_settle(world, view, chunks)
	# A finished building, as a town will have them (S3-02): shown when its files are loaded, open while the hero is in it.
	var tavern := SetCatalogue.building_dict("tavern_hearth", "S", hero.cell - Vector2i(3, 3), 1, "market", "tavern")
	var item := world.item_3d("building", hero.cell, tavern)
	world.item_made.emit(item.chunk, item)
	_settle(world, view, chunks)
	_step(view)
	var sets := view.find_children("*", "Node3D", true, false).filter(func(n: Node) -> bool: return n is SetNode)
	_check(sets.size() == 1 and (sets[0] as SetNode).state == "in", "the tavern stands and is open round the hero")
	world.item_freed.emit(item.chunk, item)
	view.work(100000)
	_check(sets.is_empty() or sets[0].is_queued_for_deletion(), "the tavern goes")
	city.free()
	world.view_3d = null
	view.free()
	world.free()
	Iso3D.origin = origin
	Grey3D.drop_material()


## A frame of the view. (The test runner has no window yet: nothing is in the tree, so the camera and the sky stand still.)
func _step(view: World3DView) -> void:
	view.work()
	for layer in view.layers:
		layer.step(0.1)


## How far apart 2D and 3D are on a screen of 720 x 1280 with the 2D camera `down` pixels under the hero, in pixels.
func _apart(view: World3DView, zoom: float, down: float) -> float:
	var half := Vector2(360, 640)
	var middle := view.hero.position + Vector2(0, down)
	var eye := view.rig.camera
	Iso3D.aim(eye, Iso3D.from_px(middle, view.zero), half.y * 2.0 / zoom)
	var to_eye := eye.transform.affine_inverse()
	var far := 0.0
	for c: Vector2i in [Vector2i(0, 0), Vector2i(9, 2), Vector2i(-7, 5), Vector2i(3, -11), Vector2i(-6, -8)]:
		var cell := view.hero.cell + c
		var flat := (view.world.map_to_local(cell) - middle) * zoom + half
		var p := to_eye * Iso3D.at(cell)
		far = maxf(far, flat.distance_to(Vector2(p.x, -p.y) * (half.y * 2.0 / eye.size) + half))
	return far


func _settle(world: WorldMap, view: World3DView, chunks: Array[Vector2i]) -> void:
	var until := Time.get_ticks_msec() + 60000  # (files load on other threads: a busy machine needs time, not more tries)
	while not world.finish_view(chunks) and Time.get_ticks_msec() < until:
		_step(view)
		OS.delay_usec(500)
	_check(view.view_ready(chunks), "the view never gets ready")


## The view shows what the game holds, no more and no less.
func _same(world: WorldMap, city: SettlementStreamer, view: World3DView, when: String) -> void:
	var until := Time.get_ticks_msec() + 30000
	while not (view._jobs.is_empty() and view._leaving.is_empty()) and Time.get_ticks_msec() < until:  # (some of it waits for houses that another thread plans)
		view.work(100000)
		OS.delay_usec(500)
	_check(view._jobs.is_empty() and view._leaving.is_empty(), "%s: work is left over" % when)
	var want := 0
	for made: Dictionary in [world.made_3d, city.made_3d]:
		for list: Array in made.values():
			want += list.size()
	var got := 0
	for list: Array in view._items.values():
		got += list.filter(func(e: Dictionary) -> bool: return not (e.item.data as Dictionary).has("flame")).size()  # (the town's lampposts are the view's own)
		for e: Dictionary in list:
			_check(e.done and not e.gone, "%s: %s at %s was not made" % [when, e.item.kind, e.item.cell])
	_check(got > 0 and got <= want, "%s: %d items stand, the view has %d" % [when, want, got])
	_check(view._here.size() == world.loaded_chunks().size(), "%s: %d chunks, the view has %d" % [when, world.loaded_chunks().size(), view._here.size()])
	var ground := 0
	for ch in view.get_node("Ground3D").get_children():
		ground += int(not ch.is_queued_for_deletion())
	_check(ground == view._here.size() or not view.layers[0] is Grey3D.Ground, "%s: %d pieces of ground for %d chunks" % [when, ground, view._here.size()])
