extends RefCounted
## Interiors B4 (docs/plans/town_overhaul_finish.md): kit furniture drawn inside buildings, furniture
## from InteriorLayout as the one source of truth, upper floors from the layout walked up the real
## stairs, village townsfolk spots kept free. Run from tests/run_tests.gd:
##   _run("interiors B4: ...", preload("res://tests/test_interiors_b4.gd").new(self).all)
## `runner` is the test runner (its _check, _make_world, _combat_world and configs).

const SEED := 42
const PATH := "user://test_save_b4.dat"
## The part of a standing person that must be layered right (feet at the bottom middle).
const BODY := Rect2(-12, -58, 24, 54)

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func _gen(seed_value: int = SEED) -> WorldGenerator:
	WorldGenerator.biome_scale = 2  # (the home city's layout was tuned on this terrain; scale 3's lakes change the home site)
	SettlementTown._home_cache.clear()  # (kept per seed, whatever the scale)
	var g := WorldCache.shared(seed_value, runner.get("_world_cfg"))
	SettlementTown._home_cache.clear()
	WorldGenerator.biome_scale = WorldGenerator.BIOME_SCALE_CURRENT
	return g


func _kit(version: int) -> void:
	BuildingKit.reset()
	var c: Dictionary = BuildingKit.cfg().duplicate(true)
	c["kit_version"] = version
	BuildingKit.reset()
	BuildingKit.use_config(c)


func all() -> void:
	var g := _gen()
	furniture_ids(g)
	blocking_clear(g)
	upstairs_staff(g)
	upper_floor_view(g)
	draw_order(g)
	village_spots(g)
	save_round_trip()


## Every piece of every floor of every seed-7 building with a layout is drawn from an existing
## kit id, in kit v2 and kit v3 (fire pieces have their flame frames too).
func furniture_ids(g: WorldGenerator) -> void:
	for ver: int in [2, 3]:
		_kit(ver)
		var pieces := 0
		var bad: Array[String] = []
		for b in g.town.buildings:
			var lay := Interiors.layout_of(b)
			if lay.is_empty():
				continue
			for fl: Dictionary in lay["floors"]:
				for p: Dictionary in fl["furniture"]:
					if ver == 2 and ["fletching_bench", "leather_bench", "alchemist_table", "scribe_table", "enchanter_table", "cooking_pot", "booth", "round_table", "stool"].has(String(p["tag"])):
						continue  # (station art of 2026-12 exists in kit v3 only)
					pieces += 1
					var pl := InteriorView.placements(p)
					if pl.is_empty():
						bad.append("%s %s_%s" % [b["type"], p["tag"], p["facing"]])
						continue
					for q: Dictionary in pl:
						var m: Dictionary = BuildingKit.sheet("furniture").get(String(q["id"]), {})
						if m.is_empty() or BuildingKit.page(m) == null:
							bad.append("%s %s (no page)" % [b["type"], q["id"]])
						if String(q["fire"]) != "" and not BuildingKit.has_piece("furniture", String(q["fire"]) + "_0"):
							bad.append("%s %s (no flame)" % [b["type"], q["fire"]])
		_check(pieces > (400 if BuildingShape.layout_version >= 5 else 1000) and bad.is_empty(), "kit v%d: every one of %d layout pieces has a sprite (missing: %s)" % [ver, pieces, bad.slice(0, 8)])
	BuildingKit.reset()


