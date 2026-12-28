class_name Crypt3D
extends WorldLayer3D
## AAA Gothic Crypts & Tombs in 3D (S5-12: docs/plans/world_rebuild/stages/stage_5.md).
##
## Built per 16x16 chunk on a worker thread from a plain-data snapshot of Dungeons crypt layouts:
## - True 3D individual-brick fieldstone & castlestone walls, plinths, corner quoins, buttresses, piers, doorways,
##   and low cutaway front rims reused directly from the repo's approved kit (assets/world3d/kit/fieldstone_* and
##   castlestone_*) via the shared library texture arrays (shaders/world3d/crypt_stone.gdshader).
## - True 3D beveled stone brick floors (staggered running-bond individual fieldstone & castlestone flagstones with
##   recessed dark mortar joints & 3D beveled side edges) built directly from library face_stone & face_castle layers,
##   plus watertight pitch-black void caps outside walls.
## - Gothic crypt storytelling accents (recessed skull ossuary niches, wrought-iron portcullis grilles, gothic arches)
##   integrated cleanly into the brick walls.
## - Untouched latest origin/world3d AAA pieces with fixed underground shading (room = (0.001, 0) -> street = false):
##   st_brazier, st_chest, st_statue_knight, st_statue_scholar (models_fine), st_cage, st_tomb_cross (models_out),
##   plus reworked 1024px PBR Google Colab mi_torch_wall, cr_floor_light, cr_shackles and sculpted crypt monuments.
## - Builds cleanly on LampKeeper's existing crypt lights (LampKeeper.CRYPT) + live Fx3D flames/embers.

const STONE_SHADER := preload("res://shaders/world3d/crypt_stone.gdshader")
const PBR_SHADER := preload("res://shaders/world3d/mine_colab.gdshader")
const PIECE_DIR := "res://assets/world3d/pieces/"
const KIT_DIR := "res://assets/world3d/kit/"
const CHUNK := 16

## Exact flush wall height scales (+30% taller monumental crypt walls -> 2.20m exact):
## fieldstone (2.45m * 0.898 = 2.200m), castlestone (2.40m * 0.917 = 2.201m),
## matching cr_wall_niche_bones / cr_wall_grille (1.69m * 1.30 = 2.197m) to the millimeter!
const WALL_Y_SCALE := 0.898
const WALL_Y_SCALE_CASTLE := 0.917
const NICHE_Y_SCALE := 1.30
const PILLAR_Y_SCALE := 1.34

## Library vertex-alpha layer indices (mapped by SetLibrary.outside skin[64] -> face_stone=64, face_castle=79!)
const LAYER_FIELDSTONE := 26.5 / 64.0
const LAYER_CASTLE := 36.5 / 64.0
const LAYER_VOID := 1.0  # >= 0.99 signals pure pitch-black #000000 void cap in crypt_stone.gdshader

## Approved repo 3D brick kit pieces (assets/world3d/kit/) — reused untouched!
const KIT_WALL_PIECES := [
	"fieldstone_wall_a", "fieldstone_wall_b", "fieldstone_wall_c", "fieldstone_wall_d",
	"fieldstone_plinth_a", "fieldstone_plinth_b",
	"fieldstone_corner", "fieldstone_plinth_corner", "fieldstone_corner_in", "fieldstone_buttress",
	"castlestone_wall_a", "castlestone_wall_b", "castlestone_wall_c", "castlestone_wall_d",
	"castlestone_plinth_a", "castlestone_plinth_b",
	"castlestone_corner", "castlestone_plinth_corner", "castlestone_corner_in",
	"castlestone_buttress", "castlestone_in_door",
]
const KIT_STUB_PIECES := [
	"fieldstone_stub_a", "fieldstone_stub_b", "fieldstone_parapet_a", "fieldstone_parapet_b", "fieldstone_pier",
	"castlestone_stub_a", "castlestone_stub_b", "castlestone_pier",
]

## Gothic crypt accent bays & furnishings (assets/world3d/pieces/)
const ATLAS_WALLS := [
	"cr_wall_arch", "cr_wall_alcove", "cr_wall_niche_bones", "cr_wall_grille",
]
const ATLAS_STUBS := [
	"cr_rubble", "cr_bones",
]
const ATLAS_FURNISH := [
	"cr_pillar_tall", "cr_pillar_broken", "cr_sarcophagus", "cr_sarcophagus_open",
	"cr_floor_medallion", "cr_floor_grate", "cr_candle_cluster",
	"cr_urns", "cr_cobweb", "cr_iron_rail", "cr_chandelier_fallen",
]
const ATLAS_MONUMENTS := [
	"cr_stairs_up", "cr_stairs_down", "cr_altar", "cr_throne", "cr_angel_statue",
]
const COLAB_PBR_PIECES := [
	"mi_torch_wall", "cr_floor_light", "cr_shackles", "cr_lantern_wall",
]
const WORLD3D_FINE_PIECES := [
	"st_brazier", "st_chest", "st_statue_knight", "st_statue_scholar",
]
const WORLD3D_OUT_PIECES := [
	"st_cage", "st_tomb_cross", "st_tomb_round", "st_fence_iron",
]

static var _floor_mat: ShaderMaterial
static var _medallion_mat: ShaderMaterial
static var _kit_wall_mat: ShaderMaterial
static var _kit_stub_mat: ShaderMaterial
static var _arch_stone_mat: ShaderMaterial
static var _wall_exit_mat: ShaderMaterial
static var _pbr_mats: Dictionary = {}   # atlas_or_pid -> ShaderMaterial
static var _owner_fine_mat: ShaderMaterial
static var _owner_statue_mat: ShaderMaterial
static var _owner_out_mat: ShaderMaterial
static var _owner_iron_mat: ShaderMaterial
static var _piece_meshes: Dictionary = {}
static var _piece_tris: Dictionary = {}
static var _open_arch_meshes: Dictionary = {}  # span_key -> ArrayMesh
static var _stairs_up_mesh: ArrayMesh
static var _stairs_down_mesh: ArrayMesh

var _jobs: Dictionary = {}   # chunk -> {task_id, out}
var _nodes: Dictionary = {}  # chunk -> {node, light_ids, light_world}
var _origin := Vector2i(1 << 30, 0)


