class_name CritterArt
extends RefCounted
## Sprite sheets for small creatures painted in code (they have no rendered sheet): the giant
## rat. Same layout as every character sheet (HeroSprites): 8 direction rows, 128 px frames,
## the feet at ANCHOR, columns stance 0-3, run 4-11, swing 12-15, block 16-17, die 18-23.

const KINDS := ["giant_rat"]

static var _sheets: Dictionary = {}


static func has(layer: String) -> bool:
	return KINDS.has(layer)


static func sheet(layer: String) -> Image:
	if not _sheets.has(layer):
		_sheets[layer] = _rat_sheet()
	return _sheets[layer]


static var _img: Image
static var _ox := 0
static var _oy := 0


static func _px(x: float, y: float, c: Color) -> void:
	var ix := roundi(x)
	var iy := roundi(y)
	if ix < 0 or iy < 0 or ix >= HeroSprites.FRAME or iy >= HeroSprites.FRAME:
		return
	ix += _ox
	iy += _oy
	_img.set_pixel(ix, iy, _img.get_pixel(ix, iy).blend(c))


## An ellipse with axes u (unit, semi-axis a) and w (perpendicular, semi-axis b), shaded lighter
## toward the top.
static func _blob(c: Vector2, u: Vector2, a: float, b: float, col: Color) -> void:
	var w := Vector2(-u.y, u.x)
	var r := ceili(maxf(a, b)) + 1
	for y in range(-r, r + 1):
		for x in range(-r, r + 1):
			var p := Vector2(x, y)
			var s := pow(p.dot(u) / a, 2.0) + pow(p.dot(w) / b, 2.0)
			if s <= 1.0:
				var shade := col.lightened(0.18 * clampf(-y / float(r), 0.0, 1.0)).darkened(0.25 * clampf(y / float(r), 0.0, 1.0))
				_px(c.x + x, c.y + y, shade)


static func _rat_sheet() -> Image:
	var f := HeroSprites.FRAME
	_img = Image.create(f * HeroSprites.COLUMNS, f * HeroSprites.ROWS, false, Image.FORMAT_RGBA8)
	_img.fill(Color(0, 0, 0, 0))
	for row in HeroSprites.ROWS:
		var ang := (row - 4) * PI / 4.0
		var screen := Vector2(cos(ang), sin(ang) * 0.5)
		var fore := screen.length()  # facing toward/away from the camera looks shorter
		var u := screen.normalized()
		for col in 24:
			_ox = col * f
			_oy = row * f
			var kind := "stance"
			var t := 0.0
			if col >= 18:
				kind = "die"
				t = (col - 18) / 5.0
			elif col >= 16:
				kind = "block"
				t = (col - 16) / 1.0
			elif col >= 12:
				kind = "swing"
				t = (col - 12) / 3.0
			elif col >= 4:
				kind = "run"
				t = (col - 4) / 8.0
			else:
				t = col / 4.0
			_rat_frame(u, fore, kind, t, ang)
	var out := _img
	_img = null
	return out


static func _rat_frame(u: Vector2, fore: float, kind: String, t: float, ang: float) -> void:
	var anchor := HeroSprites.ANCHOR
	var fur := Color("6e6258")
	var belly := Color("8a7d70")
	var pink := Color("d89a9a")
	var lift := 0.0
	var lunge := 0.0
	var squash := 1.0
	var legs := 0.0
	match kind:
		"stance":
			lift = 0.6 * sin(t * TAU)
		"run":
			lift = 1.5 * absf(sin(t * TAU))
			legs = sin(t * TAU)
		"swing":
			lunge = [0.0, 5.0, 9.0, 3.0][clampi(roundi(t * 3.0), 0, 3)]
		"block":
			lunge = -3.0
		"die":
			squash = lerpf(1.0, 0.45, t)
			fur = fur.darkened(0.35 * t)
	var c := anchor + Vector2(0, -8 - lift) + u * lunge
	var a := 12.0 + 11.0 * fore
	var b := 10.0 * squash
	# Shadow.
	_blob(anchor + Vector2(0, 1), Vector2(1, 0), a + 3.0, 5.0, Color(0, 0, 0, 0.28))
	var back := c - u * a
	var front := c + u * a * 0.85
	var away := sin(ang) < -0.3  # facing up-screen: head behind the body
	# Tail: a thin pink curve from the rump, swishing.
	var swish := sin(t * TAU * (2.0 if kind == "run" else 1.0)) * 4.0
	var w := Vector2(-u.y, u.x)
	for i in 22:
		var s := i / 21.0
		var p := back - u * s * 26.0 + w * sin(s * 3.0) * swish + Vector2(0, s * 3.0)
		_px(p.x, p.y, pink.darkened(0.15))
		_px(p.x, p.y + 1, pink.darkened(0.3))
	if away:
		_head(front, u, pink, fur, kind == "die")
	# Legs (little dark paws), alternating when running.
	for side in [-1.0, 1.0]:
		for end in [-0.55, 0.55]:
			var step: float = legs * 2.5 * side * signf(end)
			var paw: Vector2 = c + u * (a * end + step) + w * side * b * 0.75 + Vector2(0, b * 0.7 + lift)
			_blob(paw, Vector2(1, 0), 2.2, 1.6, fur.darkened(0.45))
	_blob(c, u, a, b, fur)
	_blob(c + Vector2(0, b * 0.35), u, a * 0.8, b * 0.45, belly)
	if not away:
		_head(front, u, pink, fur, kind == "die")


static func _head(at: Vector2, u: Vector2, pink: Color, fur: Color, dead: bool) -> void:
	var w := Vector2(-u.y, u.x)
	_blob(at, u, 10.0, 7.5, fur.lightened(0.05))
	for side in [-1.0, 1.0]:
		_blob(at - u * 2.5 + w * side * 6.0 + Vector2(0, -6), Vector2(1, 0), 3.6, 3.6, pink)
	var nose := at + u * 10.0
	_blob(nose, Vector2(1, 0), 1.8, 1.6, pink.darkened(0.2))
	for side in [-1.0, 1.0]:
		var eye: Vector2 = at + u * 3.0 + w * side * 3.0 + Vector2(0, -2)
		_px(eye.x, eye.y, Color(0.9, 0.2, 0.2) if not dead else Color(0.2, 0.2, 0.2))
	# Whiskers.
	for side in [-1.0, 1.0]:
		for k in 5:
			var p: Vector2 = nose + w * side * (2.0 + k * 1.4) + Vector2(0, k * 0.3)
			_px(p.x, p.y, Color(0.85, 0.85, 0.8, 0.7))
