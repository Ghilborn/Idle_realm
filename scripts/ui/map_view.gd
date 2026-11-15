class_name MapView
extends Control
## The Map tab: everything the hero has explored, drawn as a diamond so it matches the
## isometric view (north is up-right, like the world on screen), with markers for the
## places they've found, the home town, their house and the hero.
## Drag to pan, pinch / mouse wheel / buttons to zoom, "Hero" to re-centre.
## Each explored 16x16 chunk is one small texture, rebuilt when new cells are revealed.

const BIOME_GROUND := [Color("4f7a3a"), Color("3d6431"), Color("6f7a44"), Color("4a5a3e"), Color("5a5048"), Color("7a7670")]
const ZOOM_MIN := 0.5
const ZOOM_MAX := 12.0
const ICONS := {"village": "house", "cemetery": "cross", "fort": "tower", "camp": "tent", "hut": "house", "shrine": "star",
	"cave": "hole", "mine": "hole", "tomb": "hole"}

var world: WorldMap
var hero: Hero
var zoom := 3.0
var _center := Vector2.ZERO  # map-space cell the view is centred on
var _follow := true
var _textures: Dictionary = {}  # chunk -> ImageTexture
var _dirty: Dictionary = {}  # chunk -> true
var _dragging := false
## Minimap mode: a small always-on corner map; no buttons, fixed zoom, tap opens the Map tab.
var mini := false
signal tapped


func setup(world_map: WorldMap, the_hero: Hero) -> void:
	world = world_map
	hero = the_hero
	clip_contents = true
	mouse_filter = Control.MOUSE_FILTER_STOP
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	world.cells_revealed.connect(_on_revealed)
	for chunk: Vector2i in world.exploration._chunks:
		_dirty[chunk] = true
	if mini:
		zoom = 1.25
	else:
		_add_buttons()


func _add_buttons() -> void:
	var row := HBoxContainer.new()
	row.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	row.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	row.grow_vertical = Control.GROW_DIRECTION_BEGIN
	row.offset_left = -270
	row.offset_top = -76
	row.offset_right = -8
	row.offset_bottom = -8
	row.add_theme_constant_override("separation", 6)
	add_child(row)
	for spec in [["−", func() -> void: _zoom_by(1.0 / 1.5)], ["+", func() -> void: _zoom_by(1.5)], ["Hero", func() -> void: _follow = true; queue_redraw()]]:
		var b := Button.new()
		b.text = spec[0]
		b.custom_minimum_size = Vector2(80, 64)
		b.add_theme_font_size_override("font_size", 22)
		b.pressed.connect(spec[1])
		row.add_child(b)


func _on_revealed(cells: Array[Vector2i]) -> void:
	var cs := world.exploration.chunk_size
	for c in cells:
		_dirty[Vector2i(floori(float(c.x) / cs), floori(float(c.y) / cs))] = true
	if is_visible_in_tree():
		queue_redraw()


func _process(_delta: float) -> void:
	if not is_visible_in_tree() or hero == null:
		return
	if _follow:
		_center = Vector2(hero.cell)
	_rebuild_some(60)
	queue_redraw()


## Rebuilds up to `limit` dirty chunk textures (spread over frames).
func _rebuild_some(limit: int) -> void:
	var n := 0
	for chunk: Vector2i in _dirty.keys():
		_textures[chunk] = _chunk_texture(chunk)
		_dirty.erase(chunk)
		n += 1
		if n >= limit:
			break


func _chunk_texture(chunk: Vector2i) -> ImageTexture:
	var cs := world.exploration.chunk_size
	var img := Image.create(cs, cs, false, Image.FORMAT_RGBA8)
	var gen := world.generator
	var origin := chunk * cs
	for y in cs:
		for x in cs:
			var cell := origin + Vector2i(x, y)
			if not world.exploration.is_explored(cell):
				img.set_pixel(x, y, Color(0, 0, 0, 0))
				continue
			img.set_pixel(x, y, tile_color(gen, cell, world.tile_cached(cell)))
	return ImageTexture.create_from_image(img)


## Map colour of a cell: the land's colour for its biome, or what's on it.
static func tile_color(gen: WorldGenerator, cell: Vector2i, tile: int) -> Color:
	var ground: Color = BIOME_GROUND[gen.biome_at(cell)] if not Dungeons.is_dungeon(cell) else Color("5a5248")
	match tile:
		WorldGenerator.Tile.WATER: return Color("2f5e9a")
		WorldGenerator.Tile.SAND: return Color("b39a62")
		WorldGenerator.Tile.TREE: return ground.darkened(0.35)
		WorldGenerator.Tile.ROCK: return Color("858079")
		WorldGenerator.Tile.ROAD: return Color("d6bf8e")
		WorldGenerator.Tile.BUILDING: return Color("9a4a34")
		WorldGenerator.Tile.FLOOR: return Color("7a5634")
		WorldGenerator.Tile.WALL: return Color("6d6a66")
		WorldGenerator.Tile.VOID: return Color("1a1816")
		WorldGenerator.Tile.TALL_GRASS: return ground.lightened(0.08)
	return ground


