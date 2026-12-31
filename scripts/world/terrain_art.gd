class_name TerrainArt
extends RefCounted
## Builds the isometric TileSet from Yar's "Isometric 64x64 Outside Tileset" (CC-BY 3.0,
## see CREDITS.md) and decides which tile/object to draw for each world cell, by biome.
##
## The sheet is a grid of 64x64 cells. Ground tiles are 64x32 diamonds sitting in the
## bottom half of a cell. Tall things (trees) span several cells and are bottom-aligned,
## so their base diamond is the bottom 32px of their region.
##
## Source 0 holds the sheet; source 1 holds a generated fog diamond for the explored edge.

const SHEET := "res://assets/third_party/yar_outside/iso-64x64-outside.png"
## Our own pre-rendered sheet (tools/blender/render_terrain.py). Same cell layout for
## ground, rocks and details; trees sit in roomier slots (RENDERED_TREES). Used when present.
const RENDERED_SHEET := "res://assets/rendered/terrain.png"
const RENDERED_TREES := {
	Vector2i(0, 13): [Vector2i(14, 0), Vector2i(2, 4)], Vector2i(2, 14): [Vector2i(16, 0), Vector2i(2, 3)],
	Vector2i(1, 13): [Vector2i(18, 0), Vector2i(2, 4)], Vector2i(3, 14): [Vector2i(10, 4), Vector2i(2, 3)],
	Vector2i(7, 13): [Vector2i(12, 4), Vector2i(4, 4)], Vector2i(4, 14): [Vector2i(16, 4), Vector2i(4, 3)],
}
static var use_rendered := true  # set false to compare with the old art
static var _rendered := false  # true once the tile set was built from RENDERED_SHEET
const SOURCE := 0
const FOG_SOURCE := 1
## Phone GPUs guarantee 4096 px, so rows 32 and on of the terrain atlas (the paving masks) live in their own sheet, terrain_2.png,
## atlas source SOURCE_B. Everything that addresses ground tiles keeps the old (column, row) of the 20 x 39 grid and goes through
## sheet_source(at) / sheet_cell(at), which give the source and the cell in it.
const SHEET_B := "res://assets/rendered/terrain_2.png"
const SOURCE_B := 7
const SPLIT_ROW := 32
## The cave and mine floor (tools/blender/mine_walls.py): its own small sheet, atlas source MINE_SOURCE, addressed as rows from
## MINE_ROW (3 x 3 dirt variants on a torus at columns 0-2, rows 0-2; the black tile under the rock at column 3, row 0).
const MINE_SHEET := "res://assets/rendered/mine/mine_floor.png"
const MINE_SOURCE := 8
const MINE_ROW := 200
const MINE_FLOOR: Array[Vector2i] = [Vector2i(0, 200), Vector2i(1, 200), Vector2i(2, 200), Vector2i(0, 201), Vector2i(1, 201), Vector2i(2, 201), Vector2i(0, 202), Vector2i(1, 202), Vector2i(2, 202)]
const MINE_BLACK := Vector2i(3, 200)
static var mine_ready := false


## The atlas source of terrain cell `at` (SOURCE, or SOURCE_B for rows from SPLIT_ROW).
static func sheet_source(at: Vector2i) -> int:
	if at.y >= MINE_ROW:
		return MINE_SOURCE
	return SOURCE_B if at.y >= SPLIT_ROW else SOURCE


## The cell of `at` inside the sheet of its source.
static func sheet_cell(at: Vector2i) -> Vector2i:
	if at.y >= MINE_ROW:
		return Vector2i(at.x, at.y - MINE_ROW)
	return Vector2i(at.x, at.y - SPLIT_ROW) if at.y >= SPLIT_ROW else at


## The sheet (res:// path) holding terrain cell `at`.
static func sheet_path(at: Vector2i) -> String:
	if at.y >= MINE_ROW:
		return MINE_SHEET
	return SHEET_B if at.y >= SPLIT_ROW else RENDERED_SHEET


## Puts the ground tile `at` (a ground_tile result) on a ground layer's cell.
static func put_ground(layer: TileMapLayer, cell: Vector2i, at: Vector2i) -> void:
	layer.set_cell(cell, sheet_source(at), sheet_cell(at))


## Tall meadow grass and reeds: the sheets are blocks of slots side by side (2 x 8 columns, `per` slots a block), so each stays under 4096 px.
## fold_tall turns a coordinate of the unfolded layout (column 0-7, row = slot * 2) into the sheet's.
const TALL_PER := 10  # tall_grass.png: 20 slots
const REED_PER := 9  # swamp_reeds.png: 18 slots, land 0-8 and water 9-17 side by side


static func fold_tall(at: Vector2i, per: int) -> Vector2i:
	var slot := at.y / 2
	return Vector2i(at.x + 8 * (slot / per), (slot % per) * 2)
const FOG_TILE := Vector2i(0, 0)
const FOG_ALPHA := 0.62
const CELL := 64
const TILE_SIZE := Vector2i(64, 32)
## ART_SCALE: the rendered terrain sheets (terrain.png, grass.png) are drawn at 1/scale, `scale`
## being the optional key of RENDERED_JSON (default 1). All terrain sources share one scale.
## At scale s the tile set is built in texture pixels (cells CELL*s, tile_size TILE_SIZE*s,
## origins*s), so the TileMapLayer drawing it has to be scaled 1/s (see layer_scale()); at 1
## nothing differs from the unscaled build.
const RENDERED_JSON := "res://assets/rendered/terrain.json"
static var _sheet_scale := -1.0
static var _has_sheet := -1


## The scale of the terrain sheet in use (1 for the old third-party sheet).
static func sheet_scale() -> float:
	if _has_sheet < 0:  # (asked hundreds of times a frame)
		_has_sheet = int(ResourceLoader.exists(RENDERED_SHEET))
	if not use_rendered or _has_sheet == 0:
		return 1.0
	if _sheet_scale < 0.0:
		_sheet_scale = ArtScale.sheet_scale(RENDERED_JSON)
	return _sheet_scale


## Scale to give the TileMapLayer that draws the tile set (1 / sheet scale).
static func layer_scale() -> float:
	return 1.0 / sheet_scale()


## Cell size (CELL) and tile size (TILE_SIZE) in texture pixels of the sheet in use.
static func cell_px() -> int:
	return roundi(CELL * sheet_scale())


static func tile_px() -> Vector2i:
	return Vector2i(roundi(TILE_SIZE.x * sheet_scale()), roundi(TILE_SIZE.y * sheet_scale()))
const NONE := Vector2i(-1, -1)

# --- Atlas coordinates ------------------------------------------------------

const GRASS: Array[Vector2i] = [
	Vector2i(0, 1), Vector2i(1, 1), Vector2i(2, 1), Vector2i(3, 1), Vector2i(4, 1),
	Vector2i(5, 1), Vector2i(6, 1), Vector2i(7, 1),
	Vector2i(0, 2), Vector2i(1, 2), Vector2i(2, 2), Vector2i(3, 2), Vector2i(4, 0),
]
const WET_GRASS: Array[Vector2i] = [Vector2i(0, 0), Vector2i(1, 0), Vector2i(5, 0), Vector2i(6, 0)]
const DIRT: Array[Vector2i] = [Vector2i(2, 0), Vector2i(3, 0)]
const WATER: Array[Vector2i] = [Vector2i(4, 8), Vector2i(5, 8)]  # (7,9) has a shore speck on one corner
## Lighter blue water for everywhere but swamps (made from WATER when the tile set is built;
## the rendered sheet only). Swamps keep the dark, murky WATER.
const WATER_LIGHT: Array[Vector2i] = [Vector2i(0, 13), Vector2i(1, 13), Vector2i(2, 13), Vector2i(3, 13), Vector2i(4, 13), Vector2i(5, 13)]  # voxel water (tools/blender/render_ground.py)
## Swamp water: the voxel water muddied, with duckweed and lily pads (tools/blender/render_swamp.py).
const WATER_SWAMP: Array[Vector2i] = [Vector2i(0, 15), Vector2i(1, 15), Vector2i(2, 15), Vector2i(3, 15), Vector2i(4, 15), Vector2i(5, 15)]
## Banks along water (tools/blender/render_ground.py): sandy shores.
const SHORE_SAND: Array[Vector2i] = [Vector2i(6, 15), Vector2i(7, 15), Vector2i(8, 15), Vector2i(9, 15), Vector2i(10, 15), Vector2i(11, 15)]
## The ground tiles under water (WaterView draws the water over them). Placeholder: the sand bank tiles; switch to
## [Vector2i(18, 15)] (the lakebed tile of feat/ground-meadow-art) once that art lands.
## The ground under water: the sand ground's six torus variants (3 x 2 phases of row 15, picked by the cell's place so they join).
const WATER_BED: Array[Vector2i] = SHORE_SAND
const SAND_BIOMES: Array[int] = [WorldGenerator.Biome.MEADOW, WorldGenerator.Biome.DESERT]
## Rounded clumps only; the square full-tile grass blocks form hedge-like walls when clustered.
const TALL_GRASS: Array[Vector2i] = [Vector2i(0, 11), Vector2i(8, 11)]
## How far tall grass clumps are nudged from the cell centre (alternative tiles 1..4).
const GRASS_JITTER: Array[Vector2i] = [Vector2i(14, 5), Vector2i(-13, 6), Vector2i(10, -6), Vector2i(-11, -5)]
## Meadow grass by height (tools/blender/voxel_meadow_preview.py shows the plan).
const GRASS_ANKLE: Array[Vector2i] = [Vector2i(0, 9), Vector2i(1, 9), Vector2i(2, 9)]
const GRASS_BAND_COLS: Array[int] = [11, 3, 15, 7]  # shin, knee, thigh, waist: first back column
## v7 tall meadow grass (tools/blender/ground_v7.py, packed by ground_v7_sheet.py): its own atlas source of 128 x 256 px cells (feet on the
## cell centre), tile (phase * 2 + half, slot * 2) with half 0 = back, 1 = front; slot 0-15 = the edge mask, 16-19 = a concave corner.
const TALL_SOURCE := 4
const TALL_SHEET := "res://assets/rendered/tall_grass.png"
static var tall_ready := false
## Swamp reeds and cattails (tools/blender/ground_v8_swamp.py): the same layout as the tall meadow sheet, its own atlas source, so the meadow grass stays.
const REED_SOURCE := 6
const REED_SHEET := "res://assets/rendered/swamp_reeds.png"
static var reed_ready := false
const GRASS_SORT := 10  # how far the back half sorts behind its cell, and the front half in front
## Only on the rendered sheet: town cobbles and country roads.
const COBBLE: Array[Vector2i] = [Vector2i(0, 10), Vector2i(1, 10), Vector2i(2, 10), Vector2i(3, 10), Vector2i(4, 10), Vector2i(5, 10), Vector2i(6, 10), Vector2i(7, 10), Vector2i(8, 10)]  # voxel flagstones: town streets and main roads
## The town ground (tools/blender/ground_town.py): voxel setts at 1/84 u in three grades by district, P = 3 torus variants picked by
## (x mod 3, y mod 3). COBBLE = garden, castle, homes (fine, pale); MARKET = market, guilds, professions, towns (larger, worn, warmer);
## ROUGH = slums, docks, mines (uneven, gappy, meadow dirt); TRADE = the road kit's cobble of the trade roads outside settlements.
const MARKET_COBBLE: Array[Vector2i] = [Vector2i(0, 21), Vector2i(1, 21), Vector2i(2, 21), Vector2i(3, 21), Vector2i(4, 21), Vector2i(5, 21), Vector2i(6, 21), Vector2i(7, 21), Vector2i(8, 21)]
const ROUGH_COBBLE: Array[Vector2i] = [Vector2i(9, 21), Vector2i(10, 21), Vector2i(11, 21), Vector2i(12, 21), Vector2i(13, 21), Vector2i(14, 21), Vector2i(15, 21), Vector2i(16, 21), Vector2i(17, 21)]
const TRADE_COBBLE: Array[Vector2i] = [Vector2i(0, 20), Vector2i(1, 20), Vector2i(2, 20), Vector2i(3, 20), Vector2i(4, 20), Vector2i(5, 20)]
## Street cells beside grass: the setts end in a ragged edge of meadow grass. Slots 1 2 4 8 (a side E W S N), 5 6 9 10 (corners ES WS EN WN),
## 16 32 64 128 (concave NE NW SE SW); tile (grade * 12 + slot) * 9 + phase, phase = x mod 3 + 3 * (-y mod 3), at row 22 on, 20 per row.
const MASK_SLOT := {1: 0, 2: 1, 4: 2, 8: 3, 5: 4, 6: 5, 9: 6, 10: 7, 16: 8, 32: 9, 64: 10, 128: 11}
const MASK_ROW := 22
static var PAVE_MASKS: Array[Vector2i] = _make_masks()


static func _make_masks() -> Array[Vector2i]:
	var a: Array[Vector2i] = []
	for n in 324:
		a.append(Vector2i(n % 20, MASK_ROW + n / 20))
	return a


## Torus pick of a variant list by the cell: x mod 3 + 3 * (y mod 3).
static func _tp(list: Array[Vector2i], cell: Vector2i) -> Vector2i:
	return list[posmod(cell.x, 3) + 3 * posmod(cell.y, 3)]

const ROAD_DIRT: Array[Vector2i] = [Vector2i(9, 10), Vector2i(10, 10), Vector2i(11, 10), Vector2i(12, 10), Vector2i(13, 10), Vector2i(14, 10), Vector2i(15, 10), Vector2i(16, 10), Vector2i(17, 10)]  # voxel dirt paths
## Only on the rendered sheet: wooden floors inside buildings.
const FLOOR: Array[Vector2i] = [Vector2i(16, 8), Vector2i(17, 8)]
const ROCKS: Array[Vector2i] = [Vector2i(0, 5), Vector2i(1, 5), Vector2i(2, 5), Vector2i(9, 5), Vector2i(0, 7)]
const CRAGS: Array[Vector2i] = [Vector2i(3, 5), Vector2i(6, 5), Vector2i(7, 5), Vector2i(8, 5)]  # rugged rock piles
## Stone Peaks: grassy-topped cliff blocks and waterfall blocks that stack into plateaus.
const CLIFFS: Array[Vector2i] = [
	Vector2i(1, 7), Vector2i(2, 7), Vector2i(3, 7), Vector2i(4, 7), Vector2i(5, 7),
	Vector2i(6, 7), Vector2i(7, 7), Vector2i(8, 7), Vector2i(9, 7), Vector2i(4, 5), Vector2i(5, 5),
]
const WATERFALLS: Array[Vector2i] = [
	Vector2i(0, 6), Vector2i(1, 6), Vector2i(2, 6), Vector2i(3, 6), Vector2i(4, 6), Vector2i(5, 6),
]

