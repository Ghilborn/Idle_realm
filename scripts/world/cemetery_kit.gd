class_name CemeteryKit
extends Node2D
## Data-driven Kit v3 (A 2.0) above-ground Cemetery & Gothic Crypt Mausoleum renderer.
## Spawned by PoiManager for `type == "cemetery"` POIs whenever `cemetery/crypt_mausoleum`
## is present in `assets/rendered/buildings3/cemetery.json` (gracefully falling back to
## legacy Building + PropArt rendering until the sheet is exported).
##
## Uses the exact BuildingKit / KitSlab / KitFx / FireFx / LightGlow pipeline as DungeonKit:
##   - CemeteryFloor (`z_index = -2`): weathered flagstone avenue/courtyard (`dungeon_stone`
##     `floor_crypt_1..3`, falling back to `terrain` flagstones).
##   - GroundShadows (`z_index = -1`): multiply-blended ground contact shadows (`Building.KitFx`,
##     fading out with `1 - Lighting.night`).
##   - KitSlab children (`z_index = 0`, Y-sorted with WorldMap): 4px vertical-column depth-sorted
##     `crypt_mausoleum`, `iron_gate_L`, `iron_fence_L/R`, `iron_fence_post`, `grave_1..4`,
##     `dead_tree_1/2`, `standing_stone`, `brazier`, `lantern_post`, `sarcophagus_S`,
##     `rubble_1..3`, and `bones_1..2` — with `WorldMap.see_through` on tall pieces and
##     dusk/night additive `_glow` (`always = false`).
##   - FireFx + LightGlow (`PointLight2D`): animated flames and warm light pools on the
##     mausoleum's flanking pedestal braziers, arched entrance, yard braziers, and lantern posts.

const SHEET := "cemetery"
const HALF_W := 32.0
const HALF_H := 16.0
const STRIP := 4.0
const SORT_BIAS := 0.02

const CEMETERY_PIECES: Array[String] = [
	"crypt_mausoleum",
	"mausoleum_small_L", "mausoleum_small_R",
	"grave_1", "grave_2", "grave_3", "grave_4",
	"iron_fence_L", "iron_fence_R", "iron_fence_post",
	"iron_gate_L", "iron_gate_R",
	"dead_tree_1", "dead_tree_2",
	"standing_stone",
]

var _world: WorldMap
var _poi: Dictionary = {}
var _kit: Dictionary = {}
var _rect: Rect2i
var _origin_cell: Vector2i

var _floor_layer: _DrawLayer
var _ground_fx: Building.KitFx
var _slabs_tall: Dictionary = {}
var _slabs_low: Dictionary = {}
var _fires: Array[InteriorView.FireFx] = []
var _lights: Array[LightGlow] = []

## Counts recorded on each rebuild (for headless tests and diagnostics).
var drawn_floor_count := 0
var drawn_mausoleum_count := 0
var drawn_family_mausoleum_count := 0
var drawn_fence_count := 0
var drawn_grave_count := 0
var drawn_tree_count := 0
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


# --- Piece contract & resolution ------------------------------------------------------------------

## True when the bespoke `cemetery` Kit v3 sheet is exported and contains `crypt_mausoleum`.
static func is_available() -> bool:
	return BuildingKit.has_piece(SHEET, "crypt_mausoleum")


## Resolves a weathered flagstone pavement tile (`floor_crypt_1..3`, falling back to `terrain`).
static func resolve_floor(variant: int) -> Dictionary:
	return DungeonKit.resolve_floor(variant)


## Resolves any cemetery piece (`cemetery` sheet or reused Kit v3 `props`/`dungeon_props`)
## to `{sheet, id}` (or `{}` if the piece is not yet present).
static func resolve_piece(kind: String) -> Dictionary:
	if kind in CEMETERY_PIECES:
		if BuildingKit.has_piece(SHEET, kind):
			return {"sheet": SHEET, "id": kind}
		return {}
	match kind:
		"brazier", "lantern_post":
			if BuildingKit.has_piece("props", kind):
				return {"sheet": "props", "id": kind}
		"sarcophagus", "sarcophagus_S":
			if BuildingKit.has_piece("dungeon_props", "sarcophagus_S"):
				return {"sheet": "dungeon_props", "id": "sarcophagus_S"}
		"rubble_1", "rubble_2", "rubble_3", "bones_1", "bones_2":
			if BuildingKit.has_piece("dungeon_props", kind):
				return {"sheet": "dungeon_props", "id": kind}
	return {}


