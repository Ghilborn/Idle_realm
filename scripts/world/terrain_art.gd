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


## The scale of the terrain sheet in use (1 for the old third-party sheet).
static func sheet_scale() -> float:
	if not (use_rendered and ResourceLoader.exists(RENDERED_SHEET)):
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
const COBBLE: Array[Vector2i] = [Vector2i(12, 13), Vector2i(13, 13), Vector2i(14, 13), Vector2i(15, 13), Vector2i(16, 13), Vector2i(17, 13)]  # voxel flagstones: town streets and main roads
const ROAD_DIRT: Array[Vector2i] = [Vector2i(6, 13), Vector2i(7, 13), Vector2i(8, 13), Vector2i(9, 13), Vector2i(10, 13), Vector2i(11, 13)]  # voxel dirt paths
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
		for at in COBBLE + ROAD_DIRT + FLOOR + WATER_LIGHT + WATER_SWAMP + SHORE_SAND:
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
	ts.add_source(_fog_source(), FOG_SOURCE)
	ts.add_source(_extra_source(), EXTRA_SOURCE)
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
	return ts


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
		var lawn: Array = GRASS_PLAIN if gen.region_value(cell, 8) > 0.6 else GRASS_SHORT
		var lt: int = lawn[int(gen.cell_random(cell, 13) * lawn.size()) % lawn.size()]
		out["carpet"] = load(GRASS_SHEET) as Texture2D
		out["carpet_origin"] = Vector2(lt * cp, 0) + Vector2(cp * 0.5, cp - tile_px().y * 0.5)
	return out


static var _plant_cell := Vector2i(1 << 30, 1 << 30)
static var _plant_gen := 0  # (an instance id: a static reference to the generator would leak it at exit)
static var _plant_code := 0


static func _plantable(tile: int) -> bool:
	return tile == WorldGenerator.Tile.GRASS or tile == WorldGenerator.Tile.BUILDING


