class_name World3DView
extends Node3D
## The 3D world beside the game (docs/plans/world_rebuild/GUIDE.md 3.1). The 2D WorldMap runs on as the game's logic with
## `draws` off; this node listens to it and shows the same place in 3D, exactly under the 2D things that stay (speech, numbers,
## the HUD). It never tells the game anything. Switched on by `--view3d=1` or the setting "view3d"; main.gd makes it.
##
## What came and went is kept in one queue and handed to the layers (WorldLayer3D) at most BUDGET_USEC a frame, the chunks
## nearest to the hero first. What goes is always done before what comes.
##   --grid3d=1   draws the cell borders twice, in 2D (red, the first half of each edge) and in 3D (blue, all of it), and prints
##                how far apart the two are

const BUDGET_USEC := 4000
const FAR_USEC := 1200  # for chunks that nobody sees yet
## [name, the file of the real layer]. Until that file exists a grey stand-in (Grey3D) is used. LightGrid stands after Ground3D.
const LAYERS := [
	["Mountains3D", "res://scripts/world3d/mountains_3d.gd"],  # (first: the ground asks it how high its ledges lie)
	["Ground3D", "res://scripts/world3d/ground_3d.gd"],
	["Cave3D", "res://scripts/world3d/cave_3d.gd"],
	["SwampCave", "res://scripts/world3d/swamp_cave_layer.gd"],
	["Crypt3D", "res://scripts/world3d/crypt_3d.gd"],
	["Water3D", "res://scripts/world3d/water_3d.gd"],
	["RiverLayer", "res://scripts/world3d/river_layer.gd"],
	["RockLayer", "res://scripts/world3d/rock_layer.gd"],
	["ScatterLayer", "res://scripts/world3d/scatter_layer.gd"],
	["WoodLayer", "res://scripts/world3d/wood_layer.gd"],
	["ShoreLayer", "res://scripts/world3d/shore_layer.gd"],
	["StrandLayer", "res://scripts/world3d/strand_layer.gd"],
	["OasisLayer", "res://scripts/world3d/oasis_layer.gd"],
	["WaysideLayer", "res://scripts/world3d/wayside_layer.gd"],
	["SwampLayer", "res://scripts/world3d/swamp_layer.gd"],
	["Kerb3D", "res://scripts/world3d/kerb_3d.gd"],
	["StreetLamps", "res://scripts/world3d/street_lamps.gd"],
	["SetLayer", "res://scripts/world3d/set_layer.gd"],
	["WallLayer", "res://scripts/world3d/wall_layer.gd"],  # (before PieceLayer, whose blocks stand for walls without it)
	["PoiLayer", "res://scripts/world3d/poi_layer.gd"],
	["PieceLayer", "res://scripts/world3d/piece_layer.gd"],
	["ForageLayer", "res://scripts/world3d/forage_layer.gd"],
	["Boat3D", "res://scripts/world3d/boat_3d.gd"],  # (before the bodies: the hero stands on it)
	["ActorLayer", "res://scripts/world3d/actor_layer.gd"],
	["Fishing3D", "res://scripts/world3d/fishing_3d.gd"],  # (after the bodies: the line hangs from his rod; before the water that it stirs)
	["HeroFx", "res://scripts/world3d/hero_fx.gd"],  # (after the bodies: it looks at his feet)
	["WakeLayer", "res://scripts/world3d/wake_layer.gd"],
	["FishLayer", "res://scripts/world3d/fish_layer.gd"],  # (after his float and the water round it: they flee from them)
	["AmbientLife", "res://scripts/world3d/ambient_life.gd"],
	["WildNight", "res://scripts/world3d/wild_night.gd"],
	["LampKeeper", "res://scripts/world3d/lamp_keeper.gd"],
	["Weather3D", "res://scripts/world3d/weather_3d.gd"],
	["CombatFx", "res://scripts/world3d/combat_fx.gd"],
]
## The game's day starts at dawn: share of the day -> hour on the clock (evening ends at 20, the short night runs to dawn).
const DAWN := 5.5
const NIGHTFALL := 20.0
const CROWNS := 4.5  # units round the hero, on the screen, where everything before him is clear: the circle the owner drew
const TRY_MSEC := 3000  # how long the first start tries its quality step
const HOUR_STEP := 0.004  # the light is set again after this much of an hour

