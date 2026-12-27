class_name MapView
extends Control
## The Map tab: everything the hero has explored, drawn as a diamond so it matches the
## isometric view (north is up-right, like the world on screen), with markers for the
## places they've found, the home town, their house and the hero.
## Drag to pan, pinch / mouse wheel / buttons to zoom, "Hero" to re-centre.
## Each explored 16x16 chunk is one small texture, rebuilt when new cells are revealed.

const BIOME_GROUND := [Color("6aa640"), Color("4a5a3e"), Color("c9ad72")]
const ZOOM_MIN := 0.5
const REBUILD_USEC := 1000  # time a frame for colouring newly explored land
const MINI_REDRAW_S := 0.1
const ZOOM_MAX := 12.0
const ICONS := {"cemetery": "cross", "fort": "tower", "camp": "tent",
	"cave": "hole", "mine": "hole", "cellar": "hole", "waystone": "star", "city": "star", "shipwreck": "star"}

var world: WorldMap
var hero: Hero
var zoom := 3.0
var _center := Vector2.ZERO  # map-space cell the view is centred on
var _follow := true
var _textures: Dictionary = {}  # chunk -> ImageTexture
var _images: Dictionary = {}  # chunk -> Image (what its texture shows)
var _dirty: Dictionary = {}  # chunk -> true
var _work := Vector2i(99999, 99999)  # the dirty chunk being coloured
var _work_i := 0  # its next cell
var _redraw_in := 0.0
var _dragging := false
## Minimap mode: a small always-on corner map; no buttons, fixed zoom, tap opens the Map tab.
var mini := false
var _press_ms := 0
var _selected := Vector2i(99999, 99999)  # the cell tapped on the Map tab
var _info: Array[String] = []  # what to say about it
var _press_pos := Vector2.ZERO
var _press_time := 0
var _moved := false
var _pin := Vector2i(99999, 99999)  # a place highlighted from the Quests tab
var _pin_label := ""
signal tapped


func setup(world_map: WorldMap, the_hero: Hero) -> void:
	world = world_map
	hero = the_hero
	clip_contents = true
	mouse_filter = Control.MOUSE_FILTER_STOP
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	world.cells_revealed.connect(_on_revealed)
	world.cells_changed.connect(_on_changed)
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
		var chunk := Vector2i(floori(float(c.x) / cs), floori(float(c.y) / cs))
		_dirty[chunk] = true
		if chunk == _work:
			_work_i = 0  # (being coloured: look at its cells again)
	if is_visible_in_tree():
		queue_redraw()


## Something was built or taken away: its cells are coloured again.
func _on_changed(rect: Rect2i) -> void:
	var cs := world.exploration.chunk_size
	var cells: Array[Vector2i] = []
	for y in range(rect.position.y, rect.end.y):
		for x in range(rect.position.x, rect.end.x):
			var c := Vector2i(x, y)
			var chunk := Vector2i(floori(float(x) / cs), floori(float(y) / cs))
			if _images.has(chunk):
				(_images[chunk] as Image).set_pixelv(c - chunk * cs, Color(0, 0, 0, 0))
			if world.exploration.is_explored(c):
				cells.append(c)
	_on_revealed(cells)


func _process(delta: float) -> void:
	if not is_visible_in_tree() or hero == null:
		return
	if _follow:
		_center = Vector2(hero.cell)
	_rebuild_some(60)
	_redraw_in -= delta
	if not mini or _redraw_in <= 0.0:  # (the small map: some ten times a second is plenty)
		_redraw_in = MINI_REDRAW_S
		queue_redraw()


## Brings the pictures of dirty chunks up to date, a few cells a frame (nearest chunk first), for
## `budget_usec` or so, until `limit` chunks are done.
func _rebuild_some(limit: int, budget_usec: int = REBUILD_USEC) -> void:
	var t0 := Time.get_ticks_usec()
	var n := 0
	while not _dirty.is_empty() and n < limit:
		if not _dirty.has(_work):
			_work = _nearest_dirty()
			_work_i = 0
		if not _colour_some(t0, budget_usec):
			return
		n += 1
		if Time.get_ticks_usec() - t0 >= budget_usec:
			return


