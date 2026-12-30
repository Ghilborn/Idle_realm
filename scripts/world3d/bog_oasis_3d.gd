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
const SHADER_OASIS_TREE := preload("res://shaders/world3d/oasis_dead_tree.gdshader")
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


# --- Sculpted Height & Mask Functions: Swamp Cave v21 (Wide Playable Hallway!) ----------------------------------------

static func _swamp_path_cx(sy: float) -> float:
	return 0.62 * sin(sy * 0.24 + 0.45) - 0.07 * sy


static func _swamp_cove_depth(sx: float, sy: float) -> float:
	var d := Vector2((sx - 2.95) / 1.65, (sy - 3.95) / 3.15).length()
	var wob := 0.15 * sin(sy * 1.35 + 0.6) + 0.10 * cos(sx * 1.9 - sy * 0.8)
	return clampf(1.0 - smoothstep(0.32, 1.08, d + wob), 0.0, 1.0)


static func _swamp_surface(sx: float, sy: float) -> Dictionary:
	var cx := _swamp_path_cx(sy)
	var dist := absf(sx - cx)
	var wob := 0.32 * sin(sy * 0.72 + 1.1) + 0.20 * cos(sy * 1.45 - sx * 0.6)
	# Wide playable dungeon cavern hallway (~5.0 units walkable mud floor between mossy banks!)
	var bank := clampf(smoothstep(2.35, 4.15, dist + wob), 0.0, 1.0)
	var cove := _swamp_cove_depth(sx, sy)
	var bank_eff := bank * (1.0 - smoothstep(0.05, 0.45, cove))
	var roll := 0.042 * sin(sx * 1.1 + sy * 0.75) + 0.025 * cos(sx * 1.9 - sy * 1.2)
	var h := 0.28 + roll + bank_eff * bank_eff * 0.92 - cove * 0.22
	if cove > 0.28:
		h = lerpf(h, 0.08, smoothstep(0.28, 0.65, cove))
	var damp := clampf(0.5 + 0.5 * sin(sx * 1.4 - sy * 0.85 + 0.7) - bank_eff * 0.6, 0.0, 1.0)
	return {"h": h, "bank": bank_eff, "water": cove, "damp": damp}


static func _swamp_y(sx: float, sy: float) -> float:
	return float(_swamp_surface(sx, sy).h)


# --- Sculpted Height & Mask Functions: Corrupted Oasis v21 (Wide Open Desert Canyon Arena — Rebuilt from Scratch!) ---

static func _oasis_path_cx(sy: float) -> float:
	# Gentle diagonal canyon sweeping from upper-left sunlit pass to lower-right open basin (matches ALL 5 ref panels!).
	return 0.48 * sin(sy * 0.20 - 0.35) + 0.14 * sy


static func _oasis_corrupt_weight(sx: float, sy: float) -> float:
	# Organic dried-blood & wine-burgundy corruption pools fanning around the gnarled dead tree boulder mound (Top-Left ref!)
	# and cradling every shadowed Desert Mountain crystal alcove — leaving the wide sunlit central arena golden sand!
	var cx := _oasis_path_cx(sy)
	var dist := absf(sx - cx)
	var pockets: Array = [
		[Vector2(-2.15, -2.15), 3.35, 3.25, 1.18],  # Signature broad dried-blood stain fanning from the gnarled dead tree (Top-Left ref!)
		[Vector2(3.65, -2.65), 2.35, 2.55, 1.06],   # Deep crimson corruption under upper-right Desert Mountain overhang & crystals
		[Vector2(3.85, 2.35), 2.25, 2.45, 1.04],    # Mid-right Desert Mountain stalagmite & crystal hollow
		[Vector2(-3.45, 3.95), 2.35, 2.55, 1.04],   # Mid-left beast ribcage & dark ruby crystal hollow
		[Vector2(2.85, -7.25), 2.15, 2.35, 0.98],   # Far upper-right canyon alcove
		[Vector2(-3.85, 8.25), 2.15, 2.25, 0.94],   # Lower-left foreground ruby alcove
		[Vector2(3.45, 7.65), 2.05, 2.20, 0.94],    # Lower-right foreground ruby alcove
	]
	var w := 0.0
	for pk: Array in pockets:
		var c: Vector2 = pk[0]
		var d := Vector2((sx - c.x) / float(pk[1]), (sy - c.y) / float(pk[2])).length()
		var wob := 0.34 * sin(sx * 1.55 + sy * 1.35) + 0.24 * cos(sx * 2.8 - sy * 2.0)
		w = maxf(w, clampf(1.0 - smoothstep(0.14, 0.98, d + wob), 0.0, 1.0) * float(pk[3]))
	var arena_clear := smoothstep(0.65, 1.85, dist + 0.32 * sin(sy * 0.78 + 0.6))
	return clampf(w * lerpf(0.16, 1.0, arena_clear), 0.0, 1.0)


static func _oasis_surface(sx: float, sy: float) -> Dictionary:
	var cx := _oasis_path_cx(sy)
	var dist := absf(sx - cx)
	var wob := 0.34 * sin(sy * 0.62 + 0.8) + 0.20 * cos(sy * 1.25 + sx * 0.6)
	# WIDE OPEN BOWED DESERT OASIS BASIN (~8.8 units wide in center, tapering gracefully at far upper canyon pass!)
	var basin_bow := 1.15 * exp(-pow((sy - 1.0) / 7.5, 2.0))
	var bank := clampf(smoothstep(3.85 + basin_bow, 6.45 + basin_bow, dist + wob), 0.0, 1.0)
	var dune := 0.072 * sin(sx * 0.82 - sy * 0.45 + sin(sy * 0.35) * 0.8) + 0.036 * cos(sx * 1.55 + sy * 0.75)
	var tree_mound := 0.26 * clampf(1.0 - Vector2((sx + 2.35) / 2.15, (sy + 2.45) / 2.15).length(), 0.0, 1.0)
	var h := 0.32 + dune + bank * bank * 0.96 + tree_mound
	var corrupt := _oasis_corrupt_weight(sx, sy)
	return {"h": h, "bank": bank, "corrupt": corrupt}


static func _oasis_y(sx: float, sy: float) -> float:
	return float(_oasis_surface(sx, sy).h)


static func _swamp_contact_ao(sx: float, sy: float) -> float:
	var occluders: Array = [
		[Vector2(-4.15, -6.8), 1.65], [Vector2(-4.05, -3.6), 1.55], [Vector2(-4.15, -0.4), 1.60],
		[Vector2(-4.05, 2.8), 1.55], [Vector2(-4.15, 6.2), 1.60], [Vector2(-3.65, 9.6), 1.65],
		[Vector2(4.25, -7.0), 1.65], [Vector2(4.30, -4.0), 1.55], [Vector2(4.35, -1.2), 1.55],
		[Vector2(4.30, 1.4), 1.50], [Vector2(4.40, 7.2), 1.65], [Vector2(3.75, 10.2), 1.65],
		[Vector2(-2.35, 4.25), 1.35], [Vector2(-3.05, -4.65), 1.15], [Vector2(3.15, -5.05), 1.15],
		[Vector2(3.35, -0.85), 1.10], [Vector2(-3.15, 5.45), 1.10],
	]
	var ao := 1.0
	for oc: Array in occluders:
		var c: Vector2 = oc[0]
		var r: float = float(oc[1])
		var d := Vector2(sx - c.x, sy - c.y).length()
		if d < r:
			ao *= lerpf(0.46, 1.0, smoothstep(0.15, 1.0, d / r))
	return clampf(ao, 0.34, 1.0)