const BUSH_SMALL := Vector2i(0, 12)
const BUSH_BERRY := Vector2i(1, 12)
const LOG_B := Vector2i(5, 12)
const FERN_A := Vector2i(6, 12)
const FERN_B := Vector2i(7, 12)
const DEAD_BUSH := Vector2i(9, 11)
const PEBBLES_A := Vector2i(7, 6)
const PEBBLES_B := Vector2i(8, 6)
const STONE_SLAB := Vector2i(9, 6)

## All single-cell decorations (must all be registered in the atlas).
const DECOR_TILES: Array[Vector2i] = [
	BUSH_SMALL, BUSH_BERRY, LOG_B, FERN_A, FERN_B,
	DEAD_BUSH, PEBBLES_A, PEBBLES_B, STONE_SLAB,
]

const LEAFY_TALL := Vector2i(0, 13)
const LEAFY := Vector2i(2, 14)
const DEAD_TALL := Vector2i(1, 13)
const DEAD_THIN := Vector2i(3, 14)
const OAK_BIG := Vector2i(7, 13)
const DEAD_BIG := Vector2i(4, 14)

## Tree atlas origin -> size in cells.
const TREE_SIZES := {
	LEAFY_TALL: Vector2i(1, 3), LEAFY: Vector2i(1, 2),
	DEAD_TALL: Vector2i(1, 3), DEAD_THIN: Vector2i(1, 2),
	OAK_BIG: Vector2i(3, 3), DEAD_BIG: Vector2i(3, 2),
}

# --- Per-biome choices (tile -> weight) ---------------------------------------

const BIOME_TREES := {
	WorldGenerator.Biome.MEADOW: {LEAFY_TALL: 3.0, LEAFY: 3.0, OAK_BIG: 1.5},
	WorldGenerator.Biome.SWAMP: {DEAD_TALL: 2.0, DEAD_THIN: 2.0, DEAD_BIG: 0.4, LEAFY: 1.0},
	WorldGenerator.Biome.DESERT: {DEAD_THIN: 1.0},  # (deserts grow no trees; cacti are EXTRA objects)
}
const BIOME_DECOR := {
	WorldGenerator.Biome.MEADOW: {BUSH_BERRY: 2.0, BUSH_SMALL: 1.5, FERN_A: 1.0},
	WorldGenerator.Biome.SWAMP: {DEAD_BUSH: 2.0, FERN_B: 1.5, LOG_B: 1.0, BUSH_SMALL: 1.0},
	WorldGenerator.Biome.DESERT: {PEBBLES_A: 1.0, STONE_SLAB: 1.0},
}
const BIOME_DECOR_CHANCE := {
	WorldGenerator.Biome.MEADOW: 0.12,
	WorldGenerator.Biome.SWAMP: 0.12,
	WorldGenerator.Biome.DESERT: 0.045,
}
## Share of ground that is bare dirt instead of grass, per biome.
const BIOME_DIRT_SHARE := {}


static func build_tile_set() -> TileSet:
	var ts := TileSet.new()
	ts.tile_shape = TileSet.TILE_SHAPE_ISOMETRIC
	ts.tile_layout = TileSet.TILE_LAYOUT_DIAMOND_DOWN
	_rendered = use_rendered and ResourceLoader.exists(RENDERED_SHEET)
	ts.tile_size = tile_px()

	var src := TileSetAtlasSource.new()
	src.texture = load(RENDERED_SHEET if _rendered else SHEET) as Texture2D
	if _rendered:
		pass  # (the voxel water tiles are rendered light already; _with_light_water would paint over them)
	src.texture_region_size = Vector2i(cell_px(), cell_px())
	for list: Array[Vector2i] in [GRASS, WET_GRASS, DIRT, WATER, TALL_GRASS, ROCKS, CRAGS, CLIFFS, WATERFALLS, DECOR_TILES]:
		for at in list:
			_add(src, at, Vector2i.ONE)
	if _rendered:
		for k in 20:  # farm fields (tools/blender/render_fields.py), row 14
			_add(src, Vector2i(k, 14), Vector2i.ONE)
		for at in COBBLE + MARKET_COBBLE + ROUGH_COBBLE + TRADE_COBBLE + ROAD_DIRT + FLOOR + WATER_LIGHT + WATER_SWAMP + SHORE_SAND:
			_add(src, at, Vector2i.ONE)
		for at in PAVE_MASKS:
			if at.y < SPLIT_ROW:
				_add(src, at, Vector2i.ONE)
	# Tall grass clumps nudged about within their cell (alternative tiles 1..4), so a patch of
	# them doesn't line up on the grid.
	for at in TALL_GRASS:
		var base := src.get_tile_data(at, 0).texture_origin
		for off: Vector2i in GRASS_JITTER:
			var alt := src.create_alternative_tile(at)
			src.get_tile_data(at, alt).texture_origin = base + Vector2i((Vector2(off) * sheet_scale()).round())
	for at: Vector2i in TREE_SIZES:
		if _rendered:
			_add(src, RENDERED_TREES[at][0], RENDERED_TREES[at][1])
		else:
			_add(src, at, TREE_SIZES[at])
	ts.add_source(src, SOURCE)
	if _rendered:
		ts.add_source(_sheet_b_source(), SOURCE_B)
	ts.add_source(_fog_source(), FOG_SOURCE)
	ts.add_source(_extra_source(), EXTRA_SOURCE)
	mine_ready = _rendered and ResourceLoader.exists(MINE_SHEET)
	if mine_ready:
		ts.add_source(_mine_source(), MINE_SOURCE)
	tall_ready = _rendered and ResourceLoader.exists(TALL_SHEET)
	if tall_ready:
		ts.add_source(_tall_source(), TALL_SOURCE)
	reed_ready = _rendered and ResourceLoader.exists(REED_SHEET)
	if reed_ready:
		ts.add_source(_tall_source(REED_SHEET), REED_SOURCE)
	if ResourceLoader.exists(GRASS_SHEET):
		ts.add_source(_grass_source(), GRASS_SOURCE)
	swamp_ready = _rendered and _load_swamp_frames()
	if swamp_ready:
		ts.add_source(_swamp_source(), SWAMP_SOURCE)
	desert_flora_ready = _rendered and _load_frame_sheet(DESERT_FLORA_SHEET, DESERT_FLORA_JSON, desert_flora_frames, desert_flora_names)
	if desert_flora_ready:
		ts.add_source(_frame_sheet_source(DESERT_FLORA_SHEET, desert_flora_frames), DESERT_FLORA_SOURCE)
	desert_ruin_ready = _rendered and _load_frame_sheet(DESERT_RUIN_SHEET, DESERT_RUIN_JSON, desert_ruin_frames, desert_ruin_names)
	if desert_ruin_ready:
		ts.add_source(_frame_sheet_source(DESERT_RUIN_SHEET, desert_ruin_frames), DESERT_RUIN_SOURCE)
	beach_props_ready = _rendered and _load_frame_sheet(BEACH_PROPS_SHEET, BEACH_PROPS_JSON, beach_props_frames, beach_props_names)
	if beach_props_ready:
		ts.add_source(_frame_sheet_source(BEACH_PROPS_SHEET, beach_props_frames), BEACH_PROPS_SOURCE)
	return ts


## The cave floor sheet: 3 x 3 dirt tiles and the black tile.
static func _mine_source() -> TileSetAtlasSource:
	var src := TileSetAtlasSource.new()
	src.texture = load(MINE_SHEET) as Texture2D
	src.texture_region_size = Vector2i(cell_px(), cell_px())
	for at in MINE_FLOOR + [MINE_BLACK]:
		_add(src, sheet_cell(at), Vector2i.ONE)
	return src


## The second terrain sheet (rows SPLIT_ROW on of the grid): the paving masks.
static func _sheet_b_source() -> TileSetAtlasSource:
	var src := TileSetAtlasSource.new()
	src.texture = load(SHEET_B) as Texture2D
	src.texture_region_size = Vector2i(cell_px(), cell_px())
	for at in PAVE_MASKS:
		if at.y >= SPLIT_ROW:
			_add(src, sheet_cell(at), Vector2i.ONE)
	return src


static func _add(src: TileSetAtlasSource, at: Vector2i, size: Vector2i) -> void:
	src.create_tile(at, size)
	# Lift the image so its base diamond (bottom 32px, horizontally centred) sits on the cell.
	src.get_tile_data(at, 0).texture_origin = Vector2i(0, cell_px() * size.y / 2 - tile_px().y / 2)


## A translucent dark diamond drawn over unexplored cells at the edge of the explored area.
static func _fog_source() -> TileSetAtlasSource:
	var tp := tile_px()
	var img := Image.create(tp.x, tp.y, false, Image.FORMAT_RGBA8)
	var hw := tp.x / 2.0
	var hh := tp.y / 2.0
	for y in tp.y:
		for x in tp.x:
			if absf(x + 0.5 - hw) / hw + absf(y + 0.5 - hh) / hh <= 1.0:
				img.set_pixel(x, y, Color(0.03, 0.04, 0.03, FOG_ALPHA))
	var src := TileSetAtlasSource.new()
	src.texture = ImageTexture.create_from_image(img)
	src.texture_region_size = tp
	src.create_tile(FOG_TILE)
	return src


## SettlementPlanting code of a cell of an open city's garden ground or island, 0 anywhere else.
static func plant_at(gen: WorldGenerator, cell: Vector2i) -> int:
	if cell == _plant_cell and gen.get_instance_id() == _plant_gen:
		return _plant_code  # (a cell is asked several times in a row while it is drawn)
	var code := 0
	if gen.town.planting != null and gen.town.contains(cell):
		code = gen.town.plant_at(cell)
	else:
		var t := gen.pois.built_city_town_at(cell)  # (never lays a city out just to draw a cell)
		if t != null and t.planting != null:
			code = t.plant_at(cell)
	_plant_cell = cell
	_plant_gen = gen.get_instance_id()
	_plant_code = code
	return code


## Planted islands of open cities: 0 = the cell is not on one, 1 = an edge cell (paving under the island's
## rounded kerb, with the grass drawn on it by IslandKerb), 2 = inside (grass).
static func island_at(gen: WorldGenerator, cell: Vector2i) -> int:
	var t: SettlementTown = gen.town if gen.town.planting != null and gen.town.contains(cell) else gen.pois.built_city_town_at(cell)
	if t == null or t.planting == null or not t.is_island(cell):
		return 0
	return 1 if t.is_island_edge(cell) else 2


## What IslandKerb needs to draw the island's grass over an edge cell: the sheet, the pixel of the grass tile
## that lies under the cell's centre, and the sheet scale, or {} without the rendered sheet.
static func ground_patch(gen: WorldGenerator, cell: Vector2i) -> Dictionary:
	if not (use_rendered and ResourceLoader.exists(RENDERED_SHEET)):
		return {}
	var at := _pick(GRASS, gen.cell_random(cell, 2))
	var cp := cell_px()
	var origin := Vector2(at * cp) + Vector2(cp * 0.5, cp - tile_px().y * 0.5)
	var out := {"texture": load(RENDERED_SHEET) as Texture2D, "origin": origin, "scale": sheet_scale()}
	if ResourceLoader.exists(GRASS_SHEET):  # the short lawn the island's inner cells have, so the edge cells match
		var lt: int = V4_SHORT + _v4_phase(cell, 3)  # (the very tile the island's inner cells have: one even lawn)
		out["carpet"] = load(GRASS_SHEET) as Texture2D
		out["carpet_origin"] = Vector2(grass_cell(lt) * cp) + Vector2(cp * 0.5, cp - tile_px().y * 0.5)
	return out


static var _plant_cell := Vector2i(1 << 30, 1 << 30)
static var _plant_gen := 0  # (an instance id: a static reference to the generator would leak it at exit)
static var _plant_code := 0


static func _plantable(tile: int) -> bool:
	return tile == WorldGenerator.Tile.GRASS or tile == WorldGenerator.Tile.BUILDING


## True when the cell lies in a settlement building's footprint (the outer wall line and the cells under the walls included).
## True for a building or wall cell of a city's castle district or its walls (they stand on stone).
static func _stone_ground(gen: WorldGenerator, cell: Vector2i) -> bool:
	var tn := town_at(gen, cell)
	if tn == null or tn.is_village:
		return false
	return gen.tile_at(cell) == WorldGenerator.Tile.WALL or tn.district_type_at(cell) == "castle"


static func in_building(gen: WorldGenerator, cell: Vector2i) -> bool:
	var tn: SettlementTown = gen.town if gen.town.contains(cell) else gen.pois.built_city_town_at(cell)
	if tn == null:
		var p := gen.pois.poi_at(cell)
		if Pois.is_settlement(p):
			tn = p.get("town")
	if tn == null:
		return false
	var b := tn.building_at(cell)
	return not b.is_empty() and BuildingShape.contains(BuildingShape.parts_of(b), cell)


## The paving tile of a street cell as a texture patch (the sheet, the pixel under the cell's centre, the sheet scale): IslandKerb
## draws the paving outside an island's curve with it, over the lawn tile the edge cell has.
static func paving_patch(gen: WorldGenerator, cell: Vector2i) -> Dictionary:
	if not (use_rendered and ResourceLoader.exists(RENDERED_SHEET)):
		return {}
	return patch_of(street_paving(gen, cell))


## A ground tile of the rendered sheet as a texture patch (see paving_patch).
static func patch_of(at: Vector2i) -> Dictionary:
	if not (use_rendered and ResourceLoader.exists(RENDERED_SHEET)):
		return {}
	var cp := cell_px()
	return {"texture": load(sheet_path(at)) as Texture2D, "origin": Vector2(sheet_cell(at) * cp) + Vector2(cp * 0.5, cp - tile_px().y * 0.5), "scale": sheet_scale()}


## The town of a settlement cell (the home city, an extra city, a town or a village) or null.
static func town_at(gen: WorldGenerator, cell: Vector2i) -> SettlementTown:
	if gen.town.contains(cell):
		return gen.town
	var tn := gen.pois.built_city_town_at(cell)
	if tn == null:
		var p := gen.pois.poi_at(cell)
		if Pois.is_settlement(p):
			tn = p.get("town")
	return tn