func _nearest_dirty() -> Vector2i:
	var best := Vector2i.ZERO
	var best_d := INF
	var cs := float(world.exploration.chunk_size)
	for chunk: Vector2i in _dirty:
		var d := (Vector2(chunk) * cs - _center).length_squared()
		if d < best_d:
			best_d = d
			best = chunk
	return best


## Colours the cells of the chunk being worked on that were explored since its picture was made. False when the time ran out first.
func _colour_some(t0: int, budget_usec: int) -> bool:
	var cs := world.exploration.chunk_size
	var chunk := _work
	if not _images.has(chunk):
		_images[chunk] = Image.create(cs, cs, false, Image.FORMAT_RGBA8)
	var img: Image = _images[chunk]
	var gen := world.generator
	var origin := chunk * cs
	while _work_i < cs * cs:
		var at := Vector2i(_work_i % cs, _work_i / cs)
		_work_i += 1
		if img.get_pixelv(at).a > 0.0 or not world.exploration.is_explored(origin + at):
			continue
		img.set_pixelv(at, tile_color(gen, origin + at, world.tile_cached(origin + at)))
		if Time.get_ticks_usec() - t0 >= budget_usec:
			return false
	_dirty.erase(chunk)
	_work_i = 0
	if _textures.has(chunk):
		(_textures[chunk] as ImageTexture).update(img)
	else:
		_textures[chunk] = ImageTexture.create_from_image(img)
	return true


## Map colour of a cell: the land's colour for its biome, or what's on it.
static func tile_color(gen: WorldGenerator, cell: Vector2i, tile: int) -> Color:
	var ground: Color = BIOME_GROUND[gen.biome_at(cell)] if not Dungeons.is_dungeon(cell) else Color("5a5248")
	match tile:
		WorldGenerator.Tile.WATER:
			if gen.is_finite_continent() and gen.is_ocean(cell):
				var shelf := gen.continent.ocean_shelf_depth(float(cell.x), float(cell.y))
				if shelf < 0.35:
					return Color("29a6b0").lerp(Color("1c689c"), shelf / 0.35)
				return Color("1c689c").lerp(Color("0c2754"), (shelf - 0.35) / 0.65)
			return Color("2f5e9a")
		WorldGenerator.Tile.MARSH: return Color("3f7d86")
		WorldGenerator.Tile.SAND: return Color("b39a62")
		WorldGenerator.Tile.TREE: return ground.darkened(0.35)
		WorldGenerator.Tile.ROCK: return Color("858079")
		WorldGenerator.Tile.OUTCROP: return ground.darkened(0.2)
		WorldGenerator.Tile.ROAD: return Color("d6bf8e")
		WorldGenerator.Tile.BUILDING: return Color("9a4a34") if not gen.hedges.has(cell) else ground.darkened(0.35)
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
	if not mini and not underground and world.generator.is_finite_continent():
		var wb := world.generator.world_bounds()
		if wb.has_area():
			draw_rect(Rect2(Vector2(wb.position), Vector2(wb.size)), Color(0.55, 0.72, 0.88, 0.22), false, maxf(1.5 / zoom, 1.0))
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
	_draw_selection()
	var font := ThemeDB.fallback_font
	draw_string(font, Vector2(10, 26), "Underground" if underground else "N ↑", HORIZONTAL_ALIGNMENT_LEFT, -1, 20, Color(1, 1, 1, 0.6))


