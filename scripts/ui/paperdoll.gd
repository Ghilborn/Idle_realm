class_name Paperdoll
extends Control
## A classic paperdoll: the hero drawn large on a parchment panel, with a slot for each
## piece of equipment around them showing what's worn. Tap a slot for details.

signal slot_pressed(slot: String)

const LEFT: Array[String] = ["head", "back", "chest", "waist", "offhand", "pack", "pickaxe", "woodaxe"]
const RIGHT: Array[String] = ["weapon", "hands", "ring", "ring2", "legs", "feet", "trinket", "fishing_rod", "hammer"]
const SLOT := 78.0

var _hero: Hero
var _figure: Texture2D


func show_hero(hero: Hero) -> void:
	_hero = hero
	_figure = hero.portrait_texture()
	HeroSprites.set_tints(self, hero.gear_tints())  # worn metal and leather in their own colours
	custom_minimum_size = Vector2(0, (SLOT + 4) * maxi(LEFT.size(), RIGHT.size()) + 30)
	queue_redraw()


func _draw() -> void:
	if _hero == null:
		return
	var w := size.x
	# Parchment backdrop.
	draw_rect(Rect2(Vector2.ZERO, size), Color("2a2118"))
	draw_rect(Rect2(Vector2(6, 6), size - Vector2(12, 12)), Color("3b2f22"))
	draw_rect(Rect2(Vector2(6, 6), size - Vector2(12, 12)), Color("8a6a3a"), false, 2.0)
	# The hero, big and pixel-crisp, facing the viewer.
	if _figure != null:
		var src := Rect2(30, 22, 68, 92)  # the figure within its 128x128 frame
		var fsc := _hero.portrait_scale()  # a denser sheet has the same figure in more pixels
		src = Rect2(src.position * fsc, src.size * fsc)
		var fh := size.y - 24.0
		var fw := fh * src.size.x / src.size.y
		var at := Vector2((w - fw) / 2.0, 12.0)
		var tex := _figure
		if _figure is AtlasTexture and (_figure as AtlasTexture).margin.size != Vector2.ZERO:  # trimmed voxel frame: fit what is drawn
			tex = (_figure as AtlasTexture).atlas
			src = (_figure as AtlasTexture).region
			var k := minf((fh - 24.0) / src.size.y, (w - 2.0 * (SLOT + 30.0)) / src.size.x)
			fw = src.size.x * k
			at = Vector2((w - fw) / 2.0, (size.y - src.size.y * k) / 2.0)
			fh = src.size.y * k
		draw_texture_rect_region(tex, Rect2(at, Vector2(fw, fh)), src)
	var font := ThemeDB.fallback_font
	for i in LEFT.size():
		_slot(Vector2(18, 20 + i * (SLOT + 4)), LEFT[i], font)
	for i in RIGHT.size():
		_slot(Vector2(w - 18 - SLOT, 20 + i * (SLOT + 4)), RIGHT[i], font)


func _slot(at: Vector2, slot: String, font: Font) -> void:
	var r := Rect2(at, Vector2(SLOT, SLOT))
	var id := String(_hero.equipment.get(slot, ""))
	draw_rect(r, Color(0, 0, 0, 0.45))
	if Gear.is_unique(id):
		for i in 3:
			draw_rect(r.grow(2 + i * 2), Color(MagicItems.UNIQUE_COLOR, 0.35 - i * 0.1), false, 2.0)  # a glow round a unique
	draw_rect(r, MagicItems.color_for(Gear.props(id)) if Gear.is_magic(id) else Color("8a6a3a"), false, 2.0)
	if id != "":
		var tex := ItemIcons.icon(id)
		if tex != null:
			draw_texture_rect(tex, r.grow(-4), false)
	else:
		var label: String = String(Hud.SLOT_NAMES.get(slot, slot))
		var lw := font.get_string_size(label, HORIZONTAL_ALIGNMENT_LEFT, -1, 14).x
		draw_string(font, at + Vector2((SLOT - lw) / 2.0, SLOT / 2.0 + 5), label, HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color(1, 1, 1, 0.35))


func _gui_input(event: InputEvent) -> void:
	var pressed := (event is InputEventMouseButton and (event as InputEventMouseButton).pressed and (event as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT) \
		or (event is InputEventScreenTouch and (event as InputEventScreenTouch).pressed)
	if not pressed:
		return
	var p: Vector2 = event.position
	for i in LEFT.size():
		if Rect2(Vector2(18, 20 + i * (SLOT + 4)), Vector2(SLOT, SLOT)).has_point(p):
			slot_pressed.emit(LEFT[i])
	for i in RIGHT.size():
		if Rect2(Vector2(size.x - 18 - SLOT, 20 + i * (SLOT + 4)), Vector2(SLOT, SLOT)).has_point(p):
			slot_pressed.emit(RIGHT[i])
