class_name ArtScale
extends RefCounted
## ART_SCALE helper (docs/plans/14_12_shapes_and_art_scale.md). Art may be rendered at a higher
## pixel density than world units; a sheet declares it as "scale" in its JSON (default 1.0) and
## is drawn at 1/scale. `art_scale()` is the game-wide target (data/art.json), used for the
## default camera zoom.

static var _art: float = -1.0


## The game-wide art scale from data/art.json (1.0 when missing).
static func art_scale() -> float:
	if _art < 0.0:
		var d: Dictionary = GameData.load_json("res://data/art.json")
		_art = maxf(0.01, float(d.get("art_scale", 1.0)))
	return _art


## The scale a sheet declares: `src` is a parsed sheet JSON (Dictionary) or a path to one.
static func sheet_scale(src: Variant) -> float:
	var d: Dictionary = {}
	if src is Dictionary:
		d = src
	elif src is String and FileAccess.file_exists(String(src)):
		var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(String(src)))
		if parsed is Dictionary:
			d = parsed
	return maxf(0.01, float(d.get("scale", 1.0)))


## Draw scale for art of the given sheet scale (default: the game-wide art scale).
static func draw_scale(scale: float = -1.0) -> float:
	return 1.0 / (art_scale() if scale <= 0.0 else scale)


## World pixels for `n` art pixels at sheet scale `scale`.
static func px(n: float, scale: float) -> float:
	return n / scale
