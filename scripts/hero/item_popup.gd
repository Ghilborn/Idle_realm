class_name ItemPopup
extends Node2D
## A little white tile with a simple picture of an item (or the gold coins) that floats up
## from above the hero's head and slowly fades: shown when the hero gets, sells, spends
## or uses something. If the item left the bag (sold, used, spent, banked), a red X is
## drawn over it. Spawned by Hero as items and gold change.

## Turned off in tests (nobody is watching).
static var enabled := true

const SIZE := 38.0
const LIFE := 2.6  # seconds on screen
const RISE := 90.0  # pixels it floats up (steadily)
const FADE_FROM := 1.2  # when it starts to fade

var _id := ""
var _amount := 0
var _t := 0.0
var _y0 := 0.0
var _icon: Texture2D
var _delay := 0.0  # seconds before it appears (popups come one after another, never side by side)


## Floats a popup for `amount` of `item_id` (negative: it left the bag) up from `at`.
static func spawn(parent: Node, at: Vector2, item_id: String, amount: int, delay: float = 0.0) -> void:
	if not enabled or FloatingText.muted or parent == null:
		return
	var p := ItemPopup.new()
	p._id = item_id
	p._amount = amount
	p._icon = ItemIcons.icon(item_id)
	p._delay = delay
	p.visible = delay <= 0.0
	p.position = at - Vector2(0.0, Walker.lift_at(parent, at))
	p._y0 = p.position.y
	p.z_index = 70
	parent.add_child(p)


func _process(delta: float) -> void:
	if _delay > 0.0:
		_delay -= delta
		visible = _delay <= 0.0
		return
	_t += delta
	if _t >= LIFE:
		queue_free()
		return
	var u := _t / LIFE
	position.y = _y0 - RISE * u  # a steady float upward
	modulate.a = 1.0 if _t < FADE_FROM else 1.0 - (_t - FADE_FROM) / (LIFE - FADE_FROM)
	queue_redraw()


func _draw() -> void:
	var half := SIZE / 2.0
	# One round white bubble with a soft grey rim.
	draw_circle(Vector2.ZERO, half + 2.4, Color(0.62, 0.64, 0.68, 0.95))
	draw_circle(Vector2.ZERO, half + 0.8, Color(1, 1, 1, 0.98))
	if _icon != null:
		draw_texture_rect(_icon, Rect2(-half + 4, -half + 4, SIZE - 8, SIZE - 8), false)
	else:
		draw_circle(Vector2.ZERO, 11.0, Color(0.55, 0.5, 0.42))
		var font := ThemeDB.fallback_font
		var letter := Inventory.item_name(_id).left(1)
		draw_string(font, Vector2(-4, 6), letter, HORIZONTAL_ALIGNMENT_LEFT, -1, 16, Color.WHITE)
	if absi(_amount) > 1:
		var font := ThemeDB.fallback_font
		var text := "x%d" % absi(_amount)
		var w := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 13).x
		var at := Vector2(half * 0.5 - w / 2.0, half * 0.9)
		draw_string_outline(font, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, 13, 4, Color(1, 1, 1, 1))
		draw_string(font, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Color(0.12, 0.1, 0.08))
	if _amount < 0:  # taken away: a red X
		var red := Color(0.85, 0.1, 0.08)
		var r := half * 0.58
		draw_line(Vector2(-r, -r), Vector2(r, r), Color(1, 1, 1, 0.9), 6.0)
		draw_line(Vector2(-r, r), Vector2(r, -r), Color(1, 1, 1, 0.9), 6.0)
		draw_line(Vector2(-r, -r), Vector2(r, r), red, 3.5)
		draw_line(Vector2(-r, r), Vector2(r, -r), red, 3.5)
