extends Control
## Main menu: title (Continue / Characters / New Character), the character list (play
## or delete a saved character), and character creation (name, class or custom skills,
## Strength/Dexterity/Intelligence, personality preview). Built in code, portrait.

const GOLD := Color("f0d68a")
const DIM := Color(1, 1, 1, 0.65)

var _page: Control
var _chars: Array[Dictionary] = []

# Creation state.
var _name_edit: LineEdit
var _female := false
var _features := {}  # hair_style, hair_color, skin_color ("" or missing: as drawn)
var _features_box: VBoxContainer
var _class_id := ""
var _custom: Dictionary = {}  # skill -> points
var _stats: Dictionary = {}
var _seed := 0
var _class_info: Label
var _custom_box: VBoxContainer
var _stats_box: VBoxContainer
var _traits_label: Label
var _begin: Button
var _class_buttons: Dictionary = {}
var _pending_delete := ""


func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	var bg := ColorRect.new()
	bg.color = Color("14110e")
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(bg)
	# A scene from the game behind the menu, slightly zoomed, with wind in the grass and trees.
	if ResourceLoader.exists("res://assets/rendered/menu_bg.png"):
		var scene := TextureRect.new()
		scene.texture = load("res://assets/rendered/menu_bg.png")
		scene.set_anchors_preset(Control.PRESET_FULL_RECT)
		scene.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		scene.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
		scene.mouse_filter = Control.MOUSE_FILTER_IGNORE
		var mat := ShaderMaterial.new()
		mat.shader = load("res://shaders/menu_wind.gdshader")
		scene.material = mat
		add_child(scene)
	_show_title()
	for a in OS.get_cmdline_user_args():
		if a == "--menu=create":
			_show_create()
		elif a == "--menu=characters":
			_show_characters()


func _session() -> Node:
	return get_node("/root/Session")


func _clear_page() -> void:
	if _page != null:
		_page.queue_free()
	var margin := MarginContainer.new()
	margin.set_anchors_preset(Control.PRESET_FULL_RECT)
	for side in ["left", "right"]:
		margin.add_theme_constant_override("margin_" + side, 36)
	margin.add_theme_constant_override("margin_top", 60)
	margin.add_theme_constant_override("margin_bottom", 40)
	add_child(margin)
	_page = margin


func _label(text: String, font_size: int, color: Color = Color.WHITE) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", font_size)
	l.add_theme_color_override("font_color", color)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	return l


func _button(text: String, on_press: Callable, font_size: int = 28, height: int = 92) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size = Vector2(0, height)
	b.add_theme_font_size_override("font_size", font_size)
	b.pressed.connect(on_press)
	return b


func _small(text: String, on_press: Callable) -> Button:
	var b := _button(text, on_press, 24, 64)
	b.custom_minimum_size.x = 76
	return b


# --- Title -----------------------------------------------------------------------------

func _show_title() -> void:
	_clear_page()
	_chars = _session().characters()
	var col := VBoxContainer.new()
	col.add_theme_constant_override("separation", 22)
	col.alignment = BoxContainer.ALIGNMENT_CENTER
	_page.add_child(col)
	var title := _label("IDLE REALM", 76, GOLD)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	col.add_child(title)
	var tag := _label("A hero with a mind of their own.", 24, DIM)
	tag.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	col.add_child(tag)
	col.add_child(Control.new())
	if not _chars.is_empty():
		var last: Dictionary = _chars[0]
		_session().prefetch(last["path"])  # the world for "Continue" is made while the menu is open
		col.add_child(_button("Continue as %s" % last["name"], func() -> void: _session().play(last["path"]), 30))
		col.add_child(_button("Characters (%d)" % _chars.size(), _show_characters))
	col.add_child(_button("New Character", _show_create))
	if not OS.has_feature("mobile"):
		col.add_child(_button("Quit", func() -> void: get_tree().quit()))
	var credit := _label("Skunk Season Games", 18, Color(1, 1, 1, 0.35))
	credit.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	col.add_child(credit)
	var ver := _label("Version %s" % String(ProjectSettings.get_setting("application/config/version", "")), 18, Color(1, 1, 1, 0.35))
	ver.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	col.add_child(ver)


# --- Character list --------------------------------------------------------------------

func _show_characters() -> void:
	_clear_page()
	_chars = _session().characters()
	var outer := VBoxContainer.new()
	outer.add_theme_constant_override("separation", 16)
	_page.add_child(outer)
	outer.add_child(_label("Your characters", 40, GOLD))
	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	outer.add_child(scroll)
	WideScroll.widen(scroll)
	var list := VBoxContainer.new()
	list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	list.add_theme_constant_override("separation", 14)
	scroll.add_child(list)
	for c in _chars:
		list.add_child(_character_card(c))
	if _chars.is_empty():
		list.add_child(_label("No characters yet.", 24, DIM))
	outer.add_child(_button("New Character", _show_create))
	outer.add_child(_button("Back", _show_title, 24, 72))


