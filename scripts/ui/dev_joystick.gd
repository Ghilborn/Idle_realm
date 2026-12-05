class_name DevJoystick
extends Control
## Virtual onscreen thumbstick for Developer Mode free exploration.
## Supports touch, mouse drag, and WASD/Arrow keyboard fallback while visible.

const BASE_RADIUS := 136.0
const KNOB_RADIUS := 52.0
const MAX_PULL := 96.0
const DEADZONE := 0.18
const SIDE := 312.0

var vector := Vector2.ZERO

var _active := false
var _touch_index := -1
var _knob_offset := Vector2.ZERO


func _init() -> void:
	custom_minimum_size = Vector2(SIDE, SIDE)
	size = Vector2(SIDE, SIDE)
	mouse_filter = Control.MOUSE_FILTER_STOP
	visible = false


func _notification(what: int) -> void:
	if what == NOTIFICATION_VISIBILITY_CHANGED and not visible:
		_release()


func _release() -> void:
	_active = false
	_touch_index = -1
	_knob_offset = Vector2.ZERO
	vector = Vector2.ZERO
	queue_redraw()


func _center() -> Vector2:
	return size * 0.5


func _update_from_local(local_pos: Vector2) -> void:
	var delta := local_pos - _center()
	var dist := delta.length()
	if dist > MAX_PULL:
		delta = delta * (MAX_PULL / dist)
	_knob_offset = delta
	var mag := delta.length() / MAX_PULL
	if mag < DEADZONE:
		vector = Vector2.ZERO
	else:
		vector = delta.normalized() * clampf((mag - DEADZONE) / (1.0 - DEADZONE), 0.0, 1.0)
	queue_redraw()


func _gui_input(event: InputEvent) -> void:
	if not visible:
		return
	if event is InputEventScreenTouch:
		var st := event as InputEventScreenTouch
		if st.pressed and not _active:
			_active = true
			_touch_index = st.index
			_update_from_local(st.position)
			accept_event()
		elif not st.pressed and _active and st.index == _touch_index:
			_release()
			accept_event()
	elif event is InputEventScreenDrag:
		var sd := event as InputEventScreenDrag
		if _active and sd.index == _touch_index:
			_update_from_local(sd.position)
			accept_event()
	elif event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_LEFT:
			if mb.pressed:
				_active = true
				_touch_index = -1
				_update_from_local(mb.position)
				accept_event()
			elif _active:
				_release()
				accept_event()
	elif event is InputEventMouseMotion:
		if _active and _touch_index == -1:
			_update_from_local((event as InputEventMouseMotion).position)
			accept_event()


## Returns the active thumbstick vector, or WASD/Arrow key direction on desktop.
func input_vector() -> Vector2:
	if not visible:
		return Vector2.ZERO
	if vector.length_squared() > 0.001:
		return vector
	var kb := Vector2.ZERO
	if Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT):
		kb.x -= 1.0
	if Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT):
		kb.x += 1.0
	if Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP):
		kb.y -= 1.0
	if Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN):
		kb.y += 1.0
	return kb.normalized() if kb.length_squared() > 0.0 else Vector2.ZERO


func _draw() -> void:
	var c := _center()
	# Outer pad
	draw_circle(c, BASE_RADIUS, Color(0.08, 0.08, 0.10, 0.58))
	draw_arc(c, BASE_RADIUS, 0.0, TAU, 48, Color(0.85, 0.72, 0.42, 0.80), 4.0, true)
	draw_arc(c, BASE_RADIUS * 0.5, 0.0, TAU, 32, Color(1.0, 1.0, 1.0, 0.14), 1.5, true)
	# Subtle 8-way directional ticks
	for i in 8:
		var a := i * PI / 4.0
		var dir := Vector2(cos(a), sin(a))
		var r0 := BASE_RADIUS - (24.0 if i % 2 == 0 else 16.0)
		var r1 := BASE_RADIUS - 6.0
		draw_line(c + dir * r0, c + dir * r1, Color(0.95, 0.85, 0.60, 0.55 if i % 2 == 0 else 0.30), 2.0, true)
	# Thumb knob
	var knob_pos := c + _knob_offset
	var knob_col := Color(0.95, 0.82, 0.48, 0.92) if _active else Color(0.86, 0.78, 0.58, 0.78)
	draw_circle(knob_pos + Vector2(0, 2), KNOB_RADIUS, Color(0.0, 0.0, 0.0, 0.35))
	draw_circle(knob_pos, KNOB_RADIUS, knob_col)
	draw_arc(knob_pos, KNOB_RADIUS, 0.0, TAU, 32, Color(1.0, 0.96, 0.84, 0.90), 2.0, true)