## Blocking furniture never stands on a door, a stair cell or the way from the door to a staff spot
## or a workstation's use cell (ground floor; townsfolk spots kept as the game keeps them).
func blocking_clear(g: WorldGenerator) -> void:
	var town := g.town
	var keep := {}
	for sp: Dictionary in town.npc_specs:
		var cells: Array[Vector2i] = []
		SettlementStreamer._cells_in(sp, cells, 0)
		for c in cells:
			var b := town.building_at(c)
			if b.has("interior") and (b["interior"] as Rect2i).has_point(c):
				if not keep.has(b["rect"]):
					keep[b["rect"]] = {}
				keep[b["rect"]][c] = true
	var checked := 0
	var fails: Array[String] = []
	var soft := 0
	for bi in town.buildings.size():
		var b: Dictionary = town.buildings[bi]
		var e := g.interiors.activate(b, keep.get(b["rect"], {}))
		if e.is_empty():
			continue
		checked += 1
		soft += (e["soft"] as Dictionary).size()
		var f0: Dictionary = e["layout"]["floors"][0]
		var musts: Array[Vector2i] = []
		for d: Dictionary in f0["doors"]:
			musts.append_array([d["to"]] if String(d["kind"]) == "street" else [d["cell"], d["to"]])
		var flight: Dictionary = e["flight"]
		if not flight.is_empty():
			musts.append_array(flight["cells"])
			musts.append(flight["foot"])
		for c in musts:
			if not g.is_walkable(c):
				fails.append("%s %s: door or stair cell %s blocked" % [b["type"], b["rect"], c])
		# Flood from the cell inside the door by the world's own movement rules.
		var rect: Rect2i = b["rect"]
		var seen := {b["inside"]: true}
		var queue: Array[Vector2i] = [b["inside"]]
		var qi := 0
		while qi < queue.size():
			var c := queue[qi]
			qi += 1
			for dv in WorldMap.NEIGHBOURS:
				var n: Vector2i = c + dv
				if rect.has_point(n) and not seen.has(n) and g.can_step(c, n):
					seen[n] = true
					queue.append(n)
		var targets: Array[Vector2i] = []
		for sp: Dictionary in town.staff_at(b):
			for c: Vector2i in (sp.get("routine", {}) as Dictionary).get("work", []):
				if rect.has_point(c):
					targets.append(c)
		for craft: String in e["layout"]["workstations"]:
			for w: Dictionary in e["layout"]["workstations"][craft]:
				if int(w["floor"]) == 0 and w["use_cell"] != InteriorLayout.NONE:
					targets.append(w["use_cell"])
		for c in targets:
			if not seen.has(c):
				fails.append("%s %s: %s not reachable from the door" % [b["type"], b["rect"], c])
	_check(checked > (50 if BuildingShape.layout_version >= 5 else 200), "buildings checked (%d)" % checked)
	_check(fails.is_empty(), "doors, stairs, staff and service spots clear (%d): %s" % [fails.size(), fails.slice(0, 6)])
	_check(soft <= checked / 10, "few pieces walked through for a kept spot (%d)" % soft)


## Staff whose layout spot is upstairs work upstairs: their spot is an Upstairs cell, walkable, and an
## Npc walks there from the door up the real flight (through Upstairs.next_portal).
func upstairs_staff(g: WorldGenerator) -> void:
	var town := g.town
	var found := 0
	var world: WorldMap = runner.call("_make_world", g)
	for i in town.npc_specs.size():
		var sp: Dictionary = town.npc_specs[i]
		var work: Array = (sp.get("routine", {}) as Dictionary).get("work", [])
		if work.is_empty() or not Upstairs.is_upstairs(work[0]):
			continue
		found += 1
		var spot: Vector2i = work[0]
		var b: Dictionary = town.buildings[int(sp["building"])]
		g.interiors.activate(b)
		_check(g.is_walkable(spot), "%s's upstairs spot %s is floor" % [sp["name"], spot])
		var fl := Interiors.flight_of(b)
		var via := g.upstairs.next_portal(b["inside"], spot)
		_check(not fl.is_empty() and not via.is_empty() and via["portal"] == (fl["cells"] as Array).back(),
			"%s: the way up is the top step of the flight" % sp["name"])
		if found > 1:
			continue
		# Walk one of them there.
		var npc := Npc.new()
		world.add_child(npc)
		npc.setup(world, sp, 3)
		npc._place(b["inside"])
		npc._ask(spot, 24, {"to": spot, "kind": "work", "dwell": 5.0, "face": TownsfolkSchedule.NO_CELL, "margin": 24})
		var went_up := false
		var on_flight := false
		for k in 3000:
			npc.step(0.05)
			on_flight = on_flight or (fl["cells"] as Array).has(npc.cell)
			went_up = went_up or Upstairs.is_upstairs(npc.cell)
			if npc.cell == spot:
				break
		_check(on_flight and went_up and npc.cell == spot, "%s climbs the stairs to work upstairs (at %s, flight %s)" % [sp["name"], npc.cell, on_flight])
		var sc := TownsfolkSchedule.new(sp, town.bounds, 1)
		_check(sc.travel_time(b["inside"], spot) < 30.0, "off screen the trip up is short (%.1f s)" % sc.travel_time(b["inside"], spot))
	_check(found >= 1, "some staff work upstairs (%d)" % found)
	world.free()