## Grade of the setts of a cell: 0 fine (garden, castle, homes), 1 market (market, guilds, professions, towns), 2 rough (slums,
## docks, mines), -1 a village (and a town's side streets): dirt lanes, no setts.
static func _grade_raw(gen: WorldGenerator, tn: SettlementTown, cell: Vector2i) -> int:
	if tn == null:
		return 0
	var p := gen.pois.poi_at(cell)
	if tn != gen.town and not p.is_empty():
		match String(p.get("type", "")):
			"village":
				return -1  # a village: dirt lanes, no setts
			"town":
				return -1  # a town: no setts (owner rule); the trade road through it is market setts (see the ROAD case)
	match tn.district_type_at(cell):
		"market", "guilds", "professions":
			return 1
		"slums", "docks", "mine":
			return 2
	return 0


## The grade of a cell's paving. One style along a street (owner rule): the kerbed main streets of an open city are the fine setts
## throughout; the district grades apply to side streets, lanes, yards and squares inside their district. A grade changes only where
## the street kind changes (a junction) or at a kerb, never cell by cell down a road.
static func paving_grade(gen: WorldGenerator, cell: Vector2i) -> int:
	var tn := town_at(gen, cell)
	if tn == null:
		return 0
	if tn.is_kerbed_main(cell):
		return 0
	if tn.planting != null and tn.layout.has(cell - tn.origin) and int(tn.layout.kind[tn.layout.idx(cell - tn.origin)]) == SettlementLayout.Kind.PLAZA:
		return 0  # (open cities: a square is one paving throughout, the main streets' own, so no seam crosses it)
	var cached = tn.grade_cache.get(cell)
	if cached != null:
		return int(cached)
	var g := _grade_raw(gen, tn, cell)
	if g >= 0:
		# a street that runs along a district border is one style across its width too: the commonest grade of the street cells
		# within two cells (a tie takes the rougher one, so both lanes of a street on a border agree)
		var votes := [0, 0, 0]
		for dy in range(-2, 3):
			for dx in range(-2, 3):
				var c := cell + Vector2i(dx, dy)
				if gen.tile_at(c) != WorldGenerator.Tile.ROAD or tn.is_kerbed_main(c):
					continue
				var og := _grade_raw(gen, tn, c)
				if og >= 0:
					votes[og] += 1
		var best := g
		for k in 3:
			if votes[k] >= votes[best] and votes[k] > 0:
				best = k
		g = best
	if g > 0:
		g = 0  # owner 2026-12-10: one town stone only, the main streets' fine setts (no market or rough grades)
	tn.grade_cache[cell] = g
	return g


static func _grade_list(g: int) -> Array[Vector2i]:
	return ROUGH_COBBLE if g == 2 else (MARKET_COBBLE if g == 1 else COBBLE)


## True for an open ground cell that grass grows on (what a street's edge turns into).
static func _grassy(gen: WorldGenerator, cell: Vector2i) -> bool:
	var t := gen.tile_at(cell)
	return t == WorldGenerator.Tile.GRASS or t == WorldGenerator.Tile.TALL_GRASS or t == WorldGenerator.Tile.TREE


## The street paving tile of a settlement cell: the grade's setts, or where the street meets grass the ragged-edge tile for the
## sides and corners that do (main streets of open cities get a kerb instead: their edge stays straight).
static func street_paving(gen: WorldGenerator, cell: Vector2i) -> Vector2i:
	var g := paving_grade(gen, cell)
	if g < 0:
		return _tp(ROAD_DIRT, cell)
	var tn := town_at(gen, cell)
	if tn != null and tn.planting != null and tn.street_class(cell) == "main":
		return _tp(_grade_list(g), cell)
	var hh := gen.height_at(cell)
	for o: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
		if gen.height_at(cell + o) != hh and gen.tile_at(cell + o) != WorldGenerator.Tile.ROAD:
			return _tp(ROAD_DIRT, cell)  # a stair or terrace edge beside a non-street cell: setts there ran up over the wall foot in diamond cuts; beaten earth lies flat
	return _edged(gen, cell, g, _tp(ROAD_DIRT, cell))


## How a road cell is drawn: ROAD_TRADE (the market setts of the trade roads, outside settlements and through towns),
## ROAD_STREET (a settlement's own street: street_paving) or ROAD_DIRT_STYLE (alleys, the mine lane, paths, town lanes).
const ROAD_TRADE := 0
const ROAD_STREET := 1
const ROAD_DIRT_STYLE := 2


static func road_style(gen: WorldGenerator, cell: Vector2i) -> int:
	var settled := gen.town.contains(cell)
	var here_town: SettlementTown = gen.town if settled else null
	if not settled:
		var vp := gen.pois.poi_at(cell)
		if Pois.is_settlement(vp):
			settled = true
			here_town = vp.get("town")
	if here_town != null and here_town.street_class(cell) == "alley":
		return ROAD_DIRT_STYLE  # alleys and the mine lane: beaten earth
	var kind := gen.roads.kind_at(cell)
	if settled and here_town != null and here_town.street_class(cell) == Settlement.STREET_NONE and kind > 0:
		settled = false  # a road tile inside the settlement's bounds that is none of its streets: a trade road passing through, drawn as one outside
	if settled and not gen.town.contains(cell) and String(gen.pois.poi_at(cell).get("type", "")) in ["town", "village"] and kind >= Roads.KIND_ROAD:
		settled = false  # the trade road through a town keeps its setts; every other street there is dirt
	if settled:
		return ROAD_STREET
	return ROAD_TRADE if kind >= Roads.KIND_ROAD else ROAD_DIRT_STYLE


## The trade roads: the market grade's setts, so the country roads are the same stone family as the towns' (the road
## kit's small square cobble read as a checkerboard beside them). Where the setts end is not the cells' staircase but a
## smooth field (road_field), so a road crossing the grid at a slant winds instead of stepping (owner 2026-12-01): a cell
## wholly inside it is plain setts; an edge cell is grass ground under a short carpet, and WorldMap draws the setts over
## both up to the curve (GroundBlend.PAVED pictures on its RoadOver layer).
## Mask bit of road_field: the curve is a dirt trail's, not a paved road's.
const ROAD_DIRT_FLAG := 1 << 49


## A cell of a dirt trail out in the country (not a street or an alley of a settlement).
static func trail_cell(gen: WorldGenerator, cell: Vector2i) -> bool:
	return not Dungeons.is_dungeon(cell) and gen.tile_at(cell) == WorldGenerator.Tile.ROAD and road_style(gen, cell) == ROAD_DIRT_STYLE \
		and town_at(gen, cell) == null and gen.roads.kind_at(cell) == Roads.KIND_PATH


## A trail's ground: beaten earth inside its smooth edge, the ground beside it where the edge crosses the cell.
static func trail_ground(gen: WorldGenerator, cell: Vector2i) -> Vector2i:
	if road_field(gen, cell) == ROAD_FULL:
		return _tp(ROAD_DIRT, cell)
	return _edge_ground(gen, cell)


static func trade_paving(gen: WorldGenerator, cell: Vector2i) -> Vector2i:
	if road_field(gen, cell) == ROAD_FULL:
		return _tp(MARKET_COBBLE, cell)
	return _edge_ground(gen, cell)


static func _edge_ground(gen: WorldGenerator, cell: Vector2i) -> Vector2i:
	var r := gen.cell_random(cell, 2)
	match gen.biome_at(cell):
		WorldGenerator.Biome.SWAMP:
			return _pick(WET_GRASS, r)
		WorldGenerator.Biome.DESERT:
			return desert_sand_tile(cell) if _rendered else _pick(DIRT, r)
	return _pick(GRASS, r)


## road_field: a cell wholly inside a trade road's setts.
const ROAD_FULL := -1
const ROAD_SIGMA := 1.0  # cells: how much the road cells are blurred (enough to melt a staircase of 1-cell steps)
const ROAD_REACH := 3  # cells of the blur round a cell
const ROAD_Q_HI := 19  # every sample at least this (of 31): wholly setts
const ROAD_Q_LO := 11  # every sample at most this: no setts and no worn rim
const ROAD_PHASE_SHIFT := 45  # mask bits: 9 samples x 5 bits, then the cell's setts phase (_tp index)
## Ground on which the setts of a trade road may spill from the road's cells (grass round it, under trees).
const ROAD_FILL_TILES: Array[int] = [WorldGenerator.Tile.GRASS, WorldGenerator.Tile.TALL_GRASS, WorldGenerator.Tile.SAND, WorldGenerator.Tile.TREE, WorldGenerator.Tile.OUTCROP]
static var _road_w: Array = []  # [sample 0..2][cell offset 0..6]: blur weights of the cells round a sample
static var _road_cache: Dictionary = {}
static var _road_gen := 0


## The trade road's setts field over `cell`: 0 (none), ROAD_FULL (wholly setts), else a GroundBlend.PAVED mask: the
## blurred road at 3x3 points of the cell (corners, edge middles, centre; 5 bits each, row by row along +y, +x within a
## row) and, from ROAD_PHASE_SHIFT, the cell's setts phase. The setts end where the field is a half.
static func road_field(gen: WorldGenerator, cell: Vector2i) -> int:
	if not _rendered:
		return 0
	var gid := gen.get_instance_id()
	if gid != _road_gen:
		_road_cache.clear()
		_road_gen = gid
	if _road_cache.has(cell):
		return _road_cache[cell]
	var t := gen.tile_at(cell)
	var own := t == WorldGenerator.Tile.ROAD and road_style(gen, cell) == ROAD_TRADE
	var dirt := trail_cell(gen, cell)  # the same smooth edge for a dirt trail, in earth
	own = own or dirt
	if not own:
		if not ROAD_FILL_TILES.has(t):
			return 0
		var near := false
		for d: Vector2i in GroundBlend.DIRS:
			if gen.tile_at(cell + d) == WorldGenerator.Tile.ROAD and road_style(gen, cell + d) == ROAD_TRADE:
				near = true
				break
		if not near:
			for d: Vector2i in GroundBlend.DIRS:
				if trail_cell(gen, cell + d):
					dirt = true
					near = true
					break
		if not near or town_at(gen, cell) != null:
			return 0
	if _road_w.is_empty():
		for s in 3:
			var row := PackedFloat32Array()
			var sum := 0.0
			for k in 2 * ROAD_REACH + 1:
				var d := float(k - ROAD_REACH) - (s - 1) * 0.5
				# (only cells within the reach of the sample point: a point on a shared edge then sees the same cells from both sides)
				row.append(exp(-d * d / (2.0 * ROAD_SIGMA * ROAD_SIGMA)) if absf(d) <= ROAD_REACH else 0.0)
				sum += row[k]
			for k in row.size():
				row[k] /= sum
			_road_w.append(row)
	var n := 2 * ROAD_REACH + 1
	var paved := PackedFloat32Array()
	paved.resize(n * n)
	for j in n:
		for i in n:
			var c := cell + Vector2i(i - ROAD_REACH, j - ROAD_REACH)
			if gen.tile_at(c) == WorldGenerator.Tile.ROAD and (gen.roads.kind_at(c) >= Roads.KIND_ROAD or town_at(gen, c) != null or (dirt and gen.roads.kind_at(c) == Roads.KIND_PATH)):
				paved[j * n + i] = 1.0  # (a settlement's streets too, so the setts run on into them)
	var mask := 0
	var hi := true
	var lo := true
	for sy in 3:
		var wy: PackedFloat32Array = _road_w[sy]
		for sx in 3:
			var wx: PackedFloat32Array = _road_w[sx]
			var f := 0.0
			for j in n:
				var rowf := 0.0
				for i in n:
					rowf += paved[j * n + i] * wx[i]
				f += rowf * wy[j]
			var q := clampi(roundi(f * 31.0), 0, 31)
			hi = hi and q >= ROAD_Q_HI
			lo = lo and q <= ROAD_Q_LO
			mask |= q << (5 * (sy * 3 + sx))
	var out := mask | ((posmod(cell.x, 3) + 3 * posmod(cell.y, 3)) << ROAD_PHASE_SHIFT) | (ROAD_DIRT_FLAG if dirt else 0)
	if own and hi:
		out = ROAD_FULL
	elif lo and not own:
		out = 0
	if _road_cache.size() > 100000:
		_road_cache.clear()
	_road_cache[cell] = out
	return out


## The GroundBlend.PAVED picture WorldMap draws over `cell`'s carpet (0: none). A cell wholly inside the road gets the
## plain setts too, so the blades of the carpet in front, which reach up into it, stay under the setts as everywhere else.
static func road_over_mask(gen: WorldGenerator, cell: Vector2i) -> int:
	var rf := road_field(gen, cell)
	if rf == ROAD_FULL:
		return _full_mask(cell) | (ROAD_DIRT_FLAG if trail_cell(gen, cell) else 0)
	return rf


static func _full_mask(cell: Vector2i) -> int:
	var m := 0
	for k in 9:
		m |= 31 << (5 * k)
	return m | ((posmod(cell.x, 3) + 3 * posmod(cell.y, 3)) << ROAD_PHASE_SHIFT)


## True when `cell` is a trade road's cell whose setts end inside it (grass ground, a carpet, the setts drawn over).
static func road_edge(gen: WorldGenerator, cell: Vector2i) -> bool:
	if gen.tile_at(cell) != WorldGenerator.Tile.ROAD or (road_style(gen, cell) != ROAD_TRADE and not trail_cell(gen, cell)):
		return false
	var rf := road_field(gen, cell)
	return rf != 0 and rf != ROAD_FULL


## Grade `g`'s setts at `cell`, or its ragged-edge tile for the sides and corners that meet grass; `odd` where no edge tile fits.
static func _edged(gen: WorldGenerator, cell: Vector2i, g: int, odd: Vector2i) -> Vector2i:
	var m := 0
	for e: Array in [[Vector2i(1, 0), 1], [Vector2i(-1, 0), 2], [Vector2i(0, 1), 4], [Vector2i(0, -1), 8]]:
		if _grassy(gen, cell + (e[0] as Vector2i)):
			m |= int(e[1])
	if m == 0:
		for e: Array in [[Vector2i(1, -1), 16], [Vector2i(-1, -1), 32], [Vector2i(1, 1), 64], [Vector2i(-1, 1), 128]]:
			if _grassy(gen, cell + (e[0] as Vector2i)):
				m = int(e[1])
				break
	if m != 0 and not MASK_SLOT.has(m):
		return odd  # a one-wide spur or a dead end (grass on opposite or three sides): no edge tile fits, so beaten earth (GroundBlend gives it soft fringes), never a straight diamond cut
	if m == 0:
		return _tp(_grade_list(g), cell)
	var n := (g * 12 + int(MASK_SLOT[m])) * 9 + posmod(cell.x, 3) + 3 * posmod(-cell.y, 3)
	return PAVE_MASKS[n]


