extends RefCounted
## Unit tests for the Corrupted Oasis Dungeon ("The Sunken Maw"), surface sinkhole entrance POI,
## Corrupted Ophidian enemies, and Crimson Wendigo dancer boss AI & VFX.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func all() -> void:
	_test_schemas_and_lighting()
	_test_surface_poi_and_dungeon()
	_test_corrupted_ophidians()
	_test_crimson_wendigo_boss()


func _test_schemas_and_lighting() -> void:
	var dtypes: Dictionary = Dungeons.data().get("types", {})
	_check(dtypes.has("corrupted_oasis"), "data/dungeons.json missing 'corrupted_oasis'")
	if dtypes.has("corrupted_oasis"):
		var ds: Dictionary = dtypes["corrupted_oasis"]
		_check(String(ds.get("label", "")) == "The Sunken Maw", "corrupted_oasis label should be 'The Sunken Maw'")
		_check(String(ds.get("style", "")) == "corrupted_oasis", "corrupted_oasis style should be 'corrupted_oasis'")
		_check(int(ds.get("level_size", 0)) == 72, "corrupted_oasis level_size should be 72 (got %s)" % [ds.get("level_size")])
		var lvls: Array = ds.get("levels", [0, 0])
		_check(int(lvls[0]) == 3 and int(lvls[1]) == 3, "corrupted_oasis levels should be [3, 3]")
		_check(int(ds.get("danger", 0)) == 8, "corrupted_oasis danger should be 8 (got %s)" % [ds.get("danger")])
		_check(String(ds.get("boss", "")) == "crimson_wendigo", "corrupted_oasis boss should be 'crimson_wendigo'")
		_check(Dungeons.is_cave_style("corrupted_oasis"), "Dungeons.is_cave_style('corrupted_oasis') must be true")
		_check(Dungeons.uses_mine_layout("corrupted_oasis"), "Dungeons.uses_mine_layout('corrupted_oasis') must be true")

	var pdata: Dictionary = Pois.data()
	var ptypes: Dictionary = pdata.get("types", {})
	_check(ptypes.has("corrupted_oasis"), "data/pois.json missing 'corrupted_oasis'")
	_check(is_equal_approx(float(pdata.get("corrupted_oasis_chance", 0.0)), 0.28),
		"data/pois.json corrupted_oasis_chance should be 0.28")
	if ptypes.has("corrupted_oasis"):
		var ps: Dictionary = ptypes["corrupted_oasis"]
		_check(String(ps.get("label", "")) == "Sunken Maw", "corrupted_oasis POI label should be 'Sunken Maw' (avoids 'a the sunken maw')")
		_check(bool(ps.get("extra_only", false)), "corrupted_oasis POI must be extra_only: true")
		_check(String(ps.get("dungeon", "")) == "corrupted_oasis", "corrupted_oasis POI must link to 'corrupted_oasis' dungeon")
		_check(float((ps.get("biomes", {}) as Dictionary).get("desert", 0)) > 0.0, "corrupted_oasis POI must target desert biome")

	# Ambient lighting: crimson & shadow ONLY — no green mist bias.
	var amb := Lighting.ambient_color(0.85, Color(0.15, 0.17, 0.30), true, "corrupted_oasis")
	_check(amb.r > amb.g, "corrupted_oasis underground ambient must be warm crimson-shadow with NO green bias (got %s)" % [amb])

	# 32-frame dancer layout contract on HeroSprites.
	var da := HeroSprites.DANCER_ANIMS
	_check(da["stance"][0] == 0 and da["stance"][1] == 4, "dancer stance must span 0..3")
	_check(da["run"][0] == 4 and da["run"][1] == 10, "dancer run must span 4..13")
	_check(da["wide_slash"][0] == 14 and da["wide_slash"][1] == 6, "dancer wide_slash must span 14..19")
	_check(da["lunge_bite"][0] == 20 and da["lunge_bite"][1] == 6, "dancer lunge_bite must span 20..25")
	_check(da["die"][0] == 26 and da["die"][1] == 6, "dancer die must span 26..31")

	# Crimson & corrupted SpellFx kinds registered.
	for fxk: String in [
		"corrupted_bolt", "crimson_hex_bolt",
		"crimson_slash_telegraph", "crimson_wide_slash",
		"crimson_lunge_telegraph", "crimson_pounce",
		"crimson_bite", "crimson_afterimage", "crimson_frenzy_aura",
	]:
		_check(SpellFx.LIFE.has(fxk), "SpellFx.LIFE missing '%s'" % fxk)


