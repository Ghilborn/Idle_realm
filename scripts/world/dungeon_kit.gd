class_name DungeonKit
extends Node2D
## Data-driven Kit v3 (A 2.0) stone dungeon renderer for `style == "crypt"` dungeons
## (`meadow_crypt`, `crypt`, `tomb`). One node per loaded dungeon chunk, spawned by PoiManager.
##
## Uses the exact BuildingKit / KitSlab / KitFx / FireFx / LightGlow pipeline as settlement
## buildings and interiors:
##   - CryptFloor (`z_index = -2`): seamless Kit v3 stone floor tiles (`dungeon_stone` floor_crypt_1..3,
##     falling back to `terrain` floor_flagstone_1..2 / floor_castle_pavers_1..2).
##   - GroundShadows (`z_index = -1`): multiply-blended ground contact shadows (`Building.KitFx`).
##   - FloorDecals (`z_index = -1`): flat ground puddles (`props` puddle / puddle_small).
##   - KitSlab children (`z_index = 0`, Y-sorted with WorldMap): 4px vertical-column depth-sorted
##     walls, cutaway stubs, corners, arches, pillars, sarcophagi, braziers, altars, and edge
##     dressing — with `WorldMap.see_through` on tall pieces and `always = true` additive glows.
##   - FireFx + LightGlow (`PointLight2D`): animated flames and warm flickering light pools on
##     braziers, wall torches, lit alcoves, candle stands, and boss altars.

const HALF_W := 32.0
const HALF_H := 16.0
const STRIP := 4.0
const SORT_BIAS := 0.02

const FLOOR_FALLBACKS: Array[String] = [
	"floor_flagstone_1", "floor_flagstone_2",
	"floor_castle_pavers_1", "floor_castle_pavers_2",
]

var _world: WorldMap
var _layout: Dictionary = {}
var _rect: Rect2i
var _origin_cell: Vector2i

var _floor_layer: _DrawLayer
var _decal_layer: _DrawLayer
var _ground_fx: Building.KitFx
var _slabs_tall: Dictionary = {}
var _slabs_low: Dictionary = {}
var _fires: Array[InteriorView.FireFx] = []
var _lights: Array[LightGlow] = []

## Counts recorded on each rebuild (for headless tests and diagnostics).
var drawn_floor_count := 0
var drawn_wall_count := 0
var drawn_corner_count := 0
var drawn_prop_count := 0
var light_count := 0
var fire_count := 0
var slab_count := 0


class _DrawLayer extends Node2D:
	var _items: Array = []

	func set_items(items: Array) -> void:
		_items = items
		queue_redraw()

	func _draw() -> void:
		for it: Array in _items:
			draw_texture_rect_region(it[0], it[1], it[2])


# --- Piece resolution (dungeon_stone / dungeon_props -> Kit v3 fallbacks) -------------------------

## Resolves a crypt floor tile variant to `{sheet, id}` (or `{}` if neither sheet exists).
static func resolve_floor(variant: int) -> Dictionary:
	var id := "floor_crypt_%d" % (posmod(variant, 3) + 1)
	if BuildingKit.has_piece("dungeon_stone", id):
		return {"sheet": "dungeon_stone", "id": id}
	if BuildingKit.has_piece("dungeon_stone", "floor_crypt_1"):
		return {"sheet": "dungeon_stone", "id": "floor_crypt_1"}
	var fb := FLOOR_FALLBACKS[posmod(variant, FLOOR_FALLBACKS.size())]
	if BuildingKit.has_piece("terrain", fb):
		return {"sheet": "terrain", "id": fb}
	for alt in FLOOR_FALLBACKS:
		if BuildingKit.has_piece("terrain", alt):
			return {"sheet": "terrain", "id": alt}
	return {}


