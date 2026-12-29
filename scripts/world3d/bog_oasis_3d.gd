class_name BogOasis3D
extends WorldLayer3D
## 3D Swamp Cave (S5-13) and Corrupted Oasis (S5-14) room dressing & lighting layer (v3).
## Reuses approved Ground3D surfaces (overworld Swamp moss/mud ground & Desert sand dunes),
## finished Cave3D / Mountains v6 sculpted rock cliffs, and existing approved models recoloured/resized —
## ZERO new detailed models!
## - Swamp Cave v3 (S5-13): REAL approved Swamp ground (Ground3D moss + wet mud hollows), thick velvety
##   moss coating Mountains v6 cave walls, bioluminescent cyan-teal/emerald plants along walls, 3 small
##   dark glossy water pools giving off rising curling green swamp gas, and Blair Witch Project ritual decor
##   (hanging & standing twig stick-effigies, mounted horned skulls, tied wooden crosses, melted candles,
##   gothic candelabra, occult hexagram circle, cobwebs, witch's cauldron & broom, rusted cage, black crows).
## - Corrupted Oasis v3 (S5-14): REAL approved Desert Sand Dunes (Ground3D DESERT_SAND + sculpted asymmetric
##   dunes), bright golden desert sunlight pouring down through an overhead canyon sky opening (real
##   DirectionalLight3D shadows + subtle golden volumetric sunbeams!), towering sunlit terracotta-sandstone
##   Mountains v6 canyon walls (rock_kit.gdshader sandy=1), approved v5 high-detail desert flora (de_joshua,
##   de_cactus_tall/barrel, de_agave, de_prickly_pear, de_skull with real shadows), realistic soot/ash burn
##   patches beneath active crackling fires & dark smoke, and glossy volcanic black obsidian crystals pulsing
##   with crimson & arcane violet corruption light!

const BOG_CFG_PATH := "res://data/world3d/pieces/bog.json"
const OASIS_CFG_PATH := "res://data/world3d/pieces/corrupted.json"

const SHADER_POOL := preload("res://shaders/world3d/bog_pool.gdshader")
const SHADER_BOG_GAS := preload("res://shaders/world3d/bog_gas.gdshader")
const SHADER_BOG_MOSS_ROCK := preload("res://shaders/world3d/bog_moss_rock.gdshader")
const SHADER_BOG_BIOLUM := preload("res://shaders/world3d/bog_biolum_flora.gdshader")
const SHADER_CRYSTAL := preload("res://shaders/world3d/oasis_crystal.gdshader")
const SHADER_ROCK_KIT := preload("res://shaders/world3d/rock_kit.gdshader")
const SHADER_OASIS_SCORCH := preload("res://shaders/world3d/oasis_scorch_decal.gdshader")
const SHADER_OASIS_SUNBEAM := preload("res://shaders/world3d/oasis_sunbeam.gdshader")
const SHADER_PARTICLES := preload("res://shaders/world3d/bog_slime_drip.gdshader")
const SHADER_TINT := preload("res://shaders/world3d/underground_tint.gdshader")
const SHADER_CRYPT_STONE := preload("res://shaders/world3d/crypt_stone.gdshader")
const SHADER_MAGIC_FLAME := preload("res://shaders/world3d/magic_flame.gdshader")

const PIECE_DIR := "res://assets/world3d/pieces/"
const KIT_DIR := "res://assets/world3d/kit/"
const LIB_DIR := "res://assets/world3d/library/"

static var _bog_cfg_cache: Dictionary = {}
static var _oasis_cfg_cache: Dictionary = {}
static var _mesh_cache: Dictionary = {}
static var _mat_cache: Dictionary = {}
static var _effigy_mesh_cache: ArrayMesh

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
				n.rotation.z = float(sw.base_rz) + sin(_time * 1.15 + ph) * 0.075
				n.rotation.y = float(sw.base_ry) + cos(_time * 0.72 + ph) * 0.12
		for fl_n: Dictionary in r.get("flames", []):
			var fn: Node = fl_n.get("node")
			if is_instance_valid(fn):
				Fx3D.shine(fn, float(fl_n.power) * FireLight.at(_time, float(fl_n.dice), true))


# --- Expansive Portrait-Aligned 2x2-Chunk Cavern Layout ---------------------------------------------------------------

static func make_sample_layout(style: String, seed_val: int = 7) -> Dictionary:
	var floor_cells := {}
	var center := Vector2(13.0, 13.0)
	for y in range(3, 24):
		for x in range(3, 24):
			var d := Vector2(float(x) - center.x, float(y) - center.y)
			var sx := (d.x - d.y) * 0.7071  # across phone screen
			var sy := (d.x + d.y) * 0.7071  # down phone screen
			var ang := atan2(sy, sx)
			var rx := 5.25 if style == "swamp_cave" else 6.15
			var ry := 8.25 if style == "swamp_cave" else 9.10
			var wob := 1.0 + 0.11 * sin(ang * 3.0 + float(seed_val)) + 0.07 * cos(ang * 2.0 - 0.5)
			var ell := Vector2(sx / (rx * wob), sy / (ry * wob)).length()
			if ell <= 1.0:
				floor_cells[Vector2i(x, y)] = true
	return {
		"style": style,
		"type": style,
		"level": 1,
		"region": Vector2i.ZERO,
		"floor_cells": floor_cells,
		"rooms": [Rect2i(8, 8, 10, 10)],
		"boss_room": Rect2i(),
		"caverns": [{"center": Vector2i(13, 13), "radius": 5.5}],
		"up": Vector2i(10, 18),
		"down": Vector2i(-999999, -999999),
		"chest_cells": {},
		"torches": [],
		"rails": [],
		"props": [],
	}


# --- Sample Room 1: Swamp Cave v3 (S5-13) ----------------------------------------------------------------------------

