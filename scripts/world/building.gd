class_name Building
extends Node2D
## Draws one town building in code (placeholder art until a building pack is chosen):
## textured walls, a hipped roof, door, windows, timber framing, a hanging shop sign
## and the shop's name. Lives inside WorldMap so it Y-sorts with the hero, NPCs and trees.
##
## Geometry works in map space: u along +x cells, v along +y cells, z = height in pixels.
## The node sits on the building's front-most cell, so things behind it draw first.

const HALF_W := 32.0  # half a tile's screen width
const HALF_H := 16.0  # half a tile's screen height
const STORY_HEIGHT := 30.0
const TEX := 32  # material texture size

var info: Dictionary
var _u0: float
var _u1: float
var _v0: float
var _v1: float
var _wall_h: float

static var _textures: Dictionary = {}  # material name -> ImageTexture


func setup(world: WorldMap, building: Dictionary) -> void:
	info = building
	material = WorldMap.see_through
	var rect: Rect2i = building["rect"]
	var anchor := rect.end - Vector2i.ONE  # front-most cell
	position = world.map_to_local(anchor)
	# Footprint edges relative to the anchor cell's centre, inset a little.
	var inset := 0.06
	_u0 = -(rect.size.x - 1) - 0.5 + inset
	_u1 = 0.5 - inset
	_v0 = -(rect.size.y - 1) - 0.5 + inset
	_v1 = 0.5 - inset
	_wall_h = STORY_HEIGHT * int(building.get("stories", 1)) + 8.0
	texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
	name = "%s_%d_%d" % [String(building["id"]), rect.position.x, rect.position.y]
	queue_redraw()


## Map-space point to local screen position.
func _p(u: float, v: float, z: float) -> Vector2:
	return Vector2((u - v) * HALF_W, (u + v) * HALF_H - z)


func _draw() -> void:
	var walls := _texture(String(info.get("walls", "plaster")))
	var roof := _texture(String(info.get("roof", "red")))
	var lit := Color(1, 1, 1)
	var shade := Color(0.68, 0.68, 0.74)
	var h := _wall_h

	# Soft shadow on the ground to the right.
	var s := 0.6
	draw_colored_polygon(PackedVector2Array([
		_p(_u0 + s, _v1, 0), _p(_u1 + s, _v1, 0), _p(_u1 + s, _v0 + s, 0), _p(_u1, _v0, 0), _p(_u1, _v1, 0),
	]), Color(0, 0, 0, 0.22))

	# Walls: front-left face (v = v1) is lit, front-right face (u = u1) is shaded.
	# Texture runs along the wall (36 px per tile) and up its height, so courses stay level.
	_wall_face([Vector3(_u0, _v1, 0), Vector3(_u1, _v1, 0), Vector3(_u1, _v1, h), Vector3(_u0, _v1, h)], walls, lit, true)
	_wall_face([Vector3(_u1, _v1, 0), Vector3(_u1, _v0, 0), Vector3(_u1, _v0, h), Vector3(_u1, _v1, h)], walls, shade, false)

	if String(info.get("walls", "")) == "plaster":
		_timber_frame(h)
	_windows(h)
	_door()
	_roof(roof, h, lit, shade)
	if String(info.get("sign", "")) != "":
		_sign(h)
		_label()


## Draws a textured wall from its map-space corners (u, v, z).
## `along_u`: the wall runs along u (front-left face) rather than v (front-right face).
func _wall_face(corners: Array[Vector3], tex: Texture2D, tint: Color, along_u: bool) -> void:
	var pts := PackedVector2Array()
	var uvs := PackedVector2Array()
	for c in corners:
		pts.append(_p(c.x, c.y, c.z))
		var along := c.x if along_u else -c.y
		uvs.append(Vector2(along * 36.0, -c.z) / float(tex.get_width()))
	draw_colored_polygon(pts, tint, uvs, tex)


