class_name Crypt3D
extends WorldLayer3D
## AAA Gothic Crypts & Tombs in 3D (S5-12: docs/plans/world_rebuild/stages/stage_5.md).
##
## Built per 16x16 chunk on a worker thread from a plain-data snapshot of Dungeons crypt layouts:
## - Bevelled rectangular flagstone floor slabs (worn middle, blood-free) + pure pitch-black void skirt outside walls.
## - Real bevelled staggered-ashlar masonry walls (cr_wall_plain_1..3, cr_wall_arch, cr_wall_alcove, cr_wall_niche_bones,
##   cr_wall_grille, cr_wall_broken), low broken cutaway front rims (cr_stub_1..2, cr_stub_rubble), and corner piers.
## - Owner's finished TRELLIS models first (cr_torch_wall, cr_lantern_wall, cr_shackles, cr_chest, cr_floor_light,
##   cr_skull_mounted, cr_cage, st_brazier, st_statue_knight, st_statue_scholar) + sculpted gothic pillars, carved-effigy
##   sarcophagi, wax candle clusters, stepped altar, boss throne stage, stairs, urns, grates, and central star medallions.
## - Builds cleanly on LampKeeper's existing crypt lights (LampKeeper.CRYPT) + live Fx3D flames/embers on torches & braziers.

const SHADER := preload("res://shaders/world3d/cave.gdshader")
const PIECE_DIR := "res://assets/world3d/pieces/"
const CHUNK := 16

const CRYPT_SCULPT_PIECES := [
	"cr_wall_plain_1", "cr_wall_plain_2", "cr_wall_plain_3",
	"cr_wall_arch", "cr_wall_alcove", "cr_wall_niche_bones", "cr_wall_grille", "cr_wall_broken",
	"cr_stub_1", "cr_stub_2", "cr_stub_rubble",
	"cr_corner_tall", "cr_corner_stub",
	"cr_pillar_tall", "cr_pillar_broken",
	"cr_sarcophagus", "cr_sarcophagus_open",
	"cr_candle_cluster", "cr_altar", "cr_throne",
	"cr_stairs_up", "cr_stairs_down",
	"cr_iron_rail", "cr_urns", "cr_bones", "cr_rubble", "cr_cobweb",
	"cr_chandelier_fallen", "cr_floor_grate", "cr_floor_medallion", "cr_angel_statue",
]
const OWNER_IN_PIECES := [
	"cr_torch_wall", "cr_lantern_wall", "cr_shackles", "cr_chest", "cr_floor_light", "cr_skull_mounted",
]
const OWNER_OUT_PIECES := [
	"cr_cage",
]
const OWNER_LIB_PIECES := [
	"st_brazier", "st_statue_knight", "st_statue_scholar",
]

static var _floor_mat: ShaderMaterial
static var _arch_mat: ShaderMaterial
static var _owner_in_mat: ShaderMaterial
static var _owner_out_mat: ShaderMaterial
static var _owner_lib_mat: ShaderMaterial
static var _piece_meshes: Dictionary = {}
static var _piece_tris: Dictionary = {}

var _jobs: Dictionary = {}   # chunk -> {task_id, out}
var _nodes: Dictionary = {}  # chunk -> {node}
var _origin := Vector2i(1 << 30, 0)


static func ensure_piece_meshes() -> Dictionary:
	if not _piece_meshes.is_empty():
		return _piece_meshes
	var all_ids: Array[String] = []
	for arr: Array in [CRYPT_SCULPT_PIECES, OWNER_IN_PIECES, OWNER_OUT_PIECES, OWNER_LIB_PIECES]:
		for id: String in arr:
			all_ids.append(id)
	for id in all_ids:
		var path := PIECE_DIR + id + ".glb"
		if not ResourceLoader.exists(path):
			continue
		var res := load(path)
		if res is PackedScene:
			var r := (res as PackedScene).instantiate()
			var ms := r.find_children("*", "MeshInstance3D", true, false)
			if not ms.is_empty():
				var m: Mesh = (ms[0] as MeshInstance3D).mesh
				if m != null:
					_piece_meshes[id] = m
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
					_piece_tris[id] = tc
			r.free()
	return _piece_meshes