func _test_surface_poi_and_dungeon() -> void:
	var gen: WorldGenerator = null
	var poi: Dictionary = {}
	for seed_val: int in [4242, 7, 1618, 99, 2024]:
		var g: WorldGenerator = runner.call("_gen", seed_val)
		for ring in range(2, 36):
			for ry in range(-ring, ring + 1):
				for rx in range(-ring, ring + 1):
					if absi(rx) != ring and absi(ry) != ring:
						continue
					var reg := Vector2i(rx, ry)
					if String(g.pois.rolled(reg).get("type", "")) != "corrupted_oasis":
						continue
					var p := g.pois.poi_in_region(reg)
					if not p.is_empty() and String(p.get("type", "")) == "corrupted_oasis":
						gen = g
						poi = p
						break
				if not poi.is_empty():
					break
			if not poi.is_empty():
				break
		if not poi.is_empty():
			break
	_check(not poi.is_empty(), "expected at least one surface corrupted_oasis POI in generated desert worlds")
	if poi.is_empty():
		return

	var ctr: Vector2i = poi["center"]
	_check(gen.biome_at(ctr) == WorldGenerator.Biome.DESERT, "corrupted_oasis POI center must be in Desert")
	_check(int(poi["radius"]) >= 24 and int(poi["radius"]) <= 26,
		"2x expanded surface corrupted_oasis POI radius must be in [24, 26] (got %d)" % int(poi["radius"]))

	# Kit contract: 12 pieces + 3 glows, zero boss_portal_arch, 2x bigger 12x12 crater_pit (~1260x630 px).
	_check(not BuildingKit.has_piece("corrupted_oasis", "boss_portal_arch"),
		"boss_portal_arch must be removed from corrupted_oasis kit")
	if BuildingKit.has_piece("corrupted_oasis", "crater_pit"):
		_check(BuildingKit.sheet("corrupted_oasis").size() == 12,
			"corrupted_oasis kit must have exactly 12 pieces (got %d)" % BuildingKit.sheet("corrupted_oasis").size())
		var cp_meta: Dictionary = BuildingKit.sheet("corrupted_oasis")["crater_pit"]
		var cp_cells: Array = cp_meta.get("cells", [0, 0])
		_check(int(cp_cells[0]) == 12 and int(cp_cells[1]) == 12,
			"corrupted_oasis.json crater_pit cells must be [12, 12] (got %s)" % [cp_cells])
		var cp_rect: Array = cp_meta.get("rect", [0, 0, 0, 0])
		_check(int(cp_rect[2]) >= 1150,
			"2x expanded 12x12 crater_pit sprite width must be >= 1150 px (got %d)" % int(cp_rect[2]))

	# Surface kit: 12x12 blocking crater_pit (the hole itself IS the dungeon entrance), 2x sunken downhill bowl,
	# continuous shader scorch blend, zero buried ruins, and all props pulled inside r <= 26.
	var d: Dictionary = poi.get("dungeon", {})
	_check(String(d.get("type", "")) == "corrupted_oasis", "POI dungeon type must be 'corrupted_oasis'")
	_check(int(d.get("levels", 0)) == 3, "POI dungeon must have 3 levels")
	_check(gen.is_walkable(d["entrance"]), "surface crater portal lip %s must be walkable" % [d["entrance"]])

	var sk: Dictionary = poi.get("corrupted_oasis_kit", {})
	_check(not sk.is_empty(), "surface POI must carry corrupted_oasis_kit")
	var crater_ctr := Vector2(ctr) + DesertDunes.CRATER_BOWL_OFFSET
	if not sk.is_empty():
		var cr: Rect2i = sk["crater"]["rect"]
		crater_ctr = Vector2(float(sk["crater"]["u"]), float(sk["crater"]["v"]))
		_check(cr.size == Vector2i(12, 12), "crater_pit footprint must be 12x12 (got %s)" % [cr.size])
		_check(not gen.is_walkable(Vector2i(ctr.x, ctr.y - 1)), "crater_pit interior cell must block")
		var fins := 0
		var fins_misoriented := 0
		var vines := 0
		var scorch := 0
		var palms_close := 0
		var charred_flora := 0
		var charred_ruins := 0
		var portal_arches := 0
		var max_dist := 0.0
		for pr: Dictionary in sk.get("props", []):
			var k := String(pr["kind"])
			var sh := String(pr.get("sheet", ""))
			var pc: Vector2i = pr["cell"]
			var dp := Vector2(pc) - crater_ctr
			var dist := dp.length()
			max_dist = maxf(max_dist, dist)
			if k == "boss_portal_arch":
				portal_arches += 1
			elif k.begins_with("obsidian_fin_cyan"):
				fins += 1
				var sx := dp.x - dp.y
				if (k == "obsidian_fin_cyan_a" and sx < 0.0) or (k == "obsidian_fin_cyan_b" and sx >= 0.0):
					fins_misoriented += 1
			elif k.begins_with("purple_vines"):
				vines += 1
			elif k.begins_with("scorched_earth"):
				scorch += 1
			if sh == "desert_flora":
				charred_flora += 1
				if k.begins_with("palm_") and dist <= 16.5:
					palms_close += 1
			elif sh == "desert_ruins" or k.begins_with("ruin_"):
				charred_ruins += 1
		_check(portal_arches == 0, "surface corrupted_oasis must have ZERO boss_portal_arch pieces (got %d)" % portal_arches)
		_check(charred_ruins == 0, "surface corrupted_oasis must have ZERO buried ruin_* props (got %d)" % charred_ruins)
		_check(scorch == 0, "surface corrupted_oasis must have ZERO light-grey scorched_earth_a/b slabs (got %d)" % scorch)
		_check(max_dist <= 26.5, "all corrupted crater props must stay inside 2x scorched bowl & rim r <= 26.5 (got %.1f)" % max_dist)
		_check(fins >= 10, "2x surface crater should place >= 10 obsidian cyan fins (got %d)" % fins)
		_check(fins_misoriented == 0, "every obsidian fin must face radially away from the crater hole (misoriented=%d)" % fins_misoriented)
		_check(vines >= 32, "2x surface crater should place >= 32 purple vine clusters (got %d)" % vines)
		_check(palms_close >= 28, "dense corrupted oasis grove must ring the crater tightly with >= 28 palms within r <= 16.5 (got %d)" % palms_close)
		_check(charred_flora >= 70, "2x surface crater should reuse >= 70 charred oasis flora & rim rocks (got %d)" % charred_flora)
		# Verify the clear entrance path into the crater lip `ctr` is unobstructed and walkable.
		var path_blocked := 0
		for ty in range(0, 20):
			for tx in range(-1, 2):
				if not gen.is_walkable(ctr + Vector2i(tx, ty)):
					path_blocked += 1
		_check(path_blocked == 0, "clear entrance path into crater lip must be 100%% walkable (blocked=%d)" % path_blocked)

	# Zero random decorative desert ruins within 46 cells of the 2x Corrupted Oasis crater!
	var nearby_ruin := gen.desert_oases.ruin_near(ctr, 46)
	_check(nearby_ruin.is_empty(),
		"desert_oases must enforce >= 46-cell ruin exclusion around 2x corrupted_oasis (found %s)" % [nearby_ruin])

	# Smooth C1-continuous 2x downhill crater bowl depression (-1.65 levels) + walkable hero surface_level!
	var lip_h := gen.desert_dunes.dune_height(Vector2(ctr))
	var pit_h := gen.desert_dunes.dune_height(crater_ctr)
	var mid_cell := Vector2i(roundi(crater_ctr.x + 17.0), roundi(crater_ctr.y))
	var rim_cell := Vector2i(roundi(crater_ctr.x + 29.0), roundi(crater_ctr.y))
	var mid_h := gen.desert_dunes.dune_height(Vector2(mid_cell))
	var rim_h := gen.desert_dunes.dune_height(Vector2(rim_cell))
	var lip_surf := gen.surface_level(ctr)
	_check(gen.desert_dunes.flat_weight(ctr) <= 0.001, "dunes must flatten to 0.0 at corrupted_oasis crater lip")
	_check(lip_h <= -1.45 and lip_h >= -1.80, "crater rim lip dune_height must dip smoothly to ~-1.65 (got %.3f)" % lip_h)
	_check(pit_h <= -1.55 and pit_h >= -1.75, "crater pit floor dune_height must sit at ~-1.65 levels (got %.3f)" % pit_h)
	_check(mid_h < rim_h and lip_h < mid_h,
		"crater bowl must slope monotonically downhill from rim (%.2f) -> mid (%.2f) -> pit lip (%.2f)" % [rim_h, mid_h, lip_h])
	_check(lip_surf <= -1.45 and absf(lip_surf - lip_h) < 0.01,
		"WorldGenerator.surface_level must lower hero smoothly downhill at walkable crater lip (got %.3f)" % lip_surf)

	# Continuous scorch_weight_at: ~1.0 inside 2x crater bowl (r <= 20), strictly 0.0 outside r >= 32!
	var sc_pit := gen.desert_dunes.scorch_weight_at(crater_ctr)
	var sc_lip := gen.desert_dunes.scorch_weight_at(Vector2(ctr))
	var sc_inner := gen.desert_dunes.scorch_weight_at(crater_ctr + Vector2(18.0, 0.0))
	var sc_outer := gen.desert_dunes.scorch_weight_at(crater_ctr + Vector2(32.0, 0.0))
	_check(sc_pit >= 0.99 and sc_lip >= 0.99 and sc_inner >= 0.90,
		"scorch_weight must be ~1.0 solidly inside 2x crater bowl (pit=%.2f lip=%.2f r18=%.2f)" % [sc_pit, sc_lip, sc_inner])
	_check(sc_outer <= 0.001, "scorch_weight must fade to 0.0 outside r >= 32 (got %.3f at r=32)" % sc_outer)

	# Render surface CorruptedOasisKit & DuneMeshView cleanly (continuous sunken scorched bowl, no old _ScorchedBasinDecal).
	var world: WorldMap = runner.call("_make_world", gen)
	world.reveal_all = true
	var crater_chunk := world.cell_to_chunk(Vector2i(roundi(crater_ctr.x), roundi(crater_ctr.y)))
	var dune_nodes := DuneMeshView.build(world, crater_chunk)
	var has_crater_basin := false
	var has_scorch_mat := false
	for dn in dune_nodes:
		if dn.get_meta("is_basin", false):
			has_crater_basin = true
		var sm := dn.material as ShaderMaterial
		if sm != null and float(sm.get_shader_parameter("has_scorch")) > 0.5 and sm.get_shader_parameter("scorch_tex") != null:
			has_scorch_mat = true
		dn.free()
	_check(has_crater_basin, "DuneMeshView must emit an is_basin=true sunken crater bowl mesh for the crater chunk")
	_check(has_scorch_mat, "DuneMeshView must bind has_scorch=1.0 & scorch_tex onto dune_terrain.gdshader for the crater chunk")

	var surface_kit := PoiManager.CorruptedOasisKit.new()
	world.add_child(surface_kit)
	surface_kit.setup_surface(world, poi)
	_check(surface_kit.get_node_or_null("ScorchedBasinDecal") == null,
		"old flat _ScorchedBasinDecal must be removed in favor of dune_terrain.gdshader scorch surface")
	_check(surface_kit.drawn_prop_count >= 100, "CorruptedOasisKit surface should draw 12x12 crater + 2x bowl props (got %d)" % surface_kit.drawn_prop_count)
	_check(surface_kit.light_count >= 14, "CorruptedOasisKit surface should emit crimson crater + cyan fin lights (got %d)" % surface_kit.light_count)
	surface_kit.free()

	# Validate all 3 MineLayout organic dungeon levels: zero blood pools, zero palm trees, minimal logs,
	# 50%-smaller MineProps wall torches, tunnel_mouth/decline (no stairs), all props clear & in front of rock walls,
	# desert-hued MineWalls, 4-connected BFS, and a colossal all-scorched-earth Level 3 Crimson Wendigo boss cavern!
	if MineProps.ready():
		var tp := MineProps.piece("torch_a")
		_check(not tp.is_empty(), "MineProps must provide 'torch_a'")
		if not tp.is_empty():
			var tr: Rect2 = tp["rect"]
			_check(tr.size.x <= 32.0 and tr.size.y <= 70.0,
				"50%% smaller mine/cave wall torch sprite must be <= 32x70 art px (got %s)" % [tr.size])

	var total_blood_pools := 0
	var total_dungeon_palms := 0
	var total_wall_torches := 0
	for lvl in range(1, 4):
		var lay := gen.dungeons.level(poi["id"], lvl)
		_check(not lay.is_empty(), "corrupted_oasis level %d missing" % lvl)
		if lay.is_empty():
			continue
		_check(bool(lay.get("organic", false)), "corrupted_oasis level %d must use MineLayout (organic=true)" % lvl)
		_check(int(lay.get("raw_violations", 999)) == 0,
			"corrupted_oasis level %d MineLayout must have 0 shape violations (got %d)" % [lvl, int(lay.get("raw_violations", -1))])
		var m_wanted: Array[Dictionary] = []
		PoiManager._mine_props(lay, m_wanted)
		var has_portal_prop := false
		var has_down_decline := false
		var has_stairs := false
		var lvl_torches := 0
		for mw: Dictionary in m_wanted:
			var mk := String(mw["kind"])
			if mk.begins_with("stairs"):
				has_stairs = true
			elif mk == ("tunnel_mouth" if lvl == 1 else "decline") and mw["cell"] == lay["up"]:
				has_portal_prop = true
			elif lvl < 3 and mk == "decline" and mw["cell"] == lay["down"]:
				has_down_decline = true
			elif mk == "wall_torch":
				lvl_torches += 1
		total_wall_torches += lvl_torches
		_check(not has_stairs, "corrupted_oasis level %d must emit ZERO stairs_up/stairs_down props" % lvl)
		_check(has_portal_prop, "corrupted_oasis level %d up portal must use mine %s" % [lvl, "tunnel_mouth" if lvl == 1 else "decline"])
		if lvl < 3:
			_check(has_down_decline, "corrupted_oasis level %d down portal must use mine decline slope" % lvl)
		_check(lvl_torches >= 2, "corrupted_oasis level %d should place >= 2 wall torches on tall back walls (got %d)" % [lvl, lvl_torches])

		var fc_check: Dictionary = lay["floor_cells"]
		var wall_overlaps := 0
		var level_logs := 0
		var level_palms := 0
		for pr: Dictionary in lay.get("corrupted_props", []):
			var pk := String(pr.get("kind", ""))
			var pc: Vector2i = pr["cell"]
			_check(pk != "boss_portal_arch",
				"corrupted_oasis level %d must contain ZERO boss_portal_arch pieces" % lvl)
			if pk == "desert_log" or pk == "desert_branch":
				level_logs += 1
			if pk.begins_with("palm_"):
				level_palms += 1
			for dy in range(-1, 2):
				for dx in range(-1, 2):
					if not fc_check.has(pc + Vector2i(dx, dy)):
						wall_overlaps += 1
		total_dungeon_palms += level_palms
		_check(wall_overlaps == 0,
			"corrupted_oasis level %d props must stand clear in front of rock walls with zero overlaps (got %d)" % [lvl, wall_overlaps])
		_check(level_palms == 0,
			"corrupted_oasis level %d must contain ZERO palm trees (got %d)" % [lvl, level_palms])
		_check(level_logs <= 3,
			"corrupted_oasis level %d should keep fallen logs/branches minimal (<= 3, got %d)" % [lvl, level_logs])
		# Verify desert-hued MineWalls tint & MINE_BLACK under solid rock + SHORE_SAND on floor.
		_check(MineWalls._wall_tint(lay) == MineWalls.OASIS_WALL_TINT and MineWalls.OASIS_WALL_TINT != Color.WHITE,
			"corrupted_oasis must tint MineWalls with warm desert-sandstone OASIS_WALL_TINT")
		if TerrainArt.mine_ready and not MineWalls.index().is_empty():
			var fl_tile := TerrainArt.ground_tile(gen, lay["up"], WorldGenerator.Tile.FLOOR)
			_check(TerrainArt.SHORE_SAND.has(fl_tile),
				"corrupted_oasis floor must stay golden SHORE_SAND (got %s)" % [fl_tile])
			var void_tile := TerrainArt.ground_tile(gen, lay["up"], WorldGenerator.Tile.VOID)
			_check(void_tile == TerrainArt.MINE_BLACK,
				"corrupted_oasis solid VOID/wall cells must use MINE_BLACK under MineWalls (got %s)" % [void_tile])
		var up: Vector2i = lay["up"]
		_check(gen.is_walkable(up), "corrupted_oasis level %d up tunnel mouth must be walkable" % lvl)
		_check(gen.is_walkable(gen.dungeons.start_cell(poi["id"], lvl)),
			"corrupted_oasis level %d start_cell must be walkable" % lvl)
		var caverns: Array = lay.get("caverns", [])
		_check(caverns.size() >= 3, "corrupted_oasis level %d should have multiple MineLayout caverns (got %d)" % [lvl, caverns.size()])
		_check(lay.has("down") == (lvl < 3), "corrupted_oasis level %d down-decline presence mismatch" % lvl)

		# Verify zero blood water / blood pools inside the dungeon.
		var pools: Dictionary = lay.get("blood_pools", {})
		total_blood_pools += pools.size()
		_check(pools.is_empty(), "corrupted_oasis level %d must have ZERO blood pools (got %d)" % [lvl, pools.size()])

		# Full 4-connected BFS connectivity across walkable floor cells.
		var floor_cells: Dictionary = lay["floor_cells"]
		var blocking: Dictionary = lay.get("blocking_cells", {})
		var chest_cells: Dictionary = lay["chest_cells"]
		var visited := {up: true}
		var q: Array[Vector2i] = [up]
		var head := 0
		while head < q.size():
			var cur := q[head]
			head += 1
			for dir: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
				var nb := cur + dir
				if not visited.has(nb) and floor_cells.has(nb) and not blocking.has(nb) and not chest_cells.has(nb):
					visited[nb] = true
					q.append(nb)
		if lvl < 3:
			_check(visited.has(lay["down"]), "corrupted_oasis level %d down decline must be 4-connected to up" % lvl)
		for ci in caverns.size():
			var cc: Vector2i = (caverns[ci] as Dictionary)["center"]
			if floor_cells.has(cc):
				_check(visited.has(cc),
					"corrupted_oasis level %d cavern %d center must be 4-connected to up" % [lvl, ci])
		for cc: Vector2i in chest_cells:
			var adj := 0
			for dir: Vector2i in WorldMap.NEIGHBOURS:
				if visited.has(cc + dir):
					adj += 1
			_check(adj >= 2, "corrupted_oasis level %d chest %s must have >=2 reachable neighbours" % [lvl, cc])

		if lvl == 3:
			var br: Rect2i = lay["boss_room"]
			var bcav: Dictionary = lay.get("boss_cavern", {})
			_check(not bcav.is_empty() and float(bcav.get("radius", 0.0)) >= 16.5,
				"corrupted_oasis level 3 must have an extremely large boss cavern (radius >= 16.5, got %.1f)" % float(bcav.get("radius", 0.0)))
			_check(br.has_area() and br.size.x >= 22 and br.size.y >= 22,
				"corrupted_oasis level 3 boss_room core must be colossal (>= 22x22, got %s)" % [br.size])
			var bc_ctr: Vector2i = bcav.get("center", br.get_center())
			var bc_r: float = float(bcav.get("radius", 17.0))
			var open_arena := 0
			var boss_sand_cells := 0
			var fk_map: Dictionary = lay.get("floor_kind", {})
			for fc: Vector2i in floor_cells:
				if Vector2(fc - bc_ctr).length() <= bc_r:
					if String(fk_map.get(fc, "")) != "boss_scorched":
						boss_sand_cells += 1
					if not blocking.has(fc):
						open_arena += 1
			_check(boss_sand_cells == 0,
				"corrupted_oasis level 3 boss cavern floor must be 100%% scorched earth (found %d sand cells)" % boss_sand_cells)
			_check(open_arena >= 650,
				"corrupted_oasis level 3 boss cavern must provide >= 650 open walkable floor cells (got %d)" % open_arena)
			_check(not lay.has("boss_portal"), "corrupted_oasis level 3 must NOT place a boss_portal_arch")
			_check(lay.has("boss_sanctum_entry") and gen.is_walkable(lay["boss_sanctum_entry"]),
				"corrupted_oasis level 3 sanctum entry threshold must remain walkable")
			_check((lay["chests"] as Array).any(func(c: Dictionary) -> bool: return bool(c.get("boss", false))),
				"corrupted_oasis level 3 must include a boss chest")
			# BloodPoolFloor (100% scorched earth inside boss cavern + z=-3 underfill) + CorruptedOasisKit check.
			var boss_chunk := world.cell_to_chunk(bc_ctr)
			var crect := Rect2i(boss_chunk * world.chunk_size, Vector2i(world.chunk_size, world.chunk_size))
			var bfloor := CaveEdges.BloodPoolFloor.new()
			world.add_child(bfloor)
			bfloor.setup(world, lay, crect)
			bfloor._rebuild_pool_texture()
			var ufill := bfloor.get_node_or_null("SandUnderfill")
			_check(ufill != null and (ufill as Node2D).z_index == -3,
				"BloodPoolFloor must attach z_index=-3 SandUnderfill to eliminate 1-px black seams")
			_check(not bfloor._has_pools and bfloor._pool_tex != null,
				"BloodPoolFloor must render scorched boss cavern texture with zero blood pools")
			if bfloor._pool_tex != null:
				var bimg := bfloor._pool_tex.get_image()
				var local_ctr := world.map_to_local(bc_ctr) - bfloor.position
				var tx := clampi(int((local_ctr.x - bfloor._pool_rect.position.x) / CaveEdges.BloodPoolFloor.TEXEL_PX), 0, bimg.get_width() - 1)
				var ty := clampi(int((local_ctr.y - bfloor._pool_rect.position.y) / CaveEdges.BloodPoolFloor.TEXEL_PX), 0, bimg.get_height() - 1)
				var px_col := bimg.get_pixel(tx, ty)
				_check(px_col.a >= 0.98 and px_col.r < 0.30 and px_col.g < 0.26,
					"boss cavern center pixel must be opaque dark scorched earth, not sand (got %s)" % [px_col])
			var dkit := PoiManager.CorruptedOasisKit.new()
			world.add_child(dkit)
			dkit.setup_dungeon(world, lay, crect)
			_check(dkit.light_count >= 1, "level 3 boss sanctum chunk should spawn localized crimson lights")
			bfloor.free()
			dkit.free()

			# MonsterSpawner must emit a crimson_wendigo boss slot on level 3 (and never duplicate when occupied).
			var spawner := MonsterSpawner.new()
			world.add_child(spawner)
			spawner.world = world
			var boss_slot := {}
			for s: Dictionary in spawner.slots_for_chunk(boss_chunk):
				if bool(s.get("boss", false)) and String(s.get("kind", "")) == "crimson_wendigo":
					boss_slot = s
					break
			_check(not boss_slot.is_empty(), "corrupted_oasis level 3 MonsterSpawner must emit a 'crimson_wendigo' boss slot")
			if not boss_slot.is_empty():
				spawner._try_spawn(boss_slot)
				spawner._try_spawn(boss_slot)
				var wendigos := 0
				for m: Monster in spawner._alive.values():
					if is_instance_valid(m) and m.kind == "crimson_wendigo":
						wendigos += 1
				_check(wendigos == 1, "level 3 boss slot must spawn strictly 1 crimson_wendigo (got %d)" % wendigos)
				for m: Monster in spawner._alive.values():
					if is_instance_valid(m):
						m.free()
				spawner._alive.clear()
			spawner.free()

	_check(total_blood_pools == 0, "corrupted_oasis dungeon must have ZERO blood pools (total=%d)" % total_blood_pools)
	_check(total_dungeon_palms == 0, "corrupted_oasis dungeon must have ZERO palm trees (total=%d)" % total_dungeon_palms)
	world.free()