## Builds one AAA Swamp Cave room (v3):
## - REAL approved overworld Swamp ground (Ground3D: WET moss + SWAMP_BANK wet black mud + dipped pool hollows!)
## - Thick velvety green moss coating every Mountains v6 cave wall & boulder (bog_moss_rock.gdshader)
## - Bioluminescent cyan-teal & electric emerald glowing swamp plants lined along the mossy cave walls
## - 3 SMALL dark glassy swamp water pools giving off rising curling volumetric green swamp gas (bog_gas.gdshader)
## - Unmistakable Blair Witch Project ritual decor (hanging & standing crossed-twig stick effigies, mounted horned
##   skulls, tied wooden crosses, melted ritual candles, gothic candelabra, half-buried hexagram circle, cobwebs,
##   bubbling witch cauldron, witch's broom, rusted iron cage, perched black crows).
func build_swamp_cave_room(grid: LightGrid, seed_val: int = 7) -> Dictionary:
	var lay := make_sample_layout("swamp_cave", seed_val)
	var fc: Dictionary = lay.floor_cells
	var root := Node3D.new()
	root.name = "SwampCaveSample"
	add_child(root)

	var lights: Array[Dictionary] = []
	var flames: Array[Dictionary] = []
	var swayers: Array[Dictionary] = []
	var tris := 0
	var draws := 0

	# Three SMALL natural bog water hollows (radius 0.56..0.72m — NOT a river!).
	var pool_centers: Array = [
		[Vector2(11.35, 14.35), 0.72, 0.58, 0.38],
		[Vector2(14.75, 12.15), 0.64, 0.52, -0.52],
		[Vector2(12.55, 10.65), 0.58, 0.48, 0.85],
	]

	var ground: Ground3D = null
	var h_fn := func(x: float, z: float) -> float:
		return ground.height_at(Vector2(x, z)) if ground != null else 0.04
	var cauldron_pos := Vector3(12.25, 0.04, 12.85)
	var cand_a := Vector3(13.75, 0.04, 12.35)
	var cand_b := Vector3(11.15, 0.04, 11.75)

	if _live:
		# 1. REAL approved overworld Swamp Ground3D (moss + wet mud bank + dark dipped hollows)!
		ground = Ground3D.new()
		ground.name = "SwampGround"
		ground.low = 0.035
		ground.land_at = func(p: Vector2) -> float:
			var roll := 0.06 * sin(p.x * 0.55 + p.y * 0.42) + 0.04 * cos(p.x * 0.92 - p.y * 0.78)
			var dip := 0.0
			for pc: Array in pool_centers:
				var c2: Vector2 = pc[0]
				var rad: float = float(pc[1]) + 0.55
				var d := p.distance_to(c2)
				if d < rad:
					dip = minf(dip, -0.24 * pow(1.0 - d / rad, 1.6))
			return roll + dip
		var kind_at := func(cell: Vector2i) -> int:
			var p := Vector2(float(cell.x) + 0.5, float(cell.y) + 0.5)
			for pc: Array in pool_centers:
				var c2: Vector2 = pc[0]
				if p.distance_to(c2) < float(pc[1]) * 0.85:
					return GroundBlend.SWAMP_WATER
				if p.distance_to(c2) < float(pc[1]) + 0.85:
					return GroundBlend.SWAMP_BANK
			# Predominantly lush wet mossy swamp floor (GroundBlend.WET) with dark wet bog mud pockets!
			var n := sin(p.x * 0.65 + sin(p.y * 0.52)) * 0.5 + cos(p.y * 0.74 - sin(p.x * 0.48)) * 0.5
			return GroundBlend.WET if n > -0.32 else GroundBlend.SWAMP_BANK
		var solid_at := func(cell: Vector2i) -> float:
			return 0.0 if fc.has(cell) else 1.0
		root.add_child(ground)
		ground.setup_made(Rect2i(0, 0, 2, 2), kind_at, solid_at)
		ground.work(Vector2(13.0, 13.0), 0)
		ground.material.set_shader_parameter("water_up", -0.06)
		ground.material.set_shader_parameter("rain", 0.28)
		if ground.grass != null:
			ground.grass.visible = false
		draws += 4

		# 2. Finished Cave3D 2x2-chunk outer void seal + Mountains v6 rock walls coated in THICK VELVETY MOSS!
		var cmat := Cave3D.material_for("swamp_cave")
		cmat.set_shader_parameter("origin", Vector2.ZERO)
		cmat.set_shader_parameter("rock_tint", Vector3(0.22, 0.28, 0.22))
		cmat.set_shader_parameter("floor_tint", Vector3(0.16, 0.20, 0.14))
		cmat.set_shader_parameter("ambient_col", Vector3(0.032, 0.088, 0.105))
		var moss_rock_mat := _bog_moss_rock_material()
		for cy in 2:
			for cx in 2:
				var ch := Vector2i(cx, cy)
				var snap := Cave3D.snapshot_chunk(lay, ch, 16)
				var cdata := Cave3D.build_chunk_data(snap)
				var built := Cave3D.build_chunk_node(cdata, cmat, "swamp_cave")
				if built.node != null:
					var cn: Node3D = built.node
					cn.position = Vector3(float(cx * 16), 0.0, float(cy * 16))
					# Coat ALL Mountains v6 rock wall/boulder MultiMeshes in thick velvety hanging cave moss!
					for child in cn.get_children():
						if child is MultiMeshInstance3D and String(child.name).begins_with("mk_"):
							(child as MultiMeshInstance3D).material_override = moss_rock_mat
					root.add_child(cn)
					tris += int(built.tris)
					draws += int(built.draw_calls)

		# 3. Three SMALL dark glossy swamp water pools + rising volumetric green swamp gas wisps!
		var pool_specs: Array = []
		var gas_origins: Array[Vector3] = []
		for pc: Array in pool_centers:
			var c2: Vector2 = pc[0]
			var py: float = float(h_fn.call(c2.x, c2.y)) + 0.045
			pool_specs.append([Vector3(c2.x, py, c2.y), Vector3(float(pc[1]), 1.0, float(pc[2])), float(pc[3])])
			gas_origins.append(Vector3(c2.x, py + 0.02, c2.y))
		var pool_mm := _make_plane_multimesh(pool_specs)
		var pool_mi := MultiMeshInstance3D.new()
		pool_mi.name = "BogSmallPools"
		pool_mi.multimesh = pool_mm
		pool_mi.material_override = _bog_pool_material()
		pool_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(pool_mi)
		tris += pool_specs.size() * 2
		draws += 1

		# Rising curling volumetric green swamp gas coming off every small pool (1 batched draw call!).
		var gas_mi := _make_bog_gas(gas_origins, 14, seed_val)
		gas_mi.name = "BogGreenGas"
		root.add_child(gas_mi)
		tris += gas_origins.size() * 14 * 2
		draws += 1

		# 4. Bioluminescent cyan-teal & electric seafoam swamp plants tucked tightly into the wet mossy cave walls!
		var biolum_bush := _bog_biolum_material("tr_leaves.png", Color(0.06, 0.92, 0.96), Color(0.22, 1.0, 0.48), 1.65)
		var biolum_fern := _bog_biolum_material(LIB_DIR + "models_desert2_albedo.png", Color(0.08, 0.94, 0.86), Color(0.20, 1.0, 0.46), 1.50)
		var wall_flora: Array = [
			# Back-left mossy cliff wall bioluminescent flora (hugging rock crevices!)
			["de_agave", false, Vector3(9.45, h_fn.call(9.45, 9.65), 9.65), Vector3(14, 28, -8), Vector3.ONE * 0.68, biolum_fern],
			["tr_bush_bloom", false, Vector3(10.05, h_fn.call(10.05, 8.95), 8.95), Vector3(0, -40, 0), Vector3.ONE * 0.85, biolum_bush],
			["de_agave", false, Vector3(9.25, h_fn.call(9.25, 11.45), 11.45), Vector3(10, 62, 6), Vector3.ONE * 0.64, biolum_fern],
			["tr_bush_green", false, Vector3(9.35, h_fn.call(9.35, 12.95), 12.95), Vector3(0, 18, 0), Vector3.ONE * 0.78, biolum_bush],
			# Back-top mossy cliff wall bioluminescent flora
			["de_agave", false, Vector3(11.35, h_fn.call(11.35, 8.65), 8.65), Vector3(16, 15, -6), Vector3.ONE * 0.66, biolum_fern],
			["tr_bush_bloom", false, Vector3(12.55, h_fn.call(12.55, 8.55), 8.55), Vector3(0, -32, 0), Vector3.ONE * 0.84, biolum_bush],
			["de_agave", false, Vector3(13.75, h_fn.call(13.75, 9.05), 9.05), Vector3(12, 52, 8), Vector3.ONE * 0.64, biolum_fern],
			["tr_bush_bloom", false, Vector3(15.05, h_fn.call(15.05, 9.75), 9.75), Vector3(0, -68, 0), Vector3.ONE * 0.82, biolum_bush],
			# Right mossy cliff wall bioluminescent flora
			["de_agave", false, Vector3(16.05, h_fn.call(16.05, 11.25), 11.25), Vector3(-12, 112, 8), Vector3.ONE * 0.66, biolum_fern],
			["tr_bush_green", false, Vector3(16.25, h_fn.call(16.25, 12.75), 12.75), Vector3(0, 44, 0), Vector3.ONE * 0.78, biolum_bush],
			["de_agave", false, Vector3(15.85, h_fn.call(15.85, 14.35), 14.35), Vector3(-10, -24, -6), Vector3.ONE * 0.62, biolum_fern],
			# Lower mossy boulder-margin bioluminescent accents
			["de_agave", false, Vector3(10.05, h_fn.call(10.05, 15.65), 15.65), Vector3(8, 38, -8), Vector3.ONE * 0.60, biolum_fern],
			["tr_bush_bloom", false, Vector3(15.25, h_fn.call(15.25, 15.85), 15.85), Vector3(0, -76, 0), Vector3.ONE * 0.76, biolum_bush],
		]
		var fl_added := _place_props(root, wall_flora)
		tris += int(fl_added.tris)
		draws += int(fl_added.draws)

		# 5. Blair Witch Project Ritual Decorations & Witch Grotto Props (EXACT verified texture atlases from crypt.json!).
		var bog_moss_out := _owner_tinted_mat("models_out", Color(0.34, 0.42, 0.30), 0.45)
		var bog_iron_fine := _owner_tinted_mat("models_fine", Color(0.42, 0.46, 0.38), 0.35)
		var bog_wood_out := _owner_tinted_mat("models_out", Color(0.30, 0.32, 0.22), 0.52)
		var bog_cauldron_in := _owner_tinted_mat("models_in", Color(0.38, 0.48, 0.38), 0.35)
		var bog_cr_stubs := _atlas_tinted_mat("cr_stubs", Color(0.68, 0.72, 0.62), 0.35, Vector3(0.03, 0.08, 0.11), Vector3.ZERO)
		var bog_cr_furnish := _atlas_tinted_mat("cr_furnish", Color(0.68, 0.72, 0.64), 0.32, Vector3(0.03, 0.08, 0.11), Vector3.ZERO)
		var bog_candles_mat := _atlas_tinted_mat("cr_furnish", Color(0.95, 0.86, 0.66), 0.18, Vector3(0.06, 0.07, 0.06), Vector3(0.34, 0.18, 0.04))
		var bog_floor_light_mat := _atlas_tinted_mat("cr_floor_light", Color(0.82, 0.78, 0.68), 0.20, Vector3(0.04, 0.08, 0.10), Vector3(0.18, 0.10, 0.02))
		var bog_skull_mount_mat := _atlas_tinted_mat("cr_skull_mounted", Color(0.76, 0.78, 0.70), 0.25, Vector3(0.03, 0.08, 0.11), Vector3.ZERO)
		var bog_gy_props := _atlas_tinted_mat("gy_props", Color(0.46, 0.48, 0.44), 0.35, Vector3(0.03, 0.08, 0.11), Vector3.ZERO)

		cauldron_pos = Vector3(12.25, h_fn.call(12.25, 12.85), 12.85)
		cand_a = Vector3(13.75, h_fn.call(13.75, 12.35), 12.35)
		cand_b = Vector3(11.15, h_fn.call(11.15, 11.75), 11.75)
		var cand_c := Vector3(13.25, h_fn.call(13.25, 13.85), 13.85)
		var cand_d := Vector3(14.15, h_fn.call(14.15, 10.65), 10.65)
		var beam_pos := Vector3(13.35, h_fn.call(13.35, 10.15) - 0.06, 10.15)

		var witch_props: Array = [
			# Half-buried occult hexagram stone ritual circle (EXACT cr_furnish atlas!)
			["cr_floor_medallion", false, Vector3(12.85, h_fn.call(12.85, 12.85) + 0.02, 12.85), Vector3(0, 18, 0), Vector3(1.42, 1.0, 1.42), bog_cr_furnish],
			# Bubbling Witch's Cauldron + Witch's Broom leaning beside it!
			["st_cauldron_m", true, cauldron_pos, Vector3(0, 38, 0), Vector3.ONE * 1.02, bog_cauldron_in],
			["st_broom", false, Vector3(11.45, h_fn.call(11.45, 12.45), 12.45), Vector3(14, 48, -12), Vector3.ONE * 1.15, bog_wood_out],
			# Weathered damp timber ritual frame + mounted horned bull skulls (EXACT cr_skull_mounted atlas!)
			["st_mine_beam", false, beam_pos, Vector3(4, -16, -4), Vector3(0.88, 0.92, 0.88), bog_wood_out],
			["cr_skull_mounted", false, beam_pos + Vector3(-0.35, 1.38, 0.25), Vector3(0, 28, 0), Vector3.ONE * 1.45, bog_skull_mount_mat],
			["cr_skull_mounted", false, Vector3(10.55, h_fn.call(10.55, 9.95) + 0.95, 9.95), Vector3(0, 42, 0), Vector3.ONE * 1.35, bog_skull_mount_mat],
			# Rusted iron witch's cage (EXACT models_out atlas!) + perched black crows!
			["st_cage", false, Vector3(14.85, h_fn.call(14.85, 10.65), 10.65), Vector3(0, -28, 0), Vector3.ONE * 0.86, bog_moss_out],
			["gy_crow", false, Vector3(14.85, h_fn.call(14.85, 10.65) + 1.62, 10.65), Vector3(0, 145, 0), Vector3.ONE * 1.35, bog_gy_props],
			["gy_crow", false, beam_pos + Vector3(0.45, 1.85, -0.05), Vector3(0, 35, 0), Vector3.ONE * 1.30, bog_gy_props],
			# Wrought-iron gothic candelabra (EXACT cr_floor_light atlas!) & melted wax candle clusters (EXACT cr_furnish atlas!)
			["cr_floor_light", false, cand_a, Vector3(0, 22, 0), Vector3.ONE * 0.95, bog_floor_light_mat],
			["cr_floor_light", false, cand_b, Vector3(0, -34, 0), Vector3.ONE * 0.90, bog_floor_light_mat],
			["cr_candle_cluster", false, cand_c, Vector3(0, 12, 0), Vector3.ONE * 1.35, bog_candles_mat],
			["cr_candle_cluster", false, cand_d, Vector3(0, 68, 0), Vector3.ONE * 1.30, bog_candles_mat],
			["cr_candle_cluster", false, Vector3(12.15, h_fn.call(12.15, 13.75), 13.75), Vector3(0, -45, 0), Vector3.ONE * 1.25, bog_candles_mat],
			# Stretched cobwebs (EXACT cr_furnish atlas!) in mossy cave crevices & timber arch!
			["cr_cobweb", false, beam_pos + Vector3(0.20, 1.28, 0.08), Vector3(0, -16, 0), Vector3.ONE * 1.55, bog_cr_furnish],
			["cr_cobweb", false, Vector3(14.45, h_fn.call(14.45, 10.85) + 0.95, 10.85), Vector3(0, 40, 0), Vector3.ONE * 1.40, bog_cr_furnish],
			["cr_cobweb", false, Vector3(10.55, h_fn.call(10.55, 11.45) + 0.72, 11.45), Vector3(0, 25, 0), Vector3.ONE * 1.35, bog_cr_furnish],
			# Moss-coated boulders, weathered witch chest, skulls & ritual bones!
			["mk_boulder_a", false, Vector3(10.25, h_fn.call(10.25, 10.95) - 0.08, 10.95), Vector3(0, 22, 0), Vector3(0.48, 0.44, 0.48), moss_rock_mat],
			["mk_boulder_b", false, Vector3(15.65, h_fn.call(15.65, 13.05) - 0.08, 13.05), Vector3(0, -45, 0), Vector3(0.46, 0.42, 0.46), moss_rock_mat],
			["mk_boulder_c", false, Vector3(13.65, h_fn.call(13.65, 16.05) - 0.08, 16.05), Vector3(0, 58, 0), Vector3(0.50, 0.44, 0.50), moss_rock_mat],
			["st_chest", false, Vector3(11.35, h_fn.call(11.35, 10.25), 10.25), Vector3(0, 32, 0), Vector3.ONE * 0.88, bog_iron_fine],
			["de_skull", false, Vector3(10.75, h_fn.call(10.75, 13.95), 13.95), Vector3(6, 42, -5), Vector3.ONE * 0.76, bog_moss_out],
			["cr_bones", false, Vector3(12.25, h_fn.call(12.25, 14.95), 14.95), Vector3(0, -28, 0), Vector3.ONE * 1.05, bog_cr_stubs],
			["cr_bones", false, Vector3(14.15, h_fn.call(14.15, 13.25), 13.25), Vector3(0, 64, 0), Vector3.ONE * 0.96, bog_cr_stubs],
		]
		var wp_added := _place_props(root, witch_props)
		tris += int(wp_added.tris)
		draws += int(wp_added.draws)

		# 6. Hanging & Planted-Stake Blair Witch Stick-Figure Effigies (grounded cleanly in mud or hung from timber!).
		var effigy_specs: Array = [
			[beam_pos + Vector3(0.05, 1.32, 0.10), 0.35, 0.85, true],     # hanging right under timber beam!
			[beam_pos + Vector3(0.55, 1.24, -0.10), -0.45, 0.72, true],   # second hanging effigy!
			[Vector3(10.65, h_fn.call(10.65, 12.65) + 0.52, 12.65), 0.55, 0.86, false],
			[Vector3(14.65, h_fn.call(14.65, 13.95) + 0.50, 13.95), -0.65, 0.84, false],
			[Vector3(12.15, h_fn.call(12.15, 15.25) + 0.50, 15.25), 0.25, 0.82, false],
		]
		var eff_res := _place_blair_witch_effigies(root, effigy_specs)
		tris += int(eff_res.tris)
		draws += int(eff_res.draws)
		swayers.append_array(eff_res.swayers)

		# 7. Glowing emerald brew inside cauldron + green witchfire + warm flickering ritual candle flames!
		var brew := MeshInstance3D.new()
		brew.name = "CauldronBrew"
		var bp := PlaneMesh.new()
		bp.size = Vector2(0.84, 0.84)
		brew.mesh = bp
		brew.position = cauldron_pos + Vector3(0.0, 0.74, 0.0)
		brew.material_override = _cauldron_brew_material()
		brew.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(brew)
		tris += 2
		draws += 1

		var green_flame_mat := _magic_flame_mat(Color(0.84, 1.0, 0.78), Color(0.18, 0.96, 0.42), Color(0.04, 0.42, 0.18))
		var cauld_fl := Fx3D.make("fire", cauldron_pos + Vector3(0.0, 0.80, 0.0), 0.52)
		if cauld_fl is MeshInstance3D:
			(cauld_fl as MeshInstance3D).material_override = green_flame_mat
		root.add_child(cauld_fl)
		flames.append({"node": cauld_fl, "power": 0.96, "dice": 0.43})

		# Warm orange-gold flickering candle flames on gothic candelabra & ritual clusters!
		for cfl: Array in [
			[cand_a + Vector3(0.0, 1.48, 0.0), 0.24, 1.15, 0.17],
			[cand_b + Vector3(0.0, 1.40, 0.0), 0.22, 1.08, 0.51],
			[cand_c + Vector3(0.0, 0.34, 0.0), 0.16, 1.02, 0.79],
			[cand_d + Vector3(0.0, 0.32, 0.0), 0.16, 1.00, 0.33],
		]:
			var fl := Fx3D.make("flame", cfl[0], float(cfl[1]))
			root.add_child(fl)
			flames.append({"node": fl, "power": float(cfl[2]), "dice": float(cfl[3])})
		draws += 5

		# Drifting luminous cyan-emerald bioluminescent bog spores (1 draw call).
		var parts := _make_underground_particles(0.0, Color(0.16, 0.98, 0.80), Color(0.34, 1.0, 0.44), Vector3(11.0, 2.5, 11.0), 72, seed_val)
		parts.name = "BogBiolumSpores"
		parts.position = Vector3(13.0, 0.0, 13.0)
		root.add_child(parts)
		tris += 72 * 2
		draws += 1

	# 8. Atmospheric LightGrid composition: Warm flickering ritual candelabra vs toxic emerald cauldron & cool bioluminescent blue-teal walls!
	var lspecs: Array = [
		[Vector2(cand_a.x, cand_a.z), Color(1.0, 0.44, 0.10) * 5.2, 7.2, 1.48, "fire"],
		[Vector2(cauldron_pos.x, cauldron_pos.z), Color(0.14, 0.94, 0.44) * 2.6, 5.8, 1.25, "fire"],
		[Vector2(cand_b.x, cand_b.z), Color(1.0, 0.48, 0.12) * 2.8, 5.4, 1.18, "fire"],
		[Vector2(10.0, 9.6), Color(0.06, 0.56, 1.0) * 2.9, 8.0, 1.35, "pulse"],
		[Vector2(15.6, 12.6), Color(0.06, 0.52, 1.0) * 2.8, 7.8, 1.32, "pulse"],
	]
	for ls: Array in lspecs:
		var lid := -1
		if grid != null:
			lid = grid.add(ls[0], ls[1], float(ls[2]), float(ls[3]), 1.08)
		lights.append({
			"id": lid, "base_color": ls[1], "mode": ls[4], "speed": 1.30,
			"dice": _det_float(["bog_l", (ls[0] as Vector2).x, (ls[0] as Vector2).y]),
		})

	var entry := {
		"style": "swamp_cave", "node": root, "grid": grid, "lights": lights,
		"flames": flames, "swayers": swayers, "tris": tris, "draws": draws,
		"center": Vector3(13.0, 0.0, 12.7),
		"missing_models": missing_models_for("swamp_cave"),
	}
	_rooms.append(entry)
	return entry


