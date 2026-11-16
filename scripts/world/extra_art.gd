class_name ExtraArt
extends RefCounted
## Paints the extra world objects in code (no art for them on the terrain sheet): saguaro and
## barrel cacti, a bleached skull and ribs, a sun-bleached rock, a tumbleweed, and a clump of
## meadow wildflowers. Each is a 64 x 96 picture whose ground point (the cell's centre) is at
## (32, 80), side by side in one strip (TerrainArt.EXTRA_SOURCE).

static var _img: Image
static var _ox := 0


static func paint(img: Image, w: int, h: int) -> void:
	_img = img
	var foot := Vector2(w / 2.0, h - 16.0)
	_ox = 0
	_cactus_tall(foot)
	_ox = w
	_cactus_round(foot)
	_ox = w * 2
	_bones(foot)
	_ox = w * 3
	_sun_rock(foot)
	_ox = w * 4
	_tumbleweed(foot)
	_ox = w * 5
	_wildflowers(foot)
	_img = null


static func _px(x: float, y: float, c: Color) -> void:
	var ix := roundi(x) + _ox
	var iy := roundi(y)
	if ix < _ox or ix >= _ox + 64 or iy < 0 or iy >= _img.get_height():
		return
	_img.set_pixel(ix, iy, _img.get_pixel(ix, iy).blend(c))


static func _ellipse(c: Vector2, rx: float, ry: float, col: Color) -> void:
	for y in range(floori(c.y - ry), ceili(c.y + ry) + 1):
		for x in range(floori(c.x - rx), ceili(c.x + rx) + 1):
			var dx := (x - c.x) / rx
			var dy := (y - c.y) / ry
			if dx * dx + dy * dy <= 1.0:
				_px(x, y, col)


static func _shadow(foot: Vector2, rx: float) -> void:
	_ellipse(foot + Vector2(0, 2), rx, rx * 0.42, Color(0, 0, 0, 0.25))


## A rounded upright limb, shaded light on the left and dark on the right, with spine flecks.
static func _limb(x0: float, y_top: float, y_bot: float, r: float, base: Color) -> void:
	for y in range(floori(y_top), ceili(y_bot) + 1):
		var rr := r if y > y_top + r else sqrt(maxf(0.0, r * r - pow(y_top + r - y, 2.0)))
		for x in range(floori(x0 - rr), ceili(x0 + rr) + 1):
			var t := (x - x0) / maxf(rr, 0.5)
			var c := base.lightened(0.25 * (1.0 - (t + 1.0) / 2.0)).darkened(0.3 * maxf(0.0, t))
			if absf(t) < 0.15 and int(y) % 4 == 0:
				c = c.lightened(0.18)  # ribs
			_px(x, y, c)
		if int(y) % 5 == 0:
			_px(x0 - rr - 0.5, y, Color("f2eedd"))
			_px(x0 + rr + 0.5, y + 2, Color("f2eedd"))


static func _cactus_tall(foot: Vector2) -> void:
	var g := Color("4f8a3c")
	_shadow(foot, 12)
	_limb(foot.x, foot.y - 66, foot.y, 6.0, g)
	# Arms: an elbow out and up on each side.
	for y in range(int(foot.y - 34), int(foot.y - 28)):
		for x in range(int(foot.x - 16), int(foot.x - 5)):
			_px(x, y, g.darkened(0.05))
	_limb(foot.x - 15, foot.y - 52, foot.y - 29, 4.0, g)
	for y in range(int(foot.y - 44), int(foot.y - 38)):
		for x in range(int(foot.x + 5), int(foot.x + 15)):
			_px(x, y, g.darkened(0.12))
	_limb(foot.x + 14, foot.y - 58, foot.y - 39, 4.0, g.darkened(0.06))
	_ellipse(foot + Vector2(0, -66), 2.5, 2.0, Color("f0c050"))  # a flower on top


