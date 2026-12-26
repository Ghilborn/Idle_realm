extends RefCounted
## World rebuild: the trees, hedges and bushes of the towns (S2-14). Found by tests/run_tests.gd.

const LIST := "res://data/world3d/pieces/trees_town.json"
const NEAR := {"hedge": 900, "bush": 1200}  # most triangles near by; trees 30,000 (single twigs on a skeleton; Plants3D draws few of them so)
const MIDDLE := {"hedge": 250, "bush": 300}  # and at the middle level; trees 5,200

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func cases() -> Array:
	return [["world3d: every town tree has three levels", three_levels], ["world3d: sixty trees are twenty things to draw", few_draws], ["world3d: the light trees are the same trees", light]]


func three_levels() -> void:
	var list: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(LIST))
	var kinds := {}
	for id: String in list:
		var about: Dictionary = list[id]
		kinds[about.kind] = int(kinds.get(about.kind, 0)) + 1
		var most := [int(NEAR.get(about.kind, 30000)), int(MIDDLE.get(about.kind, 5200)), 8]
		for level in 3:
			var mesh := Pieces3D.mesh_of(id, level)
			_check(mesh.get_surface_count() == 1, "%s level %d has %d surfaces" % [id, level, mesh.get_surface_count()])
			var a := mesh.surface_get_arrays(0)
			var n: int = (a[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
			_check(n <= most[level] and n == int(about.lod[level]), "%s level %d has %d triangles, %d allowed" % [id, level, n, most[level]])
			_check((a[Mesh.ARRAY_TEX_UV2] as PackedVector2Array).size() == (a[Mesh.ARRAY_VERTEX] as PackedVector3Array).size(), "%s level %d does not know the wind" % [id, level])
			var box := mesh.get_aabb()
			_check(box.position.y > -0.3 and box.position.y < 0.5, "%s level %d begins at height %.2f" % [id, level, box.position.y])
			var layers := {}
			for c in a[Mesh.ARRAY_COLOR] as PackedColorArray:
				layers[int(c.a * 64.0)] = true
			_check(layers.has(63) if level == 2 else layers.has(60) or layers.has(62) or layers.has(55), "%s level %d has layers %s" % [id, level, layers.keys()])
	for k: String in ["oak", "birch", "pine", "willow", "bush"]:
		_check(kinds.get(k, 0) == 2, "%d kinds of %s" % [kinds.get(k, 0), k])
	_check(kinds.get("hedge", 0) == 3, "a hedge needs a straight piece, a corner and an end")


## The meshes of the lower quality steps: less wood and fewer twigs, in the same place.
func light() -> void:
	for id: String in ["tr_oak_b", "tr_birch_b", "tr_pine_a", "tr_willow_b"]:
		var box := Pieces3D.mesh_of(id, 1).get_aabb()
		var was := Pieces3D.mesh_of(id, 1).get_faces().size() / 3
		for every: int in Plants3D.WIDER:
			var mesh := Plants3D.light_mesh(id, every)
			var n := (mesh.surface_get_arrays(0)[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
			_check(n < was and n > was / 4, "%s: %d triangles with every twig %d, %d before" % [id, n, every, was])
			_check(mesh.get_aabb().is_equal_approx(box), "%s has another size" % id)
			was = n


func few_draws() -> void:
	var ids: Array = (JSON.parse_string(FileAccess.get_file_as_string(LIST)) as Dictionary).keys().filter(func(i: String) -> bool: return not i.contains("hedge") and not i.contains("bush"))
	var p := Pieces3D.new()
	for i in 60:
		p.put(ids[i % ids.size()], Vector3(i, 0, 0))
	p.build()
	_check(p.count() == 60, "%d of 60 trees" % p.count())
	_check(p.get_child_count() <= 10, "%d MultiMeshes: with the shadows more than 20 draw calls" % p.get_child_count())
	for c: MultiMeshInstance3D in p.get_children():
		_check(c.material_override == Pieces3D.leaf_material() and c.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_ON, "%s is not drawn as a tree" % c.name)
	p.free()
