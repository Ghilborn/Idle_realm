extends RefCounted
## What moves in a view when nobody walks there (AmbientLife, docs/plans/world_rebuild, S2-19).

var _t: Object


func _init(the_runner: Object) -> void:
	_t = the_runner


func cases() -> Array:
	return [["world3d: leaves, moths and pigeons are light", light], ["world3d: pigeons sit where one can walk", open_ground],
		["world3d: one body throws the shadows of many clothes", shadow_body], ["world3d: feet and shadows of things are lumped together", lumps], ["world3d: the bare body is drawn as one", one_skin]]


func light() -> void:
	var b := AmbientLife.bird()
	var n := b.surface_get_array_len(0) / 3
	var c := AmbientLife.cfg()
	_t.call("_check", n <= 320, "a pigeon has %d triangles" % n)
	_t.call("_check", b.get_aabb().size.z < 0.4 and b.get_aabb().position.y >= 0.0, "a pigeon is %s" % b.get_aabb())
	var all := n * int(c.birds.most) + 2 * (int(c.leaves.trees) * int(c.leaves.each) + int(c.moths.lamps) * int(c.moths.each))
	_t.call("_check", all <= 3000, "all that moves has %d triangles" % all)
	_t.call("_check", float(c.birds.shy) < float(c.birds.near[0]) and float(c.birds.near[1]) < AmbientLife.LOST, "they fly off as soon as they come: %s" % c.birds)


func open_ground() -> void:
	var gen := WorldCache.shared(7, _t.get("_world_cfg"))
	var c: Vector2i = gen.town.spawn_cell
	_t.call("_check", AmbientLife.is_open(gen, c), "not on the square, %s" % c)
	for i in 400:
		var p := c + Vector2i(i % 20 - 10, i / 20 - 10)
		_t.call("_check", gen.is_walkable(p) or not AmbientLife.is_open(gen, p), "in a wall at %s" % p)
	var fields: Dictionary = gen.town.field_cells
	_t.call("_check", not fields.is_empty(), "no fields to keep them out of")
	for f: Vector2i in fields:
		if not (AmbientLife.by_crops(gen, f, {}) and AmbientLife.by_crops(gen, f + Vector2i(AmbientLife.WALKS, 0), {})):
			_t.call("_check", false, "in the field at %s" % f)
			break
	_t.call("_check", not AmbientLife.by_crops(gen, c, {}) and AmbientLife.by_crops(gen, c, {c + Vector2i(1, 2): true}), "the hero's own crops at %s" % c)


const WORN := {"legs": "common_pants"}


## Eight parts of a body are one mesh with all their triangles, and themselves again where the shadows need them.
func one_skin() -> void:
	var a := Actor3D.new("hero")
	var was := Quality3D.step
	Quality3D.step = 2
	a.dress(false, WORN)
	for look in 2:  # (dressed again: still one)
		var ones := a._lit.filter(func(gi: GeometryInstance3D) -> bool: return OneSkin.is_one(gi))
		var parts := a._lit.filter(func(gi: GeometryInstance3D) -> bool: return String(gi.name).begins_with("body_"))
		_t.call("_check", ones.size() == 1 and parts.size() == 8 and parts.all(func(gi: GeometryInstance3D) -> bool: return gi.layers == 0), "%d bodies of %d parts" % [ones.size(), parts.size()])
		var m := (ones[0] as MeshInstance3D).mesh as ArrayMesh
		var n := 0
		for gi: MeshInstance3D in parts:
			n += (gi.mesh as ArrayMesh).surface_get_array_index_len(0)
		_t.call("_check", m.get_surface_count() == 1 and m.surface_get_array_index_len(0) == n, "%d corners for %d" % [m.surface_get_array_index_len(0), n])
		var lods: Array = RenderingServer.mesh_get_surface(m.get_rid(), 0).get("lods", [])
		_t.call("_check", lods.size() >= 4 and (lods[-1].index_data as PackedByteArray).size() < n / 8, "%d coarser forms" % lods.size())
		a.dress(false, WORN)
	var clothes := MeshInstance3D.new()  # (two parts of one stuff on other bones: a second one beside the first)
	clothes.mesh = (a._lit[0] as MeshInstance3D).mesh
	clothes.skin = (a._lit[0] as MeshInstance3D).skin.duplicate()
	clothes.set_surface_override_material(0, ShaderMaterial.new())
	clothes.get_surface_override_material(0).shader = Actor3D.LIT
	a._lit[0].get_parent().add_child(clothes)
	var twin := clothes.duplicate() as MeshInstance3D
	clothes.get_parent().add_child(twin)
	for i in 3:
		a._find_lit()
		_t.call("_check", a._lit.filter(OneSkin.is_one).size() == 2 and not a.shade.on.values().any(OneSkin.is_one), "%d drawn together at look %d" % [a._lit.filter(OneSkin.is_one).size(), i])
	clothes.free()
	twin.free()
	Quality3D.step = 4
	a._find_lit()
	_t.call("_check", a._lit.all(func(gi: GeometryInstance3D) -> bool: return not OneSkin.is_one(gi) and gi.layers == 1), "a part stays hidden on High")
	Quality3D.step = was
	a.free()
	OneSkin.forget()