# --- Sample Room 2: Corrupted Oasis v3 (S5-14) -----------------------------------------------------------------------

## Builds one AAA Sun-Drenched Collapsed Canyon Corrupted Oasis room (v3):
## - REAL approved Desert Sand Dunes ground (Ground3D DESERT_SAND + sculpted asymmetric wind-carved dunes!)
## - Bright overhead desert sunlight pouring through a collapsed mountain canyon sky opening (real
##   DirectionalLight3D shadows + subtle golden volumetric sunbeams!)
## - Towering sunlit terracotta-sandstone Mountains v6 canyon cliffs (approved rock_kit.gdshader sandy=1.0)
## - Approved v5 high-detail Desert Flora (de_joshua, de_joshua_b, de_cactus_tall/barrel, de_agave,
##   de_prickly_pear, de_skull) with real sunlit PBR materials & real cast shadows (ZERO cheap purple palms!)
## - Realistic soot & grey ash scorch patches beneath active crackling fires, curling dark smoke, & sparks
## - Glossy volcanic black obsidian crystal clusters catching bright desert sun glints + pulsing crimson & violet veins!
func build_corrupted_oasis_room(grid: LightGrid, seed_val: int = 7) -> Dictionary:
	var lay := make_sample_layout("corrupted_oasis", seed_val)
	var fc: Dictionary = lay.floor_cells
	var root := Node3D.new()
	root.name = "CorruptedOasisSample"
	add_child(root)

	var lights: Array[Dictionary] = []
	var flames: Array[Dictionary] = []
	var tris := 0
	var draws := 0

	var ground: Ground3D = null
	var h_fn := func(x: float, z: float) -> float:
		return ground.height_at(Vector2(x, z)) if ground != null else 0.0

	if _live:
		# 1. REAL approved Desert Sand Dunes (Ground3D DESERT_SAND + asymmetric sculpted dune crests & ripples!).
		ground = Ground3D.new()
		ground.name = "DesertDuneGround"
		ground.low = 0.0
		ground.land_at = func(p: Vector2) -> float:
			# Sculpted sweeping desert sand dunes (gentle sunlit windward slope, crisp steep leeward slip-face!)
			# plus natural bowl lift around the canyon cliff perimeter.
			var u := p.x * 0.84 - p.y * 0.54
			var warp := 1.45 * sin(p.x * 0.24 + p.y * 0.19 + 0.7) + 0.75 * cos(p.y * 0.36 - p.x * 0.14)
			var phi := (u + warp) * (TAU / 6.8)
			var skewed := phi - 0.46 * sin(phi)
			var ridge := pow(0.5 + 0.5 * sin(skewed), 1.35) * 0.58
			var bowl := clampf((p.distance_to(Vector2(13.0, 12.8)) - 4.8) * 0.12, 0.0, 0.65)
			return ridge + bowl
		var kind_at := func(_cell: Vector2i) -> int:
			return GroundBlend.DESERT_SAND
		var solid_at := func(cell: Vector2i) -> float:
			return 0.0 if fc.has(cell) else 0.72
		root.add_child(ground)
		ground.setup_made(Rect2i(0, 0, 2, 2), kind_at, solid_at)
		ground.work(Vector2(13.0, 13.0), 0)
		if ground.grass != null:
			ground.grass.visible = false
		draws += 4

		# 2. Towering Sunlit Terracotta-Sandstone Mountain Canyon Walls (REAL approved rock_kit.gdshader sandy=1.0!).
		var sand_rock_mat := _oasis_sandstone_rock_material()
		var desert_flora_mat := PieceLayer.skin("models_desert2")
		var desert_out_mat := PieceLayer.skin("models_out")
		var scorched_wood_mat := _sunlit_tinted_mat("models_out", Color(0.16, 0.13, 0.11), 0.80)
		var sand_ruin_mat := _sunlit_sandstone_kit_mat()

		# Wrap massive sculpted sandstone mountain cliffs all around the back & flanks + foreground canyon rim
		# so the room feels like a dramatic sun-drenched collapsed desert canyon / oasis cavern!
		var cliff_and_props: Array = [
			# Massive Back-Wall Sandstone Mountain Cliffs (upper canyon ridge catching bright golden sun!)
			["mk_buttress_b", false, Vector3(9.4, h_fn.call(9.4, 6.2) - 0.55, 6.2), Vector3(0, 22, 0), Vector3(0.42, 0.44, 0.40), sand_rock_mat],
			["mk_outcrop_a", false, Vector3(12.0, h_fn.call(12.0, 5.8) - 0.45, 5.8), Vector3(0, 38, 0), Vector3(0.86, 1.05, 0.78), sand_rock_mat],
			["mk_buttress_b", false, Vector3(14.8, h_fn.call(14.8, 6.4) - 0.55, 6.4), Vector3(0, 46, 0), Vector3(0.42, 0.42, 0.38), sand_rock_mat],
			["mk_outcrop_a", false, Vector3(17.4, h_fn.call(17.4, 7.6) - 0.45, 7.6), Vector3(0, 64, 0), Vector3(0.82, 0.96, 0.74), sand_rock_mat],
			# Left Canyon Mountain Wall
			["mk_outcrop_a", false, Vector3(6.6, h_fn.call(6.6, 8.8) - 0.45, 8.8), Vector3(0, 48, 0), Vector3(0.84, 0.98, 0.76), sand_rock_mat],
			["mk_buttress_b", false, Vector3(6.2, h_fn.call(6.2, 11.8) - 0.55, 11.8), Vector3(0, 56, 0), Vector3(0.38, 0.38, 0.36), sand_rock_mat],
			["mk_outcrop_a", false, Vector3(6.8, h_fn.call(6.8, 14.8) - 0.45, 14.8), Vector3(0, 72, 0), Vector3(0.76, 0.84, 0.68), sand_rock_mat],
			# Right Canyon Mountain Wall
			["mk_buttress_b", false, Vector3(18.6, h_fn.call(18.6, 10.6) - 0.55, 10.6), Vector3(0, -48, 0), Vector3(0.38, 0.36, 0.36), sand_rock_mat],
			["mk_outcrop_a", false, Vector3(18.4, h_fn.call(18.4, 13.8) - 0.45, 13.8), Vector3(0, -32, 0), Vector3(0.78, 0.82, 0.70), sand_rock_mat],
			# Low Foreground Canyon Rim Boulders & Sandstone Talus (frames bottom of phone screen naturally!)
			["mk_boulder_a", false, Vector3(9.4, h_fn.call(9.4, 16.4) - 0.14, 16.4), Vector3(0, 32, 0), Vector3(0.72, 0.64, 0.72), sand_rock_mat],
			["mk_boulder_b", false, Vector3(12.2, h_fn.call(12.2, 17.6) - 0.14, 17.6), Vector3(0, -42, 0), Vector3(0.76, 0.66, 0.76), sand_rock_mat],
			["mk_boulder_c", false, Vector3(15.4, h_fn.call(15.4, 17.2) - 0.14, 17.2), Vector3(0, 58, 0), Vector3(0.74, 0.62, 0.74), sand_rock_mat],
			["mk_boulder_a", false, Vector3(17.6, h_fn.call(17.6, 16.0) - 0.14, 16.0), Vector3(0, -18, 0), Vector3(0.68, 0.58, 0.68), sand_rock_mat],
			["mk_boulder_b", false, Vector3(9.6, h_fn.call(9.6, 10.1) - 0.12, 10.1), Vector3(0, 26, 0), Vector3(0.62, 0.56, 0.62), sand_rock_mat],
			["mk_boulder_c", false, Vector3(15.6, h_fn.call(15.6, 9.6) - 0.12, 9.6), Vector3(0, -52, 0), Vector3(0.64, 0.58, 0.64), sand_rock_mat],
			["mk_rubble_a", false, Vector3(11.4, h_fn.call(11.4, 10.4) - 0.06, 10.4), Vector3(0, 18, 0), Vector3(0.64, 0.52, 0.64), sand_rock_mat],
			["mk_rubble_a", false, Vector3(14.8, h_fn.call(14.8, 15.6) - 0.06, 15.6), Vector3(0, -34, 0), Vector3(0.62, 0.50, 0.62), sand_rock_mat],
			# Half-buried ancient sunlit desert sandstone ruins jutting out of the golden sand dunes!
			["sandstone_parapet_a", true, Vector3(11.2, h_fn.call(11.2, 9.4) - 0.10, 9.4), Vector3(6, 18, -4), Vector3(1.15, 0.92, 1.15), sand_ruin_mat],
			["sandstone_pier", true, Vector3(12.4, h_fn.call(12.4, 9.2) - 0.08, 9.2), Vector3(-4, 18, 5), Vector3(1.05, 1.05, 1.05), sand_ruin_mat],
			["sandstone_parapet_a", true, Vector3(14.6, h_fn.call(14.6, 15.8) - 0.12, 15.8), Vector3(-5, -24, 4), Vector3(1.05, 0.76, 1.05), sand_ruin_mat],
			# APPROVED v5 HIGH-DETAIL DESERT TREES & FLORA (models_desert2, real desert sunlight + cast shadows!)
			["de_joshua", false, Vector3(9.85, h_fn.call(9.85, 11.45) - 0.06, 11.45), Vector3(0, 28, 0), Vector3.ONE * 0.72, desert_flora_mat],
			["de_joshua_b", false, Vector3(15.85, h_fn.call(15.85, 11.35) - 0.06, 11.35), Vector3(0, -46, 0), Vector3.ONE * 0.88, desert_flora_mat],
			["de_joshua_b", false, Vector3(10.65, h_fn.call(10.65, 15.15) - 0.06, 15.15), Vector3(0, 112, 0), Vector3.ONE * 0.76, desert_flora_mat],
			["de_cactus_tall", false, Vector3(14.65, h_fn.call(14.65, 9.85) - 0.04, 9.85), Vector3(0, 42, 0), Vector3.ONE * 0.86, desert_flora_mat],
			["de_cactus_tall", false, Vector3(9.45, h_fn.call(9.45, 13.75) - 0.04, 13.75), Vector3(0, -64, 0), Vector3.ONE * 0.80, desert_flora_mat],
			["de_cactus_barrel", false, Vector3(11.65, h_fn.call(11.65, 14.35) - 0.03, 14.35), Vector3(0, 18, 0), Vector3.ONE * 0.92, desert_flora_mat],
			["de_cactus_barrel", false, Vector3(15.35, h_fn.call(15.35, 14.55) - 0.03, 14.55), Vector3(0, 84, 0), Vector3.ONE * 0.84, desert_flora_mat],
			["de_prickly_pear", false, Vector3(10.55, h_fn.call(10.55, 10.35) - 0.03, 10.35), Vector3(0, -28, 0), Vector3.ONE * 0.86, desert_flora_mat],
			["de_agave", false, Vector3(14.95, h_fn.call(14.95, 10.85) - 0.03, 10.85), Vector3(0, 52, 0), Vector3.ONE * 0.82, desert_flora_mat],
			["de_agave", false, Vector3(11.25, h_fn.call(11.25, 15.65) - 0.03, 15.65), Vector3(0, -76, 0), Vector3.ONE * 0.78, desert_flora_mat],
			# Bleached desert skulls & charred burning dead timber piles in the scorched oasis heart!
			["de_skull", false, Vector3(11.95, h_fn.call(11.95, 13.65), 13.65), Vector3(5, 36, -6), Vector3.ONE * 0.86, desert_out_mat],
			["de_skull", false, Vector3(14.35, h_fn.call(14.35, 11.45), 11.45), Vector3(-4, -128, 5), Vector3.ONE * 0.78, desert_out_mat],
			["st_wood_pile", false, Vector3(12.95, h_fn.call(12.95, 12.65) - 0.06, 12.65), Vector3(0, 24, 0), Vector3(0.68, 0.52, 0.68), scorched_wood_mat],
			["st_log_stack", false, Vector3(11.15, h_fn.call(11.15, 11.75) - 0.06, 11.75), Vector3(6, -38, -8), Vector3(0.62, 0.48, 0.66), scorched_wood_mat],
		]
		var added := _place_props(root, cliff_and_props, true)  # REAL cast shadows onto sunlit desert sand dunes!
		tris += int(added.tris)
		draws += int(added.draws)

		# 3. Realistic Soot & Grey Ash Scorch Patches CONFORMED VERTEX-BY-VERTEX to the 3D desert sand dunes!
		var scorch_specs: Array = [
			[Vector2(12.85, 12.55), 2.15, 1.85, 0.32],
			[Vector2(11.15, 11.75), 1.45, 1.25, -0.58],
			[Vector2(14.45, 13.55), 1.35, 1.18, 0.74],
		]
		var sc_mi := _make_conformed_scorch_mesh(scorch_specs, h_fn)
		sc_mi.name = "OasisScorchPatches"
		sc_mi.material_override = _oasis_scorch_material()
		sc_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(sc_mi)
		tris += scorch_specs.size() * 10 * 10 * 2
		draws += 1

		# 4. Dramatic Clustered Jet-Black Volcanic Obsidian Crystal Eruptions bursting out of scorched sand & canyon cliffs!
		var crystal_specs: Array = [
			# Central scorched rift: tight jagged 3-spire black obsidian eruption!
			["mi_crystal_wall_a", Vector3(12.55, h_fn.call(12.55, 12.35) - 0.12, 12.35), Vector3(18, 22, -16), Vector3(2.25, 3.10, 2.25), 0.08, 0.90],
			["mi_crystal_wall_b", Vector3(13.25, h_fn.call(13.25, 12.75) - 0.12, 12.75), Vector3(-14, -48, -20), Vector3(2.05, 2.75, 2.05), 0.24, 0.82],
			["mi_crystal_wall_a", Vector3(12.85, h_fn.call(12.85, 13.05) - 0.10, 13.05), Vector3(12, 118, 14), Vector3(1.70, 2.25, 1.70), 0.36, 0.50],
			# Canyon cliff-wall obsidian eruptions swallowing the sandstone!
			["mi_crystal_wall_a", Vector3(10.65, h_fn.call(10.65, 9.25) - 0.12, 9.25), Vector3(18, 34, 16), Vector3(2.20, 3.05, 2.20), 0.45, 0.12],
			["mi_crystal_wall_b", Vector3(15.65, h_fn.call(15.65, 9.15) - 0.12, 9.15), Vector3(14, -42, -18), Vector3(2.20, 2.95, 2.20), 0.62, 0.14],
			["mi_crystal_wall_b", Vector3(14.55, h_fn.call(14.55, 13.65) - 0.10, 13.65), Vector3(14, -110, -16), Vector3(1.90, 2.55, 1.90), 0.78, 0.20],
			["mi_crystal_wall_a", Vector3(10.25, h_fn.call(10.25, 13.95) - 0.10, 13.95), Vector3(-14, 78, 16), Vector3(1.75, 2.35, 1.75), 0.91, 0.28],
		]
		var c_added := _place_crystals(root, crystal_specs, true)
		tris += int(c_added.tris)
		draws += int(c_added.draws)

		# 5. Live Crackling Fires, Tall Curling Dark Smoke Columns, & Rising Hot Sparks!
		var fire_spots: Array = [
			[Vector3(12.95, h_fn.call(12.95, 12.65) + 0.14, 12.65), 1.25, 1.45],
			[Vector3(11.15, h_fn.call(11.15, 11.75) + 0.12, 11.75), 0.88, 1.28],
			[Vector3(14.45, h_fn.call(14.45, 13.55) + 0.10, 13.55), 0.76, 1.22],
		]
		for fs: Array in fire_spots:
			var p3: Vector3 = fs[0]
			var fl := Fx3D.make("fire", p3, float(fs[1]))
			root.add_child(fl)
			flames.append({"node": fl, "power": float(fs[2]), "dice": _det_float(["oas_f", p3.x, p3.z])})
			var emb := Fx3D.make("embers", p3 + Vector3(0.0, 0.24, 0.0), 1.05)
			root.add_child(emb)
			var smk := Fx3D.make("hearth_smoke", p3 + Vector3(0.0, 0.42, 0.0), 1.25)
			root.add_child(smk)
			draws += 3

		# 6. Subtle Slanted Golden Desert Sunbeams pouring down from the Canyon Sky Opening above!
		var sb_mat := _oasis_sunbeam_material()
		for sb: Array in [
			[Vector3(11.8, 3.2, 11.8), Vector3(2.8, 6.2, 1.0), Vector3(-18, 45, 22)],
			[Vector3(13.6, 3.4, 13.2), Vector3(2.4, 6.0, 1.0), Vector3(-18, 45, 22)],
		]:
			var mi := MeshInstance3D.new()
			mi.name = "DesertSunbeam"
			var q := QuadMesh.new()
			q.size = Vector2((sb[1] as Vector3).x, (sb[1] as Vector3).y)
			mi.mesh = q
			mi.position = sb[0]
			var r3: Vector3 = sb[2]
			mi.rotation = Vector3(deg_to_rad(r3.x), deg_to_rad(r3.y), deg_to_rad(r3.z))
			mi.material_override = sb_mat
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			root.add_child(mi)
			tris += 2
			draws += 1

		# Drifting sunlit golden desert dust motes & ember sparks (1 draw call).
		var parts := _make_underground_particles(1.0, Color(1.0, 0.72, 0.34), Color(1.0, 0.36, 0.14), Vector3(12.5, 3.0, 12.5), 68, seed_val + 17)
		parts.name = "OasisSunlitDustAndEmbers"
		parts.position = Vector3(13.0, 0.0, 12.8)
		root.add_child(parts)
		tris += 68 * 2
		draws += 1

	# 7. Pulsing Crimson Firelight + Arcane Violet Crystal Light in the shadowed canyon alcoves!
	var lspecs: Array = [
		[Vector2(12.95, 12.65), Color(1.0, 0.34, 0.12) * 3.8, 7.2, 1.45, "pulse", 1.75, 0.00],
		[Vector2(11.15, 11.75), Color(1.0, 0.48, 0.14) * 2.4, 5.2, 1.22, "fire", 1.0, 0.22],
		[Vector2(15.65, 9.25), Color(0.56, 0.18, 1.0) * 3.4, 7.2, 1.40, "pulse", 1.65, 0.48],
		[Vector2(10.65, 9.25), Color(0.54, 0.18, 1.0) * 3.0, 6.8, 1.35, "pulse", 1.55, 0.76],
		[Vector2(14.55, 13.65), Color(0.58, 0.16, 1.0) * 2.6, 5.6, 1.25, "pulse", 1.45, 0.34],
	]
	for ls: Array in lspecs:
		var lid := -1
		if grid != null:
			lid = grid.add(ls[0], ls[1], float(ls[2]), float(ls[3]), 1.15)
		lights.append({
			"id": lid, "base_color": ls[1], "mode": ls[4], "speed": float(ls[5]), "dice": float(ls[6]),
		})

	var entry := {
		"style": "corrupted_oasis", "node": root, "grid": grid, "lights": lights,
		"flames": flames, "swayers": [], "tris": tris, "draws": draws,
		"center": Vector3(13.0, 0.25, 12.6),
		"missing_models": missing_models_for("corrupted_oasis"),
	}
	_rooms.append(entry)
	return entry


