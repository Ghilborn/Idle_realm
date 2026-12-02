extends RefCounted
## Texture size guard (scripts/core/texture_sizes.gd), the GroundBlend kind numbers, and the folded grass.png (TerrainArt.grass_cell).

## Every GroundBlend picture kind. Add new kinds here (the two lists must stay in step with ground_blend.gd).
const KIND_NAMES: Array[String] = ["WATER", "COBBLE", "ROAD", "DIRT", "PEBBLE", "BANK", "WET", "GRASS", "MEADOW", "BLOOM", "SAND",
	"SWAMP_WATER", "TURF", "PAVED", "SWAMP_BANK"]

## Grass indices the game addresses: first and count of each family (see the V4_* / GRASS_* / SWAMP_* constants of TerrainArt).
const GRASS_COUNT := 167


static func check_sizes() -> Array[String]:
	var list := TextureSizes.list_exported()
	var bad := TextureSizes.violations(list)
	if list.size() < 100:
		bad.append("only %d exported PNGs found: the walk is broken" % list.size())
	for p in TextureSizes.ALLOW_8192:
		if not FileAccess.file_exists(p):
			bad.append("allow-list entry %s no longer exists: take it off" % p)
	return bad


static func check_kinds() -> Array[String]:
	var bad: Array[String] = []
	var consts: Dictionary = (GroundBlend as GDScript).get_script_constant_map()
	var seen := {}
	for n in KIND_NAMES:
		if not consts.has(n):
			bad.append("GroundBlend.%s is missing" % n)
			continue
		var v: int = consts[n]
		if seen.has(v):
			bad.append("GroundBlend kinds %s and %s are both %d" % [seen[v], n, v])
		seen[v] = n
	# any other small int constant of the class that looks like a kind (`const X := n  # (only as a picture ...`) must be in the list
	var src := FileAccess.get_file_as_string("res://scripts/world/ground_blend.gd")
	var re := RegEx.create_from_string("(?m)^const ([A-Z_]+) := (\\d+)\\s+#\\s*\\(only as a picture")
	for m in re.search_all(src):
		if not KIND_NAMES.has(m.get_string(1)):
			bad.append("GroundBlend.%s looks like a kind but is not in KIND_NAMES" % m.get_string(1))
	return bad


static func check_grass_fold() -> Array[String]:
	var bad: Array[String] = []
	var s := Image.load_from_file(ProjectSettings.globalize_path(TerrainArt.GRASS_SHEET))
	if s == null:
		return ["grass.png does not load"]
	var cp := TerrainArt.cell_px()
	if s.get_width() != TerrainArt.GRASS_COLS * cp:
		bad.append("grass.png is %d px wide, not %d columns of %d" % [s.get_width(), TerrainArt.GRASS_COLS, cp])
	if s.get_width() > TextureSizes.LIMIT or s.get_height() > TextureSizes.LIMIT:
		bad.append("grass.png is %dx%d, over %d" % [s.get_width(), s.get_height(), TextureSizes.LIMIT])
	for i in GRASS_COUNT:
		var at := TerrainArt.grass_cell(i)
		if TerrainArt.grass_index(at) != i:
			bad.append("grass_index(grass_cell(%d)) != %d" % [i, i])
		if (at.x + 1) * cp > s.get_width() or (at.y + 1) * cp > s.get_height():
			bad.append("grass cell %d (%s) is outside the sheet" % [i, at])
			return bad
	# the indices the game's constants name
	for i: int in [TerrainArt.V4_SHORT, TerrainArt.V4_FLOWER, TerrainArt.V4_LONG, TerrainArt.V4_SHORTM, TerrainArt.SWAMP_CARPET_FIRST, TerrainArt.SWAMP_BANK_FIRST,
			TerrainArt.SWAMP_BANK_FIRST + 3, TerrainArt.SWAMP_CARPET_FIRST + 8, int(TerrainArt.GRASS_SHORT[0])]:
		if i >= GRASS_COUNT:
			bad.append("grass index %d is beyond the %d cells" % [i, GRASS_COUNT])
	# the swamp turf (still, clipped at the coast) is the tail of the sheet, tested by linear index in shaders/grass_sway.gdshader
	if TerrainArt.SWAMP_CARPET_FIRST + 9 != TerrainArt.SWAMP_BANK_FIRST or TerrainArt.SWAMP_BANK_FIRST + 4 != GRASS_COUNT:
		bad.append("the swamp turf is no longer the tail of the sheet: the shader's still_from test is wrong")
	# every cell the world draws is inside the folded sheet's tiles
	var ts := TerrainArt.build_tile_set()
	var src := ts.get_source(TerrainArt.GRASS_SOURCE) as TileSetAtlasSource
	if src == null:
		bad.append("the tile set has no grass source")
	else:
		for i in GRASS_COUNT:
			if not src.has_tile(TerrainArt.grass_cell(i)):
				bad.append("the grass source has no tile for index %d" % i)
	return bad


## One-off comparison with the old strip (kept outside the repo): pass its path. Every cell of the folded sheet equals the strip's.
static func compare_with_strip(strip_path: String) -> Array[String]:
	var bad: Array[String] = []
	var strip := Image.load_from_file(strip_path)
	var folded := Image.load_from_file(ProjectSettings.globalize_path(TerrainArt.GRASS_SHEET))
	strip.convert(Image.FORMAT_RGBA8)
	folded.convert(Image.FORMAT_RGBA8)
	var cp := strip.get_height()
	for i in strip.get_width() / cp:
		var at := TerrainArt.grass_cell(i)
		var a := strip.get_region(Rect2i(i * cp, 0, cp, cp))
		var b := folded.get_region(Rect2i(at.x * cp, at.y * cp, cp, cp))
		if a.get_data() != b.get_data():
			bad.append("grass cell %d differs from the old strip" % i)
	return bad
