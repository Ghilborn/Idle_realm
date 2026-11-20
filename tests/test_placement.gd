extends RefCounted
## World placement (roadmap 14.10): extra cities and village kinds (WorldSites, Pois). Run from
## tests/run_tests.gd, e.g.
##   _run("placement: ...", preload("res://tests/test_placement.gd").new(self).determinism)
## `runner` is the test runner (its _check and _world_cfg). Most checks read plans only (cheap);
## one lays out an extra city (a few seconds).

const SEED := 7
const AREA := Rect2i(-6000, -6000, 12000, 12000)  # where cities are looked for
const VREGIONS := Rect2i(10, -9, 18, 18)  # POI regions where villages are looked at (beyond the home country)

var runner: Object
static var _world: WorldGenerator = null


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func _cfg() -> Dictionary:
	return runner.get("_world_cfg")


func _gen() -> WorldGenerator:
	if _world == null:
		_world = WorldGenerator.new(SEED, _cfg())
	return _world


## Planned villages in VREGIONS without laying any out: [{region, center, kind, extra}].
static func _planned_villages(g: WorldGenerator) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for ry in range(VREGIONS.position.y, VREGIONS.end.y):
		for rx in range(VREGIONS.position.x, VREGIONS.end.x):
			var r := Vector2i(rx, ry)
			if g.pois._near_city(r) or r == g.pois.beginner_region():
				continue
			var ro := g.pois.rolled(r)
			if ro["type"] == "village":
				var k := g.sites.village_kind(ro["center"])
				out.append({"region": r, "center": ro["center"], "kind": k if k != "" else "crossroads", "extra": false})
			elif bool(ro["nothing"]):
				var ev := g.pois._extra_village_site(r)
				if not ev.is_empty():
					out.append({"region": r, "center": ev["center"], "kind": ev["kind"], "extra": true})
	return out


## The same seed gives the same cities and villages; another seed gives others.
func determinism() -> void:
	var a := _gen()
	var b := WorldGenerator.new(SEED, _cfg())
	var pa := a.sites.city_plans_in(AREA)
	var pb := b.sites.city_plans_in(AREA)
	_check(pa.size() == pb.size() and pa.size() > 0, "same cities (%d / %d)" % [pa.size(), pb.size()])
	for i in mini(pa.size(), pb.size()):
		_check(pa[i]["center"] == pb[i]["center"] and pa[i]["name"] == pb[i]["name"] and pa[i]["kind"] == pb[i]["kind"], "city %d the same" % i)
	var va := _planned_villages(a)
	var vb := _planned_villages(b)
	_check(va == vb, "same villages, kinds and spots (%d / %d)" % [va.size(), vb.size()])
	# Asking in another order gives the same answer (no hidden state in the dice).
	var c := WorldGenerator.new(SEED, _cfg())
	var rev: Array[Dictionary] = []
	for ry in range(VREGIONS.end.y - 1, VREGIONS.position.y - 1, -1):
		for rx in range(VREGIONS.end.x - 1, VREGIONS.position.x - 1, -1):
			c.pois.rolled(Vector2i(rx, ry))
			c.pois._extra_village_site(Vector2i(rx, ry))
	_check(_planned_villages(c) == va, "the same villages whatever order they are asked in")
	var other := WorldGenerator.new(SEED + 1, _cfg())
	var po := other.sites.city_plans_in(AREA)
	_check(po.is_empty() or pa.is_empty() or po[0]["center"] != pa[0]["center"], "another seed puts cities elsewhere")