## Resolves a crypt wall/stub/arch edge (`kind` + `f` in "L"|"R") to `{sheet, id}`.
static func resolve_wall(kind: String, f: String) -> Dictionary:
	var primary := "%s_%s" % [kind, f]
	if BuildingKit.has_piece("dungeon_stone", primary):
		return {"sheet": "dungeon_stone", "id": primary}
	var fb_base := "wall_plain"
	match kind:
		"wall_plain_1": fb_base = "wall_plain"
		"wall_plain_2": fb_base = "wall_plain2"
		"wall_plain_3": fb_base = "wall_plain3"
		"wall_alcove", "wall_alcove_lit", "wall_torch": fb_base = "wall_plain"
		"wall_arch": fb_base = "passage_arch"
		"stub_plain_1", "stub_plain_2", "stub_rubble": fb_base = "stub_plain"
		_: fb_base = "wall_plain"
	var fb := "%s_%s" % [fb_base, f]
	if BuildingKit.has_piece("walls_castle", fb):
		return {"sheet": "walls_castle", "id": fb}
	if BuildingKit.has_piece("walls_castle", "wall_plain_" + f):
		return {"sheet": "walls_castle", "id": "wall_plain_" + f}
	return {}


## Resolves a crypt corner (`corner_tall` | `corner_stub`) to `{sheet, id}`.
static func resolve_corner(kind: String) -> Dictionary:
	if BuildingKit.has_piece("dungeon_stone", kind):
		return {"sheet": "dungeon_stone", "id": kind}
	var fb := "post_outer" if kind == "corner_tall" else "plinth_corner"
	if BuildingKit.has_piece("walls_castle", fb):
		return {"sheet": "walls_castle", "id": fb}
	if BuildingKit.has_piece("walls_castle", "post_outer"):
		return {"sheet": "walls_castle", "id": "post_outer"}
	return {}


## Resolves a crypt prop (`kind`, optional `facing`) to `{sheet, id}` (or `{}` if omitted).
static func resolve_prop(kind: String, facing: String = "") -> Dictionary:
	var f := facing if facing != "" else "S"
	match kind:
		"pillar_tall":
			if BuildingKit.has_piece("dungeon_stone", "pillar_tall"):
				return {"sheet": "dungeon_stone", "id": "pillar_tall"}
			if BuildingKit.has_piece("walls_castle", "post_outer"):
				return {"sheet": "walls_castle", "id": "post_outer"}
		"pillar_broken":
			if BuildingKit.has_piece("dungeon_stone", "pillar_broken"):
				return {"sheet": "dungeon_stone", "id": "pillar_broken"}
			if BuildingKit.has_piece("furniture", "stone_pile"):
				return {"sheet": "furniture", "id": "stone_pile"}
		"sarcophagus", "sarcophagus_open":
			var pid := "%s_%s" % [kind, f]
			if BuildingKit.has_piece("dungeon_props", pid):
				return {"sheet": "dungeon_props", "id": pid}
			if BuildingKit.has_piece("furniture", "altar_" + f):
				return {"sheet": "furniture", "id": "altar_" + f}
		"iron_rail":
			var rf := facing if facing in ["L", "R"] else "L"
			var rid := "iron_rail_" + rf
			if BuildingKit.has_piece("dungeon_props", rid):
				return {"sheet": "dungeon_props", "id": rid}
			var bar_f := "S" if rf == "L" else "E"
			if BuildingKit.has_piece("furniture", "cell_bars_" + bar_f):
				return {"sheet": "furniture", "id": "cell_bars_" + bar_f}
		"rubble_1", "rubble_2", "rubble_3":
			if BuildingKit.has_piece("dungeon_props", kind):
				return {"sheet": "dungeon_props", "id": kind}
			if BuildingKit.has_piece("furniture", "stone_pile"):
				return {"sheet": "furniture", "id": "stone_pile"}
		"bones_1", "bones_2":
			if BuildingKit.has_piece("dungeon_props", kind):
				return {"sheet": "dungeon_props", "id": kind}
		"cobweb":
			var cf := facing if facing in ["L", "R"] else "L"
			var cid := "cobweb_" + cf
			if BuildingKit.has_piece("dungeon_props", cid):
				return {"sheet": "dungeon_props", "id": cid}
		"brazier", "puddle", "puddle_small":
			if BuildingKit.has_piece("props", kind):
				return {"sheet": "props", "id": kind}
		"candle_stand", "stone_pile":
			if BuildingKit.has_piece("furniture", kind):
				return {"sheet": "furniture", "id": kind}
		"altar", "cell_bars", "chest", "strongbox":
			var fid := "%s_%s" % [kind, f]
			if BuildingKit.has_piece("furniture", fid):
				return {"sheet": "furniture", "id": fid}
		"chest_open":
			var oid := "chest_open_" + f
			if BuildingKit.has_piece("dungeon_props", oid):
				return {"sheet": "dungeon_props", "id": oid}
		"stairs_up", "stairs_down":
			if BuildingKit.has_piece("dungeon_props", kind):
				return {"sheet": "dungeon_props", "id": kind}
	return {}