func _test_corrupted_ophidians() -> void:
	var monsters: Dictionary = Combat.monster_data().get("monsters", {})
	var expected := {
		"corrupted_ophidian_warrior": "ophidian_warrior",
		"corrupted_ophidian_slinger": "ophidian_slinger",
		"corrupted_ophidian_shaman": "ophidian_shaman",
	}
	var h: Array = runner.call("_spawn_hero", 4242, Vector2i(140, 140), {"combat": 0.0, "explore": 0.0, "gather": 0.0}, [], {}, false)
	var world: WorldMap = h[0]
	var hero: Hero = h[1]
	hero.max_hp = 5000.0
	hero.hp = 5000.0

	var prev_muted := FloatingText.muted
	FloatingText.muted = false
	for mk: String in expected:
		_check(monsters.has(mk), "data/monsters.json missing '%s'" % mk)
		if not monsters.has(mk):
			continue
		var raw: Dictionary = monsters[mk]
		_check(raw.get("body", []) == [expected[mk]], "%s must reuse '%s' sprite sheet" % [mk, expected[mk]])
		_check(raw.has("corrupted_tint"), "%s must define corrupted_tint" % mk)
		var m := Monster.new()
		world.add_child(m)
		m.setup(world, mk, hero.cell + Vector2i(2, 0), hero, 101, 1)
		_check(m._sprite.material is ShaderMaterial, "%s must apply corrupted_monster ShaderMaterial on spawn" % mk)
		if mk == "corrupted_ophidian_shaman":
			m._attack()
			_check(_find_fx(world, "crimson_hex_bolt") != null, "corrupted_ophidian_shaman should fire crimson_hex_bolt")
		elif mk == "corrupted_ophidian_slinger":
			m._attack()
			_check(_find_fx(world, "corrupted_bolt") != null, "corrupted_ophidian_slinger should fire corrupted_bolt")
		_free_all_fx(world)
		m.free()

	FloatingText.muted = prev_muted
	world.free()


