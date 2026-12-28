class_name WorldMap
extends Node2D
## Draws the procedural world in an isometric view, in chunks that load around a
## focus cell (the hero) and unload when far away. With reveal_all (the default) every
## loaded cell is drawn; otherwise only explored cells are, unexplored cells bordering
## explored land get a dark fog overlay and the rest stay black.
##
## Children:
##  - Ground  (TileMapLayer, drawn underneath everything)
##  - Fog     (TileMapLayer, darkens the unexplored edge; above ground, below objects)
##  - Objects (TileMapLayer, Y-sorted: trees, rocks, grass, decorations)
##  - anything else added here (the hero, later monsters) is Y-sorted together with
##    Objects, so the hero walks behind trees and in front of them correctly.
##
## Height levels (roadmap 14.2, see Heights): a cell with any relief gets a HeightArt node
## drawing its raised top (ground tile and grass carpet, level x level_px up), its cliff faces
## and its ramp or stairs, Y-sorted at the cell's level-0 centre minus Heights.sort_bias()
## (14.3: the tops used to be raised TileMapLayers, whose tiles failed to hide a walker
## behind a terrace). Objects on raised cells go in the RaisedObjects L layers, sorted at the
## cell centre. Walkers, props and buildings lift only their drawing and keep their own
## position on level 0, so the Y-sort keys of everything live on one plane:
##   - someone on a raised cell, or in front of it (larger x + y), is drawn over it;
##   - someone behind it (smaller x + y) is drawn under it, so a plateau hides them.
## Known artefact: walking onto the cell in front at the same raised level, the shadow and
## feet may tuck under that cell's top edge for the first sixteenth of the step.

## Emitted with the cells that just became explored (the hero's memory learns from this).
signal cells_revealed(cells: Array[Vector2i])
signal cells_changed(rect: Rect2i)  # something was built there or taken away
## Emitted when a chunk is streamed in or out (monsters spawn and despawn with chunks).
signal chunk_loaded(chunk: Vector2i)
signal chunk_unloaded(chunk: Vector2i)
## With `draws` false: something that a 2D node would have drawn is there now, or has gone. The settlement streamers and
## PoiManager send the same two; the map itself sends upper floors and waystones. `item` is made by item_3d().
signal item_made(chunk: Vector2i, item: Dictionary)
signal item_freed(chunk: Vector2i, item: Dictionary)

const NEIGHBOURS: Array[Vector2i] = [
	Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1),
	Vector2i(1, 1), Vector2i(-1, -1), Vector2i(1, -1), Vector2i(-1, 1),
]

## False: the map is the game's logic only (the 3D view draws instead, docs/plans/world_rebuild/GUIDE.md 3.1). Chunks load
## and unload, cells are revealed and every signal fires as always, but there are no tiles, water, mountains, dunes or
## pictures, and none of their art is loaded. Set it before setup() and leave it.
var draws := true
## What the map itself told the 3D view about and still stands (see item_made): chunk -> Array of items.
var made_3d: Dictionary = {}
var view_3d: World3DView = null  # the 3D view over this map, or null: finish_view waits for it too
var generator: WorldGenerator
var exploration: Exploration
var hero: Hero  # set by Hero.setup (the market stall art asks it)
var forage_view: ForageView  # (placeholder pictures of the wild plants)
var farm_view: FarmView = null  # the hero's crops and fruit trees (Farming), made on the first farm change
var resources: ResourceNodes  # how much is left in each rock and tree
var chunk_size := 16
var load_radius_chunks := 3
var ground: TileMapLayer
var fog: TileMapLayer
var blends: Array[TileMapLayer] = []
var road_over: TileMapLayer  # a trade road's setts up to their smooth edge, over the grass carpet (GroundBlend.PAVED)
var _blend_held: Dictionary = {}  # cell -> [[place, key], ...] of the fringes it shows
## Draw the soft edges between grounds? (Off in tests that only play: it is most of their time.)
static var blending := true
var objects: TileMapLayer
var swamp_glow: SwampGlow  # night glow of the swamp's glowing plants
var objects_front: TileMapLayer  # the front halves of tall grass, drawn over whoever stands in it
var crops: TileMapLayer  # farm-field crops: their own layer so the wind can move them (GrassSway)
var oasis_reeds_back: TileMapLayer  # desert oasis reeds (reused REED_SOURCE tinted lighter sunlit green)
var oasis_reeds_front: TileMapLayer
var oasis_ferns: TileMapLayer  # desert oasis undergrowth (reused SWAMP_SOURCE tinted lighter sunlit green)
var oasis_grass: TileMapLayer  # desert oasis sunlit grass carpet (warm lighter-green tint over golden sand)
var dune_basins: Node2D  # sunken 3D oasis lakebed meshes (z = -2, drawn under blends & translucent WaterView)
var dune_low: Node2D  # gentle low dune slopes (h < 0.35, z = -1, drawn below grass, walkers & props)
var _oasis_mask_img: Image  # 192x192 wrapping cell grid of continuous smooth oasis moisture (0..1)
var _oasis_mask_tex: ImageTexture
var _oasis_mask_dirty := false
var sway: GrassSway
var grass: TileMapLayer  # the voxel grass carpet over grassy ground (under everything that stands)
## Objects on raised ground per height level 1-3 (index 0 unused): see the header.
var raised_objects: Array[TileMapLayer] = []
## Tall grass on raised ground, the raised twins of `meadow` and `objects_front` (the grass sheets, no see-through circle).
var raised_meadow: Array[TileMapLayer] = []
var raised_front: Array[TileMapLayer] = []
var _height_art: Dictionary = {}  # cell -> HeightArt (cliff faces, ramps, stairs)
var _lifted_props: Dictionary = {}  # cell -> Node2D (props lifted continuously on smooth desert dunes)
var tile_set: TileSet
var water_view: WaterView  # translucent moving water over the ground (null when off)
## Draw all loaded terrain, not only explored cells (no black or fog around the hero).
## Exploring still reveals the Map tab and the minimap.
var reveal_all := true

var _loaded: Dictionary = {}  # Vector2i chunk -> PackedByteArray of tile types
## Shared by trees, rocks, buildings and props: the circle of transparency around the hero.
var meadow: TileMapLayer
static var see_through: ShaderMaterial
static var oasis_fern_material: ShaderMaterial
## The mountain surface: the same circle of transparency, plus rock detail.
static var mountain_material: ShaderMaterial