static func _mesh_for(pid: String) -> Mesh:
	if pid == "cr_d2_stairs_up":
		if _stairs_up_mesh == null:
			_stairs_up_mesh = _build_stairs_up_mesh()
			_piece_tris[pid] = (_stairs_up_mesh.surface_get_arrays(0)[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
		return _stairs_up_mesh
	if pid == "cr_d2_stairs_down":
		if _stairs_down_mesh == null:
			_stairs_down_mesh = _build_stairs_down_mesh()
			_piece_tris[pid] = (_stairs_down_mesh.surface_get_arrays(0)[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
		return _stairs_down_mesh
	if pid.begins_with("cr_open_arch_"):
		if _open_arch_meshes.has(pid):
			return _open_arch_meshes[pid] as Mesh
		var span := float(pid.trim_prefix("cr_open_arch_")) / 100.0
		var am := _build_open_arch_mesh(span)
		_open_arch_meshes[pid] = am
		var tc := 0
		for s in am.get_surface_count():
			var idx: Variant = am.surface_get_arrays(s)[Mesh.ARRAY_INDEX]
			if idx is PackedInt32Array:
				tc += (idx as PackedInt32Array).size() / 3
		_piece_tris[pid] = tc
		return am
	if _piece_meshes.has(pid):
		return _piece_meshes[pid] as Mesh
	var m: Mesh = null
	var is_kit := (pid in KIT_WALL_PIECES) or (pid in KIT_STUB_PIECES)
	if is_kit:
		var kpath := KIT_DIR + pid + ".glb"
		if ResourceLoader.exists(kpath):
			var res := load(kpath)
			if res is PackedScene:
				var r := (res as PackedScene).instantiate()
				var ms := r.find_children("*", "MeshInstance3D", true, false)
				if not ms.is_empty():
					m = (ms[0] as MeshInstance3D).mesh
				r.free()
	else:
		m = Pieces3D.mesh_of(pid)
		if m == null:
			var path := PIECE_DIR + pid + ".glb"
			if ResourceLoader.exists(path):
				var res := load(path)
				if res is PackedScene:
					var r := (res as PackedScene).instantiate()
					var ms := r.find_children("*", "MeshInstance3D", true, false)
					if not ms.is_empty():
						m = (ms[0] as MeshInstance3D).mesh
					r.free()
	if m != null:
		_piece_meshes[pid] = m
		var tc := 0
		for s in m.get_surface_count():
			var a := m.surface_get_arrays(s)
			var idx: Variant = a[Mesh.ARRAY_INDEX]
			if idx is PackedInt32Array and not (idx as PackedInt32Array).is_empty():
				tc += (idx as PackedInt32Array).size() / 3
			else:
				var vs: Variant = a[Mesh.ARRAY_VERTEX]
				if vs is PackedVector3Array:
					tc += (vs as PackedVector3Array).size() / 3
		_piece_tris[pid] = tc
	return m


static func ensure_piece_meshes() -> Dictionary:
	for arr: Array in [KIT_WALL_PIECES, KIT_STUB_PIECES, ATLAS_WALLS, ATLAS_STUBS, ATLAS_FURNISH, ATLAS_MONUMENTS, COLAB_PBR_PIECES, WORLD3D_FINE_PIECES, WORLD3D_OUT_PIECES]:
		for id: String in arr:
			_mesh_for(id)
	return _piece_meshes


static func _make_crypt_stone_material(fade_top: bool, wall_darken: float) -> ShaderMaterial:
	var m := SetLibrary.set_material("library")
	SetLibrary.outside(m)
	# Remap castlestone (layer 3) -> sculpted 3D face_castle (79) and rough/fieldstone (2, 24, 27) -> sculpted face_stone (64)
	# so EVERY kit wall, plinth, buttress, corner, parapet & stub wears real sculpted 3D castle/fieldstone brick relief!
	var skin: PackedInt32Array = m.get_shader_parameter("skin")
	skin[2] = 64
	skin[3] = 79
	skin[24] = 64
	skin[27] = 64
	m.set_shader_parameter("skin", skin)
	m.shader = STONE_SHADER
	m.set_shader_parameter("stone_hue", Vector4(0.38, 0.41, 0.50, 0.92))
	m.set_shader_parameter("ambient_col", Vector3(0.048, 0.096, 0.262))
	m.set_shader_parameter("wall_darken", wall_darken)
	m.set_shader_parameter("force_layer", -1.0)
	m.set_shader_parameter("detail", 1.0)
	m.set_shader_parameter("fade_top", 1.0 if fade_top else 0.0)
	m.set_shader_parameter("void_y0", 1.96)
	m.set_shader_parameter("void_y1", 2.18)
	return m


static func floor_material() -> ShaderMaterial:
	if _floor_mat == null:
		_floor_mat = _make_crypt_stone_material(false, 1.12)
	return _floor_mat


static func medallion_material() -> ShaderMaterial:
	if _medallion_mat == null:
		_medallion_mat = _make_crypt_stone_material(false, 0.68)
		_medallion_mat.set_shader_parameter("force_layer", 79.0)
	return _medallion_mat


static func kit_wall_material() -> ShaderMaterial:
	if _kit_wall_mat == null:
		_kit_wall_mat = _make_crypt_stone_material(true, 0.50)
	return _kit_wall_mat


static func kit_stub_material() -> ShaderMaterial:
	if _kit_stub_mat == null:
		_kit_stub_mat = _make_crypt_stone_material(false, 0.54)
	return _kit_stub_mat


static func interior_arch_material() -> ShaderMaterial:
	if _arch_stone_mat == null:
		_arch_stone_mat = _make_crypt_stone_material(false, 0.72)
		# Layer 42 = library 'crypt' coursed gothic ashlar stone blocks with recessed mortar lines!
		_arch_stone_mat.set_shader_parameter("force_layer", 42.0)
	return _arch_stone_mat


static func wall_exit_material() -> ShaderMaterial:
	if _wall_exit_mat == null:
		# Exact crypt wall fade_top (1.96..2.18m) & multi-layer support (fieldstone flush wall wings + dressed crypt arch/steps!)
		_wall_exit_mat = _make_crypt_stone_material(true, 0.56)
	return _wall_exit_mat


static func arch_material() -> ShaderMaterial:
	return _pbr_atlas_material("cr_walls", 0.45, 0.85, true)


static func _pbr_atlas_material(key: String, spec_boost: float, ember_glow: float, fade_top := false) -> ShaderMaterial:
	var mkey := key + ("_fade" if fade_top else "")
	if _pbr_mats.has(mkey):
		return _pbr_mats[mkey] as ShaderMaterial
	var m := ShaderMaterial.new()
	m.shader = PBR_SHADER
	var col_p := PIECE_DIR + key + "_col.png"
	var nrm_p := PIECE_DIR + key + "_nrm.png"
	if ResourceLoader.exists(col_p):
		m.set_shader_parameter("col_tex", load(col_p))
	if ResourceLoader.exists(nrm_p):
		m.set_shader_parameter("nrm_tex", load(nrm_p))
	m.set_shader_parameter("ambient_col", Vector3(0.115, 0.185, 0.390) if key == "cr_furnish" else Vector3(0.068, 0.115, 0.265))
	m.set_shader_parameter("detail", 1.0)
	m.set_shader_parameter("spec_boost", spec_boost)
	m.set_shader_parameter("ember_glow", ember_glow)
	m.set_shader_parameter("shadow_floor", 0.14 if key == "cr_furnish" else 0.055)
	m.set_shader_parameter("fade_top", 1.0 if fade_top else 0.0)
	m.set_shader_parameter("void_y0", 1.96)
	m.set_shader_parameter("void_y1", 2.18)
	_pbr_mats[mkey] = m
	return m


static func owner_fine_material() -> ShaderMaterial:
	if _owner_fine_mat != null:
		return _owner_fine_mat
	var m := SetLibrary.set_material("models_fine")
	m.set_shader_parameter("stored", false)
	m.set_shader_parameter("painted", 0.0)
	# Non-zero room tells set_lit.gdshader street=false so underground statues/braziers/chests NEVER leak outdoor sky light!
	m.set_shader_parameter("room", Vector2(0.001, 0.0))
	_owner_fine_mat = m
	return m


static func owner_statue_material() -> ShaderMaterial:
	if _owner_statue_mat != null:
		return _owner_statue_mat
	var m := SetLibrary.set_material("models_fine")
	m.set_shader_parameter("stored", false)
	m.set_shader_parameter("painted", 0.0)
	m.set_shader_parameter("room", Vector2(0.001, 0.0))
	m.set_shader_parameter("all_stone", true)
	m.set_shader_parameter("stone_hue", Vector4(0.42, 0.45, 0.52, 0.84))
	_owner_statue_mat = m
	return m


static func owner_out_material() -> ShaderMaterial:
	if _owner_out_mat != null:
		return _owner_out_mat
	var m := SetLibrary.set_material("models_out")
	m.set_shader_parameter("stored", false)
	m.set_shader_parameter("painted", 0.0)
	m.set_shader_parameter("room", Vector2(0.001, 0.0))
	m.set_shader_parameter("all_stone", true)
	m.set_shader_parameter("stone_hue", Vector4(0.40, 0.44, 0.52, 0.80))
	_owner_out_mat = m
	return m


static func owner_iron_material() -> ShaderMaterial:
	if _owner_iron_mat != null:
		return _owner_iron_mat
	var m := SetLibrary.set_material("models_out")
	m.set_shader_parameter("stored", false)
	m.set_shader_parameter("painted", 0.0)
	m.set_shader_parameter("room", Vector2(0.001, 0.0))
	# Forged dark gothic charcoal wrought iron (kills bright warm brass glare under torchlight!)
	m.set_shader_parameter("all_stone", true)
	m.set_shader_parameter("stone_hue", Vector4(0.075, 0.082, 0.098, 0.95))
	_owner_iron_mat = m
	return m


static func material_for_piece(pid: String) -> Material:
	if pid == "cr_d2_stairs_up":
		return wall_exit_material()
	if pid == "cr_d2_stairs_down" or pid.begins_with("cr_open_arch_"):
		return interior_arch_material()
	if pid == "st_fence_iron":
		return owner_iron_material()
	if pid in KIT_WALL_PIECES:
		return kit_wall_material()
	if pid in KIT_STUB_PIECES:
		return kit_stub_material()
	if pid in ATLAS_WALLS:
		return _pbr_atlas_material("cr_walls", 0.45, 0.85, true)
	if pid in ATLAS_STUBS:
		return _pbr_atlas_material("cr_stubs", 0.35, 0.0)
	if pid == "cr_floor_medallion":
		return medallion_material()
	if pid in ATLAS_FURNISH:
		return _pbr_atlas_material("cr_furnish", 0.50, 0.85)
	if pid in ATLAS_MONUMENTS:
		return _pbr_atlas_material("cr_monuments", 0.45, 1.10)
	if pid in COLAB_PBR_PIECES:
		var glow := 1.25 if pid in ["mi_torch_wall", "cr_floor_light", "cr_lantern_wall"] else 0.0
		return _pbr_atlas_material(pid, 0.55, glow)
	if pid in ["st_statue_knight", "st_statue_scholar"]:
		return owner_statue_material()
	if pid in WORLD3D_FINE_PIECES:
		return owner_fine_material()
	if pid in WORLD3D_OUT_PIECES:
		return owner_out_material()
	return kit_wall_material()


# --- WorldLayer3D lifecycle --------------------------------------------------------------------------------------------

func setup(the_view: World3DView) -> void:
	super(the_view)
	_sync_origin()


func load_chunk(chunk: Vector2i) -> bool:
	free_chunk(chunk)
	var corner := chunk * world.chunk_size
	if not Dungeons.is_dungeon(corner):
		return true
	var lay := _crypt_layout_for(chunk)
	if lay.is_empty():
		return true
	var snap := snapshot_chunk(lay, chunk, world.chunk_size)
	var out: Array = []
	var task_id := WorkerThreadPool.add_task(func() -> void:
		out.append(build_chunk_data(snap)), false, "Crypt3D chunk")
	_jobs[chunk] = {"task_id": task_id, "out": out}
	return true


func free_chunk(chunk: Vector2i) -> void:
	if _jobs.has(chunk):
		var j: Dictionary = _jobs[chunk]
		WorkerThreadPool.wait_for_task_completion(int(j.task_id))
		_jobs.erase(chunk)
	if _nodes.has(chunk):
		var entry: Dictionary = _nodes[chunk]
		var n: Node3D = entry.node
		if is_instance_valid(n):
			n.queue_free()
		if view != null and view.grid != null:
			for lid: int in entry.get("light_ids", []):
				view.grid.remove(lid)
		_nodes.erase(chunk)


func shift(by: Vector3) -> void:
	super(by)
	if view == null or view.grid == null:
		return
	var o := Vector2(Iso3D.origin)
	for entry: Dictionary in _nodes.values():
		var ids: Array = entry.get("light_ids", [])
		var pts: Array = entry.get("light_world", [])
		for i in mini(ids.size(), pts.size()):
			view.grid.move(int(ids[i]), (pts[i] as Vector2) - o)


func is_ready(chunk: Vector2i) -> bool:
	return not _jobs.has(chunk)


func step(_delta: float) -> void:
	_sync_origin()
	var finished: Array[Vector2i] = []
	for chunk: Vector2i in _jobs:
		var j: Dictionary = _jobs[chunk]
		if WorkerThreadPool.is_task_completed(int(j.task_id)):
			WorkerThreadPool.wait_for_task_completion(int(j.task_id))
			finished.append(chunk)
			if not (j.out as Array).is_empty():
				var data: Dictionary = (j.out as Array)[0]
				var built := build_chunk_node(data)
				if built.node != null:
					var cn: Node3D = built.node
					cn.name = "CryptChunk_%d_%d" % [chunk.x, chunk.y]
					cn.position = Iso3D.at(chunk * world.chunk_size, 0.0)
					add_child(cn)
					var l_ids: Array[int] = []
					var l_world: Array[Vector2] = []
					if view != null and view.grid != null:
						var o := Vector2(Iso3D.origin)
						for wp: Vector2 in data.get("candle_lights", []):
							l_world.append(wp)
							l_ids.append(view.grid.add(wp - o, Color(2.4, 1.05, 0.24), 2.35, 0.58))
						for wp: Vector2 in data.get("torch_lights", []):
							l_world.append(wp)
							l_ids.append(view.grid.add(wp - o, Color(3.8, 1.52, 0.32), 3.4, 0.92))
						for wp: Vector2 in data.get("brazier_lights", []):
							l_world.append(wp)
							l_ids.append(view.grid.add(wp - o, Color(5.4, 2.10, 0.42), 4.1, 1.25))
					_nodes[chunk] = {"node": cn, "light_ids": l_ids, "light_world": l_world}
	for c in finished:
		_jobs.erase(c)


func finish() -> void:
	for chunk: Vector2i in _jobs.keys():
		free_chunk(chunk)
	_floor_mat = null
	_medallion_mat = null
	_kit_wall_mat = null
	_kit_stub_mat = null
	_arch_stone_mat = null
	_wall_exit_mat = null
	_pbr_mats.clear()
	_open_arch_meshes.clear()
	_stairs_up_mesh = null
	_stairs_down_mesh = null


func _sync_origin() -> void:
	if _origin == Iso3D.origin:
		return
	_origin = Iso3D.origin


func _crypt_layout_for(chunk: Vector2i) -> Dictionary:
	var n := world.chunk_size
	var origin_c := chunk * n
	for off: Vector2i in [Vector2i.ZERO, Vector2i(n - 1, 0), Vector2i(0, n - 1), Vector2i(n - 1, n - 1)]:
		var sample := origin_c + off
		if not Dungeons.is_dungeon(sample):
			continue
		var loc := Dungeons.locate(sample)
		var lay := world.generator.dungeons.level(loc["region"], loc["level"])
		if not lay.is_empty() and String(lay.get("style", "")) == "crypt":
			return lay
	return {}


# --- Thread-safe Snapshot & Worker Builder -----------------------------------------------------------------------------

## Deterministic 3-tile solid back-wall bay for the arrival room's wall-embedded Stairs Up exit.
## Picks a solid 3-cell North back wall bay closest to lay["up"] (or West back wall fallback if North has a corridor),
## so the staircase replaces 3 crypt wall tiles and ascends directly THROUGH the wall out of the dungeon!
static func up_wall_portal(lay: Dictionary) -> Dictionary:
	if not lay.has("up"):
		return {"valid": false}
	var up: Vector2i = lay["up"]
	var fc: Dictionary = lay.get("floor_cells", {})
	var rooms: Array = lay.get("rooms", [])
	var r_up := Rect2i()
	for r: Rect2i in rooms:
		if r.has_point(up):
			r_up = r
			break
	if not r_up.has_area():
		return {"valid": false}

	# Prefer North back wall (dir = (0, -1), yaw = 0.0 -> stairs face +Z into room) closest to up.x
	var best_n := Vector2i(0, 0)
	var best_n_dist := 1 << 20
	for wx in range(r_up.position.x + 1, r_up.end.x - 1):
		var wy := r_up.position.y
		var ok := true
		for dx in [-1, 0, 1]:
			if not fc.has(Vector2i(wx + dx, wy)) or fc.has(Vector2i(wx + dx, wy - 1)):
				ok = false
				break
			if not fc.has(Vector2i(wx + dx, wy + 1)):
				ok = false
				break
		if ok:
			var dist := absi(wx - up.x)
			if dist < best_n_dist:
				best_n_dist = dist
				best_n = Vector2i(wx, wy)
	if best_n_dist < (1 << 20):
		var d := Vector2i(0, -1)
		return {
			"valid": true,
			"cell": best_n,
			"dir": d,
			"yaw": 0.0,
			"cut_cells": [best_n + Vector2i(-1, 0), best_n, best_n + Vector2i(1, 0)],
		}

	# Fallback: West back wall (dir = (-1, 0), yaw = PI * 0.5 -> stairs face +X into room) closest to up.y
	var best_w := Vector2i(0, 0)
	var best_w_dist := 1 << 20
	for wy in range(r_up.position.y + 1, r_up.end.y - 1):
		var wx := r_up.position.x
		var ok := true
		for dy in [-1, 0, 1]:
			if not fc.has(Vector2i(wx, wy + dy)) or fc.has(Vector2i(wx - 1, wy + dy)):
				ok = false
				break
			if not fc.has(Vector2i(wx + 1, wy + dy)):
				ok = false
				break
		if ok:
			var dist := absi(wy - up.y)
			if dist < best_w_dist:
				best_w_dist = dist
				best_w = Vector2i(wx, wy)
	if best_w_dist < (1 << 20):
		var d := Vector2i(-1, 0)
		return {
			"valid": true,
			"cell": best_w,
			"dir": d,
			"yaw": PI * 0.5,
			"cut_cells": [best_w + Vector2i(0, -1), best_w, best_w + Vector2i(0, 1)],
		}

	return {"valid": false}


static func snapshot_chunk(lay: Dictionary, chunk: Vector2i, chunk_size: int = CHUNK) -> Dictionary:
	var rect := Rect2i(chunk * chunk_size, Vector2i(chunk_size, chunk_size))
	var fc: Dictionary = lay.get("floor_cells", {})
	var pad := 2
	var gw := chunk_size + pad * 2
	var base := rect.position - Vector2i(pad, pad)
	var floor_grid := PackedByteArray()
	floor_grid.resize(gw * gw)
	var any_floor := false
	for gz in gw:
		for gx in gw:
			if fc.has(base + Vector2i(gx, gz)):
				floor_grid[gz * gw + gx] = 1
				any_floor = true

	var edges: Array[Dictionary] = []
	for e: Dictionary in lay.get("wall_edges", []):
		if rect.has_point(e["cell"] as Vector2i):
			edges.append(e)

	var corners: Array[Dictionary] = []
	for co: Dictionary in lay.get("wall_corners", []):
		if rect.has_point(co["owner"] as Vector2i):
			corners.append(co)

	var props: Array[Dictionary] = []
	for p: Dictionary in lay.get("crypt_props", []):
		if rect.has_point(p["cell"] as Vector2i):
			props.append(p)

	var chests: Array[Dictionary] = []
	for ch: Dictionary in lay.get("chests", []):
		if rect.has_point(ch["cell"] as Vector2i):
			chests.append(ch)

	var rooms: Array[Rect2i] = []
	for r: Rect2i in lay.get("rooms", []):
		if r.grow(1).intersects(rect):
			rooms.append(r)

	var boss_room: Rect2i = lay.get("boss_room", Rect2i())
	var up_portal := up_wall_portal(lay)
	var seed_val := hash([lay.get("region", Vector2i.ZERO), int(lay.get("level", 1)), "crypt3d"])
	return {
		"chunk": chunk,
		"chunk_size": chunk_size,
		"rect": rect,
		"pad": pad,
		"gw": gw,
		"base": base,
		"floor_grid": floor_grid,
		"any_floor": any_floor,
		"edges": edges,
		"corners": corners,
		"props": props,
		"chests": chests,
		"rooms": rooms,
		"boss_room": boss_room,
		"has_up": lay.has("up") and rect.has_point(lay["up"] as Vector2i),
		"up": lay.get("up", Vector2i.ZERO),
		"up_portal": up_portal,
		"has_down": lay.has("down") and rect.has_point(lay["down"] as Vector2i),
		"down": lay.get("down", Vector2i.ZERO),
		"seed": seed_val,
	}


static func _is_formal_cell(cell: Vector2i, rooms: Array, boss_room: Rect2i) -> bool:
	if boss_room.has_area() and boss_room.grow(1).has_point(cell):
		return true
	for r: Rect2i in rooms:
		if r.size.x >= 6 and r.size.y >= 6 and r.grow(1).has_point(cell):
			return true
	return false


static func build_chunk_data(snap: Dictionary) -> Dictionary:
	var verts := PackedVector3Array()
	var norms := PackedVector3Array()
	var tangs := PackedFloat32Array()
	var colors := PackedColorArray()
	var uvs := PackedVector2Array()
	var indices := PackedInt32Array()
	var instances: Dictionary = {}
	var fx_flames: Array[Dictionary] = []
	var candle_lights: Array[Vector2] = []
	var torch_lights: Array[Vector2] = []
	var brazier_lights: Array[Vector2] = []

	var rect: Rect2i = snap.rect
	var cs: int = snap.chunk_size
	var pad: int = snap.pad
	var gw: int = snap.gw
	var fg: PackedByteArray = snap.floor_grid
	var rooms: Array = snap.rooms
	var boss_room: Rect2i = snap.boss_room
	var seed_val: int = snap.seed

	# 1. True 3D Beveled Fieldstone & Castlestone Brick Floors (built directly from library face_stone & face_castle layers!)
	#    Each cell has a recessed dark mortar bed + 3x3 staggered individual 3D raised stone bricks with 4 beveled side skirts!
	var _wall_ao := func(gx: int, gz: int) -> float:
		var solid := 0
		for dy in [-1, 0, 1]:
			for dx in [-1, 0, 1]:
				if dx == 0 and dy == 0:
					continue
				var nx := clampi(gx + dx, 0, gw - 1)
				var nz := clampi(gz + dy, 0, gw - 1)
				if fg[nz * gw + nx] == 0:
					solid += 1
		return clampf(1.0 - float(solid) * 0.055, 0.62, 1.0)

	# Determine if this chunk has a recessed Stairs Down pit so we cut a true 3D opening through the flagstones!
	var has_down_pit := bool(snap.has_down)
	var down_pit_rect := Rect2()
	if has_down_pit:
		var dc_pit: Vector2i = snap.down
		var du_pit := float(dc_pit.x - rect.position.x) + 0.5
		var dv_pit := float(dc_pit.y - rect.position.y) + 0.5
		# Exact rectangular floor cutout matching _build_stairs_down_mesh() inner shaft [-0.72..+0.72, -1.24..+0.96]!
		down_pit_rect = Rect2(du_pit - 0.72, dv_pit - 1.24, 1.44, 2.20)

	for cz in cs:
		for cx in cs:
			var gx := cx + pad
			var gz := cz + pad
			var is_f := fg[gz * gw + gx] != 0
			if is_f:
				var world_c := rect.position + Vector2i(cx, cz)
				var is_formal := _is_formal_cell(world_c, rooms, boss_room)
				var cell_ao: float = _wall_ao.call(gx, gz)
				_emit_3d_brick_floor_cell(
					verts, norms, tangs, colors, uvs, indices,
					cx, cz, world_c, is_formal, cell_ao, seed_val, fg, gw, gx, gz,
					has_down_pit, down_pit_rect
				)
			else:
				var near_back := (gx + 1 < gw and fg[gz * gw + (gx + 1)] != 0) or (gz + 1 < gw and fg[(gz + 1) * gw + gx] != 0)
				var vh := 2.16 if near_back else 0.36
				_emit_quad_tan(
					verts, norms, tangs, colors, uvs, indices,
					float(cx), float(cz), float(cx + 1), float(cz + 1), vh,
					Color(0.0, 0.0, 0.0, LAYER_VOID), Rect2(0.0, 0.0, 0.5, 0.5)
				)

	if not bool(snap.any_floor):
		return {
			"verts": verts, "norms": norms, "tangs": tangs, "colors": colors,
			"uvs": uvs, "indices": indices, "instances": instances, "fx_flames": fx_flames,
			"candle_lights": candle_lights, "torch_lights": torch_lights, "brazier_lights": brazier_lights,
		}

	# 2. True 3D Fieldstone & Castlestone Brick Walls, Plinths, Buttresses, Parapets & Cutaway Stubs!
	#    Each room uses a cohesive masonry family so adjacent wall faces & plinths align to the millimeter (ZERO slits!):
	#    - Boss Chambers: Dressed Castlestone walls + castlestone plinths + castle buttress pilasters (sculpted face_castle!)
	#    - Grand Halls & Catacombs: Rugged 191-tri 3D Fieldstone brick courses + fieldstone plinths + rhythmic castle pilasters!
	var fs_walls := ["fieldstone_wall_a", "fieldstone_wall_b", "fieldstone_wall_c", "fieldstone_wall_d"]
	var fs_plinths := ["fieldstone_plinth_a", "fieldstone_plinth_b"]
	var fs_stubs := ["fieldstone_parapet_a", "fieldstone_parapet_b", "fieldstone_stub_a", "fieldstone_stub_b"]
	var cs_walls := ["castlestone_wall_a", "castlestone_wall_b", "castlestone_wall_c", "castlestone_wall_d"]
	var cs_plinths := ["castlestone_plinth_a", "castlestone_plinth_b"]
	var cs_stubs := ["castlestone_stub_a", "castlestone_stub_b"]

	var up_portal: Dictionary = snap.get("up_portal", {"valid": false})
	var up_portal_valid := bool(up_portal.get("valid", false))
	var up_portal_dir: Vector2i = up_portal.get("dir", Vector2i.ZERO)
	var up_cut_cells: Array = up_portal.get("cut_cells", [])

	# Skip auto-wall-torches within 1 tile of the exit portal (exit portal mounts its own symmetrical flanking torches!)
	var near_up_wall_cells := {}
	if up_portal_valid:
		var pc_t: Vector2i = up_portal["cell"]
		var tan_t := Vector2i(1, 0) if up_portal_dir.y != 0 else Vector2i(0, 1)
		for dt in [-2, -1, 0, 1, 2]:
			near_up_wall_cells[pc_t + tan_t * dt] = true

	var boss_r_chk: Rect2i = snap.boss_room
	var accent_cells: Array[Vector2i] = []
	for e: Dictionary in snap.edges:
		var kind := String(e["kind"])
		var d: Vector2i = e["dir"]
		var u := float(e["u"]) - float(rect.position.x) + 0.5
		var v := float(e["v"]) - float(rect.position.y) + 0.5
		var c: Vector2i = e["cell"]
		# Replace the 3-tile back wall bay cleanly with the wall-embedded Stairs Up gothic archway exit!
		if up_portal_valid and d == up_portal_dir and (c in up_cut_cells):
			continue
		var is_tall := bool(e.get("tall", true))
		var is_boss_edge := boss_r_chk.has_area() and boss_r_chk.has_point(c)
		var is_formal := _is_formal_cell(c, rooms, boss_room)
		var dice := hash([seed_val, c, d, 101])
		# Kit pieces have sculpted front face at +Z -> align local +Z into the room (-d)!
		var in_v := Vector2(-float(d.x), -float(d.y))
		var yaw := atan2(in_v.x, in_v.y)
		var wall_pos := Vector3(u - in_v.x * 0.04, 0.0, v - in_v.y * 0.04)

		# Enforce minimum 3-cell spacing between gothic ossuary niches/grilles so they read as prized focal details, never spam!
		var too_close_accent := false
		for ac: Vector2i in accent_cells:
			if absi(ac.x - c.x) + absi(ac.y - c.y) <= 2:
				too_close_accent = true
				break

		var placed_accent := ""
		if is_tall:
			# Choose room-consistent wall kit (Boss vaults -> Castlestone; Grand Halls & Catacombs -> 191-tri Fieldstone + Castle pilasters!)
			var use_castle_wall := is_boss_edge
			var niche_pos := Vector3(u - in_v.x * 0.14, 0.0, v - in_v.y * 0.14)
			var can_accent := (not too_close_accent) and (kind != "wall_torch")
			var behind_throne_acc := is_boss_edge and absi(c.x - boss_r_chk.get_center().x) <= 1 and c.y <= boss_r_chk.position.y + 1
			if behind_throne_acc:
				can_accent = false

			if can_accent and (kind in ["wall_alcove", "wall_alcove_lit"] or posmod(dice, 100) < 11):
				# Recessed skull ossuary niche or wrought-iron portcullis grille — exact 2.20m height & flush depth with 3D brick walls!
				var acc_id := "cr_wall_niche_bones" if posmod(dice / 3, 3) != 0 else "cr_wall_grille"
				_add_inst(instances, acc_id, niche_pos, yaw, Vector3(1.02, NICHE_Y_SCALE, 0.56))
				accent_cells.append(c)
				placed_accent = "niche" if acc_id == "cr_wall_niche_bones" else "grille"
			else:
				if use_castle_wall:
					_add_inst(instances, cs_walls[posmod(dice, 4)], wall_pos, yaw, Vector3(1.0, WALL_Y_SCALE_CASTLE, 1.0))
					_add_inst(instances, cs_plinths[posmod(dice / 3, 2)], wall_pos, yaw, Vector3(1.0, WALL_Y_SCALE_CASTLE, 1.0))
				else:
					_add_inst(instances, fs_walls[posmod(dice, 4)], wall_pos, yaw, Vector3(1.0, WALL_Y_SCALE, 1.0))
					_add_inst(instances, fs_plinths[posmod(dice / 3, 2)], wall_pos, yaw, Vector3(1.0, WALL_Y_SCALE, 1.0))
				# Stout square 3D quoined masonry pilasters every 4 cells along formal halls & boss vaults (matching crypt_ref_1!)
				if is_formal and kind != "wall_torch" and not behind_throne_acc and posmod(c.x + c.y, 4) == 0:
					var pil_pos := Vector3(u + in_v.x * 0.04, 0.0, v + in_v.y * 0.04)
					_add_inst(instances, "fieldstone_corner", pil_pos, yaw, Vector3(2.8, WALL_Y_SCALE, 2.2))
					_add_inst(instances, "fieldstone_plinth_corner", pil_pos, yaw, Vector3(1.35, WALL_Y_SCALE, 1.25))
		else:
			# Low cutaway foreground rims: real 3D ruined fieldstone parapets (uneven stepped brick crown!) & castlestone stubs!
			var stub_pos := Vector3(u - in_v.x * 0.02, 0.0, v - in_v.y * 0.02)
			if is_boss_edge:
				var spid: String = cs_stubs[posmod(dice, 2)]
				var stub_h := 1.10 if kind == "stub_rubble" else (1.22 + float(posmod(dice, 3)) * 0.10)
				_add_inst(instances, spid, stub_pos, yaw, Vector3(1.0, stub_h, 1.0))
			else:
				var spid: String = fs_stubs[posmod(dice, 4)]
				var is_parapet := spid.begins_with("fieldstone_parapet")
				var stub_h := (0.76 if is_parapet else 1.12) if kind == "stub_rubble" else ((0.84 + float(posmod(dice, 3)) * 0.07) if is_parapet else (1.20 + float(posmod(dice, 3)) * 0.08))
				var y_off := 0.08 if is_parapet else 0.0
				_add_inst(instances, spid, stub_pos + Vector3(0.0, y_off, 0.0), yaw, Vector3(1.0, stub_h, 1.0))
			if kind == "stub_rubble":
				var rp := Vector2(u, v) + in_v * 0.34
				_add_inst(instances, "cr_rubble", Vector3(rp.x, 0.018, rp.y), float(posmod(dice, 8)) * 0.7, Vector3(0.84, 0.84, 0.84))

		# Wall-mounted reworked 1024px PBR Google Colab torches, shackles & floor-foot bones!
		# Strictly enforce (in_v.x + in_v.y) > 0.5 so NO torch is EVER mounted on a wall facing away from the screen!
		var behind_throne := is_boss_edge and absi(c.x - boss_r_chk.get_center().x) <= 1 and c.y <= boss_r_chk.position.y + 1
		if kind == "wall_torch" and is_tall and (in_v.x + in_v.y) > 0.5 and not behind_throne and not near_up_wall_cells.has(c):
			var tp := Vector2(u, v) + in_v * (0.04 if is_boss_edge else 0.07)
			var tsc := 0.78
			var tpos := Vector3(tp.x, 1.18, tp.y)
			_add_inst(instances, "mi_torch_wall", tpos, yaw, Vector3(tsc, tsc, tsc))
			var cup_world := tpos + Basis(Vector3.UP, yaw) * (Vector3(0.0, 0.3082, 0.2419) * tsc)
			fx_flames.append({"pos": cup_world, "power": 1.08, "coal": false})
		elif is_tall and placed_accent == "" and kind in ["wall_alcove", "wall_alcove_lit"] and posmod(dice / 5, 3) == 0:
			var sp := Vector2(u, v) + in_v * 0.24
			_add_inst(instances, "st_tomb_cross", Vector3(sp.x, 0.022, sp.y), yaw, Vector3(0.56, 0.56, 0.56))
		elif is_tall and placed_accent == "":
			var dec := posmod(dice / 7, 100)
			if dec < 7:
				var sp := Vector2(u, v) + in_v * 0.07
				_add_inst(instances, "cr_shackles", Vector3(sp.x, 0.96, sp.y), yaw, Vector3(0.82, 0.82, 0.82))
		if placed_accent == "niche" and posmod(dice / 3, 2) == 0:
			var bp := Vector2(u, v) + in_v * 0.42
			_add_inst(instances, "cr_bones", Vector3(bp.x, 0.022, bp.y), float(posmod(dice, 8)) * 0.7, Vector3(0.90, 0.90, 0.90))

	# 3. Real 3D Fieldstone & Castlestone Corner Quoins & Capped Stub Piers sealing EVERY 90-degree junction!
	for co: Dictionary in snap.corners:
		var u := float(co["u"]) - float(rect.position.x) + 0.5
		var v := float(co["v"]) - float(rect.position.y) + 0.5
		var owner_c: Vector2i = co["owner"]
		var is_boss_co := boss_r_chk.has_area() and boss_r_chk.has_point(owner_c)
		if bool(co.get("tall", false)):
			if is_boss_co:
				# castlestone_corner center is (-0.17, y, -0.18) -> shift +0.17 so it centers squarely on (u, v)!
				_add_inst(instances, "castlestone_corner", Vector3(u + 0.17, 0.0, v + 0.17), 0.0, Vector3(1.05, WALL_Y_SCALE_CASTLE, 1.05))
				_add_inst(instances, "castlestone_plinth_corner", Vector3(u, 0.0, v), 0.0, Vector3(1.05, WALL_Y_SCALE_CASTLE, 1.05))
			else:
				_add_inst(instances, "fieldstone_corner", Vector3(u, 0.0, v), 0.0, Vector3(1.55, WALL_Y_SCALE, 1.55))
				_add_inst(instances, "fieldstone_plinth_corner", Vector3(u, 0.0, v), 0.0, Vector3(1.15, WALL_Y_SCALE, 1.15))
		else:
			# fieldstone_pier / castlestone_pier center is (-0.135, y, -0.135) -> shift +0.11 so it caps the corner cleanly!
			var pier_id := "castlestone_pier" if is_boss_co else "fieldstone_pier"
			_add_inst(instances, pier_id, Vector3(u + 0.11, 0.02, v + 0.11), 0.0, Vector3(0.84, 0.54, 0.84))

	# Precompute interior archway subroom bounds so braziers are NEVER placed behind an interior archway wall!
	var subroom_occluded_info: Array[Dictionary] = []
	for r_chk: Rect2i in snap.rooms:
		var is_boss_chk := boss_room.has_area() and r_chk == boss_room
		var want_sub := (not is_boss_chk) and r_chk.size.x >= 9 and r_chk.size.y >= 9 and (
			r_chk.size.y >= 12 or posmod(hash([seed_val, r_chk.position, 55]), 10) < 5
		)
		if want_sub:
			var ix_s := 2 if r_chk.size.x <= 12 else 3
			var iy_s := 3 if r_chk.size.y >= 11 else 2
			var g_rows_s: Array[int] = _sym_grid_steps(r_chk.position.y + iy_s, r_chk.end.y - 1 - iy_s, 3)
			if g_rows_s.size() >= 2:
				subroom_occluded_info.append({
					"room": r_chk,
					"c_left": r_chk.position.x + ix_s,
					"div_y": g_rows_s[0],
				})

	var _is_behind_archway := func(c_cell: Vector2i) -> bool:
		for si: Dictionary in subroom_occluded_info:
			var sr: Rect2i = si["room"]
			if sr.has_point(c_cell):
				var cl: int = int(si["c_left"])
				var dy: int = int(si["div_y"])
				# Behind the West archway colonnade (c.x <= cl) or immediately behind the North archway divider (c.y in [dy-1..dy])
				if (c_cell.x <= cl and c_cell.y >= dy - 1) or c_cell.y == dy - 1 or c_cell.y == dy:
					return true
		return false

	# Helper: mount an existing mi_torch_wall sconce flush onto a camera-facing pillar/archway pier face ONLY!
	var _mount_pillar_torch := func(lu: float, lv: float, ly: float, yaw_t: float, tsc: float) -> void:
		var fwd := Basis(Vector3.UP, yaw_t) * Vector3(0.0, 0.0, 1.0)
		# Guarantee NO torch is EVER mounted facing away from the screen (-X or -Z)!
		if fwd.x + fwd.z <= 0.5:
			return
		var tpos := Vector3(lu, ly, lv)
		_add_inst(instances, "mi_torch_wall", tpos, yaw_t, Vector3(tsc, tsc, tsc))
		var cup_world := tpos + Basis(Vector3.UP, yaw_t) * (Vector3(0.0, 0.3082, 0.2419) * tsc)
		fx_flames.append({"pos": cup_world, "power": 1.02, "coal": false})
		var light_off := Basis(Vector3.UP, yaw_t) * Vector3(0.0, 0.0, 0.34)
		torch_lights.append(Vector2(float(rect.position.x) + lu + light_off.x, float(rect.position.y) + lv + light_off.z))

	# Helper: check if cell directly borders a CAMERA-FACING BACK WALL (North or West ONLY — never behind South/East walls!)
	var _wall_adj_dir := func(c_cell: Vector2i) -> Vector2i:
		if _is_behind_archway.call(c_cell):
			return Vector2i.ZERO
		var cgx := (c_cell.x - rect.position.x) + pad
		var cgz := (c_cell.y - rect.position.y) + pad
		for wd: Vector2i in [Vector2i(0, -1), Vector2i(-1, 0)]:
			var nx := cgx + wd.x
			var nz := cgz + wd.y
			if nx >= 0 and nz >= 0 and nx < gw and nz < gw and fg[nz * gw + nx] == 0:
				return wd
		return Vector2i.ZERO

	# Helper: every ground candle cluster gets its own warm LightGrid light source + subtle flickering micro-flame!
	var _place_lit_candle := func(lu: float, lv: float, yaw_c: float, sc: float, add_grid_light := true) -> void:
		_add_inst(instances, "cr_candle_cluster", Vector3(lu, 0.022, lv), yaw_c, Vector3(sc, sc, sc))
		fx_flames.append({"pos": Vector3(lu, 0.25 * sc, lv), "power": 0.44, "candle": true})
		if add_grid_light:
			candle_lights.append(Vector2(float(rect.position.x) + lu, float(rect.position.y) + lv))

	# 4. Every crypt prop kind (strictly track occupied_cells so ZERO props ever overlap!)
	var occupied := {}
	var pillar_cells := {}
	var placed_wall_braziers: Array[Vector2i] = []
	# Reserve clean clearance around wall-embedded Stairs Up & sunken Stairs Down (including SE camera sightline!)
	if up_portal_valid:
		var pc: Vector2i = up_portal["cell"]
		var in_d := -up_portal_dir
		var tan_d := Vector2i(1, 0) if up_portal_dir.y != 0 else Vector2i(0, 1)
		for dt in [-1, 0, 1]:
			for di in [0, 1, 2]:
				occupied[pc + tan_d * dt + in_d * di] = true
		occupied[pc + in_d * 3] = true
		occupied[pc + tan_d * 1 + in_d * 3] = true
		# Clear SE isometric sightline cells so no structural grid pillar ever stands in front of the right pedestal statue!
		occupied[pc + tan_d * 2 + in_d * 1] = true
		occupied[pc + tan_d * 2 + in_d * 2] = true
		occupied[pc + tan_d * 2 + in_d * 3] = true
	elif bool(snap.has_up):
		var uc_res: Vector2i = snap.up
		for ry in [-2, -1, 0, 1, 2]:
			for rx in [-1, 0, 1]:
				occupied[uc_res + Vector2i(rx, ry)] = true
	if bool(snap.has_down):
		var dc_res: Vector2i = snap.down
		for ry in [-2, -1, 0, 1, 2]:
			for rx in [-1, 0, 1]:
				occupied[dc_res + Vector2i(rx, ry)] = true
		occupied[dc_res + Vector2i(2, 1)] = true

	for p: Dictionary in snap.props:
		var kind := String(p["kind"])
		var c: Vector2i = p["cell"]
		if occupied.has(c):
			continue
		var u := float(p.get("u", float(c.x))) - float(rect.position.x) + 0.5
		var v := float(p.get("v", float(c.y))) - float(rect.position.y) + 0.5
		var facing := String(p.get("facing", ""))
		var yaw := PI * 0.5 if facing in ["E", "R"] else 0.0
		var dice := hash([seed_val, c, kind])

		if kind == "brazier":
			# Owner direction: ONLY place braziers along walls (never floating in the middle of the room)!
			var wdir: Vector2i = _wall_adj_dir.call(c)
			if wdir != Vector2i.ZERO:
				occupied[c] = true
				var bu := u + float(wdir.x) * 0.14
				var bv := v + float(wdir.y) * 0.14
				_add_inst(instances, "st_brazier", Vector3(bu, 0.015, bv), float(posmod(dice, 6)) * 0.6, Vector3(0.88, 0.88, 0.88))
				fx_flames.append({"pos": Vector3(bu, 0.855, bv), "power": 1.12, "brazier": true})
				placed_wall_braziers.append(c)
				brazier_lights.append(Vector2(float(rect.position.x) + bu, float(rect.position.y) + bv))
			continue

		occupied[c] = true
		match kind:
			"pillar_tall":
				pillar_cells[c] = true
				_add_inst(instances, "cr_pillar_tall", Vector3(u, 0.015, v), 0.0, Vector3(0.84, PILLAR_Y_SCALE, 0.84))
			"pillar_broken":
				pillar_cells[c] = true
				_add_inst(instances, "cr_pillar_broken", Vector3(u, 0.015, v), float(posmod(dice, 4)) * PI * 0.5, Vector3.ONE)
			"sarcophagus":
				_add_inst(instances, "cr_sarcophagus", Vector3(u, 0.015, v), yaw, Vector3(0.86, 0.88, 0.86))
				var coff := Vector2(0.56, 0.32).rotated(-yaw)
				_place_lit_candle.call(u + coff.x, v + coff.y, yaw + 0.3, 0.95, true)
			"sarcophagus_open":
				_add_inst(instances, "cr_sarcophagus_open", Vector3(u, 0.015, v), yaw, Vector3(0.86, 0.88, 0.86))
			"iron_rail":
				var gx_r := (c.x - rect.position.x) + pad
				var gz_r := (c.y - rect.position.y) + pad
				var adj_wall := (gx_r > 0 and fg[gz_r * gw + (gx_r - 1)] == 0) or (gz_r > 0 and fg[(gz_r - 1) * gw + gx_r] == 0)
				if adj_wall:
					_add_inst(instances, "cr_rubble" if posmod(dice, 2) == 0 else "cr_urns", Vector3(u, 0.018, v), float(posmod(dice, 8)) * 0.65, Vector3(0.88, 0.88, 0.88))
				else:
					_add_inst(instances, "cr_iron_rail", Vector3(u, 0.015, v), yaw, Vector3.ONE)
			"cell_bars":
				_add_inst(instances, "st_cage", Vector3(u, 0.015, v), yaw, Vector3(0.68, 0.72, 0.68))
			"candle_stand":
				_add_inst(instances, "cr_floor_light", Vector3(u, 0.015, v), 0.0, Vector3(0.76, 0.78, 0.76))
				# Candelabra already gets a strong LampKeeper light right beside it; add subtle wick flame without double-lighting
				_place_lit_candle.call(u + 0.26, v + 0.18, 0.4, 0.90, false)
			"altar":
				_add_inst(instances, "cr_altar", Vector3(u, 0.015, v), yaw, Vector3(0.88, 0.90, 0.88))
			"rubble_1", "rubble_2", "rubble_3":
				var rsc := 0.80 + float(posmod(dice, 30)) * 0.01
				_add_inst(instances, "cr_rubble", Vector3(u, 0.016, v), float(posmod(dice, 12)) * 0.52, Vector3(rsc, rsc, rsc))
			"bones_1", "bones_2":
				_add_inst(instances, "cr_bones", Vector3(u, 0.018, v), float(posmod(dice, 12)) * 0.52, Vector3.ONE)
			"cobweb":
				var cd: Vector2i = p.get("dir", Vector2i(0, -1))
				var gx_w := (c.x - rect.position.x) + pad + cd.x
				var gz_w := (c.y - rect.position.y) + pad + cd.y
				if gx_w >= 0 and gz_w >= 0 and gx_w < gw and gz_w < gw and fg[gz_w * gw + gx_w] == 0:
					var wyaw := 0.0 if cd.y < 0 else PI * 0.5
					var coff := Vector2(cd) * 0.36
					_add_inst(instances, "cr_cobweb", Vector3(u + coff.x, 0.84, v + coff.y), wyaw, Vector3(0.85, 0.85, 0.85))
			"urn":
				_add_inst(instances, "cr_urns", Vector3(u, 0.018, v), float(posmod(dice, 8)) * 0.78, Vector3.ONE)
			"chandelier_fallen":
				_add_inst(instances, "cr_chandelier_fallen", Vector3(u, 0.018, v), float(posmod(dice, 8)) * 0.78, Vector3.ONE)
			"statue":
				var spid := "st_statue_scholar" if posmod(dice, 2) == 0 else "st_statue_knight"
				_add_inst(instances, spid, Vector3(u, 0.015, v), yaw, Vector3(0.58, 0.58, 0.58))

	# 5. D2R-style Wall-Embedded Vaulted Gothic Stairs Up & Sunken Iron-Fenced Stairs Down Pit + Untouched Treasure Chests!
	if up_portal_valid and rect.has_point(up_portal["cell"] as Vector2i):
		var pc: Vector2i = up_portal["cell"]
		var pd: Vector2i = up_portal["dir"]
		var pyaw: float = float(up_portal["yaw"])
		var in_v := Vector2(-float(pd.x), -float(pd.y))
		# Exact wall_pos coordinate frame of fieldstone_wall_a so the 3.0m exit wall aligns to the millimeter!
		var eu := float(pc.x) + (0.5 * float(pd.x) if pd.x != 0 else 0.0)
		var ev := float(pc.y) + (0.5 * float(pd.y) if pd.y != 0 else 0.0)
		var wu := eu - float(rect.position.x) + 0.5
		var wv := ev - float(rect.position.y) + 0.5
		var wpos := Vector3(wu - in_v.x * 0.04, 0.0, wv - in_v.y * 0.04)
		var rot := Basis(Vector3.UP, pyaw)
		# Wall-embedded 3.0m gothic archway wall (exact 0.269m crypt wall thickness, 2.20m height & void fade!) + stairs rising through wall!
		_add_inst(instances, "cr_d2_stairs_up", wpos, pyaw, Vector3.ONE)
		# Frame left & right edges (x = +-1.50m) with real repo 3D fieldstone_corner stone quoins so it joins adjacent walls seamlessly!
		var q_l := wpos + rot * Vector3(-1.46, 0.0, 0.05)
		var q_r := wpos + rot * Vector3(1.46, 0.0, 0.05)
		_add_inst(instances, "fieldstone_corner", q_l, pyaw, Vector3(2.4, WALL_Y_SCALE, 1.8))
		_add_inst(instances, "fieldstone_corner", q_r, pyaw, Vector3(2.4, WALL_Y_SCALE, 1.8))
		# Miniature weathered stone guardian figurines seated cleanly on the front newel pedestals!
		var st_l := wpos + rot * Vector3(-0.90, 0.60, 1.21)
		var st_r := wpos + rot * Vector3(0.90, 0.60, 1.21)
		_add_inst(instances, "st_statue_scholar", st_l, pyaw + 0.18, Vector3(0.26, 0.26, 0.26))
		_add_inst(instances, "st_statue_knight", st_r, pyaw - 0.18, Vector3(0.26, 0.26, 0.26))
		# Flanking camera-facing mi_torch_wall sconces mounted flush on the 3.0m exit wall piers!
		var tl := wpos + rot * Vector3(-1.14, 1.38, 0.07)
		var tr := wpos + rot * Vector3(1.14, 1.38, 0.07)
		_mount_pillar_torch.call(tl.x, tl.z, tl.y, pyaw, 0.72)
		_mount_pillar_torch.call(tr.x, tr.z, tr.y, pyaw, 0.72)
		# Warm flanking votive candle cluster beside the front-left pedestal
		var cpos := wpos + rot * Vector3(-1.26, 0.0, 1.44)
		_place_lit_candle.call(cpos.x, cpos.z, pyaw + 0.4, 0.94, true)
	if bool(snap.has_down):
		var dc: Vector2i = snap.down
		var dx_s := float(dc.x - rect.position.x) + 0.5
		var dz_s := float(dc.y - rect.position.y) + 0.5
		# Deep sunken brick-lined stairwell pit descending North (-Z) into a dark vaulted subterranean arch!
		_add_inst(instances, "cr_d2_stairs_down", Vector3(dx_s, 0.0, dz_s), 0.0, Vector3.ONE)
		# Wrap 3 sides (North, West, East) of the stairwell curb seamlessly with dark wrought-iron st_fence_iron!
		# st_fence_iron spans 1.99m along X, height 1.81m -> exact pier-to-pier spans at scale_y = 0.44!
		_add_inst(instances, "st_fence_iron", Vector3(dx_s, 0.28, dz_s - 1.35), 0.0, Vector3(0.86, 0.44, 0.50))
		_add_inst(instances, "st_fence_iron", Vector3(dx_s - 0.85, 0.28, dz_s - 0.195), PI * 0.5, Vector3(1.16, 0.44, 0.50))
		_add_inst(instances, "st_fence_iron", Vector3(dx_s + 0.85, 0.28, dz_s - 0.195), PI * 0.5, Vector3(1.16, 0.44, 0.50))
		# 4 carved stone corner finial piers centered squarely on all 4 parapet corners (existing castlestone_pier!)
		for pc_off: Vector2 in [Vector2(-0.85, -1.35), Vector2(0.85, -1.35), Vector2(-0.85, 0.96), Vector2(0.85, 0.96)]:
			_add_inst(instances, "castlestone_pier", Vector3(dx_s + pc_off.x + 0.09, 0.02, dz_s + pc_off.y + 0.09), 0.0, Vector3(0.66, 0.80, 0.66))
		# Warm flanking votive candle glow spilling right down the descending stone steps into the dark sunken shaft!
		_place_lit_candle.call(dx_s - 1.15, dz_s + 1.06, 0.3, 0.94, true)
	for ch: Dictionary in snap.chests:
		var cc: Vector2i = ch["cell"]
		occupied[cc] = true
		var scale_c := 0.90 if bool(ch.get("boss", false)) else 0.78
		_add_inst(instances, "st_chest", Vector3(float(cc.x - rect.position.x) + 0.5, 0.020, float(cc.y - rect.position.y) + 0.5), 0.25, Vector3(scale_c, scale_c, scale_c))

	# 6. Structural Grid Colonnades, Interior Archway Rooms-Within-Rooms & Grand Hall / Boss Centerpieces!
	for ri in snap.rooms.size():
		var r: Rect2i = snap.rooms[ri]
		var ctr := r.get_center()
		var is_boss := boss_room.has_area() and r == boss_room

		# 6a. Complete a clean, symmetrical load-bearing structural pillar grid in every large room (>= 8x8)
		#     so pillars always support the vaulted crypt ceiling logically (never scattered randomly!).
		if r.size.x >= 8 and r.size.y >= 8:
			var p0 := r.position
			var p1 := r.end - Vector2i.ONE
			var ix := 2 if r.size.x <= 12 else 3
			var iy := 3 if r.size.y >= 11 else 2
			var g_cols: Array[int] = [p0.x + ix, p1.x - ix]
			var g_rows: Array[int] = _sym_grid_steps(p0.y + iy, p1.y - iy, 3)
			for py: int in g_rows:
				for px: int in g_cols:
					var gp := Vector2i(px, py)
					if not rect.has_point(gp) or occupied.has(gp):
						continue
					var ggx := (gp.x - rect.position.x) + pad
					var ggz := (gp.y - rect.position.y) + pad
					if ggx >= 0 and ggz >= 0 and ggx < gw and ggz < gw and fg[ggz * gw + ggx] != 0:
						occupied[gp] = true
						pillar_cells[gp] = true
						var pu := float(gp.x - rect.position.x) + 0.5
						var pv := float(gp.y - rect.position.y) + 0.5
						_add_inst(instances, "cr_pillar_tall", Vector3(pu, 0.015, pv), 0.0, Vector3(0.84, PILLAR_Y_SCALE, 0.84))

			# Mount existing mi_torch_wall sconces on selected structural grid pillars (flanking nave & boss columns!)
			# Pick rhythmic opposite pillars so warm torchlight pools contrast dramatically against cool indigo shadows!
			for ri_row in g_rows.size():
				for ci_col in g_cols.size():
					var gp := Vector2i(g_cols[ci_col], g_rows[ri_row])
					if not rect.has_point(gp) or not pillar_cells.has(gp):
						continue
					# Alternate rows/sides (in boss room light the mid-flank nave pillars; in regular halls light every other grid column!)
					var pick_torch := ((ri_row + ci_col) % 2 == 1)
					if is_boss and ri_row == 0:
						pick_torch = false  # Boss back wall already has blazing wall braziers flanking the throne!
					if pick_torch:
						var pu := float(gp.x - rect.position.x) + 0.5
						var pv := float(gp.y - rect.position.y) + 0.5
						# Mount flush on camera-facing +Z face (or +X on left-flank columns) at natural 1.24m height!
						var face_east := (ci_col == 0 and ri_row % 2 == 1)
						if face_east:
							_mount_pillar_torch.call(pu + 0.18, pv, 1.24, PI * 0.5, 0.72)
						else:
							_mount_pillar_torch.call(pu, pv + 0.18, 1.24, 0.0, 0.72)

			# 6b. Rooms-within-larger-rooms with continuous narrow gothic archway arcade walls (NON-BOSS rooms only!):
			#     Strictly skipped in boss chambers (not is_boss); appears in ~50% of large crypt halls (>= 9x9),
			#     forming an airy cloister arcade of repeating narrow pointed gothic arches & skinny stone piers!
			var want_inner := (not is_boss) and r.size.x >= 9 and r.size.y >= 9 and (
				r.size.y >= 12 or posmod(hash([seed_val, r.position, 55]), 10) < 5
			)
			if want_inner and g_rows.size() >= 2 and g_cols.size() >= 2:
				var div_y: int = g_rows[0]
				var c_left: int = g_cols[0]
				var c_right: int = g_cols[g_cols.size() - 1]
				# Keep arcade running continuously between the left & right structural grid columns with skinny arcade piers!
				var h_piers: Array[int] = [c_left, c_right]

				# Continuous multi-arch gothic cloister screens spanning wall -> pier -> pier -> wall!
				var h_stops: Array[float] = [float(p0.x) - 0.04]
				for px: int in h_piers:
					h_stops.append(float(px) + 0.5)
				h_stops.append(float(p1.x) + 1.04)
				for si in range(h_stops.size() - 1):
					var x_a: float = h_stops[si]
					var x_b: float = h_stops[si + 1]
					var span_w := x_b - x_a
					var mid_cx := int(floorf((x_a + x_b) * 0.5))
					if span_w >= 1.2 and rect.has_point(Vector2i(mid_cx, div_y)):
						var key := "cr_open_arch_%d" % int(round(span_w * 100.0))
						var ax := (x_a + x_b) * 0.5 - float(rect.position.x)
						var az := float(div_y - rect.position.y) + 0.5
						_add_inst(instances, key, Vector3(ax, 0.0, az), 0.0, Vector3.ONE)
						# Mount existing mi_torch_wall sconces on selected skinny arcade piers along the central cloister span!
						if span_w >= 4.0:
							var clear_s := maxf(span_w - 0.32, 0.90)
							var n_a := maxi(1, int(round(clear_s / 1.24)))
							var bw := clear_s / float(n_a)
							for pi_idx in [1, n_a - 1]:
								if pi_idx > 0 and pi_idx < n_a:
									var pier_x := ax - span_w * 0.5 + 0.16 + float(pi_idx) * bw
									_mount_pillar_torch.call(pier_x, az + 0.15, 1.18, 0.0, 0.70)

				# Continuous multi-arch gothic arcade along the WEST colonnade (c_left) between consecutive grid rows!
				for k in range(g_rows.size() - 1):
					var y_a := float(g_rows[k]) + 0.5
					var y_b := float(g_rows[k + 1]) + 0.5
					var span_d := y_b - y_a
					var mid_cz := int(floorf((y_a + y_b) * 0.5))
					if span_d >= 1.2 and rect.has_point(Vector2i(c_left, mid_cz)):
						var key := "cr_open_arch_%d" % int(round(span_d * 100.0))
						var ax := float(c_left - rect.position.x) + 0.5
						var az := (y_a + y_b) * 0.5 - float(rect.position.y)
						_add_inst(instances, key, Vector3(ax, 0.0, az), PI * 0.5, Vector3.ONE)
						if k == 0 and span_d >= 2.2:
							# Mount a wall torch on the center skinny pier of the west arcade facing +X into the main nave!
							_mount_pillar_torch.call(ax + 0.15, az, 1.18, PI * 0.5, 0.70)

		if rect.has_point(ctr) and r.size.x >= 6 and r.size.y >= 6 and not occupied.has(ctr):
			var mu := float(ctr.x - rect.position.x) + 0.5
			var mv := float(ctr.y - rect.position.y) + 0.5
			var msc := 1.25 if is_boss else 0.98
			_add_inst(instances, "cr_floor_medallion", Vector3(mu, 0.028, mv), 0.0, Vector3(msc, 1.0, msc))
			# Single genuinely lit votive candle cluster flanking the carved ritual medallion!
			_place_lit_candle.call(mu + 0.72 * msc, mv - 0.58 * msc, 0.35, 0.95, true)

		if not is_boss and r.size.x >= 6 and r.size.y >= 6:
			# Ensure large non-boss halls have a dramatic wall-side brazier tucked cleanly along the back/west stone wall!
			var has_room_brazier := false
			for bc: Vector2i in placed_wall_braziers:
				if r.has_point(bc):
					has_room_brazier = true
					break
			if not has_room_brazier:
				# Prefer open, unobstructed North back wall positions (never tucked behind West/South/East or archway walls!)
				for wc: Vector2i in [Vector2i(ctr.x, r.position.y), Vector2i(r.position.x + 4, r.position.y), Vector2i(r.position.x + 6, r.position.y), Vector2i(r.position.x, ctr.y)]:
					if rect.has_point(wc) and r.has_point(wc) and not occupied.has(wc):
						var wdir: Vector2i = _wall_adj_dir.call(wc)
						if wdir != Vector2i.ZERO:
							occupied[wc] = true
							var bu := float(wc.x - rect.position.x) + 0.5 + float(wdir.x) * 0.14
							var bv := float(wc.y - rect.position.y) + 0.5 + float(wdir.y) * 0.14
							_add_inst(instances, "st_brazier", Vector3(bu, 0.015, bv), 0.35, Vector3(0.88, 0.88, 0.88))
							fx_flames.append({"pos": Vector3(bu, 0.855, bv), "power": 1.12, "brazier": true})
							placed_wall_braziers.append(wc)
							brazier_lights.append(Vector2(float(rect.position.x) + bu, float(rect.position.y) + bv))
							break
			var urn_c := Vector2i(r.position.x, r.position.y)
			if rect.has_point(urn_c) and not occupied.has(urn_c):
				occupied[urn_c] = true
				_add_inst(instances, "cr_urns", Vector3(float(urn_c.x - rect.position.x) + 0.38, 0.020, float(urn_c.y - rect.position.y) + 0.38), 0.4, Vector3.ONE)
			var grate_c := Vector2i(ctr.x, r.position.y + 1)
			if rect.has_point(grate_c) and grate_c != ctr and not occupied.has(grate_c):
				occupied[grate_c] = true
				_add_inst(instances, "cr_floor_grate", Vector3(float(grate_c.x - rect.position.x) + 0.5, 0.022, float(grate_c.y - rect.position.y) + 0.5), 0.0, Vector3(0.94, 1.0, 0.94))
			if posmod(hash([seed_val, r.position]), 3) == 0:
				var ch_c := Vector2i(r.end.x - 2, ctr.y)
				if rect.has_point(ch_c) and ch_c != ctr and not occupied.has(ch_c):
					occupied[ch_c] = true
					_add_inst(instances, "cr_chandelier_fallen", Vector3(float(ch_c.x - rect.position.x) + 0.5, 0.020, float(ch_c.y - rect.position.y) + 0.5), 0.6, Vector3(0.88, 0.88, 0.88))
			if r.size.x >= 8 and r.size.y >= 8:
				for st_c: Vector2i in [Vector2i(r.position.x + 2, r.position.y), Vector2i(r.position.x + 1, r.position.y), Vector2i(r.position.x, r.position.y + 2)]:
					if rect.has_point(st_c) and r.has_point(st_c) and not occupied.has(st_c):
						occupied[st_c] = true
						var st_u := float(st_c.x - rect.position.x) + 0.5
						var st_v := float(st_c.y - rect.position.y) + 0.44
						_add_inst(instances, "st_statue_scholar", Vector3(st_u, 0.018, st_v), 0.0, Vector3(0.58, 0.58, 0.58))
						_place_lit_candle.call(st_u + 0.42, st_v + 0.24, 0.5, 0.92, true)
						break

		if is_boss:
			var th_c := Vector2i(ctr.x, r.position.y + 1)
			if rect.has_point(th_c) and not occupied.has(th_c):
				occupied[th_c] = true
				var tu := float(th_c.x - rect.position.x) + 0.5
				var tv := float(th_c.y - rect.position.y) + 0.25
				_add_inst(instances, "cr_throne", Vector3(tu, 0.018, tv), 0.0, Vector3(0.94, 0.96, 0.94))
			# Place blazing boss braziers strictly ALONG the back north castlestone wall flanking the throne!
			for b_side: int in [-2, 2]:
				var bc := Vector2i(ctr.x + b_side, r.position.y)
				if rect.has_point(bc) and r.has_point(bc) and not occupied.has(bc):
					var wdir: Vector2i = _wall_adj_dir.call(bc)
					if wdir != Vector2i.ZERO:
						occupied[bc] = true
						var bu := float(bc.x - rect.position.x) + 0.5 + float(wdir.x) * 0.14
						var bv := float(bc.y - rect.position.y) + 0.5 + float(wdir.y) * 0.14
						_add_inst(instances, "st_brazier", Vector3(bu, 0.015, bv), 0.4 * float(b_side), Vector3(0.88, 0.88, 0.88))
						fx_flames.append({"pos": Vector3(bu, 0.855, bv), "power": 1.15, "brazier": true})
						placed_wall_braziers.append(bc)
						brazier_lights.append(Vector2(float(rect.position.x) + bu, float(rect.position.y) + bv))
			for side: int in [-2, 2]:
				for dy: int in [1, 2, 0]:
					var st_c := Vector2i(ctr.x + side, r.position.y + dy)
					if rect.has_point(st_c) and r.has_point(st_c) and not occupied.has(st_c):
						occupied[st_c] = true
						var gpid := "st_statue_knight" if side < 0 else "st_statue_scholar"
						_add_inst(instances, gpid, Vector3(float(st_c.x - rect.position.x) + 0.5, 0.018, float(st_c.y - rect.position.y) + 0.45), 0.0, Vector3(0.58, 0.58, 0.58))
						break
			for gr_off: Vector2i in [Vector2i(-2, 0), Vector2i(2, 0), Vector2i(0, 2)]:
				var gc := ctr + gr_off
				if rect.has_point(gc) and r.has_point(gc) and not occupied.has(gc):
					occupied[gc] = true
					_add_inst(instances, "cr_floor_grate", Vector3(float(gc.x - rect.position.x) + 0.5, 0.022, float(gc.y - rect.position.y) + 0.5), 0.0, Vector3(0.90, 1.0, 0.90))

	return {
		"verts": verts,
		"norms": norms,
		"tangs": tangs,
		"colors": colors,
		"uvs": uvs,
		"indices": indices,
		"instances": instances,
		"fx_flames": fx_flames,
		"candle_lights": candle_lights,
		"torch_lights": torch_lights,
		"brazier_lights": brazier_lights,
	}


static func _sym_grid_steps(lo: int, hi: int, stride: int) -> Array[int]:
	var out: Array[int] = []
	if hi < lo:
		return out
	var span := hi - lo
	if span < stride:
		out.append(int((lo + hi) / 2))
		return out
	var count := maxi(2, int(round(float(span) / float(stride))) + 1)
	for i in count:
		var v := lo + int(round(float(span * i) / float(count - 1)))
		if out.is_empty() or out[out.size() - 1] != v:
			out.append(v)
	return out


## Builds true 3D interlocking medieval flagstone & castle/fieldstone brick floors directly from sculpted
## library face_stone (64) & face_castle (79)!
## Uses a seamless 2x2-cell (2m x 2m) multi-slab interlocking masonry layout so individual flagstones & castle bricks
## freely cross integer cell boundaries (zero periodic 1m mortar grid lines!), clipped cleanly at solid walls.
static func _emit_3d_brick_floor_cell(
	verts: PackedVector3Array, norms: PackedVector3Array, tangs: PackedFloat32Array,
	colors: PackedColorArray, uvs: PackedVector2Array, indices: PackedInt32Array,
	cx: int, cz: int, world_c: Vector2i, is_formal: bool, cell_ao: float, seed_val: int,
	fg: PackedByteArray, gw: int, gx: int, gz: int,
	has_pit := false, pit_rect := Rect2()
) -> void:
	const GAP := 0.022
	const BEV := 0.014
	const Y_MORTAR := 0.004
	const SPAN := 2.0

	# Cut out the recessed dark mortar bed & floor slabs inside the sunken Stairs Down pit so you see down the shaft!
	var cell_r := Rect2(float(cx), float(cz), 1.0, 1.0)
	if has_pit and pit_rect.encloses(cell_r):
		return

	# Dark recessed mortar bed underneath the 3D stone slabs & bricks — split around pit_rect so ZERO black holes ever appear!
	var mortar_c := Color(0.085 * cell_ao, 0.090 * cell_ao, 0.110 * cell_ao, LAYER_FIELDSTONE)
	if not (has_pit and pit_rect.intersects(cell_r)):
		_emit_quad_tan(
			verts, norms, tangs, colors, uvs, indices,
			float(cx), float(cz), float(cx + 1), float(cz + 1), Y_MORTAR,
			mortar_c, Rect2(float(world_c.x) * 0.25, float(world_c.y) * 0.25, 0.5, 0.5)
		)
	else:
		# Emit up to 4 watertight exterior mortar strips around pit_rect inside this cell!
		var mx0 := float(cx)
		var mx1 := float(cx + 1)
		var mz0 := float(cz)
		var mz1 := float(cz + 1)
		var px0 := clampf(pit_rect.position.x, mx0, mx1)
		var px1 := clampf(pit_rect.end.x, mx0, mx1)
		var pz0 := clampf(pit_rect.position.y, mz0, mz1)
		var pz1 := clampf(pit_rect.end.y, mz0, mz1)
		var m_uv := Rect2(float(world_c.x) * 0.25, float(world_c.y) * 0.25, 0.5, 0.5)
		if pz0 > mz0 + 0.005:
			_emit_quad_tan(verts, norms, tangs, colors, uvs, indices, mx0, mz0, mx1, pz0, Y_MORTAR, mortar_c, m_uv)
		if mz1 > pz1 + 0.005:
			_emit_quad_tan(verts, norms, tangs, colors, uvs, indices, mx0, pz1, mx1, mz1, Y_MORTAR, mortar_c, m_uv)
		if px0 > mx0 + 0.005 and pz1 > pz0 + 0.005:
			_emit_quad_tan(verts, norms, tangs, colors, uvs, indices, mx0, pz0, px0, pz1, Y_MORTAR, mortar_c, m_uv)
		if mx1 > px1 + 0.005 and pz1 > pz0 + 0.005:
			_emit_quad_tan(verts, norms, tangs, colors, uvs, indices, px1, pz0, mx1, pz1, Y_MORTAR, mortar_c, m_uv)

	# 2x2-cell (2.0m x 2.0m) interlocking medieval cathedral stone paving patterns!
	# Slabs straddle the internal x=1.0 and z=1.0 lines freely; each slab is emitted ONCE by the cell holding its center!
	var bx := floori(float(world_c.x) / 2.0)
	var bz := floori(float(world_c.y) / 2.0)
	var sub_x := posmod(world_c.x, 2)
	var sub_z := posmod(world_c.y, 2)
	var bhash := posmod(hash([bx, bz, seed_val, 911]), 10007)
	var pat := posmod(bhash, 4)
	var slabs: Array = []
	match pat:
		0:
			# Grand interlocking cathedral flagstones (2.0m x 2.0m: large 0.88x0.76 slabs + medium ashlar + cobble inserts!)
			slabs = [
				Rect2(0.00, 0.00, 0.86, 0.72),
				Rect2(0.86, 0.00, 0.62, 0.54),
				Rect2(1.48, 0.00, 0.52, 0.84),
				Rect2(0.00, 0.72, 0.54, 0.64),
				Rect2(0.54, 0.72, 0.32, 0.64),
				Rect2(0.86, 0.54, 0.62, 0.76),
				Rect2(1.48, 0.84, 0.52, 0.46),
				Rect2(0.00, 1.36, 0.74, 0.64),
				Rect2(0.74, 1.30, 0.74, 0.70),
				Rect2(1.48, 1.30, 0.52, 0.70),
			]
		1:
			# Cross-bonded castle ashlar & long slabs (breaks both X and Z periodicity across cell seams!)
			slabs = [
				Rect2(0.00, 0.00, 0.62, 0.88),
				Rect2(0.62, 0.00, 0.82, 0.56),
				Rect2(1.44, 0.00, 0.56, 0.56),
				Rect2(0.62, 0.56, 0.54, 0.68),
				Rect2(1.16, 0.56, 0.84, 0.74),
				Rect2(0.00, 0.88, 0.62, 0.48),
				Rect2(0.00, 1.36, 0.92, 0.64),
				Rect2(0.92, 1.24, 0.56, 0.76),
				Rect2(1.48, 1.30, 0.52, 0.70),
			]
		2:
			# Ancient broken crypt paving (giant hero stone surrounded by staggered castle & fieldstone courses!)
			slabs = [
				Rect2(0.00, 0.00, 0.54, 0.58),
				Rect2(0.54, 0.00, 0.84, 0.62),
				Rect2(1.38, 0.00, 0.62, 0.78),
				Rect2(0.00, 0.58, 0.54, 0.82),
				Rect2(0.54, 0.62, 0.84, 0.80),
				Rect2(1.38, 0.78, 0.62, 0.64),
				Rect2(0.00, 1.40, 0.68, 0.60),
				Rect2(0.68, 1.42, 0.62, 0.58),
				Rect2(1.30, 1.42, 0.70, 0.58),
			]
		_:
			# Staggered multi-width running-bond stones (varying course heights 0.52, 0.68, 0.44, 0.36!)
			slabs = [
				Rect2(0.00, 0.00, 0.76, 0.54),
				Rect2(0.76, 0.00, 0.68, 0.54),
				Rect2(1.44, 0.00, 0.56, 0.54),
				Rect2(0.00, 0.54, 0.48, 0.68),
				Rect2(0.48, 0.54, 0.86, 0.68),
				Rect2(1.34, 0.54, 0.66, 0.68),
				Rect2(0.00, 1.22, 0.88, 0.78),
				Rect2(0.88, 1.22, 0.58, 0.42),
				Rect2(0.88, 1.64, 0.58, 0.36),
				Rect2(1.46, 1.22, 0.54, 0.78),
			]

	# 8 dihedral orientations (flip X, flip Z, transpose X/Z) per 2x2 block -> 32 completely distinct interlocking stone layouts!
	var flip_x := (bhash / 4) % 2 == 1
	var flip_z := (bhash / 8) % 2 == 1
	var swap_xz := (bhash / 16) % 2 == 1

	# Check neighbor floor availability so slabs NEVER overhang into solid wall cells!
	var open_w := gx > 0 and fg[gz * gw + (gx - 1)] != 0
	var open_e := gx + 1 < gw and fg[gz * gw + (gx + 1)] != 0
	var open_n := gz > 0 and fg[(gz - 1) * gw + gx] != 0
	var open_s := gz + 1 < gw and fg[(gz + 1) * gw + gx] != 0
	var clip_x0 := float(cx) - (1.0 if open_w else 0.0)
	var clip_x1 := float(cx + 1) + (1.0 if open_e else 0.0)
	var clip_z0 := float(cz) - (1.0 if open_n else 0.0)
	var clip_z1 := float(cz + 1) + (1.0 if open_s else 0.0)
	var base_x := float(cx - sub_x)
	var base_z := float(cz - sub_z)

	for si in slabs.size():
		var sr: Rect2 = slabs[si]
		var a0 := sr.position.x
		var a1 := sr.end.x
		var b0 := sr.position.y
		var b1 := sr.end.y
		if flip_x:
			var t0 := 2.0 - a1; a1 = 2.0 - a0; a0 = t0
		if flip_z:
			var t0 := 2.0 - b1; b1 = 2.0 - b0; b0 = t0
		if swap_xz:
			var tx0 := a0; var tx1 := a1; a0 = b0; a1 = b1; b0 = tx0; b1 = tx1

		# Emit slab ONCE from the sub-cell containing its center (ensures exact 1:1 ownership across chunk borders too!)
		var mid_x := (a0 + a1) * 0.5
		var mid_z := (b0 + b1) * 0.5
		if int(floorf(mid_x)) != sub_x or int(floorf(mid_z)) != sub_z:
			continue

		var luck := posmod(hash([bx, bz, si, seed_val]), 10007)
		var x0 := maxf(base_x + a0 + GAP * 0.5, clip_x0 + GAP * 0.5)
		var x1 := minf(base_x + a1 - GAP * 0.5, clip_x1 - GAP * 0.5)
		var z0 := maxf(base_z + b0 + GAP * 0.5, clip_z0 + GAP * 0.5)
		var z1 := minf(base_z + b1 - GAP * 0.5, clip_z1 - GAP * 0.5)
		if x1 - x0 < 0.08 or z1 - z0 < 0.08:
			continue
		# Split any flagstone overlapping pit_rect into watertight exterior sub-slabs right up to the stone curb!
		var sub_rects: Array[Rect2] = []
		var full_r := Rect2(x0, z0, x1 - x0, z1 - z0)
		if has_pit and pit_rect.intersects(full_r):
			var cpx0 := clampf(pit_rect.position.x, x0, x1)
			var cpx1 := clampf(pit_rect.end.x, x0, x1)
			var cpz0 := clampf(pit_rect.position.y, z0, z1)
			var cpz1 := clampf(pit_rect.end.y, z0, z1)
			if cpz0 - z0 >= 0.08:
				sub_rects.append(Rect2(x0, z0, x1 - x0, cpz0 - z0))
			if z1 - cpz1 >= 0.08:
				sub_rects.append(Rect2(x0, cpz1, x1 - x0, z1 - cpz1))
			if cpx0 - x0 >= 0.08 and cpz1 - cpz0 >= 0.08:
				sub_rects.append(Rect2(x0, cpz0, cpx0 - x0, cpz1 - cpz0))
			if x1 - cpx1 >= 0.08 and cpz1 - cpz0 >= 0.08:
				sub_rects.append(Rect2(cpx1, cpz0, x1 - cpx1, cpz1 - cpz0))
		else:
			sub_rects.append(full_r)

		var use_castle := (luck % 10 < 7) if is_formal else (luck % 10 < 4)
		var layer_a := LAYER_CASTLE if use_castle else LAYER_FIELDSTONE
		# Rich per-stone value variety (0.26..0.58) matching weathered ancient gothic flagstones!
		var tone := (0.26 + 0.28 * float(luck % 101) / 100.0) * cell_ao
		if luck % 8 == 0:
			tone *= 0.74
		elif luck % 7 == 0:
			tone *= 1.15
		var col_top := Color(tone * 0.95, tone * 0.99, tone * 1.06, layer_a)
		var col_side := Color(tone * 0.54, tone * 0.58, tone * 0.66, layer_a)
		var y_top := 0.013 + float(luck % 11) * 0.0010

		for cur_r: Rect2 in sub_rects:
			var sx0 := cur_r.position.x
			var sz0 := cur_r.position.y
			var sx1 := cur_r.end.x
			var sz1 := cur_r.end.y
			var u0 := float(luck % 37) * 0.027
			var v0 := float((luck / 7) % 31) * 0.032
			var du := (sx1 - sx0) / SPAN
			var dv := (sz1 - sz0) / SPAN

			var bx0 := minf(sx0 + BEV, (sx0 + sx1) * 0.5)
			var bx1 := maxf(sx1 - BEV, (sx0 + sx1) * 0.5)
			var bz0 := minf(sz0 + BEV, (sz0 + sz1) * 0.5)
			var bz1 := maxf(sz1 - BEV, (sz0 + sz1) * 0.5)

			_emit_quad_tan(
				verts, norms, tangs, colors, uvs, indices,
				bx0, bz0, bx1, bz1, y_top, col_top, Rect2(u0, v0, du, dv)
			)
			_emit_bevel_strip(
				verts, norms, tangs, colors, uvs, indices,
				Vector3(bx0, y_top, bz1), Vector3(bx1, y_top, bz1),
				Vector3(sx1, Y_MORTAR, sz1), Vector3(sx0, Y_MORTAR, sz1),
				Vector3(0.0, 0.52, 0.854).normalized(), Vector4(1.0, 0.0, 0.0, 1.0),
				col_side, u0, v0 + dv, du
			)
			_emit_bevel_strip(
				verts, norms, tangs, colors, uvs, indices,
				Vector3(bx1, y_top, bz0), Vector3(bx1, y_top, bz1),
				Vector3(sx1, Y_MORTAR, sz1), Vector3(sx1, Y_MORTAR, sz0),
				Vector3(0.854, 0.52, 0.0).normalized(), Vector4(0.0, 0.0, 1.0, 1.0),
				col_side, u0 + du, v0, dv
			)
			_emit_bevel_strip(
				verts, norms, tangs, colors, uvs, indices,
				Vector3(bx1, y_top, bz0), Vector3(bx0, y_top, bz0),
				Vector3(sx0, Y_MORTAR, sz0), Vector3(sx1, Y_MORTAR, sz0),
				Vector3(0.0, 0.52, -0.854).normalized(), Vector4(-1.0, 0.0, 0.0, 1.0),
				col_side, u0, v0, du
			)
			_emit_bevel_strip(
				verts, norms, tangs, colors, uvs, indices,
				Vector3(bx0, y_top, bz1), Vector3(bx0, y_top, bz0),
				Vector3(sx0, Y_MORTAR, sz0), Vector3(sx0, Y_MORTAR, sz1),
				Vector3(-0.854, 0.52, 0.0).normalized(), Vector4(0.0, 0.0, -1.0, 1.0),
				col_side, u0, v0, dv
			)


static func build_chunk_node(data: Dictionary) -> Dictionary:
	var verts: PackedVector3Array = data.verts
	var instances: Dictionary = data.get("instances", {})
	var fx_flames: Array = data.get("fx_flames", [])
	if verts.is_empty() and instances.is_empty():
		return {"node": null, "tris": 0, "draw_calls": 0}

	var root := Node3D.new()
	var total_tris := 0
	var draw_calls := 0

	if not verts.is_empty():
		var arrays := []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = verts
		arrays[Mesh.ARRAY_NORMAL] = data.norms
		arrays[Mesh.ARRAY_TANGENT] = data.tangs
		arrays[Mesh.ARRAY_COLOR] = data.colors
		arrays[Mesh.ARRAY_TEX_UV] = data.uvs
		arrays[Mesh.ARRAY_INDEX] = data.indices
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		var mi := MeshInstance3D.new()
		mi.name = "CryptBrickFloorAndVoid"
		mi.mesh = mesh
		mi.material_override = floor_material()
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(mi)
		total_tris += (data.indices as PackedInt32Array).size() / 3
		draw_calls += 1

	for pid: String in instances:
		var xfs: Array = instances[pid]
		var pm := _mesh_for(pid)
		if xfs.is_empty() or pm == null:
			continue
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = pm
		mm.instance_count = xfs.size()
		for i in xfs.size():
			mm.set_instance_transform(i, xfs[i] as Transform3D)
		var mmi := MultiMeshInstance3D.new()
		mmi.name = "MM_" + pid
		mmi.multimesh = mm
		mmi.material_override = material_for_piece(pid)
		mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(mmi)
		total_tris += int(_piece_tris.get(pid, 0)) * xfs.size()
		draw_calls += 1

	for fl: Dictionary in fx_flames:
		var fpos: Vector3 = fl["pos"] as Vector3
		var pwr: float = float(fl.get("power", 1.0))
		var is_brazier := bool(fl.get("brazier", false))
		var is_candle := bool(fl.get("candle", false))
		if is_candle:
			var cnode := Fx3D.make("flame", fpos, 0.058)
			Fx3D.shine(cnode, 0.72)
			root.add_child(cnode)
			continue
		var fsize := (0.20 if is_brazier else 0.125) * clampf(pwr, 0.75, 1.15)
		var fnode := Fx3D.make("flame", fpos - Vector3(0.0, fsize * 0.28, 0.0), fsize)
		Fx3D.shine(fnode, clampf(pwr * 0.78, 0.65, 0.94))
		root.add_child(fnode)
		var spk := Fx3D.make("sparks", fpos + Vector3(0.0, 0.05, 0.0), (0.72 if is_brazier else 0.52) * pwr)
		Fx3D.shine(spk, clampf(pwr * 0.85, 0.6, 1.0))
		root.add_child(spk)

	return {"node": root, "tris": total_tris, "draw_calls": draw_calls}


static func _add_inst(instances: Dictionary, pid: String, pos: Vector3, yaw: float, scale_v: Vector3) -> void:
	if not instances.has(pid):
		instances[pid] = []
	var b := Basis(Vector3.UP, yaw) * Basis.from_scale(scale_v)
	(instances[pid] as Array).append(Transform3D(b, pos))


static func _emit_quad_tan(
	verts: PackedVector3Array, norms: PackedVector3Array, tangs: PackedFloat32Array,
	colors: PackedColorArray, uvs: PackedVector2Array, indices: PackedInt32Array,
	x0: float, z0: float, x1: float, z1: float, y: float, col: Color, uv_r: Rect2
) -> void:
	var bi := verts.size()
	verts.append_array([Vector3(x0, y, z0), Vector3(x1, y, z0), Vector3(x1, y, z1), Vector3(x0, y, z1)])
	uvs.append_array([
		Vector2(uv_r.position.x, uv_r.end.y),
		Vector2(uv_r.end.x, uv_r.end.y),
		Vector2(uv_r.end.x, uv_r.position.y),
		Vector2(uv_r.position.x, uv_r.position.y),
	])
	for _k in 4:
		norms.append(Vector3.UP)
		tangs.append_array([1.0, 0.0, 0.0, 1.0])
		colors.append(col)
	indices.append_array([bi, bi + 1, bi + 2, bi, bi + 2, bi + 3])


static func _emit_bevel_strip(
	verts: PackedVector3Array, norms: PackedVector3Array, tangs: PackedFloat32Array,
	colors: PackedColorArray, uvs: PackedVector2Array, indices: PackedInt32Array,
	p0: Vector3, p1: Vector3, p2: Vector3, p3: Vector3,
	nrm: Vector3, tan_v: Vector4, col: Color, u0: float, v0: float, du: float
) -> void:
	var bi := verts.size()
	verts.append_array([p0, p1, p2, p3])
	uvs.append_array([Vector2(u0, v0), Vector2(u0 + du, v0), Vector2(u0 + du, v0 + 0.03), Vector2(u0, v0 + 0.03)])
	for _k in 4:
		norms.append(nrm)
		tangs.append_array([tan_v.x, tan_v.y, tan_v.z, tan_v.w])
		colors.append(col)
	indices.append_array([bi, bi + 1, bi + 2, bi, bi + 2, bi + 3])


## Procedural continuous narrow-arch gothic cloister arcade wall spanning cleanly from pier to pier.
## Subdivides the span into a rhythmic row of tall narrow pointed gothic arches (~78-82% open archways!)
## separated only by skinny carved stone colonnette piers (~0.24m wide) with base plinths, moulded capitals,
## double-sided voussoir arch rings, carved keystones, curved inner soffits, and continuous top stone coping!
static func _build_open_arch_mesh(span_w: float) -> ArrayMesh:
	var verts := PackedVector3Array()
	var norms := PackedVector3Array()
	var tangs := PackedFloat32Array()
	var colors := PackedColorArray()
	var uvs := PackedVector2Array()
	var indices := PackedInt32Array()

	const SPAN := 1.8
	const THICK := 0.30
	const HZ := THICK * 0.5
	const H_TOP := 2.06
	const H_COPE := 2.16
	const H_SPRING := 1.24
	const H_CROWN := 1.88
	const SEGS := 12
	const PIER_W := 0.20  # Skinny carved gothic arcade piers between repeating arches!

	var hw := span_w * 0.5
	var col_wall := Color(0.84, 0.86, 0.90, LAYER_CASTLE)
	var col_ring := Color(0.96, 0.98, 1.00, LAYER_CASTLE)
	var col_soffit := Color(0.56, 0.58, 0.65, LAYER_CASTLE)
	var col_cope := Color(0.90, 0.92, 0.96, LAYER_CASTLE)
	var col_plinth := Color(0.72, 0.75, 0.80, LAYER_CASTLE)

	var _quad := func(p0: Vector3, p1: Vector3, p2: Vector3, p3: Vector3, nrm: Vector3, col: Color, uv0: Vector2, uv1: Vector2, uv2: Vector2, uv3: Vector2) -> void:
		var bi := verts.size()
		var tn := nrm.cross(Vector3.UP)
		if tn.length_squared() < 0.01:
			tn = Vector3(1.0, 0.0, 0.0)
		else:
			tn = tn.normalized()
		verts.append_array([p0, p1, p2, p3])
		uvs.append_array([uv0, uv1, uv2, uv3])
		for _k in 4:
			norms.append(nrm)
			tangs.append_array([tn.x, tn.y, tn.z, 1.0])
			colors.append(col)
		if (p1 - p0).cross(p2 - p0).dot(nrm) > 0.0:
			indices.append_array([bi, bi + 2, bi + 1, bi, bi + 3, bi + 2])
		else:
			indices.append_array([bi, bi + 1, bi + 2, bi, bi + 2, bi + 3])

	var _box := func(x0: float, y0: float, z0: float, x1: float, y1: float, z1: float, col: Color) -> void:
		_quad.call(Vector3(x0, y0, z1), Vector3(x1, y0, z1), Vector3(x1, y1, z1), Vector3(x0, y1, z1), Vector3(0, 0, 1), col,
			Vector2(x0 / SPAN, y0 / SPAN), Vector2(x1 / SPAN, y0 / SPAN), Vector2(x1 / SPAN, y1 / SPAN), Vector2(x0 / SPAN, y1 / SPAN))
		_quad.call(Vector3(x1, y0, z0), Vector3(x0, y0, z0), Vector3(x0, y1, z0), Vector3(x1, y1, z0), Vector3(0, 0, -1), col,
			Vector2(x1 / SPAN, y0 / SPAN), Vector2(x0 / SPAN, y0 / SPAN), Vector2(x0 / SPAN, y1 / SPAN), Vector2(x1 / SPAN, y1 / SPAN))
		_quad.call(Vector3(x0, y1, z0), Vector3(x1, y1, z0), Vector3(x1, y1, z1), Vector3(x0, y1, z1), Vector3(0, 1, 0), col,
			Vector2(x0 / SPAN, z0 / SPAN), Vector2(x1 / SPAN, z0 / SPAN), Vector2(x1 / SPAN, z1 / SPAN), Vector2(x0 / SPAN, z1 / SPAN))
		_quad.call(Vector3(x0, y0, z1), Vector3(x1, y0, z1), Vector3(x1, y0, z0), Vector3(x0, y0, z0), Vector3(0, -1, 0), col_soffit,
			Vector2(x0 / SPAN, z1 / SPAN), Vector2(x1 / SPAN, z1 / SPAN), Vector2(x1 / SPAN, z0 / SPAN), Vector2(x0 / SPAN, z0 / SPAN))
		_quad.call(Vector3(x1, y0, z1), Vector3(x1, y0, z0), Vector3(x1, y1, z0), Vector3(x1, y1, z1), Vector3(1, 0, 0), col,
			Vector2(z1 / SPAN, y0 / SPAN), Vector2(z0 / SPAN, y0 / SPAN), Vector2(z0 / SPAN, y1 / SPAN), Vector2(z1 / SPAN, y1 / SPAN))
		_quad.call(Vector3(x0, y0, z0), Vector3(x0, y0, z1), Vector3(x0, y1, z1), Vector3(x0, y1, z0), Vector3(-1, 0, 0), col,
			Vector2(z0 / SPAN, y0 / SPAN), Vector2(z1 / SPAN, y0 / SPAN), Vector2(z1 / SPAN, y1 / SPAN), Vector2(z0 / SPAN, y1 / SPAN))

	# Subdivide clear span into rhythmic gothic arches (~1.24m pitch -> ~1.00-1.14m openings, +30% wider than v11!)
	var clear_start := -hw + 0.16
	var clear_end := hw - 0.16
	var clear_span := maxf(clear_end - clear_start, 0.90)
	var n_arches := maxi(1, int(round(clear_span / 1.24)))
	var bay_w := clear_span / float(n_arches)

	# Narrow end returns joining cleanly into the structural grid pillars/outer walls
	_box.call(-hw, 0.0, -HZ, clear_start, H_TOP, HZ, col_wall)
	_box.call(clear_end, 0.0, -HZ, hw, H_TOP, HZ, col_wall)

	for ai in n_arches:
		var bx0 := clear_start + float(ai) * bay_w
		var bx1 := bx0 + bay_w
		var bmid := (bx0 + bx1) * 0.5
		# Half-pier on left & right of each arch bay (skinny 0.22m total pier between adjacent arches!)
		var half_pier := PIER_W * 0.5
		var ax0 := bx0 + half_pier
		var ax1 := bx1 - half_pier
		var open_hw := maxf((ax1 - ax0) * 0.5, 0.28)

		# Skinny vertical gothic pier shafts (left & right halves of this bay -> join seamlessly with neighbors into 0.22m skinny piers!)
		_box.call(bx0, 0.0, -HZ, ax0, H_SPRING, HZ, col_wall)
		_box.call(ax1, 0.0, -HZ, bx1, H_SPRING, HZ, col_wall)
		# Crisp stepped base plinth & moulded gothic capital on each skinny pier!
		_box.call(bx0, 0.0, -HZ - 0.04, ax0 + 0.03, 0.20, HZ + 0.04, col_plinth)
		_box.call(ax1 - 0.03, 0.0, -HZ - 0.04, bx1, 0.20, HZ + 0.04, col_plinth)
		_box.call(bx0, H_SPRING - 0.07, -HZ - 0.04, ax0 + 0.035, H_SPRING + 0.02, HZ + 0.04, col_ring)
		_box.call(ax1 - 0.035, H_SPRING - 0.07, -HZ - 0.04, bx1, H_SPRING + 0.02, HZ + 0.04, col_ring)

		# Steep pointed gothic lancet arch curve spanning [ax0 .. ax1]
		var arch_pts: Array[Vector2] = []
		for i in SEGS + 1:
			var t := float(i) / float(SEGS)
			var ang := PI * (1.0 - t)
			var px := bmid + cos(ang) * open_hw
			var s := sin(ang)
			var py := H_SPRING + (H_CROWN - H_SPRING) * pow(s, 0.72)
			arch_pts.append(Vector2(px, py))

		# Front/back spandrels, curved inner soffit & protruding double-sided voussoir arch ring!
		for i in SEGS:
			var a := arch_pts[i]
			var b := arch_pts[i + 1]
			_quad.call(Vector3(a.x, a.y, HZ), Vector3(b.x, b.y, HZ), Vector3(b.x, H_TOP, HZ), Vector3(a.x, H_TOP, HZ), Vector3(0, 0, 1), col_wall,
				Vector2(a.x / SPAN, a.y / SPAN), Vector2(b.x / SPAN, b.y / SPAN), Vector2(b.x / SPAN, H_TOP / SPAN), Vector2(a.x / SPAN, H_TOP / SPAN))
			_quad.call(Vector3(b.x, b.y, -HZ), Vector3(a.x, a.y, -HZ), Vector3(a.x, H_TOP, -HZ), Vector3(b.x, H_TOP, -HZ), Vector3(0, 0, -1), col_wall,
				Vector2(b.x / SPAN, b.y / SPAN), Vector2(a.x / SPAN, a.y / SPAN), Vector2(a.x / SPAN, H_TOP / SPAN), Vector2(b.x / SPAN, H_TOP / SPAN))
			var seg_d := (b - a).normalized()
			var soff_n := Vector3(seg_d.y, -seg_d.x, 0.0).normalized()
			_quad.call(Vector3(a.x, a.y, HZ), Vector3(a.x, a.y, -HZ), Vector3(b.x, b.y, -HZ), Vector3(b.x, b.y, HZ), soff_n, col_soffit,
				Vector2(float(i) * 0.14, 0.0), Vector2(float(i) * 0.14, THICK / SPAN), Vector2(float(i + 1) * 0.14, THICK / SPAN), Vector2(float(i + 1) * 0.14, 0.0))

			var ring_w := 0.095
			var ring_z := HZ + 0.028
			var out_a := Vector2((a.x - bmid) / open_hw, (a.y - H_SPRING) / maxf(H_CROWN - H_SPRING, 0.1)).normalized() * ring_w
			var out_b := Vector2((b.x - bmid) / open_hw, (b.y - H_SPRING) / maxf(H_CROWN - H_SPRING, 0.1)).normalized() * ring_w
			var oa := Vector2(clampf(a.x + out_a.x, bx0, bx1), minf(a.y + out_a.y, H_TOP))
			var ob := Vector2(clampf(b.x + out_b.x, bx0, bx1), minf(b.y + out_b.y, H_TOP))
			for sgn: float in [1.0, -1.0]:
				var zf := sgn * ring_z
				var nz := Vector3(0, 0, sgn)
				_quad.call(Vector3(a.x, a.y, zf), Vector3(b.x, b.y, zf), Vector3(ob.x, ob.y, zf), Vector3(oa.x, oa.y, zf), nz, col_ring,
					Vector2(a.x / SPAN, a.y / SPAN), Vector2(b.x / SPAN, b.y / SPAN), Vector2(ob.x / SPAN, ob.y / SPAN), Vector2(oa.x / SPAN, oa.y / SPAN))

		# Upper spandrel shoulders over each skinny pier + carved keystone at each arch crown!
		_box.call(bx0, H_SPRING, -HZ, ax0, H_TOP, HZ, col_wall)
		_box.call(ax1, H_SPRING, -HZ, bx1, H_TOP, HZ, col_wall)
		_box.call(bmid - 0.075, H_CROWN - 0.02, -HZ - 0.038, bmid + 0.075, H_TOP + 0.01, HZ + 0.038, col_ring)

	# Continuous overhanging stone coping cornice along the entire arcade crest!
	_box.call(-hw, H_TOP, -HZ - 0.045, hw, H_COPE, HZ + 0.045, col_cope)

	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = norms
	arrays[Mesh.ARRAY_TANGENT] = tangs
	arrays[Mesh.ARRAY_COLOR] = colors
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_INDEX] = indices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


## Diablo II Resurrected style Crypt Stairs Down:
## Deep brick-lined sunken stairwell shaft descending North (-Z) from floor level y=0 down to y=-1.55m,
## into a recessed dark stone-arched subterranean passage, surrounded on 3 sides by a dressed stone curb
## (supporting the owner's dark wrought-iron st_fence_iron railings & 4 castlestone_pier finials)!
static func _build_stairs_down_mesh() -> ArrayMesh:
	var verts := PackedVector3Array()
	var norms := PackedVector3Array()
	var tangs := PackedFloat32Array()
	var colors := PackedColorArray()
	var uvs := PackedVector2Array()
	var indices := PackedInt32Array()

	const SPAN := 1.15
	const LAY_CRYPT := 42.5 / 64.0
	var col_curb := Color(0.84, 0.86, 0.90, LAY_CRYPT)
	var col_cope := Color(0.92, 0.94, 0.98, LAY_CRYPT)
	var col_thresh := Color(0.68, 0.70, 0.75, LAY_CRYPT)
	var col_step_top := Color(0.90, 0.92, 0.96, LAY_CRYPT)
	var col_step_riser := Color(0.58, 0.60, 0.66, LAY_CRYPT)
	var col_shaft_hi := Color(0.76, 0.78, 0.84, LAY_CRYPT)
	var col_shaft_lo := Color(0.16, 0.18, 0.24, LAY_CRYPT)
	var col_void := Color(0.01, 0.012, 0.018, LAY_CRYPT)

	var _quad := func(p0: Vector3, p1: Vector3, p2: Vector3, p3: Vector3, nrm: Vector3, c0: Color, c1: Color, c2: Color, c3: Color, uv0: Vector2, uv1: Vector2, uv2: Vector2, uv3: Vector2) -> void:
		var bi := verts.size()
		var tn := nrm.cross(Vector3.UP)
		if tn.length_squared() < 0.01:
			tn = Vector3(1.0, 0.0, 0.0)
		else:
			tn = tn.normalized()
		verts.append_array([p0, p1, p2, p3])
		uvs.append_array([uv0, uv1, uv2, uv3])
		colors.append_array([c0, c1, c2, c3])
		for _k in 4:
			norms.append(nrm)
			tangs.append_array([tn.x, tn.y, tn.z, 1.0])
		if (p1 - p0).cross(p2 - p0).dot(nrm) > 0.0:
			indices.append_array([bi, bi + 2, bi + 1, bi, bi + 3, bi + 2])
		else:
			indices.append_array([bi, bi + 1, bi + 2, bi, bi + 2, bi + 3])

	var _box := func(x0: float, y0: float, z0: float, x1: float, y1: float, z1: float, col: Color, top_c: Color = Color(-1, 0, 0)) -> void:
		var tc := col if top_c.r < 0.0 else top_c
		_quad.call(Vector3(x0, y0, z1), Vector3(x1, y0, z1), Vector3(x1, y1, z1), Vector3(x0, y1, z1), Vector3(0, 0, 1), col, col, col, col,
			Vector2(x0 / SPAN, y0 / SPAN), Vector2(x1 / SPAN, y0 / SPAN), Vector2(x1 / SPAN, y1 / SPAN), Vector2(x0 / SPAN, y1 / SPAN))
		_quad.call(Vector3(x1, y0, z0), Vector3(x0, y0, z0), Vector3(x0, y1, z0), Vector3(x1, y1, z0), Vector3(0, 0, -1), col, col, col, col,
			Vector2(x1 / SPAN, y0 / SPAN), Vector2(x0 / SPAN, y0 / SPAN), Vector2(x0 / SPAN, y1 / SPAN), Vector2(x1 / SPAN, y1 / SPAN))
		_quad.call(Vector3(x0, y1, z0), Vector3(x1, y1, z0), Vector3(x1, y1, z1), Vector3(x0, y1, z1), Vector3(0, 1, 0), tc, tc, tc, tc,
			Vector2(x0 / SPAN, z0 / SPAN), Vector2(x1 / SPAN, z0 / SPAN), Vector2(x1 / SPAN, z1 / SPAN), Vector2(x0 / SPAN, z1 / SPAN))
		_quad.call(Vector3(x1, y0, z1), Vector3(x1, y0, z0), Vector3(x1, y1, z0), Vector3(x1, y1, z1), Vector3(1, 0, 0), col, col, col, col,
			Vector2(z1 / SPAN, y0 / SPAN), Vector2(z0 / SPAN, y0 / SPAN), Vector2(z0 / SPAN, y1 / SPAN), Vector2(z1 / SPAN, y1 / SPAN))
		_quad.call(Vector3(x0, y0, z0), Vector3(x0, y0, z1), Vector3(x0, y1, z1), Vector3(x0, y1, z0), Vector3(-1, 0, 0), col, col, col, col,
			Vector2(z0 / SPAN, y0 / SPAN), Vector2(z1 / SPAN, y0 / SPAN), Vector2(z1 / SPAN, y1 / SPAN), Vector2(z0 / SPAN, y1 / SPAN))

	# 1. Beveled stone entry threshold slab at South (+Z) stairwell mouth
	_box.call(-0.74, 0.0, 0.94, 0.74, 0.028, 1.18, col_thresh, col_cope)

	# 2. 3-sided dressed stone parapet curb + overhanging coping lip (matching pit [-0.72..+0.72, -1.24..+0.96]!)
	_box.call(-0.98, 0.01, -1.48, 0.98, 0.25, -1.22, col_curb)
	_box.call(-0.98, 0.01, -1.24, -0.72, 0.25, 1.08, col_curb)
	_box.call(0.72, 0.01, -1.24, 0.98, 0.25, 1.08, col_curb)
	# Overhanging stone coping slabs along all 3 curb tops (y = 0.25..0.31m)
	_box.call(-1.02, 0.25, -1.52, 1.02, 0.31, -1.19, col_curb, col_cope)
	_box.call(-1.02, 0.25, -1.20, -0.69, 0.31, 1.12, col_curb, col_cope)
	_box.call(0.69, 0.25, -1.20, 1.02, 0.31, 1.12, col_curb, col_cope)

	# 3. Deep brick-lined recessed shaft walls dropping cleanly from y=0.02 down to y=-1.55m!
	# West inner wall (+X normal, prominently visible from SE camera!)
	_quad.call(Vector3(-0.72, -1.55, -1.24), Vector3(-0.72, -1.55, 0.96), Vector3(-0.72, 0.02, 0.96), Vector3(-0.72, 0.02, -1.24),
		Vector3(1, 0, 0), col_shaft_lo, col_shaft_lo, col_shaft_hi, col_shaft_hi,
		Vector2(-1.24 / SPAN, -1.55 / SPAN), Vector2(0.96 / SPAN, -1.55 / SPAN), Vector2(0.96 / SPAN, 0.02 / SPAN), Vector2(-1.24 / SPAN, 0.02 / SPAN))
	# East inner wall (-X normal)
	_quad.call(Vector3(0.72, -1.55, 0.96), Vector3(0.72, -1.55, -1.24), Vector3(0.72, 0.02, -1.24), Vector3(0.72, 0.02, 0.96),
		Vector3(-1, 0, 0), col_shaft_lo, col_shaft_lo, col_shaft_hi, col_shaft_hi,
		Vector2(0.96 / SPAN, -1.55 / SPAN), Vector2(-1.24 / SPAN, -1.55 / SPAN), Vector2(-1.24 / SPAN, 0.02 / SPAN), Vector2(0.96 / SPAN, 0.02 / SPAN))
	# North inner back wall (+Z normal, framing the subterranean shadow arch!)
	_quad.call(Vector3(-0.72, -1.55, -1.24), Vector3(0.72, -1.55, -1.24), Vector3(0.72, 0.02, -1.24), Vector3(-0.72, 0.02, -1.24),
		Vector3(0, 0, 1), col_shaft_lo, col_shaft_lo, col_shaft_hi, col_shaft_hi,
		Vector2(-0.72 / SPAN, -1.55 / SPAN), Vector2(0.72 / SPAN, -1.55 / SPAN), Vector2(0.72 / SPAN, 0.02 / SPAN), Vector2(-0.72 / SPAN, 0.02 / SPAN))
	# Deep bottom landing floor in dark shadow
	_quad.call(Vector3(-0.72, -1.48, -1.24), Vector3(0.72, -1.48, -1.24), Vector3(0.72, -1.48, 0.96), Vector3(-0.72, -1.48, 0.96),
		Vector3(0, 1, 0), col_void, col_void, col_void, col_void, Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1))

	# 4. Recessed dark arched subterranean doorway at the bottom North shaft wall (D2R catacomb tunnel!)
	const A_SEGS := 12
	var arch_r := 0.54
	var arch_y0 := -1.52
	var arch_ys := -0.68
	for i in A_SEGS:
		var a0 := PI * (1.0 - float(i) / float(A_SEGS))
		var a1 := PI * (1.0 - float(i + 1) / float(A_SEGS))
		var p0 := Vector2(cos(a0) * arch_r, arch_ys + sin(a0) * 0.48)
		var p1 := Vector2(cos(a1) * arch_r, arch_ys + sin(a1) * 0.48)
		_quad.call(Vector3(p0.x, arch_y0, -1.22), Vector3(p1.x, arch_y0, -1.22), Vector3(p1.x, p1.y, -1.22), Vector3(p0.x, p0.y, -1.22),
			Vector3(0, 0, 1), col_void, col_void, col_void, col_void, Vector2(0, 0), Vector2(0.1, 0), Vector2(0.1, 0.1), Vector2(0, 0.1))
		var o0 := Vector2(cos(a0) * (arch_r + 0.13), arch_ys + sin(a0) * 0.60)
		var o1 := Vector2(cos(a1) * (arch_r + 0.13), arch_ys + sin(a1) * 0.60)
		var vc := col_shaft_hi.lerp(col_shaft_lo, 0.28)
		_quad.call(Vector3(p0.x, p0.y, -1.17), Vector3(p1.x, p1.y, -1.17), Vector3(o1.x, o1.y, -1.17), Vector3(o0.x, o0.y, -1.17),
			Vector3(0, 0, 1), vc, vc, vc, vc, Vector2(p0.x / SPAN, p0.y / SPAN), Vector2(p1.x / SPAN, p1.y / SPAN), Vector2(o1.x / SPAN, o1.y / SPAN), Vector2(o0.x / SPAN, o0.y / SPAN))

	# 5. 7 crisp descending chiseled stone steps with overhanging tread noses going from South (+Z) down North (-Z)!
	const N_STEPS := 7
	var z_start := 0.94
	var step_d := 0.27
	var step_h := 0.175
	for s in N_STEPS:
		var sy_top := -0.04 - float(s) * step_h
		var sy_bot := sy_top - step_h - 0.05
		var sz_front := z_start - float(s) * step_d
		var sz_back := sz_front - step_d - 0.02
		var fade := float(s) / float(N_STEPS)
		var st_top := col_step_top.lerp(col_shaft_lo, fade * 0.68)
		var st_ris := col_step_riser.lerp(col_shaft_lo, fade * 0.76)
		_box.call(-0.71, sy_bot, sz_back, 0.71, sy_top, sz_front, st_ris, st_top)
		_box.call(-0.71, sy_top - 0.042, sz_back, 0.71, sy_top + 0.004, sz_front + 0.024, st_top, st_top)

	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = norms
	arrays[Mesh.ARRAY_TANGENT] = tangs
	arrays[Mesh.ARRAY_COLOR] = colors
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_INDEX] = indices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


## Diablo II Resurrected style Wall-Embedded Crypt Stairs Up:
## Replaces an exact 3.00m (3-tile) section of the room's North or West back wall!
## - Exact crypt wall thickness (z = -0.218..+0.051 = 0.269m) & exact crypt wall height (2.200m with 1.96..2.18m black void fade!)
## - Outer flush wing masonry uses LAYER_FIELDSTONE to seamlessly blend into the adjacent fieldstone_wall_a..d tiles!
## - Soaring gothic archway (h_spring=1.14m, h_crown=1.88m) opens into a deep barrel-vaulted exit tunnel recessed THROUGH the wall
##   (strictly below the 2.16m black void cap behind the wall!), with 10 chiseled stone steps rising from the crypt floor right up
##   through the wall and disappearing into the dark ascending exit passage!
## - Smooth sloped/raked stone wing balustrades & front newel pedestals (holding miniature weathered guardian statues) project cleanly
##   out in front of the arched wall opening.
static func _build_stairs_up_mesh() -> ArrayMesh:
	var verts := PackedVector3Array()
	var norms := PackedVector3Array()
	var tangs := PackedFloat32Array()
	var colors := PackedColorArray()
	var uvs := PackedVector2Array()
	var indices := PackedInt32Array()

	const SPAN_STONE := 1.15
	const SPAN_WALL := 1.05
	const LAY_CRYPT := 42.5 / 64.0
	# Exact fieldstone_wall_a dimensions in local space!
	const WALL_Z0 := -0.218
	const WALL_Z1 := 0.051
	const WALL_H := 2.200
	const HALF_W := 1.500
	const ARCH_HW := 0.74

	# Coursed stone masonry matching the adjacent 3D fieldstone_wall_a brick tone & dark mortar (zero pale plaster glare!)
	var col_fwall := Color(0.62, 0.63, 0.68, LAY_CRYPT)
	var col_fbrick := Color(0.70, 0.71, 0.76, LAY_CRYPT)
	var col_fplinth := Color(0.54, 0.56, 0.62, LAY_CRYPT)
	var col_arch := Color(0.88, 0.90, 0.95, LAY_CRYPT)
	var col_bal := Color(0.78, 0.80, 0.85, LAY_CRYPT)
	var col_step := Color(0.92, 0.94, 0.98, LAY_CRYPT)
	var col_riser := Color(0.58, 0.60, 0.66, LAY_CRYPT)
	var col_soffit_f := Color(0.50, 0.52, 0.58, LAY_CRYPT)
	var col_soffit_b := Color(0.06, 0.07, 0.10, LAY_CRYPT)
	var col_dark := Color(0.02, 0.025, 0.038, LAY_CRYPT)

	var _quad := func(p0: Vector3, p1: Vector3, p2: Vector3, p3: Vector3, nrm: Vector3, c0: Color, c1: Color, c2: Color, c3: Color, uv0: Vector2, uv1: Vector2, uv2: Vector2, uv3: Vector2) -> void:
		var bi := verts.size()
		var tn := nrm.cross(Vector3.UP)
		if tn.length_squared() < 0.01:
			tn = Vector3(1.0, 0.0, 0.0)
		else:
			tn = tn.normalized()
		verts.append_array([p0, p1, p2, p3])
		uvs.append_array([uv0, uv1, uv2, uv3])
		colors.append_array([c0, c1, c2, c3])
		for _k in 4:
			norms.append(nrm)
			tangs.append_array([tn.x, tn.y, tn.z, 1.0])
		if (p1 - p0).cross(p2 - p0).dot(nrm) > 0.0:
			indices.append_array([bi, bi + 2, bi + 1, bi, bi + 3, bi + 2])
		else:
			indices.append_array([bi, bi + 1, bi + 2, bi, bi + 2, bi + 3])

	var _box := func(x0: float, y0: float, z0: float, x1: float, y1: float, z1: float, col: Color, top_c: Color = Color(-1, 0, 0), sp: float = SPAN_STONE) -> void:
		var tc := col if top_c.r < 0.0 else top_c
		_quad.call(Vector3(x0, y0, z1), Vector3(x1, y0, z1), Vector3(x1, y1, z1), Vector3(x0, y1, z1), Vector3(0, 0, 1), col, col, col, col,
			Vector2(x0 / sp, y0 / sp), Vector2(x1 / sp, y0 / sp), Vector2(x1 / sp, y1 / sp), Vector2(x0 / sp, y1 / sp))
		_quad.call(Vector3(x1, y0, z0), Vector3(x0, y0, z0), Vector3(x0, y1, z0), Vector3(x1, y1, z0), Vector3(0, 0, -1), col, col, col, col,
			Vector2(x1 / sp, y0 / sp), Vector2(x0 / sp, y0 / sp), Vector2(x0 / sp, y1 / sp), Vector2(x1 / sp, y1 / sp))
		_quad.call(Vector3(x0, y1, z0), Vector3(x1, y1, z0), Vector3(x1, y1, z1), Vector3(x0, y1, z1), Vector3(0, 1, 0), tc, tc, tc, tc,
			Vector2(x0 / sp, z0 / sp), Vector2(x1 / sp, z0 / sp), Vector2(x1 / sp, z1 / sp), Vector2(x0 / sp, z1 / sp))
		_quad.call(Vector3(x1, y0, z1), Vector3(x1, y0, z0), Vector3(x1, y1, z0), Vector3(x1, y1, z1), Vector3(1, 0, 0), col, col, col, col,
			Vector2(z1 / sp, y0 / sp), Vector2(z0 / sp, y0 / sp), Vector2(z0 / sp, y1 / sp), Vector2(z1 / sp, y1 / sp))
		_quad.call(Vector3(x0, y0, z0), Vector3(x0, y0, z1), Vector3(x0, y1, z1), Vector3(x0, y1, z0), Vector3(-1, 0, 0), col, col, col, col,
			Vector2(z0 / sp, y0 / sp), Vector2(z1 / sp, y0 / sp), Vector2(z1 / sp, y1 / sp), Vector2(z0 / sp, y1 / sp))

	var _sloped_prism := func(x0: float, x1: float, z_f: float, z_b: float, y_bot_f: float, y_bot_b: float, y_top_f: float, y_top_b: float, col: Color, top_c: Color) -> void:
		var slope_n := Vector3(0.0, z_f - z_b, y_top_b - y_top_f).normalized()
		_quad.call(Vector3(x0, y_top_b, z_b), Vector3(x1, y_top_b, z_b), Vector3(x1, y_top_f, z_f), Vector3(x0, y_top_f, z_f), slope_n,
			top_c, top_c, top_c, top_c,
			Vector2(x0 / SPAN_STONE, z_b / SPAN_STONE), Vector2(x1 / SPAN_STONE, z_b / SPAN_STONE), Vector2(x1 / SPAN_STONE, z_f / SPAN_STONE), Vector2(x0 / SPAN_STONE, z_f / SPAN_STONE))
		_quad.call(Vector3(x1, y_bot_f, z_f), Vector3(x1, y_bot_b, z_b), Vector3(x1, y_top_b, z_b), Vector3(x1, y_top_f, z_f), Vector3(1, 0, 0),
			col, col, col, col,
			Vector2(z_f / SPAN_STONE, y_bot_f / SPAN_STONE), Vector2(z_b / SPAN_STONE, y_bot_b / SPAN_STONE), Vector2(z_b / SPAN_STONE, y_top_b / SPAN_STONE), Vector2(z_f / SPAN_STONE, y_top_f / SPAN_STONE))
		_quad.call(Vector3(x0, y_bot_b, z_b), Vector3(x0, y_bot_f, z_f), Vector3(x0, y_top_f, z_f), Vector3(x0, y_top_b, z_b), Vector3(-1, 0, 0),
			col, col, col, col,
			Vector2(z_b / SPAN_STONE, y_bot_b / SPAN_STONE), Vector2(z_f / SPAN_STONE, y_bot_f / SPAN_STONE), Vector2(z_f / SPAN_STONE, y_top_f / SPAN_STONE), Vector2(z_b / SPAN_STONE, y_top_b / SPAN_STONE))
		_quad.call(Vector3(x0, y_bot_f, z_f), Vector3(x1, y_bot_f, z_f), Vector3(x1, y_top_f, z_f), Vector3(x0, y_top_f, z_f), Vector3(0, 0, 1),
			col, col, col, col,
			Vector2(x0 / SPAN_STONE, y_bot_f / SPAN_STONE), Vector2(x1 / SPAN_STONE, y_bot_f / SPAN_STONE), Vector2(x1 / SPAN_STONE, y_top_f / SPAN_STONE), Vector2(x0 / SPAN_STONE, y_top_f / SPAN_STONE))

	# 1. Exact Crypt-Wall-Thickness Flanking Masonry Wings (x = [-1.50..-0.74] & [+0.74..+1.50], z = [-0.218..+0.051], y = 0..2.20m!)
	#    Includes real 3D staggered raised stone brick courses across the wing faces matching adjacent 3D fieldstone_wall_a relief!
	for sgn: float in [-1.0, 1.0]:
		var wx0 := -HALF_W if sgn < 0.0 else ARCH_HW
		var wx1 := -ARCH_HW if sgn < 0.0 else HALF_W
		_box.call(wx0, 0.28, WALL_Z0, wx1, WALL_H, WALL_Z1, col_fwall, col_fwall, SPAN_WALL)
		# Staggered 3D proud relief ashlar stones across the wing face (matches real 3D brick silhouette of fieldstone_wall!)
		for row in 7:
			var ry0 := 0.30 + float(row) * 0.24
			var ry1 := ry0 + 0.205
			var stagger := 0.16 if (row % 2 == 1) else 0.0
			var bx0 := maxf(wx0 + 0.04, wx0 + stagger)
			var bx1 := minf(wx1 - 0.04, bx0 + 0.38)
			if bx1 - bx0 > 0.14:
				_box.call(bx0, ry0, WALL_Z1 - 0.01, bx1, ry1, WALL_Z1 + 0.020, col_fbrick, col_fbrick, SPAN_WALL)
			var bx2 := bx1 + 0.04
			var bx3 := minf(wx1 - 0.04, bx2 + 0.34)
			if bx3 - bx2 > 0.12:
				_box.call(bx2, ry0, WALL_Z1 - 0.01, bx3, ry1, WALL_Z1 + 0.016, col_fwall, col_fwall, SPAN_WALL)
		# Matching crypt base plinth along the wing foot (y = 0..0.285m)
		_box.call(wx0, 0.0, WALL_Z0, wx1, 0.285, WALL_Z1 + 0.018, col_fplinth, col_fplinth, SPAN_WALL)
		# Slender carved stone jamb pilaster & moulded spring impost capital framing the gothic archway
		var jx0 := -0.92 if sgn < 0.0 else ARCH_HW
		var jx1 := -ARCH_HW if sgn < 0.0 else 0.92
		_box.call(jx0, 0.0, WALL_Z0, jx1, 1.18, WALL_Z1 + 0.032, col_bal, col_arch, SPAN_STONE)
		_box.call(jx0 - 0.04, 1.14, WALL_Z0, jx1 + 0.04, 1.24, WALL_Z1 + 0.058, col_bal, col_arch, SPAN_STONE)

	# 2. Flush Spandrel Wall Above the Arch (exact 0.269m crypt wall thickness!) + Protruding 3D Voussoir Arch Ring & Recessed Barrel Vault!
	const SEGS := 14
	var h_spring := 1.18
	var h_crown := 1.93
	var z_tun_back := -1.55
	var pts: Array[Vector2] = []
	for i in SEGS + 1:
		var ang := PI * (1.0 - float(i) / float(SEGS))
		pts.append(Vector2(cos(ang) * ARCH_HW, h_spring + (h_crown - h_spring) * pow(sin(ang), 0.78)))

	for i in SEGS:
		var a := pts[i]
		var b := pts[i + 1]
		# Front (+Z = WALL_Z1) & back (-Z = WALL_Z0) flush crypt-wall spandrels above the curved arch (exact 0.269m wall thickness!)
		_quad.call(Vector3(a.x, a.y, WALL_Z1), Vector3(b.x, b.y, WALL_Z1), Vector3(b.x, WALL_H, WALL_Z1), Vector3(a.x, WALL_H, WALL_Z1),
			Vector3(0, 0, 1), col_fwall, col_fwall, col_fwall, col_fwall,
			Vector2(a.x / SPAN_WALL, a.y / SPAN_WALL), Vector2(b.x / SPAN_WALL, b.y / SPAN_WALL), Vector2(b.x / SPAN_WALL, WALL_H / SPAN_WALL), Vector2(a.x / SPAN_WALL, WALL_H / SPAN_WALL))
		_quad.call(Vector3(b.x, b.y, WALL_Z0), Vector3(a.x, a.y, WALL_Z0), Vector3(a.x, WALL_H, WALL_Z0), Vector3(b.x, WALL_H, WALL_Z0),
			Vector3(0, 0, -1), col_fwall, col_fwall, col_fwall, col_fwall,
			Vector2(b.x / SPAN_WALL, b.y / SPAN_WALL), Vector2(a.x / SPAN_WALL, a.y / SPAN_WALL), Vector2(a.x / SPAN_WALL, WALL_H / SPAN_WALL), Vector2(b.x / SPAN_WALL, WALL_H / SPAN_WALL))
		# Top flush wall edge strip (y = WALL_H -> fades cleanly to pure black #000000 in wall_exit_material!)
		_quad.call(Vector3(a.x, WALL_H, WALL_Z0), Vector3(b.x, WALL_H, WALL_Z0), Vector3(b.x, WALL_H, WALL_Z1), Vector3(a.x, WALL_H, WALL_Z1),
			Vector3(0, 1, 0), col_fwall, col_fwall, col_fwall, col_fwall,
			Vector2(a.x / SPAN_WALL, WALL_Z0), Vector2(b.x / SPAN_WALL, WALL_Z0), Vector2(b.x / SPAN_WALL, WALL_Z1), Vector2(a.x / SPAN_WALL, WALL_Z1))
		# Deep barrel-vaulted inner stone soffit receding THROUGH the wall (z = WALL_Z1 -> -1.45, strictly below 2.16m void cap!)
		var seg_d := (b - a).normalized()
		var soff_n := Vector3(seg_d.y, -seg_d.x, 0.0).normalized()
		_quad.call(Vector3(a.x, a.y, WALL_Z1), Vector3(a.x, a.y, z_tun_back), Vector3(b.x, b.y, z_tun_back), Vector3(b.x, b.y, WALL_Z1),
			soff_n, col_soffit_f, col_soffit_b, col_soffit_b, col_soffit_f,
			Vector2(float(i) * 0.14, 0.0), Vector2(float(i) * 0.14, 0.65), Vector2(float(i + 1) * 0.14, 0.65), Vector2(float(i + 1) * 0.14, 0.0))
		# Bold protruding 3D stone voussoir arch ring proud of the flush crypt wall (+0.045m relief!)
		var ring_w := 0.14
		var ring_z := WALL_Z1 + 0.045
		var out_a := Vector2(a.x / ARCH_HW, (a.y - h_spring) / maxf(h_crown - h_spring, 0.1)).normalized() * ring_w
		var out_b := Vector2(b.x / ARCH_HW, (b.y - h_spring) / maxf(h_crown - h_spring, 0.1)).normalized() * ring_w
		var oa := Vector2(clampf(a.x + out_a.x, -1.04, 1.04), minf(a.y + out_a.y, 2.02))
		var ob := Vector2(clampf(b.x + out_b.x, -1.04, 1.04), minf(b.y + out_b.y, 2.02))
		_quad.call(Vector3(a.x, a.y, ring_z), Vector3(b.x, b.y, ring_z), Vector3(ob.x, ob.y, ring_z), Vector3(oa.x, oa.y, ring_z),
			Vector3(0, 0, 1), col_arch, col_arch, col_arch, col_arch,
			Vector2(a.x / SPAN_STONE, a.y / SPAN_STONE), Vector2(b.x / SPAN_STONE, b.y / SPAN_STONE), Vector2(ob.x / SPAN_STONE, ob.y / SPAN_STONE), Vector2(oa.x / SPAN_STONE, oa.y / SPAN_STONE))
		_quad.call(Vector3(a.x, a.y, ring_z), Vector3(a.x, a.y, WALL_Z1), Vector3(b.x, b.y, WALL_Z1), Vector3(b.x, b.y, ring_z),
			soff_n, col_soffit_f, col_soffit_f, col_soffit_f, col_soffit_f,
			Vector2(float(i) * 0.12, 0.0), Vector2(float(i) * 0.12, 0.05), Vector2(float(i + 1) * 0.12, 0.05), Vector2(float(i + 1) * 0.12, 0.0))

	# Carved gothic crown keystone at arch apex (just below the 1.96m wall top fade!)
	_box.call(-0.11, h_crown - 0.04, WALL_Z1 - 0.01, 0.11, 1.98, WALL_Z1 + 0.072, col_arch, col_arch, SPAN_STONE)

	# 3. Inner Stone Side Walls & Deep Shadowed Exit Backing INSIDE the Recessed Tunnel Behind the Wall!
	# West inner tunnel wall (+X normal, highly visible looking into the arch from SE camera!)
	_quad.call(Vector3(-ARCH_HW, 0.0, z_tun_back), Vector3(-ARCH_HW, 0.0, WALL_Z1), Vector3(-ARCH_HW, h_spring + 0.04, WALL_Z1), Vector3(-ARCH_HW, h_spring + 0.04, z_tun_back),
		Vector3(1, 0, 0), col_soffit_b, col_bal, col_bal, col_soffit_b,
		Vector2(z_tun_back / SPAN_STONE, 0.0), Vector2(WALL_Z1 / SPAN_STONE, 0.0), Vector2(WALL_Z1 / SPAN_STONE, h_spring / SPAN_STONE), Vector2(z_tun_back / SPAN_STONE, h_spring / SPAN_STONE))
	# East inner tunnel wall (-X normal)
	_quad.call(Vector3(ARCH_HW, 0.0, WALL_Z1), Vector3(ARCH_HW, 0.0, z_tun_back), Vector3(ARCH_HW, h_spring + 0.04, z_tun_back), Vector3(ARCH_HW, h_spring + 0.04, WALL_Z1),
		Vector3(-1, 0, 0), col_bal, col_soffit_b, col_soffit_b, col_bal,
		Vector2(WALL_Z1 / SPAN_STONE, 0.0), Vector2(z_tun_back / SPAN_STONE, 0.0), Vector2(z_tun_back / SPAN_STONE, h_spring / SPAN_STONE), Vector2(WALL_Z1 / SPAN_STONE, h_spring / SPAN_STONE))
	# Deep shadowed exit tunnel end backing at z = -1.43 (dark upward passage exiting the dungeon!)
	_quad.call(Vector3(-ARCH_HW, 0.0, z_tun_back + 0.02), Vector3(ARCH_HW, 0.0, z_tun_back + 0.02), Vector3(ARCH_HW, h_crown + 0.02, z_tun_back + 0.02), Vector3(-ARCH_HW, h_crown + 0.02, z_tun_back + 0.02),
		Vector3(0, 0, 1), col_dark, col_dark, col_dark, col_dark, Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1))

	# 4. 10 Wide Chiseled Stone Steps Ascending from the Room Floor (z=+1.34) RIGHT THROUGH the Wall Archway into the Exit Tunnel (z=-1.30)!
	const N_STEPS := 10
	var step_d := 0.26
	var step_h := 0.135
	for s in N_STEPS:
		var sy_top := float(s + 1) * step_h
		var sz_front := 1.34 - float(s) * step_d
		var sz_back := sz_front - step_d - 0.04
		# Steps 0..4 climb openly in front of the wall (y=0.135..0.675); steps 5..9 ascend THROUGH the arched wall into deep exit tunnel shadow (y=0.81..1.35)!
		var dark_t := clampf((float(s) - 4.0) / 5.0, 0.0, 0.90)
		var st_c := col_step.lerp(col_dark, dark_t)
		var rs_c := col_riser.lerp(col_dark, dark_t)
		_box.call(-0.73, 0.0, sz_back, 0.73, sy_top, sz_front, rs_c, st_c, SPAN_STONE)
		_box.call(-0.73, sy_top - 0.040, sz_back, 0.73, sy_top + 0.004, sz_front + 0.024, st_c, st_c, SPAN_STONE)

	# 5. Smooth Sloped/Raked Stone Wing Balustrades + Continuous Handrails + Twin Front Newel Pedestals Projecting Out from the Wall!
	for sgn: float in [-1.0, 1.0]:
		var x0 := -1.06 if sgn < 0.0 else ARCH_HW
		var x1 := -ARCH_HW if sgn < 0.0 else 1.06
		# Front square newel pedestal (z = +0.96..+1.46, y = 0..0.60m) with moulded base & overhanging cap for miniature statue!
		_box.call(x0 - 0.04, 0.0, 0.94, x1 + 0.04, 0.14, 1.48, col_bal, col_bal, SPAN_STONE)
		_box.call(x0 - 0.01, 0.14, 0.97, x1 + 0.01, 0.54, 1.45, col_bal, col_bal, SPAN_STONE)
		_box.call(x0 - 0.05, 0.54, 0.93, x1 + 0.05, 0.60, 1.49, col_bal, col_arch, SPAN_STONE)
		# Smooth sloped/raked stone wing balustrade climbing diagonally from pedestal (z=+0.98, y=0.56) cleanly into the flush crypt wall (z=WALL_Z1, y=1.12)!
		_sloped_prism.call(x0, x1, 0.98, WALL_Z1, 0.0, 0.0, 0.56, 1.12, col_bal, col_bal)
		# Continuous sloped overhanging stone handrail coping cap along the raked balustrade!
		_sloped_prism.call(x0 - 0.035, x1 + 0.035, 0.99, WALL_Z1 + 0.01, 0.54, 1.10, 0.61, 1.18, col_arch, col_arch)

	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = norms
	arrays[Mesh.ARRAY_TANGENT] = tangs
	arrays[Mesh.ARRAY_COLOR] = colors
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_INDEX] = indices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh
