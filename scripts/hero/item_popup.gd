class_name ItemPopup
extends Node2D
## A little white tile with a simple picture of an item (or the gold coins) that floats up
## from above the hero's head and slowly fades: shown when the hero gets, sells, spends
## or uses something. If the item left the bag (sold, used, spent, banked), a red X is
## drawn over it. Spawned by Hero as items and gold change.

## Turned off in tests (nobody is watching).
static var enabled := true

const SIZE := 38.0
const LIFE := 2.4  # seconds on screen
const RISE := 46.0  # pixels it floats up
const FADE_FROM := 1.0  # when it starts to fade

var _id := ""
var _amount := 0
var _t := 0.0
var _y0 := 0.0
var _icon: Texture2D


## Floats a popup for `amount` of `item_id` (negative: it left the bag) up from `at`.
static func spawn(parent: Node, at: Vector2, item_id: String, amount: int) -> void:
	if not enabled or FloatingText.muted or parent == null:
		return
	var p := ItemPopup.new()
	p._id = item_id
	p._amount = amount
	p._icon = ItemIcons.icon(item_id)
	p.position = at
	p._y0 = at.y
	p.z_index = 70
	parent.add_child(p)


func _process(delta: float) -> void:
	_t += delta
	if _t >= LIFE:
		queue_free()
		return
	var u := _t / LIFE
	position.y = _y0 - RISE * (1.0 - pow(1.0 - u, 2.0))  # eases out: rises fast, then drifts
	modulate.a = 1.0 if _t < FADE_FROM else 1.0 - (_t - FADE_FROM) / (LIFE - FADE_FROM)
	queue_redraw()


func _draw() -> void:
	var half := SIZE / 2.0
	# A thought bubble: a cloud of white circles with a grey edge, and two small bubbles
	# trailing down toward the hero's head.
	var puffs: Array = [[Vector2.ZERO, half]]
	for i in 8:
		var a := TAU * i / 8.0 + 0.3
		puffs.append([Vector2(cos(a), sin(a)) * (half * 0.82), half * 0.42])
	puffs.append([Vector2(5, half + 9), 5.0])
	puffs.append([Vector2(10, half + 19), 3.0])
	for pf: Array in puffs:  # the outline: every shape a little bigger, in grey
		draw_circle(pf[0], float(pf[1]) + 1.6, Color(0.66, 0.68, 0.72, 0.95))
	for pf: Array in puffs:
		draw_circle(pf[0], float(pf[1]), Color(1, 1, 1, 0.98))
	if _icon != null:
		draw_texture_rect(_icon, Rect2(-half + 3, -half + 3, SIZE - 6, SIZE - 6), false)
	else:
		draw_circle(Vector2.ZERO, 11.0, Color(0.55, 0.5, 0.42))
		var font := ThemeDB.fallback_font
		var letter := Inventory.item_name(_id).left(1)
		draw_string(font, Vector2(-4, 6), letter, HORIZONTAL_ALIGNMENT_LEFT, -1, 16, Color.WHITE)
	if absi(_amount) > 1:
		var font := ThemeDB.fallback_font
		var text := "x%d" % absi(_amount)
		var w := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, 13).x
		var at := Vector2(half * 0.55 - w / 2.0, half * 0.95)
		draw_string_outline(font, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, 13, 4, Color(1, 1, 1, 1))
		draw_string(font, at, text, HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Color(0.12, 0.1, 0.08))
	if _amount < 0:  # taken away: a red X
		var red := Color(0.85, 0.1, 0.08)
		var r := half * 0.62
		draw_line(Vector2(-r, -r), Vector2(r, r), Color(1, 1, 1, 0.9), 6.0)
		draw_line(Vector2(-r, r), Vector2(r, -r), Color(1, 1, 1, 0.9), 6.0)
		draw_line(Vector2(-r, -r), Vector2(r, r), red, 3.5)
		draw_line(Vector2(-r, r), Vector2(r, -r), red, 3.5)
