class_name PropArt
extends Node2D
## A small location prop drawn in code (placeholder art): grave, fence, tent, campfire,
## altar, standing stone, palisade stake or crate. Sits on its cell (Y-sorted with the
## hero), hidden until that cell has been explored. Campfires flicker; altars glow.

var kind := ""
var cell: Vector2i
var _t := 0.0
var _seed := 0.0


func setup(world: WorldMap, at: Vector2i, prop_kind: String) -> void:
	kind = prop_kind
	cell = at
	position = world.map_to_local(at)
	_seed = float(posmod(hash([at.x, at.y]), 1000)) / 1000.0
	set_process(kind == "campfire" or kind == "altar")
	queue_redraw()


func _process(delta: float) -> void:
	_t += delta
	queue_redraw()


## Isometric helper: a box `w` x `d` tiles (fractions) and `h` pixels tall, centred on the cell.
func _box(w: float, d: float, h: float, top: Color, left: Color, right: Color, lift: float = 0.0) -> void:
	var hw := 32.0 * w
	var hd := 16.0 * d
	var base := Vector2(0, -lift)
	var n := base + Vector2(0, -hd)
	var e := base + Vector2(hw, 0)
	var s := base + Vector2(0, hd)
	var wv := base + Vector2(-hw, 0)
	var up := Vector2(0, -h)
	draw_colored_polygon(PackedVector2Array([wv, s, s + up, wv + up]), left)
	draw_colored_polygon(PackedVector2Array([s, e, e + up, s + up]), right)
	draw_colored_polygon(PackedVector2Array([n + up, e + up, s + up, wv + up]), top)


func _draw() -> void:
	match kind:
		"grave":
			draw_colored_polygon(_ellipse(Vector2(0, 3), 12, 5), Color(0.25, 0.2, 0.15, 0.6))
			if _seed < 0.35:
				# Wooden cross.
				draw_rect(Rect2(-1.5, -18, 3, 20), Color("6b4a2b"))
				draw_rect(Rect2(-6, -13, 12, 3), Color("6b4a2b"))
			else:
				var stone := Color("8e8c86").lerp(Color("6d6b66"), _seed)
				_box(0.18, 0.08, 16 + _seed * 6, stone.lightened(0.15), stone, stone.darkened(0.3), -2)
				draw_circle(Vector2(0, -16 - _seed * 6), 5.5, stone.lightened(0.1))
		"fence":
			var wood := Color("7a5634")
			for x in [-10.0, 10.0]:
				draw_rect(Rect2(x - 1.5, -16 + x * 0.5, 3, 16), wood.darkened(0.2))
			draw_line(Vector2(-11, -12 - 5), Vector2(11, -12 + 5), wood, 2.0)
			draw_line(Vector2(-11, -6 - 5), Vector2(11, -6 + 5), wood, 2.0)
		"tent":
			var canvas := Color("cdbb8f").lerp(Color("a3895c"), _seed)
			var apex := Vector2(0, -34)
			draw_colored_polygon(PackedVector2Array([Vector2(-26, 2), Vector2(0, 14), apex]), canvas)
			draw_colored_polygon(PackedVector2Array([Vector2(0, 14), Vector2(26, 2), apex]), canvas.darkened(0.25))
			draw_colored_polygon(PackedVector2Array([Vector2(-6, 11), Vector2(4, 13), Vector2(-1, -12)]), Color("2b2016"))
			draw_line(apex, apex + Vector2(0, -6), Color("5a3d22"), 2.0)
		"campfire":
			for i in 7:
				var a := TAU * i / 7.0
				draw_circle(Vector2(cos(a) * 9, sin(a) * 4.5), 3.0, Color("6e6a64"))
			draw_line(Vector2(-7, -1), Vector2(7, 2), Color("5a3d22"), 3.0)
			draw_line(Vector2(-6, 3), Vector2(6, -2), Color("4a3220"), 3.0)
			var f := 1.0 + 0.18 * sin(_t * 11.0 + _seed * 6.0) + 0.1 * sin(_t * 23.0)
			draw_colored_polygon(PackedVector2Array([Vector2(-6, 0), Vector2(6, 0), Vector2(0, -18 * f)]), Color("e8672a"))
			draw_colored_polygon(PackedVector2Array([Vector2(-3.5, 0), Vector2(3.5, 0), Vector2(0, -11 * f)]), Color("ffd35a"))
			draw_circle(Vector2(0, -4), 22.0, Color(1.0, 0.6, 0.2, 0.08 * f))
		"altar":
			_box(0.55, 0.55, 12, Color("a9a59b"), Color("8a867c"), Color("6c695f"))
			_box(0.35, 0.35, 6, Color("bdb9ae"), Color("9a968b"), Color("7a776d"), 12)
			var g := 0.75 + 0.25 * sin(_t * 2.2)
			draw_circle(Vector2(0, -26), 6.0, Color(0.6, 0.8, 1.0, 0.9 * g))
			draw_circle(Vector2(0, -26), 13.0, Color(0.6, 0.8, 1.0, 0.18 * g))
		"standing_stone":
			var s := Color("8f8e88").lerp(Color("74726b"), _seed)
			_box(0.22, 0.16, 30 + _seed * 14, s.lightened(0.12), s, s.darkened(0.3))
		"palisade":
			var wood := Color("8a6038").lerp(Color("6b4a2b"), _seed)
			for x in [-12.0, 0.0, 12.0]:
				var h := 26.0 + fposmod(x * 7.0 + _seed * 9.0, 6.0)
				var top := Vector2(x, -h + x * 0.5)
				draw_rect(Rect2(x - 3, top.y + 4, 6, h - 4), wood)
				draw_colored_polygon(PackedVector2Array([Vector2(x - 3, top.y + 4), Vector2(x + 3, top.y + 4), top]), wood.lightened(0.15))
				draw_line(Vector2(x + 2.5, top.y + 4), Vector2(x + 2.5, top.y + h), wood.darkened(0.3), 1.0)
		"crate":
			_box(0.45, 0.45, 18, Color("b08a55"), Color("8f6a3c"), Color("6e4f2b"))
			draw_line(Vector2(-14, -6), Vector2(0, 2), Color("5a3d22"), 1.5)
			draw_line(Vector2(0, 2), Vector2(14, -6), Color("4a3220"), 1.5)


static func _ellipse(c: Vector2, rx: float, ry: float) -> PackedVector2Array:
	var pts := PackedVector2Array()
	for i in 16:
		var a := TAU * i / 16.0
		pts.append(c + Vector2(cos(a) * rx, sin(a) * ry))
	return pts
