class_name HorseMount
extends Node2D
## The horse under a riding hero, drawn in code (no art yet) in front of the rider's legs (so the
## rider sits in the saddle), facing the hero's way (one of the
## 8 sheet directions) with a walking gait while moving. The hero's own sprite sits on top,
## raised to the saddle (Horses.seat).

var coat := Color("6a4026")
var facing := 6  # HeroSprites row (6 = facing the camera)
var moving := false
var seat := Vector2(0, -57)  # where the rider's hips are (Horses.seat)
var hip := 30.0  # hips above the feet on the rider's sheet
var trousers := Color("3c3a46")
## The rider's own layers and colours (Hero._look_layers, gear_tints): their legs astride are drawn from the
## "ride_<layer>" sheets (tools/blender/render_ride.py), over the horse and under the upper body.
var rider: Array[String] = []
var rider_tints: Dictionary = {}
var _worn := ""
var _legs_art: Node2D

static var _ride_meta: Dictionary = {}
var _t := 0.0


var sheet := Horses.SHEET
var coat_name := "Bay"
var breed := "riding_horse"
var _shown_look := ""
var _spr: AnimatedSprite2D


func _ready() -> void:
	if not HeroSprites.has_layer(Horses.SHEET):
		return
	_spr = AnimatedSprite2D.new()
	add_child(_spr)
	_show_sheet()
	_legs_art = Node2D.new()
	add_child(_legs_art)  # the rider's legs go over the voxel horse


func _process(delta: float) -> void:
	_t += delta * (2.4 if moving else 0.4)
	if _spr != null:
		var anim := "%s_%s" % ["gallop" if moving else "stand", HeroSprites.DIR_NAMES[facing]]
		if _spr.animation != anim or not _spr.is_playing():
			_spr.play(anim)
		if "%s/%s" % [coat_name, breed] != _shown_look:
			_show_sheet()
		_dress_rider()
	queue_redraw()


## The ride sheets for these layers, bottom first (the bare legs, then what is worn on them).
static func ride_sheets(layers: Array[String]) -> Array[String]:
	var out: Array[String] = []
	for layer in layers:
		var name := "ride_" + layer
		if HeroSprites.has_layer(name) and not out.has(name):
			out.append(name)
	return out


func _dress_rider() -> void:
	var sheets := ride_sheets(rider)
	var look := "%s/%d/%s" % [sheets, facing, rider_tints]
	_legs_art.position = seat + Vector2(0, hip)  # (the rider's own feet-level origin, as for the upper body)
	if look == _worn:
		return
	_worn = look
	for c in _legs_art.get_children():
		_legs_art.remove_child(c)
		c.queue_free()
	for name in sheets:
		if not _ride_meta.has(name):
			_ride_meta[name] = GameData.load_json("res://assets/rendered/layers/%s.json" % name)
		var meta: Dictionary = _ride_meta[name]
		var e: Array = (meta["anims"] as Dictionary)["ride"][facing][0]
		if float(e[3]) <= 0.0:
			continue
		var part := Sprite2D.new()
		part.texture = load("res://assets/rendered/layers/" + String((meta["pages"] as Array)[int(e[0])])) as Texture2D
		part.region_enabled = true
		part.region_rect = Rect2(float(e[1]), float(e[2]), float(e[3]), float(e[4]))
		part.centered = false
		part.scale = Vector2.ONE / HeroSprites.TEX_SCALE
		part.position = Vector2(float(e[5]), float(e[6])) / HeroSprites.TEX_SCALE
		HeroSprites.set_tints(part, rider_tints)
		_legs_art.add_child(part)


func _draw() -> void:
	if _spr != null:
		return
	var ang := (facing - 4) * PI / 4.0
	var screen := Vector2(cos(ang), sin(ang) * 0.5)
	var fore := screen.length()
	var u := screen.normalized()
	var w := Vector2(-u.y, u.x)
	var away := sin(ang) < -0.3
	var dark := coat.darkened(0.35)
	var mane := coat.darkened(0.6)
	var a := 18.0 + 15.0 * fore  # half length of the body as seen
	var body := Vector2(0, -32)
	# Shadow.
	draw_colored_polygon(_ellipse(Vector2(0, 2), a + 8.0, 9.0, Vector2(1, 0)), Color(0, 0, 0, 0.25))
	# Legs: four, swinging in pairs when walking.
	for side in [-1.0, 1.0]:
		for end in [-0.6, 0.6]:
			var swing: float = sin(_t * TAU + (0.0 if side * end > 0.0 else PI)) * 4.0 if moving else 0.0
			var top: Vector2 = body + u * a * end + w * side * 5.0 + Vector2(0, 8)
			var foot: Vector2 = Vector2(top.x, 0.0) + u * swing
			draw_line(top, foot, dark, 4.5)
			draw_line(foot, foot + Vector2(0, -3), Color("2a2018"), 4.5)  # hooves
	# Tail behind, then (if facing away) the head before the body.
	var rump := body - u * a
	draw_line(rump + Vector2(0, -4), rump - u * 9.0 + Vector2(0, 14 + sin(_t * TAU) * 2.0), mane, 5.0)
	var neck_base := body + u * a * 0.85 + Vector2(0, -6)
	var head := neck_base + u * 13.0 + Vector2(0, -12)
	if away:
		_head(neck_base, head, u, dark, mane)
	draw_colored_polygon(_ellipse(body, a, 11.0, u), coat)
	draw_colored_polygon(_ellipse(body + Vector2(0, -5), a * 0.85, 6.0, u), coat.lightened(0.1))
	# Saddle and blanket.
	draw_colored_polygon(_ellipse(body + Vector2(0, -9), 11.0, 7.0, u), Color("6a2e22"))
	draw_colored_polygon(_ellipse(body + Vector2(0, -11), 8.0, 4.5, u), Color("4a3020"))
	if not away:
		_head(neck_base, head, u, dark, mane)


func _head(base: Vector2, head: Vector2, u: Vector2, dark: Color, mane: Color) -> void:
	draw_line(base, head, coat, 11.0)
	draw_line(base + u * 2.0, head, coat.lightened(0.06), 6.0)
	draw_line(base + Vector2(0, -5), head + Vector2(0, -4), mane, 3.5)  # mane
	draw_colored_polygon(_ellipse(head + u * 6.0 + Vector2(0, 3), 10.0, 5.0, u), coat.darkened(0.05))
	draw_circle(head + u * 14.0 + Vector2(0, 5), 3.0, dark)  # muzzle
	draw_line(head + Vector2(0, -3), head + Vector2(-1, -9), dark, 2.5)  # ears
	draw_line(head + Vector2(3, -3), head + Vector2(3, -8), dark, 2.0)


func _ellipse(c: Vector2, rx: float, ry: float, u: Vector2) -> PackedVector2Array:
	var w := Vector2(-u.y, u.x)
	var pts := PackedVector2Array()
	for i in 16:
		var t := TAU * i / 16.0
		pts.append(c + u * cos(t) * rx + w * sin(t) * ry * (1.0 if absf(u.x) > 0.5 else 0.6))
	return pts


func _show_sheet() -> void:
	_shown_look = "%s/%s" % [coat_name, breed]
	_spr.sprite_frames = HeroSprites.build_cached(Horses.layers(true), "")
	Horses.dress(_spr, coat_name, breed)
	_spr.play("stand_%s" % HeroSprites.DIR_NAMES[facing])
