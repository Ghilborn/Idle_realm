class_name BogOasis3D
extends WorldLayer3D
## 3D Swamp Cave (S5-13) and Corrupted Oasis (S5-14) room dressing & lighting layer.
## Reuses finished Cave3D and Crypt3D/kit walls and existing approved models recoloured and resized —
## ZERO new detailed models. Drives green bog witchfire / black reflective pools (S5-13) and
## obsidian-crystal-swallowed sandstone / pulsing crimson & violet lights (S5-14) via LightGrid + FireLight + Fx3D.

const BOG_CFG_PATH := "res://data/world3d/pieces/bog.json"
const OASIS_CFG_PATH := "res://data/world3d/pieces/corrupted.json"

const SHADER_POOL := preload("res://shaders/world3d/bog_pool.gdshader")
const SHADER_CRYSTAL := preload("res://shaders/world3d/oasis_crystal.gdshader")
const SHADER_PARTICLES := preload("res://shaders/world3d/bog_slime_drip.gdshader")
const SHADER_TINT := preload("res://shaders/world3d/underground_tint.gdshader")
const SHADER_CRYPT_STONE := preload("res://shaders/world3d/crypt_stone.gdshader")
const SHADER_MAGIC_FLAME := preload("res://shaders/world3d/magic_flame.gdshader")

const PIECE_DIR := "res://assets/world3d/pieces/"
const KIT_DIR := "res://assets/world3d/kit/"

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
					var mult := lerpf(0.62, 1.38, pow(wave, 1.25)) * calm
					g.tint(lid, base_col * mult)
					g.burn(lid, lerpf(0.92, 1.14, wave), Vector2.ZERO)
				else:
					var fl := FireLight.at(_time, dice, true)
					g.tint(lid, base_col * fl)
					g.burn(lid, FireLight.size(_time, dice), FireLight.shake(_time, dice))
		for f: Dictionary in r.get("floaters", []):
			var n: Node3D = f.get("node")
			if is_instance_valid(n):
				var base_pos: Vector3 = f.base_pos
				var ph: float = float(f.phase)
				n.position = base_pos + Vector3(0.0, sin(_time * 1.45 + ph) * 0.14, 0.0)
				n.rotation.y = float(f.base_yaw) + _time * float(f.spin)
		for fl_n: Dictionary in r.get("flames", []):
			var fn: Node = fl_n.get("node")
			if is_instance_valid(fn):
				Fx3D.shine(fn, float(fl_n.power) * FireLight.at(_time, float(fl_n.dice), true))


# --- Synthetic Single-Room Layouts (for first samples & deterministic tests) -----------------------------------------

## Deterministic organic 12x12 cavern layout dictionary compatible with Cave3D.snapshot_chunk().
static func make_sample_layout(style: String, seed_val: int = 7) -> Dictionary:
	var floor_cells := {}
	var room := Rect2i(2, 2, 11, 11)  # centered in chunk (0, 0) -> cells [2..12] x [2..12]
	var center := Vector2(7.0, 7.0)
	for y in range(1, 15):
		for x in range(1, 15):
			var d := Vector2(float(x) - center.x, float(y) - center.y)
			# Organic cavern silhouette for swamp_cave; squared sanctuary alcoves for corrupted_oasis.
			var inside := false
			if style == "swamp_cave":
				var ang := atan2(d.y, d.x)
				var rad := 5.15 + 0.65 * sin(ang * 3.0 + float(seed_val)) + 0.40 * cos(ang * 2.0 - 0.8)
				inside = d.length() <= rad
			else:
				inside = absf(d.x) <= 4.7 and absf(d.y) <= 4.7 and (absf(d.x) + absf(d.y)) <= 7.8
			if inside:
				floor_cells[Vector2i(x, y)] = true
	return {
		"style": style,
		"type": style,
		"level": 1,
		"region": Vector2i.ZERO,
		"floor_cells": floor_cells,
		"rooms": [room],
		"boss_room": Rect2i(),
		"caverns": [{"center": Vector2i(7, 7), "radius": 5.0}],
		"up": Vector2i(3, 11),
		"down": Vector2i(-999999, -999999),
		"chest_cells": {Vector2i(4, 4): true},
		"torches": [],
		"rails": [],
		"props": [],
	}


# --- Sample Room 1: Swamp Cave (S5-13) -------------------------------------------------------------------------------

