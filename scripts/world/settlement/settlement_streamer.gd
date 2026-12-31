class_name SettlementStreamer
extends Node
## Streams the home city's scene nodes with the world's chunks (roadmap 14.3): buildings
## (on their front-most cell's chunk), props and furniture, wall blocks and townsfolk (on the chunk
## they are in now) are made when that chunk loads and freed when it unloads, like PoiManager does
## for villages. A city has hundreds of buildings, so the making is spread over frames: the
## chunks nearest the hero first, at most BUDGET_USEC of work a frame (the hero's own chunk and
## its neighbours at once when the game starts).
##
## Interiors (roadmap 14.4): a building's InteriorLayout is turned into walk data as the building
## is made (Interiors.activate; townsfolk spots inside are kept walkable), its old placeholder
## furniture props are not made (the layout's furniture is drawn by InteriorView), and every
## frame the night locks follow the time of day and the doors learn where the walkers are.
##
## Several cities (roadmap 14.10): main.gd streams the home city; PoiManager makes one more
## streamer per extra city while any of its chunks is loaded (`secondary`: the home city's
## streamer already does the per-frame night locks and view, and freeing it frees its nodes).

const BUDGET_USEC := 2500

## With WorldMap.draws false (the 3D view, docs/plans/world_rebuild/GUIDE.md 3.1) no picture nodes are made. A building is
## still a Building node, bare: it holds its doors and tells who is inside. Townsfolk and horses keep their nodes. What
## the 3D side has to show is told here instead, as WorldMap.item_3d() makes it. Kinds and their `data`:
##   building  the town's building dictionary         wall  the wall piece with WallBlock.kit_info merged in
##   prop      {cell, kind, size, ...}                kerb  {cell, level, piece}         pier  the pier (SettlementTown.piers)
signal item_made(chunk: Vector2i, item: Dictionary)
signal item_freed(chunk: Vector2i, item: Dictionary)
var made_3d: Dictionary = {}  # chunk -> Array of the items that stand now (for whoever starts listening later)

var world: WorldMap
var town: SettlementTown
## An extra city's streamer (made and freed by PoiManager): leaves the shared per-frame work
## (night locks, the view) to the home city's and frees everything it made when it goes.
var secondary := false
var _night_seen := false  # the night state the shopfronts last followed (the hero also sets Interiors.night, so a set_night change result is not enough)
## What has been made and freed so far (spawns and frees balance once everything unloads).
var spawned := 0
var freed := 0
var max_frame_usec := 0  # the most work done in one frame
var total_usec := 0
var max_item_usec: Dictionary = {}  # kind -> the slowest single item (dev stats)

var _index: Dictionary = {}  # chunk -> Array of [kind, data, seed]
var _nodes: Dictionary = {}  # chunk -> Array[Node] (made so far)
var _pending: Dictionary = {}  # chunk -> index of the next item to make
var _layout_jobs: Dictionary = {}  # building rect -> worker task laying it out (-1: done)
var _keep: Dictionary = {}  # building rect -> {cell: true} townsfolk spots inside it (kept walkable)


## `warmed`: warm_up_art(the_town) has already been done (on a worker thread, behind the loading screen).
func setup(world_map: WorldMap, the_town: SettlementTown, warmed: bool = false) -> void:
	world = world_map
	town = the_town
	_build_index()
	if not warmed:
		warm_up_art(town, world.draws)
	world.generator.interiors.register_town(town)
	_collect_keep()
	world.chunk_loaded.connect(_on_chunk_loaded)
	world.chunk_unloaded.connect(_on_chunk_unloaded)
	world.cells_revealed.connect(_on_cells_revealed)
	for chunk: Vector2i in world.loaded_chunks():
		_on_chunk_loaded(chunk)