var world: WorldMap
var hero: Hero
var camera: Camera2D
var rig := CameraRig3D.new()
var front := FrontLayer.new()  # what fades before the hero, as a picture of its own
var clock := SkyClock.new()
var grid: LightGrid
var layers: Array[WorldLayer3D] = []
var shadows := ShadowKeeper.new()
var zero := Vector2.ZERO  # the 2D pixel of the middle of cell (0, 0)
var hour := -1.0
var spent_usec := 0  # script time of the last frame
var max_job := {"usec": 0}  # the slowest single piece of work so far

var _jobs := {}  # chunk -> Array of {what: "chunk" | "cells" | "item", ...}
var _with_houses: Array[WorldLayer3D] = []
var _asked_of := -1  # how many layers there were
var _order: Array[Vector2i] = []  # the chunks of _jobs, the nearest last
var _order_from := Vector2i.MAX
var _leaving: Array = []  # [layer calls that take things away]
var _here := {}  # chunk -> true: told to the layers, or about to be
var _items := {}  # chunk -> Array of {item, layer, made, done, gone}
var _streamers: Array[SettlementStreamer] = []
var _own: Array = []  # the hero's house, garden and fence as items (the game sends none for them)
var _own_wait := 0.0
var _lean := Vector2.ZERO  # how far the middle of the screen is from the hero, in 2D pixels
var _was := {}  # the window's own settings, put back at the end
var _check: Node
var _kerb: Kerb3D
var ground: Ground3D
var mountains: Mountains3D
var swamp: SwampLayer
var wild: WildNight
var lamps: StreetLamps
var weather: Weather3D
var _bog := 0.0  # the light was set for this much swamp
var _open := 0.0  # and for this much open country (WildNight)
var _w_blend := -1.0
var _w_flash := -1.0
var _w_kind := ""


static var _wanted := -1


## A view that was never set up (tests) takes its camera and its layer for the front along.
func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE:
		var parts: Array = [rig, front]
		for part: Variant in parts:
			if is_instance_valid(part) and (part as Node).get_parent() == null:
				part.free()


## Is the 3D view asked for? The option goes before the setting. The same for the whole run of the game: the towns are laid out for it
## (SetCatalogue.in_towns), so the setting only counts from the next start on.
static func wanted() -> bool:
	if _wanted < 0:
		_wanted = int(_asked_for())
	return _wanted == 1


static func _asked_for() -> bool:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--view3d="):
			return a.get_slice("=", 1) != "0"
	return bool(Settings.get_value("view3d"))


## Share of the game's day (0 = dawn) -> hour of light.json, and back.
static func hour_of(share: float) -> float:
	var night := _night()
	var s := fposmod(share, 1.0)
	var h := lerpf(DAWN, NIGHTFALL, s / night) if s < night else lerpf(NIGHTFALL, DAWN + 24.0, (s - night) / (1.0 - night))
	return fposmod(h, 24.0)


static func share_of(at_hour: float) -> float:
	var h := fposmod(at_hour - DAWN, 24.0) + DAWN
	var night := _night()
	return night * inverse_lerp(DAWN, NIGHTFALL, h) if h < NIGHTFALL else lerpf(night, 1.0, inverse_lerp(NIGHTFALL, DAWN + 24.0, h))


static func _night() -> float:
	return float(Life.data()["phases"][2]["until"])