func setup(gen: WorldGenerator, cfg: Dictionary, explored: Exploration = null) -> void:
	generator = gen
	chunk_size = int(cfg.get("chunk_size", 16))
	load_radius_chunks = int(cfg.get("load_radius_chunks", 3))
	exploration = explored if explored != null else Exploration.new(chunk_size)
	resources = ResourceNodes.new(gen)
	if not draws:
		_setup_undrawn()
		return
	tile_set = TerrainArt.build_tile_set()
	TextureSizes.check_loaded(tile_set)  # logs the GPU's texture limit, warns about an atlas over it
	y_sort_enabled = true

	GroundBlend.reset(tile_set)
	ground = _layer("Ground", -2, false)
	# Sunken 3D oasis lakebed meshes draw over flat Ground and BEFORE coast blends & translucent WaterView.
	dune_basins = Node2D.new()
	dune_basins.name = "DuneBasins"
	dune_basins.z_index = -2
	dune_basins.y_sort_enabled = false
	add_child(dune_basins)
	# Soft edges between kinds of ground, drawn just above it (same z, later in the tree).
	blends = [_layer("BlendA", -2, false), _layer("BlendB", -2, false), _layer("BlendC", -2, false), _layer("BlendD", -2, false)]
	WaterView.active = reveal_all and WaterView.wanted()
	water_view = null
	if WaterView.active:
		water_view = WaterView.new()
		add_child(water_view)  # (above dune_basins & blends, below the grass carpet and everything that stands)
		water_view.setup(self)
	# Gentle low dune slopes (max_h < 0.35) sit at z = -1 BEFORE grass/oasis_grass and below all z = 0 walkers/props.
	dune_low = Node2D.new()
	dune_low.name = "DuneLow"
	dune_low.z_index = -1
	dune_low.y_sort_enabled = false
	add_child(dune_low)
	grass = _layer("Grass", -1, false)
	oasis_grass = _layer("OasisGrass", -1, false)
	road_over = _layer("RoadOver", -1, false)  # (after the carpet: the setts lie over its blades)
	forage_view = ForageView.new()  # (wild plants lie on the ground, under the fog and the walkers)
	add_child(forage_view)
	forage_view.setup(self)
	if OS.get_cmdline_user_args().has("--nocarpet"):
		grass.visible = false  # dev: see the ground without the grass carpet
		oasis_grass.visible = false
	fog = _layer("Fog", -1, false)
	objects = _layer("Objects", 0, true)
	objects_front = _layer("ObjectsFront", 0, true)
	meadow = _layer("Meadow", 0, true)  # tall meadow grass: like objects, but never see-through
	crops = _layer("Crops", 0, true)
	oasis_reeds_back = _layer("OasisReedsBack", 0, true)
	oasis_reeds_front = _layer("OasisReedsFront", 0, true)
	oasis_ferns = _layer("OasisFerns", 0, true)
	swamp_glow = SwampGlow.new()
	add_child(swamp_glow)
	swamp_glow.setup(self)
	sway = GrassSway.new()
	if sway.material != null:
		for l: TileMapLayer in [objects_front, meadow, crops]:
			l.material = sway.material
		grass.material = sway.carpet_material
	if sway.oasis_reeds_material != null:
		oasis_reeds_back.material = sway.oasis_reeds_material
		oasis_reeds_front.material = sway.oasis_reeds_material
	# Warm sunlit lighter-green carpet material for desert oasis grass patches.
	var oasis_carpet_mat: ShaderMaterial
	if sway.carpet_material != null:
		oasis_carpet_mat = sway.carpet_material.duplicate() as ShaderMaterial
	else:
		oasis_carpet_mat = ShaderMaterial.new()
		oasis_carpet_mat.shader = load("res://shaders/grass_sway.gdshader")
		oasis_carpet_mat.set_shader_parameter("cell_px", float(TerrainArt.cell_px()))
		oasis_carpet_mat.set_shader_parameter("wind_on", 0.0)
	var tt: Dictionary = DesertOases.data().get("oases", {}).get("turf_tint", {})
	var tmul: Array = tt.get("mul", [1.18, 1.24, 0.90])
	var tadd: Array = tt.get("add", [0.04, 0.06, 0.0])
	oasis_carpet_mat.set_shader_parameter("oasis_tint_on", 1.0)
	oasis_carpet_mat.set_shader_parameter("oasis_tint_mul", Vector3(float(tmul[0]), float(tmul[1]), float(tmul[2])))
	oasis_carpet_mat.set_shader_parameter("oasis_tint_add", Vector3(float(tadd[0]), float(tadd[1]), float(tadd[2])))
	_oasis_mask_img = Image.create(WaterView.COAST_N, WaterView.COAST_N, false, Image.FORMAT_R8)
	_oasis_mask_img.fill(Color(0.0, 0.0, 0.0, 1.0))
	_oasis_mask_tex = ImageTexture.create_from_image(_oasis_mask_img)
	var mo := map_to_local(Vector2i.ZERO)
	var meu := map_to_local(Vector2i(1, 0)) - mo
	var mev := map_to_local(Vector2i(0, 1)) - mo
	var minv := Transform2D(meu, mev, Vector2.ZERO).affine_inverse()
	oasis_carpet_mat.set_shader_parameter("oasis_mask_on", 1.0)
	oasis_carpet_mat.set_shader_parameter("oasis_mask_tex", _oasis_mask_tex)
	oasis_carpet_mat.set_shader_parameter("oasis_origin", mo)
	oasis_carpet_mat.set_shader_parameter("oasis_inv_u", minv.x)
	oasis_carpet_mat.set_shader_parameter("oasis_inv_v", minv.y)
	oasis_grass.material = oasis_carpet_mat
	var px := Heights.level_px()
	raised_objects = [null]
	for level in range(1, Heights.MAX_LEVEL + 1):
		var lift := roundi(level * px)
		raised_objects.append(_raised_layer("RaisedObjects%d" % level, lift, lift))
	raised_front = [null]
	raised_meadow = [null]
	for level in range(1, Heights.MAX_LEVEL + 1):
		var lift := roundi(level * px)
		raised_front.append(_raised_layer("RaisedFront%d" % level, lift, lift))
		raised_meadow.append(_raised_layer("RaisedMeadow%d" % level, lift, lift))
		raised_front[level].material = sway.material
		raised_meadow[level].material = sway.material
	if see_through == null:
		see_through = ShaderMaterial.new()
		see_through.shader = load("res://shaders/see_through.gdshader")
	if oasis_fern_material == null:
		oasis_fern_material = see_through.duplicate() as ShaderMaterial
		var ft: Dictionary = DesertOases.data().get("oases", {}).get("ferns_tint", {})
		var fmul: Array = ft.get("mul", [1.14, 1.20, 1.00])
		var fadd: Array = ft.get("add", [0.02, 0.04, 0.0])
		oasis_fern_material.set_shader_parameter("tint_on", 1.0)
		oasis_fern_material.set_shader_parameter("tint_green_only", 1.0)
		oasis_fern_material.set_shader_parameter("tint_mul", Vector3(float(fmul[0]), float(fmul[1]), float(fmul[2])))
		oasis_fern_material.set_shader_parameter("tint_add", Vector3(float(fadd[0]), float(fadd[1]), float(fadd[2])))
	objects.material = see_through
	oasis_ferns.material = oasis_fern_material
	for level in range(1, raised_objects.size()):
		raised_objects[level].material = see_through
	if mountain_material == null:
		mountain_material = ShaderMaterial.new()
		mountain_material.shader = load("res://shaders/mountain.gdshader")
		mountain_material.set_shader_parameter("detail", _rock_detail_texture())


## Without drawing only the grid is left: an empty layer, so that map_to_local and local_to_map answer as always.
func _setup_undrawn() -> void:
	y_sort_enabled = true
	tile_set = TileSet.new()
	tile_set.tile_shape = TileSet.TILE_SHAPE_ISOMETRIC
	tile_set.tile_layout = TileSet.TILE_LAYOUT_DIAMOND_DOWN
	tile_set.tile_size = TerrainArt.tile_px()
	ground = _layer("Ground", -2, false)


## What the item signals carry: {kind, cell, chunk, data}. `cell` is the cell whose chunk it comes and goes with (a
## building's or wall's front-most one), `chunk` that chunk, `data` the game's own dictionary: read it, never change it.
## The very same Dictionary comes back with item_freed (compare with is_same()).
func item_3d(kind: String, cell: Vector2i, data: Dictionary) -> Dictionary:
	return {"kind": kind, "cell": cell, "chunk": cell_to_chunk(cell), "data": data}


## Adds an item to a list like `made_3d`.
static func keep_item(made: Dictionary, item: Dictionary) -> void:
	if not made.has(item["chunk"]):
		made[item["chunk"]] = []
	(made[item["chunk"]] as Array).append(item)


## Takes an item out of a list like `made_3d`.
static func drop_item(made: Dictionary, item: Dictionary) -> void:
	var list: Array = made.get(item["chunk"], [])
	for i in list.size():
		if is_same(list[i], item):
			list.remove_at(i)
			break
	if list.is_empty():
		made.erase(item["chunk"])


func _give_3d(kind: String, cell: Vector2i, data: Dictionary) -> void:
	var item := item_3d(kind, cell, data)
	keep_item(made_3d, item)
	item_made.emit(item["chunk"], item)


## Updates the hero transparency circle across all see-through materials (objects & tinted oasis ferns).
static func update_see_through(hero_pos: Vector2, hero_base_y: float, enabled: float) -> void:
	for mat: ShaderMaterial in [see_through, oasis_fern_material]:
		if mat != null:
			mat.set_shader_parameter("hero_pos", hero_pos)
			mat.set_shader_parameter("hero_base_y", hero_base_y)
			mat.set_shader_parameter("enabled", enabled)


func _layer(layer_name: String, z: int, sorted: bool) -> TileMapLayer:
	var layer := TileMapLayer.new()
	layer.name = layer_name
	layer.tile_set = tile_set
	layer.scale = Vector2.ONE * TerrainArt.layer_scale()  # a 2x terrain sheet is drawn at 1/2 (cells stay 64x32)
	layer.z_index = z
	layer.y_sort_enabled = sorted
	add_child(layer)
	return layer


## A Y-sorted layer drawn `lift` pixels up whose tiles sort `sort_origin` pixels lower (back
## on their level-0 row: see the header).
func _raised_layer(layer_name: String, lift: int, sort_origin: int) -> TileMapLayer:
	var layer := _layer(layer_name, 0, true)
	layer.position = Vector2(0, -lift)
	layer.y_sort_origin = roundi(sort_origin * TerrainArt.sheet_scale())  # (in tile pixels, i.e. before the layer's scale)
	return layer


func map_to_local(cell: Vector2i) -> Vector2:
	return ground.map_to_local(cell) * TerrainArt.layer_scale()


func local_to_map(pos: Vector2) -> Vector2i:
	return ground.local_to_map(pos * TerrainArt.sheet_scale())


func cell_to_chunk(cell: Vector2i) -> Vector2i:
	return Vector2i(floori(float(cell.x) / chunk_size), floori(float(cell.y) / chunk_size))


## Called whenever the hero enters a new cell: reveal around them and stream chunks.
var catching_up := false  # time away being played out: chunks and map knowledge only, nothing drawn
var _undrawn: Dictionary = {}  # chunks loaded while catching up (never drawn)
var _mountain_nodes: Dictionary = {}  # chunk -> Array of the mountain strip nodes (empty when none)
var _dune_nodes: Dictionary = {}  # chunk -> Array of smooth desert dune strip nodes (Option 1)
## Far chunks are drawn a few cells a frame instead of all at once (when defer_draws is on), so
## loading the game or walking into new land never stalls a frame for long.
var defer_draws := false
var _draw_queue: Dictionary = {}  # chunk -> next cell index to draw
const DRAW_BUDGET_USEC := 6000
var _mountain_queue: Array[Vector2i] = []  # chunks waiting for their mountain surface
var _dune_queue: Array[Vector2i] = []  # chunks waiting for their smooth dune surface
var focus_chunk := Vector2i.ZERO  # the chunk the hero is in


## The hero's farm changed (planted, harvested, loaded): its picture is (re)made.
func farm_changed() -> void:
	if hero == null or not draws:
		return
	if farm_view == null:
		if hero.farm.is_empty():
			return
		farm_view = FarmView.new()
		add_child(farm_view)
		farm_view.setup(self, hero)
	farm_view.rebuild(true)
## Set by main.gd: after a jump the old chunks go a few a frame (tests unload at once).
var slice_unloads := false
var _load_queue: Array[Vector2i] = []  # far chunks of the ring still to load (with slice_unloads)
var _unload_queue: Array[Vector2i] = []  # chunks left behind by a jump, unloaded a few a frame
var _full_radius := 3
var _blend_warm := false