## Props and kerbs made while their cell was still unexplored (a town or village seen for the first time) show once
## it is revealed; before, they stayed hidden until their chunk was made again (a town's well was missing).
func _on_cells_revealed(cells: Array[Vector2i]) -> void:
	var revealed := {}
	var chunks := {}
	for c in cells:
		revealed[c] = true
		chunks[_chunk_of(c)] = true
	for ch: Vector2i in chunks:
		for n in _nodes.get(ch, []):
			if not is_instance_valid(n) or (n as Node2D).visible:
				continue
			if (n is PropArt and revealed.has((n as PropArt).cell)) or (n is IslandKerb and revealed.has((n as IslandKerb).cell)):
				(n as Node2D).visible = true


func _chunk_of(c: Vector2i) -> Vector2i:
	return world.cell_to_chunk(c)


func _add(c: Vector2i, item: Array) -> void:
	var ch := _chunk_of(c)
	if not _index.has(ch):
		_index[ch] = []
	(_index[ch] as Array).append(item)


func _build_index() -> void:
	for b in town.buildings:
		if not bool(b.get("plot", false)):
			_add((b["rect"] as Rect2i).end - Vector2i.ONE, ["building", b, 0])
	for w in town.wall_pieces:
		_add((w["rect"] as Rect2i).end - Vector2i.ONE, ["wall", w, 0])
	for p in town.props:
		_add(p["cell"], ["prop", p, 0])
	if town.planting != null:  # the kerb of the planted islands (open cities)
		for kc: Vector2i in town.island_pieces:
			var level := int(town.layout.height[town.layout.idx(kc - town.origin)])
			_add(kc, ["kerb", {"cell": kc, "level": level, "piece": town.island_pieces[kc]}, 0])
		for sc: Vector2i in town.street_kerbs:  # (and the kerb along the main streets' edges)
			var slevel := int(town.layout.height[town.layout.idx(sc - town.origin)])
			_add(sc, ["kerb", {"cell": sc, "level": slevel, "piece": town.street_kerbs[sc]}, 0])
	for h in town.tied_horses:
		_add(h["cell"], ["horse", h, 0])  # (scenery: townsfolk horses at hitching posts, 14.8)
	if not world.draws or DockView.is_available():
		for pr: Dictionary in town.piers():
			_add(pr["start"], ["pier", pr, 0])  # (the big pier and its boats, docs/plans/docks.md)
	_setup_npcs()  # (townsfolk are streamed by where they are now, not indexed: see below)


## Loads what the first prop and the first of each townsperson's look would otherwise load in
## the middle of a frame (the prop atlases, the townsfolk sprite sheets), while the game loads.
static func warm_up_art(town: SettlementTown, scenery: bool = true) -> void:
	if scenery:
		warm_up_scenery()
	for look: Array in townsfolk_looks(town):
		HeroSprites.build_cached(look[0], look[1], HeroSprites.WALK_ONLY_COLUMNS)


## The prop atlases and building kit pages. Safe on a worker thread while nothing else uses
## PropArt or BuildingKit.
static func warm_up_scenery() -> void:
	# The two share nothing, so off the main thread they run side by side. (On the main thread one after the
	# other: waiting there for a worker that needs the renderer could hang.)
	var beside := -1
	if OS.get_thread_caller_id() != OS.get_main_thread_id():
		beside = WorkerThreadPool.add_task(BuildingKit.warm_up)  # (every kit sheet and page: the first building of a style drew them mid-game, ~100 ms)
	PropArt.sprite_for("")
	if beside >= 0:
		WorkerThreadPool.wait_for_task_completion(beside)
	else:
		BuildingKit.warm_up()


## Each different sprite sheet the townsfolk wear, as [layers, weapon] (walk-only sheets;
## PeopleLook).
static func townsfolk_looks(town: SettlementTown) -> Array:
	var out := {}
	for spec in town.npc_specs:
		var look: Dictionary = spec.get("look", {})
		if not look.is_empty() and PeopleLook.has_art(look):
			out[look["outfit"]] = [[String(look["outfit"])] as Array[String], ""]
	return out.values()