## Right after the 2D camera is made, before the first chunks load. Then add it to the tree, and call listen() for PoiManager and
## the home city's SettlementStreamer as soon as they are set up.
func setup(the_world: WorldMap, the_hero: Hero, the_camera: Camera2D) -> void:
	name = "World3DView"
	process_priority = 100  # after the hero and the 2D camera
	world = the_world
	hero = the_hero
	camera = the_camera
	zero = world.map_to_local(Vector2i.ZERO)
	KitHouse.begin()
	DesertCity.begin(world.generator)
	Iso3D.origin = Iso3D.origin_for(ground_of(hero.cell))
	rig.name = "CameraRig3D"
	add_child(rig)
	var sky := Node3D.new()
	sky.name = "SkyClock"
	add_child(sky)
	clock.sun = SkyClock.make_sun()
	clock.sun.layers = FrontLayer.BOTH
	clock.live_sun = true
	sky.add_child(clock.sun)
	var air := WorldEnvironment.new()
	air.environment = SkyClock.film()
	clock.environment = air.environment
	sky.add_child(air)
	var under := CanvasLayer.new()  # the dark rim of the picture: over the 3D world, under everything 2D
	under.layer = -1
	under.add_child(SkyClock.edge())
	sky.add_child(under)
	_set_hour()  # (the layers may ask for the light at once)
	grid = LightGrid.new()
	grid.name = "LightGrid"
	add_child(front)
	front.setup(rig.camera)
	for about: Array in LAYERS:
		var layer: WorldLayer3D = (load(about[1]) as GDScript).new() if ResourceLoader.exists(about[1]) else Grey3D.make(about[0])
		layer.name = about[0]
		if layer is Ground3D:
			ground = layer
		elif layer is Mountains3D:
			mountains = layer
		elif layer is SwampLayer:
			swamp = layer
		elif layer is WildNight:
			wild = layer
		elif layer is StreetLamps:
			lamps = layer
		elif layer is Weather3D:
			weather = layer
		layer.setup(self)
		layers.append(layer)
		add_child(layer)
		if layer is Kerb3D:
			_kerb = layer
		if about[0] == "Ground3D":
			add_child(grid)
	world.chunk_loaded.connect(_on_chunk_loaded)
	world.chunk_unloaded.connect(_on_chunk_unloaded)
	world.cells_changed.connect(_on_cells_changed)
	world.cells_revealed.connect(_on_cells_revealed)
	for chunk: Vector2i in world.loaded_chunks():
		_on_chunk_loaded(chunk)
	world.view_3d = self
	listen(world)
	if "--grid3d=1" in OS.get_cmdline_user_args():
		_check = GridCheck3D.new()
		add_child(_check)
		_check.call("setup", self)


## Takes the items of `from` (WorldMap, PoiManager, SettlementStreamer): those that stand already and all to come.
func listen(from: Object) -> void:
	from.connect("item_made", _on_item_made)
	from.connect("item_freed", _on_item_freed)
	if from is SettlementStreamer:
		_streamers.append(from)
	for chunk: Vector2i in from.get("made_3d"):
		for item: Dictionary in from.get("made_3d")[chunk]:
			_on_item_made(chunk, item)


func _ready() -> void:
	add_to_group("quality_3d_actors")  # (the settings call apply_quality_tier)
	var w := get_viewport()
	_was = {"scale": w.scaling_3d_scale, "mode": w.scaling_3d_mode, "msaa": w.msaa_3d, "smooth": w.screen_space_aa, "fps": Engine.max_fps}
	apply_quality_tier(Settings.quality_tier())
	apply_block_size(int(Settings.get_value("block_size")))
	_step(0.0)


func apply_quality_tier(tier: int) -> void:
	Quality3D.apply(tier, get_viewport(), clock, grid)
	Fx3D.plain(Quality3D.step == 0)
	hour = -1.0


func apply_block_size(stop: int) -> void:
	Quality3D.set_blocks(stop)


## Behind the loading screen of the first start with the 3D world: tries the step that suits this chip for 3 seconds and stores the one
## that it can keep up. Nothing when a step is stored already: the player's choice stands.
func choose_step() -> void:
	if Settings.is_set("graphics_quality"):
		return
	var best := Quality3D.guess(RenderingServer.get_video_adapter_name(), int(OS.get_memory_info().physical) / 1048576)
	apply_quality_tier(best)
	var window := get_viewport().get_viewport_rid()
	RenderingServer.viewport_set_measure_render_time(window, true)
	var took := PackedFloat32Array()
	var began := Time.get_ticks_msec()
	while Time.get_ticks_msec() - began < TRY_MSEC:
		await get_tree().process_frame
		if Time.get_ticks_msec() - began > TRY_MSEC / 3:  # (the first second makes shaders)
			took.append(RenderingServer.viewport_get_measured_render_time_gpu(window))
	RenderingServer.viewport_set_measure_render_time(window, false)
	took.sort()
	best = Quality3D.settle(best, took[int(took.size() * 0.75)] if not took.is_empty() else 0.0)
	Settings.set_value("graphics_quality", best)
	get_tree().call_group("quality_3d_actors", "apply_quality_tier", best)