# --- Helpers: Reusable Mesh Loading, MultiMesh Batching, Blair Witch Stick Effigies & Materials -----------------------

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
		# For rock_kit.gdshader, INSTANCE_CUSTOM.w = 16.0 sets sandy = 1.0 (desert terracotta sandstone!).
		var flags := 16.0 if (pid.begins_with("mk_") and mat == _mat_cache.get("oasis_sand_rock")) else 0.0
		(groups[gkey].customs as Array).append(Color(pos.y, dice, maxf(sc.y * 2.0, 0.5), flags))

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
		# NEVER enable use_custom_data on SetLibrary (de_*/st_*) meshes — set_lit.gdshader reads INSTANCE_CUSTOM as array layer!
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


## Composes simple crossed-twig Blair Witch stick-figure effigies (primitive sticks only — zero new detailed models!).
static func _blair_witch_effigy_mesh() -> ArrayMesh:
	if _effigy_mesh_cache != null:
		return _effigy_mesh_cache
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	# Iconic Blair Witch stickman silhouette: spine, wide crooked crossbar arms, two angled legs, triangular twig head!
	var sticks: Array = [
		[Vector3(0.0, -0.45, 0.0), Vector3(0.0, 0.42, 0.0), 0.022],          # central spine
		[Vector3(-0.34, 0.16, 0.02), Vector3(0.36, 0.22, -0.02), 0.020],    # outstretched arms stick
		[Vector3(-0.26, 0.28, 0.0), Vector3(0.24, -0.32, 0.03), 0.017],     # diagonal lashed torso brace
		[Vector3(0.24, 0.28, -0.02), Vector3(-0.22, -0.34, 0.02), 0.017],   # counter-diagonal brace
		[Vector3(-0.02, -0.10, 0.0), Vector3(-0.22, -0.58, 0.03), 0.019],   # left leg stick
		[Vector3(0.02, -0.10, 0.0), Vector3(0.24, -0.56, -0.03), 0.019],    # right leg stick
		[Vector3(-0.14, 0.34, 0.0), Vector3(0.0, 0.56, 0.0), 0.016],        # triangle head left
		[Vector3(0.14, 0.34, 0.0), Vector3(0.0, 0.56, 0.0), 0.016],         # triangle head right
		[Vector3(-0.14, 0.34, 0.0), Vector3(0.14, 0.34, 0.0), 0.015],       # triangle head base
	]
	for seg: Array in sticks:
		_append_twig_rod(st, seg[0] as Vector3, seg[1] as Vector3, float(seg[2]))
	st.generate_normals()
	_effigy_mesh_cache = st.commit()
	return _effigy_mesh_cache


