class_name Cave3D
extends WorldLayer3D
## AAA Sculpted Underground Cavern & Mine Geometry (S5-10: docs/plans/world_rebuild/stages/stage_5.md, mine_redesign.md).
##
## Built per 16x16 chunk on a worker thread from a plain-data snapshot:
## - Watertight undulating 3D cavern floor with real finite-difference normals + recessed dark backing core & pitch-black
##   void cap stitched bit-for-bit across chunk borders.
## - Blender-sculpted, Cycles-AO-baked modular rock kit instanced via pooled MultiMeshInstance3D:
##     * mi_rock_cliff_a/b/c: interlocking sharp-cleaved ~1.5-cell fractured back-wall cliff columns + 45-deg inside corners.
##     * mi_rock_rim_a/b/c: jagged broken ~0.4-cell low foreground front rims (zero smooth ribbons!).
##     * mi_rock_boulder_a/b/c: heavy 60/30/10 angular wall-foot boulder & rubble piles burying every wall-floor seam.
##     * mi_rock_scree_a/b: scattered 3D angular floor scree/pebbles along wall margins & natural open pockets.
##     * mi_rock_stalag_a/b: multi-tiered fluted limestone stalagmite spires tucked into recesses & corners.
## - Owner's existing TRELLIS rock piles (st_rock_pile_a.glb, st_rock_pile_b.glb) integrated into deep wide alcoves.
## - Strictly keeps every walkable cell's inner 60% ([0.2, 0.8]) unobstructed across all generated cave and mine layouts.

const CONFIG_PATH := "res://data/world3d/dungeons3d.json"
const SHADER := preload("res://shaders/world3d/cave.gdshader")
const PIECE_DIR := "res://assets/world3d/pieces/"
const CHUNK := 16
const PERIOD := 768

const ROCK_PIECES := [
	"mi_rock_cliff_a", "mi_rock_cliff_b", "mi_rock_cliff_c",
	"mi_rock_rim_a", "mi_rock_rim_b", "mi_rock_rim_c",
	"mi_rock_boulder_a", "mi_rock_boulder_b", "mi_rock_boulder_c",
	"mi_rock_scree_a", "mi_rock_scree_b",
	"mi_rock_stalag_a", "mi_rock_stalag_b",
]
const OWNER_ROCK_PIECES := ["st_rock_pile_a", "st_rock_pile_b"]

enum { F = 0, L = 1, T = 2 }

static var _cfg: Dictionary = {}
static var _materials: Dictionary = {}  # style_key -> ShaderMaterial
static var _owner_rock_mat: ShaderMaterial
static var _piece_meshes: Dictionary = {}  # piece_id -> Mesh (loaded once on main thread)
static var _piece_tris: Dictionary = {}    # piece_id -> int

var _jobs: Dictionary = {}  # chunk -> {task_id: int, out: Array, style_key: String, lamps: Array}
var _nodes: Dictionary = {}  # chunk -> {node: Node3D, lamps: Array[int], style_key: String}
var _origin := Vector2i(1 << 30, 0)


static func config() -> Dictionary:
	if _cfg.is_empty():
		var f := FileAccess.open(CONFIG_PATH, FileAccess.READ)
		if f != null:
			var parsed: Variant = JSON.parse_string(f.get_as_text())
			if parsed is Dictionary:
				_cfg = parsed
	return _cfg


static func ensure_piece_meshes() -> Dictionary:
	if not _piece_meshes.is_empty():
		return _piece_meshes
	var all_ids: Array[String] = []
	for id: String in ROCK_PIECES:
		all_ids.append(id)
	for id: String in OWNER_ROCK_PIECES:
		all_ids.append(id)
	for id in all_ids:
		var path := PIECE_DIR + id + ".glb"
		if not ResourceLoader.exists(path):
			continue
		var res := load(path)
		if res is PackedScene:
			var root := (res as PackedScene).instantiate()
			var meshes := root.find_children("*", "MeshInstance3D", true, false)
			if not meshes.is_empty():
				var m: Mesh = (meshes[0] as MeshInstance3D).mesh
				if m != null:
					_piece_meshes[id] = m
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
					_piece_tris[id] = tc
			root.free()
	return _piece_meshes


static func piece_tri_count(id: String) -> int:
	ensure_piece_meshes()
	return int(_piece_tris.get(id, 0))


static func style_key_for(lay: Dictionary) -> String:
	var s := String(lay.get("style", "cave"))
	var t := String(lay.get("type", s))
	if t == "mine":
		var lvl := clampi(int(lay.get("level", 1)), 1, 3)
		return "mine_%d" % lvl
	if s == "swamp_cave" or s == "corrupted_oasis":
		return s
	return "cave"


static func material_for(style_key: String) -> ShaderMaterial:
	if _materials.has(style_key):
		return _materials[style_key]
	var cfg := config()
	var styles: Dictionary = cfg.get("styles", {})
	var st: Dictionary = styles.get(style_key, styles.get("cave", {}))
	var m := ShaderMaterial.new()
	m.shader = SHADER
	for pair: Array in [
		["rock_albedo", PIECE_DIR + "mi_cave_rock_albedo.png"],
		["rock_nrm", PIECE_DIR + "mi_cave_rock_nrm.png"],
		["floor_albedo", PIECE_DIR + "mi_cave_floor_albedo.png"],
		["floor_nrm", PIECE_DIR + "mi_cave_floor_nrm.png"],
	]:
		if ResourceLoader.exists(pair[1]):
			m.set_shader_parameter(pair[0], load(pair[1]))
	m.set_shader_parameter("rock_tint", _v3(st.get("rock_tint", [0.42, 0.41, 0.40])))
	m.set_shader_parameter("floor_tint", _v3(st.get("floor_tint", [0.40, 0.34, 0.29])))
	m.set_shader_parameter("gravel_tint", _v3(st.get("gravel_tint", [0.38, 0.38, 0.39])))
	m.set_shader_parameter("ambient_col", _v3(st.get("ambient_col", [0.068, 0.112, 0.215])))
	m.set_shader_parameter("wetness", float(st.get("wetness", 0.45)))
	m.set_shader_parameter("puddle_level", float(st.get("puddle_level", 0.24)))
	m.set_shader_parameter("ore_col", _v3(st.get("ore_col", [0.96, 0.58, 0.24])))
	m.set_shader_parameter("ore_amount", float(st.get("ore_amount", 0.24)))
	m.set_shader_parameter("crystal_col", _v3(st.get("crystal_col", [0.24, 0.80, 0.96])))
	m.set_shader_parameter("crystal_amount", float(st.get("crystal_amount", 0.08)))
	m.set_shader_parameter("lava_glow", float(st.get("lava_glow", 0.0)))
	_materials[style_key] = m
	return m


static func owner_rock_material() -> ShaderMaterial:
	if _owner_rock_mat != null:
		return _owner_rock_mat
	var m := SetLibrary.set_material("models_out")
	m.set_shader_parameter("stored", false)
	m.set_shader_parameter("painted", 1.0)
	m.set_shader_parameter("room", Vector2(0.01, 0.01))  # underground (not street moonlight washout!)
	_owner_rock_mat = m
	return m


static func _v3(a: Variant) -> Vector3:
	if a is Array and (a as Array).size() >= 3:
		return Vector3(float(a[0]), float(a[1]), float(a[2]))
	return Vector3.ONE


# --- WorldLayer3D lifecycle --------------------------------------------------------------------------------------------

func setup(the_view: World3DView) -> void:
	super(the_view)
	config()
	ensure_piece_meshes()
	_sync_origin()


func load_chunk(chunk: Vector2i) -> bool:
	free_chunk(chunk)
	var corner := chunk * world.chunk_size
	if not Dungeons.is_dungeon(corner):
		return true
	var lay := _cave_layout_for(chunk)
	if lay.is_empty():
		return true
	var style_key := style_key_for(lay)
	var snap := snapshot_chunk(lay, chunk, world.chunk_size)
	var lamps := _plan_chunk_lamps(lay, chunk, world.chunk_size)
	var out: Array = []
	var task_id := WorkerThreadPool.add_task(func() -> void:
		out.append(build_chunk_data(snap)), false, "Cave3D chunk")
	_jobs[chunk] = {"task_id": task_id, "out": out, "style_key": style_key, "lamps": lamps}
	return true


