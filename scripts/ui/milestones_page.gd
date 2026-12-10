class_name MilestonesPage
extends RefCounted
## The HUD's Milestones tab: the angler trophies and the catch book (every fish by water kind).
## `build` fills a container from `Hero.fish_milestones()`; tapping a card calls `on_pick(id)` and
## the HUD rebuilds the page with that fish shown in the detail panel.

const GOLD := Color("f0c24a")
const CARD_SIZE := Vector2(0, 112)
const KIND_NAMES := {"ocean": "Ocean", "deep_ocean": "Deep ocean", "river": "River", "lake": "Lake", "oasis": "Oasis", "marsh": "Marsh"}
const TROPHIES := [["master_angler", "Master Angler", "Catch all normal fish", "normal"],
	["legendary_angler", "Legendary Angler", "Catch all super rare fish", "super"]]


static func build(box: Container, ms: Dictionary, selected: String, on_pick: Callable) -> void:
	box.add_child(_label("Milestones", 28))
	box.add_child(_label("Trophies", 22))
	var earned: Array = ms.get("trophies", [])
	for t: Array in TROPHIES:
		var have := earned.has(t[0])
		var key := String(t[3])
		var row := PanelContainer.new()
		row.name = "Trophy_" + String(t[0])
		row.custom_minimum_size = Vector2(0, 84)
		row.add_theme_stylebox_override("panel", _style(Color(0.30, 0.24, 0.08) if have else Color(0.17, 0.16, 0.15), GOLD if have else Color(0.3, 0.3, 0.3)))
		var col := VBoxContainer.new()
		col.add_theme_constant_override("separation", 0)
		row.add_child(col)
		col.add_child(_label("%s%s" % [t[1], "  - earned" if have else "  - locked"], 22, GOLD if have else Color(0.75, 0.75, 0.75)))
		col.add_child(_label("%s: %d/%d" % [t[2], int(ms.get(key + "_caught", 0)), int(ms.get(key + "_total", 0))], 17, Color(1, 1, 1, 0.7)))
		box.add_child(row)

	var kinds: Dictionary = ms.get("kinds", {})
	var pick := {}
	for kind: String in Fishing.KINDS:
		var list: Array = kinds.get(kind, [])
		var got := 0
		for f: Dictionary in list:
			if bool(f["caught"]):
				got += 1
			if String(f["id"]) == selected:
				pick = f
		var head := _label("%s  %d/%d" % [KIND_NAMES.get(kind, kind), got, list.size()], 22)
		head.name = "Kind_" + kind
		box.add_child(head)
		var grid := GridContainer.new()
		grid.columns = 2
		grid.add_theme_constant_override("h_separation", 8)
		grid.add_theme_constant_override("v_separation", 8)
		for f: Dictionary in list:
			grid.add_child(_card(f, String(f["id"]) == selected, on_pick))
		box.add_child(grid)
	if not pick.is_empty():
		box.add_child(_detail(pick))
		box.move_child(box.get_child(box.get_child_count() - 1), 1)  # (under the title, always in view)


static func _card(f: Dictionary, selected: bool, on_pick: Callable) -> Button:
	var caught := bool(f["caught"])
	var rare := bool(f["super_rare"])
	var b := Button.new()
	b.name = "Fish_" + String(f["id"])
	b.custom_minimum_size = CARD_SIZE
	b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	b.focus_mode = Control.FOCUS_NONE
	var edge := GOLD if rare else (Color(0.9, 0.9, 0.9) if selected else Color(0.32, 0.30, 0.27))
	for state: String in ["normal", "hover", "pressed", "focus"]:
		b.add_theme_stylebox_override(state, _style(Color(0.22, 0.19, 0.12) if rare else Color(0.17, 0.16, 0.15), edge, 3 if (rare or selected) else 1))
	b.pressed.connect(func() -> void: on_pick.call(String(f["id"])))
	var row := HBoxContainer.new()
	row.set_anchors_preset(Control.PRESET_FULL_RECT)
	row.offset_left = 8
	row.offset_right = -8
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_theme_constant_override("separation", 8)
	b.add_child(row)
	var pic := TextureRect.new()
	pic.name = "Icon"
	pic.texture = ItemIcons.icon(String(f["id"]))
	pic.custom_minimum_size = Vector2(80, 80)
	pic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	pic.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	pic.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	pic.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if not caught:
		pic.modulate = Color(0, 0, 0, 0.85)  # a silhouette
	row.add_child(pic)
	var col := VBoxContainer.new()
	col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	col.alignment = BoxContainer.ALIGNMENT_CENTER
	col.mouse_filter = Control.MOUSE_FILTER_IGNORE
	col.add_theme_constant_override("separation", -2)
	var name_l := _label(String(f["name"]) if caught else "?", 18, GOLD if rare else Color.WHITE)
	name_l.name = "Name"
	name_l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	col.add_child(name_l)
	var cnt := _label("Caught x%d" % int(f["count"]) if caught else "Not caught", 15, Color(1, 1, 1, 0.65))
	cnt.name = "Count"
	col.add_child(cnt)
	if rare:
		col.add_child(_label("* Super rare *", 14, GOLD))
	row.add_child(col)
	return b


static func _detail(f: Dictionary) -> Control:
	var def := Fishing.fish_def(String(f["id"]))
	var caught := bool(f["caught"])
	var rare := bool(f["super_rare"])
	var p := PanelContainer.new()
	p.name = "Detail"
	p.add_theme_stylebox_override("panel", _style(Color(0.20, 0.18, 0.14), GOLD if rare else Color(0.8, 0.8, 0.8), 3))
	var col := VBoxContainer.new()
	col.add_theme_constant_override("separation", 2)
	p.add_child(col)
	col.add_child(_label(String(f["name"]) if caught else "??? (not caught yet)", 24, GOLD if rare else Color.WHITE))
	col.add_child(_label("Value: %d gold" % int(def.get("value", 0)) if caught else "Value: ?", 18))
	col.add_child(_label("Lives in: %s water" % KIND_NAMES.get(String(def.get("kind", "")), "?"), 18))
	var need := "Fishing skill above 100 (with gear)" if rare else ("Fishing skill %d" % int(def.get("unlock", 0)))
	col.add_child(_label("Needs: " + need, 18))
	col.add_child(_label("Caught: %d" % int(f["count"]), 18))
	return p


static func _label(text: String, size: int, color: Color = Color.WHITE) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


static func _style(fill: Color, edge: Color, width: int = 2) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = fill
	sb.border_color = edge
	sb.set_border_width_all(width)
	sb.set_corner_radius_all(8)
	sb.content_margin_left = 14
	sb.content_margin_right = 14
	sb.content_margin_top = 8
	sb.content_margin_bottom = 8
	return sb
