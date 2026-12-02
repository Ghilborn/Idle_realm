extends RefCounted
## Texture size guard (scripts/core/texture_sizes.gd), the GroundBlend kind numbers, and the folded grass.png (TerrainArt.grass_cell).

## Every GroundBlend picture kind. Add new kinds here (the two lists must stay in step with ground_blend.gd).
const KIND_NAMES: Array[String] = ["WATER", "COBBLE", "ROAD", "DIRT", "PEBBLE", "BANK", "WET", "GRASS", "MEADOW", "BLOOM", "SAND",
	"SWAMP_WATER", "TURF", "PAVED", "SWAMP_BANK", "DESERT_SAND", "OASIS_TURF"]

## Grass indices the game addresses: first and count of each family (see the V4_* / GRASS_* / SWAMP_* constants of TerrainArt).
const GRASS_COUNT := 167


static func check_sizes() -> Array[String]:
	var list := TextureSizes.list_exported()
	var bad := TextureSizes.violations(list)
	if list.size() < 100:
		bad.append("only %d exported PNGs found: the walk is broken" % list.size())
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


## terrain.png + terrain_2.png and the folded tall_grass.png / swamp_reeds.png: sizes, and every cell the game addresses has a tile.
static func check_split() -> Array[String]:
	var bad: Array[String] = []
	var cp := TerrainArt.cell_px()
	var ts := TerrainArt.build_tile_set()
	var a := ts.get_source(TerrainArt.SOURCE) as TileSetAtlasSource
	var b := ts.get_source(TerrainArt.SOURCE_B) as TileSetAtlasSource if ts.has_source(TerrainArt.SOURCE_B) else null
	if b == null:
		return ["the tile set has no second terrain source"]
	if a.texture.get_height() != TerrainArt.SPLIT_ROW * cp or b.texture.get_height() != 7 * cp or a.texture.get_width() != 20 * cp or b.texture.get_width() != 20 * cp:
		bad.append("terrain sheets are %s and %s, not 20 x 32 and 20 x 7 cells" % [a.texture.get_size(), b.texture.get_size()])
	var seen := {}
	for at in TerrainArt.PAVE_MASKS:
		var src := ts.get_source(TerrainArt.sheet_source(at)) as TileSetAtlasSource
		if not src.has_tile(TerrainArt.sheet_cell(at)):
			bad.append("paving mask %s has no tile in source %d" % [at, TerrainArt.sheet_source(at)])
		if seen.has(at):
			bad.append("paving mask %s twice" % at)
		seen[at] = true
	for sheet: Array in [[TerrainArt.TALL_SOURCE, TerrainArt.TALL_PER, 20], [TerrainArt.REED_SOURCE, TerrainArt.REED_PER, 18]]:
		var src := ts.get_source(sheet[0]) as TileSetAtlasSource
		if src == null:
			bad.append("source %d missing" % sheet[0])
			continue
		var sz := src.texture.get_size()
		if sz.x > TextureSizes.LIMIT or sz.y > TextureSizes.LIMIT or int(sz.x) != 16 * cp or int(sz.y) != int(sheet[1]) * 2 * cp:
			bad.append("source %d sheet is %s" % [sheet[0], sz])
		var folded := {}
		for slot in int(sheet[2]):
			for col in 8:
				var at := TerrainArt.fold_tall(Vector2i(col, slot * 2), int(sheet[1]))
				if not src.has_tile(at):
					bad.append("source %d slot %d col %d -> %s has no tile" % [sheet[0], slot, col, at])
				if folded.has(at):
					bad.append("source %d: two slots fold to %s" % [sheet[0], at])
				folded[at] = true
	return bad


