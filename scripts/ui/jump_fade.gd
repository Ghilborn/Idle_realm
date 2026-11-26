class_name JumpFade
extends CanvasLayer
## Fades the screen to black around a far jump of the hero (waystone, Teleport, respawn) so that
## preparing the ground there (roads, chunks) never shows as a freeze: fade out, prepare a little
## a frame, make the jump, fade in. `Hero.jump_gate` points at `begin`. All timing runs through
## `step(delta)` so tests can drive it.

const FADE_OUT := 0.25
const FADE_IN := 0.25
const BUDGET_USEC := 180000  # preparing the ground, per frame (hidden by the black screen)
const MAX_WAIT := 20.0  # give up preparing after this long and jump anyway

enum Phase { IDLE, OUT, WARM, IN }

var phase := Phase.IDLE
var alpha := 0.0
## Callable(to: Vector2i, budget_usec: int) -> bool: prepares the ground a little, true when ready.
var prepare: Callable
var _to := Vector2i.ZERO
var _go: Callable
var _t := 0.0
var _rect: ColorRect


func _init() -> void:
	layer = 100
	_rect = ColorRect.new()
	_rect.color = Color.BLACK
	_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_rect.modulate.a = 0.0
	add_child(_rect)


## Starts a jump to `to`; `go` makes the move once the ground is ready.
func begin(to: Vector2i, go: Callable) -> void:
	if phase != Phase.IDLE:
		go.call()  # (already fading: do not stack)
		return
	_to = to
	_go = go
	phase = Phase.OUT
	_t = 0.0
	_apply()


func is_busy() -> bool:
	return phase != Phase.IDLE


func _process(delta: float) -> void:
	step(delta)


func step(delta: float) -> void:
	match phase:
		Phase.OUT:
			_t += delta
			alpha = clampf(_t / FADE_OUT, 0.0, 1.0)
			if alpha >= 1.0:
				phase = Phase.WARM
				_t = 0.0
		Phase.WARM:
			_t += delta
			var ready := true
			if prepare.is_valid():
				ready = bool(prepare.call(_to, BUDGET_USEC))
			if ready or _t > MAX_WAIT:
				_go.call()
				phase = Phase.IN
				_t = 0.0
		Phase.IN:
			_t += delta
			alpha = 1.0 - clampf(_t / FADE_IN, 0.0, 1.0)
			if alpha <= 0.0:
				phase = Phase.IDLE
	_apply()


func _apply() -> void:
	_rect.modulate.a = alpha
	_rect.visible = alpha > 0.0
