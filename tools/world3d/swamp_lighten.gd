extends SceneTree
## Lighter forms of the swamp's models, for the size at which the game shows them: <id>.res -> <id>_far.res in assets/world3d/swamp/.
## Run three times, with a work folder: this with `-- out <dir>`, blender -b --python tools/world3d/swamp_lighten.py -- <dir>, this with `-- in <dir>`.

const IDS: Array[String] = ["fern", "cattails", "glowplant", "patch", "shroom_1", "shroom_2", "shroom_3"]
const SMALL: Array[String] = ["shroom_1_small", "shroom_2_small", "shroom_3_small"]  # the little ones at the feet of the great


func _initialize() -> void:
	var o := OS.get_cmdline_user_args()
	for id in IDS + (SMALL if o[0] == "in" else []):
		if o[0] == "out":
			var mesh := load("res://assets/world3d/swamp/%s.res" % id) as ArrayMesh
			var a := mesh.surface_get_arrays(0)
			var n := (a[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
			var f := FileAccess.open(o[1].path_join(id + ".in"), FileAccess.WRITE)
			var col: Variant = a[Mesh.ARRAY_COLOR]
			var uv: Variant = a[Mesh.ARRAY_TEX_UV]
			var idx: PackedInt32Array = a[Mesh.ARRAY_INDEX] if a[Mesh.ARRAY_INDEX] != null else PackedInt32Array(range(n))
			f.store_line(JSON.stringify([n, idx.size(), col != null, uv != null]))
			f.store_buffer((a[Mesh.ARRAY_VERTEX] as PackedVector3Array).to_byte_array())
			f.store_buffer((a[Mesh.ARRAY_NORMAL] as PackedVector3Array).to_byte_array())
			if col != null:
				f.store_buffer((col as PackedColorArray).to_byte_array())
			if uv != null:
				f.store_buffer((uv as PackedVector2Array).to_byte_array())
			f.store_buffer(idx.to_byte_array())
			print(id, " ", n, " points ", idx.size() / 3, " triangles, colour ", col != null, " uv ", uv != null, " surfaces ", mesh.get_surface_count(), " other ", range(a.size()).filter(func(i: int) -> bool: return a[i] != null))
		else:
			var f := FileAccess.open(o[1].path_join(id + ".out"), FileAccess.READ)
			var head: Array = JSON.parse_string(f.get_line())
			var n := int(head[0])
			var st := SurfaceTool.new()
			st.begin(Mesh.PRIMITIVE_TRIANGLES)
			var at := f.get_buffer(n * 12).to_vector3_array()
			var nor := f.get_buffer(n * 12).to_vector3_array()
			var col := f.get_buffer(n * 16).to_color_array() if head[1] else PackedColorArray()
			var uv := f.get_buffer(n * 8).to_vector2_array() if head[2] else PackedVector2Array()
			for i in n:
				if head[1]:
					st.set_color(col[i])
				if head[2]:
					st.set_uv(uv[i])
				st.set_normal(nor[i])
				st.add_vertex(at[i])
			st.index()
			ResourceSaver.save(st.commit(), "res://assets/world3d/swamp/%s.res" % (id if id in SMALL else id + "_far"), ResourceSaver.FLAG_COMPRESS)
			print(id, " ", n / 3)
	quit()
