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
const SHADER_OASIS_WATER := preload("res://shaders/world3d/oasis_water.gdshader")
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
static var _effigy_hanging_cache: ArrayMesh
static var _effigy_planted_cache: ArrayMesh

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


# --- Sample Room 1: Swamp Cave v4 (S5-13) ----------------------------------------------------------------------------

## Builds one AAA Swamp Cave room (v4 — 100% cohesive Bioluminescent Blair Witch Swamp Grotto):
## - REAL approved overworld Swamp ground (Ground3D: WET moss + SWAMP_BANK wet mud + 3 small dipped bog pools)
## - Thick velvety green moss coating all Mountains v6 cave walls & natural boulders (bog_moss_rock.gdshader)
## - THE OWNER'S OWN approved SwampKit bioluminescent mushrooms (shroom_1/2/3_small), glowplants, ferns,
##   reeds, and shrubs nestled strictly along the mossy cave walls & pool margins (zero random dungeon clutter!)
## - 3 SMALL dark glossy bog pools with tiny lily pads giving off curling translucent green swamp gas (bog_gas.gdshader)
## - Gnarled mossy dead swamp roots/branches arching out of the cave walls (SwampKit.dead_tree)
## - ONE cohesive, grounded Blair Witch Project ritual clearing: hanging twig stick-effigies swaying from
##   the overhanging mossy branches, planted-stake stick-effigies, stacked mossy stone cairns, small melted
##   ritual candles on stones, one simmering witch's cauldron + twig broom, weathered bog skull/bones, cobwebs.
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

	# Three SMALL natural bog water hollows (radius 0.56..0.70m — organic pockets, NOT a river!).
	var pool_centers: Array = [
		[Vector2(11.15, 14.35), 0.70, 0.56, 0.36],
		[Vector2(14.85, 12.25), 0.62, 0.50, -0.48],
		[Vector2(12.35, 10.55), 0.56, 0.46, 0.82],
	]

	var ground: Ground3D = null
	var cauldron_pos := Vector3(12.35, 0.28, 12.75)
	var cairn_a := Vector3(13.55, 0.28, 12.45)
	var cairn_b := Vector3(11.35, 0.28, 11.95)

	if _live:
		# 1. REAL approved overworld Swamp Ground3D lifted cleanly above Cave3D's Y=0 floor (ZERO floor poke-through!).
		ground = Ground3D.new()
		ground.name = "SwampGround"
		ground.low = 0.22
		ground.land_at = func(p: Vector2) -> float:
			var roll := 0.055 * sin(p.x * 0.55 + p.y * 0.42) + 0.038 * cos(p.x * 0.92 - p.y * 0.78)
			var dip := 0.0
			for pc: Array in pool_centers:
				var c2: Vector2 = pc[0]
				var rad: float = float(pc[1]) + 0.48
				var d := p.distance_to(c2)
				if d < rad:
					dip = minf(dip, -0.18 * pow(1.0 - d / rad, 1.5))
			return 0.14 + roll + dip
		var kind_at := func(_cell: Vector2i) -> int:
			# Uniform lush wet mossy swamp floor everywhere (ZERO abrupt cell-grid seam cuts!).
			return GroundBlend.WET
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

		# Capture `ground` AFTER construction so GDScript lambda calls real Ground3D.height_at()!
		var h_fn := func(x: float, z: float) -> float:
			return ground.height_at(Vector2(x, z))

		# 2. Finished Cave3D 2x2-chunk outer void seal + Mountains v6 rock walls coated in THICK VELVETY MOSS!
		var cmat := Cave3D.material_for("swamp_cave")
		cmat.set_shader_parameter("origin", Vector2.ZERO)
		cmat.set_shader_parameter("rock_tint", Vector3(0.20, 0.27, 0.20))
		cmat.set_shader_parameter("floor_tint", Vector3(0.15, 0.19, 0.14))
		cmat.set_shader_parameter("ambient_col", Vector3(0.028, 0.082, 0.095))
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
					for child in cn.get_children():
						if child is MultiMeshInstance3D and String(child.name).begins_with("mk_"):
							(child as MultiMeshInstance3D).material_override = moss_rock_mat
					root.add_child(cn)
					tris += int(built.tris)
					draws += int(built.draw_calls)

		# 3. Three SMALL dark glossy swamp water pools + rising curling green swamp gas wisps!
		var pool_specs: Array = []
		var gas_origins: Array[Vector3] = []
		for pc: Array in pool_centers:
			var c2: Vector2 = pc[0]
			var py: float = float(h_fn.call(c2.x, c2.y)) + 0.075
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

		var gas_mi := _make_bog_gas(gas_origins, 15, seed_val)
		gas_mi.name = "BogGreenGas"
		root.add_child(gas_mi)
		tris += gas_origins.size() * 15 * 2
		draws += 1

		# 4. APPROVED OWNER SwampKit BIOLUMINESCENT MUSHROOMS, GLOWPLANTS, FERNS, REEDS & GNARLED ROOTS!
		# Placed organically along the mossy cave wall crevices & pool banks (100% cohesive swamp biome!).
		var sk_teal_1 := SwampKit.glowing("shroom_1", SwampKit.TEAL * 0.92, Vector3(0.08, 0.55, 0.62))
		var sk_green_3 := SwampKit.glowing("shroom_3", SwampKit.GREEN * 0.90, Vector3.ZERO)
		var sk_teal_2 := SwampKit.glowing("shroom_2", SwampKit.TEAL * 0.95, Vector3(0.10, 0.62, 0.66))
		var sk_blue_1 := SwampKit.glowing("shroom_1", SwampKit.BLUE * 0.88, Vector3(0.10, 0.36, 0.92))
		var sk_glow_teal := SwampKit.glowing("glowplant", SwampKit.TEAL * 0.90, Vector3.ZERO, 0.0, 0.58, 0.7)
		var sk_glow_green := SwampKit.glowing("glowplant", SwampKit.GREEN * 0.88, Vector3.ZERO, 0.0, 0.55, 0.7)
		var sk_fern := SwampKit.glowing("fern", SwampKit.GREEN * 0.35, Vector3.ZERO, 0.0, 0.14, 0.5)
		var sk_reeds := SwampKit.glowing("reeds", Vector3.ZERO, Vector3.ZERO, 0.0, 0.0, 0.5)
		var sk_lily := SwampKit.glowing("lily", Vector3.ZERO, Vector3.ZERO, 0.0, 0.0, 0.0)
		var sk_dead_mat := RockLayer.stuff()

		var swamp_flora: Array = [
			# Back-left mossy cliff wall bioluminescent mushroom & fern cluster
			[SwampKit.model("shroom_3_small"), sk_green_3, Vector3(9.65, float(h_fn.call(9.65, 9.85)) - 0.02, 9.85), Vector3(0, 22, 0), Vector3.ONE * 1.12],
			[SwampKit.model("shroom_1_small"), sk_teal_1, Vector3(9.95, float(h_fn.call(9.95, 9.50)) - 0.02, 9.50), Vector3(0, -48, 0), Vector3.ONE * 0.78],
			[SwampKit.model("shroom_2_small"), sk_teal_2, Vector3(9.35, float(h_fn.call(9.35, 11.45)) - 0.02, 11.45), Vector3(0, 64, 0), Vector3.ONE * 0.92],
			[SwampKit.model("shroom_3_small"), sk_green_3, Vector3(9.55, float(h_fn.call(9.55, 11.80)) - 0.02, 11.80), Vector3(0, -18, 0), Vector3.ONE * 0.62],
			# Back-top mossy cliff wall bioluminescent mushroom cluster
			[SwampKit.model("shroom_1_small"), sk_blue_1, Vector3(11.45, float(h_fn.call(11.45, 8.75)) - 0.02, 8.75), Vector3(0, 35, 0), Vector3.ONE * 1.05],
			[SwampKit.model("shroom_2_small"), sk_teal_2, Vector3(11.85, float(h_fn.call(11.85, 8.65)) - 0.02, 8.65), Vector3(0, -62, 0), Vector3.ONE * 0.72],
			[SwampKit.model("shroom_3_small"), sk_green_3, Vector3(13.85, float(h_fn.call(13.85, 9.15)) - 0.02, 9.15), Vector3(0, 14, 0), Vector3.ONE * 1.02],
			[SwampKit.model("shroom_1_small"), sk_teal_1, Vector3(14.25, float(h_fn.call(14.25, 9.45)) - 0.02, 9.45), Vector3(0, 88, 0), Vector3.ONE * 0.68],
			# Right mossy cliff wall bioluminescent mushroom cluster
			[SwampKit.model("shroom_2_small"), sk_teal_2, Vector3(15.85, float(h_fn.call(15.85, 11.15)) - 0.02, 11.15), Vector3(0, -28, 0), Vector3.ONE * 1.08],
			[SwampKit.model("shroom_3_small"), sk_green_3, Vector3(15.55, float(h_fn.call(15.55, 11.55)) - 0.02, 11.55), Vector3(0, 52, 0), Vector3.ONE * 0.72],
			[SwampKit.model("shroom_1_small"), sk_blue_1, Vector3(15.95, float(h_fn.call(15.95, 13.75)) - 0.02, 13.75), Vector3(0, -75, 0), Vector3.ONE * 0.94],
			[SwampKit.model("shroom_2_small"), sk_teal_2, Vector3(15.45, float(h_fn.call(15.45, 15.25)) - 0.02, 15.25), Vector3(0, 26, 0), Vector3.ONE * 0.76],
			# Lower-left wall edge cluster (kept strictly hugging the mossy wall perimeter!)
			[SwampKit.model("shroom_3_small"), sk_green_3, Vector3(9.65, float(h_fn.call(9.65, 14.95)) - 0.02, 14.95), Vector3(0, 44, 0), Vector3.ONE * 0.82],
			# Bioluminescent glowplants & lush wet ferns tucked STRICTLY into mossy rock-wall crevices!
			[SwampKit.model("glowplant"), sk_glow_teal, Vector3(10.25, float(h_fn.call(10.25, 9.35)), 9.35), Vector3(0, 18, 0), Vector3.ONE * 0.82],
			[SwampKit.model("glowplant"), sk_glow_green, Vector3(12.75, float(h_fn.call(12.75, 8.75)), 8.75), Vector3(0, -42, 0), Vector3.ONE * 0.86],
			[SwampKit.model("glowplant"), sk_glow_teal, Vector3(15.25, float(h_fn.call(15.25, 10.25)), 10.25), Vector3(0, 68, 0), Vector3.ONE * 0.80],
			[SwampKit.model("glowplant"), sk_glow_green, Vector3(9.45, float(h_fn.call(9.45, 13.15)), 13.15), Vector3(0, -24, 0), Vector3.ONE * 0.78],
			[SwampKit.model("glowplant"), sk_glow_teal, Vector3(15.75, float(h_fn.call(15.75, 12.65)), 12.65), Vector3(0, 95, 0), Vector3.ONE * 0.76],
			[SwampKit.model("fern"), sk_fern, Vector3(9.85, float(h_fn.call(9.85, 10.65)), 10.65), Vector3(0, 32, 0), Vector3.ONE * 0.92],
			[SwampKit.model("fern"), sk_fern, Vector3(10.85, float(h_fn.call(10.85, 9.15)), 9.15), Vector3(0, -56, 0), Vector3.ONE * 0.95],
			[SwampKit.model("fern"), sk_fern, Vector3(14.75, float(h_fn.call(14.75, 9.75)), 9.75), Vector3(0, 118, 0), Vector3.ONE * 0.92],
			[SwampKit.model("fern"), sk_fern, Vector3(15.55, float(h_fn.call(15.55, 14.55)), 14.55), Vector3(0, -14, 0), Vector3.ONE * 0.88],
			[SwampKit.model("fern"), sk_fern, Vector3(10.05, float(h_fn.call(10.05, 15.65)), 15.65), Vector3(0, 74, 0), Vector3.ONE * 0.86],
			# Natural swamp reeds framing the 3 small gas pools + tiny lily pads on the water edges!
			[SwampKit.growth("reeds", 0), sk_reeds, Vector3(10.45, float(h_fn.call(10.45, 14.15)), 14.15), Vector3(0, 15, 0), Vector3.ONE * 0.92],
			[SwampKit.growth("reeds", 1), sk_reeds, Vector3(11.75, float(h_fn.call(11.75, 14.85)), 14.85), Vector3(0, -64, 0), Vector3.ONE * 0.86],
			[SwampKit.growth("reeds", 2), sk_reeds, Vector3(15.35, float(h_fn.call(15.35, 11.95)), 11.95), Vector3(0, 42, 0), Vector3.ONE * 0.88],
			[SwampKit.growth("reeds", 0), sk_reeds, Vector3(12.95, float(h_fn.call(12.95, 10.25)), 10.25), Vector3(0, -28, 0), Vector3.ONE * 0.84],
			[SwampKit.growth("lily", 0), sk_lily, Vector3(11.15, float(h_fn.call(11.15, 14.35)) + 0.085, 14.35), Vector3(0, 24, 0), Vector3.ONE * 0.72],
			[SwampKit.growth("lily", 1), sk_lily, Vector3(14.85, float(h_fn.call(14.85, 12.25)) + 0.085, 12.25), Vector3(0, -52, 0), Vector3.ONE * 0.65],
			# Gnarled mossy dead swamp roots & overhanging crooked branches emerging from the cave cliff walls!
			[SwampKit.dead_tree(0), sk_dead_mat, Vector3(10.55, float(h_fn.call(10.55, 9.75)) - 0.25, 9.75), Vector3(10, 42, -16), Vector3.ONE * 0.44],
			[SwampKit.dead_tree(2), sk_dead_mat, Vector3(14.85, float(h_fn.call(14.85, 10.25)) - 0.25, 10.25), Vector3(-12, -118, 18), Vector3.ONE * 0.42],
		]
		var sf_added := _place_mesh_specs(root, swamp_flora)
		tris += int(sf_added.tris)
		draws += int(sf_added.draws)

		# 5. ONE Cohesive, Grounded Blair Witch Project Ritual Site (ZERO random dungeon props!).
		var bog_moss_out := _owner_tinted_mat("models_out", Color(0.32, 0.40, 0.28), 0.48)
		var bog_wood_out := _owner_tinted_mat("models_out", Color(0.28, 0.28, 0.20), 0.56)
		var bog_cauldron_in := _owner_tinted_mat("models_in", Color(0.34, 0.44, 0.34), 0.36)
		var bog_cr_stubs := _atlas_tinted_mat("cr_stubs", Color(0.64, 0.68, 0.58), 0.38, Vector3(0.03, 0.08, 0.10), Vector3.ZERO)
		var bog_cr_furnish := _atlas_tinted_mat("cr_furnish", Color(0.62, 0.66, 0.58), 0.36, Vector3(0.03, 0.08, 0.10), Vector3.ZERO)
		var bog_candles_mat := _atlas_tinted_mat("cr_furnish", Color(0.95, 0.84, 0.64), 0.18, Vector3(0.06, 0.07, 0.05), Vector3(0.36, 0.18, 0.04))

		cauldron_pos = Vector3(12.35, float(h_fn.call(12.35, 12.75)), 12.75)
		cairn_a = Vector3(13.55, float(h_fn.call(13.55, 12.45)), 12.45)
		cairn_b = Vector3(11.35, float(h_fn.call(11.35, 11.95)), 11.95)
		var cand_c := Vector3(12.85, float(h_fn.call(12.85, 13.75)), 13.75)

		var witch_props: Array = [
			# Simmering Witch's Cauldron + Twig Broom leaning against a mossy boulder right beside it!
			["st_cauldron_m", true, cauldron_pos, Vector3(0, 34, 0), Vector3.ONE * 1.00, bog_cauldron_in],
			["mk_boulder_a", false, Vector3(11.15, float(h_fn.call(11.15, 12.45)) - 0.10, 12.45), Vector3(0, 26, 0), Vector3(0.46, 0.42, 0.46), moss_rock_mat],
			["st_broom", false, Vector3(11.55, float(h_fn.call(11.55, 12.55)), 12.55), Vector3(14, 52, -16), Vector3.ONE * 1.12, bog_wood_out],
			# Iconic Blair Witch stacked mossy stone cairns framing the witch's clearing!
			["st_rock_pile_a", false, cairn_a, Vector3(0, 24, 0), Vector3(0.76, 0.92, 0.76), bog_moss_out],
			["st_rock_pile_b", false, cairn_b, Vector3(0, -48, 0), Vector3(0.72, 0.88, 0.72), bog_moss_out],
			["st_rock_pile_a", false, Vector3(13.75, float(h_fn.call(13.75, 14.35)), 14.35), Vector3(0, 72, 0), Vector3(0.68, 0.80, 0.68), bog_moss_out],
			# Small melted ritual wax candle clusters resting naturally beside the stone cairns & cauldron!
			["cr_candle_cluster", false, cairn_a + Vector3(-0.22, 0.04, 0.34), Vector3(0, 18, 0), Vector3.ONE * 1.38, bog_candles_mat],
			["cr_candle_cluster", false, cairn_b + Vector3(0.28, 0.04, 0.24), Vector3(0, -42, 0), Vector3.ONE * 1.32, bog_candles_mat],
			["cr_candle_cluster", false, cand_c, Vector3(0, 56, 0), Vector3.ONE * 1.30, bog_candles_mat],
			# Natural mossy floor boulders framing the cavern floor pockets
			["mk_boulder_b", false, Vector3(15.55, float(h_fn.call(15.55, 13.15)) - 0.10, 13.15), Vector3(0, -44, 0), Vector3(0.46, 0.40, 0.46), moss_rock_mat],
			["mk_boulder_c", false, Vector3(13.55, float(h_fn.call(13.55, 16.05)) - 0.10, 16.05), Vector3(0, 58, 0), Vector3(0.48, 0.42, 0.48), moss_rock_mat],
			# Subtle damp cobwebs strictly in shadowed mossy wall pockets + 1 weathered skull & bones in the mud!
			["cr_cobweb", false, Vector3(10.45, float(h_fn.call(10.45, 10.15)) + 0.88, 10.15), Vector3(0, 32, 0), Vector3.ONE * 1.35, bog_cr_furnish],
			["cr_cobweb", false, Vector3(14.75, float(h_fn.call(14.75, 10.65)) + 0.85, 10.65), Vector3(0, -38, 0), Vector3.ONE * 1.32, bog_cr_furnish],
			["de_skull", false, Vector3(13.25, float(h_fn.call(13.25, 14.05)) - 0.02, 14.05), Vector3(6, 48, -5), Vector3.ONE * 0.72, bog_moss_out],
			["cr_bones", false, Vector3(12.25, float(h_fn.call(12.25, 14.65)) - 0.01, 14.65), Vector3(0, -24, 0), Vector3.ONE * 0.96, bog_cr_stubs],
		]
		var wp_added := _place_props(root, witch_props)
		tris += int(wp_added.tris)
		draws += int(wp_added.draws)

		# 6. Blair Witch Stick-Figure Twig Effigies: 3 hanging on twine from the gnarled overhanging swamp branches
		#    + 3 planted firmly into the bog mud on real vertical wooden stakes around the ritual clearing!
		var effigy_specs: Array = [
			# Hanging from gnarled overhanging dead swamp branches (with vertical twine cord up to branch!)
			[Vector3(11.35, float(h_fn.call(11.35, 10.45)) + 1.42, 10.45), 0.42, 0.86, true],
			[Vector3(14.05, float(h_fn.call(14.05, 10.85)) + 1.38, 10.85), -0.52, 0.82, true],
			[Vector3(12.55, float(h_fn.call(12.55, 11.15)) + 1.48, 11.15), 0.15, 0.78, true],
			# Grounded on sharpened wooden stakes planted firmly into the wet swamp mud (clean sightlines!)
			[Vector3(10.65, float(h_fn.call(10.65, 13.05)) + 0.56, 13.05), 0.58, 0.88, false],
			[Vector3(14.35, float(h_fn.call(14.35, 13.55)) + 0.56, 13.55), -0.62, 0.86, false],
			[Vector3(13.85, float(h_fn.call(13.85, 15.15)) + 0.54, 15.15), 0.28, 0.84, false],
		]
		var eff_res := _place_blair_witch_effigies(root, effigy_specs)
		tris += int(eff_res.tris)
		draws += int(eff_res.draws)
		swayers.append_array(eff_res.swayers)

		# 7. Subtle emerald witchfire rising from cauldron (uses st_cauldron_m's native brew) + warm flickering candle flames!
		var green_flame_mat := _magic_flame_mat(Color(0.84, 1.0, 0.78), Color(0.18, 0.96, 0.42), Color(0.04, 0.42, 0.18))
		var cauld_fl := Fx3D.make("fire", cauldron_pos + Vector3(0.0, 0.78, 0.0), 0.34)
		if cauld_fl is MeshInstance3D:
			(cauld_fl as MeshInstance3D).material_override = green_flame_mat
		root.add_child(cauld_fl)
		flames.append({"node": cauld_fl, "power": 0.68, "dice": 0.43})

		for cfl: Array in [
			[cairn_a + Vector3(-0.22, 0.36, 0.34), 0.18, 1.12, 0.17],
			[cairn_b + Vector3(0.28, 0.35, 0.24), 0.17, 1.06, 0.51],
			[cand_c + Vector3(0.0, 0.34, 0.0), 0.16, 1.02, 0.79],
		]:
			var fl := Fx3D.make("flame", cfl[0], float(cfl[1]))
			root.add_child(fl)
			flames.append({"node": fl, "power": float(cfl[2]), "dice": float(cfl[3])})
		draws += 4

		# Drifting luminous cyan-emerald bioluminescent bog spores (1 draw call).
		var parts := _make_underground_particles(0.0, Color(0.14, 0.96, 0.78), Color(0.32, 1.0, 0.42), Vector3(11.0, 2.5, 11.0), 68, seed_val)
		parts.name = "BogBiolumSpores"
		parts.position = Vector3(13.0, 0.0, 13.0)
		root.add_child(parts)
		tris += 68 * 2
		draws += 1

	# 8. Atmospheric LightGrid composition: Warm flickering ritual candlelight at stone cairns
	#    vs toxic emerald cauldron brew & cool teal/blue bioluminescent mushroom walls!
	var lspecs: Array = [
		[Vector2(cairn_a.x, cairn_a.z), Color(1.0, 0.48, 0.12) * 4.4, 6.8, 1.40, "fire"],
		[Vector2(cauldron_pos.x, cauldron_pos.z), Color(0.14, 0.96, 0.42) * 2.8, 5.8, 1.25, "fire"],
		[Vector2(cairn_b.x, cairn_b.z), Color(1.0, 0.50, 0.14) * 3.0, 5.4, 1.18, "fire"],
		[Vector2(10.0, 9.8), Color(0.06, 0.68, 0.96) * 2.8, 7.6, 1.32, "pulse"],
		[Vector2(15.6, 11.8), Color(0.06, 0.64, 0.92) * 2.7, 7.6, 1.30, "pulse"],
	]
	for ls: Array in lspecs:
		var lid := -1
		if grid != null:
			lid = grid.add(ls[0], ls[1], float(ls[2]), float(ls[3]), 1.02)
		lights.append({
			"id": lid, "base_color": ls[1], "mode": ls[4], "speed": 1.28,
			"dice": _det_float(["bog_l", (ls[0] as Vector2).x, (ls[0] as Vector2).y]),
		})

	var entry := {
		"style": "swamp_cave", "node": root, "grid": grid, "lights": lights,
		"flames": flames, "swayers": swayers, "tris": tris, "draws": draws,
		"center": Vector3(13.0, 0.35, 12.7),
		"missing_models": missing_models_for("swamp_cave"),
	}
	_rooms.append(entry)
	return entry


