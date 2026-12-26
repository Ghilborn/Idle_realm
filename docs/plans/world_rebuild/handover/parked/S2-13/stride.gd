extends SceneTree
func _initialize() -> void:
	for f in [false, true]:
		var a := Actor3D.new("townsfolk"); root.add_child(a); a.body._load_rig(f)
		for c in ["Walking", "Run_03"]:
			var ap := a.body._anim_player; ap.play(c); var sk := a.body._skeleton; var foot := sk.find_bone("mixamorig_LeftFoot")
			if foot < 0: foot = a.body._find_bone("mixamorig_LeftFoot")
			var len := ap.current_animation_length; var pts := []; var N := 60
			for i in N:
				ap.seek(len*i/N, true); ap.advance(0.0); sk.force_update_all_bone_transforms()
				pts.append(sk.global_transform * sk.get_bone_global_pose(foot).origin)
			ap.callback_mode_process = 2
			var ymin := 9.0; for p in pts: ymin = minf(ymin, p.y)
			var v := []
			for i in N:
				if pts[i].y < ymin + 0.03: v.append(Vector2(pts[(i+1)%N].x-pts[i].x, pts[(i+1)%N].z-pts[i].z).length()/(len/N))
			v.sort()
			print("STRIDE ", f, " ", c, " len ", len, " units/s at the ground ", v[v.size()/2] if v.size() else -1, " n ", v.size())
	quit()
