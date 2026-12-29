class_name BogOasis3D
extends WorldLayer3D
## 3D Swamp Cave (S5-13) and Corrupted Oasis (S5-14) ground-up AAA room builders (v8 — matched directly to owner reference art).
## Reuses approved Mountains v6 rock pieces (mk_*), SwampKit glowing mushrooms & flora, crystal clusters (mi_crystal_wall_a/b),
## and crypt/desert bones (cr_candle_cluster, cr_bones, de_skull) on bespoke 80x80 sculpted ravine terrains with 4K analytical bump shaders.

const BOG_CFG_PATH := "res://data/world3d/pieces/bog.json"
const OASIS_CFG_PATH := "res://data/world3d/pieces/corrupted.json"

const SHADER_SWAMP_FLOOR := preload("res://shaders/world3d/swamp_grotto_floor.gdshader")
const SHADER_BOG_MOSS_ROCK := preload("res://shaders/world3d/bog_moss_rock.gdshader")
const SHADER_SWAMP_WALL_MOSS := preload("res://shaders/world3d/swamp_wall_moss.gdshader")
const SHADER_BOG_WOOD := preload("res://shaders/world3d/bog_wood.gdshader")
const SHADER_OASIS_FLOOR := preload("res://shaders/world3d/oasis_canyon_floor.gdshader")
const SHADER_OASIS_ROCK := preload("res://shaders/world3d/oasis_canyon_rock.gdshader")
const SHADER_OASIS_BONE := preload("res://shaders/world3d/oasis_bone.gdshader")
const SHADER_OASIS_TENDRILS := preload("res://shaders/world3d/oasis_tendrils.gdshader")
const SHADER_CRYSTAL := preload("res://shaders/world3d/oasis_crystal.gdshader")
const SHADER_OASIS_SUNBEAM := preload("res://shaders/world3d/oasis_sunbeam.gdshader")
const SHADER_PARTICLES := preload("res://shaders/world3d/bog_slime_drip.gdshader")
const SHADER_TINT := preload("res://shaders/world3d/underground_tint.gdshader")

const PIECE_DIR := "res://assets/world3d/pieces/"
const KIT_DIR := "res://assets/world3d/kit/"
const LIB_DIR := "res://assets/world3d/library/"
const INV_SQRT2 := 0.7071067811865476

static var _bog_cfg_cache: Dictionary = {}
static var _oasis_cfg_cache: Dictionary = {}
static var _mesh_cache: Dictionary = {}
static var _mat_cache: Dictionary = {}

var _rooms: Array[Dictionary] = []
var _time: float = 0.0
var _live: bool = DisplayServer.get_name() != "headless"


static func bog_cfg() -> Dictionary:
	if _bog_cfg_cache.is_empty():
		var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(BOG_CFG_PATH))
		_bog_cfg_cache = parsed as Dictionary if parsed is Dictionary else {}
	return _bog_cfg_cache


static func oasis_cfg() -> Dictionary:
	if _oasis_cfg_cache.is_empty():
		var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(OASIS_CFG_PATH))
		_oasis_cfg_cache = parsed as Dictionary if parsed is Dictionary else {}
	return _oasis_cfg_cache


static func missing_models_for(style: String) -> Array[String]:
	var cfg := bog_cfg() if style == "swamp_cave" else oasis_cfg()
	var out: Array[String] = []
	for s: Variant in cfg.get("missing_models", []):
		out.append(String(s))
	return out


func _exit_tree() -> void:
	clear_rooms()


func clear_rooms() -> void:
	for r: Dictionary in _rooms:
		var g: LightGrid = r.get("grid")
		if g != null:
			for l: Dictionary in r.get("lights", []):
				var lid := int(l.get("id", -1))
				if lid >= 0:
					g.remove(lid)
		var root: Node3D = r.get("node")
		if root != null and is_instance_valid(root):
			root.queue_free()
	_rooms.clear()


func active_light_count() -> int:
	var n := 0
	for r: Dictionary in _rooms:
		for l: Dictionary in r.get("lights", []):
			if int(l.get("id", -1)) >= 0:
				n += 1
	return n


func room_count() -> int:
	return _rooms.size()


func step(delta: float) -> void:
	_time += delta
	for r: Dictionary in _rooms:
		var g: LightGrid = r.get("grid")
		if g != null:
			for l: Dictionary in r.get("lights", []):
				var lid := int(l.get("id", -1))
				if lid < 0:
					continue
				var mode := String(l.get("mode", "fire"))
				var base_col: Color = l.base_color
				var dice: float = float(l.dice)
				if mode == "pulse":
					var spd := float(l.get("speed", 1.65))
					var wave := 0.5 + 0.5 * sin(_time * spd + dice * TAU)
					var calm := FireLight.calm(_time, dice, 0.08)
					var mult := lerpf(0.68, 1.32, pow(wave, 1.25)) * calm
					g.tint(lid, base_col * mult)
					g.burn(lid, lerpf(0.94, 1.12, wave), Vector2.ZERO)
				else:
					var fl := FireLight.at(_time, dice, true)
					g.tint(lid, base_col * fl)
					g.burn(lid, FireLight.size(_time, dice), FireLight.shake(_time, dice))
		for sw: Dictionary in r.get("swayers", []):
			var n: Node3D = sw.get("node")
			if is_instance_valid(n):
				var ph: float = float(sw.phase)
				n.rotation.z = float(sw.base_rz) + sin(_time * 1.15 + ph) * 0.065
				n.rotation.y = float(sw.base_ry) + cos(_time * 0.72 + ph) * 0.11
		for fl_n: Dictionary in r.get("flames", []):
			var fn: Node = fl_n.get("node")
			if is_instance_valid(fn):
				Fx3D.shine(fn, float(fl_n.power) * FireLight.at(_time, float(fl_n.dice), true))


# --- Screen-Space Isometric Diorama Coordinate Helpers ---------------------------------------------------------------

static func _scr(sx: float, sy: float) -> Vector2:
	return Vector2(13.0 + (sy + sx) * INV_SQRT2, 13.0 + (sy - sx) * INV_SQRT2)


static func make_sample_layout(style: String, seed_val: int = 7) -> Dictionary:
	var floor_cells := {}
	var center := Vector2(13.0, 13.0)
	for y in range(3, 24):
		for x in range(3, 24):
			var d := Vector2(float(x) - center.x, float(y) - center.y)
			var sx := (d.x - d.y) * INV_SQRT2
			var sy := (d.x + d.y) * INV_SQRT2
			var ang := atan2(sy, sx)
			var rx := 4.8 if style == "swamp_cave" else 5.2
			var ry := 8.8 if style == "swamp_cave" else 9.0
			var wob := 1.0 + 0.10 * sin(ang * 3.0 + float(seed_val)) + 0.06 * cos(ang * 2.0 - 0.5)
			if Vector2(sx / (rx * wob), sy / (ry * wob)).length() <= 1.0:
				floor_cells[Vector2i(x, y)] = true
	return {
		"style": style, "type": style, "level": 1, "region": Vector2i.ZERO,
		"floor_cells": floor_cells, "rooms": [Rect2i(8, 8, 10, 10)],
		"boss_room": Rect2i(), "caverns": [{"center": Vector2i(13, 13), "radius": 5.5}],
		"up": Vector2i(10, 18), "down": Vector2i(-999999, -999999),
		"chest_cells": {}, "torches": [], "rails": [], "props": [],
	}


# --- Sculpted Height & Mask Functions: Swamp Cave v8 -----------------------------------------------------------------

static func _swamp_path_cx(sy: float) -> float:
	return 0.52 * sin(sy * 0.30 + 0.45) - 0.08 * sy


static func _swamp_cove_depth(sx: float, sy: float) -> float:
	var d := Vector2((sx - 1.78) / 1.32, (sy - 3.35) / 2.75).length()
	var wob := 0.15 * sin(sy * 1.45 + 0.6) + 0.10 * cos(sx * 2.1 - sy * 0.9)
	return clampf(1.0 - smoothstep(0.32, 1.08, d + wob), 0.0, 1.0)


static func _swamp_surface(sx: float, sy: float) -> Dictionary:
	var cx := _swamp_path_cx(sy)
	var dist := absf(sx - cx)
	var wob := 0.30 * sin(sy * 0.85 + 1.1) + 0.18 * cos(sy * 1.65 - sx * 0.7)
	var bank := clampf(smoothstep(0.92, 2.38, dist + wob), 0.0, 1.0)
	var cove := _swamp_cove_depth(sx, sy)
	var bank_eff := bank * (1.0 - smoothstep(0.05, 0.45, cove))
	var roll := 0.045 * sin(sx * 1.3 + sy * 0.85) + 0.028 * cos(sx * 2.1 - sy * 1.4)
	var h := 0.28 + roll + bank_eff * bank_eff * 0.85 - cove * 0.22
	if cove > 0.28:
		h = lerpf(h, 0.08, smoothstep(0.28, 0.65, cove))
	var damp := clampf(0.5 + 0.5 * sin(sx * 1.6 - sy * 0.9 + 0.7) - bank_eff * 0.6, 0.0, 1.0)
	return {"h": h, "bank": bank_eff, "water": cove, "damp": damp}


static func _swamp_y(sx: float, sy: float) -> float:
	return float(_swamp_surface(sx, sy).h)


# --- Sculpted Height & Mask Functions: Corrupted Oasis v8 ------------------------------------------------------------

static func _oasis_path_cx(sy: float) -> float:
	return 0.40 * sin(sy * 0.28 - 0.35) + 0.06 * sy


static func _oasis_corrupt_weight(sx: float, sy: float) -> float:
	# Continuous irregular rock-hugging corruption veins along BOTH canyon bases + radiating dead-tree/crystal fans!
	# ZERO isolated round red saucers!
	var cx := _oasis_path_cx(sy)
	var dist := absf(sx - cx)
	var wall_wob := 0.42 * sin(sy * 0.72 + sx * 0.95) + 0.26 * cos(sy * 1.48 - sx * 1.15)
	# Organic creeping rot seeping out from rock fissures along both canyon wall margins
	var wall_creep := clampf(smoothstep(1.32, 2.38, dist + wall_wob), 0.0, 1.0) * (0.58 + 0.42 * sin(sy * 0.55 + (0.4 if sx > 0.0 else 2.2)))
	# Asymmetric bleeding fans around dead tree roots, ribcage hollow & right crystal fissures
	var fans: Array = [
		[Vector2(-1.18, -2.25), 2.15, 2.55, 1.10],  # Spreading out beneath gnarled dead desert tree roots!
		[Vector2(1.72, -3.05), 1.85, 2.65, 0.96],   # Upper-right wall fissure streaming down canyon edge
		[Vector2(1.85, 1.85), 1.90, 2.85, 0.96],    # Mid-right alcove blending into wall corruption
		[Vector2(-1.68, 4.15), 1.75, 2.35, 0.94],   # Lower-left bone hollow & dark rock cleft
		[Vector2(1.45, -6.25), 1.65, 2.10, 0.90],   # Deep upper-right canyon narrows vein
	]
	var w := wall_creep * 0.76
	for pk: Array in fans:
		var c: Vector2 = pk[0]
		var dx := (sx - c.x) / float(pk[1])
		var dy := (sy - c.y) / float(pk[2])
		var d := Vector2(dx, dy).length()
		var wob := 0.24 * sin(sx * 1.85 + sy * 1.45) + 0.16 * cos(sx * 3.1 - sy * 2.2) + 0.10 * sin(sx * 4.7 - sy * 3.6)
		w = maxf(w, clampf(1.0 - smoothstep(0.18, 1.04, d + wob), 0.0, 1.0) * float(pk[3]))
	# Keep a clean winding sunlit sandy trail spine through the center (just like all 5 reference panels!)
	var trail_clear := smoothstep(0.32, 1.02, dist + 0.22 * sin(sy * 0.95 + 0.8))
	return clampf(w * lerpf(0.24, 1.0, trail_clear), 0.0, 1.0)


static func _oasis_surface(sx: float, sy: float) -> Dictionary:
	var cx := _oasis_path_cx(sy)
	var dist := absf(sx - cx)
	var wob := 0.24 * sin(sy * 0.78 + 0.8) + 0.15 * cos(sy * 1.45 + sx * 0.8)
	var bank := clampf(smoothstep(1.38, 2.95, dist + wob), 0.0, 1.0)
	var dune := 0.085 * sin(sx * 1.15 - sy * 0.60 + sin(sy * 0.42) * 0.9) + 0.040 * cos(sx * 2.0 + sy * 1.0)
	var tree_mound := 0.28 * clampf(1.0 - Vector2((sx + 1.32) / 1.25, (sy + 2.45) / 1.45).length(), 0.0, 1.0)
	var h := 0.34 + dune + bank * bank * 0.98 + tree_mound
	var corrupt := _oasis_corrupt_weight(sx, sy)
	return {"h": h, "bank": bank, "corrupt": corrupt}


static func _oasis_y(sx: float, sy: float) -> float:
	return float(_oasis_surface(sx, sy).h)


static func _swamp_contact_ao(sx: float, sy: float) -> float:
	# Baked ground contact-AO beneath cliffs, boulders, fallen hollow log, boardwalk posts & mushroom alcoves!
	var occluders: Array = [
		[Vector2(-2.55, -5.2), 1.35], [Vector2(-2.45, -2.8), 1.25], [Vector2(-2.55, -0.2), 1.30],
		[Vector2(-2.45, 2.2), 1.25], [Vector2(-2.55, 5.4), 1.30], [Vector2(-2.20, 7.8), 1.40],
		[Vector2(2.60, -5.6), 1.35], [Vector2(2.65, -3.2), 1.25], [Vector2(2.70, -1.2), 1.25],
		[Vector2(2.65, 0.9), 1.20], [Vector2(2.80, 6.1), 1.35], [Vector2(2.25, 8.2), 1.40],
		[Vector2(-1.12, 3.65), 1.15], [Vector2(-1.78, -3.95), 0.95], [Vector2(1.88, -4.35), 0.95],
		[Vector2(2.05, -0.55), 0.90], [Vector2(-1.78, 4.75), 0.90],
	]
	var ao := 1.0
	for oc: Array in occluders:
		var c: Vector2 = oc[0]
		var r: float = float(oc[1])
		var d := Vector2(sx - c.x, sy - c.y).length()
		if d < r:
			ao *= lerpf(0.44, 1.0, smoothstep(0.15, 1.0, d / r))
	return clampf(ao, 0.32, 1.0)


static func _oasis_contact_ao(sx: float, sy: float) -> float:
	# Baked ground contact-AO beneath canyon walls, hero sunlit boulders, dead tree mound, ribcage & crystal alcoves!
	var occluders: Array = [
		[Vector2(-2.18, -2.55), 1.45], [Vector2(-1.62, -3.45), 1.20], [Vector2(-1.32, -2.45), 1.35],
		[Vector2(2.45, -3.75), 1.50], [Vector2(2.25, -2.25), 1.25], [Vector2(2.55, 0.65), 1.45],
		[Vector2(2.48, 3.05), 1.35], [Vector2(-2.55, 0.45), 1.35], [Vector2(-2.45, 2.35), 1.35],
		[Vector2(-2.25, 5.35), 1.45], [Vector2(-1.36, 3.65), 1.15],
		# Hero sunlit corridor boulders (grounds them cleanly into golden sand!)
		[Vector2(0.92, 3.85), 1.05], [Vector2(-0.95, 1.15), 0.95], [Vector2(0.98, -0.75), 1.00],
		[Vector2(-0.75, 6.25), 1.05], [Vector2(0.72, 7.65), 1.00], [Vector2(0.68, -0.95), 0.78],
		[Vector2(1.58, -3.15), 0.95], [Vector2(1.68, 2.05), 0.95], [Vector2(-1.62, 4.35), 0.90],
	]
	var ao := 1.0
	for oc: Array in occluders:
		var c: Vector2 = oc[0]
		var r: float = float(oc[1])
		var d := Vector2(sx - c.x, sy - c.y).length()
		if d < r:
			ao *= lerpf(0.38, 1.0, smoothstep(0.18, 1.0, d / r))
	return clampf(ao, 0.28, 1.0)


# --- SAMPLE ROOM 1: SWAMP CAVE v8 (S5-13 — matched directly to owner reference art) ----------------------------------

