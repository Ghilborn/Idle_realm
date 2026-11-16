class_name Lighting
extends Node
## Light in the dark: torches, braziers, lanterns, campfires, hearths, candles, lit windows
## and the hero's own torch. At night (and underground) a CanvasModulate tints the world deep
## dark; each source carries a real 2D light (LightGlow) that brightens what it falls on, warm
## and fading out with distance, so the ground and trees round a torch glow while the rest of
## the world stays in shadow. Only the lights near the camera are switched on.
##
##   Lighting.add(node, radius, color, offset, flicker)   - a light on a prop, the hero...
##   Lighting.add_building(building)                       - a soft glow from its windows

## How dark it is: 0 = broad day, 1 = night (set by Main every frame; underground ~0.85).
static var night := 0.0

static var _lights: Array = []  # every LightGlow
static var _glow: Texture2D
static var _windows: Array = []  # buildings whose window glass turns warm at night
static var _drawn_night := -1.0

## The kinds of prop that give light, as [radius, colour, flicker, height, energy].
const PROP_LIGHTS := {
	"campfire": [190.0, Color(1.0, 0.6, 0.3), 0.16, 10.0, 1.3],
	"torch": [170.0, Color(1.0, 0.65, 0.32), 0.14, 46.0, 1.2],
	"wall_torch": [150.0, Color(1.0, 0.65, 0.32), 0.14, 50.0, 1.1],
	"brazier": [200.0, Color(1.0, 0.6, 0.3), 0.15, 30.0, 1.3],
	"lantern": [150.0, Color(1.0, 0.8, 0.5), 0.04, 44.0, 1.0],
	"hearth": [150.0, Color(1.0, 0.58, 0.3), 0.12, 14.0, 1.1],
	"forge": [130.0, Color(1.0, 0.5, 0.25), 0.1, 16.0, 1.0],
	"candles": [80.0, Color(1.0, 0.82, 0.55), 0.06, 26.0, 0.8],
	"altar": [110.0, Color(0.75, 0.82, 1.0), 0.03, 20.0, 0.8],
	"orb": [90.0, Color(0.7, 0.75, 1.0), 0.05, 30.0, 0.8],
	"waystone_portal": [170.0, Color(0.45, 0.62, 1.0), 0.05, 34.0, 1.2],
	"cauldron": [80.0, Color(0.55, 1.0, 0.5), 0.06, 18.0, 0.7],
}


static func add(node: Node2D, radius: float, color: Color, offset: Vector2 = Vector2.ZERO, flicker: float = 0.0, energy_at_night: float = 1.1) -> LightGlow:
	var g := LightGlow.new()
	g.setup(radius, color, offset, flicker, energy_at_night)
	node.add_child(g)
	_lights.append(g)
	g.tree_exiting.connect(func() -> void: _lights.erase(g))
	return g


## A building: a soft warm light at its front, as if from the windows.
static func add_building(b: Node2D) -> void:
	_windows.append(b)
	b.tree_exiting.connect(func() -> void: _windows.erase(b))
	add(b, 110.0, Color(1.0, 0.72, 0.42), Vector2(0, -40), 0.0, 0.4)


static func glow_texture() -> Texture2D:
	if _glow == null:
		var g := Gradient.new()
		# Bright at the heart, then a long soft tail so the light diffuses into the dark.
		g.offsets = PackedFloat32Array([0.0, 0.12, 0.35, 0.6, 0.82, 1.0])
		g.colors = PackedColorArray([Color(1, 1, 1, 1), Color(0.88, 0.88, 0.88, 1), Color(0.55, 0.55, 0.55, 1), Color(0.26, 0.26, 0.26, 1), Color(0.08, 0.08, 0.08, 1), Color(0, 0, 0, 1)])
		var tex := GradientTexture2D.new()
		tex.gradient = g
		tex.fill = GradientTexture2D.FILL_RADIAL
		tex.fill_from = Vector2(0.5, 0.5)
		tex.fill_to = Vector2(1.0, 0.5)
		tex.width = 128
		tex.height = 128
		_glow = tex
	return _glow


func _process(_delta: float) -> void:
	if absf(night - _drawn_night) > 0.05 or (night <= 0.02) != (_drawn_night <= 0.02):
		_drawn_night = night
		for b in _windows:
			if is_instance_valid(b):
				b.queue_redraw()
	var t := Time.get_ticks_msec() / 1000.0
	var view := Rect2()
	var vp := get_viewport()
	if vp != null:
		view = vp.get_canvas_transform().affine_inverse() * Rect2(Vector2.ZERO, vp.get_visible_rect().size)
		view = view.grow(420.0)
	for g in _lights:
		var l := g as LightGlow
		if not is_instance_valid(l):
			continue
		if night <= 0.02 or not l.is_visible_in_tree() or (view.has_area() and not view.has_point(l.global_position)):
			l.enabled = false
			continue
		l.update_light(night, t)