func _exit_tree() -> void:
	RenderingServer.global_shader_parameter_set("w3_voxel", 0.0)
	for layer in layers:
		layer.finish()
	SetLibrary.finish_loads()
	finish_shaders()
	RenderingServer.global_shader_parameter_set("w3_hero", Vector4.ZERO)
	if is_instance_valid(world):
		world.view_3d = null
	var w := get_viewport()
	if w != null and not _was.is_empty():
		w.scaling_3d_scale = _was.scale
		w.scaling_3d_mode = _was.mode
		w.msaa_3d = _was.msaa
		w.screen_space_aa = _was.smooth
		Engine.max_fps = _was.fps


## The engine makes the shaders of new things on its worker threads, as jobs of low priority, first come first served. When the
## game quits while some still wait, they are never begun, and the engine waits for them for ever. So: queue behind them.
static func finish_shaders() -> void:
	var fence: Array[int] = []
	for i in OS.get_processor_count():
		fence.append(WorkerThreadPool.add_task(func() -> void: pass, false, "behind the shaders"))
	for id in fence:
		WorkerThreadPool.wait_for_task_completion(id)


# --- what the game says -------------------------------------------------------------------------

func _on_chunk_loaded(chunk: Vector2i) -> void:
	if world.catching_up or _is_upstairs(chunk):  # (time away being played out: bare chunks, sent once more when it is over. Upper floors have no ground of their own: they are part of the house)
		return
	if _here.has(chunk):
		_on_chunk_unloaded(chunk)
	_here[chunk] = true
	_add_job(chunk, {"what": "chunk", "next": 0})


func _on_chunk_unloaded(chunk: Vector2i) -> void:
	if not _here.erase(chunk):
		return
	_jobs[chunk] = (_jobs.get(chunk, []) as Array).filter(func(j: Dictionary) -> bool: return j.what == "item")
	for layer in layers:
		_leaving.append(layer.free_chunk.bind(chunk))


func _on_cells_changed(rect: Rect2i) -> void:
	var n := world.chunk_size
	var a := world.cell_to_chunk(rect.position)
	var b := world.cell_to_chunk(rect.end - Vector2i.ONE)
	for cy in range(a.y, b.y + 1):
		for cx in range(a.x, b.x + 1):
			var chunk := Vector2i(cx, cy)
			if not _here.has(chunk):
				continue
			var part := rect.intersection(Rect2i(chunk * n, Vector2i(n, n)))
			var last: Dictionary = {} if (_jobs.get(chunk, []) as Array).is_empty() else (_jobs[chunk] as Array).back()
			if last.get("what", "") == "cells":  # (many small changes in one go: one job)
				last.rect = (last.rect as Rect2i).merge(part)
			else:
				_add_job(chunk, {"what": "cells", "rect": part})


func _on_cells_revealed(cells: Array[Vector2i]) -> void:
	if world.reveal_all:  # (everything that is loaded shows anyway)
		return
	var seen := {}
	for c in cells:
		var chunk := world.cell_to_chunk(c)
		seen[chunk] = (seen[chunk] as Rect2i).expand(c).expand(c + Vector2i.ONE) if seen.has(chunk) else Rect2i(c, Vector2i.ONE)
	for chunk: Vector2i in seen:
		if _here.has(chunk):
			_add_job(chunk, {"what": "cells", "rect": seen[chunk]})


func _on_item_made(chunk: Vector2i, item: Dictionary) -> void:
	for layer in layers:
		layer.saw_item(item)
	for layer in layers:
		if layer.wants(item.kind):
			var entry := {"item": item, "layer": layer, "made": null, "done": false, "gone": false}
			if not _items.has(chunk):
				_items[chunk] = []
			_items[chunk].append(entry)
			_add_job(chunk, {"what": "item", "entry": entry})
			return


func _on_item_freed(chunk: Vector2i, item: Dictionary) -> void:
	for layer in layers:
		layer.lost_item(item)
	var list: Array = _items.get(chunk, [])
	for i in list.size():
		var entry: Dictionary = list[i]
		if is_same(entry.item, item):
			list.remove_at(i)
			entry.gone = true  # (still waiting: its job does nothing)
			if entry.done:
				_leaving.append((entry.layer as WorldLayer3D).drop_item.bind(item, entry.made))
			break
	if list.is_empty():
		_items.erase(chunk)


