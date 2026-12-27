extends SceneTree
## For tools/world3d/kit_unseen.py: writes the corners of every kit model to a folder. -- <folder>


func _init() -> void:
	var to := OS.get_cmdline_user_args()[0]
	KitHouse.read_sheets()
	KitHouse._book()
	for mesh: String in KitHouse._numbers:
		var one: Dictionary = KitHouse._numbers[mesh]
		var f := FileAccess.open("%s/%s.bin" % [to, mesh], FileAccess.WRITE)
		var v: PackedVector3Array = one.arrays[Mesh.ARRAY_VERTEX]
		var i: PackedInt32Array = one.arrays[Mesh.ARRAY_INDEX]
		f.store_32(v.size())
		f.store_32(i.size())
		f.store_buffer(v.to_byte_array())
		f.store_buffer(i.to_byte_array())
		f.store_buffer(String(one.md5).to_ascii_buffer())
	print("DUMPED ", KitHouse._numbers.size())
	quit()