## Time away being played out: keep only the hero's surroundings, as bare chunk ids
## (so monsters spawn there) with no tiles cached and nothing drawn.
func start_catch_up() -> void:
	catching_up = true
	_full_radius = load_radius_chunks
	load_radius_chunks = 1  # only the hero's surroundings: monsters, and nothing to show


## Back from time away: load and draw everything around the hero as it now stands.
func finish_catch_up(at: Vector2i) -> void:
	catching_up = false
	load_radius_chunks = _full_radius
	for chunk: Vector2i in _undrawn:
		_loaded.erase(chunk)  # bare: load properly below
	_undrawn.clear()
	var kept: Array = _loaded.keys()
	update_around(at)
	for chunk: Vector2i in _loaded.keys():
		if draws and not _mountain_nodes.has(chunk) and not _mountain_queue.has(chunk):
			_mountain_queue.append(chunk)
		if _want_smooth_dunes() and not _dune_nodes.has(chunk) and not _dune_queue.has(chunk):
			_dune_queue.append(chunk)
	for chunk: Vector2i in kept:
		if not _loaded.has(chunk) or not draws:
			continue
		var origin := chunk * chunk_size
		for y in chunk_size:
			for x in chunk_size:
				_draw_cell(origin + Vector2i(x, y))


## Services whose walk fields the hero's decisions ask for first (as main.gd warms at the start).
## Chunks round a jump's goal made ready behind the fade (the arrival view); the rest load as usual.
const JUMP_CHUNK_RADIUS := 1
const JUMP_SERVICES: Array[String] = ["tavern", "warriors_guild", "rangers_guild", "mages_guild", "bank"]
var _jump_services_done: Dictionary = {}  # "x,y,service" -> true


## True when the ground round `cell` is prepared, so a jump there will not stall a frame: the roads
## are routed, the extra cities the hero's service lookups reach are laid out and their walk fields
## made (and, with `chunks`, the chunks round it loaded). Otherwise JumpWarmer calls prepare_jump()
## until it is: in the background beforehand, the rest while the hero channels.
func jump_ready(cell: Vector2i, chunks := true) -> bool:
	return generator.roads.is_warm(cell) and _jump_cities(cell, false) and _jump_services(cell, false) and (not chunks or _jump_chunks(cell, false, 0))


## Prepares the ground round `cell` a little a call (about `budget_usec`; the layouts run on worker
## threads, the walk fields one a call); true once jump_ready(). Same results as the lazy way.
## `chunks` false is the background kind: no chunks round the goal (they would stay loaded while the
## hero is elsewhere) and no waiting for worker threads.
func prepare_jump(cell: Vector2i, budget_usec: int = 6000, chunks := true) -> bool:
	var t0 := Time.get_ticks_usec()
	var cities_ok := _jump_cities(cell, true)
	t0 = Prof.add("jump.cities", t0)
	var roads_ok := generator.roads.warm_step(cell, budget_usec, Roads.JUMP_MARGIN, chunks)
	t0 = Prof.add("jump.roads", t0)
	if not (cities_ok and roads_ok):
		return false
	var svc_ok := _jump_services(cell, true)
	t0 = Prof.add("jump.services", t0)
	if not svc_ok:
		return false
	if not chunks:
		return warm_chunk_data(cell, budget_usec)
	var chunks_ok := _jump_chunks(cell, true, budget_usec)
	Prof.add("jump.chunks", t0)
	return chunks_ok


## The extra cities `SettlementTown.cities_by_distance` would lay out for `cell`.
func _jump_plans(cell: Vector2i) -> Array[Dictionary]:
	var gen := generator
	if gen.sites == null or gen.pois == null or gen.town == null or Dungeons.is_dungeon(cell) or Upstairs.is_upstairs(cell):
		return []
	var home_d := Vector2(cell - gen.town.clearing.get_center()).length()
	var cap := float((WorldSites.data().get("cities", {}) as Dictionary).get("service_radius", 2000))
	var plans := gen.sites.cities_near(cell, int(minf(home_d, cap)))
	return plans.slice(0, 2)  # (the nearest two: the services are found there; farther ones stream in as usual)


## True once those cities are laid out (`start`: lay them out, one worker at a time, a call).
func _jump_cities(cell: Vector2i, start: bool) -> bool:
	var sites := generator.sites
	var ready := true
	var running := false
	for plan in _jump_plans(cell):
		if generator.pois._city_pois.has(plan["id"]):
			continue
		if sites._jobs.has(plan["id"]) and not sites.prefetch_done(plan):
			running = true
			ready = false
		elif sites._jobs.has(plan["id"]):
			if start:
				generator.pois.city_poi(plan)  # (the worker is done: takes it over, one a call)
				return false
			ready = false
		else:
			ready = false
	if start and not ready and not running:
		for plan in _jump_plans(cell):
			if not generator.pois._city_pois.has(plan["id"]) and not sites._jobs.has(plan["id"]):
				sites.prefetch(plan)
				break
	return ready


## True once the chunks round `cell` are loaded, drawn and have their mountains (`start`: a little
## of that, about `budget_usec`). They are loaded the way far chunks are (drawn a few cells a call).
func _jump_chunks(cell: Vector2i, start: bool, budget_usec: int) -> bool:
	if catching_up or Dungeons.is_dungeon(cell) or Upstairs.is_upstairs(cell):
		return true
	var center := cell_to_chunk(cell)
	var ring: Array[Vector2i] = []
	var rad := mini(JUMP_CHUNK_RADIUS, load_radius_chunks)
	for cy in range(center.y - rad, center.y + rad + 1):
		for cx in range(center.x - rad, center.x + rad + 1):
			ring.append(Vector2i(cx, cy))
	var pending := false
	for chunk in ring:
		if not _loaded.has(chunk) or _draw_queue.has(chunk) or _mountain_queue.has(chunk):
			pending = true
			break
	if not pending:
		return true
	if not start:
		return false
	var t0 := Time.get_ticks_usec()
	var saved_focus := focus_chunk
	focus_chunk = center  # (drawing goes nearest the jump first; update_around sets it back on arrival)
	for chunk in ring:
		if not _loaded.has(chunk):
			_load_chunk(chunk, true)
			if Time.get_ticks_usec() - t0 >= budget_usec:
				break
	_draw_some(maxi(1000, budget_usec - (Time.get_ticks_usec() - t0)))
	while Time.get_ticks_usec() - t0 < budget_usec:
		var best := -1
		for i in _mountain_queue.size():
			if ring.has(_mountain_queue[i]) and (best < 0 or Vector2(_mountain_queue[i] - center).length() < Vector2(_mountain_queue[best] - center).length()):
				best = i
		if best < 0:
			break
		var chunk: Vector2i = _mountain_queue[best]
		_mountain_queue.remove_at(best)
		if _loaded.has(chunk):
			_build_mountains(chunk)
	focus_chunk = saved_focus
	return false


## The chunks whose ground can show inside `view` (a rect in this map's pixels), with room for tall things.
func view_chunks(view: Rect2) -> Array[Vector2i]:
	var area := view.grow_individual(96.0, 64.0, 96.0, 256.0)
	var lo := Vector2i(1 << 30, 1 << 30)
	var hi := Vector2i(-(1 << 30), -(1 << 30))
	for p: Vector2 in [area.position, area.end, Vector2(area.end.x, area.position.y), Vector2(area.position.x, area.end.y)]:
		var ch := cell_to_chunk(local_to_map(p))
		lo = lo.min(ch)
		hi = hi.max(ch)
	var out: Array[Vector2i] = []
	var last := chunk_size - 1
	for cy in range(lo.y, hi.y + 1):
		for cx in range(lo.x, hi.x + 1):
			var o := Vector2i(cx, cy) * chunk_size
			var box := Rect2(map_to_local(o), Vector2.ZERO)
			for corner: Vector2i in [Vector2i(last, 0), Vector2i(0, last), Vector2i(last, last)]:
				box = box.expand(map_to_local(o + corner))
			if box.intersects(area):
				out.append(Vector2i(cx, cy))
	return out


## Share of `chunks` with nothing left to appear (for a loading bar).
func view_progress(chunks: Array[Vector2i]) -> float:
	if chunks.is_empty():
		return 1.0
	var done := 0
	for chunk in chunks:
		if _loaded.has(chunk) and not (_draw_queue.has(chunk) or _mountain_queue.has(chunk) or _mountain_jobs.has(chunk) or _dune_queue.has(chunk)) and (view_3d == null or view_3d.view_ready([chunk])):
			done += 1
	return float(done) / chunks.size()


## Loads and draws everything of `chunks` a little a call (about `budget_usec`), while the screen is
## covered; true once nothing of them is left to appear. Does the work _process would, so it also
## serves while the world is standing still (the loading screen).
func finish_view(chunks: Array[Vector2i], budget_usec: int = 30000) -> bool:
	if catching_up or chunks.is_empty():
		return true
	var t0 := Time.get_ticks_usec()
	for chunk: Vector2i in chunks + (view_3d.round_them(chunks) if view_3d != null else [] as Array[Vector2i]):
		if not _loaded.has(chunk):
			_load_chunk(chunk, true)
			_load_queue.erase(chunk)
			if Time.get_ticks_usec() - t0 >= budget_usec:
				return false
	Building.flush_late()
	_draw_some(maxi(1000, budget_usec - int(Time.get_ticks_usec() - t0)))
	_poll_mountain_jobs()
	for chunk in chunks:
		if _mountain_queue.has(chunk) and Time.get_ticks_usec() - t0 < budget_usec:
			_mountain_queue.erase(chunk)
			_build_mountains(chunk)
	if water_view != null:
		water_view.step(focus_chunk)
	_step_dunes()
	if draws:
		GroundBlend.flush()
	for chunk in chunks:
		if _draw_queue.has(chunk) or _mountain_queue.has(chunk) or _mountain_jobs.has(chunk) or _dune_queue.has(chunk):
			return false
		if water_view != null and water_view.is_pending(chunk):
			return false
	if view_3d != null:
		return view_3d.finish_view(chunks, maxi(1000, budget_usec - int(Time.get_ticks_usec() - t0)))
	return not draws or not GroundBlend.busy()