## One-off (needs the old sheets, from `git show <old commit>:assets/rendered/<name>.png` in `dir`): every relocated cell is byte equal.
static func compare_with_old(dir: String) -> Array[String]:
	var bad: Array[String] = []
	var cp := TerrainArt.cell_px()
	var old_t := Image.load_from_file(dir.path_join("terrain.png"))
	old_t.convert(Image.FORMAT_RGBA8)
	var ta := Image.load_from_file(ProjectSettings.globalize_path(TerrainArt.RENDERED_SHEET))
	var tb := Image.load_from_file(ProjectSettings.globalize_path(TerrainArt.SHEET_B))
	ta.convert(Image.FORMAT_RGBA8)
	tb.convert(Image.FORMAT_RGBA8)
	var n := 0
	for y in old_t.get_height() / cp:
		for x in old_t.get_width() / cp:
			var at := Vector2i(x, y)
			var img := ta if TerrainArt.sheet_source(at) == TerrainArt.SOURCE else tb
			var c := TerrainArt.sheet_cell(at)
			if old_t.get_region(Rect2i(x * cp, y * cp, cp, cp)).get_data() != img.get_region(Rect2i(c.x * cp, c.y * cp, cp, cp)).get_data():
				bad.append("terrain cell %s differs" % at)
			n += 1
	for sheet: Array in [["tall_grass.png", TerrainArt.TALL_SHEET, TerrainArt.TALL_PER], ["swamp_reeds.png", TerrainArt.REED_SHEET, TerrainArt.REED_PER]]:
		var o := Image.load_from_file(dir.path_join(sheet[0]))
		var f := Image.load_from_file(ProjectSettings.globalize_path(sheet[1]))
		o.convert(Image.FORMAT_RGBA8)
		f.convert(Image.FORMAT_RGBA8)
		for slot in o.get_height() / (2 * cp):
			for col in 8:
				var at := TerrainArt.fold_tall(Vector2i(col, slot * 2), int(sheet[2]))
				var old_r := o.get_region(Rect2i(col * cp, slot * 2 * cp, cp, 2 * cp))
				if old_r.get_data() != f.get_region(Rect2i(at.x * cp, at.y * cp, cp, 2 * cp)).get_data():
					bad.append("%s slot %d col %d differs" % [sheet[0], slot, col])
				n += 1
	print("compared %d cells/pairs, %d differ" % [n, bad.size()])
	return bad


## Every sprite layer name that gear, monsters, town and townsfolk data refer to (keys body, body_options,
## body_variants, weapon, offhand) resolves to a sheet: a voxel layer, a critter, or a characters/ sheet.
static func check_layer_names() -> Array[String]:
	var bad: Array[String] = []
	var names := {}
	for path in ["res://data/gear.json", "res://data/monsters.json", "res://data/settlement/townsfolk.json", "res://data/town.json"]:
		var d: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
		if d == null:
			bad.append("%s does not parse" % path)
			continue
		_collect_layers(d, path, names)
	if names.size() < 10:
		bad.append("only %d layer names found: the scan is broken" % names.size())
	for n: String in names:
		var ok := HeroSprites.has_layer(n) or CritterArt.has(n) or ResourceLoader.exists(HeroSprites.layer_path(n)) \
			or FileAccess.file_exists("res://assets/rendered/characters/%s.json" % n)
		if not ok:
			bad.append("layer '%s' (%s) has no sheet" % [n, names[n]])
	for n in ["clothes", "leather_armor", "steel_armor", "male_head1", "male_head2", "male_head3", "mace", "dagger", "fishing_rod", "pickaxe", "skeleton", "bog_ghoul", "goblin_shaman"]:
		if not HeroSprites.has_layer(n):
			bad.append("'%s' must be a voxel layer (its characters/ sheet is deleted)" % n)
	return bad


static func _collect_layers(v: Variant, src: String, out: Dictionary, key: String = "") -> void:
	if v is Dictionary:
		for k: String in v:
			_collect_layers(v[k], src, out, k)
	elif v is Array:
		for e in v:
			_collect_layers(e, src, out, key)
	elif v is String and key in ["body", "body_options", "body_variants", "weapon", "offhand"] and String(v) != "":
		out[String(v).get_slice(":", 0)] = src