func build_swamp_cave_room(grid: LightGrid, seed_val: int = 7) -> Dictionary:
	var root := Node3D.new()
	root.name = "SwampCaveSample"
	add_child(root)

	var lights: Array[Dictionary] = []
	var flames: Array[Dictionary] = []
	var swayers: Array[Dictionary] = []
	var tris := 0
	var draws := 0

	var shrine_2d := _scr(-1.68, 1.05)
	var shroom_green_2d := _scr(-1.78, -3.95)
	var shroom_teal_2d := _scr(1.88, -4.35)
	var shroom_purp_a_2d := _scr(2.05, -0.55)
	var shroom_purp_b_2d := _scr(-1.78, 4.75)

	if _live:
		# 1. Bespoke 80x80 Sculpted Winding Swamp Gorge Terrain with 4K analytical bump mud & dark bog cove!
		var floor_mi := _build_sculpted_terrain(88, 7.6, 16.0, func(sx: float, sy: float) -> Dictionary:
			var s := _swamp_surface(sx, sy)
			var ao := _swamp_contact_ao(sx, sy)
			return {"h": float(s.h), "col": Color(float(s.bank), float(s.water), float(s.damp), ao)}
		)
		floor_mi.name = "SwampGrottoFloor"
		floor_mi.material_override = _swamp_floor_material()
		floor_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(floor_mi)
		tris += _mesh_tris(floor_mi.mesh)
		draws += 1

		# 2. Enclosing Sculpted Dark Wet Charcoal-Slate Cavern Cliffs & 60+ Tiered Mossy Boulders/Ground Stones!
		var moss_rock_mat := _bog_moss_rock_material()
		var bog_candles_mat := _atlas_tinted_mat("cr_furnish", Color(0.98, 0.86, 0.64), 0.14, Vector3(0.08, 0.07, 0.05), Vector3(0.45, 0.24, 0.07))
		var bog_bones_mat := _atlas_tinted_mat("cr_stubs", Color(0.76, 0.70, 0.60), 0.32, Vector3(0.09, 0.10, 0.10), Vector3.ZERO)

		var rock_specs: Array = []
		# Sculpted Back-Top Cavern Arch filling the entire upper edge with rich wet charcoal rock (ZERO dead black sky!).
		for bk: Array in [
			["mk_buttress_b", -3.4, -7.8, -0.50, 22, Vector3(0.62, 0.68, 0.56)],
			["mk_outcrop_a", -1.4, -8.5, -0.45, 48, Vector3(0.96, 1.15, 0.86)],
			["mk_outcrop_a", 0.9, -8.8, -0.48, -18, Vector3(0.98, 1.12, 0.88)],
			["mk_buttress_a", 2.8, -8.2, -0.50, -38, Vector3(0.62, 0.66, 0.56)],
			["mk_outcrop_a", 4.1, -7.2, -0.48, -58, Vector3(0.94, 1.10, 0.84)],
		]:
			var p2 := _scr(float(bk[1]), float(bk[2]))
			rock_specs.append([bk[0], false, Vector3(p2.x, _swamp_y(float(bk[1]), float(bk[2])) + float(bk[3]), p2.y), Vector3(0, float(bk[4]), 0), bk[5], moss_rock_mat])

		# Outer Left & Right Dark Cavern Cliff Flanks (inner rock faces frame screen edges cleanly!)
		for lf: Array in [
			["mk_outcrop_a", -4.30, -5.6, -0.48, 36, Vector3(0.86, 1.00, 0.78)],
			["mk_buttress_b", -4.40, -2.6, -0.55, 52, Vector3(0.54, 0.58, 0.48)],
			["mk_outcrop_a", -4.25, 0.4, -0.48, 30, Vector3(0.86, 0.96, 0.78)],
			["mk_buttress_a", -4.45, 3.4, -0.52, 64, Vector3(0.54, 0.54, 0.48)],
			["mk_outcrop_a", -4.25, 6.4, -0.48, 42, Vector3(0.86, 0.90, 0.78)],
			["mk_outcrop_a", -3.85, 9.6, -0.50, 28, Vector3(0.84, 0.80, 0.76)],
		]:
			var p2 := _scr(float(lf[1]), float(lf[2]))
			rock_specs.append([lf[0], false, Vector3(p2.x, _swamp_y(float(lf[1]), float(lf[2])) + float(lf[3]), p2.y), Vector3(0, float(lf[4]), 0), lf[5], moss_rock_mat])

		for rf: Array in [
			["mk_outcrop_a", 4.35, -5.4, -0.48, -42, Vector3(0.88, 1.00, 0.80)],
			["mk_buttress_b", 4.45, -2.4, -0.55, -56, Vector3(0.54, 0.56, 0.48)],
			["mk_outcrop_a", 4.40, 0.6, -0.48, -34, Vector3(0.86, 0.92, 0.78)],
			["mk_buttress_a", 4.65, 3.8, -0.55, -62, Vector3(0.54, 0.52, 0.48)],
			["mk_outcrop_a", 4.35, 7.2, -0.48, -38, Vector3(0.88, 0.86, 0.80)],
			["mk_outcrop_a", 3.65, 10.4, -0.52, -24, Vector3(0.84, 0.76, 0.76)],
		]:
			var p2 := _scr(float(rf[1]), float(rf[2]))
			rock_specs.append([rf[0], false, Vector3(p2.x, _swamp_y(float(rf[1]), float(rf[2])) + float(rf[3]), p2.y), Vector3(0, float(rf[4]), 0), rf[5], moss_rock_mat])

		# 28 Medium Tiered Bank Boulders & Mossy Ledges + Distant Tunnel-Mouth Sill Boulders (hides top floor cut seamlessly!).
		for bd: Array in [
			["mk_boulder_a", -2.55, -5.2, -0.14, 24, Vector3(0.68, 0.56, 0.68)],
			["mk_boulder_b", -2.45, -2.8, -0.12, -38, Vector3(0.62, 0.50, 0.62)],
			["mk_boulder_c", -2.55, -0.2, -0.14, 52, Vector3(0.66, 0.54, 0.64)],
			["mk_boulder_a", -2.45, 2.2, -0.14, -22, Vector3(0.64, 0.50, 0.64)],
			["mk_boulder_d", -2.55, 5.4, -0.14, 68, Vector3(0.66, 0.54, 0.66)],
			["mk_boulder_b", -2.20, 7.8, -0.14, -44, Vector3(0.74, 0.58, 0.72)],
			["mk_boulder_c", -1.65, 9.6, -0.16, 32, Vector3(0.70, 0.54, 0.70)],
			["mk_boulder_c", 2.60, -5.6, -0.14, -28, Vector3(0.68, 0.56, 0.68)],
			["mk_boulder_a", 2.65, -3.2, -0.12, 46, Vector3(0.62, 0.52, 0.62)],
			["mk_boulder_b", 2.70, -1.2, -0.14, -64, Vector3(0.64, 0.52, 0.64)],
			["mk_boulder_d", 2.65, 0.9, -0.14, 34, Vector3(0.60, 0.46, 0.60)],
			["mk_boulder_c", 2.80, 6.1, -0.14, -36, Vector3(0.68, 0.54, 0.66)],
			["mk_boulder_a", 2.25, 8.2, -0.14, 54, Vector3(0.76, 0.58, 0.74)],
			["mk_boulder_b", 1.65, 9.9, -0.16, -24, Vector3(0.70, 0.52, 0.70)],
			["mk_rubble_a", -1.65, -3.3, -0.06, 18, Vector3(0.60, 0.42, 0.60)],
			["mk_rubble_a", 1.68, -3.7, -0.06, -42, Vector3(0.58, 0.40, 0.58)],
			["mk_rubble_a", -1.62, 1.5, -0.06, 62, Vector3(0.58, 0.42, 0.58)],
			["mk_rubble_a", 1.25, 1.3, -0.06, -24, Vector3(0.54, 0.38, 0.54)],
			["mk_rubble_a", -1.45, 6.4, -0.06, 36, Vector3(0.62, 0.44, 0.62)],
			["mk_rubble_a", 0.35, -6.8, -0.08, -15, Vector3(0.68, 0.48, 0.68)],
			["mk_rubble_a", -0.25, -8.2, -0.10, 42, Vector3(0.76, 0.52, 0.76)],
			["mk_boulder_d", 0.65, -8.4, -0.14, -34, Vector3(0.72, 0.56, 0.72)],
			["mk_boulder_b", -0.55, -8.6, -0.18, 26, Vector3(0.66, 0.42, 0.66)],
			["mk_boulder_a", 0.15, -9.1, -0.22, -48, Vector3(0.74, 0.44, 0.74)],
			["mk_rubble_a", -1.75, -6.4, -0.08, 48, Vector3(0.64, 0.46, 0.64)],
			["mk_rubble_a", 1.85, -6.6, -0.08, -54, Vector3(0.64, 0.46, 0.64)],
			["mk_boulder_d", -1.95, 1.15, -0.10, 20, Vector3(0.44, 0.36, 0.44)],
			["mk_boulder_c", 0.95, 6.85, -0.10, -40, Vector3(0.50, 0.38, 0.50)],
			# Messy mossy rock islands & mounds breaking up the upper-center bare mud expanse & bog cove shore!
			["mk_boulder_c", -0.82, -5.25, -0.14, 38, Vector3(0.48, 0.32, 0.44)],
			["mk_rubble_a", 0.92, -3.15, -0.08, -28, Vector3(0.52, 0.32, 0.48)],
			["mk_boulder_d", -0.95, -2.55, -0.12, 64, Vector3(0.42, 0.28, 0.42)],
			["mk_boulder_b", 1.12, 2.15, -0.18, -18, Vector3(0.40, 0.26, 0.38)],
			["mk_boulder_a", -0.68, -7.85, -0.16, 42, Vector3(0.68, 0.46, 0.62)],
			["mk_boulder_c", 0.75, -7.65, -0.16, -54, Vector3(0.66, 0.44, 0.60)],
			["mk_boulder_d", -0.68, -4.35, -0.10, 26, Vector3(0.38, 0.26, 0.36)],
			["mk_boulder_a", 0.82, -2.45, -0.12, -44, Vector3(0.42, 0.28, 0.40)],
		]:
			var p2 := _scr(float(bd[1]), float(bd[2]))
			rock_specs.append([bd[0], false, Vector3(p2.x, _swamp_y(float(bd[1]), float(bd[2])) + float(bd[3]), p2.y), Vector3(0, float(bd[4]), 0), bd[5], moss_rock_mat])

		# 64 Small Scattered Mossy Bank Stones & Half-Buried Cobbles breaking up the mud-to-wall border organically!
		var s_rng := RandomNumberGenerator.new()
		s_rng.seed = seed_val * 97 + 13
		for i in 64:
			var side_s := -1.0 if (i % 2 == 0) else 1.0
			var sy := lerpf(-7.8, 9.2, float(i) / 63.0) + s_rng.randf_range(-0.4, 0.4)
			var cx := _swamp_path_cx(sy)
			var is_path_pebble := (i % 4 == 0)
			var sx := cx + side_s * (s_rng.randf_range(0.45, 1.25) if is_path_pebble else s_rng.randf_range(1.05, 2.25))
			if _swamp_cove_depth(sx, sy) > 0.22:
				continue
			var p2 := _scr(sx, sy)
			var pid: String = ["mk_boulder_d", "mk_rubble_a", "mk_boulder_b"][i % 3]
			var s_sc := s_rng.randf_range(0.11, 0.22) if is_path_pebble else s_rng.randf_range(0.18, 0.36)
			rock_specs.append([pid, false, Vector3(p2.x, _swamp_y(sx, sy) - 0.06, p2.y), Vector3(s_rng.randf_range(-6, 6), s_rng.randf_range(0, 360), s_rng.randf_range(-6, 6)), Vector3(s_sc, s_sc * 0.56, s_sc), moss_rock_mat])

		# Tiny warm wax candle shrine tucked quietly into the dark left rocky niche!
		var shrine_pos := Vector3(shrine_2d.x, _swamp_y(-1.68, 1.05) + 0.02, shrine_2d.y)
		var bones_2d := _scr(-1.35, 1.75)
		rock_specs.append(["cr_candle_cluster", false, shrine_pos, Vector3(0, 26, 0), Vector3.ONE * 1.18, bog_candles_mat])
		rock_specs.append(["cr_bones", false, Vector3(bones_2d.x, _swamp_y(-1.35, 1.75) + 0.01, bones_2d.y), Vector3(0, -28, 0), Vector3.ONE * 0.88, bog_bones_mat])

		var rp_added := _place_props(root, rock_specs)
		tris += int(rp_added.tris)
		draws += int(rp_added.draws)

		# 3. Thick Gnarled Dark Mossy Cavern Root-Walls, 3D Hanging Moss Curtains, Fallen Dead Twigs & Fallen Mossy Hollow Log!
		var root_wood_mat := _bog_wood_material(Color(0.28, 0.23, 0.18), 0.78, Vector3(0.18, 0.20, 0.19), false)
		var log_wood_mat := _bog_wood_material(Color(0.58, 0.48, 0.36), 0.72, Vector3(0.38, 0.44, 0.38), false, Color(0.13, 0.27, 0.085))
		var roots_mi := MeshInstance3D.new()
		roots_mi.name = "SwampGnarledRoots"
		roots_mi.mesh = _make_swamp_roots_mesh()
		roots_mi.material_override = root_wood_mat
		roots_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(roots_mi)
		tris += _mesh_tris(roots_mi.mesh)
		draws += 1

		# Scattered gnarled fallen bog twigs & dead mossy limbs across the winding trail edges (natural damp mossy bark!).
		var twig_wood_mat := _bog_wood_material(Color(0.38, 0.31, 0.23), 0.68, Vector3(0.24, 0.27, 0.24), false, Color(0.09, 0.19, 0.065))
		var twigs_mi := MeshInstance3D.new()
		twigs_mi.name = "SwampFallenTwigs"
		twigs_mi.mesh = _make_swamp_fallen_twigs_mesh()
		twigs_mi.material_override = twig_wood_mat
		twigs_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(twigs_mi)
		tris += _mesh_tris(twigs_mi.mesh)
		draws += 1

		# 38 Lush 3D Draped Hanging Wall-Moss Curtains cascading down both dark cavern walls & overhangs!
		var wall_moss_mi := MeshInstance3D.new()
		wall_moss_mi.name = "SwampWallMossCurtains"
		wall_moss_mi.mesh = _make_swamp_wall_moss_curtains_mesh()
		wall_moss_mi.material_override = _swamp_wall_moss_material()
		wall_moss_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(wall_moss_mi)
		tris += _mesh_tris(wall_moss_mi.mesh)
		draws += 1

		# Chunky gnarled mossy fallen hollow tree trunk with tangled root-ball & moss blanket (top-left ref panel!).
		var log_2d := _scr(-1.22, 3.68)
		var log_mi := MeshInstance3D.new()
		log_mi.name = "SwampFallenMossyLog"
		log_mi.mesh = _make_fallen_mossy_log_mesh()
		log_mi.position = Vector3(log_2d.x, _swamp_y(-1.22, 3.68) + 0.05, log_2d.y)
		log_mi.rotation = Vector3(0.0, deg_to_rad(32.0), 0.0)
		log_mi.material_override = log_wood_mat
		log_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(log_mi)
		tris += _mesh_tris(log_mi.mesh)
		draws += 1

		# 4. Wide, Heavy, Crooked Aged Timber Swamp Bridge spanning dramatically across the lower bog cove (top-right ref!).
		var plank_wood_mat := _bog_wood_material(Color(0.42, 0.36, 0.29), 0.48, Vector3(0.28, 0.30, 0.28), false, Color(0.09, 0.19, 0.065))
		var rack_wood_mat := _bog_wood_material(Color(0.50, 0.41, 0.31), 0.38, Vector3(0.30, 0.32, 0.30), false)
		var bw_2d := _scr(1.32, 4.92)
		var bw_mi := MeshInstance3D.new()
		bw_mi.name = "BogPlankBoardwalk"
		bw_mi.mesh = _make_bog_boardwalk_mesh()
		bw_mi.position = Vector3(bw_2d.x, 0.29, bw_2d.y)
		bw_mi.rotation = Vector3(0.0, deg_to_rad(-34.0), 0.0)
		bw_mi.material_override = plank_wood_mat
		bw_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(bw_mi)
		tris += _mesh_tris(bw_mi.mesh)
		draws += 1

		# 5. Authentic Blair Witch Hanging Timber Frame along upper-left rocky bank + 2 hanging upper-cave twig charms!
		var rack_2d := _scr(-1.55, -1.05)
		var rack_pos := Vector3(rack_2d.x, _swamp_y(-1.55, -1.05) - 0.02, rack_2d.y)
		var rack_res := _place_blair_witch_rack(root, rack_pos, deg_to_rad(56.0), rack_wood_mat)
		tris += int(rack_res.tris)
		draws += int(rack_res.draws)
		swayers.append_array(rack_res.swayers)

		var hang_charm_mat := _bog_wood_material(Color(0.62, 0.52, 0.36), 0.15, Vector3(0.28, 0.34, 0.32), false)
		for hc: Array in [
			[_scr(-0.65, -5.65), 1.65, _make_twig_star_mesh(), 0.54, 0.35],
			[_scr(0.85, -6.15), 1.72, _make_twig_wheel_mesh(), 0.50, -0.45],
			[_scr(-0.12, -4.35), 1.56, _make_twig_effigy_mesh(), 0.44, 0.18],
		]:
			var hp: Vector2 = hc[0]
			var hmi := MeshInstance3D.new()
			hmi.mesh = hc[2] as Mesh
			hmi.position = Vector3(hp.x, float(hc[1]), hp.y)
			hmi.scale = Vector3.ONE * float(hc[3])
			hmi.rotation = Vector3(0.0, float(hc[4]), 0.0)
			hmi.material_override = hang_charm_mat
			hmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			root.add_child(hmi)
			tris += _mesh_tris(hc[2] as Mesh)
			draws += 1
			swayers.append({"node": hmi, "base_ry": float(hc[4]), "base_rz": 0.0, "phase": float(hc[1]) * 3.1})

		# 6. Six Dense Classic Domed Bioluminescent Toadstool Bouquets (8-9 caps each, ZERO giant flat ruffles!)
		#    + 32 Scattered Tiny Baby Glowing Sprouts carpeting crevices & sprouting directly atop the fallen mossy log!
		var sk_em_3 := SwampKit.glowing("shroom_3", Vector3(0.08, 1.24, 0.84), Vector3(0.07, 0.52, 0.40), 1.48, 0.16)
		var sk_cyan_1 := SwampKit.glowing("shroom_1", Vector3(0.06, 1.18, 1.28), Vector3(0.06, 0.48, 0.56), 1.48, 0.18)
		var sk_cyan_3 := SwampKit.glowing("shroom_3", Vector3(0.06, 1.20, 1.32), Vector3(0.06, 0.50, 0.58), 1.48, 0.16)
		var sk_purp_1 := SwampKit.glowing("shroom_1", Vector3(0.78, 0.16, 1.44), Vector3(0.36, 0.10, 0.64), 1.48, 0.18)
		var sk_purp_3 := SwampKit.glowing("shroom_3", Vector3(0.72, 0.14, 1.38), Vector3(0.32, 0.09, 0.60), 1.48, 0.18)
		# Use UV-based dark moody damp-fern material on fern_far.res (avoids unbound COLOR buffer NaN in shroom.gdshader!).
		var sk_fern := _bog_wood_material(Color(0.085, 0.165, 0.072), 0.42, Vector3(0.14, 0.20, 0.14), false)
		var sk_reeds := SwampKit.glowing("reeds", Vector3.ZERO, Vector3(0.16, 0.24, 0.12), 0.0, 0.0, 0.35)
		var sk_shrub := SwampKit.glowing("shrub", Vector3.ZERO, Vector3(0.11, 0.20, 0.11), 0.0, 0.0, 0.25)
		var sk_lily := _bog_wood_material(Color(0.20, 0.42, 0.14), 0.0, Vector3(0.24, 0.34, 0.22), false)

		var flora: Array = []
		var m_s1 := SwampKit.model("shroom_1_small")
		var m_s3 := SwampKit.model("shroom_3_small")

		var bouquets: Array = [
			# Upper-left lush emerald-teal domed toadstool bouquet (exact top-left ref cluster!)
			[-1.78, -3.95, [
				[m_s3, sk_em_3, 0.00, 0.00, 0.86, 18], [m_s1, sk_cyan_1, 0.30, -0.30, 0.66, -42],
				[m_s3, sk_cyan_3, -0.24, 0.28, 0.54, 65], [m_s1, sk_em_3, 0.42, 0.24, 0.42, -15],
				[m_s3, sk_cyan_1, -0.14, -0.40, 0.36, 84], [m_s1, sk_cyan_3, 0.22, 0.46, 0.28, -72],
				[m_s3, sk_em_3, -0.34, -0.14, 0.30, 128], [m_s1, sk_cyan_1, 0.54, -0.10, 0.24, -108],
			]],
			# Upper-right glowing turquoise toadstool bouquet nestled deep in mossy cliff hollow!
			[1.88, -4.35, [
				[m_s3, sk_cyan_3, 0.00, 0.00, 0.84, -24], [m_s1, sk_em_3, -0.32, 0.26, 0.66, 48],
				[m_s3, sk_cyan_1, 0.26, 0.36, 0.52, -66], [m_s1, sk_cyan_3, -0.22, -0.34, 0.40, 22],
				[m_s3, sk_em_3, 0.16, -0.44, 0.34, 110], [m_s1, sk_cyan_1, -0.46, -0.10, 0.28, -42],
				[m_s3, sk_cyan_3, -0.12, 0.48, 0.26, 76], [m_s1, sk_em_3, 0.34, -0.18, 0.22, -124],
			]],
			# Mid-right deep violet-amethyst toadstool colony tucked under mossy right rocks!
			[2.05, -0.55, [
				[m_s3, sk_purp_3, 0.00, 0.00, 0.76, -32], [m_s1, sk_purp_1, -0.26, 0.32, 0.58, 54],
				[m_s3, sk_purp_1, 0.24, -0.28, 0.48, -78], [m_s1, sk_purp_3, -0.20, -0.38, 0.38, 16],
				[m_s3, sk_purp_1, 0.20, 0.38, 0.30, 88], [m_s1, sk_purp_3, -0.42, 0.10, 0.26, -54],
				[m_s3, sk_purp_1, -0.08, -0.52, 0.24, 142],
			]],
			# Lower-left violet + turquoise toadstool cluster tucking around the fallen mossy log!
			[-1.78, 4.75, [
				[m_s3, sk_purp_3, 0.00, 0.00, 0.74, 36], [m_s1, sk_purp_1, 0.32, 0.22, 0.56, -44],
				[m_s3, sk_purp_1, -0.24, -0.32, 0.44, 74], [m_s1, sk_purp_3, 0.20, -0.38, 0.34, -22],
				[m_s3, sk_cyan_3, 0.58, -0.68, 0.38, 48], [m_s1, sk_cyan_1, 0.36, -0.84, 0.28, -58],
				[m_s1, sk_purp_1, -0.32, 0.28, 0.26, 114], [m_s3, sk_purp_3, 0.14, 0.42, 0.24, -84],
			]],
			# Lower-right emerald-teal & violet colony framing the bog boardwalk edge!
			[2.05, 6.25, [
				[m_s3, sk_em_3, 0.00, 0.00, 0.78, -18], [m_s1, sk_cyan_1, -0.28, 0.26, 0.56, 62],
				[m_s3, sk_purp_3, -0.52, -0.24, 0.44, -40], [m_s1, sk_purp_1, -0.24, -0.46, 0.34, 84],
				[m_s3, sk_cyan_3, 0.22, 0.36, 0.32, -72], [m_s1, sk_em_3, -0.44, 0.14, 0.26, 128],
			]],
			# Distant upper-left deep tunnel amethyst accent!
			[-1.45, -6.55, [
				[m_s3, sk_purp_3, 0.00, 0.00, 0.58, 28], [m_s1, sk_purp_1, 0.24, 0.22, 0.42, -52],
				[m_s3, sk_purp_1, -0.22, 0.28, 0.32, 74], [m_s1, sk_cyan_1, 0.36, -0.18, 0.24, -90],
			]],
		]
		for bq: Array in bouquets:
			var bx := float(bq[0])
			var by := float(bq[1])
			for item: Array in bq[2]:
				var ix := bx + float(item[2])
				var iy := by + float(item[3])
				var p2 := _scr(ix, iy)
				flora.append([item[0], item[1], Vector3(p2.x, _swamp_y(ix, iy) - 0.03, p2.y), Vector3(0, float(item[5]), 0), Vector3.ONE * float(item[4])])

		# 30 Tiny Baby Glowing Mushroom Sprouts tucked along mossy bank edges + growing right atop the fallen mossy log!
		for bb: Array in [
			[-1.25, -2.55, sk_purp_3, 0.22, 0.0], [-1.42, -2.35, sk_purp_1, 0.17, 0.0], [1.45, -2.45, sk_cyan_1, 0.22, 0.0],
			[1.62, -2.15, sk_cyan_3, 0.18, 0.0], [-1.35, 2.75, sk_cyan_1, 0.24, 0.0], [-1.52, 2.95, sk_em_3, 0.19, 0.0],
			[0.95, 4.15, sk_purp_1, 0.22, 0.0], [0.78, 4.35, sk_purp_3, 0.17, 0.0], [-1.25, 6.45, sk_purp_3, 0.25, 0.0],
			[-1.45, 6.75, sk_purp_1, 0.20, 0.0], [1.25, 7.25, sk_cyan_3, 0.24, 0.0], [1.48, 7.45, sk_purp_1, 0.19, 0.0],
			[-0.95, -5.25, sk_cyan_1, 0.24, 0.0], [1.22, -5.85, sk_em_3, 0.26, 0.0], [2.22, 2.35, sk_cyan_3, 0.22, 0.0],
			[2.32, 2.65, sk_cyan_1, 0.17, 0.0], [-1.62, 0.05, sk_cyan_3, 0.21, 0.0], [1.75, 0.85, sk_purp_3, 0.22, 0.0],
			[-0.78, 3.48, sk_cyan_1, 0.26, 0.0], [-0.58, 3.62, sk_em_3, 0.20, 0.0], [-0.95, 3.92, sk_cyan_3, 0.24, 0.0],
			[1.15, -3.45, sk_em_3, 0.20, 0.0], [-1.18, -4.65, sk_cyan_3, 0.22, 0.0], [1.35, 0.45, sk_purp_1, 0.19, 0.0],
			[-1.22, 5.65, sk_cyan_1, 0.20, 0.0], [1.62, 5.45, sk_em_3, 0.22, 0.0],
			# Tiny jewel-like turquoise toadstools sprouting directly ON TOP of the fallen mossy hollow log!
			[-1.18, 3.65, sk_cyan_3, 0.24, 0.42], [-1.04, 3.74, sk_em_3, 0.18, 0.40], [-1.36, 3.55, sk_cyan_1, 0.16, 0.44],
			[-0.86, 3.82, sk_cyan_3, 0.15, 0.34],
			# Foreground bottom-frame jewel mushrooms tucked into the mossy bottom-left & bottom-right banks!
			[-1.18, 7.65, sk_purp_3, 0.28, 0.0], [-0.95, 7.85, sk_cyan_1, 0.22, 0.0], [-1.34, 8.15, sk_purp_1, 0.20, 0.0],
			[0.95, 8.25, sk_em_3, 0.26, 0.0], [1.18, 8.55, sk_cyan_3, 0.20, 0.0],
		]:
			var p2 := _scr(float(bb[0]), float(bb[1]))
			var m_pick := m_s3 if int(absf(float(bb[0]) * 10.0)) % 2 == 0 else m_s1
			flora.append([m_pick, bb[2], Vector3(p2.x, _swamp_y(float(bb[0]), float(bb[1])) - 0.02 + float(bb[4]), p2.y), Vector3(0, float(bb[0]) * 95.0, 0), Vector3.ONE * float(bb[3])])

		# Dense lush dark wet swamp ferns, reeds & shrubs carpeting EVERY rocky bank transition + upper trail margins!
		var m_fern := SwampKit.model("fern")
		for fn_sp: Array in [
			[-1.95, -2.65, 0.82, 28], [-2.05, -4.95, 0.86, -54], [-1.88, 2.55, 0.84, 64], [-1.95, 5.75, 0.88, -32],
			[1.95, -2.75, 0.84, 118], [2.05, -5.55, 0.80, 42], [2.15, 0.65, 0.82, -68], [1.95, 7.35, 0.86, 22],
			[-1.65, 7.15, 0.88, 52], [1.45, -6.35, 0.80, -42], [-1.52, -0.25, 0.72, 82], [1.55, -1.65, 0.74, -24],
			[-1.35, 4.15, 0.78, 36], [0.95, 6.15, 0.76, -58],
			[-0.95, -5.45, 0.72, 114], [1.05, -3.45, 0.74, -36], [-1.08, -2.35, 0.68, 48], [1.18, -6.75, 0.76, -82],
		]:
			var p2 := _scr(float(fn_sp[0]), float(fn_sp[1]))
			flora.append([m_fern, sk_fern, Vector3(p2.x, _swamp_y(float(fn_sp[0]), float(fn_sp[1])) - 0.02, p2.y), Vector3(0, float(fn_sp[3]), 0), Vector3.ONE * float(fn_sp[2])])

		for rd_sp: Array in [
			[0.85, 2.05, 0.78, 0, 18], [0.76, 3.25, 0.82, 1, -48], [0.98, 4.15, 0.74, 2, 62],
			[2.38, 1.95, 0.84, 1, -26], [2.42, 3.85, 0.86, 0, 44], [-1.45, -1.95, 0.72, 2, -36],
			[-1.48, 5.25, 0.78, 0, 52], [1.45, -2.05, 0.74, 1, -64], [-1.45, 2.65, 0.74, 2, 38],
			[2.12, 4.55, 0.76, 0, -18], [-1.35, 6.95, 0.78, 1, 44], [1.28, -5.15, 0.74, 2, -52],
			[-0.92, -5.10, 0.72, 1, 24], [0.96, -3.10, 0.76, 0, -42], [-1.02, -3.45, 0.68, 2, 74],
			[1.08, -6.25, 0.74, 1, -18], [-0.88, -6.95, 0.72, 0, 56], [0.92, 0.65, 0.70, 2, -32],
		]:
			var p2 := _scr(float(rd_sp[0]), float(rd_sp[1]))
			flora.append([SwampKit.growth("reeds", int(rd_sp[3])), sk_reeds, Vector3(p2.x, _swamp_y(float(rd_sp[0]), float(rd_sp[1])) - 0.02, p2.y), Vector3(0, float(rd_sp[4]), 0), Vector3.ONE * float(rd_sp[2])])

		for sh_sp: Array in [
			[-2.15, -5.95, 0.90, 0, 22], [2.15, -6.15, 0.88, 1, -44], [-2.05, 6.65, 0.92, 2, 58],
			[2.15, 7.65, 0.90, 0, -28], [-2.15, 0.25, 0.82, 1, 44], [2.25, -1.75, 0.84, 2, -62],
		]:
			var p2 := _scr(float(sh_sp[0]), float(sh_sp[1]))
			flora.append([SwampKit.growth("shrub", int(sh_sp[3])), sk_shrub, Vector3(p2.x, _swamp_y(float(sh_sp[0]), float(sh_sp[1])) - 0.04, p2.y), Vector3(0, float(sh_sp[4]), 0), Vector3.ONE * float(sh_sp[2])])

		# Floating lily pads resting cleanly on the dark mirror-like right-hand bog cove (top-right ref panel!).
		for ly_sp: Array in [
			[1.68, 2.55, 1.02, 0, 24], [2.02, 3.35, 0.92, 1, -56], [1.45, 3.85, 0.84, 2, 82], [1.92, 2.05, 0.74, 0, -18],
		]:
			var p2 := _scr(float(ly_sp[0]), float(ly_sp[1]))
			flora.append([SwampKit.growth("lily", int(ly_sp[3])), sk_lily, Vector3(p2.x, 0.115, p2.y), Vector3(0, float(ly_sp[4]), 0), Vector3.ONE * float(ly_sp[2])])

		var sf_added := _place_mesh_specs(root, flora)
		tris += int(sf_added.tris)
		draws += int(sf_added.draws)

		# Soft volumetric halos around the 4 hero mushroom bouquets + faint cool-teal receding cavern depth mist at top!
		for halo: Array in [
			[-1.78, -3.95, 0.65, 1.40, Vector3(0.08, 0.54, 0.50)],
			[1.88, -4.35, 0.65, 1.40, Vector3(0.06, 0.50, 0.62)],
			[2.05, -0.55, 0.55, 1.25, Vector3(0.42, 0.14, 0.64)],
			[-1.78, 4.75, 0.55, 1.25, Vector3(0.38, 0.14, 0.60)],
			[0.10, -7.20, 1.35, 3.80, Vector3(0.04, 0.19, 0.22)],
		]:
			var hp2 := _scr(float(halo[0]), float(halo[1]))
			var hmi := MeshInstance3D.new()
			var hq := QuadMesh.new()
			hq.size = Vector2(float(halo[3]), float(halo[3]))
			hmi.mesh = hq
			hmi.position = Vector3(hp2.x, _swamp_y(float(halo[0]), float(halo[1])) + float(halo[2]), hp2.y)
			hmi.material_override = SwampKit.air(halo[4] as Vector3)
			hmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			root.add_child(hmi)
			tris += 2
			draws += 1

		# Tiny warm candle flame tucked quietly inside the left rocky shrine!
		var fl := Fx3D.make("flame", shrine_pos + Vector3(0.0, 0.28, 0.0), 0.15)
		root.add_child(fl)
		flames.append({"node": fl, "power": 0.96, "dice": 0.23})
		draws += 1

		# Drifting luminous cyan & violet cave spores.
		var parts := _make_underground_particles(0.0, Color(0.14, 0.96, 0.86), Color(0.68, 0.24, 1.0), Vector3(12.0, 2.6, 12.0), 42, seed_val)
		parts.name = "BogBiolumSpores"
		parts.position = Vector3(13.0, 0.35, 13.0)
		root.add_child(parts)
		tris += 84
		draws += 1

	# 7. Tightly scoped jewel-like LightGrid pools (keeps the central winding mud path authentically warm brown earth!).
	var lspecs: Array = [
		[shrine_2d, Color(1.0, 0.50, 0.14) * 2.8, 3.2, 0.94, "fire"],
		[shroom_green_2d, Color(0.08, 0.96, 0.46) * 2.8, 3.4, 1.02, "pulse"],
		[shroom_teal_2d, Color(0.06, 0.88, 0.98) * 2.8, 3.4, 1.02, "pulse"],
		[shroom_purp_a_2d, Color(0.60, 0.16, 1.0) * 2.6, 3.2, 0.98, "pulse"],
		[shroom_purp_b_2d, Color(0.58, 0.16, 1.0) * 2.5, 3.2, 0.98, "pulse"],
	]
	for ls: Array in lspecs:
		var lid := -1
		if grid != null:
			lid = grid.add(ls[0], ls[1], float(ls[2]), float(ls[3]), 0.92)
		lights.append({
			"id": lid, "base_color": ls[1], "mode": ls[4], "speed": 1.25,
			"dice": _det_float(["bog_l", (ls[0] as Vector2).x, (ls[0] as Vector2).y]),
		})

	var entry := {
		"style": "swamp_cave", "node": root, "grid": grid, "lights": lights,
		"flames": flames, "swayers": swayers, "tris": tris, "draws": draws,
		"center": Vector3(13.0, 0.35, 13.0),
		"missing_models": missing_models_for("swamp_cave"),
	}
	_rooms.append(entry)
	return entry


