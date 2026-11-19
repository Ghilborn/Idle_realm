class_name WallBlock
extends Node2D
## A placeholder block for a settlement's fortifications (roadmap 14.3, until the new kit in
## 14.11): a stretch of wall one cell long, a tower, a gatehouse tower or a water gate. Flat
## shaded faces, a lighter top with a darker rim; castle walls a little taller and darker.
## Sits on its front-most cell (Y-sorted with everyone else), lifted by its ground's level.

const HEIGHTS := {"wall": 72.0, "tower": 112.0, "gatehouse": 124.0, "water_gate": 56.0}
const CASTLE_EXTRA := 16.0
const TOWN_STONE := Color(0.52, 0.52, 0.54)
const CASTLE_STONE := Color(0.46, 0.44, 0.5)

var piece: Dictionary
var _u0: float
var _u1: float
var _v0: float
var _v1: float
var _h: float
var _lift: float


func setup(world: WorldMap, the_piece: Dictionary) -> void:
	piece = the_piece
	var rect: Rect2i = piece["rect"]
	position = world.map_to_local(rect.end - Vector2i.ONE)
	material = WorldMap.see_through
	var inset := 0.02
	_u0 = -(rect.size.x - 1) - 0.5 + inset
	_u1 = 0.5 - inset
	_v0 = -(rect.size.y - 1) - 0.5 + inset
	_v1 = 0.5 - inset
	var kind := String(piece.get("kind", "wall"))
	_h = float(HEIGHTS.get(kind, 72.0)) + (CASTLE_EXTRA if String(piece.get("owner", "")) == "castle" else 0.0)
	_lift = Heights.level_px() * int(piece.get("level", 0))
	name = "Wall_%s_%d_%d" % [kind, rect.position.x, rect.position.y]
	queue_redraw()


func _p(u: float, v: float, z: float) -> Vector2:
	return Vector2((u - v) * 32.0, (u + v) * 16.0 - z - _lift)


func _draw() -> void:
	var stone := CASTLE_STONE if String(piece.get("owner", "")) == "castle" else TOWN_STONE
	var lit := stone
	var shade := stone.darkened(0.32)
	var top := stone.lightened(0.12)
	var h := _h
	draw_colored_polygon(PackedVector2Array([_p(_u0, _v1, 0), _p(_u1, _v1, 0), _p(_u1, _v1, h), _p(_u0, _v1, h)]), lit)
	draw_colored_polygon(PackedVector2Array([_p(_u1, _v1, 0), _p(_u1, _v0, 0), _p(_u1, _v0, h), _p(_u1, _v1, h)]), shade)
	var lid := PackedVector2Array([_p(_u0, _v0, h), _p(_u1, _v0, h), _p(_u1, _v1, h), _p(_u0, _v1, h)])
	draw_colored_polygon(lid, top)
	var outline := lid.duplicate()
	outline.append(lid[0])
	draw_polyline(outline, Color(0, 0, 0, 0.3), 1.0)
	draw_line(_p(_u1, _v1, 0), _p(_u1, _v1, h), Color(0, 0, 0, 0.25), 1.0)
	if String(piece.get("kind", "")) == "water_gate":
		# The arch the water runs under: a dark opening along the foot.
		draw_colored_polygon(PackedVector2Array([_p(_u0 + 0.2, _v1, 0), _p(_u1 - 0.2, _v1, 0), _p(_u1 - 0.2, _v1, 30), _p(_u0 + 0.2, _v1, 30)]), Color(0.08, 0.1, 0.14, 0.85))
