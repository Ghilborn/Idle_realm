extends RefCounted
## World rebuild, the 3D view beside the game (GUIDE.md 3.1 in docs/plans/world_rebuild): the game without its 2D drawing.
## Run from tests/run_tests.gd (cases() lists the tests).

const SEED := 7
const STEPS := 60  # cells the hero walks
const AROUND := 70  # cells round the start whose walkability is compared

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func cases() -> Array:
	return [
		["world3d: the game runs without 2D drawing", undrawn_city],
		["world3d: places and dungeons without 2D drawing", undrawn_places],
	]


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func _count_nodes(n: Node) -> int:
	var c := 1
	for ch in n.get_children():
		c += _count_nodes(ch)
	return c


func _world(g: WorldGenerator, draws: bool, around: int) -> WorldMap:
	var world := WorldMap.new()
	world.draws = draws
	var cfg: Dictionary = (runner.get("_world_cfg") as Dictionary).duplicate()
	cfg["load_radius_chunks"] = around  # (fewer chunks than in the game: quicker)
	world.setup(g, cfg)
	(runner.get("root") as Node).add_child(world)
	return world


## Counts the item signals of `from` in `seen` and checks that each item freed was made.
func _listen(from: Object, seen: Dictionary) -> void:
	from.connect("item_made", func(chunk: Vector2i, item: Dictionary) -> void:
		_check(item["chunk"] == chunk, "%s: sent for chunk %s, says %s" % [item["kind"], chunk, item["chunk"]])
		seen["made"] = int(seen.get("made", 0)) + 1
		seen[item["kind"]] = int(seen.get(item["kind"], 0)) + 1)
	from.connect("item_freed", func(_chunk: Vector2i, _item: Dictionary) -> void:
		seen["freed"] = int(seen.get("freed", 0)) + 1)


func _held(made: Dictionary) -> int:
	var n := 0
	for list: Array in made.values():
		n += list.size()
	return n


## The hero walks from the square to the farthest door, townsfolk about; what the game is like after it.
func _walk_city(draws: bool) -> Dictionary:
	seed(1)
	var out := {"loaded": 0, "unloaded": 0, "revealed": 0, "changed": 0, "items": {}}
	var g := WorldCache.shared(SEED, runner.get("_world_cfg"))
	var world := _world(g, draws, 2)
	world.chunk_loaded.connect(func(_c: Vector2i) -> void: out["loaded"] += 1)
	world.chunk_unloaded.connect(func(_c: Vector2i) -> void: out["unloaded"] += 1)
	world.cells_revealed.connect(func(c: Array[Vector2i]) -> void: out["revealed"] += c.size())
	world.cells_changed.connect(func(_r: Rect2i) -> void: out["changed"] += 1)
	var hero := Hero.new()
	world.add_child(hero)
	hero.setup(world, g.town.spawn_cell, (runner.get("_hero_cfg") as Dictionary).duplicate(true), 5, Personality.from_ids([]))
	hero.cell_changed.connect(func(c: Vector2i) -> void:
		world.on_hero_moved(c, hero.reveal_radius())
		Building.note_hero_cell(runner as SceneTree, c))
	var st := SettlementStreamer.new()
	_listen(st, out["items"])
	(runner.get("root") as Node).add_child(st)
	st.setup(world, g.town)
	world.on_hero_moved(hero.cell, hero.reveal_radius())
	st.flush()
	var view: Array[Vector2i] = []
	view.assign(world.loaded_chunks())
	var tries := 0
	while not world.finish_view(view) and tries < 2000:
		tries += 1
	_check(tries < 2000, "finish_view never says done (draws %s)" % draws)
	# Everything under the map but people and beasts (they keep their nodes); without drawing the bare buildings with their
	# doors are part of the game and counted apart.
	out["nodes"] = 0
	out["holders"] = 0
	out["bare"] = 0
	for ch in world.get_children():
		if ch is Walker or ch is Animal:
			_check(ch is Animal or (ch as Walker).visual.visible == draws, "%s: its 2D body %s" % [ch.name, "is hidden" if draws else "shows"])
		elif ch is Building and not draws:
			out["holders"] += 1
			for part in ch.get_children():
				_check(part is DoorNode and not (part as DoorNode).visible, "%s holds the picture %s" % [ch.name, part])
			out["bare"] += _count_nodes(ch)
		else:
			out["nodes"] += _count_nodes(ch)
	out["people"] = world.get_children().filter(func(n: Node) -> bool: return n is Npc).size()
	var fronts: Array[Vector2i] = []
	for b in g.town.buildings:
		if b.has("door_front"):
			fronts.append(b["door_front"])
	fronts.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return (a - hero.cell).length_squared() > (b - hero.cell).length_squared())
	var path: Array[Vector2i] = []
	for c in fronts:  # the farthest door that can be walked to
		path = GridPathfinder.find_path(g, hero.cell, c, 60)
		if path.size() > STEPS:
			break
	out["path"] = path.duplicate()
	var cells: Array[Vector2i] = []
	hero.cell_changed.connect(func(c: Vector2i) -> void: cells.append(c))
	hero.follow(path)
	for i in 3000:
		(hero as Walker)._walk(0.1)
		world._process(0.1)
		st.advance_offscreen(0.1)
		st.step()
		if cells.size() >= STEPS or hero.state != Walker.State.WALKING:
			break
	out["cells"] = cells
	var inside: Dictionary = {}
	for b in g.town.buildings:  # step into the first building with a room: the doors and the view of it
		if b.has("interior") and world.is_chunk_loaded(world.cell_to_chunk(b["door"])):
			inside = b
			break
	if not inside.is_empty():
		Building.note_hero_cell(runner as SceneTree, inside["inside"])
		out["inside"] = Building._inside
		Building.note_hero_cell(runner as SceneTree, hero.cell)
	var walk := PackedByteArray()
	for y in range(-AROUND, AROUND):
		for x in range(-AROUND, AROUND):
			var c := g.town.spawn_cell + Vector2i(x, y)
			walk.append(int(world.is_walkable(c)) + 2 * int(g.is_walkable(c)))
	out["walk"] = walk
	out["explored"] = world.exploration.explored_count
	out["place"] = world.map_to_local(hero.cell)
	out["back"] = world.local_to_map(world.map_to_local(hero.cell)) - hero.cell
	if not draws:
		for l: Node in world.find_children("*", "TileMapLayer", true, false):
			_check((l as TileMapLayer).get_used_cells().is_empty(), "the layer %s holds %d cells" % [l.name, (l as TileMapLayer).get_used_cells().size()])
		_check(world.water_view == null and world._mountain_nodes.is_empty() and world._dune_nodes.is_empty(), "water, mountains or dunes were drawn")
		var got: Dictionary = out["items"]
		_check(_held(st.made_3d) == int(got.get("made", 0)) - int(got.get("freed", 0)), "%d items stand, %s sent" % [_held(st.made_3d), got])
		_check(int(got.get("building", 0)) >= out["holders"] and out["holders"] > 10, "%d building holders, items %s" % [out["holders"], got])
	else:
		_check(st.made_3d.is_empty() and (out["items"] as Dictionary).is_empty(), "a drawing world sends no items")
	world.update_around(g.town.spawn_cell + Vector2i(900, 0))
	for i in 200:
		world._process(0.1)
	_check(st.made_3d.is_empty() and out["items"].get("made", 0) == out["items"].get("freed", 0), "far from the city every item is gone (%s)" % out["items"])
	_check(st.live_count() == 0 and st.spawned == st.freed, "far from the city every node is gone")
	st.free()
	world.free()
	return out