# --- SAMPLE ROOM 2: CORRUPTED OASIS v8 (S5-14 — matched directly to owner reference art) -----------------------------

func build_corrupted_oasis_room(grid: LightGrid, seed_val: int = 7) -> Dictionary:
	var root := Node3D.new()
	root.name = "CorruptedOasisSample"
	add_child(root)

	var lights: Array[Dictionary] = []
	var flames: Array[Dictionary] = []
	var tris := 0
	var draws := 0

	var cry_ur_2d := _scr(1.58, -3.15)
	var cry_mr_2d := _scr(1.68, 2.05)
	var cry_back_2d := _scr(1.28, -6.35)
	var cry_ul_2d := _scr(-1.25, -1.55)
	var cry_ll_2d := _scr(-2.02, 4.72)

	if _live:
		# 1. Bespoke 80x80 Sculpted Terracotta Sandstone Canyon Floor with 4K analytical wind-ripples & dried-blood veins!
		var floor_mi := _build_sculpted_terrain(88, 7.6, 16.2, func(sx: float, sy: float) -> Dictionary:
			var s := _oasis_surface(sx, sy)
			var ao := _oasis_contact_ao(sx, sy)
			return {"h": float(s.h), "col": Color(float(s.bank), float(s.corrupt), 0.0, ao)}
		)
		floor_mi.name = "OasisCanyonFloor"
		floor_mi.material_override = _oasis_floor_material()
		floor_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		root.add_child(floor_mi)
		tris += _mesh_tris(floor_mi.mesh)
		draws += 1

		# 2. Smooth Organic Curved Overhead Canyon-Rim Shadow Casters (silky cinematic diagonal sunlight across sand!).
		var ov_mi := _make_canyon_overhang_shadows()
		ov_mi.name = "CanyonSkylightOverhangShadow"
		root.add_child(ov_mi)

		# 3. Massive Stratified Cinnamon-Terracotta Canyon Walls & Dense Clustered Boulder/Scree Aprons!
		var rock_mat := _oasis_canyon_rock_material()
		var bone_mat := _oasis_bone_material()
		var desert_out_mat := PieceLayer.skin("models_out")

		var props: Array = []
		# Back canyon narrows framing the sunlit upper-left desert canyon pass!
		for bk: Array in [
			["mk_buttress_b", -3.6, -8.8, -0.60, 24, Vector3(0.62, 0.72, 0.54)],
			["mk_outcrop_a", -2.2, -10.2, -0.55, 42, Vector3(0.90, 1.18, 0.80)],
			["mk_buttress_b", 2.6, -9.2, -0.60, -48, Vector3(0.64, 0.74, 0.56)],
			["mk_outcrop_a", 4.2, -7.8, -0.55, -62, Vector3(0.94, 1.18, 0.84)],
		]:
			var p2 := _scr(float(bk[1]), float(bk[2]))
			props.append([bk[0], false, Vector3(p2.x, _oasis_y(float(bk[1]), float(bk[2])) + float(bk[3]), p2.y), Vector3(0, float(bk[4]), 0), bk[5], rock_mat])

		# Outer Left Terracotta Canyon Wall (extended cleanly down to sy = +12.4 so ZERO bright corners leak!)
		for lf: Array in [
			["mk_outcrop_a", -4.45, -5.8, -0.52, 36, Vector3(0.90, 1.15, 0.80)],
			["mk_buttress_b", -4.55, -2.5, -0.62, 54, Vector3(0.56, 0.64, 0.48)],
			["mk_outcrop_a", -4.40, 0.8, -0.52, 32, Vector3(0.88, 1.10, 0.78)],
			["mk_buttress_a", -4.55, 4.2, -0.58, 66, Vector3(0.56, 0.60, 0.48)],
			["mk_outcrop_a", -4.25, 7.6, -0.50, 44, Vector3(0.88, 0.98, 0.78)],
			["mk_outcrop_a", -3.65, 10.8, -0.52, 26, Vector3(0.92, 0.92, 0.84)],
			["mk_outcrop_a", -2.95, 12.6, -0.55, 48, Vector3(0.88, 0.84, 0.80)],
		]:
			var p2 := _scr(float(lf[1]), float(lf[2]))
			props.append([lf[0], false, Vector3(p2.x, _oasis_y(float(lf[1]), float(lf[2])) + float(lf[3]), p2.y), Vector3(0, float(lf[4]), 0), lf[5], rock_mat])

		# Massive Chunky Stratified Right Canyon Overhang Shelves (crowns catch golden sun, alcoves fall into deep shadow!)
		for rf: Array in [
			["mk_outcrop_a", 4.35, -5.0, -0.52, -44, Vector3(0.94, 1.14, 0.84)],
			["mk_buttress_b", 4.40, -1.5, -0.62, -58, Vector3(0.60, 0.66, 0.52)],
			["mk_outcrop_a", 4.45, 2.0, -0.52, -32, Vector3(0.94, 1.10, 0.84)],
			["mk_buttress_a", 4.60, 5.5, -0.58, -64, Vector3(0.58, 0.60, 0.50)],
			["mk_outcrop_a", 4.20, 8.8, -0.50, -38, Vector3(0.92, 0.96, 0.84)],
			["mk_outcrop_a", 3.50, 11.8, -0.52, -24, Vector3(0.92, 0.88, 0.84)],
			["mk_boulder_a", 2.65, 12.8, -0.25, -42, Vector3(0.94, 0.82, 0.94)],
			# Signature massive protruding sandstone overhang cap-rocks on the right rim (exact match to top-left ref panel!)
			["mk_boulder_a", 3.10, -2.55, 1.05, -28, Vector3(1.18, 0.72, 1.08)],
			["mk_boulder_b", 3.25, 1.35, 1.08, 36, Vector3(1.14, 0.68, 1.04)],
			["mk_boulder_c", 3.15, 5.15, 0.95, -52, Vector3(1.10, 0.65, 1.00)],
		]:
			var p2 := _scr(float(rf[1]), float(rf[2]))
			props.append([rf[0], false, Vector3(p2.x, _oasis_y(float(rf[1]), float(rf[2])) + float(rf[3]), p2.y), Vector3(0, float(rf[4]), 0), rf[5], rock_mat])

		# 36 Clustered Sandstone Boulders & Talus Scree grounding EVERY cliff wall, the tree mound & crystal alcoves!
		for bd: Array in [
			# Hero boulder mound supporting the gnarled leafless dead desert tree (roots grip & straddle these rocks!)
			["mk_boulder_a", -2.18, -2.55, -0.14, 18, Vector3(0.76, 0.68, 0.76)],
			["mk_boulder_b", -1.62, -3.45, -0.12, -42, Vector3(0.62, 0.52, 0.62)],
			["mk_boulder_c", -0.88, -3.15, -0.10, 64, Vector3(0.46, 0.38, 0.46)],
			["mk_boulder_d", -1.72, -1.95, -0.12, -28, Vector3(0.54, 0.42, 0.54)],
			["mk_boulder_c", -0.82, -2.05, -0.12, 42, Vector3(0.38, 0.30, 0.38)],
			["mk_rubble_a", -1.78, -1.25, -0.06, 28, Vector3(0.62, 0.46, 0.62)],
			["mk_boulder_b", 2.45, -3.75, -0.14, -36, Vector3(0.78, 0.68, 0.78)],
			["mk_boulder_c", 2.25, -2.25, -0.14, 52, Vector3(0.66, 0.54, 0.66)],
			["mk_boulder_d", 1.32, -4.15, -0.12, -22, Vector3(0.50, 0.40, 0.50)],
			["mk_rubble_a", 1.48, -2.35, -0.06, 74, Vector3(0.56, 0.40, 0.56)],
			["mk_boulder_a", 2.55, 0.65, -0.14, -48, Vector3(0.78, 0.66, 0.78)],
			["mk_boulder_c", 2.48, 3.05, -0.14, 34, Vector3(0.72, 0.62, 0.72)],
			["mk_boulder_b", 1.52, 1.05, -0.10, -64, Vector3(0.48, 0.40, 0.48)],
			["mk_rubble_a", 1.38, 2.85, -0.06, 22, Vector3(0.62, 0.44, 0.62)],
			["mk_boulder_c", -2.55, 0.45, -0.14, 42, Vector3(0.72, 0.60, 0.72)],
			["mk_boulder_b", -2.45, 2.35, -0.14, -28, Vector3(0.72, 0.60, 0.72)],
			["mk_boulder_a", -2.25, 5.35, -0.14, 58, Vector3(0.78, 0.66, 0.78)],
			["mk_boulder_d", -1.22, 5.15, -0.12, -44, Vector3(0.54, 0.44, 0.54)],
			["mk_rubble_a", -1.65, 3.85, -0.06, 42, Vector3(0.42, 0.32, 0.42)],
			["mk_rubble_a", -1.85, 2.95, -0.06, 16, Vector3(0.60, 0.42, 0.60)],
			["mk_boulder_b", 2.35, 5.95, -0.14, -34, Vector3(0.74, 0.60, 0.74)],
			["mk_boulder_d", 1.68, 7.35, -0.14, 48, Vector3(0.68, 0.56, 0.68)],
			["mk_boulder_c", -1.85, 7.65, -0.14, -52, Vector3(0.76, 0.62, 0.76)],
			["mk_boulder_a", -1.15, 9.55, -0.16, 24, Vector3(0.78, 0.62, 0.78)],
			["mk_boulder_b", 1.15, 9.95, -0.16, -38, Vector3(0.74, 0.58, 0.74)],
			["mk_boulder_d", 0.85, 4.75, -0.10, -18, Vector3(0.46, 0.34, 0.46)],
			["mk_boulder_d", -0.68, 0.95, -0.10, 62, Vector3(0.36, 0.28, 0.36)],
			["mk_boulder_d", 0.68, -0.95, -0.10, -38, Vector3(0.38, 0.28, 0.38)],
			# Hero sunlit canyon edge boulders adding rich sculptural rhythm along the sunlit sand corridor!
			["mk_boulder_a", 0.92, 3.85, -0.12, 24, Vector3(0.56, 0.44, 0.56)],
			["mk_boulder_b", -0.95, 1.15, -0.12, -48, Vector3(0.52, 0.40, 0.52)],
			["mk_boulder_c", 0.98, -0.75, -0.12, 66, Vector3(0.54, 0.42, 0.54)],
			["mk_boulder_d", -0.75, 6.25, -0.12, -26, Vector3(0.58, 0.44, 0.58)],
			["mk_boulder_b", 0.72, 7.65, -0.12, 42, Vector3(0.54, 0.42, 0.54)],
			["mk_boulder_d", -1.55, -6.15, -0.14, 34, Vector3(0.68, 0.54, 0.68)],
			["mk_boulder_b", 1.85, -6.45, -0.14, -46, Vector3(0.74, 0.60, 0.74)],
			["mk_rubble_a", 0.95, -5.65, -0.06, 28, Vector3(0.60, 0.40, 0.60)],
		]:
			var p2 := _scr(float(bd[1]), float(bd[2]))
			props.append([bd[0], false, Vector3(p2.x, _oasis_y(float(bd[1]), float(bd[2])) + float(bd[3]), p2.y), Vector3(0, float(bd[4]), 0), bd[5], rock_mat])

		# 95 Solidly-Embedded Full-Res Angular Canyon Stones & Boulder Clusters (ZERO thin floating shells!).
		var r_rng := RandomNumberGenerator.new()
		r_rng.seed = seed_val * 71 + 29
		for i in 95:
			var side_s := -1.0 if (i % 2 == 0) else 1.0
			var sy := lerpf(-8.2, 10.6, float(i) / 94.0) + r_rng.randf_range(-0.45, 0.45)
			var is_in_trail := (i % 5 == 0)
			var dist_r := r_rng.randf_range(0.34, 1.15) if is_in_trail else r_rng.randf_range(0.95, 2.55)
			var sx := _oasis_path_cx(sy) + side_s * dist_r
			if Vector2(sx + 1.15, sy - 3.85).length() < 0.85:
				continue
			var p2 := _scr(sx, sy)
			var pid: String = ["mk_boulder_d", "mk_boulder_a", "mk_boulder_c", "mk_boulder_b"][i % 4]
			var s_sc := r_rng.randf_range(0.11, 0.22) if is_in_trail else r_rng.randf_range(0.16, 0.36)
			var y_flat := r_rng.randf_range(0.60, 0.86)
			var y_sink := -0.13
			props.append([pid, false, Vector3(p2.x, _oasis_y(sx, sy) + y_sink, p2.y), Vector3(r_rng.randf_range(-3, 3), r_rng.randf_range(0, 360), r_rng.randf_range(-3, 3)), Vector3(s_sc, s_sc * y_flat, s_sc * r_rng.randf_range(0.84, 1.20)), rock_mat])
		# Extra lower-corridor sculptural boulder clusters & rocky outcrops breaking up the bottom third of the canyon!
		for lb: Array in [
			["mk_boulder_a", -1.25, 7.25, -0.14, 34, Vector3(0.54, 0.42, 0.52)],
			["mk_boulder_d", -0.85, 7.65, -0.10, -48, Vector3(0.32, 0.24, 0.32)],
			["mk_boulder_c", 1.18, 6.45, -0.14, 62, Vector3(0.52, 0.40, 0.50)],
			["mk_boulder_b", 0.88, 8.85, -0.12, -26, Vector3(0.44, 0.34, 0.44)],
			["mk_boulder_d", -1.05, 8.95, -0.10, 52, Vector3(0.36, 0.26, 0.36)],
		]:
			var lp2 := _scr(float(lb[1]), float(lb[2]))
			props.append([lb[0], false, Vector3(lp2.x, _oasis_y(float(lb[1]), float(lb[2])) + float(lb[3]), lp2.y), Vector3(0, float(lb[4]), 0), lb[5], rock_mat])

		# Bleached desert horned skull & scattered bones cleanly framing the collapsed beast ribcage (matte weathered bone_mat — ZERO specular glare!).
		var sk_2d := _scr(-0.88, 4.18)
		var bn_2d := _scr(-1.42, 3.35)
		props.append(["de_skull", false, Vector3(sk_2d.x, _oasis_y(-0.88, 4.18) + 0.02, sk_2d.y), Vector3(8, 56, -12), Vector3.ONE * 0.82, bone_mat])
		props.append(["cr_bones", false, Vector3(bn_2d.x, _oasis_y(-1.42, 3.35) + 0.01, bn_2d.y), Vector3(0, -34, 0), Vector3.ONE * 1.12, bone_mat])

		var p_added := _place_props(root, props, true)
		tris += int(p_added.tris)
		draws += int(p_added.draws)

		# 4. Sculpted Bonsai-Gnarled Weathered Desert Dead-Tree (22+ knotted boulder-hugging roots & 50+ crooked twigs!)
		#    + 3D Creeping Blood-Crimson Corruption Tendrils weaving across the tree mound & crystal alcoves!
		var tree_mat := _bog_wood_material(Color(0.48, 0.35, 0.24), 0.0, Vector3(0.18, 0.105, 0.072), true)
		var tree_mi := MeshInstance3D.new()
		tree_mi.name = "OasisGnarledDeadTree"
		tree_mi.mesh = _make_desert_dead_tree_world_mesh(-1.28, -2.38)
		tree_mi.material_override = tree_mat
		tree_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		root.add_child(tree_mi)
		tris += _mesh_tris(tree_mi.mesh)
		draws += 1

		var tend_mi := MeshInstance3D.new()
		tend_mi.name = "OasisCorruptionTendrils"
		tend_mi.mesh = _make_oasis_corruption_tendrils_mesh()
		tend_mi.material_override = _oasis_tendrils_material()
		tend_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		root.add_child(tend_mi)
		tris += _mesh_tris(tend_mi.mesh)
		draws += 1

		# 5. Collapsed Weathered Bleached Ancient Beast Ribcage (clean matte ivory bone, NO bark stripes!).
		var rib_2d := _scr(-1.36, 3.65)
		var rib_mi := MeshInstance3D.new()
		rib_mi.name = "OasisBleachedRibcage"
		rib_mi.mesh = _make_bleached_ribcage_mesh()
		rib_mi.position = Vector3(rib_2d.x, _oasis_y(-1.36, 3.65) - 0.06, rib_2d.y)
		rib_mi.rotation = Vector3(deg_to_rad(14.0), deg_to_rad(38.0), deg_to_rad(-24.0))
		rib_mi.material_override = bone_mat
		rib_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		root.add_child(rib_mi)
		tris += _mesh_tris(rib_mi.mesh)
		draws += 1

		# 6. Dense Gnarled Woody Desert Sage/Bramble Clumps tucked strictly into rock crevices (NEVER floating in sand!).
		var scrub_mat := _bog_wood_material(Color(0.30, 0.24, 0.15), 0.0, Vector3(0.11, 0.075, 0.048), true)
		var scrub_mesh := _make_desert_scrub_mesh()
		var scrub_specs: Array = []
		for sc_sp: Array in [
			[1.12, 3.55, 0.96, 24], [-1.18, 5.15, 0.90, -38], [1.38, -2.05, 0.86, 62],
			[-1.82, 0.85, 0.94, -22], [1.72, 6.25, 1.00, 44], [-1.15, -5.65, 0.86, -52],
			[-1.18, 1.25, 0.84, 74], [1.18, -0.55, 0.88, 18], [0.95, 7.45, 0.92, -14],
			[-0.95, 6.35, 0.86, 112], [1.45, 4.45, 0.82, -78], [-1.62, -4.15, 0.84, 34],
		]:
			var p2 := _scr(float(sc_sp[0]), float(sc_sp[1]))
			scrub_specs.append([scrub_mesh, scrub_mat, Vector3(p2.x, _oasis_y(float(sc_sp[0]), float(sc_sp[1])) - 0.04, p2.y), Vector3(0, float(sc_sp[3]), 0), Vector3.ONE * float(sc_sp[2])])
		var sc_added := _place_mesh_specs(root, scrub_specs, true)
		tris += int(sc_added.tris)
		draws += int(sc_added.draws)

		# 7. Five Dense Needle-Sharp Multi-Shard Blood-Ruby Crystal Beds (14 slender glassy shards + micro-splinters each!).
		#    Lower-left crystal bed sits cleanly beside the ribcage in the dark rock crevice (EXACT bottom-left ref!).
		var crystal_specs: Array = []
		_append_crystal_bed(crystal_specs, 1.58, -3.15, 14, 0.98, 0.08, seed_val + 1)
		_append_crystal_bed(crystal_specs, 1.68, 2.05, 14, 0.96, 0.34, seed_val + 2)
		_append_crystal_bed(crystal_specs, 1.28, -6.35, 11, 0.74, 0.56, seed_val + 3)
		_append_crystal_bed(crystal_specs, -1.25, -1.55, 13, 0.96, 0.72, seed_val + 4)
		_append_crystal_bed(crystal_specs, -2.02, 4.72, 13, 0.94, 0.88, seed_val + 5)
		var c_added := _place_crystals(root, crystal_specs, true)
		tris += int(c_added.tris)
		draws += int(c_added.draws)

		# Ultra-subtle dark-ruby atmospheric glow tucked strictly inside the 3 deepest shadowed crystal alcoves!
		for rhalo: Array in [
			[1.62, -3.15, 0.36, 1.05, Vector3(0.28, 0.015, 0.025)],
			[1.72, 2.05, 0.36, 1.05, Vector3(0.26, 0.015, 0.025)],
			[-1.25, -1.65, 0.34, 0.98, Vector3(0.24, 0.015, 0.025)],
		]:
			var rp2 := _scr(float(rhalo[0]), float(rhalo[1]))
			var rmi := MeshInstance3D.new()
			var rq := QuadMesh.new()
			rq.size = Vector2(float(rhalo[3]), float(rhalo[3]))
			rmi.mesh = rq
			rmi.position = Vector3(rp2.x, _oasis_y(float(rhalo[0]), float(rhalo[1])) + float(rhalo[2]), rp2.y)
			rmi.material_override = SwampKit.air(rhalo[4] as Vector3)
			rmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			root.add_child(rmi)
			tris += 2
			draws += 1

		# 8. Crisp Diagonal Golden Sunbeam Shafts pouring strictly from the upper-left canyon pass (ZERO fog wash over tree!).
		var sb_mat := _oasis_sunbeam_material()
		sb_mat.set_shader_parameter("intensity", 0.072)
		for sb: Array in [
			[_scr(-0.75, -5.2), 4.7, Vector3(2.4, 6.2, 1.0), Vector3(-16, 45, 24)],
			[_scr(0.15, -3.4), 4.6, Vector3(1.8, 5.4, 1.0), Vector3(-16, 45, 24)],
		]:
			var s2: Vector2 = sb[0]
			var mi := MeshInstance3D.new()
			mi.name = "DesertSunbeam"
			var q := QuadMesh.new()
			var sz: Vector3 = sb[2]
			q.size = Vector2(sz.x, sz.y)
			mi.mesh = q
			mi.position = Vector3(s2.x, float(sb[1]), s2.y)
			var r3: Vector3 = sb[3]
			mi.rotation = Vector3(deg_to_rad(r3.x), deg_to_rad(r3.y), deg_to_rad(r3.z))
			mi.material_override = sb_mat
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			root.add_child(mi)
			tris += 2
			draws += 1

		# Distant warm amber canyon brazier/torch glint tucked deep in the upper-left shadowed rock cleft (bottom-left & top-right ref!).
		var torch_2d := _scr(-2.05, -5.85)
		var torch_pos := Vector3(torch_2d.x, _oasis_y(-2.05, -5.85) + 0.52, torch_2d.y)
		var t_fl := Fx3D.make("flame", torch_pos, 0.22)
		root.add_child(t_fl)
		flames.append({"node": t_fl, "power": 1.05, "dice": 0.61})
		var th_mi := MeshInstance3D.new()
		var th_q := QuadMesh.new()
		th_q.size = Vector2(1.35, 1.35)
		th_mi.mesh = th_q
		th_mi.position = torch_pos + Vector3(0.0, 0.08, 0.0)
		th_mi.material_override = SwampKit.air(Vector3(0.75, 0.34, 0.06))
		th_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(th_mi)
		tris += 2
		draws += 2

		# Drifting warm sunlit dust motes catching the canyon sunbeam!
		var parts := _make_underground_particles(0.0, Color(1.0, 0.82, 0.52), Color(0.95, 0.24, 0.20), Vector3(11.5, 3.2, 11.5), 40, seed_val + 17)
		parts.name = "OasisSunlitDustMotes"
		parts.position = Vector3(13.0, 0.9, 13.0)
		root.add_child(parts)
		tris += 80
		draws += 1

	# 9. Tight localized pulsing blood-ruby & deep-violet LightGrid pools (keeps sunlit sand 100% warm golden ochre!).
	var lspecs: Array = [
		[cry_ur_2d, Color(1.0, 0.08, 0.08) * 2.3, 2.8, 0.96, "pulse", 1.75, 0.00],
		[cry_mr_2d, Color(1.0, 0.09, 0.09) * 2.2, 2.8, 0.96, "pulse", 1.55, 0.26],
		[cry_back_2d, Color(0.56, 0.14, 0.96) * 2.0, 3.0, 0.94, "pulse", 1.65, 0.48],
		[cry_ul_2d, Color(1.0, 0.08, 0.08) * 2.1, 2.7, 0.94, "pulse", 1.50, 0.74],
		[cry_ll_2d, Color(0.58, 0.14, 0.92) * 1.9, 2.7, 0.92, "pulse", 1.42, 0.36],
	]
	for ls: Array in lspecs:
		var lid := -1
		if grid != null:
			lid = grid.add(ls[0], ls[1], float(ls[2]), float(ls[3]), 0.88)
		lights.append({
			"id": lid, "base_color": ls[1], "mode": ls[4], "speed": float(ls[5]), "dice": float(ls[6]),
		})

	var entry := {
		"style": "corrupted_oasis", "node": root, "grid": grid, "lights": lights,
		"flames": flames, "swayers": [], "tris": tris, "draws": draws,
		"center": Vector3(13.0, 0.55, 13.0),
		"missing_models": missing_models_for("corrupted_oasis"),
	}
	_rooms.append(entry)
	return entry