## Ground tile for a cell.
static func ground_tile(gen: WorldGenerator, cell: Vector2i, tile: int) -> Vector2i:
	var r := gen.cell_random(cell, 2)
	if Upstairs.is_upstairs(cell) and _rendered:
		return _pick(FLOOR, r) if tile == WorldGenerator.Tile.FLOOR else _pick(COBBLE, r)  # floorboards, stone walls cut away
	if tile == WorldGenerator.Tile.VOID and Dungeons.is_dungeon(cell):
		return _pick(ROAD_DIRT, r) if _rendered else _pick(DIRT, r)  # cave floor drawn on under the rim (CaveEdges cuts it)
	if _rendered and tile == WorldGenerator.Tile.BUILDING:
		var tn: SettlementTown = gen.town if gen.town.contains(cell) else gen.pois.built_city_town_at(cell)
		if tn != null and tn.paved_props.has(cell):
			return _pick(COBBLE, r)  # under a fountain or stall: paving, not bare earth
	if _rendered and _plantable(tile):
		var pc := plant_at(gen, cell)
		if pc > 0:
			if island_at(gen, cell) == 1:
				return _pick(COBBLE, r)  # paving round the island's rounded kerb (the grass is drawn inside the curve)
			return _pick(DIRT, r) if pc == SettlementPlanting.BARE else _pick(GRASS, r)  # garden ground and islands (open cities)
	match tile:
		WorldGenerator.Tile.WATER, WorldGenerator.Tile.MARSH:  # (marsh: for now the swamp's own water; real marsh art comes through the art ladder)
			if _rendered:
				if WaterView.active:
					return (WATER_SWAMP if gen.biome_at(cell) == WorldGenerator.Biome.SWAMP else WATER_BED)[posmod(cell.x, 3) + 3 * posmod(-cell.y, 2)]  # a bed: WaterView draws the water over it (the swamp's is dark, not the pale lakebed sand that shows at the water's thin edge)
				return _pick(WATER_SWAMP if gen.biome_at(cell) == WorldGenerator.Biome.SWAMP else WATER_LIGHT, r)
			return _pick(WATER, r)
		WorldGenerator.Tile.ROAD:
			if _rendered:
				var settled := gen.town.contains(cell)
				var here_town: SettlementTown = gen.town if settled else null
				if not settled:
					var vp := gen.pois.poi_at(cell)
					if Pois.is_settlement(vp):
						settled = true
						here_town = vp.get("town")
				if here_town != null and here_town.street_class(cell) == "alley":
					return _pick(ROAD_DIRT, r)  # alleys and the mine lane: beaten earth
				return _pick(COBBLE, r) if settled or gen.roads.kind_at(cell) >= Roads.KIND_ROAD else _pick(ROAD_DIRT, r)  # flagstones on streets, roads and trade roads (own art later), dirt on paths
			return _pick(DIRT, r)
		WorldGenerator.Tile.FLOOR:
			return _pick(FLOOR, r) if _rendered else _pick(DIRT, r)
		WorldGenerator.Tile.BUILDING when gen.interiors.tile_override(cell) == WorldGenerator.Tile.BUILDING:
			return _pick(FLOOR, r) if _rendered else _pick(DIRT, r)  # the floor under indoor furniture (14.4)
		WorldGenerator.Tile.SAND when _rendered and WaterView.active and gen.biome_at(cell) == WorldGenerator.Biome.MEADOW and field_tile(gen, cell) == NONE and not gen.town.contains(cell) and not gen.is_quarry(cell):
			return _pick(GRASS, r)  # a meadow bank is grass under its carpet; the sand rim is the coast's (GroundBlend paints it from CoastField)
		WorldGenerator.Tile.SAND when _rendered and field_tile(gen, cell) == NONE:
			return _pick(SHORE_SAND if gen.biome_at(cell) in SAND_BIOMES and not gen.is_quarry(cell) else DIRT, r)
		WorldGenerator.Tile.BUILDING when _rendered and Dungeons.is_dungeon(cell) and gen.dungeons.style_at(cell) == "swamp_cave":
			return _pick(ROAD_DIRT, r)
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
		if String(here.get("type", "")) == "swamp_grotto" or (gen.biome_at(cell) == WorldGenerator.Biome.SWAMP and not Pois.is_settlement(here)):
			settled = false  # a swamp POI clearing (Sunken Grotto, camp, shrine...) sits in the wet swamp moss, not meadow lawn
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
		return _pick(DIRT, r)  # under the sand overlay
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
	match tile:
		WorldGenerator.Tile.TALL_GRASS:
			return GroundBlend.GRASS  # the grass sprites make the meadow (no dark ground patch under them)
		WorldGenerator.Tile.BUILDING, WorldGenerator.Tile.WALL, WorldGenerator.Tile.VOID, WorldGenerator.Tile.FLOOR:
			return GroundBlend.NONE
	if _plantable(tile) and plant_at(gen, cell) > 0 and island_at(gen, cell) != 0:
		return GroundBlend.NONE  # islands keep their clean outline: no ragged fringes in or out
	return GroundBlend.kind_of_tile(ground_tile(gen, cell, tile))


## A representative atlas tile for a GroundBlend kind.
static func kind_tile(kind: int) -> Vector2i:
	if WaterView.active and (kind == GroundBlend.WATER or kind == GroundBlend.SWAMP_WATER):
		return WATER_BED[0]  # (the coast paints the bed where WaterView puts the water)
	match kind:
		GroundBlend.GRASS: return GRASS[0]
		GroundBlend.WET: return WET_GRASS[0]
		GroundBlend.DIRT: return DIRT[0]
		GroundBlend.SWAMP_WATER: return WATER_SWAMP[0]
		GroundBlend.BANK: return SHORE_SAND[0]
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
			if swamp_ready and gen.biome_at(cell) == WorldGenerator.Biome.SWAMP:
				return swamp_cell(swamp_tree_name(gen, cell))
			return tree_cell(_pick_weighted(BIOME_TREES[gen.biome_at(cell)], kind))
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
		WorldGenerator.Tile.GRASS:
			var biome := gen.biome_at(cell)
			if biome == WorldGenerator.Biome.DESERT:
				return NONE  # desert decor is all painted extras (see object_source)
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
	if biome == WorldGenerator.Biome.DESERT:
		out.append(GroundBlend.SAND)
	elif biome == WorldGenerator.Biome.MEADOW and tile != WorldGenerator.Tile.ROAD:
		out.append(GroundBlend.BLOOM)
	if tile == WorldGenerator.Tile.TALL_GRASS and not (reed_ready and biome == WorldGenerator.Biome.SWAMP):
		out.append(GroundBlend.MEADOW)
	return out


