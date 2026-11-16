class_name HoldDrag
extends Node
## Press and hold a HUD element for a moment, then drag it anywhere on screen; where you
## leave it is remembered (as a fraction of the screen, so it survives other sizes). A quick
## tap or a swipe that starts on it is left alone, so buttons and scrolling still work.

const HOLD_SECONDS := 0.35
const SLOP := 14.0  # moving further than this before the hold time is up cancels the hold

var target: Control
var key := ""
var _press := Vector2.ZERO
var _held := 0.0
var _armed := false
var _dragging := false
var _grab := Vector2.ZERO  # where on the element it was grabbed


static func attach(t: Control, setting_key: String) -> HoldDrag:
	var d := HoldDrag.new()
	d.target = t
	d.key = setting_key
	t.add_child(d)
	return d


func _ready() -> void:
	if is_inside_tree():
		get_viewport().size_changed.connect(_restore)
	call_deferred("_restore")


func _restore() -> void:
	var saved: Variant = Settings.get_value("hud_" + key)
	if saved is Vector2 and target != null and target.is_inside_tree():
		_place_center((saved as Vector2) * _screen())


## The screen size (the game's 720 x 1280 when not in the tree, e.g. in tests).
func _screen() -> Vector2:
	return target.get_viewport().get_visible_rect().size if target != null and target.is_inside_tree() else Vector2(720, 1280)


## Puts the element's centre at `center` (clamped on screen), freeing it from its anchors.
func _place_center(center: Vector2) -> void:
	var vs := _screen()
	var sz := target.size
	var pos := (center - sz / 2.0).clamp(Vector2.ZERO, (vs - sz).max(Vector2.ZERO))
	target.anchor_left = 0.0
	target.anchor_right = 0.0
	target.anchor_top = 0.0
	target.anchor_bottom = 0.0
	target.offset_left = pos.x
	target.offset_top = pos.y
	target.offset_right = pos.x + sz.x
	target.offset_bottom = pos.y + sz.y


func _input(event: InputEvent) -> void:
	if target == null or not target.is_visible_in_tree():
		return
	if event is InputEventMouseButton and (event as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
		var mb := event as InputEventMouseButton
		if mb.pressed:
			if target.get_global_rect().has_point(mb.position):
				_armed = true
				_dragging = false
				_held = 0.0
				_press = mb.position
		else:
			_armed = false
			if _dragging:
				_dragging = false
				target.modulate = Color.WHITE
				var vs := _screen()
				Settings.set_value("hud_" + key, (target.global_position + target.size / 2.0) / vs)
				get_viewport().set_input_as_handled()  # not a tap on what's underneath
	elif event is InputEventMouseMotion:
		var mm := event as InputEventMouseMotion
		if _dragging:
			_place_center(mm.position - _grab + target.size / 2.0)
			get_viewport().set_input_as_handled()
		elif _armed and (mm.position - _press).length() > SLOP:
			_armed = false  # it's a swipe or a scroll, not a hold


func _process(delta: float) -> void:
	if _armed and not _dragging:
		_held += delta
		if _held >= HOLD_SECONDS:
			_dragging = true
			_grab = _press - target.global_position
			target.modulate = Color(1.0, 1.0, 0.85, 0.85)  # lifted
			Input.vibrate_handheld(35)