static func _append_twig_rod(st: SurfaceTool, a: Vector3, b: Vector3, rad: float) -> void:
	var axis := (b - a)
	if axis.length_squared() < 1e-6:
		return
	var dir := axis.normalized()
	var ref := Vector3.UP if absf(dir.y) < 0.9 else Vector3.RIGHT
	var side := dir.cross(ref).normalized()
	var up := side.cross(dir).normalized()
	var sides := 5
	for i in sides:
		var ang0 := float(i) / float(sides) * TAU
		var ang1 := float(i + 1) / float(sides) * TAU
		var o0 := (side * cos(ang0) + up * sin(ang0)) * rad
		var o1 := (side * cos(ang1) + up * sin(ang1)) * rad
		var p00 := a + o0
		var p10 := a + o1
		var p11 := b + o1
		var p01 := b + o0
		for v: Vector3 in [p00, p10, p11, p00, p11, p01]:
			st.set_uv(Vector2(0.5, 0.5))
			st.add_vertex(v)


static func _place_blair_witch_effigies(root: Node3D, specs: Array) -> Dictionary:
	var m := _blair_witch_effigy_mesh()
	var mat := _atlas_tinted_mat("cr_stubs", Color(0.28, 0.22, 0.16), 0.85, Vector3(0.04, 0.09, 0.10), Vector3.ZERO)
	var swayers: Array[Dictionary] = []
	var tri_one := _mesh_tris(m)
	for i in specs.size():
		var sp: Array = specs[i]
		var mi := MeshInstance3D.new()
		mi.name = "BlairWitchEffigy_%d" % i
		mi.mesh = m
		mi.position = sp[0]
		mi.rotation = Vector3(0.0, float(sp[1]), 0.0)
		mi.scale = Vector3.ONE * float(sp[2])
		mi.material_override = mat
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(mi)
		if bool(sp[3]):
			swayers.append({"node": mi, "base_ry": float(sp[1]), "base_rz": 0.0, "phase": float(i) * 1.9})
	return {"tris": tri_one * specs.size(), "draws": specs.size(), "swayers": swayers}


