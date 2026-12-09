class_name IslandKerb
extends Node2D
## One edge cell of a planted island of an open city: the piece of the island's rounded kerb that lies
## in this cell. The kerb is voxel art (tools/blender/ground_town_kerb.py: two seamless strips, the top face
## and the side wall of 2 courses of cream-grey blocks) laid along the IslandCurve segments, so it follows
## any curve; the colour-shaded quads are only the fallback without the art.
##
## The lawn is NOT drawn here: the cell's ground is the same grass tile and short carpet as the island's
## inner cells (TerrainArt), so there are no seams. What is drawn is the paving outside the curve, as a
## polygon textured with the cell's own paving tile, on top of the grass and below everything standing.
## Segments come from IslandCurve (a smooth curve of constant width and height, always inside the blocked
## cells). Drawn with the ground, below everything that stands (see setup).

const KERB_TOP := "res://assets/rendered/kerb/kerb_top.png"
const KERB_SIDE := "res://assets/rendered/kerb/kerb_side.png"
## How far above its place the paving node sits for sorting (it draws itself back down by the same).
const PAVING_SORT := 65536.0
## The kerb node sits this far up the screen for sorting (and draws itself back down): after every neighbour's paving (which is
## PAVING_SORT up), before every walker and prop.
const KERB_SORT := 32768.0
const BLOCKS_PER_TILE := 0.7777  # texture periods (3 blocks) per tile unit: one period is 108 voxels of 1/84 tile

static var _tex_top: Texture2D
static var _tex_side: Texture2D
static var _tex_tried := false

var cell := Vector2i.ZERO
var _segs: Array = []  # PackedVector2Array(a_out, b_out, b_in, a_in) in tile units from the cell centre
var _grass: Array = []
var _lift := 0.0
var _height := 6.0
var _top := Color(0.72, 0.70, 0.65)
var _lit := Color(0.54, 0.52, 0.49)
var _dark := Color(0.43, 0.41, 0.39)
var _inner_shade := 0.82
var _line := Color(0, 0, 0, 0.2)
var _u0 := 0.0


func setup(world: WorldMap, the_cell: Vector2i, level: int, piece: Dictionary) -> void:
	cell = the_cell
	_segs = piece.get("segs", [])
	_grass = piece.get("grass", [])
	position = world.map_to_local(cell)
	_lift = Heights.level_px() * level
	var c := IslandCurve.cfg()
	_height = float(c.get("height", 6.0))
	_top = _colour(c.get("top", []), _top)
	_lit = _colour(c.get("side_lit", []), _lit)
	_dark = _colour(c.get("side_dark", []), _dark)
	_inner_shade = float(c.get("inner_shade", 0.82))
	_line = Color(0, 0, 0, float(c.get("line_alpha", 0.2)))
	_u0 = fposmod(cell.x * 0.371 + cell.y * 0.613, 1.0)
	name = "Kerb_%d_%d" % [cell.x, cell.y]
	if not _tex_tried:
		_tex_tried = true
		if ResourceLoader.exists(KERB_TOP) and ResourceLoader.exists(KERB_SIDE):
			_tex_top = load(KERB_TOP) as Texture2D
			_tex_side = load(KERB_SIDE) as Texture2D
	texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
	# A kerb is a 6 px lip on the ground, not something that stands: it is drawn with the ground (after its paving, before every
	# walker and prop), so it never covers the hero's feet however he stands beside it (the draw-order audit,
	# tools/draw_order_audit.gd, found stones cut across his boots at every sub-cell spot of a kerb cell and its neighbours).
	y_sort_enabled = true
	position.y -= KERB_SORT
	# (an edge cell the outline never touches, a corner of the island's cell box, has no grass polygon: it is all paving)
	var look := TerrainArt.paving_patch(world.generator, cell)
	if not look.is_empty():
		var pav := _Paving.new()
		# Same z as everything standing (it must lie over the grass carpet, a z -1 layer), but sorted far "up the
		# screen", so it is drawn before every walker and prop: paving never covers anyone's feet.
		y_sort_enabled = true
		pav.z_index = 0
		pav.position = Vector2(0, -_lift - (PAVING_SORT - KERB_SORT))  # (relative to the kerb, which sits KERB_SORT up)
		pav.drop = PAVING_SORT
		pav.texture = look.get("texture")
		pav.scale_px = float(look.get("scale", 1.0))
		var org: Vector2 = look.get("origin", Vector2.ZERO)
		for poly: PackedVector2Array in _paving_polys():
			pav.items.append([poly, org])
		# The paving cells round the island are redrawn over the carpet's blades that lean out over their edge (else a thin green
		# hair along a perfectly straight diagonal), each with its own tile, so nothing changes but the hidden blades.
		var gen := world.generator
		for dy in range(-1, 2):
			for dx in range(-1, 2):
				var n := cell + Vector2i(dx, dy)
				if (dx != 0 or dy != 0) and TerrainArt.island_at(gen, n) == 0:
					var at := TerrainArt.ground_tile(gen, n, gen.tile_at(n))
					if GroundBlend.kind_of_tile(at) == GroundBlend.COBBLE:
						var off := _p(Vector2(dx, dy))
						var dia := PackedVector2Array()
						for v: Vector2 in [Vector2(-0.5, -0.5), Vector2(0.5, -0.5), Vector2(0.5, 0.5), Vector2(-0.5, 0.5)]:
							dia.append(_p(v) + off)
						var np := TerrainArt.patch_of(at)
						if not np.is_empty():
							pav.items.append([dia, (np["origin"] as Vector2) - off * pav.scale_px])
		add_child(pav)
	queue_redraw()


