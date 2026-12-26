class_name FrontOnly
## The camera never turns and has no perspective (Iso3D.TILT), so a triangle that faces away from it is never seen, though the graphics chip
## still works through it. keep() leaves those out of a mesh's arrays for one way that the thing stands: about half of a house or a stall.

const TO_CAMERA := Vector3(0.6123724, 0.5, 0.6123724)
const EDGE := -0.08  # what faces away less than this stays: a sagging roof turns its tiles a little


## `turn`: how the thing stands (no mirror). The arrays are new ones; blend shapes, bones and second UVs are left alone and must not be there.
static func keep(arrays: Array, turn: Basis) -> Array:
	var v: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var idx: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	var way := (TO_CAMERA * turn.orthonormalized()).normalized()  # (the camera as the thing sees it)
	var now := PackedInt32Array()
	now.resize(v.size())
	now.fill(-1)
	var stay := PackedInt32Array()
	var left := PackedInt32Array()
	for i in range(0, idx.size(), 3):
		var a := idx[i]
		var b := idx[i + 1]
		var c := idx[i + 2]
		var n := (v[c] - v[a]).cross(v[b] - v[a])  # (Godot's front goes round clockwise)
		if n.dot(way) < EDGE * n.length():
			continue
		for k: int in [a, b, c]:
			if now[k] < 0:
				now[k] = stay.size()
				stay.append(k)
			left.append(now[k])
	var out := arrays.duplicate()
	out[Mesh.ARRAY_INDEX] = left
	for what in Mesh.ARRAY_INDEX:
		if arrays[what] != null:
			out[what] = _pick(arrays[what], stay, v.size())
	return out


static func _pick(from: Variant, stay: PackedInt32Array, of: int) -> Variant:
	var each := maxi(1, from.size() / maxi(of, 1))
	var out: Variant = from.duplicate()
	out.resize(stay.size() * each)
	for i in stay.size():
		for k in each:
			out[i * each + k] = from[stay[i] * each + k]
	return out


# --- whole meshes, made on another thread --------------------------------------------------------------------------------------------

const WORTH := 1500  # triangles: smaller things are not worth a mesh for each way they stand

static var _whole := {}  # mesh -> its arrays
static var _lighter := {}  # mesh -> [the same corners with fewer triangles between them]
static var _jobs := {}  # "mesh turn" -> Job


class Job:
	extends RefCounted
	var arrays: Array
	var turn: Basis
	var task := -1
	var made: Array = []
	var mesh: ArrayMesh
	var wait: Array[MeshInstance3D] = []


## `light`: also a coarser one for older phones. Reads a mesh's corners, once and on the main thread (it waits for the graphics chip): behind a loading screen.
static func learn(mesh: Mesh, light := false) -> void:
	if _whole.has(mesh) or not mesh is ArrayMesh or mesh.get_surface_count() != 1 or (mesh as ArrayMesh).surface_get_array_index_len(0) / 3 < WORTH:
		return
	var a := mesh.surface_get_arrays(0)
	if not a.is_empty() and a[Mesh.ARRAY_INDEX] != null and a[Mesh.ARRAY_VERTEX] != null:
		_whole[mesh] = a
		if light:
			var im := ImporterMesh.new()
			im.add_surface(Mesh.PRIMITIVE_TRIANGLES, a)
			im.generate_lods(25.0, 60.0, [])
			if im.get_surface_lod_count(0) > 0:
				var b := a.duplicate()
				b[Mesh.ARRAY_INDEX] = im.get_surface_lod_indices(0, 0)  # (the next one loses whole crates)
				_lighter[mesh] = b


## Gives `mi` the mesh without its back as soon as there is one. It must stand as it will stay.
static func thin(mi: MeshInstance3D, turn: Basis, light := false) -> void:
	if not _whole.has(mi.mesh):
		return
	light = light and _lighter.has(mi.mesh)
	var key := ("light " if light else "") + "%d %d" % [mi.mesh.get_instance_id(), roundi(rad_to_deg(atan2(turn.x.x, turn.x.z)))]
	if not _jobs.has(key):
		var j := Job.new()
		j.arrays = _lighter[mi.mesh] if light else _whole[mi.mesh]
		j.turn = turn
		_jobs[key] = j
		j.task = WorkerThreadPool.add_task(func() -> void:
			j.made = keep(j.arrays, j.turn), false, "front only")
	var job: Job = _jobs[key]
	if job.mesh != null:
		mi.mesh = job.mesh
	else:
		job.wait.append(mi)


## Every frame: hands out one mesh that is finished.
static func step() -> void:
	for j: Job in _jobs.values():
		if j.task < 0:
			continue
		if not WorkerThreadPool.is_task_completed(j.task):
			continue
		WorkerThreadPool.wait_for_task_completion(j.task)
		j.task = -1
		j.mesh = ArrayMesh.new()
		j.mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, j.made)
		j.made = []
		j.arrays = []
		for mi: Variant in j.wait:
			if is_instance_valid(mi):
				mi.mesh = j.mesh
		j.wait.clear()
		return


## When the world goes.
static func forget() -> void:
	for j: Job in _jobs.values():
		if j.task >= 0:
			WorkerThreadPool.wait_for_task_completion(j.task)
	_jobs.clear()
	_whole.clear()
	_lighter.clear()