static func floor_material() -> ShaderMaterial:
	if _floor_mat != null:
		return _floor_mat
	var m := ShaderMaterial.new()
	m.shader = SHADER
	for pair: Array in [
		["rock_albedo", PIECE_DIR + "cr_stone_albedo.png"],
		["rock_nrm", PIECE_DIR + "cr_stone_nrm.png"],
		["floor_albedo", PIECE_DIR + "cr_floor_albedo.png"],
		["floor_nrm", PIECE_DIR + "cr_floor_nrm.png"],
	]:
		if ResourceLoader.exists(pair[1]):
			m.set_shader_parameter(pair[0], load(pair[1]))
	m.set_shader_parameter("prop_mode", false)
	m.set_shader_parameter("rock_tint", Vector3(0.36, 0.37, 0.40))
	m.set_shader_parameter("floor_tint", Vector3(0.36, 0.36, 0.38))
	m.set_shader_parameter("gravel_tint", Vector3(0.30, 0.31, 0.33))
	m.set_shader_parameter("ambient_col", Vector3(0.056, 0.095, 0.195))
	m.set_shader_parameter("wetness", 0.24)
	m.set_shader_parameter("puddle_level", 0.08)
	m.set_shader_parameter("ore_amount", 0.0)
	m.set_shader_parameter("crystal_amount", 0.0)
	m.set_shader_parameter("lava_glow", 0.0)
	_floor_mat = m
	return m


static func arch_material() -> ShaderMaterial:
	if _arch_mat != null:
		return _arch_mat
	var m := floor_material().duplicate() as ShaderMaterial
	m.set_shader_parameter("prop_mode", true)
	_arch_mat = m
	return m


static func owner_in_material() -> ShaderMaterial:
	if _owner_in_mat != null:
		return _owner_in_mat
	var m := SetLibrary.set_material("models_in")
	m.set_shader_parameter("stored", false)
	m.set_shader_parameter("painted", 0.0)
	m.set_shader_parameter("room", Vector2(0.0, 0.0))
	_owner_in_mat = m
	return m


static func owner_out_material() -> ShaderMaterial:
	if _owner_out_mat != null:
		return _owner_out_mat
	var m := SetLibrary.set_material("models_out")
	m.set_shader_parameter("stored", false)
	m.set_shader_parameter("painted", 0.0)
	m.set_shader_parameter("room", Vector2(0.0, 0.0))
	_owner_out_mat = m
	return m


static func owner_lib_material() -> ShaderMaterial:
	if _owner_lib_mat != null:
		return _owner_lib_mat
	var m := SetLibrary.set_material("library")
	m.set_shader_parameter("stored", false)
	m.set_shader_parameter("painted", 0.0)
	m.set_shader_parameter("room", Vector2(0.0, 0.0))
	_owner_lib_mat = m
	return m


static func material_for_piece(pid: String) -> Material:
	if pid in OWNER_IN_PIECES:
		return owner_in_material()
	if pid in OWNER_OUT_PIECES:
		return owner_out_material()
	if pid in OWNER_LIB_PIECES:
		return owner_lib_material()
	return arch_material()


# --- WorldLayer3D lifecycle --------------------------------------------------------------------------------------------

func setup(the_view: World3DView) -> void:
	super(the_view)
	ensure_piece_meshes()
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
		var n: Node3D = _nodes[chunk].node
		if is_instance_valid(n):
			n.queue_free()
		_nodes.erase(chunk)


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
					_nodes[chunk] = {"node": cn}
	for c in finished:
		_jobs.erase(c)


func finish() -> void:
	for chunk: Vector2i in _jobs.keys():
		free_chunk(chunk)


func _sync_origin() -> void:
	if _origin == Iso3D.origin:
		return
	_origin = Iso3D.origin
	var o := Vector2(float(posmod(_origin.x, 768)), float(posmod(_origin.y, 768)))
	floor_material().set_shader_parameter("origin", o)
	arch_material().set_shader_parameter("origin", o)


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
		"has_down": lay.has("down") and rect.has_point(lay["down"] as Vector2i),
		"down": lay.get("down", Vector2i.ZERO),
		"seed": seed_val,
	}