## Ground tile for a cell.
static func ground_tile(gen: WorldGenerator, cell: Vector2i, tile: int) -> Vector2i:
	return _ground_tile(gen, cell, tile)


static func _ground_tile(gen: WorldGenerator, cell: Vector2i, tile: int) -> Vector2i:
	var r := gen.cell_random(cell, 2)
	if tile == WorldGenerator.Tile.BUILDING and Land.fence_at(cell):
		tile = WorldGenerator.Tile.GRASS  # (the hero's wood fence stands on grass: owner 2026-12-20)
	if mine_ready and Dungeons.is_dungeon(cell):
		var dstyle := gen.dungeons.style_at(cell)
		if dstyle == "cave" or dstyle == "corrupted_oasis":
			# Caves, mines, and corrupted_oasis (MineWalls): black under the rock, dirt or golden sand on the floor.
			if tile == WorldGenerator.Tile.VOID or tile == WorldGenerator.Tile.WALL or tile == WorldGenerator.Tile.ROCK:
				return MINE_BLACK
			if dstyle == "corrupted_oasis":
				return desert_sand_tile(cell) if _rendered else _pick(DIRT, r)
			return _tp(MINE_FLOOR, Vector2i(cell.x, cell.y))
	if Upstairs.is_upstairs(cell) and _rendered:
		return _pick(FLOOR, r) if tile == WorldGenerator.Tile.FLOOR else _tp(COBBLE, cell)  # floorboards, stone walls cut away
	if tile == WorldGenerator.Tile.VOID and Dungeons.is_dungeon(cell):
		return _tp(ROAD_DIRT, cell) if _rendered else _pick(DIRT, r)  # cave floor drawn on under the rim (CaveEdges cuts it)
	if _rendered and (tile == WorldGenerator.Tile.BUILDING or tile == WorldGenerator.Tile.FLOOR) and in_building(gen, cell):
		return FLOOR[posmod(cell.x + cell.y, 2)]  # every cell of a building's footprint, wall line included: floor, never grass, dirt or paving
	if _rendered and tile == WorldGenerator.Tile.BUILDING:
		var tn: SettlementTown = gen.town if gen.town.contains(cell) else gen.pois.built_city_town_at(cell)
		if tn != null and tn.paved_props.has(cell):
			var pg := paving_grade(gen, cell)
			return _tp(ROAD_DIRT, cell) if pg < 0 else _tp(_grade_list(pg), cell)  # under a fountain or stall: paving (a village: its lane earth), not bare earth
	if _rendered and _plantable(tile):
		var pc := plant_at(gen, cell)
		if pc > 0:
			if island_at(gen, cell) == 1:
				return _pick(GRASS, r)  # the island's lawn runs to the kerb: grass and carpet like its inner cells; IslandKerb draws the paving outside the curve
			return _pick(GRASS, r)  # garden ground and islands (open cities). (BARE earth patches are lawn too: dirt under the short carpet showed as dark rectangular blotches)
	if Dungeons.is_dungeon(cell) and gen.dungeons.style_at(cell) == "corrupted_oasis":
		if mine_ready and not MineWalls.index().is_empty() and (tile == WorldGenerator.Tile.VOID or tile == WorldGenerator.Tile.WALL or tile == WorldGenerator.Tile.ROCK):
			return MINE_BLACK
		return desert_sand_tile(cell) if _rendered else _pick(DIRT, r)
	match tile:
		WorldGenerator.Tile.WATER, WorldGenerator.Tile.MARSH:  # (marsh: for now the swamp's own water; real marsh art comes through the art ladder)
			if _rendered:
				if WaterView.active:
					return (WATER_SWAMP if gen.biome_at(cell) == WorldGenerator.Biome.SWAMP else WATER_BED)[posmod(cell.x, 3) + 3 * posmod(-cell.y, 2)]  # a bed: WaterView draws the water over it (the swamp's is dark, not the pale lakebed sand that shows at the water's thin edge)
				return _pick(WATER_SWAMP if gen.biome_at(cell) == WorldGenerator.Biome.SWAMP else WATER_LIGHT, r)
			return _pick(WATER, r)
		WorldGenerator.Tile.ROAD:
			if _rendered:
				match road_style(gen, cell):
					ROAD_STREET:
						return street_paving(gen, cell)  # setts by district (a village: lanes)
					ROAD_TRADE:
						return trade_paving(gen, cell)  # market setts on trade roads
				if trail_cell(gen, cell):
					return trail_ground(gen, cell)
				return _tp(ROAD_DIRT, cell)  # alleys, the mine lane and paths: beaten earth
			return _pick(DIRT, r)
		WorldGenerator.Tile.FLOOR:
			return _pick(FLOOR, r) if _rendered else _pick(DIRT, r)
		WorldGenerator.Tile.BUILDING when gen.interiors.tile_override(cell) == WorldGenerator.Tile.BUILDING:
			return _pick(FLOOR, r) if _rendered else _pick(DIRT, r)  # the floor under indoor furniture (14.4)
		WorldGenerator.Tile.SAND when _rendered and WaterView.active and gen.biome_at(cell) == WorldGenerator.Biome.MEADOW and field_tile(gen, cell) == NONE and not gen.town.contains(cell) and not gen.is_quarry(cell) and not (gen.is_finite_continent() and gen.continent.is_beach(cell)):
			return _pick(GRASS, r)  # a meadow bank is grass under its carpet; the sand rim is the coast's (GroundBlend paints it from CoastField)
		WorldGenerator.Tile.SAND when _rendered and field_tile(gen, cell) == NONE:
			if (gen.biome_at(cell) == WorldGenerator.Biome.DESERT or (gen.is_finite_continent() and gen.continent.is_beach(cell))) and not gen.is_quarry(cell):
				return desert_sand_tile(cell)
			return _pick(SHORE_SAND if gen.biome_at(cell) in SAND_BIOMES and not gen.is_quarry(cell) else DIRT, r)
		WorldGenerator.Tile.BUILDING when _rendered and gen.biome_at(cell) == WorldGenerator.Biome.DESERT and ((gen.desert_oases != null and gen.desert_oases.ruin_blocks(cell)) or String(gen.pois.poi_at(cell).get("type", "")) == "corrupted_oasis"):
			return desert_sand_tile(cell)
		WorldGenerator.Tile.BUILDING when _rendered and Dungeons.is_dungeon(cell) and gen.dungeons.style_at(cell) == "swamp_cave":
			return _tp(ROAD_DIRT, cell)
		WorldGenerator.Tile.BUILDING, WorldGenerator.Tile.WALL when _rendered and _stone_ground(gen, cell):
			return _tp(COBBLE, cell)  # the castle's wall-walk, its keep's foot and the city walls: stone of the castle grade, not wood chips
		WorldGenerator.Tile.SAND, WorldGenerator.Tile.BUILDING, WorldGenerator.Tile.WALL, WorldGenerator.Tile.ROCK:
			return _pick(DIRT, r)
	# Settled land is plain grass well inside; toward its edge the surrounding biome's own
	# ground (dirt, wet grass...) mixes in more and more, so it fades into the wild.
	var here := gen.pois.poi_at(cell)
	var settled := false
	var f := 1.0
	if gen.town.contains(cell):
		settled = true
		f = gen.town.feather(cell)
	elif not here.is_empty():
		if String(here.get("type", "")) == "swamp_grotto" or String(here.get("type", "")) == "corrupted_oasis" or (gen.biome_at(cell) == WorldGenerator.Biome.SWAMP and not Pois.is_settlement(here)):
			settled = false  # a swamp POI or desert Corrupted Oasis clearing sits in its native ground, not meadow lawn
		elif not bool(here.get("natural_edge", false)):
			settled = true
		elif (here["town"] as SettlementTown).contains(cell):
			settled = true
			f = (here["town"] as SettlementTown).feather(cell)
	if settled and (f >= 1.0 or gen.cell_random(cell, 7) < f):
		return _pick(GRASS, r)
	var biome := gen.biome_at(cell)
	if biome == WorldGenerator.Biome.SWAMP:
		return _pick(WET_GRASS, r)
	if biome == WorldGenerator.Biome.DESERT:
		if _rendered:
			return desert_sand_tile(cell)  # seamless 3x2 torus sand reusing existing SHORE_SAND (oasis turf blends softly over it!)
		return _pick(DIRT, r)
	if gen.cell_random(cell, 5) < BIOME_DIRT_SHARE.get(biome, 0.0):
		return _pick(DIRT, r)
	return _pick(GRASS, r)


## Ground kind of a cell for GroundBlend (NONE under buildings and walls, which keep
## hard edges, and when the old sheet is in use).
static func ground_kind(gen: WorldGenerator, cell: Vector2i, tile: int) -> int:
	if not _rendered:
		return GroundBlend.NONE
	if WaterView.active and (tile == WorldGenerator.Tile.WATER or tile == WorldGenerator.Tile.MARSH):
		return GroundBlend.WATER  # (its coast and fringes as ever; WaterView draws the water over the same line)
	if gen.biome_at(cell) == WorldGenerator.Biome.DESERT and not Dungeons.is_dungeon(cell) and not Upstairs.is_upstairs(cell):
		if tile == WorldGenerator.Tile.BUILDING and ((gen.desert_oases != null and gen.desert_oases.ruin_blocks(cell)) or String(gen.pois.poi_at(cell).get("type", "")) == "corrupted_oasis"):
			return GroundBlend.DESERT_SAND
		if tile == WorldGenerator.Tile.GRASS or tile == WorldGenerator.Tile.TREE or tile == WorldGenerator.Tile.SAND:
			if town_at(gen, cell) == null and not gen.is_quarry(cell):
				return GroundBlend.DESERT_SAND
	match tile:
		WorldGenerator.Tile.TALL_GRASS:
			return GroundBlend.GRASS  # the grass sprites make the meadow (no dark ground patch under them)
		WorldGenerator.Tile.BUILDING, WorldGenerator.Tile.WALL, WorldGenerator.Tile.VOID, WorldGenerator.Tile.FLOOR:
			return GroundBlend.NONE
	if _plantable(tile) and plant_at(gen, cell) > 0 and island_at(gen, cell) != 0:
		return GroundBlend.NONE  # islands keep their clean outline: no ragged fringes in or out
	if tile == WorldGenerator.Tile.ROAD and road_edge(gen, cell):
		return GroundBlend.COBBLE  # (its grass ground lies under the setts' curve: no fringes onto or off it)
	return GroundBlend.kind_of_tile(ground_tile(gen, cell, tile))


## A representative atlas tile for a GroundBlend kind.
static func kind_tile(kind: int) -> Vector2i:
	if WaterView.active and (kind == GroundBlend.WATER or kind == GroundBlend.SWAMP_WATER):
		return WATER_BED[0]  # (the coast paints the bed where WaterView puts the water)
	match kind:
		GroundBlend.GRASS: return GRASS[0]
		GroundBlend.OASIS_TURF: return GRASS[0]
		GroundBlend.WET: return WET_GRASS[0]
		GroundBlend.DIRT: return DIRT[0]
		GroundBlend.SWAMP_WATER: return WATER_SWAMP[0]
		GroundBlend.BANK: return SHORE_SAND[0]
		GroundBlend.DESERT_SAND: return SHORE_SAND[0]
		GroundBlend.ROAD: return ROAD_DIRT[0]
		GroundBlend.COBBLE: return COBBLE[0]
	return WATER_LIGHT[0]  # the voxel water


## Object (tree, rock, grass, decoration) standing on a cell, or NONE.
static func object_tile(gen: WorldGenerator, cell: Vector2i, tile: int) -> Vector2i:
	var r := gen.cell_random(cell, 3)
	if tile == WorldGenerator.Tile.SAND and _rendered:
		var ft := field_tile(gen, cell)
		if ft != NONE:
			return ft
	if _rendered and _plantable(tile):
		var pc := plant_at(gen, cell)
		if pc > 0:
			return plant_object(pc, r)
	match tile:
		WorldGenerator.Tile.TREE:
			# One kind of tree to a stand (pines with pines...), a few strays mixed in.
			var kind := clampf((gen.region_value(cell, 4) - 0.25) / 0.5 + (r - 0.5) * 0.15, 0.0, 0.999)
			var b := gen.biome_at(cell)
			if swamp_ready and b == WorldGenerator.Biome.SWAMP:
				return swamp_cell(swamp_tree_name(gen, cell))
			if b == WorldGenerator.Biome.DESERT:
				if desert_flora_ready:
					var tname := desert_tree_name(gen, cell)
					var resolved := _resolve_desert_flora_key(tname)
					if resolved != "":
						return desert_flora_cell(resolved)
					if tname.begins_with("joshua"):
						return NONE  # gracefully skip until updated 30-model desert_flora.json lands
				return tree_cell(LEAFY_TALL)  # fallback if desert_flora sheet not yet imported
			return tree_cell(_pick_weighted(BIOME_TREES[b], kind))
		WorldGenerator.Tile.BUILDING:
			if desert_ruin_ready and gen.biome_at(cell) == WorldGenerator.Biome.DESERT and gen.desert_oases != null:
				var ru := gen.desert_oases.ruin_anchor_at(cell)
				if not ru.is_empty():
					var rtype := String(ru.get("type", ""))
					if desert_ruin_frames.has(rtype):
						return desert_ruin_cell(rtype)
			return NONE
		WorldGenerator.Tile.WALL:
			if Upstairs.is_upstairs(cell):
				return NONE  # an upper floor's walls are drawn cut away (stone underfoot)
			if Dungeons.is_dungeon(cell) and gen.dungeons.style_at(cell) == "crypt":
				return NONE  # crypt walls are drawn by DungeonKit (Kit v3), not mossy cliffs
			if FortKit.is_available():
				var fp := gen.pois.poi_at(cell)
				if not fp.is_empty() and String(fp.get("type", "")) == "fort" and fp.has("fort_kit"):
					return NONE  # fort walls are drawn by FortKit (Kit v3), not mossy cliffs
			return _pick(CLIFFS, r)  # fort walls: stone blocks
		WorldGenerator.Tile.ROCK:
			return NONE  # mountains are drawn as one surface (MountainMesh), not as tiles
		WorldGenerator.Tile.OUTCROP:
			return _pick(CLIFFS, r)  # a knoll: a grassy-topped block of earth and rock
		WorldGenerator.Tile.TALL_GRASS:
			# Tall grass on every cell of a meadow; towards a neighbour that is not meadow it thins and shortens
			# into the carpet (edge masks, like the long carpet).
			return _tall_tile(gen, cell)
		WorldGenerator.Tile.GRASS, WorldGenerator.Tile.SAND:
			if tile == WorldGenerator.Tile.SAND and beach_props_ready:
				var bname := beach_scatter(gen, cell)
				if bname != "" and beach_props_frames.has(bname):
					return beach_props_cell(bname)
			var biome := gen.biome_at(cell)
			if biome == WorldGenerator.Biome.DESERT:
				if tile == WorldGenerator.Tile.SAND and _rendered and field_tile(gen, cell) != NONE:
					return field_tile(gen, cell)
				if desert_flora_ready:
					var dsc := desert_scatter(gen, cell)
					if String(dsc.get("kind", "")) == "flora":
						var fname := _resolve_desert_flora_key(String(dsc.get("name", "")))
						if fname != "":
							return desert_flora_cell(fname)
				return NONE  # oasis ferns/reeds draw on dedicated sunlit layers; sculpted desert rocks come from desert_flora.png
			if tile == WorldGenerator.Tile.SAND:
				return NONE
			var swamp_open := swamp_ready and biome == WorldGenerator.Biome.SWAMP and not swamp_decor_ok(gen, cell)
			if swamp_open:
				return NONE  # bare turf beside trees, reeds and water: no clutter
			if swamp_ready and biome == WorldGenerator.Biome.SWAMP:
				var lively := swamp_lively(gen, cell)
				if lively != "":
					return swamp_cell(lively)  # clusters of bright, healthy plants among the dark decor
			if gen.region_value(cell, 7) > 0.58 and gen.cell_random(cell, 4) < minf(0.55, BIOME_DECOR_CHANCE[biome] * 3.5):  # bushes and ferns in thickets
				if swamp_ready and biome == WorldGenerator.Biome.SWAMP:
					return swamp_cell(_pick_named(SWAMP_DECOR, r))
				return _pick_weighted(BIOME_DECOR[biome], r)
	return NONE