static func _colour(a: Variant, fallback: Color) -> Color:
	if a is Array and (a as Array).size() >= 3:
		return Color(float(a[0]), float(a[1]), float(a[2]))
	return fallback


## Screen position (pixels from the cell centre) of a point in tile units, `z` pixels up.
func _p(v: Vector2, z: float = 0.0) -> Vector2:
	return Vector2((v.x - v.y) * 32.0, (v.x + v.y) * 16.0 - z)


## The cell's diamond minus the lawn polygons: what is paving, outside the curve. Slivers (a cell the lawn fills right to its
## edge) are dropped, and the rest is grown ~1.5 px so the paving's own edge pixels overlap its neighbours (and hide under the kerb).
func _paving_polys() -> Array:
	var cellpoly := PackedVector2Array()
	for v: Vector2 in [Vector2(-0.5, -0.5), Vector2(0.5, -0.5), Vector2(0.5, 0.5), Vector2(-0.5, 0.5)]:
		cellpoly.append(_p(v))
	var rest: Array = [cellpoly]
	for g: PackedVector2Array in _grass:
		var pts := PackedVector2Array()
		for v in g:
			pts.append(_p(v))
		var next: Array = []
		for r: PackedVector2Array in rest:
			for piece: PackedVector2Array in Geometry2D.clip_polygons(r, pts):
				if not Geometry2D.is_polygon_clockwise(piece) and _area(piece) > 24.0:  # (a cell is 2048 px2; clockwise = a hole)
					next.append(piece)
		rest = next
	var out: Array = []
	for r: PackedVector2Array in rest:
		var grown := Geometry2D.offset_polygon(r, 1.5)
		out.append_array(grown if not grown.is_empty() else [r])
	return out


static func _area(pts: PackedVector2Array) -> float:
	var a := 0.0
	for i in pts.size():
		a += pts[i].cross(pts[(i + 1) % pts.size()])
	return absf(a) * 0.5


## Shade of a face by its outward normal (tile units, x right and y down): the lower-left faces are
## lit (light from the upper left), the lower-right ones are dark.
func _shade(n: Vector2) -> Color:
	var t := clampf(0.5 + 0.5 * (n.y - n.x) / sqrt(2.0), 0.0, 1.0)
	return _dark.lerp(_lit, t)