static func _make_bog_gas(origins: Array[Vector3], per_pool: int, seed_val: int) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	var q := QuadMesh.new()
	q.size = Vector2(2.0, 2.0)
	mm.mesh = q
	var total := origins.size() * per_pool
	mm.instance_count = total
	var idx := 0
	for pi in origins.size():
		var org: Vector3 = origins[pi]
		for k in per_pool:
			mm.set_instance_transform(idx, Transform3D(Basis.IDENTITY, org))
			mm.set_instance_custom_data(idx, Color(
				_det_float(["bg_p", seed_val, pi, k]),
				_det_float(["bg_s", seed_val, pi, k]),
				_det_float(["bg_d", seed_val, pi, k]),
				_det_float(["bg_z", seed_val, pi, k])
			))
			idx += 1
	mm.custom_aabb = AABB(Vector3(4.0, -1.0, 4.0), Vector3(18.0, 5.0, 18.0))
	var m := ShaderMaterial.new()
	m.shader = SHADER_BOG_GAS
	m.render_priority = -2
	var mmi := MultiMeshInstance3D.new()
	mmi.multimesh = mm
	mmi.material_override = m
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return mmi


## Builds 10x10 subdivided scorch meshes conformed vertex-by-vertex to the 3D desert sand dune heightfield (ZERO clipping!).
static func _make_conformed_scorch_mesh(specs: Array, h_fn: Callable) -> MeshInstance3D:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var segs := 10
	for sp: Array in specs:
		var ctr: Vector2 = sp[0]
		var rx: float = float(sp[1])
		var rz: float = float(sp[2])
		var yaw: float = float(sp[3])
		var cs := cos(yaw)
		var sn := sin(yaw)
		for iz in segs:
			var v0 := float(iz) / float(segs)
			var v1 := float(iz + 1) / float(segs)
			for ix in segs:
				var u0 := float(ix) / float(segs)
				var u1 := float(ix + 1) / float(segs)
				var pts: Array[Vector3] = []
				var uvs: Array[Vector2] = [Vector2(u0, v0), Vector2(u1, v0), Vector2(u1, v1), Vector2(u0, v1)]
				for uv_c: Vector2 in uvs:
					var lx := (uv_c.x * 2.0 - 1.0) * rx
					var lz := (uv_c.y * 2.0 - 1.0) * rz
					var wx := ctr.x + lx * cs - lz * sn
					var wz := ctr.y + lx * sn + lz * cs
					var wy: float = float(h_fn.call(wx, wz)) + 0.14
					pts.append(Vector3(wx, wy, wz))
				for tri_i: Array in [[0, 1, 2], [0, 2, 3]]:
					for k: int in tri_i:
						st.set_normal(Vector3.UP)
						st.set_uv(uvs[k])
						st.add_vertex(pts[k])
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	return mi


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


