extends RefCounted
## World rebuild: S5-15 Graveyards (PoiLayer, graveyard.json, gy_* sculpted crypt entrance/dead trees/open graves/piers/
## lantern post/crows, owner TRELLIS mausoleums/tombstones/fences/gate/cage, ground mist & moon shafts).

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func cases() -> Array:
	return [
		["world3d: graveyard.json loads cleanly and every gy_* GLB exists", graveyard_catalogue_valid],
		["world3d: PoiLayer builds a full cemetery POI with crypt entrance, owner models, mist, and lights", graveyard_poi_builds],
	]


func graveyard_catalogue_valid() -> void:
	var f := FileAccess.open("res://data/world3d/pieces/graveyard.json", FileAccess.READ)
	_check(f != null, "data/world3d/pieces/graveyard.json exists")
	if f == null:
		return
	var parsed: Variant = JSON.parse_string(f.get_as_text())
	_check(parsed is Dictionary and (parsed as Dictionary).size() >= 18, "graveyard.json has >= 18 pieces")
	for id: String in [
		"gy_crypt_entrance", "gy_open_grave", "gy_dead_tree_a", "gy_dead_tree_b",
		"gy_wood_cross_a", "gy_wood_cross_b", "gy_stone_pier", "gy_lantern_post",
		"gy_candles", "gy_crow",
	]:
		_check((parsed as Dictionary).has(id), "graveyard.json lists %s" % id)
		_check(ResourceLoader.exists("res://assets/world3d/pieces/%s.glb" % id), "GLB exists for %s" % id)


func graveyard_poi_builds() -> void:
	var gen := WorldGenerator.new(7, GameData.load_json("res://data/world_gen.json"))
	var cem := {}
	for rad in range(0, 12):
		for ry in range(-rad, rad + 1):
			for rx in range(-rad, rad + 1):
				var p := gen.pois.poi_in_region(Vector2i(rx, ry))
				if not p.is_empty() and String(p.get("type", "")) == "cemetery" and p.has("cemetery_kit"):
					cem = p
					break
			if not cem.is_empty():
				break
		if not cem.is_empty():
			break
	_check(not cem.is_empty(), "found a cemetery POI in seed 7")
	if cem.is_empty():
		return
	var built := PoiLayer.build_cemetery_node(cem, cem["center"] as Vector2i)
	_check(built.node != null, "PoiLayer built cemetery 3D root node")
	_check(int(built.tris) > 3000, "cemetery has rich sculpted & owner geometry (%d tris)" % int(built.tris))
	_check((built.lamps as Array).size() >= 1, "cemetery registers warm crypt glow / lantern lamps (%d)" % (built.lamps as Array).size())
	var root: Node3D = built.node
	_check(root.find_child("MM_gy_crypt_entrance", false, false) != null, "hero orange-glowing crypt entrance placed")
	_check(root.find_child("GroundMist_0", false, false) != null, "drifting ground mist layer present")
	_check(root.find_child("MoonShaft_0", false, false) != null, "angled night moon shaft present")
	root.free()
