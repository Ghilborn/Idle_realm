extends SceneTree
## Writes down the corners of all pieces of the city walls (assets/world3d/pieces/fw_*.glb) in one file for WallLayer, which melts whole runs out of
## them on another thread, as kit_numbers.gd does for the houses. fort.sh runs it.


func _init() -> void:
	var all := {}
	var corners := 0
	for f in DirAccess.get_files_at("res://assets/world3d/pieces"):
		if f.begins_with("fw_") and f.ends_with(".glb"):
			var root := (load("res://assets/world3d/pieces/" + f) as PackedScene).instantiate()
			var a: Array = ((root.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).mesh as Mesh).surface_get_arrays(0)
			root.free()
			for i in Mesh.ARRAY_MAX:
				if not i in [Mesh.ARRAY_VERTEX, Mesh.ARRAY_NORMAL, Mesh.ARRAY_TANGENT, Mesh.ARRAY_COLOR, Mesh.ARRAY_TEX_UV, Mesh.ARRAY_INDEX]:
					a[i] = null
			corners += (a[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
			all[f.trim_prefix("fw_").trim_suffix(".glb")] = {"arrays": a, "run": PackedFloat32Array(), "md5": FileAccess.get_md5("res://assets/world3d/pieces/" + f)}
	var r := Resource.new()
	r.set_meta("numbers", all)
	var file := "res://assets/world3d/pieces/fw_numbers.res"
	var ok := ResourceSaver.save(r, file, ResourceSaver.FLAG_COMPRESS)
	print("NUMBERS %s: %d models, %d corners, %.2f MB" % ["OK" if ok == OK else "FAILED", all.size(), corners, FileAccess.get_file_as_bytes(file).size() / 1048576.0])
	quit(ok)