func _character_card(c: Dictionary) -> Control:
	var panel := PanelContainer.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.2, 0.17, 0.13)
	sb.set_corner_radius_all(10)
	sb.set_content_margin_all(16)
	panel.add_theme_stylebox_override("panel", sb)
	var col := VBoxContainer.new()
	col.add_theme_constant_override("separation", 6)
	panel.add_child(col)
	var cls := Archetypes.display_name(String(c["archetype"])) if String(c["archetype"]) != "" else "Adventurer"
	col.add_child(_label("%s the %s" % [c["name"], cls], 30, GOLD))
	var st: Dictionary = c.get("stats", {})
	var line := "Skills %.1f%%" % float(c["skill_total"])
	if not st.is_empty():
		line += " · Str %d  Dex %d  Int %d" % [int(st.get("str", 0)), int(st.get("dex", 0)), int(st.get("int", 0))]
	col.add_child(_label(line, 20, DIM))
	var more := "%d gold" % int(c["gold"])
	if String(c["house"]) != "":
		more += " · lives in a %s" % c["house"]
	more += " · played %s" % _ago(float(c["saved_at"]))
	col.add_child(_label(more, 20, DIM))
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)
	var play := _button("Play", func() -> void: _session().play(c["path"]), 26, 72)
	play.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(play)
	var del_text := "Tap again to delete" if _pending_delete == c["path"] else "Delete"
	var del := _button(del_text, func() -> void: _delete(c["path"]), 22, 72)
	del.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(del)
	col.add_child(row)
	return panel


func _delete(path: String) -> void:
	if _pending_delete == path:
		_session().delete_character(path)
		_pending_delete = ""
	else:
		_pending_delete = path
	_show_characters()


func _ago(unix: float) -> String:
	var s := int(Time.get_unix_time_from_system() - unix)
	if s < 120:
		return "just now"
	if s < 7200:
		return "%d min ago" % (s / 60)
	if s < 172800:
		return "%d h ago" % (s / 3600)
	return "%d days ago" % (s / 86400)


# --- Character creation ----------------------------------------------------------------

