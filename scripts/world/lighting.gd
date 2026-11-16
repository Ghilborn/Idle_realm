class_name Lighting
extends CanvasLayer
## Light in the dark: torches, braziers, lanterns, campfires, hearths, candles, lit windows
## and the hero's own torch. Night (and the underground) tints the world dark through a
## CanvasModulate; this layer sits above the world, follows the camera, and adds soft warm
## glows on top, so lights stay bright while everything else darkens.
##
## Light sources register themselves:  Lighting.add(node, radius, color, offset, flicker)
## Buildings register their windows, which glow from dusk to dawn.

## How dark it is: 0 = broad day, 1 = night or underground (set by Main every frame).
static var night := 0.0
static var _sources: Array = []  # [{node, radius, color, offset, flicker, seed}]
static var _buildings: Array = []  # Buildings with windows that light up at night
static var _glow: Texture2D
static var _drawn_night := -1.0

var _canvas: Node2D


static func add(node: Node2D, radius: float, color: Color, offset: Vector2 = Vector2.ZERO, flicker: float = 0.0) -> void:
	_sources.append({"node": node, "radius": radius, "color": color, "offset": offset, "flicker": flicker, "seed": randf() * 10.0})
	if not node.tree_exiting.is_connected(_forget.bind(node)):
		node.tree_exiting.connect(_forget.bind(node))


static func _forget(node: Node2D) -> void:
	_sources = _sources.filter(func(s: Dictionary) -> bool: return s["node"] != node)
	_buildings.erase(node)


static func add_building(b: Node2D) -> void:
	if not _buildings.has(b):
		_buildings.append(b)
		if not b.tree_exiting.is_connected(_forget.bind(b)):
			b.tree_exiting.connect(_forget.bind(b))


## The kinds of prop that give light, as [radius, colour, flicker, height].
const PROP_LIGHTS := {
	"campfire": [190.0, Color(1.0, 0.62, 0.28), 0.18, 10.0],
	"torch": [170.0, Color(1.0, 0.66, 0.32), 0.15, 46.0],
	"wall_torch": [150.0, Color(1.0, 0.66, 0.32), 0.15, 50.0],
	"brazier": [200.0, Color(1.0, 0.6, 0.28), 0.16, 30.0],
	"lantern": [150.0, Color(1.0, 0.82, 0.48), 0.05, 44.0],
	"hearth": [150.0, Color(1.0, 0.58, 0.3), 0.14, 14.0],
	"forge": [140.0, Color(1.0, 0.5, 0.25), 0.12, 16.0],
	"candles": [70.0, Color(1.0, 0.85, 0.55), 0.08, 26.0],
	"altar": [110.0, Color(0.75, 0.82, 1.0), 0.04, 20.0],
	"orb": [90.0, Color(0.7, 0.75, 1.0), 0.06, 30.0],
	"cauldron": [80.0, Color(0.55, 1.0, 0.5), 0.08, 18.0],
}


func _ready() -> void:
	layer = 1
	follow_viewport_enabled = true
	_canvas = Node2D.new()
	var mat := CanvasItemMaterial.new()
	mat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	_canvas.material = mat
	_canvas.draw.connect(_draw_lights)
	add_child(_canvas)
	if _glow == null:
		var g := Gradient.new()
		g.offsets = PackedFloat32Array([0.0, 0.35, 1.0])
		g.colors = PackedColorArray([Color(1, 1, 1, 1), Color(1, 1, 1, 0.45), Color(1, 1, 1, 0)])
		var tex := GradientTexture2D.new()
		tex.gradient = g
		tex.fill = GradientTexture2D.FILL_RADIAL
		tex.fill_from = Vector2(0.5, 0.5)
		tex.fill_to = Vector2(1.0, 0.5)
		tex.width = 128
		tex.height = 128
		_glow = tex


func _process(_delta: float) -> void:
	_canvas.visible = night > 0.02
	if _canvas.visible:
		_canvas.queue_redraw()
	# Windows light up at dusk and go dark at dawn.
	if absf(night - _drawn_night) > 0.08 or (night == 0.0) != (_drawn_night == 0.0):
		_drawn_night = night
		for b in _buildings:
			if is_instance_valid(b):
				b.queue_redraw()


func _draw_lights() -> void:
	var view := get_viewport().get_canvas_transform().affine_inverse() * Rect2(Vector2.ZERO, get_viewport().get_visible_rect().size)
	view = view.grow(220.0)
	var t := Time.get_ticks_msec() / 1000.0
	for s: Dictionary in _sources:
		var node: Node2D = s["node"]
		if not is_instance_valid(node) or not node.is_visible_in_tree():
			continue
		var at: Vector2 = node.global_position + (s["offset"] as Vector2)
		if not view.has_point(at):
			continue
		var f := float(s["flicker"])
		var wob := 1.0 + f * (0.6 * sin(t * 9.0 + float(s["seed"])) + 0.4 * sin(t * 23.0 + float(s["seed"]) * 2.0))
		var r := float(s["radius"]) * wob
		var c: Color = s["color"]
		_canvas.draw_texture_rect(_glow, Rect2(at - Vector2(r, r * 0.62), Vector2(r * 2.0, r * 1.24)), false, Color(c.r, c.g, c.b, 0.55 * night))
		_canvas.draw_texture_rect(_glow, Rect2(at - Vector2(r, r) * 0.22, Vector2(r, r) * 0.44), false, Color(1.0, 0.95, 0.8, 0.5 * night))
	# Lit windows: a small warm glow at each.
	for b in _buildings:
		if not is_instance_valid(b) or not b.is_visible_in_tree():
			continue
		if not view.has_point(b.global_position):
			continue
		for p: Vector2 in b.get("window_points"):
			var at := b.global_position + p
			_canvas.draw_texture_rect(_glow, Rect2(at - Vector2(38, 26), Vector2(76, 52)), false, Color(1.0, 0.75, 0.4, 0.42 * night))