# --- Sculpted 80x80 Terrain Builder & High-Detail Organic Procedural Forms -------------------------------------------

static func _build_sculpted_terrain(segs: int, half_sx: float, half_sy: float, eval_fn: Callable) -> MeshInstance3D:
	var n := segs + 1
	var pts := PackedVector3Array()
	var cols := PackedColorArray()
	var uvs := PackedVector2Array()
	var nrms := PackedVector3Array()
	pts.resize(n * n)
	cols.resize(n * n)
	uvs.resize(n * n)
	nrms.resize(n * n)

	for iy in n:
		var ty := float(iy) / float(segs)
		var sy := lerpf(-half_sy, half_sy, ty)
		for ix in n:
			var tx := float(ix) / float(segs)
			var sx := lerpf(-half_sx, half_sx, tx)
			var p2 := _scr(sx, sy)
			var res: Dictionary = eval_fn.call(sx, sy)
			var idx := iy * n + ix
			pts[idx] = Vector3(p2.x, float(res.h), p2.y)
			cols[idx] = res.col
			uvs[idx] = Vector2(tx, ty)

	for iy in n:
		var iym := maxi(iy - 1, 0)
		var iyp := mini(iy + 1, segs)
		for ix in n:
			var ixm := maxi(ix - 1, 0)
			var ixp := mini(ix + 1, segs)
			var t_sx := pts[iy * n + ixp] - pts[iy * n + ixm]
			var t_sy := pts[iyp * n + ix] - pts[iym * n + ix]
			var nm := t_sy.cross(t_sx).normalized()
			if nm.y < 0.0:
				nm = -nm
			nrms[iy * n + ix] = nm

	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for iy in segs:
		for ix in segs:
			var i00 := iy * n + ix
			var i10 := iy * n + (ix + 1)
			var i11 := (iy + 1) * n + (ix + 1)
			var i01 := (iy + 1) * n + ix
			for k: int in [i00, i10, i11, i00, i11, i01]:
				st.set_normal(nrms[k])
				st.set_color(cols[k])
				st.set_uv(uvs[k])
				st.add_vertex(pts[k])
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	return mi


