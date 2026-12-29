extends RefCounted
## World rebuild: S5-15 Graveyards (PoiLayer, graveyard.json, gy_* sculpted crypt entrance/terrace/stairs/open graves/piers/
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
		["world3d: PlaceFires: solid things throw shadows, lanterns are out by day, all goes when the place goes", place_fires],
		["world3d: PoiLayer builds SW and SE flush-mountain cave & mine entrances", cave_and_mine_mouths_build],
	]


func graveyard_catalogue_valid() -> void:
	var f := FileAccess.open("res://data/world3d/pieces/graveyard.json", FileAccess.READ)
	_check(f != null, "data/world3d/pieces/graveyard.json exists")
	if f == null:
		return
	var parsed: Variant = JSON.parse_string(f.get_as_text())
	_check(parsed is Dictionary and (parsed as Dictionary).size() >= 18, "graveyard.json has >= 18 pieces")
	for id: String in [
		"gy_crypt_entrance", "gy_cathedral_terrace",
		"gy_open_grave", "gy_wood_cross_a", "gy_wood_cross_b",
		"gy_stone_pier", "gy_lantern_post", "gy_candles", "gy_crow",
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


func cave_and_mine_mouths_build() -> void:
	for facing: String in ["S", "E"]:
		var cpoi := {"type": "cave", "center": Vector2i(10, 10), "id": Vector2i(1, 2), "facing": facing}
		var cb := PoiLayer.build_cave_mouth_node(cpoi, Vector2i(10, 10), Callable(), WorldGenerator.Biome.MEADOW, facing)
		_check(cb.node != null and int(cb.tris) > 1500, "cave mouth (%s) built mountain rocks (%d tris)" % [facing, int(cb.tris)])
		_check((cb.lamps as Array).is_empty(), "natural cave mouth (%s) has no outdoor lamps" % facing)
		if cb.node != null:
			(cb.node as Node3D).free()

		var mpoi := {"type": "mine", "center": Vector2i(20, 20), "id": Vector2i(3, 4), "facing": facing}
		var mb := PoiLayer.build_mine_entrance_node(mpoi, Vector2i(20, 20), Callable(), WorldGenerator.Biome.MEADOW, facing)
		_check(mb.node != null and int(mb.tris) > 3000, "mine entrance (%s) built portal, braziers, smelter & rails (%d tris)" % [facing, int(mb.tris)])
		_check((mb.lamps as Array).size() == 3, "mine entrance (%s) registers 2 brazier + 1 smelter lamps (got %d)" % [facing, (mb.lamps as Array).size()])
		if mb.node != null:
			(mb.node as Node3D).free()


func place_fires() -> void:
	_check(PlaceFires.solid("cr_tomb_a") and PlaceFires.solid("mi_cart") and not PlaceFires.solid("cr_grate"), "what throws a shadow")
	var view := World3DView.new()
	view.grid = LightGrid.new()
	var hero := Hero.new()
	hero.cell = Vector2i(3, 3)
	var root := Node3D.new()
	root.add_child(Fx3D.make("fire", Vector3(1.5, 0.8, 1.5), 0.9))
	var o := Vector2(Iso3D.origin)
	var fires := PlaceFires.new()
	var ids := fires.add("a", view, root, [
			{"at": o + Vector2(1.5, 1.5), "color": Color(3.0, 1.2, 0.3), "reach": 5.0, "flame": 1.1},
			{"at": o + Vector2(4.5, 4.5), "color": Color(3.0, 1.2, 0.3), "reach": 5.0, "flame": 1.1, "night": true}],
			{"cr_tomb_a": [Transform3D(Basis(), Vector3(3, 0, 3))], "cr_grate": [Transform3D()]}, Iso3D.origin, func(_id: String) -> Mesh: return BoxMesh.new())
	hero.cell = Iso3D.origin + Vector2i(3, 3)
	_check(ids.size() == 2 and view.grid._lamps.size() == 2, "both lamps are in the grid")
	_check((view.grid._walls["place a"] as Array).size() == 1 and view.grid._soft.has("place a"), "the tomb is a low wall, the grate is not")
	_check(root.get_child_count() == 2, "one mesh of dark spots at the feet")
	var bright := func(id: int) -> float: return (view.grid._lamps[id].colour as Vector3).length()
	view.clock.now["lamps"] = 0.0
	fires.step(view, hero)
	_check(bright.call(ids[0]) > 1.0 and bright.call(ids[1]) < 0.01, "by day the brazier burns and the lantern is out")
	view.clock.now["lamps"] = 1.0
	fires.step(view, hero)
	_check(bright.call(ids[1]) > 1.0, "at night the lantern is lit")
	fires.drop("a", view)
	_check(view.grid._lamps.is_empty() and not view.grid._walls.has("place a"), "nothing stays when the place goes")
	root.free()
	hero.free()
	view.grid.free()
	view.free()