## Builds one Swamp Cave room (v1) reusing finished Cave3D walls + existing approved models recoloured & resized.
## Features: wet moss-tinted rock walls, glossy black reflective bog pools, green witchfire light,
## cauldron focal point, plank walkway, roots/driftwood, dripping slime drapes & spores.
func build_swamp_cave_room(grid: LightGrid, seed_val: int = 7) -> Dictionary:
	var lay := make_sample_layout("swamp_cave", seed_val)
	var root := Node3D.new()
	root.name = "SwampCaveSample"
	add_child(root)

	var lights: Array[Dictionary] = []
	var flames: Array[Dictionary] = []
	var tris := 0
	var draws := 0

	# 1. Finished Cave3D sculpted cavern floor + Mountains v6 rock walls (style_key = "swamp_cave").
	if _live:
		var snap := Cave3D.snapshot_chunk(lay, Vector2i.ZERO, 16)
		var cdata := Cave3D.build_chunk_data(snap)
		var cmat := Cave3D.material_for("swamp_cave")
		cmat.set_shader_parameter("origin", Vector2.ZERO)
		cmat.set_shader_parameter("wetness", 0.90)
		cmat.set_shader_parameter("puddle_level", 0.44)
		cmat.set_shader_parameter("ambient_col", Vector3(0.036, 0.118, 0.088))
		var mk_mat := Cave3D.mk_rock_material_for("swamp_cave")
		mk_mat.set_shader_parameter("rock_tint", Vector3(0.24, 0.34, 0.24))
		mk_mat.set_shader_parameter("ambient_col", Vector3(0.042, 0.125, 0.095))
		var built := Cave3D.build_chunk_node(cdata, cmat, "swamp_cave")
		if built.node != null:
			root.add_child(built.node)
			tris += int(built.tris)
			draws += int(built.draw_calls)

	# 2. Glossy black reflective bog pools with oily green slime rims & bubble rings (1 draw call).
	var pool_specs: Array = [
		[Vector3(7.35, 0.032, 7.65), Vector3(2.95, 1.0, 2.35), 0.35],
		[Vector3(4.95, 0.030, 8.85), Vector3(1.85, 1.0, 1.60), -0.45],
		[Vector3(9.85, 0.030, 5.75), Vector3(1.75, 1.0, 1.55), 0.90],
	]
	if _live:
		var pool_mm := _make_plane_multimesh(pool_specs)
		var pool_mi := MultiMeshInstance3D.new()
		pool_mi.name = "BogBlackPools"
		pool_mi.multimesh = pool_mm
		pool_mi.material_override = _bog_pool_material()
		pool_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(pool_mi)
		tris += pool_specs.size() * 2
		draws += 1

	# 3. Existing approved models — recoloured and resized (ZERO new detailed models!).
	var bog_moss_out := _owner_tinted_mat("models_out", Color(0.36, 0.48, 0.30), 0.72)
	var bog_iron_fine := _owner_tinted_mat("models_fine", Color(0.38, 0.48, 0.36), 0.62)
	var bog_wood_out := _owner_tinted_mat("models_out", Color(0.32, 0.38, 0.24), 0.78)
	var bog_cauldron_in := _owner_tinted_mat("models_in", Color(0.40, 0.56, 0.38), 0.58)
	var bog_slime_mat := _atlas_tinted_mat("cr_furnish", Color(0.24, 0.92, 0.32), 0.88, Vector3(0.05, 0.16, 0.09), Vector3(0.06, 0.24, 0.08))
	var bog_bones_mat := _atlas_tinted_mat("cr_stubs", Color(0.68, 0.78, 0.60), 0.65, Vector3(0.04, 0.12, 0.08), Vector3.ZERO)
	var bog_fungi_mat := _bog_fungi_material()

	# Focal Witch's Cauldron on the central mud shelf overlooking the black pool + glowing emerald brew disk!
	var cauldron_pos := Vector3(6.65, 0.02, 6.25)
	var props_spec: Array = [
		# [id, is_kit, pos, rot_deg, scale_vec, material]
		["st_cauldron_m", true, cauldron_pos, Vector3(0, 32, 0), Vector3.ONE * 0.95, bog_cauldron_in],
		# Flanking iron braziers burning eerie green witchfire
		["st_brazier", false, Vector3(4.35, 0.02, 5.15), Vector3(0, 20, 0), Vector3.ONE * 0.86, bog_iron_fine],
		["st_brazier", false, Vector3(9.45, 0.02, 8.65), Vector3(0, -40, 0), Vector3.ONE * 0.86, bog_iron_fine],
		# Hanging cage gibbet & half-sunk broken cart along cavern margins
		["st_cage", false, Vector3(9.85, 0.02, 4.15), Vector3(0, -25, 0), Vector3.ONE * 0.76, bog_moss_out],
		["st_cart", false, Vector3(3.85, -0.06, 9.65), Vector3(6, 52, -8), Vector3.ONE * 0.68, bog_iron_fine],
		["st_chest", false, Vector3(4.25, 0.02, 4.05), Vector3(0, 38, 0), Vector3.ONE * 0.92, bog_iron_fine],
		# Gnarled wall-draped driftwood / root clusters clinging down North & West cavern rock cliffs
		["st_log_stack", false, Vector3(5.65, 0.42, 3.15), Vector3(44, 18, -22), Vector3(0.82, 0.72, 0.88), bog_wood_out],
		["st_log_stack", false, Vector3(8.35, 0.36, 3.25), Vector3(38, -32, 18), Vector3(0.76, 0.70, 0.84), bog_wood_out],
		["st_wood_pile", false, Vector3(3.15, 0.32, 6.45), Vector3(26, 74, -36), Vector3(0.85, 0.78, 0.85), bog_wood_out],
		["st_wood_pile", false, Vector3(3.35, 0.14, 8.15), Vector3(14, 58, -18), Vector3(0.72, 0.64, 0.72), bog_wood_out],
		["st_mine_beam", false, Vector3(7.15, -0.04, 3.25), Vector3(18, 12, -16), Vector3(0.68, 0.72, 0.68), bog_wood_out],
		# Wet green-slime stalagmites & glowing bog fungi clusters tucked into cavern hollows
		["mi_rock_stalag_a", false, Vector3(3.65, 0.0, 5.65), Vector3(0, 15, 4), Vector3(0.95, 1.15, 0.95), bog_fungi_mat],
		["mi_rock_stalag_b", false, Vector3(5.45, 0.0, 4.15), Vector3(0, 62, -4), Vector3(0.68, 0.62, 0.68), bog_fungi_mat],
		["mi_rock_stalag_b", false, Vector3(8.95, 0.0, 4.65), Vector3(0, 130, 3), Vector3(0.72, 0.68, 0.72), bog_fungi_mat],
		["mi_rock_stalag_a", false, Vector3(10.45, 0.0, 6.95), Vector3(0, -45, -5), Vector3(0.88, 1.05, 0.88), bog_fungi_mat],
		["mi_rock_stalag_b", false, Vector3(5.95, 0.0, 9.85), Vector3(0, 22, 0), Vector3(0.58, 0.54, 0.58), bog_fungi_mat],
		# Half-submerged skulls & bones in black bog pools + moss-slick boulders
		["cr_bones", false, Vector3(6.85, 0.01, 8.25), Vector3(0, 44, 0), Vector3.ONE * 1.15, bog_bones_mat],
		["cr_bones", false, Vector3(8.45, 0.01, 7.15), Vector3(0, -68, 0), Vector3.ONE * 1.05, bog_bones_mat],
		["de_skull", false, Vector3(5.35, -0.02, 8.45), Vector3(12, 34, -8), Vector3.ONE * 0.95, bog_moss_out],
		["de_skull", false, Vector3(8.10, -0.02, 8.05), Vector3(-6, -112, 10), Vector3.ONE * 0.88, bog_moss_out],
		["st_rock_pile_a", false, Vector3(8.25, 0.0, 9.75), Vector3(0, 18, 0), Vector3.ONE * 0.85, bog_moss_out],
		# Sunken rotting log stepping-stones & bog timber walkway crossing the black pool to the cauldron
		["st_log_stack", false, Vector3(7.10, -0.22, 9.05), Vector3(0, 18, 0), Vector3(0.68, 0.34, 0.62), bog_wood_out],
		["st_log_stack", false, Vector3(6.95, -0.22, 7.95), Vector3(0, -10, 0), Vector3(0.66, 0.34, 0.60), bog_wood_out],
	]
	if _live:
		var added := _place_props(root, props_spec)
		tris += int(added.tris)
		draws += int(added.draws)

		# Glowing bubbling emerald liquid disk inside the witch's cauldron mouth!
		var brew := MeshInstance3D.new()
		brew.name = "CauldronBrew"
		var bp := PlaneMesh.new()
		bp.size = Vector2(0.84, 0.84)
		brew.mesh = bp
		brew.position = cauldron_pos + Vector3(0.0, 0.72, 0.0)
		brew.material_override = _cauldron_brew_material()
		brew.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(brew)
		tris += 2
		draws += 1

		# Eerie emerald witchfire flames on braziers & cauldron (using Fx3D.make("fire") + magic_flame shader)!
		var green_flame_mat := _magic_flame_mat(Color(0.84, 1.0, 0.72), Color(0.20, 0.94, 0.34), Color(0.04, 0.42, 0.14))
		for fspec: Array in [
			[cauldron_pos + Vector3(0.0, 0.76, 0.0), 0.54, 1.05],
			[Vector3(4.35, 0.80, 5.15), 0.48, 1.05],
			[Vector3(9.45, 0.80, 8.65), 0.48, 1.05],
		]:
			var fl := Fx3D.make("fire", fspec[0], float(fspec[1]))
			if fl is MeshInstance3D:
				(fl as MeshInstance3D).material_override = green_flame_mat
			root.add_child(fl)
			flames.append({"node": fl, "power": float(fspec[2]), "dice": _det_float(["bog_fl", (fspec[0] as Vector3).x, (fspec[0] as Vector3).z])})
			draws += 1

		# Dripping green slime & drifting glowing bog spores (1 MultiMesh draw call, 72 particles).
		var parts := _make_underground_particles(0.0, Color(0.24, 1.0, 0.38), Color(0.76, 1.0, 0.32), Vector3(8.5, 2.2, 8.5), 72, seed_val)
		parts.name = "BogSlimeAndSpores"
		parts.position = Vector3(6.8, 0.0, 6.8)
		root.add_child(parts)
		tris += 72 * 2
		draws += 1

	# 4. Green LightGrid illumination (1 focal emerald cauldron light + 2 flanking witchfire braziers + 1 murky teal rim).
	var lspecs: Array = [
		[Vector2(cauldron_pos.x, cauldron_pos.z), Color(0.22, 1.0, 0.36) * 2.55, 6.6, 1.35, "fire"],
		[Vector2(4.35, 5.15), Color(0.26, 0.96, 0.40) * 1.75, 4.8, 1.12, "fire"],
		[Vector2(9.45, 8.65), Color(0.22, 0.94, 0.36) * 1.65, 4.8, 1.12, "fire"],
		[Vector2(7.35, 7.65), Color(0.12, 0.56, 0.38) * 0.85, 4.0, 0.95, "pulse"],
	]
	for ls: Array in lspecs:
		var lid := -1
		if grid != null:
			lid = grid.add(ls[0], ls[1], float(ls[2]), float(ls[3]), 0.95)
		lights.append({
			"id": lid, "base_color": ls[1], "mode": ls[4], "speed": 1.25,
			"dice": _det_float(["bog_l", (ls[0] as Vector2).x, (ls[0] as Vector2).y]),
		})

	var entry := {
		"style": "swamp_cave", "node": root, "grid": grid, "lights": lights,
		"flames": flames, "floaters": [], "tris": tris, "draws": draws,
		"center": Vector3(6.8, 0.0, 6.8),
		"missing_models": missing_models_for("swamp_cave"),
	}
	_rooms.append(entry)
	return entry