static func _append_crystal_bed(out: Array, sx: float, sy: float, count: int, hue_mix: float, base_phase: float, seed_val: int) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_val * 131 + 17
	for i in count:
		var ang := TAU * float(i) / float(count) + rng.randf_range(-0.34, 0.34)
		var is_hero := i < 3
		var is_splinter := i >= count - 5
		var dist := rng.randf_range(0.0, 0.22) if is_hero else (rng.randf_range(0.45, 0.92) if is_splinter else rng.randf_range(0.20, 0.58))
		var ix := sx + cos(ang) * dist
		var iy := sy + sin(ang) * dist * 1.15
		var p2 := _scr(ix, iy)
		var pid := "mi_crystal_wall_a" if (i % 2 == 0) else "mi_crystal_wall_b"
		# Slender, razor-sharp tall ruby glass needles + crisp tiny peripheral crystal splinters (ZERO chunky blobs!)
		var xz_s := rng.randf_range(0.68, 0.92) if is_hero else (rng.randf_range(0.24, 0.44) if is_splinter else rng.randf_range(0.42, 0.66))
		var y_s := rng.randf_range(1.55, 2.25) if is_hero else (rng.randf_range(0.55, 1.05) if is_splinter else rng.randf_range(0.95, 1.55))
		var tilt_x := rng.randf_range(-28.0, 28.0) if not is_hero else rng.randf_range(-16.0, 16.0)
		var tilt_z := rng.randf_range(-28.0, 28.0) if not is_hero else rng.randf_range(-16.0, 16.0)
		var yaw := rng.randf_range(0.0, 360.0)
		out.append([pid, Vector3(p2.x, _oasis_y(ix, iy) - 0.05, p2.y), Vector3(tilt_x, yaw, tilt_z), Vector3(xz_s, y_s, xz_s), fposmod(base_phase + float(i) * 0.09, 1.0), hue_mix])


static func _append_curved_tube(st: SurfaceTool, pts: Array[Vector3], rads: Array[float], sides: int = 7, uv_tile: float = 1.6, gnarl_amp: float = 0.14) -> void:
	if pts.size() < 2:
		return
	var rings: Array = []
	var dists: Array[float] = [0.0]
	for i in range(1, pts.size()):
		dists.append(dists[i - 1] + pts[i].distance_to(pts[i - 1]))
	for i in pts.size():
		var tangent := (pts[mini(i + 1, pts.size() - 1)] - pts[maxi(i - 1, 0)]).normalized()
		if tangent.length_squared() < 1e-6:
			tangent = Vector3.UP
		var ref := Vector3.UP if absf(tangent.y) < 0.88 else Vector3.RIGHT
		var side := tangent.cross(ref).normalized()
		var up := side.cross(tangent).normalized()
		var ring: Array[Vector3] = []
		var r := rads[i]
		for k in sides:
			var a := TAU * float(k) / float(sides)
			var gnarl := 1.0 + gnarl_amp * sin(a * 3.0 + float(i) * 1.4)
			ring.append(pts[i] + (side * cos(a) + up * sin(a)) * r * gnarl)
		rings.append(ring)
	for i in range(pts.size() - 1):
		var r0: Array = rings[i]
		var r1: Array = rings[i + 1]
		var v0 := dists[i] * uv_tile
		var v1 := dists[i + 1] * uv_tile
		for k in sides:
			var j := (k + 1) % sides
			var u0 := float(k) / float(sides)
			var u1 := float(k + 1) / float(sides)
			var p00: Vector3 = r0[k]
			var p10: Vector3 = r0[j]
			var p11: Vector3 = r1[j]
			var p01: Vector3 = r1[k]
			var tri_pts: Array[Vector3] = [p00, p10, p11, p00, p11, p01]
			var tri_uvs: Array[Vector2] = [Vector2(u0, v0), Vector2(u1, v0), Vector2(u1, v1), Vector2(u0, v0), Vector2(u1, v1), Vector2(u0, v1)]
			for t in 6:
				st.set_uv(tri_uvs[t])
				st.add_vertex(tri_pts[t])


static func _make_swamp_roots_mesh() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	# Dense intertwined gnarled cavern root-walls (26 main trunks + 52 curling surface rootlets!) gripping EVERY bank!
	var rng := RandomNumberGenerator.new()
	rng.seed = 319
	for idx in 26:
		var side_s := -1.0 if (idx % 2 == 0) else 1.0
		var sy0 := lerpf(-7.0, 8.6, float(idx) / 25.0) + rng.randf_range(-0.35, 0.35)
		var cx := _swamp_path_cx(sy0)
		var start_sx := cx + side_s * rng.randf_range(2.85, 3.65)
		var end_sx := cx + side_s * rng.randf_range(1.15, 1.92)
		if side_s > 0.0 and sy0 > 1.2 and sy0 < 5.0:
			end_sx += 0.45
		var end_sy := sy0 + rng.randf_range(-0.95, 0.95)
		var y_top := rng.randf_range(0.75, 1.45)
		var r0 := rng.randf_range(0.095, 0.155)
		var pts: Array[Vector3] = []
		var rads: Array[float] = []
		var segs := 10
		var mid_sx := 0.0
		var mid_sy := 0.0
		var mid_pt := Vector3.ZERO
		for i in segs + 1:
			var t := float(i) / float(segs)
			var sx := lerpf(start_sx, end_sx, t) + sin(t * PI * 2.4 + float(idx) * 1.7) * 0.24 * sin(t * PI)
			var sy := lerpf(sy0, end_sy, t) + cos(t * PI * 1.8 + float(idx) * 1.3) * 0.26 * sin(t * PI)
			var p2 := _scr(sx, sy)
			var y_off := y_top * pow(1.0 - t, 1.95) + 0.04 * (1.0 - t) - 0.03 * t
			var wp := Vector3(p2.x, _swamp_y(sx, sy) + y_off, p2.y)
			pts.append(wp)
			rads.append(r0 * lerpf(1.0, 0.13, t))
			if i == 5:
				mid_sx = sx
				mid_sy = sy
				mid_pt = wp
		_append_curved_tube(st, pts, rads, 7, 1.3, 0.22)
		# Two forked curling rootlets per wall root gripping the mossy rock & mud edge!
		for f_i in 2:
			var fpts: Array[Vector3] = [mid_pt]
			var frads: Array[float] = [r0 * 0.44]
			var dir_x := -side_s
			var dir_y := 1.0 if f_i == 0 else -1.0
			for k in range(1, 5):
				var u := float(k) / 4.0
				var fx := mid_sx + dir_x * u * rng.randf_range(0.42, 0.72) + sin(u * PI) * 0.14
				var fy := mid_sy + dir_y * u * rng.randf_range(0.38, 0.72)
				var fp2 := _scr(fx, fy)
				fpts.append(Vector3(fp2.x, _swamp_y(fx, fy) + lerpf(0.12, -0.02, u), fp2.y))
				frads.append(r0 * lerpf(0.40, 0.07, u))
			_append_curved_tube(st, fpts, frads, 5, 1.5, 0.18)
	st.generate_normals()
	return st.commit()


## Builds 38 lush 3D hanging moss curtains & velvety wall-moss drapes cascading down both dark Swamp Cave walls!
static func _make_swamp_wall_moss_curtains_mesh() -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = 613
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in 42:
		var side_s := -1.0 if (i % 2 == 0) else 1.0
		var sy := lerpf(-7.8, 8.6, float(i) / 41.0) + rng.randf_range(-0.35, 0.35)
		var cx := _swamp_path_cx(sy)
		var sx := cx + side_s * rng.randf_range(2.38, 3.05)
		var p2 := _scr(sx, sy)
		var base_y := _swamp_y(sx, sy) + rng.randf_range(0.95, 2.45)
		var w := rng.randf_range(0.75, 1.45)
		var h := rng.randf_range(0.70, 1.45)
		var yaw := deg_to_rad((45.0 if side_s < 0.0 else -135.0) + rng.randf_range(-34.0, 34.0))
		var right := Vector3(cos(yaw), 0.0, sin(yaw)) * (w * 0.5)
		var out_v := Vector3(-sin(yaw), 0.0, cos(yaw)) * 0.16
		var top_c := Vector3(p2.x, base_y, p2.y)
		var mid_c := top_c + out_v * 0.65 - Vector3(0.0, h * 0.48, 0.0)
		var bot_c := top_c + out_v * 0.35 - Vector3(0.0, h, 0.0)
		var col := Color(rng.randf(), 0.0, 0.0, 1.0)
		var rows: Array = [[top_c - right, top_c + right, 0.0], [mid_c - right * 1.04, mid_c + right * 1.04, 0.5], [bot_c - right * 0.92, bot_c + right * 0.92, 1.0]]
		for r in 2:
			var a0: Vector3 = rows[r][0]
			var a1: Vector3 = rows[r][1]
			var v0: float = float(rows[r][2])
			var b0: Vector3 = rows[r + 1][0]
			var b1: Vector3 = rows[r + 1][1]
			var v1: float = float(rows[r + 1][2])
			var tri_v: Array[Vector3] = [a0, a1, b1, a0, b1, b0]
			var tri_uv: Array[Vector2] = [Vector2(0.0, v0), Vector2(1.0, v0), Vector2(1.0, v1), Vector2(0.0, v0), Vector2(1.0, v1), Vector2(0.0, v1)]
			for k in 6:
				st.set_color(col)
				st.set_uv(tri_uv[k])
				st.add_vertex(tri_v[k])
	st.generate_normals()
	return st.commit()


## Builds scattered gnarled fallen dead swamp twigs & mossy branches breaking up open trail edges!
static func _make_swamp_fallen_twigs_mesh() -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = 467
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var spots: Array = [
		[-0.78, -5.85, 0.72, 22], [0.88, -4.65, 0.84, -48], [-0.92, -3.15, 0.78, 64],
		[0.95, -1.95, 0.82, -32], [-0.88, 0.15, 0.74, 42], [0.85, 1.05, 0.68, -68],
		[-0.95, 2.35, 0.76, 18], [-0.72, 6.25, 0.82, -44], [0.76, 7.15, 0.78, 36],
		[-0.35, -6.55, 0.65, -24], [0.42, -3.85, 0.58, 78], [-0.45, -1.45, 0.62, -52],
	]
	for sp: Array in spots:
		var sx0: float = float(sp[0])
		var sy0: float = float(sp[1])
		var length: float = float(sp[2])
		var ang := deg_to_rad(float(sp[3]))
		var pts: Array[Vector3] = []
		var rads: Array[float] = []
		var mid_p := Vector3.ZERO
		for k in 7:
			var t := float(k) / 6.0
			var bend := sin(t * PI * 1.4 + float(sp[3])) * 0.16
			var sx := sx0 + cos(ang) * (t - 0.5) * length - sin(ang) * bend
			var sy := sy0 + sin(ang) * (t - 0.5) * length + cos(ang) * bend
			var p2 := _scr(sx, sy)
			var wp := Vector3(p2.x, _swamp_y(sx, sy) + 0.02 + sin(t * PI) * 0.03, p2.y)
			pts.append(wp)
			rads.append(lerpf(0.044, 0.012, t))
			if k == 3:
				mid_p = wp
		_append_curved_tube(st, pts, rads, 5, 1.8, 0.22)
		# Small crooked forked side-twig!
		var fa := ang + rng.randf_range(0.55, 1.05) * (1.0 if rng.randf() > 0.5 else -1.0)
		var f_sx := sx0 + cos(fa) * length * 0.42
		var f_sy := sy0 + sin(fa) * length * 0.42
		var fp2 := _scr(f_sx, f_sy)
		_append_curved_tube(st, [mid_p, Vector3(fp2.x, _swamp_y(f_sx, f_sy) + 0.03, fp2.y)], [0.024, 0.008], 4, 2.0, 0.16)
	st.generate_normals()
	return st.commit()


