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
	Vector2i(2, 12): [Vector2i(10, 0), Vector2i(2, 3)], Vector2i(3, 12): [Vector2i(12, 0), Vector2i(2, 3)],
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
const WATER_LIGHT: Array[Vector2i] = [Vector2i(6, 8), Vector2i(7, 8)]
## Rounded clumps only; the square full-tile grass blocks form hedge-like walls when clustered.
const TALL_GRASS: Array[Vector2i] = [Vector2i(0, 11), Vector2i(8, 11)]
## How far tall grass clumps are nudged from the cell centre (alternative tiles 1..4).
const GRASS_JITTER: Array[Vector2i] = [Vector2i(14, 5), Vector2i(-13, 6), Vector2i(10, -6), Vector2i(-11, -5)]
## Only on the rendered sheet: town cobbles and country roads.
const COBBLE: Array[Vector2i] = [Vector2i(10, 8), Vector2i(11, 8), Vector2i(12, 8), Vector2i(13, 8)]
const ROAD_DIRT: Array[Vector2i] = [Vector2i(14, 8), Vector2i(15, 8)]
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
const LOG_A := Vector2i(4, 12)
const LOG_B := Vector2i(5, 12)
const FERN_A := Vector2i(6, 12)
const FERN_B := Vector2i(7, 12)
const BUSH_BIG_A := Vector2i(8, 12)
const BUSH_BIG_B := Vector2i(9, 12)
const DEAD_BUSH := Vector2i(9, 11)
const PEBBLES_A := Vector2i(7, 6)
const PEBBLES_B := Vector2i(8, 6)
const STONE_SLAB := Vector2i(9, 6)

## All single-cell decorations (must all be registered in the atlas).
const DECOR_TILES: Array[Vector2i] = [
	BUSH_SMALL, BUSH_BERRY, LOG_A, LOG_B, FERN_A, FERN_B, BUSH_BIG_A, BUSH_BIG_B,
	DEAD_BUSH, PEBBLES_A, PEBBLES_B, STONE_SLAB,
]

const PINE_TALL := Vector2i(2, 12)
const PINE_SMALL := Vector2i(3, 12)
const LEAFY_TALL := Vector2i(0, 13)
const LEAFY := Vector2i(2, 14)
const DEAD_TALL := Vector2i(1, 13)
const DEAD_THIN := Vector2i(3, 14)
const OAK_BIG := Vector2i(7, 13)
const DEAD_BIG := Vector2i(4, 14)

## Tree atlas origin -> size in cells.
const TREE_SIZES := {
	PINE_TALL: Vector2i(1, 2), PINE_SMALL: Vector2i(1, 2),
	LEAFY_TALL: Vector2i(1, 3), LEAFY: Vector2i(1, 2),
	DEAD_TALL: Vector2i(1, 3), DEAD_THIN: Vector2i(1, 2),
	OAK_BIG: Vector2i(3, 3), DEAD_BIG: Vector2i(3, 2),
}

# --- Per-biome choices (tile -> weight) ---------------------------------------