func free_chunk(chunk: Vector2i) -> void:
	if _jobs.has(chunk):
		var j: Dictionary = _jobs[chunk]
		WorkerThreadPool.wait_for_task_completion(int(j.task_id))
		_jobs.erase(chunk)
	if _nodes.has(chunk):
		var entry: Dictionary = _nodes[chunk]
		if is_instance_valid(entry.node):
			(entry.node as Node).queue_free()
		for lid: int in entry.lamps:
			view.grid.remove(lid)
		_nodes.erase(chunk)


func refresh(chunk: Vector2i, _rect: Rect2i) -> void:
	if _nodes.has(chunk) or _jobs.has(chunk):
		load_chunk(chunk)


func is_ready(chunk: Vector2i) -> bool:
	if not _jobs.has(chunk):
		return true
	var j: Dictionary = _jobs[chunk]
	if not WorkerThreadPool.is_task_completed(int(j.task_id)):
		return false
	_finish_job(chunk)
	return true


func step(_delta: float) -> void:
	if _origin != Iso3D.origin:
		_sync_origin()
	for chunk: Vector2i in _jobs.keys():
		var j: Dictionary = _jobs[chunk]
		if WorkerThreadPool.is_task_completed(int(j.task_id)):
			_finish_job(chunk)


func shift(_by: Vector3) -> void:
	_sync_origin()


func finish() -> void:
	for chunk: Vector2i in _jobs.keys():
		WorkerThreadPool.wait_for_task_completion(int(_jobs[chunk].task_id))
	_jobs.clear()
	_materials.clear()


func _sync_origin() -> void:
	_origin = Iso3D.origin
	var org := Vector2(posmod(_origin.x, PERIOD), posmod(_origin.y, PERIOD))
	for m: ShaderMaterial in _materials.values():
		m.set_shader_parameter("origin", org)
	for chunk: Vector2i in _nodes:
		var p := chunk * world.chunk_size - _origin
		(_nodes[chunk].node as Node3D).position = Vector3(p.x, 0.0, p.y)


func _finish_job(chunk: Vector2i) -> void:
	var j: Dictionary = _jobs[chunk]
	WorkerThreadPool.wait_for_task_completion(int(j.task_id))
	_jobs.erase(chunk)
	var out: Array = j.out
	if out.is_empty():
		return
	var data: Dictionary = out[0]
	var mat := material_for(String(j.style_key))
	mat.set_shader_parameter("origin", Vector2(posmod(Iso3D.origin.x, PERIOD), posmod(Iso3D.origin.y, PERIOD)))
	var built := build_chunk_node(data, mat)
	if built.node == null:
		return
	var root_node: Node3D = built.node
	root_node.name = "Cave_%d_%d" % [chunk.x, chunk.y]
	var p := chunk * world.chunk_size - Iso3D.origin
	root_node.position = Vector3(p.x, 0.0, p.y)
	add_child(root_node)
	var lamp_ids: Array[int] = []
	var o := Vector2(Iso3D.origin)
	for l: Dictionary in j.lamps:
		var c: Vector3 = l.color
		lamp_ids.append(view.grid.add((l.at as Vector2) - o, Color(c.x, c.y, c.z), float(l.reach), float(l.flame)))
	_nodes[chunk] = {"node": root_node, "lamps": lamp_ids, "style_key": j.style_key}


## Builds a chunk Node3D containing the watertight floor/core MeshInstance3D + pooled MultiMeshInstance3Ds
## for all Blender-sculpted Cycles-baked rock modules and owner TRELLIS rock piles.
## Returns {node: Node3D, tris: int, draw_calls: int}.
static func build_chunk_node(data: Dictionary, mat: Material) -> Dictionary:
	var mesh := build_mesh_from_data(data)
	if mesh.get_surface_count() == 0:
		return {"node": null, "tris": 0, "draw_calls": 0}
	var root_node := Node3D.new()
	var mi := MeshInstance3D.new()
	mi.name = "Core"
	mi.mesh = mesh
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root_node.add_child(mi)

	var total_tris := (data.indices as PackedInt32Array).size() / 3
	var draw_calls := 1

	var meshes := ensure_piece_meshes()
	var instances: Dictionary = data.get("instances", {})
	var owner_mat: ShaderMaterial = null
	for pid: String in instances:
		var xforms: Array = instances[pid]
		if xforms.is_empty() or not meshes.has(pid):
			continue
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = meshes[pid]
		mm.instance_count = xforms.size()
		for i in xforms.size():
			mm.set_instance_transform(i, xforms[i] as Transform3D)
		var mmi := MultiMeshInstance3D.new()
		mmi.name = pid
		mmi.multimesh = mm
		if pid.begins_with("st_"):
			if owner_mat == null:
				owner_mat = owner_rock_material()
			mmi.material_override = owner_mat
		else:
			mmi.material_override = mat
		mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root_node.add_child(mmi)
		total_tris += xforms.size() * piece_tri_count(pid)
		draw_calls += 1

	return {"node": root_node, "tris": total_tris, "draw_calls": draw_calls}


func _cave_layout_for(chunk: Vector2i) -> Dictionary:
	var n := world.chunk_size
	var rect := Rect2i(chunk * n, Vector2i(n, n))
	for sample: Vector2i in [
		rect.position,
		Vector2i(rect.end.x - 1, rect.position.y),
		Vector2i(rect.position.x, rect.end.y - 1),
		rect.end - Vector2i.ONE,
		rect.position + Vector2i(n / 2, n / 2),
	]:
		if not Dungeons.is_dungeon(sample):
			continue
		var at := Dungeons.locate(sample)
		var lay := world.generator.dungeons.level(at["region"], at["level"])
		if not lay.is_empty() and Dungeons.is_cave_style(lay):
			return lay
	return {}


static func _plan_chunk_lamps(lay: Dictionary, chunk: Vector2i, chunk_size: int) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var rect := Rect2i(chunk * chunk_size, Vector2i(chunk_size, chunk_size))
	var cfg := config()
	var lcfg: Dictionary = cfg.get("lights", {})
	var is_mine := String(lay.get("type", "")) == "mine"
	var fc: Dictionary = lay.get("floor_cells", {})
	var caverns: Array = lay.get("caverns", [])

	if is_mine:
		var fcol := _v3(lcfg.get("focal_color", [1.0, 0.52, 0.18])) * float(lcfg.get("focal_power", 3.40))
		var freach := float(lcfg.get("focal_reach", 8.0))
		var fflame := float(lcfg.get("focal_flame", 1.65))
		for cv: Dictionary in caverns:
			var center: Vector2i = cv.get("center", Vector2i.ZERO)
			var anchor := _nearest_back_wall_floor(fc, center, 6)
			if rect.has_point(anchor):
				out.append({
					"at": Vector2(anchor) + Vector2(0.5, 0.5),
					"color": fcol if bool(cv.get("hall", false)) else fcol * 0.72,
					"reach": freach if bool(cv.get("hall", false)) else freach * 0.85,
					"flame": fflame,
				})
		var up_c: Vector2i = lay.get("up", Vector2i(-999999, 0))
		var entry_dir: Vector2i = lay.get("entry_dir", Vector2i(1, 0))
		var mouth_spot := up_c + entry_dir
		if fc.has(mouth_spot) and rect.has_point(mouth_spot):
			out.append({
				"at": Vector2(mouth_spot) + Vector2(0.5, 0.5),
				"color": fcol * 0.90,
				"reach": freach * 0.88,
				"flame": fflame * 0.9,
			})
	else:
		var scol := _v3(lcfg.get("cave_seep_color", [0.18, 0.48, 0.85])) * float(lcfg.get("cave_seep_power", 0.26))
		var sreach := float(lcfg.get("cave_seep_reach", 4.2))
		var sflame := float(lcfg.get("cave_seep_flame", 1.00))
		for cv: Dictionary in caverns:
			var center: Vector2i = cv.get("center", Vector2i.ZERO)
			var spot := _nearest_back_wall_floor(fc, center, 7)
			if rect.has_point(spot):
				out.append({
					"at": Vector2(spot) + Vector2(0.5, 0.5),
					"color": scol,
					"reach": sreach,
					"flame": sflame,
				})
	return out


static func _nearest_back_wall_floor(fc: Dictionary, center: Vector2i, radius: int) -> Vector2i:
	var best := center
	var best_d := 9999
	for dy in range(-radius, radius + 1):
		for dx in range(-radius, radius + 1):
			var c := center + Vector2i(dx, dy)
			if not fc.has(c):
				continue
			if not fc.has(c + Vector2i(0, -1)) or not fc.has(c + Vector2i(-1, 0)):
				var d := dx * dx + dy * dy
				if d < best_d:
					best_d = d
					best = c
	return best