func _draw_markers() -> void:
	var font := ThemeDB.fallback_font
	var gen := world.generator
	for q in hero.quests.active():  # where each quest wants the hero
		var at := Quests.map_target(q)
		if at != Quests.NONE:
			_quest_marker(at, String(q["title"]), Quests.rarity_color(int(q["rarity"])), String(q["id"]) == hero.quests.priority_id, font)
	if _pin != Vector2i(99999, 99999):
		_pin_ring(_pin)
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
		# A quick tap opens the Map tab; a longer hold is for dragging the minimap about (HoldDrag).
		if event is InputEventMouseButton and (event as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT:
			if (event as InputEventMouseButton).pressed:
				_press_ms = Time.get_ticks_msec()
			elif Time.get_ticks_msec() - _press_ms < 350:
				tapped.emit()
			accept_event()
		return
	if event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_LEFT:
			if mb.pressed:
				_press_pos = mb.position
				_press_time = Time.get_ticks_msec()
				_moved = false
			elif not _moved and Time.get_ticks_msec() - _press_time < 600:
				_select_at(mb.position)  # a tap, not a drag: say what is there
			_dragging = mb.pressed
		elif mb.pressed and mb.button_index == MOUSE_BUTTON_WHEEL_UP:
			_zoom_by(1.2)
		elif mb.pressed and mb.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			_zoom_by(1.0 / 1.2)
	elif event is InputEventMouseMotion and _dragging:
		if (event as InputEventMouseMotion).position.distance_to(_press_pos) > 10.0:
			_moved = true
		_pan((event as InputEventMouseMotion).relative)
	elif event is InputEventScreenDrag:
		_moved = true
		_pan((event as InputEventScreenDrag).relative)
	elif event is InputEventMagnifyGesture:
		_zoom_by((event as InputEventMagnifyGesture).factor)


## Screen drag -> move the view centre in map cells (inverse of the diamond transform).
func _pan(rel: Vector2) -> void:
	_follow = false
	var dx := rel.x / zoom
	var dy := rel.y / (zoom * 0.5)
	_center -= Vector2((dx + dy) / 2.0, (dy - dx) / 2.0)
	if world != null and world.generator.is_finite_continent() and (hero == null or not hero.in_dungeon()):
		var wb := world.generator.world_bounds().grow(80)
		if wb.has_area():
			_center.x = clampf(_center.x, float(wb.position.x), float(wb.end.x))
			_center.y = clampf(_center.y, float(wb.position.y), float(wb.end.y))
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


# --- Tapping the map: what is there? -------------------------------------------------------

## Screen position -> the map cell under it (the inverse of _to_screen).
func _to_cell(p: Vector2) -> Vector2i:
	var d := p - size / 2.0
	var a := d.x / zoom  # x - y
	var b := d.y / (zoom * 0.5)  # x + y
	return Vector2i(floori(_center.x + (a + b) / 2.0), floori(_center.y + (b - a) / 2.0))


## Selects a cell as if it had been tapped (also used by the developer demo).
func select_cell(cell: Vector2i) -> void:
	_selected = cell
	_info = describe_cell(world, hero, cell)
	queue_redraw()


func _select_at(p: Vector2) -> void:
	if not _info.is_empty() and _can_bookmark() and _bookmark_rect().has_point(p):
		_toggle_bookmark()
		return
	var cell := _to_cell(p)
	if cell == _selected:
		_selected = Vector2i(99999, 99999)  # tapping the same spot again closes the card
		_info = []
	else:
		_selected = cell
		_info = describe_cell(world, hero, cell)
	queue_redraw()


## Lines of text about a map cell: a title, then biome, danger, what can be gathered and
## how far away it is. Unexplored land says so and reveals nothing else.
static func describe_cell(world_map: WorldMap, the_hero: Hero, cell: Vector2i) -> Array[String]:
	var gen := world_map.generator
	var dist := roundi(Vector2(cell - the_hero.cell).length())  # 1 tile = 1 meter
	var lines: Array[String] = []
	if not world_map.exploration.is_explored(cell):
		lines.append("Unexplored")
		lines.append("You haven't been here yet.")
		lines.append("%s m away" % _thousands(dist))
		return lines
	var tile := world_map.tile_cached(cell)
	var biome := gen.biome_at(cell)
	var zone := gen.mountains.zone(cell)
	var place := ""
	if gen.town.contains(cell):
		place = "%s (town)" % gen.town.town_name
	else:
		var poi := gen.pois.poi_at(cell)
		if not poi.is_empty():
			place = "%s (%s)" % [poi.get("name", "?"), String(poi.get("label", poi.get("type", "place"))).to_lower()]
	var title := ""
	match tile:
		WorldGenerator.Tile.WATER: title = "Water"
		WorldGenerator.Tile.MARSH: title = "Marsh"
		WorldGenerator.Tile.ROCK: title = "Mountain"
		WorldGenerator.Tile.TREE: title = "Woodland"
		WorldGenerator.Tile.SAND: title = "Shore"
		WorldGenerator.Tile.ROAD: title = "Road"
		WorldGenerator.Tile.BUILDING when gen.hedges.has(cell): title = "Hedge"
		WorldGenerator.Tile.BUILDING, WorldGenerator.Tile.FLOOR: title = "Buildings"
		WorldGenerator.Tile.WALL: title = "Walls"
		_: title = WorldGenerator.BIOME_NAMES[biome]
	lines.append(place if place != "" else title)
	var region := String(WorldGenerator.BIOME_NAMES[biome])
	if zone >= 3:
		region += " (the heart of a mountain)"
	elif zone == 2:
		region += " (mountain)"
	elif zone == 1:
		region += " (mountain foothills)"
	if place != "":
		lines.append("Terrain: %s" % title.to_lower())
	lines.append("Biome: %s" % region)
	var danger := clampi(gen.biome_danger(biome), 1, 5)
	lines.append("Danger: %s%s" % ["●".repeat(danger), "○".repeat(5 - danger)])
	match Gathering.kind_at(gen, cell, tile):
		"mining": lines.append("Ore can be mined here")
		"lumberjacking": lines.append("Trees to chop")
		"fishing": lines.append("A fishing spot")
	lines.append("%s m away" % _thousands(dist))
	return lines


static func _thousands(n: int) -> String:
	var s := str(absi(n))
	var out := ""
	for i in s.length():
		if i > 0 and (s.length() - i) % 3 == 0:
			out += ","
		out += s[i]
	return out


## The selection ring and the details card (Map tab only).
func _draw_selection() -> void:
	if _selected.x == 99999:
		return
	var p := _to_screen(Vector2(_selected) + Vector2(0.5, 0.5))
	draw_arc(p, 11.0, 0.0, TAU, 32, Color(0, 0, 0, 0.8), 4.0)
	draw_arc(p, 11.0, 0.0, TAU, 32, Color.WHITE, 2.0)
	draw_line(p + Vector2(-17, 0), p + Vector2(-7, 0), Color.WHITE, 2.0)
	draw_line(p + Vector2(7, 0), p + Vector2(17, 0), Color.WHITE, 2.0)
	draw_line(p + Vector2(0, -17), p + Vector2(0, -7), Color.WHITE, 2.0)
	draw_line(p + Vector2(0, 7), p + Vector2(0, 17), Color.WHITE, 2.0)
	var font := ThemeDB.fallback_font
	var w := minf(size.x - 290.0, 380.0)
	var h := 22.0 + 30.0 * _info.size()
	var box := Rect2(Vector2(10, size.y - h - 12), Vector2(w, h))
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.09, 0.08, 0.06, 0.94)
	sb.border_color = Color("d9b44a")
	sb.set_border_width_all(2)
	sb.set_corner_radius_all(8)
	draw_style_box(sb, box)
	if _can_bookmark():
		var pill := _bookmark_rect()
		var on := _bookmark_index() >= 0
		var pb := StyleBoxFlat.new()
		pb.bg_color = Color("3a5a8c") if not on else Color("7a5a1c")
		pb.set_corner_radius_all(15)
		draw_style_box(pb, pill)
		draw_string(font, pill.position + Vector2(10, 24), "Bookmarked" if on else "Bookmark", HORIZONTAL_ALIGNMENT_LEFT, pill.size.x - 14, 18, Color.WHITE)
	for i in _info.size():
		var big := i == 0
		draw_string(font, box.position + Vector2(14, 28 + 30.0 * i), _info[i], HORIZONTAL_ALIGNMENT_LEFT, w - 24,
			24 if big else 19, Color("f0d68a") if big else Color(1, 1, 1, 0.9))