# --- Sample Room 2: Corrupted Oasis (S5-14) --------------------------------------------------------------------------

## Builds one Corrupted Oasis room (v1) reusing finished Cave3D + Crypt3D sandstone walls and existing models
## recoloured & resized: desert sandstone hall half-swallowed by black obsidian crystal with pulsing crimson & violet lights!
func build_corrupted_oasis_room(grid: LightGrid, seed_val: int = 7) -> Dictionary:
	var lay := make_sample_layout("corrupted_oasis", seed_val)
	var root := Node3D.new()
	root.name = "CorruptedOasisSample"
	add_child(root)

	var lights: Array[Dictionary] = []
	var flames: Array[Dictionary] = []
	var floaters: Array[Dictionary] = []
	var tris := 0
	var draws := 0

	# 1. Finished Cave3D sandstone cavern floor + Mountains v6 outer sandstone cavern jaws (style_key = "corrupted_oasis").
	if _live:
		var snap := Cave3D.snapshot_chunk(lay, Vector2i.ZERO, 16)
		var cdata := Cave3D.build_chunk_data(snap)
		var cmat := Cave3D.material_for("corrupted_oasis")
		cmat.set_shader_parameter("origin", Vector2.ZERO)
		cmat.set_shader_parameter("rock_tint", Vector3(0.56, 0.42, 0.28))
		cmat.set_shader_parameter("floor_tint", Vector3(0.52, 0.39, 0.25))
		cmat.set_shader_parameter("gravel_tint", Vector3(0.48, 0.37, 0.26))
		cmat.set_shader_parameter("ambient_col", Vector3(0.095, 0.045, 0.145))
		cmat.set_shader_parameter("wetness", 0.14)
		cmat.set_shader_parameter("puddle_level", 0.02)
		var mk_mat := Cave3D.mk_rock_material_for("corrupted_oasis")
		mk_mat.set_shader_parameter("rock_tint", Vector3(0.62, 0.46, 0.30))
		mk_mat.set_shader_parameter("ambient_col", Vector3(0.095, 0.045, 0.145))
		var built := Cave3D.build_chunk_node(cdata, cmat, "corrupted_oasis")
		if built.node != null:
			root.add_child(built.node)
			tris += int(built.tris)
			draws += int(built.draw_calls)

	# 2. Finished Crypt3D / kit sandstone masonry walls embedded inside the cavern (golden desert temple ruins!)
	var sand_wall_mat := _sandstone_kit_material(true, 0.72)
	var sand_stub_mat := _sandstone_kit_material(false, 0.76)
	var sand_furnish_mat := _atlas_tinted_mat("cr_furnish", Color(0.86, 0.66, 0.40), 0.92, Vector3(0.11, 0.05, 0.16), Vector3.ZERO)
	var sand_mon_mat := _atlas_tinted_mat("cr_monuments", Color(0.84, 0.64, 0.38), 0.90, Vector3(0.11, 0.05, 0.16), Vector3.ZERO)
	var sand_walls_atlas := _atlas_tinted_mat("cr_walls", Color(0.86, 0.66, 0.40), 0.92, Vector3(0.10, 0.048, 0.15), Vector3.ZERO, true)
	var sand_stubs_atlas := _atlas_tinted_mat("cr_stubs", Color(0.84, 0.64, 0.38), 0.90, Vector3(0.10, 0.048, 0.15), Vector3.ZERO)
	var violet_vine_mat := _atlas_tinted_mat("cr_furnish", Color(0.56, 0.18, 0.92), 0.90, Vector3(0.12, 0.04, 0.22), Vector3(0.16, 0.04, 0.28))
	var oasis_iron_mat := _owner_tinted_mat("models_fine", Color(0.32, 0.24, 0.42), 0.72)
	var oasis_sand_out := _owner_tinted_mat("models_out", Color(0.76, 0.58, 0.36), 0.80)

	var props_spec: Array = [
		# Back North & West ancient sandstone temple masonry walls (continuous flush courses + cr_wall_arch!)
		["sandstone_wall_a", true, Vector3(4.5, 0.0, 3.15), Vector3(0, 0, 0), Vector3(1.0, 0.86, 1.0), sand_wall_mat],
		["sandstone_wall_b", true, Vector3(5.5, 0.0, 3.15), Vector3(0, 0, 0), Vector3(1.0, 0.86, 1.0), sand_wall_mat],
		["sandstone_wall_d", true, Vector3(6.5, 0.0, 3.15), Vector3(0, 0, 0), Vector3(1.0, 0.86, 1.0), sand_wall_mat],
		["cr_wall_arch", false, Vector3(7.0, 0.0, 3.35), Vector3(0, 0, 0), Vector3(1.38, 1.24, 1.05), sand_walls_atlas],
		["sandstone_wall_a", true, Vector3(7.5, 0.0, 3.15), Vector3(0, 0, 0), Vector3(1.0, 0.86, 1.0), sand_wall_mat],
		["sandstone_wall_c", true, Vector3(8.5, 0.0, 3.15), Vector3(0, 0, 0), Vector3(1.0, 0.86, 1.0), sand_wall_mat],
		["sandstone_wall_d", true, Vector3(9.5, 0.0, 3.15), Vector3(0, 0, 0), Vector3(1.0, 0.86, 1.0), sand_wall_mat],
		["sandstone_wall_a", true, Vector3(3.15, 0.0, 4.5), Vector3(0, 90, 0), Vector3(1.0, 0.86, 1.0), sand_wall_mat],
		["sandstone_wall_c", true, Vector3(3.15, 0.0, 5.5), Vector3(0, 90, 0), Vector3(1.0, 0.86, 1.0), sand_wall_mat],
		["sandstone_wall_b", true, Vector3(3.15, 0.0, 6.5), Vector3(0, 90, 0), Vector3(1.0, 0.86, 1.0), sand_wall_mat],
		["cr_wall_arch", false, Vector3(3.35, 0.0, 7.0), Vector3(0, 90, 0), Vector3(1.38, 1.24, 1.05), sand_walls_atlas],
		["sandstone_wall_d", true, Vector3(3.15, 0.0, 7.5), Vector3(0, 90, 0), Vector3(1.0, 0.86, 1.0), sand_wall_mat],
		["sandstone_wall_b", true, Vector3(3.15, 0.0, 8.5), Vector3(0, 90, 0), Vector3(1.0, 0.86, 1.0), sand_wall_mat],
		# Low broken sandstone temple parapets / balustrades framing the sanctuary floor
		["sandstone_parapet_a", true, Vector3(4.6, 0.0, 9.6), Vector3(0, 0, 0), Vector3(0.95, 0.85, 0.95), sand_stub_mat],
		["sandstone_pier", true, Vector3(5.6, 0.0, 9.6), Vector3(0, 0, 0), Vector3(0.95, 0.95, 0.95), sand_stub_mat],
		["sandstone_parapet_b", true, Vector3(9.4, 0.0, 5.4), Vector3(0, 90, 0), Vector3(0.95, 0.85, 0.95), sand_stub_mat],
		# Carved sandstone columns (intact + shattered) & central cracked ritual altar + floor medallion
		["cr_pillar_tall", false, Vector3(5.15, 0.0, 4.85), Vector3(0, 0, 0), Vector3(1.05, 1.18, 1.05), sand_furnish_mat],
		["cr_pillar_broken", false, Vector3(8.85, 0.0, 4.85), Vector3(0, 35, 0), Vector3(1.12, 1.15, 1.12), sand_furnish_mat],
		["cr_pillar_broken", false, Vector3(5.05, 0.0, 8.45), Vector3(0, -48, 0), Vector3(1.05, 1.05, 1.05), sand_furnish_mat],
		["cr_pillar_tall", false, Vector3(8.95, 0.0, 8.55), Vector3(0, 90, 0), Vector3(0.98, 1.08, 0.98), sand_furnish_mat],
		["cr_floor_medallion", false, Vector3(7.0, 0.024, 6.85), Vector3(0, 0, 0), Vector3(1.65, 1.0, 1.65), sand_furnish_mat],
		["cr_altar", false, Vector3(7.0, 0.02, 6.55), Vector3(0, 0, 0), Vector3(1.08, 1.05, 1.08), sand_mon_mat],
		# Ancient sandstone rubble, shattered urns, bleached desert skulls, ritual braziers
		["cr_rubble", false, Vector3(8.35, 0.01, 5.45), Vector3(0, 28, 0), Vector3.ONE * 1.25, sand_stubs_atlas],
		["cr_rubble", false, Vector3(5.65, 0.01, 8.15), Vector3(0, -64, 0), Vector3.ONE * 1.15, sand_stubs_atlas],
		["cr_urns", false, Vector3(4.35, 0.01, 5.85), Vector3(0, 20, 0), Vector3.ONE * 1.18, sand_furnish_mat],
		["cr_urns", false, Vector3(9.45, 0.01, 6.65), Vector3(0, -52, 0), Vector3.ONE * 1.15, sand_furnish_mat],
		["de_skull", false, Vector3(6.25, 0.01, 8.35), Vector3(0, 42, 0), Vector3.ONE * 1.05, oasis_sand_out],
		["st_brazier", false, Vector3(5.45, 0.02, 6.45), Vector3(0, 15, 0), Vector3.ONE * 0.90, oasis_iron_mat],
		["st_brazier", false, Vector3(8.55, 0.02, 6.45), Vector3(0, -15, 0), Vector3.ONE * 0.90, oasis_iron_mat],
	]
	if _live:
		var added := _place_props(root, props_spec)
		tris += int(added.tris)
		draws += int(added.draws)

	# 3. Sharp Faceted Black Obsidian Crystal Clusters SWALLOWING the sandstone walls, broken pillars & central altar!
	#    Reuses existing sculpted crystal & stalagmite meshes (mi_crystal_wall_a/b, mi_rock_stalag_a/b) with oasis_crystal.gdshader!
	var crystal_specs: Array = [
		# [piece_id, pos, rot_deg, scale_vec, phase, red_share]
		# Sharp jagged obsidian crystal eruptions devouring the North-East and North-West sandstone walls
		["mi_crystal_wall_a", Vector3(8.35, -0.06, 3.65), Vector3(16, -28, -22), Vector3(1.85, 2.25, 1.85), 0.12, 0.18],
		["mi_crystal_wall_b", Vector3(9.25, -0.05, 4.35), Vector3(14, -52, -18), Vector3(1.75, 2.15, 1.75), 0.34, 0.22],
		["mi_rock_stalag_a", Vector3(8.90, -0.08, 3.55), Vector3(12, -36, -18), Vector3(1.35, 1.85, 1.35), 0.55, 0.12],
		["mi_crystal_wall_a", Vector3(4.35, -0.06, 3.75), Vector3(20, 34, 18), Vector3(1.80, 2.15, 1.80), 0.48, 0.25],
		["mi_crystal_wall_b", Vector3(3.65, -0.05, 5.15), Vector3(14, 78, 20), Vector3(1.65, 1.95, 1.65), 0.72, 0.14],
		["mi_rock_stalag_a", Vector3(3.65, -0.08, 4.25), Vector3(14, 48, 16), Vector3(1.25, 1.75, 1.25), 0.88, 0.20],
		["mi_crystal_wall_b", Vector3(6.05, -0.05, 3.45), Vector3(18, 14, -14), Vector3(1.35, 1.75, 1.35), 0.27, 0.65],
		# Violent crimson-veined black crystal bursts erupting right through the central altar & broken pillar!
		["mi_crystal_wall_a", Vector3(7.15, -0.05, 6.25), Vector3(14, 18, -12), Vector3(1.35, 1.65, 1.35), 0.05, 0.92],
		["mi_rock_stalag_a", Vector3(6.45, -0.04, 6.35), Vector3(16, 68, 22), Vector3(0.95, 1.35, 0.95), 0.22, 0.88],
		["mi_rock_stalag_a", Vector3(7.55, -0.04, 6.65), Vector3(-12, -38, -24), Vector3(0.88, 1.25, 0.88), 0.39, 0.85],
		["mi_crystal_wall_b", Vector3(8.75, -0.05, 5.15), Vector3(24, -65, -22), Vector3(1.35, 1.60, 1.35), 0.61, 0.30],
		# Foreground obsidian crystal jaws breaking through South-East & South-West rims
		["mi_rock_stalag_a", Vector3(9.45, -0.06, 7.85), Vector3(-18, -110, -20), Vector3(1.15, 1.45, 1.15), 0.77, 0.22],
		["mi_rock_stalag_b", Vector3(4.55, -0.06, 8.85), Vector3(-14, 125, 18), Vector3(1.15, 1.35, 1.15), 0.91, 0.70],
		["mi_crystal_wall_b", Vector3(8.05, -0.05, 9.25), Vector3(-16, -145, -14), Vector3(1.25, 1.38, 1.25), 0.19, 0.45],
	]
	if _live:
		var c_added := _place_crystals(root, crystal_specs)
		tris += int(c_added.tris)
		draws += int(c_added.draws)

		# 5 Hovering Obsidian Crystal Shards orbiting gently above the corrupted rift!
		var cmat_crystal := _oasis_crystal_material()
		var shard_mesh := _load_piece_mesh("mi_rock_stalag_b", false)
		if shard_mesh != null:
			var floater_specs: Array = [
				[Vector3(6.35, 1.25, 6.20), 0.34, 0.0, 0.55, 0.90],
				[Vector3(7.75, 1.42, 6.45), 0.30, 1.4, -0.48, 0.85],
				[Vector3(7.05, 1.62, 5.85), 0.38, 2.7, 0.40, 0.95],
				[Vector3(5.65, 1.18, 4.95), 0.28, 4.1, -0.62, 0.15],
				[Vector3(8.45, 1.22, 5.35), 0.28, 5.3, 0.58, 0.18],
			]
			for fs: Array in floater_specs:
				var smi := MeshInstance3D.new()
				smi.name = "FloatingShard"
				smi.mesh = shard_mesh
				smi.position = fs[0]
				smi.scale = Vector3(float(fs[1]) * 0.7, float(fs[1]) * 1.35, float(fs[1]) * 0.7)
				smi.rotation = Vector3(deg_to_rad(14.0), float(fs[2]), deg_to_rad(-10.0))
				smi.material_override = cmat_crystal
				smi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
				root.add_child(smi)
				floaters.append({"node": smi, "base_pos": fs[0], "phase": float(fs[2]), "base_yaw": float(fs[2]), "spin": float(fs[3])})
				tris += _mesh_tris(shard_mesh)
				draws += 1

		# Corrupted crimson & violet flames burning in the ritual braziers (Fx3D.make("fire") + magic_flame shader)!
		var red_flame_mat := _magic_flame_mat(Color(1.0, 0.85, 0.92), Color(1.0, 0.16, 0.28), Color(0.55, 0.04, 0.20))
		var violet_flame_mat := _magic_flame_mat(Color(0.94, 0.84, 1.0), Color(0.68, 0.22, 1.0), Color(0.32, 0.06, 0.65))
		for fspec: Array in [
			[Vector3(5.45, 0.82, 6.45), 0.58, 1.35, red_flame_mat],
			[Vector3(8.55, 0.82, 6.45), 0.58, 1.35, violet_flame_mat],
			[Vector3(7.00, 1.05, 6.48), 0.70, 1.45, red_flame_mat],
		]:
			var fl := Fx3D.make("fire", fspec[0], float(fspec[1]))
			if fl is MeshInstance3D:
				(fl as MeshInstance3D).material_override = fspec[3]
			root.add_child(fl)
			flames.append({"node": fl, "power": float(fspec[2]), "dice": _det_float(["oasis_fl", (fspec[0] as Vector3).x, (fspec[0] as Vector3).z])})
			draws += 1

		# Falling ceiling sand motes + rising crimson & violet corruption embers (1 MultiMesh draw call, 72 particles).
		var parts := _make_underground_particles(1.0, Color(1.0, 0.16, 0.28), Color(0.68, 0.22, 1.0), Vector3(8.5, 2.3, 8.5), 72, seed_val + 17)
		parts.name = "OasisSandAndEmbers"
		parts.position = Vector3(7.0, 0.0, 6.8)
		root.add_child(parts)
		tris += 72 * 2
		draws += 1

	# 4. Pulsing Red & Violet LightGrid Illumination (counter-phased crimson focal heart + violet crystal walls!).
	var lspecs: Array = [
		[Vector2(7.0, 6.55), Color(1.0, 0.14, 0.24) * 3.1, 6.6, 1.42, "pulse", 1.75, 0.00],
		[Vector2(8.65, 4.35), Color(0.62, 0.16, 1.0) * 2.5, 5.6, 1.28, "pulse", 1.75, 0.48],
		[Vector2(4.45, 4.45), Color(0.60, 0.16, 1.0) * 2.4, 5.4, 1.24, "pulse", 1.55, 0.72],
		[Vector2(5.45, 6.85), Color(1.0, 0.26, 0.18) * 1.6, 4.4, 1.08, "fire", 1.0, 0.25],
	]
	for ls: Array in lspecs:
		var lid := -1
		if grid != null:
			lid = grid.add(ls[0], ls[1], float(ls[2]), float(ls[3]), 1.05)
		lights.append({
			"id": lid, "base_color": ls[1], "mode": ls[4], "speed": float(ls[5]), "dice": float(ls[6]),
		})

	var entry := {
		"style": "corrupted_oasis", "node": root, "grid": grid, "lights": lights,
		"flames": flames, "floaters": floaters, "tris": tris, "draws": draws,
		"center": Vector3(6.8, 0.0, 6.6),
		"missing_models": missing_models_for("corrupted_oasis"),
	}
	_rooms.append(entry)
	return entry


