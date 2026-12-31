class_name Hud
extends CanvasLayer
## HUD: activity bar on top (activity, "why" line, location), and the bottom panel
## (bottom 40% of the screen) with tabs:
##   Priorities - activity sliders (Explore, Gather + Mining/Lumberjacking split, Combat,
##                Build) and the four exploration direction sliders
##   Character  - the hero's name and personality traits
##   Skills, Bag, Home (house, storage, next deed), Log. Map arrives later.

signal priority_changed(key: String, value: float)
signal interest_changed(key: String, on: bool)
signal orders_changed(orders: Dictionary)
signal direction_priority_changed(dir: String, value: float)
signal zoom_step(direction: int)
signal return_to_boss_pressed
signal boss_return_declined
signal equip_requested(id: String)
signal unequip_requested(slot: String)
signal withdraw_requested(id: String)
signal sell_toggled(id: String)
signal exit_to_menu_pressed
signal dev_mode_toggled(on: bool)
signal tabs_toggled(open: bool)

const WORLD_VIEW_FRACTION := 0.6  # top 60% shows the world when the tabs drawer is open; 1.0 when collapsed

const TABS := ["Orders", "Hero", "Skills", "Bag", "Home", "Quests", "Map", "Log", "Spells", "Milestones", "Menu"]
const TAB_ALIASES := {"Priorities": "Orders", "Tasks": "Hero", "Character": "Hero"}
const ACTIVITY_SLIDERS := [
	["explore", "Explore", "See the world and find new places"],
	["gather", "Gather", "Collect resources out in the wilds"],
	["mining", "  Mining", "A kind of gathering"],
	["lumberjacking", "  Lumberjacking", "A kind of gathering"],
	["fishing", "  Fishing", "A kind of gathering"],
	["foraging", "  Foraging", "A kind of gathering: berries, mushrooms and herbs for the cook"],
	["farming", "  Farming", "A kind of gathering: crops and fruit trees on the hero's own land"],
	["combat", "Combat", "Hunt monsters it can beat"],
	["craft", "Craft", "Make things in town workshops"],
	["smithing", "  Blacksmithing", "A kind of crafting: weapons and armor"],
	["woodworking", "  Woodworking", "A kind of crafting: staves and bows"],
	["tailoring", "  Tailoring", "A kind of crafting: cloth and leather"],
	["scribing", "  Scribing", "A kind of crafting: spell scrolls"],
	["cooking", "Cooking", "Cook meals at a hearth for stronger max health, stamina or mana"],
]
const SLIDER_LABEL_WIDTH := 250.0
const LIFE_CHECKS := [
	["social", "Socialise", "Seek out company and make friends"],
	["train", "Train", "Practise at the guilds between fights"],
	["home", "Home life", "Go home to rest, potter and decorate"],
]
const DIRECTIONS := [["n", "North"], ["e", "East"], ["s", "South"], ["w", "West"]]
const DISABLED_SLIDERS: Array[String] = []
const CATEGORY_NAMES := {
	"courage": "Courage", "wealth": "Wealth", "work": "Work", "travel": "Travel",
	"combat": "Combat", "craft": "Craft", "social": "Social", "body": "Body", "mind": "Mind",
}

var _activity_label: Label
var _task_bar: ProgressBar
var _hp_bar: ProgressBar
var _hp_label: Label
var _meal_label: Label  # the meal being digested (status gump), empty without one
var _messages: VBoxContainer
var _why_label: Label
var _task_why: Label  # one line of "why", under the activity in the play-area strip
var _info_label: Label
var dev_joystick: DevJoystick
var _dev_toggle: CheckButton
var _locator: Label  # (top-left of the world view: seed, cell, height, biome, zoom: what a screenshot needs to be rendered again)
var tabs_open := false
var _bottom_panel: PanelContainer
var _tabs_toggle_btn: Button
var _world_bottom_nodes: Array[Control] = []
var _pages: Dictionary = {}  # tab name -> Control
var _tab_buttons: Dictionary = {}
var _sliders: Dictionary = {}  # key ("explore", "dir_n"...) -> HSlider
var _checks: Dictionary = {}  # activity key -> CheckBox
var _keen_labels: Dictionary = {}  # activity key -> Label ("keen", "not in the mood")
var _life_box: VBoxContainer
var _value_labels: Dictionary = {}
var _dir_summary: Label
var _character_box: VBoxContainer
var _skills_box: VBoxContainer
var _bag_box: VBoxContainer
var _home_box: VBoxContainer
var map_view: MapView
var minimap: MapView
var _status_box: VBoxContainer
var _hp_name: Label
var _quests_box: VBoxContainer
var _milestones_box: VBoxContainer
var _milestone_pick := ""  # the fish whose detail the Milestones tab shows
var _zoom_in_btn: Button
var _zoom_out_btn: Button
var _now_box: VBoxContainer
var _stam_bar: ProgressBar
var _mana_bar: ProgressBar
var _stam_label: Label
var _mana_label: Label
var _status_label: Label
var _log_box: VBoxContainer
var _act_box: VBoxContainer
var _log_lines: VBoxContainer
var _grabber: Texture2D


func _ready() -> void:
	_grabber = _circle_texture(40, Color("e0bb4f"))
	layer = 5  # above the night lights (Lighting is layer 1)
	var root := Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(root)
	_root = root
	_fit_safe_area()
	get_viewport().size_changed.connect(_fit_safe_area)

	HoldDrag.area_fraction = world_view_fraction()  # moved gumps stay in the world view, never under the tabs
	# --- What the hero is doing: a small stone-framed strip beside the status bars ---
	var task_gump := PanelContainer.new()
	task_gump.add_theme_stylebox_override("panel", _stone_box(4))
	task_gump.anchor_left = 0.2
	task_gump.anchor_right = 0.74  # up to the round minimap
	task_gump.anchor_top = 1.0
	task_gump.anchor_bottom = 1.0
	task_gump.offset_left = 8
	task_gump.offset_right = -6
	task_gump.offset_top = -86
	task_gump.offset_bottom = -8
	task_gump.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var task_rows := VBoxContainer.new()
	task_rows.add_theme_constant_override("separation", 3)
	task_rows.alignment = BoxContainer.ALIGNMENT_CENTER
	task_gump.add_child(task_rows)
	_activity_label = _label("Getting ready…", 17)
	_activity_label.clip_text = true
	_activity_label.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	task_rows.add_child(_activity_label)
	_task_bar = ProgressBar.new()
	_task_bar.max_value = 1.0
	_task_bar.show_percentage = false
	_task_bar.custom_minimum_size = Vector2(0, 9)
	var bg := StyleBoxFlat.new()
	bg.bg_color = STONE_DARK
	bg.set_corner_radius_all(4)
	var fg := bg.duplicate() as StyleBoxFlat
	fg.bg_color = Color("d9b44a")
	_task_bar.add_theme_stylebox_override("background", bg)
	_task_bar.add_theme_stylebox_override("fill", fg)
	task_rows.add_child(_task_bar)
	_task_why = _label("", 13)
	_task_why.modulate = Color("e8d9a8")
	_task_why.clip_text = true
	_task_why.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	task_rows.add_child(_task_why)
	root.add_child(task_gump)
	_world_bottom_nodes.append(task_gump)
	HoldDrag.attach(task_gump, "task")

	# --- In the Hero tab: the fuller story (why, where, what's carried) ---
	_now_box = VBoxContainer.new()
	_now_box.add_theme_constant_override("separation", 2)
	_why_label = _label("", 18)
	_why_label.modulate = Color("e8d9a8")
	_why_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_now_box.add_child(_why_label)
	_info_label = _label("", 18)
	_info_label.modulate = Color(1, 1, 1, 0.7)
	_now_box.add_child(_info_label)
	_status_label = _label("", 15)
	_status_label.modulate = Color(1, 1, 1, 0.75)
	_now_box.add_child(_status_label)

	# --- Status gump: just Hits, Stamina and Mana, small, bottom-left of the world view ---
	var gump := _build_status_gump()
	gump.anchor_left = 0.0
	gump.anchor_right = 0.2
	gump.anchor_top = 1.0
	gump.anchor_bottom = 1.0
	gump.offset_left = 8
	gump.offset_right = 0
	gump.offset_top = -86
	gump.offset_bottom = -8
	gump.mouse_filter = Control.MOUSE_FILTER_IGNORE  # (HoldDrag listens for holds itself)
	root.add_child(gump)
	_world_bottom_nodes.append(gump)

	# --- Locator: a small line at the top-left of the world view, so a screenshot says where it was taken ---
	_locator = Label.new()
	_locator.name = "Locator"
	_locator.offset_left = 4
	_locator.offset_top = 4
	_locator.add_theme_font_size_override("font_size", 13)
	_locator.add_theme_color_override("font_color", Color(1, 1, 1, 0.95))
	var loc_bg := StyleBoxFlat.new()  # always on black, so it reads over any ground
	loc_bg.bg_color = Color(0, 0, 0, 1)
	loc_bg.content_margin_left = 6
	loc_bg.content_margin_right = 6
	loc_bg.content_margin_top = 2
	loc_bg.content_margin_bottom = 2
	_locator.add_theme_stylebox_override("normal", loc_bg)
	_locator.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(_locator)

	# --- Zoom buttons: top-right of the world view; hold and drag to move them ---
	var zoom_box := VBoxContainer.new()
	zoom_box.anchor_left = 1.0
	zoom_box.anchor_right = 1.0
	zoom_box.offset_left = -76
	zoom_box.offset_right = -12
	zoom_box.offset_top = 14
	zoom_box.offset_bottom = 150
	zoom_box.add_theme_constant_override("separation", 8)
	zoom_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_zoom_in_btn = _zoom_button("+", 1)
	_zoom_out_btn = _zoom_button("−", -1)
	zoom_box.add_child(_zoom_in_btn)
	zoom_box.add_child(_zoom_out_btn)
	root.add_child(zoom_box)
	HoldDrag.attach(zoom_box, "zoom_buttons")

	# --- Minimap: a round window, lower-right of the world view (tap it for the Map tab) ---
	var mini_holder := Control.new()
	mini_holder.anchor_left = 1.0
	mini_holder.anchor_right = 1.0
	mini_holder.anchor_top = 1.0
	mini_holder.anchor_bottom = 1.0
	mini_holder.offset_left = -176
	mini_holder.offset_right = -12
	mini_holder.offset_top = -176
	mini_holder.offset_bottom = -12
	mini_holder.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var disc := RoundFrame.new()
	disc.set_anchors_preset(Control.PRESET_FULL_RECT)
	minimap = MapView.new()
	minimap.mini = true
	minimap.set_anchors_preset(Control.PRESET_FULL_RECT)
	minimap.tapped.connect(func() -> void: open_tab("Map"))
	disc.add_child(minimap)
	mini_holder.add_child(disc)
	var ring := RoundRing.new()
	ring.set_anchors_preset(Control.PRESET_FULL_RECT)
	mini_holder.add_child(ring)
	root.add_child(mini_holder)
	_world_bottom_nodes.append(mini_holder)
	# Both can be moved: hold, then drag; the place is remembered.
	HoldDrag.attach(mini_holder, "minimap")
	HoldDrag.attach(gump, "status")

	# --- System messages (lower-left of the world view) ---------------------
	_messages = VBoxContainer.new()
	_messages.anchor_left = 0.0
	_messages.anchor_right = 1.0  # the full width of the play area
	_messages.anchor_top = 1.0
	_messages.anchor_bottom = 1.0
	_messages.offset_left = 12
	_messages.offset_right = -12
	_messages.offset_bottom = -146  # above the status, task and tabs toggle strips
	_messages.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_messages.alignment = BoxContainer.ALIGNMENT_END
	_messages.add_theme_constant_override("separation", 2)
	_messages.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(_messages)
	_world_bottom_nodes.append(_messages)

	# --- Onscreen joystick (lower-left above status bars, shown in Developer Mode) ---
	dev_joystick = DevJoystick.new()
	dev_joystick.name = "DevJoystick"
	dev_joystick.anchor_left = 0.0
	dev_joystick.anchor_right = 0.0
	dev_joystick.anchor_top = 1.0
	dev_joystick.anchor_bottom = 1.0
	dev_joystick.offset_left = 18
	dev_joystick.offset_right = 18 + DevJoystick.SIDE
	dev_joystick.offset_top = -98 - DevJoystick.SIDE
	dev_joystick.offset_bottom = -98
	dev_joystick.visible = bool(Settings.get_value("dev_mode"))
	root.add_child(dev_joystick)
	_world_bottom_nodes.append(dev_joystick)

	# --- Tabs drawer toggle button (centered pull-handle above the task strip) ---
	_tabs_toggle_btn = Button.new()
	_tabs_toggle_btn.name = "TabsToggleButton"
	_tabs_toggle_btn.text = "▲ Tabs"
	_tabs_toggle_btn.anchor_left = 0.5
	_tabs_toggle_btn.anchor_right = 0.5
	_tabs_toggle_btn.anchor_top = 1.0
	_tabs_toggle_btn.anchor_bottom = 1.0
	_tabs_toggle_btn.offset_left = -78
	_tabs_toggle_btn.offset_right = 78
	_tabs_toggle_btn.offset_top = -136
	_tabs_toggle_btn.offset_bottom = -92
	_tabs_toggle_btn.add_theme_font_size_override("font_size", 18)
	_tabs_toggle_btn.add_theme_stylebox_override("normal", _stone_box(4))
	var hover_box := _stone_box(4)
	hover_box.bg_color = Color(0.20, 0.18, 0.16, 0.96)
	_tabs_toggle_btn.add_theme_stylebox_override("hover", hover_box)
	_tabs_toggle_btn.add_theme_stylebox_override("pressed", hover_box)
	_tabs_toggle_btn.pressed.connect(func() -> void: set_tabs_open(not tabs_open))
	root.add_child(_tabs_toggle_btn)
	_world_bottom_nodes.append(_tabs_toggle_btn)

	# --- Bottom panel (hidden by default for full-screen play; opened via TabsToggleButton) ---
	var bottom := PanelContainer.new()
	bottom.name = "BottomPanel"
	bottom.anchor_left = 0.0
	bottom.anchor_right = 1.0
	bottom.anchor_top = WORLD_VIEW_FRACTION
	bottom.anchor_bottom = 1.0
	bottom.add_theme_stylebox_override("panel", _box(Color(0.12, 0.11, 0.10, 0.98)))
	bottom.visible = false
	root.add_child(bottom)
	_bottom_panel = bottom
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
		b.add_theme_font_size_override("font_size", 16 if TABS.size() <= 10 else 13)
		b.clip_text = true
		b.toggle_mode = true
		b.button_group = group
		b.disabled = false
		b.pressed.connect(_show_tab.bind(tab_name))
		tabs.add_child(b)
		_tab_buttons[tab_name] = b

	var pages := Control.new()
	pages.size_flags_vertical = Control.SIZE_EXPAND_FILL
	col.add_child(pages)
	_pages["Orders"] = _scroll(pages, _build_orders_page())
	_character_box = VBoxContainer.new()
	_character_box.add_theme_constant_override("separation", 10)
	var char_page := _vbox()
	# What the hero is doing and why, their mood and needs: at the top of the Hero tab.
	char_page.add_child(_now_box)
	char_page.add_child(HSeparator.new())
	_life_box = VBoxContainer.new()
	_life_box.add_theme_constant_override("separation", 3)
	char_page.add_child(_life_box)
	char_page.add_child(HSeparator.new())
	_status_box = _vbox()
	char_page.add_child(_status_box)
	char_page.add_child(_character_box)
	var see := CheckButton.new()
	see.text = "Circle of transparency (see the hero through trees and buildings)"
	see.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	see.custom_minimum_size = Vector2(0, 64)
	see.add_theme_font_size_override("font_size", 18)
	see.button_pressed = bool(Settings.get_value("see_through"))
	see.toggled.connect(func(on: bool) -> void: Settings.set_value("see_through", on))
	_pages["Hero"] = _scroll(pages, char_page)
	# The Menu tab: back to the title screen (to switch characters), and settings.
	var menu_page := _vbox()
	menu_page.add_child(_label("Menu", 28))
	var to_menu := Button.new()
	to_menu.text = "Save and return to the main menu"
	to_menu.custom_minimum_size = Vector2(0, 84)
	to_menu.add_theme_font_size_override("font_size", 22)
	to_menu.pressed.connect(func() -> void: exit_to_menu_pressed.emit())
	menu_page.add_child(to_menu)
	var menu_note := _label("Your hero is saved and carries on while you are away. Pick another character, or start a new one, from the main menu.", 16)
	menu_note.modulate = Color(1, 1, 1, 0.6)
	menu_note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	menu_page.add_child(menu_note)
	menu_page.add_child(HSeparator.new())
	menu_page.add_child(_label("Settings", 24))
	var q_tier := Settings.quality_tier()
	var q_prof := Settings.quality_profile(q_tier)
	var q_label := _label("3D Character Quality: %s (%dpx)" % [String(q_prof["name"]), int(q_prof["res"])], 18)
	menu_page.add_child(q_label)
	var q_slider := HSlider.new()
	q_slider.name = "GraphicsQualitySlider"
	q_slider.min_value = 0
	q_slider.max_value = Settings.QUALITY_TIERS.size() - 1
	q_slider.step = 1
	q_slider.tick_count = Settings.QUALITY_TIERS.size()
	q_slider.ticks_on_borders = true
	q_slider.custom_minimum_size = Vector2(0, 48)
	q_slider.value = q_tier
	q_slider.value_changed.connect(func(v: float) -> void:
		var t := int(round(v))
		Settings.set_value("graphics_quality", t)
		var p := Settings.quality_profile(t)
		q_label.text = "3D Character Quality: %s (%dpx)" % [String(p["name"]), int(p["res"])]
		get_tree().call_group("quality_3d_actors", "apply_quality_tier", t))
	menu_page.add_child(q_slider)
	_world_3d_settings(menu_page)
	if WatchMode.wanted() > 0.0:
		menu_page.add_child(WatchMode.setting())
	menu_page.add_child(see)
	_dev_toggle = CheckButton.new()
	_dev_toggle.name = "DevModeToggle"
	_dev_toggle.text = "Developer mode (friendly enemies, pause auto, joystick)"
	_dev_toggle.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_dev_toggle.custom_minimum_size = Vector2(0, 64)
	_dev_toggle.add_theme_font_size_override("font_size", 18)
	_dev_toggle.button_pressed = bool(Settings.get_value("dev_mode"))
	_dev_toggle.toggled.connect(func(on: bool) -> void:
		Settings.set_value("dev_mode", on)
		if dev_joystick != null:
			dev_joystick.visible = on
		dev_mode_toggled.emit(on))
	menu_page.add_child(_dev_toggle)
	var reset_hud := Button.new()
	reset_hud.text = "Reset HUD layout (status bars, task strip, minimap, zoom)"
	reset_hud.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	reset_hud.custom_minimum_size = Vector2(0, 64)
	reset_hud.add_theme_font_size_override("font_size", 18)
	reset_hud.pressed.connect(func() -> void: HoldDrag.reset_all())
	menu_page.add_child(reset_hud)
	var drag_note := _label("Hold and drag the status bars, task strip, minimap or zoom buttons to move them.", 15)
	drag_note.modulate = Color(1, 1, 1, 0.55)
	drag_note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	menu_page.add_child(drag_note)
	var ver := _label("Idle Realm %s" % String(ProjectSettings.get_setting("application/config/version", "")), 14)
	ver.modulate = Color(1, 1, 1, 0.4)
	menu_page.add_child(ver)
	_pages["Menu"] = _scroll(pages, menu_page)
	_skills_box = _vbox()
	_pages["Skills"] = _scroll(pages, _skills_box)
	_bag_box = _vbox()
	_pages["Bag"] = _scroll(pages, _bag_box)
	_home_box = _vbox()
	_pages["Home"] = _scroll(pages, _home_box)
	_spells_box = _vbox()
	_pages["Spells"] = _scroll(pages, _spells_box)
	_quests_box = _vbox()
	_pages["Quests"] = _scroll(pages, _quests_box)
	_milestones_box = _vbox()
	_pages["Milestones"] = _scroll(pages, _milestones_box)
	map_view = MapView.new()
	map_view.set_anchors_preset(Control.PRESET_FULL_RECT)
	pages.add_child(map_view)
	_pages["Map"] = map_view
	_log_box = _vbox()
	_act_box = _vbox()
	_log_lines = _vbox()
	_log_lines.add_theme_constant_override("separation", 4)
	_log_box.add_child(_act_box)
	_log_box.add_child(HSeparator.new())
	_log_box.add_child(_log_lines)
	_pages["Log"] = _scroll(pages, _log_box)
	_show_tab("Hero")
	(_tab_buttons["Hero"] as Button).button_pressed = true


