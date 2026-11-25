class_name FountainArt
extends RefCounted
## The market fountain's rendered art (tools/blender/kit3_fountain_final.py -> assets/rendered/fountain/fountain4.png
## + .json): a still stone sprite, a ground shadow (multiply) and WATER frames that loop (12 at 11 fps). Everything
## is positioned from the footprint centre at ground level. Sheet px are drawn at 1 / scale (2.0); the shadow is
## stored at map resolution. The texture loads on a worker thread from PropArt.sprite_for("") at startup, so the
## first sight of the fountain never stalls; until it is ready PropArt keeps the small code-drawn one.

const SHEET := "res://assets/rendered/fountain/fountain4.png"
const META := "res://assets/rendered/fountain/fountain4.json"

## Set false for a reduced-motion setting (the game has none yet): the fountain then shows frame 0.
static var animate := true

static var meta: Dictionary = {}
static var _requested := false
static var _tex: Texture2D = null
static var _bounds := Rect2()


## Starts loading the meta (now) and the texture (on a worker thread). Safe to call again.
static func warm() -> void:
	if _requested:
		return
	_requested = true
	if FileAccess.file_exists(META):
		var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(META))
		if parsed is Dictionary:
			meta = parsed
	if meta.is_empty():
		return
	ResourceLoader.load_threaded_request(SHEET, "Texture2D")
	_bounds = _compute_bounds()


## True once the texture has finished loading (polls the worker).
static func ready() -> bool:
	if _tex != null:
		return true
	if not _requested or meta.is_empty():
		return false
	if ResourceLoader.load_threaded_get_status(SHEET) == ResourceLoader.THREAD_LOAD_LOADED:
		_tex = ResourceLoader.load_threaded_get(SHEET) as Texture2D
	return _tex != null


static func frame_count() -> int:
	return (meta.get("water", []) as Array).size()


static func fps() -> float:
	return float(meta.get("fps", 11))


## Which water frame shows at time `t` seconds: wraps at the frame count (seamless loop).
static func frame_at(t: float) -> int:
	var n := frame_count()
	if n <= 0 or not animate:
		return 0
	return posmod(int(floor(t * fps())), n)


## Next frame, wrapping.
static func next_frame(f: int) -> int:
	var n := frame_count()
	return 0 if n <= 0 else (f + 1) % n


static func _rect(e: Dictionary) -> Rect2:
	var r: Array = e["rect"]
	return Rect2(float(r[0]), float(r[1]), float(r[2]), float(r[3]))


static func _anchor(e: Dictionary) -> Vector2:
	var a: Array = e["anchor"]
	return Vector2(float(a[0]), float(a[1]))


## Map-px rectangle (relative to the footprint centre) that everything is drawn in; the off-screen notifier uses it.
static func bounds() -> Rect2:
	return _bounds


static func _compute_bounds() -> Rect2:
	var k := 1.0 / float(meta.get("scale", 2.0))
	var out := Rect2()
	var first := true
	var parts: Array = [meta["stone"]] + (meta["water"] as Array)
	for e: Dictionary in parts:
		var r := Rect2(-_anchor(e) * k, _rect(e).size * k)
		out = r if first else out.merge(r)
		first = false
	var sh: Dictionary = meta["shadow"]
	var sk := float(sh.get("scale", 1.0))
	return out.merge(Rect2(-_anchor(sh) * sk, _rect(sh).size * sk))


## Draws stone and water frame `f` with the footprint centre at `origin` (call from a CanvasItem's _draw).
static func draw(item: CanvasItem, origin: Vector2, f: int) -> void:
	var k := 1.0 / float(meta.get("scale", 2.0))
	var st: Dictionary = meta["stone"]
	item.draw_texture_rect_region(_tex, Rect2(origin - _anchor(st) * k, _rect(st).size * k), _rect(st))
	var w: Dictionary = (meta["water"] as Array)[clampi(f, 0, frame_count() - 1)]
	item.draw_texture_rect_region(_tex, Rect2(origin - _anchor(w) * k, _rect(w).size * k), _rect(w))


## A child Sprite2D for the ground shadow (the sheet's alpha is its strength), at `origin`.
static func make_shadow(origin: Vector2) -> Sprite2D:
	var sh: Dictionary = meta["shadow"]
	var at := AtlasTexture.new()
	at.atlas = _tex
	at.region = _rect(sh)
	var s := Sprite2D.new()
	s.texture = at
	s.centered = false
	var sk := float(sh.get("scale", 1.0))
	s.scale = Vector2(sk, sk)
	s.position = origin - _anchor(sh) * sk
	s.self_modulate = Color(0.1, 0.1, 0.16, 0.8)  # a soft dark contact shadow (plain alpha blend: robust at dusk, no blend-mode quirks)
	s.show_behind_parent = true
	s.name = "FountainShadow"
	return s