static func _make_fallen_mossy_log_mesh() -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = 521
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	# Deeply-fluted organically curved fallen tree trunk (12-sided, bent naturally with gnarled bark ridges!).
	var pts: Array[Vector3] = [
		Vector3(-1.55, 0.30, -0.14), Vector3(-1.02, 0.38, 0.04), Vector3(-0.45, 0.34, 0.14),
		Vector3(0.15, 0.28, 0.06), Vector3(0.76, 0.22, -0.10), Vector3(1.32, 0.12, -0.18),
	]
	_append_curved_tube(st, pts, [0.40, 0.34, 0.29, 0.24, 0.19, 0.11], 12, 1.5, 0.28)
	# 7 gnarled splintered uprooted buttress roots fanning off the stump base!
	for i in 7:
		var a := lerpf(-1.55, 1.55, float(i) / 6.0)
		var r_len := rng.randf_range(0.65, 1.18)
		var p0 := Vector3(-1.32, 0.28 + sin(a) * 0.12, -0.10 + cos(a) * 0.14)
		var p1 := p0 + Vector3(-r_len * 0.55, rng.randf_range(0.06, 0.38), sin(a) * r_len * 0.55)
		var p2 := p1 + Vector3(-r_len * 0.48, rng.randf_range(-0.34, 0.12), sin(a) * r_len * 0.45)
		_append_curved_tube(st, [p0, p1, p2], [0.13, 0.075, 0.022], 6, 1.8, 0.22)
	# 4 crooked broken deadwood limbs & splintered forks arching off the mossy trunk!
	_append_curved_tube(st, [Vector3(0.18, 0.28, 0.06), Vector3(0.58, 0.52, 0.42), Vector3(0.92, 0.64, 0.68)], [0.10, 0.058, 0.016], 6, 1.8, 0.20)
	_append_curved_tube(st, [Vector3(-0.38, 0.34, 0.14), Vector3(-0.18, 0.62, -0.44), Vector3(0.14, 0.72, -0.78)], [0.11, 0.062, 0.016], 6, 1.8, 0.20)
	_append_curved_tube(st, [Vector3(0.72, 0.22, -0.10), Vector3(1.12, 0.36, 0.28), Vector3(1.42, 0.26, 0.46)], [0.08, 0.045, 0.014], 5, 1.8, 0.18)
	_append_curved_tube(st, [Vector3(1.18, 0.14, -0.16), Vector3(1.62, 0.20, -0.34)], [0.075, 0.020], 5, 1.8, 0.16)
	st.generate_normals()
	return st.commit()


static func _make_bog_boardwalk_mesh() -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = 647
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	# Heavy sagging mossy stringer logs + 8 uneven weathered corner/mid pilings driven deep into the bog!
	_append_curved_tube(st, [Vector3(-0.56, 0.01, -1.78), Vector3(-0.52, 0.04, 0.0), Vector3(-0.56, 0.00, 1.78)], [0.085, 0.085, 0.082], 7, 1.6, 0.16)
	_append_curved_tube(st, [Vector3(0.56, 0.01, -1.78), Vector3(0.52, 0.04, 0.0), Vector3(0.56, 0.00, 1.78)], [0.085, 0.085, 0.082], 7, 1.6, 0.16)
	for pz: float in [-1.45, -0.48, 0.48, 1.45]:
		for px: float in [-0.66, 0.66]:
			var h_top := rng.randf_range(0.18, 0.34) if absf(pz) > 1.0 else 0.16
			_append_curved_tube(st, [Vector3(px, -0.48, pz), Vector3(px * 1.04 + rng.randf_range(-0.03, 0.03), h_top, pz)], [0.075, 0.062], 6, 1.6, 0.18)
	# 15 crooked rough-hewn weathered bridge planks with irregular lengths, tilt, yaw & splintered ends (top-right ref!).
	for i in 15:
		var z := lerpf(-1.62, 1.62, float(i) / 14.0)
		var jx := rng.randf_range(-0.08, 0.08)
		var ty := rng.randf_range(-0.022, 0.022)
		var yaw_p := rng.randf_range(-0.065, 0.065)
		var hw := rng.randf_range(0.76, 0.94)
		var hh := rng.randf_range(0.040, 0.056)
		var hz := rng.randf_range(0.082, 0.102)
		var y_top := 0.125 + ty - 0.025 * pow(z / 1.62, 2.0)
		var cp := cos(yaw_p)
		var sp := sin(yaw_p)
		var raw_p: Array[Vector3] = [
			Vector3(-hw, -hh, -hz), Vector3(hw, -hh - ty * 0.9, -hz),
			Vector3(hw, -hh - ty * 0.9, hz), Vector3(-hw, -hh, hz),
			Vector3(-hw, 0.0, -hz), Vector3(hw, -ty * 0.9, -hz),
			Vector3(hw, -ty * 0.9, hz), Vector3(-hw, 0.0, hz),
		]
		var p: Array[Vector3] = []
		for v: Vector3 in raw_p:
			p.append(Vector3(v.x * cp - v.z * sp + jx, v.y + y_top, v.x * sp + v.z * cp + z))
		var faces: Array = [[4, 5, 6, 7], [3, 2, 6, 7], [0, 4, 7, 3], [1, 2, 6, 5], [0, 1, 5, 4]]
		var uv_off := float(i) * 0.23
		for f: Array in faces:
			var f_uvs: Array[Vector2] = [Vector2(uv_off, 0.0), Vector2(uv_off, 1.6), Vector2(uv_off + 0.22, 1.6), Vector2(uv_off + 0.22, 0.0)]
			for k: int in [0, 1, 2, 0, 2, 3]:
				st.set_uv(f_uvs[k])
				st.add_vertex(p[f[k]])
	st.generate_normals()
	return st.commit()


static func _place_blair_witch_rack(root: Node3D, origin: Vector3, yaw: float, wood_mat: Material) -> Dictionary:
	var cloth_mat := _bog_wood_material(Color(0.38, 0.045, 0.045), 0.0, Vector3(0.12, 0.032, 0.030), false)
	var twine_mat := _bog_wood_material(Color(0.58, 0.48, 0.34), 0.0, Vector3(0.20, 0.18, 0.14), false)
	var holder := Node3D.new()
	holder.name = "BlairWitchTimberRack"
	holder.position = origin
	holder.rotation = Vector3(0.0, yaw, 0.0)
	root.add_child(holder)

	# Heavily crooked, weathered gnarled branch poles (exact top-right & bottom-left ref panels — ZERO straight swing-set!)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	_append_curved_tube(st, [
		Vector3(-1.12, -0.18, 0.02), Vector3(-1.02, 0.42, 0.08), Vector3(-0.96, 1.05, 0.02),
		Vector3(-0.88, 1.54, 0.08), Vector3(-0.94, 1.82, 0.12),
	], [0.082, 0.068, 0.058, 0.048, 0.030], 7, 1.6, 0.28)
	_append_curved_tube(st, [
		Vector3(1.06, -0.18, -0.02), Vector3(1.14, 0.46, -0.08), Vector3(1.04, 1.08, -0.02),
		Vector3(1.12, 1.60, -0.06), Vector3(1.18, 1.92, -0.09),
	], [0.078, 0.064, 0.054, 0.045, 0.028], 7, 1.6, 0.28)
	# Crooked sagging weathered driftwood crossbar + gnarly forked end-stubs!
	_append_curved_tube(st, [
		Vector3(-1.38, 1.38, 0.10), Vector3(-0.88, 1.50, 0.08), Vector3(-0.18, 1.46, 0.02),
		Vector3(0.54, 1.56, -0.02), Vector3(1.12, 1.58, -0.06), Vector3(1.44, 1.66, -0.10),
	], [0.036, 0.054, 0.050, 0.052, 0.048, 0.026], 7, 1.6, 0.26)
	# Crooked forked diagonal branch-props lashed onto the upright posts
	_append_curved_tube(st, [Vector3(-1.00, 0.72, 0.05), Vector3(-0.68, 1.14, 0.09), Vector3(-0.42, 1.48, 0.06)], [0.034, 0.028, 0.022], 6, 1.6, 0.24)
	_append_curved_tube(st, [Vector3(1.06, 0.78, -0.04), Vector3(0.80, 1.18, -0.07), Vector3(0.56, 1.55, -0.03)], [0.032, 0.026, 0.022], 6, 1.6, 0.24)
	# Dead crooked side-sprout snag on the right upright post
	_append_curved_tube(st, [Vector3(1.06, 1.16, -0.02), Vector3(1.34, 1.34, 0.10), Vector3(1.48, 1.46, 0.14)], [0.026, 0.016, 0.008], 5, 1.8, 0.20)
	st.generate_normals()
	var frame_mi := MeshInstance3D.new()
	frame_mi.mesh = st.commit()
	frame_mi.material_override = wood_mat
	frame_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	holder.add_child(frame_mi)

	# Coiled weathered hemp-twine lashings wrapped tightly at both crossbar junctions + hanging cords!
	var tst := SurfaceTool.new()
	tst.begin(Mesh.PRIMITIVE_TRIANGLES)
	for j_pos: Vector3 in [Vector3(-0.88, 1.50, 0.08), Vector3(1.12, 1.58, -0.06)]:
		for turn in 4:
			var r_ring: Array[Vector3] = []
			var r_rads: Array[float] = []
			var tilt := float(turn - 1.5) * 0.28
			for k in 9:
				var a := TAU * float(k) / 8.0
				r_ring.append(j_pos + Vector3(cos(a) * 0.075, sin(a) * 0.075 + tilt * cos(a) * 0.05, sin(a + tilt) * 0.075))
				r_rads.append(0.013)
			_append_curved_tube(tst, r_ring, r_rads, 4, 2.2, 0.08)
	tst.generate_normals()
	var twine_mi := MeshInstance3D.new()
	twine_mi.mesh = tst.commit()
	twine_mi.material_override = twine_mat
	twine_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	holder.add_child(twine_mi)

	# Multi-layered shredded, notched tattered dark-burgundy witch-cloth drapes hung unevenly over the crossbar!
	var cst := SurfaceTool.new()
	cst.begin(Mesh.PRIMITIVE_TRIANGLES)
	for strip: Array in [
		[-0.36, 0.78, 0.075, 0.06], [-0.24, 0.56, 0.048, 0.09], [-0.46, 0.44, 0.036, 0.04],
		[0.34, 0.68, 0.068, -0.02], [0.46, 0.46, 0.044, -0.04], [0.24, 0.36, 0.034, 0.01],
	]:
		var cx: float = float(strip[0])
		var drop: float = float(strip[1])
		var w: float = float(strip[2])
		var cz: float = float(strip[3])
		var top_y := lerpf(1.44, 1.60, (cx + 1.30) / 2.65)
		var m1_y := top_y - drop * 0.38
		var m2_y := top_y - drop * 0.72
		var bot_y := top_y - drop
		var t0 := Vector3(cx - w, top_y + 0.04, cz - 0.02)
		var t1 := Vector3(cx + w, top_y + 0.04, cz - 0.02)
		var a0 := Vector3(cx - w * 0.88, m1_y, cz + 0.05)
		var a1 := Vector3(cx + w * 0.84, m1_y, cz + 0.04)
		var b0 := Vector3(cx - w * 0.64, m2_y, cz + 0.08)
		var b1 := Vector3(cx + w * 0.42, m2_y, cz + 0.07)
		var tip := Vector3(cx - w * 0.22, bot_y, cz + 0.11)
		for v: Vector3 in [
			t0, t1, a1, t0, a1, a0, a0, a1, b1, a0, b1, b0, b0, b1, tip,
			t0, a1, t1, t0, a0, a1, a0, b1, a1, a0, b0, b1, b0, tip, b1,
		]:
			cst.set_uv(Vector2(0.5, 0.5))
			cst.add_vertex(v)
	cst.generate_normals()
	var cloth_mi := MeshInstance3D.new()
	cloth_mi.mesh = cst.commit()
	cloth_mi.material_override = cloth_mat
	cloth_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	holder.add_child(cloth_mi)

	# 5 varied swaying Blair Witch stick-effigies, bone-bundle chimes & twig wheels hanging at staggered heights!
	var charms: Array = [
		[_make_twig_effigy_mesh(), -0.74, 0.56, 0.14],
		[_make_twig_star_mesh(), -0.10, 0.54, 0.24],
		[_make_twig_effigy_mesh(), 0.14, 0.46, 0.36],
		[_make_twig_wheel_mesh(), 0.62, 0.58, 0.16],
		[_make_twig_effigy_mesh(), 0.88, 0.44, 0.28],
	]
	var swayers: Array[Dictionary] = []
	var tris := _mesh_tris(frame_mi.mesh) + _mesh_tris(twine_mi.mesh) + _mesh_tris(cloth_mi.mesh)
	var draws := 3
	for idx in charms.size():
		var ch: Array = charms[idx]
		var hx: float = float(ch[1])
		var top_y := lerpf(1.44, 1.60, (hx + 1.30) / 2.65)
		var sc: float = float(ch[2])
		var drop_extra: float = float(ch[3])
		var cm: Mesh = ch[0]
		var mi := MeshInstance3D.new()
		mi.name = "RackCharm_%d" % idx
		mi.mesh = cm
		mi.position = Vector3(hx, top_y - 0.50 * sc - drop_extra, 0.02)
		mi.rotation = Vector3(0.0, float(idx - 2) * 0.42, 0.0)
		mi.scale = Vector3.ONE * sc
		mi.material_override = twine_mat if idx % 2 == 1 else wood_mat
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		holder.add_child(mi)
		tris += _mesh_tris(cm)
		draws += 1
		swayers.append({"node": mi, "base_ry": mi.rotation.y, "base_rz": 0.0, "phase": float(idx) * 1.9})
	return {"tris": tris, "draws": draws, "swayers": swayers}


static func _make_twig_star_mesh() -> ArrayMesh:
	if _mesh_cache.has("twig_star"):
		return _mesh_cache["twig_star"]
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var pts: Array[Vector3] = []
	for i in 5:
		var a := deg_to_rad(90.0 + float(i) * 72.0)
		pts.append(Vector3(cos(a) * 0.44, sin(a) * 0.44, 0.0))
	for i in 5:
		_append_curved_tube(st, [pts[i], pts[(i + 2) % 5]], [0.018, 0.018], 4, 2.0)
	_append_curved_tube(st, [Vector3(0.0, 0.42, 0.0), Vector3(0.0, 1.10, 0.0)], [0.008, 0.008], 4, 2.0)
	st.generate_normals()
	var m := st.commit()
	_mesh_cache["twig_star"] = m
	return m


static func _make_twig_wheel_mesh() -> ArrayMesh:
	if _mesh_cache.has("twig_wheel"):
		return _mesh_cache["twig_wheel"]
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var ring: Array[Vector3] = []
	for i in 13:
		var a := TAU * float(i) / 12.0
		ring.append(Vector3(cos(a) * 0.34, sin(a) * 0.34, 0.0))
	var rads: Array[float] = []
	for _i in 13:
		rads.append(0.019)
	_append_curved_tube(st, ring, rads, 4, 2.0)
	for k in 4:
		var a := float(k) * PI * 0.25
		_append_curved_tube(st, [Vector3(-cos(a) * 0.46, -sin(a) * 0.46, 0.0), Vector3(cos(a) * 0.46, sin(a) * 0.46, 0.0)], [0.016, 0.016], 4, 2.0)
	_append_curved_tube(st, [Vector3(0.0, 0.44, 0.0), Vector3(0.0, 1.12, 0.0)], [0.008, 0.008], 4, 2.0)
	st.generate_normals()
	var m := st.commit()
	_mesh_cache["twig_wheel"] = m
	return m


static func _make_twig_effigy_mesh() -> ArrayMesh:
	if _mesh_cache.has("twig_effigy"):
		return _mesh_cache["twig_effigy"]
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for seg: Array in [
		[Vector3(0.0, -0.45, 0.0), Vector3(0.0, 0.42, 0.0), 0.019],
		[Vector3(-0.36, 0.16, 0.0), Vector3(0.36, 0.20, 0.0), 0.017],
		[Vector3(-0.24, 0.26, 0.0), Vector3(0.24, -0.34, 0.02), 0.015],
		[Vector3(0.24, 0.26, -0.02), Vector3(-0.22, -0.34, 0.02), 0.015],
		[Vector3(0.0, 0.40, 0.0), Vector3(0.0, 1.15, 0.0), 0.008],
	]:
		_append_curved_tube(st, [seg[0] as Vector3, seg[1] as Vector3], [float(seg[2]), float(seg[2])], 4, 2.0)
	st.generate_normals()
	var m := st.commit()
	_mesh_cache["twig_effigy"] = m
	return m


