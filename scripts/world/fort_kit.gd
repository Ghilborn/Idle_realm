class_name FortKit
extends Node2D
## Data-driven Kit v3 (A 2.0) Bandit Fort renderer.
## Spawned by PoiManager for `type == "fort"` POIs whenever `fort/town_wall_outer_loop_L`,
## `fort/town_tower_base`, and `fort/town_gate_L` are present in `assets/rendered/buildings3/fort.json`.
##
## Supports two live-switchable visual styles via `FortKit.fort_style`:
##   - `"clean"` (Option #1): Clean Stone Fort — crisp stone curtain walls, 4 corner watchtowers,
##     open 2-cell south gatehouse, Kit v3 stone Barracks, central tripod campfire, braziers,
##     weapon racks, training dummy, archery targets, and supply crates/barrels.
##   - `"weathered"` (Option #2): Weathered Bandit-Occupied Stone Fort — same stone walls, towers,
##     gatehouse, and Barracks, plus weathered rubble piles near corners/walls, 1-2 pitched bandit
##     tents (`camp/tent_SE`, `camp/tent_SW`) in the courtyard, and rugged outlaw camp clutter.
##
## Uses the exact BuildingKit / KitSlab / KitFx / FireFx / LightGlow pipeline as CemeteryKit & CampKit:
##   - GroundShadows (`z_index = -1`): multiply-blended ground contact shadows (`*_shadow`,
##     fading out with `1 - Lighting.night`).
##   - KitSlab children (`z_index = 0`, Y-sorted with WorldMap): 4px vertical-column depth-sorted
##     tall slabs (`WorldMap.see_through` on walls, towers, gatehouse, tents) and low slabs
##     (campfire, braziers, weapon racks, targets, crates/barrels/sacks, rubble).
##   - FireFx + LightGlow (`PointLight2D`): animated flames and warm flickering light pools on
##     the central campfire and flanking braziers.

const FORT_SHEET_V3 := "fort"  # (BuildingKit.fort_sheet: kit v4's fort4 when it is there)
const CAMP_SHEET := "camp"
const PROPS_SHEET := "props"
const DRESSING_SHEET := "dressing"
const FURNITURE_SHEET := "furniture"
const DUNGEON_PROPS_SHEET := "dungeon_props"

const HALF_W := 32.0
const HALF_H := 16.0
const STRIP := 4.0
const SORT_BIAS := 0.02
const TOWER_STOREY_PX := 84.0

## Active style toggle: `"weathered"` (Option #2, production default) or `"clean"` (Option #1).
static var fort_style := "weathered"

var _world: WorldMap
var _poi: Dictionary = {}
var _kit: Dictionary = {}
var _rect: Rect2i
var _origin_cell: Vector2i

var _ground_fx: Building.KitFx
var _slabs_tall: Dictionary = {}
var _slabs_low: Dictionary = {}
var _fires: Array[InteriorView.FireFx] = []
var _lights: Array[LightGlow] = []

## Counts recorded on each rebuild (for headless tests and diagnostics).
var drawn_wall_count := 0
var drawn_tower_count := 0
var drawn_gate_count := 0
var drawn_prop_count := 0
var drawn_tent_count := 0
var drawn_rubble_count := 0
var light_count := 0
var fire_count := 0
var slab_count := 0


## True when the required Kit v3 `fort` sheet pieces are available.
static func is_available() -> bool:
	return BuildingKit.has_piece(BuildingKit.fort_sheet(), "town_wall_outer_loop_L") \
		and BuildingKit.has_piece(BuildingKit.fort_sheet(), "town_tower_base") \
		and BuildingKit.has_piece(BuildingKit.fort_sheet(), "town_tower_top") \
		and BuildingKit.has_piece(BuildingKit.fort_sheet(), "town_gate_L")


## Switches `fort_style` (`"clean"` or `"weathered"`) and rebuilds all active FortKit nodes in `world`.
static func set_style(style: String, world: WorldMap = null) -> void:
	fort_style = "weathered" if style == "weathered" else "clean"
	if world == null:
		return
	for ch in world.get_children():
		if ch is FortKit:
			(ch as FortKit).rebuild()


# --- Lifecycle ------------------------------------------------------------------------------------