# --- Helpers: Reusable Mesh Loading, MultiMesh Batching & Recoloured Materials ---------------------------------------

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


static func _place_props(root: Node3D, specs: Array) -> Dictionary:
	# Batch identical (piece, kit, material) pairs into pooled MultiMeshInstance3Ds to minimize draw calls!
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
			groups[gkey] = {"pid": pid, "is_kit": is_kit, "mat": mat, "xforms": []}
		var b := Basis.from_euler(Vector3(deg_to_rad(rot_deg.x), deg_to_rad(rot_deg.y), deg_to_rad(rot_deg.z))).scaled_local(sc)
		(groups[gkey].xforms as Array).append(Transform3D(b, pos))

	var tris := 0
	var draws := 0
	for gkey: String in groups:
		var g: Dictionary = groups[gkey]
		var m := _load_piece_mesh(String(g.pid), bool(g.is_kit))
		if m == null:
			continue
		var xforms: Array = g.xforms
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = m
		mm.instance_count = xforms.size()
		for i in xforms.size():
			mm.set_instance_transform(i, xforms[i])
		var mmi := MultiMeshInstance3D.new()
		mmi.name = String(g.pid)
		mmi.multimesh = mm
		mmi.material_override = g.mat
		mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(mmi)
		tris += _mesh_tris(m) * xforms.size()
		draws += 1
	return {"tris": tris, "draws": draws}


