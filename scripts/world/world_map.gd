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

const NEIGHBOURS: Array[Vector2i] = [
	Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1),
	Vector2i(1, 1), Vector2i(-1, -1), Vector2i(1, -1), Vector2i(-1, 1),
]

var generator: WorldGenerator
var exploration: Exploration
var resources: ResourceNodes  # how much is left in each rock and tree
var chunk_size := 16
var load_radius_chunks := 3
var ground: TileMapLayer
var fog: TileMapLayer
var blends: Array[TileMapLayer] = []
var _blend_held: Dictionary = {}  # cell -> [[place, key], ...] of the fringes it shows
## Draw the soft edges between grounds? (Off in tests that only play: it is most of their time.)
static var blending := true
var objects: TileMapLayer
var objects_front: TileMapLayer  # the front halves of tall grass, drawn over whoever stands in it
var grass: TileMapLayer  # the voxel grass carpet over grassy ground (under everything that stands)
## Objects on raised ground per height level 1-3 (index 0 unused): see the header.
var raised_objects: Array[TileMapLayer] = []
var _height_art: Dictionary = {}  # cell -> HeightArt (cliff faces, ramps, stairs)
var tile_set: TileSet
## Draw all loaded terrain, not only explored cells (no black or fog around the hero).
## Exploring still reveals the Map tab and the minimap.
var reveal_all := true

var _loaded: Dictionary = {}  # Vector2i chunk -> PackedByteArray of tile types
## Shared by trees, rocks, buildings and props: the circle of transparency around the hero.
var meadow: TileMapLayer
static var see_through: ShaderMaterial
## The mountain surface: the same circle of transparency, plus rock detail.
static var mountain_material: ShaderMaterial


func setup(gen: WorldGenerator, cfg: Dictionary, explored: Exploration = null) -> void:
	generator = gen
	chunk_size = int(cfg.get("chunk_size", 16))
	load_radius_chunks = int(cfg.get("load_radius_chunks", 3))
	exploration = explored if explored != null else Exploration.new(chunk_size)
	resources = ResourceNodes.new(gen)
	tile_set = TerrainArt.build_tile_set()
	y_sort_enabled = true

	GroundBlend.reset(tile_set)
	ground = _layer("Ground", -2, false)
	# Soft edges between kinds of ground, drawn just above it (same z, later in the tree).
	blends = [_layer("BlendA", -2, false), _layer("BlendB", -2, false), _layer("BlendC", -2, false), _layer("BlendD", -2, false)]
	grass = _layer("Grass", -1, false)
	fog = _layer("Fog", -1, false)
	objects = _layer("Objects", 0, true)
	objects_front = _layer("ObjectsFront", 0, true)
	meadow = _layer("Meadow", 0, true)  # tall meadow grass: like objects, but never see-through
	var px := Heights.level_px()
	raised_objects = [null]
	for level in range(1, Heights.MAX_LEVEL + 1):
		var lift := roundi(level * px)
		raised_objects.append(_raised_layer("RaisedObjects%d" % level, lift, lift))
	if see_through == null:
		see_through = ShaderMaterial.new()
		see_through.shader = load("res://shaders/see_through.gdshader")
	objects.material = see_through
	for level in range(1, raised_objects.size()):
		raised_objects[level].material = see_through
	if mountain_material == null:
		mountain_material = ShaderMaterial.new()
		mountain_material.shader = load("res://shaders/mountain.gdshader")
		mountain_material.set_shader_parameter("detail", _rock_detail_texture())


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
## Far chunks are drawn a few cells a frame instead of all at once (when defer_draws is on), so
## loading the game or walking into new land never stalls a frame for long.
var defer_draws := false
var _draw_queue: Dictionary = {}  # chunk -> next cell index to draw
const DRAW_BUDGET_USEC := 6000
var _mountain_queue: Array[Vector2i] = []  # chunks waiting for their mountain surface
var focus_chunk := Vector2i.ZERO  # the chunk the hero is in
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
		if not _mountain_nodes.has(chunk) and not _mountain_queue.has(chunk):
			_mountain_queue.append(chunk)
	for chunk: Vector2i in kept:
		if not _loaded.has(chunk):
			continue
		var origin := chunk * chunk_size
		for y in chunk_size:
			for x in chunk_size:
				_draw_cell(origin + Vector2i(x, y))