## Current fraction of the screen height occupied by the world view (1.0 full screen, 0.6 when tabs are open).
func world_view_fraction() -> float:
	return WORLD_VIEW_FRACTION if tabs_open else 1.0


## Shows or hides the bottom tabs drawer, expanding/shrinking the play area smoothly.
func set_tabs_open(open: bool) -> void:
	if tabs_open == open and (_bottom_panel == null or _bottom_panel.visible == open):
		return
	tabs_open = open
	var frac := world_view_fraction()
	HoldDrag.area_fraction = frac
	if _bottom_panel != null:
		_bottom_panel.visible = open
	if _tabs_toggle_btn != null:
		_tabs_toggle_btn.text = "▼ Close" if open else "▲ Tabs"
	for n: Control in _world_bottom_nodes:
		if is_instance_valid(n):
			n.anchor_top = frac
			n.anchor_bottom = frac
	if open:
		while refresh_step():
			pass
	tabs_toggled.emit(open)


## Switches the bottom panel to a tab ("Priorities", "Character"...) and opens the drawer.
func open_tab(tab_name: String) -> void:
	tab_name = String(TAB_ALIASES.get(tab_name, tab_name))
	if _tab_buttons.has(tab_name) and _pages.has(tab_name):
		(_tab_buttons[tab_name] as Button).button_pressed = true
		set_tabs_open(true)
		_show_tab(tab_name)


func _show_tab(tab_name: String) -> void:
	for n: String in _pages:
		(_pages[n] as Control).visible = n == tab_name
	while refresh_step():  # (what went stale while the tab was hidden)
		pass


# --- keeping the tabs current ---
# Building a tab's contents is slow (tens of milliseconds), so only what can be seen is built; the
# rest is marked stale and built when its tab is opened.

var _shown_hero: Hero
var _stale: Dictionary = {}  # name of a part of the tabs -> true


## Everything in the tabs may have changed: what is on screen is rebuilt, a part per refresh_step()
## (all of it now when `at_once`), the rest when its tab is opened.
func refresh_tabs(hero: Hero, at_once: bool = false) -> void:
	_shown_hero = hero
	refresh_orders(hero)
	_quest_badge(hero)
	for part: String in _parts():
		_stale[part] = true
	while at_once and refresh_step():
		pass


## Rebuilds one stale part that is on screen; false when there is none.
func refresh_step() -> bool:
	if _stale.is_empty() or _shown_hero == null:
		return false
	var parts := _parts()
	for part: String in parts:
		if _stale.has(part) and (parts[part][0] as Control).is_visible_in_tree():
			_stale.erase(part)
			(parts[part][1] as Callable).call(_shown_hero)
			return true
	return false


func is_stale(part: String) -> bool:
	return _stale.has(part)


func _parts() -> Dictionary:
	return {
		"life": [_life_box, show_life],
		"status": [_status_box, show_status],
		"skills": [_skills_box, func(h: Hero) -> void: show_skills(h.skills)],
		"bag": [_bag_box, show_bag],
		"home": [_home_box, show_home],
		"quests": [_quests_box, show_quests],
		"milestones": [_milestones_box, show_milestones],
		"spells": [_spells_box, show_spells],
		"story": [_act_box, func(h: Hero) -> void: show_story(h.story, h.stats)],
	}


func _scroll(parent: Control, content: Control) -> ScrollContainer:
	var s := ScrollContainer.new()
	s.set_anchors_preset(Control.PRESET_FULL_RECT)
	s.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_style_scroll_bar(s.get_v_scroll_bar())
	# Room on the right so the wide scroll bar never covers sliders and buttons.
	var pad := MarginContainer.new()
	pad.add_theme_constant_override("margin_right", 20)
	pad.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	content.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	pad.add_child(content)
	s.add_child(pad)
	parent.add_child(s)
	return s


func _build_orders_page() -> Control:
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 4)
	box.add_child(_label("Orders", 26))
	_orders_box = VBoxContainer.new()
	_orders_box.add_theme_constant_override("separation", 6)
	box.add_child(_orders_box)
	return box


## One activity: a big checkbox, its name and a line about it. Shares (Mining, Scribing...)
## are indented under their parent.
func _check_row(key: String, title: String, hint: String) -> Control:
	var sub := title.begins_with("  ")
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)
	if sub:
		var pad := Control.new()
		pad.custom_minimum_size = Vector2(34, 0)
		row.add_child(pad)
	var cb := CheckBox.new()
	cb.custom_minimum_size = Vector2(52, 52)
	cb.add_theme_icon_override("checked", _box_texture(true))
	cb.add_theme_icon_override("unchecked", _box_texture(false))
	cb.focus_mode = Control.FOCUS_NONE
	cb.toggled.connect(func(on: bool) -> void: _on_check_toggled(key, on))
	row.add_child(cb)
	var name_col := VBoxContainer.new()
	name_col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	name_col.add_theme_constant_override("separation", -4)
	name_col.add_child(_label(title.strip_edges(), 22 if not sub else 20))
	if hint != "":
		var h := _label(hint, 14)
		h.modulate = Color(1, 1, 1, 0.55)
		h.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		name_col.add_child(h)
	row.add_child(name_col)
	# How keen the hero is on it right now (filled in by show_life).
	var keen := _label("", 16)
	keen.custom_minimum_size = Vector2(120, 0)
	keen.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	keen.modulate = Color("f0d68a")
	row.add_child(keen)
	_checks[key] = cb
	_keen_labels[key] = keen
	return row


func _on_check_toggled(key: String, on: bool) -> void:
	interest_changed.emit(key, on)


## Sets the checkboxes without emitting change signals.
## Sets the locator line (see _locator).
func set_locator(text: String) -> void:
	if _locator != null and _locator.text != text:
		_locator.text = text


func set_interests(interests: Dictionary) -> void:
	for k: String in interests:
		if _checks.has(k):
			(_checks[k] as CheckBox).set_pressed_no_signal(bool(interests[k]))


## A square checkbox drawn large enough for a thumb.
static func _box_texture(on: bool) -> Texture2D:
	var n := 44
	var img := Image.create(n, n, false, Image.FORMAT_RGBA8)
	var edge := Color("d9b44a")
	var fill := Color("a8822c") if on else Color(0.16, 0.14, 0.11)
	for y in n:
		for x in n:
			var border := x < 3 or y < 3 or x >= n - 3 or y >= n - 3
			img.set_pixel(x, y, edge if border else fill)
	if on:  # a tick
		for i in 26:
			var t := float(i) / 25.0
			var p := Vector2(9, 23).lerp(Vector2(18, 33), t)
			var q := Vector2(18, 33).lerp(Vector2(35, 11), t)
			for pt: Vector2 in [p, q]:
				for dy in range(-2, 3):
					for dx in range(-2, 3):
						img.set_pixel(clampi(int(pt.x) + dx, 0, n - 1), clampi(int(pt.y) + dy, 0, n - 1), Color.WHITE)
	return ImageTexture.create_from_image(img)


## The hero's inner life, near the top of the Hero tab: mood and what is behind it, needs,
## wishes, the lifelong dream and friends; and beside each ticked activity, how keen they are.
func show_life(hero: Hero) -> void:
	if _life_box == null:
		return
	var life := hero.life
	for c in _life_box.get_children():
		c.queue_free()
	var ph: Dictionary = life.phase()
	var head := _label("%s is feeling %s" % [hero.hero_name, life.mood_word().to_lower()], 24)
	head.modulate = Color("9fe08a") if life.mood() >= 0.6 else (Color("f0d68a") if life.mood() >= 0.4 else Color("ff9a8a"))
	_life_box.add_child(head)
	var mind := life.mind_lines()
	var sub := _label("%s  ·  %s" % [String(ph["name"]), (", ".join(mind.slice(0, 2)) if not mind.is_empty() else "Nothing much on their mind")], 16)
	sub.modulate = Color(1, 1, 1, 0.7)
	sub.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_life_box.add_child(sub)
	# Needs, as small labelled bars in two columns.
	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", 18)
	grid.add_theme_constant_override("v_separation", 2)
	var nd: Dictionary = Life.data()["needs"]
	var shown := [["Energy", 1.0 - hero.fatigue, Color("56b24f")]]
	for k: String in Life.NEED_KEYS:
		shown.append([String(nd[k]["name"]), float(life.needs[k]), Color("5aa0d8")])
	for s: Array in shown:
		var m := _meter(String(s[0]), s[2] if float(s[1]) >= 0.3 else Color("d86a5a"))
		(m[2] as ProgressBar).value = float(s[1])
		grid.add_child(m[0])
	_life_box.add_child(grid)
	# The dream.
	var a := life.aspiration_def()
	if not a.is_empty():
		var dream := _label("Dream: %s  (%d%%)" % [a["name"], roundi(life.aspiration_progress() * 100.0)], 19)
		dream.modulate = Color("d8b8ff")
		_life_box.add_child(dream)
		var dt := _label(String(a["text"]), 15)
		dt.modulate = Color(1, 1, 1, 0.55)
		_life_box.add_child(dt)
	# Wishes.
	if not life.wants.is_empty():
		_life_box.add_child(_label("Wishes", 19))
		for w: Dictionary in life.wants:
			var pr := life.want_progress(w)
			var line := _label("•  %s%s" % [w["text"], "  (%d%%)" % roundi(pr * 100.0) if pr > 0.0 else ""], 17)
			line.modulate = Color(1, 1, 1, 0.85)
			line.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			_life_box.add_child(line)
	# Friends.
	var pals: Array[String] = []
	for n: String in life.friends:
		if life.friendship(n) >= 15.0:
			pals.append("%s (%s)" % [n, life.friendship_word(n).to_lower()])
	if not pals.is_empty():
		var fl := _label("Knows: " + ", ".join(pals.slice(0, 6)), 15)
		fl.modulate = Color(1, 1, 1, 0.65)
		fl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		_life_box.add_child(fl)
	# Keenness beside each ticked activity.
	for k: String in _keen_labels:
		var lab: Label = _keen_labels[k]
		if not (k in Life.MAIN_KEYS):
			lab.text = ""
			continue
		if not life.is_interested(k):
			lab.text = "on a whim" if life.on_a_whim(k) else ""
			lab.modulate = Color("d8b8ff")
			continue
		var d := life.drive(k)
		lab.text = "eager" if d >= 1.35 else ("keen" if d >= 1.05 else ("willing" if d >= 0.75 else "not in the mood"))
		lab.modulate = Color("9fe08a") if d >= 1.05 else (Color("f0d68a") if d >= 0.75 else Color(1, 1, 1, 0.45))


