class_name Hud
extends CanvasLayer
## HUD: activity bar on top (activity, "why" line, location), and the bottom panel
## (bottom 40% of the screen) with tabs:
##   Priorities - activity sliders (Explore, Gather + Mining/Lumberjacking split, Combat,
##                Build) and the four exploration direction sliders
##   Character  - the hero's name and personality traits
## Skills, Bag and Map arrive in later milestones.

signal priority_changed(key: String, value: float)
signal direction_priority_changed(dir: String, value: float)

const WORLD_VIEW_FRACTION := 0.6  # top 60% shows the world; must match Main's camera framing

const TABS := ["Priorities", "Character", "Skills", "Bag", "Map"]
const ACTIVITY_SLIDERS := [
	["explore", "Explore", ""],
	["gather", "Gather", ""],
	["mining", "  Mining", "Share of gathering"],
	["lumberjacking", "  Lumberjacking", "Share of gathering"],
	["combat", "Combat", "Coming in milestone 5"],
	["build", "Build", "Coming in milestone 10"],
]
const DIRECTIONS := [["n", "North"], ["e", "East"], ["s", "South"], ["w", "West"]]
const DISABLED_SLIDERS := ["combat", "build"]
const CATEGORY_NAMES := {
	"courage": "Courage", "wealth": "Wealth", "work": "Work", "travel": "Travel",
	"combat": "Combat", "craft": "Craft", "social": "Social", "body": "Body", "mind": "Mind",
}

var _activity_label: Label
var _task_bar: ProgressBar
var _why_label: Label
var _info_label: Label
var _pages: Dictionary = {}  # tab name -> Control
var _tab_buttons: Dictionary = {}
var _sliders: Dictionary = {}  # key ("explore", "dir_n"...) -> HSlider
var _value_labels: Dictionary = {}
var _dir_summary: Label
var _character_box: VBoxContainer
var _grabber: Texture2D


func _ready() -> void:
	_grabber = _circle_texture(40, Color("e0bb4f"))
	var root := Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(root)

	# --- Top bar -----------------------------------------------------------
	var top := PanelContainer.new()
	top.set_anchors_preset(Control.PRESET_TOP_WIDE)
	top.add_theme_stylebox_override("panel", _box(Color(0.08, 0.09, 0.12, 0.78)))
	root.add_child(top)
	var top_col := VBoxContainer.new()
	top_col.add_theme_constant_override("separation", 2)
	top.add_child(top_col)
	_activity_label = _label("Resting…", 32)
	top_col.add_child(_activity_label)
	# Progress Quest-style bar for the current task.
	_task_bar = ProgressBar.new()
	_task_bar.max_value = 1.0
	_task_bar.show_percentage = false
	_task_bar.custom_minimum_size = Vector2(0, 12)
	var bg := StyleBoxFlat.new()
	bg.bg_color = Color(1, 1, 1, 0.12)
	bg.set_corner_radius_all(4)
	var fg := bg.duplicate() as StyleBoxFlat
	fg.bg_color = Color("d9b44a")
	_task_bar.add_theme_stylebox_override("background", bg)
	_task_bar.add_theme_stylebox_override("fill", fg)
	top_col.add_child(_task_bar)
	_why_label = _label("", 18)
	_why_label.modulate = Color("e8d9a8")
	_why_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	top_col.add_child(_why_label)
	_info_label = _label("", 18)
	_info_label.modulate = Color(1, 1, 1, 0.7)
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
	col.add_theme_constant_override("separation", 12)
	bottom.add_child(col)

	var tabs := HBoxContainer.new()
	tabs.add_theme_constant_override("separation", 6)
	col.add_child(tabs)
	var group := ButtonGroup.new()
	for tab_name: String in TABS:
		var b := Button.new()
		b.text = tab_name
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		b.custom_minimum_size = Vector2(0, 76)  # thumb-sized
		b.add_theme_font_size_override("font_size", 20)
		b.toggle_mode = true
		b.button_group = group
		b.disabled = not (tab_name in ["Priorities", "Character"])
		b.pressed.connect(_show_tab.bind(tab_name))
		tabs.add_child(b)
		_tab_buttons[tab_name] = b

	var pages := Control.new()
	pages.size_flags_vertical = Control.SIZE_EXPAND_FILL
	col.add_child(pages)
	_pages["Priorities"] = _scroll(pages, _build_priorities())
	_character_box = VBoxContainer.new()
	_character_box.add_theme_constant_override("separation", 10)
	_pages["Character"] = _scroll(pages, _character_box)
	_show_tab("Priorities")
	(_tab_buttons["Priorities"] as Button).button_pressed = true


