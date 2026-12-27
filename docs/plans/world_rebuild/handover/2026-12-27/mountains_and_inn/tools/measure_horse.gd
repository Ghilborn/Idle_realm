extends SceneTree
func _initialize() -> void:
	_run.call_deferred()
func _run() -> void:
	for breed in ["pony","riding_horse","destrier"]:
		var h := Horse3D.new()
		root.add_child(h)
		h.apply_look({"breed": breed, "coat_name": "Bay"}, false)
		await process_frame
		if h.has_method("step"): h.step(0.0)
		var pts := PackedVector3Array()
		var body := PackedVector3Array()
		for n in h._meshes:
			var mi: MeshInstance3D = n
			var sk: Skeleton3D = mi.get_node(mi.skeleton)
			for s in mi.mesh.get_surface_count():
				var a := mi.mesh.surface_get_arrays(s)
				var vv: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
				var bo: PackedInt32Array = a[Mesh.ARRAY_BONES]
				var we: PackedFloat32Array = a[Mesh.ARRAY_WEIGHTS]
				var k := bo.size() / vv.size()
				var bind: Array = []
				for b in mi.skin.get_bind_count():
					var bi := mi.skin.get_bind_bone(b)
					if bi < 0: bi = sk.find_bone(mi.skin.get_bind_name(b))
					bind.append(sk.global_transform * sk.get_bone_global_pose(bi) * mi.skin.get_bind_pose(b))
				for i in vv.size():
					var p := Vector3.ZERO
					for j in k:
						if we[i*k+j] > 0: p += (bind[bo[i*k+j]] as Transform3D) * vv[i] * we[i*k+j]
					pts.append(p)
					if not Horse3D.is_hair(mi): body.append(p)
		var lo := Vector3.INF; var hi := -Vector3.INF
		for p in pts: lo = lo.min(p); hi = hi.max(p)
		print("HORSE ", breed, " lo ", lo, " hi ", hi, " size ", h._size)
		if breed == "destrier":
			var ax := 0 if hi.x - lo.x > hi.z - lo.z else 2
			var f := lo[ax]
			while f < hi[ax]:
				var a := Vector3.INF; var b := -Vector3.INF; var top := -INF; var bl := INF
				var w9 := 0.0
				for p in body:
					if p[ax] >= f and p[ax] < f + 0.15:
						a = a.min(p); b = b.max(p)
						if p.y > 0.75 and p.y < 1.25: w9 = maxf(w9, absf(p[2-ax]))
				print("H along %.2f half %.2f..%.2f y %.2f..%.2f flank half %.2f" % [f, a[2-ax], b[2-ax], a.y, b.y, w9])
				f += 0.15
			for n in ["chest","elbow","shoulder"]: 
				pass
			for i in h._skeleton.get_bone_count(): print("B ", h._skeleton.get_bone_name(i), " ", h._skeleton.global_transform * h._skeleton.get_bone_global_pose(i).origin)
	quit()