# --- Quest locations ------------------------------------------------------------------------

## Centres the map on a place and rings it (the "Show on map" button of a quest).
func show_pin(cell: Vector2i, label: String) -> void:
	_pin = cell
	_pin_label = label
	_follow = false
	_center = Vector2(cell)
	zoom = maxf(zoom, 3.0) if zoom < 3.0 else zoom
	_selected = cell
	_info = describe_cell(world, hero, cell)
	_info.insert(0, label)
	queue_redraw()


func _pin_ring(cell: Vector2i) -> void:
	var p := _to_screen(Vector2(cell) + Vector2(0.5, 0.5))
	var pulse := 0.5 + 0.5 * sin(Time.get_ticks_msec() / 220.0)
	draw_arc(p, 18.0 + 6.0 * pulse, 0.0, TAU, 36, Color(1, 0.85, 0.2, 0.9 - 0.4 * pulse), 3.0)
	queue_redraw()


## A quest marker: a flag-like diamond in the quest's rarity colour (bigger for the priority).
func _quest_marker(cell: Vector2i, label: String, col: Color, priority: bool, font: Font) -> void:
	var p := _to_screen(Vector2(cell) + Vector2(0.5, 0.5))
	if not Rect2(Vector2.ZERO, size).grow(40).has_point(p):
		return
	var r := 12.0 if priority else 9.0
	var pts := PackedVector2Array([p + Vector2(0, -r - 6), p + Vector2(r, -6), p + Vector2(0, r - 6), p + Vector2(-r, -6)])
	draw_colored_polygon(pts, Color(0, 0, 0, 0.7))
	var inner := PackedVector2Array([p + Vector2(0, -r - 2), p + Vector2(r - 3, -6), p + Vector2(0, r - 10), p + Vector2(-r + 3, -6)])
	draw_colored_polygon(inner, col)
	draw_string(font, p + Vector2(-4, -2), "!", HORIZONTAL_ALIGNMENT_LEFT, -1, 16 if priority else 13, Color(0.1, 0.08, 0.05))
	if zoom >= 1.5 and not mini:
		var lw := font.get_string_size(label, HORIZONTAL_ALIGNMENT_LEFT, -1, 15).x
		var at := p + Vector2(-lw / 2.0, 22)
		draw_string_outline(font, at, label, HORIZONTAL_ALIGNMENT_LEFT, -1, 15, 4, Color(0, 0, 0, 0.85))
		draw_string(font, at, label, HORIZONTAL_ALIGNMENT_LEFT, -1, 15, col.lightened(0.2))


# --- Bookmarks (for teleporting) ------------------------------------------------------------

func _can_bookmark() -> bool:
	return _selected.x != 99999 and hero != null and Spells.can_teleport_at(hero.skills.value("magery"))


func _bookmark_rect() -> Rect2:
	var w := minf(size.x - 290.0, 380.0)
	var h := 22.0 + 30.0 * _info.size()
	return Rect2(Vector2(10 + w - 150.0, size.y - h - 12 + 6.0), Vector2(140.0, 30.0))


func _bookmark_index() -> int:
	var spot := hero.nearest_walkable(_selected, 4)
	for i in hero.bookmarks.size():
		var c: Array = hero.bookmarks[i]["cell"]
		if Vector2i(int(c[0]), int(c[1])) == spot:
			return i
	return -1


func _toggle_bookmark() -> void:
	var i := _bookmark_index()
	if i >= 0:
		hero.bookmarks.remove_at(i)
	else:
		var spot := hero.nearest_walkable(_selected, 4)
		hero.add_bookmark("%s (%d, %d)" % [_info[0], spot.x, spot.y], spot)
	queue_redraw()