func on_hero_moved(cell: Vector2i, reveal_radius: int) -> void:
	update_around(cell)
	reveal(cell, reveal_radius)
	ensure_waystones(cell)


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
	NavGrid.of(generator).invalidate(rect)  # (cached path data, roadmap 14.5)
	for y in range(rect.position.y, rect.end.y):
		for x in range(rect.position.x, rect.end.x):
			var cell := Vector2i(x, y)
			var chunk := cell_to_chunk(cell)
			if _loaded.has(chunk):
				var tiles: PackedByteArray = _loaded[chunk]
				tiles[posmod(cell.y, chunk_size) * chunk_size + posmod(cell.x, chunk_size)] = generator.tile_at(cell)
				_loaded[chunk] = tiles
			_draw_cell(cell)
	cells_changed.emit(rect)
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
	if reveal_all:
		return  # already drawn
	for cell in fresh:
		_draw_cell(cell)
		for d in NEIGHBOURS:
			var n := cell + d
			if not exploration.is_explored(n):
				_draw_cell(n)


## Loads chunks within the load radius of `cell` and unloads ones beyond it.
func update_around(cell: Vector2i) -> void:
	var center := cell_to_chunk(cell)
	focus_chunk = center
	var r := load_radius_chunks
	for cy in range(center.y - r, center.y + r + 1):
		for cx in range(center.x - r, center.x + r + 1):
			var chunk := Vector2i(cx, cy)
			if not _loaded.has(chunk):
				_load_chunk(chunk)

	var keep := r + 1  # one chunk of slack so walking back and forth doesn't thrash
	for chunk: Vector2i in _loaded.keys():
		if absi(chunk.x - center.x) > keep or absi(chunk.y - center.y) > keep:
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


## Tile type at a cell, from the loaded-chunk cache when possible (much cheaper than
## running the generator's noise again).
func tile_cached(cell: Vector2i) -> int:
	var tiles: PackedByteArray = _loaded.get(cell_to_chunk(cell), PackedByteArray())
	if tiles.is_empty():
		return generator.tile_at(cell)
	return tiles[posmod(cell.y, chunk_size) * chunk_size + posmod(cell.x, chunk_size)]


func is_walkable(cell: Vector2i) -> bool:
	return not WorldGenerator.BLOCKING.has(tile_cached(cell))


func _load_chunk(chunk: Vector2i) -> void:
	if catching_up:
		_loaded[chunk] = PackedByteArray()  # tile_cached falls back to the generator
		_undrawn[chunk] = true
		chunk_loaded.emit(chunk)
		return
	var origin := chunk * chunk_size
	if defer_draws and (absi(chunk.x - focus_chunk.x) > 1 or absi(chunk.y - focus_chunk.y) > 1):
		_loaded[chunk] = PackedByteArray()  # (tile_cached falls back to the generator meanwhile)
		chunk_loaded.emit(chunk)
		_mountain_queue.append(chunk)
		_draw_queue[chunk] = 0  # cached and drawn a little each frame (see _process), nearest first
		return
	_loaded[chunk] = _chunk_tiles(chunk)
	chunk_loaded.emit(chunk)
	_mountain_queue.append(chunk)  # (built a chunk per frame, so loading never stalls)
	for y in chunk_size:
		for x in chunk_size:
			_draw_cell(origin + Vector2i(x, y))


func _unload_chunk(chunk: Vector2i) -> void:
	_free_mountains(chunk)
	_draw_queue.erase(chunk)
	if _undrawn.has(chunk):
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
			if not _height_art.is_empty() or generator.height_provider != null:
				_clear_raised(cell)
	_loaded.erase(chunk)
	chunk_unloaded.emit(chunk)


