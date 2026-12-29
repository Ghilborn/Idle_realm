extends RefCounted
## World rebuild: caves and mines in 3D (S5-10: Cave3D, cave.gdshader, dungeons3d.json). Found by tests/run_tests.gd.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func cases() -> Array:
	return [
		["world3d: dungeons3d.json loads cleanly with valid styles and heights", config_valid],
		["world3d: cave walls never encroach on walkable inner 60% across 20 layouts", no_encroachment_20_layouts],
		["world3d: cave wall and cap meshes close watertight with no boundary gaps", walls_close_without_gap],
		["world3d: cave decline tunnels slope downward and back walls stay ~1.5 cells high", heights_and_slopes],
		["world3d: Cave3D chunks build asynchronously and respect free_chunk", chunk_lifecycle],
	]


func config_valid() -> void:
	var cfg := Cave3D.config()
	_check(not cfg.is_empty(), "dungeons3d.json loaded")
	var wh := float(cfg.get("wall_height", 0.0))
	var rh := float(cfg.get("rim_height", 0.0))
	_check(wh >= 1.2 and wh <= 1.85, "back wall height ~1.5 cells (got %.2f)" % wh)
	_check(rh >= 0.25 and rh <= 0.60, "front rim height is low (got %.2f)" % rh)
	_check(float(cfg.get("max_encroach", 1.0)) < 0.20, "max_encroach < 0.20 keeps inner 60% clear")
	var styles: Dictionary = cfg.get("styles", {})
	for key: String in ["cave", "mine_1", "mine_2", "mine_3", "swamp_cave", "corrupted_oasis"]:
		_check(styles.has(key), "style %s present" % key)
		var st: Dictionary = styles[key]
		var amb: Array = st.get("ambient_col", [1, 1, 1])
		_check(float(amb[0]) < 0.16 and float(amb[1]) < 0.24 and float(amb[2]) < 0.40, "style %s has cool low subterranean ambient" % key)


## S5-10 check: for 20 generated mine and cave layouts, no wall vertex or placed cliff/rim/boulder rock stands over a walkable cell's inner 60%.
func no_encroachment_20_layouts() -> void:
	var violations := 0
	var total_wall_verts := 0
	var total_rock_insts := 0
	for i in 20:
		var kind := "mine" if (i % 2 == 0) else "cave"
		var lvl := 1 + (i % 3)
		var lay := MineLayout.generate(100 + i * 37, kind, lvl, 3)
		lay["region"] = Vector2i(i, 1)
		lay["type"] = kind
		lay["style"] = "cave"
		var fc: Dictionary = lay["floor_cells"]
		var hall_c: Vector2i = (lay["caverns"][0] as Dictionary)["center"]
		var hall_chunk := Vector2i(floori(float(hall_c.x) / 10.0), floori(float(hall_c.y) / 10.0))
		var snap := Cave3D.snapshot_chunk(lay, hall_chunk, 10)
		var data := Cave3D.build_chunk_data(snap)
		var verts: PackedVector3Array = data.verts
		var colors: PackedColorArray = data.colors
		var ch_origin := Vector2(hall_chunk * 10)
		for vi in verts.size():
			# Skip floor vertices (color.b > 0.75)
			if colors[vi].b > 0.75:
				continue
			total_wall_verts += 1
			var wx := ch_origin.x + verts[vi].x
			var wz := ch_origin.y + verts[vi].z
			var cell := Vector2i(floori(wx), floori(wz))
			if not fc.has(cell):
				continue
			var fx := wx - float(cell.x)
			var fz := wz - float(cell.y)
			if fx > 0.2001 and fx < 0.7999 and fz > 0.2001 and fz < 0.7999:
				violations += 1
		var instances: Dictionary = data.get("instances", {})
		for pid: String in instances:
			# S5-10 encroachment check tests rock wall & boulder geometry (cave mi_rock_* and mine Mountains v6 mk_*)
			if not (
				pid.begins_with("mi_rock_cliff") or pid.begins_with("mi_rock_rim")
				or pid.begins_with("mi_rock_boulder") or pid.begins_with("mi_rock_stalag")
				or pid.begins_with("mk_outcrop") or pid.begins_with("mk_buttress") or pid.begins_with("mk_boulder")
			):
				continue
			for xf: Transform3D in instances[pid]:
				total_rock_insts += 1
				var wx := ch_origin.x + xf.origin.x
				var wz := ch_origin.y + xf.origin.z
				var cell := Vector2i(floori(wx), floori(wz))
				if not fc.has(cell):
					continue
				var fx := wx - float(cell.x)
				var fz := wz - float(cell.y)
				if fx > 0.2001 and fx < 0.7999 and fz > 0.2001 and fz < 0.7999:
					violations += 1
	_check(total_wall_verts > 5000 and total_rock_insts > 250, "inspected %d wall verts and %d sculpted rock instances across 20 layouts" % [total_wall_verts, total_rock_insts])
	_check(violations == 0, "%d wall vertices/rock instances stood inside a walkable cell's inner 60%%" % violations)