static func _sunlit_owner_mat(array_name: String) -> ShaderMaterial:
	var key := "sunlit_%s" % array_name
	if _mat_cache.has(key):
		return _mat_cache[key]
	var m := SetLibrary.set_material(array_name)
	SetLibrary.outside(m)
	_mat_cache[key] = m
	return m


static func _sunlit_tinted_mat(array_name: String, hue: Color, mix_amt: float) -> ShaderMaterial:
	var key := "sunlit_t_%s_%s_%.2f" % [array_name, hue.to_html(false), mix_amt]
	if _mat_cache.has(key):
		return _mat_cache[key]
	var m := SetLibrary.set_material(array_name)
	m.set_shader_parameter("stored", false)
	SetLibrary.painted(m)
	m.set_shader_parameter("all_stone", true)
	m.set_shader_parameter("stone_hue", Vector4(hue.r, hue.g, hue.b, mix_amt))
	_mat_cache[key] = m
	return m


static func _sunlit_sandstone_kit_mat() -> ShaderMaterial:
	if _mat_cache.has("sunlit_sand_kit"):
		return _mat_cache["sunlit_sand_kit"]
	var m := SetLibrary.set_material("library")
	SetLibrary.outside(m)
	m.set_shader_parameter("all_stone", true)
	m.set_shader_parameter("stone_hue", Vector4(0.84, 0.66, 0.42, 0.85))
	_mat_cache["sunlit_sand_kit"] = m
	return m


