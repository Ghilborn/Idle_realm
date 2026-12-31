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

## The colour the world's CanvasModulate is tinted right now (Main sets it); the kit glow sprites
## brighten by what it takes off, so they stay lit.
static var ambient := Color.WHITE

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
	"bog_iron_brazier": [175.0, Color(0.84, 0.92, 1.0), 0.12, 28.0, 0.95],
	"bog_rot_fungi": [85.0, Color(0.75, 0.42, 0.34), 0.05, 14.0, 0.48],
	"bog_cave_entrance": [110.0, Color(0.40, 1.0, 0.52), 0.08, 34.0, 0.5],
	"crater_pit": [190.0, Color(0.88, 0.12, 0.14), 0.12, 12.0, 1.45],
	"obsidian_fin_cyan_a": [110.0, Color(0.18, 0.88, 0.92), 0.06, 36.0, 0.72],
	"obsidian_fin_cyan_b": [110.0, Color(0.18, 0.88, 0.92), 0.06, 36.0, 0.72],
}


static var _book: Dictionary = GameData.load_json("res://data/art.json").get("lighting", {})  # (asked every frame)


static func _cfg() -> Dictionary:
	return _book


static func _col(key: String, fallback: Color) -> Color:
	var a: Variant = _cfg().get(key)
	return Color(float(a[0]), float(a[1]), float(a[2])) if a is Array and (a as Array).size() >= 3 else fallback


## Strength of the additive window and fire glow sprites of kit v3 (data/art.json "lighting").
static func glow_gain(n: float = 0.0) -> float:
	var c := _cfg()
	var dusk_at := clampf(float(c.get("dusk_at", 0.5)), 0.05, 0.95)
	var g := float(c.get("glow_gain", 1.0))
	var deep := float(c.get("glow_night_gain", g))  # (the full-night strength: windows blow out less)
	return lerpf(g, deep, clampf((n - dusk_at) / (1.0 - dusk_at), 0.0, 1.0))


## The world's tint for a darkness `n` (0 day .. 1 night). `night_tint` is the deep night colour (from
## data/life.json). Kit v1/v2: day white fading to night (as it always was). Kit v3 (data/art.json
## "lighting"): day white, then dusk (`dusk_tint`, as measured in G8) when `dusk_at` of the way to
## night, then night. Underground: its own colour.
static func ambient_color(n: float, night_tint: Color, underground: bool, dungeon_style: String = "") -> Color:
	var c := _cfg()
	if underground:
		if dungeon_style == "swamp_cave":
			return _col("swamp_cave", Color(0.24, 0.26, 0.22))
		if dungeon_style == "corrupted_oasis":
			return _col("corrupted_oasis", Color(0.42, 0.31, 0.26))
		return _col("underground", Color(0.3, 0.28, 0.38))
	if BuildingKit.kit_version() < 3 or c.is_empty():
		return Color.WHITE.lerp(night_tint, n)
	var dusk_at := clampf(float(c.get("dusk_at", 0.5)), 0.05, 0.95)
	var dusk := _col("dusk_tint", Color(0.65, 0.665, 0.8))
	var deep := _col("night_tint", night_tint)
	if n <= dusk_at:
		return Color.WHITE.lerp(dusk, n / dusk_at)
	return dusk.lerp(deep, (n - dusk_at) / (1.0 - dusk_at))


## False with the 3D view: the lights are kept (it reads them), but shine on nothing 2D.
static var on_2d := true


static func add(node: Node2D, radius: float, color: Color, offset: Vector2 = Vector2.ZERO, flicker: float = 0.0, energy_at_night: float = 1.1) -> LightGlow:
	var g := LightGlow.new()
	g.setup(radius, color, offset, flicker, energy_at_night)
	if not on_2d:
		g.range_item_cull_mask = 0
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
		if (night <= 0.02 and l.day_floor <= 0.02) or not l.is_visible_in_tree() or (view.has_area() and not view.has_point(l.global_position)):
			l.enabled = false
			continue
		l.update_light(night, t)
