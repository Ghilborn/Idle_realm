extends SceneTree
## A mock-up sheet of the ore ladder: each ore, its ingot and a crafted longsword and armour in
## the metal's colour. Run with a window (it renders), e.g.
##   Godot --path . --script res://tools/ore_mockup.gd --resolution 900x1400 --write-movie out.png --quit-after 10

const ORES := [
	["Dull Copper", "7e6a4c", ""], ["Copper", "b87333", ""], ["Iron", "6e6c6a", ""], ["Silver", "b4bcc6", ""],
	["Gold", "d9b13b", ""], ["Valorite", "2a4fb8", ""], ["Verite", "4f8a2e", ""], ["Mithril", "5f9cb4", ""],
	["Shadow", "34343a", ""], ["Platinum", "e2d4aa", ""], ["Adamantium", "8e2424", ""], ["Lava", "7a0a00", "ffe14a"],
	["Snow", "a9c4e8", "ffffff"],
]


func _init() -> void:
	var bg := ColorRect.new()
	bg.color = Color("1e1b17")
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.add_child(bg)
	var page := VBoxContainer.new()
	page.position = Vector2(24, 16)
	root.add_child(page)
	var cols := HBoxContainer.new()
	cols.add_theme_constant_override("separation", 40)
	var left := VBoxContainer.new()
	var right := VBoxContainer.new()
	cols.add_child(left)
	cols.add_child(right)
	var col := page
	var title := Label.new()
	title.text = "Ore ladder: ore  ·  ingot  ·  longsword  ·  armour"
	title.add_theme_font_size_override("font_size", 20)
	title.add_theme_color_override("font_color", Color("f0d68a"))
	col.add_child(title)
	var dir := "res://assets/rendered/items/"
	var ore_tex: Texture2D = load(dir + "iron_ore.png")
	var ingot_tex: Texture2D = load(dir + "iron_ingot.png")
	var sword_tex: Texture2D = load(dir + "longsword.png")
	var armor_tex: Texture2D = load(dir + "steel_armor.png")
	page.add_child(cols)
	for oi in ORES.size():
		var o: Array = ORES[oi]
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 14)
		var c := Color(String(o[1]))
		var c2 := Color(String(o[2])) if String(o[2]) != "" else Color(0, 0, 0, 0)
		for t: Texture2D in [ore_tex, ingot_tex, sword_tex, armor_tex]:
			var tr := TextureRect.new()
			tr.texture = ItemIcons.tinted(t, c, c2, 0.85 if t == ore_tex or t == ingot_tex else 0.6)
			tr.custom_minimum_size = Vector2(64, 64)
			tr.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
			tr.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
			row.add_child(tr)
		var l := Label.new()
		l.text = String(o[0])
		l.add_theme_font_size_override("font_size", 22)
		l.add_theme_color_override("font_color", c.lerp(Color.WHITE, 0.35) if c2.a == 0.0 else c2)
		l.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		row.add_child(l)
		left.add_child(row)