static func _place_crystals(root: Node3D, specs: Array) -> Dictionary:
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
		mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(mmi)
		tris += _mesh_tris(m) * xforms.size()
		draws += 1
	return {"tris": tris, "draws": draws}


static func _make_plane_multimesh(specs: Array) -> MultiMesh:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	var q := PlaneMesh.new()
	q.size = Vector2(2.0, 2.0)
	mm.mesh = q
	mm.instance_count = specs.size()
	for i in specs.size():
		var sp: Array = specs[i]
		var b := Basis(Vector3.UP, float(sp[2])).scaled_local(sp[1] as Vector3)
		mm.set_instance_transform(i, Transform3D(b, sp[0] as Vector3))
	return mm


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


static func _owner_tinted_mat(array_name: String, hue: Color, mix_amt: float) -> ShaderMaterial:
	var key := "own_%s_%s_%.2f" % [array_name, hue.to_html(false), mix_amt]
	if _mat_cache.has(key):
		return _mat_cache[key]
	var m := SetLibrary.set_material(array_name)
	m.set_shader_parameter("stored", false)
	m.set_shader_parameter("painted", 0.0)
	m.set_shader_parameter("room", Vector2(0.001, 0.0))
	m.set_shader_parameter("all_stone", true)
	m.set_shader_parameter("stone_hue", Vector4(hue.r, hue.g, hue.b, mix_amt))
	_mat_cache[key] = m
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


