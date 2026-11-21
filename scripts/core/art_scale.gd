class_name ArtScale
extends RefCounted
## ART_SCALE helper (docs/plans/14_12_shapes_and_art_scale.md). Art may be rendered at a higher
## pixel density than world units; a sheet declares it as "scale" in its JSON (default 1.0) and
## is drawn at 1/scale. `art_scale()` is the game-wide target (data/art.json), used for the
## default camera zoom.
##
## Where each class of sheet declares its "scale" (all default 1, so nothing changes until a
## sheet is re-rendered):
##   - building kit sheets: the sheet's <sheet>.json (BuildingKit.sheet)
##   - voxel character layers: key "art_scale" of the layer's JSON in assets/rendered/layers (its
##     "scale" is already TEX_SCALE; HeroSprites.layer_scale);
##     TEX_SCALE, VIRTUAL and VIRTUAL_ANCHOR are multiplied by it
##   - old-style character sheets: <layer>.json next to assets/rendered/characters/<layer>.png;
##     the frame is 128*scale px, the anchor (64, 98)*scale. The first body layer decides for
##     the whole stack, so all layers of one look must share a scale. Flare sheets and painted
##     critters are always 1. HeroSprites.fit() sets the sprite's scale/offset from the
##     SpriteFrames' "char_scale" meta.
##   - terrain: assets/rendered/terrain.json (TerrainArt.sheet_scale); one scale for terrain.png
##     and grass.png. The tile set is then built in texture pixels, so the TileMapLayer that
##     draws it needs scale TerrainArt.layer_scale() (not yet wired into WorldMap).
##   - FX flipbooks: assets/rendered/fx/<name>.json (SpellFx.fx_scale); same world rectangle.
##   - camera: ArtScale.zoom(base) = base * art_scale() (main.gd default zoom, zoom-in limit,
##     and --zoom).

static var _art: float = -1.0


## The game-wide art scale from data/art.json (1.0 when missing).
static func art_scale() -> float:
	if _art < 0.0:
		var d: Dictionary = GameData.load_json("res://data/art.json")
		_art = maxf(0.01, float(d.get("art_scale", 1.0)))
	return _art


## The scale a sheet declares: `src` is a parsed sheet JSON (Dictionary) or a path to one.
static func sheet_scale(src: Variant, key: String = "scale") -> float:
	var d: Dictionary = {}
	if src is Dictionary:
		d = src
	elif src is String and FileAccess.file_exists(String(src)):
		var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(String(src)))
		if parsed is Dictionary:
			d = parsed
	return maxf(0.01, float(d.get(key, 1.0)))


## A camera zoom (or zoom limit) multiplied by the game-wide art scale. `--zoom=` stays a
## multiplier: zoom 1 shows the art at its natural size.
static func zoom(base: float) -> float:
	return base * art_scale()


## Draw scale for art of the given sheet scale (default: the game-wide art scale).
static func draw_scale(scale: float = -1.0) -> float:
	return 1.0 / (art_scale() if scale <= 0.0 else scale)


## World pixels for `n` art pixels at sheet scale `scale`.
static func px(n: float, scale: float) -> float:
	return n / scale
