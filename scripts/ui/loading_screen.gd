class_name LoadingScreen
extends Control
## The screen while a character is made or loaded: the dragon's cave, a heading, a tip, the percentage and the
## bar of embers. Session owns it and feeds it `done` (0..1). The pictures are made by
## tools/blender/loading_scene.py and loading_screen_ui.py, at ART size.

const DIR := "res://assets/ui/loading/"
const TIPS := "res://data/loading_tips.json"
const ART := Vector2(1080, 2185)
## Of a picture taller than the screen, this share of what doesn't fit is cut from the top.
const CUT_TOP := 0.4
## The bar is the teleport screen's own (TeleportScreen): its pictures, and its fill's place inside the frame.
const BAR_AT := Rect2(60, 1990, 960, 120)
const FILL_AT := Rect2(134, 2028, 812, 40)
const DIGIT_CELL := Vector2(90, 100)
const DIGIT_STEP := 54.0
const DIGIT_Y := 1916.0
## How fast the shown figure catches up with the real one (share per second).
const SPEED := 0.9

var target := 0.0
var shown := 0.0
var tip := ""
var _back: TextureRect
var _shade_top: TextureRect
var _shade_bottom: TextureRect
var _head: Control  # heading and tip, from the top edge
var _foot: Control  # percentage, bar and status, from the bottom edge
var _tip_label: Label
var _step_label: Label  # what is being loaded now, under the bar
var _detail_label: Label  # the exact file or piece of work (LoadDetail), under that
var _fill: Control
var _digits: Digits
var _rng := RandomNumberGenerator.new()


class Digits extends Control:
	var sheet: Texture2D
	var text := "0%"

	func _draw() -> void:
		var wide := text.length() * DIGIT_STEP - DIGIT_STEP / 6.0
		var x := (ART.x - wide) / 2.0
		for ch in text:
			var i := "0123456789%".find(ch)
			if i >= 0:
				draw_texture_rect_region(sheet, Rect2(Vector2(x + (DIGIT_STEP - DIGIT_STEP / 6.0 - DIGIT_CELL.x) / 2.0, 0), DIGIT_CELL),
					Rect2(Vector2(i * DIGIT_CELL.x, 0), DIGIT_CELL))
			x += DIGIT_STEP


func _init() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP  # no second tap on the menu behind
	clip_contents = true
	var black := ColorRect.new()
	black.color = Color.BLACK
	black.set_anchors_preset(Control.PRESET_FULL_RECT)
	black.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(black)
	_back = _picture("background", Rect2(Vector2.ZERO, ART))
	add_child(_back)
	_shade_top = _shade(true)
	_shade_bottom = _shade(false)
	_head = _layer()
	_head.add_child(_picture("heading", Rect2(0, 0, ART.x, 260)))
	_tip_label = Label.new()
	_tip_label.position = Vector2(30, 246)
	_tip_label.size = Vector2(ART.x - 60, 120)
	_tip_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_tip_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_tip_label.add_theme_font_size_override("font_size", 34)
	_tip_label.add_theme_color_override("font_color", Color(0.87, 0.85, 0.82))
	_tip_label.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.9))
	_head.add_child(_tip_label)
	_foot = _layer()
	_digits = Digits.new()
	_digits.sheet = load(DIR + "digits.png") as Texture2D
	_digits.position = Vector2(0, DIGIT_Y)
	_digits.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_foot.add_child(_digits)
	_foot.add_child(_bar_picture("bar_frame", BAR_AT))
	_fill = Control.new()  # (clips the full bar to the share done)
	_fill.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_fill.clip_contents = true
	_fill.position = FILL_AT.position
	_fill.size = Vector2(0, FILL_AT.size.y)
	_fill.add_child(_bar_picture("bar_fill", Rect2(Vector2.ZERO, FILL_AT.size)))
	_foot.add_child(_fill)
	_foot.add_child(_bar_picture("bar_ends", BAR_AT))
	# (The old "status" picture said one thing all along; the step being loaded is written instead.)
	_step_label = Label.new()
	_step_label.position = Vector2(30, 2110)
	_step_label.size = Vector2(ART.x - 60, 60)
	_step_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_step_label.add_theme_font_size_override("font_size", 36)
	_step_label.add_theme_color_override("font_color", Color(0.93, 0.82, 0.6))
	_step_label.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.9))
	_step_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_step_label.uppercase = true  # (as the old picture's lettering)
	_foot.add_child(_step_label)
	_detail_label = Label.new()
	_detail_label.position = Vector2(30, 2150)
	_detail_label.size = Vector2(ART.x - 60, 34)
	_detail_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_detail_label.clip_text = true
	_detail_label.add_theme_font_size_override("font_size", 24)
	_detail_label.add_theme_color_override("font_color", Color(0.8, 0.78, 0.72, 0.85))
	_detail_label.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.9))
	_detail_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_foot.add_child(_detail_label)
	_rng.randomize()