## Switches the bottom panel to a tab ("Priorities", "Character"...).
func open_tab(tab_name: String) -> void:
	if _tab_buttons.has(tab_name) and _pages.has(tab_name):
		(_tab_buttons[tab_name] as Button).button_pressed = true
		_show_tab(tab_name)


func _show_tab(tab_name: String) -> void:
	for n: String in _pages:
		(_pages[n] as Control).visible = n == tab_name


func _scroll(parent: Control, content: Control) -> ScrollContainer:
	var s := ScrollContainer.new()
	s.set_anchors_preset(Control.PRESET_FULL_RECT)
	s.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	content.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	s.add_child(content)
	parent.add_child(s)
	return s


func _build_priorities() -> Control:
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 4)
	box.add_child(_label("What should your hero do?", 26))
	for row in ACTIVITY_SLIDERS:
		box.add_child(_slider_row(row[0], row[1], row[2], 0.0, DISABLED_SLIDERS.has(row[0])))
	box.add_child(HSeparator.new())
	box.add_child(_label("Explore direction", 26))
	_dir_summary = _label("", 18)
	_dir_summary.modulate = Color(1, 1, 1, 0.7)
	_dir_summary.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	box.add_child(_dir_summary)
	for pair in DIRECTIONS:
		box.add_child(_slider_row("dir_" + String(pair[0]), pair[1], "", 0.0, false))
	_update_dir_summary()
	return box


func _slider_row(key: String, title: String, hint: String, value: float, disabled: bool) -> Control:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)
	var name_col := VBoxContainer.new()
	name_col.custom_minimum_size = Vector2(190, 0)
	name_col.add_theme_constant_override("separation", -4)
	name_col.add_child(_label(title, 22))
	if hint != "":
		var h := _label(hint, 14)
		h.modulate = Color(1, 1, 1, 0.55)
		name_col.add_child(h)
	row.add_child(name_col)

	var slider := HSlider.new()
	slider.min_value = 0
	slider.max_value = 100
	slider.step = 5
	slider.value = value
	slider.editable = not disabled
	slider.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	slider.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	slider.custom_minimum_size = Vector2(0, 58)
	slider.add_theme_icon_override("grabber", _grabber)
	slider.add_theme_icon_override("grabber_highlight", _grabber)
	slider.add_theme_icon_override("grabber_disabled", _circle_texture(40, Color("6b6250")))
	var track := StyleBoxFlat.new()
	track.bg_color = Color(0.3, 0.27, 0.22)
	track.content_margin_top = 6
	track.content_margin_bottom = 6
	track.set_corner_radius_all(6)
	var fill := track.duplicate() as StyleBoxFlat
	fill.bg_color = Color("a8822c") if not disabled else Color("5a5040")
	slider.add_theme_stylebox_override("slider", track)
	slider.add_theme_stylebox_override("grabber_area", fill)
	slider.add_theme_stylebox_override("grabber_area_highlight", fill)
	slider.value_changed.connect(_on_slider_changed.bind(key))
	row.add_child(slider)
	if disabled:
		row.modulate = Color(1, 1, 1, 0.45)

	var v := _label(str(int(value)), 22)
	v.custom_minimum_size = Vector2(52, 0)
	v.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	row.add_child(v)
	_sliders[key] = slider
	_value_labels[key] = v
	return row