## The meadow asset a planting code draws (trees, bushes, ferns), or NONE (flowers are an extra object).
static func plant_object(code: int, r: float) -> Vector2i:
	match code:
		SettlementPlanting.BUSH_SMALL: return BUSH_SMALL
		SettlementPlanting.BUSH_BERRY: return BUSH_BERRY
		SettlementPlanting.FERN: return FERN_A if r < 0.5 else FERN_B
		SettlementPlanting.TREE_TALL: return tree_cell(LEAFY_TALL)
		SettlementPlanting.TREE_MID: return tree_cell(LEAFY)
		SettlementPlanting.TREE_BIG: return tree_cell(OAK_BIG)
	return NONE


## Every tile `object_tile` can return, for tests.
static func all_object_tiles() -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	out.append_array(ROCKS)
	out.append_array(CRAGS)
	out.append_array(CLIFFS)
	out.append_array(WATERFALLS)
	out.append_array(DECOR_TILES)
	for at: Vector2i in TREE_SIZES:
		out.append(tree_cell(at))
	return out


## Where a tree (by its old-sheet cell) is in the sheet in use.
static func tree_cell(at: Vector2i) -> Vector2i:
	return RENDERED_TREES[at][0] if _rendered else at


static func _pick(list: Array[Vector2i], r: float) -> Vector2i:
	return list[mini(int(r * list.size()), list.size() - 1)]


static func _pick_weighted(weights: Dictionary, r: float) -> Vector2i:
	var total := 0.0
	for k: Vector2i in weights:
		total += weights[k]
	var x := r * total
	var last := NONE
	for k: Vector2i in weights:
		last = k
		x -= weights[k]
		if x < 0.0:
			return k
	return last


## The sheet with lighter, bluer copies of the water tiles written into WATER_LIGHT's
## cells (keeping each tile's own ripple and shading).
static func _with_light_water(tex: Texture2D) -> Texture2D:
	var img := tex.get_image()
	if img.is_compressed():
		img.decompress()
	img.convert(Image.FORMAT_RGBA8)
	var light := Color("66b0dc")
	for i in WATER.size():
		var from := WATER[i] * CELL
		var to := WATER_LIGHT[i] * CELL
		var lum_sum := 0.0
		var n := 0
		for y in CELL:
			for x in CELL:
				var p := img.get_pixel(from.x + x, from.y + y)
				if p.a > 0.01:
					lum_sum += p.get_luminance()
					n += 1
		var mean := maxf(lum_sum / maxf(1.0, float(n)), 0.01)
		for y in CELL:
			for x in CELL:
				var p := img.get_pixel(from.x + x, from.y + y)
				if p.a <= 0.01:
					continue
				var f := clampf(p.get_luminance() / mean, 0.6, 1.6)
				var c := Color(minf(light.r * pow(f, 1.1), 1.0), minf(light.g * pow(f, 1.1), 1.0), minf(light.b * pow(f, 0.8), 1.0), p.a)
				img.set_pixel(to.x + x, to.y + y, c)
	return ImageTexture.create_from_image(img)


## Which alternative of the object tile to use: tall grass clumps sit off-centre (1..4).
static func object_alt(gen: WorldGenerator, cell: Vector2i, tile: int) -> int:
	if tile == WorldGenerator.Tile.TALL_GRASS:
		return 0
	return 0


# --- Biome overlays and extra objects ---------------------------------------------------------

## Atlas source of the painted extra objects (cacti, bones, sun-bleached rocks, tumbleweed,
## wildflowers), made in code when the tile set is built.
const EXTRA_SOURCE := 2
const EXTRA_H := 96  # each extra object is 64 x 96
const CACTUS_TALL := Vector2i(0, 0)
const CACTUS_ROUND := Vector2i(1, 0)
const BONES := Vector2i(2, 0)
const SUN_ROCK := Vector2i(3, 0)
const TUMBLEWEED := Vector2i(4, 0)
const WILDFLOWERS := Vector2i(5, 0)
const EXTRA_COUNT := 6
const DESERT_DECOR := {CACTUS_TALL: 2.0, CACTUS_ROUND: 2.0, BONES: 1.2, SUN_ROCK: 1.5, TUMBLEWEED: 1.0}


## The overlay grounds on a cell (GroundBlend.OVERLAYS kinds): desert sand, meadow bloom, and
## the tall-grass meadow. None on buildings, walls, floors, water or underground.
static func overlays(gen: WorldGenerator, cell: Vector2i, tile: int) -> Array[int]:
	var out: Array[int] = []
	if not _rendered or Dungeons.is_dungeon(cell):
		return out
	match tile:
		WorldGenerator.Tile.BUILDING, WorldGenerator.Tile.WALL, WorldGenerator.Tile.VOID, WorldGenerator.Tile.FLOOR, WorldGenerator.Tile.WATER, WorldGenerator.Tile.MARSH:
			return out
	var biome := gen.biome_at(cell)
	if tile == WorldGenerator.Tile.SAND and gen.is_finite_continent() and gen.continent.is_beach(cell) and field_tile(gen, cell) == NONE:
		return out  # beach sand stays sand, also where it runs into a city's cleared land (the meadow bloom painted it as lawn)
	if biome == WorldGenerator.Biome.MEADOW and (tile != WorldGenerator.Tile.ROAD or road_edge(gen, cell)):
		out.append(GroundBlend.BLOOM)  # (a trade road's edge cell: grass ground like the grass beside it)
	if biome == WorldGenerator.Biome.DESERT and gen.desert_oases != null and town_at(gen, cell) == null and not gen.is_quarry(cell) \
			and (tile == WorldGenerator.Tile.GRASS or tile == WorldGenerator.Tile.TREE or tile == WorldGenerator.Tile.SAND) \
			and gen.desert_oases.is_oasis_turf(cell):
		out.append(GroundBlend.OASIS_TURF)  # soft sunlit melted oasis turf patches over golden sand (no hard oval cut!)
	if tile == WorldGenerator.Tile.TALL_GRASS and not (reed_ready and biome == WorldGenerator.Biome.SWAMP):
		out.append(GroundBlend.MEADOW)
	return out


## Which atlas source a cell's object comes from (desert flora/ruins, swamp flora, meadow flowers).
static func object_source(gen: WorldGenerator, cell: Vector2i, tile: int) -> int:
	if beach_props_ready and tile == WorldGenerator.Tile.SAND and not (_plantable(tile) and plant_at(gen, cell) > 0):
		var bname := beach_scatter(gen, cell)
		if bname != "" and beach_props_frames.has(bname):
			return BEACH_PROPS_SOURCE
	var biome := gen.biome_at(cell)
	if biome == WorldGenerator.Biome.DESERT:
		if desert_ruin_ready and tile == WorldGenerator.Tile.BUILDING and gen.desert_oases != null:
			var ru := gen.desert_oases.ruin_anchor_at(cell)
			if not ru.is_empty() and desert_ruin_frames.has(String(ru.get("type", ""))):
				return DESERT_RUIN_SOURCE
		if desert_flora_ready and tile == WorldGenerator.Tile.TREE:
			var tname := _resolve_desert_flora_key(desert_tree_name(gen, cell))
			if tname != "":
				return DESERT_FLORA_SOURCE
		if desert_flora_ready and (tile == WorldGenerator.Tile.GRASS or tile == WorldGenerator.Tile.SAND) and not (_plantable(tile) and plant_at(gen, cell) > 0):
			var dsc := desert_scatter(gen, cell)
			if String(dsc.get("kind", "")) == "flora" and _resolve_desert_flora_key(String(dsc.get("name", ""))) != "":
				return DESERT_FLORA_SOURCE
		if _rendered and _plantable(tile) and plant_at(gen, cell) == SettlementPlanting.FLOWERS:
			return EXTRA_SOURCE
		return SOURCE
	if swamp_ready and (tile == WorldGenerator.Tile.TREE or tile == WorldGenerator.Tile.GRASS) and biome == WorldGenerator.Biome.SWAMP \
			and not (_plantable(tile) and plant_at(gen, cell) > 0) and swamp_names.has(object_tile(gen, cell, tile)):
		return SWAMP_SOURCE  # the swamp's own trees and decor (tools/blender/swamp_flora.py)
	if _rendered and _plantable(tile) and plant_at(gen, cell) == SettlementPlanting.FLOWERS:
		return EXTRA_SOURCE  # a flower bed in an open city's garden or island
	return SOURCE


## The extra object for a cell whose object_source is EXTRA_SOURCE.
static func extra_object(gen: WorldGenerator, cell: Vector2i) -> Vector2i:
	if plant_at(gen, cell) == SettlementPlanting.FLOWERS:
		return WILDFLOWERS
	if gen.biome_at(cell) == WorldGenerator.Biome.MEADOW:
		return WILDFLOWERS
	return _pick_weighted(DESERT_DECOR, gen.cell_random(cell, 3))


static func _extra_source() -> TileSetAtlasSource:
	var img := Image.create(CELL * EXTRA_COUNT, EXTRA_H, false, Image.FORMAT_RGBA8)
	img.fill(Color(0, 0, 0, 0))
	ExtraArt.paint(img, CELL, EXTRA_H)  # pixel art painted in code: scaled up (nearest) to the sheet's scale
	var ec := cell_px()
	var eh := roundi(EXTRA_H * sheet_scale())
	if ec != CELL:
		img.resize(ec * EXTRA_COUNT, eh, Image.INTERPOLATE_NEAREST)
	var src := TileSetAtlasSource.new()
	src.texture = ImageTexture.create_from_image(img)
	src.texture_region_size = Vector2i(ec, eh)
	for i in EXTRA_COUNT:
		var at := Vector2i(i, 0)
		src.create_tile(at)
		src.get_tile_data(at, 0).texture_origin = Vector2i(0, eh / 2 - tile_px().y / 2)
	return src


## How tall the grass grows on a meadow cell: 0 ankle (the edge) up to 4 waist (the middle),
## from how much meadow lies within two cells.
static func meadow_level(gen: WorldGenerator, cell: Vector2i) -> int:
	var n := 0
	for dy in range(-2, 3):
		for dx in range(-2, 3):
			if gen.tile_at(cell + Vector2i(dx, dy)) == WorldGenerator.Tile.TALL_GRASS:
				n += 1
	if n >= 21:
		return 4
	if n >= 17:
		return 3
	if n >= 12:
		return 2
	if n >= 7:
		return 1
	return 0


## The front half of a tall meadow grass cell (drawn over whoever stands in it), or NONE.
static func front_tile(gen: WorldGenerator, cell: Vector2i, tile: int) -> Vector2i:
	if tile != WorldGenerator.Tile.TALL_GRASS:
		return NONE
	var back := object_tile(gen, cell, tile)
	if back == NONE:
		return NONE
	return back + Vector2i(1, 0)


# --- Voxel grass carpet (tools/blender/render_grass.py) -----------------------------------------

## Atlas source of the grass carpet: one row of 64 x 64 tiles laid over every grassy cell, so the
## ground is ankle-deep voxel grass (with flowers here and there) as in the approved mock-ups.
const GRASS_SOURCE := 3
const GRASS_SHEET := "res://assets/rendered/grass.png"
## grass.png holds the carpet cells in index order, GRASS_COLS to a row (4096 px wide at 128 px cells: phone GPUs
## guarantee 4096). Everything that addresses the sheet goes through grass_cell(index); new kinds append.
const GRASS_COLS := 32


## The atlas cell of grass index `i` (the index the V4_* / SWAMP_* constants and the sheet composers count in).
static func grass_cell(i: int) -> Vector2i:
	return Vector2i(i % GRASS_COLS, i / GRASS_COLS)


## The grass index of an atlas cell (the inverse of grass_cell).
static func grass_index(at: Vector2i) -> int:
	return at.y * GRASS_COLS + at.x
