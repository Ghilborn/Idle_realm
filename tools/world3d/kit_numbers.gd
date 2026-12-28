extends SceneTree
## Writes down the corners of every kit model (assets/world3d/kit/*.glb) in one file, data/world3d/kit/numbers.res, for KitHouse, which melts
## houses out of them on another thread. Reading them back out of a loaded mesh would make the game wait for the graphics chip, once for
## every model. Run it after models have been made or changed (seconds); the test "world3d: the kit's numbers are fresh" tells when it is due.
##   w3 godot --headless --script res://tools/world3d/kit_numbers.gd


func _init() -> void:
	var all := {}
	var corners := 0
	for f in DirAccess.get_files_at("res://assets/world3d/kit"):
		if f.ends_with(".glb"):
			var one := KitHouse.read_model(f.trim_suffix(".glb"))
			corners += (one.arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
			all[f.trim_suffix(".glb")] = one
	for n in RoofLife.loose():
		all[n] = KitHouse.read_model(n)
		corners += (all[n].arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()
	var r := Resource.new()
	r.set_meta("numbers", all)
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(KitHouse.NUMBERS.get_base_dir()))
	var ok := ResourceSaver.save(r, KitHouse.NUMBERS, ResourceSaver.FLAG_COMPRESS)
	print("NUMBERS %s: %d models, %d corners, %.1f MB" % ["OK" if ok == OK else "FAILED", all.size(), corners,
		FileAccess.get_file_as_bytes(KitHouse.NUMBERS).size() / 1048576.0])
	quit(ok)