## An upper floor laid out by InteriorLayout is drawn (kit furniture, walls, stairwell) and entered by
## the stairs; its furniture blocks, the stair opening (but its top step) is no floor.
func upper_floor_view(g: WorldGenerator) -> void:
	var b := g.town.building_named("mages_guild")
	_check(Upstairs.from_layout(b, 1), "the Mages' Guild's upper floor is the layout's")
	if not Upstairs.from_layout(b, 1):
		return
	var world: WorldMap = runner.call("_make_world", g)
	g.interiors.activate(b)
	var fl := Interiors.flight_of(b)
	var up := g.upstairs.next_portal(b["inside"], Upstairs.room_spot(b, 1))
	_check(not up.is_empty() and up["arrive"] == Upstairs.on_floor(fl["landing"], 1) and g.is_walkable(up["arrive"]),
		"up the flight to the landing: %s" % [up])
	world.ensure_upstairs(up.get("arrive", Upstairs.room_spot(b, 1)))
	_check(world.upstairs_views.size() == 1, "the upper floor is drawn (%d views)" % world.upstairs_views.size())
	if world.upstairs_views.size() == 1:
		var v: InteriorView = world.upstairs_views[0]
		_check(v.floor_i == 1 and not v.drawn_ids.is_empty() and v.missing_ids.is_empty(),
			"with kit furniture (%d sprites, missing %s)" % [v.drawn_ids.size(), v.missing_ids])
	var f1: Dictionary = Interiors.layout_of(b)["floors"][1]
	var blocked := 0
	for p: Dictionary in f1["furniture"]:
		if Interiors.blocks(p):
			blocked += 1
			_check(not g.is_walkable(Upstairs.on_floor(p["cell"], 1)), "%s upstairs blocks" % p["tag"])
	_check(blocked > 0, "upstairs furniture stands in the way")
	var top: Vector2i = (fl["cells"] as Array).back()
	for c: Vector2i in f1["openings"]:
		_check(g.is_walkable(Upstairs.on_floor(c, 1)) == (c == top), "the stairwell at %s: only the top step is floor" % c)
	_check(g.is_walkable(Upstairs.room_spot(b, 1)), "the room spot upstairs is floor")
	var down := g.upstairs.next_portal(Upstairs.room_spot(b, 1), b["inside"])
	_check(not down.is_empty() and down["arrive"] == top, "down again by the top step")
	world.free()


## A walker against kit furniture follows the iso rule: behind a piece (some piece cell in front of it,
## none behind it) the piece covers them; in front of it, they cover the piece (kit v3 sprites).
func draw_order(g: WorldGenerator) -> void:
	_kit(3)
	Building._with_interior.clear()  # (buildings earlier tests in this process left standing)
	Building._inside = Rect2i()
	var td: GDScript = load("res://tests/test_draw_order.gd")
	var world: WorldMap = runner.call("_make_world", g)
	var b := g.town.building_named("tavern")
	var node := Building.new()
	node.setup(world, b)
	world.add_child(node)
	var tree := Engine.get_main_loop() as SceneTree
	Building.note_hero_cell(tree, b["inside"])
	node._hero_moved()
	var v := node._view
	_check(v != null and not v.drawn_ids.is_empty(), "the tavern's furniture is drawn")
	if v == null:
		world.free()
		BuildingKit.reset()
		return
	var pieces := {}
	for p: Dictionary in v.floor_data()["furniture"]:
		pieces[int(p["id"])] = p
	var lift := Heights.level_px() * int(b.get("level", 0))
	var checks := 0
	var bad: Array[String] = []
	for row: Array in v.slab_rects_items():
		var sort_y: float = row[0]
		for it: Array in row[1]:
			if it.size() < 6:
				continue
			var p: Dictionary = pieces[int(it[5])]
			if String(p.get("role_anchor", "")) == "seat":
				continue  # (seats sort behind their own cell: the sitter is drawn on them)
			var r := Rect2i(p["cell"], p["size"])
			for y in range(r.position.y - 2, r.end.y + 2):
				for x in range(r.position.x - 2, r.end.x + 2):
					var c := Vector2i(x, y)
					if r.has_point(c):
						continue
					var front := false  # some piece cell is in front of the walker
					var behind := false  # some piece cell is behind the walker
					for q in Interiors.piece_cells(p):
						front = front or (q.x >= c.x and q.y >= c.y)
						behind = behind or (q.x <= c.x and q.y <= c.y)
					if front == behind:
						continue  # beside it: no rule
					var wy := world.map_to_local(c).y
					var body := Rect2(world.map_to_local(c) + BODY.position - Vector2(0, lift), BODY.size)
					if not td._covers(it, body):
						continue
					checks += 1
					var ok := sort_y > wy if front else sort_y < wy
					if not ok:
						bad.append("%s at %s vs walker %s (%s)" % [p["tag"], p["cell"], c, "behind" if front else "in front"])
	_check(checks > 20 and bad.is_empty(), "walkers layer against furniture by iso depth (%d checks): %s" % [checks, bad.slice(0, 6)])
	Building.note_hero_cell(tree, Vector2i(-999999, -999999))
	world.free()
	BuildingKit.reset()