const GRASS_PLAIN := [0, 1, 2, 3, 4, 5, 11]  # ankle high
const GRASS_SPARSE := [12, 13, 14, 15]  # thin, beside paths, roads and water
const GRASS_SHORT := [16, 17, 18, 19, 20, 21]
const GRASS_LONG := [22, 23, 24, 25, 26, 27]  # shin high
const GRASS_FLOWERS := [6, 7, 8, 9, 10]
## Swamp carpets (tools/blender/render_swamp.py): each covers its whole cell (no bare ground).
const GRASS_SWAMP_MOSS := [28, 29, 30]
const GRASS_SWAMP_MARSH := [31, 32, 33]  # sedge and cattails: along swamp water
const GRASS_SWAMP_BOG := [34, 35, 36]  # moss, mushrooms and a fallen twig
const GRASS_SWAMP_MUD := [37, 38, 39]  # muddy bog with puddles


## The swamp carpet for a cell (tools/blender/ground_v8_swamp.py, columns 154+ of grass.png (after the short-carpet sheets 82-153): turf 154-162 (P=3), mossy mud bank 163-166 (P=2); variant by _v4_phase).
## One lumpy mottled turf; mud only on the bank beside water (it steps up into moss).
const SWAMP_BANK_FIRST := 163  # grass index of the mossy mud bank's first variant: GroundBlend's rim colour on swamp coasts


static func swamp_bank_ready() -> bool:
	return _rendered and ResourceLoader.exists(GRASS_SHEET)


const SWAMP_CARPET_FIRST := 154  # first swamp column of grass.png (the swamp turf does not sway)
static func swamp_carpet(gen: WorldGenerator, cell: Vector2i) -> Vector2i:
	var wet := false
	for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
		var wt := gen.tile_at(cell + d)
		if wt == WorldGenerator.Tile.WATER or wt == WorldGenerator.Tile.MARSH:
			wet = true
	if wet:
		return grass_cell(SWAMP_BANK_FIRST + _v4_phase(cell, 2))  # the mud bank is a P=2 torus: 4 variants
	return grass_cell(SWAMP_CARPET_FIRST + _v4_phase(cell, 3))


## The tall meadow grass: double-height cells, back and front halves sorted behind and in front of whoever stands in them.
static func _tall_source(sheet: String = TALL_SHEET) -> TileSetAtlasSource:
	var src := TileSetAtlasSource.new()
	src.texture = load(sheet) as Texture2D
	src.texture_region_size = Vector2i(cell_px(), cell_px())
	var rows := src.texture.get_height() / (2 * cell_px())  # (slots in a block)
	for slot in rows:
		for col in src.texture.get_width() / cell_px():
			var at := Vector2i(col, slot * 2)
			src.create_tile(at, Vector2i(1, 2))
			var td := src.get_tile_data(at, 0)
			td.texture_origin = Vector2i(0, cell_px() - tile_px().y / 2)
			td.y_sort_origin = -GRASS_SORT if col % 2 == 0 else GRASS_SORT
	return src


static func _grass_source() -> TileSetAtlasSource:
	var src := TileSetAtlasSource.new()
	src.texture = load(GRASS_SHEET) as Texture2D
	src.texture_region_size = Vector2i(cell_px(), cell_px())
	var cols := src.texture.get_width() / cell_px()
	var rows := src.texture.get_height() / cell_px()
	for y in rows:
		for x in cols:
			var at := Vector2i(x, y)
			src.create_tile(at)
			src.get_tile_data(at, 0).texture_origin = Vector2i(0, cell_px() / 2 - tile_px().y / 2)
	return src


# --- Ground v4 preview (tools/blender/ground_v4*.py): variants by cell (x mod P, -y mod P), long-grass edge masks ---
const V4_SHORT := 28
const V4_FLOWER := 37
const V4_LONG := 46
const V4_MASK_SLOT := {0: 0, 1: 1, 2: 2, 4: 3, 8: 4, 5: 5, 6: 6, 9: 7, 10: 8}


static func _v4_phase(cell: Vector2i, p: int) -> int:
	return posmod(cell.x, p) + p * posmod(-cell.y, p)  # (game +y is the render's -y)


## Grass kept short: the hero's land, and a little clearing round each wild plant so it can be seen.
static func _kept_short(gen: WorldGenerator, cell: Vector2i) -> bool:
	if gen.hero_lot.has_point(cell):
		return true
	for dy in range(-1, 2):
		for dx in range(-1, 2):
			if Foraging.plant_at(gen, cell + Vector2i(dx, dy)) != "":
				return true
	return false


static func _v4_is_long(gen: WorldGenerator, cell: Vector2i) -> bool:
	if _kept_short(gen, cell):
		return false
	var t := gen.tile_at(cell)
	if t != WorldGenerator.Tile.GRASS and t != WorldGenerator.Tile.TALL_GRASS and t != WorldGenerator.Tile.TREE:
		return false
	if _meadow_open(gen, cell):
		return true  # open meadow is all long grass (flower drifts are long grass with flowers on top)
	return gen.region_value(cell, 8) + (gen.cell_random(cell, 12) - 0.5) * 0.06 > 0.6


## Open meadow: a meadow cell away from towns, gardens and the short grass that edges paths, roads and water
## (owner, 2026-11-30: no short-grass patches in the open meadow).
static func _meadow_open(gen: WorldGenerator, cell: Vector2i) -> bool:
	if gen.biome_at(cell) != WorldGenerator.Biome.MEADOW or gen.town.contains(cell):
		return false
	if _plantable(gen.tile_at(cell)) and plant_at(gen, cell) > 0:
		return false
	for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
		var t := gen.tile_at(cell + d)
		if t == WorldGenerator.Tile.ROAD or t == WorldGenerator.Tile.WATER or t == WorldGenerator.Tile.MARSH or t == WorldGenerator.Tile.FLOOR:
			return false
	return true


static func _tall_tile(gen: WorldGenerator, cell: Vector2i) -> Vector2i:
	if not tall_ready:
		return NONE
	var slot := 0  # 0-15: edge masks (a neighbour that is not tall grass flags its edge); 16-19: a concave corner
	for e: Array in [[Vector2i(-1, 0), 1], [Vector2i(1, 0), 2], [Vector2i(0, 1), 4], [Vector2i(0, -1), 8]]:
		if gen.tile_at(cell + (e[0] as Vector2i)) != WorldGenerator.Tile.TALL_GRASS:
			slot |= int(e[1])
	if slot == 0:
		# no lower edge neighbour: a lower diagonal one rounds that corner (render corners: (-,-), (+,-), (-,+), (+,+); game y is the render's -y)
		for k in 4:
			var d := Vector2i([-1, 1, -1, 1][k], -[-1, -1, 1, 1][k])
			if gen.tile_at(cell + d) != WorldGenerator.Tile.TALL_GRASS:
				slot = 16 + k
				break
	return fold_tall(Vector2i(_v4_phase(cell, 2) * 2, slot * 2), TALL_PER)


## Swamp reeds: they stand mostly IN the shallows (water cells touching the bank, a few one cell further out), with only a
## few clumps on the bank itself; none in open water. Water cells use the moss-free rows of the sheet (REED_WATER_ROWS).
static func is_reed(gen: WorldGenerator, cell: Vector2i) -> bool:
	if not reed_ready or gen.biome_at(cell) != WorldGenerator.Biome.SWAMP:
		return false
	var t := gen.tile_at(cell)
	if _is_wet_tile(t):
		if not _reed_ok_site(gen, cell):
			return false
		if _reed_seed(gen, cell):
			return true
		for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			if _is_wet_tile(gen.tile_at(cell + d)) and _reed_seed(gen, cell + d) and gen.cell_random(cell, 71) < 0.3:
				return true  # a clump spills over to some neighbouring shallows: thick patches, not single stalks
		return false
	if not _reed_land(gen, cell):
		return false
	return _reed_seed(gen, cell)


static func _reed_land(gen: WorldGenerator, cell: Vector2i) -> bool:
	var t := gen.tile_at(cell)
	if t != WorldGenerator.Tile.GRASS and t != WorldGenerator.Tile.TALL_GRASS and t != WorldGenerator.Tile.SAND:
		return false
	return _reed_ok_site(gen, cell)


static func _reed_ok_site(gen: WorldGenerator, cell: Vector2i) -> bool:
	return not gen.town.contains(cell) and gen.pois.poi_at(cell).is_empty() and not Dungeons.is_dungeon(cell)


## The swamp's water is mostly MARSH (knee-deep, wadeable) at play scale, WATER only for lakes and rivers.
static func _is_wet_tile(t: int) -> bool:
	return t == WorldGenerator.Tile.WATER or t == WorldGenerator.Tile.MARSH


static func _is_land_tile(t: int) -> bool:
	return t == WorldGenerator.Tile.GRASS or t == WorldGenerator.Tile.TALL_GRASS or t == WorldGenerator.Tile.SAND


## Water cells touching the bank: 1; the next ring of shallows: 2; land: 0 (distance to land in cells, up to 2; 3 = open water).
static func _reed_shore_ring(gen: WorldGenerator, cell: Vector2i) -> int:
	for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
		if _is_land_tile(gen.tile_at(cell + d)):
			return 1
	for d: Vector2i in [Vector2i(1, 1), Vector2i(-1, 1), Vector2i(1, -1), Vector2i(-1, -1)]:
		if _is_land_tile(gen.tile_at(cell + d)):
			return 1
	for d: Vector2i in [Vector2i(2, 0), Vector2i(-2, 0), Vector2i(0, 2), Vector2i(0, -2)]:
		if _is_land_tile(gen.tile_at(cell + d)):
			return 2
	return 3


static func _reed_seed(gen: WorldGenerator, cell: Vector2i) -> bool:
	if gen.biome_at(cell) != WorldGenerator.Biome.SWAMP:
		return false
	if _is_wet_tile(gen.tile_at(cell)):
		var ring := _reed_shore_ring(gen, cell)
		if ring == 3:
			return false
		return gen.cell_random(cell, 70) < (0.72 if ring == 1 else 0.2)
	if not _reed_land(gen, cell):
		return false
	var wet := false
	for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
		var wt := gen.tile_at(cell + d)
		if wt == WorldGenerator.Tile.WATER or wt == WorldGenerator.Tile.MARSH:
			wet = true
	return gen.cell_random(cell, 70) < (0.15 if wet else 0.015)


## swamp_reeds.png holds one 256 px row per RENDERED edge mask: rows 0-8 on land (with moss), rows 9-17 in water (no moss).
## Masks that were never rendered share the row of the nearest rendered one (drop edge bits; the four concave-corner slots 16-19 use the
## interior tile), so no row is stored twice. Index = slot (0-15 edge bits, 16-19 concave corner).
const REED_WATER_ROWS := 9
const REED_ROW_OF_SLOT: Array[int] = [0, 1, 2, 2, 3, 4, 5, 5, 6, 7, 8, 8, 6, 6, 6, 6, 0, 0, 0, 0]
## The reed tile (back half; the front is +1 column) of a cell, or NONE. Same slots as the tall meadow grass: edges towards non-reed neighbours thin out.
static func reed_tile(gen: WorldGenerator, cell: Vector2i) -> Vector2i:
	if not is_reed(gen, cell):
		return NONE
	var slot := 0
	for e: Array in [[Vector2i(-1, 0), 1], [Vector2i(1, 0), 2], [Vector2i(0, 1), 4], [Vector2i(0, -1), 8]]:
		if not is_reed(gen, cell + (e[0] as Vector2i)):
			slot |= int(e[1])
	if slot == 0:
		for k in 4:
			var d := Vector2i([-1, 1, -1, 1][k], -[-1, -1, 1, 1][k])
			if not is_reed(gen, cell + d):
				slot = 16 + k
				break
	if _is_wet_tile(gen.tile_at(cell)):
		slot = REED_ROW_OF_SLOT[slot] + REED_WATER_ROWS
	else:
		slot = REED_ROW_OF_SLOT[slot]
	return fold_tall(Vector2i(_v4_phase(cell, 2) * 2, slot * 2), REED_PER)


const V4_SHORTM := 82
const SHORTM_SLOT := {1: 0, 2: 1, 4: 2, 8: 3, 5: 4, 6: 5, 9: 6, 10: 7}


## Short carpet beside paving: the blades thin out and shorten over the cell towards each side that meets a street.
static func _short_tile(gen: WorldGenerator, cell: Vector2i) -> Vector2i:
	var m := 0
	for e: Array in [[Vector2i(-1, 0), 1], [Vector2i(1, 0), 2], [Vector2i(0, 1), 4], [Vector2i(0, -1), 8]]:
		if gen.tile_at(cell + (e[0] as Vector2i)) == WorldGenerator.Tile.ROAD:
			m |= int(e[1])
	while m != 0 and not SHORTM_SLOT.has(m):
		m &= m - 1
	if m == 0:
		return grass_cell(V4_SHORT + _v4_phase(cell, 3))
	return grass_cell(V4_SHORTM + int(SHORTM_SLOT[m]) * 9 + _v4_phase(cell, 3))


static func _v4_long_tile(gen: WorldGenerator, cell: Vector2i) -> Vector2i:
	var m := 0
	for e: Array in [[Vector2i(-1, 0), 1], [Vector2i(1, 0), 2], [Vector2i(0, 1), 4], [Vector2i(0, -1), 8]]:
		if not _v4_is_long(gen, cell + (e[0] as Vector2i)):
			m |= int(e[1])
	while not V4_MASK_SLOT.has(m):
		m &= m - 1  # no 3-edge cells yet: drop edges until a rendered mask fits
	return grass_cell(V4_LONG + int(V4_MASK_SLOT[m]) * 4 + _v4_phase(cell, 2))