## Cities are rare and far apart; villages common and never crowded.
func spacing() -> void:
	var g := _gen()
	var cc := WorldSites.data()["cities"] as Dictionary
	var cities := g.sites.city_plans_in(AREA)
	var min_sp := float(cc["min_spacing"])
	for i in cities.size():
		var ci: Vector2i = cities[i]["center"]
		_check(Vector2(ci).length() >= float(cc["home_clear"]), "city %s is clear of the home city" % ci)
		for j in range(i + 1, cities.size()):
			var d := Vector2(ci - (cities[j]["center"] as Vector2i)).length()
			_check(d >= min_sp, "cities %s and %s are %.0f apart (min %.0f)" % [ci, cities[j]["center"], d, min_sp])
	var villages := _planned_villages(g)
	var vc := WorldSites.data()["villages"] as Dictionary
	var vmin := float(vc["min_spacing"])
	var extra := 0
	for v in villages:
		if not bool(v["extra"]):
			continue
		extra += 1
		for w in villages:
			if w != v:
				var d := Vector2((v["center"] as Vector2i) - (w["center"] as Vector2i)).length()
				_check(d >= vmin, "extra village %s is %.0f from village %s (min %.0f)" % [v["center"], d, w["center"], vmin])
	_check(extra > 0, "some extra villages (%d)" % extra)
	# Rare vs common: many villages for every city.
	var area_regions := float(VREGIONS.get_area())
	var village_density := villages.size() / (area_regions * 96.0 * 96.0)
	var city_density := cities.size() / float(AREA.get_area())
	_check(cities.size() >= 3, "a few cities in %d tiles square (%d)" % [AREA.size.x, cities.size()])
	_check(village_density > city_density * 20.0, "villages are far more common than cities (%.2f vs %.2f per million tiles)" % [village_density * 1e6, city_density * 1e6])
	_check(villages.size() >= 30, "villages are common (%d in %d regions)" % [villages.size(), int(area_regions)])
	# No location on an extra city's land.
	for cp in cities.slice(0, 3):
		var rect: Rect2i = cp["rect"]
		var r0 := g.pois.region_of(rect.position)
		var r1 := g.pois.region_of(rect.end)
		for ry in range(r0.y, r1.y + 1):
			for rx in range(r0.x, r1.x + 1):
				_check(g.pois._near_city(Vector2i(rx, ry)), "region %s under city %s holds no location" % [Vector2i(rx, ry), cp["name"]])


## Each kind stands on the land it is named for.
func sites_match_kind() -> void:
	var g := _gen()
	var kinds: Dictionary = (WorldSites.data()["villages"] as Dictionary)["kinds"]
	var seen := {}
	for v in _planned_villages(g):
		var kind := String(v["kind"])
		seen[kind] = int(seen.get(kind, 0)) + 1
		var land := g.sites.village_land(v["center"])
		if bool(v["extra"]):
			_check(bool(land["centre_land"]), "extra village %s stands on land" % v["center"])
		elif not bool(land["centre_land"]):
			continue  # (an old village on a pond keeps its spot; it is a crossroads village)
		if kind != "crossroads":
			_check(WorldSites.kind_fits(kind, kinds[kind], land), "%s village at %s fits its land %s" % [kind, v["center"], land])
		match kind:
			"fishing": _check(float(land["water"]) >= 0.18, "fishing village %s has water by it (%.2f)" % [v["center"], land["water"]])
			"mining": _check(float(land["rock"]) > 0.0 or float(land["hills"]) >= 0.5, "mining village %s is by the mountains" % v["center"])
			"farming": _check(float(land["rock"]) == 0.0 and ["grassland", "meadow"].has(land["biome"]), "farming village %s is on open farmland" % v["center"])
	for k in ["fishing", "farming", "crossroads"]:
		_check(int(seen.get(k, 0)) > 0, "some %s villages (%s)" % [k, seen])
	# Mining villages need mountains: look further out if none turned up.
	if int(seen.get("mining", 0)) == 0:
		var found := false
		for ry in range(-30, 30, 3):
			for rx in range(-30, 30, 3):
				var c := Vector2i(rx, ry) * 96 + Vector2i(48, 48)
				if g.sites.village_kind(c) == "mining":
					found = true
		_check(found, "mining villages exist somewhere near the mountains")
	# The kind's buildings are there (a few villages laid out).
	var laid := 0
	for v in _planned_villages(g):
		if laid >= 3 or v["kind"] == "farming":
			continue
		var p := g.pois.poi_in_region(v["region"])
		if p.is_empty():
			continue
		laid += 1
		_check(p["village_kind"] == v["kind"], "the village laid out at %s is %s" % [v["center"], v["kind"]])
		var t: SettlementTown = p["town"]
		var have := 0
		var want: Array = (kinds[v["kind"]] as Dictionary).get("extra", [])
		for type in want:
			if t.layout.count_type(String(type)) > 0:
				have += 1
		_check(want.is_empty() or have > 0, "%s village %s has its own buildings (%d of %s)" % [v["kind"], p["name"], have, want])
		_check(t.layout.count_type("tavern") > 0, "%s still has its tavern" % p["name"])
	# Cities: every plan's site passes the score it was chosen by, and its kind fits.
	var cc := WorldSites.data()["cities"] as Dictionary
	for cp in g.sites.city_plans_in(AREA):
		var s := g.sites.score_city(cp["center"])
		_check(bool(s["ok"]), "city %s stands on good land %s" % [cp["name"], s])
		match String(cp["kind"]):
			"port": _check(float(s["water"]) >= float(cc["port_water"]), "port %s is by the water" % cp["name"])
			"mining": _check(float(s["rock"]) >= float(cc["mining_rock"]), "mining city %s is by the mountains" % cp["name"])