## The hero's own house, garden props and fence are drawn by nobody's items: they are looked up now and then.
func _look_at_own(delta: float) -> void:
	_own_wait -= delta
	if _own_wait > 0.0:
		return
	_own_wait = 0.5
	var now: Array = []  # [what it is known by, kind, cell, data]
	var house: Variant = hero.house
	if house != null and is_instance_valid(house.node):
		var info: Dictionary = house.node.info
		now.append([house.node, "building", (info.rect as Rect2i).end - Vector2i.ONE, info.duplicate()])
	for p: Variant in (house.props if house != null else []) + hero.land_props:
		if is_instance_valid(p) and p is PropArt and not (house != null and p in house.props and (house.rect as Rect2i).has_point(p.cell)):  # (what stands in the house: HomeRooms)
			var data := {"cell": p.cell, "kind": p.kind, "size": int(p.get_meta("size", 1))}
			if p.has_meta("pieces"):
				data["pieces"] = p.get_meta("pieces")
			now.append([p, "prop", p.cell, data])
	if now.size() == _own.size():
		var same := true
		for i in now.size():
			same = same and is_same(now[i][0], _own[i][0]) and now[i][3].get("home") == _own[i][1].data.get("home")
		if same:
			return
	for o: Array in _own:
		_on_item_freed(o[1].chunk, o[1])
	_own.clear()
	for o: Array in now:
		var item := world.item_3d(o[1], o[2], o[3])
		_own.append([o[0], item])
		_on_item_made(item.chunk, item)


# --- the queue ----------------------------------------------------------------------------------

func _add_job(chunk: Vector2i, job: Dictionary) -> void:
	if not _jobs.has(chunk):
		_jobs[chunk] = []
		_order_from = Vector2i.MAX
	(_jobs[chunk] as Array).append(job)


## Does what waits, for about `budget` microseconds.
func work(budget := BUDGET_USEC) -> void:
	var t0 := Time.get_ticks_usec()
	while not _leaving.is_empty():
		(_leaving.pop_back() as Callable).call()
		if Time.get_ticks_usec() - t0 >= budget:
			return
	if _jobs.is_empty():
		return
	var from := world.cell_to_chunk(ground_of(hero.cell))
	if _order_from != from:
		_order_from = from
		_order.assign(_jobs.keys())
		var far := {}
		var seen := camera.get_viewport().get_visible_rect().size / camera.zoom if camera.is_inside_tree() else Vector2.ONE
		for chunk in _order:
			var d := (Vector2(chunk) + Vector2(0.5, 0.5)) * world.chunk_size - Vector2(ground_of(hero.cell)) - Vector2(0.5, 0.5)
			far[chunk] = off_screen(d, seen, world.chunk_size) + off_screen(d, seen) * 0.1  # (its nearest corner counts: the hero may stand at the rim of his own)
		_order.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return far[a] > far[b])
	var i := _order.size() - 1  # (the nearest last)
	while i >= 0:
		var chunk := _order[i]
		if budget == BUDGET_USEC and Time.get_ticks_usec() - t0 >= FAR_USEC and _far_off(chunk):
			return
		var list: Array = _jobs.get(chunk, [])
		var waits := false
		while not list.is_empty():
			var t := Time.get_ticks_usec()
			var job: Dictionary = list[0]
			if _do(chunk, job):
				list.pop_front()
			elif job.what == "chunk" and layers[job.next].waiting:
				layers[job.next].waiting = false
				waits = true
			var now := Time.get_ticks_usec()
			if now - t > int(max_job.usec):
				max_job = {"usec": now - t, "what": job.what, "kind": job.entry.item.kind if job.has("entry") else ""}
			if now - t0 >= budget:
				return
			if waits:
				break
		if not waits:
			_jobs.erase(chunk)
			_order.remove_at(i)
		i -= 1


## Is this chunk more than half a screen beyond the rim of the picture?
func _far_off(chunk: Vector2i) -> bool:
	if not camera.is_inside_tree():
		return false
	var d := (Vector2(chunk) + Vector2(0.5, 0.5)) * world.chunk_size - Vector2(ground_of(hero.cell)) - Vector2(0.5, 0.5)
	return off_screen(d, camera.get_viewport().get_visible_rect().size / camera.zoom, world.chunk_size) > 2.0