var _ahead: Dictionary = {}  # chunk -> tiles read ahead for a jump (rows done in _ahead_rows)
var _ahead_rows: Dictionary = {}


## Reads the tiles of the chunks round `cell` ahead of a jump, a few rows a call (about `budget_usec`),
## so loading them at the jump is mostly drawing. Data only: nothing is loaded or drawn. Same tiles
## as _chunk_tiles (any change to the ground drops them: _refresh_rect). True when all are read.
func warm_chunk_data(cell: Vector2i, budget_usec: int) -> bool:
	if catching_up or Dungeons.is_dungeon(cell) or Upstairs.is_upstairs(cell):
		return true
	if _ahead.size() > 40:
		_ahead.clear()
		_ahead_rows.clear()
	var t0 := Time.get_ticks_usec()
	var center := cell_to_chunk(cell)
	var rad := mini(JUMP_CHUNK_RADIUS, load_radius_chunks)
	for cy in range(center.y - rad, center.y + rad + 1):
		for cx in range(center.x - rad, center.x + rad + 1):
			var chunk := Vector2i(cx, cy)
			var rows := int(_ahead_rows.get(chunk, 0))
			if _loaded.has(chunk) or rows >= chunk_size:
				continue
			var tiles: PackedByteArray = _ahead.get(chunk, PackedByteArray())
			if tiles.is_empty():
				tiles.resize(chunk_size * chunk_size)
			var origin := chunk * chunk_size
			while rows < chunk_size and Time.get_ticks_usec() - t0 < budget_usec:
				for x in chunk_size:
					tiles[rows * chunk_size + x] = generator.tile_at(origin + Vector2i(x, rows))
				rows += 1
			_ahead[chunk] = tiles
			_ahead_rows[chunk] = rows
			if rows < chunk_size:
				return false
	return true


## True once the walk fields for the first service lookups from `cell` are made (`start`: one a call).
func _jump_services(cell: Vector2i, start: bool) -> bool:
	if generator.town == null or Dungeons.is_dungeon(cell) or Upstairs.is_upstairs(cell):
		return true
	for svc in JUMP_SERVICES:
		var key := "%d,%d,%s" % [cell.x >> 3, cell.y >> 3, svc]  # (the door of a house and the street outside it: one lookup)
		if not _jump_services_done.has(key):
			if not start:
				return false
			if not _warm_service(cell, svc):
				return false  # (flooded on a worker thread: ask again next frame)
			_jump_services_done[key] = true
	return true


## Warms the walk fields the first lookups of `svc` from `cell` read (the village there, and the cities
## find_service would try, nearest first); true when all are in.
func _warm_service(cell: Vector2i, svc: String) -> bool:
	var gen := generator
	var opts := {"interiors": gen.interiors}
	var ok := true
	if gen.town != null and not gen.town.contains(cell):
		var vt: Variant = gen.pois.poi_at(cell).get("town", null)
		if vt is SettlementTown and vt != gen.town:
			ok = (vt as SettlementTown).warm_service_field(svc, opts) and ok
	for t in SettlementTown.cities_by_distance(gen, cell):
		ok = t.warm_service_field(svc, opts) and ok
	return ok


func on_hero_moved(cell: Vector2i, reveal_radius: int) -> void:
	var t0 := Time.get_ticks_usec()
	update_around(cell)
	if forage_view != null:
		forage_view.refresh(cell)
	t0 = Prof.add("moved.update", t0)
	reveal(cell, reveal_radius)
	t0 = Prof.add("moved.reveal", t0)
	ensure_waystones(cell)
	Prof.add("moved.waystones", t0)


## Builds something into the world (the hero's house): every cell of `rect` becomes
## `tile`, and loaded chunks are updated and redrawn.
func set_structure(rect: Rect2i, tile: int) -> void:
	for y in range(rect.position.y, rect.end.y):
		for x in range(rect.position.x, rect.end.x):
			generator.structures[Vector2i(x, y)] = tile
	_refresh_rect(rect)


## Like set_structure, for a scattered set of cells (e.g. trees cleared for a house).
func set_structure_cells(cells: Array[Vector2i], tile: int) -> void:
	for cell in cells:
		generator.structures[cell] = tile
		_refresh_rect(Rect2i(cell, Vector2i.ONE))


## Removes a structure, putting the generated terrain back.
func clear_structure(rect: Rect2i) -> void:
	for y in range(rect.position.y, rect.end.y):
		for x in range(rect.position.x, rect.end.x):
			generator.structures.erase(Vector2i(x, y))
	_refresh_rect(rect)


func _refresh_rect(rect: Rect2i) -> void:
	_ahead.clear()
	_ahead_rows.clear()
	NavGrid.of(generator).invalidate(rect)  # (cached path data, roadmap 14.5)
	for y in range(rect.position.y, rect.end.y):
		for x in range(rect.position.x, rect.end.x):
			var cell := Vector2i(x, y)
			var chunk := cell_to_chunk(cell)
			if _loaded.has(chunk):
				var tiles: PackedByteArray = _loaded[chunk]
				if not tiles.is_empty():  # (empty: still to be read, then with what is built now)
					tiles[posmod(cell.y, chunk_size) * chunk_size + posmod(cell.x, chunk_size)] = generator.tile_at(cell)
					_loaded[chunk] = tiles
			_draw_cell(cell)
	cells_changed.emit(rect)
	if not draws:
		return
	# Neighbours' soft edges depend on these cells too.
	var ring := rect.grow(1)
	for y in range(ring.position.y, ring.end.y):
		for x in range(ring.position.x, ring.end.x):
			var cell := Vector2i(x, y)
			if not rect.has_point(cell) and ground.get_cell_source_id(cell) != -1:
				_draw_blend(cell)


## Reveals every cell in `rect` (e.g. the home town) and redraws what changed.
func reveal_rect(rect: Rect2i) -> void:
	_redraw_revealed(exploration.reveal_rect(rect))


## Reveals cells around `center` and redraws what changed.
func reveal(center: Vector2i, radius: int) -> Array[Vector2i]:
	var fresh := exploration.reveal(center, radius)
	_redraw_revealed(fresh)
	return fresh


func _redraw_revealed(fresh: Array[Vector2i]) -> void:
	if not fresh.is_empty():
		cells_revealed.emit(fresh)
	if reveal_all or not draws:
		return  # already drawn
	for cell in fresh:
		_draw_cell(cell)
		for d in NEIGHBOURS:
			var n := cell + d
			if not exploration.is_explored(n):
				_draw_cell(n)


## Loads chunks within the load radius of `cell` and unloads ones beyond it.
## Set before a far jump's arrival: the chunks round the new place are loaded drawing-deferred (a few
## cells a frame, nearest first) instead of all at once, so arriving costs no stall.
var defer_next_update := false


func update_around(cell: Vector2i) -> void:
	var defer_all := defer_next_update
	defer_next_update = false
	var center := cell_to_chunk(cell)
	focus_chunk = center
	var middles: Array[Vector2i] = [center]
	if view_3d != null and Upstairs.is_upstairs(cell):  # (in 3D the floor lies over the house itself, and the street is seen from there)
		middles.append(cell_to_chunk(Upstairs.locate(cell)["world"]))
	var r := load_radius_chunks
	var near := func(c: Vector2i, reach: int) -> bool:
		return middles.any(func(m: Vector2i) -> bool: return absi(c.x - m.x) <= reach and absi(c.y - m.y) <= reach)
	var later: Array[Vector2i] = []
	for middle in middles:
		for cy in range(middle.y - r, middle.y + r + 1):
			for cx in range(middle.x - r, middle.x + r + 1):
				var chunk := Vector2i(cx, cy)
				if not _loaded.has(chunk):
					if defer_all and not catching_up:
						_load_chunk(chunk, true)  # (arriving by a jump: the ground is drawn in over the next frames, nearest first)
					elif slice_unloads and not catching_up and (absi(cx - middle.x) > 1 or absi(cy - middle.y) > 1):
						later.append(chunk)  # (out of the first screenful: a few a frame, see _process)
					else:
						_load_chunk(chunk)
	_load_queue = _load_queue.filter(func(c: Vector2i) -> bool: return near.call(c, r) and not _loaded.has(c))
	for chunk in later:
		if not _load_queue.has(chunk):
			_load_queue.append(chunk)

	var keep := r + 1  # one chunk of slack so walking back and forth doesn't thrash
	var gone: Array[Vector2i] = []
	for chunk: Vector2i in _loaded.keys():
		if not near.call(chunk, keep):
			gone.append(chunk)
	_unload_queue = _unload_queue.filter(func(c: Vector2i) -> bool: return not near.call(c, keep))
	if slice_unloads and gone.size() > 6 and not catching_up:
		for chunk in gone:  # (a jump: the old ground goes a few chunks a frame, not all in one)
			if not _unload_queue.has(chunk):
				_unload_queue.append(chunk)
	else:
		for chunk in gone:
			_unload_chunk(chunk)


func loaded_chunks() -> Array:
	return _loaded.keys()


func is_chunk_loaded(chunk: Vector2i) -> bool:
	return _loaded.has(chunk)


func loaded_chunk_count() -> int:
	return _loaded.size()


## True if the cell (and what stands on it) is drawn on screen: everything loaded when
## reveal_all is on, else only explored land. Exploration still drives the Map tab.
func is_shown(cell: Vector2i) -> bool:
	return reveal_all or exploration.is_explored(cell)