## The home city is where it always was: its site is the same with or without the placement.
func home_unchanged() -> void:
	var g := _gen()
	var t := g.town
	_check(t.clearing == Rect2i(-120, -120, 240, 240), "the home city's land is round the origin (%s)" % t.clearing)
	var data := GameData.load_json(Settlement.LAYOUT_DATA_PATH)
	var size := SettlementLayout.site_size_for("city", data)
	var with := SiteSampler.sample(g, -size / 2, size)
	var keep := g.sites
	g.sites = null
	var without := SiteSampler.sample(g, -size / 2, size)
	g.sites = keep
	_check(with.height == without.height and with.water == without.water and with.rock == without.rock, "the home city's site does not change with extra cities")
	_check(g.sites.city_plans_in(Rect2i(-800, -800, 1600, 1600)).is_empty(), "no extra city near the home city")
	_check(g.sites.dry_weight(Vector2i(300, 0)) == 0.0, "no extra dry core near the home city")
	# The regions' own dice are kept: every non-empty roll near home generates that type.
	for ry in range(-3, 4):
		for rx in range(-3, 4):
			var r := Vector2i(rx, ry)
			var ro := g.pois.rolled(r)
			var p := g.pois.poi_in_region(r)
			if not p.is_empty() and not bool(p.get("extra", false)):
				_check(p["type"] == ro["type"] or r == g.pois.beginner_region(), "region %s keeps its %s" % [r, ro["type"]])


## Placement adds little to startup and lays out no extra city there.
func startup_budget() -> void:
	SettlementTown._home_cache.clear()
	var t0 := Time.get_ticks_msec()
	var g := WorldGenerator.new(SEED + 4, _cfg())
	var gen_ms := Time.get_ticks_msec() - t0
	t0 = Time.get_ticks_usec()
	for ry in range(-5, 6):
		for rx in range(-5, 6):
			g.pois.rolled(Vector2i(rx, ry))
			g.pois._extra_village_site(Vector2i(rx, ry))
	var plan_ms := (Time.get_ticks_usec() - t0) / 1000.0
	_check(plan_ms < 600.0, "planning villages round the start takes %.0f ms (< 600)" % plan_ms)
	t0 = Time.get_ticks_usec()
	g.sites.city_plans_in(Rect2i(-1500, -1500, 3000, 3000))
	var city_ms := (Time.get_ticks_usec() - t0) / 1000.0
	_check(city_ms < 800.0, "planning the cities round the start takes %.0f ms (< 800)" % city_ms)
	for y in range(-60, 60, 3):
		for x in range(-60, 60, 3):
			g.tile_at(Vector2i(x, y))
	_check(g.pois.built_cities().is_empty(), "no extra city is laid out at the start")
	_check(gen_ms < 15000, "a new world takes %d ms (< 15 s; mostly the home city)" % gen_ms)