static func _cactus_round(foot: Vector2) -> void:
	var g := Color("5a9440")
	_shadow(foot, 13)
	for y in range(int(foot.y - 24), int(foot.y + 1)):
		for x in range(int(foot.x - 13), int(foot.x + 14)):
			var dx := (x - foot.x) / 13.0
			var dy := (y - (foot.y - 11.0)) / 12.5
			if dx * dx + dy * dy <= 1.0:
				var c := g.lightened(0.2 * maxf(0.0, -dx)).darkened(0.3 * maxf(0.0, dx))
				if absi(int(round(dx * 6.0))) % 2 == 0 and absf(dx * 6.0 - round(dx * 6.0)) < 0.18:
					c = c.darkened(0.15)  # ridges
				_px(x, y, c)
	for i in 5:
		_ellipse(foot + Vector2(-6 + i * 3, -23 - (i % 2)), 1.6, 1.4, Color("e8607a"))


static func _bones(foot: Vector2) -> void:
	var bone := Color("ece4cc")
	var shade := Color("b8ae94")
	_shadow(foot, 16)
	# Ribs: arcs lying on the sand.
	for i in 4:
		var cx := foot.x - 10 + i * 6
		for a in 14:
			var t := a / 13.0 * PI
			_px(cx + cos(t) * 4.0, foot.y - 2 - sin(t) * 7.0, bone if a < 9 else shade)
	# Spine.
	for x in range(int(foot.x - 14), int(foot.x + 10)):
		_px(x, foot.y - 1, shade)
	# Skull with horns.
	var s := foot + Vector2(13, -6)
	_ellipse(s, 6.5, 5.0, bone)
	_ellipse(s + Vector2(1.5, 3.5), 4.0, 2.5, shade)
	_ellipse(s + Vector2(-2.5, -0.5), 1.4, 1.4, Color("3a3028"))
	_ellipse(s + Vector2(2.5, -0.5), 1.4, 1.4, Color("3a3028"))
	for i in 7:
		_px(s.x - 6 - i, s.y - 4 - i * 0.6, bone)
		_px(s.x + 6 + i, s.y - 4 - i * 0.6, bone)


static func _sun_rock(foot: Vector2) -> void:
	_shadow(foot, 18)
	for y in range(int(foot.y - 20), int(foot.y + 3)):
		for x in range(int(foot.x - 17), int(foot.x + 18)):
			var dx := (x - foot.x) / 17.0
			var dy := (y - (foot.y - 7.0)) / 12.0
			var bump := 0.15 * sin(x * 0.7) + 0.1 * sin(y * 1.3)
			if dx * dx + dy * dy <= 1.0 + bump:
				var c := Color("c8b08a").lightened(0.2 * maxf(0.0, -dy)).darkened(0.25 * maxf(0.0, dx))
				if (x * 7 + y * 13) % 17 == 0:
					c = c.darkened(0.15)
				_px(x, y, c)


static func _tumbleweed(foot: Vector2) -> void:
	_shadow(foot, 11)
	var c := foot + Vector2(0, -10)
	for i in 160:
		var a := i * 2.399  # golden-angle tangle
		var r := 10.0 * sqrt(float(i) / 160.0)
		var p := c + Vector2(cos(a), sin(a) * 0.9) * r
		var q := c + Vector2(cos(a + 1.3), sin(a + 1.3) * 0.9) * minf(10.0, r + 3.0)
		for t in 4:
			var m := p.lerp(q, t / 3.0)
			_px(m.x, m.y, Color("a07a44") if i % 3 else Color("7a5a30"))


static func _wildflowers(foot: Vector2) -> void:
	var petals := [Color("f2e04a"), Color("f4f0f0"), Color("e86a9a"), Color("b48ae8"), Color("f0a040")]
	for i in 14:
		var a := i * 2.399
		var r := 12.0 * sqrt(float(i + 1) / 14.0)
		var p := foot + Vector2(cos(a) * r, sin(a) * r * 0.5)
		var h := 7.0 + float((i * 5) % 6)
		for t in int(h):
			_px(p.x, p.y - t, Color("3f7a2a"))
		var col: Color = petals[i % petals.size()]
		_ellipse(p + Vector2(0, -h), 2.0, 1.8, col)
		_px(p.x, p.y - h, Color("fff4c0"))
