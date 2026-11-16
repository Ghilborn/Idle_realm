extends SceneTree
## Paints the item pictures (96x96) for the torch and the light trinkets in code:
## torch, wisp_light, firefly_jar, moonstone, the shields and the Glow scroll.
##   Godot_console.exe --headless --path . --script res://tools/make_light_icons.gd

const SIZE := 96
const DIR := "res://assets/rendered/items/"


func _initialize() -> void:
	_save(_torch(), "torch")
	_save(_orb(Color("6fa8ff"), Color("dcecff")), "wisp_light")
	_save(_jar(), "firefly_jar")
	_save(_moonstone(), "moonstone")
	_save(_shield("buckler"), "buckler")
	_save(_shield("kite"), "kite_shield")
	_save(_shield("tower"), "tower_shield")
	_save(_glow_scroll(), "spell_glow")
	_save(_arrows(), "arrows")
	_save(_quiver(), "quiver")
	_save(_shortbow(), "shortbow")
	quit()


## Inside the shield's outline at (x, y)? Round buckler, kite (round top, pointed foot), tall tower.
func _in_shield(kind: String, x: float, y: float) -> bool:
	match kind:
		"buckler":
			return Vector2(x, y).distance_to(Vector2(48, 48)) <= 30.0
		"kite":
			if y < 44.0:
				return Vector2(x, y).distance_to(Vector2(48, 44)) <= 28.0 and y >= 14.0
			return absf(x - 48.0) <= 28.0 * (1.0 - (y - 44.0) / 44.0)
		_:
			return x >= 24.0 and x <= 72.0 and y >= 10.0 and y <= 86.0 and not (y < 18.0 and absf(x - 48.0) > 24.0 - (18.0 - y) * 2.0)
	return false


func _shield(kind: String) -> Image:
	var img := _blank()
	var face := Color("8a8f99")
	var rim := Color("c9a24a")
	var boss := Color("d8dde6")
	for y in SIZE:
		for x in SIZE:
			if not _in_shield(kind, x, y):
				continue
			var edge := not (_in_shield(kind, x - 4, y) and _in_shield(kind, x + 4, y) and _in_shield(kind, x, y - 4) and _in_shield(kind, x, y + 4))
			var hl := clampf(1.0 - Vector2(x, y).distance_to(Vector2(36, 30)) / 50.0, 0.0, 1.0)
			var c := rim if edge else face.lerp(Color.WHITE, hl * 0.35)
			if kind != "buckler" and not edge and absf(x - 48.0) < 3.0:
				c = rim.darkened(0.15)  # a centre band
			img.set_pixel(x, y, c)
	if kind == "buckler":
		_disc(img, Vector2(48, 48), 9.0, boss, face)
	else:
		_disc(img, Vector2(48, 42), 6.0, boss, rim)
	# Outline.
	var out := img.duplicate() as Image
	for y in SIZE:
		for x in SIZE:
			if img.get_pixel(x, y).a > 0.5:
				continue
			for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
				var q: Vector2i = Vector2i(x, y) + d
				if q.x >= 0 and q.y >= 0 and q.x < SIZE and q.y < SIZE and img.get_pixel(q.x, q.y).a > 0.9:
					out.set_pixel(x, y, Color(0.1, 0.08, 0.06, 1.0))
					break
	return out


func _arrows() -> Image:
	var img := _blank()
	# A bundle of arrows tied with twine, fletched ends up-right.
	for k in 5:
		var off := Vector2(-8 + k * 4, k % 2 * 3)
		var a := Vector2(26, 80) + off
		var b := Vector2(70, 18) + off
		for i in 64:
			var p := a.lerp(b, i / 63.0)
			_blend(img, roundi(p.x), roundi(p.y), Color("a07a4a"))
			_blend(img, roundi(p.x) + 1, roundi(p.y), Color("7a5a34"))
		for i in 7:
			var p := b + Vector2(-2, 3) * (i / 6.0)
			_blend(img, roundi(p.x) - 1, roundi(p.y) + i, Color("e8e0d0"))
			_blend(img, roundi(p.x) + 3, roundi(p.y) + i - 2, Color("c84a3a"))
		for i in 5:
			_blend(img, roundi(a.x) - i / 2, roundi(a.y) + i, Color("9aa0a8"))
	for i in 10:
		_blend(img, 40 + i, 54 - i / 2, Color("d9c27a"))
		_blend(img, 40 + i, 55 - i / 2, Color("b8a05a"))
	return img