func _slider_row(key: String, title: String, hint: String, value: float, disabled: bool) -> Control:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)
	var name_col := VBoxContainer.new()
	name_col.custom_minimum_size = Vector2(SLIDER_LABEL_WIDTH, 62)  # every row's label is this wide, so all the bars match
	name_col.size_flags_horizontal = Control.SIZE_FILL
	name_col.add_theme_constant_override("separation", -4)
	var tl := _label(title, 22)
	tl.custom_minimum_size = Vector2(SLIDER_LABEL_WIDTH, 0)
	tl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	name_col.add_child(tl)
	if hint != "":
		var h := _label(hint, 14)
		h.modulate = Color(1, 1, 1, 0.55)
		h.custom_minimum_size = Vector2(SLIDER_LABEL_WIDTH, 0)
		h.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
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
func show_character(_hero_name: String, traits: Array[Dictionary]) -> void:
	for c in _character_box.get_children():
		c.queue_free()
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


func _vbox() -> VBoxContainer:
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 8)
	return v


func _clear(box: Container) -> void:
	for c in box.get_children():
		box.remove_child(c)
		c.queue_free()


func _bar(fraction: float, color: Color, height: float = 10.0) -> ProgressBar:
	var bar := ProgressBar.new()
	bar.max_value = 1.0
	bar.value = clampf(fraction, 0.0, 1.0)
	bar.show_percentage = false
	bar.custom_minimum_size = Vector2(0, height)
	var bg := StyleBoxFlat.new()
	bg.bg_color = Color(1, 1, 1, 0.1)
	bg.set_corner_radius_all(4)
	var fg := bg.duplicate() as StyleBoxFlat
	fg.bg_color = color
	bar.add_theme_stylebox_override("background", bg)
	bar.add_theme_stylebox_override("fill", fg)
	return bar


## Fills the Skills tab. Skills not usable yet are listed, greyed out.
func show_skills(skills: Skills) -> void:
	var seen := str(skills.values.values().map(func(v: float) -> int: return roundi(v * 10.0)))
	if seen == _skills_seen:
		return  # (nothing on it has changed)
	_skills_seen = seen
	_clear(_skills_box)
	_skills_box.add_child(_label("Skills", 28))
	var total := 0.0
	for id: String in skills.values:
		total += float(skills.values[id])
	var sum_l := _label("Total %.1f%% across all skills" % total, 18)
	sum_l.modulate = Color("f0d68a")
	_skills_box.add_child(sum_l)
	var hint := _label("Skills rise by use, up to 100%.", 16)
	hint.modulate = Color(1, 1, 1, 0.55)
	_skills_box.add_child(hint)
	var group := ""
	for s: Dictionary in Skills.defs():
		if s["group"] != group:
			group = s["group"]
			var g := _label(group, 18)
			g.modulate = Color("e8d9a8")
			_skills_box.add_child(g)
		var active := int(s.get("active_from", 1)) <= Personality.CURRENT_MILESTONE
		var v := skills.value(s["id"])
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 10)
		row.add_child(_label(String(s["name"]), 22))
		var pct := _label("%.1f%%" % v, 22)
		pct.modulate = Color("f0d68a") if v >= 0.05 else Color(1, 1, 1, 0.45)
		row.add_child(pct)
		var col := VBoxContainer.new()
		col.add_theme_constant_override("separation", 2)
		col.add_child(row)
		col.add_child(_bar(v / 100.0, Color("a8822c") if v < 100.0 else Color("f0d68a"), 8))
		var t := _label(String(s["text"]) if active else "Coming in a later update.", 15)
		t.modulate = Color(1, 1, 1, 0.5)
		col.add_child(t)
		if s["id"] in ["blacksmithing", "carpentry", "tailoring"] and active:
			var o := Crafting.quality_odds(v)
			var q := _label("Work: Crude %d%% · Standard %d%% · Exceptional %d%%" % [roundi(o["low"] * 100.0), roundi(o["standard"] * 100.0), roundi(o["high"] * 100.0)], 15)
			q.modulate = Color("e8d9a8")
			col.add_child(q)
		if not active:
			col.modulate = Color(1, 1, 1, 0.45)
		_skills_box.add_child(col)


var _skills_seen := ""


## Fills the Bag tab: encumbrance bar, bag contents, and what's in the bank.
func show_bag(hero: Hero) -> void:
	_clear(_bag_box)
	var bag := hero.bag
	# Paperdoll: the hero with what they wear.
	var doll := Paperdoll.new()
	doll.custom_minimum_size = Vector2(0, 450)
	doll.slot_pressed.connect(func(slot: String) -> void:
		_bag_selected = String(hero.equipment.get(slot, ""))
		_bag_selected_slot = slot
		_bag_selected_bank = false
		item_selected.emit())
	_bag_box.add_child(doll)
	doll.show_hero.call_deferred(hero)
	# Details of the selected item (from a grid or the paperdoll), right here in view.
	_add_item_details(hero)
	var money := _label("%d gold carried · %d banked" % [hero.gold, hero.bank_gold], 18)
	money.modulate = Color("f0d68a")
	_bag_box.add_child(money)
	# Tools.
	var tools: Array[String] = []
	for id: String in bag.items:
		if Gathering.is_gathering_tool(id):
			tools.append(Inventory.item_name(id))
	for tslot: String in Hero.TOOL_SLOTS:
		if String(hero.equipment.get(tslot, "")) != "":
			tools.append(Gear.name_of(String(hero.equipment[tslot])) + " (in use)")
	if Gear.weapon_base(String(hero.equipment.get("weapon", ""))) == "battle_axe":
		tools.append(Gear.name_of(String(hero.equipment["weapon"])) + " (wielded)")
	var tl := _label("Tools: %s" % (", ".join(tools) if not tools.is_empty() else "none. Can't chop wood (needs a woodaxe) or mine (needs a pickaxe) until one is bought."), 17)
	tl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	tl.modulate = Color(1, 1, 1, 0.8) if not tools.is_empty() else Color("ffb38a")
	_bag_box.add_child(tl)
	# Weight.
	var head := HBoxContainer.new()
	var t := _label("Backpack", 26)
	t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(t)
	head.add_child(_label("%d / %d stones" % [int(bag.weight()), int(bag.capacity)], 18))
	_bag_box.add_child(head)
	var fill := bag.fill_fraction()
	_bag_box.add_child(_bar(fill, Color("c0563a") if fill > 0.9 else Color("a8822c"), 12))
	# The item grid.
	_bag_box.add_child(_item_grid(bag, hero.sell_marks, false))
	_bag_box.add_child(HSeparator.new())
	# The pack mule's load.
	if hero.has_mule():
		var mh := HBoxContainer.new()
		var mt := _label("Pack mule: %s" % String(hero.mule.get("name", "")), 24)
		mt.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		mh.add_child(mt)
		mh.add_child(_label("%d / %d stones" % [int(hero.mule_bag.weight()), int(hero.mule_bag.capacity)], 18))
		_bag_box.add_child(mh)
		_bag_box.add_child(_bar(hero.mule_bag.fill_fraction(), Color("8a6a3a"), 12))
		if hero.mule_bag.items.is_empty():
			var me := _label("Nothing loaded yet. The mule carries ore, ingots, logs, fish, cloth and leather.", 16)
			me.modulate = Color(1, 1, 1, 0.55)
			me.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			_bag_box.add_child(me)
		else:
			_bag_box.add_child(_item_grid(hero.mule_bag, {}, false))
		_bag_box.add_child(HSeparator.new())
	var bh := HBoxContainer.new()
	var bt := _label("Bank box", 24)
	bt.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	bh.add_child(bt)
	bh.add_child(_label("worth %d gold" % hero.bank.value(), 18))
	_bag_box.add_child(bh)
	# Two sub-tabs: everyday items, and the unique items kept safe there.
	var uniques := 0
	for id: String in hero.bank.items:
		if Gear.is_unique(id):
			uniques += 1
	var tabs := HBoxContainer.new()
	tabs.add_theme_constant_override("separation", 6)
	for spec: Array in [["items", "Items"], ["uniques", "Uniques (%d)" % uniques]]:
		var key: String = spec[0]
		var b := _small_button(String(spec[1]), func() -> void:
			_bank_tab = key
			item_selected.emit())
		b.toggle_mode = true
		b.button_pressed = _bank_tab == key
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		if key == "uniques":
			b.add_theme_color_override("font_color", MagicItems.UNIQUE_COLOR)
		tabs.add_child(b)
	_bag_box.add_child(tabs)
	var want_unique := _bank_tab == "uniques"
	var shown := 0
	for id: String in hero.bank.items:
		if Gear.is_unique(id) == want_unique:
			shown += 1
	if shown == 0:
		var e := _label("No unique items banked yet. Your hero brings every one it finds here." if want_unique else "Nothing banked yet.", 18)
		e.modulate = Color(1, 1, 1, 0.5)
		e.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		_bag_box.add_child(e)
	else:
		_bag_box.add_child(_item_grid(hero.bank, {}, true, 2 if want_unique else 1))


signal item_selected
var _bag_selected := ""
var _bag_selected_slot := ""
var _bag_selected_bank := false
var _bank_tab := "items"  # the bank box's sub-tab: "items" or "uniques"


## A grid of item pictures with counts (most valuable first). Tap to select.
## `which`: 0 everything, 1 all but unique items, 2 unique items only.
func _item_grid(inv: Inventory, sell_marks: Dictionary, in_bank: bool, which: int = 0) -> GridContainer:
	var grid := GridContainer.new()
	grid.columns = 7
	grid.add_theme_constant_override("h_separation", 6)
	grid.add_theme_constant_override("v_separation", 6)
	for row in inv.listing():
		var id: String = row["id"]
		if which != 0 and Gear.is_unique(id) != (which == 2):
			continue
		var cell := Button.new()
		cell.custom_minimum_size = Vector2(88, 88)
		cell.toggle_mode = false
		cell.tooltip_text = String(row["name"])
		var sb := _box(Color(0.1, 0.08, 0.06, 0.9))
		sb.set_content_margin_all(2)
		var picked := id == _bag_selected and in_bank == _bag_selected_bank and _bag_selected_slot == ""
		sb.set_border_width_all(4 if picked else 2)
		sb.border_color = Color("f4f4f4") if picked else (MagicItems.color_for(Gear.props(id)) if Gear.is_magic(id) else Color("5a4630"))
		if Gear.is_unique(id):
			# Unique items glow.
			sb.shadow_color = Color(MagicItems.UNIQUE_COLOR, 0.75)
			sb.shadow_size = 7
			sb.set_border_width_all(4 if picked else 3)
		if picked:
			sb.bg_color = Color(0.32, 0.25, 0.1, 0.95)
		cell.add_theme_stylebox_override("normal", sb)
		cell.add_theme_stylebox_override("hover", sb)
		cell.add_theme_stylebox_override("pressed", sb)
		var tex := ItemIcons.icon(id)
		if tex != null:
			cell.icon = tex
			cell.expand_icon = true
			cell.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
		else:
			cell.text = String(row["name"]).left(8)
			cell.add_theme_font_size_override("font_size", 12)
		var count := _label(str(row["count"]) if int(row["count"]) > 1 else "", 16)
		count.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
		count.position = Vector2(56, 62)
		count.add_theme_color_override("font_outline_color", Color.BLACK)
		count.add_theme_constant_override("outline_size", 4)
		cell.add_child(count)
		if sell_marks.has(id):
			var tag := _label("SELL", 12)
			tag.position = Vector2(4, 2)
			tag.modulate = Color("ffcf6b")
			cell.add_child(tag)
		cell.pressed.connect(func() -> void:
			_bag_selected = id
			_bag_selected_slot = ""
			_bag_selected_bank = in_bank
			item_selected.emit())
		grid.add_child(cell)
	return grid


## Name, numbers and actions for the selected item (from the bag, the bank or the
## paperdoll), shown just under the paperdoll so it is always in view.
func _add_item_details(hero: Hero) -> void:
	var id := _bag_selected
	var worn := _bag_selected_slot != "" and String(hero.equipment.get(_bag_selected_slot, "")) == id and id != ""
	var where_inv: Inventory = hero.bank if _bag_selected_bank else hero.bag
	if id == "" or (not worn and not where_inv.has(id)):
		var hint := _label("Tap any item, in the backpack, the bank or on the paperdoll, to see its name and stats.", 16)
		hint.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		hint.modulate = Color(1, 1, 1, 0.55)
		_bag_box.add_child(hint)
		return
	var panel := PanelContainer.new()
	var sb := _box(Color(0.18, 0.14, 0.09))
	sb.set_corner_radius_all(8)
	sb.set_border_width_all(2)
	sb.border_color = Color("e0b040")
	sb.set_content_margin_all(10)
	panel.add_theme_stylebox_override("panel", sb)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)
	panel.add_child(row)
	var pic := TextureRect.new()
	pic.texture = ItemIcons.icon(id)
	pic.custom_minimum_size = Vector2(96, 96)
	pic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	pic.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	row.add_child(pic)
	var col := VBoxContainer.new()
	col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(col)
	var def := Inventory.item_def(id)
	var title_l := _label(String(def["name"]), 24)
	title_l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	title_l.modulate = MagicItems.color_for(Gear.props(id)).lightened(0.25) if Gear.is_magic(id) else Color("f0d68a")
	col.add_child(title_l)
	for line in _item_facts(hero, id, worn):
		var l := _label(line, 17)
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		col.add_child(l)
	if Gear.is_magic(id):
		var bonus := _label("%s · %s" % [MagicItems.tier_name(Gear.props(id)), MagicItems.describe(Gear.props(id))], 17)
		bonus.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		bonus.modulate = MagicItems.color_for(Gear.props(id)).lightened(0.2)
		col.add_child(bonus)
	var g := Gear.parse(id)
	var buttons := HBoxContainer.new()
	# The hero wears and changes its own gear; the player only says whether a unique is kept or sold.
	if Gear.is_unique(id) and not worn:
		var keep := _small_button("Keep" if hero.sell_marks.has(id) else "Sell", func() -> void: sell_toggled.emit(id))
		keep.tooltip_text = "Marked to sell: press to keep it" if hero.sell_marks.has(id) else "Kept: press to have it sold"
		buttons.add_child(keep)
	if buttons.get_child_count() > 0:
		col.add_child(buttons)
	_bag_box.add_child(panel)