## How far a place is from the middle of the screen, `d` cells from the hero: 1 = at its rim. (A phone's screen is tall: what lies three
## chunks up the screen is seen long before what lies two chunks beside it.)
## `wide`: how many cells a square round that place measures, of which the nearest corner is meant.
static func off_screen(d: Vector2, seen: Vector2, wide := 0.0) -> float:
	return maxf(maxf(0.0, absf(d.x - d.y) - wide) * 64.0 / seen.x, maxf(0.0, absf(d.x + d.y) - wide) * 32.0 / seen.y)


func _do(chunk: Vector2i, job: Dictionary) -> bool:
	match job.what:
		"chunk":
			if layers[job.next].load_chunk(chunk):
				job.next += 1
			return job.next >= layers.size()
		"cells":
			for layer in layers:
				layer.refresh(chunk, job.rect)
		"item":
			var entry: Dictionary = job.entry
			if not entry.gone:
				entry.made = (entry.layer as WorldLayer3D).add_item(entry.item)
				entry.done = true
	return true


## Is all of these chunks there: nothing waiting, nothing loading?
func view_ready(chunks: Array[Vector2i]) -> bool:
	for chunk in chunks:
		if not _chunk_ready(chunk if not _is_upstairs(chunk) else world.cell_to_chunk(ground_of(chunk * world.chunk_size))):
			return false
	return true


func _chunk_ready(chunk: Vector2i) -> bool:
	if not (_jobs.get(chunk, []) as Array).is_empty():
		return false
	for layer in layers:
		if not layer.is_ready(chunk):
			return false
	return true


## WorldMap.finish_view asks this behind a loading screen or a fade, also while the game stands still: works on for about
## `budget` and says whether the chunks are all there.
func finish_view(chunks: Array[Vector2i], budget: int) -> bool:
	for s in _streamers:
		s.flush_chunks(_grounds(chunks))  # (the town tells of all that stands there now, not a little a frame)
	_look_at_own(1.0)
	work(budget)
	_step(0.0)
	return view_ready(chunks)


## Which chunks WorldMap has to load besides these, so that they look as they will stay.
func round_them(chunks: Array[Vector2i]) -> Array[Vector2i]:
	return ground.round_them(_grounds(chunks)) if ground != null else [] as Array[Vector2i]


# --- every frame --------------------------------------------------------------------------------

func _process(delta: float) -> void:
	var t0 := Time.get_ticks_usec()
	_step(delta)
	if not world.catching_up:
		var t := Time.get_ticks_usec()
		_look_at_own(delta)
		t = Prof.add("3d look", t)
		work()
		Prof.add("3d work", t)
	if not world.catching_up and not get_tree().paused:
		Quality3D.watch(delta, get_viewport())
	spent_usec = Time.get_ticks_usec() - t0
	Prof.add("view3d", t0)


func _step(delta: float) -> void:
	if not is_inside_tree() or not camera.is_inside_tree():
		return
	var here := ground_of(hero.cell)
	if _too_far(here):
		move_origin(Iso3D.origin_for(here))
	var at := place_of(hero)
	rig.frame(camera, at, camera.get_viewport().get_visible_rect().size, delta)
	_aim(at, delta)
	_set_hour()
	RenderingServer.global_shader_parameter_set("w3_hero", Vector4(at.x, at.y, at.z, CROWNS))  # (what stands before him goes see-through: see_through.gdshaderinc)
	for layer in layers:
		var t := Time.get_ticks_usec()
		layer.step(delta)
		if Prof.on:
			Prof.add("3d " + (layer.get_script() as Script).get_global_name(), t)
	var t1 := Time.get_ticks_usec()
	var picture := camera.get_viewport().get_visible_rect().size
	shadows.step(rig.camera, picture.x / maxf(picture.y, 1.0), clock.now.sun_dir if clock.live_sun else Vector3.UP, front.filled_by())
	t1 = Prof.add("3d shadows", t1)
	grid.step(delta, Vector2(at.x, at.z))  # (after the lamps have moved)
	t1 = Prof.add("3d grid", t1)
	var window := camera.get_viewport() as Window
	front.step(rig.camera, at, Vector2i(Vector2(window.size) * window.scaling_3d_scale))
	Prof.add("3d front", t1)


