extends SceneTree
## Scale mock-up: the hero next to a 1-storey and a 2-storey tavern on the 64x32 iso grid.
## Godot --headless --path . --script res://tools/mock_scale.gd -- --out=docs/mockups/towns/scale_hero_tavern.png

const W := 1280
const H := 820
const STORY := 84.0      # building.gd STORY_HEIGHT
const ORIGIN := Vector2(560, 150)
var img: Image

func P(x: float, y: float, h: float = 0.0) -> Vector2:
	return ORIGIN + Vector2((x - y) * 32.0, (x + y) * 16.0 - h)

func fill(poly: PackedVector2Array, c: Color) -> void:
	var r := Rect2(poly[0], Vector2.ZERO)
	for p in poly: r = r.expand(p)
	for py in range(maxi(0, int(r.position.y)), mini(H, int(r.end.y) + 1)):
		for px in range(maxi(0, int(r.position.x)), mini(W, int(r.end.x) + 1)):
			if Geometry2D.is_point_in_polygon(Vector2(px + 0.5, py + 0.5), poly):
				img.set_pixel(px, py, c)

func line(a: Vector2, b: Vector2, c: Color) -> void:
	var n := int(maxf(absf(b.x - a.x), absf(b.y - a.y))) + 1
	for i in n + 1:
		var p := a.lerp(b, float(i) / n)
		if p.x >= 0 and p.y >= 0 and p.x < W and p.y < H: img.set_pixelv(Vector2i(p), c)

func outline(poly: PackedVector2Array, c: Color) -> void:
	for i in poly.size(): line(poly[i], poly[(i + 1) % poly.size()], c)

func face(poly: PackedVector2Array, c: Color) -> void:
	fill(poly, c); outline(poly, c.darkened(0.5))

## Gable-roofed box on cells [x0,x1) x [y0,y1), ridge along x.
func tavern(x0: float, y0: float, x1: float, y1: float, stories: int, door_x: float) -> void:
	var wh := STORY * stories
	var rh := 56.0
	var ym := (y0 + y1) * 0.5
	var wall := Color(0.62, 0.52, 0.38)
	# right (east) wall incl. gable
	face(PackedVector2Array([P(x1, y0), P(x1, y1), P(x1, y1, wh), P(x1, ym, wh + rh), P(x1, y0, wh)]), wall.darkened(0.25))
	# front (south) wall
	face(PackedVector2Array([P(x0, y1), P(x1, y1), P(x1, y1, wh), P(x0, y1, wh)]), wall)
	# windows on the front, one per 2 cells per storey
	for s in stories:
		var x := x0 + 0.6
		while x < x1 - 0.8:
			if absf(x - door_x) > 1.2 or s > 0:
				var b := s * STORY + 34.0
				face(PackedVector2Array([P(x, y1, b), P(x + 0.6, y1, b), P(x + 0.6, y1, b + 26), P(x, y1, b + 26)]), Color(0.25, 0.22, 0.2))
			x += 1.6
	# door: one tile wide, 60 px tall
	face(PackedVector2Array([P(door_x, y1), P(door_x + 1, y1), P(door_x + 1, y1, 60), P(door_x, y1, 60)]), Color(0.36, 0.22, 0.12))
	# roof (south slope)
	face(PackedVector2Array([P(x0 - 0.3, y1 + 0.3, wh - 8), P(x1 + 0.3, y1 + 0.3, wh - 8), P(x1 + 0.3, ym, wh + rh), P(x0 - 0.3, ym, wh + rh)]), Color(0.45, 0.2, 0.15))

func hero_at(cx: float, cy: float, sheets: Array[Image]) -> void:
	var feet := P(cx + 0.5, cy + 0.5)
	var src := Rect2i(0, 6 * 128, 128, 128)   # row 6 = facing S, first frame
	for sh in sheets:
		var fr := sh.get_region(src)
		fr.convert(Image.FORMAT_RGBA8)
		img.blend_rect(fr, Rect2i(0, 0, 128, 128), Vector2i(feet) - Vector2i(64, 98))

func _init() -> void:
	var out := "res://docs/mockups/towns/scale_hero_tavern.png"
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="): out = a.substr(6)
	img = Image.create(W, H, false, Image.FORMAT_RGBA8)
	img.fill(Color(0.36, 0.5, 0.28))
	# iso grid
	for i in range(-2, 22):
		line(P(i, -2), P(i, 20), Color(0.3, 0.43, 0.24))
		line(P(-2, i), P(20, i), Color(0.3, 0.43, 0.24))
	var sheets: Array[Image] = []
	for f in ["clothes", "male_head1", "shortsword"]:
		var im := Image.load_from_file(ProjectSettings.globalize_path("res://assets/rendered/characters/%s.png" % f))
		if im: sheets.append(im)
	# Village tavern 9x7, 1 storey (left); slum tavern 9x7, 2 storeys (right)
	tavern(-4, 3, 5, 10, 1, 1)
	hero_at(1, 10.4, sheets)
	tavern(8, -3, 17, 4, 2, 13)
	hero_at(13, 4.4, sheets)
	hero_at(15.5, 6.5, sheets)
	img.save_png(out)
	print("wrote ", out)
	quit()