## Lines of facts about an item: where it is, what it does, weight and worth.
func _item_facts(hero: Hero, id: String, worn: bool) -> Array[String]:
	var out: Array[String] = []
	var def := Inventory.item_def(id)
	if worn:
		out.append("Worn (%s)" % String(SLOT_NAMES.get(_bag_selected_slot, _bag_selected_slot)))
	elif _bag_selected_bank:
		out.append("%d in the bank" % int(hero.bank.items.get(id, 0)))
	else:
		out.append("%d in the backpack" % int(hero.bag.items.get(id, 0)))
	var g := Gear.parse(id)
	if not g.is_empty() and g["slot"] == "weapon" and not Gear.is_work_tool(id):
		var dmg := Gear.weapon_damage(id)
		var w := Combat.weapon(String(g["base"]))
		out.append("Damage %d-%d · %.1f s per swing · %s" % [roundi(dmg[0]), roundi(dmg[1]),
			float(w.get("swing_seconds", 2.0)), Skills.display_name(String(w.get("skill", "wrestling")))])
		for p: Dictionary in w.get("procs", []):
			out.append(_proc_text(p))
		if Gear.needs_quiver(id):
			out.append("Needs a quiver in the off hand")
	elif Gear.is_quiver(id):
		out.append("Quiver: " + (Gear.quiver_text(id) if Gear.quiver_text(id) != "" else "a steady supply of arrows"))
		out.append("Worn in the off hand. A bow needs a quiver to shoot; its arrows never run out.")
	elif Gear.is_spellbook(id):
		out.append("Spellbook: " + Gear.book_text(id))
		out.append("Carried in the off hand. Lets your hero cast spells.")
	elif not g.is_empty() and Gear.armor_value(id) > 0.0:
		out.append("Armor %.1f" % Gear.armor_value(id))
	if not g.is_empty() and g["slot"] not in ["offhand", "trinket"] and not Gear.is_work_tool(id):
		out.append("Made of %s" % String(g["mat"].get("name", "?")))
	if Gathering.is_gathering_tool(id):
		var kind := String(Gear.parse(id).get("def", {}).get("tool", "lumberjacking"))
		var in_use := hero.tool_id(kind) == id
		if kind == "smithing":
			out.append("Worn in the hammer slot; it does not wear out")
		else:
			out.append("Tool for %s · %s" % [Skills.display_name(kind),
				"%d / %d uses left" % [hero.tool_uses_left(kind), Hero.tool_uses_max()] if in_use else "fresh, %d uses" % Hero.tool_uses_max()])
	var metal := Crafting.metal_of(id)
	if metal != "":
		out.append("Smelted from %s; used by Blacksmithing" % Inventory.item_name(metal))
	elif Crafting.ingot_of(id) != "":
		out.append("Raw ore: smelt it at a forge into %s" % Ledger.plural(Inventory.item_name(Crafting.ingot_of(id))))
	out.append("%s stones each · worth %d gold" % [str(def["weight"]), int(def["value"])])
	return out


## Fills the Home tab: the house and its perks, furniture, storage, and progress
## toward the next deed.
func show_home(hero: Hero) -> void:
	_clear(_home_box)
	_show_stall(hero)
	if not hero.horse.is_empty():
		var hl := _label("Horse: %s (bond %d%%, x%.2f pace): %s" % [Horses.describe(hero.horse), roundi(float(hero.horse.get("bond", 0.0)) * 100.0), Horses.speed(hero.horse),
			{"hero": "with your hero", "stables": "at the town Stables", "home": "at home", "post": "tied at a hitching post", "held": "held at the Stables until paid for"}.get(hero.horse_where(), "?")], 18)
		hl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		hl.modulate = Color("e8d9a8")
		_home_box.add_child(hl)
	var h := hero.house
	if h == null:
		_home_box.add_child(_label("No house yet", 28))
		var hint := _label("Saving up for a deed. Once it's in the bag, your hero picks a plot and builds." if Housing.wants_to_build(hero)
			else "Raise the Build slider and your hero will work toward a deed: buy one from the Carpenter, or craft it with Carpentry.", 18)
		hint.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		hint.modulate = Color(1, 1, 1, 0.6)
		_home_box.add_child(hint)
		_add_land(hero)
	else:
		var head := HBoxContainer.new()
		var t := _label(h.title(hero.hero_name), 26)
		t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		head.add_child(t)
		head.add_child(_label("%s · %d×%d" % [Housing.category_name(h.tier()), h.rect.size.x, h.rect.size.y], 18))
		_home_box.add_child(head)
		var gen := hero.world().generator
		var where := _label("In the %s, %d tiles from the city" % [
			WorldGenerator.BIOME_NAMES[gen.biome_at(h.center())], roundi(Vector2(h.center() - gen.town.bounds.get_center()).length())], 18)
		where.modulate = Color(1, 1, 1, 0.6)
		_home_box.add_child(where)
		_add_land(hero)  # the hero's fenced land (owner 2026-12-20)
		var names := {"blacksmith": "Forge", "carpenter": "Workbench", "bowyer": "Fletching bench", "tailor": "Loom"}
		var shops: Array[String] = []
		for st in h.stations():
			shops.append(String(names.get(st, st)))
		var perks := _label("Respawn point · Rest ×%.2f · Workshops (%d/%d slots): %s" % [h.rest_multiplier(),
			shops.size(), h.station_slots(), ", ".join(shops) if not shops.is_empty() else "none built yet"], 18)
		perks.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		perks.modulate = Color("f0d68a")
		_home_box.add_child(perks)
		var furn: Array[String] = []
		for id: String in h.furniture:
			furn.append("%d × %s" % [int(h.furniture[id]), String(Housing.furniture(id).get("name", id))])
		var cosy := _label("Comfort: %s (%.1f)" % [h.comfort_word(), h.comfort()], 20)
		cosy.modulate = Color("9fe08a")
		_home_box.add_child(cosy)
		_home_box.add_child(_label("Furniture: %s" % (", ".join(furn) if not furn.is_empty() else "bare floorboards"), 18))
		var fl := (_label("Furniture: %s" % (", ".join(furn) if not furn.is_empty() else "bare floorboards"), 18))
		fl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		_home_box.get_child(_home_box.get_child_count() - 1).queue_free()
		_home_box.add_child(fl)
		var next_piece := Housing.wish_piece(hero)
		if not next_piece.is_empty():
			var np := _label("Has an eye on: %s" % String(next_piece["name"]).to_lower(), 16)
			np.modulate = Color(1, 1, 1, 0.65)
			_home_box.add_child(np)
		_home_box.add_child(HSeparator.new())
		var sh := HBoxContainer.new()
		var st_label := _label("Storage", 24)
		st_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		sh.add_child(st_label)
		sh.add_child(_label("%d / %d stones" % [int(h.storage.weight()), int(h.storage.capacity)], 18))
		_home_box.add_child(sh)
		_home_box.add_child(_bar(h.storage.fill_fraction(), Color("a8822c"), 12))
		_add_listing(_home_box, h.storage, "Nothing stored yet.")
	_home_box.add_child(HSeparator.new())
	var in_bag := Housing.deed_in_bag(hero)
	if in_bag != "":
		_home_box.add_child(_label("%s in the bag: looking for a plot" % Inventory.item_name(in_bag), 20))
		return
	var nd := Housing.next_deed(hero)
	if nd.is_empty():
		_home_box.add_child(_label("The finest house there is. Nothing left to build.", 20))
		return
	_home_box.add_child(_label("Next: %s" % Inventory.item_name(nd["id"]), 24))
	var savings := hero.gold + hero.bank_gold
	var price := Economy.buy_price(hero, nd["id"])
	var reserve := Land.reserve(hero, Housing.size_of(nd["id"]))
	if reserve > 0:
		price += reserve  # the deed and the land to put it on
		_home_box.add_child(_label("Buy with %s: %d / %d gold" % ["more land" if Land.has_land(hero) else "a plot of land", mini(savings, price), price], 18))
	else:
		_home_box.add_child(_label("Buy: %d / %d gold" % [mini(savings, price), price], 18))
	_home_box.add_child(_bar(clampf(float(savings) / maxf(1.0, price), 0.0, 1.0), Color("e7c14c"), 10))
	var sk := Housing.deed_skill(nd)
	var can := Housing.can_build_deed(hero, nd)
	var craft := _label(("Or build it yourself (%s %d%%, has %.1f%%):" if can else "Build it yourself from %s %d%% (has %.1f%%). Materials:")
		% [Skills.display_name(sk), int(nd["skill"]), hero.skills.value(sk)], 18)
	if not can:
		craft.modulate = Color(1, 1, 1, 0.55)
	craft.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_home_box.add_child(craft)
	for id: String in nd["materials"]:
		var need := int(nd["materials"][id])
		var got := mini(Housing.have(hero, id), need)
		var row := HBoxContainer.new()
		var n := _label("  %s" % Inventory.item_name(id), 18)
		n.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(n)
		row.add_child(_label("%d / %d" % [got, need], 18))
		_home_box.add_child(row)
		_home_box.add_child(_bar(float(got) / need, Color("6f9c4a"), 8))


## The hero's land: its size and what it cost, or what a first plot would cost, and a button to buy one more
## strip of land (the fence moves out to enclose it).
func _add_land(hero: Hero) -> void:
	if not Land.has_land(hero):
		var first := Land.first_size(Housing.size_of(Land.first_deed()))
		var none := _label("Land: none yet. A fenced %d×%d plot outside the city costs about %d gold; the hero buys one before building." % [
			first.x, first.y, Land.reserve(hero, Housing.size_of(Land.first_deed()))], 18)
		none.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		_home_box.add_child(none)
		return
	var r := Land.rect_of(hero)
	var row := HBoxContainer.new()
	var t := _label("Land: %d×%d, fenced (%d gold paid)" % [r.size.x, r.size.y, int(hero.land.get("paid", 0))], 18)
	t.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	t.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	row.add_child(t)
	var more := Land.grow_once(hero)
	var b := Button.new()
	b.custom_minimum_size = Vector2(220, 72)  # thumb-sized
	b.add_theme_font_size_override("font_size", 18)
	if more.has_area():
		var cost := Land.cost(hero, more)
		b.text = "More land: %d g" % cost
		b.disabled = cost > hero.gold + hero.bank_gold
		b.pressed.connect(func() -> void:
			if Land.buy(hero, Land.grow_once(hero)):
				show_home(hero))
	else:
		b.text = "No room to grow"
		b.disabled = true
	row.add_child(b)
	_home_box.add_child(row)


func _add_listing(box: VBoxContainer, inv: Inventory, empty_text: String) -> void:
	var rows := inv.listing()
	if rows.is_empty():
		var e := _label(empty_text, 18)
		e.modulate = Color(1, 1, 1, 0.5)
		box.add_child(e)
		return
	for r in rows:
		var row := HBoxContainer.new()
		var n := _label("%d × %s" % [r["count"], r["name"]], 20)
		n.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(n)
		var v := _label("%d g" % r["value"], 18)
		v.modulate = Color(1, 1, 1, 0.6)
		row.add_child(v)
		box.add_child(row)


## Fills the act header of the Log tab: current act, overall bar, and each goal.
func show_story(story: Story, stats: Dictionary) -> void:
	_clear(_act_box)
	var name_l := _label(story.current_name(), 24)
	name_l.modulate = Color("f0d68a")
	name_l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_act_box.add_child(name_l)
	_act_box.add_child(_bar(story.progress(stats), Color("d9b44a"), 14))
	for g in story.goal_progress(stats):
		var row := HBoxContainer.new()
		var l := _label(String(g["label"]), 16)
		l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(l)
		var done := float(g["fraction"]) >= 1.0
		var v := _label("✓" if done else "%s / %s" % [_short(g["value"]), _short(g["target"])], 16)
		v.modulate = Color("9fd38a") if done else Color(1, 1, 1, 0.6)
		row.add_child(v)
		_act_box.add_child(row)


static func _short(n: float) -> String:
	if n >= 1000.0:
		return "%.1fk" % (n / 1000.0)
	return str(int(n)) if is_equal_approx(n, roundf(n)) else "%.1f" % n


const MAX_LOG_LINES := 80


## Adds one adventure log entry at the top of the Log tab.
func add_log_entry(entry: Dictionary) -> void:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 10)
	var t := _label(AdventureLog.stamp(float(entry["time"])), 15)
	t.modulate = Color(1, 1, 1, 0.45)
	t.custom_minimum_size = Vector2(64, 0)
	row.add_child(t)
	var text := _label(String(entry["text"]), 18)
	text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	text.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var ev := String(entry.get("event", ""))
	if ev.begins_with("act_"):
		text.modulate = Color("f0d68a")
	elif ev == "rare_find" or ev == "rare_biome":
		text.modulate = Color("a9d0ff")
	row.add_child(text)
	_log_lines.add_child(row)
	_log_lines.move_child(row, 0)
	while _log_lines.get_child_count() > MAX_LOG_LINES:
		var last := _log_lines.get_child(_log_lines.get_child_count() - 1)
		_log_lines.remove_child(last)
		last.queue_free()


func set_activity(text: String) -> void:
	_activity_label.text = text


signal watch_boss_pressed()

var _boss_banner: PanelContainer
var _boss_title: Label
var _boss_timer: Label


## The "a boss battle is about to begin" banner, with a Watch button and the time left
## before the hero gives up waiting.
func show_boss_banner(monster: String, place: String) -> void:
	if _boss_banner == null:
		_boss_banner = PanelContainer.new()
		_boss_banner.anchor_left = 0.0
		_boss_banner.anchor_right = 1.0
		_boss_banner.anchor_top = 0.2
		_boss_banner.anchor_bottom = 0.2
		_boss_banner.offset_left = 24
		_boss_banner.offset_right = -24
		var sb := _box(Color(0.12, 0.05, 0.05, 0.95))
		sb.border_color = Color("d9b44a")
		sb.set_border_width_all(3)
		sb.set_corner_radius_all(10)
		_boss_banner.add_theme_stylebox_override("panel", sb)
		var col := VBoxContainer.new()
		col.add_theme_constant_override("separation", 10)
		_boss_banner.add_child(col)
		_boss_title = _label("", 28)
		_boss_title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		_boss_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		col.add_child(_boss_title)
		_boss_timer = _label("", 18)
		_boss_timer.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		_boss_timer.modulate = Color(1, 1, 1, 0.75)
		col.add_child(_boss_timer)
		var b := Button.new()
		b.text = "Watch the battle"
		b.custom_minimum_size = Vector2(0, 84)
		b.add_theme_font_size_override("font_size", 26)
		b.pressed.connect(func() -> void: watch_boss_pressed.emit())
		col.add_child(b)
		get_child(0).add_child(_boss_banner)
	_boss_title.text = "Boss battle!\nThe %s of %s awaits." % [monster, place]
	_boss_banner.visible = true