# --- Plain-data snapshot (main thread, thread-safe handoff to worker) --------------------------------------------------

static func snapshot_chunk(lay: Dictionary, chunk: Vector2i, chunk_size: int = CHUNK) -> Dictionary:
	var cfg := config()
	var pad := int(cfg.get("pad_cells", 3))
	var gw := chunk_size + pad * 2
	var base := chunk * chunk_size - Vector2i(pad, pad)
	var fc: Dictionary = lay.get("floor_cells", {})
	var hide_raw: Array = cfg.get("hide_offsets", [[-1, 0], [0, -1], [-1, -1], [-2, -1], [-1, -2], [-2, -2]])
	var hide_offs: Array[Vector2i] = []
	for h: Array in hide_raw:
		hide_offs.append(Vector2i(int(h[0]), int(h[1])))

	var states := PackedByteArray()
	states.resize(gw * gw)
	var any_floor := false
	for gy in gw:
		for gx in gw:
			var c := base + Vector2i(gx, gy)
			if fc.has(c):
				states[gy * gw + gx] = F
				any_floor = true
			else:
				var low := false
				for o in hide_offs:
					if fc.has(c + o):
						low = true
						break
				states[gy * gw + gx] = L if low else T

	var portals: Array[Vector2i] = []
	if lay.has("up"):
		portals.append(lay["up"] as Vector2i)
	if lay.has("down"):
		portals.append(lay["down"] as Vector2i)

	var decline_slopes := {}
	var flat_cells := {}
	var slope_step := float(cfg.get("slope_per_cell", 0.05))
	var dcells: Array = lay.get("decline_cells", [])
	for i in dcells.size():
		var dc: Vector2i = dcells[i]
		decline_slopes[dc] = -float(i) * slope_step
		flat_cells[dc] = true
	for key: String in ["track", "entry_cells"]:
		for c: Vector2i in lay.get(key, []):
			flat_cells[c] = true

	var blocked := PackedByteArray()
	blocked.resize(gw * gw)
	var clear := int(cfg.get("buttress_clear", 2))
	var clear_list: Array[Vector2i] = []
	clear_list.append_array(portals)
	for key: String in ["entry_cells", "decline_cells", "track"]:
		for c: Vector2i in lay.get(key, []):
			clear_list.append(c)
	if lay.has("smelter"):
		clear_list.append(lay["smelter"] as Vector2i)
	for c in clear_list:
		for dy in range(-clear, clear + 1):
			for dx in range(-clear, clear + 1):
				var p := c + Vector2i(dx, dy) - base
				if p.x >= 0 and p.y >= 0 and p.x < gw and p.y < gw:
					blocked[p.y * gw + p.x] = 1
	for key: String in ["timbers", "torches"]:
		for t: Dictionary in lay.get(key, []):
			var tc: Vector2i = t["cell"]
			for dy in range(-1, 2):
				for dx in range(-1, 2):
					var p := tc + Vector2i(dx, dy) - base
					if p.x >= 0 and p.y >= 0 and p.x < gw and p.y < gw:
						blocked[p.y * gw + p.x] = 1

	var seed_val := hash([lay.get("region", Vector2i.ZERO), int(lay.get("level", 1)), String(lay.get("type", "cave"))])
	return {
		"chunk": chunk,
		"chunk_size": chunk_size,
		"pad": pad,
		"gw": gw,
		"base": base,
		"states": states,
		"blocked": blocked,
		"any_floor": any_floor,
		"portals": portals,
		"decline_slopes": decline_slopes,
		"flat_cells": flat_cells,
		"seed": seed_val,
		"cfg": cfg,
	}


# --- Pure-math Worker Mesh + Modular Rock Placement Generator ----------------------------------------------------------