func _show_create() -> void:
	_session().prefetch("")  # (a new hero: the world made ahead for "Continue" is not wanted; it starts again on Back)
	_clear_page()
	_class_id = Archetypes.default_id()
	_female = false
	_features = {}
	_custom = {}
	_seed = randi_range(1, 2_000_000_000)
	_session().prefetch(_session().seed_key(_seed))  # (this world is made while a name and a class are picked)
	_stats = (Archetypes.get_def(_class_id).get("stats", Attributes.defaults()) as Dictionary).duplicate()
	var outer := VBoxContainer.new()
	outer.add_theme_constant_override("separation", 12)
	_page.add_child(outer)
	outer.add_child(_label("New character", 40, GOLD))
	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	outer.add_child(scroll)
	WideScroll.widen(scroll)
	var col := VBoxContainer.new()
	col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	col.add_theme_constant_override("separation", 14)
	scroll.add_child(col)

	# Name.
	col.add_child(_label("Name", 26))
	var name_row := HBoxContainer.new()
	_name_edit = LineEdit.new()
	_name_edit.max_length = 20
	_name_edit.text = _random_name()
	_name_edit.custom_minimum_size = Vector2(0, 72)
	_name_edit.add_theme_font_size_override("font_size", 28)
	_name_edit.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_name_edit.text_changed.connect(func(_t: String) -> void: _refresh_create())
	name_row.add_child(_name_edit)
	name_row.add_child(_button("Random", func() -> void:
		_name_edit.text = _random_name()
		_refresh_create(), 22, 72))
	col.add_child(name_row)

	# Build (the look of the hero).
	col.add_child(_label("Build", 26))
	var sex_row := HBoxContainer.new()
	sex_row.add_theme_constant_override("separation", 8)
	var preview := Control.new()
	preview.custom_minimum_size = Vector2(0, 250)
	preview.draw.connect(func() -> void: _draw_preview(preview))
	col.add_child(preview)
	_features_box = VBoxContainer.new()
	_features_box.add_theme_constant_override("separation", 8)
	var sex_buttons: Array[Button] = []
	for label: String in ["Male", "Female"]:
		var b := _button(label, func() -> void:
			_female = label == "Female"
			for sb in sex_buttons:
				sb.button_pressed = (sb.text == "Female") == _female
			_fill_features(preview)
			preview.queue_redraw(), 24, 72)
		b.toggle_mode = true
		b.button_pressed = (label == "Female") == _female
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		sex_buttons.append(b)
		sex_row.add_child(b)
	col.add_child(sex_row)
	col.add_child(_features_box)
	_fill_features(preview)

	# Class.
	col.add_child(_label("Class", 26))
	var grid := GridContainer.new()
	grid.columns = 3
	grid.add_theme_constant_override("h_separation", 8)
	grid.add_theme_constant_override("v_separation", 8)
	col.add_child(grid)
	_class_buttons.clear()
	var ids: Array[String] = []
	for a: Dictionary in Archetypes.all():
		ids.append(String(a["id"]))
	ids.append(Archetypes.CUSTOM)
	var group := ButtonGroup.new()
	for id in ids:
		var b := _button(Archetypes.display_name(id), func() -> void: _pick_class(id), 22, 70)
		b.toggle_mode = true
		b.button_group = group
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		grid.add_child(b)
		_class_buttons[id] = b
	_class_info = _label("", 20, DIM)
	col.add_child(_class_info)
	_custom_box = VBoxContainer.new()
	_custom_box.add_theme_constant_override("separation", 8)
	col.add_child(_custom_box)

	# Stats.
	col.add_child(_label("Strength, Dexterity, Intelligence", 26))
	_stats_box = VBoxContainer.new()
	col.add_child(_stats_box)

	# Personality.
	col.add_child(_label("Personality", 26))
	_traits_label = _label("", 20, DIM)
	col.add_child(_traits_label)
	col.add_child(_button("Roll a different personality", func() -> void:
		_seed = randi_range(1, 2_000_000_000)
		_session().prefetch(_session().seed_key(_seed))
		_refresh_create(), 22, 64))
	var note := _label("Each character gets their own world.", 18, Color(1, 1, 1, 0.4))
	col.add_child(note)

	_begin = _button("Begin the adventure", _begin_game, 30)
	outer.add_child(_begin)
	outer.add_child(_button("Back", _show_title, 24, 64))
	(_class_buttons[_class_id] as Button).button_pressed = true
	_refresh_create()


## Hair style, hair colour and skin choices for the chosen build.
func _fill_features(preview: Control) -> void:
	for c in _features_box.get_children():
		_features_box.remove_child(c)
		c.queue_free()
	var style_grid := GridContainer.new()
	style_grid.columns = 2
	style_grid.add_theme_constant_override("h_separation", 8)
	style_grid.add_theme_constant_override("v_separation", 8)
	var group := ButtonGroup.new()
	var styles := HeroLook.styles(_female)
	var chosen := HeroLook.style_layer(_female, String(_features.get("hair_style", "")))
	for s: Dictionary in styles:
		var id := String(s["id"])
		if not HeroSprites.has_layer(HeroLook.style_layer(_female, id)):
			continue
		var b := _button(String(s["name"]), func() -> void:
			_features["hair_style"] = id
			preview.queue_redraw(), 22, 70)
		b.toggle_mode = true
		b.button_group = group
		b.button_pressed = HeroLook.style_layer(_female, id) == chosen
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		style_grid.add_child(b)
	var offered := HeroLook.outfits(_female) if HeroLook.is_meshy(_female) else []
	if not offered.is_empty():  # the outfit worn from the start (Meshy hero; gear.json outfit_pieces)
		var outfit_grid := GridContainer.new()
		outfit_grid.columns = 3
		outfit_grid.add_theme_constant_override("h_separation", 8)
		outfit_grid.add_theme_constant_override("v_separation", 8)
		var ogroup := ButtonGroup.new()
		var current := String(_features.get("outfit", ""))
		if not offered.any(func(o: Dictionary) -> bool: return String(o["id"]) == current):
			current = String((offered[0] as Dictionary)["id"])
			_features["outfit"] = current
		for o: Dictionary in offered:
			var oid := String(o["id"])
			var ob := _button(String(o["name"]), func() -> void:
				_features["outfit"] = oid
				preview.queue_redraw(), 22, 64)
			ob.toggle_mode = true
			ob.button_group = ogroup
			ob.button_pressed = oid == current
			ob.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			outfit_grid.add_child(ob)
		_features_box.add_child(_label("Outfit", 26))
		_features_box.add_child(outfit_grid)
	_features_box.add_child(_label("Hair", 26))
	_features_box.add_child(style_grid)
	_features_box.add_child(_swatches("hair_color", PeopleLook.data()["hair_colors"], preview))
	_features_box.add_child(_label("Skin", 26))
	_features_box.add_child(_swatches("skin_color", PeopleLook.data()["skin_colors"], preview))
	_tint_preview(preview)