func _quiver() -> Image:
	var img := _blank()
	# A leather quiver, leaning, with fletched arrows poking out of the top and a strap.
	for i in 5:
		var base := Vector2(38 + i * 5, 34 - (i % 2) * 3)
		for t in 18:
			_blend(img, roundi(base.x + t * 0.25), roundi(base.y - t), Color("a07a4a"))
		for t in 6:
			_blend(img, roundi(base.x + 4.5) - 1, roundi(base.y - 18 - t), Color("e8e0d0"))
			_blend(img, roundi(base.x + 4.5) + 1, roundi(base.y - 18 - t), Color("c84a3a"))
	for y in range(30, 86):
		var half := 9.0 - (y - 30) * 0.03
		var cx := 48.0 + (y - 58) * -0.18
		for x in range(roundi(cx - half), roundi(cx + half) + 1):
			var t := (x - (cx - half)) / (half * 2.0)
			_blend(img, x, y, Color("7a4a2a").lightened(0.2 * (1.0 - t)).darkened(0.25 * t))
	for band in [36, 78]:
		for x in range(36, 60):
			_blend(img, x, band, Color("c9a24a"))
	for i in 50:
		var p := Vector2(60, 34).lerp(Vector2(34, 82), i / 49.0) + Vector2(sin(i * 0.2) * 3.0, 0)
		_blend(img, roundi(p.x), roundi(p.y), Color("4a3020"))
	return img


func _shortbow() -> Image:
	var img := _blank()
	# A short recurved bow, string drawn straight.
	var top := Vector2(30, 16)
	var bot := Vector2(66, 80)
	for i in 80:
		var s := i / 79.0
		var p := top.lerp(bot, s) + Vector2(-1, 0.55).normalized() * sin(s * PI) * -16.0
		for w in range(-2, 3):
			_blend(img, roundi(p.x + w), roundi(p.y), Color("8a5a2a").lightened(0.15 if w > 0 else 0.0))
	for i in 70:
		var p := top.lerp(bot, i / 69.0)
		_blend(img, roundi(p.x), roundi(p.y), Color("e8e0c8"))
	for i in 8:
		var p := top.lerp(bot, 0.5) + Vector2(-1, 0.55).normalized() * (-16.0 + i * 0.5)
		_blend(img, roundi(p.x), roundi(p.y), Color("4a3020"))
	return img


func _wand() -> Image:
	var img := _blank()
	# A slim dark-wood wand, leaning, with a pale gem glowing at the tip.
	for i in 60:
		var p := Vector2(28, 80).lerp(Vector2(64, 24), i / 59.0)
		for w in range(-2, 3):
			var c := Color("5a3a22").lightened(0.15 if w > 0 else 0.0).darkened(0.2 if w < 0 else 0.0)
			_blend(img, roundi(p.x + w), roundi(p.y + w * 0.5), c)
	for i in 6:
		var p := Vector2(30, 76).lerp(Vector2(36, 66), i / 5.0)
		for w in range(-3, 4):
			_blend(img, roundi(p.x + w), roundi(p.y + w * 0.5), Color("c9a24a"))
	_glow(img, Vector2(66, 21), 18.0, Color("a8d8ff"), 0.7)
	_disc(img, Vector2(66, 21), 5.0, Color("f0f8ff"), Color("7ab0e8"))
	return img


func _glow_scroll() -> Image:
	var img := _blank()
	_glow(img, Vector2(48, 48), 40.0, Color("6dff7e"), 0.35)
	# A parchment sheet with rolled ends and a green rune.
	for y in range(22, 74):
		for x in range(24, 72):
			_blend(img, x, y, Color("e8dcb8").darkened(0.06 if (y % 4) == 0 else 0.0))
	for roll_y in [20, 74]:
		for y in range(roll_y - 4, roll_y + 4):
			for x in range(20, 76):
				_blend(img, x, y, Color("cdbb8a").darkened(absf(y - roll_y) / 10.0))
	_glow(img, Vector2(48, 48), 14.0, Color("6dff7e"), 0.8)
	for i in 60:
		var a := i / 59.0 * TAU
		_blend(img, roundi(48 + cos(a) * 10), roundi(48 + sin(a) * 10), Color("2f9a3e"))
	for i in 20:
		_blend(img, 48, 38 + i, Color("2f9a3e"))
		_blend(img, 38 + i, 48, Color("2f9a3e"))
	return img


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