func _timber_frame(h: float) -> void:
	var beam := Color("4a3420")
	# Corner posts, sill and top beams, plus a post every two tiles.
	for u in [_u0, _u1]:
		draw_line(_p(u, _v1, 0), _p(u, _v1, h), beam, 3.0)
	draw_line(_p(_u1, _v0, 0), _p(_u1, _v0, h), beam, 3.0)
	var beams: Array[float] = [2.0, h - 2.0]
	if int(info.get("stories", 1)) > 1:
		beams.append(STORY_HEIGHT + 4.0)
	for z in beams:
		draw_line(_p(_u0, _v1, z), _p(_u1, _v1, z), beam, 2.0)
		draw_line(_p(_u1, _v1, z), _p(_u1, _v0, z), beam, 2.0)
	var u := _u0 + 2.0
	while u < _u1 - 0.5:
		draw_line(_p(u, _v1, 0), _p(u, _v1, h), beam, 2.0)
		u += 2.0


func _windows(h: float) -> void:
	var glass := Color("27384f")
	var frame := Color("d9c9a0")
	var door_u := _door_u()
	for story in int(info.get("stories", 1)):
		var z0 := 12.0 + story * STORY_HEIGHT
		var z1 := z0 + 11.0
		if z1 > h - 4.0:
			continue
		# Front-left face: a window every tile, skipping the door.
		var u := _u0 + 0.75
		while u < _u1 - 0.4:
			if story > 0 or _door_side() != "+y" or absf(u - door_u) > 0.9:
				_quad_on_v(u - 0.17, u + 0.17, z0, z1, glass, frame)
			u += 1.0
		# Front-right face.
		var v := _v0 + 0.75
		while v < _v1 - 0.4:
			if story > 0 or _door_side() != "+x" or absf(v - _door_v()) > 0.9:
				_quad_on_u(v - 0.17, v + 0.17, z0, z1, glass.darkened(0.2), frame.darkened(0.25))
			v += 1.0


func _door_u() -> float:
	var rect: Rect2i = info["rect"]
	var door: Vector2i = info["door"]
	return float(door.x - (rect.end.x - 1))  # door cell relative to anchor


## Which wall the door is on: "+y" (front-left, facing the camera), "+x" (front-right),
## or "-x"/"-y" (the back walls, out of sight in this view).
func _door_side() -> String:
	return String(info.get("door_side", "+y"))


func _door_v() -> float:
	var rect: Rect2i = info["rect"]
	var door: Vector2i = info["door"]
	return float(door.y - (rect.end.y - 1))


func _door() -> void:
	if _door_side() == "+x":
		_door_on_u()
		return
	if _door_side() != "+y":
		return  # on a back wall: hidden
	var u := _door_u()
	var pts := PackedVector2Array([_p(u - 0.26, _v1, 0), _p(u + 0.26, _v1, 0), _p(u + 0.26, _v1, 22), _p(u - 0.26, _v1, 22)])
	draw_colored_polygon(pts, Color("3b2414"))
	draw_polyline(PackedVector2Array([pts[0], pts[3], pts[2], pts[1]]), Color("7a5530"), 2.0)
	draw_circle(_p(u + 0.16, _v1, 10), 1.2, Color("d9b44a"))
	# Step in front of the door.
	draw_colored_polygon(PackedVector2Array([
		_p(u - 0.32, _v1, 0), _p(u + 0.32, _v1, 0), _p(u + 0.32, _v1 + 0.25, 0), _p(u - 0.32, _v1 + 0.25, 0),
	]), Color("8d8a80"))


func _quad_on_v(ua: float, ub: float, z0: float, z1: float, fill: Color, edge: Color) -> void:
	var pts := PackedVector2Array([_p(ua, _v1, z0), _p(ub, _v1, z0), _p(ub, _v1, z1), _p(ua, _v1, z1)])
	draw_colored_polygon(pts, fill)
	pts.append(pts[0])
	draw_polyline(pts, edge, 1.5)


func _quad_on_u(va: float, vb: float, z0: float, z1: float, fill: Color, edge: Color) -> void:
	var pts := PackedVector2Array([_p(_u1, va, z0), _p(_u1, vb, z0), _p(_u1, vb, z1), _p(_u1, va, z1)])
	draw_colored_polygon(pts, fill)
	pts.append(pts[0])
	draw_polyline(pts, edge, 1.5)