func setup(world: WorldMap, poi: Dictionary) -> void:
	_world = world
	_poi = poi
	_kit = poi.get("fort_kit", {})
	_rect = poi.get("rect", Rect2i())
	_origin_cell = poi.get("center", Vector2i.ZERO)
	name = "FortKit_%d_%d" % [_origin_cell.x, _origin_cell.y]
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
	_ground_fx = null
	_slabs_tall.clear()
	_slabs_low.clear()
	_fires.clear()
	_lights.clear()
	drawn_wall_count = 0
	drawn_tower_count = 0
	drawn_gate_count = 0
	drawn_prop_count = 0
	drawn_tent_count = 0
	drawn_rubble_count = 0
	light_count = 0
	fire_count = 0
	slab_count = 0
	if _kit.is_empty() or not is_available():
		return

	var show_all := _world == null or _world.reveal_all
	var is_weathered := fort_style == "weathered"
	var rows_tall := {}
	var rows_low := {}
	var ground_items: Array = []

	# 1. Perimeter stone curtain walls (`fort/town_wall_*`, 1x1 tall slabs with see_through).
	for w: Dictionary in _kit.get("walls", []):
		var wc: Vector2i = w["cell"]
		if not show_all and not _world.is_shown(wc):
			continue
		var wid := String(w["id"])
		if not BuildingKit.has_piece(BuildingKit.fort_sheet(), wid):
			continue
		var wu := float(wc.x)
		var wv := float(wc.y)
		var fp := _rel_fp(wu - 0.5, wv - 0.5, wu + 0.5, wv + 0.5)
		if _emit_piece(BuildingKit.fort_sheet(), wid, wu, wv, 0.0, fp, rows_tall, ground_items, "wall") > -0x7fffffff:
			drawn_wall_count += 1

	# 2. Four 2x2 corner watchtowers (`town_tower_base` at z=0 + `town_tower_top` at z=84).
	for tw: Dictionary in _kit.get("towers", []):
		var tr: Rect2i = tw["rect"]
		if not show_all and not _rect_shown(tr):
			continue
		var tu := float(tw["u"])
		var tv := float(tw["v"])
		var fp := _rel_fp(
			float(tr.position.x) - 0.5, float(tr.position.y) - 0.5,
			float(tr.end.x) - 0.5, float(tr.end.y) - 0.5)
		var n0 := _emit_piece(BuildingKit.fort_sheet(), "town_tower_base", tu, tv, 0.0, fp, rows_tall, ground_items, "tower")
		if n0 > -0x7fffffff:
			_emit_piece(BuildingKit.fort_sheet(), "town_tower_top", tu, tv, TOWER_STOREY_PX, fp, rows_tall, ground_items, "tower", false)
			drawn_tower_count += 1

	# 3. Open 2-cell south gatehouse (`town_gate_L` + `town_gate_leaves_open_L` + `town_portcullis_up_L`).
	# Anchored on its first cell `(gu, gv)` spanning `(gu, gv)` and `(gu + 1, gv)`.
	var gate: Dictionary = _kit.get("gate", {})
	if not gate.is_empty():
		var gc: Vector2i = gate["cell"]
		if show_all or _world.is_shown(gc) or _world.is_shown(gc + Vector2i(1, 0)):
			var gu := float(gc.x)
			var gv := float(gc.y)
			var fp := _rel_fp(gu - 0.5, gv - 0.5, gu + 1.5, gv + 0.5)
			if _emit_piece(BuildingKit.fort_sheet(), "town_gate_L", gu, gv, 0.0, fp, rows_tall, ground_items, "gate") > -0x7fffffff:
				if BuildingKit.has_piece(BuildingKit.fort_sheet(), "town_gate_leaves_open_L"):
					_emit_piece(BuildingKit.fort_sheet(), "town_gate_leaves_open_L", gu, gv, 0.0, fp, rows_tall, ground_items, "gate", false)
				if BuildingKit.has_piece(BuildingKit.fort_sheet(), "town_portcullis_up_L"):
					_emit_piece(BuildingKit.fort_sheet(), "town_portcullis_up_L", gu, gv, 0.0, fp, rows_tall, ground_items, "gate", false)
				drawn_gate_count += 1

	# 4. Central tripod campfire (`camp/campfire` + dusk glow + animated FireFx + warm LightGlow).
	var cf: Dictionary = _kit.get("campfire", {})
	if not cf.is_empty():
		var fc: Vector2i = cf["cell"]
		if show_all or _world.is_shown(fc):
			var fu := float(fc.x)
			var fv := float(fc.y)
			var fp := _rel_fp(fu - 0.4, fv - 0.4, fu + 0.4, fv + 0.4)
			var front_n := _emit_piece(CAMP_SHEET, "campfire", fu, fv, 0.0, fp, rows_low, ground_items, "campfire")
			if front_n > -0x7fffffff:
				drawn_prop_count += 1
				_spawn_fire(fu, fv, 7.0, "small", 0.72, front_n)
				_add_light(fu, fv, 18.0, 210.0, Color(1.0, 0.58, 0.24), 0.16, 0.74)

	# 5. Flanking iron braziers (`props/brazier` + animated FireFx + warm LightGlow).
	for br: Dictionary in _kit.get("braziers", []):
		var bc: Vector2i = br["cell"]
		if not show_all and not _world.is_shown(bc):
			continue
		if not BuildingKit.has_piece(PROPS_SHEET, "brazier"):
			continue
		var bu := float(bc.x)
		var bv := float(bc.y)
		var fp := _rel_fp(bu - 0.35, bv - 0.35, bu + 0.35, bv + 0.35)
		var front_n := _emit_piece(PROPS_SHEET, "brazier", bu, bv, 0.0, fp, rows_low, ground_items, "prop")
		if front_n > -0x7fffffff:
			drawn_prop_count += 1
			_spawn_fire(bu, bv, 24.0, "small", 0.95, front_n)
			_add_light(bu, bv, 28.0, 155.0, Color(1.0, 0.62, 0.28), 0.14, 0.58)

	# 6. Military & supply courtyard props (weapon racks, training dummy, archery targets, crates/barrels/sacks).
	for pr: Dictionary in _kit.get("props", []):
		var pc: Vector2i = pr["cell"]
		if not show_all and not _world.is_shown(pc):
			continue
		var sheet := String(pr["sheet"])
		var pid := String(pr["id"])
		if not BuildingKit.has_piece(sheet, pid):
			continue
		var pu := float(pc.x)
		var pv := float(pc.y)
		var fp := _rel_fp(pu - 0.38, pv - 0.38, pu + 0.38, pv + 0.38)
		var target_rows := rows_tall if bool(pr.get("tall", false)) else rows_low
		if _emit_piece(sheet, pid, pu, pv, 0.0, fp, target_rows, ground_items, "prop") > -0x7fffffff:
			drawn_prop_count += 1

	# 7. Option #2 ("weathered") bandit occupation dressing: tents, rubble piles, and outlaw clutter.
	if is_weathered:
		for t: Dictionary in _kit.get("weathered_tents", []):
			var tr: Rect2i = t["rect"]
			if not show_all and not _rect_shown(tr):
				continue
			var tkind := String(t.get("kind", "tent_SE"))
			if not BuildingKit.has_piece(CAMP_SHEET, tkind):
				continue
			var tu := float(t["u"])
			var tv := float(t["v"])
			var fp := _rel_fp(
				float(tr.position.x) - 0.5, float(tr.position.y) - 0.5,
				float(tr.end.x) - 0.5, float(tr.end.y) - 0.5)
			if _emit_piece(CAMP_SHEET, tkind, tu, tv, 0.0, fp, rows_tall, ground_items, "tent") > -0x7fffffff:
				drawn_tent_count += 1

		for cl: Dictionary in _kit.get("weathered_clutter", []):
			var cc: Vector2i = cl["cell"]
			if not show_all and not _world.is_shown(cc):
				continue
			var sheet := String(cl["sheet"])
			var cid := String(cl["id"])
			if not BuildingKit.has_piece(sheet, cid):
				continue
			var cu := float(cc.x)
			var cv := float(cc.y)
			# Floor rubble/bones sort slightly back so walkers step cleanly over them.
			var is_floor := bool(cl.get("floor", false))
			var fp := _rel_fp(cu - 0.45, cv - 0.45, cu - 0.05, cv - 0.05) if is_floor \
				else _rel_fp(cu - 0.38, cv - 0.38, cu + 0.38, cv + 0.38)
			if _emit_piece(sheet, cid, cu, cv, 0.0, fp, rows_low, ground_items, "prop") > -0x7fffffff:
				if is_floor:
					drawn_rubble_count += 1
				else:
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
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			if _world.is_shown(Vector2i(x, y)):
				return true
	return false


func _emit_piece(sheet_name: String, id: String, u: float, v: float, z: float, fp: Array,
		rows: Dictionary, ground_items: Array, role: String, emit_shadow: bool = true) -> int:
	var m: Dictionary = BuildingKit.sheet(sheet_name).get(id, {})
	var tex := BuildingKit.page(m) if not m.is_empty() else null
	if tex == null:
		return -0x7fffffff
	var at := _p(u, v, z).round()
	var front_n := _cut([tex, BuildingKit.dest_rect(m, at), BuildingKit.src_rect(m), id, fp], fp, rows, 0)
	var kp := {"sheet": sheet_name, "id": id, "u": u, "v": v, "z": z, "order": 0.0, "role": role, "part": ""}
	var one: Array[Dictionary] = [kp]
	for g in BuildingKit.glow_pieces(one):
		var gm := BuildingKit.meta(g)
		var gt := BuildingKit.page(gm)
		if gt != null:
			_cut([gt, BuildingKit.dest_rect(gm, at), BuildingKit.src_rect(gm)], fp, rows, 1)
	if emit_shadow:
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