func update_boss_timer(seconds_left: float) -> void:
	if _boss_timer != null:
		var s := int(seconds_left)
		_boss_timer.text = "The game is paused. Your hero retreats in %d:%02d:%02d if you don't watch." % [s / 3600, (s / 60) % 60, s % 60]


func hide_boss_banner() -> void:
	if _boss_banner != null:
		_boss_banner.visible = false


## Classic-MMO-style system messages in the lower-left of the world view, e.g.
## "Your skill in Mining has increased by 0.01. It is now 12.34." They fade out after a while.
const SYSTEM_MESSAGE_SECONDS := 9.0
const MAX_SYSTEM_MESSAGES := 8
const SKILL_MESSAGE_COLOR := Color("6fb8ff")


func system_message(text: String, color: Color = Color(0.95, 0.93, 0.85)) -> void:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", 19)
	l.add_theme_color_override("font_color", color)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.9))
	l.add_theme_constant_override("outline_size", 5)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_messages.add_child(l)
	while _messages.get_child_count() > MAX_SYSTEM_MESSAGES:
		var old := _messages.get_child(0)
		_messages.remove_child(old)
		old.queue_free()
	var tw := l.create_tween()
	tw.tween_interval(SYSTEM_MESSAGE_SECONDS)
	tw.tween_property(l, "modulate:a", 0.0, 1.5)
	tw.tween_callback(l.queue_free)


func skill_gain_message(skill_name: String, amount: float, value: float) -> void:
	system_message("Your skill in %s has increased by %.2f%%. It is now %s." % [skill_name, amount, Skills.format(value)], SKILL_MESSAGE_COLOR)


## Fills the task bar (0..1). The bar eases toward the value so it never jumps backward abruptly.
func set_health(hp: float, max_hp: float, ghost: bool, bonus: float = 0.0) -> void:
	set_bar(_hp_bar, _hp_label, hp, max_hp, bonus, "ghost" if ghost else "")
	if _hp_name != null:
		_hp_name.text = "G" if ghost else "H"


func set_task_progress(value: float) -> void:
	_task_bar.value = value if value >= _task_bar.value or value < 0.02 else lerpf(_task_bar.value, value, 0.2)


func set_why(text: String) -> void:
	_why_label.text = text
	if _task_why != null:
		_task_why.text = text.get_slice(char(10), 0)


func set_info(text: String) -> void:
	_info_label.text = text


func _on_slider_changed(value: float, key: String) -> void:
	(_value_labels[key] as Label).text = str(int(value))
	if key.begins_with("dir_"):
		_update_dir_summary()
		direction_priority_changed.emit(key.substr(4), value)
	else:
		priority_changed.emit(key, value)
		# A share slider (Fishing, Scribing...) does nothing while its parent (Gather, Craft) is at 0: switch the parent on.
		var parent := "gather" if key in ["mining", "lumberjacking", "fishing", "foraging", "farming"] else ("craft" if key in ["smithing", "woodworking", "tailoring", "scribing"] else "")
		if parent != "" and value > 0.0 and _sliders.has(parent) and (_sliders[parent] as HSlider).value <= 0.0:
			(_sliders[parent] as HSlider).value = 50.0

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


## The switch for the 3D world and, with it on, the block size: smooth at the far left. (The quality slider is apart from both.)
func _world_3d_settings(menu_page: Control) -> void:
	var world_toggle := CheckButton.new()
	world_toggle.name = "World3DToggle"
	world_toggle.text = "New 3D world (from the next start of the game)"
	world_toggle.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	world_toggle.custom_minimum_size = Vector2(0, 64)
	world_toggle.add_theme_font_size_override("font_size", 18)
	world_toggle.button_pressed = bool(Settings.get_value("view3d"))
	menu_page.add_child(world_toggle)
	var b_label := _label("", 18)
	var b_slider := HSlider.new()
	b_slider.name = "BlockSizeSlider"
	b_slider.min_value = 0
	b_slider.max_value = Quality3D.blocks().size() - 1
	b_slider.step = 1
	b_slider.tick_count = Quality3D.blocks().size()
	b_slider.ticks_on_borders = true
	b_slider.custom_minimum_size = Vector2(0, 48)
	b_slider.value = int(Settings.get_value("block_size"))
	var name_blocks := func() -> void: b_label.text = "Block size of the 3D world: %s" % ["smooth", "fine", "medium", "large"][int(b_slider.value)]
	name_blocks.call()
	b_slider.value_changed.connect(func(v: float) -> void:
		Settings.set_value("block_size", int(round(v)))
		name_blocks.call()
		if is_inside_tree():
			get_tree().call_group("quality_3d_actors", "apply_block_size", int(round(v))))
	menu_page.add_child(b_label)
	menu_page.add_child(b_slider)
	var tests := VBoxContainer.new()
	tests.name = "StreetTests"
	var about := _label("Speed test: the busiest streets, about 3 minutes. Your game is saved first and is not touched.", 16)
	about.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	tests.add_child(about)
	for what: Array in [["Test today's towns", 8], ["Test the new towns", 9]]:
		var go := Button.new()
		go.text = what[0]
		go.custom_minimum_size = Vector2(0, 64)
		go.add_theme_font_size_override("font_size", 18)
		go.pressed.connect(func() -> void: StreetTest.begin(get_tree(), what[1]))
		tests.add_child(go)
	menu_page.add_child(tests)
	tests.visible = World3DView.wanted()  # (the 3D world runs already: it starts with the game)
	world_toggle.toggled.connect(func(on: bool) -> void:
		Settings.set_value("view3d", on)
		b_label.visible = on
		b_slider.visible = on)
	b_label.visible = world_toggle.button_pressed or World3DView.wanted()
	b_slider.visible = b_label.visible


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


# --- "While you were away…" (milestone 11) ------------------------------------------

var _away_panel: Control
var _away_lines: VBoxContainer
var _catch_up_panel: PanelContainer
var _catch_up_bar: ProgressBar


## A full-screen "catching up" screen while time away is played out (0..1 done).
func show_catch_up(done: float) -> void:
	if _catch_up_panel == null:
		_catch_up_panel = PanelContainer.new()
		_catch_up_panel.set_anchors_preset(Control.PRESET_FULL_RECT)
		_catch_up_panel.mouse_filter = Control.MOUSE_FILTER_STOP
		_catch_up_panel.add_theme_stylebox_override("panel", _box(Color(0.06, 0.05, 0.04, 1.0)))
		var col := VBoxContainer.new()
		col.alignment = BoxContainer.ALIGNMENT_CENTER
		col.add_theme_constant_override("separation", 18)
		_catch_up_panel.add_child(col)
		var title := _label("While you were away…", 34)
		title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		title.modulate = Color("f0d68a")
		col.add_child(title)
		var sub := _label("Your hero carried on adventuring. Catching up…", 22)
		sub.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		sub.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		col.add_child(sub)
		_catch_up_bar = ProgressBar.new()
		_catch_up_bar.custom_minimum_size = Vector2(0, 28)
		_catch_up_bar.max_value = 1.0
		_catch_up_bar.step = 0.0
		col.add_child(_catch_up_bar)
		add_child(_catch_up_panel)
	_catch_up_panel.visible = true
	_catch_up_bar.value = done


func hide_catch_up() -> void:
	if _catch_up_panel != null:
		_catch_up_panel.visible = false
	_next_notice.call_deferred()  # (after the away summary, if one follows)


## Shows what happened while the game was closed: the time away, then a few headlines
## (see OfflineProgress.summary_sections); a headline with details opens a list on tap.
func show_away_summary(time_text: String, sections: Array[Dictionary]) -> void:
	if _away_panel == null:
		# A full-screen layer that stays until the player taps Close.
		_away_panel = Control.new()
		_away_panel.set_anchors_preset(Control.PRESET_FULL_RECT)
		_away_panel.mouse_filter = Control.MOUSE_FILTER_STOP
		var dim := ColorRect.new()
		dim.color = Color(0, 0, 0, 0.45)
		dim.set_anchors_preset(Control.PRESET_FULL_RECT)
		dim.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_away_panel.add_child(dim)
		var card := PanelContainer.new()
		card.mouse_filter = Control.MOUSE_FILTER_PASS
		card.anchor_left = 0.0
		card.anchor_right = 1.0
		card.anchor_top = 0.08
		card.anchor_bottom = 0.08
		card.offset_left = 24
		card.offset_right = -24
		var sb := _box(Color(0.08, 0.07, 0.05, 0.96))
		sb.border_color = Color("d9b44a")
		sb.set_border_width_all(3)
		sb.set_corner_radius_all(10)
		sb.set_content_margin_all(18)
		card.add_theme_stylebox_override("panel", sb)
		var col := VBoxContainer.new()
		col.mouse_filter = Control.MOUSE_FILTER_IGNORE
		col.add_theme_constant_override("separation", 8)
		card.add_child(col)
		var title := _label("While you were away…", 30)
		title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		title.modulate = Color("f0d68a")
		col.add_child(title)
		_away_lines = VBoxContainer.new()
		_away_lines.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_away_lines.add_theme_constant_override("separation", 6)
		col.add_child(_away_lines)
		col.add_child(_button("Close", func() -> void:
			_away_panel.visible = false
			_next_notice(), 20))
		_away_panel.add_child(card)
		get_child(0).add_child(_away_panel)
	_clear(_away_lines)
	var when := _label("Away for %s." % time_text, 20)
	when.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	when.modulate = Color(1, 1, 1, 0.75)
	_away_lines.add_child(when)
	if sections.is_empty():
		var quiet := _label("Nothing much happened.", 20)
		quiet.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		_away_lines.add_child(quiet)
	for sec in sections:
		_away_lines.add_child(_away_section(String(sec["text"]), sec.get("details", []) as Array))
	_away_panel.visible = true


const AWAY_DETAIL_ROW := 34.0
const AWAY_DETAIL_MAX := 440.0  # taller lists scroll


## One headline of the away summary; with details it is a button that opens a list below it.
func _away_section(text: String, details: Array) -> Control:
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 4)
	if details.is_empty():
		var l := _label("    " + text, 22)
		l.custom_minimum_size = Vector2(0, 52)
		l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		box.add_child(l)
		return box
	var scroll := ScrollContainer.new()
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.custom_minimum_size = Vector2(0, minf(AWAY_DETAIL_MAX, details.size() * AWAY_DETAIL_ROW + 8.0))
	scroll.visible = false
	var list := VBoxContainer.new()
	list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	list.add_theme_constant_override("separation", 2)
	scroll.add_child(list)
	for row: Array in details:
		var line := HBoxContainer.new()
		line.custom_minimum_size = Vector2(0, AWAY_DETAIL_ROW - 2.0)
		var left := _label("      " + String(row[0]), 18)
		left.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		left.clip_text = true
		line.add_child(left)
		if row.size() > 1 and String(row[1]) != "":
			var right := _label(String(row[1]), 18)
			right.modulate = Color("f0d68a")
			line.add_child(right)
		list.add_child(line)
	var head := Button.new()
	head.alignment = HORIZONTAL_ALIGNMENT_LEFT
	head.custom_minimum_size = Vector2(0, 52)
	head.add_theme_font_size_override("font_size", 22)
	head.text = "▸ " + text
	head.pressed.connect(func() -> void:
		scroll.visible = not scroll.visible
		head.text = ("▾ " if scroll.visible else "▸ ") + text)
	box.add_child(head)
	box.add_child(scroll)
	return box


# --- "Return to the boss?" (after a retreat) ------------------------------------------

var _return_panel: PanelContainer
var _return_label: Label


## Offers to send the hero back to a boss they retreated from. Waits until the
## "While you were away" summary is closed, if it's showing.
func show_boss_return_offer(monster: String, place: String) -> void:
	if _return_panel == null:
		_return_panel = PanelContainer.new()
		_return_panel.anchor_left = 0.0
		_return_panel.anchor_right = 1.0
		_return_panel.anchor_top = 0.22
		_return_panel.anchor_bottom = 0.22
		_return_panel.offset_left = 24
		_return_panel.offset_right = -24
		var sb := _box(Color(0.12, 0.05, 0.05, 0.95))
		sb.border_color = Color("d9b44a")
		sb.set_border_width_all(3)
		sb.set_corner_radius_all(10)
		_return_panel.add_theme_stylebox_override("panel", sb)
		var col := VBoxContainer.new()
		col.add_theme_constant_override("separation", 10)
		_return_panel.add_child(col)
		_return_label = _label("", 24)
		_return_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		_return_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		col.add_child(_return_label)
		var go := Button.new()
		go.text = "Return to the boss"
		go.custom_minimum_size = Vector2(0, 84)
		go.add_theme_font_size_override("font_size", 26)
		go.pressed.connect(func() -> void:
			_return_panel.visible = false
			return_to_boss_pressed.emit())
		col.add_child(go)
		var later := Button.new()
		later.text = "Not now"
		later.flat = true
		later.custom_minimum_size = Vector2(0, 60)
		later.add_theme_font_size_override("font_size", 20)
		later.pressed.connect(func() -> void:
			_return_panel.visible = false
			boss_return_declined.emit())
		col.add_child(later)
		get_child(0).add_child(_return_panel)
	_return_label.text = "Your hero retreated from the %s of %s because nobody came to watch.\nSend them back now? They'll walk there and the battle starts when they arrive." % [monster, place]
	if _away_panel != null and _away_panel.visible:
		_return_panel.visible = false
		if not _away_panel.visibility_changed.is_connected(_on_away_closed):
			_away_panel.visibility_changed.connect(_on_away_closed)
		_offer_waiting = true
	else:
		_return_panel.visible = true


var _offer_waiting := false


func _on_away_closed() -> void:
	if _offer_waiting and not _away_panel.visible:
		_offer_waiting = false
		_return_panel.visible = true


## Does something wait for an answer, or tell of a battle that is about to begin?
func is_asking() -> bool:
	return [_away_panel, _return_panel, _boss_banner, _catch_up_panel, _notice_panel].any(func(c: Control) -> bool: return c != null and c.visible)


func hide_boss_return_offer() -> void:
	_offer_waiting = false
	if _return_panel != null:
		_return_panel.visible = false


# --- Phones: keep the HUD clear of notches, status bars and gesture bars -----------

var _root: Control


## On phones, shrinks the HUD to the display's safe area (the part not covered by a
## camera notch, rounded corners or the system bars). Desktop windows use the whole window.
func _fit_safe_area() -> void:
	if _root == null or not OS.has_feature("mobile"):
		return
	var screen := Vector2(DisplayServer.screen_get_size())
	var safe := DisplayServer.get_display_safe_area()
	if screen.x <= 0.0 or safe.size.x <= 0:
		return
	var view := get_viewport().get_visible_rect().size
	var scale := view / screen
	_root.offset_left = safe.position.x * scale.x
	_root.offset_top = safe.position.y * scale.y
	_root.offset_right = -(screen.x - safe.end.x) * scale.x
	_root.offset_bottom = -(screen.y - safe.end.y) * scale.y


