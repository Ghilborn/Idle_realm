extends RefCounted
## City kinds and highways (roadmap D1). Run from tests/run_tests.gd, e.g.
##   _run("city kinds: ...", preload("res://tests/test_city_kinds.gd").new(self).kinds_shape_layout)
## `runner` is the test runner (its _check and _world_cfg). Layouts here are synthetic sites (fast);
## nothing lays out a real extra city except the highway stretch inside the home city.

const SEED := 7
const HIGHWAY_SEED := 8
const AREA := Rect2i(-6000, -6000, 12000, 12000)

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func _gen() -> WorldGenerator:
	var prev_cv := WorldGenerator.continent_version
	WorldGenerator.continent_version = 0
	var g := WorldCache.shared(SEED, runner.get("_world_cfg"))
	WorldGenerator.continent_version = prev_cv
	return g


static func _layout(seed_value: int, site_kind: String, kind: String) -> SettlementLayout:
	var data := GameData.load_json("res://data/settlements.json")
	var over := (WorldSites.data()["cities"]["kinds"] as Dictionary).get(kind, {}) as Dictionary
	if not over.is_empty():
		data = WorldSites.apply_kind(data, over)
	var site := SettlementSite.synthetic(site_kind, SettlementLayout.site_size_for("city", data), seed_value)
	return SettlementLayout.generate(hash([seed_value, "city"]), "city", site, data)


static func _district_cells(lay: SettlementLayout, dtype: String) -> int:
	var n := 0
	for d in lay.districts:
		if d.type == dtype:
			n += int(d.cells)
	return n


static func _count(lay: SettlementLayout, types: Array) -> int:
	var n := 0
	for t: String in types:
		n += lay.count_type(t)
	return n


## Each kind's own buildings: more of them than the plain layout on the same site, no problems.
func kinds_shape_layout() -> void:
	var was := BuildingShape.layout_version
	BuildingShape.set_layout_version(BuildingShape.CURRENT)
	var dock_types := ["warehouse", "shipwright", "fishmonger"]
	var mine_types := ["smelter", "storehouse", "miners_hut"]
	var gain := [0, 0, 0]  # dock / mine / shop buildings gained over the plain layouts, all seeds
	for sd in [7, 12, 31]:
		var plain := _layout(sd, "coast", "")
		var port := _layout(sd, "coast", "port")
		var mining := _layout(sd, "mountain", "mining")
		var mining_plain := _layout(sd, "mountain", "")
		var market := _layout(sd, "plain", "market")
		var market_plain := _layout(sd, "plain", "")
		for pair in [[port, plain], [mining, mining_plain], [market, market_plain]]:
			var lay: SettlementLayout = pair[0]
			_check(lay.problems.size() <= (pair[1] as SettlementLayout).problems.size(), "seed %d: a kind city has no more problems than the plain one: %s" % [sd, lay.problems])
		_check(market.market_rect.get_area() > market_plain.market_rect.get_area(), "seed %d: a market city has a bigger market square" % sd)
		gain[0] += _count(port, dock_types) - _count(plain, dock_types)
		gain[1] += _count(mining, mine_types) - _count(mining_plain, mine_types)
		gain[2] += _district_cells(market, "market") - _district_cells(market_plain, "market")
		_check(mining.layout_hash() != mining_plain.layout_hash(), "seed %d: the kind changes the layout" % sd)
	# (Open cities, layout version 5: every trade exists once whatever the kind, so the kinds gain no
	# extra dock or mine buildings; they gain the district land, and keep their own types.)
	var open := BuildingShape.layout_version >= 5
	_check(gain[2] > 0 and (open or (gain[0] > 0 and gain[1] > 0)), "over all seeds the kinds gain dock, mine and market-district land: %s" % [gain])
	BuildingShape.set_layout_version(was)