## Cells inside buildings that townsfolk are sent to (homes, work spots, seats): they stay walkable
## whatever furniture the layout puts there.
func _collect_keep() -> void:
	var cells: Array[Vector2i] = []
	for spec in town.npc_specs:
		_cells_in(spec, cells, 0)
	for c in cells:
		var b := town.building_at(c)
		if b.has("interior") and (b["interior"] as Rect2i).has_point(c):
			var rect: Rect2i = b["rect"]
			if not _keep.has(rect):
				_keep[rect] = {}
			(_keep[rect] as Dictionary)[c] = true


static func _cells_in(v: Variant, out: Array[Vector2i], depth: int) -> void:
	if v is Vector2i:
		out.append(v)
	elif depth < 4 and v is Dictionary:
		for k: Variant in (v as Dictionary):
			if k == "face":
				continue  # (what a seated NPC looks at — the bar counter or table, not a cell they stand on)
			_cells_in((v as Dictionary)[k], out, depth + 1)
	elif depth < 4 and v is Array:
		for x: Variant in v:
			_cells_in(x, out, depth + 1)


## True for an old placeholder furniture prop inside a building whose interior is laid out (its
## layout's furniture is drawn instead). Seats (stools, chairs, booths) stay where no layout piece
## stands, as patrons are sent to them.
func _replaced_prop(p: Dictionary) -> bool:
	var c: Vector2i = p["cell"]
	var b := town.building_at(c)
	if not Interiors.handles(b) or not (b["interior"] as Rect2i).has_point(c):
		return false
	var lay := Interiors.layout_of(b)
	if lay.is_empty():
		return false
	if String(p["kind"]) in ["stool", "chair", "booth"]:
		for f: Dictionary in lay["floors"][0]["furniture"]:
			if Rect2i(f["cell"], f["size"]).has_point(c):
				return true
		return false
	return true


## How many items the city has in all (for tests).
func item_count() -> int:
	var n := 0
	for list: Array in _index.values():
		n += list.size()
	return n


## Nodes alive now.
func live_count() -> int:
	var n := 0
	for list: Array in _nodes.values():
		n += list.size()
	return n + _npc_live.size()


func pending_count() -> int:
	return _pending.size() + _npc_pending_count()


func _on_chunk_loaded(chunk: Vector2i) -> void:
	if not _index.has(chunk) or _nodes.has(chunk):
		return
	_nodes[chunk] = []
	_pending[chunk] = 0
	for it: Array in _index[chunk]:
		var b := _building_of(it)
		if not b.is_empty():
			_lay_out(b)


## The building whose layout an item needs to be made ({}: none).
func _building_of(it: Array) -> Dictionary:
	match String(it[0]):
		"building":
			return it[1]
		"prop":
			return town.building_at((it[1] as Dictionary)["cell"])
	return {}


## Lays out a building's inside on a worker thread (tens of milliseconds for a big one); it is made
## once that is done.
func _lay_out(b: Dictionary) -> void:
	if not b.has("rect") or not Interiors.handles(b) or _layout_jobs.has(b["rect"]):
		return
	_layout_jobs[b["rect"]] = ThreadJobs.start(func() -> void: Interiors.layout_of(b))


## True once a building's layout is no longer being worked on.
func _laid_out(b: Dictionary) -> bool:
	if not b.has("rect") or not _layout_jobs.has(b["rect"]):
		return true
	if int(_layout_jobs[b["rect"]]) >= 0:
		if not ThreadJobs.is_done(_layout_jobs[b["rect"]]):
			return false
		ThreadJobs.wait(_layout_jobs[b["rect"]])
		_layout_jobs[b["rect"]] = -1  # (done for good)
	return true


func _finish_layouts() -> void:
	for rect: Rect2i in _layout_jobs:
		if int(_layout_jobs[rect]) >= 0:
			ThreadJobs.wait(_layout_jobs[rect])
			_layout_jobs[rect] = -1