const BIOME_TREES := {
	WorldGenerator.Biome.GRASSLAND: {LEAFY_TALL: 3.0, LEAFY: 3.0, OAK_BIG: 0.8, PINE_TALL: 1.0, PINE_SMALL: 0.5},
	WorldGenerator.Biome.FOREST: {PINE_TALL: 3.0, PINE_SMALL: 2.0, LEAFY_TALL: 3.0, LEAFY: 2.5, OAK_BIG: 0.5, DEAD_TALL: 0.3},
	WorldGenerator.Biome.HILLS: {PINE_TALL: 2.0, PINE_SMALL: 2.5, DEAD_TALL: 1.0, DEAD_THIN: 1.0},
	WorldGenerator.Biome.SWAMP: {DEAD_TALL: 2.0, DEAD_THIN: 2.0, DEAD_BIG: 0.4, LEAFY: 1.0},
	WorldGenerator.Biome.DEADWOOD: {DEAD_TALL: 3.0, DEAD_THIN: 3.0, DEAD_BIG: 1.0},
	WorldGenerator.Biome.PEAKS: {PINE_TALL: 2.0, PINE_SMALL: 2.0, DEAD_THIN: 0.5},
	WorldGenerator.Biome.MEADOW: {LEAFY_TALL: 3.0, LEAFY: 3.0, OAK_BIG: 1.5},
	WorldGenerator.Biome.DESERT: {DEAD_THIN: 1.0},  # (deserts grow no trees; cacti are EXTRA objects)
}
const BIOME_DECOR := {
	WorldGenerator.Biome.GRASSLAND: {BUSH_SMALL: 2.0, BUSH_BERRY: 1.0, FERN_A: 1.0, LOG_A: 0.5},
	WorldGenerator.Biome.FOREST: {BUSH_BIG_A: 2.0, BUSH_BIG_B: 2.0, FERN_A: 1.5, FERN_B: 1.5, LOG_A: 1.0, LOG_B: 1.0},
	WorldGenerator.Biome.HILLS: {DEAD_BUSH: 1.0, BUSH_SMALL: 1.5, FERN_A: 1.0, BUSH_BERRY: 0.5},  # no loose stones: rock is in the mountains
	WorldGenerator.Biome.SWAMP: {DEAD_BUSH: 2.0, FERN_B: 1.5, LOG_B: 1.0, BUSH_SMALL: 1.0},
	WorldGenerator.Biome.DEADWOOD: {DEAD_BUSH: 3.0, LOG_A: 1.0, LOG_B: 1.0},
	WorldGenerator.Biome.PEAKS: {DEAD_BUSH: 2.0, BUSH_SMALL: 1.0},
	WorldGenerator.Biome.MEADOW: {BUSH_BERRY: 2.0, BUSH_SMALL: 1.5, FERN_A: 1.0},
	WorldGenerator.Biome.DESERT: {PEBBLES_A: 1.0, STONE_SLAB: 1.0},
}
const BIOME_DECOR_CHANCE := {
	WorldGenerator.Biome.GRASSLAND: 0.035,
	WorldGenerator.Biome.FOREST: 0.08,
	WorldGenerator.Biome.HILLS: 0.06,
	WorldGenerator.Biome.SWAMP: 0.05,
	WorldGenerator.Biome.DEADWOOD: 0.08,
	WorldGenerator.Biome.PEAKS: 0.06,
	WorldGenerator.Biome.MEADOW: 0.04,
	WorldGenerator.Biome.DESERT: 0.045,
}
## Share of ground that is bare dirt instead of grass, per biome.
const BIOME_DIRT_SHARE := {
	WorldGenerator.Biome.HILLS: 0.3,
	WorldGenerator.Biome.DEADWOOD: 0.75,
	WorldGenerator.Biome.PEAKS: 0.45,
}


static func build_tile_set() -> TileSet:
	var ts := TileSet.new()
	ts.tile_shape = TileSet.TILE_SHAPE_ISOMETRIC
	ts.tile_layout = TileSet.TILE_LAYOUT_DIAMOND_DOWN
	ts.tile_size = TILE_SIZE

	var src := TileSetAtlasSource.new()
	_rendered = use_rendered and ResourceLoader.exists(RENDERED_SHEET)
	src.texture = load(RENDERED_SHEET if _rendered else SHEET) as Texture2D
	if _rendered:
		src.texture = _with_light_water(src.texture)
	src.texture_region_size = Vector2i(CELL, CELL)
	for list: Array[Vector2i] in [GRASS, WET_GRASS, DIRT, WATER, TALL_GRASS, ROCKS, CRAGS, CLIFFS, WATERFALLS, DECOR_TILES]:
		for at in list:
			_add(src, at, Vector2i.ONE)
	if _rendered:
		for at in COBBLE + ROAD_DIRT + FLOOR + WATER_LIGHT:
			_add(src, at, Vector2i.ONE)
	# Tall grass clumps nudged about within their cell (alternative tiles 1..4), so a patch of
	# them doesn't line up on the grid.
	for at in TALL_GRASS:
		var base := src.get_tile_data(at, 0).texture_origin
		for off: Vector2i in GRASS_JITTER:
			var alt := src.create_alternative_tile(at)
			src.get_tile_data(at, alt).texture_origin = base + off
	for at: Vector2i in TREE_SIZES:
		if _rendered:
			_add(src, RENDERED_TREES[at][0], RENDERED_TREES[at][1])
		else:
			_add(src, at, TREE_SIZES[at])
	ts.add_source(src, SOURCE)
	ts.add_source(_fog_source(), FOG_SOURCE)
	ts.add_source(_extra_source(), EXTRA_SOURCE)
	return ts


