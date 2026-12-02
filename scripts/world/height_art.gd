class_name HeightArt
extends Node2D
## Code-drawn placeholder art for height levels (roadmap 14.2): the raised top of a cell (its
## ground tile and grass carpet, drawn level x level_px up), the cliff faces it shows on its
## sides facing the viewer (+x: lower right, in shade; +y: lower left, lit from the upper
## left), and the sloped top of a ramp or stairs. One node per cell with any relief.
##
## Y-sort rule (see WorldMap): every raised piece of a cell (its top, these faces, a ramp)
## sorts at the cell's level-0 centre minus Heights.sort_bias() pixels, while walkers and
## objects sort at their level-0 centre. So whoever stands on a cell, or is in front of it, is
## drawn over it; whoever stands behind it (a smaller x + y) is hidden by it. The tops are
## drawn here, in a Y-sorted node, rather than in a raised TileMapLayer: tiles of a Y-sorted
## TileMapLayer did not hide a walker at level 0 standing behind a terrace (14.3 fix).

const N := Vector2(0, -16)
const E := Vector2(32, 0)
const S := Vector2(0, 16)
const W := Vector2(-32, 0)

var _corners := PackedFloat32Array()  # this cell's top: [N, E, S, W] in levels
var _front_x := PackedFloat32Array()  # the +x neighbour's corners on the shared edge: [at my E, at my S]
var _front_y := PackedFloat32Array()  # the +y neighbour's: [at my S, at my W]
var _kind := 0
var _dir := 0
var _px := 32.0
var _bias := 15
var _top: Array = []  # [texture, source region, offset from the top's centre] or empty
var _carpet: Array = []  # the grass carpet over the top, the same way


## How to draw atlas tile `coords` of `source` like a TileMapLayer does: [texture, region,
## offset of the region's corner from the cell centre], or [] if there is no such tile.
static func tile_draw(ts: TileSet, source: int, coords: Vector2i) -> Array:
	if coords == TerrainArt.NONE or not ts.has_source(source):
		return []
	var src := ts.get_source(source) as TileSetAtlasSource
	if src == null or not src.has_tile(coords):
		return []
	var region := Rect2(src.get_tile_texture_region(coords))
	var origin := Vector2(src.get_tile_data(coords, 0).texture_origin)
	return [src.texture, region, -region.size / 2.0 - origin]


static func _ground_draw(ts: TileSet, at: Vector2i) -> Array:
	return tile_draw(ts, TerrainArt.sheet_source(at), TerrainArt.sheet_cell(at))


## True if `cell` needs a node: a raised cell (its top), or a ramp or stairs.
static func needed(gen: WorldGenerator, cell: Vector2i) -> bool:
	return gen.relief_at(cell) != 0


## True if `cell` shows a cliff face (a drop on its +x or +y side).
static func has_face(gen: WorldGenerator, cell: Vector2i) -> bool:
	var c := gen.corner_levels(cell)
	var fx := gen.corner_levels(cell + Vector2i(1, 0))
	var fy := gen.corner_levels(cell + Vector2i(0, 1))
	return c[1] > fx[0] or c[2] > fx[3] or c[2] > fy[1] or c[3] > fy[0]


func setup(world: WorldMap, cell: Vector2i) -> void:
	var gen := world.generator
	_px = Heights.level_px()
	_bias = Heights.sort_bias()
	position = world.map_to_local(cell) - Vector2(0, _bias)
	var r := gen.relief_at(cell)
	_kind = Heights.kind_of(r)
	_dir = Heights.dir_index_of(r)
	_corners = gen.corner_levels(cell)
	var fx := gen.corner_levels(cell + Vector2i(1, 0))
	var fy := gen.corner_levels(cell + Vector2i(0, 1))
	_front_x = PackedFloat32Array([fx[0], fx[3]])
	_front_y = PackedFloat32Array([fy[1], fy[0]])
	# Only a cell with lower ground behind it (-x, -y) can hide anyone, so only that one sorts in
	# among the standing things. Every other raised piece draws flat with the ground, below them:
	# Y-sorted, the tops of flat raised ground next to a building covered its walls' feet (a sawtooth).
	var top := 0.0
	for v in _corners:
		top = maxf(top, v)
	var hides := _kind != Heights.Connector.NONE
	for d: Vector2i in [Vector2i(-1, 0), Vector2i(0, -1), Vector2i(-1, -1)]:
		for v in gen.corner_levels(cell + d):
			if v < top:
				hides = true
	z_as_relative = false
	z_index = 0 if hides else -1
	_top = []
	_carpet = []
	if _kind == Heights.Connector.NONE and (r & 3) > 0:
		var tile := world.tile_cached(cell)
		_top = _ground_draw(world.tile_set, TerrainArt.ground_tile(gen, cell, tile))
		_carpet = tile_draw(world.tile_set, TerrainArt.GRASS_SOURCE, TerrainArt.grass_tile(gen, cell, tile))
	queue_redraw()