## Draws one cell according to its exploration state:
## explored -> ground + object; fog edge -> ground + fog; hidden -> nothing.
func _draw_cell(cell: Vector2i) -> void:
	if catching_up:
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
		return
	if is_shown(cell):
		var tile := tile_cached(cell)
		ground.set_cell(cell, TerrainArt.SOURCE, TerrainArt.ground_tile(generator, cell, tile))
		_draw_blend(cell)
		fog.erase_cell(cell)
		var obj := TerrainArt.object_tile(generator, cell, tile)
		if TerrainArt.object_source(generator, cell, tile) == TerrainArt.EXTRA_SOURCE:
			objects.set_cell(cell, TerrainArt.EXTRA_SOURCE, TerrainArt.extra_object(generator, cell))  # cacti, bones, wildflowers
		elif obj != TerrainArt.NONE and tile == WorldGenerator.Tile.TALL_GRASS:
			meadow.set_cell(cell, TerrainArt.SOURCE, obj, TerrainArt.object_alt(generator, cell, tile))  # (no see-through circle on grass)
			objects.erase_cell(cell)
		elif obj != TerrainArt.NONE:
			objects.set_cell(cell, TerrainArt.SOURCE, obj, TerrainArt.object_alt(generator, cell, tile))
			meadow.erase_cell(cell)
		else:
			objects.erase_cell(cell)
			meadow.erase_cell(cell)
			objects_front.erase_cell(cell)
			grass.erase_cell(cell)
		var carpet := TerrainArt.grass_tile(generator, cell, tile)
		if carpet != TerrainArt.NONE:
			grass.set_cell(cell, TerrainArt.GRASS_SOURCE, carpet)
		else:
			grass.erase_cell(cell)
		var front := TerrainArt.front_tile(generator, cell, tile)
		if front != TerrainArt.NONE:
			objects_front.set_cell(cell, TerrainArt.SOURCE, front)
		else:
			objects_front.erase_cell(cell)
	elif is_fog_edge(cell):
		var tile := tile_cached(cell)
		ground.set_cell(cell, TerrainArt.SOURCE, TerrainArt.ground_tile(generator, cell, tile))
		_draw_blend(cell)
		fog.set_cell(cell, TerrainArt.FOG_SOURCE, TerrainArt.FOG_TILE)
		objects.erase_cell(cell)
		meadow.erase_cell(cell)
		objects_front.erase_cell(cell)
		grass.erase_cell(cell)
	else:
		ground.erase_cell(cell)
		_clear_blend(cell)
		fog.erase_cell(cell)
		objects.erase_cell(cell)
		meadow.erase_cell(cell)
		objects_front.erase_cell(cell)
		grass.erase_cell(cell)


## Draws the soft fringes of neighbouring higher-priority ground over a cell.
func _draw_blend(cell: Vector2i) -> void:
	if not blending:
		return
	var own := TerrainArt.ground_kind(generator, cell, tile_cached(cell))
	var around: Array[int] = []
	if own != GroundBlend.NONE and not Dungeons.is_dungeon(cell) and not Upstairs.is_upstairs(cell):
		for d in GroundBlend.DIRS:
			var n := cell + d
			around.append(TerrainArt.ground_kind(generator, n, tile_cached(n)))
	var list: Array = GroundBlend.fringes(own, around, cell) if around.size() == 8 else []
	# Overlay grounds (desert sand, meadow bloom, tall-grass meadow) as melted round blobs, over
	# this cell and spilling softly onto its neighbours.
	if own not in [GroundBlend.NONE, GroundBlend.WATER, GroundBlend.COBBLE] and around.size() == 8:
		var mine := TerrainArt.overlays(generator, cell, tile_cached(cell))
		var near: Array = []
		for d in GroundBlend.DIRS:
			var n := cell + d
			near.append(TerrainArt.overlays(generator, n, tile_cached(n)))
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
	Building.flush_late()
	GroundBlend.flush()
	if not _blend_warm:
		_blend_warm = GroundBlend.prewarm_step()  # (one ground kind's pixels a frame, not all at the first new fringe)
	tw = Prof.add("blend.flush", tw)
	_draw_some()
	tw = Prof.add("draw_some", tw)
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
		_build_mountains(chunk)
		Prof.add("mountains", tw)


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
		for pr: Dictionary in w["props"]:
			var prop := PropArt.new()
			prop.setup(self, pr["cell"], pr["kind"])
			add_child(prop)