## Re-sculpted AAA Bonsai-Gnarled Ancient Desert Dead-Tree (R5/v11):
## Leaning heavily twisted fluted trunk, 20+ densely intertwined boulder-gripping gnarled roots & root-knees,
## and 50+ multi-forked crooked thorny dead desert branches/twigs (1:1 homage to top-left & bottom-right ref panels!).
static func _make_desert_dead_tree_world_mesh(base_sx: float, base_sy: float) -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = 419
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var o2 := _scr(base_sx, base_sy)
	var oy := _oasis_y(base_sx, base_sy)
	var origin := Vector3(o2.x, oy - 0.04, o2.y)

	# Heavy leaning, S-twisted sculptural main trunk + 2 fused secondary trunk-buttresses wrapping around it!
	var trunk_pts: Array[Vector3] = []
	var trunk_rads: Array[float] = []
	for i in 14:
		var t := float(i) / 13.0
		var swirl_x := sin(t * PI * 1.65) * 0.34 + pow(t, 1.2) * 0.42
		var swirl_z := cos(t * PI * 1.35) * 0.22 - 0.18 - t * 0.15
		trunk_pts.append(origin + Vector3(swirl_x, lerpf(-0.10, 1.85, t), swirl_z))
		trunk_rads.append(lerpf(0.38, 0.075, pow(t, 0.68)))
	_append_curved_tube(st, trunk_pts, trunk_rads, 12, 1.6, 0.26)

	# Twin braided bark ribs spiraling up the lower trunk for true ancient twisted juniper/desert-oak feel!
	for rib_i in 2:
		var rpts: Array[Vector3] = []
		var rrads: Array[float] = []
		var ph := float(rib_i) * PI
		for i in 10:
			var t := float(i) / 9.0
			var base_p: Vector3 = trunk_pts[mini(i, 12)]
			var a := t * PI * 2.1 + ph
			var off_r := lerpf(0.24, 0.07, t)
			rpts.append(base_p + Vector3(cos(a) * off_r, 0.0, sin(a) * off_r))
			rrads.append(lerpf(0.14, 0.035, t))
		_append_curved_tube(st, rpts, rrads, 7, 1.8, 0.22)

	# 16 dense, heavily knotted, overlapping boulder-hugging gnarled roots + 12 forked writhing sub-roots!
	for i in 16:
		var a := TAU * float(i) / 16.0 + rng.randf_range(-0.22, 0.22)
		var len_r := rng.randf_range(0.68, 2.05) if (i % 3 != 0) else rng.randf_range(1.35, 2.25)
		var r0 := rng.randf_range(0.085, 0.165)
		var rpts: Array[Vector3] = []
		var rrads: Array[float] = []
		var curl := rng.randf_range(0.42, 0.95) * (1.0 if i % 2 == 0 else -1.0)
		var knee_h := rng.randf_range(0.08, 0.24)
		var fork_pt := Vector3.ZERO
		var fork_sx := base_sx
		var fork_sy := base_sy
		var fork_ang := a
		for k in 12:
			var t := float(k) / 11.0
			var cur_a := a + curl * pow(t, 1.25) + sin(t * PI * 2.8 + float(i)) * 0.26
			var dist := 0.14 + t * len_r
			var sx := base_sx + cos(cur_a) * dist
			var sy := base_sy + sin(cur_a) * dist
			var p2 := _scr(sx, sy)
			var gy := _oasis_y(sx, sy)
			# Knobby root-knee arches up organically over rocks before diving back into the crimson sand!
			var lift := lerpf(0.38, -0.04, pow(t, 0.48)) + sin(t * PI * 2.2) * knee_h * (1.0 - t * 0.65)
			var wp := Vector3(p2.x, gy + lift, p2.y)
			rpts.append(wp)
			rrads.append(r0 * lerpf(1.0, 0.10, pow(t, 0.78)))
			if k == 5:
				fork_pt = wp
				fork_sx = sx
				fork_sy = sy
				fork_ang = cur_a + (0.68 if i % 2 == 0 else -0.68)
		_append_curved_tube(st, rpts, rrads, 6, 1.6, 0.24)

		if i < 12:
			var fpts: Array[Vector3] = [fork_pt]
			var frads: Array[float] = [r0 * 0.44]
			for k in range(1, 7):
				var t := float(k) / 6.0
				var ca := fork_ang + sin(t * PI * 1.4) * 0.55
				var sx := fork_sx + cos(ca) * t * 0.85
				var sy := fork_sy + sin(ca) * t * 0.85
				var p2 := _scr(sx, sy)
				fpts.append(Vector3(p2.x, _oasis_y(sx, sy) + lerpf(0.10, -0.04, t) + sin(t * PI) * 0.05, p2.y))
				frads.append(r0 * lerpf(0.40, 0.06, t))
			_append_curved_tube(st, fpts, frads, 5, 1.8, 0.20)

	# 8 heavily crooked wind-tortured bonsai primary boughs + 48 jagged secondary & tertiary thorny dead twigs!
	var limb_specs: Array = [
		[5, Vector3(1.18, 0.34, 0.48), 1.72, 0.135],
		[6, Vector3(-1.10, 0.42, 0.44), 1.62, 0.125],
		[7, Vector3(-0.52, 0.52, -1.05), 1.58, 0.115],
		[8, Vector3(0.98, 0.50, -0.78), 1.54, 0.108],
		[9, Vector3(0.48, 0.68, 0.92), 1.42, 0.098],
		[10, Vector3(-0.88, 0.68, -0.35), 1.34, 0.090],
		[11, Vector3(0.75, 0.82, 0.25), 1.24, 0.080],
		[13, Vector3(0.18, 0.95, -0.22), 1.12, 0.072],
	]
	for li in limb_specs.size():
		var lb: Array = limb_specs[li]
		var start_p: Vector3 = trunk_pts[int(lb[0])]
		var dir: Vector3 = (lb[1] as Vector3).normalized()
		var length: float = float(lb[2])
		var r0: float = float(lb[3])
		var lpts: Array[Vector3] = []
		var lrads: Array[float] = []
		var cur := start_p
		var d := dir
		for s in 10:
			var t := float(s) / 9.0
			lpts.append(cur)
			lrads.append(r0 * lerpf(1.0, 0.10, pow(t, 0.78)))
			if s == 3 or s == 5 or s == 7:
				for sub_k in 2:
					var td := (d + Vector3(rng.randf_range(-0.95, 0.95), rng.randf_range(0.08, 0.78), rng.randf_range(-0.95, 0.95))).normalized()
					var tpts: Array[Vector3] = [cur]
					var r_sub := r0 * lerpf(0.60, 0.24, t)
					var trads: Array[float] = [r_sub]
					var tp := cur
					for ts in range(1, 6):
						td = (td + Vector3(rng.randf_range(-0.55, 0.55), rng.randf_range(0.05, 0.42), rng.randf_range(-0.55, 0.55))).normalized()
						tp += td * (length * 0.14 * (0.95 if sub_k == 0 else 0.68))
						tpts.append(tp)
						trads.append(r_sub * lerpf(1.0, 0.09, float(ts) / 5.0))
						# Tertiary fine thorny crooked dead twiglet!
						if ts == 3 and sub_k == 0:
							var td2 := (td + Vector3(rng.randf_range(-0.9, 0.9), rng.randf_range(0.2, 0.8), rng.randf_range(-0.9, 0.9))).normalized()
							var tp2 := tp + td2 * 0.24
							var tp3 := tp2 + (td2 + Vector3(rng.randf_range(-0.6, 0.6), 0.35, rng.randf_range(-0.6, 0.6))).normalized() * 0.20
							_append_curved_tube(st, [tp, tp2, tp3], [r_sub * 0.38, r_sub * 0.20, 0.006], 4, 2.4, 0.12)
					_append_curved_tube(st, tpts, trads, 4, 2.2, 0.16)
			d = (d + Vector3(rng.randf_range(-0.46, 0.46), rng.randf_range(-0.04, 0.34), rng.randf_range(-0.46, 0.46))).normalized()
			cur += d * (length / 9.0)
		_append_curved_tube(st, lpts, lrads, 6, 1.8, 0.20)

	st.generate_normals()
	return st.commit()


## Builds 3D glossy dried-blood crimson corruption tendrils & thorny veins physically crawling across boulders & sand!
static func _make_oasis_corruption_tendrils_mesh() -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = 733
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var hubs: Array = [
		[Vector2(-1.25, -2.15), 14, 1.85],  # Around gnarled dead desert tree & boulder mound
		[Vector2(1.58, -3.15), 10, 1.45],   # Upper-right crystal bed
		[Vector2(1.68, 2.05), 10, 1.50],    # Mid-right crystal alcove
		[Vector2(-1.62, 4.35), 8, 1.30],    # Lower-left bone & crystal hollow
		[Vector2(1.28, -6.35), 7, 1.15],    # Upper-right back cleft
	]
	for hb: Array in hubs:
		var c: Vector2 = hb[0]
		var cnt: int = int(hb[1])
		var max_l: float = float(hb[2])
		for i in cnt:
			var a := TAU * float(i) / float(cnt) + rng.randf_range(-0.35, 0.35)
			var len_v := rng.randf_range(0.45, max_l * 0.85)
			var r0 := rng.randf_range(0.018, 0.036)
			var curl := rng.randf_range(-0.85, 0.85)
			var pts: Array[Vector3] = []
			var rads: Array[float] = []
			for k in 9:
				var t := float(k) / 8.0
				var ca := a + curl * t + sin(t * PI * 3.0 + float(i)) * 0.28
				var sx := c.x + cos(ca) * (0.10 + t * len_v)
				var sy := c.y + sin(ca) * (0.10 + t * len_v)
				var p2 := _scr(sx, sy)
				# Hug flush against the sand & boulders (ZERO arching spider legs!).
				var lift := lerpf(0.018, -0.015, t) + sin(t * PI * 2.0) * 0.008 * (1.0 - t)
				pts.append(Vector3(p2.x, _oasis_y(sx, sy) + lift, p2.y))
				rads.append(r0 * lerpf(1.0, 0.12, pow(t, 0.72)))
			_append_curved_tube(st, pts, rads, 5, 2.0, 0.18)
	st.generate_normals()
	return st.commit()


## Builds a realistic collapsed ancient beast ribcage half-buried in desert canyon sand (bottom-left ref panel!).
## Appends a broad flattened-blade bone rib (anisotropic 2.3x wide oval cross-section — NOT round spaghetti tubes!).
static func _append_flat_rib_blade(st: SurfaceTool, pts: Array[Vector3], widths: Array[float], thicks: Array[float], sides: int = 8) -> void:
	if pts.size() < 2:
		return
	var rings: Array = []
	for i in pts.size():
		var tangent := (pts[mini(i + 1, pts.size() - 1)] - pts[maxi(i - 1, 0)]).normalized()
		if tangent.length_squared() < 1e-6:
			tangent = Vector3.UP
		# Broad bone blade width lies along local X (spine direction); thickness lies radially!
		var side := Vector3.RIGHT.cross(tangent).normalized()
		if side.length_squared() < 1e-4:
			side = Vector3.FORWARD.cross(tangent).normalized()
		var broad := tangent.cross(side).normalized()
		var ring: Array[Vector3] = []
		for k in sides:
			var a := TAU * float(k) / float(sides)
			ring.append(pts[i] + broad * cos(a) * widths[i] + side * sin(a) * thicks[i])
		rings.append(ring)
	for i in range(pts.size() - 1):
		var r0: Array = rings[i]
		var r1: Array = rings[i + 1]
		for k in sides:
			var j := (k + 1) % sides
			for v: Vector3 in [r0[k], r0[j], r1[j], r0[k], r1[j], r1[k]]:
				st.set_uv(Vector2(0.5, 0.5))
				st.add_vertex(v)


## Builds a massive weathered ancient desert beast skeleton (broad flat tapered rib blades + articulated knobby spine!).
## Matches bottom-left panel of Corrupted Oasis reference art!
static func _make_bleached_ribcage_mesh() -> ArrayMesh:
	if _mesh_cache.has("oasis_ribcage_v13"):
		return _mesh_cache["oasis_ribcage_v13"]
	var rng := RandomNumberGenerator.new()
	rng.seed = 907
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)

	# Heavy curved vertebral spine with articulated knobby dorsal processes!
	var spine: Array[Vector3] = []
	var srads: Array[float] = []
	for i in 12:
		var t := float(i) / 11.0
		var sp := Vector3(lerpf(-1.05, 0.98, t), 0.06 + 0.11 * sin(t * PI), sin(t * PI * 1.12) * 0.30)
		spine.append(sp)
		srads.append(lerpf(0.088, 0.046, t) * (1.22 if i % 2 == 0 else 0.86))
		# Knobby dorsal vertebra crest!
		if i > 0 and i < 11:
			_append_curved_tube(st, [sp, sp + Vector3(-0.04, 0.14 * lerpf(1.0, 0.55, t), -0.02)], [0.048, 0.022], 5, 1.5, 0.10)
	_append_curved_tube(st, spine, srads, 8, 1.6, 0.10)

	# 7 massive broad flat-oval arched ribs (sweeping thick bone blades with organic breakage & varied height!).
	for i in 7:
		var t := float(i) / 6.0
		var x := lerpf(-0.86, 0.72, t) + rng.randf_range(-0.04, 0.04)
		var span := lerpf(0.96, 0.48, absf(t - 0.34))
		var arch_h := lerpf(0.82, 0.38, absf(t - 0.34))
		var base_w := lerpf(0.072, 0.042, absf(t - 0.34))
		for sgn: float in [-1.0, 1.0]:
			var broken := (i == 2 and sgn > 0.0) or (i == 5 and sgn < 0.0)
			var max_ang := PI * (0.50 if broken else rng.randf_range(0.84, 0.98))
			var twist := rng.randf_range(-0.14, 0.14)
			var rpts: Array[Vector3] = []
			var rws: Array[float] = []
			var rts: Array[float] = []
			for k in 10:
				var u := float(k) / 9.0
				var ang := lerpf(0.04, max_ang, u)
				var ry := sin(ang) * arch_h * (0.86 if sgn < 0.0 else 1.06) + 0.06 * (1.0 - u)
				var rz := (0.06 + sgn * (1.0 - cos(ang)) * 0.62 * span)
				var rx := x + u * (0.20 + twist) + sin(u * PI) * 0.07
				rpts.append(Vector3(rx, ry, rz))
				rws.append(base_w * lerpf(1.0, 0.32, pow(u, 0.85)))
				rts.append(base_w * 0.42 * lerpf(1.0, 0.30, pow(u, 0.85)))
			_append_flat_rib_blade(st, rpts, rws, rts, 8)

	# 2 massive fallen detached broad ribs lying half-buried in sand beside the skeleton!
	_append_flat_rib_blade(st, [Vector3(0.45, 0.02, 0.84), Vector3(0.78, 0.14, 1.06), Vector3(1.12, 0.02, 0.90)], [0.055, 0.045, 0.022], [0.024, 0.018, 0.010], 7)
	_append_flat_rib_blade(st, [Vector3(-0.68, 0.02, 0.78), Vector3(-0.34, 0.11, 1.02), Vector3(-0.04, 0.02, 0.92)], [0.050, 0.040, 0.020], [0.022, 0.016, 0.009], 7)
	st.generate_normals()
	var m := st.commit()
	_mesh_cache["oasis_ribcage_v13"] = m
	return m


## Builds dense, organic dry desert canyon grass-tussock & gnarled woody thorn-scrub clumps (ZERO diamond arrowheads!).
static func _make_desert_scrub_mesh() -> ArrayMesh:
	if _mesh_cache.has("oasis_desert_scrub_v16"):
		return _mesh_cache["oasis_desert_scrub_v16"]
	var rng := RandomNumberGenerator.new()
	rng.seed = 839
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	# 10 low crooked gnarled woody sage stems + 32 slender arching dried desert grass blades (matches ALL 5 ref panels!)
	for i in 10:
		var a := TAU * float(i) / 10.0 + rng.randf_range(-0.35, 0.35)
		var spread := rng.randf_range(0.14, 0.32)
		var h := rng.randf_range(0.16, 0.32)
		var p0 := Vector3(cos(a) * 0.04, -0.05, sin(a) * 0.04)
		var p1 := p0 + Vector3(cos(a) * spread * 0.48, h * 0.54, sin(a) * spread * 0.48)
		var p2 := p1 + Vector3(cos(a + rng.randf_range(-0.7, 0.7)) * spread * 0.52, h * 0.44, sin(a + rng.randf_range(-0.7, 0.7)) * spread * 0.52)
		_append_curved_tube(st, [p0, p1, p2], [0.026, 0.015, 0.005], 4, 1.6, 0.18)
		var fa := a + rng.randf_range(-0.95, 0.95)
		var f_end := p1 + Vector3(cos(fa) * 0.14, rng.randf_range(0.06, 0.15), sin(fa) * 0.14)
		_append_curved_tube(st, [p1, f_end], [0.012, 0.004], 4, 1.8, 0.14)
	for g in 32:
		var a := rng.randf() * TAU
		var r_base := sqrt(rng.randf()) * 0.16
		var h := rng.randf_range(0.16, 0.40)
		var out_d := rng.randf_range(0.10, 0.28)
		var foot := Vector3(cos(a) * r_base, -0.04, sin(a) * r_base)
		var mid := foot + Vector3(cos(a) * out_d * 0.45, h * 0.58, sin(a) * out_d * 0.45)
		var tip := foot + Vector3(cos(a) * out_d, h * 0.88, sin(a) * out_d)
		var side := Vector3(-sin(a), 0.0, cos(a)) * 0.016
		var tri_v: Array[Vector3] = [
			foot - side, foot + side, mid + side * 0.55,
			foot - side, mid + side * 0.55, mid - side * 0.55,
			mid - side * 0.55, mid + side * 0.55, tip,
			foot + side, foot - side, mid - side * 0.55,
			foot + side, mid - side * 0.55, mid + side * 0.55,
			mid + side * 0.55, mid - side * 0.55, tip,
		]
		for v: Vector3 in tri_v:
			st.set_uv(Vector2(0.5, 0.5))
			st.add_vertex(v)
	st.generate_normals()
	var m := st.commit()
	_mesh_cache["oasis_desert_scrub_v16"] = m
	return m


