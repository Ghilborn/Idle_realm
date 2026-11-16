extends SceneTree
## Paints the spellbook item picture (96x96, like the Blender-rendered ones) in code, since it
## needs no model: a leather-bound tome with gilt corners, a clasp, cream page edges and a
## softly glowing rune on the cover.
##   Godot_console.exe --headless --path . --script res://tools/make_spellbook_icon.gd

const SIZE := 96
const OUT := "res://assets/rendered/items/spellbook.png"


func _initialize() -> void:
	var img := Image.create(SIZE, SIZE, false, Image.FORMAT_RGBA8)
	img.fill(Color(0, 0, 0, 0))
	# Book outline (slightly tilted): cover from (22,14) to (74,82), pages peeking right and below.
	var leather := Color("4a2a6a")
	var leather_dark := Color("2c1640")
	var page := Color("eadfc2")
	var page_shade := Color("bfae88")
	var gold := Color("e0b44a")
	var gold_dark := Color("9a7426")
	# Soft shadow under the book.
	for y in SIZE:
		for x in SIZE:
			var dx := (x - 50.0) / 34.0
			var dy := (y - 86.0) / 6.0
			var d := dx * dx + dy * dy
			if d < 1.0:
				img.set_pixel(x, y, Color(0, 0, 0, 0.35 * (1.0 - d)))
	# Pages: a block offset right/down behind the cover.
	for y in range(18, 86):
		for x in range(28, 80):
			var c := page if (y % 3) != 0 else page_shade
			img.set_pixel(x, y, c)
	# Back cover lip.
	for y in range(20, 88):
		for x in range(26, 82):
			if x >= 78 or y >= 84:
				img.set_pixel(x, y, leather_dark)
	# Front cover with a darker spine on the left.
	for y in range(12, 82):
		for x in range(18, 74):
			var c := leather
			if x < 26:
				c = leather_dark.lerp(leather, (x - 18) / 8.0)
			# Leather grain and a gentle top-left highlight.
			var n := sin(x * 1.7 + y * 0.9) * 0.03 + sin(x * 0.4 - y * 2.3) * 0.02
			var hl := clampf(1.0 - (x - 18 + y - 12) / 90.0, 0.0, 1.0) * 0.12
			c = c.lightened(hl + n)
			img.set_pixel(x, y, c)
	# Spine bands.
	for band_y in [22, 47, 72]:
		for x in range(18, 26):
			img.set_pixel(x, band_y, gold)
			img.set_pixel(x, band_y + 1, gold_dark)
	# Gilt corners.
	for corner in [Vector2i(66, 12), Vector2i(66, 74), Vector2i(26, 12), Vector2i(26, 74)]:
		for y in 8:
			for x in 8:
				var right: bool = corner.x > 40
				var bottom: bool = corner.y > 40
				var lx: int = (7 - x) if right else x
				var ly: int = (7 - y) if bottom else y
				if lx + ly <= 7:
					img.set_pixel(corner.x + x, corner.y + y, gold if (lx + ly) < 6 else gold_dark)
	# Clasp on the right edge.
	for y in range(42, 52):
		for x in range(70, 80):
			img.set_pixel(x, y, gold if y < 50 and x < 78 else gold_dark)
	# A glowing rune: a circle with a star, and a halo.
	var centre := Vector2(46, 47)
	for y in range(12, 82):
		for x in range(26, 70):
			var p := Vector2(x, y)
			var r := p.distance_to(centre)
			var base := img.get_pixel(x, y)
			var glow := clampf(1.0 - r / 22.0, 0.0, 1.0)
			base = base.lerp(Color("b98cff"), glow * glow * 0.45)
			var ring := absf(r - 13.0) < 1.1
			var a := atan2(p.y - centre.y, p.x - centre.x)
			var star := r < 12.0 and absf(fposmod(a * 5.0 / TAU + 0.25, 1.0) - 0.5) < 0.09 * (1.0 + (12.0 - r) / 6.0) and r > 2.0
			if ring or star:
				base = Color("f2e2ff")
			img.set_pixel(x, y, base)
	# Dark outline round everything opaque.
	var out := img.duplicate() as Image
	for y in SIZE:
		for x in SIZE:
			if img.get_pixel(x, y).a > 0.6:
				continue
			for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
				var q: Vector2i = Vector2i(x, y) + d
				if q.x >= 0 and q.y >= 0 and q.x < SIZE and q.y < SIZE and img.get_pixel(q.x, q.y).a > 0.9 and img.get_pixel(q.x, q.y) != Color(0, 0, 0, 0):
					out.set_pixel(x, y, Color(0.08, 0.05, 0.1, 1.0))
					break
	out.save_png(ProjectSettings.globalize_path(OUT))
	print("wrote ", OUT)
	quit()