## Kinds follow the land (port by water, mining by rock or hills, else market), as the plans say.
func kind_from_land() -> void:
	var g := _gen()
	_check(g.sites.kind_of(0.3, 0.0, 0.0) == "port", "water makes a port")
	_check(g.sites.kind_of(0.0, 0.1, 0.0) == "mining", "rock makes a mining city")
	_check(g.sites.kind_of(0.0, 0.0, 0.8) == "mining", "hills make a mining city")
	_check(g.sites.kind_of(0.3, 0.1, 0.0) == "port", "water wins over rock")
	_check(g.sites.kind_of(0.05, 0.01, 0.05) == "market", "otherwise a market city")
	var cfg: Dictionary = WorldSites.data()["cities"]
	var pw := float(cfg["port_water"])
	var mr := float(cfg["mining_rock"])
	var mh := float(cfg["mining_hills"])
	var plans := g.sites.city_plans_in(AREA)
	var kinds := {}
	for p in plans:
		kinds[p["kind"]] = true
		var s := g.sites.score_city(p["center"])
		_check(s["kind"] == p["kind"], "plan kind matches the land at %s" % p["center"])
		if p["kind"] == "port":
			_check(float(s["water"]) >= pw, "a port has water (%.2f)" % float(s["water"]))
		elif p["kind"] == "mining":
			_check(float(s["rock"]) >= mr or float(s["hills"]) >= mh, "a mining city has rock or hills")
		else:
			_check(float(s["water"]) < pw and float(s["rock"]) < mr and float(s["hills"]) < mh, "a market city has none of them")
	_check(plans.size() >= 4, "enough cities for the check: %d" % plans.size())
	_check(kinds.size() >= 2, "more than one kind of city in 12000 tiles: %s" % [kinds.keys()])


## apply_kind leaves the base data alone and merges what the kind gives; every building it names exists.
func apply_kind_merges() -> void:
	var base := GameData.load_json("res://data/settlements.json")
	var before := JSON.stringify(base)
	var kinds: Dictionary = WorldSites.data()["cities"]["kinds"]
	var out := WorldSites.apply_kind(base, kinds["port"])
	_check(JSON.stringify(base) == before, "the base data is not changed")
	_check(int(out["tiers"]["city"]["districts"]["docks"]) == 3, "docks count is overridden")
	_check(int(out["tiers"]["city"]["districts"]["castle"]) == 2, "other district counts stay")
	_check((out["districts"]["docks"]["types"] as Dictionary).has("cooper"), "docks types replaced")
	_check(not (out["districts"]["docks"]["types"] as Dictionary).has("shop"), "docks types are exactly the kind's")
	_check((out["required"]["docks"] as Array).size() == (kinds["port"]["required"]["docks"] as Array).size(), "required list replaced")
	_check((out["required"]["market"] as Array).size() == (base["required"]["market"] as Array).size(), "other required lists stay")
	for k: String in kinds:
		var o: Dictionary = kinds[k]
		for dtype: String in o.get("required", {}):
			for t: String in o["required"][dtype]:
				_check((base["building_types"] as Dictionary).has(t), "%s requires known building type %s" % [k, t])
		for dtype: String in o.get("districts", {}):
			for t: String in (o["districts"][dtype].get("types", {}) as Dictionary):
				_check((base["building_types"] as Dictionary).has(t), "%s district %s uses known building type %s" % [k, dtype, t])


