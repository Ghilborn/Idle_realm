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


const FINE := 0.012  # units: the points of the picture that unhidden() looks at, finer than a phone's
const NEAR := 0.02  # what lies this little behind something else is not hidden by it
const ROUND: Array[Vector2i] = [Vector2i.ZERO, Vector2i(1, 0), Vector2i(0, 1), Vector2i(-1, 0), Vector2i(0, -1)]


## Leaves out what the thing itself always hides from the camera too: the far side of a crate, the inside of a stall under its cloth (S3-33: a third to a half of
## a stall). For what never opens round the hero. A triangle stays when any point of it, a corner or its middle is seen. About a tenth of a second.
static func unhidden(arrays: Array, turn: Basis) -> Array:
	var v: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var idx: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
	if idx.is_empty():
		return arrays
	var stands := turn.orthonormalized()
	var right := ScreenSieve.RIGHT * stands
	var up := ScreenSieve.UP * stands
	var to := TO_CAMERA * stands
	var x := PackedFloat32Array()
	var y := PackedFloat32Array()
	var z := PackedFloat32Array()
	for one: PackedFloat32Array in [x, y, z]:
		one.resize(v.size())
	var low := Vector2.INF
	var high := -Vector2.INF
	for i in v.size():
		var at := Vector2(v[i].dot(right), v[i].dot(up)) / FINE
		x[i] = at.x
		y[i] = at.y
		z[i] = v[i].dot(to)
		low = low.min(at)
		high = high.max(at)
	low -= Vector2.ONE
	var wide := int(high.x - low.x) + 3
	var tall := int(high.y - low.y) + 3
	for i in v.size():
		x[i] -= low.x
		y[i] -= low.y
	var first := PackedFloat32Array()  # how near the nearest thing is
	first.resize(wide * tall)
	first.fill(-INF)
	var seen := PackedByteArray()
	seen.resize(idx.size() / 3)
	for look: bool in [false, true]:
		for t in seen.size():
			var a := idx[t * 3]
			var b := idx[t * 3 + 1]
			var c := idx[t * 3 + 2]
			if look:
				for p: Vector3 in [Vector3(x[a], y[a], z[a]), Vector3(x[b], y[b], z[b]), Vector3(x[c], y[c], z[c]), Vector3(x[a] + x[b] + x[c], y[a] + y[b] + y[c], z[a] + z[b] + z[c]) / 3.0]:
					for d in ROUND:
						if first[(int(p.y) + d.y) * wide + int(p.x) + d.x] <= p.z + NEAR:
							seen[t] = 1
				if seen[t] == 1:
					continue
			var ab := Vector2(x[b] - x[a], y[b] - y[a])
			var ac := Vector2(x[c] - x[a], y[c] - y[a])
			var area := ab.cross(ac)
			if absf(area) < 0.0001:
				continue
			for py in range(int(minf(y[a], minf(y[b], y[c]))), int(maxf(y[a], maxf(y[b], y[c]))) + 1):
				for px in range(int(minf(x[a], minf(x[b], x[c]))), int(maxf(x[a], maxf(x[b], x[c]))) + 1):
					var p := Vector2(px + 0.5 - x[a], py + 0.5 - y[a])
					var s := p.cross(ac) / area
					var r := ab.cross(p) / area
					if s < 0.0 or r < 0.0 or s + r > 1.0:
						continue
					var deep := z[a] + (z[b] - z[a]) * s + (z[c] - z[a]) * r
					var at := py * wide + px
					if not look:
						first[at] = maxf(first[at], deep)
					elif deep >= first[at] - NEAR:
						seen[t] = 1
	var left := PackedInt32Array()
	for t in seen.size():
		if seen[t] == 1:
			left.append_array(idx.slice(t * 3, t * 3 + 3))
	return _only(arrays, left)


## The arrays with these corners' triangles, and only the corners they have.
static func _only(arrays: Array, idx: PackedInt32Array) -> Array:
	var n: int = (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
	var now := PackedInt32Array()
	now.resize(n)
	now.fill(-1)
	var stay := PackedInt32Array()
	var left := PackedInt32Array()
	for k in idx:
		if now[k] < 0:
			now[k] = stay.size()
			stay.append(k)
		left.append(now[k])
	var out := arrays.duplicate()
	out[Mesh.ARRAY_INDEX] = left
	for what in Mesh.ARRAY_INDEX:
		if arrays[what] != null:
			out[what] = _pick(arrays[what], stay, n)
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
## `any`: also a small one (what is to be dyed).
static func learn(mesh: Mesh, light := false, any := false) -> void:
	if _whole.has(mesh) or not mesh is ArrayMesh or mesh.get_surface_count() != 1 or not any and (mesh as ArrayMesh).surface_get_array_index_len(0) / 3 < WORTH:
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


static var handed := 0  # how many meshes were finished: who has put some together does it again (Still3D)


const RED := Color(0.40, 0.042, 0.035)  # our own cloth where nothing else is asked for

static var _coloured := {}  # "mesh dye" -> mesh


## A market stall with its cloth in another colour, at once (tools/world3d/pieces/stalls_more.py marks the cloth: a quarter more in its layer, COLOR.a). Our own
## is white and takes the colour here, but for its plain stripes; that of the owner's stalls is painted red and yellow, there the shader puts the colour in
## place of the red (set_lit.gdshader, "cloth_dye"), or, without a colour, leaves it as painted.
static func coloured(mesh: Mesh, dye: Color) -> Mesh:
	if not _whole.has(mesh):
		return mesh
	var key := "%d %s" % [mesh.get_instance_id(), dye]
	if _coloured.has(key):
		return _coloured[key]
	var arrays: Array = _whole[mesh]
	var c: PackedColorArray = (arrays[Mesh.ARRAY_COLOR] as PackedColorArray).duplicate()
	var any := false
	for i in c.size():
		var layer := c[i].a * 64.0
		if layer - floorf(layer) < 0.65 or layer > 59.0:
			continue
		any = true
		var own := layer > 15.0 and layer < 16.0
		if own and c[i].b < c[i].r * 0.8:
			continue
		if own or dye.a > 0.0:
			c[i] = c[i] * Color(dye.r, dye.g, dye.b, 1.0) if dye.a > 0.0 else c[i] * Color(RED.r, RED.g, RED.b, 1.0)
		else:
			c[i].a = (floorf(layer) + 0.5) / 64.0
	if not any:
		_coloured[key] = mesh
		return mesh
	var out := arrays.duplicate()
	out[Mesh.ARRAY_COLOR] = c
	var made := ArrayMesh.new()
	made.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, out)
	_whole[made] = out
	if _lighter.has(mesh):
		var light: Array = out.duplicate()
		light[Mesh.ARRAY_INDEX] = _lighter[mesh][Mesh.ARRAY_INDEX]
		_lighter[made] = light
	_coloured[key] = made
	return made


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
			j.made = unhidden(keep(j.arrays, j.turn), j.turn), false, "front only")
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
		handed += 1
		return


## When the world goes.
static func forget() -> void:
	for j: Job in _jobs.values():
		if j.task >= 0:
			WorkerThreadPool.wait_for_task_completion(j.task)
	_jobs.clear()
	_whole.clear()
	_coloured.clear()
	_lighter.clear()