## True if this unexplored cell touches explored land (so it shows as fogged edge).
func is_fog_edge(cell: Vector2i) -> bool:
	if exploration.is_explored(cell):
		return false
	for d in NEIGHBOURS:
		if exploration.is_explored(cell + d):
			return true
	return false


## The tile a cell is DRAWN as: tile_cached, but the planks of a big pier (docs/plans/docks.md) are water underneath
## (DockView draws the pier over it), and under a town's hedge the lawn goes on. Game logic keeps using tile_cached / tile_at.
func view_tile(cell: Vector2i) -> int:
	var t := tile_cached(cell)
	if t == WorldGenerator.Tile.FLOOR and is_pier(cell):
		return WorldGenerator.Tile.WATER
	if t == WorldGenerator.Tile.BUILDING and generator.hedges.has(cell) and generator.hedge_at(cell):
		return generator.hedges[cell]
	return t


## True on a cell of a big pier (planks over water).
func is_pier(cell: Vector2i) -> bool:
	return generator.is_pier(cell)


## Tile type at a cell, from the loaded-chunk cache when possible (much cheaper than
## running the generator's noise again).
func tile_cached(cell: Vector2i) -> int:
	var tiles: PackedByteArray = _loaded.get(cell_to_chunk(cell), PackedByteArray())
	if tiles.is_empty():
		return generator.tile_at(cell)
	return tiles[posmod(cell.y, chunk_size) * chunk_size + posmod(cell.x, chunk_size)]


func is_walkable(cell: Vector2i) -> bool:
	return not WorldGenerator.BLOCKING.has(tile_cached(cell))


func _load_chunk(chunk: Vector2i, force_defer := false) -> void:
	if catching_up:
		_loaded[chunk] = PackedByteArray()  # tile_cached falls back to the generator
		_undrawn[chunk] = true
		chunk_loaded.emit(chunk)
		return
	var origin := chunk * chunk_size
	if force_defer or (defer_draws and (absi(chunk.x - focus_chunk.x) > 1 or absi(chunk.y - focus_chunk.y) > 1)):
		_loaded[chunk] = PackedByteArray()  # (tile_cached falls back to the generator meanwhile)
		chunk_loaded.emit(chunk)
		if water_view != null:
			water_view.queue_chunk(chunk)
		if draws:
			_mountain_queue.append(chunk)
		if _want_smooth_dunes():
			_dune_queue.append(chunk)
		_draw_queue[chunk] = 0  # cached and drawn a little each frame (see _process), nearest first
		return
	_loaded[chunk] = _chunk_tiles(chunk)
	chunk_loaded.emit(chunk)
	if water_view != null:
		water_view.queue_chunk(chunk)
	if not draws:
		return
	_mountain_queue.append(chunk)  # (built a chunk per frame, so loading never stalls)
	if _want_smooth_dunes():
		_dune_queue.append(chunk)
	for y in chunk_size:
		for x in chunk_size:
			_draw_cell(origin + Vector2i(x, y))


func _unload_chunk(chunk: Vector2i) -> void:
	if water_view != null:
		water_view.free_chunk(chunk)
	_free_mountains(chunk)
	_free_dunes(chunk)
	_draw_queue.erase(chunk)
	if _undrawn.has(chunk) or objects == null:  # (nothing drawn there: no layers at all with `draws` false)
		_undrawn.erase(chunk)
		_loaded.erase(chunk)
		chunk_unloaded.emit(chunk)
		return
	var origin := chunk * chunk_size
	for y in chunk_size:
		for x in chunk_size:
			var cell := origin + Vector2i(x, y)
			ground.erase_cell(cell)
			_clear_blend(cell)
			fog.erase_cell(cell)
			objects.erase_cell(cell)
			meadow.erase_cell(cell)
			objects_front.erase_cell(cell)
			grass.erase_cell(cell)
			crops.erase_cell(cell)
			oasis_reeds_back.erase_cell(cell)
			oasis_reeds_front.erase_cell(cell)
			oasis_ferns.erase_cell(cell)
			oasis_grass.erase_cell(cell)
			_set_oasis_mask(cell, 0.0)
			_clear_lifted_prop(cell)
			if not _height_art.is_empty() or generator.height_provider != null:
				_clear_raised(cell)
	_loaded.erase(chunk)
	chunk_unloaded.emit(chunk)


## Draws one cell according to its exploration state:
## explored -> ground + object; fog edge -> ground + fog; hidden -> nothing.
func _draw_cell(cell: Vector2i) -> void:
	if catching_up or not draws:
		return
	if not _loaded.has(cell_to_chunk(cell)):
		return
	if generator.height_provider != null or not _height_art.is_empty():
		if _draw_raised(cell):
			return
	if Dungeons.is_dungeon(cell) and generator.dungeons.style_at(cell) == "crypt":
		# Crypt dungeons draw stone floors, walls, stubs and props via DungeonKit (Kit v3);
		# suppress legacy ROAD_DIRT ground and mossy CLIFFS walls while keeping tile_at() intact.
		ground.erase_cell(cell)
		_clear_blend(cell)
		objects.erase_cell(cell)
		meadow.erase_cell(cell)
		objects_front.erase_cell(cell)
		grass.erase_cell(cell)
		crops.erase_cell(cell)
		_clear_desert_layers(cell)
		if is_fog_edge(cell) and not is_shown(cell) and tile_cached(cell) != WorldGenerator.Tile.VOID:
			fog.set_cell(cell, TerrainArt.FOG_SOURCE, TerrainArt.FOG_TILE)
		else:
			fog.erase_cell(cell)
		return
	if (Dungeons.is_dungeon(cell) or Upstairs.is_upstairs(cell)) and tile_cached(cell) == WorldGenerator.Tile.VOID and not (Dungeons.is_dungeon(cell) and generator.dungeons.is_cave_rim(cell)):
		# Solid rock beyond a dungeon's walls (or nothing beyond an upper floor's): leave it black.
		ground.erase_cell(cell)
		_clear_blend(cell)
		fog.erase_cell(cell)
		objects.erase_cell(cell)
		meadow.erase_cell(cell)
		objects_front.erase_cell(cell)
		grass.erase_cell(cell)
		crops.erase_cell(cell)
		_clear_desert_layers(cell)
		return
	if is_shown(cell):
		var tile := view_tile(cell)
		TerrainArt.put_ground(ground, cell, TerrainArt.ground_tile(generator, cell, tile))
		_draw_blend(cell)
		fog.erase_cell(cell)
		_clear_desert_layers(cell)
		var is_desert := generator.biome_at(cell) == WorldGenerator.Biome.DESERT and not Dungeons.is_dungeon(cell) and not Upstairs.is_upstairs(cell)
		var smooth_lift := 0.0
		if is_desert and _want_smooth_dunes():
			smooth_lift = maxf(0.0, generator.desert_dunes.dune_height(Vector2(cell)) * Heights.level_px())
		var obj := TerrainArt.object_tile(generator, cell, tile)
		var obj_src := TerrainArt.object_source(generator, cell, tile)
		if obj_src == TerrainArt.EXTRA_SOURCE:
			objects.set_cell(cell, TerrainArt.EXTRA_SOURCE, TerrainArt.extra_object(generator, cell))  # wildflowers
			meadow.erase_cell(cell)
			crops.erase_cell(cell)
		elif obj != TerrainArt.NONE and (obj_src == TerrainArt.DESERT_FLORA_SOURCE or obj_src == TerrainArt.DESERT_RUIN_SOURCE):
			meadow.erase_cell(cell)
			crops.erase_cell(cell)
			if smooth_lift > 1.0:
				objects.erase_cell(cell)
				_draw_lifted_prop(cell, obj_src, obj, smooth_lift, see_through)
			else:
				objects.set_cell(cell, obj_src, obj)
		elif obj != TerrainArt.NONE and (obj_src == TerrainArt.SWAMP_SOURCE or obj_src == TerrainArt.BEACH_PROPS_SOURCE):
			objects.set_cell(cell, obj_src, obj)  # swamp trees/decor or coastal beach props (own sheet)
			meadow.erase_cell(cell)
			crops.erase_cell(cell)
		elif obj != TerrainArt.NONE and tile == WorldGenerator.Tile.TALL_GRASS:
			meadow.set_cell(cell, TerrainArt.TALL_SOURCE if TerrainArt.tall_ready else TerrainArt.SOURCE, obj, TerrainArt.object_alt(generator, cell, tile))  # (no see-through circle on grass)
			objects.erase_cell(cell)
		elif obj != TerrainArt.NONE and tile == WorldGenerator.Tile.SAND and TerrainArt.field_tile(generator, cell) == obj:
			crops.set_cell(cell, TerrainArt.SOURCE, obj)  # farm crops sway in the wind (own layer, GrassSway)
			objects.erase_cell(cell)
			meadow.erase_cell(cell)
		elif obj != TerrainArt.NONE:
			if is_desert and smooth_lift > 1.0:
				objects.erase_cell(cell)
				_draw_lifted_prop(cell, TerrainArt.SOURCE, obj, smooth_lift, see_through)
			else:
				objects.set_cell(cell, TerrainArt.SOURCE, obj, TerrainArt.object_alt(generator, cell, tile))
			meadow.erase_cell(cell)
			crops.erase_cell(cell)
		else:
			objects.erase_cell(cell)
			meadow.erase_cell(cell)
			objects_front.erase_cell(cell)
			grass.erase_cell(cell)
			crops.erase_cell(cell)
		# Desert oasis sunlit grass carpet, continuous moisture mask, reeds, and ferns.
		if is_desert:
			if generator.desert_oases != null:
				_set_oasis_mask(cell, generator.desert_oases.smooth_moisture_at(cell))
			var ograss := TerrainArt.oasis_grass_tile(generator, cell, tile)
			if ograss != TerrainArt.NONE:
				oasis_grass.set_cell(cell, TerrainArt.GRASS_SOURCE, ograss)
			var oreed := TerrainArt.oasis_reed_tile(generator, cell)
			if oreed != TerrainArt.NONE:
				oasis_reeds_back.set_cell(cell, TerrainArt.REED_SOURCE, oreed)
				oasis_reeds_front.set_cell(cell, TerrainArt.REED_SOURCE, oreed + Vector2i(1, 0))
			var ofern := TerrainArt.oasis_fern_tile(generator, cell)
			if ofern != TerrainArt.NONE:
				oasis_ferns.set_cell(cell, TerrainArt.SWAMP_SOURCE, ofern)
		else:
			_set_oasis_mask(cell, 0.0)
		var carpet := TerrainArt.grass_tile(generator, cell, tile)
		if carpet != TerrainArt.NONE:
			grass.set_cell(cell, TerrainArt.GRASS_SOURCE, carpet)
		else:
			grass.erase_cell(cell)  # (not the crops: a field has no carpet, and its crops were set above)
		var front := TerrainArt.front_tile(generator, cell, tile)
		var reed := TerrainArt.reed_tile(generator, cell)
		if TerrainArt.reed_ready and generator.biome_at(cell) == WorldGenerator.Biome.SWAMP:
			# swamp: reeds in their own sheet instead of the meadow's tall grass
			meadow.erase_cell(cell)
			if reed != TerrainArt.NONE:
				meadow.set_cell(cell, TerrainArt.REED_SOURCE, reed)
				objects_front.set_cell(cell, TerrainArt.REED_SOURCE, reed + Vector2i(1, 0))
			else:
				objects_front.erase_cell(cell)
		elif front != TerrainArt.NONE:
			objects_front.set_cell(cell, TerrainArt.TALL_SOURCE if TerrainArt.tall_ready else TerrainArt.SOURCE, front)
		else:
			objects_front.erase_cell(cell)
	elif is_fog_edge(cell):
		var tile := view_tile(cell)
		TerrainArt.put_ground(ground, cell, TerrainArt.ground_tile(generator, cell, tile))
		_draw_blend(cell)
		fog.set_cell(cell, TerrainArt.FOG_SOURCE, TerrainArt.FOG_TILE)
		objects.erase_cell(cell)
		meadow.erase_cell(cell)
		objects_front.erase_cell(cell)
		grass.erase_cell(cell)
		crops.erase_cell(cell)
		_clear_desert_layers(cell)
	else:
		ground.erase_cell(cell)
		_clear_blend(cell)
		fog.erase_cell(cell)
		objects.erase_cell(cell)
		meadow.erase_cell(cell)
		objects_front.erase_cell(cell)
		grass.erase_cell(cell)
		crops.erase_cell(cell)
		_clear_desert_layers(cell)


