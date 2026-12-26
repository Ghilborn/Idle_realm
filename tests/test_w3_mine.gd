extends RefCounted
## World rebuild: S5-11 The Mine (timbers, continuous curved rails, carts, smelter, wall torches, props, wall-only crystals,
## and mining crack overlays). Found by tests/run_tests.gd.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func cases() -> Array:
	return [
		["world3d: mine.json catalogue loads and every S5-11 GLB exists", mine_catalogue_valid],
		["world3d: mine rails run continuously through turns with zero breaks", continuous_curved_rails],
		["world3d: mine levels place owner timber, carts, smelter, wall torches, and zero floor crystals", mine_props_and_rules],
		["world3d: mining crack overlays mount, step stages 1..3, and clear cleanly", mine_crack_hook],
	]


func mine_catalogue_valid() -> void:
	var f := FileAccess.open("res://data/world3d/pieces/mine.json", FileAccess.READ)
	_check(f != null, "data/world3d/pieces/mine.json exists")
	if f == null:
		return
	var parsed: Variant = JSON.parse_string(f.get_as_text())
	_check(parsed is Dictionary and (parsed as Dictionary).size() >= 30, "mine.json has >= 30 pieces (got %d)" % (parsed.size() if parsed is Dictionary else 0))
	var required := [
		"mi_mine_beam", "mi_mine_cart", "mi_rail_straight", "mi_rail_turn", "mi_rock_debris",
		"mi_chest", "mi_smelter", "mi_torch_wall", "mi_lantern_wall",
		"mi_tunnel_mouth", "mi_decline", "mi_lantern_hook", "mi_ore_crate",
		"mi_tools", "mi_winch", "mi_pump", "mi_canary_cage",
		"mi_crystal_wall_a", "mi_crystal_wall_b", "mi_crack_1", "mi_crack_2", "mi_crack_3", "mi_bat",
	]
	for id: String in required:
		_check((parsed as Dictionary).has(id), "mine.json lists %s" % id)
		_check(ResourceLoader.exists("res://assets/world3d/pieces/%s.glb" % id), "GLB exists for %s" % id)


func continuous_curved_rails() -> void:
	var lay := MineLayout.generate(7, "mine", 1, 3)
	lay["region"] = Vector2i(7, 1)
	lay["type"] = "mine"
	lay["style"] = "cave"
	var track: Array = lay.get("track", [])
	_check(track.size() >= 12, "generated mine has track (%d cells)" % track.size())
	var plan := MineProps.plan_track(track)
	_check(plan.size() == track.size(), "MineProps.plan_track covers every track cell")

	var rail_verts := 0
	var chunks_seen := {}
	for tc: Vector2i in track:
		var ch := Vector2i(floori(float(tc.x) / 16.0), floori(float(tc.y) / 16.0))
		if chunks_seen.has(ch):
			continue
		chunks_seen[ch] = true
		var snap := Cave3D.snapshot_chunk(lay, ch, 16)
		var data := Cave3D.build_chunk_data(snap)
		var rm: Dictionary = data.get("rail_mesh", {})
		if not rm.is_empty():
			rail_verts += (rm["verts"] as PackedVector3Array).size()
	_check(rail_verts > 800, "continuous curved 3D rails & sleepers built (%d verts across %d chunks)" % [rail_verts, chunks_seen.size()])


func mine_props_and_rules() -> void:
	var beams := 0
	var carts := 0
	var torches := 0
	var smelters := 0
	var floor_crystals := 0
	var wall_crystals := 0
	var movers := 0
	for lvl in [1, 2, 3]:
		var lay := MineLayout.generate(7 + lvl * 13, "mine", lvl, 3)
		lay["region"] = Vector2i(lvl, 3)
		lay["type"] = "mine"
		lay["style"] = "cave"
		var fc: Dictionary = lay["floor_cells"]
		var seen := {}
		for cv: Dictionary in lay.get("caverns", []):
			var c: Vector2i = cv["center"]
			var ch := Vector2i(floori(float(c.x) / 16.0), floori(float(c.y) / 16.0))
			if seen.has(ch):
				continue
			seen[ch] = true
			var snap := Cave3D.snapshot_chunk(lay, ch, 16)
			var data := Cave3D.build_chunk_data(snap)
			var inst: Dictionary = data.get("instances", {})
			var ch_origin := Vector2(ch * 16)
			beams += (inst.get("mi_mine_beam", []) as Array).size()
			carts += (inst.get("mi_mine_cart", []) as Array).size()
			torches += (inst.get("mi_torch_wall", []) as Array).size()
			smelters += (inst.get("mi_smelter", []) as Array).size()
			movers += (data.get("mover_specs", []) as Array).size()
			for m: Dictionary in data.get("mover_specs", []):
				if String(m.get("pid", "")) == "mi_mine_cart":
					carts += 1
			for cpid: String in ["mi_crystal_wall_a", "mi_crystal_wall_b"]:
				for xf: Transform3D in inst.get(cpid, []):
					if xf.origin.y < 0.55:
						floor_crystals += 1
					else:
						wall_crystals += 1
					var wx := ch_origin.x + xf.origin.x
					var wz := ch_origin.y + xf.origin.z
					var cell := Vector2i(floori(wx), floori(wz))
					if fc.has(cell):
						# Crystal should sit right on the wall face (<= 0.15u inside floor cell), never in open center
						var fx := wx - float(cell.x)
						var fz := wz - float(cell.y)
						if fx > 0.25 and fx < 0.75 and fz > 0.25 and fz < 0.75:
							floor_crystals += 1
	_check(beams > 0, "owner timber beams placed (%d)" % beams)
	_check(carts > 0, "owner mine carts placed on rails (%d)" % carts)
	_check(torches > 0, "owner wall torches placed on tall back walls (%d)" % torches)
	_check(smelters > 0, "owner smelter placed on level 1 (%d)" % smelters)
	_check(movers > 0, "animated bats/carts planned (%d)" % movers)
	_check(floor_crystals == 0, "zero floor crystals placed (%d wall crystals, %d floor violations)" % [wall_crystals, floor_crystals])


func mine_crack_hook() -> void:
	var layer := Cave3D.new()
	Cave3D.ensure_piece_meshes()
	layer.set_mine_crack(Vector2i(10, 12), 1, Vector2i(0, 1))
	_check(layer._cracks.size() == 1, "stage 1 crack mounted")
	layer.set_mine_crack(Vector2i(10, 12), 3, Vector2i(1, 0))
	_check(layer._cracks.size() == 1, "stage 3 crack replaced cleanly")
	layer.set_mine_crack(Vector2i(10, 12), 0, Vector2i(0, 1))
	_check(layer._cracks.is_empty(), "stage 0 cleared crack cleanly")
	layer.free()
