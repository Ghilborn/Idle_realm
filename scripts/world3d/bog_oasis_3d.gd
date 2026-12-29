class_name BogOasis3D
extends WorldLayer3D
## 3D Swamp Cave (S5-13) and Corrupted Oasis (S5-14) room dressing & lighting layer (v2).
## Reuses finished Cave3D sculpted cavern floors & Mountains v6 mountain cliffs plus existing approved models
## recoloured and resized — ZERO new detailed models.
## - Swamp Cave (S5-13): massive wet mossy Mountains v6 cave walls (zero low-poly stalagmites), compact dark glossy
##   bog puddles, warm iron brazier + wall torch contrasted against emerald witch cauldron, roots/driftwood & slime drips.
## - Corrupted Oasis (S5-14): massive towering sandstone mountain cavern walls, golden desert sand turning into charred
##   black burnt sand with ember cracks, burned charred palm trees & desert plants (de_palm/joshua/agave/cactus),
##   live burning fires/smoke/embers, black obsidian crystals, and pulsing crimson & violet LightGrid lights.

const BOG_CFG_PATH := "res://data/world3d/pieces/bog.json"
const OASIS_CFG_PATH := "res://data/world3d/pieces/corrupted.json"

const SHADER_POOL := preload("res://shaders/world3d/bog_pool.gdshader")
const SHADER_CRYSTAL := preload("res://shaders/world3d/oasis_crystal.gdshader")
const SHADER_PARTICLES := preload("res://shaders/world3d/bog_slime_drip.gdshader")
const SHADER_TINT := preload("res://shaders/world3d/underground_tint.gdshader")
const SHADER_CRYPT_STONE := preload("res://shaders/world3d/crypt_stone.gdshader")
const SHADER_MAGIC_FLAME := preload("res://shaders/world3d/magic_flame.gdshader")
const SHADER_OASIS_SAND := preload("res://shaders/world3d/oasis_sand_floor.gdshader")
const SHADER_CHARRED_FLORA := preload("res://shaders/world3d/charred_flora.gdshader")

const PIECE_DIR := "res://assets/world3d/pieces/"
const KIT_DIR := "res://assets/world3d/kit/"
const LIB_DIR := "res://assets/world3d/library/"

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


# --- Expansive 2x2-Chunk Cavern Layout (fills 1080x1920 phone portrait edge-to-edge!) --------------------------------

static func make_sample_layout(style: String, seed_val: int = 7) -> Dictionary:
	var floor_cells := {}
	var center := Vector2(13.0, 13.0)
	for y in range(4, 23):
		for x in range(4, 23):
			var d := Vector2(float(x) - center.x, float(y) - center.y)
			# Portrait-aligned isometric cavern (narrower across screen X = (x-y), longer down screen Y = (x+y))
			# so Cave3D's own Mountains v6 sculpted rock walls frame the ENTIRE 1080x1920 phone screen cleanly!
			var sx := (d.x - d.y) * 0.7071  # across screen
			var sy := (d.x + d.y) * 0.7071  # down screen
			var ang := atan2(sy, sx)
			var rx := 5.25 if style == "swamp_cave" else 5.65
			var ry := 8.35 if style == "swamp_cave" else 8.65
			var wob := 1.0 + 0.12 * sin(ang * 3.0 + float(seed_val)) + 0.08 * cos(ang * 2.0 - 0.5)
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
		"up": Vector2i(10, 17),
		"down": Vector2i(-999999, -999999),
		"chest_cells": {Vector2i(11, 10): true},
		"torches": [],
		"rails": [],
		"props": [],
	}


# --- Sample Room 1: Swamp Cave v2 (S5-13) ----------------------------------------------------------------------------