## Hipped roof with a ridge along the longer side, overhanging the walls.
func _roof(tex: Texture2D, h: float, lit: Color, shade: Color) -> void:
	var o := 0.22
	var a0 := _u0 - o
	var a1 := _u1 + o
	var b0 := _v0 - o
	var b1 := _v1 + o
	var su := a1 - a0
	var sv := b1 - b0
	var rise := minf(su, sv) * 18.0 + 6.0
	var top := h + rise
	var um := (a0 + a1) / 2.0
	var vm := (b0 + b1) / 2.0
	var r0: Vector3
	var r1: Vector3
	if su >= sv:
		r0 = Vector3(a0 + sv / 2.0, vm, top)
		r1 = Vector3(a1 - sv / 2.0, vm, top)
	else:
		r0 = Vector3(um, b0 + su / 2.0, top)
		r1 = Vector3(um, b1 - su / 2.0, top)
	var e00 := Vector3(a0, b0, h)
	var e10 := Vector3(a1, b0, h)
	var e11 := Vector3(a1, b1, h)
	var e01 := Vector3(a0, b1, h)

	# Faces (back ones first). Each: corners, tint, and uv axes (along eave, up slope).
	var faces := []
	if su >= sv:
		faces.append([[e00, e10, r1, r0], shade.darkened(0.15)])  # back (v = b0)
		faces.append([[e00, r0, e01], shade.darkened(0.1)])  # left end (u = a0)
		faces.append([[e10, e11, r1], shade])  # right end (u = a1)
		faces.append([[e01, e11, r1, r0], lit])  # front (v = b1)
	else:
		faces.append([[e00, e01, r1, r0], shade.darkened(0.15)])  # back-left (u = a0)
		faces.append([[e00, e10, r0], shade.darkened(0.1)])  # back end (v = b0)
		faces.append([[e01, e11, r1], lit])  # front end (v = b1)
		faces.append([[e10, e11, r1, r0], shade])  # front-right (u = a1)
	for f in faces:
		var corners: Array = f[0]
		var pts := PackedVector2Array()
		var uvs := PackedVector2Array()
		for c: Vector3 in corners:
			pts.append(_p(c.x, c.y, c.z))
			# Tiles run along the eave; rows climb the slope (screen space is close enough).
			uvs.append(Vector2((c.x - c.y) * HALF_W, (c.x + c.y) * HALF_H - c.z) / float(tex.get_width()))
		draw_colored_polygon(pts, f[1], uvs, tex)
		var outline := pts.duplicate()
		outline.append(pts[0])
		draw_polyline(outline, Color(0, 0, 0, 0.35), 1.0)
	# Ridge highlight.
	draw_line(_p(r0.x, r0.y, r0.z), _p(r1.x, r1.y, r1.z), Color(1, 1, 1, 0.25), 1.5)
	# Houses get a chimney.
	if String(info.get("id", "")) == "house":
		var cu := a1 - su * 0.3
		var cv := vm
		var cz := h + rise * 0.55
		var w := 0.16
		draw_colored_polygon(PackedVector2Array([_p(cu - w, cv + w, cz), _p(cu + w, cv + w, cz), _p(cu + w, cv + w, cz + 18), _p(cu - w, cv + w, cz + 18)]), Color("7c6f66"))
		draw_colored_polygon(PackedVector2Array([_p(cu + w, cv + w, cz), _p(cu + w, cv - w, cz), _p(cu + w, cv - w, cz + 18), _p(cu + w, cv + w, cz + 18)]), Color("5a504a"))