func _col(key: String, fallback: String) -> Color:
	return Color(String((Heights.data().get("face_colors", {}) as Dictionary).get(key, fallback)))


func _at(v: Vector2, level: float) -> Vector2:
	return v + Vector2(0, _bias - level * _px)


func _draw_tile(t: Array, centre: Vector2) -> void:
	if t.is_empty():
		return
	var ls := TerrainArt.layer_scale()
	var reg: Rect2 = t[1]
	draw_texture_rect_region(t[0], Rect2(centre + (t[2] as Vector2) * ls, reg.size * ls), reg)


func _draw() -> void:
	# The raised top, where a TileMapLayer would draw its tile (lifted by the level).
	var centre := Vector2(0, _bias - _corners[0] * _px)
	_draw_tile(_top, centre)
	_draw_tile(_carpet, centre)
	# Faces (they hang below the top's front edges).
	_face(E, S, _corners[1], _corners[2], _front_x[0], _front_x[1], _col("shade", "433629"))
	_face(S, W, _corners[2], _corners[3], _front_y[0], _front_y[1], _col("lit", "6f5c48"))
	if _kind != Heights.Connector.NONE:
		_slope()


## A cliff face along the edge a-b: from this cell's top (ha, hb) down to the neighbour's (la, lb).
func _face(a: Vector2, b: Vector2, ha: float, hb: float, la: float, lb: float, col: Color) -> void:
	la = minf(la, ha)
	lb = minf(lb, hb)
	if ha <= la and hb <= lb:
		return
	var pts := PackedVector2Array()
	pts.append(_at(a, ha))
	pts.append(_at(b, hb))
	if lb < hb:
		pts.append(_at(b, lb))
	if la < ha:
		pts.append(_at(a, la))
	if pts.size() < 3:
		return
	draw_colored_polygon(pts, col)
	# Strata: faint lines across the face every 8 px, darker toward the foot.
	var strata := _col("strata", "000000")
	var tall := maxf(ha - la, hb - lb) * _px
	var y := 8.0
	while y < tall - 2.0:
		var pa := _at(a, ha) + Vector2(0, minf(y, (ha - la) * _px))
		var pb := _at(b, hb) + Vector2(0, minf(y, (hb - lb) * _px))
		if pa.distance_to(pb) > 2.0:
			draw_line(pa, pb, Color(strata, 0.10 + 0.10 * y / maxf(tall, 1.0)), 1.0)
		y += 8.0
	draw_line(_at(a, la), _at(b, lb), Color(strata, 0.35), 1.5)  # shadow at the foot
	draw_line(_at(a, ha), _at(b, hb), _col("lip", "9c8e6a"), 1.5)  # worn top edge


## The top of a ramp or stairs, sloping between its two levels.
func _slope() -> void:
	var v := [N, E, S, W]
	var top := PackedVector2Array()
	for i in 4:
		top.append(_at(v[i], _corners[i]))
	var stairs := _kind == Heights.Connector.STAIRS
	draw_colored_polygon(top, _col("stairs" if stairs else "ramp", "9a8462"))
	# The high edge and the low edge (corner indices), to shade across the slope.
	var hi: Array = Heights.EDGE_CORNERS[_dir]
	var lo: Array = Heights.EDGE_CORNERS[_dir ^ 1]
	# Low edge corners in the same order as the high edge's (matching sides).
	var lo0 := int(lo[1]) if _adjacent(int(hi[0]), int(lo[1])) else int(lo[0])
	var lo1 := int(lo[0]) if lo0 == int(lo[1]) else int(lo[1])
	var steps := 5 if stairs else 4
	for k in range(1, steps):
		var f := float(k) / steps
		var p0: Vector2 = top[lo0].lerp(top[int(hi[0])], f)
		var p1: Vector2 = top[lo1].lerp(top[int(hi[1])], f)
		if stairs:
			draw_line(p0, p1, _col("stairs_edge", "5d5953"), 2.0)
		else:
			draw_line(p0, p1, Color(0, 0, 0, 0.08), 1.0)
	draw_polyline(PackedVector2Array([top[0], top[1], top[2], top[3], top[0]]), Color(0, 0, 0, 0.25), 1.0)


## True if corners i and j share an edge of the diamond (not opposite each other).
static func _adjacent(i: int, j: int) -> bool:
	return absi(i - j) == 1 or absi(i - j) == 3
