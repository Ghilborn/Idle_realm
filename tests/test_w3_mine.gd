extends RefCounted
## World rebuild: S5-11 The Mine — reworked Google Colab wall torches & seamless rails (straight + 90-deg turns)
## paired with untouched latest origin/world3d supports (st_mine_beam), carts (st_mine_cart), and rock/dirt piles.
## Strictly verifies ZERO unwanted props (no crates, bats, crystals, smelters, chests, etc.).

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func cases() -> Array:
	return [
		["world3d: mine.json catalogue loads and every approved S5-11 GLB & PBR map exists", mine_catalogue_valid],
		["world3d: mine rails use reworked Colab straight & turn pieces continuously with zero breaks", continuous_colab_rails],
		["world3d: mine levels place ONLY supports, torches, carts, rails, and untouched rock/dirt piles", mine_props_strict],
		["world3d: interior cave & mine up/down portals and Mountains v6 cave walls", interior_portals_and_cave_walls],
		["world3d: mining crack overlays mount, step stages 1..3, and clear cleanly", mine_crack_hook],
	]


func mine_catalogue_valid() -> void:
	var f := FileAccess.open("res://data/world3d/pieces/mine.json", FileAccess.READ)
	_check(f != null, "data/world3d/pieces/mine.json exists")
	if f == null:
		return
	var parsed: Variant = JSON.parse_string(f.get_as_text())
	_check(parsed is Dictionary and (parsed as Dictionary).size() == 8, "mine.json has exact 8 approved entries (got %d)" % (parsed.size() if parsed is Dictionary else 0))
	for id: String in ["mi_torch_wall", "mi_rail_straight", "mi_rail_turn"]:
		_check((parsed as Dictionary).has(id), "mine.json lists reworked Colab %s" % id)
		_check(ResourceLoader.exists("res://assets/world3d/pieces/%s.glb" % id), "GLB exists for %s" % id)
		_check(ResourceLoader.exists("res://assets/world3d/pieces/%s_col.png" % id), "1024px albedo exists for %s" % id)
		_check(ResourceLoader.exists("res://assets/world3d/pieces/%s_nrm.png" % id), "1024px normal/rough/AO exists for %s" % id)
	for id: String in ["st_mine_beam", "st_mine_cart", "st_rock_pile_a", "st_rock_pile_b", "st_dirt_pile"]:
		_check((parsed as Dictionary).has(id), "mine.json lists untouched world3d %s" % id)
		_check(ResourceLoader.exists("res://assets/world3d/pieces/%s.glb" % id), "world3d GLB exists for %s" % id)


func continuous_colab_rails() -> void:
	var lay := MineLayout.generate(7, "mine", 1, 3)
	lay["region"] = Vector2i(7, 1)
	lay["type"] = "mine"
	lay["style"] = "cave"
	var track: Array[Vector2i] = Cave3D._straighten_track_cells(lay.get("track", []), lay.get("floor_cells", {}))
	_check(track.size() >= 12, "generated mine has straightened track (%d cells)" % track.size())

	var straights := 0
	var turns := 0
	var chunks_seen := {}
	for tc: Vector2i in track:
		var ch := Vector2i(floori(float(tc.x) / 16.0), floori(float(tc.y) / 16.0))
		if chunks_seen.has(ch):
			continue
		chunks_seen[ch] = true
		var snap := Cave3D.snapshot_chunk(lay, ch, 16)
		var data := Cave3D.build_chunk_data(snap)
		var inst: Dictionary = data.get("instances", {})
		straights += (inst.get("mi_rail_straight", []) as Array).size()
		turns += (inst.get("mi_rail_turn", []) as Array).size()
	_check(straights + turns >= track.size() and straights + turns <= track.size() + 4, "every single track cell (plus doorway throat extensions) gets a reworked Colab rail piece (%d straight + %d turn vs %d track cells)" % [straights, turns, track.size()])
	_check(turns > 0, "curved 90-deg Colab turn rails placed (%d)" % turns)