# --- Lifecycle ------------------------------------------------------------------------------------

func setup(world: WorldMap, poi: Dictionary) -> void:
	_world = world
	_poi = poi
	_kit = poi.get("cemetery_kit", {})
	_rect = poi.get("rect", Rect2i())
	_origin_cell = poi.get("center", Vector2i.ZERO)
	name = "CemeteryKit_%d_%d" % [_origin_cell.x, _origin_cell.y]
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
	_ground_fx = null
	_slabs_tall.clear()
	_slabs_low.clear()
	_fires.clear()
	_lights.clear()
	drawn_floor_count = 0
	drawn_mausoleum_count = 0
	drawn_family_mausoleum_count = 0
	drawn_fence_count = 0
	drawn_grave_count = 0
	drawn_tree_count = 0
	drawn_prop_count = 0
	light_count = 0
	fire_count = 0
	slab_count = 0
	if _kit.is_empty() or not is_available():
		return

	var show_all := _world == null or _world.reveal_all

	# 1. Weathered flagstone pavement (`floor_crypt_1..3`, z_index = -2, back-to-front by x + y).
	var paved: Array[Vector2i] = []
	for c: Vector2i in _kit.get("paved_cells", []):
		if show_all or _world.is_shown(c):
			paved.append(c)
	paved.sort_custom(func(a: Vector2i, b: Vector2i) -> bool:
		var da := a.x + a.y
		var db := b.x + b.y
		return da < db or (da == db and a.x < b.x))
	var floor_items: Array = []
	for c in paved:
		var variant := posmod(hash([c.x, c.y, "cemetery_floor"]), 12)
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
		_floor_layer.name = "CemeteryFloor"
		_floor_layer.z_as_relative = false
		_floor_layer.z_index = -2
		_floor_layer.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		add_child(_floor_layer)
		_floor_layer.set_items(floor_items)

	# 2. 4px column Y-sorted slabs + multiply ground/body shadows + dusk/night additive glows.
	var rows_tall := {}
	var rows_low := {}
	var ground_items: Array = []

	# 2a. Bespoke Gothic Crypt Mausoleum landmark (5x3 footprint, centered on buildings[0]["rect"]).
	var maus: Dictionary = _kit.get("mausoleum", {})
	if not maus.is_empty():
		var mr: Rect2i = maus["rect"]
		if show_all or _rect_shown(mr):
			var res := resolve_piece("crypt_mausoleum")
			if not res.is_empty():
				var mu := float(maus["center_u"])
				var mv := float(maus["center_v"])
				var fp := _rel_fp(
					float(mr.position.x) - 0.5, float(mr.position.y) - 0.5,
					float(mr.end.x) - 0.5, float(mr.end.y) - 0.5)
				var front_n := _emit_piece(String(res["sheet"]), String(res["id"]), mu, mv, fp, rows_tall, ground_items, "landmark")
				if front_n > -0x7fffffff:
					drawn_mausoleum_count += 1
					# Flanking pedestal braziers (u +/- 1.45, v + 1.25, z = 44px) + arched entrance glow.
					_spawn_fire(mu - 1.45, mv + 1.25, 44.0, "small", 0.95, front_n)
					_spawn_fire(mu + 1.45, mv + 1.25, 44.0, "small", 0.95, front_n)
					_add_light(mu - 1.45, mv + 1.25, 46.0, 140.0, Color(1.0, 0.62, 0.28), 0.14, 0.55)
					_add_light(mu + 1.45, mv + 1.25, 46.0, 140.0, Color(1.0, 0.62, 0.28), 0.14, 0.55)
					_add_light(mu, mv + 1.35, 34.0, 125.0, Color(1.0, 0.70, 0.38), 0.08, 0.45)

	# 2a-ii. Decorative gothic family mausoleums (`mausoleum_small_L` 3x2 / `mausoleum_small_R` 2x3).
	for fm: Dictionary in _kit.get("mausoleums", []):
		var fr: Rect2i = fm["rect"]
		if not show_all and not _rect_shown(fr):
			continue
		var res := resolve_piece(String(fm["kind"]))
		if res.is_empty():
			continue
		var fu := float(fm["u"])
		var fv := float(fm["v"])
		var fp := _rel_fp(
			float(fr.position.x) - 0.45, float(fr.position.y) - 0.45,
			float(fr.end.x) - 0.55, float(fr.end.y) - 0.55)
		if _emit_piece(String(res["sheet"]), String(res["id"]), fu, fv, fp, rows_tall, ground_items, "mausoleum") > -0x7fffffff:
			drawn_family_mausoleum_count += 1

	# 2b. South wrought-iron archway gate (`iron_gate_L`, 3x1 centered on south gate).
	var gate: Dictionary = _kit.get("gate", {})
	if not gate.is_empty():
		var gc: Vector2i = gate["cell"]
		if show_all or _world.is_shown(gc) or _world.is_shown(gc + Vector2i(-1, 0)) or _world.is_shown(gc + Vector2i(1, 0)):
			var gkind := String(gate.get("kind", "iron_gate_L"))
			var res := resolve_piece(gkind)
			if not res.is_empty():
				var gu := float(gc.x)
				var gv := float(gc.y)
				var fp := _rel_fp(gu - 1.5, gv, gu + 1.5, gv)
				if _emit_piece(String(res["sheet"]), String(res["id"]), gu, gv, fp, rows_tall, ground_items, "gate") > -0x7fffffff:
					drawn_fence_count += 1

	# 2c. Perimeter wrought-iron fences & posts.
	for f: Dictionary in _kit.get("fences", []):
		var fc: Vector2i = f["cell"]
		if not show_all and not _world.is_shown(fc):
			continue
		var fkind := String(f["kind"])
		var res := resolve_piece(fkind)
		if res.is_empty():
			continue
		var fu := float(fc.x)
		var fv := float(fc.y)
		var fp: Array
		if fkind == "iron_fence_L":
			fp = _rel_fp(fu - 0.5, fv, fu + 0.5, fv)
		elif fkind == "iron_fence_R":
			fp = _rel_fp(fu, fv - 0.5, fu, fv + 0.5)
		else:
			fp = _rel_fp(fu - 0.25, fv - 0.25, fu + 0.25, fv + 0.25)
		if _emit_piece(String(res["sheet"]), String(res["id"]), fu, fv, fp, rows_low, ground_items, "fence") > -0x7fffffff:
			drawn_fence_count += 1

	# 2d. Varied gothic graves (`grave_1..4`).
	for g: Dictionary in _kit.get("graves", []):
		var gc: Vector2i = g["cell"]
		if not show_all and not _world.is_shown(gc):
			continue
		var gkind := "grave_%d" % clampi(int(g.get("variant", 1)), 1, 4)
		var res := resolve_piece(gkind)
		if res.is_empty():
			continue
		var gu := float(gc.x)
		var gv := float(gc.y)
		var fp := _rel_fp(gu - 0.35, gv - 0.35, gu + 0.35, gv + 0.35)
		if _emit_piece(String(res["sheet"]), String(res["id"]), gu, gv, fp, rows_low, ground_items, "grave") > -0x7fffffff:
			drawn_grave_count += 1

	# 2e. Optional focal sarcophagi (`dungeon_props/sarcophagus_S`).
	for s: Dictionary in _kit.get("sarcophagi", []):
		var sc: Vector2i = s["cell"]
		if not show_all and not _world.is_shown(sc):
			continue
		var res := resolve_piece(String(s.get("kind", "sarcophagus_S")))
		if res.is_empty():
			continue
		var su := float(sc.x)
		var sv := float(sc.y)
		var fp := _rel_fp(su - 0.4, sv - 0.4, su + 0.4, sv + 0.4)
		if _emit_piece(String(res["sheet"]), String(res["id"]), su, sv, fp, rows_low, ground_items, "prop") > -0x7fffffff:
			drawn_prop_count += 1

	# 2f. Gnarled dead trees (`dead_tree_1`, `dead_tree_2` — tall with see_through).
	for t: Dictionary in _kit.get("trees", []):
		var tc: Vector2i = t["cell"]
		if not show_all and not _world.is_shown(tc):
			continue
		var res := resolve_piece(String(t.get("kind", "dead_tree_1")))
		if res.is_empty():
			continue
		var tu := float(tc.x)
		var tv := float(tc.y)
		var fp := _rel_fp(tu - 0.35, tv - 0.35, tu + 0.35, tv + 0.35)
		if _emit_piece(String(res["sheet"]), String(res["id"]), tu, tv, fp, rows_tall, ground_items, "tree") > -0x7fffffff:
			drawn_tree_count += 1

	# 2g. Runic standing stones (`standing_stone` — tall with see_through).
	for st: Dictionary in _kit.get("standing_stones", []):
		var sc: Vector2i = st["cell"]
		if not show_all and not _world.is_shown(sc):
			continue
		var res := resolve_piece("standing_stone")
		if res.is_empty():
			continue
		var su := float(sc.x)
		var sv := float(sc.y)
		var fp := _rel_fp(su - 0.35, sv - 0.35, su + 0.35, sv + 0.35)
		if _emit_piece(String(res["sheet"]), String(res["id"]), su, sv, fp, rows_tall, ground_items, "prop") > -0x7fffffff:
			drawn_prop_count += 1

	# 2h. Yard braziers (`props/brazier` + animated FireFx + warm LightGlow).
	for br: Dictionary in _kit.get("braziers", []):
		var bc: Vector2i = br["cell"]
		if not show_all and not _world.is_shown(bc):
			continue
		var res := resolve_piece("brazier")
		if res.is_empty():
			continue
		var bu := float(bc.x)
		var bv := float(bc.y)
		var fp := _rel_fp(bu - 0.35, bv - 0.35, bu + 0.35, bv + 0.35)
		var front_n := _emit_piece(String(res["sheet"]), String(res["id"]), bu, bv, fp, rows_low, ground_items, "prop")
		if front_n > -0x7fffffff:
			drawn_prop_count += 1
			_spawn_fire(bu, bv, 24.0, "small", 1.0, front_n)
			_add_light(bu, bv, 28.0, 155.0, Color(1.0, 0.62, 0.28), 0.14, 0.58)

	# 2i. Lantern posts (`props/lantern_post` + dusk/night `_glow` + warm LightGlow).
	for lp: Dictionary in _kit.get("lanterns", []):
		var lc: Vector2i = lp["cell"]
		if not show_all and not _world.is_shown(lc):
			continue
		var res := resolve_piece("lantern_post")
		if res.is_empty():
			continue
		var lu := float(lc.x)
		var lv := float(lc.y)
		var fp := _rel_fp(lu - 0.25, lv - 0.25, lu + 0.25, lv + 0.25)
		if _emit_piece(String(res["sheet"]), String(res["id"]), lu, lv, fp, rows_tall, ground_items, "prop") > -0x7fffffff:
			drawn_prop_count += 1
			_add_light(lu, lv, 52.0, 135.0, Color(1.0, 0.78, 0.44), 0.06, 0.48)

	# 2j. Non-blocking ground clutter (`dungeon_props` `rubble_1..3`, `bones_1..2`).
	for cl: Dictionary in _kit.get("clutter", []):
		var cc: Vector2i = cl["cell"]
		if not show_all and not _world.is_shown(cc):
			continue
		var res := resolve_piece(String(cl["kind"]))
		if res.is_empty():
			continue
		var cu := float(cc.x)
		var cv := float(cc.y)
		# Pull sort box slightly back so walkers step cleanly over floor clutter.
		var fp := _rel_fp(cu - 0.45, cv - 0.45, cu - 0.05, cv - 0.05)
		if _emit_piece(String(res["sheet"]), String(res["id"]), cu, cv, fp, rows_low, ground_items, "prop") > -0x7fffffff:
			drawn_prop_count += 1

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


func _rect_shown(r: Rect2i) -> bool:
	for y in range(r.position.y, r.end.y + 1):
		for x in range(r.position.x, r.end.x):
			if _world.is_shown(Vector2i(x, y)):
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
		# Above-ground: dusk/night additive glow (`always = false`), daylight-fading multiply shadows.
		s.set_items(l[0], l[1], l[2], false)
