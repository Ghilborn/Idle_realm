extends SceneTree
## Makes assets/world3d/crowd/middle.res: for each of the townsfolk the triangles of their fine body once more, about half as many, for the steps below High
## (Crowd._look; docs/plans/world_rebuild, S3-33). The engine makes such a form of a whole body, but it drops hands, caps and plates of armour
## as soon as they are parts of their own; here whatever lost more than two thirds gets its own half back, or all of it. Run it again after a body changed (the test "townsfolk" says so):
##   xvfb-run -a godot --path . --script res://tools/world3d/crowd_middle.gd      (needs a graphics driver: it reads the meshes)

const AFAR := 2900  # triangles of a body from Crowd.NEAR on
const HALF := 6000  # and of the middle one of these, which the engine's way leaves with a hole in the head or without the hood:
const HOLED := ["m_desert", "m_healer"]
const LOST := 0.34  # of its triangles: a part that keeps less was dropped
const SMALL := 0.004  # square units: what is smaller may go (a buckle, a tooth)


func _init() -> void:
	var out := {}
	var thrown := {}
	var sum := Vector2i.ZERO
	for f in DirAccess.get_files_at(Crowd.DIR):
		if not f.ends_with(".glb.import"):
			continue
		var id := f.get_slice(".", 0)
		var scene := (load(Crowd.DIR + id + ".glb") as PackedScene).instantiate()
		for mi: MeshInstance3D in scene.find_children("near*", "MeshInstance3D", true, false):
			var a := mi.mesh.surface_get_arrays(0)
			var im := ImporterMesh.new()
			im.add_surface(Mesh.PRIMITIVE_TRIANGLES, a, [], {}, null, "", mi.mesh.surface_get_format(0) & Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS)
			im.generate_lods(25.0, 60.0, [])
			var idx: PackedInt32Array = middle(a, im.get_surface_lod_indices(0, 0)) if im.get_surface_lod_count(0) > 0 else a[Mesh.ARRAY_INDEX]
			out[id] = [(a[Mesh.ARRAY_VERTEX] as PackedVector3Array).size(), hash(a[Mesh.ARRAY_INDEX]), idx]
			var far := distant(a, AFAR)
			var whole := built(a, far)
			_keep(id, whole, out[id])
			if id in HOLED:
				_keep(id + "_half", built(a, distant(a, HALF)), out[id])
			var body := ShadowBody.mesh_of([whole])
			thrown[id] = [out[id][0], out[id][1], _lean(body.surface_get_arrays(0))]
			print("   afar: %d triangles, %d corners; shadow: %d" % [far[2].size() / 3, far[0].size(), body.surface_get_array_index_len(0) / 3])
			sum += Vector2i((a[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3, idx.size() / 3)
			print("%s: %d triangles, %d" % [id, (a[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3, idx.size() / 3])
		scene.free()
	var made := Resource.new()
	made.set_meta("bodies", out)
	made.set_meta("thrown", thrown)
	ResourceSaver.save(made, Crowd.MIDDLE, ResourceSaver.FLAG_COMPRESS)
	print("%d bodies, together %d triangles and %d" % [out.size(), sum.x, sum.y])
	quit()


## Ready to draw, a file for each: to make it while somebody walks into the picture would take 20 ms.
func _keep(name_: String, m: ArrayMesh, of: Array) -> void:
	m.set_meta("of", [of[0], of[1]])  # (which fine body it was made of: the test)
	DirAccess.make_dir_recursive_absolute(Crowd.AFAR)
	ResourceSaver.save(m, Crowd.AFAR + name_ + ".res", ResourceSaver.FLAG_COMPRESS)


static func built(a: Array, one: Array) -> ArrayMesh:
	var many := (a[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
	var b := []
	b.resize(Mesh.ARRAY_MAX)
	for what in Mesh.ARRAY_INDEX:
		if a[what] != null:
			b[what] = FrontOnly._pick(a[what], one[1] if what in [Mesh.ARRAY_VERTEX, Mesh.ARRAY_BONES, Mesh.ARRAY_WEIGHTS] else one[0], many)
	b[Mesh.ARRAY_INDEX] = one[2]
	var out := ArrayMesh.new()
	out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, b, [], {}, Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS if (a[Mesh.ARRAY_BONES] as PackedInt32Array).size() == many * 8 else 0)  # (not compressed: that made a picture all black)
	return out


## Only the corners that are left.
static func _lean(a: Array) -> Array:
	var idx: PackedInt32Array = a[Mesh.ARRAY_INDEX]
	var out := FrontOnly._only(a, idx)
	for k in Mesh.ARRAY_MAX:
		if not k in [Mesh.ARRAY_VERTEX, Mesh.ARRAY_BONES, Mesh.ARRAY_WEIGHTS, Mesh.ARRAY_INDEX]:
			out[k] = null
	return out


static func middle(a: Array, few: PackedInt32Array) -> PackedInt32Array:
	var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	var idx: PackedInt32Array = a[Mesh.ARRAY_INDEX]
	var same := {}  # place -> the first corner there (a seam in the picture parts nothing)
	var of := PackedInt32Array()
	of.resize(v.size())
	for i in v.size():
		var k := Vector3i((v[i] * 5000.0).round())
		if not same.has(k):
			same[k] = i
		of[i] = same[k]
	for t in range(0, idx.size(), 3):
		var r := _root(of, idx[t])
		for k in [1, 2]:
			of[_root(of, idx[t + k])] = r
	var parts := {}  # one corner of each -> [its triangles, those left of it]
	for k in 2:
		var from: PackedInt32Array = [idx, few][k]
		for t in range(0, from.size(), 3):
			var r := _root(of, from[t])
			if not parts.has(r):
				parts[r] = [PackedInt32Array(), PackedInt32Array()]
			parts[r][k].append_array(from.slice(t, t + 3))
	var out := PackedInt32Array()
	for part: Array in parts.values():
		out.append_array(part[1] if part[1].size() >= part[0].size() * LOST or _area(v, part[0]) < SMALL else _half(a, part[0]))
	return out


## A part by itself, which the engine then cannot drop.
static func _half(a: Array, part: PackedInt32Array) -> PackedInt32Array:
	var back := PackedInt32Array()  # its corners' numbers in the whole
	var seen := {}
	for k in part:
		if not seen.has(k):
			seen[k] = true
			back.append(k)
	var own := FrontOnly._only(a, part)
	var im := ImporterMesh.new()
	im.add_surface(Mesh.PRIMITIVE_TRIANGLES, own, [], {}, null, "", Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS if (own[Mesh.ARRAY_BONES] as PackedInt32Array).size() == back.size() * 8 else 0)
	im.generate_lods(25.0, 60.0, [])
	if im.get_surface_lod_count(0) == 0 or im.get_surface_lod_indices(0, 0).size() < part.size() * LOST:
		return part
	var few := im.get_surface_lod_indices(0, 0)
	for i in few.size():
		few[i] = back[few[i]]
	return few


static func _area(v: PackedVector3Array, idx: PackedInt32Array) -> float:
	var sum := 0.0
	for t in range(0, idx.size(), 3):
		sum += (v[idx[t + 1]] - v[idx[t]]).cross(v[idx[t + 2]] - v[idx[t]]).length() * 0.5
	return sum


static func _root(of: PackedInt32Array, i: int) -> int:
	while of[i] != i:
		i = of[i]
	return i


## A light body of `most` triangles at the most that has no holes: all corners of a part that lie in one little cube become one place. Each keeps its own spot on the
## picture, so nothing smears where two pieces of the picture meet. (The body that Blender made for afar tears wherever clothes are of many loose pieces:
## 16 of the 43 townsfolk were rags and sticks from 8 units on.) -> [for each corner whose picture and normal it has, whose place and bones, the triangles]
static func distant(a: Array, most: int) -> Array:
	var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	var idx: PackedInt32Array = a[Mesh.ARRAY_INDEX]
	var island := _joined(v, idx, false)
	var part := _joined(v, idx, true)
	var low := 0.01
	var high := 0.16
	var best: Array = []
	for i in 9:
		var size := (low + high) * 0.5
		var one := _cubes(v, idx, island, part, size)
		if (one[2] as PackedInt32Array).size() / 3 > most:
			low = size
		else:
			high = size
			best = one
	# (only the corners that a triangle needs)
	var now := {}
	var look := PackedInt32Array()
	var bones := PackedInt32Array()
	var out := PackedInt32Array()
	for k: int in best[2]:
		if not now.has(k):
			now[k] = look.size()
			look.append(best[0][k])
			bones.append(best[1][k])
		out.append(now[k])
	return [look, bones, out]


static func _joined(v: PackedVector3Array, idx: PackedInt32Array, by_place: bool) -> PackedInt32Array:
	var of := PackedInt32Array()
	of.resize(v.size())
	var same := {}
	for i in v.size():
		of[i] = i
		if by_place:
			var k := Vector3i((v[i] * 5000.0).round())
			if not same.has(k):
				same[k] = i
			of[i] = same[k]
	for t in range(0, idx.size(), 3):
		var r := _root(of, idx[t])
		for k in [1, 2]:
			of[_root(of, idx[t + k])] = r
	for i in v.size():
		of[i] = _root(of, i)
	return of


static func _cubes(v: PackedVector3Array, idx: PackedInt32Array, island: PackedInt32Array, part: PackedInt32Array, size: float) -> Array:
	var spot := {}  # [part, cube] -> [sum of places, how many, a corner near the middle]
	for i in v.size():
		var k := [part[i], Vector3i((v[i] / size).floor())]
		if not spot.has(k):
			spot[k] = [Vector3.ZERO, 0, i]
		spot[k][0] += v[i]
		spot[k][1] += 1
	for i in v.size():
		var s: Array = spot[[part[i], Vector3i((v[i] / size).floor())]]
		var mid: Vector3 = s[0] / s[1]
		if v[i].distance_squared_to(mid) < v[s[2]].distance_squared_to(mid):
			s[2] = i
	var look := PackedInt32Array()
	var bones := PackedInt32Array()
	var place := PackedVector3Array()
	var new := {}  # [island, cube] -> its number
	var of := PackedInt32Array()
	of.resize(v.size())
	for i in v.size():
		var cube := Vector3i((v[i] / size).floor())
		var k := [island[i], part[i], cube]
		if not new.has(k):
			new[k] = look.size()
			look.append(i)
			var s: Array = spot[[part[i], cube]]
			bones.append(s[2])
			place.append(v[s[2]])
		elif v[i].distance_squared_to(place[new[k]]) < v[look[new[k]]].distance_squared_to(place[new[k]]):
			look[new[k]] = i
		of[i] = new[k]
	var out := PackedInt32Array()
	var seen := {}
	for t in range(0, idx.size(), 3):
		var c := [of[idx[t]], of[idx[t + 1]], of[idx[t + 2]]]
		if bones[c[0]] == bones[c[1]] or bones[c[1]] == bones[c[2]] or bones[c[0]] == bones[c[2]]:
			continue
		var k := [bones[c[0]], bones[c[1]], bones[c[2]]]
		k.sort()
		if seen.has(k):
			continue
		seen[k] = true
		out.append_array(PackedInt32Array(c))
	return [look, bones, out]