func _draw() -> void:
	draw_set_transform(Vector2(0, KERB_SORT))
	var h := _height
	var art := _tex_top != null and _tex_side != null
	var u := _u0
	for s: PackedVector2Array in _segs:
		var a := s[0]
		var b := s[1]
		var d := b - a
		var seg_len := d.length()
		if d.length_squared() < 0.000001:
			continue
		var out := Vector2(d.y, -d.x).normalized()  # outward (the island is on the right of a -> b)
		var ai := s[3]
		var bi := s[2]
		var facing := out.x + out.y  # > 0: faces the viewer (down the screen)
		var u1 := u + seg_len * BLOCKS_PER_TILE
		if facing > 0.0:  # the outside wall, down to the paving
			if art:
				_tquad(_tex_side, _p(a, h), _p(b, h), _p(b, 0.0), _p(a, 0.0), u, u1, 0.0, 1.0, _shade(out) / _top)
			else:
				_quad(_p(a, 0.0), _p(b, 0.0), _p(b, h), _p(a, h), _shade(out))
		else:  # the inside wall, seen over the far side of the ring, down to the grass
			var c := _shade(-out)
			var k := _inner_shade
			if art:
				_tquad(_tex_side, _p(ai, h), _p(bi, h), _p(bi, 0.0), _p(ai, 0.0), u, u1, 0.0, 1.0, Color(c.r * k, c.g * k, c.b * k) / _top)
			else:
				_quad(_p(ai, 0.0), _p(bi, 0.0), _p(bi, h), _p(ai, h), Color(c.r * k, c.g * k, c.b * k))
		u = u1
	u = _u0
	for s: PackedVector2Array in _segs:
		var d2 := s[1] - s[0]
		if d2.length_squared() < 0.000001:
			continue
		var u1 := u + d2.length() * BLOCKS_PER_TILE
		var o0 := _p(s[0], h)
		var o1 := _p(s[1], h)
		if art:
			_tquad(_tex_top, o0, o1, _p(s[2], h), _p(s[3], h), u, u1, 0.0, 1.0, Color.WHITE)
		else:
			_quad(o0, o1, _p(s[2], h), _p(s[3], h), _top)
			draw_line(o0, o1, _line, 1.0)
		u = u1


## A textured quad (corners a b c d = u0 v0, u1 v0, u1 v1, u0 v1) as two triangles.
func _tquad(tex: Texture2D, a: Vector2, b: Vector2, c: Vector2, d: Vector2, u0: float, u1: float, v0: float, v1: float, mod: Color) -> void:
	if absf((b - a).cross(c - a)) > 0.05:
		draw_polygon(PackedVector2Array([a, b, c]), PackedColorArray([mod, mod, mod]), PackedVector2Array([Vector2(u0, v0), Vector2(u1, v0), Vector2(u1, v1)]), tex)
	if absf((c - a).cross(d - a)) > 0.05:
		draw_polygon(PackedVector2Array([a, c, d]), PackedColorArray([mod, mod, mod]), PackedVector2Array([Vector2(u0, v0), Vector2(u1, v1), Vector2(u0, v1)]), tex)


## A quadrilateral as two triangles (a thin quad can twist, which a polygon cannot draw).
func _quad(a: Vector2, b: Vector2, c: Vector2, d: Vector2, color: Color) -> void:
	if absf((b - a).cross(c - a)) > 0.05:
		draw_colored_polygon(PackedVector2Array([a, b, c]), color)
	if absf((c - a).cross(d - a)) > 0.05:
		draw_colored_polygon(PackedVector2Array([a, c, d]), color)


## The paving outside the curve, drawn flat on the ground with the cell's paving tile (a child node of its own, see above).
class _Paving:
	extends Node2D
	var items: Array = []  # [polygon (screen px from the cell centre), texture pixel of the cell centre for that polygon's tile]
	var texture: Texture2D
	var scale_px := 1.0
	var drop := 0.0  # drawn this far below the node's own position

	func _ready() -> void:
		queue_redraw()

	func _draw() -> void:
		if texture == null:
			return
		var sz := texture.get_size()
		for it: Array in items:
			var pts: PackedVector2Array = it[0]
			var origin: Vector2 = it[1]
			var uvs := PackedVector2Array()
			for p in pts:
				uvs.append((origin + p * scale_px) / sz)
			var at := PackedVector2Array()
			for p in pts:
				at.append(p + Vector2(0, drop))
			draw_colored_polygon(at, Color.WHITE, uvs, texture)