## One mesh throws the shadows of all that somebody wears.
func shadow_body() -> void:
	var a := Actor3D.new("hero")
	_t.call("_check", ShadowBody.WITHIN.size() > 0 and a.shade.on.is_empty(), "a shadow before anything is worn")
	a.dress(false, WORN)
	a.shade.step(true)
	_t.call("_check", a.shade.on.size() == 1, "%d shadow bodies" % a.shade.on.size())
	for sk: Skeleton3D in a.shade.on:
		var mi: MeshInstance3D = a.shade.on[sk]
		var n: int = (mi.mesh as ArrayMesh).surface_get_array_index_len(0) / 3
		_t.call("_check", mi.mesh.get_surface_count() == 1 and n > 200 and n <= 2 * ShadowBody.MOST, "it has %d triangles" % n)
		_t.call("_check", absf(mi.mesh.get_aabb().size.y - 1.75) < 0.4, "it is %s large" % mi.mesh.get_aabb().size)
		_t.call("_check", mi.skin != null and not a._lit.has(mi), "no bones, or it counts as a part")
	_t.call("_check", not a.shade.step(true), "it is made anew every frame")
	a.free()
	ShadowBody.forget()


## The feet and shadows of things that stand together are one thing to draw, and go when the things go.
func lumps() -> void:
	var layer := Node3D.new()
	(Engine.get_main_loop() as SceneTree).root.add_child(layer)
	var still := Still3D.new()
	layer.add_child(still)
	var before := Iso3D.origin
	Iso3D.origin = Vector2i.ZERO
	var things: Array[MeshInstance3D] = []
	for x in [1.0, 3.0, 5.0]:
		var mi := MeshInstance3D.new()
		mi.name = "Shade"
		mi.mesh = BoxMesh.new()
		mi.material_override = StandardMaterial3D.new()
		mi.position = Vector3(x, 0.5, 2.0)
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		layer.add_child(mi)
		still.add(mi, layer)
		things.append(mi)
	var look := func() -> void: still.look(Vector2.ZERO, Vector2(30.0, 30.0), Vector3(0.5, -0.7, 0.5), [] as Array[ScreenSieve.Cover], 1)
	look.call()
	var lump: MeshInstance3D = still._lumps.values()[0][2]
	_t.call("_check", still.count() == 1 and lump.mesh.get_faces().size() == 3 * 36 and lump.visible, "three boxes are %d things, %d corners" % [still.count(), lump.mesh.get_faces().size()])
	things[1].free()
	still._lumps.values()[0][1] = 0  # (long ago)
	look.call()
	_t.call("_check", lump.mesh.get_faces().size() == 2 * 36, "the shadow of what is gone stays")
	Iso3D.origin = before
	layer.free()
