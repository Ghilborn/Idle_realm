class_name OneSkin
extends RefCounted
## Somebody dressed in many parts wears few materials: eight parts of the hero's body have one picture, his boots, belt and trousers the same
## leather. Here all that looks alike and hangs on the same bones is one surface, one draw call, with the parts' own coarser forms
## (docs/plans/world_rebuild, S2-22). The parts stay where they are, for their shadows and for whoever asks for them, but no camera sees them.

const NAME := "OneSkin"
const MARK := &"one_skin"
const FORMS := 16  # coarser forms at most
const KEPT := 24  # looks remembered

static var _made := {}  # the ids of the meshes in it and what goes with what -> ArrayMesh


static func is_one(gi: Node) -> bool:
	return gi.has_meta(MARK)  # (its name is another when somebody has two)


## Draws what is alike among these parts of somebody together, or each by itself again. What is drawn in their place is added to `parts`.
static func join(parts: Array[GeometryInstance3D], on: bool) -> Array[MeshInstance3D]:
	var out: Array[MeshInstance3D] = []
	var sets := {}  # the bones and how it hangs on them -> parts
	for gi in parts.duplicate():
		if is_one(gi):
			parts.erase(gi)
			gi.name = "Gone"
			gi.queue_free()
		elif ShadowBody.fits(gi):
			gi.layers = 1
			if on and gi.visible and range((gi as MeshInstance3D).mesh.get_surface_count()).all(func(s: int) -> bool: return (gi as MeshInstance3D).get_active_material(s) is ShaderMaterial):
				var key := [gi.get_parent().get_instance_id(), (gi as MeshInstance3D).skin.get_instance_id()]
				if not sets.has(key):
					sets[key] = []
				sets[key].append(gi)
	for own: Array in sets.values():
		var looks: Array[ShaderMaterial] = []
		var groups: Array = []  # of each look: [[mesh, surface], ...]
		var n := 0
		for mi: MeshInstance3D in own:
			for s in mi.mesh.get_surface_count():
				n += 1
				var m := mi.get_active_material(s) as ShaderMaterial
				var at := -1
				for i in looks.size():
					if at < 0 and _alike(m, looks[i]) and mi.mesh.surface_get_format(s) == groups[i][0][0].surface_get_format(groups[i][0][1]):
						at = i
				if at < 0:
					at = looks.size()
					looks.append(m)
					groups.append([])
				groups[at].append([mi.mesh, s])
		if looks.size() == n:
			continue
		var one := MeshInstance3D.new()
		one.name = NAME
		one.set_meta(MARK, true)
		one.mesh = mesh_of(groups)
		one.skin = own[0].skin
		for i in looks.size():
			one.set_surface_override_material(i, looks[i])
		one.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		(own[0] as Node).get_parent().add_child(one)
		one.skeleton = NodePath("..")
		for mi: MeshInstance3D in own:
			mi.layers = 0
		parts.append(one)
		out.append(one)
	return out


static func _alike(m: ShaderMaterial, n: ShaderMaterial) -> bool:
	return m == n or m.shader == n.shader and m.shader.get_shader_uniform_list().all(func(u: Dictionary) -> bool: return m.get_shader_parameter(u.name) == n.get_shader_parameter(u.name))


## One surface for each of these groups.
static func mesh_of(groups: Array) -> ArrayMesh:
	var key := hash(groups.map(func(g: Array) -> Array: return g.map(func(p: Array) -> Array: return [(p[0] as Mesh).get_instance_id(), p[1]])))
	if _made.has(key):
		return _made[key]
	var out := ArrayMesh.new()
	for g: Array in groups:
		_add(out, g)
	if _made.size() >= KEPT:
		_made.clear()
	_made[key] = out
	return out


static func _add(out: ArrayMesh, group: Array) -> void:
	var all: Array = []
	var forms: Array = []  # of each part: [[how far it is off, its corners], ...] from fine to coarse
	var offs: Array[float] = []
	var first := 0
	var eight := false
	for p: Array in group:
		var m: ArrayMesh = p[0]
		var a := m.surface_get_arrays(p[1])
		var n := (a[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
		if all.is_empty():
			all = a.duplicate()
			all[Mesh.ARRAY_INDEX] = PackedInt32Array()
			eight = (a[Mesh.ARRAY_BONES] as PackedInt32Array).size() == n * 8
		else:
			for i in Mesh.ARRAY_INDEX:
				if all[i] != null:
					all[i].append_array(a[i])
		var own: Array = [[0.0, _moved(a[Mesh.ARRAY_INDEX], first)]]
		var about := RenderingServer.mesh_get_surface(m.get_rid(), p[1])
		for lod: Dictionary in about.get("lods", []):
			own.append([float(lod.edge_length), _moved(ShadowBody.corners(lod.index_data, int(about.vertex_count)), first)])
			offs.append(float(lod.edge_length))
		forms.append(own)
		first += n
	for own: Array in forms:
		all[Mesh.ARRAY_INDEX].append_array(own[0][1])
	offs.sort()
	var lods := {}
	var some := range(mini(group.size(), offs.size()) - 1, offs.size(), maxi(1, ceili(offs.size() / float(FORMS))))
	if not offs.is_empty() and some[-1] != offs.size() - 1:
		some.append(offs.size() - 1)
	for i: int in (some if not offs.is_empty() else []):
		var index := PackedInt32Array()
		for own: Array in forms:
			var best: PackedInt32Array = own[0][1]
			for f: Array in own:
				if f[0] <= offs[i]:
					best = f[1]
			index.append_array(best)
		lods[offs[i]] = index
	out.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, all, [], lods, Mesh.ARRAY_FLAG_USE_8_BONE_WEIGHTS if eight else 0)


static func _moved(index: PackedInt32Array, by: int) -> PackedInt32Array:
	var out := index.duplicate()
	for i in out.size():
		out[i] += by
	return out


static func forget() -> void:
	_made.clear()