## Map cell -> screen position (diamond: +x goes right-down, +y goes left-down).
func _to_screen(cell: Vector2) -> Vector2:
	var d := cell - _center
	return size / 2.0 + Vector2((d.x - d.y) * zoom, (d.x + d.y) * zoom * 0.5)


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), Color(0.055, 0.05, 0.045, 0.82 if mini else 1.0))
	if world == null:
		return
	var cs := world.exploration.chunk_size
	var underground := hero.in_dungeon()
	# Map cell (0,0) lands where _to_screen says; cells are diamonds.
	var xf := Transform2D(Vector2(zoom, zoom * 0.5), Vector2(-zoom, zoom * 0.5), _to_screen(Vector2.ZERO))
	draw_set_transform_matrix(xf)
	var reach := (size.length() / zoom) * 0.8 + cs * 2
	for chunk: Vector2i in _textures:
		var origin := Vector2(chunk * cs)
		if Dungeons.is_dungeon(chunk * cs) != underground:
			continue
		if (origin - _center).length() > reach:
			continue
		draw_texture_rect(_textures[chunk], Rect2(origin, Vector2(cs, cs)), false)
	draw_set_transform_matrix(Transform2D.IDENTITY)
	if not underground:
		_draw_markers()
	# The hero.
	var hp := _to_screen(Vector2(hero.cell))
	draw_circle(hp, 7.0, Color.BLACK)
	draw_circle(hp, 5.0, Color("ffd34a"))
	if mini:
		draw_rect(Rect2(Vector2.ZERO, size), Color("8a7a52"), false, 2.0)
		return
	var font := ThemeDB.fallback_font
	draw_string(font, Vector2(10, 26), "Underground" if underground else "N ↗", HORIZONTAL_ALIGNMENT_LEFT, -1, 20, Color(1, 1, 1, 0.6))


func _draw_markers() -> void:
	var font := ThemeDB.fallback_font
	var gen := world.generator
	_marker(gen.town.plaza.get_center(), "star", gen.town.town_name, Color("ffe08a"), font)
	if hero.house != null:
		_marker(hero.house.center(), "house", "Home", Color("8ae0ff"), font)
	for entry: Dictionary in hero.memory.places.values():
		var p: Dictionary = entry["poi"]
		var col := Color("f0e6d0") if bool(entry.get("visited", false)) else Color("c9b48a")
		if p.has("dungeon"):
			col = Color("ff9a7a")
		_marker(p["center"], String(ICONS.get(p["type"], "dot")), String(p["name"]), col, font)


func _marker(cell: Vector2i, icon: String, label: String, col: Color, font: Font) -> void:
	var p := _to_screen(Vector2(cell))
	if not Rect2(Vector2.ZERO, size).grow(40).has_point(p):
		return
	draw_circle(p, 11.0, Color(0, 0, 0, 0.6))
	_icon(p, icon, col)
	if zoom >= 1.5:
		var lw := font.get_string_size(label, HORIZONTAL_ALIGNMENT_LEFT, -1, 15).x
		var at := p + Vector2(-lw / 2.0, 26)
		draw_string_outline(font, at, label, HORIZONTAL_ALIGNMENT_LEFT, -1, 15, 4, Color(0, 0, 0, 0.85))
		draw_string(font, at, label, HORIZONTAL_ALIGNMENT_LEFT, -1, 15, col)


func _zoom_by(f: float) -> void:
	zoom = clampf(zoom * f, ZOOM_MIN, ZOOM_MAX)
	queue_redraw()


func _gui_input(event: InputEvent) -> void:
	if mini:
		if event is InputEventMouseButton and (event as InputEventMouseButton).pressed \
				and (event as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
			tapped.emit()
			accept_event()
		return
	if event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_LEFT:
			_dragging = mb.pressed
		elif mb.pressed and mb.button_index == MOUSE_BUTTON_WHEEL_UP:
			_zoom_by(1.2)
		elif mb.pressed and mb.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			_zoom_by(1.0 / 1.2)
	elif event is InputEventMouseMotion and _dragging:
		_pan((event as InputEventMouseMotion).relative)
	elif event is InputEventScreenDrag:
		_pan((event as InputEventScreenDrag).relative)
	elif event is InputEventMagnifyGesture:
		_zoom_by((event as InputEventMagnifyGesture).factor)


## Screen drag -> move the view centre in map cells (inverse of the diamond transform).
func _pan(rel: Vector2) -> void:
	_follow = false
	var dx := rel.x / zoom
	var dy := rel.y / (zoom * 0.5)
	_center -= Vector2((dx + dy) / 2.0, (dy - dx) / 2.0)
	queue_redraw()


## Small drawn map icons (no font glyphs needed).
func _icon(p: Vector2, kind: String, col: Color) -> void:
	match kind:
		"house":
			draw_colored_polygon(PackedVector2Array([p + Vector2(-7, 0), p + Vector2(0, -7), p + Vector2(7, 0)]), col)
			draw_rect(Rect2(p + Vector2(-5, 0), Vector2(10, 6)), col)
		"cross":
			draw_rect(Rect2(p + Vector2(-1.5, -7), Vector2(3, 14)), col)
			draw_rect(Rect2(p + Vector2(-5, -3), Vector2(10, 3)), col)
		"tower":
			draw_rect(Rect2(p + Vector2(-5, -6), Vector2(10, 12)), col)
			for x in [-5.0, -1.0, 3.0]:
				draw_rect(Rect2(p + Vector2(x, -9), Vector2(2, 3)), col)
		"tent":
			draw_colored_polygon(PackedVector2Array([p + Vector2(-7, 6), p + Vector2(0, -7), p + Vector2(7, 6)]), col)
		"star":
			var pts := PackedVector2Array()
			for i in 10:
				var r := 8.0 if i % 2 == 0 else 3.5
				var a := -PI / 2 + i * PI / 5
				pts.append(p + Vector2(cos(a), sin(a)) * r)
			draw_colored_polygon(pts, col)
		"hole":
			draw_circle(p, 7.0, col)
			draw_circle(p, 4.0, Color("1a1410"))
		_:
			draw_circle(p, 5.0, col)