# --- Lifecycle ------------------------------------------------------------------------------------

func setup(world: WorldMap, lay: Dictionary, rect: Rect2i) -> void:
	_world = world
	_layout = lay
	_rect = rect
	_origin_cell = rect.position
	name = "DungeonKit_%d_%d" % [rect.position.x, rect.position.y]
	position = world.map_to_local(_origin_cell)
	y_sort_enabled = true
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	rebuild()


## Called by PoiManager when cells reveal (only needed if `WorldMap.reveal_all` is false).
func on_cells_revealed(cells: Array[Vector2i]) -> void:
	if _world == null or _world.reveal_all:
		return
	var expanded := _rect.grow(1)
	for c in cells:
		if expanded.has_point(c):
			rebuild()
			return


func rebuild() -> void:
	for c in get_children():
		remove_child(c)
		c.queue_free()
	_floor_layer = null
	_decal_layer = null
	_ground_fx = null
	_slabs_tall.clear()
	_slabs_low.clear()
	_fires.clear()
	_lights.clear()
	drawn_floor_count = 0
	drawn_wall_count = 0
	drawn_corner_count = 0
	drawn_prop_count = 0
	light_count = 0
	fire_count = 0
	slab_count = 0
	if _layout.is_empty():
		return

	var floor_cells: Dictionary = _layout.get("floor_cells", {})
	var show_all := _world == null or _world.reveal_all

	# 1. Floor tiles (z_index = -2, sorted back-to-front by x + y).
	var chunk_floors: Array[Vector2i] = []
	for y in range(_rect.position.y, _rect.end.y):
		for x in range(_rect.position.x, _rect.end.x):
			var c := Vector2i(x, y)
			if floor_cells.has(c) and (show_all or _world.is_shown(c)):
				chunk_floors.append(c)
	chunk_floors.sort_custom(func(a: Vector2i, b: Vector2i) -> bool:
		var da := a.x + a.y
		var db := b.x + b.y
		return da < db or (da == db and a.x < b.x))
	var floor_items: Array = []
	for c in chunk_floors:
		var variant := posmod(hash([c.x, c.y, "crypt_floor"]), 12)
		var res := resolve_floor(variant)
		if res.is_empty():
			continue
		var m: Dictionary = BuildingKit.sheet(String(res["sheet"])).get(String(res["id"]), {})
		var tex := BuildingKit.page(m) if not m.is_empty() else null
		if tex == null:
			continue
		var at := _p(float(c.x), float(c.y), 0.0).round()
		floor_items.append([tex, BuildingKit.dest_rect(m, at), BuildingKit.src_rect(m)])
		drawn_floor_count += 1

	if not floor_items.is_empty():
		_floor_layer = _DrawLayer.new()
		_floor_layer.name = "CryptFloor"
		_floor_layer.z_as_relative = false
		_floor_layer.z_index = -2
		_floor_layer.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		add_child(_floor_layer)
		_floor_layer.set_items(floor_items)

	# 2. Walls, stubs, arches, corners, and props cut into 4px vertical-strip slabs.
	var rows_tall := {}
	var rows_low := {}
	var ground_items: Array = []
	var decal_items: Array = []

	for e: Dictionary in _layout.get("wall_edges", []):
		var c: Vector2i = e["cell"]
		if not _rect.has_point(c) or (not show_all and not _world.is_shown(c)):
			continue
		var kind := String(e["kind"])
		var f := String(e["f"])
		var res := resolve_wall(kind, f)
		if res.is_empty():
			continue
		var u := float(e["u"])
		var v := float(e["v"])
		var d: Vector2i = e["dir"]
		var tall := bool(e.get("tall", false))
		var fp := _edge_fp(u, v, d)
		var front_n := _emit_piece(String(res["sheet"]), String(res["id"]), u, v, fp, rows_tall if tall else rows_low, ground_items, "wall" if tall else "stub")
		if front_n > -0x7fffffff:
			drawn_wall_count += 1
			if kind == "wall_torch":
				_add_wall_torch_fx(u, v, d, front_n)
			elif kind == "wall_alcove_lit":
				_add_light(u, v, 40.0, 90.0, Color(1.0, 0.74, 0.42), 0.08, 0.34)

	for co: Dictionary in _layout.get("wall_corners", []):
		var owner: Vector2i = co["owner"]
		if not _rect.has_point(owner):
			continue
		if not show_all and not _near_shown(owner):
			continue
		var kind := String(co["kind"])
		var res := resolve_corner(kind)
		if res.is_empty():
			continue
		var u := float(co["u"])
		var v := float(co["v"])
		var tall := bool(co.get("tall", false))
		var fp := _rel_fp(u, v, u, v)
		var front_n := _emit_piece(String(res["sheet"]), String(res["id"]), u, v, fp, rows_tall if tall else rows_low, ground_items, "post")
		if front_n > -0x7fffffff:
			drawn_corner_count += 1

	for p: Dictionary in _layout.get("crypt_props", []):
		var c: Vector2i = p["cell"]
		if not _rect.has_point(c) or (not show_all and not _world.is_shown(c)):
			continue
		var kind := String(p["kind"])
		var facing := String(p.get("facing", ""))
		var res := resolve_prop(kind, facing)
		if res.is_empty():
			continue
		var u := float(p.get("u", float(c.x)))
		var v := float(p.get("v", float(c.y)))
		var blocks := bool(p.get("blocks", false))
		var tall := bool(p.get("tall", false))
		if kind == "puddle" or kind == "puddle_small":
			var m: Dictionary = BuildingKit.sheet(String(res["sheet"])).get(String(res["id"]), {})
			var tex := BuildingKit.page(m) if not m.is_empty() else null
			if tex != null:
				var at := _p(u, v, 0.0).round()
				decal_items.append([tex, BuildingKit.dest_rect(m, at), BuildingKit.src_rect(m)])
				drawn_prop_count += 1
			continue
		var fp: Array
		if kind == "cobweb":
			fp = _edge_fp(u, v, p.get("dir", Vector2i(0, -1)))
		elif blocks:
			fp = _rel_fp(u - 0.4, v - 0.4, u + 0.4, v + 0.4)
		else:
			# Non-blocking floor rubble/bones: pull sort box slightly back so walkers step over them.
			fp = _rel_fp(u - 0.45, v - 0.45, u - 0.05, v - 0.05)
		var front_n := _emit_piece(String(res["sheet"]), String(res["id"]), u, v, fp, rows_tall if tall else rows_low, ground_items, "prop")
		if front_n > -0x7fffffff:
			drawn_prop_count += 1
			_add_prop_fx(kind, u, v, front_n)

	if not decal_items.is_empty():
		_decal_layer = _DrawLayer.new()
		_decal_layer.name = "FloorDecals"
		_decal_layer.z_as_relative = false
		_decal_layer.z_index = -1
		_decal_layer.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		add_child(_decal_layer)
		_decal_layer.set_items(decal_items)

	if not ground_items.is_empty():
		_ground_fx = Building.KitFx.new()
		_ground_fx.name = "GroundShadows"
		_ground_fx.setup("ground")
		add_child(_ground_fx)
		_ground_fx.set_items(ground_items, false)

	_sync_slabs(rows_low, _slabs_low, false)
	_sync_slabs(rows_tall, _slabs_tall, true)
	slab_count = _slabs_tall.size() + _slabs_low.size()