static func _oasis_contact_ao(sx: float, sy: float) -> float:
	# Soft grounded contact-AO beneath dead-tree boulder mound, open-arena rock islands, ribcage & mesa ledges!
	var occluders: Array = [
		[Vector2(-2.05, -2.55), 1.85], [Vector2(-2.95, -2.85), 1.55], [Vector2(-1.45, -3.55), 1.35],
		[Vector2(4.25, -3.65), 2.15], [Vector2(4.35, -1.25), 1.95], [Vector2(3.85, 2.35), 1.75],
		[Vector2(-3.10, 3.35), 1.45], [Vector2(-4.15, 4.95), 1.65],
		# Open-arena sunlit boulder islands!
		[Vector2(1.55, 4.15), 1.30], [Vector2(-0.45, 7.15), 1.35], [Vector2(2.45, 0.75), 1.20],
		[Vector2(-2.05, 0.45), 1.10], [Vector2(1.75, 8.65), 1.25],
	]
	var ao := 1.0
	for oc: Array in occluders:
		var c: Vector2 = oc[0]
		var r: float = float(oc[1])
		var d := Vector2(sx - c.x, sy - c.y).length()
		if d < r:
			ao *= lerpf(0.48, 1.0, smoothstep(0.18, 1.0, d / r))
	return clampf(ao, 0.36, 1.0)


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

	var shrine_2d := _scr(-2.88, 1.45)
	var shroom_green_2d := _scr(-3.05, -4.65)
	var shroom_teal_2d := _scr(3.15, -5.05)
	var shroom_purp_a_2d := _scr(3.35, -0.75)
	var shroom_purp_b_2d := _scr(-3.08, 5.45)

	if _live:
		# 1. Bespoke 96x96 Wide Sculpted Winding Swamp Gorge Terrain with 4K analytical bump mud & dark bog cove!
		var floor_mi := _build_sculpted_terrain(96, 11.2, 19.2, func(sx: float, sy: float) -> Dictionary:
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

		# 2. Enclosing Sculpted Dark Wet Charcoal-Slate Cavern Cliffs pulled WIDE OUT (wide playable dungeon hallway!).
		var moss_rock_mat := _bog_moss_rock_material()
		var bog_candles_mat := _atlas_tinted_mat("cr_furnish", Color(0.98, 0.86, 0.64), 0.14, Vector3(0.08, 0.07, 0.05), Vector3(0.45, 0.24, 0.07))
		var bog_bones_mat := _atlas_tinted_mat("cr_stubs", Color(0.76, 0.70, 0.60), 0.32, Vector3(0.09, 0.10, 0.10), Vector3.ZERO)

		var rock_specs: Array = []
		# Sculpted Back-Top Cavern Arch filling the wide far tunnel mouth cleanly!
		for bk: Array in [
			["mk_buttress_b", -4.8, -10.8, -0.50, 22, Vector3(0.74, 0.78, 0.66)],
			["mk_outcrop_a", -2.2, -11.6, -0.45, 48, Vector3(1.12, 1.28, 0.98)],
			["mk_outcrop_a", 1.5, -12.0, -0.48, -18, Vector3(1.14, 1.26, 1.00)],
			["mk_buttress_a", 4.2, -11.2, -0.50, -38, Vector3(0.74, 0.76, 0.66)],
			["mk_outcrop_a", 5.8, -9.8, -0.48, -58, Vector3(1.08, 1.20, 0.96)],
		]:
			var p2 := _scr(float(bk[1]), float(bk[2]))
			rock_specs.append([bk[0], false, Vector3(p2.x, _swamp_y(float(bk[1]), float(bk[2])) + float(bk[3]), p2.y), Vector3(0, float(bk[4]), 0), bk[5], moss_rock_mat])

		# Outer Left & Right Dark Cavern Cliff Flanks pushed wide out to sx = +-5.9..6.4!
		for lf: Array in [
			["mk_outcrop_a", -6.00, -7.8, -0.48, 36, Vector3(1.02, 1.15, 0.92)],
			["mk_buttress_b", -6.15, -3.6, -0.55, 52, Vector3(0.64, 0.68, 0.56)],
			["mk_outcrop_a", -5.95, 0.6, -0.48, 30, Vector3(1.02, 1.12, 0.92)],
			["mk_buttress_a", -6.20, 4.6, -0.52, 64, Vector3(0.64, 0.64, 0.56)],
			["mk_outcrop_a", -5.85, 8.6, -0.48, 42, Vector3(1.02, 1.04, 0.92)],
			["mk_outcrop_a", -5.25, 12.6, -0.50, 28, Vector3(1.00, 0.94, 0.90)],
		]:
			var p2 := _scr(float(lf[1]), float(lf[2]))
			rock_specs.append([lf[0], false, Vector3(p2.x, _swamp_y(float(lf[1]), float(lf[2])) + float(lf[3]), p2.y), Vector3(0, float(lf[4]), 0), lf[5], moss_rock_mat])

		for rf: Array in [
			["mk_outcrop_a", 6.05, -7.6, -0.48, -42, Vector3(1.04, 1.15, 0.94)],
			["mk_buttress_b", 6.20, -3.4, -0.55, -56, Vector3(0.64, 0.66, 0.56)],
			["mk_outcrop_a", 6.10, 0.8, -0.48, -34, Vector3(1.02, 1.08, 0.92)],
			["mk_buttress_a", 6.35, 5.0, -0.55, -62, Vector3(0.64, 0.62, 0.56)],
			["mk_outcrop_a", 5.95, 9.2, -0.48, -38, Vector3(1.04, 1.00, 0.94)],
			["mk_outcrop_a", 5.05, 13.2, -0.52, -24, Vector3(1.00, 0.90, 0.90)],
		]:
			var p2 := _scr(float(rf[1]), float(rf[2]))
			rock_specs.append([rf[0], false, Vector3(p2.x, _swamp_y(float(rf[1]), float(rf[2])) + float(rf[3]), p2.y), Vector3(0, float(rf[4]), 0), rf[5], moss_rock_mat])

		# 32 Medium Tiered Bank Boulders & Mossy Ledges framing the wide ~5.0-unit mud hallway!
		for bd: Array in [
			["mk_boulder_a", -4.15, -6.8, -0.14, 24, Vector3(0.82, 0.66, 0.82)],
			["mk_boulder_b", -4.05, -3.6, -0.12, -38, Vector3(0.76, 0.60, 0.76)],
			["mk_boulder_c", -4.15, -0.4, -0.14, 52, Vector3(0.80, 0.64, 0.78)],
			["mk_boulder_a", -4.05, 2.8, -0.14, -22, Vector3(0.78, 0.60, 0.78)],
			["mk_boulder_d", -4.15, 6.2, -0.14, 68, Vector3(0.80, 0.64, 0.80)],
			["mk_boulder_b", -3.65, 9.6, -0.14, -44, Vector3(0.88, 0.68, 0.86)],
			["mk_boulder_c", -2.95, 12.2, -0.16, 32, Vector3(0.84, 0.64, 0.84)],
			["mk_boulder_c", 4.25, -7.0, -0.14, -28, Vector3(0.82, 0.66, 0.82)],
			["mk_boulder_a", 4.30, -4.0, -0.12, 46, Vector3(0.76, 0.62, 0.76)],
			["mk_boulder_b", 4.35, -1.2, -0.14, -64, Vector3(0.78, 0.62, 0.78)],
			["mk_boulder_d", 4.30, 1.4, -0.14, 34, Vector3(0.74, 0.56, 0.74)],
			["mk_boulder_c", 4.40, 7.2, -0.14, -36, Vector3(0.82, 0.64, 0.80)],
			["mk_boulder_a", 3.75, 10.2, -0.14, 54, Vector3(0.90, 0.68, 0.88)],
			["mk_boulder_b", 3.05, 12.6, -0.16, -24, Vector3(0.84, 0.62, 0.84)],
			["mk_boulder_d", -2.95, -4.1, -0.08, 18, Vector3(0.56, 0.40, 0.56)],
			["mk_boulder_d", 2.98, -4.5, -0.08, -42, Vector3(0.54, 0.38, 0.54)],
			["mk_boulder_d", -2.85, 2.0, -0.08, 62, Vector3(0.54, 0.40, 0.54)],
			["mk_boulder_d", 2.35, 1.6, -0.08, -24, Vector3(0.50, 0.36, 0.50)],
			["mk_boulder_d", -2.65, 7.4, -0.08, 36, Vector3(0.58, 0.42, 0.58)],
			["mk_boulder_b", -0.85, -11.4, -0.18, 26, Vector3(0.76, 0.48, 0.76)],
			["mk_boulder_a", 0.45, -11.8, -0.22, -48, Vector3(0.84, 0.50, 0.84)],
			["mk_boulder_d", -3.15, 1.55, -0.10, 20, Vector3(0.48, 0.38, 0.48)],
			["mk_boulder_c", 1.95, 8.25, -0.10, -40, Vector3(0.54, 0.40, 0.54)],
			# Subtle mossy bank rocks framing the wide mud trail edges (leaving center spacious for Hero!)
			["mk_boulder_c", -2.25, -6.25, -0.14, 38, Vector3(0.52, 0.34, 0.48)],
			["mk_boulder_d", 2.35, -3.55, -0.10, -28, Vector3(0.50, 0.32, 0.48)],
			["mk_boulder_b", 2.15, 2.45, -0.18, -18, Vector3(0.44, 0.28, 0.42)],
			["mk_boulder_a", -1.45, -10.2, -0.16, 42, Vector3(0.74, 0.50, 0.68)],
			["mk_boulder_c", 1.65, -9.9, -0.16, -54, Vector3(0.72, 0.48, 0.66)],
		]:
			var p2 := _scr(float(bd[1]), float(bd[2]))
			rock_specs.append([bd[0], false, Vector3(p2.x, _swamp_y(float(bd[1]), float(bd[2])) + float(bd[3]), p2.y), Vector3(0, float(bd[4]), 0), bd[5], moss_rock_mat])

		# 74 Small Scattered Mossy Bank Stones & Half-Buried Cobbles grounding the wider mud-to-wall borders!
		var s_rng := RandomNumberGenerator.new()
		s_rng.seed = seed_val * 97 + 13
		for i in 74:
			var side_s := -1.0 if (i % 2 == 0) else 1.0
			var sy := lerpf(-10.2, 11.4, float(i) / 73.0) + s_rng.randf_range(-0.45, 0.45)
			var cx := _swamp_path_cx(sy)
			var is_path_pebble := (i % 4 == 0)
			var sx := cx + side_s * (s_rng.randf_range(1.45, 2.45) if is_path_pebble else s_rng.randf_range(2.35, 3.85))
			if _swamp_cove_depth(sx, sy) > 0.22:
				continue
			var p2 := _scr(sx, sy)
			var pid: String = ["mk_boulder_d", "mk_boulder_a", "mk_boulder_b"][i % 3]
			var s_sc := s_rng.randf_range(0.12, 0.24) if is_path_pebble else s_rng.randf_range(0.20, 0.38)
			rock_specs.append([pid, false, Vector3(p2.x, _swamp_y(sx, sy) - 0.08, p2.y), Vector3(s_rng.randf_range(-5, 5), s_rng.randf_range(0, 360), s_rng.randf_range(-5, 5)), Vector3(s_sc, s_sc * 0.58, s_sc), moss_rock_mat])

		# Tiny warm wax candle shrine tucked quietly into the dark left rocky niche!
		var shrine_pos := Vector3(shrine_2d.x, _swamp_y(-2.88, 1.45) + 0.02, shrine_2d.y)
		var bones_2d := _scr(-2.45, 2.15)
		rock_specs.append(["cr_candle_cluster", false, shrine_pos, Vector3(0, 26, 0), Vector3.ONE * 1.24, bog_candles_mat])
		rock_specs.append(["cr_bones", false, Vector3(bones_2d.x, _swamp_y(-2.45, 2.15) + 0.01, bones_2d.y), Vector3(0, -28, 0), Vector3.ONE * 0.92, bog_bones_mat])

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

		var twig_wood_mat := _bog_wood_material(Color(0.38, 0.31, 0.23), 0.68, Vector3(0.24, 0.27, 0.24), false, Color(0.09, 0.19, 0.065))
		var twigs_mi := MeshInstance3D.new()
		twigs_mi.name = "SwampFallenTwigs"
		twigs_mi.mesh = _make_swamp_fallen_twigs_mesh()
		twigs_mi.material_override = twig_wood_mat
		twigs_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(twigs_mi)
		tris += _mesh_tris(twigs_mi.mesh)
		draws += 1

		# 48 Lush 3D Draped Hanging Wall-Moss Curtains cascading down both wider dark cavern walls!
		var wall_moss_mi := MeshInstance3D.new()
		wall_moss_mi.name = "SwampWallMossCurtains"
		wall_moss_mi.mesh = _make_swamp_wall_moss_curtains_mesh()
		wall_moss_mi.material_override = _swamp_wall_moss_material()
		wall_moss_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(wall_moss_mi)
		tris += _mesh_tris(wall_moss_mi.mesh)
		draws += 1

		# Chunky gnarled mossy fallen hollow tree trunk jutting from the left bank (plenty of walking clearance!).
		var log_2d := _scr(-2.35, 4.35)
		var log_mi := MeshInstance3D.new()
		log_mi.name = "SwampFallenMossyLog"
		log_mi.mesh = _make_fallen_mossy_log_mesh()
		log_mi.position = Vector3(log_2d.x, _swamp_y(-2.35, 4.35) + 0.05, log_2d.y)
		log_mi.rotation = Vector3(0.0, deg_to_rad(32.0), 0.0)
		log_mi.material_override = log_wood_mat
		log_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(log_mi)
		tris += _mesh_tris(log_mi.mesh)
		draws += 1

		# 4. Wide, Heavy, Crooked Aged Timber Swamp Bridge spanning cleanly across the lower-right bog cove!
		var plank_wood_mat := _bog_wood_material(Color(0.42, 0.36, 0.29), 0.48, Vector3(0.28, 0.30, 0.28), false, Color(0.09, 0.19, 0.065))
		var rack_wood_mat := _bog_wood_material(Color(0.50, 0.41, 0.31), 0.38, Vector3(0.30, 0.32, 0.30), false)
		var bw_2d := _scr(2.25, 5.85)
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

		# 5. Authentic Blair Witch Hanging Timber Frame along the wider upper-left rocky bank + 3 upper-cave hanging charms!
		var rack_2d := _scr(-2.65, -1.35)
		var rack_pos := Vector3(rack_2d.x, _swamp_y(-2.65, -1.35) - 0.02, rack_2d.y)
		var rack_res := _place_blair_witch_rack(root, rack_pos, deg_to_rad(56.0), rack_wood_mat)
		tris += int(rack_res.tris)
		draws += int(rack_res.draws)
		swayers.append_array(rack_res.swayers)

		var hang_charm_mat := _bog_wood_material(Color(0.62, 0.52, 0.36), 0.15, Vector3(0.28, 0.34, 0.32), false)
		for hc: Array in [
			[_scr(-1.15, -7.25), 1.95, _make_twig_star_mesh(), 0.60, 0.35],
			[_scr(1.35, -7.75), 2.02, _make_twig_wheel_mesh(), 0.56, -0.45],
			[_scr(-0.12, -5.65), 1.88, _make_twig_effigy_mesh(), 0.50, 0.18],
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

		# 6. Six Dense Classic Domed Bioluminescent Toadstool Bouquets + 35 Tiny Baby Sprouts + Lush Bank Undergrowth!
		var sk_em_3 := SwampKit.glowing("shroom_3", Vector3(0.08, 1.24, 0.84), Vector3(0.07, 0.52, 0.40), 1.48, 0.16)
		var sk_cyan_1 := SwampKit.glowing("shroom_1", Vector3(0.06, 1.18, 1.28), Vector3(0.06, 0.48, 0.56), 1.48, 0.18)
		var sk_cyan_3 := SwampKit.glowing("shroom_3", Vector3(0.06, 1.20, 1.32), Vector3(0.06, 0.50, 0.58), 1.48, 0.16)
		var sk_purp_1 := SwampKit.glowing("shroom_1", Vector3(0.78, 0.16, 1.44), Vector3(0.36, 0.10, 0.64), 1.48, 0.18)
		var sk_purp_3 := SwampKit.glowing("shroom_3", Vector3(0.72, 0.14, 1.38), Vector3(0.32, 0.09, 0.60), 1.48, 0.18)
		var sk_fern := _bog_wood_material(Color(0.085, 0.165, 0.072), 0.42, Vector3(0.14, 0.20, 0.14), false)
		var sk_reeds := SwampKit.glowing("reeds", Vector3.ZERO, Vector3(0.16, 0.24, 0.12), 0.0, 0.0, 0.35)
		var sk_shrub := SwampKit.glowing("shrub", Vector3.ZERO, Vector3(0.11, 0.20, 0.11), 0.0, 0.0, 0.25)
		var sk_lily := _bog_wood_material(Color(0.20, 0.42, 0.14), 0.0, Vector3(0.24, 0.34, 0.22), false)

		var flora: Array = []
		var m_s1 := SwampKit.model("shroom_1_small")
		var m_s3 := SwampKit.model("shroom_3_small")

		var bouquets: Array = [
			[-3.05, -4.65, [
				[m_s3, sk_em_3, 0.00, 0.00, 0.96, 18], [m_s1, sk_cyan_1, 0.34, -0.34, 0.72, -42],
				[m_s3, sk_cyan_3, -0.26, 0.32, 0.58, 65], [m_s1, sk_em_3, 0.46, 0.28, 0.46, -15],
				[m_s3, sk_cyan_1, -0.16, -0.44, 0.38, 84], [m_s1, sk_cyan_3, 0.24, 0.52, 0.32, -72],
				[m_s3, sk_em_3, -0.38, -0.16, 0.34, 128], [m_s1, sk_cyan_1, 0.58, -0.12, 0.28, -108],
			]],
			[3.15, -5.05, [
				[m_s3, sk_cyan_3, 0.00, 0.00, 0.94, -24], [m_s1, sk_em_3, -0.34, 0.28, 0.72, 48],
				[m_s3, sk_cyan_1, 0.28, 0.38, 0.56, -66], [m_s1, sk_cyan_3, -0.24, -0.38, 0.44, 22],
				[m_s3, sk_em_3, 0.18, -0.48, 0.36, 110], [m_s1, sk_cyan_1, -0.50, -0.12, 0.30, -42],
				[m_s3, sk_cyan_3, -0.14, 0.52, 0.28, 76], [m_s1, sk_em_3, 0.38, -0.20, 0.24, -124],
			]],
			[3.35, -0.75, [
				[m_s3, sk_purp_3, 0.00, 0.00, 0.84, -32], [m_s1, sk_purp_1, -0.28, 0.36, 0.64, 54],
				[m_s3, sk_purp_1, 0.26, -0.32, 0.52, -78], [m_s1, sk_purp_3, -0.22, -0.42, 0.42, 16],
				[m_s3, sk_purp_1, 0.22, 0.42, 0.34, 88], [m_s1, sk_purp_3, -0.46, 0.12, 0.28, -54],
				[m_s3, sk_purp_1, -0.10, -0.56, 0.26, 142],
			]],
			[-3.08, 5.45, [
				[m_s3, sk_purp_3, 0.00, 0.00, 0.82, 36], [m_s1, sk_purp_1, 0.36, 0.24, 0.62, -44],
				[m_s3, sk_purp_1, -0.26, -0.36, 0.48, 74], [m_s1, sk_purp_3, 0.22, -0.42, 0.38, -22],
				[m_s3, sk_cyan_3, 0.62, -0.74, 0.42, 48], [m_s1, sk_cyan_1, 0.40, -0.92, 0.32, -58],
				[m_s1, sk_purp_1, -0.36, 0.30, 0.28, 114], [m_s3, sk_purp_3, 0.16, 0.46, 0.26, -84],
			]],
			[3.25, 7.25, [
				[m_s3, sk_em_3, 0.00, 0.00, 0.86, -18], [m_s1, sk_cyan_1, -0.30, 0.28, 0.62, 62],
				[m_s3, sk_purp_3, -0.56, -0.26, 0.48, -40], [m_s1, sk_purp_1, -0.26, -0.50, 0.38, 84],
				[m_s3, sk_cyan_3, 0.24, 0.40, 0.34, -72], [m_s1, sk_em_3, -0.48, 0.16, 0.28, 128],
			]],
			[-2.35, -8.25, [
				[m_s3, sk_purp_3, 0.00, 0.00, 0.66, 28], [m_s1, sk_purp_1, 0.28, 0.24, 0.48, -52],
				[m_s3, sk_purp_1, -0.24, 0.32, 0.36, 74], [m_s1, sk_cyan_1, 0.40, -0.20, 0.28, -90],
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

		# 35 Tiny Baby Glowing Mushroom Sprouts tucked along the wider mossy banks & sprouting atop the fallen mossy log!
		for bb: Array in [
			[-2.35, -3.15, sk_purp_3, 0.24, 0.0], [-2.55, -2.90, sk_purp_1, 0.19, 0.0], [2.55, -3.05, sk_cyan_1, 0.24, 0.0],
			[2.75, -2.75, sk_cyan_3, 0.20, 0.0], [-2.45, 3.25, sk_cyan_1, 0.26, 0.0], [-2.68, 3.45, sk_em_3, 0.21, 0.0],
			[1.85, 5.05, sk_purp_1, 0.24, 0.0], [1.65, 5.35, sk_purp_3, 0.19, 0.0], [-2.35, 7.65, sk_purp_3, 0.28, 0.0],
			[-2.58, 7.95, sk_purp_1, 0.22, 0.0], [2.35, 8.65, sk_cyan_3, 0.26, 0.0], [2.58, 8.95, sk_purp_1, 0.21, 0.0],
			[-1.95, -6.55, sk_cyan_1, 0.26, 0.0], [2.15, -7.25, sk_em_3, 0.28, 0.0], [3.55, 2.85, sk_cyan_3, 0.24, 0.0],
			[3.68, 3.25, sk_cyan_1, 0.19, 0.0], [-2.75, 0.15, sk_cyan_3, 0.23, 0.0], [2.88, 1.05, sk_purp_3, 0.24, 0.0],
			[-1.88, 4.15, sk_cyan_1, 0.28, 0.0], [-1.68, 4.35, sk_em_3, 0.22, 0.0], [-2.05, 4.65, sk_cyan_3, 0.26, 0.0],
			[2.25, -4.15, sk_em_3, 0.22, 0.0], [-2.28, -5.65, sk_cyan_3, 0.24, 0.0], [2.45, 0.55, sk_purp_1, 0.21, 0.0],
			[-2.32, 6.65, sk_cyan_1, 0.22, 0.0], [2.72, 6.55, sk_em_3, 0.24, 0.0],
			# Tiny jewel-like turquoise toadstools sprouting directly ON TOP of the fallen mossy hollow log!
			[-2.30, 4.32, sk_cyan_3, 0.26, 0.42], [-2.16, 4.42, sk_em_3, 0.20, 0.40], [-2.48, 4.22, sk_cyan_1, 0.18, 0.44],
			[-1.98, 4.50, sk_cyan_3, 0.17, 0.34],
			# Foreground bottom-frame jewel mushrooms tucked into the mossy bottom-left & bottom-right banks!
			[-2.25, 9.25, sk_purp_3, 0.30, 0.0], [-1.95, 9.55, sk_cyan_1, 0.24, 0.0], [-2.48, 9.85, sk_purp_1, 0.22, 0.0],
			[2.05, 9.85, sk_em_3, 0.28, 0.0], [2.35, 10.25, sk_cyan_3, 0.22, 0.0],
		]:
			var p2 := _scr(float(bb[0]), float(bb[1]))
			var m_pick := m_s3 if int(absf(float(bb[0]) * 10.0)) % 2 == 0 else m_s1
			flora.append([m_pick, bb[2], Vector3(p2.x, _swamp_y(float(bb[0]), float(bb[1])) - 0.02 + float(bb[4]), p2.y), Vector3(0, float(bb[0]) * 95.0, 0), Vector3.ONE * float(bb[3])])

		# Dense lush dark wet swamp ferns, reeds & shrubs carpeting the wider rocky banks!
		var m_fern := SwampKit.model("fern")
		for fn_sp: Array in [
			[-3.25, -3.25, 0.90, 28], [-3.45, -6.15, 0.94, -54], [-3.18, 3.05, 0.92, 64], [-3.25, 6.95, 0.96, -32],
			[3.25, -3.35, 0.92, 118], [3.45, -6.75, 0.88, 42], [3.55, 0.85, 0.90, -68], [3.25, 8.85, 0.94, 22],
			[-2.85, 8.65, 0.96, 52], [2.55, -7.85, 0.88, -42], [-2.68, -0.35, 0.80, 82], [2.75, -2.05, 0.82, -24],
			[-2.45, 4.95, 0.86, 36], [1.95, 7.35, 0.84, -58],
			[-2.15, -6.85, 0.80, 114], [2.25, -4.25, 0.82, -36], [-2.28, -2.85, 0.76, 48], [2.38, -8.35, 0.84, -82],
		]:
			var p2 := _scr(float(fn_sp[0]), float(fn_sp[1]))
			flora.append([m_fern, sk_fern, Vector3(p2.x, _swamp_y(float(fn_sp[0]), float(fn_sp[1])) - 0.02, p2.y), Vector3(0, float(fn_sp[3]), 0), Vector3.ONE * float(fn_sp[2])])

		for rd_sp: Array in [
			[1.75, 2.55, 0.86, 0, 18], [1.65, 3.95, 0.90, 1, -48], [1.88, 5.05, 0.82, 2, 62],
			[3.78, 2.45, 0.92, 1, -26], [3.82, 4.65, 0.94, 0, 44], [-2.55, -2.45, 0.80, 2, -36],
			[-2.62, 6.25, 0.86, 0, 52], [2.55, -2.55, 0.82, 1, -64], [-2.58, 3.25, 0.82, 2, 38],
			[3.42, 5.45, 0.84, 0, -18], [-2.45, 8.35, 0.86, 1, 44], [2.38, -6.35, 0.82, 2, -52],
			[-2.05, -6.30, 0.80, 1, 24], [2.15, -3.85, 0.84, 0, -42], [-2.18, -4.15, 0.76, 2, 74],
			[2.25, -7.65, 0.82, 1, -18], [-1.98, -8.45, 0.80, 0, 56], [2.05, 0.85, 0.78, 2, -32],
		]:
			var p2 := _scr(float(rd_sp[0]), float(rd_sp[1]))
			flora.append([SwampKit.growth("reeds", int(rd_sp[3])), sk_reeds, Vector3(p2.x, _swamp_y(float(rd_sp[0]), float(rd_sp[1])) - 0.02, p2.y), Vector3(0, float(rd_sp[4]), 0), Vector3.ONE * float(rd_sp[2])])

		for sh_sp: Array in [
			[-3.55, -7.35, 0.98, 0, 22], [3.55, -7.55, 0.96, 1, -44], [-3.45, 8.05, 1.00, 2, 58],
			[3.55, 9.25, 0.98, 0, -28], [-3.55, 0.35, 0.90, 1, 44], [3.65, -2.15, 0.92, 2, -62],
		]:
			var p2 := _scr(float(sh_sp[0]), float(sh_sp[1]))
			flora.append([SwampKit.growth("shrub", int(sh_sp[3])), sk_shrub, Vector3(p2.x, _swamp_y(float(sh_sp[0]), float(sh_sp[1])) - 0.04, p2.y), Vector3(0, float(sh_sp[4]), 0), Vector3.ONE * float(sh_sp[2])])

		# Floating lily pads resting cleanly on the wider dark mirror-like right-hand bog cove!
		for ly_sp: Array in [
			[2.85, 3.05, 1.12, 0, 24], [3.22, 4.05, 1.02, 1, -56], [2.55, 4.65, 0.92, 2, 82], [3.15, 2.45, 0.82, 0, -18],
		]:
			var p2 := _scr(float(ly_sp[0]), float(ly_sp[1]))
			flora.append([SwampKit.growth("lily", int(ly_sp[3])), sk_lily, Vector3(p2.x, 0.115, p2.y), Vector3(0, float(ly_sp[4]), 0), Vector3.ONE * float(ly_sp[2])])

		var sf_added := _place_mesh_specs(root, flora)
		tris += int(sf_added.tris)
		draws += int(sf_added.draws)

		# Soft volumetric halos around the 4 hero mushroom bouquets + faint cool-teal receding cavern depth mist at top!
		for halo: Array in [
			[-3.05, -4.65, 0.72, 1.65, Vector3(0.08, 0.54, 0.50)],
			[3.15, -5.05, 0.72, 1.65, Vector3(0.06, 0.50, 0.62)],
			[3.35, -0.75, 0.62, 1.45, Vector3(0.42, 0.14, 0.64)],
			[-3.08, 5.45, 0.62, 1.45, Vector3(0.38, 0.14, 0.60)],
			[0.15, -9.60, 2.55, 5.60, Vector3(0.04, 0.19, 0.22)],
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
		var fl := Fx3D.make("flame", shrine_pos + Vector3(0.0, 0.30, 0.0), 0.16)
		root.add_child(fl)
		flames.append({"node": fl, "power": 0.96, "dice": 0.23})
		draws += 1

		# Drifting luminous cyan & violet cave spores.
		var parts := _make_underground_particles(0.0, Color(0.14, 0.96, 0.86), Color(0.68, 0.24, 1.0), Vector3(15.0, 2.8, 15.0), 48, seed_val)
		parts.name = "BogBiolumSpores"
		parts.position = Vector3(13.0, 0.35, 13.0)
		root.add_child(parts)
		tris += 96
		draws += 1

	# 7. Wider-reach jewel-like LightGrid pools illuminating the wider hallway, hero & mossy walls!
	var lspecs: Array = [
		[shrine_2d, Color(1.0, 0.50, 0.14) * 3.1, 4.8, 0.94, "fire"],
		[shroom_green_2d, Color(0.08, 0.96, 0.46) * 3.0, 5.0, 1.02, "pulse"],
		[shroom_teal_2d, Color(0.06, 0.88, 0.98) * 3.0, 5.0, 1.02, "pulse"],
		[shroom_purp_a_2d, Color(0.60, 0.16, 1.0) * 2.8, 4.8, 0.98, "pulse"],
		[shroom_purp_b_2d, Color(0.58, 0.16, 1.0) * 2.8, 4.8, 0.98, "pulse"],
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


# --- SWAMP CAVE ENTRANCE, UP/DOWN PORTALS & REAL MULTI-ROOM LAYOUTS (S5-13) ------------------------------------------

const SWAMP_PORTAL_FLOOR_SHADER := """
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled;

uniform int mode = 10;
varying vec2 uv0;

float h21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}
float n2(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(h21(i), h21(i + vec2(1.0, 0.0)), f.x),
	           mix(h21(i + vec2(0.0, 1.0)), h21(i + vec2(1.0, 1.0)), f.x), f.y);
}

void vertex() {
	uv0 = UV;
}

void fragment() {
	if (mode == 10) {
		// Sunlit dappled mossy-swamp exterior ground extending smoothly out of the Level 1 cave mouth!
		float t_out = 1.0 - uv0.y;
		float n_big = n2(uv0 * vec2(7.0, 9.0));
		float n_fine = n2(uv0 * vec2(26.0, 32.0));
		float side_w = mix(0.36, 0.48, smoothstep(0.08, 0.62, t_out));
		float dx = abs(uv0.x - 0.5) / max(side_w, 0.01);
		float side_m = 1.0 - smoothstep(0.48, 1.0, dx + (n_big - 0.5) * 0.24);
		float in_m = smoothstep(0.02, 0.34, t_out + (n_big - 0.5) * 0.14);
		float far_fade = 1.0 - smoothstep(0.68, 0.99, t_out + (n_big - 0.5) * 0.12);
		float a = clamp(side_m * in_m * far_fade, 0.0, 1.0);
		if (a < 0.015) {
			discard;
		}
		vec3 mud_sun = vec3(0.68, 0.58, 0.38) * (0.80 + 0.34 * n_fine);
		vec3 moss_sun = vec3(0.30, 0.52, 0.18) * (0.76 + 0.38 * n_fine);
		float moss_zone = smoothstep(0.24, 0.72, t_out + dx * 0.36 + (n_big - 0.5) * 0.30);
		vec3 ground = mix(mud_sun, moss_sun, moss_zone * 0.82);
		float sun_lit = (0.78 + 0.76 * smoothstep(0.10, 0.55, t_out)) * (0.86 + 0.14 * n_fine);
		vec3 col = ground * vec3(1.12, 1.14, 0.92) * sun_lit * (1.0 - smoothstep(0.66, 1.0, t_out));
		ALBEDO = col;
		ALPHA = a;
	} else {
		// mode 5: Smooth pitch-black descending subterranean abyss fade (with faint emerald depth hint on down!)
		float jitter = (n2(uv0 * vec2(7.0, 5.0)) - 0.5) * 0.14;
		float depth_in = smoothstep(0.06, 0.68, uv0.y + jitter * (1.0 - uv0.y));
		float side_soft = smoothstep(0.0, 0.20, uv0.x) * (1.0 - smoothstep(0.80, 1.0, uv0.x));
		float a = clamp(depth_in * side_soft, 0.0, 1.0);
		if (a < 0.01) {
			discard;
		}
		float glow_c = exp(-pow((uv0.x - 0.5) * 3.2, 2.0) - pow((uv0.y - 0.62) * 3.4, 2.0));
		vec3 col = (mode == 6) ? (vec3(0.02, 0.16, 0.14) * glow_c) : vec3(0.0);
		ALBEDO = col;
		ALPHA = a;
	}
}
"""

const SWAMP_PORTAL_BEAM_SHADER := """
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_disabled;

uniform int mode = 11;
varying vec2 uv0;

float h21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}
float n2(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(h21(i), h21(i + vec2(1.0, 0.0)), f.x),
	           mix(h21(i + vec2(0.0, 1.0)), h21(i + vec2(1.0, 1.0)), f.x), f.y);
}

void vertex() {
	uv0 = UV;
}

void fragment() {
	float t_down = clamp(uv0.y, 0.0, 1.0);
	float half_w = mix(0.28, 0.48, t_down);
	float dx = abs(uv0.x - 0.5) / max(half_w, 0.01);
	float edge_x = pow(max(1.0 - smoothstep(0.06, 1.0, dx), 0.0), 2.1);
	float fade_top = smoothstep(0.0, 0.48, t_down);
	float fade_bot = 1.0 - smoothstep(0.26, 0.90, t_down);
	float ray_x = uv0.x * 10.5 - t_down * 1.3;
	float streaks = 0.56 + 0.44 * (0.6 * n2(vec2(ray_x, t_down * 2.1 + TIME * 0.08)) + 0.4 * n2(vec2(ray_x * 2.2 + 3.7, t_down * 3.0 - TIME * 0.06)));
	float k = (mode == 11) ? 0.22 : ((mode == 14) ? 0.16 : 0.15);
	float intensity = edge_x * fade_top * fade_bot * streaks * k;
	if (intensity < 0.004) {
		discard;
	}
	vec3 col = mix(vec3(1.42, 1.48, 1.05), vec3(0.86, 1.06, 0.72), t_down);
	if (mode == 12) {
		col = mix(vec3(1.18, 0.96, 0.62), vec3(0.48, 0.54, 0.46), t_down);
	} else if (mode == 14) {
		col = mix(vec3(0.08, 0.92, 0.76), vec3(0.16, 0.52, 0.96), 1.0 - t_down);
	}
	ALBEDO = col * intensity;
	ALPHA = 1.0;
}
"""


static func _swamp_portal_mat(mode: int) -> ShaderMaterial:
	var key := "swamp_portal_%d" % mode
	if _mat_cache.has(key):
		return _mat_cache[key] as ShaderMaterial
	var sh := Shader.new()
	var is_beam := mode >= 11
	sh.code = SWAMP_PORTAL_BEAM_SHADER if is_beam else SWAMP_PORTAL_FLOOR_SHADER
	var m := ShaderMaterial.new()
	m.shader = sh
	m.set_shader_parameter("mode", mode)
	_mat_cache[key] = m
	return m


static func _swamp_floor_layout_material() -> ShaderMaterial:
	if _mat_cache.has("swamp_floor_layout_v1"):
		return _mat_cache["swamp_floor_layout_v1"]
	var m := _swamp_floor_material().duplicate() as ShaderMaterial
	m.set_shader_parameter("use_tunnel_fade", 0.0)
	_mat_cache["swamp_floor_layout_v1"] = m
	return m


## Places natural mossy Mountains v6 rock-cleft portal visuals (carved 3D steps/ramp + floor fade + volumetric shafts + arch)
## oriented along `yaw_rad` (local +Z = outward into chamber, local -Z = deeper into portal cleft).
static func _make_swamp_portal_steps_mesh(kind: String) -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = 811 if kind == "entrance" else (823 if kind == "down" else 839)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	# Crooked organic weathered log-riser trail steps pinned by gnarled stakes (ZERO straight concrete bars!).
	var dir_y := -1.0 if kind == "down" else 1.0
	var step_h := 0.20 if kind == "down" else (0.19 if kind == "up" else 0.08)
	var n_steps := 5 if kind != "entrance" else 4
	for i in n_steps:
		var zc := -0.35 - float(i) * 0.68
		var yc := float(i) * step_h * dir_y + (0.14 if kind == "entrance" else (0.06 if kind != "down" else -0.08))
		var hw := lerpf(1.26, 0.96, float(i) / float(n_steps)) + rng.randf_range(-0.10, 0.10)
		var jx := rng.randf_range(-0.14, 0.14)
		var bow := rng.randf_range(-0.12, 0.12)
		var lpts: Array[Vector3] = [
			Vector3(-hw + jx, yc - 0.04, zc + rng.randf_range(-0.08, 0.08)),
			Vector3(-hw * 0.35 + jx, yc + 0.02, zc + bow),
			Vector3( hw * 0.35 + jx, yc + 0.01, zc + bow * 0.7),
			Vector3( hw + jx, yc - 0.04, zc + rng.randf_range(-0.08, 0.08)),
		]
		var r0 := rng.randf_range(0.085, 0.115)
		_append_curved_tube(st, lpts, [r0 * 0.85, r0, r0 * 0.96, r0 * 0.80], 7, 1.5, 0.22)
		# Pair of short weathered timber holding-stakes driven into the mud at each end!
		for sgn: float in [-1.0, 1.0]:
			var sx := sgn * (hw * 0.86) + jx
			_append_curved_tube(st, [Vector3(sx, yc - 0.22, zc + 0.08), Vector3(sx + sgn * 0.04, yc + 0.16, zc + 0.10)], [0.048, 0.036], 5, 1.8, 0.18)
		# Organic intertwined gnarled cavern tree-roots draping smoothly over the rocky cleft arch (continuous 18-pt sweep!)
	for arch_i in 3:
		var z_a := -1.45 - float(arch_i) * 0.58
		var span := 2.45 + float(arch_i) * 0.18
		var peak := (2.62 if kind == "entrance" else 2.34) + float(arch_i) * 0.10
		var rpts: Array[Vector3] = []
		var rrads: Array[float] = []
		for s in 19:
			var t := float(s) / 18.0
			var a := lerpf(-0.06, PI + 0.06, t)
			var ax := -cos(a) * span
			var ay := sin(a) * peak + sin(t * PI * 2.0 + float(arch_i)) * 0.05
			var az := z_a
			rpts.append(Vector3(ax, ay, az))
			rrads.append(lerpf(0.22, 0.13, sin(clampf(a, 0.0, PI))) * (1.0 - 0.08 * float(arch_i)))
		_append_curved_tube(st, rpts, rrads, 7, 1.5, 0.16, Vector3.FORWARD)
	# Dangling twisted curtain roots & vines hanging gracefully from the root canopy!
	for d_i in 9:
		var dx := lerpf(-1.75, 1.75, float(d_i) / 8.0)
		var norm_x := clampf(dx / 2.45, -0.92, 0.92)
		var top_y := (2.60 if kind == "entrance" else 2.30) * sqrt(maxf(1.0 - norm_x * norm_x, 0.05))
		var drop := rng.randf_range(0.45, 1.05)
		_append_curved_tube(st, [
			Vector3(dx, top_y, -1.45 + rng.randf_range(-0.35, 0.35)),
			Vector3(dx + rng.randf_range(-0.12, 0.12), top_y - drop * 0.52, -1.40),
			Vector3(dx + rng.randf_range(-0.18, 0.18), top_y - drop, -1.35),
		], [0.048, 0.026, 0.008], 5, 1.8, 0.20)
	st.generate_normals()
	return st.commit()


static func _place_swamp_portal_fx(root: Node3D, pos: Vector3, yaw_rad: float, kind: String, width_scale: float = 1.0) -> Dictionary:
	var tris := 0
	var draws := 0
	var basis_p := Basis(Vector3.UP, yaw_rad)

	# 1. Carved 3D natural mossy stone steps + gnarled overhanging cavern root-arch!
	var step_mat := _bog_wood_material(Color(0.30, 0.28, 0.24), 0.72, Vector3(0.24, 0.28, 0.24) if kind == "entrance" else Vector3(0.18, 0.22, 0.20), false, Color(0.09, 0.22, 0.065))
	var smi := MeshInstance3D.new()
	smi.name = "SwampPortalArchSteps_" + kind
	smi.mesh = _make_swamp_portal_steps_mesh(kind)
	smi.material_override = step_mat
	smi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	smi.transform = Transform3D(basis_p.scaled_local(Vector3.ONE * width_scale), pos)
	root.add_child(smi)
	tris += _mesh_tris(smi.mesh)
	draws += 1

	# 2. Contoured floor transition strip (sunlit swamp ground on "entrance", deep black descent fade on "down"/"up" — zero hard edge!)
	var floor_mode := 10 if kind == "entrance" else 5
	var f_w := (3.95 if kind == "entrance" else 3.45) * width_scale
	var segs := 10
	var f_z_back := -4.45 if kind == "entrance" else -4.25
	var f_z_front := 1.15 if kind == "entrance" else -0.55
	var fl_verts := PackedVector3Array()
	var fl_uvs := PackedVector2Array()
	var fl_idx := PackedInt32Array()
	for si in segs + 1:
		var frac := float(si) / float(segs)
		var lz := lerpf(f_z_back, f_z_front, frac)
		var ly := 0.032 if kind == "entrance" else 0.04
		if kind == "down" and lz < -0.25:
			ly -= clampf((-0.25 - lz) / 3.6, 0.0, 1.0) * 1.05
		elif kind == "up" and lz < -0.25:
			ly += clampf((-0.25 - lz) / 3.6, 0.0, 1.0) * 0.92
		elif kind == "entrance" and lz < 0.25:
			ly += clampf((0.25 - lz) / 4.2, 0.0, 1.0) * 0.30
		var v_uv := frac if floor_mode == 10 else (1.0 - frac)
		fl_verts.append(Vector3(-f_w * 0.5, ly, lz))
		fl_verts.append(Vector3( f_w * 0.5, ly, lz))
		fl_uvs.append(Vector2(0.0, v_uv))
		fl_uvs.append(Vector2(1.0, v_uv))
		if si < segs:
			var b0 := si * 2
			fl_idx.append_array([b0, b0 + 1, b0 + 3, b0, b0 + 3, b0 + 2])
	var fl_arr := []
	fl_arr.resize(Mesh.ARRAY_MAX)
	fl_arr[Mesh.ARRAY_VERTEX] = fl_verts
	fl_arr[Mesh.ARRAY_TEX_UV] = fl_uvs
	fl_arr[Mesh.ARRAY_INDEX] = fl_idx
	var fl_mesh := ArrayMesh.new()
	fl_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, fl_arr)
	var fmi := MeshInstance3D.new()
	fmi.name = "SwampPortalFloor_" + kind
	fmi.mesh = fl_mesh
	fmi.material_override = _swamp_portal_mat(floor_mode)
	fmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	fmi.transform = Transform3D(basis_p, pos)
	root.add_child(fmi)
	tris += segs * 2
	draws += 1

	# 3. Delicate wide volumetric daylight shafts (entrance), upper-cavern shaft (up), or eerie rising emerald wisps (down)!
	var beam_mode := 11 if kind == "entrance" else (14 if kind == "down" else 12)
	var beam_mat := _swamp_portal_mat(beam_mode)
	var ray_specs: Array = []
	if kind == "entrance":
		ray_specs = [
			[Vector3(-0.78, 1.48, -1.55), Vector2(2.85, 5.20), -0.78, -0.22],
			[Vector3( 0.62, 1.56, -1.78), Vector2(2.95, 5.40), -0.86,  0.20],
			[Vector3(-0.08, 1.25, -0.95), Vector2(3.15, 4.45), -0.94,  0.05],
		]
	elif kind == "up":
		ray_specs = [
			[Vector3(-0.42, 1.42, -0.65), Vector2(2.15, 4.25), -0.82, -0.18],
			[Vector3( 0.42, 1.48, -0.85), Vector2(2.25, 4.35), -0.88,  0.18],
		]
	else:
		# Subtle rising emerald subterranean mist wisps curling gently out of the dark descending pit!
		ray_specs = [
			[Vector3(-0.35, 0.85, -1.55), Vector2(1.75, 2.55), -0.52, -0.22],
			[Vector3( 0.38, 0.92, -1.75), Vector2(1.65, 2.65), -0.58,  0.22],
		]
	for ri in ray_specs.size():
		var rs: Array = ray_specs[ri]
		var rq := QuadMesh.new()
		rq.size = (rs[1] as Vector2) * width_scale
		var rmi := MeshInstance3D.new()
		rmi.name = "SwampPortalBeam_%s_%d" % [kind, ri]
		rmi.mesh = rq
		rmi.material_override = beam_mat
		rmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var rb := basis_p * Basis(Vector3.UP, float(rs[3])) * Basis(Vector3.RIGHT, float(rs[2]))
		rmi.transform = Transform3D(rb, pos + basis_p * ((rs[0] as Vector3) * width_scale))
		root.add_child(rmi)
		tris += 2
		draws += 1

	return {"tris": tris, "draws": draws}


## Builds a playable Hero-scale Swamp Cave Portal Showcase ("entrance" = L1 Up to Surface, "down" = L1->L2 Descent, "up" = L2->L1 Ascent).
func build_swamp_cave_portal(grid: LightGrid, kind: String = "entrance", seed_val: int = 7) -> Dictionary:
	var root := Node3D.new()
	root.name = "SwampCavePortal_" + kind
	add_child(root)

	var lights: Array[Dictionary] = []
	var flames: Array[Dictionary] = []
	var swayers: Array[Dictionary] = []
	var tris := 0
	var draws := 0

	var portal_2d := _scr(0.0, -4.85)
	var shrine_2d := _scr(-2.85, 1.25) if kind != "up" else _scr(-2.35, -3.15)
	var shroom_l_2d := _scr(-2.95, -3.45)
	var shroom_r_2d := _scr(3.05, -3.65)
	var shroom_p_2d := _scr(3.15, 2.35)

	if _live:
		# 1. Sculpted wide playable cavern terrain sloping cleanly into the portal mouth at sy = -4.85!
		var floor_mi := _build_sculpted_terrain(96, 11.2, 18.5, func(sx: float, sy: float) -> Dictionary:
			var s := _swamp_surface(sx, sy)
			var h := float(s.h)
			var bank := float(s.bank)
			var water := float(s.water)
			if sy < -4.2 and absf(sx) < 3.4:
				var pt := clampf((-4.2 - sy) / 4.8, 0.0, 1.0)
				if kind == "down":
					h -= pt * 1.15
				elif kind == "up":
					h += pt * 0.85
				else:
					h += pt * 0.42
				bank *= lerpf(1.0, 0.30, pt)
			var ao := _swamp_contact_ao(sx, sy)
			if kind == "down" and sy < -6.2 and absf(sx) < 2.8:
				ao *= 1.0 - smoothstep(-6.2, -9.2, sy) * 0.88
			elif sy < -10.5:
				ao *= 1.0 - smoothstep(-10.5, -13.5, sy)
			return {"h": h, "col": Color(bank, water, float(s.damp), ao)}
		)
		floor_mi.name = "SwampPortalFloorMesh"
		floor_mi.material_override = _swamp_floor_layout_material()
		floor_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(floor_mi)
		tris += _mesh_tris(floor_mi.mesh)
		draws += 1

		var moss_rock_mat := _bog_moss_rock_material()
		var bog_candles_mat := _atlas_tinted_mat("cr_furnish", Color(0.98, 0.86, 0.64), 0.14, Vector3(0.08, 0.07, 0.05), Vector3(0.45, 0.24, 0.07))
		var rock_specs: Array = []

		# 2. Towering Mossy Mountains v6 Cleft Jaws nested seamlessly into the cavern walls (ZERO protruding bright flaps!).
		for jaw: Array in [
			["mk_outcrop_a", -4.45, -6.55, -0.45, 36, Vector3(0.98, 1.18, 0.90)],
			["mk_buttress_b~", 4.35, -6.75, -0.55, 54, Vector3(0.62, 0.66, 0.56)],
			["mk_outcrop_a~", -5.25, -9.65, -0.45, 42, Vector3(1.12, 1.26, 0.98)],
			["mk_outcrop_a", 5.20, -9.85, -0.45, 48, Vector3(1.12, 1.24, 0.98)],
			["mk_boulder_a", -2.75, -7.25, -0.18, 38, Vector3(0.96, 1.05, 0.88)],
			["mk_boulder_b~", 2.78, -7.35, -0.18, 52, Vector3(0.94, 1.02, 0.88)],
			["mk_boulder_c", -2.55, -4.95, -0.14, 40, Vector3(0.74, 0.60, 0.70)],
			["mk_boulder_c~", 2.58, -5.05, -0.14, 50, Vector3(0.72, 0.58, 0.68)],
		]:
			var p2 := _scr(float(jaw[1]), float(jaw[2]))
			rock_specs.append([jaw[0], false, Vector3(p2.x, _swamp_y(float(jaw[1]), float(jaw[2])) + float(jaw[3]), p2.y), Vector3(0, float(jaw[4]), 0), jaw[5], moss_rock_mat])

		# Outer Left & Right Dark Mossy Cavern Flanks (seamless dark mossy walls matching approved Swamp Cave v21!)
		for lf: Array in [
			["mk_outcrop_a", -6.00, -3.2, -0.48, 36, Vector3(1.02, 1.12, 0.92)],
			["mk_outcrop_a", -6.10, 1.2, -0.50, 32, Vector3(1.02, 1.10, 0.92)],
			["mk_outcrop_a", -5.85, 5.8, -0.48, 38, Vector3(1.02, 1.06, 0.92)],
			["mk_outcrop_a", -5.25, 10.6, -0.50, 44, Vector3(1.00, 0.94, 0.90)],
		]:
			var p2 := _scr(float(lf[1]), float(lf[2]))
			rock_specs.append([lf[0], false, Vector3(p2.x, _swamp_y(float(lf[1]), float(lf[2])) + float(lf[3]), p2.y), Vector3(0, float(lf[4]), 0), lf[5], moss_rock_mat])

		for rf: Array in [
			["mk_outcrop_a~", 6.05, -3.0, -0.48, 54, Vector3(1.04, 1.12, 0.94)],
			["mk_outcrop_a~", 6.15, 1.4, -0.50, 56, Vector3(1.02, 1.08, 0.92)],
			["mk_outcrop_a~", 5.95, 6.2, -0.48, 52, Vector3(1.04, 1.02, 0.94)],
			["mk_outcrop_a~", 5.05, 10.8, -0.52, 46, Vector3(1.00, 0.90, 0.90)],
		]:
			var p2 := _scr(float(rf[1]), float(rf[2]))
			rock_specs.append([rf[0], false, Vector3(p2.x, _swamp_y(float(rf[1]), float(rf[2])) + float(rf[3]), p2.y), Vector3(0, float(rf[4]), 0), rf[5], moss_rock_mat])

		# Bank boulders grounding the hallway & portal threshold
		for bd: Array in [
			["mk_boulder_a", -4.15, -3.4, -0.14, 34, Vector3(0.80, 0.64, 0.80)],
			["mk_boulder_b", -4.05, 0.4, -0.12, 48, Vector3(0.76, 0.60, 0.76)],
			["mk_boulder_c", -4.15, 4.4, -0.14, 42, Vector3(0.80, 0.64, 0.78)],
			["mk_boulder_b", -3.65, 8.6, -0.14, 52, Vector3(0.86, 0.66, 0.84)],
			["mk_boulder_c~", 4.25, -3.6, -0.14, 54, Vector3(0.82, 0.64, 0.82)],
			["mk_boulder_a~", 4.30, 0.2, -0.12, 40, Vector3(0.78, 0.62, 0.78)],
			["mk_boulder_b~", 4.35, 6.2, -0.14, 46, Vector3(0.82, 0.64, 0.80)],
			["mk_boulder_a~", 3.75, 9.6, -0.14, 50, Vector3(0.88, 0.66, 0.86)],
		]:
			var p2 := _scr(float(bd[1]), float(bd[2]))
			rock_specs.append([bd[0], false, Vector3(p2.x, _swamp_y(float(bd[1]), float(bd[2])) + float(bd[3]), p2.y), Vector3(0, float(bd[4]), 0), bd[5], moss_rock_mat])

		# Wax candle witch shrine marking the passage!
		var sh_sx := -2.85 if kind != "up" else -2.35
		var sh_sy := 1.25 if kind != "up" else -3.15
		var shrine_pos := Vector3(shrine_2d.x, _swamp_y(sh_sx, sh_sy) + 0.02, shrine_2d.y)
		rock_specs.append(["cr_candle_cluster", false, shrine_pos, Vector3(0, 26, 0), Vector3.ONE * 1.28, bog_candles_mat])

		var rp_added := _place_props(root, rock_specs)
		tris += int(rp_added.tris)
		draws += int(rp_added.draws)

		# 3. Portal Carved Steps, Gnarled Root-Arch, Floor Transition & Volumetric Shafts!
		var portal_pos := Vector3(portal_2d.x, _swamp_y(0.0, -4.85), portal_2d.y)
		var pfx := _place_swamp_portal_fx(root, portal_pos, deg_to_rad(45.0), kind, 1.12)
		tris += int(pfx.tris)
		draws += int(pfx.draws)

		# 4. Gnarled Roots + Lush 3D Hanging Wall-Moss Curtains + Distinct Portal-Specific Storytelling Props!
		var root_wood_mat := _bog_wood_material(Color(0.28, 0.23, 0.18), 0.78, Vector3(0.18, 0.20, 0.19), false)
		var log_wood_mat := _bog_wood_material(Color(0.58, 0.48, 0.36), 0.72, Vector3(0.38, 0.44, 0.38), false, Color(0.13, 0.27, 0.085))
		var plank_wood_mat := _bog_wood_material(Color(0.42, 0.36, 0.29), 0.48, Vector3(0.28, 0.30, 0.28), false, Color(0.09, 0.19, 0.065))
		var rack_wood_mat := _bog_wood_material(Color(0.50, 0.41, 0.31), 0.38, Vector3(0.30, 0.32, 0.30), false)
		var hang_charm_mat := _bog_wood_material(Color(0.62, 0.52, 0.36), 0.15, Vector3(0.28, 0.34, 0.32), false)

		for m_pair: Array in [
			["SwampPortalRoots", _make_swamp_roots_mesh(), root_wood_mat],
		]:
			var mi := MeshInstance3D.new()
			mi.name = m_pair[0]
			mi.mesh = m_pair[1]
			mi.material_override = m_pair[2]
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			root.add_child(mi)
			tris += _mesh_tris(mi.mesh)
			draws += 1

		# Crooked weathered boardwalk over lower-right bog cove
		var bw_2d := _scr(2.25, 5.85)
		var bw_mi := MeshInstance3D.new()
		bw_mi.mesh = _make_bog_boardwalk_mesh()
		bw_mi.position = Vector3(bw_2d.x, 0.29, bw_2d.y)
		bw_mi.rotation = Vector3(0.0, deg_to_rad(-34.0), 0.0)
		bw_mi.material_override = plank_wood_mat
		bw_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(bw_mi)
		tris += _mesh_tris(bw_mi.mesh)
		draws += 1

		# Distinct signature silhouette per portal kind!
		if kind == "entrance":
			var log_2d := _scr(-2.35, 3.95)
			var log_mi := MeshInstance3D.new()
			log_mi.mesh = _make_fallen_mossy_log_mesh()
			log_mi.position = Vector3(log_2d.x, _swamp_y(-2.35, 3.95) + 0.05, log_2d.y)
			log_mi.rotation = Vector3(0.0, deg_to_rad(32.0), 0.0)
			log_mi.material_override = log_wood_mat
			log_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			root.add_child(log_mi)
			tris += _mesh_tris(log_mi.mesh)
			draws += 1
		elif kind == "down":
			var rack_2d := _scr(-2.65, -1.35)
			var r_res := _place_blair_witch_rack(root, Vector3(rack_2d.x, _swamp_y(-2.65, -1.35) - 0.02, rack_2d.y), deg_to_rad(56.0), rack_wood_mat)
			tris += int(r_res.tris)
			draws += int(r_res.draws)
			swayers.append_array(r_res.swayers)
		else:
			var rack_2d := _scr(2.65, -1.15)
			var r_res := _place_blair_witch_rack(root, Vector3(rack_2d.x, _swamp_y(2.65, -1.15) - 0.02, rack_2d.y), deg_to_rad(-42.0), rack_wood_mat)
			tris += int(r_res.tris)
			draws += int(r_res.draws)
			swayers.append_array(r_res.swayers)

		# Hanging Blair Witch totems right beneath the gnarled portal arch!
		for hc: Array in [
			[_scr(-1.35, -5.25), 2.18, _make_twig_star_mesh(), 0.60, 0.35],
			[_scr(1.42, -5.45), 2.22, _make_twig_wheel_mesh(), 0.56, -0.42],
			[_scr(0.05, -4.65), 2.32, _make_twig_effigy_mesh(), 0.50, 0.16],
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

		# 5. Glowing Bioluminescent Mushroom Bouquets + Lush Swamp Ferns, Reeds & Lily Pads!
		var sk_em_3 := SwampKit.glowing("shroom_3", Vector3(0.08, 1.24, 0.84), Vector3(0.07, 0.52, 0.40), 1.48, 0.16)
		var sk_cyan_1 := SwampKit.glowing("shroom_1", Vector3(0.06, 1.18, 1.28), Vector3(0.06, 0.48, 0.56), 1.48, 0.18)
		var sk_cyan_3 := SwampKit.glowing("shroom_3", Vector3(0.06, 1.20, 1.32), Vector3(0.06, 0.50, 0.58), 1.48, 0.16)
		var sk_purp_1 := SwampKit.glowing("shroom_1", Vector3(0.78, 0.16, 1.44), Vector3(0.36, 0.10, 0.64), 1.48, 0.18)
		var sk_purp_3 := SwampKit.glowing("shroom_3", Vector3(0.72, 0.14, 1.38), Vector3(0.32, 0.09, 0.60), 1.48, 0.18)
		var sk_fern := _bog_wood_material(Color(0.14, 0.28, 0.095) if kind == "entrance" else Color(0.085, 0.165, 0.072), 0.42, Vector3(0.24, 0.34, 0.18) if kind == "entrance" else Vector3(0.14, 0.20, 0.14), false)
		var sk_reeds := SwampKit.glowing("reeds", Vector3.ZERO, Vector3(0.18, 0.26, 0.12), 0.0, 0.0, 0.35)
		var sk_lily := _bog_wood_material(Color(0.20, 0.42, 0.14), 0.0, Vector3(0.24, 0.34, 0.22), false)

		var flora: Array = []
		var m_s1 := SwampKit.model("shroom_1_small")
		var m_s3 := SwampKit.model("shroom_3_small")
		var m_fern := SwampKit.model("fern")
		for bq: Array in [
			[-2.95, -3.45, [[m_s3, sk_em_3, 0.0, 0.0, 0.94, 18], [m_s1, sk_cyan_1, 0.34, -0.32, 0.70, -42], [m_s3, sk_cyan_3, -0.26, 0.32, 0.54, 65], [m_s1, sk_em_3, 0.44, 0.26, 0.40, -15]]],
			[3.05, -3.65, [[m_s3, sk_cyan_3, 0.0, 0.0, 0.92, -24], [m_s1, sk_em_3, -0.32, 0.28, 0.68, 48], [m_s3, sk_cyan_1, 0.26, 0.36, 0.52, -66], [m_s1, sk_cyan_3, -0.24, -0.34, 0.38, 22]]],
			[3.15, 2.35, [[m_s3, sk_purp_3, 0.0, 0.0, 0.84, -32], [m_s1, sk_purp_1, -0.28, 0.36, 0.64, 54], [m_s3, sk_purp_1, 0.24, -0.32, 0.50, -78]]],
			[-2.95, 5.25, [[m_s3, sk_purp_3, 0.0, 0.0, 0.80, 36], [m_s1, sk_purp_1, 0.34, 0.24, 0.58, -44], [m_s3, sk_cyan_3, 0.54, -0.62, 0.38, 48]]],
		]:
			var bx := float(bq[0])
			var by := float(bq[1])
			for item: Array in bq[2]:
				var ix := bx + float(item[2])
				var iy := by + float(item[3])
				var p2 := _scr(ix, iy)
				flora.append([item[0], item[1], Vector3(p2.x, _swamp_y(ix, iy) - 0.03, p2.y), Vector3(0, float(item[5]), 0), Vector3.ONE * float(item[4])])

		# Lush exterior/portal-mouth swamp ferns & reeds
		var fern_spots: Array = [
			[-2.15, -5.65, 1.10, 24], [2.22, -5.75, 1.06, -48], [-1.75, -7.45, 1.24, 52], [1.78, -7.55, 1.18, -32],
			[-0.95, -8.35, 1.15, 18], [1.02, -8.25, 1.12, -64],
			[-3.15, -1.85, 0.90, 64], [3.25, -1.95, 0.90, -56], [-3.05, 3.65, 0.92, 38], [3.25, 7.65, 0.94, -22],
		]
		for fn_sp: Array in fern_spots:
			var p2 := _scr(float(fn_sp[0]), float(fn_sp[1]))
			flora.append([m_fern, sk_fern, Vector3(p2.x, _swamp_y(float(fn_sp[0]), float(fn_sp[1])) - 0.02, p2.y), Vector3(0, float(fn_sp[3]), 0), Vector3.ONE * float(fn_sp[2])])
		for rd_sp: Array in [
			[1.75, 2.55, 0.86, 0, 18], [1.65, 3.95, 0.90, 1, -48], [3.78, 2.45, 0.92, 1, -26],
			[-1.75, -6.95, 1.02, 2, 34], [1.82, -7.05, 0.98, 0, -44],
		]:
			var p2 := _scr(float(rd_sp[0]), float(rd_sp[1]))
			flora.append([SwampKit.growth("reeds", int(rd_sp[3])), sk_reeds, Vector3(p2.x, _swamp_y(float(rd_sp[0]), float(rd_sp[1])) - 0.02, p2.y), Vector3(0, float(rd_sp[4]), 0), Vector3.ONE * float(rd_sp[2])])
		for ly_sp: Array in [[2.85, 3.05, 1.12, 0, 24], [3.22, 4.05, 1.02, 1, -56], [2.55, 4.65, 0.92, 2, 82]]:
			var p2 := _scr(float(ly_sp[0]), float(ly_sp[1]))
			flora.append([SwampKit.growth("lily", int(ly_sp[3])), sk_lily, Vector3(p2.x, 0.115, p2.y), Vector3(0, float(ly_sp[4]), 0), Vector3.ONE * float(ly_sp[2])])

		var sf_added := _place_mesh_specs(root, flora)
		tris += int(sf_added.tris)
		draws += int(sf_added.draws)

		# Atmospheric halos around mushroom clusters & subtle portal aura (toned down on Down so pit reads DEEP & DARK!)
		var p_halo_col := Vector3(0.42, 0.48, 0.24) if kind == "entrance" else (Vector3(0.03, 0.26, 0.24) if kind == "down" else Vector3(0.42, 0.30, 0.14))
		for halo: Array in [
			[-2.95, -3.45, 0.72, 1.60, Vector3(0.08, 0.54, 0.50)],
			[3.05, -3.65, 0.72, 1.60, Vector3(0.06, 0.50, 0.62)],
			[3.15, 2.35, 0.62, 1.40, Vector3(0.42, 0.14, 0.64)],
			[0.0, -6.65, 1.85, 4.40, p_halo_col],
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

		var fl := Fx3D.make("flame", shrine_pos + Vector3(0.0, 0.30, 0.0), 0.16)
		root.add_child(fl)
		flames.append({"node": fl, "power": 0.96, "dice": 0.23})
		draws += 1

		var parts := _make_underground_particles(0.0, Color(0.14, 0.96, 0.86), Color(0.68, 0.24, 1.0), Vector3(15.0, 2.8, 15.0), 48, seed_val + 9)
		parts.position = Vector3(13.0, 0.35, 13.0)
		root.add_child(parts)
		tris += 96
		draws += 1

	# Portal-specific focal LightGrid pool (clean balanced brightness — zero blown-out wet mud glare!)
	var portal_light_col := Color(1.0, 0.96, 0.72) * 3.8 if kind == "entrance" else (Color(0.06, 0.88, 0.76) * 2.4 if kind == "down" else Color(1.0, 0.74, 0.38) * 3.1)
	var portal_light_reach := 6.6 if kind == "entrance" else 5.4
	var lspecs: Array = [
		[shrine_2d, Color(1.0, 0.50, 0.14) * 3.1, 4.8, 0.94, "fire"],
		[portal_2d, portal_light_col, portal_light_reach, 1.15, "pulse"],
		[shroom_l_2d, Color(0.08, 0.96, 0.46) * 2.8, 4.8, 1.02, "pulse"],
		[shroom_r_2d, Color(0.06, 0.88, 0.98) * 2.8, 4.8, 1.02, "pulse"],
		[shroom_p_2d, Color(0.60, 0.16, 1.0) * 2.6, 4.6, 0.98, "pulse"],
	]
	for ls: Array in lspecs:
		var lid := -1
		if grid != null:
			lid = grid.add(ls[0], ls[1], float(ls[2]), float(ls[3]), 0.92)
		lights.append({
			"id": lid, "base_color": ls[1], "mode": ls[4], "speed": 1.15,
			"dice": _det_float(["bog_pl", kind, (ls[0] as Vector2).x, (ls[0] as Vector2).y]),
		})

	var entry := {
		"style": "swamp_cave", "portal_kind": kind, "node": root, "grid": grid, "lights": lights,
		"flames": flames, "swayers": swayers, "tris": tris, "draws": draws,
		"center": Vector3(13.0, 0.35, 13.0),
		"missing_models": missing_models_for("swamp_cave"),
	}
	_rooms.append(entry)
	return entry


## Builds a COMPLETE 3D multi-room Swamp Cave level directly from any real `Dungeons` `bog_cave` layout!
## Renders interconnected rooms, wide mud corridors, bog pools, crooked boardwalks, cutaway mossy `mk_*` walls,
## mossy stalagmites, glowing emerald/cyan/violet mushroom clusters, Blair Witch racks, braziers, L1 Entrance, and Up/Down portals.
## `at` = where the level's own corner (its first floor cell less 3) lies in the 3D world, `chests` = false when the game draws its own.
func build_swamp_cave_layout(grid: LightGrid, lay: Dictionary, seed_val: int = 7, at := Vector2.ZERO, chests := true) -> Dictionary:
	var root := Node3D.new()
	var lvl := int(lay.get("level", 1))
	root.name = "SwampCaveLayout_L%d" % lvl
	root.position = Vector3(at.x, 0.0, at.y)
	add_child(root)

	var lights: Array[Dictionary] = []
	var flames: Array[Dictionary] = []
	var swayers: Array[Dictionary] = []
	var tris := 0
	var draws := 0

	var fc: Dictionary = lay.get("floor_cells", {})
	if fc.is_empty():
		return {"style": "swamp_cave", "node": root, "grid": grid, "lights": lights, "tris": 0, "draws": 0, "center": Vector3.ZERO, "missing_models": missing_models_for("swamp_cave")}

	# Compute local bounding box so all coordinates sit near (0,0) in local world units
	var min_x := 1 << 30
	var min_y := 1 << 30
	var max_x := -(1 << 30)
	var max_y := -(1 << 30)
	for c: Vector2i in fc:
		min_x = mini(min_x, c.x)
		min_y = mini(min_y, c.y)
		max_x = maxi(max_x, c.x)
		max_y = maxi(max_y, c.y)
	var base := Vector2i(min_x - 3, min_y - 3)
	var gw := (max_x - min_x) + 7
	var gh := (max_y - min_y) + 7
	var floor_kind: Dictionary = lay.get("floor_kind", {})
	var up_cell: Vector2i = lay.get("up", Vector2i(-999999, -999999))
	var down_cell: Vector2i = lay.get("down", Vector2i(-999999, -999999))
	var boss_room: Rect2i = lay.get("boss_room", Rect2i())
	var rooms: Array = lay.get("rooms", [])

	var to_world := func(c: Vector2i) -> Vector2:
		return Vector2(float(c.x - base.x) + 0.5, float(c.y - base.y) + 0.5)

	# Classify cutaway states just like Cave3D: F = floor, L = low foreground rim (hides floor behind it), T = tall back wall
	var hide_offs: Array[Vector2i] = [Vector2i(-1, 0), Vector2i(0, -1), Vector2i(-1, -1), Vector2i(-2, -1), Vector2i(-1, -2)]
	var wall_state := {}
	var wall_dist := {}
	for gy in gh:
		for gx in gw:
			var c := base + Vector2i(gx, gy)
			if fc.has(c):
				wall_state[c] = 0 # Floor
				wall_dist[c] = 0.0
			else:
				var min_d := 9.0
				for dy in range(-2, 3):
					for dx in range(-2, 3):
						if fc.has(c + Vector2i(dx, dy)):
							min_d = minf(min_d, Vector2(dx, dy).length())
				wall_dist[c] = min_d
				var low := false
				for o in hide_offs:
					if fc.has(c + o):
						low = true
						break
				wall_state[c] = 1 if low else 2 # 1 = Low Rim, 2 = Tall Back Wall

	var center_w := Vector2(float(gw) * 0.5, float(gh) * 0.5)
	if not rooms.is_empty():
		var sum_c := Vector2.ZERO
		for r: Rect2i in rooms:
			sum_c += to_world.call(r.get_center()) as Vector2
		center_w = sum_c / float(rooms.size())

	var first_chest_w := Vector3(center_w.x, 0.26, center_w.y)
	if _live:
		# 1. Smooth Watertight Multi-Room Sculpted Terrain (0.75-cell grid on 72x72 sprawling dungeons — crisp & fast!)
		var step_sz := 0.75 if maxi(gw, gh) > 48 else 0.5
		var nx := int(round(float(gw) / step_sz))
		var nz := int(round(float(gh) / step_sz))
		var pts := PackedVector3Array()
		var cols := PackedColorArray()
		var uvs := PackedVector2Array()
		var nrms := PackedVector3Array()
		pts.resize((nx + 1) * (nz + 1))
		cols.resize((nx + 1) * (nz + 1))
		uvs.resize((nx + 1) * (nz + 1))
		nrms.resize((nx + 1) * (nz + 1))

		for iz in nz + 1:
			var wz := float(iz) * step_sz
			for ix in nx + 1:
				var wx := float(ix) * step_sz
				var c := base + Vector2i(int(floor(wx)), int(floor(wz)))
				# Smooth 3x3 neighborhood weights for crisp organic shore & bank transitions
				var floor_w := 0.0
				var water_w := 0.0
				var moss_w := 0.0
				var w_sum := 0.0
				for dy in range(-1, 2):
					for dx in range(-1, 2):
						var nc := c + Vector2i(dx, dy)
						var n_mid := Vector2(float(nc.x - base.x) + 0.5, float(nc.y - base.y) + 0.5)
						var d := Vector2(wx - n_mid.x, wz - n_mid.y).length()
						var wt := maxf(0.0, 1.35 - d)
						if wt <= 0.0:
							continue
						w_sum += wt
						if fc.has(nc):
							floor_w += wt
							var fk := String(floor_kind.get(nc, "mud"))
							if fk == "water":
								water_w += wt * 1.10
							elif fk == "sludge":
								water_w += wt * 0.16
							elif fk == "moss":
								moss_w += wt
				var f_frac := floor_w / maxf(w_sum, 0.001)
				var w_frac := clampf(water_w / maxf(w_sum, 0.001), 0.0, 1.0)
				# Keep narrow tunnels dry mud so winding passages read crisply between rooms!
				if f_frac < 0.72:
					w_frac *= 0.25
				var m_frac := clampf(moss_w / maxf(w_sum, 0.001), 0.0, 1.0)
				var bank := clampf(1.0 - smoothstep(0.18, 0.84, f_frac), 0.0, 1.0)
				var roll := 0.04 * sin(wx * 1.1 + wz * 0.8) + 0.02 * cos(wx * 1.8 - wz * 1.3)
				var h := 0.24 + roll + bank * bank * 0.55 - w_frac * 0.16
				var wd := float(wall_dist.get(c, 5.0))
				var vis_ao := 1.0 - smoothstep(0.55, 1.75, wd)
				vis_ao *= lerpf(0.68, 1.0, f_frac)
				var idx := iz * (nx + 1) + ix
				pts[idx] = Vector3(wx, h, wz)
				cols[idx] = Color(clampf(bank + m_frac * 0.35, 0.0, 1.0), w_frac * (1.0 - bank), 0.55, vis_ao)
				uvs[idx] = Vector2(float(ix) / float(nx), float(iz) / float(nz))

		for iz in nz + 1:
			var izm := maxi(iz - 1, 0)
			var izp := mini(iz + 1, nz)
			for ix in nx + 1:
				var ixm := maxi(ix - 1, 0)
				var ixp := mini(ix + 1, nx)
				var tx := pts[iz * (nx + 1) + ixp] - pts[iz * (nx + 1) + ixm]
				var tz := pts[izp * (nx + 1) + ix] - pts[izm * (nx + 1) + ix]
				var nm := tz.cross(tx).normalized()
				if nm.y < 0.0:
					nm = -nm
				nrms[iz * (nx + 1) + ix] = nm

		var st := SurfaceTool.new()
		st.begin(Mesh.PRIMITIVE_TRIANGLES)
		for iz in nz:
			for ix in nx:
				var i00 := iz * (nx + 1) + ix
				var i10 := iz * (nx + 1) + (ix + 1)
				var i11 := (iz + 1) * (nx + 1) + (ix + 1)
				var i01 := (iz + 1) * (nx + 1) + ix
				if cols[i00].a < 0.01 and cols[i10].a < 0.01 and cols[i11].a < 0.01 and cols[i01].a < 0.01:
					continue
				for k: int in [i00, i10, i11, i00, i11, i01]:
					st.set_normal(nrms[k])
					st.set_color(cols[k])
					st.set_uv(uvs[k])
					st.add_vertex(pts[k])
		var floor_mi := MeshInstance3D.new()
		floor_mi.name = "SwampLayoutTerrain"
		floor_mi.mesh = st.commit()
		floor_mi.material_override = _swamp_floor_layout_material()
		floor_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(floor_mi)
		tris += _mesh_tris(floor_mi.mesh)
		draws += 1

		# 2. Cutaway Mossy Mountains v6 Walls (yaw locked to camera-facing +45 +- 20 deg + mirrored ~!) + Mossy Stalagmites!
		var moss_rock_mat := _bog_moss_rock_material()
		var rock_specs: Array = []
		var rng := RandomNumberGenerator.new()
		rng.seed = seed_val * 193 + lvl * 37

		var portal_clear := {}
		for pc: Vector2i in [up_cell, down_cell]:
			if pc.x > -900000:
				for dy in range(-1, 2):
					for dx in range(-1, 2):
						portal_clear[pc + Vector2i(dx, dy)] = true

		for gy in gh:
			for gx in gw:
				var c := base + Vector2i(gx, gy)
				var ws := int(wall_state.get(c, 2))
				if ws == 0:
					continue
				var wd := float(wall_dist.get(c, 9.0))
				if wd > 1.55:
					continue
				var p2: Vector2 = to_world.call(c)
				if ws == 2:
					# Tall mossy back wall (strictly on -X / -Z sides of floor — cutaway flags = 2.0 so crests never block rooms!)
					if (gx + gy) % 2 == 0 or wd <= 1.05:
						var mir := rng.randf() < 0.5
						var pid := ("mk_outcrop_a" if rng.randf() < 0.65 else "mk_boulder_a") + (Mountains3D.MIRROR if mir else "")
						var yaw_d := 45.0 + rng.randf_range(-18.0, 18.0)
						var sc := rng.randf_range(0.42, 0.56) if pid.begins_with("mk_outcrop") else rng.randf_range(0.88, 1.18)
						var h_sc := sc * (rng.randf_range(0.82, 1.02) if pid.begins_with("mk_outcrop") else rng.randf_range(1.15, 1.45))
						rock_specs.append([pid, false, Vector3(p2.x + rng.randf_range(-0.18, 0.18), -0.06, p2.y + rng.randf_range(-0.18, 0.18)), Vector3(0, yaw_d, 0), Vector3(sc, h_sc, sc), moss_rock_mat, 2.0])
				else:
					# Low broken mossy foreground rim (hides ZERO floor tiles!)
					if wd <= 1.15 and ((gx * 3 + gy * 5) % 2 == 0):
						var mir := rng.randf() < 0.5
						var bpid: String = ["mk_boulder_c", "mk_boulder_d", "mk_rubble_a"][(gx + gy) % 3] + (Mountains3D.MIRROR if mir else "")
						var yaw_d := 45.0 + rng.randf_range(-18.0, 18.0)
						var sc := rng.randf_range(0.48, 0.68)
						rock_specs.append([bpid, false, Vector3(p2.x + rng.randf_range(-0.15, 0.15), -0.04, p2.y + rng.randf_range(-0.15, 0.15)), Vector3(0, yaw_d, 0), Vector3(sc, sc * 0.56, sc), moss_rock_mat, 2.0])

		# 3. Map Real `bog_props` (braziers, gibbets, boardwalks, stalagmites, rot fungi), 3D Treasure Chests & glowing mushrooms!
		var bog_candles_mat := _atlas_tinted_mat("cr_furnish", Color(0.98, 0.86, 0.64), 0.14, Vector3(0.08, 0.07, 0.05), Vector3(0.45, 0.24, 0.07))
		var chest_mat := SetLibrary.set_material("models_out")
		chest_mat.set_shader_parameter("stored", false)
		chest_mat.set_shader_parameter("painted", 0.0)
		chest_mat.set_shader_parameter("room", Vector2(0.001, 0.0))
		var plank_wood_mat := _bog_wood_material(Color(0.42, 0.36, 0.29), 0.48, Vector3(0.28, 0.30, 0.28), false, Color(0.09, 0.19, 0.065))
		var rack_wood_mat := _bog_wood_material(Color(0.50, 0.41, 0.31), 0.38, Vector3(0.30, 0.32, 0.30), false)
		var sk_em_3 := SwampKit.glowing("shroom_3", Vector3(0.08, 1.24, 0.84), Vector3(0.07, 0.52, 0.40), 1.48, 0.16)
		var sk_cyan_1 := SwampKit.glowing("shroom_1", Vector3(0.06, 1.18, 1.28), Vector3(0.06, 0.48, 0.56), 1.48, 0.18)
		var sk_purp_3 := SwampKit.glowing("shroom_3", Vector3(0.72, 0.14, 1.38), Vector3(0.32, 0.09, 0.60), 1.48, 0.18)
		var sk_fern := _bog_wood_material(Color(0.085, 0.165, 0.072), 0.42, Vector3(0.14, 0.20, 0.14), false)
		var sk_lily := _bog_wood_material(Color(0.20, 0.42, 0.14), 0.0, Vector3(0.24, 0.34, 0.22), false)
		var m_s1 := SwampKit.model("shroom_1_small")
		var m_s3 := SwampKit.model("shroom_3_small")
		var m_fern := SwampKit.model("fern")
		var flora: Array = []
		var light_candidates: Array = []

		for bp: Dictionary in lay.get("bog_props", []):
			var c: Vector2i = bp.cell
			var p2: Vector2 = to_world.call(c)
			var kind := String(bp.kind)
			if kind == "bog_stalagmite_tall":
				var spid := "mi_rock_stalag_a" if rng.randf() < 0.5 else "mi_rock_stalag_b"
				rock_specs.append([spid, false, Vector3(p2.x, 0.18, p2.y), Vector3(0, rng.randf_range(0, 360), 0), Vector3.ONE * rng.randf_range(0.75, 1.08), moss_rock_mat, 6.0])
			elif kind == "bog_iron_brazier":
				var bpos := Vector3(p2.x, 0.26, p2.y)
				rock_specs.append(["cr_candle_cluster", false, bpos, Vector3(0, rng.randf_range(0, 360), 0), Vector3.ONE * 1.18, bog_candles_mat, 0.0])
				var fl := Fx3D.make("flame", bpos + Vector3(0.0, 0.30, 0.0), 0.16)
				root.add_child(fl)
				flames.append({"node": fl, "power": 0.96, "dice": rng.randf()})
				draws += 1
				light_candidates.append([p2, Color(1.0, 0.50, 0.14) * 3.0, 5.2, 0.95, "fire"])
			elif kind == "bog_gibbet_post":
				var r_res := _place_blair_witch_rack(root, Vector3(p2.x, 0.22, p2.y), deg_to_rad(45.0 + rng.randf_range(-25, 25)), rack_wood_mat)
				tris += int(r_res.tris)
				draws += int(r_res.draws)
				swayers.append_array(r_res.swayers)
			elif kind == "bog_plank_walkway":
				var bmi := MeshInstance3D.new()
				bmi.mesh = _make_bog_boardwalk_mesh()
				bmi.position = Vector3(p2.x, 0.14, p2.y)
				bmi.scale = Vector3(0.45, 0.65, 0.42)
				bmi.rotation = Vector3(0, deg_to_rad(0.0 if (c.x + c.y) % 2 == 0 else 90.0), 0)
				bmi.material_override = plank_wood_mat
				bmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				root.add_child(bmi)
				tris += _mesh_tris(bmi.mesh)
				draws += 1
			elif kind == "bog_rot_fungi":
				var is_purp := rng.randf() < 0.42
				var smat := sk_purp_3 if is_purp else sk_em_3
				flora.append([m_s3, smat, Vector3(p2.x, 0.22, p2.y), Vector3(0, rng.randf_range(0, 360), 0), Vector3.ONE * rng.randf_range(0.65, 0.92)])
				flora.append([m_s1, sk_cyan_1 if not is_purp else sk_purp_3, Vector3(p2.x + 0.30, 0.21, p2.y - 0.22), Vector3(0, rng.randf_range(0, 360), 0), Vector3.ONE * 0.48])
				var lc := Color(0.60, 0.16, 1.0) * 2.6 if is_purp else Color(0.08, 0.96, 0.56) * 2.8
				light_candidates.append([p2, lc, 4.8, 0.96, "pulse"])

		# Guaranteed glowing mushroom bouquet & ferns around EVERY room perimeter so every chamber glows like Swamp Cave v21!
		for ri in rooms.size():
			var r: Rect2i = rooms[ri]
			var is_boss := boss_room.has_area() and r == boss_room
			var anchors: Array[Vector2i] = [
				Vector2i(r.position.x, r.position.y),
				Vector2i(r.end.x - 1, r.position.y),
				Vector2i(r.position.x, r.end.y - 1),
			]
			if is_boss:
				anchors.append(Vector2i(r.end.x - 1, r.end.y - 1))
			for ai in anchors.size():
				var ac: Vector2i = anchors[ai]
				if not fc.has(ac) or portal_clear.has(ac):
					continue
				var ap2: Vector2 = to_world.call(ac)
				var is_purp := ((ri + ai) % 2 == 1)
				var smat := sk_purp_3 if is_purp else (sk_em_3 if ai == 0 else sk_cyan_1)
				flora.append([m_s3, smat, Vector3(ap2.x, 0.22, ap2.y), Vector3(0, rng.randf_range(0, 360), 0), Vector3.ONE * rng.randf_range(0.72, 0.96)])
				flora.append([m_s1, sk_cyan_1 if not is_purp else sk_purp_3, Vector3(ap2.x + 0.34, 0.21, ap2.y + 0.22), Vector3(0, rng.randf_range(0, 360), 0), Vector3.ONE * 0.54])
				flora.append([m_fern, sk_fern, Vector3(ap2.x - 0.35, 0.20, ap2.y + 0.28), Vector3(0, rng.randf_range(0, 360), 0), Vector3.ONE * 0.82])
				var hmi := MeshInstance3D.new()
				var hq := QuadMesh.new()
				hq.size = Vector2(1.45, 1.45)
				hmi.mesh = hq
				hmi.position = Vector3(ap2.x, 0.85, ap2.y)
				hmi.material_override = SwampKit.air(Vector3(0.42, 0.14, 0.64) if is_purp else Vector3(0.08, 0.54, 0.52))
				hmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				root.add_child(hmi)
				tris += 2
				draws += 1
				if ai == 0 or is_boss:
					var lc := Color(0.60, 0.16, 1.0) * 2.6 if is_purp else Color(0.08, 0.96, 0.68) * 2.9
					light_candidates.append([ap2, lc, 5.4 if is_boss else 4.8, 0.98, "pulse"])

		# Place owner's real 3D Treasure Chests (`st_chest`) inside dead-end treasure alcoves & Boss Chamber!
		var has_chest_w := false
		for ch: Dictionary in lay.get("chests", []):
			var cc: Vector2i = ch.cell
			var cp2: Vector2 = to_world.call(cc)
			var is_boss_ch := bool(ch.get("boss", false))
			var cpos := Vector3(cp2.x, 0.24, cp2.y)
			if not has_chest_w and not is_boss_ch:
				first_chest_w = cpos
				has_chest_w = true
			var sc_ch := 1.48 if is_boss_ch else 1.24
			if chests:
				rock_specs.append(["st_chest", false, cpos, Vector3(0, 45.0, 0), Vector3.ONE * sc_ch, chest_mat, 0.0])
			# Flanking wax candle + subtle warm golden treasure aura so dead-end chests read clearly in close-up & overview!
			var cand_pos := cpos + Vector3(-0.78, 0.0, 0.42)
			rock_specs.append(["cr_candle_cluster", false, cand_pos, Vector3(0, 28, 0), Vector3.ONE * 1.12, bog_candles_mat, 0.0])
			var cfl := Fx3D.make("flame", cand_pos + Vector3(0.0, 0.28, 0.0), 0.16)
			root.add_child(cfl)
			flames.append({"node": cfl, "power": 1.05, "dice": rng.randf()})
			draws += 1
			var ch_halo := MeshInstance3D.new()
			var ch_q := QuadMesh.new()
			ch_q.size = Vector2(2.35 if is_boss_ch else 1.85, 2.35 if is_boss_ch else 1.85)
			ch_halo.mesh = ch_q
			ch_halo.position = cpos + Vector3(0.0, 0.82, 0.0)
			ch_halo.material_override = SwampKit.air(Vector3(0.72, 0.46, 0.12))
			ch_halo.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			root.add_child(ch_halo)
			tris += 2
			draws += 1
			light_candidates.push_front([cp2, Color(1.0, 0.68, 0.18) * 3.6, 5.4, 1.05, "fire"])

		# Floating lily pads on shallow bog water cells
		for c: Vector2i in fc:
			if String(floor_kind.get(c, "")) == "water" and posmod(hash([c.x, c.y, seed_val]), 3) == 0:
				var wp2: Vector2 = to_world.call(c)
				flora.append([SwampKit.growth("lily", posmod(c.x + c.y, 3)), sk_lily, Vector3(wp2.x, 0.11, wp2.y), Vector3(0, rng.randf_range(0, 360), 0), Vector3.ONE * 0.95])

		# 4. Real Level Portals snapped cleanly against each portal room's camera-visible back cavern wall (-X or -Z)!
		var snap_back_wall := func(start_c: Vector2i) -> Dictionary:
			var best_c := start_c
			var best_yaw := 0.0
			var best_d := 999
			for dy in range(-5, 3):
				for dx in range(-5, 3):
					var c := start_c + Vector2i(dx, dy)
					if not fc.has(c):
						continue
					var wall_z := (not fc.has(c + Vector2i(0, -1))) and fc.has(c + Vector2i(0, 1))
					var wall_x := (not fc.has(c + Vector2i(-1, 0))) and fc.has(c + Vector2i(1, 0))
					if wall_z or wall_x:
						var d := dx * dx + dy * dy
						if d < best_d:
							best_d = d
							best_c = c
							best_yaw = 0.0 if wall_z else PI * 0.5
			return {"cell": best_c, "yaw": best_yaw}

		if up_cell.x > -900000:
			var u_snap: Dictionary = snap_back_wall.call(up_cell)
			var up_p2: Vector2 = to_world.call(u_snap.cell as Vector2i)
			var up_kind := "entrance" if lvl == 1 else "up"
			var pfx_u := _place_swamp_portal_fx(root, Vector3(up_p2.x, 0.25, up_p2.y), float(u_snap.yaw), up_kind, 0.92)
			tris += int(pfx_u.tris)
			draws += int(pfx_u.draws)
			var u_col := Color(1.0, 0.96, 0.72) * 4.8 if lvl == 1 else Color(1.0, 0.76, 0.42) * 3.8
			light_candidates.push_front([up_p2, u_col, 6.8 if lvl == 1 else 5.8, 1.20, "pulse"])

		if down_cell.x > -900000:
			var d_snap: Dictionary = snap_back_wall.call(down_cell)
			var dn_p2: Vector2 = to_world.call(d_snap.cell as Vector2i)
			var pfx_d := _place_swamp_portal_fx(root, Vector3(dn_p2.x, 0.25, dn_p2.y), float(d_snap.yaw), "down", 0.92)
			tris += int(pfx_d.tris)
			draws += int(pfx_d.draws)
			light_candidates.push_front([dn_p2, Color(0.06, 0.94, 0.84) * 3.8, 6.0, 1.15, "pulse"])

		var rp_added := _place_props(root, rock_specs)
		tris += int(rp_added.tris)
		draws += int(rp_added.draws)
		var sf_added := _place_mesh_specs(root, flora)
		tris += int(sf_added.tris)
		draws += int(sf_added.draws)

		# Register up to 24 LightGrid pools cleanly (respecting 32-light cap!)
		var max_lights := mini(light_candidates.size(), 24)
		for li in max_lights:
			var ls: Array = light_candidates[li]
			var lid := -1
			if grid != null:
				lid = grid.add((ls[0] as Vector2) + at, ls[1], float(ls[2]), float(ls[3]), 0.92)
			lights.append({
				"id": lid, "base_color": ls[1], "mode": ls[4], "speed": 1.2,
				"dice": _det_float(["bog_ly", lvl, li]),
			})

	var entry := {
		"style": "swamp_cave", "level": lvl, "node": root, "grid": grid, "lights": lights,
		"flames": flames, "swayers": swayers, "tris": tris, "draws": draws,
		"center": Vector3(center_w.x, 0.30, center_w.y),
		"up_world": Vector3((to_world.call(up_cell) as Vector2).x, 0.26, (to_world.call(up_cell) as Vector2).y) if up_cell.x > -900000 else Vector3(center_w.x, 0.26, center_w.y),
		"down_world": Vector3((to_world.call(down_cell) as Vector2).x, 0.26, (to_world.call(down_cell) as Vector2).y) if down_cell.x > -900000 else Vector3(center_w.x, 0.26, center_w.y),
		"boss_world": Vector3((to_world.call(boss_room.get_center()) as Vector2).x, 0.26, (to_world.call(boss_room.get_center()) as Vector2).y) if boss_room.has_area() else Vector3(center_w.x, 0.26, center_w.y),
		"chest_world": first_chest_w,
		"missing_models": missing_models_for("swamp_cave"),
	}
	_rooms.append(entry)
	return entry


# --- SAMPLE ROOM 2: CORRUPTED OASIS v21 (S5-14 — Ground-Up Wide Open Desert Canyon Arena matching Reference Art!) ---

func build_corrupted_oasis_room(grid: LightGrid, seed_val: int = 7) -> Dictionary:
	var root := Node3D.new()
	root.name = "CorruptedOasisSample"
	add_child(root)

	var lights: Array[Dictionary] = []
	var flames: Array[Dictionary] = []
	var tris := 0
	var draws := 0

	var cry_ur_2d := _scr(2.65, -2.55)
	var cry_mr_2d := _scr(3.05, 2.35)
	var cry_back_2d := _scr(2.15, -6.95)
	var cry_ul_2d := _scr(-2.75, -1.35)
	var cry_ll_2d := _scr(-3.05, 4.65)

	if _live:
		# 1. Bespoke 96x96 Wide-Open Sun-Drenched Desert Canyon Arena (~7.6 units wide walkable golden sand floor!).
		var floor_mi := _build_sculpted_terrain(96, 13.0, 20.0, func(sx: float, sy: float) -> Dictionary:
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

		# 2. Authentic Desert Mountain Canyon Walls (100% camera-facing Mountains v6 mk_* + mirrored ~ pieces, yaw 28..62 deg,
		#    ZERO open backs, ZERO artificial floating shadow bands!) + Real Fluted Desert Sandstone Stalagmites (`mi_rock_stalag_a/b`)!
		var rock_mat := _oasis_canyon_rock_material()
		var bone_mat := _oasis_bone_material()

		var props: Array = []
		# Distant Upper Canyon Bend Desert Mountain Cliffs (curves naturally into sunlit golden desert haze — ZERO flat runway!)
		for bk: Array in [
			["mk_buttress_b", -5.8, -11.8, -0.70, 36, Vector3(0.92, 0.90, 0.82)],
			["mk_outcrop_a", -3.4, -14.2, -0.58, 42, Vector3(1.28, 1.24, 1.14)],
			["mk_buttress_b~", 4.6, -11.8, -0.70, 54, Vector3(0.96, 0.92, 0.86)],
			["mk_outcrop_a~", 6.0, -9.6, -0.60, 48, Vector3(1.26, 1.22, 1.14)],
			["mk_outcrop_a~", 5.2, -7.2, -0.60, 52, Vector3(1.20, 1.12, 1.08)],
			# Curving distant right-shoulder canyon wall turning the far pass gracefully!
			["mk_outcrop_a~", 2.4, -14.8, -0.56, 50, Vector3(1.32, 1.22, 1.18)],
			["mk_boulder_a~", 0.2, -13.6, -0.22, 46, Vector3(1.25, 0.86, 1.18)],
			["mk_boulder_b", -1.4, -11.4, -0.18, 38, Vector3(0.98, 0.66, 0.92)],
		]:
			var p2 := _scr(float(bk[1]), float(bk[2]))
			props.append([bk[0], false, Vector3(p2.x, _oasis_y(float(bk[1]), float(bk[2])) + float(bk[3]), p2.y), Vector3(0, float(bk[4]), 0), bk[5], rock_mat])

		# Outer Left Monumental Desert Mountain Rim (bowed WIDE OUT in mid-arena for a truly open desert oasis cavern!)
		for lf: Array in [
			["mk_outcrop_a", -6.65, -8.4, -0.62, 34, Vector3(1.18, 1.32, 1.06)],
			["mk_buttress_b", -7.55, -3.4, -0.72, 42, Vector3(0.76, 0.82, 0.68)],
			["mk_outcrop_a", -7.35, 1.6, -0.62, 38, Vector3(1.18, 1.26, 1.06)],
			["mk_buttress_a", -7.35, 6.4, -0.68, 46, Vector3(0.74, 0.72, 0.66)],
			["mk_outcrop_a", -6.35, 11.0, -0.58, 40, Vector3(1.18, 1.08, 1.04)],
			["mk_boulder_a", -4.95, 13.8, -0.30, 38, Vector3(1.42, 0.92, 1.34)],
			# Stepped flat-topped foreground lower-left sandstone mesa shelf
			["mk_boulder_a", -5.25, 9.15, -0.16, 42, Vector3(1.36, 0.82, 1.26)],
			["mk_boulder_b", -5.35, 5.55, -0.20, 48, Vector3(1.22, 0.78, 1.14)],
		]:
			var p2 := _scr(float(lf[1]), float(lf[2]))
			props.append([lf[0], false, Vector3(p2.x, _oasis_y(float(lf[1]), float(lf[2])) + float(lf[3]), p2.y), Vector3(0, float(lf[4]), 0), lf[5], rock_mat])

		# Outer Right Monumental Desert Mountain Rim (bowed wide out + mirrored ~ pieces, yaw 44..60 deg — ZERO open backs!)
		# + SIGNATURE MASSIVE UPPER-RIGHT SANDSTONE OVERHANG PLATEAU (exact Top-Left & Top-Right ref panels!)
		for rf: Array in [
			["mk_outcrop_a~", 6.65, -7.2, -0.62, 54, Vector3(1.20, 1.28, 1.08)],
			["mk_buttress_b~", 7.35, -2.0, -0.72, 48, Vector3(0.78, 0.80, 0.68)],
			["mk_outcrop_a~", 7.35, 3.0, -0.62, 52, Vector3(1.18, 1.18, 1.06)],
			["mk_buttress_a~", 7.15, 7.8, -0.68, 46, Vector3(0.74, 0.70, 0.64)],
			["mk_outcrop_a~", 6.15, 11.8, -0.58, 50, Vector3(1.18, 1.02, 1.04)],
			["mk_boulder_a~", 4.75, 13.8, -0.30, 52, Vector3(1.38, 0.88, 1.30)],
			# SIGNATURE BROAD FLAT-TOPPED UPPER-RIGHT DESERT MOUNTAIN OVERHANG SHELF (jutting cleanly over ruby alcove!)
			["mk_outcrop_a~", 5.35, -3.45, 0.42, 48, Vector3(1.08, 0.72, 1.04)],
			["mk_boulder_a~", 4.65, -3.65, 0.68, 52, Vector3(1.88, 0.90, 1.64)],
			["mk_boulder_b~", 4.85, -1.05, 0.62, 44, Vector3(1.72, 0.84, 1.54)],
			["mk_boulder_c~", 4.55, -5.35, 0.50, 56, Vector3(1.52, 0.78, 1.42)],
			# Stepped lower-right desert canyon rim shelf
			["mk_boulder_a~", 5.35, 5.45, -0.14, 48, Vector3(1.30, 0.80, 1.22)],
			["mk_boulder_c~", 5.05, 9.15, -0.16, 42, Vector3(1.26, 0.76, 1.18)],
		]:
			var p2 := _scr(float(rf[1]), float(rf[2]))
			props.append([rf[0], false, Vector3(p2.x, _oasis_y(float(rf[1]), float(rf[2])) + float(rf[3]), p2.y), Vector3(0, float(rf[4]), 0), rf[5], rock_mat])

		# SCULPTED DESERT MOUNTAIN STALAGMITES & HOODOO SPIRES (100% real Desert Mountain mk_outcrop_a / mk_buttress_b / mk_boulder
		# narrowed into jagged fractured sandstone spires — ZERO smooth low-poly traffic cones!)
		for stg: Array in [
			# Upper-left shadowed canyon alcove & torch niche Desert Mountain stalagmite spires!
			["mk_buttress_b", -4.45, -6.45, -0.25, 38, Vector3(0.24, 0.36, 0.24)],
			["mk_outcrop_a", -5.05, -5.25, -0.20, 44, Vector3(0.36, 0.72, 0.36)],
			["mk_outcrop_a~", -3.75, -7.85, -0.20, 50, Vector3(0.32, 0.64, 0.32)],
			# Framing the gnarled dead-tree boulder mound & mid-left wall skirt!
			["mk_outcrop_a", -4.35, -2.25, -0.20, 40, Vector3(0.38, 0.68, 0.38)],
			["mk_buttress_b", -4.85, 1.75, -0.24, 36, Vector3(0.24, 0.34, 0.24)],
			["mk_outcrop_a~", -4.65, 6.75, -0.20, 48, Vector3(0.36, 0.64, 0.36)],
			# Upper-right overhang & ruby crystal alcove Desert Mountain stalagmite spires!
			["mk_buttress_b~", 4.25, -5.95, -0.24, 52, Vector3(0.25, 0.36, 0.25)],
			["mk_outcrop_a~", 3.95, -3.15, -0.20, 46, Vector3(0.34, 0.62, 0.34)],
			["mk_buttress_b~", 4.65, -0.35, -0.24, 50, Vector3(0.24, 0.34, 0.24)],
			["mk_outcrop_a", 4.35, 2.05, -0.20, 42, Vector3(0.34, 0.64, 0.34)],
			["mk_outcrop_a~", 4.65, 3.95, -0.20, 54, Vector3(0.36, 0.66, 0.36)],
			["mk_outcrop_a~", 4.25, 7.25, -0.20, 48, Vector3(0.32, 0.58, 0.32)],
			# Distant sunlit upper canyon pass Desert Mountain hoodoo pillars + compact open-arena rock spires!
			["mk_outcrop_a~", 2.05, -10.95, -0.22, 50, Vector3(0.38, 0.72, 0.38)],
			["mk_outcrop_a", -1.95, -10.35, -0.22, 38, Vector3(0.34, 0.66, 0.34)],
			["mk_boulder_b", 2.15, 4.35, -0.14, 44, Vector3(0.46, 0.88, 0.46)],
			["mk_boulder_a~", -0.82, 7.25, -0.14, 48, Vector3(0.42, 0.82, 0.42)],
		]:
			var p2 := _scr(float(stg[1]), float(stg[2]))
			props.append([stg[0], false, Vector3(p2.x, _oasis_y(float(stg[1]), float(stg[2])) + float(stg[3]), p2.y), Vector3(0, float(stg[4]), 0), stg[5], rock_mat])

		# Grounded Desert Rock Piles anchoring crystal crevices & stalagmite feet!
		for rp_i: Array in [
			["st_rock_pile_a", 3.45, -2.55, -0.08, 32, Vector3(1.08, 0.94, 1.08)],
			["st_rock_pile_b", -3.55, 4.45, -0.08, -42, Vector3(1.08, 0.94, 1.08)],
			["st_rock_pile_a", 3.65, 2.55, -0.08, 114, Vector3(1.05, 0.90, 1.05)],
			["st_rock_pile_b", -2.85, -3.55, -0.08, 64, Vector3(1.05, 0.90, 1.05)],
		]:
			var p2 := _scr(float(rp_i[1]), float(rp_i[2]))
			props.append([rp_i[0], false, Vector3(p2.x, _oasis_y(float(rp_i[1]), float(rp_i[2])) + float(rp_i[3]), p2.y), Vector3(0, float(rp_i[4]), 0), rp_i[5], rock_mat, 4.0])

		# Sculptural Multi-Boulder Clusters (camera-facing mk_boulder_a..d & ~ + mk_rubble_a scree aprons!):
		for bd: Array in [
			# Dense overlapping Desert Mountain boulder ring cradling the gnarled dead-tree root crown (exact Top-Left ref!)
			["mk_boulder_a", -3.25, -2.65, -0.16, 36, Vector3(1.12, 0.84, 1.08)],
			["mk_boulder_b~", -2.45, -3.65, -0.14, 52, Vector3(0.88, 0.64, 0.84)],
			["mk_boulder_c", -1.45, -3.15, -0.14, 44, Vector3(0.68, 0.46, 0.66)],
			["mk_boulder_d~", -2.85, -1.75, -0.14, 38, Vector3(0.72, 0.48, 0.68)],
			["mk_boulder_c", -1.55, -1.95, -0.12, 50, Vector3(0.58, 0.38, 0.56)],
			["mk_boulder_d", -2.25, -1.55, -0.10, 42, Vector3(0.52, 0.34, 0.50)],
			["mk_rubble_a", -1.95, -1.45, -0.06, 46, Vector3(1.05, 0.92, 1.05)],
			# Chunky Multi-Stone Open-Arena Formation #1 (mid-lower-right, matches Top-Left & Top-Right ref boulder clusters!)
			["mk_boulder_a~", 1.65, 4.15, -0.16, 48, Vector3(0.86, 0.58, 0.82)],
			["mk_boulder_b", 2.35, 4.65, -0.14, 38, Vector3(0.62, 0.44, 0.60)],
			["mk_boulder_d", 1.02, 4.55, -0.12, 54, Vector3(0.50, 0.36, 0.48)],
			["mk_rubble_a", 1.55, 4.85, -0.06, 42, Vector3(0.85, 0.78, 0.85)],
			# Chunky Multi-Stone Open-Arena Formation #2 (lower-center-left rocky mound with dry scrub!)
			["mk_boulder_b", -0.45, 7.15, -0.16, 40, Vector3(0.86, 0.58, 0.82)],
			["mk_boulder_c~", -1.18, 7.55, -0.14, 52, Vector3(0.64, 0.44, 0.62)],
			["mk_boulder_d", 0.28, 7.65, -0.12, 46, Vector3(0.52, 0.36, 0.50)],
			["mk_rubble_a~", -0.42, 7.85, -0.06, 48, Vector3(0.82, 0.75, 0.82)],
			# Chunky Multi-Stone Formation #3 (mid-right beside the crystal alcove)
			["mk_boulder_c~", 2.55, 0.75, -0.14, 52, Vector3(0.76, 0.52, 0.74)],
			["mk_boulder_d", 2.08, 1.35, -0.12, 40, Vector3(0.48, 0.34, 0.48)],
			["mk_boulder_b~", 3.15, 0.25, -0.16, 46, Vector3(0.72, 0.52, 0.70)],
			# Grounding boulders & rubble aprons framing overhang, alcoves & left ribcage
			["mk_boulder_b~", 3.65, -4.35, -0.16, 52, Vector3(0.96, 0.72, 0.94)],
			["mk_boulder_c", 3.55, -1.65, -0.14, 44, Vector3(0.84, 0.60, 0.82)],
			["mk_boulder_d~", 2.25, -4.85, -0.14, 48, Vector3(0.62, 0.46, 0.60)],
			["mk_boulder_a~", 3.85, 2.35, -0.16, 50, Vector3(0.90, 0.68, 0.88)],
			["mk_boulder_b", 3.65, 3.85, -0.14, 42, Vector3(0.82, 0.60, 0.80)],
			["mk_boulder_c", -3.95, 0.85, -0.16, 38, Vector3(0.90, 0.66, 0.88)],
			["mk_boulder_b", -3.85, 2.55, -0.16, 46, Vector3(0.88, 0.64, 0.86)],
			["mk_boulder_a", -4.15, 5.15, -0.16, 42, Vector3(0.94, 0.70, 0.92)],
			["mk_boulder_d", -2.35, 5.25, -0.14, 52, Vector3(0.60, 0.44, 0.58)],
			["mk_boulder_d", -2.05, 0.45, -0.12, 38, Vector3(0.58, 0.40, 0.56)],
			["mk_boulder_b~", 1.85, 8.75, -0.14, 48, Vector3(0.82, 0.56, 0.80)],
			["mk_boulder_c", -2.45, 9.65, -0.16, 40, Vector3(0.88, 0.62, 0.86)],
			["mk_boulder_a~", 2.85, 10.65, -0.16, 52, Vector3(0.92, 0.64, 0.90)],
			# Foreground lower canyon framing boulder islands & rubble aprons (zero bare bottom strip!)
			["mk_boulder_b", -1.95, 11.35, -0.15, 42, Vector3(0.76, 0.50, 0.72)],
			["mk_boulder_d~", -1.18, 11.75, -0.12, 50, Vector3(0.46, 0.32, 0.44)],
			["mk_rubble_a", -1.65, 11.85, -0.06, 44, Vector3(0.85, 0.76, 0.85)],
			["mk_boulder_c~", 1.75, 11.85, -0.14, 48, Vector3(0.68, 0.46, 0.66)],
			["mk_rubble_a~", 1.25, 12.15, -0.06, 46, Vector3(0.78, 0.72, 0.78)],
			["mk_boulder_d", -2.75, -6.85, -0.16, 42, Vector3(0.88, 0.66, 0.86)],
			["mk_boulder_b~", 3.15, -7.45, -0.16, 48, Vector3(0.92, 0.68, 0.90)],
			["mk_rubble_a", -3.45, -4.55, -0.06, 44, Vector3(1.05, 0.90, 1.05)],
			["mk_rubble_a~", 3.35, -3.55, -0.06, 48, Vector3(1.05, 0.90, 1.05)],
			["mk_rubble_a", -3.55, 2.85, -0.06, 42, Vector3(1.00, 0.88, 1.00)],
			["mk_rubble_a~", 3.45, 3.15, -0.06, 50, Vector3(1.00, 0.88, 1.00)],
		]:
			var p2 := _scr(float(bd[1]), float(bd[2]))
			props.append([bd[0], false, Vector3(p2.x, _oasis_y(float(bd[1]), float(bd[2])) + float(bd[3]), p2.y), Vector3(0, float(bd[4]), 0), bd[5], rock_mat])

		# 120 Solidly-Embedded Small & Medium Dusty Angular Sandstone Pebbles & Scree Fans across the wide canyon floor!
		var r_rng := RandomNumberGenerator.new()
		r_rng.seed = seed_val * 71 + 43
		for i in 120:
			var side_s := -1.0 if (i % 2 == 0) else 1.0
			var sy := lerpf(-10.5, 12.2, float(i) / 119.0) + r_rng.randf_range(-0.55, 0.55)
			var is_in_arena := (i % 4 == 0)
			var dist_r := r_rng.randf_range(0.65, 2.45) if is_in_arena else r_rng.randf_range(2.25, 4.45)
			var sx := _oasis_path_cx(sy) + side_s * dist_r
			if Vector2(sx + 0.25, sy - 1.45).length() < 1.15 or Vector2(sx + 3.10, sy - 3.35).length() < 1.15:
				continue
			var p2 := _scr(sx, sy)
			var use_scree := (i % 3 == 0)
			var pid: String = ("mi_rock_scree_a" if i % 6 == 0 else "mi_rock_scree_b") if use_scree else (["mk_boulder_d", "mk_boulder_c", "mk_boulder_d~"][i % 3])
			var s_sc := r_rng.randf_range(0.14, 0.28) if is_in_arena else r_rng.randf_range(0.20, 0.42)
			var yaw_p := r_rng.randf_range(0, 360) if use_scree else (45.0 + r_rng.randf_range(-18.0, 18.0))
			props.append([pid, false, Vector3(p2.x, _oasis_y(sx, sy) - 0.10, p2.y), Vector3(0, yaw_p, 0), Vector3(s_sc, s_sc * 0.68, s_sc), rock_mat, 4.0 if use_scree else 0.0])

		# Matte weathered desert horned skull & scattered bones framing the collapsed beast ribcage (mid-left alcove!).
		var sk_2d := _scr(-2.55, 3.85)
		var bn_2d := _scr(-3.18, 3.05)
		props.append(["de_skull", false, Vector3(sk_2d.x, _oasis_y(-2.55, 3.85) + 0.02, sk_2d.y), Vector3(8, 56, -12), Vector3.ONE * 0.84, bone_mat])
		props.append(["cr_bones", false, Vector3(bn_2d.x, _oasis_y(-3.18, 3.05) + 0.01, bn_2d.y), Vector3(0, -34, 0), Vector3.ONE * 1.15, bone_mat])

		var p_added := _place_props(root, props, true)
		tris += int(p_added.tris)
		draws += int(p_added.draws)

		# 4. Real tr_bark-textured Gnarled Ancient Desert Bonsai Dead-Tree gripping the Desert Mountain boulder ring (Top-Left ref!)
		#    + Sculptural 3D Dried-Crimson Corruption Briars & Tendrils bursting from every corruption pocket!
		var tree_mat := _oasis_dead_tree_material()
		var tree_mi := MeshInstance3D.new()
		tree_mi.name = "OasisGnarledDeadTree"
		tree_mi.mesh = _make_desert_dead_tree_world_mesh(-2.35, -2.45)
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

		# 5. Collapsed Sun-Bleached Ancient Beast Ribcage nestled cleanly into the mid-left rocky alcove (Bottom-Left ref!).
		var rib_2d := _scr(-3.10, 3.35)
		var rib_mi := MeshInstance3D.new()
		rib_mi.name = "OasisBleachedRibcage"
		rib_mi.mesh = _make_bleached_ribcage_mesh()
		rib_mi.position = Vector3(rib_2d.x, _oasis_y(-3.10, 3.35) - 0.06, rib_2d.y)
		rib_mi.rotation = Vector3(deg_to_rad(14.0), deg_to_rad(38.0), deg_to_rad(-24.0))
		rib_mi.material_override = bone_mat
		rib_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON
		root.add_child(rib_mi)
		tris += _mesh_tris(rib_mi.mesh)
		draws += 1

		# 6. Natural Dry Canyon Grass-Tussocks & Gnarled Woody Desert Scrub tucked beside boulder islands & cliff skirts!
		var scrub_mat := _bog_wood_material(Color(0.36, 0.28, 0.19), 0.0, Vector3(0.24, 0.165, 0.118), true)
		var scrub_mesh := _make_desert_scrub_mesh()
		var scrub_specs: Array = []
		for sc_sp: Array in [
			[1.35, 3.85, 1.05, 24], [2.05, 4.45, 0.88, -42], [-0.15, 6.85, 1.08, 62],
			[-0.95, 7.35, 0.92, -28], [2.35, 0.55, 0.96, 44], [-1.95, 0.35, 0.90, -52],
			[-2.45, 5.15, 0.94, 74], [2.75, -1.55, 0.88, 18], [1.65, 8.55, 1.00, -14],
			[-2.15, 9.35, 0.96, 112], [3.15, 3.45, 0.92, -78], [-2.55, -4.25, 0.90, 34],
			[-1.25, -3.55, 0.84, -64], [2.45, -4.55, 0.86, 88], [0.85, 9.65, 0.90, -32],
			[-1.65, 11.05, 1.02, 28], [1.45, 11.55, 0.96, -54], [-2.55, 7.65, 0.94, 44],
			[2.55, 6.85, 0.92, -38], [2.35, -2.05, 0.90, 62], [-2.85, 4.35, 0.88, -22],
		]:
			var p2 := _scr(float(sc_sp[0]), float(sc_sp[1]))
			scrub_specs.append([scrub_mesh, scrub_mat, Vector3(p2.x, _oasis_y(float(sc_sp[0]), float(sc_sp[1])) - 0.04, p2.y), Vector3(0, float(sc_sp[3]), 0), Vector3.ONE * float(sc_sp[2])])
		var sc_added := _place_mesh_specs(root, scrub_specs, true)
		tris += int(sc_added.tris)
		draws += int(sc_added.draws)

		# 7. Seven Bold, Unobstructed Jagged Obsidian-Garnet Crystal Clusters bursting from dark Desert Mountain crevices!
		var crystal_specs: Array = []
		_append_crystal_bed(crystal_specs, 2.65, -2.55, 18, 0.96, 0.08, seed_val + 1)
		_append_crystal_bed(crystal_specs, 3.05, 2.35, 18, 0.94, 0.34, seed_val + 2)
		_append_crystal_bed(crystal_specs, 2.15, -6.95, 15, 0.62, 0.56, seed_val + 3)
		_append_crystal_bed(crystal_specs, -2.75, -1.35, 16, 0.96, 0.72, seed_val + 4)
		_append_crystal_bed(crystal_specs, -3.05, 4.65, 17, 0.86, 0.88, seed_val + 5)
		_append_crystal_bed(crystal_specs, -3.45, 8.15, 15, 0.92, 0.22, seed_val + 6)
		_append_crystal_bed(crystal_specs, 2.85, 7.35, 15, 0.78, 0.64, seed_val + 7)
		var c_added := _place_crystals(root, crystal_specs, true)
		tris += int(c_added.tris)
		draws += int(c_added.draws)

		# 8. Soft Warm Golden-Dust Sunbeam Shafts pouring diagonally down from the upper desert canyon sky!
		var sb_mat := _oasis_sunbeam_material()
		sb_mat.set_shader_parameter("intensity", 0.095)
		for sb: Array in [
			[_scr(-1.35, -7.2), 5.4, Vector3(4.8, 9.2, 1.0), Vector3(-16, 45, 28)],
			[_scr(0.45, -4.6), 5.2, Vector3(3.8, 8.2, 1.0), Vector3(-16, 45, 28)],
			[_scr(-0.45, -10.8), 5.8, Vector3(5.2, 9.6, 1.0), Vector3(-16, 45, 26)],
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

		# Distant warm amber canyon brazier/torch glint tucked clearly inside the upper-left shadowed rock cleft (Top-Right & Bottom-Left ref!).
		var torch_2d := _scr(-3.25, -5.85)
		var torch_pos := Vector3(torch_2d.x, _oasis_y(-3.25, -5.85) + 0.62, torch_2d.y)
		var t_fl := Fx3D.make("flame", torch_pos, 0.28)
		root.add_child(t_fl)
		flames.append({"node": t_fl, "power": 1.12, "dice": 0.61})
		var th_mi := MeshInstance3D.new()
		var th_q := QuadMesh.new()
		th_q.size = Vector2(1.95, 1.95)
		th_mi.mesh = th_q
		th_mi.position = torch_pos + Vector3(0.0, 0.08, 0.0)
		th_mi.material_override = SwampKit.air(Vector3(0.82, 0.40, 0.09))
		th_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(th_mi)
		tris += 2
		draws += 2

		# Drifting warm sunlit dust motes floating through the wide desert canyon air!
		var parts := _make_underground_particles(0.0, Color(1.0, 0.84, 0.56), Color(0.90, 0.30, 0.24), Vector3(16.0, 3.6, 16.0), 46, seed_val + 17)
		parts.name = "OasisSunlitDustMotes"
		parts.position = Vector3(13.0, 1.0, 13.0)
		root.add_child(parts)
		tris += 92
		draws += 1

	# 9. Localized pulsing deep-ruby & deep-violet LightGrid pools glowing softly on dark stalagmite alcoves!
	var lspecs: Array = [
		[cry_ur_2d, Color(1.0, 0.08, 0.08) * 2.5, 3.8, 0.98, "pulse", 1.75, 0.00],
		[cry_mr_2d, Color(1.0, 0.09, 0.09) * 2.4, 3.8, 0.98, "pulse", 1.55, 0.26],
		[cry_back_2d, Color(0.56, 0.14, 0.96) * 2.2, 4.0, 0.96, "pulse", 1.65, 0.48],
		[cry_ul_2d, Color(1.0, 0.08, 0.08) * 2.4, 3.6, 0.96, "pulse", 1.50, 0.74],
		[cry_ll_2d, Color(0.66, 0.12, 0.88) * 1.85, 3.0, 0.94, "pulse", 1.42, 0.36],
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
		var is_splinter := i >= count - 4
		var dist := rng.randf_range(0.0, 0.20) if is_hero else (rng.randf_range(0.40, 0.86) if is_splinter else rng.randf_range(0.18, 0.52))
		var ix := sx + cos(ang) * dist
		var iy := sy + sin(ang) * dist * 1.12
		var p2 := _scr(ix, iy)
		var pid := "mi_crystal_wall_a" if (i % 2 == 0) else "mi_crystal_wall_b"
		# Compact, jewel-dark jagged blood-garnet crystal shards matching the subtle scale in the Corrupted Oasis reference!
		var xz_s := rng.randf_range(0.66, 0.92) if is_hero else (rng.randf_range(0.24, 0.42) if is_splinter else rng.randf_range(0.42, 0.66))
		var y_s := rng.randf_range(1.65, 2.45) if is_hero else (rng.randf_range(0.58, 1.05) if is_splinter else rng.randf_range(0.98, 1.62))
		var tilt_x := rng.randf_range(-28.0, 28.0) if not is_hero else rng.randf_range(-16.0, 16.0)
		var tilt_z := rng.randf_range(-28.0, 28.0) if not is_hero else rng.randf_range(-16.0, 16.0)
		var yaw := rng.randf_range(0.0, 360.0)
		out.append([pid, Vector3(p2.x, _oasis_y(ix, iy) - 0.05, p2.y), Vector3(tilt_x, yaw, tilt_z), Vector3(xz_s, y_s, xz_s), fposmod(base_phase + float(i) * 0.09, 1.0), hue_mix])


static func _append_curved_tube(st: SurfaceTool, pts: Array[Vector3], rads: Array[float], sides: int = 7, uv_tile: float = 1.6, gnarl_amp: float = 0.14, fixed_ref: Vector3 = Vector3.ZERO) -> void:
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
		var ref := fixed_ref if (fixed_ref.length_squared() > 0.1 and absf(tangent.dot(fixed_ref)) < 0.94) else (Vector3.UP if absf(tangent.y) < 0.88 else Vector3.RIGHT)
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
	# Dense intertwined gnarled cavern root-walls (30 main trunks + 60 curling rootlets) gripping the WIDER v21 banks!
	var rng := RandomNumberGenerator.new()
	rng.seed = 319
	for idx in 30:
		var side_s := -1.0 if (idx % 2 == 0) else 1.0
		var sy0 := lerpf(-9.8, 11.4, float(idx) / 29.0) + rng.randf_range(-0.4, 0.4)
		var cx := _swamp_path_cx(sy0)
		var start_sx := cx + side_s * rng.randf_range(4.35, 5.25)
		var end_sx := cx + side_s * rng.randf_range(2.25, 3.15)
		if side_s > 0.0 and sy0 > 1.5 and sy0 < 6.0:
			end_sx += 0.55
		var end_sy := sy0 + rng.randf_range(-1.1, 1.1)
		var y_top := rng.randf_range(0.95, 1.75)
		var r0 := rng.randf_range(0.11, 0.175)
		var pts: Array[Vector3] = []
		var rads: Array[float] = []
		var segs := 10
		var mid_sx := 0.0
		var mid_sy := 0.0
		var mid_pt := Vector3.ZERO
		for i in segs + 1:
			var t := float(i) / float(segs)
			var sx := lerpf(start_sx, end_sx, t) + sin(t * PI * 2.4 + float(idx) * 1.7) * 0.28 * sin(t * PI)
			var sy := lerpf(sy0, end_sy, t) + cos(t * PI * 1.8 + float(idx) * 1.3) * 0.30 * sin(t * PI)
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
		for f_i in 2:
			var fpts: Array[Vector3] = [mid_pt]
			var frads: Array[float] = [r0 * 0.44]
			var dir_x := -side_s
			var dir_y := 1.0 if f_i == 0 else -1.0
			for k in range(1, 5):
				var u := float(k) / 4.0
				var fx := mid_sx + dir_x * u * rng.randf_range(0.48, 0.84) + sin(u * PI) * 0.14
				var fy := mid_sy + dir_y * u * rng.randf_range(0.44, 0.84)
				var fp2 := _scr(fx, fy)
				fpts.append(Vector3(fp2.x, _swamp_y(fx, fy) + lerpf(0.12, -0.02, u), fp2.y))
				frads.append(r0 * lerpf(0.40, 0.07, u))
			_append_curved_tube(st, fpts, frads, 5, 1.5, 0.18)
	st.generate_normals()
	return st.commit()


## Builds 48 lush 3D hanging moss curtains cascading down both wider dark Swamp Cave walls!
static func _make_swamp_wall_moss_curtains_mesh() -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = 613
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in 48:
		var side_s := -1.0 if (i % 2 == 0) else 1.0
		var sy := lerpf(-10.4, 11.4, float(i) / 47.0) + rng.randf_range(-0.4, 0.4)
		var cx := _swamp_path_cx(sy)
		var sx := cx + side_s * rng.randf_range(3.95, 4.75)
		var p2 := _scr(sx, sy)
		var base_y := _swamp_y(sx, sy) + rng.randf_range(1.10, 2.85)
		var w := rng.randf_range(0.85, 1.65)
		var h := rng.randf_range(0.85, 1.70)
		var yaw := deg_to_rad((45.0 if side_s < 0.0 else -135.0) + rng.randf_range(-34.0, 34.0))
		var right := Vector3(cos(yaw), 0.0, sin(yaw)) * (w * 0.5)
		var out_v := Vector3(-sin(yaw), 0.0, cos(yaw)) * 0.18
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


## Builds scattered gnarled fallen dead swamp twigs along the wider bank margins (leaving center mud clean for Hero!).
static func _make_swamp_fallen_twigs_mesh() -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = 467
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var spots: Array = [
		[-1.85, -7.25, 0.85, 22], [1.95, -5.85, 0.92, -48], [-1.92, -3.85, 0.86, 64],
		[2.05, -2.35, 0.90, -32], [-1.95, 0.25, 0.84, 42], [1.95, 1.25, 0.78, -68],
		[-1.98, 2.85, 0.84, 18], [-1.72, 7.45, 0.90, -44], [1.85, 8.65, 0.86, 36],
		[-1.25, -8.35, 0.75, -24], [1.35, -4.65, 0.68, 78], [-1.45, -1.95, 0.72, -52],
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


## Upright Sculptural Ancient Desert Bonsai Oak Dead-Tree (v21_p2 — exact Top-Left & Bottom-Right ref silhouette!).
## Twisting upright S-curved trunk, tight boulder-hugging gnarled roots (ZERO floating octopus legs!),
## and 7 crooked wind-sculpted main boughs fanning UP AND OUTWARD in all 360° directions!
static func _make_desert_dead_tree_world_mesh(base_sx: float, base_sy: float) -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = 619
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var o2 := _scr(base_sx, base_sy)
	var oy := _oasis_y(base_sx, base_sy)
	var origin := Vector3(o2.x, oy - 0.02, o2.y)

	# Low, gnarled, twisting bonsai-oak ancient desert trunk (~1.55m tall with crooked S-twist — exact Top-Left ref!).
	var trunk_pts: Array[Vector3] = []
	var trunk_rads: Array[float] = []
	for i in 14:
		var t := float(i) / 13.0
		var swirl_x := sin(t * PI * 1.85) * 0.34 + pow(t, 1.15) * 0.28
		var swirl_z := cos(t * PI * 1.45) * 0.26 - 0.20 - t * 0.14
		trunk_pts.append(origin + Vector3(swirl_x, lerpf(-0.08, 1.58, t), swirl_z))
		trunk_rads.append(lerpf(0.38, 0.115, pow(t, 0.62)))
	_append_curved_tube(st, trunk_pts, trunk_rads, 12, 1.6, 0.34)

	# 3 heavy braided bark-flute ribs spiraling up the knotted lower trunk!
	for rib_i in 3:
		var rpts: Array[Vector3] = []
		var rrads: Array[float] = []
		var ph := float(rib_i) * TAU / 3.0
		for i in 11:
			var t := float(i) / 10.0
			var base_p: Vector3 = trunk_pts[mini(i, 12)]
			var a := t * PI * 2.2 + ph
			var off_r := lerpf(0.24, 0.06, t)
			rpts.append(base_p + Vector3(cos(a) * off_r, 0.0, sin(a) * off_r))
			rrads.append(lerpf(0.13, 0.032, t))
		_append_curved_tube(st, rpts, rrads, 6, 1.8, 0.28)

	# 18 thick, gnarled, boulder-gripping surface roots crawling tightly over the rocks & crimson soil!
	for i in 18:
		var a := TAU * float(i) / 18.0 + rng.randf_range(-0.20, 0.20)
		var len_r := rng.randf_range(0.95, 1.85) if (i % 3 != 0) else rng.randf_range(1.45, 2.25)
		var r0 := rng.randf_range(0.085, 0.150)
		var rpts: Array[Vector3] = []
		var rrads: Array[float] = []
		var curl := rng.randf_range(0.38, 0.85) * (1.0 if i % 2 == 0 else -1.0)
		var fork_pt := Vector3.ZERO
		var fork_sx := base_sx
		var fork_sy := base_sy
		var fork_ang := a
		for k in 10:
			var t := float(k) / 9.0
			var cur_a := a + curl * pow(t, 1.15) + sin(t * PI * 2.4 + float(i)) * 0.24
			var dist := 0.14 + t * len_r
			var sx := base_sx + cos(cur_a) * dist
			var sy := base_sy + sin(cur_a) * dist
			var p2 := _scr(sx, sy)
			var gy := _oasis_y(sx, sy)
			var lift := lerpf(0.28, -0.05, pow(t, 0.46)) + sin(t * PI * 2.0) * 0.06
			var wp := Vector3(p2.x, gy + lift, p2.y)
			rpts.append(wp)
			rrads.append(r0 * lerpf(1.0, 0.11, pow(t, 0.72)))
			if k == 4:
				fork_pt = wp
				fork_sx = sx
				fork_sy = sy
				fork_ang = cur_a + (0.62 if i % 2 == 0 else -0.62)
		_append_curved_tube(st, rpts, rrads, 6, 1.6, 0.26)
		if i < 12:
			var fpts: Array[Vector3] = [fork_pt]
			var frads: Array[float] = [r0 * 0.42]
			for k in range(1, 6):
				var t := float(k) / 5.0
				var ca := fork_ang + sin(t * PI * 1.4) * 0.52
				var sx := fork_sx + cos(ca) * t * 0.78
				var sy := fork_sy + sin(ca) * t * 0.78
				var p2 := _scr(sx, sy)
				fpts.append(Vector3(p2.x, _oasis_y(sx, sy) + lerpf(0.06, -0.05, t), p2.y))
				frads.append(r0 * lerpf(0.38, 0.05, t))
			_append_curved_tube(st, fpts, frads, 5, 1.8, 0.22)

	# 8 WIDE, CROOKED, HORIZONTALLY-SPRAWLING BONSAI-OAK BOUGHS with dramatic gnarled elbows & claw-twigs (exact Top-Left ref!)
	var limb_specs: Array = [
		[7,  Vector3( 1.05, 0.42,  0.32), 1.95, 0.125],
		[8,  Vector3(-1.02, 0.46,  0.28), 1.88, 0.118],
		[9,  Vector3(-0.55, 0.52, -0.96), 1.82, 0.110],
		[9,  Vector3( 0.92, 0.48, -0.78), 1.78, 0.104],
		[10, Vector3( 0.42, 0.58,  0.96), 1.65, 0.095],
		[11, Vector3(-0.88, 0.62, -0.35), 1.56, 0.088],
		[12, Vector3( 0.68, 0.72,  0.22), 1.42, 0.078],
		[13, Vector3(-0.28, 0.84, -0.26), 1.28, 0.070],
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
			lrads.append(r0 * lerpf(1.0, 0.09, pow(t, 0.72)))
			# Dramatic crooked gnarled elbow bends + wide curling sub-branches!
			if s == 3 or s == 5 or s == 7:
				for sub_k in 2:
					if s == 7 and sub_k == 1:
						continue
					var td := (d + Vector3(rng.randf_range(-1.15, 1.15), rng.randf_range(-0.12, 0.55), rng.randf_range(-1.15, 1.15))).normalized()
					var tpts: Array[Vector3] = [cur]
					var r_sub := r0 * lerpf(0.56, 0.24, t)
					var trads: Array[float] = [r_sub]
					var tp := cur
					for ts in range(1, 6):
						td = (td + Vector3(rng.randf_range(-0.72, 0.72), rng.randf_range(-0.10, 0.42), rng.randf_range(-0.72, 0.72))).normalized()
						tp += td * (length * 0.12 * (0.95 if sub_k == 0 else 0.72))
						tpts.append(tp)
						trads.append(r_sub * lerpf(1.0, 0.08, float(ts) / 5.0))
					_append_curved_tube(st, tpts, trads, 4, 2.0, 0.22)
			# Twist horizontally and curl tips subtly upward like wind-scoured ancient desert oak!
			var bend_y := -0.18 if s == 4 else (0.34 if s >= 6 else 0.08)
			d = (d + Vector3(rng.randf_range(-0.62, 0.62), bend_y, rng.randf_range(-0.62, 0.62))).normalized()
			cur += d * (length / 9.0)
		_append_curved_tube(st, lpts, lrads, 6, 1.8, 0.26)

	st.generate_normals()
	return st.commit()


## Builds compact, low, matte dried-wine root-crust veins hugging tightly inside the corruption pockets (ZERO black spider legs!).
static func _make_oasis_corruption_tendrils_mesh() -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = 733
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var hubs: Array = [
		[Vector2(-2.35, -2.35), 14, 1.85],
		[Vector2(2.65, -2.55), 10, 1.45],
		[Vector2(3.05, 2.35), 10, 1.45],
		[Vector2(-3.35, 4.45), 9, 1.35],
		[Vector2(2.15, -6.95), 8, 1.25],
		[Vector2(-3.45, 8.15), 8, 1.25],
		[Vector2(2.85, 7.35), 8, 1.25],
	]
	for hb: Array in hubs:
		var c: Vector2 = hb[0]
		var cnt: int = int(hb[1])
		var max_l: float = float(hb[2])
		for i in cnt:
			var a := TAU * float(i) / float(cnt) + rng.randf_range(-0.35, 0.35)
			var len_v := rng.randf_range(0.45, max_l * 0.88)
			var r0 := rng.randf_range(0.032, 0.062)
			var curl := rng.randf_range(-0.92, 0.92)
			var pts: Array[Vector3] = []
			var rads: Array[float] = []
			for k in 8:
				var t := float(k) / 7.0
				var ca := a + curl * t + sin(t * PI * 3.0 + float(i)) * 0.28
				var sx := c.x + cos(ca) * (0.08 + t * len_v)
				var sy := c.y + sin(ca) * (0.08 + t * len_v)
				var p2 := _scr(sx, sy)
				var lift := lerpf(0.024, -0.025, t) + sin(t * PI * 2.0) * 0.018
				pts.append(Vector3(p2.x, _oasis_y(sx, sy) + lift, p2.y))
				rads.append(r0 * lerpf(1.0, 0.14, pow(t, 0.72)))
			_append_curved_tube(st, pts, rads, 5, 2.0, 0.22)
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


## Organic craggy overhead canyon-rim & sandstone-bridge shadow casters (exact Top-Left & Top-Right ref chiaroscuro!).
## Extends past +-24 so ZERO square corners ever enter frame; multi-octave craggy edges produce authentic rock shadows!
static func _make_canyon_overhang_shadows() -> MeshInstance3D:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var segs := 64
	# 1. Right high canyon overhang shelf casting dramatic craggy shadow across upper-right & mid-right rocky alcoves
	for i in segs:
		var sy0 := lerpf(-24.0, 24.0, float(i) / float(segs))
		var sy1 := lerpf(-24.0, 24.0, float(i + 1) / float(segs))
		var crag0 := 1.05 * sin(sy0 * 0.24 + 1.4) + 0.48 * cos(sy0 * 0.58 - 0.5) + 0.24 * sin(sy0 * 1.25 + 2.1)
		var crag1 := 1.05 * sin(sy1 * 0.24 + 1.4) + 0.48 * cos(sy1 * 0.58 - 0.5) + 0.24 * sin(sy1 * 1.25 + 2.1)
		var inner0 := 4.35 + 0.12 * sy0 + crag0
		var inner1 := 4.35 + 0.12 * sy1 + crag1
		var outer := 24.0
		var p00 := _scr(outer, sy0)
		var p10 := _scr(inner0, sy0)
		var p11 := _scr(inner1, sy1)
		var p01 := _scr(outer, sy1)
		var v00 := Vector3(p00.x, 7.8, p00.y)
		var v10 := Vector3(p10.x, 7.8, p10.y)
		var v11 := Vector3(p11.x, 7.8, p11.y)
		var v01 := Vector3(p01.x, 7.8, p01.y)
		for v: Vector3 in [v00, v10, v11, v00, v11, v01, v00, v11, v10, v00, v01, v11]:
			st.add_vertex(v)

	# 2. Two broad organic diagonal sandstone canyon-arch shadow bands (sweeping upper-right -> mid-left & foreground rim!)
	#    Carves ONE huge, dramatic, sun-drenched diagonal golden desert clearing across the dead tree, Hero & central arena!
	for arch: Array in [[-12.4, 2.55, -0.34], [10.6, 2.65, 0.40]]:
		var base_sy: float = float(arch[0])
		var half_w: float = float(arch[1])
		var slope: float = float(arch[2])
		for a_seg in 40:
			var t0 := float(a_seg) / 40.0
			var t1 := float(a_seg + 1) / 40.0
			var sx0 := lerpf(-22.0, 22.0, t0)
			var sx1 := lerpf(-22.0, 22.0, t1)
			var crag_a0 := 0.55 * sin(sx0 * 0.42 + base_sy) + 0.28 * cos(sx0 * 1.15 - 0.6)
			var crag_a1 := 0.55 * sin(sx1 * 0.42 + base_sy) + 0.28 * cos(sx1 * 1.15 - 0.6)
			var crag_b0 := 0.52 * cos(sx0 * 0.38 - base_sy) + 0.25 * sin(sx0 * 1.05 + 0.9)
			var crag_b1 := 0.52 * cos(sx1 * 0.38 - base_sy) + 0.25 * sin(sx1 * 1.05 + 0.9)
			var sy_c0 := base_sy - sx0 * slope
			var sy_c1 := base_sy - sx1 * slope
			var p00 := _scr(sx0, sy_c0 - half_w + crag_a0)
			var p10 := _scr(sx1, sy_c1 - half_w + crag_a1)
			var p11 := _scr(sx1, sy_c1 + half_w + crag_b1)
			var p01 := _scr(sx0, sy_c0 + half_w + crag_b0)
			var v00 := Vector3(p00.x, 8.2, p00.y)
			var v10 := Vector3(p10.x, 8.2, p10.y)
			var v11 := Vector3(p11.x, 8.2, p11.y)
			var v01 := Vector3(p01.x, 8.2, p01.y)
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
	var m: Mesh = null
	if not is_kit and pid.ends_with(Mountains3D.MIRROR):
		m = Mountains3D.mesh_of(pid, false)
	else:
		var path := (KIT_DIR if is_kit else PIECE_DIR) + pid + ".glb"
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


static func _place_props(root: Node3D, specs: Array, cast_shadows: bool = false, flags_base: float = 0.0) -> Dictionary:
	var groups := {}
	for sp: Array in specs:
		var pid: String = sp[0]
		var is_kit: bool = sp[1]
		var pos: Vector3 = sp[2]
		var rot_deg: Vector3 = sp[3]
		var sc: Vector3 = sp[4]
		var mat: Material = sp[5]
		var extra_flags := float(sp[6]) if sp.size() > 6 else flags_base
		var gkey := "%s|%d|%d" % [pid, 1 if is_kit else 0, mat.get_instance_id()]
		if not groups.has(gkey):
			groups[gkey] = {"pid": pid, "is_kit": is_kit, "mat": mat, "xforms": [], "customs": []}
		var b := Basis.from_euler(Vector3(deg_to_rad(rot_deg.x), deg_to_rad(rot_deg.y), deg_to_rad(rot_deg.z))).scaled_local(sc)
		(groups[gkey].xforms as Array).append(Transform3D(b, pos))
		var dice := _det_float(["mk_d", pid, pos.x, pos.z])
		var mir_flag := 1.0 if pid.ends_with(Mountains3D.MIRROR) else 0.0
		var is_stalag := pid.begins_with("mi_rock_") or pid.begins_with("st_rock_")
		var f_val := mir_flag + extra_flags + (4.0 if (is_stalag and extra_flags < 3.5) else 0.0)
		(groups[gkey].customs as Array).append(Color(pos.y, dice, maxf(sc.y * 2.2, 0.5), f_val))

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
		var use_cd := pid.begins_with("mk_") or pid.begins_with("tr_") or pid.begins_with("mi_rock_") or pid.begins_with("st_rock_")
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
		mmi.name = pid.replace(Mountains3D.MIRROR, "_m")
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
	if _mat_cache.has("oasis_floor_v22"):
		return _mat_cache["oasis_floor_v22"]
	var m := ShaderMaterial.new()
	m.shader = SHADER_OASIS_FLOOR
	if ResourceLoader.exists(LIB_DIR + "kit_sand_albedo.png"):
		m.set_shader_parameter("sand_tex", load(LIB_DIR + "kit_sand_albedo.png"))
	if ResourceLoader.exists(PIECE_DIR + "mk_grain.png"):
		m.set_shader_parameter("grain_tex", load(PIECE_DIR + "mk_grain.png"))
	_mat_cache["oasis_floor_v22"] = m
	return m


static func _oasis_canyon_rock_material() -> ShaderMaterial:
	if _mat_cache.has("oasis_rock_v22"):
		return _mat_cache["oasis_rock_v22"]
	var m := ShaderMaterial.new()
	m.shader = SHADER_OASIS_ROCK
	for pair: Array in [
		["rock_n", PIECE_DIR + "mk_rock_n.png"],
		["rock_c", PIECE_DIR + "mk_rock_c.png"],
		["grain", PIECE_DIR + "mk_grain.png"],
	]:
		if ResourceLoader.exists(pair[1]):
			m.set_shader_parameter(pair[0], load(pair[1]))
	m.set_shader_parameter("stone_hue", DesertCity.hue())
	_mat_cache["oasis_rock_v22"] = m
	return m


static func _oasis_dead_tree_material() -> ShaderMaterial:
	if _mat_cache.has("oasis_dead_tree_v22"):
		return _mat_cache["oasis_dead_tree_v22"]
	var m := ShaderMaterial.new()
	m.shader = SHADER_OASIS_TREE
	if ResourceLoader.exists(PIECE_DIR + "tr_bark.png"):
		m.set_shader_parameter("bark_col", load(PIECE_DIR + "tr_bark.png"))
	if ResourceLoader.exists(PIECE_DIR + "tr_bark_nrm.png"):
		m.set_shader_parameter("bark_nrm", load(PIECE_DIR + "tr_bark_nrm.png"))
	_mat_cache["oasis_dead_tree_v22"] = m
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