static func build_chunk_data(snap: Dictionary) -> Dictionary:
	var verts := PackedVector3Array()
	var norms := PackedVector3Array()
	var colors := PackedColorArray()
	var uvs := PackedVector2Array()
	var indices := PackedInt32Array()
	var instances: Dictionary = {}

	var chunk_size: int = snap.chunk_size
	var pad: int = snap.pad
	var gw: int = snap.gw
	var base: Vector2i = snap.base
	var states: PackedByteArray = snap.states
	var blocked: PackedByteArray = snap.blocked
	var portals: Array = snap.portals
	var decline_slopes: Dictionary = snap.decline_slopes
	var flat_cells: Dictionary = snap.flat_cells
	var seed_val: int = snap.seed
	var cfg: Dictionary = snap.cfg

	var sub := int(cfg.get("subdivisions", 4))
	var wall_h := float(cfg.get("wall_height", 1.56))
	var wall_h_var := float(cfg.get("wall_height_var", 0.26))
	var mouth_rise := float(cfg.get("mouth_rise", 0.36))
	var rim_h := float(cfg.get("rim_height", 0.40))
	var rim_h_var := float(cfg.get("rim_height_var", 0.16))
	var foot_sink := float(cfg.get("foot_sink", -0.08))
	var floor_lift := float(cfg.get("floor_lift", 0.012))
	var floor_relief := float(cfg.get("floor_relief", 0.024))
	var fade_start := 0.04
	var fade_width := 0.28
	var deep_sdf := float(cfg.get("deep_rock_sdf", 1.35))
	var max_encroach := float(cfg.get("max_encroach", 0.16))

	var n_sub := chunk_size * sub
	var n_grid := n_sub + 1
	var step_u := 1.0 / float(sub)
	var chunk_origin_w := Vector2(base + Vector2i(pad, pad))

	if not bool(snap.any_floor):
		for cy in chunk_size:
			for cx in chunk_size:
				var h00 := _eval_top_height(states, gw, base, portals, chunk_origin_w.x + float(cx), chunk_origin_w.y + float(cy), wall_h, wall_h_var, rim_h, rim_h_var, mouth_rise, seed_val)
				var h10 := _eval_top_height(states, gw, base, portals, chunk_origin_w.x + float(cx + 1), chunk_origin_w.y + float(cy), wall_h, wall_h_var, rim_h, rim_h_var, mouth_rise, seed_val)
				var h11 := _eval_top_height(states, gw, base, portals, chunk_origin_w.x + float(cx + 1), chunk_origin_w.y + float(cy + 1), wall_h, wall_h_var, rim_h, rim_h_var, mouth_rise, seed_val)
				var h01 := _eval_top_height(states, gw, base, portals, chunk_origin_w.x + float(cx), chunk_origin_w.y + float(cy + 1), wall_h, wall_h_var, rim_h, rim_h_var, mouth_rise, seed_val)
				_emit_black_quad_heights(verts, norms, colors, uvs, indices, float(cx), float(cy), float(cx + 1), float(cy + 1), h00, h10, h11, h01)
		return {"verts": verts, "norms": norms, "colors": colors, "uvs": uvs, "indices": indices, "instances": instances, "wall_count": 0}

	var csdf := PackedFloat32Array()
	var top_h := PackedFloat32Array()
	var floor_y := PackedFloat32Array()
	var floor_n := PackedVector3Array()
	csdf.resize(n_grid * n_grid)
	top_h.resize(n_grid * n_grid)
	floor_y.resize(n_grid * n_grid)
	floor_n.resize(n_grid * n_grid)

	for iz in n_grid:
		var wz := chunk_origin_w.y + float(iz) * step_u
		for ix in n_grid:
			var wx := chunk_origin_w.x + float(ix) * step_u
			var idx := iz * n_grid + ix

			var sd := _cell_box_sdf(states, gw, base, wx, wz)
			var n1 := _fbm2(wx * 0.44 + 13.7, wz * 0.44 - 9.3, seed_val)
			var n2 := _fbm2(wx * 1.25 - 5.1, wz * 1.25 + 21.4, seed_val + 77)
			var org := n1 * 0.68 + n2 * 0.32
			# Recess the watertight backing core +0.26..+0.44u INSIDE solid rock so 100% of visible wall faces
			# are massive interlocking Blender-sculpted Cycles-baked cliff & broken-rim modules!
			var shift := lerpf(0.26, 0.44, org)
			csdf[idx] = sd - shift

			top_h[idx] = _eval_top_height(states, gw, base, portals, wx, wz, wall_h, wall_h_var, rim_h, rim_h_var, mouth_rise, seed_val)
			floor_y[idx] = _eval_floor_y(wx, wz, csdf[idx], floor_lift, floor_relief, decline_slopes, flat_cells, seed_val)

	# Exact world-space central-difference floor normals (bit-for-bit identical across chunk borders -> ZERO floor seams!)
	for iz in n_grid:
		var wz := chunk_origin_w.y + float(iz) * step_u
		for ix in n_grid:
			var wx := chunk_origin_w.x + float(ix) * step_u
			var idx := iz * n_grid + ix
			var fy_px := floor_y[iz * n_grid + (ix + 1)] if ix + 1 < n_grid else _eval_floor_y(wx + step_u, wz, csdf[idx], floor_lift, floor_relief, decline_slopes, flat_cells, seed_val)
			var fy_nx := floor_y[iz * n_grid + (ix - 1)] if ix > 0 else _eval_floor_y(wx - step_u, wz, csdf[idx], floor_lift, floor_relief, decline_slopes, flat_cells, seed_val)
			var fy_pz := floor_y[(iz + 1) * n_grid + ix] if iz + 1 < n_grid else _eval_floor_y(wx, wz + step_u, csdf[idx], floor_lift, floor_relief, decline_slopes, flat_cells, seed_val)
			var fy_nz := floor_y[(iz - 1) * n_grid + ix] if iz > 0 else _eval_floor_y(wx, wz - step_u, csdf[idx], floor_lift, floor_relief, decline_slopes, flat_cells, seed_val)
			var dydx := (fy_px - fy_nx) / (2.0 * step_u)
			var dydz := (fy_pz - fy_nz) / (2.0 * step_u)
			floor_n[idx] = Vector3(-dydx * 1.35, 1.0, -dydz * 1.35).normalized()

	var wall_vert_count := 0
	for cy in chunk_size:
		for cx in chunk_size:
			var gx := cx + pad
			var gz := cy + pad
			var on_chunk_edge := (cx == 0 or cy == 0 or cx == chunk_size - 1 or cy == chunk_size - 1)
			var all_deep := not on_chunk_edge and states[gz * gw + gx] != F
			if all_deep:
				for sz in sub + 1:
					var row := (cy * sub + sz) * n_grid + cx * sub
					for sx in sub + 1:
						if csdf[row + sx] < deep_sdf:
							all_deep = false
							break
					if not all_deep:
						break
			if all_deep:
				var i00 := (cy * sub) * n_grid + (cx * sub)
				var i10 := (cy * sub) * n_grid + ((cx + 1) * sub)
				var i11 := ((cy + 1) * sub) * n_grid + ((cx + 1) * sub)
				var i01 := ((cy + 1) * sub) * n_grid + (cx * sub)
				_emit_black_quad_heights(
					verts, norms, colors, uvs, indices,
					float(cx), float(cy), float(cx + 1), float(cy + 1),
					top_h[i00], top_h[i10], top_h[i11], top_h[i01]
				)
				continue

			for sz in sub:
				var iz := cy * sub + sz
				var z0 := float(iz) * step_u
				var z1 := float(iz + 1) * step_u
				for sx in sub:
					var ix := cx * sub + sx
					var x0 := float(ix) * step_u
					var x1 := float(ix + 1) * step_u

					var k00 := iz * n_grid + ix
					var k10 := iz * n_grid + (ix + 1)
					var k11 := (iz + 1) * n_grid + (ix + 1)
					var k01 := (iz + 1) * n_grid + ix

					var v00 := csdf[k00]
					var v10 := csdf[k10]
					var v11 := csdf[k11]
					var v01 := csdf[k01]

					var mask := (1 if v00 >= 0.0 else 0) | (2 if v10 >= 0.0 else 0) | (4 if v11 >= 0.0 else 0) | (8 if v01 >= 0.0 else 0)

					if mask == 0:
						var p00 := Vector3(x0, floor_y[k00], z0)
						var p10 := Vector3(x1, floor_y[k10], z0)
						var p11 := Vector3(x1, floor_y[k11], z1)
						var p01 := Vector3(x0, floor_y[k01], z1)
						_emit_floor_poly(
							verts, norms, colors, uvs, indices,
							[p00, p10, p11, p01],
							[floor_n[k00], floor_n[k10], floor_n[k11], floor_n[k01]],
							[-v00, -v10, -v11, -v01]
						)
					elif mask == 15:
						var p00 := Vector3(x0, top_h[k00], z0)
						var p10 := Vector3(x1, top_h[k10], z0)
						var p11 := Vector3(x1, top_h[k11], z1)
						var p01 := Vector3(x0, top_h[k01], z1)
						_emit_cap_poly(verts, norms, colors, uvs, indices, [p00, p10, p11, p01], [v00, v10, v11, v01], fade_start, fade_width, chunk_origin_w, seed_val)
					else:
						var corners_xz: Array[Vector2] = [Vector2(x0, z0), Vector2(x1, z0), Vector2(x1, z1), Vector2(x0, z1)]
						var vals: Array[float] = [v00, v10, v11, v01]
						var hs: Array[float] = [top_h[k00], top_h[k10], top_h[k11], top_h[k01]]
						var fys: Array[float] = [floor_y[k00], floor_y[k10], floor_y[k11], floor_y[k01]]
						var fns: Array[Vector3] = [floor_n[k00], floor_n[k10], floor_n[k11], floor_n[k01]]
						wall_vert_count += _emit_mixed_subcell(
							verts, norms, colors, uvs, indices,
							corners_xz, vals, hs, fys, fns, mask,
							chunk_origin_w, states, gw, base,
							foot_sink, fade_start, fade_width, max_encroach, seed_val
						)

	# Place Blender-sculpted, Cycles-AO-baked modular cliff columns, broken front rims, wall-foot boulders,
	# scattered 3D floor scree, stalagmite spires, and owner TRELLIS rock piles!
	_plan_modular_rocks(
		instances, states, blocked, portals, gw, base, chunk_size, pad,
		chunk_origin_w, wall_h, rim_h, mouth_rise, seed_val, cfg
	)

	return {
		"verts": verts,
		"norms": norms,
		"colors": colors,
		"uvs": uvs,
		"indices": indices,
		"instances": instances,
		"wall_count": wall_vert_count,
	}


static func build_mesh_from_data(data: Dictionary) -> ArrayMesh:
	var mesh := ArrayMesh.new()
	var verts: PackedVector3Array = data.verts
	if verts.is_empty():
		return mesh
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = data.norms
	arrays[Mesh.ARRAY_COLOR] = data.colors
	arrays[Mesh.ARRAY_TEX_UV] = data.uvs
	arrays[Mesh.ARRAY_INDEX] = data.indices
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


# --- Blender-Sculpted Modular Rock Placement (100% deterministic, worker-thread pure math) -----------------------------

static func _add_inst(instances: Dictionary, pid: String, pos: Vector3, yaw: float, scale3: Vector3) -> void:
	if not instances.has(pid):
		instances[pid] = []
	var b := Basis(Vector3.UP, yaw).scaled(scale3)
	(instances[pid] as Array).append(Transform3D(b, pos))