# --- Geometry, slabs, shadows, glow, fire & light helpers -----------------------------------------

func _p(u: float, v: float, z: float = 0.0) -> Vector2:
	var du := u - float(_origin_cell.x)
	var dv := v - float(_origin_cell.y)
	return Vector2((du - dv) * HALF_W, (du + dv) * HALF_H - z)


func _rel_fp(u0: float, v0: float, u1: float, v1: float) -> Array:
	var ox := float(_origin_cell.x)
	var oy := float(_origin_cell.y)
	return [u0 - ox, v0 - oy, u1 - ox, v1 - oy]


func _edge_fp(u: float, v: float, d: Vector2i) -> Array:
	if d.y != 0:
		return _rel_fp(u - 0.5, v, u + 0.5, v)
	return _rel_fp(u, v - 0.5, u, v + 0.5)


func _near_shown(owner: Vector2i) -> bool:
	for dy in range(0, 2):
		for dx in range(0, 2):
			if _world.is_shown(owner + Vector2i(dx, dy)):
				return true
	return false


func _emit_piece(sheet_name: String, id: String, u: float, v: float, fp: Array,
		rows: Dictionary, ground_items: Array, role: String) -> int:
	var m: Dictionary = BuildingKit.sheet(sheet_name).get(id, {})
	var tex := BuildingKit.page(m) if not m.is_empty() else null
	if tex == null:
		return -0x7fffffff
	var at := _p(u, v, 0.0).round()
	var front_n := _cut([tex, BuildingKit.dest_rect(m, at), BuildingKit.src_rect(m), id, fp], fp, rows, 0)
	var kp := {"sheet": sheet_name, "id": id, "u": u, "v": v, "z": 0.0, "order": 0.0, "role": role, "part": ""}
	var one: Array[Dictionary] = [kp]
	for g in BuildingKit.glow_pieces(one):
		var gm := BuildingKit.meta(g)
		var gt := BuildingKit.page(gm)
		if gt != null:
			_cut([gt, BuildingKit.dest_rect(gm, at), BuildingKit.src_rect(gm)], fp, rows, 1)
	for sh in BuildingKit.shadow_pieces(one):
		var sm := BuildingKit.meta(sh)
		var st := BuildingKit.page(sm)
		if st == null:
			continue
		if String(sh["role"]) == "shadow_ground":
			var lift_z := float(sh.get("lift", 0.0)) + float(sh.get("ground_z", 0.0))
			var sat := (_p(u, v, float(sh.get("lift", 0.0)) - lift_z) + lift_z * BuildingKit.ground_shift(String(sh["sheet"]))).round()
			ground_items.append([st, BuildingKit.dest_rect(sm, sat), BuildingKit.src_rect(sm)])
		else:
			_cut([st, BuildingKit.dest_rect(sm, at), BuildingKit.src_rect(sm)], fp, rows, 2)
	return front_n


func _add_wall_torch_fx(u: float, v: float, d: Vector2i, row: int) -> void:
	# Nudge flame slightly toward the room interior so it sits on the sconce in front of masonry.
	var fu := u - float(d.x) * 0.14
	var fv := v - float(d.y) * 0.14
	_spawn_fire(fu, fv, 66.0, "small", 0.72, row)
	_add_light(fu, fv, 56.0, 115.0, Color(1.0, 0.65, 0.30), 0.13, 0.42)


func _add_prop_fx(kind: String, u: float, v: float, row: int) -> void:
	match kind:
		"brazier":
			_spawn_fire(u, v, 24.0, "small", 1.0, row)
			_add_light(u, v, 28.0, 155.0, Color(1.0, 0.62, 0.28), 0.14, 0.58)
		"candle_stand":
			_add_light(u, v, 44.0, 85.0, Color(1.0, 0.80, 0.48), 0.06, 0.36)
		"altar":
			_add_light(u, v, 30.0, 110.0, Color(0.76, 0.62, 1.0), 0.05, 0.48)


func _spawn_fire(u: float, v: float, z_px: float, sz: String, sc: float, row: int) -> void:
	if not BuildingKit.has_piece(InteriorView.FURNITURE_SHEET, "fire_%s_0" % sz):
		return
	var fx := InteriorView.FireFx.new()
	fx.name = "Fire"
	fx.size = sz
	fx.scale_k = sc
	fx.position = Vector2(0.0, _row_y(row) + 0.5)
	fx.at = _p(u, v, z_px) - fx.position
	add_child(fx)
	_fires.append(fx)
	fire_count += 1