## A row of colours to tap; the first is the art as it is drawn.
func _swatches(key: String, colors: Array, preview: Control) -> HBoxContainer:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 8)
	var group := ButtonGroup.new()
	for i in colors.size():
		var value := String(colors[i]) if i > 0 else ""
		var b := _button("", func() -> void:
			_features[key] = value
			_tint_preview(preview), 22, 70)
		b.toggle_mode = true
		b.button_group = group
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		for state: String in ["normal", "hover", "pressed", "hover_pressed", "focus"]:
			var box := StyleBoxFlat.new()
			box.bg_color = Color(String(colors[i]))
			box.set_corner_radius_all(8)
			box.set_border_width_all(5 if state.contains("pressed") else 2)
			box.border_color = Color("f4e2b0") if state.contains("pressed") else Color(0, 0, 0, 0.5)
			b.add_theme_stylebox_override(state, StyleBoxEmpty.new() if state == "focus" else box)
		b.button_pressed = String(_features.get(key, "")) == value
		row.add_child(b)
	return row


func _tint_preview(preview: Control) -> void:
	var tints := {}
	for pair: Array in [["skin", "skin_color"], ["hair", "hair_color"]]:
		if String(_features.get(pair[1], "")) != "":
			tints[pair[0]] = [Color(String(_features[pair[1]]))]
	HeroSprites.set_tints(preview, tints)
	preview.queue_redraw()


## The chosen build in the class's starting clothes, facing the viewer.
func _draw_preview(c: Control) -> void:
	var def := Archetypes.resolve({"archetype": _class_id, "skills": _custom})
	var eq := Archetypes.look_equipment(def)
	if HeroLook.is_meshy(_female) and String(_features.get("outfit", "")) != "":
		eq = HeroLook.dress(eq, String(_features["outfit"]), _female)
	var frames := HeroSprites.build_cached(HeroLook.layers(eq, _female, "", HeroSprites.has_layer, String(_features.get("hair_style", ""))), "", HeroSprites.WALK_ONLY_COLUMNS)
	if not frames.has_animation("stance_s"):
		return
	var at := frames.get_frame_texture("stance_s", 0) as AtlasTexture
	c.draw_rect(Rect2(Vector2.ZERO, c.size), Color(0.16, 0.13, 0.1, 0.85))
	var k := (c.size.y - 20.0) / at.region.size.y
	var drawn := at.region.size * k
	c.draw_texture_rect_region(at.atlas, Rect2((c.size - drawn) / 2.0, drawn), at.region)


func _pick_class(id: String) -> void:
	_class_id = id
	if id != Archetypes.CUSTOM:
		_stats = (Archetypes.get_def(id).get("stats", Attributes.defaults()) as Dictionary).duplicate()
	_refresh_create()


func _refresh_create() -> void:
	var def := Archetypes.resolve({"archetype": _class_id, "skills": _custom})
	if _class_id == Archetypes.CUSTOM:
		_class_info.text = "Pick %d skills and split %d%% between them. You start with the tools and weapons they need.\nStarts with: %s" % [
			int(Archetypes.custom_rules().get("skills_count", 3)), Archetypes.skill_total(),
			Archetypes.kit_text(def) if not _custom.is_empty() else "(pick skills first)"]
	else:
		_class_info.text = "%s\nSkills: %s\nStarts with: %s" % [def.get("text", ""), Archetypes.skills_text(def), Archetypes.kit_text(def)]
	_fill_custom()
	_fill_stats()
	var r := RandomNumberGenerator.new()
	r.seed = _seed
	var p := Personality.roll(r)
	_traits_label.text = "\n".join(p.traits.map(func(t: Dictionary) -> String: return "%s (%s): %s" % [t["name"], t["intensity"], t["text"]]))
	var ok := _name_edit.text.strip_edges() != ""
	if _class_id == Archetypes.CUSTOM:
		ok = ok and Archetypes.valid_custom(_custom)
	_begin.disabled = not ok