## Where a walker's feet are in 3D: exactly under its 2D place, as high as its 2D body is lifted; somebody upstairs is over the
## ground plan of the house. Reckoned from cells, because 100,000 cells out a 2D position only knows half pixels.
func place_of(walker: Walker, shift_px := Vector2.ZERO) -> Vector3:
	var p := floor_place(walker.cell) + Vector3.UP * Iso3D.up_of_px(walker.lift())
	var floor_up := raised(walker.cell)
	if walker.state == Walker.State.WALKING and not walker._path.is_empty():
		var next: Vector2i = walker._path[0]
		var climb := (raised(next) - floor_up) * walker._step_t
		p += Vector3((next.x - walker.cell.x) * walker._step_t, climb, (next.y - walker.cell.y) * walker._step_t)
		floor_up += climb
	else:
		p += Iso3D.across(walker.position - world.map_to_local(walker.cell))  # (slid onto a bench)
	if _kerb != null and not Upstairs.is_upstairs(walker.cell):  # up onto the kerb and down again
		p.y += _kerb.step_up(Vector2(p.x, p.z) + Vector2(Iso3D.origin))
	if not Upstairs.is_upstairs(walker.cell):
		p.y += HouseShapes.step_up(walker.cell, Vector2(p.x, p.z) + Vector2(Iso3D.origin))
		p.y += SetNode.step_up(walker.cell, Vector2(p.x, p.z) + Vector2(Iso3D.origin), floor_up)
	return p + Iso3D.across(shift_px) + Vector3.UP * settle(p, walker)


## How high the foot of a thing or a plant stands: on the ground as it is drawn. `place`: in cells, where cell (x, y) reaches from x to x + 1.
## What stands on a pier or lies in the water keeps the height of the land.
func foot_at(place: Vector2) -> float:
	return land_at(place) + Crops3D.rise(world.generator, place)


## The same without the earth of the fields.
func land_at(place: Vector2) -> float:
	var c := Vector2i(place.floor())
	var kind := ground.kind_drawn(c) if ground != null else Ground3D.NOTHING
	if kind in [Ground3D.NOTHING, Ground3D.PLANKS, GroundBlend.WATER, GroundBlend.SWAMP_WATER]:
		return Iso3D.up_of_px((world.generator.height_at(c) + world.generator.land_level(place - Vector2(0.5, 0.5))) * Heights.level_px())
	return ground.height_at(place)


## The ground as it is drawn dips at paths and shores and bends between the cells: how much higher or lower than reckoned a walker stands.
func settle(p: Vector3, walker: Walker) -> float:
	if ground == null or Upstairs.is_upstairs(walker.cell) or walker._deck_px() != 0.0:
		return 0.0
	var place := Vector2(p.x, p.z) + Vector2(Iso3D.origin)
	var bed := Crops3D.rise(world.generator, place)
	if world.generator.hills == null:
		return bed
	if ground.kind_drawn(walker.cell) == Ground3D.NOTHING or house_at(walker.cell) != null:
		return 0.0
	var deck := swamp.deck_at(walker.cell) if swamp != null else -INF
	return bed + clampf(maxf(ground.height_at(place), deck) - Iso3D.up_of_px(walker.lift()), -1.0, 1.1)


## Which way the ground under a walker faces.
func lean_at(walker: Walker, p: Vector3) -> Vector3:
	if ground == null or world.generator.hills == null or Upstairs.is_upstairs(walker.cell) or walker._deck_px() != 0.0 \
			or ground.kind_drawn(walker.cell) == Ground3D.NOTHING or house_at(walker.cell) != null or swamp != null and swamp.deck_at(walker.cell) > -1000.0:
		return Vector3.UP
	var c := Vector2(p.x, p.z) + Vector2(Iso3D.origin)
	const D := 0.35
	return Vector3(ground.height_at(c - Vector2(D, 0)) - ground.height_at(c + Vector2(D, 0)), D * 2.0, ground.height_at(c - Vector2(0, D)) - ground.height_at(c + Vector2(0, D))).normalized()


## The middle of a cell in 3D at the height of its floor, without hills.
func floor_place(cell: Vector2i) -> Vector3:
	if not Upstairs.is_upstairs(cell):
		return Iso3D.at(cell, raised(cell))
	var house := house_at(ground_of(cell))
	return Iso3D.place(cell, raised(cell), float(house.call("storey")) if house != null else Iso3D.STOREY)