## Which atlas source a cell's object comes from (desert decor and meadow flowers: EXTRA_SOURCE).
static func object_source(gen: WorldGenerator, cell: Vector2i, tile: int) -> int:
	if swamp_ready and (tile == WorldGenerator.Tile.TREE or tile == WorldGenerator.Tile.GRASS) and gen.biome_at(cell) == WorldGenerator.Biome.SWAMP 			and not (_plantable(tile) and plant_at(gen, cell) > 0) and swamp_names.has(object_tile(gen, cell, tile)):
		return SWAMP_SOURCE  # the swamp's own trees and decor (tools/blender/swamp_flora.py)
	if _rendered and _plantable(tile) and plant_at(gen, cell) == SettlementPlanting.FLOWERS:
		return EXTRA_SOURCE  # a flower bed in an open city's garden or island
	if tile == WorldGenerator.Tile.GRASS and _rendered:
		var biome := gen.biome_at(cell)
		if biome == WorldGenerator.Biome.DESERT and gen.cell_random(cell, 4) < BIOME_DECOR_CHANCE[biome]:
			return EXTRA_SOURCE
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


## The swamp carpet for a cell (tools/blender/ground_v8_swamp.py, columns 82+ of grass.png: turf 82-90 (P=3), mossy mud bank 91-94 (P=2); variant by _v4_phase).
## One lumpy mottled turf; mud only on the bank beside water (it steps up into moss).
const SWAMP_BANK_TILE := Vector2i(91, 0)  # the mossy mud bank's first variant in grass.png: GroundBlend's rim colour on swamp coasts


static func swamp_bank_ready() -> bool:
	return _rendered and ResourceLoader.exists(GRASS_SHEET)


const SWAMP_CARPET_FIRST := 82  # first swamp column of grass.png (the swamp turf does not sway)
static func swamp_carpet(gen: WorldGenerator, cell: Vector2i) -> Vector2i:
	var wet := false
	for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
		var wt := gen.tile_at(cell + d)
		if wt == WorldGenerator.Tile.WATER or wt == WorldGenerator.Tile.MARSH:
			wet = true
	if wet:
		return Vector2i(SWAMP_BANK_TILE.x + _v4_phase(cell, 2), 0)  # the mud bank is a P=2 torus: 4 variants
	return Vector2i(SWAMP_CARPET_FIRST + _v4_phase(cell, 3), 0)


## The tall meadow grass: double-height cells, back and front halves sorted behind and in front of whoever stands in them.
static func _tall_source(sheet: String = TALL_SHEET) -> TileSetAtlasSource:
	var src := TileSetAtlasSource.new()
	src.texture = load(sheet) as Texture2D
	src.texture_region_size = Vector2i(cell_px(), cell_px())
	var rows := src.texture.get_height() / (2 * cell_px())
	for slot in rows:
		for col in 8:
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
	var n := src.texture.get_width() / cell_px()
	for i in n:
		src.create_tile(Vector2i(i, 0))
		src.get_tile_data(Vector2i(i, 0), 0).texture_origin = Vector2i(0, cell_px() / 2 - tile_px().y / 2)
	return src


# --- Ground v4 preview (tools/blender/ground_v4*.py): variants by cell (x mod P, -y mod P), long-grass edge masks ---
const V4_SHORT := 28
const V4_FLOWER := 37
const V4_LONG := 46
const V4_MASK_SLOT := {0: 0, 1: 1, 2: 2, 4: 3, 8: 4, 5: 5, 6: 6, 9: 7, 10: 8}


static func _v4_phase(cell: Vector2i, p: int) -> int:
	return posmod(cell.x, p) + p * posmod(-cell.y, p)  # (game +y is the render's -y)


static func _v4_is_long(gen: WorldGenerator, cell: Vector2i) -> bool:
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
	return Vector2i(_v4_phase(cell, 2) * 2, slot * 2)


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
	return Vector2i(_v4_phase(cell, 2) * 2, slot * 2)


