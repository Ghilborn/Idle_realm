class_name Still3D
extends Node3D
## The loose things of a street that stand still, drawn together: whatever has the same mesh and the same material is one MultiMesh, however
## many lampposts, feet and shines there are, and only what is in the picture and behind no house (docs/plans/world_rebuild, S2-37;
## GUIDE.md 8.4). Their dark feet and the coarse shapes that throw their shadows, different for every thing and seen by nobody as such, are
## one mesh for each LUMP of land. Each thing keeps its own node, unseen, which says where it stands and what it looks like now.

const LUMP := 32  # cells; half as much for what throws shadows, which has more triangles
const MARKET := 14.0  # cells: the stalls of a market, three to five to a lump
const REST := 120  # milliseconds without a change until a lump is made anew

var _all: Array = []  # [MeshInstance3D, its packed place, its box in cells of the world, that box on the screen, the houses that can hide it]
var _drawn := {}  # mesh, material and shadow -> MultiMeshInstance3D
var _home := Vector2i(1 << 30, 0)
var _new := false
var _lumps := {}  # what of which square of land -> [its things as [MeshInstance3D, Transform3D], when it changed last or -1, its MeshInstance3D, its box in cells of the world]
var _covers_for := -1


## `under`: the layer that the thing stands in.
func add(mi: MeshInstance3D, under: Node3D) -> void:
	if _home.x == 1 << 30:
		_home = Iso3D.origin
	var t := mi.transform
	var up: Node = mi.get_parent()
	while up != under:
		t = (up as Node3D).transform * t
		up = up.get_parent()
	var world := Vector3(Iso3D.origin.x, 0.0, Iso3D.origin.y)
	var box := t * mi.mesh.get_aabb()
	box.position += world
	t.origin += world - Vector3(_home.x, 0.0, _home.y)
	mi.visible = false
	var shade := mi.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	if mi.has_meta("lump") and mi.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF:  # (a market: every stall another shape, colour and angle, one picture)
		_into("market %d %s" % [mi.material_override.get_instance_id(), Vector2i((Vector2(box.get_center().x, box.get_center().z) / MARKET).floor())], mi, t)
		return
	if shade or mi.name == &"Foot":
		var key := "%s %s" % ["shade" if shade else str(mi.material_override.get_instance_id()), Vector2i((Vector2(box.get_center().x, box.get_center().z) / (LUMP / 2 if shade else LUMP)).floor())]
		_into(key, mi, t)
		return
	var place := {}
	Plants3D.pack(place, "at", t)
	_all.append([mi, place.at, box, ScreenSieve.frame(box), null])
	mi.tree_exiting.connect(func() -> void: _new = true)
	_new = true


func _into(key: String, mi: MeshInstance3D, t: Transform3D) -> void:
	if not _lumps.has(key):
		_lumps[key] = [[], 0, null, AABB()]
	_lumps[key][0].append([mi, t])
	_lumps[key][1] = Time.get_ticks_msec()
	mi.tree_exiting.connect(func() -> void:
		if _lumps.has(key):
			_lumps[key][1] = Time.get_ticks_msec()
		_new = true)
	_new = true


## Some meshes were exchanged for thinner ones (FrontOnly).
func changed() -> void:
	for key: String in _lumps:
		if key.begins_with("market"):
			_lumps[key][1] = Time.get_ticks_msec()
	_new = true


func is_new() -> bool:
	return _new