## Hanging sign by the door with a simple icon for the trade.
func _sign(h: float) -> void:
	var u := clampf(_door_u() + 0.7, _u0 + 0.3, _u1 - 0.2)
	var mount := _p(u, _v1, minf(h - 4.0, 30.0))
	var arm_end := mount + Vector2(-10, 5)
	draw_line(mount, arm_end, Color("2a2a2a"), 2.0)
	var board := Rect2(arm_end + Vector2(-9, 2), Vector2(18, 13))
	draw_line(arm_end, board.position + Vector2(3, 0), Color("2a2a2a"), 1.0)
	draw_line(arm_end, board.position + Vector2(15, 0), Color("2a2a2a"), 1.0)
	draw_rect(board, Color("8a5a2b"))
	draw_rect(board, Color("3d2614"), false, 1.0)
	var c := board.get_center()
	var ink := Color("f0e2b6")
	match String(info["sign"]):
		"coin":
			draw_circle(c, 4.0, Color("e7c14c"))
			draw_circle(c, 2.0, Color("b38e22"))
		"bag":
			draw_circle(c + Vector2(0, 1), 4.0, ink)
			draw_line(c + Vector2(-2, -4), c + Vector2(2, -4), ink, 2.0)
		"bread":
			draw_rect(Rect2(c - Vector2(5, 2.5), Vector2(10, 5)), Color("e3b36b"))
			draw_line(c + Vector2(-3, -2), c + Vector2(-1, 2), Color("8a5a2b"), 1.0)
			draw_line(c + Vector2(1, -2), c + Vector2(3, 2), Color("8a5a2b"), 1.0)
		"anvil":
			draw_rect(Rect2(c + Vector2(-5, -3), Vector2(10, 3)), Color("2e2e33"))
			draw_rect(Rect2(c + Vector2(-2, 0), Vector2(4, 2)), Color("2e2e33"))
			draw_rect(Rect2(c + Vector2(-4, 2), Vector2(8, 2)), Color("2e2e33"))
		"saw":
			draw_rect(Rect2(c + Vector2(-5, -2), Vector2(9, 4)), Color("c9ccd6"))
			draw_rect(Rect2(c + Vector2(3, -3), Vector2(3, 6)), Color("5b3a1c"))
		"spool":
			draw_rect(Rect2(c + Vector2(-3, -4), Vector2(6, 8)), Color("c64d4d"))
			draw_line(c + Vector2(-4, -4), c + Vector2(4, -4), ink, 1.5)
			draw_line(c + Vector2(-4, 4), c + Vector2(4, 4), ink, 1.5)
		"cross":
			draw_rect(Rect2(c + Vector2(-1.5, -4.5), Vector2(3, 9)), Color("e8e8e8"))
			draw_rect(Rect2(c + Vector2(-4.5, -1.5), Vector2(9, 3)), Color("e8e8e8"))
		"sword":
			draw_line(c + Vector2(-4, 4), c + Vector2(4, -4), Color("d8dbe3"), 2.0)
			draw_line(c + Vector2(-4, 0), c + Vector2(0, 4), Color("d9b44a"), 2.0)
		"star":
			var pts := PackedVector2Array()
			for i in 10:
				var r := 5.0 if i % 2 == 0 else 2.2
				var a := -PI / 2 + i * PI / 5
				pts.append(c + Vector2(cos(a), sin(a)) * r)
			draw_colored_polygon(pts, Color("9fc2ff"))
		"home":
			draw_colored_polygon(PackedVector2Array([c + Vector2(-5, 0), c + Vector2(0, -5), c + Vector2(5, 0)]), Color("c64d4d"))
			draw_rect(Rect2(c + Vector2(-3.5, 0), Vector2(7, 5)), ink)
			draw_rect(Rect2(c + Vector2(-1, 2), Vector2(2, 3)), Color("5b3a1c"))
		"bow":
			draw_arc(c + Vector2(2, 0), 5.0, PI * 0.6, PI * 1.4, 10, ink, 1.5)
			draw_line(c + Vector2(-2, -4), c + Vector2(-2, 4), ink, 1.0)


## The building's name above the roof, with a dark outline for readability.
func _label() -> void:
	var font := ThemeDB.fallback_font
	var text := String(info["name"])
	var size := 13
	var top := _p((_u0 + _u1) / 2.0, (_v0 + _v1) / 2.0, _wall_h + minf(_u1 - _u0, _v1 - _v0) * 18.0 + 22.0)
	var w := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
	var pos := top - Vector2(w / 2.0, 0)
	draw_string_outline(font, pos, text, HORIZONTAL_ALIGNMENT_LEFT, -1, size, 4, Color(0, 0, 0, 0.8))
	draw_string(font, pos, text, HORIZONTAL_ALIGNMENT_LEFT, -1, size, Color("f3e3b5"))