## The grass carpet tile for a cell, or NONE where the ground isn't grassy.
static func grass_tile(gen: WorldGenerator, cell: Vector2i, tile: int) -> Vector2i:
	if not _rendered or not ResourceLoader.exists(GRASS_SHEET):
		return NONE
	if cell == gen.hero_doorstep:
		return NONE  # (nothing grows over the hero's front steps)
	if (tile == WorldGenerator.Tile.GRASS or tile == WorldGenerator.Tile.TREE) and _kept_short(gen, cell):
		return _short_tile(gen, cell)
	if tile == WorldGenerator.Tile.SAND and gen.is_finite_continent() and gen.continent.is_beach(cell) and field_tile(gen, cell) == NONE and not gen.town.contains(cell):
		return NONE
	if tile == WorldGenerator.Tile.ROAD and road_edge(gen, cell):
		return NONE if gen.biome_at(cell) == WorldGenerator.Biome.DESERT else grass_cell(V4_SHORT + _v4_phase(cell, 3))  # a trade road's edge cell: short grass, the setts drawn over it
	if gen.biome_at(cell) == WorldGenerator.Biome.SWAMP and not Dungeons.is_dungeon(cell) and not Upstairs.is_upstairs(cell):
		match tile:
			WorldGenerator.Tile.GRASS, WorldGenerator.Tile.TALL_GRASS, WorldGenerator.Tile.TREE, WorldGenerator.Tile.SAND, WorldGenerator.Tile.OUTCROP:
				var sw_poi := gen.pois.poi_at(cell)
				if not gen.town.contains(cell) and not Pois.is_settlement(sw_poi):
					return swamp_carpet(gen, cell)  # every swamp cell (and any non-settlement POI clearing: camp, shrine, grotto...) is mossy or marshy
	if _plantable(tile) and in_building(gen, cell):
		return NONE  # (a building's floor runs right up to its walls: no lawn inside them)
	var planted := 0
	if _plantable(tile):
		planted = plant_at(gen, cell)
	if tile == WorldGenerator.Tile.SAND and gen.biome_at(cell) == WorldGenerator.Biome.MEADOW and field_tile(gen, cell) == NONE and not gen.town.contains(cell):
		var near_water := false  # a meadow bank: bare beside the water, lawn on the rest of the band (bare, it showed turf diamonds with sand lines)
		for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			var wt := gen.tile_at(cell + d)
			if wt == WorldGenerator.Tile.WATER or wt == WorldGenerator.Tile.MARSH:
				near_water = true
		return NONE if (near_water and not WaterView.active) else grass_cell(V4_LONG + _v4_phase(cell, 2))
	if tile != WorldGenerator.Tile.GRASS and tile != WorldGenerator.Tile.TALL_GRASS and tile != WorldGenerator.Tile.TREE and planted == 0:
		return NONE
	var biome := gen.biome_at(cell)
	if biome == WorldGenerator.Biome.DESERT:
		return NONE  # desert oasis turf draws on its own warm sunlit OasisGrass layer (see oasis_grass_tile)
	var gk := GroundBlend.kind_of_tile(ground_tile(gen, cell, tile))
	if gk != GroundBlend.GRASS and tile == WorldGenerator.Tile.GRASS:
		# dirt and paths stay bare, and so does the bank right at the water; the rest of a bank band is lawn
		var at_water := gk != GroundBlend.BANK and gk != GroundBlend.PEBBLE
		for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			var wt := gen.tile_at(cell + d)
			if wt == WorldGenerator.Tile.WATER or wt == WorldGenerator.Tile.MARSH:
				at_water = true
		if at_water:
			return NONE
		return grass_cell(V4_LONG + _v4_phase(cell, 2))
	# Thin grass along paths, roads and water, so their soft edges show through.
	for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
		var t := gen.tile_at(cell + d)
		if t == WorldGenerator.Tile.ROAD or t == WorldGenerator.Tile.WATER or t == WorldGenerator.Tile.MARSH or t == WorldGenerator.Tile.FLOOR:
			return _short_tile(gen, cell)
	if planted > 0:  # a tended garden: short, even grass (flowers are the planting's)
		# one even short lawn: the same tufts everywhere, a slightly fuller one in broad soft patches
		return _short_tile(gen, cell)
	if town_at(gen, cell) != null:
		return _short_tile(gen, cell)  # inside a settlement the lawn is one even short grass (long swathes showed as dark diamond blotches beside the houses)
	# The grass grows in swathes of one length (short, ankle, shin), shading into each other.
	var length := gen.region_value(cell, 8) + (gen.cell_random(cell, 12) - 0.5) * 0.06
	var open := biome == WorldGenerator.Biome.MEADOW and _meadow_open(gen, cell)
	if length < 0.42:
		return _v4_long_tile(gen, cell) if open else grass_cell(V4_SHORT + _v4_phase(cell, 3))  # open meadow: never short patches
	if length > 0.6:
		return _v4_long_tile(gen, cell)
	# Flowers grow in drifts, each drift mostly one colour; only a few strays elsewhere.
	if biome == WorldGenerator.Biome.MEADOW:
		var drift := gen.region_value(cell, 5)
		var lush := 0.62
		var r := gen.cell_random(cell, 9)
		if (drift > lush and r < 0.55) or r < 0.008:
			var hue := clampf((gen.region_value(cell, 6) - 0.25) / 0.5, 0.0, 0.999)
			if r < 0.1:
				hue = gen.cell_random(cell, 11)  # a stray of another colour now and then
			return grass_cell(V4_FLOWER + _v4_phase(cell, 3))
	if open:
		return _v4_long_tile(gen, cell)
	return grass_cell(V4_SHORT + _v4_phase(cell, 3))


## The farm-field tile for a cell of a town's or village's fields (one crop to a field, furrows one
## way, two variants), or NONE.
static func field_tile(gen: WorldGenerator, cell: Vector2i) -> Vector2i:
	var f: Variant = gen.town.field_cells.get(cell)
	if f == null:
		var p := gen.pois.poi_at(cell)
		if not p.is_empty() and p.get("town") != null:
			f = (p["town"] as SettlementTown).field_cells.get(cell)
	if f == null:
		return NONE
	var a: Array = f
	return Vector2i(int(a[0]) * 4 + (2 if bool(a[1]) else 0) + int(a[2]), 14)


# --- Swamp flora (tools/blender/swamp_flora.py, packed by swamp_flora_sheet.py) ---------------------
## Trees, stumps, logs and plants of the swamp: one sheet of whole-cell tiles of different sizes, each with the
## pixel of its ground point (the cell centre) in swamp_flora.json. Tile.TREE cells in the swamp draw one of
## SWAMP_TREES (blocking as before), grass thickets one of SWAMP_DECOR (never blocking).
const SWAMP_SHEET := "res://assets/rendered/swamp_flora.png"
const SWAMP_JSON := "res://assets/rendered/swamp_flora.json"
const SWAMP_SOURCE := 5
const SWAMP_TREES := {"cypress_a": 1.0, "cypress_b": 1.0, "twisted_a": 1.0, "twisted_b": 1.0, "sapling_a": 1.0, "sapling_b": 1.0}  # (the pick is swamp_tree_name)
const SWAMP_DECOR := {
	"cattails": 1.5, "reeds": 1.5, "fern": 1.5, "moss_mound": 1.3, "log": 1.0, "stump": 0.8,
	"bog_flower": 0.5, "glow_mushroom": 0.3, "glow_reed": 0.3,
}  # (the glowing ones are sparse accents; SwampGlow lights them at night)
## Bright, healthy plants (ferns, fiddleheads, lime moss, broadleaf, flowers) that stand in clusters of 2-5 on
## swamp GRASS cells, against the dark dead decor of SWAMP_DECOR. Never blocking; seeded hashes only.
const SWAMP_LIVELY := {
	"fern_b1": 1.4, "fern_b2": 1.0, "fern_b3": 1.2, "fiddlehead": 0.8, "lime_moss_a": 0.9, "lime_moss_b": 0.9,
	"bog_leaf": 1.0, "flowers_yellow": 0.5, "flowers_white": 0.5,
}
const SWAMP_CLUSTER_BLOCK := 5  # cells; at most one cluster (a 3x3 patch, thinned) per block
const SWAMP_OPEN_CHANCE := 0.22  # of swamp grass cells keep no decor at all
const SWAMP_CLUSTER_CHANCE := 0.8  # of blocks hold a cluster
const SWAMP_CLUSTER_FILL := 0.42  # chance of each of the 8 cells round a cluster's centre
static var swamp_ready := false
static var swamp_frames := {}  # name -> {"cell": Vector2i, "size": Vector2i, "ground": Vector2i}
static var swamp_names := {}  # atlas cell -> name


static func _load_swamp_frames() -> bool:
	swamp_frames.clear()
	swamp_names.clear()
	if not (ResourceLoader.exists(SWAMP_SHEET) and FileAccess.file_exists(SWAMP_JSON)):
		return false
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(SWAMP_JSON))
	if not (data is Dictionary) or not (data as Dictionary).has("frames"):
		return false
	for name: String in data["frames"]:
		var f: Dictionary = data["frames"][name]
		var cell := Vector2i(int(f["cell"][0]), int(f["cell"][1]))
		swamp_frames[name] = {"cell": cell, "size": Vector2i(int(f["size"][0]), int(f["size"][1])), "ground": Vector2i(int(f["ground"][0]), int(f["ground"][1]))}
		swamp_names[cell] = name
	return true


static func swamp_cell(name: String) -> Vector2i:
	return swamp_frames[name]["cell"]


static func _swamp_source() -> TileSetAtlasSource:
	var src := TileSetAtlasSource.new()
	src.texture = load(SWAMP_SHEET) as Texture2D
	src.texture_region_size = Vector2i(cell_px(), cell_px())
	for name: String in swamp_frames:
		var f: Dictionary = swamp_frames[name]
		var size: Vector2i = f["size"]
		src.create_tile(f["cell"], size)
		# The tile's picture is drawn so that its ground pixel lands on the cell centre.
		src.get_tile_data(f["cell"], 0).texture_origin = Vector2i(f["ground"]) - size * cell_px() / 2
	return src


## Which swamp tree a TREE cell draws: ~25% cypress, 35% twisted, 40% sapling, but a big cypress only where no other
## cypress candidate of higher priority stands within SWAMP_CYPRESS_GAP cells (the others become twisted or saplings),
## so the cypresses stand apart with open ground between. Seeded hashes only; the cell stays a blocking TREE.
const SWAMP_CYPRESS_GAP := 3


static func _swamp_cypress_roll(gen: WorldGenerator, cell: Vector2i) -> bool:
	return gen.cell_random(cell, 21) < 0.25


static func swamp_tree_name(gen: WorldGenerator, cell: Vector2i) -> String:
	var v := "a" if gen.cell_random(cell, 23) < 0.5 else "b"
	if _swamp_cypress_roll(gen, cell):
		var mine := gen.cell_random(cell, 22)
		var apart := true
		for dy in range(-SWAMP_CYPRESS_GAP, SWAMP_CYPRESS_GAP + 1):
			for dx in range(-SWAMP_CYPRESS_GAP, SWAMP_CYPRESS_GAP + 1):
				if dx == 0 and dy == 0:
					continue
				var c := cell + Vector2i(dx, dy)
				if not _swamp_cypress_roll(gen, c) or gen.tile_at(c) != WorldGenerator.Tile.TREE:
					continue
				var theirs := gen.cell_random(c, 22)
				if theirs > mine or (theirs == mine and (c.x > cell.x or (c.x == cell.x and c.y > cell.y))):
					apart = false
					break
			if not apart:
				break
		if apart:
			return "cypress_" + v
	return ("twisted_" if gen.cell_random(cell, 24) < 0.47 else "sapling_") + v


## Decor and plant clusters keep off cells next to trees, off reed cells and off the wet bank, so open turf shows between the clumps.
static func swamp_decor_ok(gen: WorldGenerator, cell: Vector2i) -> bool:
	if gen.cell_random(cell, 910) < SWAMP_OPEN_CHANCE:
		return false
	for dy in range(-1, 2):
		for dx in range(-1, 2):
			var c := cell + Vector2i(dx, dy)
			var t := gen.tile_at(c)
			if t == WorldGenerator.Tile.TREE or t == WorldGenerator.Tile.WATER or t == WorldGenerator.Tile.MARSH:
				return false
	return not is_reed(gen, cell)


static func swamp_lively(gen: WorldGenerator, cell: Vector2i) -> String:
	var b := SWAMP_CLUSTER_BLOCK
	var block := Vector2i(floori(cell.x / float(b)), floori(cell.y / float(b)))
	if gen.cell_random(block, 901) >= SWAMP_CLUSTER_CHANCE:
		return ""
	var centre := Vector2i(block.x * b + 1 + int(gen.cell_random(block, 902) * (b - 2)), block.y * b + 1 + int(gen.cell_random(block, 903) * (b - 2)))
	if cell != centre:
		if absi(cell.x - centre.x) > 1 or absi(cell.y - centre.y) > 1 or gen.cell_random(cell, 904) >= SWAMP_CLUSTER_FILL:
			return ""
	return _pick_named(SWAMP_LIVELY, gen.cell_random(cell, 905))


static func _pick_named(weights: Dictionary, r: float) -> String:
	var total := 0.0
	for k: String in weights:
		total += weights[k]
	var x := r * total
	var last := ""
	for k: String in weights:
		last = k
		x -= weights[k]
		if x < 0.0:
			return k
	return last


# --- Desert overhaul art (reuse-first + dedicated desert sheets) ------------------------------------
## Source 9: 30-model Desert flora & sculpted desert rock sheet (palms, joshua trees, cacti, airy
## shrubs, dry grasses, fallen deadwood, and sculpted desert rocks).
const DESERT_FLORA_SOURCE := 9
const DESERT_FLORA_SHEET := "res://assets/rendered/desert_flora.png"
const DESERT_FLORA_JSON := "res://assets/rendered/desert_flora.json"
static var desert_flora_ready := false
static var desert_flora_frames := {}
static var desert_flora_names := {}

## Source 10: Sunken sandstone ruins (ruin_tower, ruin_arch_gate, ruin_pyramid, ruin_colonnade, ruin_fallen_shrine).
const DESERT_RUIN_SOURCE := 10
const DESERT_RUIN_SHEET := "res://assets/rendered/desert_ruins.png"
const DESERT_RUIN_JSON := "res://assets/rendered/desert_ruins.json"
static var desert_ruin_ready := false
static var desert_ruin_frames := {}
static var desert_ruin_names := {}

## Source 11: Naturalistic medieval coastal beach props (shells, washed-up kelp/seaweed, boat wreckage).
const BEACH_PROPS_SOURCE := 11
const BEACH_PROPS_SHEET := "res://assets/rendered/beach_props.png"
const BEACH_PROPS_JSON := "res://assets/rendered/beach_props.json"
static var beach_props_ready := false
static var beach_props_frames := {}
static var beach_props_names := {}
const BEACH_SHELL_NAMES: Array[String] = ["shell_conch", "shell_scallop", "shell_cluster"]
const BEACH_SEAWEED_NAMES: Array[String] = ["seaweed_kelp_a", "seaweed_kelp_b", "seaweed_ribbon"]
const BEACH_WRECK_NAMES: Array[String] = ["boat_wreck_prow", "boat_wreck_stern"]


static func beach_props_cell(name: String) -> Vector2i:
	return beach_props_frames[name]["cell"]