## Builds one AAA Swamp Cave room (v2) matching reference_art/dungeons/swamp_cave_reference.jpg & s5_10_sample_phone.png:
## - Towering sculpted Mountains v6 rock cliffs & scattered wall-foot boulders/scree (ZERO low-poly stalagmites!)
## - Compact, natural glossy pitch-black bog puddles tucked into muddy hollows (NOT a river!)
## - Warm orange iron brazier + approved 1024px wall torch contrasted against toxic emerald witch cauldron & damp moss-slate shadows.
func build_swamp_cave_room(grid: LightGrid, seed_val: int = 7) -> Dictionary:
	var lay := make_sample_layout("swamp_cave", seed_val)
	var root := Node3D.new()
	root.name = "SwampCaveSample"
	add_child(root)

	var lights: Array[Dictionary] = []
	var flames: Array[Dictionary] = []
	var tris := 0
	var draws := 0

	# 1. Finished Cave3D 2x2-chunk sculpted cavern floor + Mountains v6 rock walls!
	if _live:
		var cmat := Cave3D.material_for("swamp_cave")
		cmat.set_shader_parameter("origin", Vector2.ZERO)
		cmat.set_shader_parameter("rock_tint", Vector3(0.30, 0.34, 0.28))
		cmat.set_shader_parameter("floor_tint", Vector3(0.28, 0.27, 0.21))
		cmat.set_shader_parameter("gravel_tint", Vector3(0.26, 0.28, 0.24))
		cmat.set_shader_parameter("ambient_col", Vector3(0.044, 0.082, 0.115))
		cmat.set_shader_parameter("wetness", 0.86)
		cmat.set_shader_parameter("puddle_level", 0.34)
		cmat.set_shader_parameter("crystal_amount", 0.0)
		var mk_mat := Cave3D.mk_rock_material_for("swamp_cave")
		mk_mat.set_shader_parameter("rock_tint", Vector3(0.32, 0.36, 0.30))
		mk_mat.set_shader_parameter("ambient_col", Vector3(0.048, 0.088, 0.125))
		for cy in 2:
			for cx in 2:
				var ch := Vector2i(cx, cy)
				var snap := Cave3D.snapshot_chunk(lay, ch, 16)
				var cdata := Cave3D.build_chunk_data(snap)
				var built := Cave3D.build_chunk_node(cdata, cmat, "swamp_cave")
				if built.node != null:
					var cn: Node3D = built.node
					cn.position = Vector3(float(cx * 16), 0.0, float(cy * 16))
					root.add_child(cn)
					tris += int(built.tris)
					draws += int(built.draw_calls)

	# 2. Two SMALL, organic pitch-black glossy bog puddles cleanly above floor micro-relief (y=0.055).
	var pool_specs: Array = [
		[Vector3(12.25, 0.055, 14.35), Vector3(1.18, 1.0, 0.92), 0.42],
		[Vector3(15.05, 0.055, 12.15), Vector3(0.92, 1.0, 0.76), -0.65],
	]
	if _live:
		var pool_mm := _make_plane_multimesh(pool_specs)
		var pool_mi := MultiMeshInstance3D.new()
		pool_mi.name = "BogBlackPuddles"
		pool_mi.multimesh = pool_mm
		pool_mi.material_override = _bog_pool_material()
		pool_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(pool_mi)
		tris += pool_specs.size() * 2
		draws += 1

	# 3. High-detail sculpted Mountains v6 boulders & scree + approved owner models (ZERO toy low-poly stalagmites!).
	var mk_mat_bog := Cave3D.mk_rock_material_for("swamp_cave")
	var bog_moss_out := _owner_tinted_mat("models_out", Color(0.42, 0.48, 0.36), 0.45)
	var bog_iron_fine := _owner_tinted_mat("models_fine", Color(0.44, 0.48, 0.40), 0.35)
	var bog_wood_out := _owner_tinted_mat("models_out", Color(0.36, 0.38, 0.28), 0.55)
	var bog_cauldron_in := _owner_tinted_mat("models_in", Color(0.42, 0.50, 0.40), 0.35)
	var bog_bones_mat := _atlas_tinted_mat("cr_stubs", Color(0.74, 0.74, 0.62), 0.40, Vector3(0.05, 0.09, 0.11), Vector3.ZERO)
	var torch_mat := Cave3D.colab_material_for("mi_torch_wall", "swamp_cave")

	var cauldron_pos := Vector3(11.65, 0.02, 13.05)
	var brazier_pos := Vector3(14.05, 0.02, 12.65)
	var torch_pos := Vector3(11.95, 1.08, 9.45)

	var props_spec: Array = [
		# Cave3D ALREADY builds the interlocking sculpted Mountains v6 rock walls around our portrait cavern!
		# Here we add ONLY properly scaled wall-foot talus & hero storytelling props (ZERO giant rock walls swallowing props!).
		# Heroic blazing warm-orange iron brazier (matches swamp_cave_reference.jpg focal warm fire!)
		["st_brazier", false, brazier_pos, Vector3(0, 24, 0), Vector3.ONE * 0.96, bog_iron_fine],
		# Approved 1024px Cycles PBR wall torch mounted flush on the wet sculpted cliff rock
		["mi_torch_wall", false, torch_pos, Vector3(18, 0, 0), Vector3.ONE * 1.18, torch_mat],
		# Witch's Cauldron brewing toxic emerald slime beside the small black bog puddle
		["st_cauldron_m", true, cauldron_pos, Vector3(0, 38, 0), Vector3.ONE * 0.98, bog_cauldron_in],
		# Iron bog cage, half-buried broken cart, weathered treasure chest (matching swamp_cave_reference.jpg!)
		["st_cage", false, Vector3(14.85, 0.02, 10.65), Vector3(0, -30, 0), Vector3.ONE * 0.86, bog_moss_out],
		["st_cart", false, Vector3(10.35, -0.06, 12.35), Vector3(8, 56, -10), Vector3.ONE * 0.76, bog_iron_fine],
		["st_chest", false, Vector3(11.45, 0.02, 10.35), Vector3(0, 32, 0), Vector3.ONE * 0.95, bog_iron_fine],
		# Heavy damp timber support & gnarled driftwood root clusters wedged into the wet cavern rock clefts
		["st_mine_beam", false, Vector3(13.35, -0.06, 9.95), Vector3(8, -14, -6), Vector3(0.84, 0.84, 0.84), bog_wood_out],
		["st_log_stack", false, Vector3(10.25, 0.10, 10.95), Vector3(24, 34, -18), Vector3(0.80, 0.68, 0.84), bog_wood_out],
		["st_wood_pile", false, Vector3(14.25, 0.08, 10.15), Vector3(20, -44, 16), Vector3(0.78, 0.66, 0.78), bog_wood_out],
		# High-detail sculpted Mountains v6 boulders & scree framing the wet cavern floor & foreground margins
		["mk_boulder_a", false, Vector3(10.55, -0.08, 11.15), Vector3(0, 22, 0), Vector3(0.52, 0.48, 0.52), mk_mat_bog],
		["mk_boulder_b", false, Vector3(14.45, -0.08, 10.15), Vector3(0, -45, 0), Vector3(0.54, 0.50, 0.54), mk_mat_bog],
		["mk_boulder_c", false, Vector3(15.65, -0.06, 13.05), Vector3(0, 68, 0), Vector3(0.46, 0.42, 0.46), mk_mat_bog],
		["mk_boulder_a", false, Vector3(16.25, -0.08, 15.85), Vector3(0, -34, 0), Vector3(0.58, 0.52, 0.58), mk_mat_bog],
		["mk_boulder_b", false, Vector3(13.15, -0.08, 16.75), Vector3(0, 48, 0), Vector3(0.54, 0.48, 0.54), mk_mat_bog],
		["mk_rubble_a", false, Vector3(12.95, -0.04, 11.55), Vector3(0, 15, 0), Vector3(0.55, 0.48, 0.55), mk_mat_bog],
		["mk_rubble_a", false, Vector3(13.85, -0.04, 14.95), Vector3(0, 112, 0), Vector3(0.52, 0.45, 0.52), mk_mat_bog],
		["mk_rubble_a", false, Vector3(15.15, -0.04, 16.05), Vector3(0, -68, 0), Vector3(0.56, 0.48, 0.56), mk_mat_bog],
		["st_rock_pile_a", false, Vector3(11.35, -0.02, 15.05), Vector3(0, 32, 0), Vector3.ONE * 0.88, bog_moss_out],
		["st_rock_pile_b", false, Vector3(14.95, -0.02, 14.15), Vector3(0, -54, 0), Vector3.ONE * 0.84, bog_moss_out],
		["st_dirt_pile", false, Vector3(12.45, -0.04, 11.25), Vector3(0, 18, 0), Vector3.ONE * 0.74, bog_iron_fine],
		# Skulls & scattered bones tucked naturally beside the small black puddle rims (outside puddle water!)
		["de_skull", false, Vector3(11.35, -0.01, 14.55), Vector3(6, 42, -5), Vector3.ONE * 0.82, bog_moss_out],
		["cr_bones", false, Vector3(13.35, 0.01, 14.95), Vector3(0, -28, 0), Vector3.ONE * 1.05, bog_bones_mat],
		["cr_bones", false, Vector3(14.35, 0.01, 11.25), Vector3(0, 64, 0), Vector3.ONE * 0.96, bog_bones_mat],
	]
	if _live:
		var added := _place_props(root, props_spec)
		tris += int(added.tris)
		draws += int(added.draws)

		# Subtle glowing emerald brew inside cauldron mouth
		var brew := MeshInstance3D.new()
		brew.name = "CauldronBrew"
		var bp := PlaneMesh.new()
		bp.size = Vector2(0.82, 0.82)
		brew.mesh = bp
		brew.position = cauldron_pos + Vector3(0.0, 0.72, 0.0)
		brew.material_override = _cauldron_brew_material()
		brew.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(brew)
		tris += 2
		draws += 1

		# 1. REAL warm orange Fx3D fire + rising embers on the iron brazier & wall torch (matches s5_10/s5_11!)
		var warm_fl := Fx3D.make("fire", brazier_pos + Vector3(0.0, 0.86, 0.0), 0.72)
		root.add_child(warm_fl)
		flames.append({"node": warm_fl, "power": 1.15, "dice": 0.21})
		var warm_emb := Fx3D.make("embers", brazier_pos + Vector3(0.0, 0.95, 0.0), 1.0)
		root.add_child(warm_emb)
		var torch_fl := Fx3D.make("flame", torch_pos + Vector3(0.0, 0.42, 0.14), 0.22)
		root.add_child(torch_fl)
		flames.append({"node": torch_fl, "power": 1.05, "dice": 0.67})

		# 2. Toxic emerald witchfire gently flickering over the cauldron
		var green_flame_mat := _magic_flame_mat(Color(0.82, 1.0, 0.74), Color(0.20, 0.92, 0.34), Color(0.04, 0.38, 0.14))
		var cauld_fl := Fx3D.make("fire", cauldron_pos + Vector3(0.0, 0.78, 0.0), 0.48)
		if cauld_fl is MeshInstance3D:
			(cauld_fl as MeshInstance3D).material_override = green_flame_mat
		root.add_child(cauld_fl)
		flames.append({"node": cauld_fl, "power": 0.92, "dice": 0.43})
		draws += 4

		# 3. Delicate dripping green slime & drifting bog spores (1 draw call)
		var parts := _make_underground_particles(0.0, Color(0.26, 0.94, 0.38), Color(0.70, 0.96, 0.34), Vector3(11.0, 2.4, 11.0), 68, seed_val)
		parts.name = "BogSlimeAndSpores"
		parts.position = Vector3(13.0, 0.0, 13.0)
		root.add_child(parts)
		tris += 68 * 2
		draws += 1

	# 4. Rich AAA LightGrid composition: Blazing warm orange brazier + warm wall torch vs emerald witch cauldron & cool slate-blue cavern walls!
	var lspecs: Array = [
		[Vector2(brazier_pos.x, brazier_pos.z), Color(1.0, 0.48, 0.14) * 5.9, 9.4, 1.58, "fire"],
		[Vector2(cauldron_pos.x, cauldron_pos.z), Color(0.20, 0.98, 0.36) * 2.9, 6.8, 1.32, "fire"],
		[Vector2(torch_pos.x, torch_pos.z + 0.55), Color(1.0, 0.52, 0.18) * 3.4, 7.6, 1.35, "fire"],
		[Vector2(9.8, 8.6), Color(0.16, 0.42, 0.85) * 1.9, 7.5, 1.30, "pulse"],
		[Vector2(15.6, 15.8), Color(0.14, 0.38, 0.72) * 1.6, 6.8, 1.20, "pulse"],
	]
	for ls: Array in lspecs:
		var lid := -1
		if grid != null:
			lid = grid.add(ls[0], ls[1], float(ls[2]), float(ls[3]), 1.05)
		lights.append({
			"id": lid, "base_color": ls[1], "mode": ls[4], "speed": 1.25,
			"dice": _det_float(["bog_l", (ls[0] as Vector2).x, (ls[0] as Vector2).y]),
		})

	var entry := {
		"style": "swamp_cave", "node": root, "grid": grid, "lights": lights,
		"flames": flames, "floaters": [], "tris": tris, "draws": draws,
		"center": Vector3(13.1, 0.0, 12.6),
		"missing_models": missing_models_for("swamp_cave"),
	}
	_rooms.append(entry)
	return entry


