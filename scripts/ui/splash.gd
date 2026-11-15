extends Control
## Studio splash: "Skunk Season Games", drawn in code (a sitting skunk with its tail up),
## fading in and out. Tap to skip. Developer launches (any command-line options) skip
## straight into the game.

const HOLD := 1.6
const FADE := 0.6

var _done := false


func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	var args := Array(OS.get_cmdline_user_args())
	if args.any(func(a: String) -> bool: return a.begins_with("--menu")):
		get_tree().change_scene_to_file.call_deferred("res://scenes/menu.tscn")  # dev: --menu=create
		return
	if not args.is_empty():
		get_tree().change_scene_to_file.call_deferred("res://scenes/main.tscn")
		return
	var bg := ColorRect.new()
	bg.color = Color("0d0d10")
	bg.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(bg)
	var logo := _Logo.new()
	logo.set_anchors_preset(Control.PRESET_FULL_RECT)
	logo.modulate.a = 0.0
	add_child(logo)
	var tw := create_tween()
	tw.tween_property(logo, "modulate:a", 1.0, FADE)
	tw.tween_interval(HOLD)
	tw.tween_property(logo, "modulate:a", 0.0, FADE)
	tw.tween_callback(_next)


func _gui_input(event: InputEvent) -> void:
	if (event is InputEventMouseButton and event.pressed) or (event is InputEventScreenTouch and event.pressed):
		_next()


func _next() -> void:
	if _done:
		return
	_done = true
	get_tree().change_scene_to_file("res://scenes/menu.tscn")


## The logo: a skunk and the studio name.
class _Logo extends Control:
	func _ready() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		resized.connect(queue_redraw)

	func _draw() -> void:
		var c := size / 2.0 + Vector2(0, -90)
		var black := Color("1d1c21")
		var edge := Color("4a4856")
		var white := Color("f4f1ea")
		# The tail: a bushy plume rising from the rump and curling over at the tip.
		var tail := _smooth([Vector2(55, 55), Vector2(105, 10), Vector2(125, -70), Vector2(110, -150), Vector2(65, -190), Vector2(25, -175)], 10)
		var tail_w: Array[float] = []
		for i in tail.size():
			var t := float(i) / (tail.size() - 1)
			tail_w.append(lerpf(22.0, 52.0, minf(t * 2.2, 1.0)) * (1.0 - 0.45 * maxf(0.0, t - 0.75) / 0.25))
		var tail_poly := _ribbon(tail, tail_w, c)
		draw_colored_polygon(_grow(tail_poly, c), edge)
		draw_colored_polygon(tail_poly, black)
		# Body and head.
		_ellipse(c + Vector2(0, 45), Vector2(84, 66), edge)
		_ellipse(c + Vector2(0, 45), Vector2(80, 62), black)
		_ellipse(c + Vector2(-78, 0), Vector2(46, 40), edge)
		_ellipse(c + Vector2(-78, 0), Vector2(42, 36), black)
		draw_colored_polygon(PackedVector2Array([c + Vector2(-108, -8), c + Vector2(-150, 16), c + Vector2(-104, 24)]), black)
		draw_circle(c + Vector2(-150, 16), 6, Color("3a3a3a"))
		draw_colored_polygon(PackedVector2Array([c + Vector2(-98, -28), c + Vector2(-92, -56), c + Vector2(-78, -34)]), black)
		draw_colored_polygon(PackedVector2Array([c + Vector2(-68, -34), c + Vector2(-56, -58), c + Vector2(-50, -30)]), black)
		# The white stripe: from the brow, over the back and up the tail.
		var spine := _smooth([Vector2(-104, -18), Vector2(-80, -36), Vector2(-40, -18), Vector2(10, -16), Vector2(50, 0), Vector2(85, 10),
			Vector2(115, -40), Vector2(122, -100), Vector2(108, -150), Vector2(70, -182)], 8)
		var stripe_w: Array[float] = []
		for i in spine.size():
			var t := float(i) / (spine.size() - 1)
			stripe_w.append(lerpf(4.0, 14.0, minf(t * 3.0, 1.0)) * (1.0 - 0.6 * maxf(0.0, t - 0.8) / 0.2))
		draw_colored_polygon(_ribbon(spine, stripe_w, c), white)
		# Eye.
		draw_circle(c + Vector2(-100, -4), 6, white)
		draw_circle(c + Vector2(-101, -4), 3, Color("101010"))
		# Feet.
		_ellipse(c + Vector2(-38, 106), Vector2(18, 10), black)
		_ellipse(c + Vector2(34, 106), Vector2(18, 10), black)
		_draw_name()

	## Catmull-Rom smoothing through `pts`, `steps` samples per segment.
	func _smooth(pts: Array[Vector2], steps: int) -> PackedVector2Array:
		var out := PackedVector2Array()
		for i in pts.size() - 1:
			var p0 := pts[maxi(i - 1, 0)]
			var p1 := pts[i]
			var p2 := pts[i + 1]
			var p3 := pts[mini(i + 2, pts.size() - 1)]
			for s in steps:
				var t := float(s) / steps
				var t2 := t * t
				var t3 := t2 * t
				out.append(0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3))
		out.append(pts[pts.size() - 1])
		return out

	## A band of the given half-widths along a path (offset by `origin`).
	func _ribbon(path: PackedVector2Array, widths: Array[float], origin: Vector2) -> PackedVector2Array:
		var left := PackedVector2Array()
		var right := PackedVector2Array()
		for i in path.size():
			var a := path[maxi(i - 1, 0)]
			var b := path[mini(i + 1, path.size() - 1)]
			var n := (b - a).normalized().orthogonal()
			left.append(origin + path[i] + n * widths[i])
			right.append(origin + path[i] - n * widths[i])
		right.reverse()
		left.append_array(right)
		return left

	func _grow(poly: PackedVector2Array, _origin: Vector2) -> PackedVector2Array:
		var grown := Geometry2D.offset_polygon(poly, 4.0)
		return grown[0] if not grown.is_empty() else poly

	func _ellipse(center: Vector2, radii: Vector2, color: Color) -> void:
		var pts := PackedVector2Array()
		for i in 40:
			var a := TAU * i / 40.0
			pts.append(center + Vector2(cos(a) * radii.x, sin(a) * radii.y))
		draw_colored_polygon(pts, color)

	func _draw_name() -> void:
		var c := size / 2.0 + Vector2(0, -90)
		var white := Color("f4f1ea")
		# Name.
		var font := ThemeDB.fallback_font
		var title := "SKUNK SEASON"
		var sub := "G A M E S"
		var tw := font.get_string_size(title, HORIZONTAL_ALIGNMENT_LEFT, -1, 56).x
		draw_string(font, Vector2(size.x / 2.0 - tw / 2.0, c.y + 210), title, HORIZONTAL_ALIGNMENT_LEFT, -1, 56, white)
		var sw := font.get_string_size(sub, HORIZONTAL_ALIGNMENT_LEFT, -1, 30).x
		draw_string(font, Vector2(size.x / 2.0 - sw / 2.0, c.y + 256), sub, HORIZONTAL_ALIGNMENT_LEFT, -1, 30, Color("c9a3ff"))
