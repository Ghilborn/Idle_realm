class_name DeathFade
extends CanvasLayer
## A death: the screen fades to black with "You died" on it, the hero comes back at the respawn spot
## behind the black (the ground there is prepared a little a frame meanwhile), then it fades in.
## `Hero.death_gate` points at `begin`. All timing runs through `step(delta)` so tests can drive it.

const BUDGET_USEC := 40000  # preparing the respawn ground, per frame (hidden by the black screen)
const MAX_WAIT := 30.0

enum Phase { IDLE, OUT, HOLD, IN }

var phase := Phase.IDLE
var alpha := 0.0
## Callable(to: Vector2i, budget_usec: int) -> bool: prepares the ground a little, true when ready.
var prepare: Callable
var _to := Vector2i.ZERO
var _go: Callable
var _t := 0.0
var _out_s := 0.8
var _hold_s := 1.2
var _rect: ColorRect
var _label: Label


func _init() -> void:
	layer = 100
	var ui: Dictionary = (GameData.load_json("res://data/log.json") as Dictionary).get("ui", {})
	_out_s = float(ui.get("death_fade_seconds", 0.8))
	_hold_s = float(ui.get("death_hold_seconds", 1.2))
	_rect = ColorRect.new()
	_rect.color = Color.BLACK
	_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_rect)
	_label = Label.new()
	_label.text = String(ui.get("death_title", "You died"))
	_label.set_anchors_preset(Control.PRESET_FULL_RECT)
	_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_label.add_theme_font_size_override("font_size", 64)
	_label.add_theme_color_override("font_color", Color("b02a2a"))
	_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_rect.add_child(_label)
	_apply()


## Starts the fade; `go` makes the respawn once it is black and the ground at `to` is ready.
func begin(to: Vector2i, go: Callable) -> void:
	if phase != Phase.IDLE:
		go.call()
		return
	_to = to
	_go = go
	phase = Phase.OUT
	_t = 0.0


func is_busy() -> bool:
	return phase != Phase.IDLE


func _process(delta: float) -> void:
	step(delta)


func step(delta: float) -> void:
	_t += delta
	match phase:
		Phase.OUT:
			alpha = clampf(_t / maxf(_out_s, 0.01), 0.0, 1.0)
			if alpha >= 1.0:
				phase = Phase.HOLD
				_t = 0.0
		Phase.HOLD:
			var ready := not prepare.is_valid() or bool(prepare.call(_to, BUDGET_USEC))
			if (ready and _t >= _hold_s) or _t > MAX_WAIT:
				_go.call()
				phase = Phase.IN
				_t = 0.0
		Phase.IN:
			alpha = 1.0 - clampf(_t / maxf(_out_s, 0.01), 0.0, 1.0)
			if alpha <= 0.0:
				phase = Phase.IDLE
	_apply()


func _apply() -> void:
	_rect.modulate.a = alpha
	_rect.visible = alpha > 0.0