static func _sandstone_kit_material(fade_top: bool, wall_darken: float) -> ShaderMaterial:
	var key := "sandkit_%d_%.2f" % [1 if fade_top else 0, wall_darken]
	if _mat_cache.has(key):
		return _mat_cache[key]
	var m := SetLibrary.set_material("library")
	SetLibrary.outside(m)
	m.shader = SHADER_CRYPT_STONE
	m.set_shader_parameter("stone_hue", Vector4(0.84, 0.64, 0.40, 0.88))
	m.set_shader_parameter("ambient_col", Vector3(0.10, 0.045, 0.145))
	m.set_shader_parameter("wall_darken", wall_darken)
	m.set_shader_parameter("force_layer", -1.0)
	m.set_shader_parameter("detail", 1.0)
	m.set_shader_parameter("fade_top", 1.0 if fade_top else 0.0)
	m.set_shader_parameter("void_y0", 1.96)
	m.set_shader_parameter("void_y1", 2.18)
	_mat_cache[key] = m
	return m


static func _bog_pool_material() -> ShaderMaterial:
	if _mat_cache.has("bog_pool"):
		return _mat_cache["bog_pool"]
	var m := ShaderMaterial.new()
	m.shader = SHADER_POOL
	m.render_priority = -4
	_mat_cache["bog_pool"] = m
	return m