## find_service sends the hero to the nearest city: an extra city when it is nearer than home.
func nearest_city_service() -> void:
	var g := _gen()
	var plans := g.sites.cities_near(Vector2i.ZERO, 2600)
	_check(not plans.is_empty(), "an extra city within 2600 tiles of seed %d's origin" % SEED)
	if plans.is_empty():
		return
	var plan: Dictionary = plans[0]
	var rect: Rect2i = plan["rect"]
	# Just outside the city's land, on the side away from home.
	var away := Vector2(plan["center"] as Vector2i).normalized()
	var from := Vector2i((Vector2(plan["center"] as Vector2i) + away * (rect.size.x * 0.5 + 30)).round())
	var towns := SettlementTown.cities_by_distance(g, from)
	_check(towns.size() >= 2 and towns[0] != g.town and towns[-1] == g.town, "the extra city comes first, home last")
	var b := SettlementTown.find_service(g, "bank", from, {"open_now": false})
	_check(not b.is_empty() and rect.has_point(b["door_front"]), "the bank found from %s is in %s (%s)" % [from, plan["name"], b.get("door_front")])
	var p := g.pois.poi_at(plan["center"])
	_check(p.get("type", "") == "city" and p["town"] == towns[0], "the city is a location at its centre")
	_check(g.is_safe(plan["center"]), "an extra city is safe ground")
	# Its tiles come from its layout, and its edge fades into the land.
	var t: SettlementTown = p["town"]
	var b0: Dictionary = t.buildings[0]
	_check(g.tile_at((b0["rect"] as Rect2i).position) == t.tile_kind((b0["rect"] as Rect2i).position), "the world shows the city's buildings")
	_check(t.layout.count_type("tavern") > 0 and t.has_service("bank"), "the extra city has its market (%s)" % [t.layout.problems])
	# From home, home.
	var hb := SettlementTown.find_service(g, "bank", g.town.spawn_cell, {"open_now": false})
	_check(not hb.is_empty() and g.town.contains(hb["door_front"]), "from the home city, its own bank")


## An extra city streams through PoiManager like the home city: its own streamer while any of its
## chunks is loaded, everything freed when the hero walks away.
func city_streams() -> void:
	var g := _gen()
	var plans := g.sites.cities_near(Vector2i.ZERO, 2600)
	if plans.is_empty():
		_check(false, "no extra city to stream")
		return
	var plan: Dictionary = plans[0]
	var t: SettlementTown = g.pois.city_poi(plan)["town"]
	var world: WorldMap = runner.call("_make_world", g)
	var pm := PoiManager.new()
	(runner.get("root") as Node).add_child(pm)
	pm.setup(world, null)
	world.update_around(t.spawn_cell)
	var streamers := pm.get_children().filter(func(n: Node) -> bool: return n is SettlementStreamer)
	_check(streamers.size() == 1, "one streamer for the city (%d)" % streamers.size())
	if streamers.size() == 1:
		var st: SettlementStreamer = streamers[0]
		_check(st.secondary and st.town == t, "it streams %s" % plan["name"])
		st.flush()
		var built := world.get_children().filter(func(n: Node) -> bool: return n is Building).size()
		_check(built >= 10 and st.live_count() > 0, "the city's buildings round its spawn are made (%d)" % built)
	world.update_around(t.spawn_cell + Vector2i(900, 0))
	var left := pm.get_children().filter(func(n: Node) -> bool: return n is SettlementStreamer and not n.is_queued_for_deletion()).size()
	_check(left == 0, "the streamer goes when the city's chunks unload (%d left)" % left)
	pm.free()
	world.free()
