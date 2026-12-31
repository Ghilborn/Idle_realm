class_name ShadowBody
extends RefCounted
## What throws the shadows of somebody dressed in many parts: one mesh of one surface on the same bones, coarse, in place of every surface of
## every part once more for the sun and once more for the nearest flame (docs/plans/world_rebuild, S2-22: the hero alone was forty draw calls).

const READY := "thrown"  # the meta of a body that comes with its own (Crowd: townsfolk are one mesh, but one of thousands of triangles)
const NAME := "Thrown"  # (with FlameShadow's copies: Actor3D does not count them among its parts)
const COARSE := 0.15  # units the outline may be off: it falls on the ground, blurred
## Parts within the outline of the rest.
const WITHIN: Array[String] = ["_waist_", "_hands", "_knees", "hair", "horse_eye", "horse_forelock", "saddle"]
const WELD := 0.004  # units: corners nearer than this are one
const MOST := 1200  # triangles
const KEPT := 96  # meshes remembered

static var _made := {}  # the ids of the meshes in it -> ArrayMesh
static var _stuff: StandardMaterial3D

var on := {}  # Skeleton3D -> the MeshInstance3D that throws the sun's shadow of what hangs on it
var _of: Actor3D
var _key := 0


func _init(of: Actor3D) -> void:
	_of = of


## Hangs this mesh on bones, as it was made?
static func fits(gi: GeometryInstance3D) -> bool:
	return gi is MeshInstance3D and (gi as MeshInstance3D).skin != null and gi.get_parent() is Skeleton3D and gi.transform == Transform3D.IDENTITY and (gi as MeshInstance3D).mesh is ArrayMesh


## Is its shadow thrown by one of these?
func has(gi: GeometryInstance3D) -> bool:
	return on.has(gi.get_parent()) and fits(gi)


## `sun`: does it throw the sun's shadow too (else each part throws its own)? True when something changed.
func step(sun: bool) -> bool:
	var by := {}
	var key := 17
	for gi: Variant in _of._lit:
		if is_instance_valid(gi) and not OneSkin.is_one(gi) and fits(gi) and gi.visible and not (gi as Node).is_queued_for_deletion():
			var sk: Node = gi.get_parent()
			if gi.has_meta(READY) and not (_of.throws or _of.by_fire or on.has(sk)):
				continue  # (made when it is first needed)
			if not by.has(sk):
				by[sk] = []
			by[sk].append(gi)
			key = key * 31 + (gi.get_meta(READY) if gi.has_meta(READY) else (gi as MeshInstance3D).mesh).get_instance_id() + int(sk.get_instance_id() % 1009)
	if key == _key:
		return false
	_key = key
	clear()
	for sk: Skeleton3D in by:
		var surfaces := 0
		for gi: MeshInstance3D in by[sk]:
			surfaces += gi.mesh.get_surface_count()
		var ready: Mesh = (by[sk][0] as Node).get_meta(READY) if by[sk].size() == 1 and (by[sk][0] as Node).has_meta(READY) else null
		if surfaces < 2 and ready == null:
			continue
		var parts: Array = by[sk].filter(func(gi: MeshInstance3D) -> bool:
			return not (_of._clothed(gi) or WITHIN.any(func(w: String) -> bool: return String(gi.name).contains(w))))
		if parts.is_empty():
			continue
		var mi := MeshInstance3D.new()
		mi.name = NAME
		mi.mesh = ready if ready != null else mesh_of(parts.map(func(gi: MeshInstance3D) -> Mesh: return gi.mesh))
		mi.skin = (parts[0] as MeshInstance3D).skin
		mi.material_override = plain()
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		mi.visible = sun and _of.throws
		sk.add_child(mi)
		mi.skeleton = NodePath("..")
		on[sk] = mi
	return true


func clear() -> void:
	for mi: Variant in on.values():
		if is_instance_valid(mi):
			(mi as Node).queue_free()
	on.clear()


static func plain() -> StandardMaterial3D:
	if _stuff == null:
		_stuff = StandardMaterial3D.new()
		_stuff.cull_mode = BaseMaterial3D.CULL_DISABLED
	return _stuff