## Old layout versions keep their cities and roads: no kind overrides, no highways; the home city
## is the same at every version.
func old_versions_unchanged() -> void:
	var was := BuildingShape.layout_version
	for v in [1, 2, 3]:
		BuildingShape.set_layout_version(v)
		for k in ["port", "mining", "market"]:
			_check(WorldSites.kind_overrides(k).is_empty(), "version %d: no overrides for %s" % [v, k])
		var g := _gen()
		_check(not g.sites.highways_on(), "version %d: no highways" % v)
		_check(g.sites.highways_near(Rect2i(-1500, -1500, 3000, 3000)).is_empty(), "version %d: no highway pairs" % v)
	BuildingShape.set_layout_version(3)
	var g3 := _gen()
	g3.tile_at(Vector2i(g3.town.clearing.end.x + 20, 0))
	_check(not g3.roads.links.any(func(l: Dictionary) -> bool: return l["kind"] == "highway"), "no highway link at layout version 3")
	var h3 := SettlementTown.home(g3).layout.layout_hash()
	BuildingShape.set_layout_version(4)
	_check(not WorldSites.kind_overrides("port").is_empty(), "version 4 has overrides")
	var g4 := _gen()
	_check(g4.sites.highways_on(), "version 4 has highways")
	_check(SettlementTown.home(g4).layout.layout_hash() == h3, "the home city is the same at version 3 and 4")
	BuildingShape.set_layout_version(BuildingShape.CURRENT)
	_check(not WorldSites.kind_overrides("port").is_empty() and _gen().sites.highways_on(), "the current version has overrides and highways")
	BuildingShape.set_layout_version(was)


## Highways: planned from plans alone (symmetric, sparse, each listed once); a wide road leaves the
## home city's site; the cells do not depend on the order places were visited.
func highways_join_cities() -> void:
	var was := BuildingShape.layout_version
	BuildingShape.set_layout_version(BuildingShape.CURRENT)
	var g := WorldCache.shared(HIGHWAY_SEED, runner.get("_world_cfg"))  # (seed 7's mountain ranges leave no city near home)
	var max_d := float(g.sites.highway_reach())
	var pairs := g.sites.highways_near(Rect2i(-1500, -1500, 3000, 3000))
	_check(not pairs.is_empty(), "there are highways round the home city (%d)" % pairs.size())
	var keys := {}
	for hw in pairs:
		var d := Vector2((hw["a"]["center"] as Vector2i) - (hw["b"]["center"] as Vector2i)).length()
		_check(d <= max_d, "a highway is at most %d tiles (%.0f)" % [int(max_d), d])
		_check(g.sites.highway_linked(hw["b"], hw["a"]), "highways are symmetric")
		_check(not keys.has(hw["key"]), "each highway is listed once")
		keys[hw["key"]] = true
	var home_pairs := pairs.filter(func(hw: Dictionary) -> bool: return hw["a"]["id"] == WorldSites.HOME_ID or hw["b"]["id"] == WorldSites.HOME_ID)
	_check(not home_pairs.is_empty(), "the home city has a highway")
	if home_pairs.is_empty():
		BuildingShape.set_layout_version(was)
		return
	var hw: Dictionary = home_pairs[0]
	var other: Dictionary = hw["b"] if hw["a"]["id"] == WorldSites.HOME_ID else hw["a"]
	var from := WorldSites.site_edge(g.sites.home_node(), other["center"])
	var near := Rect2i(from - Vector2i(160, 160), Vector2i(320, 320))
	g.tile_at(from)  # routes the links round it
	var cells := g.roads.cells_in(near)
	_check(cells.size() > 300, "highway cells leave the home city: %d" % cells.size())
	var wide := 0
	for c in cells:
		if g.roads.width_at(c) >= int(g.sites.highway_cfg().get("width", 3)):
			wide += 1
	_check(wide > 100, "the highway is wide (%d cells)" % wide)
	_check(g.roads.links.any(func(l: Dictionary) -> bool: return l["kind"] == "highway"), "a highway link is recorded")
	for c in cells.slice(0, 200):
		_check(g.tile_at(c) == WorldGenerator.Tile.ROAD or not g.roads.is_road(c), "road cell %s is a road tile (tile %d, home kind %d, plant %d)" % [c, g.tile_at(c), g.town.kind_at(c), g.town.plant_at(c)])
	var g2 := WorldCache.shared(HIGHWAY_SEED, runner.get("_world_cfg"))
	g2.tile_at(Vector2i(300, -200))
	g2.tile_at(from)
	_check(g2.roads.cells_in(near).size() == cells.size(), "highway cells do not depend on visiting order (%d vs %d)" % [g2.roads.cells_in(near).size(), cells.size()])
	BuildingShape.set_layout_version(was)
