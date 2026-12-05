class_name TeleportScreen
extends DeathFade
## The screen a far jump (waystone, Teleport) goes through: the portal in the forest, its vortex turning,
## "Teleporting" and a bar that fills as the ground at the other end is drawn. Same phases as DeathFade
## (fade in, move, wait until `settled`, fade out); it stays up at least MIN_SHOWN seconds so it never
## just flashes. The pictures are made by tools/blender/portal_forest.py and portal_screen_ui.py.

const DIR := "res://assets/ui/teleport/"
const VORTEX_SHADER := "res://shaders/teleport_vortex.gdshader"
const ART := Vector2(1080, 1920)
const MIN_SHOWN := 1.0
## Where the pieces sit in the 1080 x 1920 art (portal_screen_ui.py keeps exactly these areas).
const CAPTION_AT := Rect2(60, 1560, 960, 144)
const BAR_AT := Rect2(60, 1690, 960, 120)
const FILL_AT := Rect2(134, 1728, 812, 40)
## How quickly the bar catches up with the real figure (share per second).
const BAR_SPEED := 2.5

## Callable() -> float 0..1, optional: how much of the arrival is drawn.
var progress: Callable
var shown_progress := 0.0
var _root: Control
var _hud: Control  # caption and bar, laid out in art units and scaled to the screen's width
var _fill: Control
var _material: ShaderMaterial
var _clock := 0.0
var _arrival_settled: Callable


func _init() -> void:
	super()
	_label.text = ""
	_out_s = 0.35
	_hold_s = 0.0
	_root = Control.new()
	_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.clip_contents = true
	_rect.add_child(_root)
	var back := _picture("background", Rect2())
	back.set_anchors_preset(Control.PRESET_FULL_RECT)
	back.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	_material = ShaderMaterial.new()
	_material.shader = load(VORTEX_SHADER) as Shader
	back.material = _material
	_root.add_child(back)
	_hud = Control.new()
	_hud.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_hud.size = ART
	_root.add_child(_hud)
	_hud.add_child(_picture("caption", CAPTION_AT))
	_hud.add_child(_picture("bar_frame", BAR_AT))
	_fill = Control.new()  # (clips the full bar to the share done)
	_fill.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_fill.clip_contents = true
	_fill.position = FILL_AT.position
	_fill.size = Vector2(0, FILL_AT.size.y)
	_fill.add_child(_picture("bar_fill", Rect2(Vector2.ZERO, FILL_AT.size)))
	_hud.add_child(_fill)
	_hud.add_child(_picture("bar_ends", BAR_AT))


func _picture(name: String, at: Rect2) -> TextureRect:
	var t := TextureRect.new()
	t.texture = load(DIR + name + ".png") as Texture2D
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.mouse_filter = Control.MOUSE_FILTER_IGNORE
	t.position = at.position
	t.size = at.size
	return t


## Sets what "drawn" means: the screen also waits out its shortest showing before it clears.
func wait_for(arrival_settled: Callable) -> void:
	_arrival_settled = arrival_settled
	settled = _done


func _done() -> bool:
	var ready := not _arrival_settled.is_valid() or bool(_arrival_settled.call())
	if ready:
		shown_progress = minf(1.0, shown_progress + 0.12)  # (nearly there: run the bar home)
	return ready and _t >= MIN_SHOWN and shown_progress >= 1.0


func begin(to: Vector2i, go: Callable) -> void:
	if phase == Phase.IDLE:
		shown_progress = 0.0
	super(to, go)


func step(delta: float) -> void:
	if phase == Phase.SETTLE:
		var want := 0.0
		if progress.is_valid():
			want = clampf(float(progress.call()), 0.0, 1.0) * 0.92  # (the last part is "ready")
		want = maxf(want, minf(0.5, _t / MIN_SHOWN * 0.5))
		shown_progress = maxf(shown_progress, move_toward(shown_progress, want, BAR_SPEED * delta))
	_clock += delta
	super(delta)
	_rect.mouse_filter = Control.MOUSE_FILTER_STOP if phase != Phase.IDLE else Control.MOUSE_FILTER_IGNORE


func _apply() -> void:
	super()
	if _root == null or phase == Phase.IDLE:
		return
	_material.set_shader_parameter("turn", _clock * 0.55)
	_fill.size.x = FILL_AT.size.x * shown_progress
	var view := _root.size
	if view.x <= 0.0:
		return
	var scale := view.x / ART.x
	_hud.scale = Vector2(scale, scale)
	_hud.position = Vector2(0, view.y - ART.y * scale)  # (the bar keeps to the bottom on taller phones)