## Broad, clean architectural diagonal canyon-rim shadow casters (casts 2 graceful sunlit shafts across the canyon!).
static func _make_canyon_overhang_shadows() -> MeshInstance3D:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var segs := 48
	for side_idx in 2:
		var is_left := side_idx == 0
		for i in segs:
			var sy0 := lerpf(-12.5, 13.5, float(i) / float(segs))
			var sy1 := lerpf(-12.5, 13.5, float(i + 1) / float(segs))
			# Gentle wide canyon-rim curves (ZERO choppy sawtooth teeth!)
			var w0 := 0.34 * sin(sy0 * 0.24 + (0.4 if is_left else 2.2))
			var w1 := 0.34 * sin(sy1 * 0.24 + (0.4 if is_left else 2.2))
			var inner0 := (-4.35 if is_left else 0.75) + w0
			var inner1 := (-4.35 if is_left else 0.75) + w1
			var outer := -14.5 if is_left else 8.0
			var p00 := _scr(outer, sy0)
			var p10 := _scr(inner0, sy0)
			var p11 := _scr(inner1, sy1)
			var p01 := _scr(outer, sy1)
			var v00 := Vector3(p00.x, 6.2, p00.y)
			var v10 := Vector3(p10.x, 6.2, p10.y)
			var v11 := Vector3(p11.x, 6.2, p11.y)
			var v01 := Vector3(p01.x, 6.2, p01.y)
			for v: Vector3 in [v00, v10, v11, v00, v11, v01, v00, v11, v10, v00, v01, v11]:
				st.add_vertex(v)
	# One graceful natural diagonal rock-bridge arch far up the canyon narrows (wide enough to seal any thin pinhole slit!).
	for a_seg in 12:
		var t0 := float(a_seg) / 12.0
		var t1 := float(a_seg + 1) / 12.0
		var sx0 := lerpf(-7.5, 6.5, t0)
		var sx1 := lerpf(-7.5, 6.5, t1)
		var sy_c0 := -8.8 - sx0 * 0.40 + sin(t0 * PI) * 0.35
		var sy_c1 := -8.8 - sx1 * 0.40 + sin(t1 * PI) * 0.35
		var p00 := _scr(sx0, sy_c0 - 1.35)
		var p10 := _scr(sx1, sy_c1 - 1.35)
		var p11 := _scr(sx1, sy_c1 + 1.35)
		var p01 := _scr(sx0, sy_c0 + 1.35)
		var v00 := Vector3(p00.x, 6.4, p00.y)
		var v10 := Vector3(p10.x, 6.4, p10.y)
		var v11 := Vector3(p11.x, 6.4, p11.y)
		var v01 := Vector3(p01.x, 6.4, p01.y)
		for v: Vector3 in [v00, v10, v11, v00, v11, v01, v00, v11, v10, v00, v01, v11]:
			st.add_vertex(v)
	st.generate_normals()
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	return mi


# --- Reusable Piece Loading, MultiMesh Batching & Materials ----------------------------------------------------------

static func _load_piece_mesh(pid: String, is_kit: bool) -> Mesh:
	var key := ("kit:" if is_kit else "piece_hi:") + pid
	if _mesh_cache.has(key):
		return _mesh_cache[key] as Mesh
	var path := (KIT_DIR if is_kit else PIECE_DIR) + pid + ".glb"
	var m: Mesh = null
	if not is_kit:
		# Always load LOD 0 full-resolution sculpted rock/piece GLB meshes (5x higher cliff & boulder geometry!)
		m = Pieces3D.mesh_of(pid, 0)
	if m == null and ResourceLoader.exists(path):
		var res := load(path)
		if res is PackedScene:
			var inst := (res as PackedScene).instantiate()
			var ms := inst.find_children("*", "MeshInstance3D", true, false)
			if not ms.is_empty():
				m = (ms[0] as MeshInstance3D).mesh
			inst.free()
	if m != null:
		_mesh_cache[key] = m
	return m


static func _mesh_tris(m: Mesh) -> int:
	var tc := 0
	for s in m.get_surface_count():
		var arr := m.surface_get_arrays(s)
		var idx: Variant = arr[Mesh.ARRAY_INDEX]
		if idx is PackedInt32Array and not (idx as PackedInt32Array).is_empty():
			tc += (idx as PackedInt32Array).size() / 3
		else:
			var vs: Variant = arr[Mesh.ARRAY_VERTEX]
			if vs is PackedVector3Array:
				tc += (vs as PackedVector3Array).size() / 3
	return tc


static func _place_props(root: Node3D, specs: Array, cast_shadows: bool = false) -> Dictionary:
	var groups := {}
	for sp: Array in specs:
		var pid: String = sp[0]
		var is_kit: bool = sp[1]
		var pos: Vector3 = sp[2]
		var rot_deg: Vector3 = sp[3]
		var sc: Vector3 = sp[4]
		var mat: Material = sp[5]
		var gkey := "%s|%d|%d" % [pid, 1 if is_kit else 0, mat.get_instance_id()]
		if not groups.has(gkey):
			groups[gkey] = {"pid": pid, "is_kit": is_kit, "mat": mat, "xforms": [], "customs": []}
		var b := Basis.from_euler(Vector3(deg_to_rad(rot_deg.x), deg_to_rad(rot_deg.y), deg_to_rad(rot_deg.z))).scaled_local(sc)
		(groups[gkey].xforms as Array).append(Transform3D(b, pos))
		var dice := _det_float(["mk_d", pid, pos.x, pos.z])
		(groups[gkey].customs as Array).append(Color(pos.y, dice, maxf(sc.y * 2.2, 0.5), 0.0))

	var tris := 0
	var draws := 0
	for gkey: String in groups:
		var g: Dictionary = groups[gkey]
		var pid := String(g.pid)
		var m := _load_piece_mesh(pid, bool(g.is_kit))
		if m == null:
			continue
		var xforms: Array = g.xforms
		var customs: Array = g.customs
		var use_cd := pid.begins_with("mk_") or pid.begins_with("tr_")
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		if use_cd:
			mm.use_custom_data = true
		mm.mesh = m
		mm.instance_count = xforms.size()
		for i in xforms.size():
			mm.set_instance_transform(i, xforms[i])
			if use_cd:
				mm.set_instance_custom_data(i, customs[i])
		var mmi := MultiMeshInstance3D.new()
		mmi.name = pid
		mmi.multimesh = mm
		mmi.material_override = g.mat
		mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if cast_shadows else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(mmi)
		tris += _mesh_tris(m) * xforms.size()
		draws += 1
	return {"tris": tris, "draws": draws}


static func _place_crystals(root: Node3D, specs: Array, cast_shadows: bool = false) -> Dictionary:
	var cmat := _oasis_crystal_material()
	var groups := {}
	for sp: Array in specs:
		var pid: String = sp[0]
		if not groups.has(pid):
			groups[pid] = {"xforms": [], "customs": []}
		var pos: Vector3 = sp[1]
		var rot_deg: Vector3 = sp[2]
		var sc: Vector3 = sp[3]
		var b := Basis.from_euler(Vector3(deg_to_rad(rot_deg.x), deg_to_rad(rot_deg.y), deg_to_rad(rot_deg.z))).scaled_local(sc)
		(groups[pid].xforms as Array).append(Transform3D(b, pos))
		(groups[pid].customs as Array).append(Color(float(sp[4]), float(sp[5]), 0.0, 1.0))

	var tris := 0
	var draws := 0
	for pid: String in groups:
		var m := _load_piece_mesh(pid, false)
		if m == null:
			continue
		var xforms: Array = groups[pid].xforms
		var customs: Array = groups[pid].customs
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_custom_data = true
		mm.mesh = m
		mm.instance_count = xforms.size()
		for i in xforms.size():
			mm.set_instance_transform(i, xforms[i])
			mm.set_instance_custom_data(i, customs[i])
		var mmi := MultiMeshInstance3D.new()
		mmi.name = "Crystal_" + pid
		mmi.multimesh = mm
		mmi.material_override = cmat
		mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if cast_shadows else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(mmi)
		tris += _mesh_tris(m) * xforms.size()
		draws += 1
	return {"tris": tris, "draws": draws}


static func _place_mesh_specs(root: Node3D, specs: Array, cast_shadows: bool = false) -> Dictionary:
	var groups := {}
	for sp: Array in specs:
		var m: Mesh = sp[0]
		var mat: Material = sp[1]
		if m == null:
			continue
		var pos: Vector3 = sp[2]
		var rot_deg: Vector3 = sp[3]
		var sc: Vector3 = sp[4]
		var gkey := "%d|%d" % [m.get_instance_id(), mat.get_instance_id()]
		if not groups.has(gkey):
			groups[gkey] = {"mesh": m, "mat": mat, "xforms": []}
		var b := Basis.from_euler(Vector3(deg_to_rad(rot_deg.x), deg_to_rad(rot_deg.y), deg_to_rad(rot_deg.z))).scaled_local(sc)
		(groups[gkey].xforms as Array).append(Transform3D(b, pos))
	var tris := 0
	var draws := 0
	var idx := 0
	for gkey: String in groups:
		var g: Dictionary = groups[gkey]
		var m: Mesh = g.mesh
		var xforms: Array = g.xforms
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = m
		mm.instance_count = xforms.size()
		for i in xforms.size():
			mm.set_instance_transform(i, xforms[i])
		var mmi := MultiMeshInstance3D.new()
		mmi.name = "FloraBatch_%d" % idx
		idx += 1
		mmi.multimesh = mm
		mmi.material_override = g.mat
		mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if cast_shadows else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(mmi)
		tris += _mesh_tris(m) * xforms.size()
		draws += 1
	return {"tris": tris, "draws": draws}


static func _make_underground_particles(mode: float, col_a: Color, col_b: Color, span: Vector3, count: int, seed_val: int) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	var q := QuadMesh.new()
	q.size = Vector2(1.0, 1.0)
	mm.mesh = q
	mm.instance_count = count
	for i in count:
		mm.set_instance_transform(i, Transform3D.IDENTITY)
		mm.set_instance_custom_data(i, Color(
			_det_float(["up_x", seed_val, i]),
			_det_float(["up_y", seed_val, i]),
			_det_float(["up_z", seed_val, i]),
			_det_float(["up_w", seed_val, i])
		))
	mm.custom_aabb = AABB(-span * 0.6, span * 1.2)
	var m := ShaderMaterial.new()
	m.shader = SHADER_PARTICLES
	m.render_priority = -1
	m.set_shader_parameter("mode", mode)
	m.set_shader_parameter("color_a", col_a)
	m.set_shader_parameter("color_b", col_b)
	m.set_shader_parameter("area_span", span)
	var mmi := MultiMeshInstance3D.new()
	mmi.multimesh = mm
	mmi.material_override = m
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return mmi


# --- Material Factories ----------------------------------------------------------------------------------------------

static func _swamp_floor_material() -> ShaderMaterial:
	if _mat_cache.has("swamp_floor_v9"):
		return _mat_cache["swamp_floor_v9"]
	var m := ShaderMaterial.new()
	m.shader = SHADER_SWAMP_FLOOR
	if ResourceLoader.exists(PIECE_DIR + "mk_grain.png"):
		m.set_shader_parameter("grain_tex", load(PIECE_DIR + "mk_grain.png"))
	_mat_cache["swamp_floor_v9"] = m
	return m


static func _swamp_wall_moss_material() -> ShaderMaterial:
	if _mat_cache.has("swamp_wall_moss_v9"):
		return _mat_cache["swamp_wall_moss_v9"]
	var m := ShaderMaterial.new()
	m.shader = SHADER_SWAMP_WALL_MOSS
	_mat_cache["swamp_wall_moss_v9"] = m
	return m


static func _bog_moss_rock_material() -> ShaderMaterial:
	if _mat_cache.has("bog_moss_rock_v8"):
		return _mat_cache["bog_moss_rock_v8"]
	var m := ShaderMaterial.new()
	m.shader = SHADER_BOG_MOSS_ROCK
	for pair: Array in [
		["rock_n", PIECE_DIR + "mk_rock_n.png"],
		["rock_c", PIECE_DIR + "mk_rock_c.png"],
		["grain", PIECE_DIR + "mk_grain.png"],
	]:
		if ResourceLoader.exists(pair[1]):
			m.set_shader_parameter(pair[0], load(pair[1]))
	_mat_cache["bog_moss_rock_v8"] = m
	return m


static func _bog_wood_material(tint: Color, moss_amt: float, amb: Vector3, sunlit: bool, moss_col: Color = Color(0.068, 0.135, 0.054)) -> ShaderMaterial:
	var key := "bwood12_%s_%.2f_%d_%s" % [tint.to_html(false), moss_amt, 1 if sunlit else 0, moss_col.to_html(false)]
	if _mat_cache.has(key):
		return _mat_cache[key]
	var m := ShaderMaterial.new()
	m.shader = SHADER_BOG_WOOD
	if ResourceLoader.exists(PIECE_DIR + "mk_grain.png"):
		m.set_shader_parameter("grain_tex", load(PIECE_DIR + "mk_grain.png"))
	m.set_shader_parameter("wood_tint", tint)
	m.set_shader_parameter("moss_tint", moss_col)
	m.set_shader_parameter("moss_amount", moss_amt)
	m.set_shader_parameter("ambient_col", amb)
	m.set_shader_parameter("use_sun", 1.0 if sunlit else 0.0)
	m.set_shader_parameter("sun_strength", 1.08)
	_mat_cache[key] = m
	return m


static func _oasis_floor_material() -> ShaderMaterial:
	if _mat_cache.has("oasis_floor_v9"):
		return _mat_cache["oasis_floor_v9"]
	var m := ShaderMaterial.new()
	m.shader = SHADER_OASIS_FLOOR
	if ResourceLoader.exists(PIECE_DIR + "mk_grain.png"):
		m.set_shader_parameter("grain_tex", load(PIECE_DIR + "mk_grain.png"))
	_mat_cache["oasis_floor_v9"] = m
	return m


static func _oasis_canyon_rock_material() -> ShaderMaterial:
	if _mat_cache.has("oasis_rock_v9"):
		return _mat_cache["oasis_rock_v9"]
	var m := ShaderMaterial.new()
	m.shader = SHADER_OASIS_ROCK
	for pair: Array in [
		["rock_n", PIECE_DIR + "mk_rock_n.png"],
		["grain", PIECE_DIR + "mk_grain.png"],
	]:
		if ResourceLoader.exists(pair[1]):
			m.set_shader_parameter(pair[0], load(pair[1]))
	_mat_cache["oasis_rock_v9"] = m
	return m


static func _oasis_tendrils_material() -> ShaderMaterial:
	if _mat_cache.has("oasis_tendrils_v11"):
		return _mat_cache["oasis_tendrils_v11"]
	var m := ShaderMaterial.new()
	m.shader = SHADER_OASIS_TENDRILS
	if ResourceLoader.exists(PIECE_DIR + "mk_grain.png"):
		m.set_shader_parameter("grain", load(PIECE_DIR + "mk_grain.png"))
	_mat_cache["oasis_tendrils_v11"] = m
	return m


static func _oasis_bone_material() -> ShaderMaterial:
	if _mat_cache.has("oasis_bone_v8"):
		return _mat_cache["oasis_bone_v8"]
	var m := ShaderMaterial.new()
	m.shader = SHADER_OASIS_BONE
	if ResourceLoader.exists(PIECE_DIR + "mk_grain.png"):
		m.set_shader_parameter("grain", load(PIECE_DIR + "mk_grain.png"))
	_mat_cache["oasis_bone_v8"] = m
	return m


static func _oasis_crystal_material() -> ShaderMaterial:
	if _mat_cache.has("oasis_crystal_v8"):
		return _mat_cache["oasis_crystal_v8"]
	var m := ShaderMaterial.new()
	m.shader = SHADER_CRYSTAL
	_mat_cache["oasis_crystal_v8"] = m
	return m


static func _oasis_sunbeam_material() -> ShaderMaterial:
	if _mat_cache.has("oasis_sunbeam_v8"):
		return _mat_cache["oasis_sunbeam_v8"]
	var m := ShaderMaterial.new()
	m.shader = SHADER_OASIS_SUNBEAM
	m.render_priority = -1
	_mat_cache["oasis_sunbeam_v8"] = m
	return m


static func _atlas_tinted_mat(atlas: String, hue: Color, mix_amt: float, amb: Vector3, glow: Vector3, fade_top: bool = false) -> ShaderMaterial:
	var key := "atl_%s_%s_%.2f_%d" % [atlas, hue.to_html(false), mix_amt, 1 if fade_top else 0]
	if _mat_cache.has(key):
		return _mat_cache[key]
	var m := ShaderMaterial.new()
	m.shader = SHADER_TINT
	var cp := PIECE_DIR + atlas + "_col.png"
	var np := PIECE_DIR + atlas + "_nrm.png"
	if ResourceLoader.exists(cp):
		m.set_shader_parameter("col_tex", load(cp))
	if ResourceLoader.exists(np):
		m.set_shader_parameter("nrm_tex", load(np))
	m.set_shader_parameter("tint_hue", Vector4(hue.r, hue.g, hue.b, mix_amt))
	m.set_shader_parameter("ambient_col", amb)
	m.set_shader_parameter("self_glow", glow)
	m.set_shader_parameter("fade_top", 1.0 if fade_top else 0.0)
	_mat_cache[key] = m
	return m


static func _det_float(parts: Array) -> float:
	var h: int = 2166136261
	for p in parts:
		var s := str(p)
		for i in s.length():
			h = int((h ^ s.unicode_at(i)) * 16777619) & 0x7FFFFFFF
	return float(h % 100000) / 100000.0