static func _plan_modular_rocks(
	instances: Dictionary,
	states: PackedByteArray, blocked: PackedByteArray, portals: Array,
	gw: int, base: Vector2i, chunk_size: int, pad: int,
	chunk_origin_w: Vector2, wall_h: float, rim_h: float, mouth_rise: float,
	seed_val: int, cfg: Dictionary
) -> void:
	var cliffs := ["mi_rock_cliff_a", "mi_rock_cliff_b", "mi_rock_cliff_c"]
	var rims := ["mi_rock_rim_a", "mi_rock_rim_b", "mi_rock_rim_c"]
	var boulders := ["mi_rock_boulder_a", "mi_rock_boulder_b", "mi_rock_boulder_c"]
	var screes := ["mi_rock_scree_a", "mi_rock_scree_b"]
	var stalags := ["mi_rock_stalag_a", "mi_rock_stalag_b"]
	var owner_piles := ["st_rock_pile_a", "st_rock_pile_b"]

	var talus_chance := float(cfg.get("talus_chance", 0.90))
	var stal_chance := float(cfg.get("stalagmite_chance", 0.30))

	for cy in chunk_size:
		for cx in chunk_size:
			var gx := cx + pad
			var gz := cy + pad
			var st := states[gz * gw + gx]
			var world_c := base + Vector2i(gx, gz)
			var cell_mid := Vector2(float(cx) + 0.5, float(cy) + 0.5)

			if st == F:
				# 1. Inside 90-degree rock corners (rock on BOTH -X and -Z of floor cell):
				#    Tuck an angled cliff column behind the corner + optional stalagmite spire or owner rock pile!
				var rock_nx := gx > 0 and states[gz * gw + (gx - 1)] == T
				var rock_nz := gz > 0 and states[(gz - 1) * gw + gx] == T
				var is_blk := blocked[gz * gw + gx] != 0
				if rock_nx and rock_nz:
					var cdice := hash([seed_val, world_c, 401])
					var crng := RandomNumberGenerator.new()
					crng.seed = cdice
					# Diagonal corner cliff column sits inside (-1,-1) rock cell, facing (+1,+1) to erase 90-deg crease
					var cpos := Vector2(float(cx) - 0.36, float(cy) - 0.36)
					var cyaw := atan2(1.0, 1.0) + crng.randf_range(-0.18, 0.18)
					var ch_scale := (wall_h / 1.62) * crng.randf_range(0.94, 1.12)
					_add_inst(
						instances, cliffs[posmod(cdice, 3)],
						Vector3(cpos.x, -0.04, cpos.y), cyaw,
						Vector3(crng.randf_range(0.92, 1.12), ch_scale, crng.randf_range(0.88, 1.04))
					)
					if not is_blk:
						if crng.randf() < 0.55:
							# Multi-tiered stalagmite spire nestled snugly in dark corner
							var sp := Vector2(float(cx) + 0.04, float(cy) + 0.04)
							var ss := crng.randf_range(0.68, 0.96)
							_add_inst(
								instances, stalags[posmod(cdice + 5, 2)],
								Vector3(sp.x, -0.02, sp.y), crng.randf_range(0.0, TAU),
								Vector3(ss, crng.randf_range(0.65, 1.05), ss)
							)
						elif crng.randf() < 0.70:
							# Owner's finished TRELLIS rock pile nestled in dark cave corner
							var rp := Vector2(float(cx) + 0.06, float(cy) + 0.06)
							var rs := crng.randf_range(0.42, 0.56)
							_add_inst(
								instances, owner_piles[posmod(cdice + 11, 2)],
								Vector3(rp.x, -0.03, rp.y), crng.randf_range(0.0, TAU),
								Vector3(rs, rs * crng.randf_range(0.85, 1.05), rs)
							)

				# 2. Natural rubble clustering: sparse angular scree ONLY in natural pockets near wall margins
				#    (ZERO flat cardboard cutout slabs, ZERO uniform pepper-flake floor scatter!)
				if not is_blk:
					var near_wall := false
					for d2: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1), Vector2i(1, 1), Vector2i(-1, -1)]:
						var nx2 := gx + d2.x
						var nz2 := gz + d2.y
						if nx2 >= 0 and nz2 >= 0 and nx2 < gw and nz2 < gw and states[nz2 * gw + nx2] != F:
							near_wall = true
							break
					var sdice := hash([seed_val, world_c, 709])
					var srng := RandomNumberGenerator.new()
					srng.seed = sdice
					var cluster_n := _fbm2(float(world_c.x) * 0.42 + 9.1, float(world_c.y) * 0.42 - 6.3, seed_val + 173)
					var chance := 0.62 if near_wall else (0.36 if cluster_n > 0.60 else 0.08)
					if srng.randf() < chance:
						var sp := cell_mid + Vector2(srng.randf_range(-0.34, 0.34), srng.randf_range(-0.34, 0.34))
						var sw := srng.randf_range(0.70, 1.15) if near_wall else srng.randf_range(0.50, 0.85)
						var sh := srng.randf_range(0.45, 0.78) if near_wall else srng.randf_range(0.30, 0.52)
						_add_inst(
							instances, screes[posmod(sdice, 2)],
							Vector3(sp.x, -0.002, sp.y), srng.randf_range(0.0, TAU),
							Vector3(sw, sh, sw)
						)
				continue

			if st == T:
				# Monumental fractured back-wall cliff columns facing adjacent floor cells!
				# Local GLB front is +Z (max front skirt at +0.46), back fade is -Z.
				# Placing center at cell_mid + out_v * 0.08 keeps front skirt strictly <= +0.08u into floor cell!
				var floor_dirs: Array[Vector2i] = []
				for d: Vector2i in [Vector2i(0, 1), Vector2i(1, 0), Vector2i(0, -1), Vector2i(-1, 0)]:
					var fx := gx + d.x
					var fz := gz + d.y
					if fx >= 0 and fz >= 0 and fx < gw and fz < gw and states[fz * gw + fx] == F:
						floor_dirs.append(d)

				# Also catch outer diagonal rock corner touching floor diagonally (e.g., (+1, +1) is floor)
				if floor_dirs.is_empty():
					for diag: Vector2i in [Vector2i(1, 1), Vector2i(-1, 1), Vector2i(1, -1), Vector2i(-1, -1)]:
						var fx := gx + diag.x
						var fz := gz + diag.y
						if fx >= 0 and fz >= 0 and fx < gw and fz < gw and states[fz * gw + fx] == F:
							var out_v := Vector2(diag).normalized()
							var ddice := hash([seed_val, world_c, diag, 29])
							var drng := RandomNumberGenerator.new()
							drng.seed = ddice
							var pos2 := cell_mid + out_v * 0.14
							var yaw := atan2(out_v.x, out_v.y) + drng.randf_range(-0.22, 0.22)
							var h_sc := (wall_h / 1.62) * drng.randf_range(0.88, 1.12)
							_add_inst(
								instances, cliffs[posmod(ddice, 3)],
								Vector3(pos2.x, -0.05, pos2.y), yaw,
								Vector3(drng.randf_range(0.84, 1.04), h_sc, drng.randf_range(0.82, 0.98))
							)
							break
					continue

				# Compute portal mouth rise near mine/cave entrance
				var extra_h := 0.0
				var wx_c := chunk_origin_w.x + cell_mid.x
				var wz_c := chunk_origin_w.y + cell_mid.y
				for pt: Vector2i in portals:
					var dp := Vector2(wx_c - (float(pt.x) + 0.5), wz_c - (float(pt.y) + 0.5)).length()
					if dp < 3.2:
						extra_h = maxf(extra_h, mouth_rise * smoothstep(3.2, 0.8, dp))

				for d: Vector2i in floor_dirs:
					var fx := gx + d.x
					var fz := gz + d.y
					var out_v := Vector2(d)
					var along := Vector2(-out_v.y, out_v.x)
					var dice := hash([seed_val, world_c, d, 11])
					var rng := RandomNumberGenerator.new()
					rng.seed = dice
					var is_blk := blocked[gz * gw + gx] != 0 or blocked[fz * gw + fx] != 0

					# Primary sculpted cliff column (massive & wide so neighboring columns interlock 100% wall-to-wall!)
					var pos2 := cell_mid + out_v * rng.randf_range(0.04, 0.10) + along * rng.randf_range(-0.08, 0.08)
					var yaw := atan2(out_v.x, out_v.y) + rng.randf_range(-0.14, 0.14)
					var h_sc := ((wall_h + extra_h) / 1.65) * rng.randf_range(0.92, 1.14)
					var w_sc := rng.randf_range(0.92, 1.12)
					var d_sc := rng.randf_range(0.86, 1.00)
					_add_inst(
						instances, cliffs[posmod(dice, 3)],
						Vector3(pos2.x, -0.06, pos2.y), yaw,
						Vector3(w_sc, h_sc, d_sc)
					)

					# Continuous banked 60/30/10 angular talus boulders sealing EVERY straight back-wall run (ZERO exposed seams!)
					for b_idx in 3:
						var side_off := (-0.34 + float(b_idx) * 0.34) + rng.randf_range(-0.10, 0.10)
						var bp := cell_mid + out_v * rng.randf_range(0.28, 0.44) + along * side_off
						var bs := rng.randf_range(0.76, 1.06) if b_idx != 1 else rng.randf_range(0.62, 0.90)
						_add_inst(
							instances, boulders[posmod(dice + 7 + b_idx * 5, 3)],
							Vector3(bp.x, -0.04, bp.y), yaw + rng.randf_range(-0.65, 0.65),
							Vector3(bs * rng.randf_range(0.92, 1.24), bs * rng.randf_range(0.76, 1.12), bs * rng.randf_range(0.78, 0.96))
						)

					# Dense mid-scale embedded cobble & scree fan spilling from EVERY wall foot onto outer margin of floor
					for s_idx in 2:
						var sp := cell_mid + out_v * rng.randf_range(0.50, 0.80) + along * ((-0.26 if s_idx == 0 else 0.26) + rng.randf_range(-0.16, 0.16))
						var sw := rng.randf_range(0.88, 1.28)
						_add_inst(
							instances, screes[posmod(dice + 13 + s_idx * 3, 2)],
							Vector3(sp.x, -0.002, sp.y), rng.randf_range(0.0, TAU),
							Vector3(sw, rng.randf_range(0.72, 1.08), sw)
						)

					# Occasional stalagmite spire or owner TRELLIS rock pile tucked against wall recess
					if not is_blk and d in [Vector2i(0, 1), Vector2i(1, 0)]:
						var r_extra := _cell_hash01(world_c, d + Vector2i(59, 43), seed_val)
						if r_extra < stal_chance * 0.55:
							var stp := cell_mid + out_v * rng.randf_range(0.34, 0.44) + along * rng.randf_range(-0.26, 0.26)
							var sts := rng.randf_range(0.60, 0.88)
							_add_inst(
								instances, stalags[posmod(dice + 19, 2)],
								Vector3(stp.x, -0.03, stp.y), rng.randf_range(0.0, TAU),
								Vector3(sts, rng.randf_range(0.55, 0.88), sts)
							)
						elif r_extra > 0.86:
							# Owner's finished TRELLIS rock pile tucked tightly along back wall foot!
							var op := cell_mid + out_v * 0.38 + along * rng.randf_range(-0.22, 0.22)
							var os := rng.randf_range(0.36, 0.48)
							_add_inst(
								instances, owner_piles[posmod(dice + 23, 2)],
								Vector3(op.x, -0.03, op.y), yaw + rng.randf_range(-0.4, 0.4),
								Vector3(os, os * rng.randf_range(0.85, 1.08), os * 0.82)
							)

			elif st == L:
				# Jagged broken low foreground rim (~0.35-0.60u tall, matching Image 2!)
				var floor_dirs: Array[Vector2i] = []
				for d: Vector2i in [Vector2i(0, -1), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(1, 0)]:
					var fx := gx + d.x
					var fz := gz + d.y
					if fx >= 0 and fz >= 0 and fx < gw and fz < gw and states[fz * gw + fx] == F:
						floor_dirs.append(d)

				if floor_dirs.is_empty():
					# Outer diagonal rim corner touching floor diagonally (fills corner cleanly with jagged rock!)
					for diag: Vector2i in [Vector2i(-1, -1), Vector2i(1, -1), Vector2i(-1, 1), Vector2i(1, 1)]:
						var fx := gx + diag.x
						var fz := gz + diag.y
						if fx >= 0 and fz >= 0 and fx < gw and fz < gw and states[fz * gw + fx] == F:
							var out_v := Vector2(diag).normalized()
							var ddice := hash([seed_val, world_c, diag, 61])
							var drng := RandomNumberGenerator.new()
							drng.seed = ddice
							var pos2 := cell_mid + out_v * 0.16
							var yaw := atan2(out_v.x, out_v.y) + drng.randf_range(-0.24, 0.24)
							var h_sc := (rim_h / 0.48) * drng.randf_range(0.78, 1.25)
							_add_inst(
								instances, rims[posmod(ddice, 3)],
								Vector3(pos2.x, -0.04, pos2.y), yaw,
								Vector3(drng.randf_range(0.82, 1.06), h_sc, drng.randf_range(0.82, 1.02))
							)
							break
					continue

				for d: Vector2i in floor_dirs:
					var out_v := Vector2(d)
					var along := Vector2(-out_v.y, out_v.x)
					var dice := hash([seed_val, world_c, d, 53])
					var rng := RandomNumberGenerator.new()
					rng.seed = dice
					var rpos := cell_mid + out_v * rng.randf_range(0.12, 0.22) + along * rng.randf_range(-0.12, 0.12)
					var yaw := atan2(out_v.x, out_v.y) + rng.randf_range(-0.22, 0.22)
					var h_sc := (rim_h / 0.48) * rng.randf_range(0.72, 1.30)
					_add_inst(
						instances, rims[posmod(dice, 3)],
						Vector3(rpos.x, -0.04, rpos.y), yaw,
						Vector3(rng.randf_range(0.86, 1.12), h_sc, rng.randf_range(0.80, 1.00))
					)
					# Ground rim inner edge with low angular boulders & scree pebbles
					if rng.randf() < 0.72:
						var bp := cell_mid + out_v * rng.randf_range(0.36, 0.46) + along * rng.randf_range(-0.30, 0.30)
						var bs := rng.randf_range(0.58, 0.84)
						_add_inst(
							instances, boulders[posmod(dice + 5, 3)],
							Vector3(bp.x, -0.02, bp.y), rng.randf_range(0.0, TAU),
							Vector3(bs, bs * rng.randf_range(0.65, 0.95), bs * 0.85)
						)