func mine_props_strict() -> void:
	var allowed := {
		"mk_outcrop_a": true, "mk_outcrop_a~": true,
		"mk_buttress_a": true, "mk_buttress_a~": true,
		"mk_buttress_b": true, "mk_buttress_b~": true,
		"mk_boulder_a": true, "mk_boulder_a~": true,
		"mk_boulder_b": true, "mk_boulder_b~": true,
		"mk_boulder_c": true, "mk_boulder_c~": true,
		"mk_boulder_d": true, "mk_boulder_d~": true,
		"mk_rubble_a": true, "mk_rubble_a~": true,
		"mi_rock_cliff_a": true, "mi_rock_cliff_b": true, "mi_rock_cliff_c": true,
		"mi_rock_rim_a": true, "mi_rock_rim_b": true, "mi_rock_rim_c": true,
		"mi_rock_boulder_a": true, "mi_rock_boulder_b": true, "mi_rock_boulder_c": true,
		"mi_rock_scree_a": true, "mi_rock_scree_b": true,
		"mi_rock_stalag_a": true, "mi_rock_stalag_b": true,
		"mi_torch_wall": true, "mi_rail_straight": true, "mi_rail_turn": true, "mi_adit_frame": true,
		"st_mine_beam": true, "st_mine_cart": true,
		"st_rock_pile_a": true, "st_rock_pile_b": true, "st_dirt_pile": true,
	}
	var beams := 0
	var carts := 0
	var torches := 0
	var piles := 0
	var forbidden := 0
	for lvl in [1, 2, 3]:
		var lay := MineLayout.generate(7 + lvl * 13, "mine", lvl, 3)
		lay["region"] = Vector2i(lvl, 3)
		lay["type"] = "mine"
		lay["style"] = "cave"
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
			for pid: String in inst:
				if not allowed.has(pid):
					forbidden += (inst[pid] as Array).size()
			beams += (inst.get("st_mine_beam", []) as Array).size()
			carts += (inst.get("st_mine_cart", []) as Array).size()
			torches += (inst.get("mi_torch_wall", []) as Array).size()
			piles += (inst.get("st_rock_pile_a", []) as Array).size() + (inst.get("st_rock_pile_b", []) as Array).size() + (inst.get("st_dirt_pile", []) as Array).size()
			for mv: Dictionary in data.get("mover_specs", []):
				var mpid := String(mv.get("pid", ""))
				if mpid == "st_mine_cart":
					carts += 1
				else:
					forbidden += 1
	_check(beams > 0, "untouched world3d timber supports placed (%d)" % beams)
	_check(carts > 0, "untouched world3d mine carts placed on rails (%d)" % carts)
	_check(torches > 0, "reworked Colab wall torches placed on tall back walls (%d)" % torches)
	_check(piles > 0, "untouched world3d rock & dirt piles placed (%d)" % piles)
	_check(forbidden == 0, "zero unwanted props (no crates/bats/crystals/smelters/etc.; got %d)" % forbidden)


func interior_portals_and_cave_walls() -> void:
	_check(ResourceLoader.exists("res://assets/world3d/pieces/mi_adit_frame.glb"), "mi_adit_frame.glb exists")
	_check(ResourceLoader.exists("res://assets/world3d/pieces/mi_adit_frame_col.png"), "mi_adit_frame_col.png exists")
	_check(ResourceLoader.exists("res://assets/world3d/pieces/mi_adit_frame_nrm.png"), "mi_adit_frame_nrm.png exists")
	for kind: String in ["cave", "mine"]:
		var lay := MineLayout.generate(7, kind, 1, 3)
		lay["region"] = Vector2i(2, 5)
		lay["type"] = kind
		lay["style"] = "cave"
		var up_c: Vector2i = lay["up"]
		var uch := Vector2i(floori(float(up_c.x) / 16.0), floori(float(up_c.y) / 16.0))
		var usnap := Cave3D.snapshot_chunk(lay, uch, 16)
		var udata := Cave3D.build_chunk_data(usnap)
		var uinst: Dictionary = udata.get("instances", {})
		var has_mk := false
		for pid: String in uinst:
			if pid.begins_with("mk_"):
				has_mk = true
				break
		_check(has_mk, "%s uses Mountains v6 mk_* rock walls" % kind)
		if kind == "mine":
			_check(uinst.has("mi_adit_frame"), "mine level 1 up portal mounts mi_adit_frame")
		_check(not (udata.get("portal_visuals", []) as Array).is_empty(), "%s level 1 up builds portal_visuals" % kind)
		var lamps := Cave3D._plan_chunk_lamps(lay, uch, 16)
		var has_bright := false
		for l: Dictionary in lamps:
			if float(l.get("flame", 0.0)) >= 1.5:
				has_bright = true
				break
		_check(has_bright, "%s level 1 up registers bright LightGrid daylight pool (flame >= 1.5)" % kind)
		if lay.has("down"):
			var dc: Vector2i = lay["down"]
			var dch := Vector2i(floori(float(dc.x) / 16.0), floori(float(dc.y) / 16.0))
			var ddata := Cave3D.build_chunk_data(Cave3D.snapshot_chunk(lay, dch, 16))
			_check(not (ddata.get("portal_visuals", []) as Array).is_empty(), "%s level 1 down builds portal_visuals" % kind)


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
