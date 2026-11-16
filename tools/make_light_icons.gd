extends SceneTree
## Paints the item pictures (96x96) for the torch and the light trinkets in code:
## torch, wisp_light, firefly_jar, moonstone.
##   Godot_console.exe --headless --path . --script res://tools/make_light_icons.gd

const SIZE := 96
const DIR := "res://assets/rendered/items/"


func _initialize() -> void:
	_save(_torch(), "torch")
	_save(_orb(Color("6fa8ff"), Color("dcecff")), "wisp_light")
	_save(_jar(), "firefly_jar")
	_save(_moonstone(), "moonstone")
	quit()


func _blank() -> Image:
	var img := Image.create(SIZE, SIZE, false, Image.FORMAT_RGBA8)
	img.fill(Color(0, 0, 0, 0))
	return img


func _blend(img: Image, x: int, y: int, c: Color) -> void:
	if x < 0 or y < 0 or x >= SIZE or y >= SIZE:
		return
	img.set_pixel(x, y, img.get_pixel(x, y).blend(c))


func _glow(img: Image, centre: Vector2, radius: float, c: Color, strength: float) -> void:
	for y in SIZE:
		for x in SIZE:
			var r := Vector2(x, y).distance_to(centre) / radius
			if r < 1.0:
				_blend(img, x, y, Color(c.r, c.g, c.b, strength * (1.0 - r) * (1.0 - r)))


func _disc(img: Image, centre: Vector2, radius: float, inner: Color, outer: Color) -> void:
	for y in SIZE:
		for x in SIZE:
			var r := Vector2(x, y).distance_to(centre)
			if r <= radius:
				var c := inner.lerp(outer, r / radius)
				# A highlight up and to the left.
				var hl := clampf(1.0 - Vector2(x, y).distance_to(centre + Vector2(-radius * 0.35, -radius * 0.35)) / (radius * 0.6), 0.0, 1.0)
				_blend(img, x, y, c.lerp(Color.WHITE, hl * 0.6))


func _torch() -> Image:
	var img := _blank()
	# A wooden haft, leaning, wrapped in cloth at the top, with a flame.
	for i in 56:
		var t := i / 55.0
		var p := Vector2(34, 86).lerp(Vector2(56, 34), t)
		for w in range(-3, 4):
			var c := Color("7a5230").darkened(0.25 if w < -1 else 0.0).lightened(0.12 if w > 1 else 0.0)
			_blend(img, roundi(p.x + w), roundi(p.y + w * 0.4), c)
	for i in 12:
		var p := Vector2(54, 38).lerp(Vector2(60, 26), i / 11.0)
		for w in range(-5, 6):
			_blend(img, roundi(p.x + w), roundi(p.y + w * 0.4), Color("b9a07a") if (i + w) % 3 else Color("8a7454"))
	_glow(img, Vector2(62, 16), 30.0, Color("ffb050"), 0.55)
	for y in range(0, 30):
		for x in range(48, 78):
			var dx := (x - 62.0) / 9.0
			var dy := (y - 24.0) / 18.0
			if dy < 0.0 and dx * dx + dy * dy * 0.5 < 1.0 + dy * 0.6:
				var hot := clampf(1.0 - absf(dx) - (-dy) * 0.6, 0.0, 1.0)
				_blend(img, x, y, Color("e8572a").lerp(Color("ffe27a"), hot))
	return img


func _orb(c: Color, core: Color) -> Image:
	var img := _blank()
	_glow(img, Vector2(48, 46), 44.0, c, 0.7)
	_disc(img, Vector2(48, 46), 16.0, core, c)
	# A few motes drifting round it.
	for m in [Vector2(24, 30), Vector2(72, 62), Vector2(66, 22), Vector2(30, 70)]:
		_disc(img, m, 2.5, core, c)
	return img


func _jar() -> Image:
	var img := _blank()
	# Glass jar with a cork, fireflies glowing inside.
	_glow(img, Vector2(48, 56), 40.0, Color("d6ff6a"), 0.45)
	for y in range(28, 86):
		for x in range(26, 70):
			var edge := x <= 28 or x >= 67 or y >= 83
			if edge:
				_blend(img, x, y, Color(0.75, 0.9, 0.85, 0.85))
			else:
				_blend(img, x, y, Color(0.6, 0.8, 0.75, 0.18))
	for y in range(18, 28):
		for x in range(32, 64):
			_blend(img, x, y, Color("a07a4a").lightened(0.15 if y < 21 else 0.0))
	for f in [Vector2(38, 44), Vector2(55, 52), Vector2(44, 66), Vector2(58, 72), Vector2(36, 76), Vector2(50, 38)]:
		_glow(img, f, 7.0, Color("f0ff9a"), 0.9)
		_disc(img, f, 1.6, Color.WHITE, Color("e2ff8a"))
	return img


func _moonstone() -> Image:
	var img := _blank()
	_glow(img, Vector2(48, 50), 42.0, Color("e4e8ff"), 0.5)
	# A smooth oval stone with a milky blue sheen, on a silver cord.
	for y in SIZE:
		for x in SIZE:
			var dx := (x - 48.0) / 18.0
			var dy := (y - 54.0) / 23.0
			var d := dx * dx + dy * dy
			if d <= 1.0:
				var sheen := clampf(1.0 - Vector2(dx + 0.35, dy + 0.4).length(), 0.0, 1.0)
				_blend(img, x, y, Color("b8c4e8").lerp(Color("f8faff"), sheen).lerp(Color("8fa8e8"), (1.0 - sheen) * d * 0.5))
	for i in 40:
		var a := PI + i / 39.0 * PI
		_blend(img, roundi(48 + cos(a) * 16), roundi(31 + sin(a) * 18), Color("c8ccd8"))
	return img


func _save(img: Image, name: String) -> void:
	img.save_png(ProjectSettings.globalize_path(DIR + name + ".png"))
	print("wrote ", name)