## Sets slider positions without emitting change signals.
func set_priorities(values: Dictionary, directions: Dictionary) -> void:
	for k: String in values:
		_set_slider(k, float(values[k]))
	for d: String in directions:
		_set_slider("dir_" + d, float(directions[d]))
	_update_dir_summary()


func _set_slider(key: String, value: float) -> void:
	if _sliders.has(key):
		(_sliders[key] as HSlider).set_value_no_signal(value)
		(_value_labels[key] as Label).text = str(int(value))


## Fills the Character tab.
func show_character(hero_name: String, traits: Array[Dictionary]) -> void:
	for c in _character_box.get_children():
		c.queue_free()
	_character_box.add_child(_label(hero_name, 30))
	var sub := _label("Personality traits", 18)
	sub.modulate = Color(1, 1, 1, 0.6)
	_character_box.add_child(sub)
	for t in traits:
		var card := PanelContainer.new()
		var sb := _box(Color(0.18, 0.16, 0.13))
		sb.content_margin_top = 10
		sb.content_margin_bottom = 10
		sb.set_corner_radius_all(8)
		card.add_theme_stylebox_override("panel", sb)
		var v := VBoxContainer.new()
		v.add_theme_constant_override("separation", 2)
		card.add_child(v)
		var head := HBoxContainer.new()
		var name_l := _label(String(t["name"]), 24)
		name_l.modulate = Color("f0d68a") if t["rarity"] == "rare" else (Color("a9d0ff") if t["rarity"] == "uncommon" else Color.WHITE)
		head.add_child(name_l)
		var tag := _label("  %s · %s · %s" % [String(t["intensity"]).capitalize(), CATEGORY_NAMES.get(t["category"], t["category"]), String(t["rarity"]).capitalize()], 16)
		tag.modulate = Color(1, 1, 1, 0.55)
		tag.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		head.add_child(tag)
		v.add_child(head)
		var text := _label(String(t["text"]), 18)
		text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		v.add_child(text)
		if not t["active"]:
			var later := _label("Takes effect in a later update.", 15)
			later.modulate = Color(1, 1, 1, 0.45)
			v.add_child(later)
			card.modulate = Color(1, 1, 1, 0.7)
		_character_box.add_child(card)


func set_activity(text: String) -> void:
	_activity_label.text = text


## Fills the task bar (0..1). The bar eases toward the value so it never jumps backward abruptly.
func set_task_progress(value: float) -> void:
	_task_bar.value = value if value >= _task_bar.value or value < 0.02 else lerpf(_task_bar.value, value, 0.2)


func set_why(text: String) -> void:
	_why_label.text = text


func set_info(text: String) -> void:
	_info_label.text = text


func _on_slider_changed(value: float, key: String) -> void:
	(_value_labels[key] as Label).text = str(int(value))
	if key.begins_with("dir_"):
		_update_dir_summary()
		direction_priority_changed.emit(key.substr(4), value)
	else:
		priority_changed.emit(key, value)


func _update_dir_summary() -> void:
	if _dir_summary == null:
		return
	var ns := _val("dir_n") - _val("dir_s")
	var ew := _val("dir_e") - _val("dir_w")
	var parts: Array[String] = []
	if absf(ns) >= 5:
		parts.append("north" if ns > 0 else "south")
	if absf(ew) >= 5:
		parts.append("east" if ew > 0 else "west")
	if parts.is_empty():
		_dir_summary.text = "Your hero explores in random directions. Raise a slider to send them a particular way."
	else:
		_dir_summary.text = "Your hero favours heading %s." % "-".join(parts)


func _val(key: String) -> float:
	return (_sliders[key] as HSlider).value if _sliders.has(key) else 0.0


func _label(text: String, size: int) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	return l


func _box(color: Color) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = color
	sb.content_margin_left = 20
	sb.content_margin_right = 20
	sb.content_margin_top = 12
	sb.content_margin_bottom = 12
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