## `middle`, `half`: the picture on the screen (ScreenSieve), of the world's cells.
func look(middle: Vector2, half: Vector2, sun_way: Vector3, covers: Array[ScreenSieve.Cover], covers_for: int) -> void:
	_new = false
	position = Vector3(_home.x - Iso3D.origin.x, 0.0, _home.y - Iso3D.origin.y)
	var picture := Rect2(middle - half, half * 2.0)
	var lists := {}
	var like := {}
	var left: Array = []
	for one: Array in _all:
		if not is_instance_valid(one[0]) or (one[0] as Node).is_queued_for_deletion():
			continue
		left.append(one)
		var mi: MeshInstance3D = one[0]
		var seen := false
		if mi.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY and picture.intersects(one[3]):
			if one[4] == null or _covers_for != covers_for:
				one[4] = ScreenSieve.behind(one[2], covers)
			seen = not (one[4] as Array).any(func(c: ScreenSieve.Cover) -> bool: return c.solid())
		if not seen and mi.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_OFF:
			seen = sun_way.y < 0.0 and picture.intersects(shadow_frame(one[2], sun_way))
		if seen:
			var key := "%d %d %d" % [mi.mesh.get_instance_id(), mi.material_override.get_instance_id(), mi.cast_shadow]
			if not lists.has(key):
				lists[key] = PackedFloat32Array()
				like[key] = mi
			lists[key].append_array(one[1])
	_all = left
	_covers_for = covers_for
	for key: String in _drawn.keys():
		if not lists.has(key):
			_drawn[key].queue_free()
			_drawn.erase(key)
	for key: String in lists:
		if not _drawn.has(key):
			var mm := MultiMesh.new()
			mm.transform_format = MultiMesh.TRANSFORM_3D
			mm.mesh = like[key].mesh
			var node := MultiMeshInstance3D.new()
			node.name = like[key].name
			node.multimesh = mm
			node.material_override = like[key].material_override
			node.cast_shadow = like[key].cast_shadow
			add_child(node)
			_drawn[key] = node
		Plants3D.fill(_drawn[key].multimesh, lists[key])
	for key: String in _lumps.keys():
		_lump(key, picture, sun_way)


func _lump(key: String, picture: Rect2, sun_way: Vector3) -> void:
	var l: Array = _lumps[key]
	if l[1] >= 0 and Time.get_ticks_msec() - int(l[1]) < REST and l[2] != null:
		_new = true  # (more of it is still coming: asked again)
	elif l[1] >= 0:
		l[1] = -1
		l[0] = l[0].filter(func(one: Array) -> bool: return is_instance_valid(one[0]) and not (one[0] as Node).is_queued_for_deletion())
		if l[0].is_empty():
			if l[2] != null:
				l[2].queue_free()
			_lumps.erase(key)
			return
		var st := SurfaceTool.new()
		for one: Array in l[0]:
			var mesh: Mesh = (one[0] as MeshInstance3D).mesh if not key.begins_with("shade") else ShadowBody.coarse((one[0] as MeshInstance3D).mesh)
			for s in mesh.get_surface_count():
				st.append_from(mesh, s, one[1])
		if l[2] == null:
			var first: MeshInstance3D = l[0][0][0]
			l[2] = MeshInstance3D.new()
			l[2].name = "Lump"
			l[2].cast_shadow = first.cast_shadow
			l[2].material_override = ShadowBody.plain() if key.begins_with("shade") else first.material_override
			add_child(l[2])
		l[2].mesh = st.commit()
		l[3] = l[2].mesh.get_aabb()
		l[3].position += Vector3(_home.x, 0.0, _home.y)
	var shade := (l[2] as MeshInstance3D).cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	l[2].visible = sun_way.y < 0.0 and picture.intersects(shadow_frame(l[3], sun_way)) if shade else picture.intersects(ScreenSieve.frame(l[3]))


## Where the shadow of a box can lie on the screen, with the box itself.
static func shadow_frame(b: AABB, sun_way: Vector3) -> Rect2:
	var fall := Vector3(sun_way.x, 0.0, sun_way.z) / maxf(-sun_way.y, 0.15) * b.size.y
	return ScreenSieve.frame(b).merge(ScreenSieve.frame(AABB(b.position + fall, Vector3(b.size.x, 0.0, b.size.z))))


func count() -> int:
	return _drawn.size() + _lumps.size()