# --- Height, Topography & SDF Helpers ----------------------------------------------------------------------------------

static func _eval_floor_y(wx: float, wz: float, c_val: float, floor_lift: float, relief: float, decline_slopes: Dictionary, _flat_cells: Dictionary, seed_val: int) -> float:
	var fy := floor_lift
	var cell_k := Vector2i(floori(wx), floori(wz))
	if decline_slopes.has(cell_k):
		return fy + float(decline_slopes[cell_k])
	var rx := wx * 0.80 - wz * 0.60
	var rz := wx * 0.60 + wz * 0.80
	var rx2 := wx * 0.54 + wz * 0.84
	var rz2 := -wx * 0.84 + wz * 0.54
	var d := maxf(-c_val, 0.0)
	var roll := (_fbm2(rx * 0.42 + 7.1, rz * 0.42 - 13.4, seed_val + 29) - 0.5) * 0.72 * relief
	var micro := (_fbm2(rx2 * 0.95 - 3.2, rz2 * 0.95 + 11.7, seed_val + 83) - 0.5) * 0.28 * relief
	var wall_skirt := (1.0 - smoothstep(0.0, 0.95, d)) * 0.022
	return fy + roll + micro + wall_skirt


static func _eval_top_height(states: PackedByteArray, gw: int, base: Vector2i, portals: Array, wx: float, wz: float, wall_h: float, wall_h_var: float, rim_h: float, rim_h_var: float, mouth_rise: float, seed_val: int) -> float:
	var tall_w := _tall_weight(states, gw, base, wx, wz)
	var rx := wx * 0.80 - wz * 0.60
	var rz := wx * 0.60 + wz * 0.80
	var crest_n := _fbm2(rx * 0.65 + 31.2, rz * 0.65 + 17.8, seed_val + 19)
	var crag := _ridge2(rx * 1.55 - 4.0, rz * 1.55 + 8.0, seed_val + 53)
	var h_tall := wall_h - 0.06 + (crest_n - 0.45) * 1.6 * wall_h_var + (crag - 0.5) * 0.16
	var h_rim := rim_h * 0.65 + (crest_n - 0.45) * rim_h_var
	var h := lerpf(h_rim, h_tall, tall_w)

	for pt: Vector2i in portals:
		var dp := Vector2(wx - (float(pt.x) + 0.5), wz - (float(pt.y) + 0.5)).length()
		if dp < 3.2:
			h += mouth_rise * smoothstep(3.2, 0.8, dp) * tall_w

	var gx := clampi(floori(wx) - base.x, 0, gw - 1)
	var gz := clampi(floori(wz) - base.y, 0, gw - 1)
	if states[gz * gw + gx] == L:
		h = minf(h, rim_h + 0.06)
	return h