func _draw_some() -> void:
	if _draw_queue.is_empty() or catching_up:
		return
	var t0 := Time.get_ticks_usec()
	while not _draw_queue.is_empty() and Time.get_ticks_usec() - t0 < DRAW_BUDGET_USEC:
		var best: Vector2i = _draw_queue.keys()[0]
		for c: Vector2i in _draw_queue:
			if Vector2(c - focus_chunk).length_squared() < Vector2(best - focus_chunk).length_squared():
				best = c
		var i: int = _draw_queue[best]
		var origin := best * chunk_size
		if i == 0 and (_loaded.get(best, PackedByteArray()) as PackedByteArray).is_empty():
			_loaded[best] = _chunk_tiles(best)
		var n := chunk_size * chunk_size
		while i < n and Time.get_ticks_usec() - t0 < DRAW_BUDGET_USEC:
			_draw_cell(origin + Vector2i(i % chunk_size, i / chunk_size))
			i += 1
		if i >= n:
			_draw_queue.erase(best)
		else:
			_draw_queue[best] = i


func _chunk_tiles(chunk: Vector2i) -> PackedByteArray:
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
		return true
	var level := r & 3
	var connector := Heights.kind_of(r) != Heights.Connector.NONE
	var tile := tile_cached(cell)
	# Flat ground underneath as a backstop (covered by the raised top and faces); nothing else
	# at level 0.
	ground.set_cell(cell, TerrainArt.SOURCE, TerrainArt.ground_tile(generator, cell, tile))
	_clear_blend(cell)
	fog.erase_cell(cell)
	objects.erase_cell(cell)
	meadow.erase_cell(cell)
	objects_front.erase_cell(cell)
	grass.erase_cell(cell)
	for l in range(1, raised_objects.size()):
		if l != level or connector:
			raised_objects[l].erase_cell(cell)
	if level >= 1 and not connector:
		var obj := TerrainArt.object_tile(generator, cell, tile)
		if TerrainArt.object_source(generator, cell, tile) == TerrainArt.EXTRA_SOURCE:
			raised_objects[level].set_cell(cell, TerrainArt.EXTRA_SOURCE, TerrainArt.extra_object(generator, cell))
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
	var art: HeightArt = _height_art.get(cell)
	if art != null:
		art.queue_free()
		_height_art.erase(cell)


## Re-reads the generator's tiles for `rect` into the loaded-chunk cache and redraws the cells that
## changed (an interior laid out after its chunk loaded: roadmap 14.4).
func refresh_cells(rect: Rect2i) -> void:
	for y in range(rect.position.y, rect.end.y):
		for x in range(rect.position.x, rect.end.x):
			var c := Vector2i(x, y)
			var ch := cell_to_chunk(c)
			var tiles: PackedByteArray = _loaded.get(ch, PackedByteArray())
			if tiles.is_empty():
				continue
			var i := posmod(c.y, chunk_size) * chunk_size + posmod(c.x, chunk_size)
			var t := generator.tile_at(c)
			if tiles[i] != t:
				tiles[i] = t
				_loaded[ch] = tiles  # (a packed array is a value: store it back)
				_draw_cell(c)


## Redraws every loaded cell (after the height provider changes).
func redraw_loaded() -> void:
	for chunk: Vector2i in _loaded.keys():
		if (_loaded[chunk] as PackedByteArray).is_empty():
			continue  # (not cached yet: drawn when its turn comes)
		var origin := chunk * chunk_size
		for y in chunk_size:
			for x in chunk_size:
				_draw_cell(origin + Vector2i(x, y))