static func build_chunk_data(snap: Dictionary) -> Dictionary:
	var verts := PackedVector3Array()
	var norms := PackedVector3Array()
	var colors := PackedColorArray()
	var uvs := PackedVector2Array()
	var indices := PackedInt32Array()
	var instances: Dictionary = {}
	var fx_flames: Array[Dictionary] = []

	var rect: Rect2i = snap.rect
	var cs: int = snap.chunk_size
	var pad: int = snap.pad
	var gw: int = snap.gw
	var fg: PackedByteArray = snap.floor_grid
	var seed_val: int = snap.seed

	# 1. Floor slabs & pitch-black void skirt outside crypt walls (so crypt rooms float cleanly in pure #000000!)
	for cz in cs:
		for cx in cs:
			var gx := cx + pad
			var gz := cz + pad
			var is_f := fg[gz * gw + gx] != 0
			if is_f:
				# Compute openness based on distance to nearby wall edges (worn bright middle, subtle wall-foot AO!)
				var wall_n := 0
				for d: Vector2i in [Vector2i(-1, 0), Vector2i(1, 0), Vector2i(0, -1), Vector2i(0, 1)]:
					if fg[(gz + d.y) * gw + (gx + d.x)] == 0:
						wall_n += 1
				var open_v := clampf(1.0 - float(wall_n) * 0.20, 0.38, 1.0)
				_emit_quad(verts, norms, colors, uvs, indices,
					float(cx), float(cz), float(cx + 1), float(cz + 1), 0.015,
					Color(open_v, 0.0, 1.0, 0.5), Vector2(0.85 if wall_n == 0 else 0.35, 0.0 if wall_n == 0 else 0.65))
			else:
				# Pure pitch-black void quad masking outside walls cleanly
				var near_back := (gx + 1 < gw and fg[gz * gw + (gx + 1)] != 0) or (gz + 1 < gw and fg[(gz + 1) * gw + gx] != 0)
				var vh := 1.48 if near_back else 0.36
				_emit_quad(verts, norms, colors, uvs, indices,
					float(cx), float(cz), float(cx + 1), float(cz + 1), vh,
					Color(0.0, 1.0, 0.0, 0.5), Vector2(1.0, 0.0))

	if not bool(snap.any_floor):
		return {"verts": verts, "norms": norms, "colors": colors, "uvs": uvs, "indices": indices, "instances": instances, "fx_flames": fx_flames}

	# 2. Masonry walls, gothic arches, burial bone niches, iron grilles, wall torches, shackles & cutaway front stubs!
	for e: Dictionary in snap.edges:
		var kind := String(e["kind"])
		var f := String(e["f"])  # "L" runs along X (d=(0,±1)), "R" runs along Z (d=(±1,0))
		var d: Vector2i = e["dir"]
		var u := float(e["u"]) - float(rect.position.x) + 0.5
		var v := float(e["v"]) - float(rect.position.y) + 0.5
		var c: Vector2i = e["cell"]
		var dice := hash([seed_val, c, d, 101])
		# Orient front (+Z in Godot GLB) into the room (-d)!
		var in_v := Vector2(-float(d.x), -float(d.y))
		var yaw := atan2(in_v.x, in_v.y)

		var pid := "cr_wall_plain_1"
		match kind:
			"wall_plain_1":
				var r := posmod(dice, 100)
				if r < 20:
					pid = "cr_wall_niche_bones"
				elif r < 27:
					pid = "cr_wall_grille"
				else:
					pid = "cr_wall_plain_1"
			"wall_plain_2":
				pid = "cr_wall_niche_bones" if posmod(dice, 100) < 16 else "cr_wall_plain_2"
			"wall_plain_3":
				pid = "cr_wall_broken" if posmod(dice, 100) < 18 else "cr_wall_plain_3"
			"wall_arch":
				pid = "cr_wall_arch"
			"wall_alcove":
				pid = "cr_wall_niche_bones" if posmod(dice, 2) == 0 else "cr_wall_alcove"
			"wall_alcove_lit":
				pid = "cr_wall_alcove"
			"wall_torch":
				pid = "cr_wall_plain_1" if posmod(dice, 2) == 0 else "cr_wall_plain_2"
			"stub_plain_1":
				pid = "cr_stub_1"
			"stub_plain_2":
				pid = "cr_stub_2"
			"stub_rubble":
				pid = "cr_stub_rubble"
			_:
				pid = "cr_wall_plain_1" if bool(e.get("tall", true)) else "cr_stub_1"

		_add_inst(instances, pid, Vector3(u, 0.0, v), yaw, Vector3.ONE)

		# Wall-mounted owner TRELLIS accessories on tall back walls
		if kind == "wall_torch":
			var tp := Vector2(u, v) + in_v * 0.24
			_add_inst(instances, "cr_torch_wall", Vector3(tp.x, 0.56, tp.y), yaw, Vector3(0.92, 1.15, 0.92))
			var fp := tp + in_v * 0.07
			fx_flames.append({"pos": Vector3(fp.x, 1.24, fp.y), "power": 0.48, "coal": false})
		elif pid in ["cr_wall_plain_1", "cr_wall_plain_2"] and bool(e.get("tall", true)):
			var dec := posmod(dice / 7, 100)
			if dec < 8:
				var sp := Vector2(u, v) + in_v * 0.20
				_add_inst(instances, "cr_shackles", Vector3(sp.x, 0.72, sp.y), yaw, Vector3(0.85, 0.85, 0.85))
			elif dec < 14:
				var kp := Vector2(u, v) + in_v * 0.20
				_add_inst(instances, "cr_skull_mounted", Vector3(kp.x, 0.88, kp.y), yaw, Vector3(0.82, 0.82, 0.82))

	# 3. Bevelled corner stone piers sealing every 90-degree junction
	for co: Dictionary in snap.corners:
		var u := float(co["u"]) - float(rect.position.x) + 0.5
		var v := float(co["v"]) - float(rect.position.y) + 0.5
		var pid := "cr_corner_tall" if bool(co.get("tall", false)) else "cr_corner_stub"
		_add_inst(instances, pid, Vector3(u, 0.0, v), 0.0, Vector3.ONE)

	# 4. Every crypt prop kind (track occupied_cells so bonus hall props NEVER collide with existing props!)
	var occupied := {}
	for p: Dictionary in snap.props:
		var kind := String(p["kind"])
		var c: Vector2i = p["cell"]
		occupied[c] = true
		var u := float(p.get("u", float(c.x))) - float(rect.position.x) + 0.5
		var v := float(p.get("v", float(c.y))) - float(rect.position.y) + 0.5
		var facing := String(p.get("facing", ""))
		var yaw := PI * 0.5 if facing in ["E", "R"] else 0.0
		var dice := hash([seed_val, c, kind])

		match kind:
			"pillar_tall":
				_add_inst(instances, "cr_pillar_tall", Vector3(u, 0.0, v), 0.0, Vector3.ONE)
				if posmod(dice, 3) == 0:
					_add_inst(instances, "cr_candle_cluster", Vector3(u + 0.34, 0.015, v + 0.34), float(posmod(dice, 6)) * 0.5, Vector3.ONE)
			"pillar_broken":
				_add_inst(instances, "cr_pillar_broken", Vector3(u, 0.0, v), float(posmod(dice, 4)) * PI * 0.5, Vector3.ONE)
			"sarcophagus":
				_add_inst(instances, "cr_sarcophagus", Vector3(u, 0.0, v), yaw, Vector3(0.84, 0.86, 0.84))
			"sarcophagus_open":
				_add_inst(instances, "cr_sarcophagus_open", Vector3(u, 0.0, v), yaw, Vector3(0.84, 0.86, 0.84))
			"iron_rail":
				_add_inst(instances, "cr_iron_rail", Vector3(u, 0.0, v), yaw, Vector3.ONE)
			"cell_bars":
				_add_inst(instances, "cr_cage", Vector3(u, 0.0, v), yaw, Vector3(0.68, 0.72, 0.68))
			"brazier":
				_add_inst(instances, "st_brazier", Vector3(u, 0.0, v), 0.0, Vector3(0.95, 0.95, 0.95))
				fx_flames.append({"pos": Vector3(u, 0.78, v), "power": 0.48, "coal": false})
			"candle_stand":
				_add_inst(instances, "cr_floor_light", Vector3(u, 0.0, v), 0.0, Vector3(0.74, 0.78, 0.74))
				_add_inst(instances, "cr_candle_cluster", Vector3(u + 0.24, 0.015, v + 0.18), 0.4, Vector3(0.85, 0.85, 0.85))
			"altar":
				_add_inst(instances, "cr_altar", Vector3(u, 0.0, v), yaw, Vector3(0.86, 0.88, 0.86))
			"rubble_1", "rubble_2", "rubble_3":
				var rsc := 0.78 + float(posmod(dice, 30)) * 0.01
				_add_inst(instances, "cr_rubble", Vector3(u, 0.01, v), float(posmod(dice, 12)) * 0.52, Vector3(rsc, rsc, rsc))
			"bones_1", "bones_2":
				_add_inst(instances, "cr_bones", Vector3(u, 0.015, v), float(posmod(dice, 12)) * 0.52, Vector3.ONE)
			"cobweb":
				var cd: Vector2i = p.get("dir", Vector2i(0, -1))
				var wyaw := 0.0 if cd.y < 0 else PI * 0.5
				_add_inst(instances, "cr_cobweb", Vector3(u, 0.0, v), wyaw, Vector3.ONE)
			"urn":
				_add_inst(instances, "cr_urns", Vector3(u, 0.015, v), float(posmod(dice, 8)) * 0.78, Vector3.ONE)
			"chandelier_fallen":
				_add_inst(instances, "cr_chandelier_fallen", Vector3(u, 0.015, v), float(posmod(dice, 8)) * 0.78, Vector3.ONE)
			"statue":
				_add_inst(instances, "cr_angel_statue", Vector3(u, 0.0, v), yaw, Vector3.ONE)

	# 5. Stone stairs up/down & owner TRELLIS chests
	if bool(snap.has_up):
		var uc: Vector2i = snap.up
		occupied[uc] = true
		_add_inst(instances, "cr_stairs_up", Vector3(float(uc.x - rect.position.x) + 0.5, 0.0, float(uc.y - rect.position.y) + 0.5), 0.0, Vector3.ONE)
	if bool(snap.has_down):
		var dc: Vector2i = snap.down
		occupied[dc] = true
		_add_inst(instances, "cr_stairs_down", Vector3(float(dc.x - rect.position.x) + 0.5, 0.0, float(dc.y - rect.position.y) + 0.5), 0.0, Vector3.ONE)
	for ch: Dictionary in snap.chests:
		var cc: Vector2i = ch["cell"]
		occupied[cc] = true
		var scale_c := 0.92 if bool(ch.get("boss", false)) else 0.78
		_add_inst(instances, "cr_chest", Vector3(float(cc.x - rect.position.x) + 0.5, 0.015, float(cc.y - rect.position.y) + 0.5), 0.25, Vector3(scale_c, scale_c, scale_c))

	# 6. Grand Hall centerpieces (ZERO prop collisions: strictly check `not occupied.has(c)`!)
	var boss_room: Rect2i = snap.boss_room
	for ri in snap.rooms.size():
		var r: Rect2i = snap.rooms[ri]
		var ctr := r.get_center()
		var is_boss := boss_room.has_area() and r == boss_room
		if rect.has_point(ctr) and r.size.x >= 6 and r.size.y >= 6 and not occupied.has(ctr):
			var mu := float(ctr.x - rect.position.x) + 0.5
			var mv := float(ctr.y - rect.position.y) + 0.5
			var msc := 1.25 if is_boss else 0.95
			_add_inst(instances, "cr_floor_medallion", Vector3(mu, 0.016, mv), 0.0, Vector3(msc, 1.0, msc))

		if not is_boss and r.size.x >= 6 and r.size.y >= 6:
			var urn_c := Vector2i(r.position.x, r.position.y)
			if rect.has_point(urn_c) and not occupied.has(urn_c):
				occupied[urn_c] = true
				_add_inst(instances, "cr_urns", Vector3(float(urn_c.x - rect.position.x) + 0.38, 0.015, float(urn_c.y - rect.position.y) + 0.38), 0.4, Vector3.ONE)
				_add_inst(instances, "cr_candle_cluster", Vector3(float(urn_c.x - rect.position.x) + 0.72, 0.015, float(urn_c.y - rect.position.y) + 0.35), 0.2, Vector3.ONE)
			var grate_c := Vector2i(ctr.x, r.position.y + 1)
			if rect.has_point(grate_c) and grate_c != ctr and not occupied.has(grate_c):
				occupied[grate_c] = true
				_add_inst(instances, "cr_floor_grate", Vector3(float(grate_c.x - rect.position.x) + 0.5, 0.016, float(grate_c.y - rect.position.y) + 0.5), 0.0, Vector3(0.92, 1.0, 0.92))
			if posmod(hash([seed_val, r.position]), 3) == 0:
				var ch_c := Vector2i(r.end.x - 2, ctr.y)
				if rect.has_point(ch_c) and ch_c != ctr and not occupied.has(ch_c):
					occupied[ch_c] = true
					_add_inst(instances, "cr_chandelier_fallen", Vector3(float(ch_c.x - rect.position.x) + 0.5, 0.015, float(ch_c.y - rect.position.y) + 0.5), 0.6, Vector3(0.88, 0.88, 0.88))
			if r.size.x >= 8 and r.size.y >= 8:
				for st_c: Vector2i in [Vector2i(r.position.x + 2, r.position.y), Vector2i(r.position.x + 1, r.position.y), Vector2i(r.position.x, r.position.y + 2)]:
					if rect.has_point(st_c) and r.has_point(st_c) and not occupied.has(st_c):
						occupied[st_c] = true
						_add_inst(instances, "cr_angel_statue", Vector3(float(st_c.x - rect.position.x) + 0.5, 0.015, float(st_c.y - rect.position.y) + 0.42), 0.0, Vector3(0.95, 0.95, 0.95))
						break

		# Monumental Boss Hall Stage (stage_5.md step 3: throne on the axis, guardian angel statues, flanking grates & urns — zero collisions!)
		if is_boss:
			var th_c := Vector2i(ctr.x, r.position.y + 1)
			if rect.has_point(th_c) and not occupied.has(th_c):
				occupied[th_c] = true
				var tu := float(th_c.x - rect.position.x) + 0.5
				var tv := float(th_c.y - rect.position.y) + 0.25
				_add_inst(instances, "cr_throne", Vector3(tu, 0.015, tv), 0.0, Vector3(0.94, 0.96, 0.94))
			for side: int in [-2, 2]:
				for dy: int in [1, 2, 0]:
					var st_c := Vector2i(ctr.x + side, r.position.y + dy)
					if rect.has_point(st_c) and r.has_point(st_c) and not occupied.has(st_c):
						occupied[st_c] = true
						_add_inst(instances, "cr_angel_statue", Vector3(float(st_c.x - rect.position.x) + 0.5, 0.015, float(st_c.y - rect.position.y) + 0.45), 0.0, Vector3(0.92, 0.92, 0.92))
						break
			for gr_off: Vector2i in [Vector2i(-2, 0), Vector2i(2, 0), Vector2i(0, 2)]:
				var gc := ctr + gr_off
				if rect.has_point(gc) and r.has_point(gc) and not occupied.has(gc):
					occupied[gc] = true
					_add_inst(instances, "cr_floor_grate", Vector3(float(gc.x - rect.position.x) + 0.5, 0.016, float(gc.y - rect.position.y) + 0.5), 0.0, Vector3(0.88, 1.0, 0.88))

	return {
		"verts": verts,
		"norms": norms,
		"colors": colors,
		"uvs": uvs,
		"indices": indices,
		"instances": instances,
		"fx_flames": fx_flames,
	}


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
		arrays[Mesh.ARRAY_COLOR] = data.colors
		arrays[Mesh.ARRAY_TEX_UV] = data.uvs
		arrays[Mesh.ARRAY_INDEX] = data.indices
		var mesh := ArrayMesh.new()
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		var mi := MeshInstance3D.new()
		mi.name = "CryptFloorAndVoid"
		mi.mesh = mesh
		mi.material_override = floor_material()
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		root.add_child(mi)
		total_tris += (data.indices as PackedInt32Array).size() / 3
		draw_calls += 1

	var meshes := ensure_piece_meshes()
	for pid: String in instances:
		var xfs: Array = instances[pid]
		if xfs.is_empty() or not meshes.has(pid):
			continue
		var pm: Mesh = meshes[pid]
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
		var fnode := Fx3D.make("flame", fl["pos"] as Vector3, float(fl.get("power", 1.0)))
		Fx3D.shine(fnode, 1.0)
		root.add_child(fnode)

	return {"node": root, "tris": total_tris, "draw_calls": draw_calls}


static func _add_inst(instances: Dictionary, pid: String, pos: Vector3, yaw: float, scale_v: Vector3) -> void:
	if not instances.has(pid):
		instances[pid] = []
	var b := Basis(Vector3.UP, yaw).scaled(scale_v)
	(instances[pid] as Array).append(Transform3D(b, pos))


static func _emit_quad(verts: PackedVector3Array, norms: PackedVector3Array, colors: PackedColorArray, uvs: PackedVector2Array, indices: PackedInt32Array, x0: float, z0: float, x1: float, z1: float, y: float, col: Color, uv_v: Vector2) -> void:
	var bi := verts.size()
	verts.append_array([Vector3(x0, y, z0), Vector3(x1, y, z0), Vector3(x1, y, z1), Vector3(x0, y, z1)])
	for _k in 4:
		norms.append(Vector3.UP)
		colors.append(col)
		uvs.append(uv_v)
	indices.append_array([bi, bi + 1, bi + 2, bi, bi + 2, bi + 3])