func _fill_custom() -> void:
	for c in _custom_box.get_children():
		c.queue_free()
	_custom_box.visible = _class_id == Archetypes.CUSTOM
	if not _custom_box.visible:
		return
	var rules := Archetypes.custom_rules()
	var used := 0
	for s: String in _custom:
		used += int(_custom[s])
	_custom_box.add_child(_label("Points left: %d%%" % (Archetypes.skill_total() - used), 22, GOLD))
	for s: String in _custom:
		var row := HBoxContainer.new()
		var l := _label("%s  %d%%" % [Skills.display_name(s), int(_custom[s])], 22)
		l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(l)
		row.add_child(_small("−", func() -> void: _custom_step(s, -int(rules.get("step", 5)))))
		row.add_child(_small("+", func() -> void: _custom_step(s, int(rules.get("step", 5)))))
		_custom_box.add_child(row)
	var grid := GridContainer.new()
	grid.columns = 3
	grid.add_theme_constant_override("h_separation", 6)
	grid.add_theme_constant_override("v_separation", 6)
	for s: String in Archetypes.custom_choices():
		var b := _button(Skills.display_name(s), func() -> void: _custom_toggle(s), 18, 56)
		b.toggle_mode = true
		b.button_pressed = _custom.has(s)
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		grid.add_child(b)
	_custom_box.add_child(grid)


func _custom_toggle(s: String) -> void:
	var rules := Archetypes.custom_rules()
	if _custom.has(s):
		_custom.erase(s)
	elif _custom.size() < int(rules.get("skills_count", 3)):
		var used := 0
		for k: String in _custom:
			used += int(_custom[k])
		_custom[s] = clampi(Archetypes.skill_total() - used, 0, int(rules.get("step", 5)) * 2)
		if int(_custom[s]) == 0:
			_custom[s] = int(rules.get("step", 5))
	_refresh_create.call_deferred()


func _custom_step(s: String, delta: int) -> void:
	var rules := Archetypes.custom_rules()
	var used := 0
	for k: String in _custom:
		used += int(_custom[k])
	var v := int(_custom[s]) + delta
	if delta > 0 and used + delta > Archetypes.skill_total():
		return
	_custom[s] = clampi(v, int(rules.get("step", 5)), int(rules.get("max_each", 50)))
	_refresh_create.call_deferred()


func _fill_stats() -> void:
	for c in _stats_box.get_children():
		c.queue_free()
	var d := Attributes.data()
	for k in Attributes.KEYS:
		var row := HBoxContainer.new()
		var l := _label("%s  %d" % [Attributes.NAMES[k], int(_stats[k])], 24)
		l.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(l)
		row.add_child(_small("−", func() -> void: _stat_step(k, -5)))
		row.add_child(_small("+", func() -> void: _stat_step(k, 5)))
		_stats_box.add_child(row)
	var hp := float(d.get("hp_base", 50)) + float(d.get("hp_per_str", 0.5)) * int(_stats["str"])
	var carry := float(d.get("carry_base", 50)) + float(d.get("carry_per_str", 3.5)) * int(_stats["str"])
	_stats_box.add_child(_label("Health %d · Carry %d stones · Stamina %d · Mana %d   (total %d, each %d-%d)" % [
		roundi(hp), roundi(carry), int(_stats["dex"]), int(_stats["int"]), int(d.get("start_total", 80)),
		int(d.get("start_min", 10)), int(d.get("start_max", 60))], 18, DIM))


## Moves points between stats: raising one lowers the others (total stays 80).
func _stat_step(k: String, delta: int) -> void:
	var d := Attributes.data()
	var lo := int(d.get("start_min", 10))
	var hi := int(d.get("start_max", 60))
	var v := clampi(int(_stats[k]) + delta, lo, hi)
	var moved := v - int(_stats[k])
	if moved == 0:
		return
	var others: Array[String] = []
	for o in Attributes.KEYS:
		if o != k:
			others.append(o)
	# Take from (or give to) whichever other stat has the most room.
	others.sort_custom(func(a: String, b: String) -> bool:
		return int(_stats[a]) > int(_stats[b]) if moved > 0 else int(_stats[a]) < int(_stats[b]))
	var left := moved
	for o in others:
		var can := (int(_stats[o]) - lo) if left > 0 else (hi - int(_stats[o]))
		var take := mini(absi(left), can)
		_stats[o] = int(_stats[o]) - take * signi(left)
		left -= take * signi(left)
		if left == 0:
			break
	_stats[k] = int(_stats[k]) + (moved - left)
	_refresh_create.call_deferred()


func _random_name() -> String:
	var names: Array = GameData.load_json("res://data/hero.json").get("names", ["Hero"])
	return String(names[randi_range(0, names.size() - 1)])


func _begin_game() -> void:
	var spec := {"name": _name_edit.text.strip_edges(), "archetype": _class_id, "stats": _stats.duplicate(), "seed": _seed, "female": _female}
	spec.merge(_features)
	if _class_id == Archetypes.CUSTOM:
		spec["skills"] = _custom.duplicate()
	_session().start_new(spec)
