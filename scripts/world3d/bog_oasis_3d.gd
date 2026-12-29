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


# --- Sample Room 1: Swamp Cave v5 (S5-13, matched directly to owner reference art) -------------------------------------

## Builds one AAA Swamp Cave room (v5 — matched to reference art):
## - Smooth damp dark-brown earthen mud/dirt trail winding organically through a dark moody wet-rock cavern
##   (ZERO loud chartreuse moss pillows cluttering the walkable floor!)
## - Dark wet charcoal-slate Mountains v6 cavern walls with subtle deep moss crevices & gnarled dark tree roots
## - Two-tone jewel-like bioluminescent SwampKit mushroom clusters (glowing CYAN-TEAL + glowing ROYAL PURPLE!)
##   tucked strictly inside the dark rocky wall alcoves casting colored light onto damp rock & mud
## - Dark glassy mossy bog water pocket on the right with lily pads, subtle green swamp mist & a crooked
##   weathered wooden plank boardwalk bridging the wet edge (matching top-right reference panel!)
## - Authentic Blair Witch hanging timber rack along the left wall with dangling twig charms, stick-effigies,
##   and tattered dark-crimson cloth strips + one tiny warm candle shrine tucked quietly in the left wall niche
##   + fallen mossy dead log framing the foreground edge (ZERO random dungeon junk, ZERO giant central cauldron!).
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

	# ONE dark mossy bog water pocket tucked cleanly into the lower-right cliff recess beside the plank boardwalk!
	var pool_centers: Array = [
		[Vector2(15.15, 13.95), 1.08, 0.78, -0.35],
	]

	var ground: Ground3D = null
	var shrine_pos := Vector3(10.65, 0.36, 12.65)
	var shroom_green_pos := Vector3(10.35, 0.36, 10.25)
	var shroom_teal_pos := Vector3(13.85, 0.36, 9.65)
	var shroom_purple_a := Vector3(15.25, 0.36, 11.45)
	var shroom_purple_b := Vector3(10.45, 0.36, 14.45)

	if _live:
		# 1. Smooth trodden damp brown earth trail (GroundBlend.ROAD) blending into dark wet bog mud (SWAMP_BANK) at edges!
		# Lifted cleanly above Cave3D's Y=0 floor (low=0.28 + base=0.24 -> min Y ~0.34 > 0.0 -> ZERO dark floor holes!).
		ground = Ground3D.new()
		ground.name = "SwampGround"
		ground.low = 0.28
		ground.land_at = func(p: Vector2) -> float:
			var roll := 0.040 * sin(p.x * 0.52 + p.y * 0.40) + 0.025 * cos(p.x * 0.88 - p.y * 0.74)
			var dip := 0.0
			for pc: Array in pool_centers:
				var c2: Vector2 = pc[0]
				var rad: float = float(pc[1]) + 0.50
				var d := p.distance_to(c2)
				if d < rad:
					dip = minf(dip, -0.16 * pow(1.0 - d / rad, 1.5))
			return 0.24 + roll + dip
		var kind_at := func(cell: Vector2i) -> int:
			# Smooth trodden earthen brown trail down the middle corridor; dark wet bog mud along the walls & pool bank!
			var p := Vector2(float(cell.x) + 0.5, float(cell.y) + 0.5)
			var across := absf((p.x - p.y) * 0.7071)
			if p.distance_to(Vector2(15.15, 13.95)) < 2.2 or across > 2.25:
				return GroundBlend.SWAMP_BANK
			return GroundBlend.ROAD
		var solid_at := func(cell: Vector2i) -> float:
			return 0.0 if fc.has(cell) else 1.0
		root.add_child(ground)
		ground.setup_made(Rect2i(0, 0, 2, 2), kind_at, solid_at)
		ground.work(Vector2(13.0, 13.0), 0)
		ground.material.set_shader_parameter("water_up", -0.06)
		ground.material.set_shader_parameter("rain", 0.26)
		if ground.grass != null:
			ground.grass.visible = false
		draws += 4

		var h_fn := func(x: float, z: float) -> float:
			return ground.height_at(Vector2(x, z))

		# 2. Dark wet charcoal-slate Mountains v6 cavern walls (subtle deep damp moss, moody gothic silhouette!).
		var cmat := Cave3D.material_for("swamp_cave")
		cmat.set_shader_parameter("origin", Vector2.ZERO)
		cmat.set_shader_parameter("rock_tint", Vector3(0.11, 0.13, 0.14))
		cmat.set_shader_parameter("floor_tint", Vector3(0.09, 0.08, 0.07))
		cmat.set_shader_parameter("ambient_col", Vector3(0.015, 0.032, 0.042))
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

		# 3. Dark glossy bog water pockets tucked to the sides + subtle rising green swamp mist!
		var pool_specs: Array = []
		var gas_origins: Array[Vector3] = []
		for pc: Array in pool_centers:
			var c2: Vector2 = pc[0]
			var py: float = float(h_fn.call(c2.x, c2.y)) + 0.068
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

		var gas_mi := _make_bog_gas(gas_origins, 10, seed_val)
		gas_mi.name = "BogGreenGas"
		(gas_mi.material_override as ShaderMaterial).set_shader_parameter("density", 0.24)
		root.add_child(gas_mi)
		tris += gas_origins.size() * 10 * 2
		draws += 1

		# 4. Two-tone Jewel Bioluminescent SwampKit Wall Clusters (CYAN-TEAL & ROYAL PURPLE!) + Reeds, Lily Pads & Fallen Logs!
		var sk_teal_1 := SwampKit.glowing("shroom_1", SwampKit.TEAL * 1.15, Vector3(0.06, 0.72, 0.74))
		var sk_green_3 := SwampKit.glowing("shroom_3", SwampKit.GREEN * 1.10, Vector3(0.08, 0.82, 0.56))
		var sk_teal_2 := SwampKit.glowing("shroom_2", SwampKit.TEAL * 1.12, Vector3(0.08, 0.78, 0.76))
		var sk_purp_1 := SwampKit.glowing("shroom_1", SwampKit.PURPLE * 1.25, Vector3(0.46, 0.12, 0.95))
		var sk_purp_2 := SwampKit.glowing("shroom_2", SwampKit.PURPLE * 1.20, Vector3(0.54, 0.14, 0.92))
		var sk_purp_3 := SwampKit.glowing("shroom_3", SwampKit.PURPLE * 1.15, Vector3(0.42, 0.10, 0.88))
		var sk_fern := SwampKit.glowing("fern", SwampKit.GREEN * 0.18, Vector3.ZERO, 0.0, 0.08, 0.4)
		var sk_reeds := SwampKit.glowing("reeds", Vector3.ZERO, Vector3.ZERO, 0.0, 0.0, 0.4)
		var sk_lily := SwampKit.glowing("lily", Vector3.ZERO, Vector3.ZERO, 0.0, 0.0, 0.0)
		var sk_dead_mat := RockLayer.stuff()

		var swamp_flora: Array = [
			# Upper-left dark alcove: glowing CYAN-EMERALD mushroom bouquet (exact match to top-left & bottom-left ref panels!)
			[SwampKit.model("shroom_3_small"), sk_green_3, Vector3(9.85, float(h_fn.call(9.85, 10.15)) - 0.03, 10.15), Vector3(0, 22, 0), Vector3.ONE * 1.05],
			[SwampKit.model("shroom_1_small"), sk_teal_1, Vector3(10.25, float(h_fn.call(10.25, 9.85)) - 0.03, 9.85), Vector3(0, -48, 0), Vector3.ONE * 0.72],
			[SwampKit.model("shroom_2_small"), sk_teal_2, Vector3(9.55, float(h_fn.call(9.55, 10.65)) - 0.03, 10.65), Vector3(0, 64, 0), Vector3.ONE * 0.56],
			[SwampKit.model("shroom_1_small"), sk_teal_1, Vector3(10.55, float(h_fn.call(10.55, 10.45)) - 0.03, 10.45), Vector3(0, -14, 0), Vector3.ONE * 0.42],
			# Upper-right dark alcove: glowing CYAN-TEAL mushroom bouquet
			[SwampKit.model("shroom_2_small"), sk_teal_2, Vector3(13.85, float(h_fn.call(13.85, 9.25)) - 0.03, 9.25), Vector3(0, 35, 0), Vector3.ONE * 1.02],
			[SwampKit.model("shroom_3_small"), sk_green_3, Vector3(14.35, float(h_fn.call(14.35, 9.55)) - 0.03, 9.55), Vector3(0, -62, 0), Vector3.ONE * 0.68],
			[SwampKit.model("shroom_1_small"), sk_teal_1, Vector3(13.45, float(h_fn.call(13.45, 9.65)) - 0.03, 9.65), Vector3(0, 14, 0), Vector3.ONE * 0.48],
			# Mid-right dark rock niche: glowing ROYAL PURPLE mushroom cluster (exact match to all 5 reference panels!)
			[SwampKit.model("shroom_1_small"), sk_purp_1, Vector3(15.55, float(h_fn.call(15.55, 11.25)) - 0.03, 11.25), Vector3(0, -28, 0), Vector3.ONE * 0.86],
			[SwampKit.model("shroom_2_small"), sk_purp_2, Vector3(15.25, float(h_fn.call(15.25, 11.65)) - 0.03, 11.65), Vector3(0, 52, 0), Vector3.ONE * 0.58],
			[SwampKit.model("shroom_3_small"), sk_purp_3, Vector3(15.75, float(h_fn.call(15.75, 11.95)) - 0.03, 11.95), Vector3(0, -75, 0), Vector3.ONE * 0.44],
			# Lower-left dark rock niche: glowing ROYAL PURPLE + tiny teal accent cluster
			[SwampKit.model("shroom_2_small"), sk_purp_2, Vector3(10.15, float(h_fn.call(10.15, 14.55)) - 0.03, 14.55), Vector3(0, 44, 0), Vector3.ONE * 0.80],
			[SwampKit.model("shroom_1_small"), sk_purp_1, Vector3(10.55, float(h_fn.call(10.55, 14.85)) - 0.03, 14.85), Vector3(0, -32, 0), Vector3.ONE * 0.52],
			[SwampKit.model("shroom_3_small"), sk_purp_3, Vector3(9.85, float(h_fn.call(9.85, 14.95)) - 0.03, 14.95), Vector3(0, 78, 0), Vector3.ONE * 0.38],
			# Lower-right pool rim: glowing CYAN-TEAL & PURPLE accents beside the plank boardwalk
			[SwampKit.model("shroom_3_small"), sk_green_3, Vector3(15.35, float(h_fn.call(15.35, 15.15)) - 0.03, 15.15), Vector3(0, 26, 0), Vector3.ONE * 0.78],
			[SwampKit.model("shroom_1_small"), sk_purp_1, Vector3(14.85, float(h_fn.call(14.85, 15.45)) - 0.03, 15.45), Vector3(0, -54, 0), Vector3.ONE * 0.48],
			# Subtle dark wet swamp ferns & reeds hugging the rocky walls and pool margins (central dirt path stays clean!)
			[SwampKit.model("fern"), sk_fern, Vector3(9.65, float(h_fn.call(9.65, 11.35)), 11.35), Vector3(0, 32, 0), Vector3.ONE * 0.78],
			[SwampKit.model("fern"), sk_fern, Vector3(14.75, float(h_fn.call(14.75, 10.25)), 10.25), Vector3(0, 118, 0), Vector3.ONE * 0.80],
			[SwampKit.model("fern"), sk_fern, Vector3(10.65, float(h_fn.call(10.65, 15.35)), 15.35), Vector3(0, 74, 0), Vector3.ONE * 0.74],
			[SwampKit.growth("reeds", 0), sk_reeds, Vector3(13.95, float(h_fn.call(13.95, 13.05)), 13.05), Vector3(0, 15, 0), Vector3.ONE * 0.82],
			[SwampKit.growth("reeds", 1), sk_reeds, Vector3(15.35, float(h_fn.call(15.35, 12.95)), 12.95), Vector3(0, -64, 0), Vector3.ONE * 0.86],
			[SwampKit.growth("reeds", 2), sk_reeds, Vector3(13.85, float(h_fn.call(13.85, 14.35)), 14.35), Vector3(0, 42, 0), Vector3.ONE * 0.78],
			[SwampKit.growth("reeds", 0), sk_reeds, Vector3(11.35, float(h_fn.call(11.35, 10.75)), 10.75), Vector3(0, -28, 0), Vector3.ONE * 0.76],
			# Floating lily pads on the right-hand mossy water pool (exact match to top-right reference panel!)
			[SwampKit.growth("lily", 0), sk_lily, Vector3(15.20, float(h_fn.call(15.20, 13.85)) + 0.075, 13.85), Vector3(0, 24, 0), Vector3.ONE * 0.92],
			[SwampKit.growth("lily", 1), sk_lily, Vector3(14.75, float(h_fn.call(14.75, 14.25)) + 0.075, 14.25), Vector3(0, -52, 0), Vector3.ONE * 0.78],
			# Gnarled fallen mossy dead log & dark cavern wall roots framing the muddy corridor (top-left & bottom-middle ref!)
			[SwampKit.dead_tree(1), sk_dead_mat, Vector3(10.85, float(h_fn.call(10.85, 13.95)) - 0.12, 13.95), Vector3(72, 34, -18), Vector3.ONE * 0.38],
			[SwampKit.dead_tree(0), sk_dead_mat, Vector3(10.35, float(h_fn.call(10.35, 9.65)) - 0.18, 9.65), Vector3(14, 46, -16), Vector3.ONE * 0.44],
			[SwampKit.dead_tree(2), sk_dead_mat, Vector3(15.15, float(h_fn.call(15.15, 10.25)) - 0.18, 10.25), Vector3(-14, -124, 18), Vector3.ONE * 0.42],
		]
		var sf_added := _place_mesh_specs(root, swamp_flora)
		tris += int(sf_added.tris)
		draws += int(sf_added.draws)

		# 5. Crooked Weathered Wooden Plank Boardwalk bridging the wet right-hand pool edge (top-right reference panel!).
		var bog_wood_mat := _atlas_tinted_mat("cr_stubs", Color(0.50, 0.39, 0.28), 0.72, Vector3(0.055, 0.068, 0.065), Vector3.ZERO)
		var bw_mi := MeshInstance3D.new()
		bw_mi.name = "BogPlankBoardwalk"
		bw_mi.mesh = _make_bog_boardwalk_mesh()
		bw_mi.position = Vector3(14.05, float(h_fn.call(14.05, 14.85)) + 0.04, 14.85)
		bw_mi.rotation = Vector3(0.0, deg_to_rad(-36.0), 0.0)
		bw_mi.material_override = bog_wood_mat
		bw_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(bw_mi)
		tris += _mesh_tris(bw_mi.mesh)
		draws += 1

		# 6. Authentic Blair Witch Hanging Timber Rack + Dangling Stick Charms & Tattered Dark-Crimson Cloth Strips
		#    tucked naturally along the left rock wall + tiny warm candle shrine niche (top-right & bottom-left ref!).
		var rack_pos := Vector3(10.85, float(h_fn.call(10.85, 12.15)), 12.15)
		var rack_res := _place_blair_witch_rack(root, rack_pos, deg_to_rad(32.0))
		tris += int(rack_res.tris)
		draws += int(rack_res.draws)
		swayers.append_array(rack_res.swayers)

		# Close-in dark sculpted wet rock walls & mossy corridor boulders framing the winding earthen path!
		var bog_candles_mat := _atlas_tinted_mat("cr_furnish", Color(0.95, 0.82, 0.60), 0.16, Vector3(0.04, 0.05, 0.04), Vector3(0.32, 0.16, 0.04))
		var bog_cr_stubs := _atlas_tinted_mat("cr_stubs", Color(0.56, 0.52, 0.44), 0.42, Vector3(0.03, 0.05, 0.06), Vector3.ZERO)
		shrine_pos = Vector3(10.65, float(h_fn.call(10.65, 12.65)), 12.65)
		var cave_props: Array = [
			# Close-in moody wet cavern cliffs hugging both left and right sides of the muddy trail!
			["mk_outcrop_a", false, Vector3(8.65, float(h_fn.call(8.65, 10.65)) - 0.35, 10.65), Vector3(0, 42, 0), Vector3(0.68, 0.78, 0.62), moss_rock_mat],
			["mk_outcrop_a", false, Vector3(8.55, float(h_fn.call(8.55, 13.85)) - 0.35, 13.85), Vector3(0, 66, 0), Vector3(0.66, 0.74, 0.60), moss_rock_mat],
			["mk_outcrop_a", false, Vector3(16.65, float(h_fn.call(16.65, 10.45)) - 0.35, 10.45), Vector3(0, -48, 0), Vector3(0.68, 0.76, 0.62), moss_rock_mat],
			["mk_outcrop_a", false, Vector3(16.85, float(h_fn.call(16.85, 13.25)) - 0.35, 13.25), Vector3(0, -28, 0), Vector3(0.64, 0.70, 0.58), moss_rock_mat],
			# Mossy boulders grounding the wall alcoves & fallen logs
			["mk_boulder_a", false, Vector3(10.25, float(h_fn.call(10.25, 11.45)) - 0.12, 11.45), Vector3(0, 26, 0), Vector3(0.52, 0.42, 0.52), moss_rock_mat],
			["mk_boulder_b", false, Vector3(15.25, float(h_fn.call(15.25, 12.35)) - 0.12, 12.35), Vector3(0, -44, 0), Vector3(0.48, 0.38, 0.48), moss_rock_mat],
			["mk_boulder_c", false, Vector3(11.45, float(h_fn.call(11.45, 15.65)) - 0.12, 15.65), Vector3(0, 58, 0), Vector3(0.54, 0.42, 0.54), moss_rock_mat],
			["mk_boulder_a", false, Vector3(13.25, float(h_fn.call(13.25, 10.15)) - 0.12, 10.15), Vector3(0, -18, 0), Vector3(0.44, 0.34, 0.44), moss_rock_mat],
			["cr_candle_cluster", false, shrine_pos, Vector3(0, 22, 0), Vector3.ONE * 1.15, bog_candles_mat],
			["cr_bones", false, Vector3(11.15, float(h_fn.call(11.15, 13.25)) - 0.01, 13.25), Vector3(0, -24, 0), Vector3.ONE * 0.86, bog_cr_stubs],
		]
		var wp_added := _place_props(root, cave_props)
		tris += int(wp_added.tris)
		draws += int(wp_added.draws)

		# Tiny warm candle flame tucked quietly inside the left cliff shrine (matches bottom-left reference panel!).
		var fl := Fx3D.make("flame", shrine_pos + Vector3(0.0, 0.28, 0.0), 0.16)
		root.add_child(fl)
		flames.append({"node": fl, "power": 0.96, "dice": 0.23})
		draws += 1

		# Drifting luminous cyan-teal & violet cave spores (1 draw call).
		var parts := _make_underground_particles(0.0, Color(0.14, 0.96, 0.86), Color(0.62, 0.24, 1.0), Vector3(10.5, 2.4, 10.5), 54, seed_val)
		parts.name = "BogBiolumSpores"
		parts.position = Vector3(13.0, 0.3, 12.8)
		root.add_child(parts)
		tris += 54 * 2
		draws += 1

	# 7. Reference-art moody lighting: subtle warm left candle shrine (0), vibrant emerald-teal upper-left alcove (1),
	#    cyan-teal upper-right alcove (2), and royal purple right & lower-left mushroom alcoves (3, 4)!
	var lspecs: Array = [
		[Vector2(shrine_pos.x, shrine_pos.z), Color(1.0, 0.50, 0.12) * 3.0, 4.8, 1.05, "fire"],
		[Vector2(shroom_green_pos.x, shroom_green_pos.z), Color(0.08, 0.96, 0.44) * 3.4, 6.2, 1.28, "pulse"],
		[Vector2(shroom_teal_pos.x, shroom_teal_pos.z), Color(0.08, 0.86, 0.96) * 3.2, 6.4, 1.28, "pulse"],
		[Vector2(shroom_purple_a.x, shroom_purple_a.z), Color(0.58, 0.16, 1.0) * 3.2, 5.8, 1.22, "pulse"],
		[Vector2(shroom_purple_b.x, shroom_purple_b.z), Color(0.56, 0.16, 1.0) * 2.8, 5.4, 1.18, "pulse"],
	]
	for ls: Array in lspecs:
		var lid := -1
		if grid != null:
			lid = grid.add(ls[0], ls[1], float(ls[2]), float(ls[3]), 0.96)
		lights.append({
			"id": lid, "base_color": ls[1], "mode": ls[4], "speed": 1.25,
			"dice": _det_float(["bog_l", (ls[0] as Vector2).x, (ls[0] as Vector2).y]),
		})

	var entry := {
		"style": "swamp_cave", "node": root, "grid": grid, "lights": lights,
		"flames": flames, "swayers": swayers, "tris": tris, "draws": draws,
		"center": Vector3(12.8, 0.35, 12.6),
		"missing_models": missing_models_for("swamp_cave"),
	}
	_rooms.append(entry)
	return entry