## Draws the soft fringes of neighbouring higher-priority ground over a cell.
func _draw_blend(cell: Vector2i) -> void:
	if not blending or not draws:
		return
	var own := TerrainArt.ground_kind(generator, cell, view_tile(cell))
	var around: Array[int] = []
	if own != GroundBlend.NONE and not Dungeons.is_dungeon(cell) and not Upstairs.is_upstairs(cell):
		for d in GroundBlend.DIRS:
			var n := cell + d
			around.append(TerrainArt.ground_kind(generator, n, view_tile(n)))
	var list: Array = GroundBlend.fringes(own, around, cell) if around.size() == 8 else []
	# A trade road's setts end on a smooth curve (TerrainArt.road_field), drawn on RoadOver: no grass fringes on its cells,
	# and its edge cells (grass ground under the curve) take the grass's overlays like the grass beside them.
	var rf := TerrainArt.road_field(generator, cell) if around.size() == 8 else 0
	var trade := rf != 0 and tile_cached(cell) == WorldGenerator.Tile.ROAD
	if trade:
		list = list.filter(func(e: Array) -> bool: return int(e[0]) != GroundBlend.GRASS)
	# Overlay grounds (desert sand, meadow bloom, tall-grass meadow) as melted round blobs, over
	# this cell and spilling softly onto its neighbours.
	if (own not in [GroundBlend.NONE, GroundBlend.WATER, GroundBlend.COBBLE] or (trade and rf != TerrainArt.ROAD_FULL)) and around.size() == 8:
		var mine := TerrainArt.overlays(generator, cell, view_tile(cell))
		var near: Array = []
		for d in GroundBlend.DIRS:
			var n := cell + d
			near.append(TerrainArt.overlays(generator, n, view_tile(n)))
		for k in GroundBlend.OVERLAYS:
			var has: Array[bool] = []
			for o: Array in near:
				has.append(o.has(k))
			var mm := GroundBlend.blob_mask(mine.has(k), has)
			if mm != 0:
				list.append([k, mm])
	# The coastline goes on top of the rest.
	if around.size() == 8 and (own == GroundBlend.WATER or around.has(GroundBlend.WATER)):
		var coast := GroundBlend.shore(cell, own, around, generator.biome_at(cell) == WorldGenerator.Biome.SWAMP)
		if not coast.is_empty():
			list = list.slice(0, blends.size() - 1)
			list.append(coast)
	var before: Array = _blend_held.get(cell, [])
	var held: Array = []
	for i in blends.size():
		if i < list.size():
			var at := GroundBlend.tile_for(int(list[i][0]), int(list[i][1]))
			GroundBlend.hold(at)
			held.append([at, GroundBlend.key_of(int(list[i][0]), int(list[i][1]))])
			blends[i].set_cell(cell, at.x, Vector2i(at.y, at.z))
		else:
			blends[i].erase_cell(cell)
	var over := TerrainArt.road_over_mask(generator, cell) if rf != 0 else 0
	if over != 0:
		var pat := GroundBlend.tile_for(GroundBlend.PAVED, over)
		GroundBlend.hold(pat)
		held.append([pat, GroundBlend.key_of(GroundBlend.PAVED, over)])
		road_over.set_cell(cell, pat.x, Vector2i(pat.y, pat.z))
	else:
		road_over.erase_cell(cell)
	for h: Array in before:
		GroundBlend.release(h[0], h[1])
	if held.is_empty():
		_blend_held.erase(cell)
	else:
		_blend_held[cell] = held


func _clear_blend(cell: Vector2i) -> void:
	for h: Array in _blend_held.get(cell, []):
		GroundBlend.release(h[0], h[1])
	_blend_held.erase(cell)
	for layer in blends:
		layer.erase_cell(cell)
	road_over.erase_cell(cell)


## Takes a mined-out rock off the map: plain ground until it regrows (overworld rocks
## only; mineable dungeon walls stay, or the dungeon would open up).
func remove_rock(cell: Vector2i, now: float) -> void:
	if Dungeons.is_dungeon(cell) or tile_cached(cell) != WorldGenerator.Tile.ROCK:
		return
	resources.mark_removed(cell, now)
	generator.structures[cell] = WorldGenerator.Tile.GRASS
	_refresh_rect(Rect2i(cell, Vector2i.ONE))


## Puts back removed rocks whose time has come, unless someone is standing there.
func restore_rocks(now: float, keep_clear: Array[Vector2i] = []) -> void:
	resources.last_now = maxf(resources.last_now, now)
	for cell in resources.due_to_return(now):
		if keep_clear.has(cell):
			continue
		resources.forget(cell)
		if int(generator.structures.get(cell, -1)) == WorldGenerator.Tile.GRASS:
			generator.structures.erase(cell)
		_refresh_rect(Rect2i(cell, Vector2i.ONE))


# --- Mountains ---------------------------------------------------------------------------

## Draws the mountain surface for a chunk (see MountainMesh).
func _build_mountains(chunk: Vector2i) -> void:
	if not draws:
		return
	_free_mountains(chunk)
	var nodes := MountainMesh.build(self, chunk, mountain_material)
	for n in nodes:
		add_child(n)
	_mountain_nodes[chunk] = nodes


func _free_mountains(chunk: Vector2i) -> void:
	_mountain_queue.erase(chunk)
	for n: Node2D in _mountain_nodes.get(chunk, []):
		if is_instance_valid(n):
			n.queue_free()
	_mountain_nodes.erase(chunk)


## Two tileable noise layers for the mountain shader: R = grain (soft blotches), G =
## cracks (cellular edges: dark where cells meet).
static func _rock_detail_texture() -> Texture2D:
	var soft := FastNoiseLite.new()
	soft.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	soft.frequency = 0.03
	soft.fractal_octaves = 4
	var cells := FastNoiseLite.new()
	cells.noise_type = FastNoiseLite.TYPE_CELLULAR
	cells.cellular_return_type = FastNoiseLite.RETURN_DISTANCE2_SUB
	cells.frequency = 0.035
	cells.cellular_jitter = 1.0
	var size := 256
	var a := soft.get_seamless_image(size, size)
	var b := cells.get_seamless_image(size, size)
	var img := Image.create(size, size, true, Image.FORMAT_RGBA8)
	for y in size:
		for x in size:
			img.set_pixel(x, y, Color(a.get_pixel(x, y).r, clampf(b.get_pixel(x, y).r * 2.2, 0.0, 1.0), 0.0, 1.0))
	img.generate_mipmaps()
	return ImageTexture.create_from_image(img)