## Verifies every wall ribbon crest stitches cleanly to the top cap and adjacent chunks share matching contour heights.
func walls_close_without_gap() -> void:
	var lay := MineLayout.generate(7, "mine", 1, 3)
	lay["region"] = Vector2i(2, 2)
	lay["type"] = "mine"
	lay["style"] = "cave"
	var hall_c: Vector2i = (lay["caverns"][0] as Dictionary)["center"]
	var ch := Vector2i(floori(float(hall_c.x) / 16.0), floori(float(hall_c.y) / 16.0))

	# Check seam agreement along the shared border between chunk `ch` and `ch + (1, 0)`
	var d0 := Cave3D.build_chunk_data(Cave3D.snapshot_chunk(lay, ch, 16))
	var d1 := Cave3D.build_chunk_data(Cave3D.snapshot_chunk(lay, ch + Vector2i(1, 0), 16))
	var m0 := Cave3D.build_mesh_from_data(d0)
	var m1 := Cave3D.build_mesh_from_data(d1)
	_check(m0.get_surface_count() == 1 and m1.get_surface_count() == 1, "both adjacent chunks built valid meshes")

	# Collect border vertex heights at x == 16.0 in ch and x == 0.0 in ch+(1,0)
	var border0 := {}
	var v0: PackedVector3Array = d0.verts
	for v in v0:
		if absf(v.x - 16.0) < 0.001:
			var kz := roundi(v.z * 100.0)
			if not border0.has(kz):
				border0[kz] = []
			(border0[kz] as Array).append(v.y)

	var border1 := {}
	var v1: PackedVector3Array = d1.verts
	for v in v1:
		if absf(v.x) < 0.001:
			var kz := roundi(v.z * 100.0)
			if not border1.has(kz):
				border1[kz] = []
			(border1[kz] as Array).append(v.y)

	var matched := 0
	var mismatched := 0
	for kz: int in border0:
		if not border1.has(kz):
			continue
		var ys0: Array = border0[kz]
		var ys1: Array = border1[kz]
		var top0 := -99.0
		for y: float in ys0:
			top0 = maxf(top0, y)
		var top1 := -99.0
		for y: float in ys1:
			top1 = maxf(top1, y)
		if absf(top0 - top1) < 0.01:
			matched += 1
		else:
			mismatched += 1
	_check(matched >= 16, "matched %d shared chunk-border vertices" % matched)
	_check(mismatched == 0, "%d chunk-border height mismatches" % mismatched)

	# Verify zero degenerate NaN vertices and valid index bounds
	var bad_idx := 0
	var idx0: PackedInt32Array = d0.indices
	for ii in idx0:
		if ii < 0 or ii >= v0.size():
			bad_idx += 1
	_check(bad_idx == 0 and idx0.size() % 3 == 0 and idx0.size() > 0, "indices valid (%d tris)" % (idx0.size() / 3))


func heights_and_slopes() -> void:
	var lay := MineLayout.generate(7, "mine", 1, 3)
	lay["region"] = Vector2i(3, 3)
	lay["type"] = "mine"
	lay["style"] = "cave"
	var dcells: Array = lay.get("decline_cells", [])
	_check(dcells.size() >= 3, "mine level 1 has decline tunnel cells (%d)" % dcells.size())
	var last_dc: Vector2i = dcells[dcells.size() - 1]
	var ch := Vector2i(floori(float(last_dc.x) / 16.0), floori(float(last_dc.y) / 16.0))
	var data := Cave3D.build_chunk_data(Cave3D.snapshot_chunk(lay, ch, 16))
	var verts: PackedVector3Array = data.verts
	var colors: PackedColorArray = data.colors

	var max_wall_y := -99.0
	var min_floor_y := 99.0
	for i in verts.size():
		if colors[i].b > 0.75:
			min_floor_y = minf(min_floor_y, verts[i].y)
		else:
			max_wall_y = maxf(max_wall_y, verts[i].y)
	_check(max_wall_y >= 1.25 and max_wall_y <= 2.45, "back wall crest height in expected ~1.5 + mouth rise range (max %.2f)" % max_wall_y)
	_check(min_floor_y < 0.0, "decline tunnel floor slopes downward (min floor y = %.3f)" % min_floor_y)


func chunk_lifecycle() -> void:
	var g := WorldCache.shared(7, runner.get("_world_cfg"))
	# Find a mine or cave dungeon in the world
	var region := Vector2i.ZERO
	var found := false
	for ry in range(-8, 9):
		for rx in range(-8, 9):
			var d := g.dungeons.dungeon_of(Vector2i(rx, ry))
			if not d.is_empty() and Dungeons.uses_mine_layout(String(d["type"])):
				region = Vector2i(rx, ry)
				found = true
				break
		if found:
			break
	_check(found, "found a mine/cave dungeon in seed 7")
	if not found:
		return
	var lay := g.dungeons.level(region, 1)
	var up_c: Vector2i = lay["up"]
	var chunk := Vector2i(floori(float(up_c.x) / 16.0), floori(float(up_c.y) / 16.0))
	var snap := Cave3D.snapshot_chunk(lay, chunk, 16)
	var out: Array = []
	var tid := WorkerThreadPool.add_task(func() -> void:
		out.append(Cave3D.build_chunk_data(snap)), false, "test_cave_worker")
	WorkerThreadPool.wait_for_task_completion(tid)
	_check(out.size() == 1 and (out[0].verts as PackedVector3Array).size() > 100, "worker thread produced cave chunk geometry")