# --- Sample Room 2: Corrupted Oasis v5 (S5-14, matched directly to owner reference art) ------------------------------

## Builds one AAA Sun-Slashed Terracotta Sandstone Canyon Corrupted Oasis room (v5 — matched to reference art):
## - DRY wind-swept ochre desert sand canyon corridor (Ground3D DESERT_SAND) winding diagonally between
##   towering warm rust-terracotta sandstone cliffs & large clustered canyon boulders!
## - Dramatic diagonal shaft of blazing golden desert sunlight carved by overhead shadow-casting canyon-rim
##   ledges (SHADOW_CASTING_SETTING_SHADOWS_ONLY) + subtle dusty golden sunbeams — plunging 50%+ of the
##   flanking rock alcoves & crystal crevices into deep, cinematic canyon shadow!
## - Dark dried-blood crimson corruption stains & creeping tendrils across the sand around shadowed alcoves
##   (oasis_scorch_decal.gdshader v5 — ZERO active fires, ZERO burning!)
## - Sharp translucent dark ruby-crimson / obsidian-hearted crystal clusters tucked tightly into shadowed
##   rock crevices & boulder pockets along both canyon walls!
## - One gnarled leafless dead twisted desert root-tree gripping boulders in a crimson-stained alcove
##   (top-left & bottom-right reference panels!) + weathered bleached desert bones/skull (bottom-left panel!).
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

	if _live:
		# 1. Warm wind-swept desert sand canyon floor (Ground3D DESERT_SAND) sloping gently up into canyon cliff ledges!
		ground = Ground3D.new()
		ground.name = "DesertDuneGround"
		ground.low = 0.0
		ground.land_at = func(p: Vector2) -> float:
			# Gentle wind-rippled sand corridor running diagonally (sx = p.x - p.y near 0) with raised rocky flanks!
			var u := p.x * 0.82 - p.y * 0.56
			var warp := 1.15 * sin(p.x * 0.28 + p.y * 0.22 + 0.7) + 0.55 * cos(p.y * 0.34 - p.x * 0.18)
			var phi := (u + warp) * (TAU / 7.2)
			var ridge := pow(0.5 + 0.5 * sin(phi - 0.35 * sin(phi)), 1.3) * 0.26
			# Slight sunken dry canyon corridor along diagonal (x - y ~ 0) rising smoothly toward the cliff flanks!
			var across := absf((p.x - p.y) * 0.7071)
			var flank := clampf((across - 1.65) * 0.22, 0.0, 0.95)
			return 0.45 + ridge + flank
		var kind_at := func(_cell: Vector2i) -> int:
			return GroundBlend.DESERT_SAND
		var solid_at := func(cell: Vector2i) -> float:
			return 0.0 if fc.has(cell) else 0.85
		root.add_child(ground)
		ground.setup_made(Rect2i(0, 0, 2, 2), kind_at, solid_at)
		ground.work(Vector2(13.0, 13.0), 0)
		if ground.grass != null:
			ground.grass.visible = false
		draws += 4

		var h_fn := func(x: float, z: float) -> float:
			return ground.height_at(Vector2(x, z))

		# 2. Overhead shadow-only canyon overhang rims carving the EXACT diagonal sunlit sand shaft from reference art!
		var ov_mi := _make_canyon_overhang_shadows()
		ov_mi.name = "CanyonSkylightOverhangShadow"
		root.add_child(ov_mi)

		# 3. Towering Warm Cinnamon-Terracotta Sandstone Canyon Cliffs & Clustered Canyon Boulders!
		var sand_rock_mat := _oasis_sandstone_rock_material()
		var desert_out_mat := PieceLayer.skin("models_out")
		var dead_root_mat := _sunlit_tinted_mat("library", Color(0.20, 0.12, 0.09), 0.92)

		var cliff_and_props: Array = [
			# Massive Back-Left & Back-Right Canyon Walls framing the sunlit upper canyon gap!
			["mk_buttress_b", false, Vector3(8.6, float(h_fn.call(8.6, 6.2)) - 0.55, 6.2), Vector3(0, 26, 0), Vector3(0.48, 0.52, 0.44), sand_rock_mat],
			["mk_outcrop_a", false, Vector3(11.4, float(h_fn.call(11.4, 5.8)) - 0.45, 5.8), Vector3(0, 42, 0), Vector3(0.88, 1.15, 0.78), sand_rock_mat],
			["mk_buttress_b", false, Vector3(15.2, float(h_fn.call(15.2, 6.4)) - 0.55, 6.4), Vector3(0, 46, 0), Vector3(0.48, 0.50, 0.42), sand_rock_mat],
			["mk_outcrop_a", false, Vector3(17.6, float(h_fn.call(17.6, 8.2)) - 0.45, 8.2), Vector3(0, 64, 0), Vector3(0.88, 1.08, 0.78), sand_rock_mat],
			# Deep Shadowed Left Canyon Wall
			["mk_outcrop_a", false, Vector3(6.6, float(h_fn.call(6.6, 9.2)) - 0.45, 9.2), Vector3(0, 48, 0), Vector3(0.86, 1.08, 0.78), sand_rock_mat],
			["mk_buttress_b", false, Vector3(6.4, float(h_fn.call(6.4, 12.4)) - 0.55, 12.4), Vector3(0, 56, 0), Vector3(0.46, 0.46, 0.40), sand_rock_mat],
			["mk_outcrop_a", false, Vector3(7.4, float(h_fn.call(7.4, 15.4)) - 0.45, 15.4), Vector3(0, 72, 0), Vector3(0.84, 0.96, 0.74), sand_rock_mat],
			# Towering Right Canyon Overhang Wall
			["mk_buttress_b", false, Vector3(18.2, float(h_fn.call(18.2, 11.2)) - 0.55, 11.2), Vector3(0, -48, 0), Vector3(0.46, 0.46, 0.40), sand_rock_mat],
			["mk_outcrop_a", false, Vector3(17.6, float(h_fn.call(17.6, 14.2)) - 0.45, 14.2), Vector3(0, -32, 0), Vector3(0.86, 0.98, 0.76), sand_rock_mat],
			# Foreground Canyon Rim Cliffs & Natural Clustered Sandstone Boulders lining the dry corridor!
			["mk_boulder_a", false, Vector3(9.6, float(h_fn.call(9.6, 16.4)) - 0.14, 16.4), Vector3(0, 32, 0), Vector3(0.82, 0.74, 0.82), sand_rock_mat],
			["mk_boulder_b", false, Vector3(12.8, float(h_fn.call(12.8, 17.6)) - 0.14, 17.6), Vector3(0, -42, 0), Vector3(0.84, 0.72, 0.84), sand_rock_mat],
			["mk_boulder_c", false, Vector3(15.8, float(h_fn.call(15.8, 16.8)) - 0.14, 16.8), Vector3(0, 58, 0), Vector3(0.82, 0.70, 0.82), sand_rock_mat],
			# Clustered canyon boulders framing the left gnarled dead-tree mound & right crystal alcove (exact match to ref!)
			["mk_boulder_a", false, Vector3(10.05, float(h_fn.call(10.05, 11.55)) - 0.14, 11.55), Vector3(0, 18, 0), Vector3(0.68, 0.58, 0.68), sand_rock_mat],
			["mk_boulder_b", false, Vector3(10.85, float(h_fn.call(10.85, 10.65)) - 0.12, 10.65), Vector3(0, -42, 0), Vector3(0.56, 0.48, 0.56), sand_rock_mat],
			["mk_boulder_c", false, Vector3(15.05, float(h_fn.call(15.05, 10.65)) - 0.14, 10.65), Vector3(0, 62, 0), Vector3(0.66, 0.58, 0.66), sand_rock_mat],
			["mk_boulder_a", false, Vector3(15.25, float(h_fn.call(15.25, 13.65)) - 0.12, 13.65), Vector3(0, -28, 0), Vector3(0.60, 0.50, 0.60), sand_rock_mat],
			["mk_boulder_b", false, Vector3(10.25, float(h_fn.call(10.25, 14.35)) - 0.12, 14.35), Vector3(0, 44, 0), Vector3(0.54, 0.44, 0.54), sand_rock_mat],
			["mk_rubble_a", false, Vector3(11.55, float(h_fn.call(11.55, 11.85)) - 0.06, 11.85), Vector3(0, 24, 0), Vector3(0.62, 0.48, 0.62), sand_rock_mat],
			["mk_rubble_a", false, Vector3(14.35, float(h_fn.call(14.35, 11.65)) - 0.06, 11.65), Vector3(0, -38, 0), Vector3(0.58, 0.44, 0.58), sand_rock_mat],
			["mk_rubble_a", false, Vector3(13.65, float(h_fn.call(13.65, 15.15)) - 0.06, 15.15), Vector3(0, 72, 0), Vector3(0.64, 0.48, 0.64), sand_rock_mat],
			# Bleached desert skull & weathered bones half-buried beside the shadowed lower-left boulder (bottom-left ref!)
			["de_skull", false, Vector3(10.85, float(h_fn.call(10.85, 14.65)), 14.65), Vector3(5, 36, -6), Vector3.ONE * 0.78, desert_out_mat],
			["cr_bones", false, Vector3(10.45, float(h_fn.call(10.45, 14.15)), 14.15), Vector3(0, -32, 0), Vector3.ONE * 1.15, _atlas_tinted_mat("cr_stubs", Color(0.84, 0.76, 0.64), 0.35, Vector3(0.10, 0.07, 0.05), Vector3.ZERO)],
		]
		var added := _place_props(root, cliff_and_props, true)
		tris += int(added.tris)
		draws += int(added.draws)

		# Gnarled twisted leafless dead desert root-tree gripping the boulder mound inside the crimson stain (top-left ref!)
		var dead_roots: Array = [
			[SwampKit.dead_tree(1), dead_root_mat, Vector3(10.55, float(h_fn.call(10.55, 11.25)) - 0.12, 11.25), Vector3(8, 38, -10), Vector3.ONE * 0.56],
			[SwampKit.dead_tree(3), dead_root_mat, Vector3(10.75, float(h_fn.call(10.75, 11.45)) - 0.16, 11.45), Vector3(44, -62, 18), Vector3.ONE * 0.38],
		]
		var dr_added := _place_mesh_specs(root, dead_roots)
		tris += int(dr_added.tris)
		draws += int(dr_added.draws)

		# 4. Rich Dark Dried-Blood Crimson Corruption Stains & Creeping Tendrils across the sand around shadowed alcoves!
		var stain_specs: Array = [
			[Vector2(11.35, 11.65), 2.35, 1.95, 0.38],   # Beneath the gnarled dead root-tree & upper-left boulders!
			[Vector2(14.55, 11.15), 2.05, 1.75, -0.45],  # Around the right-back crimson crystal alcove!
			[Vector2(14.45, 14.05), 1.95, 1.60, 0.62],   # Around the lower-right shadowed crystal pocket!
			[Vector2(10.45, 14.25), 1.65, 1.35, -0.28],  # Around the lower-left bones & crimson crystals!
		]
		var sc_mi := _make_conformed_scorch_mesh(stain_specs, h_fn)
		sc_mi.name = "OasisCrimsonCorruptionStains"
		sc_mi.material_override = _oasis_scorch_material()
		sc_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(sc_mi)
		tris += stain_specs.size() * 14 * 14 * 2
		draws += 1

		# 5. Crisp Translucent Blood-Crimson / Obsidian-Hearted Crystal Clusters tucked into shadowed alcoves!
		var crystal_specs: Array = [
			# Right-back shadowed rock alcove cluster
			["mi_crystal_wall_a", Vector3(14.65, float(h_fn.call(14.65, 11.05)) + 0.04, 11.05), Vector3(14, 24, -16), Vector3(1.95, 2.65, 1.95), 0.08, 0.95],
			["mi_crystal_wall_b", Vector3(15.05, float(h_fn.call(15.05, 11.45)) + 0.04, 11.45), Vector3(-12, -52, -18), Vector3(1.65, 2.25, 1.65), 0.24, 0.88],
			# Lower-right shadowed boulder pocket
			["mi_crystal_wall_b", Vector3(14.55, float(h_fn.call(14.55, 13.95)) + 0.04, 13.95), Vector3(12, -108, -14), Vector3(1.90, 2.55, 1.90), 0.42, 0.92],
			["mi_crystal_wall_a", Vector3(14.15, float(h_fn.call(14.15, 14.35)) + 0.04, 14.35), Vector3(-10, 42, 14), Vector3(1.48, 1.98, 1.48), 0.56, 0.84],
			# Upper-left gnarled root-tree & cliff crevice cluster
			["mi_crystal_wall_a", Vector3(11.15, float(h_fn.call(11.15, 10.65)) + 0.04, 10.65), Vector3(16, 36, 14), Vector3(1.75, 2.35, 1.75), 0.68, 0.90],
			["mi_crystal_wall_b", Vector3(11.55, float(h_fn.call(11.55, 11.85)) + 0.04, 11.85), Vector3(-10, 74, 16), Vector3(1.42, 1.92, 1.42), 0.78, 0.86],
			# Lower-left shadowed canyon pocket beside bleached bones
			["mi_crystal_wall_a", Vector3(10.25, float(h_fn.call(10.25, 13.85)) + 0.04, 13.85), Vector3(-14, 78, 16), Vector3(1.72, 2.30, 1.72), 0.90, 0.88],
			# Deep shadowed back cleft violet-crimson accent
			["mi_crystal_wall_b", Vector3(13.65, float(h_fn.call(13.65, 9.25)) + 0.04, 9.25), Vector3(14, -44, -18), Vector3(1.80, 2.40, 1.80), 0.34, 0.35],
		]
		var c_added := _place_crystals(root, crystal_specs, true)
		tris += int(c_added.tris)
		draws += int(c_added.draws)

		# 6. Dusty Golden Sunbeam Shafts pouring diagonally down through the upper canyon gap!
		var sb_mat := _oasis_sunbeam_material()
		for sb: Array in [
			[Vector3(11.8, 3.8, 11.8), Vector3(2.9, 6.6, 1.0), Vector3(-18, 45, 22)],
			[Vector3(13.1, 3.6, 13.1), Vector3(2.4, 6.2, 1.0), Vector3(-18, 45, 22)],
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

		# Soft warm sunlit dust motes drifting lazily through the canyon sunbeam!
		var parts := _make_underground_particles(0.0, Color(1.0, 0.82, 0.52), Color(0.92, 0.24, 0.20), Vector3(10.5, 2.8, 10.5), 48, seed_val + 17)
		parts.name = "OasisSunlitDustMotes"
		parts.position = Vector3(12.8, 0.8, 12.8)
		root.add_child(parts)
		tris += 48 * 2
		draws += 1

	# 7. Pulsing Blood-Crimson & Subtle Deep Shadowed Violet Crystal Light inside the canyon crevices!
	var lspecs: Array = [
		[Vector2(14.65, 11.05), Color(1.0, 0.08, 0.08) * 3.8, 5.8, 1.32, "pulse", 1.75, 0.00],
		[Vector2(14.75, 13.95), Color(1.0, 0.10, 0.10) * 3.2, 5.2, 1.24, "pulse", 1.55, 0.26],
		[Vector2(13.65, 9.25), Color(0.54, 0.14, 0.96) * 2.6, 5.4, 1.22, "pulse", 1.65, 0.48],
		[Vector2(10.95, 10.25), Color(1.0, 0.09, 0.09) * 3.0, 5.2, 1.22, "pulse", 1.50, 0.74],
		[Vector2(10.15, 13.75), Color(0.56, 0.14, 0.92) * 2.4, 4.8, 1.18, "pulse", 1.42, 0.36],
	]
	for ls: Array in lspecs:
		var lid := -1
		if grid != null:
			lid = grid.add(ls[0], ls[1], float(ls[2]), float(ls[3]), 0.92)
		lights.append({
			"id": lid, "base_color": ls[1], "mode": ls[4], "speed": float(ls[5]), "dice": float(ls[6]),
		})

	var entry := {
		"style": "corrupted_oasis", "node": root, "grid": grid, "lights": lights,
		"flames": flames, "swayers": [], "tris": tris, "draws": draws,
		"center": Vector3(12.8, 0.72, 12.6),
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


## Composes a short weathered wooden plank boardwalk (matching Swamp Cave reference top-right panel).
static func _make_bog_boardwalk_mesh() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	# Two sagging stringer logs underneath + 9 crooked rough-hewn weathered planks!
	_append_twig_rod(st, Vector3(-0.34, 0.02, -0.95), Vector3(-0.32, 0.02, 0.95), 0.055)
	_append_twig_rod(st, Vector3(0.34, 0.02, -0.95), Vector3(0.32, 0.02, 0.95), 0.055)
	for i in 9:
		var z := lerpf(-0.88, 0.88, float(i) / 8.0)
		var jitter_x := sin(float(i) * 2.7) * 0.05
		var tilt_y := cos(float(i) * 3.1) * 0.025
		var w := 0.52 + 0.06 * sin(float(i) * 1.9)
		var p0 := Vector3(-w + jitter_x, 0.075 + tilt_y, z - 0.085)
		var p1 := Vector3(w + jitter_x, 0.075 - tilt_y, z - 0.085)
		var p2 := Vector3(w + jitter_x, 0.075 - tilt_y, z + 0.085)
		var p3 := Vector3(-w + jitter_x, 0.075 + tilt_y, z + 0.085)
		for v: Vector3 in [p0, p1, p2, p0, p2, p3]:
			st.set_uv(Vector2(0.5, 0.5))
			st.add_vertex(v)
	st.generate_normals()
	return st.commit()


## Builds the crooked weathered timber Blair Witch hanging rack with dangling stick-charms & tattered dark-crimson cloth!
static func _place_blair_witch_rack(root: Node3D, origin: Vector3, yaw: float) -> Dictionary:
	var wood_mat := _atlas_tinted_mat("cr_stubs", Color(0.50, 0.39, 0.28), 0.76, Vector3(0.055, 0.068, 0.065), Vector3.ZERO)
	var cloth_mat := _atlas_tinted_mat("cr_stubs", Color(0.56, 0.07, 0.07), 0.92, Vector3(0.055, 0.025, 0.025), Vector3.ZERO)
	var holder := Node3D.new()
	holder.name = "BlairWitchTimberRack"
	holder.position = origin
	holder.rotation = Vector3(0.0, yaw, 0.0)
	root.add_child(holder)

	# Crooked vertical poles + lashed top crossbar + diagonal brace!
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	_append_twig_rod(st, Vector3(-0.95, -0.15, 0.0), Vector3(-0.88, 1.55, 0.06), 0.048)
	_append_twig_rod(st, Vector3(0.95, -0.15, 0.0), Vector3(1.02, 1.68, -0.05), 0.046)
	_append_twig_rod(st, Vector3(-1.15, 1.38, 0.05), Vector3(1.18, 1.52, -0.04), 0.038)
	_append_twig_rod(st, Vector3(-0.90, 0.72, 0.02), Vector3(-0.42, 1.42, 0.04), 0.024)
	_append_twig_rod(st, Vector3(0.96, 0.80, -0.02), Vector3(0.48, 1.48, -0.03), 0.024)
	st.generate_normals()
	var frame_mi := MeshInstance3D.new()
	frame_mi.mesh = st.commit()
	frame_mi.material_override = wood_mat
	frame_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	holder.add_child(frame_mi)

	# 2 tattered dark-crimson ritual cloth strips draped over the crossbar (exact match to reference panels!).
	var cst := SurfaceTool.new()
	cst.begin(Mesh.PRIMITIVE_TRIANGLES)
	for cx: float in [-0.24, 0.42]:
		var top_y := lerpf(1.38, 1.52, (cx + 1.15) / 2.33)
		var bot_y := top_y - (0.58 if cx < 0.0 else 0.46)
		var w := 0.075
		var a := Vector3(cx - w, top_y, 0.04)
		var b := Vector3(cx + w, top_y, 0.04)
		var c := Vector3(cx + w * 0.55, bot_y, 0.09)
		var d := Vector3(cx - w * 0.85, bot_y + 0.06, 0.06)
		for v: Vector3 in [a, b, c, a, c, d, a, c, b, a, d, c]:
			cst.set_normal(Vector3.BACK)
			cst.set_uv(Vector2(0.5, 0.5))
			cst.add_vertex(v)
	cst.generate_normals()
	var cloth_mi := MeshInstance3D.new()
	cloth_mi.mesh = cst.commit()
	cloth_mi.material_override = cloth_mat
	cloth_mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	holder.add_child(cloth_mi)

	# 3 delicate lashed Blair Witch twig charms hanging from the crossbar on fine twine!
	var m_hang := _blair_witch_effigy_mesh(true)
	var swayers: Array[Dictionary] = []
	var tris := _mesh_tris(frame_mi.mesh) + _mesh_tris(cloth_mi.mesh)
	var draws := 2
	for idx in 3:
		var hx: float = [-0.62, 0.08, 0.72][idx]
		var top_y := lerpf(1.38, 1.52, (hx + 1.15) / 2.33)
		var sc: float = [0.46, 0.54, 0.42][idx]
		var mi := MeshInstance3D.new()
		mi.name = "RackCharm_%d" % idx
		mi.mesh = m_hang
		mi.position = Vector3(hx, top_y - 0.52 * sc - 0.14, 0.02)
		mi.rotation = Vector3(0.0, float(idx - 1) * 0.45, 0.0)
		mi.scale = Vector3.ONE * sc
		mi.material_override = wood_mat
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		holder.add_child(mi)
		tris += _mesh_tris(m_hang)
		draws += 1
		swayers.append({"node": mi, "base_ry": mi.rotation.y, "base_rz": 0.0, "phase": float(idx) * 2.1})
	return {"tris": tris, "draws": draws, "swayers": swayers}


## Invisible overhead canyon ceiling overhang slabs casting crisp diagonal sunlight shadows (matching reference art!).
static func _make_canyon_overhang_shadows() -> MeshInstance3D:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	# Two ragged ceiling rim shelves leaving an organic ~3.5m diagonal sunlit slot right down the sand corridor!
	var slabs: Array = [
		[Vector3(10.5, 5.6, 14.3), Vector3(5.4, 0.6, 9.2), deg_to_rad(38.0)],
		[Vector3(15.7, 5.6, 10.6), Vector3(5.6, 0.6, 9.2), deg_to_rad(42.0)],
	]
	for sl: Array in slabs:
		var ctr: Vector3 = sl[0]
		var half: Vector3 = sl[1] * 0.5
		var yaw: float = float(sl[2])
		var b := Basis(Vector3.UP, yaw)
		var pts: Array[Vector3] = []
		for i in 8:
			var lp := Vector3(half.x if (i & 1) else -half.x, half.y if (i & 2) else -half.y, half.z if (i & 4) else -half.z)
			pts.append(ctr + b * lp)
		for f: Array in [[0, 2, 3, 1], [4, 5, 7, 6], [0, 1, 5, 4], [2, 6, 7, 3], [0, 4, 6, 2], [1, 3, 7, 5]]:
			for k: int in [0, 1, 2, 0, 2, 3]:
				st.add_vertex(pts[f[k]])
	st.generate_normals()
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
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
	m.set_shader_parameter("stone_hue", Vector4(1.38, 0.72, 0.38, 0.96))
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