# --- Sample Room 2: Corrupted Oasis v2 (S5-14) -----------------------------------------------------------------------

## Builds one AAA Corrupted Oasis room (v2) matching owner direction & reference_art/desert_dungeon/:
## - MASSIVE cavernous sandstone mountain walls (scaled Mountains v6 sandstone canyon cliffs!)
## - Golden wind-rippled desert sand ground turning into charred black burnt sand with glowing ember cracks
## - Burned charred palm trees & scorched desert plants (owner's de_palm_a/b, de_joshua, de_agave, de_cactus_*)
## - Live burning fires, rising embers, dark smoke, obsidian crystal bursts, and pulsing red & violet LightGrid light!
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

	var scorch_ctr := Vector2(13.0, 12.8)
	var sand_floor_mat := _oasis_sand_material(scorch_ctr, 4.6)

	# 1. Finished Cave3D 2x2-chunk cavern floor (swapped to golden/burnt desert sand!) + towering sandstone mountain walls!
	if _live:
		var cmat := Cave3D.material_for("corrupted_oasis")
		cmat.set_shader_parameter("origin", Vector2.ZERO)
		var mk_mat := Cave3D.mk_rock_material_for("corrupted_oasis")
		mk_mat.set_shader_parameter("rock_tint", Vector3(0.76, 0.52, 0.30))
		mk_mat.set_shader_parameter("ambient_col", Vector3(0.055, 0.072, 0.175))
		mk_mat.set_shader_parameter("ore_col", Vector3(0.95, 0.30, 0.20))
		mk_mat.set_shader_parameter("ore_amount", 0.18)
		for cy in 2:
			for cx in 2:
				var ch := Vector2i(cx, cy)
				var snap := Cave3D.snapshot_chunk(lay, ch, 16)
				var cdata := Cave3D.build_chunk_data(snap)
				var built := Cave3D.build_chunk_node(cdata, cmat, "corrupted_oasis")
				if built.node != null:
					var cn: Node3D = built.node
					cn.position = Vector3(float(cx * 16), 0.0, float(cy * 16))
					# Swap watertight cavern Core floor to our golden wind-rippled + charred burnt desert sand shader!
					var core_mi := cn.get_node_or_null("Core") as MeshInstance3D
					if core_mi != null:
						core_mi.material_override = sand_floor_mat
					root.add_child(cn)
					tris += int(built.tris)
					draws += int(built.draw_calls)

	# 2. Towering EXTRA-LARGE Sandstone Mountain Canyon Cliffs reinforcing the cavernous desert mountain walls!
	var mk_sand_mat := Cave3D.mk_rock_material_for("corrupted_oasis")
	var charred_palm_mat := _charred_flora_material("models_desert", 0.92, 2.35, 1.55)
	var charred_plant_mat := _charred_flora_material("models_desert2", 0.86, 1.45, 1.25)
	var sand_walls_atlas := _atlas_tinted_mat("cr_walls", Color(0.86, 0.64, 0.36), 0.88, Vector3(0.10, 0.05, 0.14), Vector3.ZERO, true)
	var sand_stubs_atlas := _atlas_tinted_mat("cr_stubs", Color(0.84, 0.62, 0.36), 0.86, Vector3(0.10, 0.05, 0.14), Vector3.ZERO)
	var sand_stub_mat := _sandstone_kit_material(false, 0.80)
	var oasis_sand_out := _owner_tinted_mat("models_out", Color(0.76, 0.56, 0.34), 0.72)

	var props_spec: Array = [
		# Towering cavernous sandstone mountain walls rising high behind the canyon & framing the lower rocky rim!
		["mk_outcrop_a", false, Vector3(8.6, -0.18, 6.4), Vector3(0, 24, 0), Vector3(0.64, 0.88, 0.58), mk_sand_mat],
		["mk_buttress_b", false, Vector3(11.0, -0.24, 6.2), Vector3(0, 38, 0), Vector3(0.30, 0.36, 0.28), mk_sand_mat],
		["mk_outcrop_a", false, Vector3(13.4, -0.18, 6.8), Vector3(0, 48, 0), Vector3(0.62, 0.84, 0.56), mk_sand_mat],
		["mk_buttress_b", false, Vector3(6.6, -0.24, 9.2), Vector3(0, 52, 0), Vector3(0.28, 0.34, 0.26), mk_sand_mat],
		["mk_outcrop_a", false, Vector3(6.8, -0.18, 12.2), Vector3(0, 58, 0), Vector3(0.58, 0.76, 0.54), mk_sand_mat],
		# Low sandstone boulders & desert rubble along the cavern margins & foreground rim
		["mk_boulder_a", false, Vector3(9.4, -0.10, 9.8), Vector3(0, 26, 0), Vector3(0.56, 0.52, 0.56), mk_sand_mat],
		["mk_boulder_b", false, Vector3(14.8, -0.10, 10.2), Vector3(0, -42, 0), Vector3(0.54, 0.48, 0.54), mk_sand_mat],
		["mk_boulder_c", false, Vector3(9.8, -0.08, 15.2), Vector3(0, 58, 0), Vector3(0.48, 0.42, 0.48), mk_sand_mat],
		["mk_boulder_a", false, Vector3(13.8, -0.10, 16.8), Vector3(0, -28, 0), Vector3(0.58, 0.50, 0.58), mk_sand_mat],
		["mk_boulder_b", false, Vector3(16.6, -0.10, 15.6), Vector3(0, 44, 0), Vector3(0.56, 0.52, 0.56), mk_sand_mat],
		["mk_rubble_a", false, Vector3(14.2, -0.05, 15.2), Vector3(0, -24, 0), Vector3(0.56, 0.46, 0.56), mk_sand_mat],
		["mk_rubble_a", false, Vector3(15.6, -0.05, 16.4), Vector3(0, 82, 0), Vector3(0.54, 0.46, 0.54), mk_sand_mat],
		# Half-buried ancient desert sandstone ruin arch & low balustrade tucked cleanly against the back cliff!
		["cr_wall_arch", false, Vector3(12.2, -0.08, 8.95), Vector3(0, 0, 0), Vector3(1.32, 1.18, 1.08), sand_walls_atlas],
		["sandstone_parapet_a", true, Vector3(10.6, -0.06, 15.2), Vector3(0, 18, 0), Vector3(0.95, 0.72, 0.95), sand_stub_mat],
		["sandstone_pier", true, Vector3(11.6, -0.06, 15.5), Vector3(0, 18, 0), Vector3(0.90, 0.78, 0.90), sand_stub_mat],
		["cr_rubble", false, Vector3(12.8, 0.0, 9.75), Vector3(0, 32, 0), Vector3.ONE * 1.25, sand_stubs_atlas],
		["cr_rubble", false, Vector3(10.4, 0.0, 14.3), Vector3(0, -58, 0), Vector3.ONE * 1.10, sand_stubs_atlas],
		# BURNED CHARRED PALM TREES framing the WIDE-OPEN central burning crater & obsidian rift cleanly!
		["de_palm_a", false, Vector3(10.05, -0.08, 10.65), Vector3(6, 28, -8), Vector3.ONE * 0.78, charred_palm_mat],
		["de_palm_b", false, Vector3(14.65, -0.08, 10.65), Vector3(-5, -134, 7), Vector3.ONE * 0.76, charred_palm_mat],
		["de_palm_a", false, Vector3(16.35, -0.10, 13.05), Vector3(8, -68, -6), Vector3.ONE * 0.68, charred_palm_mat],
		["de_palm_b", false, Vector3(9.65, -0.10, 13.85), Vector3(-4, 112, 9), Vector3.ONE * 0.68, charred_palm_mat],
		# BURNED JOSHUA TREE, SCORCHED AGAVES, CACTI & BLEACHED SKULLS embedded across golden & burnt sand!
		["de_joshua_b", false, Vector3(15.65, -0.06, 12.15), Vector3(0, -35, 0), Vector3.ONE * 0.76, charred_plant_mat],
		["de_agave", false, Vector3(11.65, -0.04, 14.75), Vector3(0, 24, 0), Vector3.ONE * 0.82, charred_plant_mat],
		["de_agave", false, Vector3(14.35, -0.04, 9.85), Vector3(0, 142, 0), Vector3.ONE * 0.76, charred_plant_mat],
		["de_agave", false, Vector3(9.65, -0.04, 12.35), Vector3(0, -76, 0), Vector3.ONE * 0.80, charred_plant_mat],
		["de_cactus_barrel", false, Vector3(13.65, -0.04, 14.85), Vector3(0, 48, 0), Vector3.ONE * 0.85, charred_plant_mat],
		["de_cactus_barrel", false, Vector3(10.25, -0.04, 10.15), Vector3(0, -18, 0), Vector3.ONE * 0.78, charred_plant_mat],
		["de_cactus_tall", false, Vector3(15.45, -0.06, 11.25), Vector3(0, 62, 0), Vector3.ONE * 0.72, charred_plant_mat],
		["de_skull", false, Vector3(12.05, 0.0, 14.15), Vector3(4, 38, -6), Vector3.ONE * 0.90, oasis_sand_out],
		["de_skull", false, Vector3(13.95, 0.0, 10.95), Vector3(-4, -124, 5), Vector3.ONE * 0.82, oasis_sand_out],
	]
	if _live:
		var added := _place_props(root, props_spec)
		tris += int(added.tris)
		draws += int(added.draws)

	# 3. Sharp Faceted Black Obsidian Crystal Clusters bursting through the burnt sand crater & sandstone cliffs!
	var crystal_specs: Array = [
		["mi_crystal_wall_a", Vector3(12.85, -0.08, 12.45), Vector3(18, 22, -16), Vector3(1.55, 1.95, 1.55), 0.08, 0.92],
		["mi_crystal_wall_b", Vector3(13.55, -0.08, 12.95), Vector3(-14, -46, -20), Vector3(1.40, 1.75, 1.40), 0.24, 0.85],
		["mi_crystal_wall_a", Vector3(11.35, -0.08, 9.55), Vector3(18, 36, 18), Vector3(1.65, 2.05, 1.65), 0.45, 0.16],
		["mi_crystal_wall_b", Vector3(15.25, -0.08, 9.45), Vector3(16, -42, -20), Vector3(1.65, 2.10, 1.65), 0.62, 0.14],
		["mi_crystal_wall_b", Vector3(10.15, -0.06, 13.45), Vector3(14, 82, 16), Vector3(1.25, 1.55, 1.25), 0.78, 0.24],
		["mi_crystal_wall_a", Vector3(15.45, -0.06, 14.25), Vector3(-16, -118, -18), Vector3(1.30, 1.60, 1.30), 0.91, 0.30],
	]
	if _live:
		var c_added := _place_crystals(root, crystal_specs)
		tris += int(c_added.tris)
		draws += int(c_added.draws)

		# 4. LIVE BURNING EFFECTS: roaring orange-crimson fires at the charred palms & scorched crater + rising embers + dark smoke!
		var fire_spots: Array = [
			[Vector3(12.85, 0.06, 12.55), 1.12, 1.38],  # central burning corrupted rift!
			[Vector3(10.35, 0.06, 10.85), 0.76, 1.18],  # burning palm base left!
			[Vector3(14.75, 0.06, 10.75), 0.76, 1.18],  # burning palm base right!
			[Vector3(14.95, 0.06, 13.75), 0.58, 1.08],  # smoldering foreground palm!
			[Vector3(12.60, 0.08, 9.35), 0.72, 1.15],   # burning portal archway!
		]
		for fs: Array in fire_spots:
			var fl := Fx3D.make("fire", fs[0], float(fs[1]))
			root.add_child(fl)
			flames.append({"node": fl, "power": float(fs[2]), "dice": _det_float(["oas_f", (fs[0] as Vector3).x, (fs[0] as Vector3).z])})
			draws += 1
		# Rising hot orange burning embers & curling hearth smoke from the scorched oasis!
		for esp: Vector3 in [Vector3(13.05, 0.45, 12.75), Vector3(11.05, 0.35, 11.55), Vector3(15.15, 0.35, 11.95)]:
			var emb := Fx3D.make("embers", esp, 1.15)
			root.add_child(emb)
			var smk := Fx3D.make("hearth_smoke", esp + Vector3(0.0, 0.35, 0.0), 1.25)
			root.add_child(smk)
			draws += 2

		# Falling ceiling sand motes + drifting red/violet corruption sparks (1 draw call)
		var parts := _make_underground_particles(1.0, Color(1.0, 0.32, 0.14), Color(0.68, 0.20, 1.0), Vector3(12.5, 2.8, 12.5), 76, seed_val + 17)
		parts.name = "OasisSandAndEmbers"
		parts.position = Vector3(13.0, 0.0, 12.8)
		root.add_child(parts)
		tris += 76 * 2
		draws += 1

	# 5. Blazing Warm Orange-Red Burning Firelight vs Cool Arcane Indigo-Violet Mountain Cliff & Crystal Light!
	var lspecs: Array = [
		[Vector2(13.05, 12.75), Color(1.0, 0.34, 0.12) * 5.2, 8.6, 1.60, "pulse", 1.75, 0.00],
		[Vector2(10.95, 11.45), Color(1.0, 0.50, 0.14) * 3.0, 6.2, 1.32, "fire", 1.0, 0.22],
		[Vector2(15.35, 9.55), Color(0.30, 0.24, 1.0) * 3.8, 8.2, 1.45, "pulse", 1.65, 0.48],
		[Vector2(9.25, 8.25), Color(0.24, 0.28, 1.0) * 3.2, 8.0, 1.40, "pulse", 1.55, 0.76],
		[Vector2(15.65, 15.85), Color(0.26, 0.22, 1.0) * 2.8, 7.2, 1.30, "pulse", 1.45, 0.34],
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
		"flames": flames, "floaters": floaters, "tris": tris, "draws": draws,
		"center": Vector3(13.0, 0.0, 12.6),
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
		# Populate mk_* rock kit INSTANCE_CUSTOM (foot_y, dice, tall, flags) so cave_rock_kit.gdshader shades boulders/cliffs cleanly!
		var dice := _det_float(["mk_d", pid, pos.x, pos.z])
		(groups[gkey].customs as Array).append(Color(pos.y, dice, maxf(sc.y * 1.4, 0.5), 0.0))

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
		var use_cd := pid.begins_with("mk_")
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


static func _charred_flora_material(array_name: String, char_amt: float, ember_h: float, ember_str: float) -> ShaderMaterial:
	var key := "char_%s_%.2f_%.2f" % [array_name, char_amt, ember_h]
	if _mat_cache.has(key):
		return _mat_cache[key]
	var m := ShaderMaterial.new()
	m.shader = SHADER_CHARRED_FLORA
	for k: String in ["albedo", "nrm"]:
		var p := LIB_DIR + "%s_%s.png" % [array_name, k]
		if ResourceLoader.exists(p):
			m.set_shader_parameter("lib_" + k, load(p))
	m.set_shader_parameter("char_amount", char_amt)
	m.set_shader_parameter("ember_height", ember_h)
	m.set_shader_parameter("ember_strength", ember_str)
	_mat_cache[key] = m
	return m


static func _oasis_sand_material(scorch_ctr: Vector2, scorch_rad: float) -> ShaderMaterial:
	var key := "oasis_sand_%.1f_%.1f" % [scorch_ctr.x, scorch_rad]
	if _mat_cache.has(key):
		return _mat_cache[key]
	var m := ShaderMaterial.new()
	m.shader = SHADER_OASIS_SAND
	for pair: Array in [
		["floor_albedo", PIECE_DIR + "mi_cave_floor_albedo.png"],
		["floor_nrm", PIECE_DIR + "mi_cave_floor_nrm.png"],
	]:
		if ResourceLoader.exists(pair[1]):
			m.set_shader_parameter(pair[0], load(pair[1]))
	m.set_shader_parameter("scorch_center", scorch_ctr)
	m.set_shader_parameter("scorch_radius", scorch_rad)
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
	m.set_shader_parameter("deep_color", Vector3(0.02, 0.18, 0.06))
	m.set_shader_parameter("slime_color", Vector3(0.14, 0.68, 0.22))
	m.set_shader_parameter("glow_color", Vector3(0.30, 0.94, 0.34))
	m.set_shader_parameter("slime_amount", 0.78)
	_mat_cache["cauldron_brew"] = m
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
