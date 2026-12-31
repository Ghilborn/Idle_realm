extends SceneTree
## Makes assets/world3d/crowd/middle.res: for each of the townsfolk the triangles of their fine body once more, about half as many, for the steps below High
## (Crowd._look; docs/plans/world_rebuild, S3-33). The engine makes such a form of a whole body, but it drops hands, caps and plates of armour
## as soon as they are parts of their own; here whatever lost more than two thirds gets its own half back, or all of it. Run it again after a body changed (the test "townsfolk" says so):
##   xvfb-run -a godot --path . --script res://tools/world3d/crowd_middle.gd      (needs a graphics driver: it reads the meshes)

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
			sum += Vector2i((a[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3, idx.size() / 3)
			print("%s: %d triangles, %d" % [id, (a[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3, idx.size() / 3])
		for mi: MeshInstance3D in scene.find_children("far*", "MeshInstance3D", true, false):
			var a := mi.mesh.surface_get_arrays(0)
			var body := ShadowBody.mesh_of([mi.mesh])
			print("   shadow: %d triangles" % (body.surface_get_array_index_len(0) / 3))
			thrown[id] = [(a[Mesh.ARRAY_VERTEX] as PackedVector3Array).size(), hash(a[Mesh.ARRAY_INDEX]), _lean(body.surface_get_arrays(0))]
		scene.free()
	var made := Resource.new()
	made.set_meta("bodies", out)
	made.set_meta("thrown", thrown)
	ResourceSaver.save(made, Crowd.MIDDLE, ResourceSaver.FLAG_COMPRESS)
	print("%d bodies, together %d triangles and %d" % [out.size(), sum.x, sum.y])
	quit()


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