# --- Materials ----------------------------------------------------------------

static func _texture(material: String) -> Texture2D:
	if _textures.has(material):
		return _textures[material]
	# Pre-rendered materials (tools/blender/render_materials.py) when present.
	var rendered := "res://assets/rendered/materials/%s.png" % material
	if ResourceLoader.exists(rendered):
		_textures[material] = load(rendered) as Texture2D
		return _textures[material]
	var img := Image.create(TEX, TEX, false, Image.FORMAT_RGBA8)
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(material)
	match material:
		"stone":
			_noise_fill(img, Color("8c8a83"), 0.08, rng)
			for row in 4:  # staggered blocks with mortar
				var y := row * 8
				for x in TEX:
					img.set_pixel(x, y, Color("5f5d57"))
				var off := 0 if row % 2 == 0 else 8
				for x in range(off, TEX, 16):
					for yy in range(y, y + 8):
						img.set_pixel(x, yy, Color("5f5d57"))
		"plaster":
			_noise_fill(img, Color("d8ccb0"), 0.05, rng)
		"wood":
			_noise_fill(img, Color("8a6038"), 0.08, rng)
			for y in range(0, TEX, 6):
				for x in TEX:
					img.set_pixel(x, y, Color("5a3d22"))
		"red":
			_roof_tiles(img, Color("a64a32"), rng)
		"slate":
			_roof_tiles(img, Color("4f5966"), rng)
		"blue":
			_roof_tiles(img, Color("3e5f96"), rng)
		"thatch":
			_noise_fill(img, Color("b8964f"), 0.12, rng)
			for i in 60:
				var x := rng.randi_range(0, TEX - 1)
				var y := rng.randi_range(0, TEX - 4)
				for k in 4:
					img.set_pixel(x, y + k, Color("8c6d32"))
		_:
			_noise_fill(img, Color("999999"), 0.05, rng)
	var tex := ImageTexture.create_from_image(img)
	_textures[material] = tex
	return tex


static func _noise_fill(img: Image, base: Color, amount: float, rng: RandomNumberGenerator) -> void:
	for y in TEX:
		for x in TEX:
			img.set_pixel(x, y, base.lightened(rng.randf_range(-amount, amount)) if rng.randf() < 0.5 else base.darkened(rng.randf_range(0.0, amount)))


static func _roof_tiles(img: Image, base: Color, rng: RandomNumberGenerator) -> void:
	_noise_fill(img, base, 0.06, rng)
	for row in 4:
		var y := row * 8
		for x in TEX:
			img.set_pixel(x, y + 7, base.darkened(0.4))
			img.set_pixel(x, y + 6, base.darkened(0.2))
		var off := 0 if row % 2 == 0 else 4
		for x in range(off, TEX, 8):
			for yy in range(y, y + 7):
				img.set_pixel(x, yy, base.darkened(0.3))


## A door on the front-right wall (u = u1), for buildings facing a street to the east.
func _door_on_u() -> void:
	var v := _door_v()
	var pts := PackedVector2Array([_p(_u1, v - 0.26, 0), _p(_u1, v + 0.26, 0), _p(_u1, v + 0.26, 22), _p(_u1, v - 0.26, 22)])
	draw_colored_polygon(pts, Color("2e1c10"))
	draw_polyline(PackedVector2Array([pts[0], pts[3], pts[2], pts[1]]), Color("6a4828"), 2.0)
	draw_circle(_p(_u1, v - 0.16, 10), 1.2, Color("d9b44a"))
	draw_colored_polygon(PackedVector2Array([
		_p(_u1, v - 0.32, 0), _p(_u1, v + 0.32, 0), _p(_u1 + 0.25, v + 0.32, 0), _p(_u1 + 0.25, v - 0.32, 0),
	]), Color("8d8a80"))