## All surfaces of these meshes as one, each in the coarsest form whose outline is less than COARSE off, with only the corners that form has.
static func mesh_of(meshes: Array) -> ArrayMesh:
	var key := hash(meshes.map(func(m: Mesh) -> int: return m.get_instance_id()))
	if _made.has(key):
		return _made[key]
	var v := PackedVector3Array()
	var bones := PackedInt32Array()
	var weights := PackedFloat32Array()
	var index := PackedInt32Array()
	var new := {}  # place -> corner (corners of two parts or of a seam in the picture are one)
	for m: ArrayMesh in meshes:
		for s in m.get_surface_count():
			var a := m.surface_get_arrays(s)
			if a.is_empty() or a[Mesh.ARRAY_BONES] == null:
				continue
			var from: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
			var each := (a[Mesh.ARRAY_BONES] as PackedInt32Array).size() / from.size()
			for i in _indices(m, s, a):
				var here := Vector3i((from[i] / WELD).round())
				var at: int = new.get(here, -1)
				if at < 0:
					at = v.size()
					new[here] = at
					v.append(from[i])
					for k in 4:  # (of eight, the first four are the strongest)
						bones.append(a[Mesh.ARRAY_BONES][i * each + k])
						weights.append(a[Mesh.ARRAY_WEIGHTS][i * each + k])
				index.append(at)
	var out := ArrayMesh.new()
	if not index.is_empty():
		var a: Array = []
		a.resize(Mesh.ARRAY_MAX)
		a[Mesh.ARRAY_VERTEX] = v
		a[Mesh.ARRAY_BONES] = bones
		a[Mesh.ARRAY_WEIGHTS] = weights
		a[Mesh.ARRAY_INDEX] = _fewer(v, index, MOST, 0.05)
		out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	if _made.size() >= KEPT:
		_made.clear()
	_made[key] = out
	return out


## The same for a thing without bones, all its surfaces as one.
static func coarse(m: Mesh) -> ArrayMesh:
	var key := hash([m.get_instance_id(), "thing"])
	if _made.has(key):
		return _made[key]
	var v := PackedVector3Array()
	var index := PackedInt32Array()
	var new := {}
	for p in m.get_faces():
		var here := Vector3i((p / WELD).round())
		if not new.has(here):
			new[here] = v.size()
			v.append(p)
		index.append(new[here])
	var out := ArrayMesh.new()
	if not index.is_empty():
		var a: Array = []
		a.resize(Mesh.ARRAY_MAX)
		a[Mesh.ARRAY_VERTEX] = v
		a[Mesh.ARRAY_INDEX] = _fewer(v, index, 60, 0.03)
		out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	_made[key] = out
	return out


## Not many more than `most` triangles, but none further off than `off` of the size of it all.
static func _fewer(v: PackedVector3Array, index: PackedInt32Array, most: int, off: float) -> PackedInt32Array:
	var a: Array = []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = v
	a[Mesh.ARRAY_INDEX] = index
	var st := SurfaceTool.new()
	st.create_from_arrays(a)
	var out := st.generate_lod(off, most * 3) if index.size() > most * 3 else index
	return out if not out.is_empty() else index


static func _indices(m: ArrayMesh, s: int, a: Array) -> PackedInt32Array:
	var best := PackedInt32Array()
	if a[Mesh.ARRAY_INDEX] != null:
		best = a[Mesh.ARRAY_INDEX]
	else:
		best = PackedInt32Array(range((a[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()))
	var about := RenderingServer.mesh_get_surface(m.get_rid(), s)
	for lod: Dictionary in about.get("lods", []):  # (from fine to coarse)
		if float(lod.edge_length) > COARSE:
			break
		best = corners(lod.index_data, int(about.vertex_count))
	return best


## The corners of a coarser form as the graphics chip has them.
static func corners(raw: PackedByteArray, of: int) -> PackedInt32Array:
	if of > 65536:
		return raw.to_int32_array()
	var out := PackedInt32Array()
	out.resize(raw.size() / 2)
	for i in out.size():
		out[i] = raw.decode_u16(i * 2)
	return out


static func forget() -> void:
	_made.clear()
	_stuff = null