# --- Magic items in the bag (the player decides) -----------------------------------------

const SLOT_NAMES := {"weapon": "Main hand", "pickaxe": "Pickaxe", "fishing_rod": "Fishing Rod", "woodaxe": "Woodaxe", "hammer": "Smith Hammer", "offhand": "Off hand", "trinket": "Trinket", "ring2": "Ring", "pack": "Pack", "chest": "Chest", "legs": "Legs", "hands": "Hands", "head": "Head", "feet": "Feet",
	"back": "Back", "waist": "Waist", "ring": "Ring"}


func _small_button(text: String, on_press: Callable) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size = Vector2(120, 56)
	b.add_theme_font_size_override("font_size", 18)
	b.pressed.connect(on_press)
	return b


## Lists magic items in the bag with Equip and Sell buttons. The hero never sells or
## wears these on their own.
func _add_treasure(box: VBoxContainer, bag: Inventory, sell_marks: Dictionary) -> void:
	var magic: Array[String] = []
	for id: String in bag.items:
		if Gear.is_unique(id):
			magic.append(id)
	if magic.is_empty():
		return
	var title := _label("Unique items (your call)", 24)
	title.modulate = MagicItems.UNIQUE_COLOR
	box.add_child(title)
	for id in magic:
		var name_row := _label("%s%s" % [Gear.name_of(id), " ×%d" % int(bag.items[id]) if int(bag.items[id]) > 1 else ""], 20)
		name_row.modulate = Color("d9c2ff")
		name_row.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		box.add_child(name_row)
		var row := HBoxContainer.new()
		var marked := sell_marks.has(id)
		var info := _label("%s · worth %d g%s" % [MagicItems.describe(Gear.props(id)), int(Inventory.item_def(id)["value"]),
			" · selling at next town visit" if marked else ""], 16)
		info.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		info.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		info.modulate = Color(1, 1, 1, 0.7)
		row.add_child(info)
		row.add_child(_small_button("Keep" if marked else "Sell", func() -> void: sell_toggled.emit(id)))
		box.add_child(row)
	box.add_child(HSeparator.new())


# --- Status: health, stamina, mana, weight; Str/Dex/Int ---------------------------------

## Top-bar status line, every frame: Hits / Stamina / Mana bars and Weight text.
## Bar geometry as shares of the bar's width: `fill` (cur / max), and the bonus segment, the last
## `bonus` of the max: `bonus_from` where it starts, `bonus_fill` how much of it is filled (to the
## right of `bonus_from`). The bonus is clamped to 0..max. Pure maths, tested.
static func bar_segments(cur: float, max_value: float, bonus: float) -> Dictionary:
	var mx := maxf(1.0, max_value)
	var b := clampf(bonus, 0.0, mx)
	var fill := clampf(cur / mx, 0.0, 1.0)
	var from := 1.0 - b / mx
	return {"fill": fill, "bonus_from": from, "bonus_width": b / mx, "bonus_fill": maxf(0.0, fill - from) if b > 0.0 else 0.0}


const BONUS_COLOR := Color("e0b83c")


## The numbers on a bar: "120 / 140" and, with a buff, "120 / 140 (+20)" with an up arrow.
static func bar_text(cur: float, max_value: float, bonus: float) -> String:
	if bonus >= 0.5:
		return "%d / %d (+%d)" % [roundi(cur), roundi(max_value), roundi(bonus)]
	return "%d / %d" % [roundi(cur), roundi(max_value)]


## One status bar: fill, text and the bonus segment (a dim strip over the bonus part of the bar, bright
## where it is filled; none when `bonus` is 0). `text` replaces the numbers when given.
func set_bar(bar: ProgressBar, label: Label, cur: float, max_value: float, bonus: float, text: String = "") -> void:
	var seg := bar_segments(cur, max_value, bonus)
	bar.value = float(seg["fill"])
	label.text = text if text != "" else bar_text(cur, max_value, bonus)
	var track: ColorRect = bar.get_meta("bonus_track") if bar.has_meta("bonus_track") else null
	if track == null:
		track = ColorRect.new()
		var filled := ColorRect.new()
		for r: ColorRect in [track, filled]:
			r.mouse_filter = Control.MOUSE_FILTER_IGNORE
			bar.add_child(r)
			bar.move_child(r, 0)
		track.color = BONUS_COLOR.darkened(0.55)
		track.color.a = 0.6
		filled.color = BONUS_COLOR
		bar.set_meta("bonus_track", track)
		bar.set_meta("bonus_fill", filled)
	var fill_rect: ColorRect = bar.get_meta("bonus_fill")
	var w := bar.size.x - 4.0
	track.visible = float(seg["bonus_width"]) > 0.0
	fill_rect.visible = track.visible and float(seg["bonus_fill"]) > 0.0
	track.position = Vector2(2.0 + w * float(seg["bonus_from"]), 2.0)
	track.size = Vector2(w * float(seg["bonus_width"]), maxf(0.0, bar.size.y - 4.0))
	fill_rect.position = track.position
	fill_rect.size = Vector2(w * float(seg["bonus_fill"]), track.size.y)


func set_status(hero: Hero) -> void:
	set_health(hero.hp, hero.max_hp, hero.is_ghost, hero.hp_bonus())
	set_bar(_stam_bar, _stam_label, hero.stamina(), hero.max_stamina(), hero.stamina_bonus())
	set_bar(_mana_bar, _mana_label, hero.mana(), hero.max_mana(), hero.mana_bonus())
	if _meal_label != null:
		_meal_label.text = Cooking.meal_text(hero.meal) if not hero.meal.is_empty() else ""
		_meal_label.visible = not hero.meal.is_empty()
	_status_label.text = "Carrying %d / %d stones" % [int(hero.bag.weight()), int(hero.bag.capacity)]


## Character tab header: class, Str/Dex/Int (with gear bonuses) and what they give.
func show_status(hero: Hero) -> void:
	_clear(_status_box)
	var cls := Archetypes.display_name(hero.archetype) if hero.archetype != "" else "Adventurer"
	# A stone-framed "Character Status" window: a grid of stat cells.
	var frame := PanelContainer.new()
	frame.add_theme_stylebox_override("panel", _stone_box(8))
	var inner := VBoxContainer.new()
	inner.add_theme_constant_override("separation", 6)
	frame.add_child(inner)
	var title := _label("Character Status", 22)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.modulate = Color("f0d68a")
	inner.add_child(title)
	var who := _label("%s the %s" % [hero.hero_name, cls], 18)
	who.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	who.modulate = Color(1, 1, 1, 0.75)
	inner.add_child(who)
	var grid := GridContainer.new()
	grid.columns = 3
	grid.add_theme_constant_override("h_separation", 6)
	grid.add_theme_constant_override("v_separation", 6)
	inner.add_child(grid)
	var fi := hero.fighter(true)
	var dmg: Array = fi["damage"]
	var cells := []
	for k in Attributes.KEYS:
		var bonus := int(hero.gear_stat_bonus.get(k, 0))
		cells.append([Attributes.NAMES[k], "%d%s" % [int(hero.attributes[k]), "+%d" % bonus if bonus > 0 else ""], Color("e8d9a8")])
	cells.append_array([
		["Hits", "%d" % int(hero.max_hp), Color("e0675c")],
		["Stamina", "%d" % int(hero.max_stamina()), Color("7fcf78")],
		["Mana", "%d" % int(hero.max_mana()), Color("7f9cf0")],
		["Weight", "%d/%d" % [int(hero.bag.weight()), int(hero.bag.capacity)], Color.WHITE],
		["Gold", "%d" % (hero.gold + hero.bank_gold), Color("f0d68a")],
		["Armor", "%d" % roundi(float(fi["armor"])), Color.WHITE],
		["Damage", "%d-%d" % [roundi(float(dmg[0])), roundi(float(dmg[1]))], Color.WHITE],
		["Skills", "%d%%" % roundi(_skill_total(hero)), Color.WHITE],
	])
	for c in cells:
		grid.add_child(_stat_cell(String(c[0]), String(c[1]), c[2]))
	_status_box.add_child(frame)
	var d := Attributes.data()
	var info := _label("Total %d / %d (each up to %d) · Hits %d · Stamina %d · Mana %d · Carry %d stones" % [
		hero.stat_total(), int(d.get("cap_total", 225)), int(d.get("cap_each", 100)),
		int(hero.max_hp), int(hero.max_stamina()), int(hero.max_mana()), int(hero.bag.capacity)], 16)
	info.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	info.modulate = Color(1, 1, 1, 0.6)
	_status_box.add_child(info)
	# Magic: the spells known (and when the rest unlock), teleports left today, bookmarks.
	var magery := hero.skills.value("magery")
	var lines: Array[String] = []
	for s: Dictionary in Spells.defs():
		var id := String(s["id"])
		if Spells.is_unlocked(id, magery, hero.known_spells) and not s.has("damage"):
			lines.append("%s: %d mana" % [s["name"], ceili(Spells.mana_cost(id, magery))])
		elif Spells.is_unlocked(id, magery, hero.known_spells):
			lines.append("%s: %d mana, %d-%d damage" % [s["name"], ceili(Spells.mana_cost(id, magery)), roundi(Spells.damage_range(id, magery, float(hero.stat("int")))[0]), roundi(Spells.damage_range(id, magery, float(hero.stat("int")))[1])])
		else:
			lines.append("%s: %s" % [s["name"], ("at %d%% Magery" % int(s["magery"])) if magery < float(s["magery"]) else "not learned yet (Spells tab)"])
	if Spells.can_teleport_at(magery):
		lines.append("Blink: %d tiles further along the way, once every %d s" % [Hero.BLINK_TILES, int(Hero.BLINK_COOLDOWN)])
		for b: Dictionary in hero.bookmarks:
			lines.append("  Bookmark: %s" % b["name"])
	else:
		lines.append("Blink: at %d%% Magery" % int(Spells.teleport_def()["magery"]))
	_status_box.add_child(_label("Magic", 22))
	var magic := _label("\n".join(lines), 16)
	magic.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	magic.modulate = Color(1, 1, 1, 0.75)
	_status_box.add_child(magic)
	_status_box.add_child(HSeparator.new())


## A labelled status meter: "Health 57 / 60" over a coloured bar. Returns [column, label, bar].
func _meter(title: String, col: Color) -> Array:
	var v := VBoxContainer.new()
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	v.add_theme_constant_override("separation", 1)
	var l := _label(title, 15)
	l.modulate = col.lightened(0.25)
	v.add_child(l)
	var bar := _bar(1.0, col.darkened(0.12), 12)
	bar.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	v.add_child(bar)
	return [v, l, bar]


## The market stall, at the top of the Home tab: what's on display and what it's earned.
func _show_stall(hero: Hero) -> void:
	var items := Stall.items(hero)
	if items.is_empty() and int(hero.stall.get("sold", 0)) == 0 and not Stall.rented(hero):
		return
	_home_box.add_child(_label("Market stall", 26))
	var left := float(hero.stall.get("paid_until", 0.0)) - hero.clock
	var rent_text := _label("Rented from the king (paid at the castle): %.1f days left (%d gold a week)" % [left / Skills.SECONDS_PER_DAY, Stall.rent()] if left > 0.0
		else "Not rented (%d gold a week; the hero pays at the castle)" % Stall.rent(), 18)
	rent_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_home_box.add_child(rent_text)
	var sum := _label("%d of %d pieces on display · sold %d for %d gold so far" % [Stall.count(hero), Stall.CAPACITY,
		int(hero.stall.get("sold", 0)), int(hero.stall.get("earned", 0))], 18)
	sum.modulate = Color("f0d68a")
	sum.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_home_box.add_child(sum)
	var ids := items.keys()
	ids.sort()
	for id: String in ids:
		var row := _label("%d × %s — %d gold each" % [int(items[id]), Inventory.item_name(id), Stall.price(hero, id)], 18)
		row.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		_home_box.add_child(row)
	_home_box.add_child(HSeparator.new())


# --- Status gump and scroll bars ---------------------------------------------------------

## A wide, easy-to-grab scroll bar.
func _style_scroll_bar(bar: ScrollBar) -> void:
	var track := StyleBoxFlat.new()
	track.bg_color = Color(1, 1, 1, 0.07)
	track.set_corner_radius_all(8)
	track.set_content_margin_all(24)  # makes the bar 48 px wide
	var grab := StyleBoxFlat.new()
	grab.bg_color = Color("d9b44a", 0.75)
	grab.set_corner_radius_all(8)
	grab.set_content_margin_all(24)
	grab.content_margin_top = 56  # a long grabber that's easy to catch
	grab.content_margin_bottom = 56
	var grab_hot := grab.duplicate() as StyleBoxFlat
	grab_hot.bg_color = Color("f0d68a", 0.95)
	bar.add_theme_stylebox_override("scroll", track)
	bar.add_theme_stylebox_override("scroll_focus", track)
	bar.add_theme_stylebox_override("grabber", grab)
	bar.add_theme_stylebox_override("grabber_highlight", grab_hot)
	bar.add_theme_stylebox_override("grabber_pressed", grab_hot)
	bar.custom_minimum_size.x = 48


const STONE := Color("3b3832")
const STONE_EDGE := Color("8d8574")
const STONE_DARK := Color("1b1a17")


## A stone-framed panel in the style of the classic status windows.
func _stone_box(margin: int = 8) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = STONE
	sb.border_color = STONE_EDGE
	sb.set_border_width_all(3)
	sb.set_corner_radius_all(6)
	sb.set_content_margin_all(margin)
	return sb


## Hits / Mana / Stamina: three bars, each with its name and numbers, in a stone frame.
func _build_status_gump() -> Control:
	var frame := PanelContainer.new()
	frame.add_theme_stylebox_override("panel", _stone_box(4))
	var rows := VBoxContainer.new()
	rows.add_theme_constant_override("separation", 2)
	frame.add_child(rows)
	var specs := [
		["H", Color("c9453b"), "hp"], ["S", Color("56b24f"), "stam"], ["M", Color("4b73d6"), "mana"],
	]
	for s in specs:
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 4)
		var name_l := _label(String(s[0]), 15)
		name_l.custom_minimum_size.x = 14
		name_l.modulate = (s[1] as Color).lightened(0.45)
		row.add_child(name_l)
		var bar := ProgressBar.new()
		bar.max_value = 1.0
		bar.value = 1.0
		bar.show_percentage = false
		bar.custom_minimum_size = Vector2(0, 20)
		bar.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		bar.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		var track := StyleBoxFlat.new()
		track.bg_color = STONE_DARK
		track.border_color = STONE_EDGE.darkened(0.3)
		track.set_border_width_all(2)
		track.set_corner_radius_all(4)
		var fill := StyleBoxFlat.new()
		fill.bg_color = s[1]
		fill.border_color = (s[1] as Color).lightened(0.3)
		fill.set_border_width_all(1)
		fill.set_corner_radius_all(3)
		bar.add_theme_stylebox_override("background", track)
		bar.add_theme_stylebox_override("fill", fill)
		var nums := _label("", 12)
		nums.set_anchors_preset(Control.PRESET_FULL_RECT)
		nums.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		nums.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		nums.add_theme_color_override("font_outline_color", Color(0, 0, 0, 0.9))
		nums.add_theme_constant_override("outline_size", 4)
		bar.add_child(nums)
		row.add_child(bar)
		rows.add_child(row)
		match String(s[2]):
			"hp":
				_hp_bar = bar
				_hp_label = nums
				_hp_name = name_l
			"stam":
				_stam_bar = bar
				_stam_label = nums
			"mana":
				_mana_bar = bar
				_mana_label = nums
	_meal_label = _label("", 11)
	_meal_label.modulate = BONUS_COLOR.lightened(0.3)
	_meal_label.visible = false
	rows.add_child(_meal_label)
	return frame