## Deterministic seeded beach scatter for walkable wilderness sandy beach cells,
## plus boat wreckage rendering at coastal "shipwreck" Beach POIs.
static func beach_scatter(gen: WorldGenerator, cell: Vector2i) -> String:
	if not (gen.is_finite_continent() and gen.continent.is_beach(cell)):
		return ""
	if town_at(gen, cell) != null or gen.town.contains(cell) or gen.is_quarry(cell):
		return ""
	if gen.pois != null:
		var poi := gen.pois.poi_at(cell)
		if not poi.is_empty():
			if String(poi.get("type", "")) == "shipwreck" and cell == (poi["center"] as Vector2i):
				return String(poi.get("wreck_kind", BEACH_WRECK_NAMES[0]))
			return ""
	if field_tile(gen, cell) != NONE:
		return ""
	var sdf: float = gen.continent.coast_sdf(float(cell.x), float(cell.y))
	# Washed-up kelp/seaweed mostly near the tide line (coast_sdf 0.8..5.5, ~1.5% chance).
	if sdf >= 0.8 and sdf <= 5.5 and gen.cell_random(cell, 93) < 0.015:
		var kidx := mini(BEACH_SEAWEED_NAMES.size() - 1, int(floor(gen.cell_random(cell, 94) * BEACH_SEAWEED_NAMES.size())))
		return BEACH_SEAWEED_NAMES[kidx]
	# Shells scattered across lower/mid beach (coast_sdf 1.5..14.0, ~0.7% chance).
	if sdf >= 1.5 and sdf <= 14.0 and gen.cell_random(cell, 95) < 0.007:
		var sidx := mini(BEACH_SHELL_NAMES.size() - 1, int(floor(gen.cell_random(cell, 96) * BEACH_SHELL_NAMES.size())))
		return BEACH_SHELL_NAMES[sidx]
	return ""


## Seamless 3x2 torus desert sand tile, reusing existing terrain.png SHORE_SAND (zero duplication).
static func desert_sand_tile(cell: Vector2i) -> Vector2i:
	return SHORE_SAND[posmod(cell.x, 3) + 3 * posmod(-cell.y, 2)]


static func _load_frame_sheet(sheet_path: String, json_path: String, frames_out: Dictionary, names_out: Dictionary) -> bool:
	frames_out.clear()
	names_out.clear()
	if not (ResourceLoader.exists(sheet_path) and FileAccess.file_exists(json_path)):
		return false
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(json_path))
	if not (data is Dictionary) or not (data as Dictionary).has("frames"):
		return false
	for name: String in data["frames"]:
		var f: Dictionary = data["frames"][name]
		var cell := Vector2i(int(f["cell"][0]), int(f["cell"][1]))
		frames_out[name] = {
			"cell": cell,
			"size": Vector2i(int(f["size"][0]), int(f["size"][1])),
			"ground": Vector2i(int(f["ground"][0]), int(f["ground"][1])),
		}
		names_out[cell] = name
	return not frames_out.is_empty()


static func _frame_sheet_source(sheet_path: String, frames: Dictionary) -> TileSetAtlasSource:
	var src := TileSetAtlasSource.new()
	var tex := load(sheet_path) as Texture2D
	if tex == null:
		return src
	src.texture = tex
	var cp := cell_px()
	src.texture_region_size = Vector2i(cp, cp)
	var max_cols := tex.get_width() / cp
	var max_rows := tex.get_height() / cp
	for name: String in frames:
		var f: Dictionary = frames[name]
		var at: Vector2i = f["cell"]
		var size: Vector2i = f["size"]
		if at.x < 0 or at.y < 0 or at.x + size.x > max_cols or at.y + size.y > max_rows:
			continue
		src.create_tile(at, size)
		var td := src.get_tile_data(at, 0)
		if td != null:
			td.texture_origin = Vector2i(f["ground"]) - size * cp / 2
	return src


static func desert_flora_cell(name: String) -> Vector2i:
	return desert_flora_frames[name]["cell"]


static func desert_ruin_cell(name: String) -> Vector2i:
	return desert_ruin_frames[name]["cell"]


## Gracefully resolves a desert_flora.json key; returns "" if not yet in the imported sheet
## (with a clean palm_med -> palm_lean alias while the 30-model sheet is being rebuilt).
static func _resolve_desert_flora_key(name: String) -> String:
	if name == "":
		return ""
	if desert_flora_frames.has(name):
		return name
	if name == "palm_med" and desert_flora_frames.has("palm_lean"):
		return "palm_lean"
	return ""


static func desert_palm_name(gen: WorldGenerator, cell: Vector2i) -> String:
	if gen.desert_oases != null:
		var pn := gen.desert_oases.oasis_palm_name(cell)
		if pn != "":
			return pn
	var palms: Dictionary = DesertOases.data().get("flora", {}).get("palms", {"palm_tall_a": 1.4, "palm_tall_b": 1.4, "palm_med": 1.2, "palm_short": 1.0})
	return _pick_named(palms, gen.cell_random(cell, 7401))


## Tree name for any Desert Tile.TREE cell: oasis date palms or sparse iconic Joshua trees.
static func desert_tree_name(gen: WorldGenerator, cell: Vector2i) -> String:
	if gen.desert_oases != null:
		var pn := gen.desert_oases.oasis_palm_name(cell)
		if pn != "":
			return pn
		var jn := gen.desert_oases.joshua_tree_name(cell)
		if jn != "":
			return jn
	return desert_palm_name(gen, cell)


## Warm sunlit desert oasis grass carpet (drawn on dedicated WorldMap.oasis_grass layer).
## Fills a generous padded halo with uniform seamless P=3 V4_SHORT blades so NO tile boundary
## ever lands inside visible grass: grass_sway.gdshader clips the water edge along CoastField
## and dissolves the outer edge smoothly tuft-by-tuft using WorldMap's continuous oasis_mask_tex!
static func oasis_grass_tile(gen: WorldGenerator, cell: Vector2i, tile: int) -> Vector2i:
	if not _rendered or not ResourceLoader.exists(GRASS_SHEET):
		return NONE
	if tile == WorldGenerator.Tile.SAND and gen.is_finite_continent() and gen.continent.is_beach(cell) and field_tile(gen, cell) == NONE and not gen.town.contains(cell):
		return NONE
	if gen.biome_at(cell) != WorldGenerator.Biome.DESERT or gen.desert_oases == null:
		return NONE
	if Dungeons.is_dungeon(cell) or Upstairs.is_upstairs(cell) or town_at(gen, cell) != null or gen.is_quarry(cell):
		return NONE
	if tile == WorldGenerator.Tile.WATER:
		if WaterView.active and gen.desert_oases.oasis_shore_dist_at(cell, 2.0) >= -1.25:
			return grass_cell(V4_SHORT + _v4_phase(cell, 3))
		return NONE
	if tile != WorldGenerator.Tile.GRASS and tile != WorldGenerator.Tile.TREE and tile != WorldGenerator.Tile.SAND:
		return NONE
	if gen.desert_oases.smooth_moisture_at(cell) > 0.01:
		return grass_cell(V4_SHORT + _v4_phase(cell, 3))
	return NONE


## Multi-stage radial flora & sculpted desert rock scatter radiating outward from oases into open dunes:
##   - Zone 0/1 (sd 0.2..4.5): oasis inner moisture fringe (dry_grass_tuft, shrub_olive, angular oasis rocks)
##   - Zone 2   (sd 4.5..11.5): outer oasis transition halo (thinning buildup of cacti, shrubs, deadwood, rocks)
##   - Zone 3   (sd > 11.5): open sweeping dunes (clean bare crests > 0.45, ultra-sparse trough scrub, flat basins)
## Returns {"kind": "flora"|"", "name": String, "tile": Vector2i}.
static func desert_scatter(gen: WorldGenerator, cell: Vector2i) -> Dictionary:
	if gen.biome_at(cell) != WorldGenerator.Biome.DESERT:
		return {}
	if Dungeons.is_dungeon(cell) or Upstairs.is_upstairs(cell):
		return {}
	if gen.town != null and gen.town.contains(cell):
		return {}
	if gen.pois != null and not gen.pois.poi_at(cell).is_empty():
		return {}
	var oases := gen.desert_oases
	if oases != null and not oases.ruin_near(cell, 2).is_empty():
		return {}  # keep a clean sand cradle around sunken ruins
	var fc: Dictionary = DesertOases.data().get("flora", {})
	var sd := oases.oasis_shore_dist_at(cell, 12.5) if oases != null else 999.0

	# Zone 0/1: Oasis inner moisture fringe (0.2..5.6 cells from shoreline) — dry grass tufts, olive shrubs & oasis rocks.
	if sd > 0.15 and sd < 5.6:
		if oases.is_oasis_palm(cell) or oases.is_oasis_reed(cell) or oases.is_oasis_fern(cell):
			return {}
		var inner_chance := GameData.num(fc, "oasis_inner_chance", 0.14)
		# Denser in the outer dissolving sand zone (2.2..5.6) so dry grass tufts & olive shrubs bridge naturally!
		if oases.is_oasis_turf(cell):
			inner_chance *= 0.50
		if gen.cell_random(cell, 7410) >= inner_chance:
			return {}
		var iw: Dictionary = fc.get("oasis_inner_fringe", {})
		if iw.is_empty():
			return {}
		var iname := _pick_named(iw, gen.cell_random(cell, 7413))
		var ires := _resolve_desert_flora_key(iname)
		return {"kind": "flora", "name": iname, "tile": desert_flora_frames[ires]["cell"] if ires != "" else NONE}

	if sd <= 0.15:
		return {}  # inside water pool

	var crest_clear := GameData.num(fc, "crest_clear_height", 0.45)
	var flat_basin := GameData.num(fc, "flat_basin_height", 0.22)
	var dh := gen.desert_dunes.dune_height(Vector2(cell)) if gen.desert_dunes != null else 0.0
	# Keep sweeping dune crests completely clean and uncluttered.
	if dh > crest_clear:
		return {}
	# Avoid crowding directly next to roads, water, or ruins.
	for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
		var nt := gen.tile_at(cell + d)
		if nt == WorldGenerator.Tile.ROAD or nt == WorldGenerator.Tile.WATER or nt == WorldGenerator.Tile.BUILDING:
			return {}

	var cluster_boost := 1.35 if gen.region_value(cell, 74) > 0.58 else 0.75

	# Zone 2: Outer oasis transition halo (5.6..12.5 cells) — gradual thinning buildup of desert life!
	if sd >= 5.6 and sd <= 12.5:
		var t_halo := clampf((sd - 5.6) / 6.9, 0.0, 1.0)
		var hi_ch := GameData.num(fc, "oasis_halo_max_chance", 0.125)
		var lo_ch := GameData.num(fc, "oasis_halo_min_chance", 0.032)
		var halo_chance := lerpf(hi_ch, lo_ch, t_halo) * cluster_boost
		if gen.cell_random(cell, 7410) >= halo_chance:
			return {}
		var hw: Dictionary = fc.get("oasis_outer_halo", {})
		if hw.is_empty():
			return {}
		var hname := _pick_named(hw, gen.cell_random(cell, 7413))
		var hres := _resolve_desert_flora_key(hname)
		return {"kind": "flora", "name": hname, "tile": desert_flora_frames[hres]["cell"] if hres != "" else NONE}

	# Zone 3a: Mid-dune slopes / troughs (between flat_basin and crest_clear): ultra-sparse airy shrubs & pebbles only.
	if dh > flat_basin:
		var scrub_chance := GameData.num(fc, "trough_scrub_chance", 0.012)
		if gen.cell_random(cell, 7410) >= scrub_chance:
			return {}
		var sw: Dictionary = fc.get("trough_scrub", {"shrub_straw": 1.0, "shrub_twig": 1.0, "dry_grass_tuft": 1.0})
		var sname := _pick_named(sw, gen.cell_random(cell, 7413))
		var sres := _resolve_desert_flora_key(sname)
		return {"kind": "flora", "name": sname, "tile": desert_flora_frames[sres]["cell"] if sres != "" else NONE}

	# Zone 3b: Open flat desert basins: sparse cacti, airy shrubs, deadwood, and sculpted desert rocks.
	var base_chance := GameData.num(fc, "scatter_chance", 0.026)
	if gen.cell_random(cell, 7410) >= base_chance * cluster_boost:
		return {}
	var weights: Dictionary = fc.get("basin_scatter", {})
	if weights.is_empty():
		return {}
	var fname := _pick_named(weights, gen.cell_random(cell, 7413))
	var fres := _resolve_desert_flora_key(fname)
	return {"kind": "flora", "name": fname, "tile": desert_flora_frames[fres]["cell"] if fres != "" else NONE}


## Reused swamp reeds (REED_SOURCE = 6) for desert oases (drawn on tinted OasisReeds layers).
static func oasis_reed_tile(gen: WorldGenerator, cell: Vector2i) -> Vector2i:
	if not reed_ready or gen.biome_at(cell) != WorldGenerator.Biome.DESERT or gen.desert_oases == null:
		return NONE
	if not gen.desert_oases.is_oasis_reed(cell):
		return NONE
	var slot := 0
	for e: Array in [[Vector2i(-1, 0), 1], [Vector2i(1, 0), 2], [Vector2i(0, 1), 4], [Vector2i(0, -1), 8]]:
		if not gen.desert_oases.is_oasis_reed(cell + (e[0] as Vector2i)):
			slot |= int(e[1])
	if slot == 0:
		for k in 4:
			var d := Vector2i([-1, 1, -1, 1][k], -[-1, -1, 1, 1][k])
			if not gen.desert_oases.is_oasis_reed(cell + d):
				slot = 16 + k
				break
	if _is_wet_tile(gen.tile_at(cell)):
		slot = REED_ROW_OF_SLOT[slot] + REED_WATER_ROWS
	else:
		slot = REED_ROW_OF_SLOT[slot]
	return fold_tall(Vector2i(_v4_phase(cell, 2) * 2, slot * 2), REED_PER)


## Reused swamp ferns & moss (SWAMP_SOURCE = 5) for desert oasis greenery (drawn on tinted OasisFerns layer).
static func oasis_fern_tile(gen: WorldGenerator, cell: Vector2i) -> Vector2i:
	if not swamp_ready or gen.biome_at(cell) != WorldGenerator.Biome.DESERT or gen.desert_oases == null:
		return NONE
	if not gen.desert_oases.is_oasis_fern(cell):
		return NONE
	var fname := gen.desert_oases.oasis_fern_name(cell)
	if fname != "" and swamp_frames.has(fname):
		return swamp_cell(fname)
	return NONE
