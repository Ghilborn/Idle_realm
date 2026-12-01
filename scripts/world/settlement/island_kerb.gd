class_name IslandKerb
extends Node2D
## One edge cell of a planted island of an open city: the piece of the island's rounded kerb that lies
## in this cell, drawn in code (no art file) in the stone hue of the paving, and the grass of the island
## inside the curve. Segments come from IslandCurve (a smooth curve of constant width and height, always
## inside the blocked cells). Y-sorted on its cell like everything else; the cell is blocked
## (SettlementTown makes it a prop), so the hero passes in front of or behind each piece.
##
## The grass is a child node one z level below the objects, textured with the cell's own grass ground tile
## so it matches the island's inner cells; outside the curve the cell shows the paving.

var cell := Vector2i.ZERO
var _segs: Array = []  # PackedVector2Array(a_out, b_out, b_in, a_in) in tile units from the cell centre
var _grass: Array = []
var _lift := 0.0
var _height := 6.0
var _top := Color(0.72, 0.70, 0.65)
var _lit := Color(0.54, 0.52, 0.49)
var _dark := Color(0.43, 0.41, 0.39)
var _inner_shade := 0.82
var _line := Color(0, 0, 0, 0.2)


func setup(world: WorldMap, the_cell: Vector2i, level: int, piece: Dictionary) -> void:
	cell = the_cell
	_segs = piece.get("segs", [])
	_grass = piece.get("grass", [])
	position = world.map_to_local(cell)
	_lift = Heights.level_px() * level
	var c := IslandCurve.cfg()
	_height = float(c.get("height", 6.0))
	_top = _colour(c.get("top", []), _top)
	_lit = _colour(c.get("side_lit", []), _lit)
	_dark = _colour(c.get("side_dark", []), _dark)
	_inner_shade = float(c.get("inner_shade", 0.82))
	_line = Color(0, 0, 0, float(c.get("line_alpha", 0.2)))
	name = "Kerb_%d_%d" % [cell.x, cell.y]
	if not _grass.is_empty():
		var lawn := _Lawn.new()
		lawn.z_index = -1  # (above the ground and the grass carpet, below everything standing)
		lawn.position = Vector2(0, -_lift)
		lawn.polys = _lawn_polys()
		var look := TerrainArt.ground_patch(world.generator, cell)
		lawn.texture = look.get("texture")
		lawn.origin = look.get("origin", Vector2.ZERO)
		lawn.scale_px = float(look.get("scale", 1.0))
		lawn.carpet = look.get("carpet")
		lawn.carpet_origin = look.get("carpet_origin", Vector2.ZERO)
		add_child(lawn)
	queue_redraw()


static func _colour(a: Variant, fallback: Color) -> Color:
	if a is Array and (a as Array).size() >= 3:
		return Color(float(a[0]), float(a[1]), float(a[2]))
	return fallback


## Screen position (pixels from the cell centre) of a point in tile units, `z` pixels up.
func _p(v: Vector2, z: float = 0.0) -> Vector2:
	return Vector2((v.x - v.y) * 32.0, (v.x + v.y) * 16.0 - z)


func _lawn_polys() -> Array:
	var out: Array = []
	for g: PackedVector2Array in _grass:
		var pts := PackedVector2Array()
		for v in g:
			pts.append(_p(v))
		var grown := Geometry2D.offset_polygon(pts, 3.0)  # (a hair wider: no paving showing through along the cell edges)
		if grown.is_empty():
			out.append(pts)
		else:
			out.append_array(grown)
	return out


## Shade of a face by its outward normal (tile units, x right and y down): the lower-left faces are
## lit (light from the upper left), the lower-right ones are dark.
func _shade(n: Vector2) -> Color:
	var t := clampf(0.5 + 0.5 * (n.y - n.x) / sqrt(2.0), 0.0, 1.0)
	return _dark.lerp(_lit, t)


func _draw() -> void:
	var h := _height
	for s: PackedVector2Array in _segs:
		var a := s[0]
		var b := s[1]
		var d := b - a
		if d.length_squared() < 0.000001:
			continue
		var out := Vector2(d.y, -d.x).normalized()  # outward (the island is on the right of a -> b)
		var ai := s[3]
		var bi := s[2]
		var facing := out.x + out.y  # > 0: faces the viewer (down the screen)
		if facing > 0.0:  # the outside wall, down to the paving
			_quad(_p(a, 0.0), _p(b, 0.0), _p(b, h), _p(a, h), _shade(out))
		else:  # the inside wall, seen over the far side of the ring, down to the grass
			var c := _shade(-out)
			_quad(_p(ai, 0.0), _p(bi, 0.0), _p(bi, h), _p(ai, h), Color(c.r * _inner_shade, c.g * _inner_shade, c.b * _inner_shade))
	for s: PackedVector2Array in _segs:
		if (s[1] - s[0]).length_squared() < 0.000001:
			continue
		var o0 := _p(s[0], h)
		var o1 := _p(s[1], h)
		_quad(o0, o1, _p(s[2], h), _p(s[3], h), _top)
		draw_line(o0, o1, _line, 1.0)


## A quadrilateral as two triangles (a thin quad can twist, which a polygon cannot draw).
func _quad(a: Vector2, b: Vector2, c: Vector2, d: Vector2, color: Color) -> void:
	if absf((b - a).cross(c - a)) > 0.05:
		draw_colored_polygon(PackedVector2Array([a, b, c]), color)
	if absf((c - a).cross(d - a)) > 0.05:
		draw_colored_polygon(PackedVector2Array([a, c, d]), color)


## The grass inside the curve, drawn flat on the ground (a child node of its own, see above).
class _Lawn:
	extends Node2D
	var polys: Array = []
	var texture: Texture2D
	var origin := Vector2.ZERO  # texture pixel of the cell centre
	var scale_px := 1.0
	var carpet: Texture2D  # the lawn blades over the ground
	var carpet_origin := Vector2.ZERO

	func _ready() -> void:
		queue_redraw()

	func _draw() -> void:
		for pts: PackedVector2Array in polys:
			draw_colored_polygon(pts, Color(0.18, 0.31, 0.09))  # (under the textured lawn: its soft edge pixels must not show the paving as a pale line)
			if texture != null:
				var uvs := PackedVector2Array()
				var sz := texture.get_size()
				for p in pts:
					uvs.append((origin + p * scale_px) / sz)
				draw_colored_polygon(pts, Color.WHITE, uvs, texture)
				if carpet != null:
					var cuv := PackedVector2Array()
					var csz := carpet.get_size()
					for p in pts:
						cuv.append((carpet_origin + p * scale_px) / csz)
					draw_colored_polygon(pts, Color.WHITE, cuv, carpet)
			else:
				draw_colored_polygon(pts, Color(0.36, 0.5, 0.22))