static func _cell_box_sdf(states: PackedByteArray, gw: int, base: Vector2i, wx: float, wz: float) -> float:
	var cx := floori(wx)
	var cz := floori(wz)
	var gx := clampi(cx - base.x, 0, gw - 1)
	var gz := clampi(cz - base.y, 0, gw - 1)
	var is_floor := states[gz * gw + gx] == F

	var best_sq := 4.0
	for dz in range(-2, 3):
		var ngz := gz + dz
		if ngz < 0 or ngz >= gw:
			continue
		var cell_z0 := float(base.y + ngz)
		var cell_z1 := cell_z0 + 1.0
		var qz := clampf(wz, cell_z0, cell_z1) - wz
		for dx in range(-2, 3):
			var ngx := gx + dx
			if ngx < 0 or ngx >= gw:
				continue
			var other_floor := states[ngz * gw + ngx] == F
			if other_floor == is_floor:
				continue
			var cell_x0 := float(base.x + ngx)
			var cell_x1 := cell_x0 + 1.0
			var qx := clampf(wx, cell_x0, cell_x1) - wx
			var d2 := qx * qx + qz * qz
			if d2 < best_sq:
				best_sq = d2
	var d := sqrt(best_sq)
	return -d if is_floor else d


static func _tall_weight(states: PackedByteArray, gw: int, base: Vector2i, wx: float, wz: float) -> float:
	var sum_w := 0.0
	var sum_t := 0.0
	var cx := floori(wx)
	var cz := floori(wz)
	for dz in range(-1, 2):
		var gz := cz + dz - base.y
		if gz < 0 or gz >= gw:
			continue
		var dy := (float(cz + dz) + 0.5) - wz
		for dx in range(-1, 2):
			var gx := cx + dx - base.x
			if gx < 0 or gx >= gw:
				continue
			var st := states[gz * gw + gx]
			if st == F:
				continue
			var dx_f := (float(cx + dx) + 0.5) - wx
			var w := exp(-(dx_f * dx_f + dy * dy) * 3.0)
			sum_w += w
			if st == T:
				sum_t += w
	return sum_t / sum_w if sum_w > 1e-5 else 0.0


static func _emit_black_quad_heights(verts: PackedVector3Array, norms: PackedVector3Array, colors: PackedColorArray, uvs: PackedVector2Array, indices: PackedInt32Array, x0: float, z0: float, x1: float, z1: float, h00: float, h10: float, h11: float, h01: float) -> void:
	var base_i := verts.size()
	verts.append(Vector3(x0, h00, z0))
	verts.append(Vector3(x1, h10, z0))
	verts.append(Vector3(x1, h11, z1))
	verts.append(Vector3(x0, h01, z1))
	var c := Color(0.0, 1.0, 0.0, 0.5)
	for _k in 4:
		norms.append(Vector3.UP)
		colors.append(c)
		uvs.append(Vector2(1.0, 0.0))
	indices.append_array([base_i, base_i + 1, base_i + 2, base_i, base_i + 2, base_i + 3])


static func _emit_floor_poly(verts: PackedVector3Array, norms: PackedVector3Array, colors: PackedColorArray, uvs: PackedVector2Array, indices: PackedInt32Array, pts: Array[Vector3], nrms: Array[Vector3], dists: Array[float]) -> void:
	var n := pts.size()
	if n < 3:
		return
	var base_i := verts.size()
	for i in n:
		var d := maxf(dists[i], 0.0)
		var open_v := clampf(0.06 + 0.94 * smoothstep(0.18, 1.28, d), 0.06, 1.0)
		var wall_u := clampf((d - 0.16) / 1.8, 0.0, 1.0)
		var apron := 1.0 - smoothstep(0.12, 1.22, d)
		verts.append(pts[i])
		norms.append(nrms[i])
		colors.append(Color(open_v, 0.0, 1.0, 0.5))
		uvs.append(Vector2(wall_u, apron))
	for i in range(1, n - 1):
		_append_tri_oriented(verts, indices, base_i, base_i + i, base_i + i + 1, Vector3.UP)


static func _emit_cap_poly(verts: PackedVector3Array, norms: PackedVector3Array, colors: PackedColorArray, uvs: PackedVector2Array, indices: PackedInt32Array, pts: Array[Vector3], sdfs: Array[float], fade_start: float, fade_width: float, chunk_origin_w: Vector2, seed_val: int) -> void:
	var n := pts.size()
	if n < 3:
		return
	var base_i := verts.size()
	for i in n:
		var d := maxf(sdfs[i], 0.0)
		var bf := smoothstep(fade_start, fade_start + fade_width, d)
		var wx := chunk_origin_w.x + pts[i].x
		var wz := chunk_origin_w.y + pts[i].z
		var rv := _fbm2(wx * 0.65, wz * 0.65, seed_val + 101)
		verts.append(pts[i])
		norms.append(Vector3.UP)
		colors.append(Color(0.22 * (1.0 - bf), bf, 0.0, rv))
		uvs.append(Vector2(1.0, 0.0))
	for i in range(1, n - 1):
		_append_tri_oriented(verts, indices, base_i, base_i + i, base_i + i + 1, Vector3.UP)


static func _emit_mixed_subcell(
	verts: PackedVector3Array, norms: PackedVector3Array, colors: PackedColorArray, uvs: PackedVector2Array, indices: PackedInt32Array,
	corners: Array[Vector2], vals: Array[float], hs: Array[float], fys: Array[float], fns: Array[Vector3], mask: int,
	chunk_origin_w: Vector2, states: PackedByteArray, gw: int, base: Vector2i,
	foot_sink: float, fade_start: float, fade_width: float, max_encroach: float, seed_val: int
) -> int:
	var cross_xz: Array[Vector2] = [Vector2.ZERO, Vector2.ZERO, Vector2.ZERO, Vector2.ZERO]
	var cross_h: Array[float] = [0.0, 0.0, 0.0, 0.0]
	var cross_fy: Array[float] = [0.0, 0.0, 0.0, 0.0]
	var cross_fn: Array[Vector3] = [Vector3.UP, Vector3.UP, Vector3.UP, Vector3.UP]
	var has_cross: Array[bool] = [false, false, false, false]
	for e in 4:
		var e2 := (e + 1) & 3
		var r1 := vals[e] >= 0.0
		var r2 := vals[e2] >= 0.0
		if r1 != r2:
			var denom := vals[e2] - vals[e]
			var t := clampf(-vals[e] / denom, 0.02, 0.98) if absf(denom) > 1e-6 else 0.5
			cross_xz[e] = corners[e].lerp(corners[e2], t)
			cross_h[e] = lerpf(hs[e], hs[e2], t)
			cross_fy[e] = lerpf(fys[e], fys[e2], t)
			cross_fn[e] = fns[e].lerp(fns[e2], t).normalized()
			has_cross[e] = true

	var wall_added := 0

	if mask == 5 or mask == 10:
		var vc := 0.25 * (vals[0] + vals[1] + vals[2] + vals[3])
		var rock_joins := vc >= 0.0
		var rock_pair := [0, 2] if mask == 5 else [1, 3]
		var floor_pair := [1, 3] if mask == 5 else [0, 2]
		if rock_joins:
			for fi: int in floor_pair:
				var prev_e := (fi + 3) & 3
				var next_e := fi
				var fp: Array[Vector3] = [
					Vector3(corners[fi].x, fys[fi], corners[fi].y),
					Vector3(cross_xz[next_e].x, cross_fy[next_e], cross_xz[next_e].y),
					Vector3(cross_xz[prev_e].x, cross_fy[prev_e], cross_xz[prev_e].y),
				]
				_emit_floor_poly(verts, norms, colors, uvs, indices, fp, [fns[fi], cross_fn[next_e], cross_fn[prev_e]], [-vals[fi], 0.0, 0.0])
				wall_added += _emit_backing_wall(
					verts, norms, colors, uvs, indices,
					cross_xz[next_e], cross_h[next_e], cross_fy[next_e],
					cross_xz[prev_e], cross_h[prev_e], cross_fy[prev_e],
					chunk_origin_w, states, gw, base, foot_sink, seed_val
				)
			var rp: Array[Vector3] = []
			var rs: Array[float] = []
			for i in 4:
				if vals[i] >= 0.0:
					rp.append(Vector3(corners[i].x, hs[i], corners[i].y))
					rs.append(vals[i])
				if has_cross[i]:
					rp.append(Vector3(cross_xz[i].x, cross_h[i], cross_xz[i].y))
					rs.append(0.0)
			_emit_cap_poly(verts, norms, colors, uvs, indices, rp, rs, fade_start, fade_width, chunk_origin_w, seed_val)
		else:
			for ri: int in rock_pair:
				var prev_e := (ri + 3) & 3
				var next_e := ri
				var rp: Array[Vector3] = [
					Vector3(corners[ri].x, hs[ri], corners[ri].y),
					Vector3(cross_xz[next_e].x, cross_h[next_e], cross_xz[next_e].y),
					Vector3(cross_xz[prev_e].x, cross_h[prev_e], cross_xz[prev_e].y),
				]
				_emit_cap_poly(verts, norms, colors, uvs, indices, rp, [vals[ri], 0.0, 0.0], fade_start, fade_width, chunk_origin_w, seed_val)
				wall_added += _emit_backing_wall(
					verts, norms, colors, uvs, indices,
					cross_xz[prev_e], cross_h[prev_e], cross_fy[prev_e],
					cross_xz[next_e], cross_h[next_e], cross_fy[next_e],
					chunk_origin_w, states, gw, base, foot_sink, seed_val
				)
			var fp: Array[Vector3] = []
			var fn_arr: Array[Vector3] = []
			var fd: Array[float] = []
			for i in 4:
				if vals[i] < 0.0:
					fp.append(Vector3(corners[i].x, fys[i], corners[i].y))
					fn_arr.append(fns[i])
					fd.append(-vals[i])
				if has_cross[i]:
					fp.append(Vector3(cross_xz[i].x, cross_fy[i], cross_xz[i].y))
					fn_arr.append(cross_fn[i])
					fd.append(0.0)
			_emit_floor_poly(verts, norms, colors, uvs, indices, fp, fn_arr, fd)
		return wall_added

	var rock_pts: Array[Vector3] = []
	var rock_sdfs: Array[float] = []
	var floor_pts: Array[Vector3] = []
	var floor_nrms: Array[Vector3] = []
	var floor_ds: Array[float] = []
	var e_f2r := -1
	var e_r2f := -1

	for i in 4:
		var is_r := vals[i] >= 0.0
		if is_r:
			rock_pts.append(Vector3(corners[i].x, hs[i], corners[i].y))
			rock_sdfs.append(vals[i])
		else:
			floor_pts.append(Vector3(corners[i].x, fys[i], corners[i].y))
			floor_nrms.append(fns[i])
			floor_ds.append(-vals[i])
		if has_cross[i]:
			rock_pts.append(Vector3(cross_xz[i].x, cross_h[i], cross_xz[i].y))
			rock_sdfs.append(0.0)
			floor_pts.append(Vector3(cross_xz[i].x, cross_fy[i], cross_xz[i].y))
			floor_nrms.append(cross_fn[i])
			floor_ds.append(0.0)
			if is_r:
				e_r2f = i
			else:
				e_f2r = i

	_emit_floor_poly(verts, norms, colors, uvs, indices, floor_pts, floor_nrms, floor_ds)
	_emit_cap_poly(verts, norms, colors, uvs, indices, rock_pts, rock_sdfs, fade_start, fade_width, chunk_origin_w, seed_val)

	if e_f2r >= 0 and e_r2f >= 0:
		wall_added += _emit_backing_wall(
			verts, norms, colors, uvs, indices,
			cross_xz[e_f2r], cross_h[e_f2r], cross_fy[e_f2r],
			cross_xz[e_r2f], cross_h[e_r2f], cross_fy[e_r2f],
			chunk_origin_w, states, gw, base, foot_sink, seed_val
		)
	return wall_added