func _test_crimson_wendigo_boss() -> void:
	var monsters: Dictionary = Combat.monster_data().get("monsters", {})
	_check(monsters.has("crimson_wendigo"), "data/monsters.json missing 'crimson_wendigo'")
	if not monsters.has("crimson_wendigo"):
		return
	var raw: Dictionary = monsters["crimson_wendigo"]
	_check(bool(raw.get("is_boss", false)), "crimson_wendigo must have is_boss: true")
	_check(float(raw.get("speed", 0.0)) >= 4.0, "crimson_wendigo must have ultra-fast speed >= 4.0")
	for item_id: String in (raw.get("loot", {}) as Dictionary).get("items", {}):
		_check(not Inventory.item_def(item_id).is_empty(), "crimson_wendigo loot item '%s' must be an existing valid item" % item_id)

	var h: Array = runner.call("_spawn_hero", 4242, Vector2i(140, 140), {"combat": 0.0, "explore": 0.0, "gather": 0.0}, [], {}, false)
	var world: WorldMap = h[0]
	var hero: Hero = h[1]
	world.on_hero_moved(hero.cell, 14)
	hero.max_hp = 5000.0
	hero.hp = 5000.0
	hero._hp_regen = 0.0
	hero._rest_hp_regen = 0.0
	hero.skills.values["defense"] = 0.0
	hero.skills.values["parrying"] = 0.0

	var boss_cell := hero.cell + Vector2i(3, 0)
	var boss := Monster.new()
	world.add_child(boss)
	boss.setup(world, "crimson_wendigo", boss_cell, hero, 505, 3)
	boss.is_boss = true
	boss.visible = true
	_check(boss.is_dancer_boss(), "crimson_wendigo must initialize dancer_boss AI")
	_check(not boss.is_phase2(), "crimson_wendigo starts in Phase 1 at full HP")
	_check(boss._sprite != null and boss._sprite.sprite_frames != null, "crimson_wendigo sprite must load or gracefully fall back")

	hero.start_boss_event(boss)
	hero.commence_boss()
	_check(hero.is_boss_battle_with(boss), "hero must be in active boss battle with crimson_wendigo")

	var prev_muted := FloatingText.muted
	FloatingText.muted = false

	# 1. Dancer Curved Strafe-Dash: orbits smoothly around hero & spawns crimson_afterimage ghosts.
	boss.cell = hero.cell + Vector2i(3, 0)
	boss.position = world.map_to_local(boss.cell)
	boss._dancer_cd = {"lunge": 20.0, "wide_slash": 20.0, "bite": 20.0}
	boss._dancer_next_strafe = true
	var start_cell := boss.cell
	boss.step(0.05)
	_check(boss.dancer_state() == "strafe", "crimson_wendigo should begin curved strafe-dash (got '%s')" % boss.dancer_state())
	var saw_afterimage := false
	for _i in 20:
		boss.step(0.06)
		if _find_fx(world, "crimson_afterimage") != null:
			saw_afterimage = true
	_check(saw_afterimage, "dancer curved strafe-dash must spawn crimson_afterimage spirit-ribbon ghosts")
	_check(boss.cell != start_cell, "dancer curved strafe-dash must relocate boss to new orbiting cell")
	_free_all_fx(world)

	# 2. Wide Sweeping AOE Claw Slash: telegraph -> huge crimson double-arc slash -> AOE damage + bleed DoT.
	hero.clear_dot()
	hero.hp = 5000.0
	boss.cell = hero.cell + Vector2i(2, 0)
	boss.position = world.map_to_local(boss.cell)
	boss._dancer_cd = {"lunge": 20.0, "strafe": 20.0, "bite": 20.0}
	boss._dancer_next_strafe = false
	boss.step(0.05)
	_check(boss.dancer_state() == "wide_slash_telegraph", "crimson_wendigo should telegraph wide_slash")
	_check(_find_fx(world, "crimson_slash_telegraph") != null, "wide_slash must spawn crimson_slash_telegraph")
	var hp_before_slash := hero.hp
	for _i in 15:
		boss.step(0.08)
	_check(_find_fx(world, "crimson_wide_slash") != null, "wide_slash must spawn crimson_wide_slash VFX on detonation")
	_check(hero.hp < hp_before_slash, "wide_slash must deal AOE damage to hero within radius")
	_check(hero.has_dot() and hero._dot_kind == "bleed", "wide_slash must apply crimson bleed DoT")
	_free_all_fx(world)

	# 3. Predator Lunge: directional line telegraph -> blurs across walkable tiles -> pounce impact.
	hero.hp = 5000.0
	boss.cell = hero.cell + Vector2i(4, 0)
	boss.position = world.map_to_local(boss.cell)
	boss._dancer_cd = {"wide_slash": 20.0, "strafe": 20.0, "bite": 20.0}
	boss._dancer_next_strafe = false
	var lunge_start := boss.cell
	boss.step(0.05)
	_check(boss.dancer_state() == "lunge_telegraph", "crimson_wendigo should start lunge_telegraph at mid range")
	_check(_find_fx(world, "crimson_lunge_telegraph") != null, "lunge must spawn crimson_lunge_telegraph")
	var saw_lunge_dash := false
	var saw_lunge_afterimage := false
	var hp_before_lunge := hero.hp
	for _i in 22:
		boss.step(0.06)
		if boss.dancer_state() == "lunge_dash":
			saw_lunge_dash = true
		if _find_fx(world, "crimson_afterimage") != null:
			saw_lunge_afterimage = true
	_check(saw_lunge_dash, "lunge must transition from telegraph into smooth lunge_dash")
	_check(saw_lunge_afterimage, "lunge_dash must spawn crimson_afterimage ghosts")
	_check(boss.cell != lunge_start and Vector2(boss.cell - hero.cell).length() <= 1.6,
		"lunge_dash must close distance cleanly toward hero (ended at %s vs hero %s)" % [boss.cell, hero.cell])
	_check(_find_fx(world, "crimson_pounce") != null, "lunge arrival must spawn crimson_pounce VFX")
	_check(hero.hp < hp_before_lunge, "lunge pounce impact must damage hero")
	_free_all_fx(world)

	# 4. Ravenous Bite: heavy normal bite damage + bleed DoT with STRICTLY ZERO LIFESTEAL!
	hero.clear_dot()
	hero.hp = 5000.0
	boss.hp = boss.max_hp * 0.65  # Injured boss (still Phase 1) to verify ZERO healing on bite!
	var boss_hp_before_bite := boss.hp
	boss.cell = hero.cell + Vector2i(1, 0)
	boss.position = world.map_to_local(boss.cell)
	boss._dancer_cd = {"lunge": 20.0, "wide_slash": 20.0, "strafe": 20.0}
	boss._dancer_next_strafe = false
	var hp_before_bite := hero.hp
	boss.step(0.05)
	_check(_find_fx(world, "crimson_bite") != null, "ravenous bite must spawn crimson_bite VFX")
	_check(hero.hp < hp_before_bite, "ravenous bite must deal heavy normal bite damage to hero")
	_check(hero.has_dot() and hero._dot_kind == "bleed", "ravenous bite must apply bleed DoT")
	_check(is_equal_approx(boss.hp, boss_hp_before_bite) and boss.hp <= boss_hp_before_bite,
		"CRITICAL: ravenous bite must have ZERO lifesteal (boss HP before=%.2f, after=%.2f)" % [boss_hp_before_bite, boss.hp])
	_free_all_fx(world)

	# 5. Phase 2 Frenzy (< 50% HP): boosted speed, crimson aura, and chained Lunge -> Wide Spin-Slash combo!
	var p1_speed := boss._speed_scale()
	boss.take_hit(hero, int(boss.max_hp * 0.25))  # drops from 65% -> 40% (< 50%)
	boss.step(0.05)
	_check(boss.is_phase2(), "crimson_wendigo must enter Phase 2 Frenzy below 50% HP")
	_check(boss._speed_scale() > p1_speed, "Phase 2 Frenzy must boost dancer movement speed scale")
	_check(_find_fx(world, "crimson_frenzy_aura") != null, "Phase 2 Frenzy must emit crimson_frenzy_aura")
	_free_all_fx(world)

	# Trigger Phase 2 Lunge and verify immediate chained Wide Spin-Slash combo on pounce arrival!
	boss.cell = hero.cell + Vector2i(4, 0)
	boss.position = world.map_to_local(boss.cell)
	boss._dancer_action.clear()
	boss._dancer_cd = {"wide_slash": 20.0, "strafe": 20.0, "bite": 20.0}
	boss._dancer_next_strafe = false
	var saw_chained_slash := false
	for _i in 24:
		boss.step(0.05)
		if boss.dancer_state() == "wide_slash_telegraph":
			saw_chained_slash = true
			break
	_check(saw_chained_slash, "Phase 2 Frenzy Lunge must immediately chain into Wide Spin-Slash combo!")

	# Cleanup on boss death.
	boss.take_hit(hero, 999999)
	_check(not boss.is_alive(), "crimson_wendigo should die on lethal hit")
	_check(boss.dancer_state() == "", "dying crimson_wendigo must clear active dancer action & telegraphs")

	FloatingText.muted = prev_muted
	boss.free()
	world.free()


func _find_fx(world: WorldMap, fx_kind: String) -> SpellFx:
	for ch in world.get_children():
		if ch is SpellFx and not ch.is_queued_for_deletion() and (ch as SpellFx)._kind == fx_kind:
			return ch as SpellFx
	return null


func _free_all_fx(world: WorldMap) -> void:
	for ch in world.get_children():
		if ch is SpellFx:
			ch.free()
