class_name HoldDrag
extends Node
## Press and hold a HUD element for a moment, then drag it anywhere in the world view (never
## under the tab panel, where it would be lost from sight); where you leave it is remembered (as a fraction of the screen, so it survives other sizes). A quick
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
var _home: Array = []  # the anchors and offsets it was laid out with, for a reset

## How much of the screen height (from the top) dragged elements may use: the world view.
static var area_fraction := 1.0
static var _all: Array = []


static func attach(t: Control, setting_key: String) -> HoldDrag:
	var d := HoldDrag.new()
	d.target = t
	d.key = setting_key
	d._home = [t.anchor_left, t.anchor_top, t.anchor_right, t.anchor_bottom, t.offset_left, t.offset_top, t.offset_right, t.offset_bottom]
	_all.append(d)
	t.resized.connect(d._reclamp)  # once it knows its size (and if that changes), keep it in view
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
	if target != null and target.is_inside_tree():
		var p := target.get_parent_control()
		if p != null and p.size.y > 0.0:
			return p.size  # the HUD's own area (inside the safe area): the tab panel sits at area_fraction of it
		return target.get_viewport().get_visible_rect().size
	return Vector2(720, 1280)


## Puts the element's centre at `center` (clamped on screen), freeing it from its anchors.
func _place_center(center: Vector2) -> void:
	var vs := _screen()
	var sz := target.size
	var room := Vector2(vs.x, vs.y * area_fraction)
	var pos := (center - sz / 2.0).clamp(Vector2.ZERO, (room - sz).max(Vector2.ZERO))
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


func _exit_tree() -> void:
	_all.erase(self)


## Puts every movable HUD element back where it started and forgets the moves.
static func reset_all() -> void:
	for d: HoldDrag in _all:
		if not is_instance_valid(d) or d.target == null:
			continue
		Settings.clear("hud_" + d.key)
		var h: Array = d._home
		d.target.anchor_left = h[0]
		d.target.anchor_top = h[1]
		d.target.anchor_right = h[2]
		d.target.anchor_bottom = h[3]
		d.target.offset_left = h[4]
		d.target.offset_top = h[5]
		d.target.offset_right = h[6]
		d.target.offset_bottom = h[7]


## A moved element keeps itself inside the world view as its size settles or changes (a
## restored position was checked before the element knew how tall it is).
func _reclamp() -> void:
	if target == null or not target.is_inside_tree() or _dragging:
		return
	if Settings.get_value("hud_" + key) is Vector2:
		var room := _screen().y * area_fraction
		if target.offset_top + target.size.y > room + 0.5 or target.offset_top < 0.0:
			_place_center(Vector2(target.offset_left, target.offset_top) + target.size / 2.0)
