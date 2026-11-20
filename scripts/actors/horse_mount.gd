class_name HorseMount
extends Node2D
## The horse under a riding hero, drawn in code (no art yet) in front of the rider's legs (so the
## rider sits in the saddle), facing the hero's way (one of the
## 8 sheet directions) with a walking gait while moving. The hero's own sprite sits on top,
## raised to the saddle (Hero.SADDLE).

var coat := Color("6a4026")
var facing := 6  # HeroSprites row (6 = facing the camera)
var moving := false
var saddle := 12.0  # the rider's lift (Hero.SADDLE)
var hip := 30.0  # hips above the feet on the rider's sheet
var trousers := Color("3c3a46")
var _t := 0.0


var sheet := "animal_mount"  # which voxel sheet (Horses.sheet)
var _shown_sheet := ""
var _spr: AnimatedSprite2D
var _legs_layer: Node2D


func _ready() -> void:
	if not HeroSprites.has_layer("animal_mount"):
		return
	_spr = AnimatedSprite2D.new()
	_show_sheet()
	HeroSprites.fit(_spr)
	add_child(_spr)
	_legs_layer = LegsLayer.new()
	_legs_layer.mount = self
	add_child(_legs_layer)  # the rider's legs go over the voxel horse


func _process(delta: float) -> void:
	_t += delta * (2.4 if moving else 0.4)
	if _spr != null:
		var anim := "%s_%s" % ["walk" if moving else "stand", HeroSprites.DIR_NAMES[facing]]
		if _spr.animation != anim or not _spr.is_playing():
			_spr.play(anim)
		if sheet != _shown_sheet:
			_show_sheet()
		_legs_layer.queue_redraw()
	queue_redraw()


## Draws the rider's legs over the sprite horse.
class LegsLayer extends Node2D:
	var mount: HorseMount

	func _draw() -> void:
		mount._draw_legs(self)


func _draw_legs(on: CanvasItem) -> void:
	var ang := (facing - 4) * PI / 4.0
	var screen := Vector2(cos(ang), sin(ang) * 0.5)
	var u := screen.normalized()
	_legs(u, Vector2(-u.y, u.x), absf(u.x) < 0.35, on)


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
	_legs(u, w, absf(u.x) < 0.35, self)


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


## The rider's legs astride the horse: from the hips at the saddle, bent over the flank, boots
## in the stirrups. Seen from the side only the near leg shows; from front or back, both.
## Drawn on `on` (this mount, or the legs layer over the sprite horse).
func _legs(u: Vector2, w: Vector2, end_on: bool, on: CanvasItem) -> void:
	var hips := Vector2(0, -(saddle + hip) + 3.0)
	for side in [-1.0, 1.0]:
		var out: Vector2 = w * side
		if not end_on and out.y < 0.0:
			continue  # the far leg is behind the horse
		var spread := 7.0 if end_on else 3.0
		var top: Vector2 = hips + Vector2(out.x * spread, absf(out.y) * 2.0)
		var knee: Vector2 = top + u * 5.0 + Vector2(out.x * 3.0, 9.0)
		var foot: Vector2 = knee + Vector2(0, 10) - u * 2.0
		on.draw_line(top, knee, trousers, 6.0)
		on.draw_line(knee, foot, trousers.darkened(0.1), 5.0)
		on.draw_colored_polygon(_ellipse(foot + Vector2(0, 2) + u * 2.0, 4.5, 2.6, u), Color("2a2018"))  # boot
		on.draw_line(foot + Vector2(-3, 3), foot + Vector2(3, 3), Color("8a8a8a"), 1.5)  # stirrup


func _show_sheet() -> void:
	_shown_sheet = sheet
	_spr.sprite_frames = HeroSprites.build_cached([sheet if HeroSprites.has_layer(sheet) else "animal_mount"], "")
	HeroSprites.fit(_spr)
	_spr.play("stand_%s" % HeroSprites.DIR_NAMES[facing])
