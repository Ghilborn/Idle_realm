class_name Hud
extends CanvasLayer
## HUD: activity bar on top, and the bottom panel (bottom 40% of the screen) with the
## Priorities / Skills / Bag / Map / Home tabs. Priorities currently holds the four
## exploration direction sliders; the other tabs arrive in later milestones.

signal direction_priority_changed(dir: String, value: float)

const WORLD_VIEW_FRACTION := 0.6  # top 60% shows the world; must match Main's camera framing

const TABS := ["Priorities", "Skills", "Bag", "Map", "Home"]
const DIRECTIONS := [["n", "North"], ["e", "East"], ["s", "South"], ["w", "West"]]

var _activity_label: Label
var _info_label: Label
var _sliders: Dictionary = {}  # dir -> HSlider
var _value_labels: Dictionary = {}  # dir -> Label
var _summary: Label


func _ready() -> void:
	var root := Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(root)

	# --- Top bar -----------------------------------------------------------
	var top := PanelContainer.new()
	top.set_anchors_preset(Control.PRESET_TOP_WIDE)
	top.add_theme_stylebox_override("panel", _box(Color(0.08, 0.09, 0.12, 0.75)))
	root.add_child(top)

	var top_col := VBoxContainer.new()
	top.add_child(top_col)
	_activity_label = _label("Resting…", 34)
	top_col.add_child(_activity_label)
	_info_label = _label("", 20)
	_info_label.modulate = Color(1, 1, 1, 0.75)
	top_col.add_child(_info_label)

	# --- Bottom panel ------------------------------------------------------
	var bottom := PanelContainer.new()
	bottom.anchor_left = 0.0
	bottom.anchor_right = 1.0
	bottom.anchor_top = WORLD_VIEW_FRACTION
	bottom.anchor_bottom = 1.0
	bottom.add_theme_stylebox_override("panel", _box(Color(0.12, 0.11, 0.10, 0.98)))
	root.add_child(bottom)

	var col := VBoxContainer.new()
	col.add_theme_constant_override("separation", 14)
	bottom.add_child(col)

	var tabs := HBoxContainer.new()
	tabs.add_theme_constant_override("separation", 6)
	col.add_child(tabs)
	for tab_name: String in TABS:
		var b := Button.new()
		b.text = tab_name
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.custom_minimum_size = Vector2(0, 80)  # thumb-sized
		b.add_theme_font_size_override("font_size", 22)
		b.disabled = tab_name != "Priorities"
		b.toggle_mode = true
		b.button_pressed = tab_name == "Priorities"
		tabs.add_child(b)

	col.add_child(_build_priorities())


func _build_priorities() -> Control:
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 6)
	box.add_child(_label("Explore direction", 28))
	_summary = _label("", 20)
	_summary.modulate = Color(1, 1, 1, 0.7)
	_summary.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	box.add_child(_summary)

	var grabber := _circle_texture(40, Color("e0bb4f"))
	for pair in DIRECTIONS:
		var dir: String = pair[0]
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 16)
		var name_label := _label(pair[1], 26)
		name_label.custom_minimum_size = Vector2(110, 0)
		row.add_child(name_label)

		var slider := HSlider.new()
		slider.min_value = 0
		slider.max_value = 100
		slider.step = 5
		slider.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		slider.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		slider.custom_minimum_size = Vector2(0, 64)
		slider.add_theme_icon_override("grabber", grabber)
		slider.add_theme_icon_override("grabber_highlight", grabber)
		var track := StyleBoxFlat.new()
		track.bg_color = Color(0.3, 0.27, 0.22)
		track.content_margin_top = 6
		track.content_margin_bottom = 6
		track.set_corner_radius_all(6)
		var fill := track.duplicate() as StyleBoxFlat
		fill.bg_color = Color("a8822c")
		slider.add_theme_stylebox_override("slider", track)
		slider.add_theme_stylebox_override("grabber_area", fill)
		slider.add_theme_stylebox_override("grabber_area_highlight", fill)
		slider.value_changed.connect(_on_slider_changed.bind(dir))
		row.add_child(slider)

		var value := _label("0", 24)
		value.custom_minimum_size = Vector2(56, 0)
		value.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		row.add_child(value)

		_sliders[dir] = slider
		_value_labels[dir] = value
		box.add_child(row)
	_update_summary()
	return box


## Sets slider positions without emitting change signals (e.g. from saved settings).
func set_direction_priorities(values: Dictionary) -> void:
	for dir: String in _sliders:
		(_sliders[dir] as HSlider).set_value_no_signal(float(values.get(dir, 0.0)))
		(_value_labels[dir] as Label).text = str(int(values.get(dir, 0.0)))
	_update_summary()


func set_activity(text: String) -> void:
	_activity_label.text = text


func set_info(text: String) -> void:
	_info_label.text = text


func _on_slider_changed(value: float, dir: String) -> void:
	(_value_labels[dir] as Label).text = str(int(value))
	_update_summary()
	direction_priority_changed.emit(dir, value)


func _update_summary() -> void:
	var v := {}
	for dir: String in _sliders:
		v[dir] = (_sliders[dir] as HSlider).value
	var ns := float(v.get("n", 0)) - float(v.get("s", 0))
	var ew := float(v.get("e", 0)) - float(v.get("w", 0))
	var parts: Array[String] = []
	if absf(ns) >= 5:
		parts.append("north" if ns > 0 else "south")
	if absf(ew) >= 5:
		parts.append("east" if ew > 0 else "west")
	if parts.is_empty():
		_summary.text = "Your hero explores in random directions. Raise a slider to send them a particular way."
	else:
		_summary.text = "Your hero favours heading %s." % "-".join(parts)


func _label(text: String, size: int) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	return l


func _box(color: Color) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = color
	sb.content_margin_left = 24
	sb.content_margin_right = 24
	sb.content_margin_top = 16
	sb.content_margin_bottom = 16
	return sb


static func _circle_texture(diameter: int, color: Color) -> Texture2D:
	var img := Image.create(diameter, diameter, false, Image.FORMAT_RGBA8)
	var r := diameter / 2.0
	for y in diameter:
		for x in diameter:
			var d := Vector2(x + 0.5 - r, y + 0.5 - r).length()
			if d <= r - 0.5:
				img.set_pixel(x, y, color if d < r - 3.0 else color.darkened(0.45))
	return ImageTexture.create_from_image(img)