# --- Sample Room 2: Corrupted Oasis v4 (S5-14) -----------------------------------------------------------------------

## Builds one AAA Sun-Drenched Underground Corrupted Oasis Cavern (v4):
## - REAL approved Desert Sand Dunes (Ground3D DESERT_SAND) sloping smoothly into a sunken central
##   underground oasis spring pool (ZERO trees, ZERO cacti, ZERO active burning fires!).
## - Crystal-clear turquoise-emerald sunlit underground oasis water (oasis_water.gdshader) with animated
##   underwater sun caustics & crisp overhead desert sun glints — darkening smoothly into inky corrupted
##   obsidian-violet water where the black obsidian crystals erupt!
## - Bright golden desert sunlight pouring straight down through an overhead cavern sky opening (real
##   DirectionalLight3D shadows + subtle golden volumetric sunbeams + drifting sunlit dust motes!).
## - Towering sunlit terracotta-sandstone Mountains v6 cavern walls (rock_kit.gdshader sandy=1.0).
## - Cold, dead blackened scorched sand & grey ash staining the dry dunes around the crystal rift (NO flames!).
## - Dramatic jagged jet-black volcanic obsidian crystal formations swallowing the sandstone cliffs & corrupted
##   oasis edge with pulsing deep crimson & arcane violet corruption light!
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

	var pool_ctr := Vector2(12.35, 13.05)
	var pool_water_y := 0.80

	var ground: Ground3D = null

	if _live:
		# 1. REAL approved Desert Sand Dunes (Ground3D DESERT_SAND) sculpted around a TRUE 0.65m DEEP oasis spring!
		ground = Ground3D.new()
		ground.name = "DesertDuneGround"
		ground.low = 0.0
		ground.land_at = func(p: Vector2) -> float:
			var u := p.x * 0.84 - p.y * 0.54
			var warp := 1.40 * sin(p.x * 0.24 + p.y * 0.19 + 0.7) + 0.70 * cos(p.y * 0.36 - p.x * 0.14)
			var phi := (u + warp) * (TAU / 6.8)
			var skewed := phi - 0.44 * sin(phi)
			var ridge := pow(0.5 + 0.5 * sin(skewed), 1.35) * 0.48
			var bowl := clampf((p.distance_to(Vector2(13.0, 12.8)) - 4.2) * 0.16, 0.0, 0.82)

			# Deep sculpted organic underground oasis water basin (0.65m deep in the center!) right beneath the desert sun!
			var dp := p - pool_ctr
			var ang := atan2(dp.y, dp.x)
			var wob := 1.0 + 0.14 * sin(ang * 2.0 + 0.6) + 0.09 * cos(ang * 3.0 - 0.4)
			var e_dist := Vector2((dp.x * 0.88 + dp.y * 0.47) / (2.95 * wob), (-dp.x * 0.47 + dp.y * 0.88) / (2.25 * wob)).length()
			var basin := 0.0
			if e_dist < 1.25:
				var f := clampf(1.0 - e_dist / 1.25, 0.0, 1.0)
				basin = -1.06 * f * f * (3.0 - 2.0 * f)
			var dune_h := (ridge + bowl) * clampf((e_dist - 0.55) / 0.65, 0.08, 1.0)
			return maxf(1.18 + dune_h + basin, 0.06)
		var kind_at := func(_cell: Vector2i) -> int:
			return GroundBlend.DESERT_SAND
		var solid_at := func(cell: Vector2i) -> float:
			return 0.0 if fc.has(cell) else 0.78
		root.add_child(ground)
		ground.setup_made(Rect2i(0, 0, 2, 2), kind_at, solid_at)
		ground.work(Vector2(13.0, 13.0), 0)
		if ground.grass != null:
			ground.grass.visible = false
		draws += 4

		# Capture `ground` AFTER construction so GDScript lambda calls real Ground3D.height_at()!
		var h_fn := func(x: float, z: float) -> float:
			return ground.height_at(Vector2(x, z))

		# 2. Jewel-Like Crystal-Clear Sunlit Underground Oasis Water Basin (4.85m half-span -> ZERO straight square edges!).
		var water_mi := _make_oasis_water_mesh(pool_ctr, 4.85, pool_water_y, h_fn)
		water_mi.name = "UndergroundOasisPool"
		water_mi.material_override = _oasis_water_material()
		water_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(water_mi)
		tris += 36 * 36 * 2
		draws += 1

		# 3. Towering Sunlit Terracotta-Sandstone Cavern Mountain Walls & Shoreline Boulders (NO trees, NO cacti!).
		var sand_rock_mat := _oasis_sandstone_rock_material()
		var desert_out_mat := PieceLayer.skin("models_out")
		var sand_ruin_mat := _sunlit_sandstone_kit_mat()

		var cliff_and_props: Array = [
			# Towering Back Sandstone Cavern Mountain Walls (catching bright overhead desert sunlight!)
			["mk_buttress_b", false, Vector3(9.0, float(h_fn.call(9.0, 6.2)) - 0.55, 6.2), Vector3(0, 22, 0), Vector3(0.45, 0.48, 0.42), sand_rock_mat],
			["mk_outcrop_a", false, Vector3(11.8, float(h_fn.call(11.8, 5.8)) - 0.45, 5.8), Vector3(0, 38, 0), Vector3(0.90, 1.12, 0.80), sand_rock_mat],
			["mk_buttress_b", false, Vector3(14.8, float(h_fn.call(14.8, 6.2)) - 0.55, 6.2), Vector3(0, 46, 0), Vector3(0.45, 0.46, 0.40), sand_rock_mat],
			["mk_outcrop_a", false, Vector3(17.4, float(h_fn.call(17.4, 7.6)) - 0.45, 7.6), Vector3(0, 64, 0), Vector3(0.86, 1.02, 0.76), sand_rock_mat],
			# Left Cavern Mountain Wall
			["mk_outcrop_a", false, Vector3(6.4, float(h_fn.call(6.4, 8.8)) - 0.45, 8.8), Vector3(0, 48, 0), Vector3(0.88, 1.04, 0.78), sand_rock_mat],
			["mk_buttress_b", false, Vector3(6.0, float(h_fn.call(6.0, 11.8)) - 0.55, 11.8), Vector3(0, 56, 0), Vector3(0.42, 0.42, 0.38), sand_rock_mat],
			["mk_outcrop_a", false, Vector3(6.8, float(h_fn.call(6.8, 15.0)) - 0.45, 15.0), Vector3(0, 72, 0), Vector3(0.80, 0.90, 0.72), sand_rock_mat],
			# Right Cavern Mountain Wall
			["mk_buttress_b", false, Vector3(18.6, float(h_fn.call(18.6, 10.6)) - 0.55, 10.6), Vector3(0, -48, 0), Vector3(0.42, 0.40, 0.38), sand_rock_mat],
			["mk_outcrop_a", false, Vector3(18.4, float(h_fn.call(18.4, 13.8)) - 0.45, 13.8), Vector3(0, -32, 0), Vector3(0.82, 0.88, 0.72), sand_rock_mat],
			# Low Foreground Cavern-Mouth Sandstone Boulders & Talus (frames bottom & oasis water edge!)
			["mk_boulder_a", false, Vector3(9.2, float(h_fn.call(9.2, 16.4)) - 0.14, 16.4), Vector3(0, 32, 0), Vector3(0.76, 0.68, 0.76), sand_rock_mat],
			["mk_boulder_b", false, Vector3(12.2, float(h_fn.call(12.2, 17.6)) - 0.14, 17.6), Vector3(0, -42, 0), Vector3(0.78, 0.68, 0.78), sand_rock_mat],
			["mk_boulder_c", false, Vector3(15.4, float(h_fn.call(15.4, 17.2)) - 0.14, 17.2), Vector3(0, 58, 0), Vector3(0.76, 0.64, 0.76), sand_rock_mat],
			["mk_boulder_a", false, Vector3(17.6, float(h_fn.call(17.6, 16.0)) - 0.14, 16.0), Vector3(0, -18, 0), Vector3(0.70, 0.60, 0.70), sand_rock_mat],
			# Natural sunlit sandstone boulders stepping down into the oasis pool shoreline!
			["mk_boulder_b", false, Vector3(9.85, float(h_fn.call(9.85, 11.45)) - 0.12, 11.45), Vector3(0, 26, 0), Vector3(0.58, 0.48, 0.58), sand_rock_mat],
			["mk_boulder_c", false, Vector3(10.35, float(h_fn.call(10.35, 14.75)) - 0.10, 14.75), Vector3(0, -52, 0), Vector3(0.52, 0.42, 0.52), sand_rock_mat],
			["mk_boulder_a", false, Vector3(15.35, float(h_fn.call(15.35, 14.55)) - 0.10, 14.55), Vector3(0, 42, 0), Vector3(0.56, 0.46, 0.56), sand_rock_mat],
			["mk_rubble_a", false, Vector3(11.15, float(h_fn.call(11.15, 10.25)) - 0.06, 10.25), Vector3(0, 18, 0), Vector3(0.60, 0.48, 0.60), sand_rock_mat],
			["mk_rubble_a", false, Vector3(14.25, float(h_fn.call(14.25, 15.65)) - 0.06, 15.65), Vector3(0, -34, 0), Vector3(0.58, 0.46, 0.58), sand_rock_mat],
			# Subtle ancient half-buried sandstone oasis rim ruins + 1 bleached desert skull in dry sand!
			["sandstone_parapet_a", true, Vector3(11.05, float(h_fn.call(11.05, 9.65)) - 0.10, 9.65), Vector3(5, 18, -4), Vector3(1.12, 0.88, 1.12), sand_ruin_mat],
			["sandstone_pier", true, Vector3(12.25, float(h_fn.call(12.25, 9.45)) - 0.08, 9.45), Vector3(-4, 18, 5), Vector3(1.02, 1.00, 1.02), sand_ruin_mat],
			["de_skull", false, Vector3(11.45, float(h_fn.call(11.45, 15.75)), 15.75), Vector3(5, 36, -6), Vector3.ONE * 0.80, desert_out_mat],
		]
		var added := _place_props(root, cliff_and_props, true)  # REAL cast shadows onto sunlit sand dunes & water!
		tris += int(added.tris)
		draws += int(added.draws)

		# 4. COLD, DEAD Scorched Sand & Grey Ash staining the dry sand dunes right around the obsidian crystal bases (ZERO burning!).
		var scorch_specs: Array = [
			[Vector2(15.10, 12.55), 1.85, 1.55, 0.35],
			[Vector2(10.85, 10.45), 1.65, 1.40, -0.45],
			[Vector2(14.55, 14.55), 1.55, 1.35, 0.68],
		]
		var sc_mi := _make_conformed_scorch_mesh(scorch_specs, h_fn)
		sc_mi.name = "OasisDeadScorchSand"
		sc_mi.material_override = _oasis_scorch_material()
		sc_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(sc_mi)
		tris += scorch_specs.size() * 14 * 14 * 2
		draws += 1

		# 5. MASSIVE Dramatic Jet-Black Volcanic Obsidian Crystal Formations swallowing sandstone cliffs & corrupted oasis edge!
		var crystal_specs: Array = [
			# Hero obsidian cluster erupting dramatically out of the corrupted far-right edge of the underground oasis water!
			["mi_crystal_wall_a", Vector3(14.55, float(h_fn.call(14.55, 11.45)) - 0.16, 11.45), Vector3(14, 24, -18), Vector3(3.15, 4.45, 3.15), 0.08, 0.92],
			["mi_crystal_wall_b", Vector3(15.35, float(h_fn.call(15.35, 12.15)) - 0.14, 12.15), Vector3(-12, -52, -22), Vector3(2.85, 3.95, 2.85), 0.26, 0.80],
			["mi_crystal_wall_a", Vector3(13.95, float(h_fn.call(13.95, 10.75)) - 0.14, 10.75), Vector3(16, 112, 14), Vector3(2.45, 3.35, 2.45), 0.40, 0.22],
			# Sandstone cavern cliff walls dramatically swallowed by towering jet-black obsidian spires!
			["mi_crystal_wall_a", Vector3(10.25, float(h_fn.call(10.25, 9.85)) - 0.14, 9.85), Vector3(18, 36, 16), Vector3(2.95, 4.10, 2.95), 0.52, 0.12],
			["mi_crystal_wall_b", Vector3(9.65, float(h_fn.call(9.65, 10.55)) - 0.12, 10.55), Vector3(-10, 72, 18), Vector3(2.25, 3.15, 2.25), 0.60, 0.20],
			["mi_crystal_wall_b", Vector3(15.65, float(h_fn.call(15.65, 9.45)) - 0.14, 9.45), Vector3(14, -44, -18), Vector3(3.05, 4.20, 3.05), 0.68, 0.14],
			["mi_crystal_wall_b", Vector3(14.95, float(h_fn.call(14.95, 14.25)) - 0.12, 14.25), Vector3(12, -108, -16), Vector3(2.65, 3.65, 2.65), 0.82, 0.85],
			["mi_crystal_wall_a", Vector3(9.85, float(h_fn.call(9.85, 14.15)) - 0.12, 14.15), Vector3(-14, 78, 16), Vector3(2.45, 3.30, 2.45), 0.94, 0.18],
		]
		var c_added := _place_crystals(root, crystal_specs, true)
		tris += int(c_added.tris)
		draws += int(c_added.draws)

		# 6. Delicate Slanted Golden Desert Sunbeams pouring down through the Cavern Skylight directly onto the Oasis Pool!
		var sb_mat := _oasis_sunbeam_material()
		for sb: Array in [
			[Vector3(11.9, 4.3, 12.6), Vector3(3.1, 6.4, 1.0), Vector3(-18, 45, 22)],
			[Vector3(13.2, 4.4, 13.4), Vector3(2.5, 6.2, 1.0), Vector3(-18, 45, 22)],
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

		# Soft sunlit drifting golden canyon dust motes catching the overhead desert sunbeam (ZERO fire sparks!).
		var parts := _make_underground_particles(0.0, Color(1.0, 0.86, 0.56), Color(0.76, 0.42, 0.96), Vector3(11.5, 3.0, 11.5), 52, seed_val + 17)
		parts.name = "OasisSunlitDustMotes"
		parts.position = Vector3(12.8, 1.35, 12.8)
		root.add_child(parts)
		tris += 52 * 2
		draws += 1

	# 7. Pulsing Crimson & Arcane Violet Crystal Corruption Light glowing across the shadowed canyon alcoves & dark oasis edge!
	var lspecs: Array = [
		[Vector2(14.35, 11.45), Color(1.0, 0.16, 0.12) * 4.2, 7.6, 1.48, "pulse", 1.75, 0.00],
		[Vector2(15.15, 13.85), Color(1.0, 0.18, 0.14) * 3.0, 6.0, 1.32, "pulse", 1.55, 0.26],
		[Vector2(15.65, 9.25), Color(0.58, 0.16, 1.0) * 3.8, 7.4, 1.44, "pulse", 1.65, 0.48],
		[Vector2(10.35, 9.55), Color(0.54, 0.18, 1.0) * 3.4, 7.0, 1.38, "pulse", 1.50, 0.74],
		[Vector2(9.85, 13.85), Color(0.56, 0.16, 1.0) * 2.8, 6.2, 1.28, "pulse", 1.42, 0.36],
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
		"center": Vector3(12.9, 1.35, 12.7),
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


## Batches direct Mesh + Material specs (SwampKit mushrooms, glowplants, ferns, reeds, dead trees) into MultiMeshes.
static func _place_mesh_specs(root: Node3D, specs: Array) -> Dictionary:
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
		mmi.name = "SwampFlora_%d" % idx
		idx += 1
		mmi.multimesh = mm
		mmi.material_override = g.mat
		mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(mmi)
		tris += _mesh_tris(m) * xforms.size()
		draws += 1
	return {"tris": tris, "draws": draws}


## Composes simple crossed-twig Blair Witch stick-figure effigies (primitive sticks only — zero new detailed models!).
## Hanging variants include a vertical twine cord up to the overhanging branch; planted variants have a driven mud stake.
static func _blair_witch_effigy_mesh(hanging: bool) -> ArrayMesh:
	if hanging and _effigy_hanging_cache != null:
		return _effigy_hanging_cache
	if not hanging and _effigy_planted_cache != null:
		return _effigy_planted_cache
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var sticks: Array = [
		[Vector3(0.0, -0.45, 0.0), Vector3(0.0, 0.42, 0.0), 0.016],          # central spine
		[Vector3(-0.34, 0.16, 0.02), Vector3(0.36, 0.22, -0.02), 0.015],    # outstretched arms stick
		[Vector3(-0.26, 0.28, 0.0), Vector3(0.24, -0.32, 0.03), 0.013],     # diagonal lashed torso brace
		[Vector3(0.24, 0.28, -0.02), Vector3(-0.22, -0.34, 0.02), 0.013],   # counter-diagonal brace
		[Vector3(-0.02, -0.10, 0.0), Vector3(-0.22, -0.58, 0.03), 0.014],   # left leg stick
		[Vector3(0.02, -0.10, 0.0), Vector3(0.24, -0.56, -0.03), 0.014],    # right leg stick
		[Vector3(-0.14, 0.34, 0.0), Vector3(0.0, 0.56, 0.0), 0.012],        # triangle head left
		[Vector3(0.14, 0.34, 0.0), Vector3(0.0, 0.56, 0.0), 0.012],         # triangle head right
		[Vector3(-0.14, 0.34, 0.0), Vector3(0.14, 0.34, 0.0), 0.011],       # triangle head base
	]
	if hanging:
		sticks.append([Vector3(0.0, 0.54, 0.0), Vector3(0.0, 1.48, 0.0), 0.006])  # hanging twine cord up to branch
	else:
		sticks.append([Vector3(0.0, -0.88, 0.0), Vector3(0.0, -0.30, 0.0), 0.018])  # sharpened wooden stake into mud
	for seg: Array in sticks:
		_append_twig_rod(st, seg[0] as Vector3, seg[1] as Vector3, float(seg[2]))
	st.generate_normals()
	var committed := st.commit()
	if hanging:
		_effigy_hanging_cache = committed
	else:
		_effigy_planted_cache = committed
	return committed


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
	var m_hang := _blair_witch_effigy_mesh(true)
	var m_plant := _blair_witch_effigy_mesh(false)
	var mat := _atlas_tinted_mat("cr_stubs", Color(0.58, 0.45, 0.30), 0.85, Vector3(0.09, 0.11, 0.09), Vector3.ZERO)
	var swayers: Array[Dictionary] = []
	var tris := 0
	for i in specs.size():
		var sp: Array = specs[i]
		var is_hang := bool(sp[3])
		var m := m_hang if is_hang else m_plant
		var mi := MeshInstance3D.new()
		mi.name = "BlairWitchEffigy_%d" % i
		mi.mesh = m
		mi.position = sp[0]
		mi.rotation = Vector3(0.0, float(sp[1]), 0.0)
		mi.scale = Vector3.ONE * float(sp[2])
		mi.material_override = mat
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(mi)
		tris += _mesh_tris(m)
		if is_hang:
			swayers.append({"node": mi, "base_ry": float(sp[1]), "base_rz": 0.0, "phase": float(i) * 1.9})
	return {"tris": tris, "draws": specs.size(), "swayers": swayers}


## Builds a 32x32 subdivided underground oasis water surface carrying exact pre-sampled water depth in COLOR.r!
static func _make_oasis_water_mesh(ctr: Vector2, half_span: float, water_y: float, h_fn: Callable) -> MeshInstance3D:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var segs := 36
	for iz in segs:
		var v0 := float(iz) / float(segs)
		var v1 := float(iz + 1) / float(segs)
		for ix in segs:
			var u0 := float(ix) / float(segs)
			var u1 := float(ix + 1) / float(segs)
			var uvs: Array[Vector2] = [Vector2(u0, v0), Vector2(u1, v0), Vector2(u1, v1), Vector2(u0, v1)]
			var pts: Array[Vector3] = []
			var cols: Array[Color] = []
			var any_wet := false
			for uv_c: Vector2 in uvs:
				var wx := ctr.x + (uv_c.x * 2.0 - 1.0) * half_span
				var wz := ctr.y + (uv_c.y * 2.0 - 1.0) * half_span
				var bed_y: float = float(h_fn.call(wx, wz))
				var depth := maxf(water_y - bed_y, 0.0)
				if depth > 0.001:
					any_wet = true
				pts.append(Vector3(wx, water_y, wz))
				cols.append(Color(depth, 0.0, 0.0, 1.0))
			if not any_wet:
				continue
			for tri_i: Array in [[0, 1, 2], [0, 2, 3]]:
				for k: int in tri_i:
					st.set_color(cols[k])
					st.set_normal(Vector3.UP)
					st.set_uv(uvs[k])
					st.add_vertex(pts[k])
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	return mi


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


## Builds 14x14 subdivided scorch meshes conformed vertex-by-vertex to the 3D desert sand dune heightfield (ZERO clipping!).
static func _make_conformed_scorch_mesh(specs: Array, h_fn: Callable) -> MeshInstance3D:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var segs := 14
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
					var wy: float = float(h_fn.call(wx, wz)) + 0.11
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
	m.set_shader_parameter("ember_strength", 0.0)
	m.render_priority = -3
	_mat_cache["oasis_scorch"] = m
	return m


static func _oasis_water_material() -> ShaderMaterial:
	if _mat_cache.has("oasis_water"):
		return _mat_cache["oasis_water"]
	var m := ShaderMaterial.new()
	m.shader = SHADER_OASIS_WATER
	m.render_priority = -2
	_mat_cache["oasis_water"] = m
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