static func _cauldron_brew_material() -> ShaderMaterial:
	if _mat_cache.has("cauldron_brew"):
		return _mat_cache["cauldron_brew"]
	var m := ShaderMaterial.new()
	m.shader = SHADER_POOL
	m.render_priority = -3
	m.set_shader_parameter("deep_color", Vector3(0.02, 0.16, 0.05))
	m.set_shader_parameter("slime_color", Vector3(0.14, 0.65, 0.22))
	m.set_shader_parameter("glow_color", Vector3(0.32, 0.96, 0.36))
	m.set_shader_parameter("slime_amount", 0.78)
	_mat_cache["cauldron_brew"] = m
	return m


static func _bog_fungi_material() -> ShaderMaterial:
	if _mat_cache.has("bog_fungi"):
		return _mat_cache["bog_fungi"]
	var m := Cave3D.material_for("swamp_cave").duplicate() as ShaderMaterial
	m.set_shader_parameter("rock_tint", Vector3(0.26, 0.56, 0.30))
	m.set_shader_parameter("crystal_col", Vector3(0.32, 1.0, 0.42))
	m.set_shader_parameter("crystal_amount", 0.65)
	m.set_shader_parameter("wetness", 0.92)
	_mat_cache["bog_fungi"] = m
	return m


static func _oasis_crystal_material() -> ShaderMaterial:
	if _mat_cache.has("oasis_crystal"):
		return _mat_cache["oasis_crystal"]
	var m := ShaderMaterial.new()
	m.shader = SHADER_CRYSTAL
	_mat_cache["oasis_crystal"] = m
	return m


static func _magic_flame_mat(c_core: Color, c_mid: Color, c_edge: Color) -> ShaderMaterial:
	var key := "mfl_%s_%s" % [c_mid.to_html(false), c_edge.to_html(false)]
	if _mat_cache.has(key):
		return _mat_cache[key]
	var m := ShaderMaterial.new()
	m.shader = SHADER_MAGIC_FLAME
	m.render_priority = -2
	m.set_shader_parameter("core_color", c_core)
	m.set_shader_parameter("mid_color", c_mid)
	m.set_shader_parameter("edge_color", c_edge)
	_mat_cache[key] = m
	return m


static func _det_float(parts: Array) -> float:
	var h: int = hash(parts)
	return float(h & 0xFFFF) / 65535.0