static func _v4_long_tile(gen: WorldGenerator, cell: Vector2i) -> Vector2i:
	var m := 0
	for e: Array in [[Vector2i(-1, 0), 1], [Vector2i(1, 0), 2], [Vector2i(0, 1), 4], [Vector2i(0, -1), 8]]:
		if not _v4_is_long(gen, cell + (e[0] as Vector2i)):
			m |= int(e[1])
	while not V4_MASK_SLOT.has(m):
		m &= m - 1  # no 3-edge cells yet: drop edges until a rendered mask fits
	return Vector2i(V4_LONG + int(V4_MASK_SLOT[m]) * 4 + _v4_phase(cell, 2), 0)


## The grass carpet tile for a cell, or NONE where the ground isn't grassy.
static func grass_tile(gen: WorldGenerator, cell: Vector2i, tile: int) -> Vector2i:
	if not _rendered or not ResourceLoader.exists(GRASS_SHEET):
		return NONE
	if gen.biome_at(cell) == WorldGenerator.Biome.SWAMP and not Dungeons.is_dungeon(cell) and not Upstairs.is_upstairs(cell):
		match tile:
			WorldGenerator.Tile.GRASS, WorldGenerator.Tile.TALL_GRASS, WorldGenerator.Tile.TREE, WorldGenerator.Tile.SAND, WorldGenerator.Tile.OUTCROP:
				var sw_poi := gen.pois.poi_at(cell)
				if not gen.town.contains(cell) and not Pois.is_settlement(sw_poi):
					return swamp_carpet(gen, cell)  # every swamp cell (and any non-settlement POI clearing: camp, shrine, grotto...) is mossy or marshy
	var planted := 0
	if _plantable(tile):
		planted = plant_at(gen, cell)
		if planted > 0 and island_at(gen, cell) == 1:
			return NONE  # (paving under the kerb: no blades over it)
	if tile == WorldGenerator.Tile.SAND and gen.biome_at(cell) == WorldGenerator.Biome.MEADOW and field_tile(gen, cell) == NONE and not gen.town.contains(cell):
		var near_water := false  # a meadow bank: bare beside the water, lawn on the rest of the band (bare, it showed turf diamonds with sand lines)
		for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			var wt := gen.tile_at(cell + d)
			if wt == WorldGenerator.Tile.WATER or wt == WorldGenerator.Tile.MARSH:
				near_water = true
		return NONE if (near_water and not WaterView.active) else Vector2i(V4_LONG + _v4_phase(cell, 2), 0)
	if tile != WorldGenerator.Tile.GRASS and tile != WorldGenerator.Tile.TALL_GRASS and tile != WorldGenerator.Tile.TREE and planted == 0:
		return NONE
	var biome := gen.biome_at(cell)
	if biome == WorldGenerator.Biome.DESERT:
		return NONE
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
		return Vector2i(V4_LONG + _v4_phase(cell, 2), 0)
	# Thin grass along paths, roads and water, so their soft edges show through.
	for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
		var t := gen.tile_at(cell + d)
		if t == WorldGenerator.Tile.ROAD or t == WorldGenerator.Tile.WATER or t == WorldGenerator.Tile.MARSH or t == WorldGenerator.Tile.FLOOR:
			return Vector2i(V4_SHORT + _v4_phase(cell, 3), 0)
	if planted > 0:  # a tended garden: short, even grass (flowers are the planting's)
		# one even short lawn: the same tufts everywhere, a slightly fuller one in broad soft patches
		return Vector2i(V4_SHORT + _v4_phase(cell, 3), 0)
	# The grass grows in swathes of one length (short, ankle, shin), shading into each other.
	var length := gen.region_value(cell, 8) + (gen.cell_random(cell, 12) - 0.5) * 0.06
	var open := biome == WorldGenerator.Biome.MEADOW and _meadow_open(gen, cell)
	if length < 0.42:
		return _v4_long_tile(gen, cell) if open else Vector2i(V4_SHORT + _v4_phase(cell, 3), 0)  # open meadow: never short patches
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
			return Vector2i(V4_FLOWER + _v4_phase(cell, 3), 0)
	if open:
		return _v4_long_tile(gen, cell)
	return Vector2i(V4_SHORT + _v4_phase(cell, 3), 0)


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
}  # (the glowing ones are sparse accents; their additive night glow sprites are not wired yet)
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
