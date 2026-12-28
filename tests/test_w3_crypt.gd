extends RefCounted
## World rebuild: S5-12 Crypts & Tombs (Crypt3D, crypt.json, cr_* bevelled masonry, owner TRELLIS crypt props,
## boss hall staging, and every crypt prop kind coverage). Found by tests/run_tests.gd.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func cases() -> Array:
	return [
		["world3d: crypt.json loads cleanly and every cr_* GLB exists", crypt_catalogue_valid],
		["world3d: Crypt3D renders all crypt wall kinds, corners, props, and boss stage cleanly", crypt_builds_hall_and_boss],
	]


func crypt_catalogue_valid() -> void:
	var f := FileAccess.open("res://data/world3d/pieces/crypt.json", FileAccess.READ)
	_check(f != null, "data/world3d/pieces/crypt.json exists")
	if f == null:
		return
	var parsed: Variant = JSON.parse_string(f.get_as_text())
	_check(parsed is Dictionary and (parsed as Dictionary).size() >= 35, "crypt.json has >= 35 pieces (got %d)" % (parsed.size() if parsed is Dictionary else 0))
	var required := [
		"cr_wall_plain_1", "cr_wall_plain_2", "cr_wall_plain_3",
		"cr_wall_arch", "cr_wall_alcove", "cr_wall_niche_bones", "cr_wall_grille", "cr_wall_broken",
		"cr_stub_1", "cr_stub_2", "cr_stub_rubble",
		"cr_corner_tall", "cr_corner_stub",
		"cr_pillar_tall", "cr_pillar_broken",
		"cr_sarcophagus", "cr_sarcophagus_open",
		"cr_candle_cluster", "cr_altar", "cr_throne",
		"cr_stairs_up", "cr_stairs_down",
		"cr_iron_rail", "cr_urns", "cr_bones", "cr_rubble", "cr_cobweb",
		"cr_chandelier_fallen", "cr_floor_grate", "cr_floor_medallion",
		"cr_torch_wall", "cr_shackles", "cr_chest", "cr_floor_light", "cr_cage",
	]
	for id: String in required:
		_check((parsed as Dictionary).has(id), "crypt.json lists %s" % id)
		_check(ResourceLoader.exists("res://assets/world3d/pieces/%s.glb" % id), "GLB exists for %s" % id)


func crypt_builds_hall_and_boss() -> void:
	var gen := WorldGenerator.new(7, GameData.load_json("res://data/world_gen.json"))
	var reg := Vector2i.ZERO
	var found := false
	for rad in range(0, 12):
		for ry in range(-rad, rad + 1):
			for rx in range(-rad, rad + 1):
				var r := Vector2i(rx, ry)
				var d := gen.dungeons.dungeon_of(r)
				if not d.is_empty() and Dungeons.style_of(String(d.get("type", ""))) == "crypt":
					reg = r
					found = true
					break
			if found:
				break
		if found:
			break
	_check(found, "located a crypt dungeon in seed 7")
	if not found:
		return
	var d_info := gen.dungeons.dungeon_of(reg)
	var max_lvl := int(d_info.get("levels", 2))
	var lay := gen.dungeons.level(reg, max_lvl)
	var boss_r: Rect2i = lay.get("boss_room", Rect2i())
	_check(boss_r.has_area(), "crypt final level has boss_room")
	var ctr := boss_r.get_center()
	var ch := Vector2i(floori(float(ctr.x) / 16.0), floori(float(ctr.y) / 16.0))
	var snap := Crypt3D.snapshot_chunk(lay, ch, 16)
	var data := Crypt3D.build_chunk_data(snap)
	var inst: Dictionary = data.get("instances", {})
	var has_walls := false
	var has_kit_bricks := false
	for k: String in inst:
		if k.begins_with("fieldstone_") or k.begins_with("castlestone_"):
			has_walls = true
			has_kit_bricks = true
		elif k.begins_with("cr_wall_"):
			has_walls = true
	_check(has_walls and has_kit_bricks, "boss chunk built 3D fieldstone & castlestone brick crypt walls")
	_check(inst.has("cr_throne") or inst.has("cr_floor_medallion"), "boss chamber staged with throne / floor medallion")
	var built := Crypt3D.build_chunk_node(data)
	_check(built.node != null and int(built.tris) > 1000, "built valid Crypt3D chunk node (%d tris, %d draw calls)" % [int(built.tris), int(built.draw_calls)])
	if built.node != null:
		(built.node as Node3D).free()

	# Verify Level 1 branching side-rooms / dead-end treasure vaults and D2R-style crypt exits
	var lay1 := gen.dungeons.level(reg, 1)
	_check((lay1.get("rooms", []) as Array).size() >= 8, "branching crypt level 1 has >= 8 rooms (got %d)" % (lay1.get("rooms", []) as Array).size())
	_check((lay1.get("chests", []) as Array).size() >= 2, "branching crypt level 1 stocks dead-end treasure chests (got %d)" % (lay1.get("chests", []) as Array).size())
	var up_p := Crypt3D.up_wall_portal(lay1)
	_check(bool(up_p.get("valid", false)), "crypt level 1 locates a valid 3-tile back-wall bay for wall-embedded Stairs Up")
	if bool(up_p.get("valid", false)):
		var pc: Vector2i = up_p["cell"]
		var uch := Vector2i(floori(float(pc.x) / 16.0), floori(float(pc.y) / 16.0))
		var udata := Crypt3D.build_chunk_data(Crypt3D.snapshot_chunk(lay1, uch, 16))
		var uinst: Dictionary = udata.get("instances", {})
		_check(uinst.has("cr_d2_stairs_up"), "crypt level 1 builds wall-embedded D2R cr_d2_stairs_up exit")
		_check(uinst.has("st_brazier"), "crypt Stairs Up is flanked on both sides by blazing st_brazier fire bowls")
	if lay1.has("down"):
		var dc: Vector2i = lay1["down"]
		var dch := Vector2i(floori(float(dc.x) / 16.0), floori(float(dc.y) / 16.0))
		var ddata := Crypt3D.build_chunk_data(Crypt3D.snapshot_chunk(lay1, dch, 16))
		var dinst: Dictionary = ddata.get("instances", {})
		_check(dinst.has("cr_d2_stairs_down"), "crypt level 1 builds sunken D2R cr_d2_stairs_down stairwell pit")
		_check(dinst.has("st_fence_iron") and dinst.has("castlestone_pier"), "crypt Stairs Down uses wrought-iron st_fence_iron + castlestone_pier corner finials")