## Builds waiting mountain surfaces, the ones nearest the hero first, one a frame.
func _process(_delta: float) -> void:
	var tw := Time.get_ticks_usec()
	if draws:
		Building.flush_late()
		GroundBlend.flush()
	if _oasis_mask_dirty and _oasis_mask_tex != null:
		_oasis_mask_dirty = false
		_oasis_mask_tex.update(_oasis_mask_img)
	if draws and not _blend_warm:
		_blend_warm = GroundBlend.prewarm_step()  # (one ground kind's pixels a frame, not all at the first new fringe)
	tw = Prof.add("blend.flush", tw)
	_draw_some()
	tw = Prof.add("draw_some", tw)
	if not _load_queue.is_empty():
		var best := 0
		for i in range(1, _load_queue.size()):
			if Vector2(_load_queue[i] - focus_chunk).length_squared() < Vector2(_load_queue[best] - focus_chunk).length_squared():
				best = i
		var next: Vector2i = _load_queue[best]
		_load_queue.remove_at(best)
		if not _loaded.has(next):
			_load_chunk(next)
		tw = Prof.add("load_far", tw)
	if not _unload_queue.is_empty():
		for i in mini(3, _unload_queue.size()):
			var gone_chunk: Vector2i = _unload_queue.pop_front()
			if _loaded.has(gone_chunk):
				_unload_chunk(gone_chunk)
		tw = Prof.add("unload", tw)
	if water_view != null and not catching_up:
		water_view.step(focus_chunk)
	_step_dunes()
	_poll_mountain_jobs()
	if _mountain_queue.is_empty() or catching_up:
		return
	var focus := focus_chunk
	var best := 0
	for i in _mountain_queue.size():
		if Vector2(_mountain_queue[i] - focus).length() < Vector2(_mountain_queue[best] - focus).length():
			best = i
	var chunk: Vector2i = _mountain_queue[best]
	_mountain_queue.remove_at(best)
	if _loaded.has(chunk):
		if DisplayServer.get_name() == "headless":
			_build_mountains(chunk)
		else:
			_start_mountains(chunk)
		Prof.add("mountains", tw)


var _mountain_jobs: Dictionary = {}  # chunk -> {task, strips}: surfaces being computed on a worker thread


## The mountain surface of a chunk: the mask is read here, the strips are computed on a worker thread
## (tens of milliseconds), the nodes made in _poll_mountain_jobs. At most two at a time.
func _start_mountains(chunk: Vector2i) -> void:
	if _mountain_jobs.has(chunk) or not draws:
		return
	if _mountain_jobs.size() >= 2:
		_mountain_queue.append(chunk)  # (its turn comes again)
		return
	var mask := MountainMesh.mask_for(self, chunk)
	if mask.is_empty():
		_free_mountains(chunk)
		_mountain_nodes[chunk] = []
		return
	var job := {"strips": []}
	var m := generator.mountains
	var cs := chunk_size
	job["task"] = ThreadJobs.start(func() -> void: job["strips"] = MountainMesh.compute(m, chunk, cs, mask), "mountains")
	_mountain_jobs[chunk] = job


func _poll_mountain_jobs() -> void:
	for chunk: Vector2i in _mountain_jobs.keys():
		var job: Dictionary = _mountain_jobs[chunk]
		if not ThreadJobs.is_done(int(job["task"])):
			continue
		ThreadJobs.wait(int(job["task"]))
		_mountain_jobs.erase(chunk)
		if not _loaded.has(chunk):
			continue
		_free_mountains(chunk)
		var nodes := MountainMesh.nodes_from(job["strips"], mountain_material)
		for n in nodes:
			add_child(n)
		_mountain_nodes[chunk] = nodes
		return  # (one a frame)


var _upstairs_done: Dictionary = {}  # "rect|floor" -> true once furnished
var upstairs_views: Array[InteriorView] = []  # upper floors laid out by InteriorLayout (B4), made so far


## Furniture and stairs of the upper floor `cell` is on (made the first time someone goes up).
func ensure_upstairs(cell: Vector2i) -> void:
	var at := Upstairs.locate(cell)
	var b := generator.upstairs.building_at(at["world"])
	if b.is_empty():
		return
	var key := "%s|%d" % [b["rect"], int(at["floor"])]
	if _upstairs_done.has(key):
		return
	_upstairs_done[key] = true
	if not draws:
		if Upstairs.from_layout(b, int(at["floor"])):
			generator.interiors.activate(b)
		_give_3d("upper_floor", cell, {"building": b, "floor": int(at["floor"])})
		return
	if b.has("design"):
		CutWalls.add_for(self, self, b, int(at["floor"]))
	if Upstairs.from_layout(b, int(at["floor"])):
		# A settlement building's upper floor (B4): its layout's furniture, room walls and stairwell.
		var e := generator.interiors.activate(b)
		if not e.is_empty():
			var view := InteriorView.new()
			view.setup_floor(self, b, e, int(at["floor"]))
			add_child(view)
			upstairs_views.append(view)
		return
	for pr: Dictionary in Upstairs.props_for(b, int(at["floor"])):
		var prop := PropArt.new()
		prop.setup(self, pr["cell"], pr["kind"])
		add_child(prop)


var _waystones_drawn: Dictionary = {}


## The stones and portal of every waystone near `cell` (made once each).
func ensure_waystones(cell: Vector2i) -> void:
	if Dungeons.is_dungeon(cell) or Upstairs.is_upstairs(cell):
		return
	for w: Dictionary in generator.waystones.near(cell, 90.0):
		if _waystones_drawn.has(w["id"]):
			continue
		_waystones_drawn[w["id"]] = true
		if not draws:
			for pr: Dictionary in w["props"]:
				_give_3d("prop", pr["cell"], pr)
			continue
		for pr: Dictionary in w["props"]:
			var prop := PropArt.new()
			prop.setup(self, pr["cell"], pr["kind"])
			add_child(prop)


func _draw_some(budget_usec := DRAW_BUDGET_USEC) -> void:
	if _draw_queue.is_empty() or catching_up:
		return
	var t0 := Time.get_ticks_usec()
	while not _draw_queue.is_empty() and Time.get_ticks_usec() - t0 < budget_usec:
		var best: Vector2i = _draw_queue.keys()[0]
		for c: Vector2i in _draw_queue:
			if Vector2(c - focus_chunk).length_squared() < Vector2(best - focus_chunk).length_squared():
				best = c
		var i: int = _draw_queue[best]
		var origin := best * chunk_size
		if i == 0 and (_loaded.get(best, PackedByteArray()) as PackedByteArray).is_empty():
			_loaded[best] = _chunk_tiles(best)
		if not draws:  # (the tiles are cached: that was all)
			_draw_queue.erase(best)
			continue
		var n := chunk_size * chunk_size
		while i < n and Time.get_ticks_usec() - t0 < budget_usec:
			_draw_cell(origin + Vector2i(i % chunk_size, i / chunk_size))
			i += 1
		if i >= n:
			_draw_queue.erase(best)
		else:
			_draw_queue[best] = i


func _chunk_tiles(chunk: Vector2i) -> PackedByteArray:
	if int(_ahead_rows.get(chunk, 0)) == chunk_size:  # (read ahead for a jump: warm_chunk_data)
		var ready: PackedByteArray = _ahead[chunk]
		_ahead.erase(chunk)
		_ahead_rows.erase(chunk)
		return ready
	var origin := chunk * chunk_size
	var tiles := PackedByteArray()
	tiles.resize(chunk_size * chunk_size)
	for y in chunk_size:
		for x in chunk_size:
			tiles[y * chunk_size + x] = generator.tile_at(origin + Vector2i(x, y))
	return tiles


# --- Height levels ---------------------------------------------------------------------------