static func _add(src: TileSetAtlasSource, at: Vector2i, size: Vector2i) -> void:
	src.create_tile(at, size)
	# Lift the image so its base diamond (bottom 32px, horizontally centred) sits on the cell.
	src.get_tile_data(at, 0).texture_origin = Vector2i(0, CELL * size.y / 2 - TILE_SIZE.y / 2)


## A translucent dark diamond drawn over unexplored cells at the edge of the explored area.
static func _fog_source() -> TileSetAtlasSource:
	var img := Image.create(TILE_SIZE.x, TILE_SIZE.y, false, Image.FORMAT_RGBA8)
	var hw := TILE_SIZE.x / 2.0
	var hh := TILE_SIZE.y / 2.0
	for y in TILE_SIZE.y:
		for x in TILE_SIZE.x:
			if absf(x + 0.5 - hw) / hw + absf(y + 0.5 - hh) / hh <= 1.0:
				img.set_pixel(x, y, Color(0.03, 0.04, 0.03, FOG_ALPHA))
	var src := TileSetAtlasSource.new()
	src.texture = ImageTexture.create_from_image(img)
	src.texture_region_size = TILE_SIZE
	src.create_tile(FOG_TILE)
	return src


## Ground tile for a cell.
static func ground_tile(gen: WorldGenerator, cell: Vector2i, tile: int) -> Vector2i:
	var r := gen.cell_random(cell, 2)
	if Upstairs.is_upstairs(cell) and _rendered:
		return _pick(FLOOR, r) if tile == WorldGenerator.Tile.FLOOR else _pick(COBBLE, r)  # floorboards, stone walls cut away
	if tile == WorldGenerator.Tile.VOID and Dungeons.is_dungeon(cell):
		return _pick(ROAD_DIRT, r) if _rendered else _pick(DIRT, r)  # cave floor drawn on under the rim (CaveEdges cuts it)
	match tile:
		WorldGenerator.Tile.WATER:
			if _rendered and gen.biome_at(cell) != WorldGenerator.Biome.SWAMP:
				return _pick(WATER_LIGHT, r)
			return _pick(WATER, r)
		WorldGenerator.Tile.ROAD:
			if _rendered:
				var settled := gen.town.contains(cell) or String(gen.pois.poi_at(cell).get("type", "")) == "village"
				return _pick(COBBLE, r) if settled else _pick(ROAD_DIRT, r)
			return _pick(DIRT, r)
		WorldGenerator.Tile.FLOOR:
			return _pick(FLOOR, r) if _rendered else _pick(DIRT, r)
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
		if not bool(here.get("natural_edge", false)):
			settled = true
		elif (here["town"] as Town).contains(cell):
			settled = true
			f = (here["town"] as Town).feather(cell)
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
	match tile:
		WorldGenerator.Tile.TALL_GRASS:
			return GroundBlend.MEADOW
		WorldGenerator.Tile.BUILDING, WorldGenerator.Tile.WALL, WorldGenerator.Tile.VOID, WorldGenerator.Tile.FLOOR:
			return GroundBlend.NONE
	return GroundBlend.kind_of_tile(ground_tile(gen, cell, tile))


## A representative atlas tile for a GroundBlend kind.
static func kind_tile(kind: int) -> Vector2i:
	match kind:
		GroundBlend.GRASS: return GRASS[0]
		GroundBlend.WET: return WET_GRASS[0]
		GroundBlend.DIRT: return DIRT[0]
		GroundBlend.ROAD: return ROAD_DIRT[0]
		GroundBlend.COBBLE: return COBBLE[0]
	return WATER[0]