## The floors of a finished building lie a little over the ground.
func raised(cell: Vector2i) -> float:
	var house := house_at(ground_of(cell))
	return float(house.call("raised")) if house != null else 0.0


## The cell of the map that a cell of an upper floor lies over; any other cell is its own.
static func ground_of(cell: Vector2i) -> Vector2i:
	return Upstairs.locate(cell)["world"] if Upstairs.is_upstairs(cell) else cell


## Is this chunk loaded, for the 3D view?
func has_chunk(chunk: Vector2i) -> bool:
	return _here.has(chunk)


func _is_upstairs(chunk: Vector2i) -> bool:
	return Upstairs.is_upstairs(chunk * world.chunk_size)


func _grounds(chunks: Array[Vector2i]) -> Array[Vector2i]:
	var out := chunks.duplicate()
	for chunk in chunks:
		if _is_upstairs(chunk):
			out.append(world.cell_to_chunk(ground_of(chunk * world.chunk_size)))
	return out


func _too_far(cell: Vector2i) -> bool:
	var d := (cell - Iso3D.origin).abs()
	return maxi(d.x, d.y) > Iso3D.REBASE


## Puts the origin of the 3D world on another cell. Everything there is moves along in this same frame, so nothing is seen of it.
func move_origin(to: Vector2i) -> void:
	var d := Iso3D.origin - to
	if d == Vector2i.ZERO:
		return
	Iso3D.origin = to
	for layer in layers:
		layer.shift(Vector3(d.x, 0.0, d.y))
	grid.shift(Vector2(d))
	front.shift(Vector3(d.x, 0.0, d.y))
	if _check != null:
		_check.set("_middle", Vector2i.MAX)  # (draws its lines again)


## The 3D camera sees what the 2D camera sees, reckoned from the hero (`at`): his 2D place may be a far copy of the house, and out
## there 2D places jump by half a pixel, which must not shake the picture.
func _aim(at: Vector3, delta: float) -> void:
	var half := camera.get_viewport().get_visible_rect().size / 2.0
	var turn := camera.get_viewport().get_canvas_transform()
	var lean := turn.affine_inverse() * half - hero.position
	var rough := maxf(absf(hero.position.x), absf(hero.position.y)) > 500000.0
	_lean = _lean.lerp(lean, 1.0 - exp(-15.0 * delta)) if rough and _lean.distance_to(lean) < 2.0 else lean
	var floor_ := Vector3(at.x, at.y - Iso3D.up_of_px(hero.lift()), at.z)
	floor_.y -= settle(at, hero)
	Iso3D.aim(rig.camera, floor_ + Iso3D.across(_lean), half.y * 2.0 / turn.get_scale().y)


## The building a cell lies in, if it has stored light (WorldLayer3D.house_at).
func house_at(cell: Vector2i) -> Node3D:
	if _asked_of != layers.size():  # (asked hundreds of times a frame: only of those that have houses)
		_asked_of = layers.size()
		_with_houses = layers.filter(func(l: WorldLayer3D) -> bool: return l is SetLayer or not l.get_script().resource_path.begins_with("res://scripts/world3d/"))
	for layer in _with_houses:
		var h := layer.house_at(cell)
		if h != null:
			return h
	return null


func _set_hour() -> void:
	var day := float(Life.data()["day_seconds"])
	var now := 1.0 if hero.in_dungeon() else hour_of((hero.clock + hero.life.day_offset) / day)  # (underground it is always deep night)
	var bog := swamp.here if swamp != null else 0.0
	var open := wild.here if wild != null else 0.0
	var wb := weather.blend if weather != null else 1.0
	var wf := weather.lightning_flash if weather != null else 0.0
	var wk := weather.kind if weather != null else ""
	if hour >= 0.0 and absf(now - hour) < HOUR_STEP and absf(bog - _bog) < 0.01 and absf(open - _open) < 0.01 and absf(wb - _w_blend) < 0.01 and absf(wf - _w_flash) < 0.01 and wk == _w_kind:
		return
	hour = now
	_bog = bog
	_open = open
	_w_blend = wb
	_w_flash = wf
	_w_kind = wk
	var lit := SwampLayer.dim(WildNight.dim(clock.at(hour), 0.0 if hero.in_dungeon() else open), bog)
	if weather != null and not hero.in_dungeon():
		lit = weather.dim(lit)
	clock.apply(lit)