func _on_chunk_unloaded(chunk: Vector2i) -> void:
	_pending.erase(chunk)
	for n: Node in _nodes.get(chunk, []):
		if is_instance_valid(n):
			n.queue_free()
		freed += 1
	_nodes.erase(chunk)
	var gone: Array = made_3d.get(chunk, [])
	made_3d.erase(chunk)
	for item: Dictionary in gone:
		item_freed.emit(chunk, item)
	_unload_npcs()


func _process(delta: float) -> void:
	if not secondary:
		update_interiors(Npc.phase == "Night")
		update_view()
	advance_offscreen(delta)
	step()


## Night locks follow the time of day; doors learn where every walker stands or steps next.
func update_interiors(is_night: bool) -> void:
	var ins := world.generator.interiors
	ins.set_night(is_night)
	if ins.night != _night_seen:
		_night_seen = ins.night
		world.get_tree().call_group("building_holders", "_night_changed")  # (shopfronts close and open)
	var occ := {}
	var keyed := {}
	for w: Node in world.get_tree().get_nodes_in_group("walkers"):
		var wk := w as Walker
		if wk == null:
			continue
		occ[wk.cell] = true
		if not wk.obeys_locks:
			keyed[wk.cell] = true
		if wk.state == Walker.State.WALKING:
			var g := wk.next_cell()
			occ[g] = true
			if not wk.obeys_locks:
				keyed[g] = true
	ins.set_occupied(occ, keyed)


func _exit_tree() -> void:
	_finish_layouts()
	if secondary:
		for chunk: Vector2i in _nodes.keys():
			_on_chunk_unloaded(chunk)
		for i: int in _npc_live.keys():
			var npc: Npc = _npc_live[i]
			if is_instance_valid(npc):
				npc.queue_free()
				freed += 1
		_npc_live.clear()
		return
	_exit_tree_npcs()
	if OS.get_cmdline_user_args().has("--stream-stats"):  # dev: how the streaming went
		print("Idle Realm: city streaming: %d items, %d made, %d freed, %d alive, most in one frame %.2f ms, all %.0f ms" % [
			item_count(), spawned, freed, live_count(), max_frame_usec / 1000.0, total_usec / 1000.0])
		print("Idle Realm: slowest single item (us): ", max_item_usec)


## Makes waiting nodes, nearest chunks first, until the frame's budget is spent.
func step(budget_usec: int = BUDGET_USEC) -> void:
	if not world.catching_up:
		_step_npcs()
	if _pending.is_empty() or world.catching_up:
		return
	var t0 := Time.get_ticks_usec()
	var waiting := {}
	while not _pending.is_empty() and Time.get_ticks_usec() - t0 < budget_usec:
		var left: Array = _pending.keys().filter(func(c: Vector2i) -> bool: return not waiting.has(c))
		if left.is_empty():
			break
		var best: Vector2i = left[0]
		for c: Vector2i in left:
			if (c - world.focus_chunk).length_squared() < (best - world.focus_chunk).length_squared():
				best = c
		if not _make_some(best, t0, budget_usec):
			waiting[best] = true
	var used := Time.get_ticks_usec() - t0
	max_frame_usec = maxi(max_frame_usec, used)
	total_usec += used


## Makes everything waiting at once (game start for the nearest chunks, tests).
func flush(only_near: int = -1) -> void:
	for c: Vector2i in _pending.keys():
		if only_near < 0 or (absi(c.x - world.focus_chunk.x) <= only_near and absi(c.y - world.focus_chunk.y) <= only_near):
			_make_some(c, Time.get_ticks_usec(), 1 << 30)
	_step_npcs(1 << 30)


## Makes everything waiting in `chunks` (behind a covered screen).
func flush_chunks(chunks: Array[Vector2i]) -> void:
	for c in chunks:
		if _pending.has(c):
			_make_some(c, Time.get_ticks_usec(), 1 << 30)
	_step_npcs(1 << 30)