func _skill_total(hero: Hero) -> float:
	var total := 0.0
	for id: String in hero.skills.values:
		total += float(hero.skills.values[id])
	return total


## One cell of the Character Status grid: a small name over a big value.
func _stat_cell(title: String, value: String, col: Color) -> Control:
	var p := PanelContainer.new()
	p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var sb := StyleBoxFlat.new()
	sb.bg_color = STONE_DARK
	sb.border_color = STONE_EDGE.darkened(0.35)
	sb.set_border_width_all(2)
	sb.set_corner_radius_all(4)
	sb.set_content_margin_all(5)
	p.add_theme_stylebox_override("panel", sb)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 0)
	p.add_child(v)
	var t := _label(title, 14)
	t.modulate = Color(1, 1, 1, 0.55)
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(t)
	var l := _label(value, 24)
	l.modulate = col
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	v.add_child(l)
	return p


# --- Quests tab --------------------------------------------------------------------------------

## How many quests want an answer, on the tab's button.
func _quest_badge(hero: Hero) -> void:
	var btn := _tab_buttons.get("Quests") as Button
	if btn == null:
		return
	var n := hero.quests.offered().size() + hero.quests.waiting().size()
	var text := "Quests (%d)" % n if n > 0 else "Quests"
	if btn.text != text:
		btn.text = text


## The Quests tab: the priority quest first, then the others being worked on, offers
## waiting for an answer, and the last few finished.
## The Milestones tab: angler trophies and the catch book.
func show_milestones(hero: Hero) -> void:
	_clear(_milestones_box)
	MilestonesPage.build(_milestones_box, hero.fish_milestones(), _milestone_pick, _pick_milestone)


func _pick_milestone(id: String) -> void:
	_milestone_pick = "" if id == _milestone_pick else id
	if _shown_hero != null:
		show_milestones(_shown_hero)


func show_quests(hero: Hero) -> void:
	_clear(_quests_box)
	_quest_badge(hero)
	var log := hero.quests
	var offered := log.offered()
	var waiting := log.waiting()
	var active := log.active()
	_quests_box.add_child(_label("Quests", 28))
	if not waiting.is_empty():
		var wh := _label("Completed", 24)
		wh.modulate = Color("9fe08a")
		_quests_box.add_child(wh)
		var wt := _label("Look over the rewards, then press Finish to claim them.", 16)
		wt.modulate = Color(1, 1, 1, 0.55)
		wt.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		_quests_box.add_child(wt)
		for q in waiting:
			_quests_box.add_child(_quest_card(hero, q))
	if active.is_empty() and offered.is_empty() and waiting.is_empty():
		var hint := _label("No quests yet. Talk to townsfolk, listen to gossip, explore, and watch the roads: work will find your hero.", 18)
		hint.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		hint.modulate = Color(1, 1, 1, 0.6)
		_quests_box.add_child(hint)
	if not active.is_empty():
		var tip := _label("Your hero works toward the priority quest first, and takes the others when it suits them.", 16)
		tip.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		tip.modulate = Color(1, 1, 1, 0.5)
		_quests_box.add_child(tip)
		var ordered: Array[Dictionary] = []
		var pri := log.priority()
		if not pri.is_empty():
			ordered.append(pri)
		for q in active:
			if q != pri:
				ordered.append(q)
		for q in ordered:
			_quests_box.add_child(_quest_card(hero, q))
	if not offered.is_empty():
		var h := _label("Offers", 24)
		h.modulate = Color("f0d68a")
		_quests_box.add_child(h)
		for q in offered:
			_quests_box.add_child(_quest_card(hero, q))
	var done := log.finished()
	if not done.is_empty():
		var h := _label("Finished", 22)
		h.modulate = Color(1, 1, 1, 0.55)
		_quests_box.add_child(h)
		for q in done.slice(0, 6):
			var line := _label("%s %s — %s" % ["✔" if String(q["state"]) == "done" else "✘", q["title"], Quests.rarity_name(int(q["rarity"]))], 17)
			line.modulate = Quests.rarity_color(int(q["rarity"])).darkened(0.1) if String(q["state"]) == "done" else Color(1, 1, 1, 0.4)
			line.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			_quests_box.add_child(line)


## One quest as a card edged in its rarity colour, with its buttons.
func _quest_card(hero: Hero, q: Dictionary) -> Control:
	var rarity := int(q["rarity"])
	var col := Quests.rarity_color(rarity)
	var is_priority := String(q["id"]) == hero.quests.priority_id and String(q["state"]) == "active"
	var card := PanelContainer.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.1, 0.09, 0.08, 0.95)
	sb.border_color = col
	sb.border_width_left = 7
	sb.border_width_top = 2 if is_priority else 0
	sb.border_width_bottom = 2 if is_priority else 0
	sb.border_width_right = 2 if is_priority else 0
	sb.set_corner_radius_all(8)
	sb.set_content_margin_all(12)
	card.add_theme_stylebox_override("panel", sb)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 4)
	card.add_child(v)
	var head := HBoxContainer.new()
	var title := _label(String(q["title"]), 22)
	title.modulate = col.lightened(0.15)
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	head.add_child(title)
	var tag := _label("%s %s" % ["★".repeat(int(Quests.rarity_def(rarity)["stars"])), Quests.rarity_name(rarity)], 16)
	tag.modulate = col
	head.add_child(tag)
	v.add_child(head)
	var src := _label(String(q.get("source_line", "")), 14)
	src.modulate = Color(1, 1, 1, 0.45)
	v.add_child(src)
	var body := _label(String(q["text"]), 18)
	body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(body)
	var prog := Quests.progress_text(hero, q)
	if prog != "":
		var pl := _label(prog, 17)
		pl.modulate = Color("f0d68a")
		v.add_child(pl)
	if String(q["state"]) == "ready":
		var rh := _label("Rewards", 18)
		rh.modulate = Color("9fe08a")
		v.add_child(rh)
		for line in Quests.reward_lines(q):
			var rl := _label("•  " + line, 17)
			rl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			rl.modulate = Color("d8b8ff") if line.contains("(") else Color(1, 1, 1, 0.85)
			v.add_child(rl)
	else:
		var rw := _label(Quests.reward_text(q), 16)
		rw.modulate = Color(1, 1, 1, 0.7)
		rw.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		v.add_child(rw)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 8)
	var id := String(q["id"])
	if String(q["state"]) == "ready":
		row.add_child(_quest_button("Finish", func() -> void: Quests.collect(hero, id)))
	elif String(q["state"]) == "offered":
		row.add_child(_quest_button("Accept", func() -> void: hero.accept_quest(id)))
		row.add_child(_quest_button("Decline", func() -> void: hero.quests.decline(id)))
	elif String(q["state"]) == "active":
		var target := Quests.map_target(q)
		if target != Quests.NONE:
			row.add_child(_quest_button("Show on map", func() -> void:
				open_tab("Map")
				map_view.show_pin(target, String(q["title"]))))
		if is_priority:
			var star := _label("★ Priority", 18)
			star.modulate = Color("ffd34a")
			star.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			row.add_child(star)
		else:
			row.add_child(_quest_button("Make priority", func() -> void: hero.quests.set_priority(id)))
		row.add_child(_quest_button("Abandon", func() -> void: hero.quests.abandon(hero, id)))
	v.add_child(row)
	return card


func _quest_button(text: String, action: Callable) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size = Vector2(0, 56)
	b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	b.add_theme_font_size_override("font_size", 19)
	b.pressed.connect(action)
	return b


# --- Zoom buttons ------------------------------------------------------------------------------

func _zoom_button(glyph: String, direction: int) -> Button:
	var b := Button.new()
	b.text = glyph
	b.custom_minimum_size = Vector2(64, 64)
	b.focus_mode = Control.FOCUS_NONE
	b.add_theme_font_size_override("font_size", 34)
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.1, 0.09, 0.08, 0.72)
	sb.border_color = Color("d9b44a")
	sb.set_border_width_all(2)
	sb.set_corner_radius_all(32)
	var hot := sb.duplicate() as StyleBoxFlat
	hot.bg_color = Color(0.32, 0.27, 0.12, 0.9)
	var off := sb.duplicate() as StyleBoxFlat
	off.bg_color = Color(0.1, 0.09, 0.08, 0.4)
	off.border_color = Color(1, 1, 1, 0.25)
	b.add_theme_stylebox_override("normal", sb)
	b.add_theme_stylebox_override("hover", hot)
	b.add_theme_stylebox_override("pressed", hot)
	b.add_theme_stylebox_override("disabled", off)
	b.pressed.connect(func() -> void: zoom_step.emit(direction))
	return b


## Dims a zoom button that can't go any further.
func set_zoom_limits(can_in: bool, can_out: bool) -> void:
	_zoom_in_btn.disabled = not can_in
	_zoom_out_btn.disabled = not can_out


## "On hit: 30% chance to splash Frost (35% of the blow) on foes nearby" and kin.
static func _proc_text(p: Dictionary) -> String:
	var ch := roundi(float(p.get("chance", 0.0)) * 100.0)
	match String(p.get("kind", "")):
		"stun":
			return "On hit: %d%% chance to stun for %.1f s" % [ch, float(p.get("seconds", 1.0))]
		"splash":
			return "On hit: %d%% chance of %s splashing %d%% of the blow onto foes nearby" % [ch, String(p.get("name", "a splash")), roundi(float(p.get("pct", 0.3)) * 100.0)]
		"slow":
			return "On hit: %d%% chance to %s nearby foes (%d%% slower for %.0f s)" % [ch, String(p.get("name", "slow")).to_lower(), roundi(float(p.get("pct", 0.4)) * 100.0), float(p.get("seconds", 3.0))]
	return ""


# --- Orders (the Orders tab) ---------------------------------------------------------------------
# One order at a time: a focus (Free control, Combat, Scouting or Career) from a dropdown, then a
# sub-order from a second dropdown that starts on "Choose an order…" (nothing is picked for you;
# until one is, the hero carries on as they please). Spending, weapon and armour are dropdowns
# that start on Free control; gathering one's own materials is a checkbox.

var _orders_box: VBoxContainer
var _orders: Dictionary = {}

const ORDER_FOCI := [["", "Free control"], ["combat", "Combat"], ["scouting", "Scouting"], ["career", "Career"]]
const COLOR_PICKED := Color("d9b45a")


## Builds the Orders panel for the hero's current orders (options not yet open are greyed).
func show_orders(hero: Hero) -> void:
	if _orders_box == null:
		return
	_clear(_orders_box)
	_orders = hero.orders.to_dict()
	var avail := Orders.available(hero)
	var focus := String(_orders.get("focus", ""))
	var subs := _order_subs(avail)
	var sub := _current_sub(focus)
	# The order in force, in one line.
	var now := "Free control (your hero decides)"
	if focus != "":
		now = "%s  ›  %s" % [_title_of(ORDER_FOCI, focus), _sub_title(subs[focus], sub) if sub != "" else "choose an order below"]
	var head := _label("Current order:  " + now, 19)
	head.modulate = COLOR_PICKED
	head.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_orders_box.add_child(head)
	# 1. Focus.
	var items: Array = []
	for fd: Array in ORDER_FOCI:
		items.append([fd[0], fd[1], true])
	_dropdown("Focus", items, focus, "", func(k: String) -> void:
		_orders["focus"] = k
		_orders["combat"] = ""
		_orders["career"] = ""
		_orders["career_task"] = ""
		_orders["scouting"] = {}
		_emit_orders())
	# 2. The sub-order under it (nothing picked until the player picks).
	if focus == "":
		_note("Your hero lives their own life: needs, wishes and mood decide, with time for the tavern, friends and fishing. Pick a focus and an order: it comes before everything except staying alive and selling and banking a full bag.")
	else:
		var sub_items: Array = []
		for s: Array in subs[focus]:
			sub_items.append([s[0], String(s[1]) + ("  (%s)" % s[3] if not bool(s[2]) else ""), bool(s[2])])
		_dropdown(_title_of(ORDER_FOCI, focus) + " order", sub_items, sub, "Choose an order…", func(k: String) -> void:
			_orders["combat"] = ""
			_orders["career"] = ""
			_orders["career_task"] = ""
			_orders["scouting"] = {}
			if focus == "scouting":
				_orders["scouting"] = {k: true}
			else:
				_orders[focus] = k
			_emit_orders())
		if sub != "":
			for s: Array in subs[focus]:
				if String(s[0]) == sub:
					_note(String(s[3]))
		# A crafting career: craft, or gather the materials for the bank.
		if focus == "career" and sub in ["blacksmithing", "woodworking", "tailoring"]:
			var can_gather := sub != "tailoring"
			_dropdown("Task", [["craft", "Craft items", true],
				["gather", "Gather crafting resources" + ("" if can_gather else "  (cloth and leather are bought)"), can_gather]],
				String(_orders.get("career_task", "")), "Choose a task…", func(k: String) -> void:
					_orders["career_task"] = k
					_emit_orders())
			var task := String(_orders.get("career_task", ""))
			if task == "craft":
				_note("Crafts with what's in the bag and the bank; when that runs out, goes to gather more (never buys it).")
			elif task == "gather":
				_note("Mines (mines first, smelting there) or chops, and banks it all for the workshop. Nothing is crafted.")
			else:
				_note("No task picked: some crafting, some gathering, as the hero sees fit.")
	_orders_box.add_child(HSeparator.new())
	# 3. Spending.
	_dropdown("Spending", [["", "Free control (spends as they see fit)", true], ["home", "Home (a house, then a bigger one)", true],
		["decor", "Home upgrades (furniture, forges, looms)", true], ["horse", "Horse (a faster ride)", true], ["mule", "Pack mule (carries twice your load of resources)", true],
		["drinking", "Drinking (evenings at the tavern)", true]], _orders_pick("budget"), "", func(k: String) -> void:
			_orders["budget"] = {} if k == "" else {k: true}
			_emit_orders())
	_orders_box.add_child(HSeparator.new())
	# 4. Preferences.
	_orders_section("Preferences", "")
	_dropdown("Main hand", [["", "Free control", true], ["swords", "Swords", true], ["maces", "Maces", true], ["bows", "Bows", true], ["magic", "Magic", true]],
		String(_orders.get("weapon", "")), "", func(k: String) -> void:
			_orders["weapon"] = k
			_emit_orders())
	_dropdown("Armour", [["", "Free control", true], ["plain", "Plain clothes", true], ["light", "Light", true], ["medium", "Medium", true], ["heavy", "Heavy", true]],
		String(_orders.get("armour", "")), "", func(k: String) -> void:
			_orders["armour"] = k
			_emit_orders())
	var own := CheckBox.new()
	own.text = "Gather own resources for crafting"
	own.add_theme_font_size_override("font_size", 18)
	own.custom_minimum_size = Vector2(0, 56)
	own.focus_mode = Control.FOCUS_NONE
	own.add_theme_icon_override("checked", _box_texture(true))
	own.add_theme_icon_override("unchecked", _box_texture(false))
	own.button_pressed = bool(_orders.get("gather_own", false))
	own.toggled.connect(func(on: bool) -> void:
		_orders["gather_own"] = on
		_emit_orders())
	_orders_box.add_child(own)


