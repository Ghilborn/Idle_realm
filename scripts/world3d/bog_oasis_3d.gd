class_name BogOasis3D
extends WorldLayer3D
## 3D Swamp Cave (S5-13) and Corrupted Oasis (S5-14) ground-up AAA room builders (v8 — matched directly to owner reference art).
## Reuses approved Mountains v6 rock pieces (mk_*), SwampKit glowing mushrooms & flora, crystal clusters (mi_crystal_wall_a/b),
## and crypt/desert bones (cr_candle_cluster, cr_bones, de_skull) on bespoke 80x80 sculpted ravine terrains with 4K analytical bump shaders.

const BOG_CFG_PATH := "res://data/world3d/pieces/bog.json"
const OASIS_CFG_PATH := "res://data/world3d/pieces/corrupted.json"

const SHADER_SWAMP_FLOOR := preload("res://shaders/world3d/swamp_grotto_floor.gdshader")
const SHADER_BOG_MOSS_ROCK := preload("res://shaders/world3d/bog_moss_rock.gdshader")
const SHADER_BOG_WOOD := preload("res://shaders/world3d/bog_wood.gdshader")
const SHADER_OASIS_FLOOR := preload("res://shaders/world3d/oasis_canyon_floor.gdshader")
const SHADER_OASIS_ROCK := preload("res://shaders/world3d/oasis_canyon_rock.gdshader")
const SHADER_OASIS_BONE := preload("res://shaders/world3d/oasis_bone.gdshader")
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
	var wob := 0.26 * sin(sy * 0.85 + 1.1) + 0.16 * cos(sy * 1.65 - sx * 0.7)
	var bank := clampf(smoothstep(1.22, 2.68, dist + wob), 0.0, 1.0)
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
	var pockets: Array = [
		[Vector2(-1.12, -2.35), 2.05, 2.45, 1.12],  # Beneath gnarled dead desert root-tree & creeping into sunlit sand!
		[Vector2(1.58, -3.15), 1.65, 1.95, 1.05],   # Upper-right shadowed overhang crystal bed
		[Vector2(1.68, 2.05), 1.70, 2.05, 1.05],    # Mid-right deep canyon crystal alcove
		[Vector2(-1.55, 3.85), 1.60, 1.95, 1.00],   # Lower-left bleached ribcage & ruby crystal pocket
		[Vector2(1.25, -6.45), 1.45, 1.65, 0.96],   # Deep upper-right shadowed canyon cleft corruption vein
	]
	var w := 0.0
	for pk: Array in pockets:
		var c: Vector2 = pk[0]
		var d := Vector2((sx - c.x) / float(pk[1]), (sy - c.y) / float(pk[2])).length()
		var wob := 0.16 * sin(sx * 2.1 + sy * 1.7) + 0.10 * cos(sx * 3.4 - sy * 2.3)
		w = maxf(w, clampf(1.0 - smoothstep(0.20, 1.06, d + wob), 0.0, 1.0) * float(pk[3]))
	return clampf(w, 0.0, 1.0)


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
		var floor_mi := _build_sculpted_terrain(80, 7.6, 16.0, func(sx: float, sy: float) -> Dictionary:
			var s := _swamp_surface(sx, sy)
			return {"h": float(s.h), "col": Color(float(s.bank), float(s.water), float(s.damp), 1.0)}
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

		# 28 Medium Tiered Bank Boulders & Mossy Ledges!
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
			["mk_rubble_a", -1.75, -6.4, -0.08, 48, Vector3(0.64, 0.46, 0.64)],
			["mk_rubble_a", 1.85, -6.6, -0.08, -54, Vector3(0.64, 0.46, 0.64)],
			["mk_boulder_d", -1.95, 1.15, -0.10, 20, Vector3(0.44, 0.36, 0.44)],
			["mk_boulder_c", 0.95, 6.85, -0.10, -40, Vector3(0.50, 0.38, 0.50)],
		]:
			var p2 := _scr(float(bd[1]), float(bd[2]))
			rock_specs.append([bd[0], false, Vector3(p2.x, _swamp_y(float(bd[1]), float(bd[2])) + float(bd[3]), p2.y), Vector3(0, float(bd[4]), 0), bd[5], moss_rock_mat])

		# 36 Small Scattered Mossy Bank Stones & Half-Buried Cobbles breaking up the mud-to-wall border organically!
		var s_rng := RandomNumberGenerator.new()
		s_rng.seed = seed_val * 97 + 13
		for i in 36:
			var side_s := -1.0 if (i % 2 == 0) else 1.0
			var sy := lerpf(-7.2, 8.6, float(i) / 35.0) + s_rng.randf_range(-0.4, 0.4)
			var cx := _swamp_path_cx(sy)
			var sx := cx + side_s * s_rng.randf_range(1.15, 2.25)
			if _swamp_cove_depth(sx, sy) > 0.25:
				continue
			var p2 := _scr(sx, sy)
			var pid: String = ["mk_boulder_d", "mk_rubble_a", "mk_boulder_b"][i % 3]
			var s_sc := s_rng.randf_range(0.18, 0.36)
			rock_specs.append([pid, false, Vector3(p2.x, _swamp_y(sx, sy) - 0.05, p2.y), Vector3(s_rng.randf_range(-10, 10), s_rng.randf_range(0, 360), s_rng.randf_range(-10, 10)), Vector3(s_sc, s_sc * 0.65, s_sc), moss_rock_mat])

		# Tiny warm wax candle shrine tucked quietly into the dark left rocky niche!
		var shrine_pos := Vector3(shrine_2d.x, _swamp_y(-1.68, 1.05) + 0.02, shrine_2d.y)
		var bones_2d := _scr(-1.35, 1.75)
		rock_specs.append(["cr_candle_cluster", false, shrine_pos, Vector3(0, 26, 0), Vector3.ONE * 1.18, bog_candles_mat])
		rock_specs.append(["cr_bones", false, Vector3(bones_2d.x, _swamp_y(-1.35, 1.75) + 0.01, bones_2d.y), Vector3(0, -28, 0), Vector3.ONE * 0.88, bog_bones_mat])

		var rp_added := _place_props(root, rock_specs)
		tris += int(rp_added.tris)
		draws += int(rp_added.draws)

		# 3. Thick Gnarled Dark Mossy Cavern Roots & Weathered Fallen Mossy Hollow Log!
		var root_wood_mat := _bog_wood_material(Color(0.26, 0.22, 0.17), 0.70, Vector3(0.15, 0.17, 0.165), false)
		var log_wood_mat := _bog_wood_material(Color(0.46, 0.39, 0.30), 0.84, Vector3(0.24, 0.27, 0.25), false)
		var roots_mi := MeshInstance3D.new()
		roots_mi.name = "SwampGnarledRoots"
		roots_mi.mesh = _make_swamp_roots_mesh()
		roots_mi.material_override = root_wood_mat
		roots_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(roots_mi)
		tris += _mesh_tris(roots_mi.mesh)
		draws += 1

		# Chunky gnarled mossy fallen log lying diagonally across lower-left rocky bank (EXACT match to top-left ref!).
		var log_2d := _scr(-1.12, 3.65)
		var log_mi := MeshInstance3D.new()
		log_mi.name = "SwampFallenMossyLog"
		log_mi.mesh = _make_fallen_mossy_log_mesh()
		log_mi.position = Vector3(log_2d.x, _swamp_y(-1.12, 3.65) + 0.08, log_2d.y)
		log_mi.rotation = Vector3(0.0, deg_to_rad(56.0), 0.0)
		log_mi.material_override = log_wood_mat
		log_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(log_mi)
		tris += _mesh_tris(log_mi.mesh)
		draws += 1

		# 4. Raised Crooked Weathered Plank Boardwalk with Pilings spanning clearly OVER the lower bog cove (top-right ref!).
		var plank_wood_mat := _bog_wood_material(Color(0.38, 0.31, 0.23), 0.42, Vector3(0.19, 0.20, 0.19), false)
		var bw_2d := _scr(1.48, 4.95)
		var bw_mi := MeshInstance3D.new()
		bw_mi.name = "BogPlankBoardwalk"
		bw_mi.mesh = _make_bog_boardwalk_mesh()
		bw_mi.position = Vector3(bw_2d.x, 0.30, bw_2d.y)
		bw_mi.rotation = Vector3(0.0, deg_to_rad(-28.0), 0.0)
		bw_mi.material_override = plank_wood_mat
		bw_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(bw_mi)
		tris += _mesh_tris(bw_mi.mesh)
		draws += 1

		# 5. Authentic Blair Witch Hanging Timber Frame along upper-left rocky bank + 2 hanging upper-cave twig charms!
		var rack_2d := _scr(-1.55, -1.05)
		var rack_pos := Vector3(rack_2d.x, _swamp_y(-1.55, -1.05) - 0.02, rack_2d.y)
		var rack_res := _place_blair_witch_rack(root, rack_pos, deg_to_rad(56.0), plank_wood_mat)
		tris += int(rack_res.tris)
		draws += int(rack_res.draws)
		swayers.append_array(rack_res.swayers)

		for hc: Array in [
			[_scr(-0.65, -5.65), 1.65, _make_twig_star_mesh(), 0.52, 0.35],
			[_scr(0.85, -6.15), 1.72, _make_twig_wheel_mesh(), 0.48, -0.45],
		]:
			var hp: Vector2 = hc[0]
			var hmi := MeshInstance3D.new()
			hmi.mesh = hc[2] as Mesh
			hmi.position = Vector3(hp.x, float(hc[1]), hp.y)
			hmi.scale = Vector3.ONE * float(hc[3])
			hmi.rotation = Vector3(0.0, float(hc[4]), 0.0)
			hmi.material_override = plank_wood_mat
			hmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			root.add_child(hmi)
			tris += _mesh_tris(hc[2] as Mesh)
			draws += 1
			swayers.append({"node": hmi, "base_ry": float(hc[4]), "base_rz": 0.0, "phase": float(hc[1]) * 3.1})

		# 6. Six Dense Hero Bioluminescent Mushroom Bouquets + 18 Scattered Tiny Baby Glowing Sprouts + Lush Bank Undergrowth!
		var sk_em_3 := SwampKit.glowing("shroom_3", Vector3(0.10, 1.38, 0.90), Vector3(0.12, 0.94, 0.74), 1.30, 0.20)
		var sk_cyan_1 := SwampKit.glowing("shroom_1", Vector3(0.08, 1.28, 1.38), Vector3(0.10, 0.90, 0.98), 1.30, 0.22)
		var sk_cyan_2 := SwampKit.glowing("shroom_2", Vector3(0.08, 1.30, 1.32), Vector3(0.12, 0.92, 0.96), 1.30, 0.20)
		var sk_purp_1 := SwampKit.glowing("shroom_1", Vector3(0.84, 0.20, 1.48), Vector3(0.64, 0.18, 1.00), 1.30, 0.24)
		var sk_purp_2 := SwampKit.glowing("shroom_2", Vector3(0.90, 0.22, 1.42), Vector3(0.70, 0.20, 0.98), 1.30, 0.24)
		var sk_purp_3 := SwampKit.glowing("shroom_3", Vector3(0.78, 0.18, 1.38), Vector3(0.58, 0.16, 0.96), 1.30, 0.22)
		var sk_fern := SwampKit.glowing("fern", Vector3(0.04, 0.18, 0.12), Vector3(0.12, 0.24, 0.12), 0.0, 0.06, 0.35)
		var sk_reeds := SwampKit.glowing("reeds", Vector3.ZERO, Vector3(0.16, 0.24, 0.12), 0.0, 0.0, 0.35)
		var sk_shrub := SwampKit.glowing("shrub", Vector3.ZERO, Vector3(0.11, 0.20, 0.11), 0.0, 0.0, 0.25)
		var sk_lily := _bog_wood_material(Color(0.32, 0.56, 0.22), 0.0, Vector3(0.32, 0.42, 0.28), false)

		var flora: Array = []
		var m_s1 := SwampKit.model("shroom_1_small")
		var m_s2 := SwampKit.model("shroom_2_small")
		var m_s3 := SwampKit.model("shroom_3_small")

		var bouquets: Array = [
			[-1.78, -3.95, [
				[m_s3, sk_em_3, 0.00, 0.00, 1.15, 18], [m_s1, sk_cyan_1, 0.34, -0.38, 0.80, -42],
				[m_s2, sk_cyan_2, -0.26, 0.35, 0.62, 65], [m_s1, sk_em_3, 0.45, 0.30, 0.44, -15],
				[m_s3, sk_cyan_1, -0.14, -0.48, 0.36, 84], [m_s2, sk_cyan_2, 0.20, 0.56, 0.28, -72],
			]],
			[1.88, -4.35, [
				[m_s2, sk_cyan_2, 0.00, 0.00, 1.18, -24], [m_s3, sk_em_3, -0.36, 0.28, 0.82, 48],
				[m_s1, sk_cyan_1, 0.30, 0.44, 0.60, -66], [m_s2, sk_cyan_2, -0.24, -0.40, 0.44, 22],
				[m_s1, sk_em_3, 0.18, -0.50, 0.34, 110],
			]],
			[2.05, -0.55, [
				[m_s1, sk_purp_1, 0.00, 0.00, 1.00, -32], [m_s2, sk_purp_2, -0.30, 0.38, 0.72, 54],
				[m_s3, sk_purp_3, 0.28, -0.34, 0.54, -78], [m_s1, sk_purp_2, -0.20, -0.46, 0.40, 16],
				[m_s2, sk_purp_1, 0.24, 0.46, 0.32, 88],
			]],
			[-1.78, 4.75, [
				[m_s2, sk_purp_2, 0.00, 0.00, 0.96, 36], [m_s1, sk_purp_1, 0.36, 0.26, 0.68, -44],
				[m_s3, sk_purp_3, -0.26, -0.38, 0.52, 74], [m_s1, sk_purp_1, 0.22, -0.44, 0.36, -22],
				[m_s2, sk_cyan_2, 0.62, -0.78, 0.44, 48], [m_s1, sk_cyan_1, 0.38, -0.94, 0.30, -58],
			]],
			[2.05, 6.25, [
				[m_s3, sk_em_3, 0.00, 0.00, 0.96, -18], [m_s1, sk_cyan_1, -0.32, 0.30, 0.66, 62],
				[m_s2, sk_purp_2, -0.56, -0.28, 0.50, -40], [m_s1, sk_purp_1, -0.26, -0.52, 0.36, 84],
				[m_s2, sk_cyan_2, 0.24, 0.42, 0.36, -72],
			]],
			[-1.45, -6.55, [
				[m_s1, sk_purp_1, 0.00, 0.00, 0.72, 28], [m_s2, sk_purp_2, 0.28, 0.26, 0.48, -52],
				[m_s3, sk_purp_3, -0.24, 0.32, 0.34, 74],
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

		# 18 Tiny Baby Glowing Mushroom Sprouts tucked along the messy organic bank edges (just like ref panels!).
		for bb: Array in [
			[-1.25, -2.55, sk_purp_2, 0.24], [-1.42, -2.35, sk_purp_1, 0.18], [1.45, -2.45, sk_cyan_1, 0.22],
			[1.62, -2.15, sk_cyan_2, 0.18], [-1.35, 2.75, sk_cyan_1, 0.26], [-1.52, 2.95, sk_em_3, 0.20],
			[0.95, 4.15, sk_purp_1, 0.24], [0.78, 4.35, sk_purp_2, 0.18], [-1.25, 6.45, sk_purp_2, 0.28],
			[-1.45, 6.75, sk_purp_1, 0.22], [1.25, 7.25, sk_cyan_2, 0.26], [1.48, 7.45, sk_purp_1, 0.20],
			[-0.95, -5.25, sk_cyan_1, 0.26], [1.22, -5.85, sk_em_3, 0.28], [2.22, 2.35, sk_cyan_2, 0.24],
			[2.32, 2.65, sk_cyan_1, 0.18], [-1.62, 0.05, sk_cyan_2, 0.22], [1.75, 0.85, sk_purp_2, 0.24],
			# Tiny glowing cyan mushroom sprouts clinging right beneath/beside the fallen mossy hollow log!
			[-0.78, 3.48, sk_cyan_1, 0.30], [-0.58, 3.62, sk_em_3, 0.22], [-0.95, 3.92, sk_cyan_2, 0.26],
		]:
			var p2 := _scr(float(bb[0]), float(bb[1]))
			flora.append([m_s1, bb[2], Vector3(p2.x, _swamp_y(float(bb[0]), float(bb[1])) - 0.02, p2.y), Vector3(0, float(bb[0]) * 95.0, 0), Vector3.ONE * float(bb[3])])

		# Dense lush dark wet swamp ferns, reeds & shrubs carpeting EVERY rocky bank transition!
		var m_fern := SwampKit.model("fern")
		for fn_sp: Array in [
			[-1.95, -2.65, 0.82, 28], [-2.05, -4.95, 0.86, -54], [-1.88, 2.55, 0.84, 64], [-1.95, 5.75, 0.88, -32],
			[1.95, -2.75, 0.84, 118], [2.05, -5.55, 0.80, 42], [2.15, 0.65, 0.82, -68], [1.95, 7.35, 0.86, 22],
			[-1.65, 7.15, 0.88, 52], [1.45, -6.35, 0.80, -42], [-1.52, -0.25, 0.72, 82], [1.55, -1.65, 0.74, -24],
			[-1.35, 4.15, 0.78, 36], [0.95, 6.15, 0.76, -58],
		]:
			var p2 := _scr(float(fn_sp[0]), float(fn_sp[1]))
			flora.append([m_fern, sk_fern, Vector3(p2.x, _swamp_y(float(fn_sp[0]), float(fn_sp[1])) - 0.02, p2.y), Vector3(0, float(fn_sp[3]), 0), Vector3.ONE * float(fn_sp[2])])

		for rd_sp: Array in [
			[0.85, 2.05, 0.78, 0, 18], [0.76, 3.25, 0.82, 1, -48], [0.98, 4.15, 0.74, 2, 62],
			[2.38, 1.95, 0.84, 1, -26], [2.42, 3.85, 0.86, 0, 44], [-1.45, -1.95, 0.72, 2, -36],
			[-1.48, 5.25, 0.78, 0, 52], [1.45, -2.05, 0.74, 1, -64], [-1.45, 2.65, 0.74, 2, 38],
			[2.12, 4.55, 0.76, 0, -18], [-1.35, 6.95, 0.78, 1, 44], [1.28, -5.15, 0.74, 2, -52],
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
	var cry_ll_2d := _scr(-1.62, 4.35)

	if _live:
		# 1. Bespoke 80x80 Sculpted Terracotta Sandstone Canyon Floor with 4K analytical wind-ripples & dried-blood veins!
		var floor_mi := _build_sculpted_terrain(80, 7.6, 16.2, func(sx: float, sy: float) -> Dictionary:
			var s := _oasis_surface(sx, sy)
			return {"h": float(s.h), "col": Color(float(s.bank), float(s.corrupt), 0.0, 1.0)}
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

		# Outer Right Terracotta Overhang Wall (extended cleanly down to sy = +12.6!)
		for rf: Array in [
			["mk_outcrop_a", 4.40, -5.0, -0.52, -44, Vector3(0.92, 1.16, 0.82)],
			["mk_buttress_b", 4.45, -1.5, -0.62, -58, Vector3(0.58, 0.66, 0.50)],
			["mk_outcrop_a", 4.50, 2.0, -0.52, -32, Vector3(0.92, 1.12, 0.82)],
			["mk_buttress_a", 4.65, 5.5, -0.58, -64, Vector3(0.56, 0.60, 0.48)],
			["mk_outcrop_a", 4.25, 8.8, -0.50, -38, Vector3(0.90, 0.96, 0.82)],
			["mk_outcrop_a", 3.55, 11.8, -0.52, -24, Vector3(0.92, 0.88, 0.84)],
			["mk_boulder_a", 2.65, 12.8, -0.25, -42, Vector3(0.94, 0.82, 0.94)],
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
			["mk_rubble_a", 0.85, 4.75, -0.06, -18, Vector3(0.62, 0.42, 0.62)],
			["mk_rubble_a", -0.68, 0.95, -0.06, 62, Vector3(0.46, 0.32, 0.46)],
			["mk_rubble_a", 0.68, -0.95, -0.06, -38, Vector3(0.48, 0.34, 0.48)],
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

		# 30 Small Scattered Canyon Rocks & Sandstone Scree Stones grounding the corridor margins!
		var r_rng := RandomNumberGenerator.new()
		r_rng.seed = seed_val * 71 + 29
		for i in 30:
			var side_s := -1.0 if (i % 2 == 0) else 1.0
			var sy := lerpf(-7.5, 9.0, float(i) / 29.0) + r_rng.randf_range(-0.4, 0.4)
			var sx := _oasis_path_cx(sy) + side_s * r_rng.randf_range(1.15, 2.35)
			var p2 := _scr(sx, sy)
			var pid: String = ["mk_boulder_d", "mk_rubble_a", "mk_boulder_c"][i % 3]
			var s_sc := r_rng.randf_range(0.16, 0.34)
			props.append([pid, false, Vector3(p2.x, _oasis_y(sx, sy) - 0.04, p2.y), Vector3(r_rng.randf_range(-12, 12), r_rng.randf_range(0, 360), r_rng.randf_range(-12, 12)), Vector3(s_sc, s_sc * 0.62, s_sc), rock_mat])

		# Bleached desert horned skull & scattered bones beside the collapsed lower-left beast ribcage!
		var sk_2d := _scr(-0.96, 4.12)
		var bn_2d := _scr(-1.42, 3.35)
		props.append(["de_skull", false, Vector3(sk_2d.x, _oasis_y(-0.96, 4.12) + 0.02, sk_2d.y), Vector3(8, 52, -10), Vector3.ONE * 0.78, desert_out_mat])
		props.append(["cr_bones", false, Vector3(bn_2d.x, _oasis_y(-1.42, 3.35) + 0.01, bn_2d.y), Vector3(0, -34, 0), Vector3.ONE * 1.08, bone_mat])

		var p_added := _place_props(root, props, true)
		tris += int(p_added.tris)
		draws += int(p_added.draws)

		# 4. Ground-Hugging Gnarled Leafless Twisted Ancient Desert Root-Tree (catching golden edge sunlight!).
		var tree_mat := _bog_wood_material(Color(0.40, 0.24, 0.15), 0.0, Vector3(0.14, 0.075, 0.050), true)
		var tree_mi := MeshInstance3D.new()
		tree_mi.name = "OasisGnarledDeadTree"
		tree_mi.mesh = _make_desert_dead_tree_world_mesh(-1.32, -2.45)
		tree_mi.material_override = tree_mat
		tree_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		root.add_child(tree_mi)
		tris += _mesh_tris(tree_mi.mesh)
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

		# 6. Dusty Weathered Desert Canyon Scrub Shrubs tucked STRICTLY beside boulder bases (never floating in open sand!).
		var scrub_mat := _bog_wood_material(Color(0.54, 0.40, 0.26), 0.0, Vector3(0.16, 0.095, 0.062), true)
		var scrub_mesh := _make_desert_scrub_mesh()
		var scrub_specs: Array = []
		for sc_sp: Array in [
			[1.18, 3.65, 0.82, 24], [-1.18, 5.15, 0.78, -38], [1.38, -2.05, 0.74, 62],
			[-1.82, 0.85, 0.82, -22], [1.72, 6.25, 0.86, 44], [-1.15, -5.65, 0.76, -52],
			[-1.25, 1.35, 0.72, 74], [1.22, -0.55, 0.74, 18], [0.95, 7.45, 0.78, -14],
		]:
			var p2 := _scr(float(sc_sp[0]), float(sc_sp[1]))
			scrub_specs.append([scrub_mesh, scrub_mat, Vector3(p2.x, _oasis_y(float(sc_sp[0]), float(sc_sp[1])) - 0.04, p2.y), Vector3(0, float(sc_sp[3]), 0), Vector3.ONE * float(sc_sp[2])])
		var sc_added := _place_mesh_specs(root, scrub_specs, true)
		tris += int(sc_added.tris)
		draws += int(sc_added.draws)

		# 7. Five Dense Multi-Shard Blood-Ruby Crystal Beds (tucked strictly in shadowed canyon crevices!).
		var crystal_specs: Array = []
		_append_crystal_bed(crystal_specs, 1.58, -3.15, 8, 0.98, 0.08, seed_val + 1)
		_append_crystal_bed(crystal_specs, 1.68, 2.05, 8, 0.96, 0.34, seed_val + 2)
		_append_crystal_bed(crystal_specs, 1.28, -6.35, 7, 0.72, 0.56, seed_val + 3)
		_append_crystal_bed(crystal_specs, -1.25, -1.55, 8, 0.96, 0.72, seed_val + 4)
		_append_crystal_bed(crystal_specs, -1.62, 4.35, 7, 0.92, 0.88, seed_val + 5)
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

		# 8. Subtle Dusty Golden Sunbeam Shafts pouring diagonally down from upper-left canyon sky opening!
		var sb_mat := _oasis_sunbeam_material()
		sb_mat.set_shader_parameter("intensity", 0.08)
		for sb: Array in [
			[_scr(-0.45, -3.5), 4.2, Vector3(3.2, 7.2, 1.0), Vector3(-16, 45, 24)],
			[_scr(0.35, 0.8), 4.0, Vector3(2.8, 6.8, 1.0), Vector3(-16, 45, 24)],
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
		var ang := TAU * float(i) / float(count) + rng.randf_range(-0.32, 0.32)
		var dist := 0.0 if i == 0 else rng.randf_range(0.16, 0.62)
		var ix := sx + cos(ang) * dist
		var iy := sy + sin(ang) * dist * 1.15
		var p2 := _scr(ix, iy)
		var pid := "mi_crystal_wall_a" if (i % 2 == 0) else "mi_crystal_wall_b"
		var sc_base := rng.randf_range(1.05, 1.38) if i < 2 else rng.randf_range(0.50, 0.92)
		var tilt_x := rng.randf_range(-26.0, 26.0)
		var tilt_z := rng.randf_range(-26.0, 26.0)
		var yaw := rng.randf_range(0.0, 360.0)
		var sc := Vector3(sc_base * rng.randf_range(0.82, 1.08), sc_base * rng.randf_range(1.20, 1.72), sc_base * rng.randf_range(0.82, 1.08))
		out.append([pid, Vector3(p2.x, _oasis_y(ix, iy) - 0.04, p2.y), Vector3(tilt_x, yaw, tilt_z), sc, fposmod(base_phase + float(i) * 0.11, 1.0), hue_mix])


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
	# Organic sinuous branching cavern root webs tucked closely into the dark rock banks & curling into the mud!
	var specs: Array = [
		[-3.45, -5.0, 0.95, -1.65, -4.3, 0.13], [-3.50, -2.9, 1.05, -1.72, -2.3, 0.14],
		[-3.40, -0.9, 0.90, -1.72, -0.3, 0.13], [-3.45, 1.6, 0.85, -1.58, 2.2, 0.13],
		[-3.35, 5.2, 0.82, -1.48, 5.8, 0.12], [-3.05, 7.4, 0.78, -1.35, 7.6, 0.11],
		[3.55, -5.1, 0.95, 1.85, -4.5, 0.13], [3.60, -2.4, 0.92, 1.92, -1.8, 0.14],
		[3.55, -0.1, 0.88, 1.95, 0.5, 0.12], [3.60, 2.2, 0.82, 2.15, 2.4, 0.12],
		[3.45, 6.2, 0.82, 1.82, 6.8, 0.13], [3.05, 8.2, 0.75, 1.48, 8.3, 0.11],
		[-2.55, -4.1, 0.35, -1.22, -3.5, 0.08], [-2.45, 0.6, 0.32, -1.18, 1.2, 0.08],
		[2.55, -3.5, 0.35, 1.32, -2.9, 0.08], [2.65, -0.9, 0.32, 1.42, -0.2, 0.08],
	]
	for idx in specs.size():
		var sp: Array = specs[idx]
		var pts: Array[Vector3] = []
		var rads: Array[float] = []
		var segs := 9
		var mid_sx := 0.0
		var mid_sy := 0.0
		var mid_pt := Vector3.ZERO
		for i in segs + 1:
			var t := float(i) / float(segs)
			var sx := lerpf(float(sp[0]), float(sp[3]), t) + sin(t * PI * 2.4 + float(idx) * 1.7) * 0.28 * sin(t * PI)
			var sy := lerpf(float(sp[1]), float(sp[4]), t) + cos(t * PI * 1.8 + float(idx) * 1.3) * 0.32 * sin(t * PI)
			var p2 := _scr(sx, sy)
			var y_off := float(sp[2]) * pow(1.0 - t, 1.85) + 0.04 * (1.0 - t) - 0.03 * t
			var wp := Vector3(p2.x, _swamp_y(sx, sy) + y_off, p2.y)
			pts.append(wp)
			rads.append(float(sp[5]) * lerpf(1.0, 0.14, t))
			if i == 5:
				mid_sx = sx
				mid_sy = sy
				mid_pt = wp
		_append_curved_tube(st, pts, rads, 7, 1.2, 0.20)
		# Fork a curling secondary rootlet off the lower half of every root!
		var fpts: Array[Vector3] = [mid_pt]
		var frads: Array[float] = [float(sp[5]) * 0.48]
		var dir_x := signf(float(sp[3]) - float(sp[0]))
		for k in range(1, 5):
			var u := float(k) / 4.0
			var fx := mid_sx + dir_x * u * 0.58 + sin(u * PI) * 0.14
			var fy := mid_sy + (0.62 if idx % 2 == 0 else -0.62) * u
			var fp2 := _scr(fx, fy)
			fpts.append(Vector3(fp2.x, _swamp_y(fx, fy) + lerpf(0.14, -0.02, u), fp2.y))
			frads.append(float(sp[5]) * lerpf(0.42, 0.08, u))
		_append_curved_tube(st, fpts, frads, 5, 1.4, 0.16)
	st.generate_normals()
	return st.commit()


static func _make_fallen_mossy_log_mesh() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var pts: Array[Vector3] = [
		Vector3(-1.45, 0.24, -0.06), Vector3(-0.75, 0.36, 0.08), Vector3(0.00, 0.32, 0.04),
		Vector3(0.72, 0.24, -0.06), Vector3(1.48, 0.14, 0.06),
	]
	_append_curved_tube(st, pts, [0.36, 0.31, 0.27, 0.22, 0.13], 10, 1.4, 0.20)
	_append_curved_tube(st, [Vector3(-1.25, 0.28, 0.0), Vector3(-1.75, 0.48, 0.36), Vector3(-2.12, 0.06, 0.62)], [0.15, 0.10, 0.03], 6, 1.7)
	_append_curved_tube(st, [Vector3(-1.28, 0.22, -0.04), Vector3(-1.78, 0.30, -0.44), Vector3(-2.15, -0.04, -0.62)], [0.16, 0.10, 0.03], 6, 1.7)
	_append_curved_tube(st, [Vector3(0.28, 0.28, 0.0), Vector3(0.75, 0.56, 0.44), Vector3(1.18, 0.72, 0.78)], [0.11, 0.065, 0.02], 6, 1.8)
	_append_curved_tube(st, [Vector3(-0.35, 0.32, 0.04), Vector3(-0.12, 0.58, -0.46), Vector3(0.18, 0.68, -0.78)], [0.10, 0.06, 0.02], 6, 1.8)
	st.generate_normals()
	return st.commit()


static func _make_bog_boardwalk_mesh() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	# Two heavy sagging stringer beams + 6 driven wooden pilings down into the bog water!
	_append_curved_tube(st, [Vector3(-0.46, 0.02, -1.45), Vector3(-0.44, 0.04, 0.0), Vector3(-0.46, 0.02, 1.45)], [0.07, 0.07, 0.07], 6, 1.6)
	_append_curved_tube(st, [Vector3(0.46, 0.02, -1.45), Vector3(0.44, 0.04, 0.0), Vector3(0.46, 0.02, 1.45)], [0.07, 0.07, 0.07], 6, 1.6)
	for pz: float in [-1.15, 0.0, 1.15]:
		for px: float in [-0.52, 0.52]:
			_append_curved_tube(st, [Vector3(px, -0.42, pz), Vector3(px * 1.04, 0.16, pz)], [0.065, 0.055], 6, 1.6)
	for i in 12:
		var z := lerpf(-1.32, 1.32, float(i) / 11.0)
		var jx := sin(float(i) * 2.7) * 0.06
		var ty := cos(float(i) * 3.1) * 0.018
		var hw := 0.72 + 0.08 * sin(float(i) * 1.9)
		var hh := 0.042
		var hz := 0.095
		var y_top := 0.115 + ty
		var p: Array[Vector3] = [
			Vector3(-hw + jx, y_top - hh, z - hz), Vector3(hw + jx, y_top - hh - ty * 0.8, z - hz),
			Vector3(hw + jx, y_top - hh - ty * 0.8, z + hz), Vector3(-hw + jx, y_top - hh, z + hz),
			Vector3(-hw + jx, y_top, z - hz), Vector3(hw + jx, y_top - ty * 0.8, z - hz),
			Vector3(hw + jx, y_top - ty * 0.8, z + hz), Vector3(-hw + jx, y_top, z + hz),
		]
		var faces: Array = [[4, 5, 6, 7], [3, 2, 6, 7], [0, 4, 7, 3], [1, 2, 6, 5], [0, 1, 5, 4]]
		var uv_off := float(i) * 0.17
		for f: Array in faces:
			var f_uvs: Array[Vector2] = [Vector2(0.0, uv_off), Vector2(1.4, uv_off), Vector2(1.4, uv_off + 0.25), Vector2(0.0, uv_off + 0.25)]
			for k: int in [0, 1, 2, 0, 2, 3]:
				st.set_uv(f_uvs[k])
				st.add_vertex(p[f[k]])
	st.generate_normals()
	return st.commit()


static func _place_blair_witch_rack(root: Node3D, origin: Vector3, yaw: float, wood_mat: Material) -> Dictionary:
	var cloth_mat := _bog_wood_material(Color(0.36, 0.05, 0.05), 0.0, Vector3(0.11, 0.035, 0.032), false)
	var holder := Node3D.new()
	holder.name = "BlairWitchTimberRack"
	holder.position = origin
	holder.rotation = Vector3(0.0, yaw, 0.0)
	root.add_child(holder)

	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	_append_curved_tube(st, [Vector3(-1.05, -0.15, 0.0), Vector3(-0.98, 0.78, 0.04), Vector3(-0.92, 1.62, 0.06)], [0.062, 0.052, 0.042], 6, 1.5)
	_append_curved_tube(st, [Vector3(1.02, -0.15, 0.0), Vector3(1.06, 0.82, -0.03), Vector3(1.10, 1.72, -0.05)], [0.058, 0.050, 0.040], 6, 1.5)
	_append_curved_tube(st, [Vector3(-1.26, 1.44, 0.06), Vector3(0.02, 1.52, 0.01), Vector3(1.28, 1.58, -0.05)], [0.042, 0.046, 0.038], 6, 1.5)
	_append_curved_tube(st, [Vector3(-0.96, 0.78, 0.03), Vector3(-0.44, 1.46, 0.04)], [0.028, 0.024], 5, 1.6)
	_append_curved_tube(st, [Vector3(1.06, 0.84, -0.03), Vector3(0.54, 1.54, -0.03)], [0.028, 0.024], 5, 1.6)
	st.generate_normals()
	var frame_mi := MeshInstance3D.new()
	frame_mi.mesh = st.commit()
	frame_mi.material_override = wood_mat
	frame_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	holder.add_child(frame_mi)

	# Shredded, notched tattered dark-burgundy witch-cloth strips (NOT neat flat rectangles!).
	var cst := SurfaceTool.new()
	cst.begin(Mesh.PRIMITIVE_TRIANGLES)
	for strip: Array in [[-0.32, 0.68, 0.065], [-0.21, 0.48, 0.042], [0.40, 0.56, 0.060], [0.50, 0.38, 0.038]]:
		var cx: float = float(strip[0])
		var drop: float = float(strip[1])
		var w: float = float(strip[2])
		var top_y := lerpf(1.44, 1.58, (cx + 1.26) / 2.54)
		var mid_y := top_y - drop * 0.52
		var bot_y := top_y - drop
		var t0 := Vector3(cx - w, top_y, 0.05)
		var t1 := Vector3(cx + w, top_y, 0.05)
		var m0 := Vector3(cx - w * 0.82, mid_y, 0.09)
		var m1 := Vector3(cx + w * 0.72, mid_y, 0.08)
		var tip := Vector3(cx - w * 0.15, bot_y, 0.13)
		for v: Vector3 in [t0, t1, m1, t0, m1, m0, m0, m1, tip, t0, m1, t1, t0, m0, m1, m0, tip, m1]:
			cst.set_uv(Vector2(0.5, 0.5))
			cst.add_vertex(v)
	cst.generate_normals()
	var cloth_mi := MeshInstance3D.new()
	cloth_mi.mesh = cst.commit()
	cloth_mi.material_override = cloth_mat
	cloth_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	holder.add_child(cloth_mi)

	var charms: Array = [
		[_make_twig_star_mesh(), -0.68, 0.56],
		[_make_twig_wheel_mesh(), 0.06, 0.58],
		[_make_twig_effigy_mesh(), 0.78, 0.48],
	]
	var swayers: Array[Dictionary] = []
	var tris := _mesh_tris(frame_mi.mesh) + _mesh_tris(cloth_mi.mesh)
	var draws := 2
	for idx in charms.size():
		var ch: Array = charms[idx]
		var hx: float = float(ch[1])
		var top_y := lerpf(1.44, 1.58, (hx + 1.26) / 2.54)
		var sc: float = float(ch[2])
		var cm: Mesh = ch[0]
		var mi := MeshInstance3D.new()
		mi.name = "RackCharm_%d" % idx
		mi.mesh = cm
		mi.position = Vector3(hx, top_y - 0.52 * sc - 0.12, 0.02)
		mi.rotation = Vector3(0.0, float(idx - 1) * 0.35, 0.0)
		mi.scale = Vector3.ONE * sc
		mi.material_override = wood_mat
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		holder.add_child(mi)
		tris += _mesh_tris(cm)
		draws += 1
		swayers.append({"node": mi, "base_ry": mi.rotation.y, "base_rz": 0.0, "phase": float(idx) * 2.1})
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


## Ground-hugging sculpted gnarled leafless ancient desert root-tree: every surface root samples _oasis_y()
## and writhes organically across the sand & boulders, topped by dense twisted multi-forked dead desert limbs!
static func _make_desert_dead_tree_world_mesh(base_sx: float, base_sy: float) -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = 409
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var o2 := _scr(base_sx, base_sy)
	var oy := _oasis_y(base_sx, base_sy)
	var origin := Vector3(o2.x, oy - 0.05, o2.y)

	# Deeply fluted, organically curving thick gnarled desert trunk (12 smooth spline steps!)
	var trunk_pts: Array[Vector3] = []
	var trunk_rads: Array[float] = []
	for i in 12:
		var t := float(i) / 11.0
		var swirl_x := sin(t * PI * 1.4) * 0.28 + t * 0.18
		var swirl_z := cos(t * PI * 1.1) * 0.16 - 0.16
		trunk_pts.append(origin + Vector3(swirl_x, lerpf(-0.08, 1.98, t), swirl_z))
		trunk_rads.append(lerpf(0.36, 0.075, pow(t, 0.72)))
	_append_curved_tube(st, trunk_pts, trunk_rads, 10, 1.5, 0.22)

	# 10 asymmetric, heavily gnarled curling surface roots sprawling organically around boulders & crimson sand!
	for i in 10:
		var a := TAU * float(i) / 10.0 + rng.randf_range(-0.34, 0.34)
		var len_r := rng.randf_range(0.75, 1.95)
		var r0 := rng.randf_range(0.085, 0.165)
		var rpts: Array[Vector3] = []
		var rrads: Array[float] = []
		var curl := rng.randf_range(0.45, 0.85) * (1.0 if i % 2 == 0 else -1.0)
		var fork_pt := Vector3.ZERO
		var fork_sx := base_sx
		var fork_sy := base_sy
		var fork_ang := a
		for k in 11:
			var t := float(k) / 10.0
			var cur_a := a + curl * pow(t, 1.35) + sin(t * PI * 2.4 + float(i)) * 0.22
			var dist := 0.15 + t * len_r
			var sx := base_sx + cos(cur_a) * dist
			var sy := base_sy + sin(cur_a) * dist
			var p2 := _scr(sx, sy)
			var gy := _oasis_y(sx, sy)
			var lift := lerpf(0.34, -0.04, pow(t, 0.50)) + sin(t * PI * 2.5 + float(i)) * 0.055 * (1.0 - t)
			var wp := Vector3(p2.x, gy + lift, p2.y)
			rpts.append(wp)
			rrads.append(r0 * lerpf(1.0, 0.12, pow(t, 0.80)))
			if k == 4:
				fork_pt = wp
				fork_sx = sx
				fork_sy = sy
				fork_ang = cur_a + (0.62 if i % 2 == 0 else -0.62)
		_append_curved_tube(st, rpts, rrads, 6, 1.5, 0.22)

		if i % 2 == 0:
			var fpts: Array[Vector3] = [fork_pt]
			var frads: Array[float] = [r0 * 0.45]
			for k in range(1, 6):
				var t := float(k) / 5.0
				var ca := fork_ang + sin(t * PI) * 0.45
				var sx := fork_sx + cos(ca) * t * 0.82
				var sy := fork_sy + sin(ca) * t * 0.82
				var p2 := _scr(sx, sy)
				fpts.append(Vector3(p2.x, _oasis_y(sx, sy) + lerpf(0.08, -0.04, t), p2.y))
				frads.append(r0 * lerpf(0.42, 0.07, t))
			_append_curved_tube(st, fpts, frads, 5, 1.6, 0.18)

	# 7 wide-spreading wind-tortured leafless desert limbs + 18 crooked secondary twigs (top-left & bottom-right ref!).
	var limb_specs: Array = [
		[4, Vector3(1.15, 0.42, 0.45), 1.65, 0.120],
		[5, Vector3(-1.05, 0.48, 0.38), 1.55, 0.110],
		[6, Vector3(-0.48, 0.58, -0.95), 1.52, 0.100],
		[7, Vector3(0.92, 0.55, -0.68), 1.48, 0.095],
		[8, Vector3(0.42, 0.72, 0.82), 1.35, 0.085],
		[9, Vector3(-0.82, 0.72, -0.28), 1.28, 0.078],
		[11, Vector3(0.48, 0.82, 0.25), 1.18, 0.070],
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
		for s in 8:
			var t := float(s) / 7.0
			lpts.append(cur)
			lrads.append(r0 * lerpf(1.0, 0.14, pow(t, 0.82)))
			if s == 3 or s == 5:
				# Spawn crooked forked desert twig!
				var td := (d + Vector3(rng.randf_range(-0.75, 0.75), rng.randf_range(0.15, 0.75), rng.randf_range(-0.75, 0.75))).normalized()
				var tpts: Array[Vector3] = [cur]
				var trads: Array[float] = [r0 * lerpf(0.65, 0.35, t)]
				var tp := cur
				for ts in range(1, 5):
					td = (td + Vector3(rng.randf_range(-0.4, 0.4), 0.25, rng.randf_range(-0.4, 0.4))).normalized()
					tp += td * (length * 0.16)
					tpts.append(tp)
					trads.append(trads[0] * lerpf(1.0, 0.12, float(ts) / 4.0))
				_append_curved_tube(st, tpts, trads, 4, 2.2, 0.12)
			d = (d + Vector3(rng.randf_range(-0.32, 0.32), rng.randf_range(0.05, 0.28), rng.randf_range(-0.32, 0.32))).normalized()
			cur += d * (length / 7.0)
		_append_curved_tube(st, lpts, lrads, 6, 1.8, 0.16)

	st.generate_normals()
	return st.commit()


## Builds a realistic collapsed ancient beast ribcage half-buried in desert canyon sand (bottom-left ref panel!).
static func _make_bleached_ribcage_mesh() -> ArrayMesh:
	if _mesh_cache.has("oasis_ribcage_v10"):
		return _mesh_cache["oasis_ribcage_v10"]
	var rng := RandomNumberGenerator.new()
	rng.seed = 905
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var spine: Array[Vector3] = []
	var srads: Array[float] = []
	for i in 10:
		var t := float(i) / 9.0
		spine.append(Vector3(lerpf(-0.96, 0.92, t), 0.05 + 0.09 * sin(t * PI), sin(t * PI * 1.15) * 0.28))
		srads.append(lerpf(0.076, 0.042, t))
	_append_curved_tube(st, spine, srads, 7, 1.6, 0.08)

	# 8 asymmetric weathered ribs (some broken/shorter, varied curve & tilt — authentic collapsed beast skeleton!).
	for i in 8:
		var t := float(i) / 7.0
		var x := lerpf(-0.78, 0.66, t) + rng.randf_range(-0.04, 0.04)
		var span := lerpf(0.88, 0.44, absf(t - 0.32))
		var arch_h := lerpf(0.76, 0.36, absf(t - 0.32))
		for sgn: float in [-1.0, 1.0]:
			var broken := (i == 2 and sgn > 0.0) or (i == 5 and sgn < 0.0)
			var max_ang := PI * (0.52 if broken else rng.randf_range(0.82, 0.96))
			var twist := rng.randf_range(-0.14, 0.14)
			var rpts: Array[Vector3] = []
			var rrads: Array[float] = []
			for k in 9:
				var u := float(k) / 8.0
				var ang := lerpf(0.04, max_ang, u)
				var ry := sin(ang) * arch_h * (0.88 if sgn < 0.0 else 1.05) + 0.06 * (1.0 - u)
				var rz := (0.06 + sgn * (1.0 - cos(ang)) * 0.60 * span)
				var rx := x + u * (0.18 + twist) + sin(u * PI) * 0.06
				rpts.append(Vector3(rx, ry, rz))
				rrads.append(lerpf(0.056, 0.017, pow(u, 0.85)))
			_append_curved_tube(st, rpts, rrads, 6, 1.8, 0.06)
	# Two fallen detached broken ribs lying half-buried in the sand beside the ribcage!
	_append_curved_tube(st, [Vector3(0.45, 0.03, 0.78), Vector3(0.75, 0.12, 0.96), Vector3(1.06, 0.02, 0.82)], [0.038, 0.030, 0.014], 5, 1.8, 0.05)
	_append_curved_tube(st, [Vector3(-0.62, 0.03, 0.72), Vector3(-0.34, 0.10, 0.95), Vector3(-0.08, 0.02, 0.86)], [0.034, 0.026, 0.014], 5, 1.8, 0.05)
	st.generate_normals()
	var m := st.commit()
	_mesh_cache["oasis_ribcage_v10"] = m
	return m


## Builds gnarled, crooked dry desert canyon thorn-scrub bushes (woody branching twigs, ZERO diamond confetti!).
static func _make_desert_scrub_mesh() -> ArrayMesh:
	if _mesh_cache.has("oasis_desert_scrub_v9"):
		return _mesh_cache["oasis_desert_scrub_v9"]
	var rng := RandomNumberGenerator.new()
	rng.seed = 813
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	# Organic crooked branching woody desert sage/thorn scrub (NOT symmetrical spiky sea-urchins!)
	for i in 8:
		var a := TAU * float(i) / 8.0 + rng.randf_range(-0.45, 0.45)
		var spread := rng.randf_range(0.18, 0.42)
		var h := rng.randf_range(0.24, 0.46)
		var p0 := Vector3(cos(a) * 0.06, -0.04, sin(a) * 0.06)
		var p1 := p0 + Vector3(cos(a) * spread * 0.45, h * 0.48, sin(a) * spread * 0.45)
		var p2 := p1 + Vector3(cos(a + rng.randf_range(-0.9, 0.9)) * spread * 0.55, h * 0.42, sin(a + rng.randf_range(-0.9, 0.9)) * spread * 0.55)
		_append_curved_tube(st, [p0, p1, p2], [0.026, 0.016, 0.006], 4, 1.6, 0.14)
		for f_i in 2:
			var fa := a + rng.randf_range(-1.1, 1.1)
			var f_base := p1 if f_i == 0 else p1.lerp(p2, 0.55)
			var f_end := f_base + Vector3(cos(fa) * 0.20, rng.randf_range(0.10, 0.24), sin(fa) * 0.20)
			_append_curved_tube(st, [f_base, f_end], [0.012, 0.004], 4, 1.6, 0.12)
	st.generate_normals()
	var m := st.commit()
	_mesh_cache["oasis_desert_scrub_v9"] = m
	return m


## Smooth curved overhead canyon-rim shadow casters (leaving a golden sunlight bay catching the gnarled desert tree!).
static func _make_canyon_overhang_shadows() -> MeshInstance3D:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var segs := 18
	for side_idx in 2:
		var is_left := side_idx == 0
		for i in segs:
			var sy0 := lerpf(-12.5, 13.5, float(i) / float(segs))
			var sy1 := lerpf(-12.5, 13.5, float(i + 1) / float(segs))
			var wave0 := 0.55 * sin(sy0 * 0.36 + (0.4 if is_left else 1.8)) + 0.22 * cos(sy0 * 0.78)
			var wave1 := 0.55 * sin(sy1 * 0.36 + (0.4 if is_left else 1.8)) + 0.22 * cos(sy1 * 0.78)
			# Carve a natural warm sunlight bay around sy = -2.4 on the left rim so sunlight rakes across the gnarled tree & boulders!
			var bay0 := -0.75 * exp(-pow((sy0 + 2.4) / 2.2, 2.0)) if is_left else 0.0
			var bay1 := -0.75 * exp(-pow((sy1 + 2.4) / 2.2, 2.0)) if is_left else 0.0
			var inner0 := (-6.15 if is_left else -2.15) + wave0 + bay0
			var inner1 := (-6.15 if is_left else -2.15) + wave1 + bay1
			var outer := -14.0 if is_left else 6.0
			var p00 := _scr(outer, sy0)
			var p10 := _scr(inner0, sy0)
			var p11 := _scr(inner1, sy1)
			var p01 := _scr(outer, sy1)
			var v00 := Vector3(p00.x, 5.8, p00.y)
			var v10 := Vector3(p10.x, 5.8, p10.y)
			var v11 := Vector3(p11.x, 5.8, p11.y)
			var v01 := Vector3(p01.x, 5.8, p01.y)
			# Double-sided slab so shadow casts cleanly regardless of winding!
			for v: Vector3 in [v00, v10, v11, v00, v11, v01, v00, v11, v10, v00, v01, v11]:
				st.add_vertex(v)
	st.generate_normals()
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	return mi


# --- Reusable Piece Loading, MultiMesh Batching & Materials ----------------------------------------------------------

static func _load_piece_mesh(pid: String, is_kit: bool) -> Mesh:
	var key := ("kit:" if is_kit else "piece:") + pid
	if _mesh_cache.has(key):
		return _mesh_cache[key] as Mesh
	var path := (KIT_DIR if is_kit else PIECE_DIR) + pid + ".glb"
	var m: Mesh = null
	if not is_kit:
		m = Pieces3D.mesh_of(pid, int(Pieces3D.lighter()))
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


static func _bog_wood_material(tint: Color, moss_amt: float, amb: Vector3, sunlit: bool) -> ShaderMaterial:
	var key := "bwood9_%s_%.2f_%d" % [tint.to_html(false), moss_amt, 1 if sunlit else 0]
	if _mat_cache.has(key):
		return _mat_cache[key]
	var m := ShaderMaterial.new()
	m.shader = SHADER_BOG_WOOD
	if ResourceLoader.exists(PIECE_DIR + "mk_grain.png"):
		m.set_shader_parameter("grain_tex", load(PIECE_DIR + "mk_grain.png"))
	m.set_shader_parameter("wood_tint", tint)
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