## Starts afresh: an empty bar and another tip.
func begin() -> void:
	target = 0.0
	shown = 0.0
	var tips: Array = GameData.load_json(TIPS).get("tips", [])
	if not tips.is_empty():
		tip = "Tip: " + String(tips[_rng.randi_range(0, tips.size() - 1)])
	_tip_label.text = tip
	_step_label.text = "Starting…"
	LoadDetail.clear()
	LoadDetail.enabled = true
	_detail_label.text = ""
	_apply()


## What is being loaded now ("Routing the roads nearby…").
func set_step(text: String) -> void:
	_step_label.text = text


func set_done(share: float) -> void:
	target = maxf(target, clampf(share, 0.0, 1.0))


func _process(delta: float) -> void:
	LoadDetail.enabled = is_visible_in_tree()
	var d := LoadDetail.text()
	if d != "" and LoadDetail.quiet_seconds() >= 3.0:
		d += "  (%d s)" % int(LoadDetail.quiet_seconds())  # a long stay on one thing shows how long
	_detail_label.text = d
	step(delta)


func step(delta: float) -> void:
	shown = move_toward(shown, target, SPEED * delta)
	_apply()


func _apply() -> void:
	_fill.size.x = FILL_AT.size.x * shown
	var text := "%d%%" % roundi(shown * 100.0)
	if text != _digits.text:
		_digits.text = text
		_digits.queue_redraw()
	var view := size
	if view.x <= 0.0 or view.y <= 0.0:
		return
	var cover := maxf(view.x / ART.x, view.y / ART.y)
	_back.scale = Vector2(cover, cover)
	_back.position = Vector2((view.x - ART.x * cover) / 2.0, (view.y - ART.y * cover) * CUT_TOP)
	var k := view.x / ART.x
	_head.scale = Vector2(k, k)
	_foot.scale = Vector2(k, k)
	_foot.position = Vector2(0, view.y - ART.y * k)
	_shade_top.size = Vector2(view.x, 340.0 * k)
	_shade_bottom.size = Vector2(view.x, 300.0 * k)
	_shade_bottom.position = Vector2(0, view.y - _shade_bottom.size.y)


func _layer() -> Control:
	var c := Control.new()
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	c.size = ART
	add_child(c)
	return c


## Darkens the edge behind the words.
func _shade(at_top: bool) -> TextureRect:
	var g := Gradient.new()
	g.set_color(0, Color(0, 0, 0, 1.0 if at_top else 0.0))
	g.set_color(1, Color(0, 0, 0, 0.0 if at_top else 0.9))
	var tex := GradientTexture2D.new()
	tex.gradient = g
	tex.fill_to = Vector2(0, 1)
	var t := TextureRect.new()
	t.texture = tex
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(t)
	return t


func _bar_picture(file: String, at: Rect2) -> TextureRect:
	return _picture(file, at, TeleportScreen.DIR)


func _picture(file: String, at: Rect2, dir: String = DIR) -> TextureRect:
	var t := TextureRect.new()
	t.texture = load(dir + file + ".png") as Texture2D
	t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	t.mouse_filter = Control.MOUSE_FILTER_IGNORE
	t.position = at.position
	t.size = at.size
	return t