## Watertight deep-recessed dark backing wall sealing the floor to the black void cap behind the Blender rock cliffs.
static func _emit_backing_wall(
	verts: PackedVector3Array, norms: PackedVector3Array, colors: PackedColorArray, uvs: PackedVector2Array, indices: PackedInt32Array,
	a_xz: Vector2, a_h: float, a_fy: float,
	b_xz: Vector2, b_h: float, b_fy: float,
	chunk_origin_w: Vector2, states: PackedByteArray, gw: int, base: Vector2i,
	foot_sink: float, seed_val: int
) -> int:
	var seg := b_xz - a_xz
	if seg.length_squared() < 1e-8:
		return 0
	var out_seg := Vector2(-seg.y, seg.x).normalized()
	var wa := chunk_origin_w + a_xz
	var wb := chunk_origin_w + b_xz
	var na := _sdf_outward_normal(states, gw, base, wa.x, wa.y, out_seg)
	var nb := _sdf_outward_normal(states, gw, base, wb.x, wb.y, out_seg)
	var out_3d := Vector3(out_seg.x, 0.0, out_seg.y)
	var mid_w := (wa + wb) * 0.5
	var rv := _fbm2(mid_w.x * 0.65, mid_w.y * 0.65, seed_val + 101)

	var v0 := Vector3(a_xz.x, a_fy + foot_sink, a_xz.y)
	var v1 := Vector3(b_xz.x, b_fy + foot_sink, b_xz.y)
	var v2 := Vector3(b_xz.x, b_h, b_xz.y)
	var v3 := Vector3(a_xz.x, a_h, a_xz.y)
	var n_a := Vector3(na.x, 0.08, na.y).normalized()
	var n_b := Vector3(nb.x, 0.08, nb.y).normalized()

	var bi := verts.size()
	verts.append_array([v0, v1, v2, v3])
	norms.append_array([n_a, n_b, n_b, n_a])
	# Deeply occluded recessed crevice backing (openness 0.14..0.28) so cracks between cliff modules stay dark & solid!
	colors.append_array([
		Color(0.14, 0.0, 0.0, rv), Color(0.14, 0.0, 0.0, rv),
		Color(0.24, 0.16, 0.0, rv), Color(0.24, 0.16, 0.0, rv),
	])
	uvs.append_array([Vector2(0.0, 0.0), Vector2(0.0, 0.0), Vector2(1.0, 1.0), Vector2(1.0, 1.0)])
	_append_tri_oriented(verts, indices, bi, bi + 2, bi + 1, out_3d)
	_append_tri_oriented(verts, indices, bi, bi + 3, bi + 2, out_3d)
	return 4


static func _sdf_outward_normal(states: PackedByteArray, gw: int, base: Vector2i, wx: float, wz: float, fallback: Vector2) -> Vector2:
	const E := 0.18
	var gx := _cell_box_sdf(states, gw, base, wx + E, wz) - _cell_box_sdf(states, gw, base, wx - E, wz)
	var gz := _cell_box_sdf(states, gw, base, wx, wz + E) - _cell_box_sdf(states, gw, base, wx, wz - E)
	var g := Vector2(-gx, -gz)
	return g.normalized() if g.length_squared() > 1e-6 else fallback


static func _append_tri_oriented(verts: PackedVector3Array, indices: PackedInt32Array, a: int, b: int, c: int, desired: Vector3) -> void:
	var n := (verts[c] - verts[a]).cross(verts[b] - verts[a])
	if n.dot(desired) >= 0.0:
		indices.append_array([a, b, c])
	else:
		indices.append_array([a, c, b])


# --- Deterministic pure-math noise -------------------------------------------------------------------------------------

static func _hash2(ix: float, iz: float, seed_val: int) -> float:
	var n := sin(ix * 127.1 + iz * 311.7 + float(seed_val & 0xFFFF) * 0.137) * 43758.5453123
	return n - floorf(n)


static func _vnoise2(x: float, z: float, seed_val: int) -> float:
	var ix := floorf(x)
	var iz := floorf(z)
	var fx := x - ix
	var fz := z - iz
	var ux := fx * fx * (3.0 - 2.0 * fx)
	var uz := fz * fz * (3.0 - 2.0 * fz)
	var a := _hash2(ix, iz, seed_val)
	var b := _hash2(ix + 1.0, iz, seed_val)
	var c := _hash2(ix, iz + 1.0, seed_val)
	var d := _hash2(ix + 1.0, iz + 1.0, seed_val)
	return lerpf(lerpf(a, b, ux), lerpf(c, d, ux), uz)


static func _fbm2(x: float, z: float, seed_val: int) -> float:
	var v := 0.55 * _vnoise2(x, z, seed_val)
	v += 0.30 * _vnoise2(x * 2.07 + 19.3, z * 2.07 - 11.7, seed_val + 17)
	v += 0.15 * _vnoise2(x * 4.19 - 7.1, z * 4.19 + 29.5, seed_val + 37)
	return v


static func _ridge2(x: float, z: float, seed_val: int) -> float:
	return 1.0 - absf(_vnoise2(x, z, seed_val) * 2.0 - 1.0)


static func _cell_hash01(c: Vector2i, d: Vector2i, seed_val: int) -> float:
	return float(posmod(hash([seed_val, c.x, c.y, d.x, d.y]), 10000)) / 10000.0