## Draws a cell that has a height or a connector (and tidies one that no longer has): its
## ground, grass and objects in the raised layers for its level, and a HeightArt node for its
## cliff faces or slope. Returns true if the cell was handled here (false: draw it flat).
func _draw_raised(cell: Vector2i) -> bool:
	if not draws:
		return true
	var r := generator.relief_at(cell)
	if r == 0:
		_clear_raised(cell)
		return false
	if not is_shown(cell) and not is_fog_edge(cell):
		_clear_raised(cell)
		ground.erase_cell(cell)
		_clear_blend(cell)
		fog.erase_cell(cell)
		objects.erase_cell(cell)
		meadow.erase_cell(cell)
		objects_front.erase_cell(cell)
		grass.erase_cell(cell)
		crops.erase_cell(cell)
		_clear_desert_layers(cell)
		return true
	var level := r & 3
	var connector := Heights.kind_of(r) != Heights.Connector.NONE
	var tile := view_tile(cell)
	# Flat ground underneath as a backstop (covered by the raised top and faces); nothing else
	# at level 0.
	TerrainArt.put_ground(ground, cell, TerrainArt.ground_tile(generator, cell, tile))
	_clear_blend(cell)
	fog.erase_cell(cell)
	objects.erase_cell(cell)
	meadow.erase_cell(cell)
	objects_front.erase_cell(cell)
	grass.erase_cell(cell)
	crops.erase_cell(cell)
	_clear_desert_layers(cell)
	for l in range(1, raised_objects.size()):
		if l != level or connector:
			raised_objects[l].erase_cell(cell)
			raised_meadow[l].erase_cell(cell)
			raised_front[l].erase_cell(cell)
	if level >= 1 and not connector:
		var obj := TerrainArt.object_tile(generator, cell, tile)
		var obj_src := TerrainArt.object_source(generator, cell, tile)
		raised_meadow[level].erase_cell(cell)
		raised_front[level].erase_cell(cell)
		if TerrainArt.reed_ready and generator.biome_at(cell) == WorldGenerator.Biome.SWAMP and (tile == WorldGenerator.Tile.TALL_GRASS or TerrainArt.reed_tile(generator, cell) != TerrainArt.NONE):
			raised_objects[level].erase_cell(cell)
			var reed := TerrainArt.reed_tile(generator, cell)
			if reed != TerrainArt.NONE:
				raised_meadow[level].set_cell(cell, TerrainArt.REED_SOURCE, reed)
				raised_front[level].set_cell(cell, TerrainArt.REED_SOURCE, reed + Vector2i(1, 0))
		elif obj != TerrainArt.NONE and tile == WorldGenerator.Tile.TALL_GRASS and obj_src == TerrainArt.SOURCE:
			# (its coords are the tall grass sheet's, not terrain.png's)
			var tall_src := TerrainArt.TALL_SOURCE if TerrainArt.tall_ready else TerrainArt.SOURCE
			raised_objects[level].erase_cell(cell)
			raised_meadow[level].set_cell(cell, tall_src, obj, TerrainArt.object_alt(generator, cell, tile))
			var front := TerrainArt.front_tile(generator, cell, tile)
			if front != TerrainArt.NONE:
				raised_front[level].set_cell(cell, tall_src, front)
		elif obj_src == TerrainArt.EXTRA_SOURCE:
			raised_objects[level].set_cell(cell, TerrainArt.EXTRA_SOURCE, TerrainArt.extra_object(generator, cell))
		elif obj != TerrainArt.NONE and (obj_src == TerrainArt.DESERT_FLORA_SOURCE or obj_src == TerrainArt.DESERT_RUIN_SOURCE or obj_src == TerrainArt.SWAMP_SOURCE or obj_src == TerrainArt.BEACH_PROPS_SOURCE):
			raised_objects[level].set_cell(cell, obj_src, obj)
		elif obj != TerrainArt.NONE:
			raised_objects[level].set_cell(cell, TerrainArt.SOURCE, obj, TerrainArt.object_alt(generator, cell, tile))
		else:
			raised_objects[level].erase_cell(cell)
	var art: HeightArt = _height_art.get(cell)
	if HeightArt.needed(generator, cell):
		if art == null:
			art = HeightArt.new()
			add_child(art)
			_height_art[cell] = art
		art.setup(self, cell)
	elif art != null:
		art.queue_free()
		_height_art.erase(cell)
	return true


func _clear_raised(cell: Vector2i) -> void:
	for l in range(1, raised_objects.size()):
		raised_objects[l].erase_cell(cell)
		raised_meadow[l].erase_cell(cell)
		raised_front[l].erase_cell(cell)
	var art: HeightArt = _height_art.get(cell)
	if art != null:
		art.queue_free()
		_height_art.erase(cell)


# --- Desert dunes & oasis helpers ------------------------------------------------------------

func _want_smooth_dunes() -> bool:
	return draws and generator != null and generator.desert_dunes != null and generator._scale >= 3


func _clear_desert_layers(cell: Vector2i) -> void:
	oasis_reeds_back.erase_cell(cell)
	oasis_reeds_front.erase_cell(cell)
	oasis_ferns.erase_cell(cell)
	oasis_grass.erase_cell(cell)
	_clear_lifted_prop(cell)


func _clear_lifted_prop(cell: Vector2i) -> void:
	var n: Node2D = _lifted_props.get(cell)
	if n != null and is_instance_valid(n):
		n.queue_free()
	_lifted_props.erase(cell)


## Draws an atlas object lifted continuously by `lift_px` on a smooth desert dune while
## preserving level-0 Y-sorting at map_to_local(cell) (matching Walker & DuneMeshView).
func _draw_lifted_prop(cell: Vector2i, source_id: int, coords: Vector2i, lift_px: float, mat: Material) -> void:
	_clear_lifted_prop(cell)
	var td := HeightArt.tile_draw(tile_set, source_id, coords)
	if td.is_empty():
		return
	var holder := Node2D.new()
	holder.position = map_to_local(cell)
	var sp := Sprite2D.new()
	sp.texture = td[0] as Texture2D
	sp.region_enabled = true
	sp.region_rect = td[1] as Rect2
	sp.centered = false
	var ls := TerrainArt.layer_scale()
	sp.scale = Vector2.ONE * ls
	sp.position = (td[2] as Vector2) * ls + Vector2(0.0, -lift_px)
	sp.material = mat
	holder.add_child(sp)
	add_child(holder)
	_lifted_props[cell] = holder


var _dune_jobs: Dictionary = {}  # chunk -> {task, strips}


func _free_dunes(chunk: Vector2i) -> void:
	_dune_queue.erase(chunk)
	if _dune_jobs.has(chunk):
		ThreadJobs.wait(int(_dune_jobs[chunk]["task"]))
		_dune_jobs.erase(chunk)
	for n: Node2D in _dune_nodes.get(chunk, []):
		if is_instance_valid(n):
			n.queue_free()
	_dune_nodes.erase(chunk)


func _set_oasis_mask(cell: Vector2i, moisture: float) -> void:
	if _oasis_mask_img == null:
		return
	var tx := posmod(cell.x, WaterView.COAST_N)
	var ty := posmod(cell.y, WaterView.COAST_N)
	var v := clampf(moisture, 0.0, 1.0)
	var prev := _oasis_mask_img.get_pixel(tx, ty).r
	if absf(prev - v) > 0.004:
		_oasis_mask_img.set_pixel(tx, ty, Color(v, 0.0, 0.0, 1.0))
		_oasis_mask_dirty = true


func _attach_dune_nodes(nodes: Array[Node2D]) -> void:
	for n in nodes:
		if n.get_meta("is_basin", false) and dune_basins != null:
			dune_basins.add_child(n)
		elif n.get_meta("is_low", false) and dune_low != null:
			dune_low.add_child(n)
		else:
			add_child(n)


func _step_dunes() -> void:
	if catching_up or not draws:
		return
	for chunk: Vector2i in _dune_jobs.keys():
		var job: Dictionary = _dune_jobs[chunk]
		if not ThreadJobs.is_done(int(job["task"])):
			continue
		ThreadJobs.wait(int(job["task"]))
		_dune_jobs.erase(chunk)
		if not _loaded.has(chunk) or not _want_smooth_dunes():
			continue
		_free_dunes(chunk)
		var nodes := DuneMeshView.nodes_from(job["strips"], DuneMeshView.material())
		_attach_dune_nodes(nodes)
		_dune_nodes[chunk] = nodes
		return
	if _dune_queue.is_empty() or not _want_smooth_dunes():
		return
	# Drain up to 2 chunks per frame (focus-ring chunks build cleanly with zero seam gaps).
	var launched := 0
	while not _dune_queue.is_empty() and launched < 2:
		var focus := focus_chunk
		var best := 0
		for i in _dune_queue.size():
			if Vector2(_dune_queue[i] - focus).length_squared() < Vector2(_dune_queue[best] - focus).length_squared():
				best = i
		var chunk: Vector2i = _dune_queue[best]
		_dune_queue.remove_at(best)
		if not _loaded.has(chunk):
			continue
		if DisplayServer.get_name() == "headless":
			_free_dunes(chunk)
			var nodes := DuneMeshView.build(self, chunk)
			_attach_dune_nodes(nodes)
			_dune_nodes[chunk] = nodes
			launched += 1
			continue
		if _dune_jobs.size() >= 3:
			_dune_queue.append(chunk)
			break
		var snap := DuneMeshView.capture_snapshot(self, chunk)
		if snap.is_empty():
			_free_dunes(chunk)
			_dune_nodes[chunk] = []
			continue
		# Immediate focus chunks (distance <= 1) build synchronously so the initial view has zero seams/pop-in.
		if absi(chunk.x - focus.x) <= 1 and absi(chunk.y - focus.y) <= 1:
			_free_dunes(chunk)
			var strips := DuneMeshView.compute_from_snapshot(snap)
			var nodes := DuneMeshView.nodes_from(strips, DuneMeshView.material())
			_attach_dune_nodes(nodes)
			_dune_nodes[chunk] = nodes
			launched += 1
			continue
		var job := {"strips": []}
		job["task"] = ThreadJobs.start(func() -> void: job["strips"] = DuneMeshView.compute_from_snapshot(snap), "dunes")
		_dune_jobs[chunk] = job
		launched += 1


## Re-reads the generator's tiles for `rect` into the loaded-chunk cache and redraws the cells that
## changed (an interior laid out after its chunk loaded: roadmap 14.4).
func refresh_cells(rect: Rect2i, force: bool = false) -> void:
	for y in range(rect.position.y, rect.end.y):
		for x in range(rect.position.x, rect.end.x):
			var c := Vector2i(x, y)
			var ch := cell_to_chunk(c)
			var tiles: PackedByteArray = _loaded.get(ch, PackedByteArray())
			if tiles.is_empty():
				continue
			var i := posmod(c.y, chunk_size) * chunk_size + posmod(c.x, chunk_size)
			var t := generator.tile_at(c)
			if tiles[i] != t or force:  # (force: the look changed, not the tile: the hero's short lawn)
				tiles[i] = t
				_loaded[ch] = tiles  # (a packed array is a value: store it back)
				_draw_cell(c)


## Redraws every loaded cell (after the height provider or dune mode changes).
func redraw_loaded() -> void:
	if not draws:
		return
	for chunk: Vector2i in _dune_nodes.keys():
		_free_dunes(chunk)
	_dune_queue.clear()
	for chunk: Vector2i in _loaded.keys():
		if _want_smooth_dunes():
			_dune_queue.append(chunk)
		if (_loaded[chunk] as PackedByteArray).is_empty():
			continue  # (not cached yet: drawn when its turn comes)
		var origin := chunk * chunk_size
		for y in chunk_size:
			for x in chunk_size:
				_draw_cell(origin + Vector2i(x, y))