static func _bog_moss_rock_material() -> ShaderMaterial:
	if _mat_cache.has("bog_moss_rock"):
		return _mat_cache["bog_moss_rock"]
	var m := ShaderMaterial.new()
	m.shader = SHADER_BOG_MOSS_ROCK
	for pair: Array in [
		["rock_n", PIECE_DIR + "mk_rock_n.png"],
		["rock_c", PIECE_DIR + "mk_rock_c.png"],
		["grain", PIECE_DIR + "mk_grain.png"],
	]:
		if ResourceLoader.exists(pair[1]):
			m.set_shader_parameter(pair[0], load(pair[1]))
	_mat_cache["bog_moss_rock"] = m
	return m


static func _oasis_sandstone_rock_material() -> ShaderMaterial:
	if _mat_cache.has("oasis_sand_rock"):
		return _mat_cache["oasis_sand_rock"]
	var m := ShaderMaterial.new()
	m.shader = SHADER_ROCK_KIT
	for pair: Array in [
		["rock_n", PIECE_DIR + "mk_rock_n.png"],
		["rock_c", PIECE_DIR + "mk_rock_c.png"],
		["grain", PIECE_DIR + "mk_grain.png"],
	]:
		if ResourceLoader.exists(pair[1]):
			m.set_shader_parameter(pair[0], load(pair[1]))
	m.set_shader_parameter("stone_hue", Vector4(1.42, 0.96, 0.56, 0.94))
	m.set_shader_parameter("grey", 0.0)
	_mat_cache["oasis_sand_rock"] = m
	return m


static func _bog_biolum_material(tex_name: String, col_a: Color, col_b: Color, pwr: float) -> ShaderMaterial:
	var key := "biolum_%s_%s" % [tex_name, col_a.to_html(false)]
	if _mat_cache.has(key):
		return _mat_cache[key]
	var m := ShaderMaterial.new()
	m.shader = SHADER_BOG_BIOLUM
	var full_p := tex_name if tex_name.begins_with("res://") else (PIECE_DIR + tex_name)
	if tex_name != "" and ResourceLoader.exists(full_p):
		m.set_shader_parameter("col_tex", load(full_p))
		m.set_shader_parameter("use_tex", true)
	else:
		m.set_shader_parameter("use_tex", false)
	m.set_shader_parameter("glow_col_a", col_a)
	m.set_shader_parameter("glow_col_b", col_b)
	m.set_shader_parameter("glow_power", pwr)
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
	m.set_shader_parameter("deep_color", Vector3(0.02, 0.22, 0.08))
	m.set_shader_parameter("slime_color", Vector3(0.16, 0.78, 0.28))
	m.set_shader_parameter("glow_color", Vector3(0.30, 1.0, 0.40))
	m.set_shader_parameter("slime_amount", 0.80)
	_mat_cache["cauldron_brew"] = m
	return m


static func _oasis_crystal_material() -> ShaderMaterial:
	if _mat_cache.has("oasis_crystal"):
		return _mat_cache["oasis_crystal"]
	var m := ShaderMaterial.new()
	m.shader = SHADER_CRYSTAL
	_mat_cache["oasis_crystal"] = m
	return m


static func _oasis_scorch_material() -> ShaderMaterial:
	if _mat_cache.has("oasis_scorch"):
		return _mat_cache["oasis_scorch"]
	var m := ShaderMaterial.new()
	m.shader = SHADER_OASIS_SCORCH
	m.render_priority = -3
	_mat_cache["oasis_scorch"] = m
	return m


static func _oasis_sunbeam_material() -> ShaderMaterial:
	if _mat_cache.has("oasis_sunbeam"):
		return _mat_cache["oasis_sunbeam"]
	var m := ShaderMaterial.new()
	m.shader = SHADER_OASIS_SUNBEAM
	m.render_priority = -1
	_mat_cache["oasis_sunbeam"] = m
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
	var h: int = 2166136261
	for p in parts:
		var s := str(p)
		for i in s.length():
			h = int((h ^ s.unicode_at(i)) * 16777619) & 0x7FFFFFFF
	return float(h % 100000) / 100000.0