## Village townsfolk spots (constructed directly): never under the layout's furniture (seats included)
## and no kit dressing on them or the cells round them.
func village_spots(g: WorldGenerator) -> void:
	var towns := 0
	for spec: Array in [[Vector2i(260, 260), "farming"], [Vector2i(-260, 260), "crossroads"]]:
		var t := SettlementTown.make_village(g, spec[0] as Vector2i, Vector2i(3 + towns, 3), "TestVillage%d" % towns, String(spec[1]))
		towns += 1
		var yard := {}
		for b in t.buildings:
			for c: Vector2i in b.get("yard", []):
				yard[c] = true
		for sp: Dictionary in t.npc_specs:
			var cells: Array[Vector2i] = []
			_spot_cells(sp, cells, 0)
			for c in cells:
				for d: Vector2i in [Vector2i.ZERO, Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
					_check(not yard.has(c + d), "%s: no dressing at %s" % [sp["name"], c + d])
				var b := t.building_at(c)
				var lay := Interiors.layout_of(b)
				if lay.is_empty() or not (b["interior"] as Rect2i).has_point(c) or c == b["inside"]:
					continue
				for f: Dictionary in lay["floors"][0]["furniture"]:
					if Interiors.blocks(f) and Rect2i(f["cell"], f["size"]).has_point(c):
						_check(false, "%s's spot %s is under a %s" % [sp["name"], c, f["tag"]])
	_check(towns > 0, "villages checked (%d)" % towns)


## The cells a townsperson is sent to (every Vector2i of the spec but what they face: a seat faces
## its table, a worker their bench).
static func _spot_cells(v: Variant, out: Array[Vector2i], depth: int) -> void:
	if v is Vector2i:
		out.append(v)
	elif depth < 4 and v is Dictionary:
		for k: Variant in (v as Dictionary):
			if not String(k) in ["face", "work_face"]:
				_spot_cells((v as Dictionary)[k], out, depth + 1)
	elif depth < 4 and v is Array:
		for x: Variant in v:
			_spot_cells(x, out, depth + 1)


## Saves: a house with an upper floor round-trips with the hero upstairs; a hero saved on an upper
## floor where the layout now has furniture wakes on the nearest free floor.
func save_round_trip() -> void:
	var cw: Array = runner.call("_combat_world", 1414, Vector2i(150, 150), [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	hero.bag.add("deed_villa")
	var plot := Housing.find_plot(hero, Housing.size_of("deed_villa"))
	_check(plot.has_area(), "a plot for a villa")
	if not plot.has_area():
		world.free()
		return
	var h := Housing.place(hero, "deed_villa", plot)
	h.add_furniture("bed")
	Housing.sync_props(hero)
	var up := h.rest_spot()
	hero.teleport(up)
	var data := SaveGame.capture(world, hero, 1000.0)
	var loaded := _load(data)
	if not loaded.is_empty():
		var hero2: Hero = loaded[1]
		var g2: WorldGenerator = (loaded[0] as WorldMap).generator
		_check(hero2.house != null and hero2.house.rect == plot and hero2.house.stories() >= 2, "the villa stands again, two storeys")
		_check(hero2.cell == up and Upstairs.is_upstairs(hero2.cell) and g2.is_walkable(hero2.cell), "the hero wakes upstairs where they were")
		if hero2.house != null:
			_check(hero2.house.rest_spot() == up and not g2.next_portal(hero2.house.door_front(), up).is_empty(), "the bedroom is up the stairs as before")
		(loaded[0] as WorldMap).free()
	# On a laid-out upper floor, saved where furniture now stands.
	var g := world.generator
	var spot := Vector2i(999999, 0)
	for b in g.town.buildings:
		if Upstairs.from_layout(b, 1):
			for p: Dictionary in Interiors.layout_of(b)["floors"][1]["furniture"]:
				if Interiors.blocks(p):
					spot = Upstairs.on_floor(p["cell"], 1)
					break
		if spot.x != 999999:
			break
	if spot.x != 999999:
		(data["hero"] as Dictionary)["cell"] = spot
		loaded = _load(data)
		if not loaded.is_empty():
			var hero3: Hero = loaded[1]
			_check(Upstairs.is_upstairs(hero3.cell) and (loaded[0] as WorldMap).generator.is_walkable(hero3.cell),
				"saved on furniture upstairs: wakes on the floor beside it (%s)" % hero3.cell)
			(loaded[0] as WorldMap).free()
	SaveGame.delete(PATH)
	world.free()


func _load(data: Dictionary) -> Array:
	var f := FileAccess.open(PATH, FileAccess.WRITE)
	f.store_var(data)
	f.close()
	var d := SaveGame.read(PATH)
	_check(not d.is_empty(), "the save reads")
	if d.is_empty():
		return []
	var g2 := WorldCache.shared(int(d["seed"]), runner.get("_world_cfg"))
	var world2: WorldMap = runner.call("_make_world", g2)
	SaveGame.restore_world(world2, d["world"])
	var hero2 := Hero.new()
	world2.add_child(hero2)
	hero2.setup(world2, (d["hero"] as Dictionary)["cell"], (runner.get("_hero_cfg") as Dictionary).duplicate(true), int(d["seed"]))
	SaveGame.restore_hero(hero2, d["hero"])
	return [world2, hero2]