## Object (tree, rock, grass, decoration) standing on a cell, or NONE.
static func object_tile(gen: WorldGenerator, cell: Vector2i, tile: int) -> Vector2i:
	var r := gen.cell_random(cell, 3)
	match tile:
		WorldGenerator.Tile.TREE:
			return tree_cell(_pick_weighted(BIOME_TREES[gen.biome_at(cell)], r))
		WorldGenerator.Tile.WALL:
			if Upstairs.is_upstairs(cell):
				return NONE  # an upper floor's walls are drawn cut away (stone underfoot)
			return _pick(CLIFFS, r)  # fort walls: stone blocks
		WorldGenerator.Tile.ROCK:
			return NONE  # mountains are drawn as one surface (MountainMesh), not as tiles
		WorldGenerator.Tile.TALL_GRASS:
			# Not a clump on every cell: the meadow ground carries the patch, and clumps dot it,
			# thicker in the middle of a patch than at its edges.
			var inside := 0
			for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
				if gen.tile_at(cell + d) == WorldGenerator.Tile.TALL_GRASS:
					inside += 1
			if gen.cell_random(cell, 5) >= (0.6 if inside == 4 else 0.35):
				return NONE
			return _pick(TALL_GRASS, r)
		WorldGenerator.Tile.GRASS:
			var biome := gen.biome_at(cell)
			if biome == WorldGenerator.Biome.DESERT:
				return NONE  # desert decor is all painted extras (see object_source)
			if gen.cell_random(cell, 4) < BIOME_DECOR_CHANCE[biome]:
				return _pick_weighted(BIOME_DECOR[biome], r)
	return NONE


## Every tile `object_tile` can return, for tests.
static func all_object_tiles() -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	out.append_array(TALL_GRASS)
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
		return 1 + int(gen.cell_random(cell, 6) * 4.0) % 4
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
		WorldGenerator.Tile.BUILDING, WorldGenerator.Tile.WALL, WorldGenerator.Tile.VOID, WorldGenerator.Tile.FLOOR, WorldGenerator.Tile.WATER:
			return out
	var biome := gen.biome_at(cell)
	if biome == WorldGenerator.Biome.DESERT:
		out.append(GroundBlend.SAND)
	elif biome == WorldGenerator.Biome.MEADOW and tile != WorldGenerator.Tile.ROAD:
		out.append(GroundBlend.BLOOM)
	if tile == WorldGenerator.Tile.TALL_GRASS:
		out.append(GroundBlend.MEADOW)
	return out


## Which atlas source a cell's object comes from (desert decor and meadow flowers: EXTRA_SOURCE).
static func object_source(gen: WorldGenerator, cell: Vector2i, tile: int) -> int:
	if tile == WorldGenerator.Tile.GRASS and _rendered:
		var biome := gen.biome_at(cell)
		if biome == WorldGenerator.Biome.DESERT and gen.cell_random(cell, 4) < BIOME_DECOR_CHANCE[biome]:
			return EXTRA_SOURCE
		if biome == WorldGenerator.Biome.MEADOW and gen.cell_random(cell, 9) < 0.06:
			return EXTRA_SOURCE
	return SOURCE


## The extra object for a cell whose object_source is EXTRA_SOURCE.
static func extra_object(gen: WorldGenerator, cell: Vector2i) -> Vector2i:
	if gen.biome_at(cell) == WorldGenerator.Biome.MEADOW:
		return WILDFLOWERS
	return _pick_weighted(DESERT_DECOR, gen.cell_random(cell, 3))


static func _extra_source() -> TileSetAtlasSource:
	var img := Image.create(CELL * EXTRA_COUNT, EXTRA_H, false, Image.FORMAT_RGBA8)
	img.fill(Color(0, 0, 0, 0))
	ExtraArt.paint(img, CELL, EXTRA_H)
	var src := TileSetAtlasSource.new()
	src.texture = ImageTexture.create_from_image(img)
	src.texture_region_size = Vector2i(CELL, EXTRA_H)
	for i in EXTRA_COUNT:
		var at := Vector2i(i, 0)
		src.create_tile(at)
		src.get_tile_data(at, 0).texture_origin = Vector2i(0, EXTRA_H / 2 - TILE_SIZE.y / 2)
	return src