## False when it has to wait for something.
func _make_some(chunk: Vector2i, t0: int, budget_usec: int) -> bool:
	var items: Array = _index[chunk]
	var i: int = _pending[chunk]
	var made: Array = _nodes[chunk]
	while i < items.size() and Time.get_ticks_usec() - t0 < budget_usec:
		var it: Array = items[i]
		if budget_usec < 1 << 30 and not _laid_out(_building_of(it)):
			_pending[chunk] = i
			return false  # (its layout is still being worked out: look again next frame)
		var t1 := Time.get_ticks_usec()
		var node := _make(it)
		var took := Time.get_ticks_usec() - t1
		if took > int(max_item_usec.get(it[0], 0)):
			max_item_usec[it[0]] = took
		if node != null:
			made.append(node)
			spawned += 1
		i += 1
	if i >= items.size():
		_pending.erase(chunk)
	else:
		_pending[chunk] = i
	return true


func _make(it: Array) -> Node:
	match String(it[0]):
		"building":
			var bi: Dictionary = it[1]
			world.generator.interiors.activate(bi, _keep.get(bi["rect"], {}))
			var b := Building.new()
			b.setup(world, it[1])
			b.set_meta("cell", (it[1] as Dictionary)["door_front"])
			world.add_child(b)
			if not world.draws:
				_give_3d("building", (bi["rect"] as Rect2i).end - Vector2i.ONE, bi)
			return b
		"wall":
			if not world.draws:
				var wd: Dictionary = (it[1] as Dictionary).duplicate()
				wd.merge(WallBlock.kit_info(town, wd))
				_give_3d("wall", (wd["rect"] as Rect2i).end - Vector2i.ONE, wd)
				return null
			var w := WallBlock.new()
			var wp: Dictionary = (it[1] as Dictionary).duplicate()
			wp.merge(WallBlock.kit_info(town, wp))  # neighbours, for the kit's run / corner pieces (14.11)
			w.setup(world, wp)
			world.add_child(w)
			return w
		"prop":
			if _replaced_prop(it[1]):
				return null
			if not world.draws:
				_give_3d("prop", (it[1] as Dictionary)["cell"], it[1])
				return null
			var pr := PropArt.new()
			pr.setup(world, (it[1] as Dictionary)["cell"], String((it[1] as Dictionary)["kind"]))
			pr.set_meta("size", int((it[1] as Dictionary).get("size", 2)))
			pr.visible = world.is_shown((it[1] as Dictionary)["cell"])
			if town.building_at(pr.cell).has("interior") and not pr.is_in_group("building_parts"):
				pr.add_to_group("building_parts")  # (its building may be made later: redrawn on cut-away)
			world.add_child(pr)
			return pr
		"kerb":
			if not world.draws:
				_give_3d("kerb", (it[1] as Dictionary)["cell"], it[1])
				return null
			var kb := IslandKerb.new()
			kb.setup(world, (it[1] as Dictionary)["cell"], int((it[1] as Dictionary)["level"]), (it[1] as Dictionary)["piece"])
			kb.visible = world.is_shown(kb.cell)
			world.add_child(kb)
			return kb
		"pier":
			if not world.draws:
				_give_3d("pier", (it[1] as Dictionary)["start"], it[1])
				return null
			var dv := DockView.new()
			world.add_child(dv)
			dv.setup(world, it[1])
			return dv
		"horse":
			var hd: Dictionary = it[1]
			var a := Animal.new()
			world.add_child(a)
			if not world.draws:  # (the 3D view has a body for a horse whose look is told)
				var coats: Array = (Horses.data()["model"]["dyes"] as Dictionary).keys()
				a.horse_look = {"coat_name": coats[posmod(int(hd["seed"]) >> 4, coats.size())], "breed": ["pony", "riding_horse", "riding_horse", "destrier"][posmod(int(hd["seed"]) >> 9, 4)]}
			a.setup(world, "horse", Rect2i(hd["cell"], Vector2i.ONE), int(hd["seed"]))
			a.tie(hd["post"])
			return a
	return null


func _give_3d(kind: String, cell: Vector2i, data: Dictionary) -> void:
	var item := world.item_3d(kind, cell, data)
	WorldMap.keep_item(made_3d, item)
	item_made.emit(item["chunk"], item)