func _add_light(u: float, v: float, z_px: float, radius: float, color: Color, flicker: float, energy: float) -> void:
	var g := Lighting.add(self, radius, color, _p(u, v, z_px), flicker, energy)
	_lights.append(g)
	light_count += 1


func _depth_at(fp: Array, x: float) -> float:
	return BuildingKit.front_at(fp, x / HALF_W) - SORT_BIAS


func _row_y(n: int) -> float:
	return (float(n) + 0.5) * HALF_H


func _cut(it: Array, fp: Array, rows: Dictionary, kind: int) -> int:
	var dest: Rect2 = it[1]
	var x0 := dest.position.x
	var x1 := dest.end.x
	if x1 <= x0:
		return -0x7fffffff
	var g0 := floorf(x0 / STRIP) * STRIP
	var ncol := ceili((x1 - g0) / STRIP)
	var i := 0
	var run_x := x0
	var cur := 0
	var best := -0x7fffffff
	while i < ncol:
		var a := maxf(x0, g0 + i * STRIP)
		var g := _depth_at(fp, (a + minf(x1, g0 + (i + 1) * STRIP)) * 0.5)
		var n := floori(g)
		if i == 0:
			cur = n
		elif n != cur:
			_put(it, run_x, a, cur, rows, kind)
			best = maxi(best, cur)
			run_x = a
			cur = n
		var room := minf(g - floorf(g), floorf(g) + 1.0 - g)
		i += 1 + maxi(0, floori(room * HALF_W / STRIP - 0.001))
	_put(it, run_x, x1, cur, rows, kind)
	return maxi(best, cur)


func _put(it: Array, xa: float, xb: float, n: int, rows: Dictionary, kind: int) -> void:
	var dest: Rect2 = it[1]
	var src: Rect2 = it[2]
	var k := src.size.x / dest.size.x
	var o := it.duplicate()
	o[1] = Rect2(xa, dest.position.y - _row_y(n), xb - xa, dest.size.y)
	o[2] = Rect2(src.position.x + (xa - dest.position.x) * k, src.position.y, (xb - xa) * k, src.size.y)
	if not rows.has(n):
		rows[n] = [[], [], []]
	(rows[n][kind] as Array).append(o)


func _sync_slabs(rows: Dictionary, target: Dictionary, use_see_through: bool) -> void:
	var keys: Array[int] = []
	for n: int in rows:
		keys.append(n)
	keys.sort()
	for n in keys:
		var s := Building.KitSlab.new()
		s.name = "%sSlab%d" % ["Tall" if use_see_through else "Low", n]
		if use_see_through:
			s.material = WorldMap.see_through
		s.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		add_child(s)
		s.position = Vector2(0.0, _row_y(n))
		target[n] = s
		var l: Array = rows[n]
		s.set_items(l[0], l[1], l[2], true)