## The sub-orders under each focus: [key, title, open, hint].
func _order_subs(avail: Dictionary) -> Dictionary:
	var dun := bool(avail["combat_dungeons"])
	var camps := bool(avail["combat_pois"])
	return {
		"combat": [["kill", "Kill everything", true, "Hunts whatever turns up, nearer town."],
			["dungeons", "Dungeons", dun, "Fights in, dives deep and faces the boss." if dun else "find a dungeon first"],
			["pois", "Camps & forts", camps, "Clears camps, forts and graveyards." if camps else "find a camp or fort first"]],
		"scouting": [["roam", "Free roam", true, "Wanders wherever looks interesting."], ["towns", "Towns", true, "Follows the roads to new towns."],
			["dungeons", "Dungeons", true, "Seeks out dungeon entrances."], ["mines", "Mines", true, "Seeks out mines and caves."],
			["pois", "Places", true, "Seeks out camps, forts and shrines."]],
		"career": [["blacksmithing", "Blacksmithing", true, "Mines, smelts and forges."], ["tailoring", "Tailoring", true, "Makes cloth and leather goods."],
			["woodworking", "Woodworking", true, "Fells trees, makes bows and furniture."], ["mining", "Mining", true, "Digs ore in mines and caves (and the hills)."],
			["fishing", "Fishing", true, "Fishes and sells the catch."],
			["farming", "Farming", bool(avail.get("farming", false)), "Sows, tends and harvests crops and fruit trees on its land." if bool(avail.get("farming", false)) else "own some land first"], ["trader", "Trader", false, "coming soon"]],
	}


func _current_sub(focus: String) -> String:
	if focus == "scouting":
		return _orders_pick("scouting")
	if focus in ["combat", "career"]:
		return String(_orders.get(focus, ""))
	return ""


func _title_of(list: Array, key: String) -> String:
	for e: Array in list:
		if String(e[0]) == key:
			return String(e[1])
	return key


func _sub_title(list: Array, key: String) -> String:
	return _title_of(list, key)


func _note(text: String) -> void:
	var n := _label(text, 15)
	n.modulate = Color(1, 1, 1, 0.6)
	n.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_orders_box.add_child(n)


func _emit_orders() -> void:
	orders_changed.emit(_orders.duplicate(true))


func _orders_section(title: String, hint: String) -> void:
	var row := HBoxContainer.new()
	var t := _label(title, 22)
	t.modulate = Color("f0d68a")
	row.add_child(t)
	if hint != "":
		var h := _label("  " + hint, 15)
		h.modulate = Color(1, 1, 1, 0.5)
		row.add_child(h)
	_orders_box.add_child(row)


## A labelled dropdown. items: [key, text, open]. `placeholder` (if any) is shown first, while
## nothing is picked; it can't be picked itself.
func _dropdown(title: String, items: Array, current: String, placeholder: String, on_pick: Callable) -> void:
	var col := VBoxContainer.new()
	col.add_theme_constant_override("separation", 2)
	var l := _label(title, 18)
	l.modulate = Color("f0d68a")
	col.add_child(l)
	var ob := OptionButton.new()
	ob.custom_minimum_size = Vector2(0, 60)
	ob.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	ob.add_theme_font_size_override("font_size", 19)
	ob.focus_mode = Control.FOCUS_NONE
	ob.get_popup().add_theme_font_size_override("font_size", 22)
	var keys: Array[String] = []
	if placeholder != "":
		ob.add_item(placeholder)
		ob.set_item_disabled(0, true)
		keys.append("\u0000")
	var sel := 0
	for it: Array in items:
		ob.add_item(String(it[1]))
		var i := ob.item_count - 1
		ob.set_item_disabled(i, not bool(it[2]))
		keys.append(String(it[0]))
		if String(it[0]) == current and not (placeholder != "" and current == ""):
			sel = i
	ob.selected = sel
	# Picked: gold text and border, so what's in force stands out.
	var picked := placeholder == "" or current != ""
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color("2b2620")
	sb.border_color = COLOR_PICKED if picked else Color("564b3a")
	sb.set_border_width_all(2 if picked else 1)
	sb.set_corner_radius_all(8)
	sb.content_margin_left = 14
	sb.content_margin_right = 14
	for st: String in ["normal", "hover", "pressed"]:
		ob.add_theme_stylebox_override(st, sb)
	var fc := COLOR_PICKED if picked else Color(1, 1, 1, 0.55)
	for c: String in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color"]:
		ob.add_theme_color_override(c, fc)
	ob.item_selected.connect(func(i: int) -> void:
		if keys[i] != "\u0000":
			on_pick.call(keys[i]))
	col.add_child(ob)
	_orders_box.add_child(col)


## The option picked in a one-of field ("" for none); scouting and budget are stored as {key: true}.
func _orders_pick(field: String) -> String:
	var v: Variant = _orders.get(field, "")
	if v is Dictionary:
		for k: String in v:
			if bool(v[k]):
				return k
		return ""
	return String(v)


func _button(text: String, on_press: Callable, font: int = 18, h: float = 56.0) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size = Vector2(0, h)
	b.add_theme_font_size_override("font_size", font)
	b.clip_text = true
	b.pressed.connect(on_press)
	return b


var _orders_seen := ""


## Rebuilds the Orders panel only when an option opens up or the orders change elsewhere.
func refresh_orders(hero: Hero) -> void:
	var key := str(Orders.available(hero)) + str(hero.orders.to_dict())
	if key != _orders_seen:
		_orders_seen = key
		show_orders(hero)


# --- Spells tab ------------------------------------------------------------------------------

var _spells_box: VBoxContainer


## Every spell: an icon, what it does at the hero's Magery, and Learn Spell once its scroll
## has been found (Fireball is known from the start).
func show_spells(hero: Hero) -> void:
	if _spells_box == null:
		return
	_clear(_spells_box)
	_spells_box.add_child(_label("Spells", 28))
	var magery := hero.skills.value("magery")
	var intel := float(hero.stat("int"))
	for s: Dictionary in Spells.defs():
		var id := String(s["id"])
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 14)
		var left := VBoxContainer.new()
		left.custom_minimum_size = Vector2(120, 0)
		var icon := PanelContainer.new()
		icon.custom_minimum_size = Vector2(96, 96)
		var sb := _box(Color(String(s.get("color", "8a8574"))).darkened(0.25))
		sb.border_color = Color(0.25, 0.22, 0.18)
		sb.set_border_width_all(5)
		icon.add_theme_stylebox_override("panel", sb)
		var initial := _label(String(s["name"]).left(1), 44)
		initial.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		initial.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		icon.add_child(initial)
		left.add_child(icon)
		var nm := _label(String(s["name"]), 20)
		nm.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		left.add_child(nm)
		row.add_child(left)
		var info := _label(_spell_info(id, s, magery, intel, hero), 16)
		info.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		info.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(info)
		var known := hero.known_spells.has(id)
		var state: Control
		if known:
			state = _label("Learned", 18)
			state.modulate = Color("8fd88a")
		elif hero.has_scroll(id):
			state = _button("Learn Spell", func() -> void:
				if hero.learn_spell(id):
					show_spells(hero), 18, 56)
		else:
			state = _label("Haven't Found" if magery >= float(s["magery"]) else "Needs %d%% Magery" % int(s["magery"]), 16)
			state.modulate = Color(1, 1, 1, 0.5)
		state.custom_minimum_size = Vector2(150, 0)
		state.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		row.add_child(state)
		_spells_box.add_child(row)
		_spells_box.add_child(HSeparator.new())
	var gd := Spells.glow_def()
	_other_spell("Glow", Color(String(gd["orb"])), "%s\nMana %d" % [gd["text"], int(gd["mana"])], "Learned" if hero.glow_known else "Haven't Found")
	var td := Spells.teleport_def()
	_other_spell("Blink", Color("9a86ff"), "%s\nMana %d · Magery %d%%" % [td["text"], ceili(Spells.teleport_mana(magery)), int(td["magery"])], "Learned" if Spells.can_teleport_at(magery) else "Needs %d%% Magery" % int(td["magery"]))


## A row of the Spells tab for Glow and Blink, which the hero casts by itself.
func _other_spell(title: String, color: Color, text: String, state_text: String) -> void:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 14)
	var left := VBoxContainer.new()
	left.custom_minimum_size = Vector2(120, 0)
	var icon := PanelContainer.new()
	icon.custom_minimum_size = Vector2(96, 96)
	var sb := _box(color.darkened(0.25))
	sb.border_color = Color(0.25, 0.22, 0.18)
	sb.set_border_width_all(5)
	icon.add_theme_stylebox_override("panel", sb)
	for l: Label in [_label(title.left(1), 44), _label(title, 20)]:
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		(icon as Control if icon.get_child_count() == 0 else left as Control).add_child(l)
	left.add_child(icon)
	left.move_child(icon, 0)
	row.add_child(left)
	var info := _label(text, 16)
	info.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	info.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(info)
	var state := _label(state_text, 18 if state_text == "Learned" else 16)
	state.modulate = Color("8fd88a") if state_text == "Learned" else Color(1, 1, 1, 0.5)
	state.custom_minimum_size = Vector2(150, 0)
	state.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(state)
	_spells_box.add_child(row)
	_spells_box.add_child(HSeparator.new())


func _spell_info(id: String, s: Dictionary, magery: float, intel: float, hero: Hero) -> String:
	var m := maxf(magery, float(s["magery"]))  # (shown as it would be once usable)
	var parts: Array[String] = [String(s.get("text", ""))]
	match Spells.kind_of(id):
		"damage", "hex":
			var r := Spells.damage_range(id, m, intel)
			parts.append("Damage %d-%d%s" % [roundi(r[0]), roundi(r[1]), (" to up to %d foes" % Spells.targets(id)) if Spells.targets(id) > 1 else ""])
			if s.has("seconds"):
				parts.append("Over %d s" % int(s["seconds"]))
		"dot", "wall":
			parts.append("%.0f damage a second for %d s" % [float(Spells.at_magery(id, "dps", m)), int(s.get("seconds", 0))])
		"arc", "line":
			var r3 := Spells.damage_range(id, m, intel)
			parts.append("Damage %d-%d to every foe %s" % [roundi(r3[0]), roundi(r3[1]), "within %.0f tiles in front" % float(s["reach"]) if Spells.kind_of(id) == "arc" else "on a strip %.0f tiles long and %.0f wide" % [float(s["reach"]), float(s["wide"])]])
			if s.has("slow"):
				parts.append("Slows by %d%% for %d s; the ice lies for %d s" % [roundi(float(s["slow"]) * 100.0), int(s["slow_seconds"]), int(s["ice_seconds"])])
		"nova":
			var r2: Array = Spells.at_magery(id, "damage", m)
			parts.append("Damage %d-%d within %.0f tiles" % [int(r2[0]), int(r2[1]), float(Spells.at_magery(id, "radius", m))])
		"knock":
			parts.append("Pushes foes %d tiles within %.0f" % [int(Spells.at_magery(id, "push", m)), float(s.get("radius", 0))])
		"armor":
			parts.append("%d%% less damage for %d s" % [roundi(float(Spells.at_magery(id, "dr", m)) * 100.0), int(Spells.at_magery(id, "seconds", m))])
		"heal":
			var h: Array = Spells.at_magery(id, "heal", m)
			parts.append("Heals %d-%d" % [int(h[0]), int(h[1])])
	parts.append("Mana %d · Cast %.1f s · Magery %d%%" % [ceili(Spells.mana_cost(id, m)), Spells.cast_seconds(id, hero.skills.value("arcane_lore")), int(s["magery"])])
	return "\n".join(parts)


# --- Notices the player must close (a Spell Scroll found...) ----------------------------------

var _notices: Array = []  # [title, text] waiting their turn
var _notice_panel: Control
var _notice_title: Label
var _notice_text: Label


## Shows a notice that stays until Close is tapped; waits behind the catch-up screen and the
## "While you were away" summary, and behind any notice already showing.
func show_notice(title: String, text: String) -> void:
	_notices.append([title, text])
	_next_notice()


func _next_notice() -> void:
	if _notices.is_empty():
		return
	if (_notice_panel != null and _notice_panel.visible) or (_away_panel != null and _away_panel.visible) or (_catch_up_panel != null and _catch_up_panel.visible):
		return
	if _notice_panel == null:
		_notice_panel = Control.new()
		_notice_panel.set_anchors_preset(Control.PRESET_FULL_RECT)
		_notice_panel.mouse_filter = Control.MOUSE_FILTER_STOP
		var dim := ColorRect.new()
		dim.color = Color(0, 0, 0, 0.45)
		dim.set_anchors_preset(Control.PRESET_FULL_RECT)
		dim.mouse_filter = Control.MOUSE_FILTER_IGNORE
		_notice_panel.add_child(dim)
		var card := PanelContainer.new()
		card.anchor_right = 1.0
		card.anchor_top = 0.2
		card.anchor_bottom = 0.2
		card.offset_left = 40
		card.offset_right = -40
		var sb := _box(Color(0.08, 0.07, 0.05, 0.97))
		sb.border_color = Color("d9b44a")
		sb.set_border_width_all(3)
		sb.set_corner_radius_all(10)
		sb.set_content_margin_all(20)
		card.add_theme_stylebox_override("panel", sb)
		var col := VBoxContainer.new()
		col.add_theme_constant_override("separation", 12)
		card.add_child(col)
		_notice_title = _label("", 28)
		_notice_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		_notice_title.modulate = Color("f0d68a")
		col.add_child(_notice_title)
		_notice_text = _label("", 20)
		_notice_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		_notice_text.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		col.add_child(_notice_text)
		col.add_child(_button("Close", func() -> void:
			_notice_panel.visible = false
			_next_notice(), 20))
		_notice_panel.add_child(card)
		get_child(0).add_child(_notice_panel)
	var n: Array = _notices.pop_front()
	_notice_title.text = String(n[0])
	_notice_text.text = String(n[1])
	_notice_panel.visible = true
	_notice_panel.move_to_front()