# --- townsfolk (roadmap 14.5) ---------------------------------------------------------------------
# Every townsperson of the city has a TownsfolkSchedule for the whole game. Their Npc node is made
# when the chunk they are in now loads (not their home's), and freed (handing its state back to the
# schedule) when that chunk unloads or they walk out of the loaded area. Schedules without a node
# are moved on every `tick_s` seconds without pathfinding (TownsfolkSchedule.advance).

var _scheds: Array[TownsfolkSchedule] = []
var _npc_seeds: PackedInt64Array = []
var _npc_live: Dictionary = {}  # index -> Npc
var _offscreen_acc := 0.0


func _setup_npcs() -> void:
	var i := 0
	for spec in town.npc_specs:
		var sd := hash([town.town_name, "npc", i])
		_scheds.append(TownsfolkSchedule.new(spec, spec.get("area", town.bounds), sd))
		_scheds[-1].settle()
		_npc_seeds.append(sd)
		i += 1


## The schedule of townsperson `i` (tests, tools).
func schedule(i: int) -> TownsfolkSchedule:
	return _scheds[i]


func npc_count() -> int:
	return _scheds.size()


## The live node of townsperson `i` (null when their chunk isn't loaded).
func npc_node(i: int) -> Npc:
	var n: Npc = _npc_live.get(i)
	return n if n != null and is_instance_valid(n) else null


func _npc_pending_count() -> int:
	var n := 0
	for i in _scheds.size():
		if not _npc_live.has(i) and world.is_chunk_loaded(_chunk_of(_scheds[i].cell)):
			n += 1
	return n


## Makes the townsfolk whose chunk is loaded and frees those who walked out of the loaded area.
func _step_npcs(budget_usec: int = BUDGET_USEC / 2) -> void:
	var t0 := Time.get_ticks_usec()
	for i in _scheds.size():
		if _npc_live.has(i):
			continue
		if not world.is_chunk_loaded(_chunk_of(_scheds[i].cell)):
			continue
		var npc := Npc.new()
		world.add_child(npc)
		npc.setup(world, town.npc_specs[i], int(_npc_seeds[i]), _scheds[i])
		_npc_live[i] = npc
		spawned += 1
		if Time.get_ticks_usec() - t0 >= budget_usec:
			break
	_unload_npcs()


## Frees the townsfolk standing in chunks that aren't loaded (their schedules carry on).
func _unload_npcs() -> void:
	for i: int in _npc_live.keys():
		var npc: Npc = _npc_live[i]
		if is_instance_valid(npc) and world.is_chunk_loaded(_chunk_of(npc.cell)):
			continue
		if is_instance_valid(npc):
			npc.hand_over()
			npc.queue_free()
		_npc_live.erase(i)
		freed += 1


## Moves on the townsfolk who have no node (coarse: every `tick_s` seconds).
func advance_offscreen(delta: float) -> void:
	_offscreen_acc += delta
	var tick := GameData.num(TownsfolkSchedule.data(), "tick_s", 0.5)
	if _offscreen_acc < tick:
		return
	var dt := _offscreen_acc
	_offscreen_acc = 0.0
	for i in _scheds.size():
		if not _npc_live.has(i):
			_scheds[i].advance(world.generator, dt)


## What the camera shows, for Npc's on-screen test (in WorldMap-local pixels, grown by
## `view_margin_px`).
func update_view() -> void:
	var vp := world.get_viewport()
	if vp == null:
		return
	var screen := Rect2(Vector2.ZERO, vp.get_visible_rect().size)
	var to_local := world.get_global_transform_with_canvas().affine_inverse()
	var r := to_local * screen
	var margin := GameData.num(TownsfolkSchedule.data(), "view_margin_px", 160.0)
	var scale := to_local.get_scale().x
	Npc.view = r.grow(margin * absf(scale))
	Npc.use_view = true


func _exit_tree_npcs() -> void:
	Npc.use_view = false