func undrawn_city() -> void:
	var with := _walk_city(true)
	var without := _walk_city(false)
	_check((with["cells"] as Array).size() >= STEPS, "the hero walked only %d steps" % (with["cells"] as Array).size())
	for key: String in ["path", "cells", "walk", "explored", "loaded", "unloaded", "revealed", "changed", "people", "place", "back", "inside"]:
		_check(with.get(key) == without.get(key), "%s differs without drawing: %s, was %s" % [key, str(without.get(key)).left(200), str(with.get(key)).left(200)])
	var share := 100.0 * int(without["nodes"]) / int(with["nodes"])
	print("      nodes of the 2D view: %d, without drawing %d of them (%.1f%%); besides, %d bare buildings with their doors: %d nodes; told instead: %s" % [
		with["nodes"], without["nodes"], share, without["holders"], without["bare"], without["items"]])
	_check(share < 5.0, "%.1f%% of the 2D view's nodes are left" % share)
	_check(int(without["bare"]) * 5 < int(with["nodes"]), "%d nodes of bare buildings" % without["bare"])


func undrawn_places() -> void:
	var g := WorldCache.shared(SEED, runner.get("_world_cfg"))
	var at := {}  # what -> a cell of it
	for p in g.pois.pois_in_rect(Rect2i(-700, -900, 1400, 1800)):
		var type := String(p["type"])
		if not at.has(type):
			at[type] = (p["rect"] as Rect2i).get_center()
		if p.has("dungeon"):
			var lay := g.dungeons.level(p["id"], 1)
			var style := "inside " + String(lay.get("style", type))
			if not lay.is_empty() and not at.has(style):
				at[style] = lay["up"]
	print("      places looked at: ", at.keys())
	var world := _world(g, false, 1)
	var pm := PoiManager.new()
	var seen := {}
	_listen(pm, seen)
	(runner.get("root") as Node).add_child(pm)
	pm.setup(world, null)
	for what: String in at:
		var before := int(seen.get("made", 0))
		world.update_around(at[what])
		for st in pm.get_children():
			if st is SettlementStreamer:
				(st as SettlementStreamer).flush(1)
		_check(int(seen.get("made", 0)) > before, "%s: nothing told" % what)
		_check(_held(pm.made_3d) == int(seen.get("made", 0)) - int(seen.get("freed", 0)), "%s: %d items stand, %s sent" % [what, _held(pm.made_3d), seen])
		for ch in world.get_children():
			if ch == world.ground or ch.is_queued_for_deletion():
				continue
			_check(ch is Building or ch is Walker or ch is Animal, "%s: the picture %s was made" % [what, ch])
			if ch is Building:
				_check(ch.get_children().all(func(n: Node) -> bool: return n is DoorNode), "%s: %s has pieces" % [what, ch.name])
	world.update_around(Vector2i(40000, 40000))
	_check(pm.made_3d.is_empty() and seen.get("made") == seen.get("freed"), "every item is gone in the end (%s)" % seen)
	print("      told: ", seen)
	pm.free()
	world.free()
