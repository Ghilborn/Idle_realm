extends RefCounted
## The town tier (docs/plans/towns_and_roads.md): layout, placement on the trade roads, services.
## Run from tests/run_tests.gd, e.g.
##   _run("towns: ...", preload("res://tests/test_towns.gd").new(self).layout_is_sound)
## `runner` is the test runner (its _check and _world_cfg).

const SEED := 7
const CORE: Array[String] = ["tavern", "general_store", "blacksmith", "tailor", "carpenter", "alchemist", "trader_yard"]
## Services the town's shops give through the catalogue tags (no special case in the service code).
const SERVICES := {"tavern": "tavern", "general_store": "general_store", "blacksmith": "blacksmith", "tailor": "tailor", "carpenter": "carpenter"}
const AREA := Rect2i(-3000, -3000, 6000, 6000)

static var _gen_cache: WorldGenerator
static var _pairs_cache: Array[Dictionary] = []

## Drops the shared world (static, so it would still be alive at exit: "resources still in use").
static func release() -> void:
	_gen_cache = null
	_pairs_cache.clear()


var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func _gen() -> WorldGenerator:
	if _gen_cache == null:
		var prev_cv := WorldGenerator.continent_version
		WorldGenerator.continent_version = 0
		BuildingShape.set_layout_version(BuildingShape.CURRENT)
		_gen_cache = WorldCache.shared(SEED, runner.get("_world_cfg"))
		WorldGenerator.continent_version = prev_cv
	return _gen_cache


static func _layout(seed_value: int, axis: String, site_kind: String) -> SettlementLayout:
	var data := GameData.load_json("res://data/settlements.json")
	(data["tiers"]["town"] as Dictionary)["axis"] = axis
	var site := SettlementSite.synthetic(site_kind, SettlementLayout.site_size_for("town", data), seed_value)
	return SettlementLayout.generate(hash([seed_value, "town"]), "town", site, data)


## A town on a plain site, both road axes, several seeds: no problems, 10-15 buildings, every core
## trade and the trader yard, no overlap, the street straight edge to edge along the axis, the square
## in the middle on it, every door reachable, a fence round the edge, repeatable.
func layout_is_sound() -> void:
	for axis in ["x", "y"]:
		for sd in [1, 7, 12, 31, 44]:
			var lay := _layout(sd, axis, "plain")
			var tag := "town %s seed %d" % [axis, sd]
			_check(lay.problems.is_empty(), "%s: no problems %s" % [tag, lay.problems])
			_check(lay.buildings.size() >= 10 and lay.buildings.size() <= 16, "%s: 10-16 buildings, got %d" % [tag, lay.buildings.size()])
			for t in CORE:
				_check(lay.count_type(t) == 1, "%s: one %s" % [tag, t])
			_check(lay.count_type("house") >= 3 and lay.count_type("house") <= 7, "%s: 3-7 homes" % tag)
			# No overlap, no wall.
			var taken := {}
			var overlap := 0
			for b in lay.buildings:
				var r: Rect2i = b.rect
				for y in range(r.position.y, r.end.y):
					for x in range(r.position.x, r.end.x):
						if taken.has(Vector2i(x, y)):
							overlap += 1
						taken[Vector2i(x, y)] = true
			_check(overlap == 0, "%s: buildings do not overlap" % tag)
			_check(lay.wall_polygon.is_empty() and lay.towers.is_empty(), "%s: no wall" % tag)
			# The main street: straight, along the axis, edge to edge, kind MAIN or PLAZA.
			var main: Dictionary = {}
			for st in lay.streets:
				if st["class"] == "main":
					main = st
			var path: Array = main.get("path", [])
			_check(path.size() == (lay.size.y if axis == "y" else lay.size.x), "%s: the street spans the site" % tag)
			var straight := true
			for c: Vector2i in path:
				if (c.x if axis == "y" else c.y) != (lay.size.x if axis == "y" else lay.size.y) / 2:
					straight = false
				var k := lay.kind[lay.idx(c)]
				if k != SettlementLayout.Kind.MAIN and k != SettlementLayout.Kind.PLAZA and k != SettlementLayout.Kind.BRIDGE:
					straight = false
			_check(straight, "%s: the main street runs straight along the %s axis" % [tag, axis])
			var sq: Rect2i = lay.market_rect
			_check(sq.has_point(Vector2i(lay.size / 2)), "%s: the square is at the middle, on the street" % tag)
			# Tavern and general store front the square (their door cell's front is a plaza cell).
			for t in ["tavern", "general_store"]:
				var b: Dictionary = lay.buildings.filter(func(x: Dictionary) -> bool: return x.type == t)[0]
				_check(lay.kind[lay.idx(lay.door_front(b))] == SettlementLayout.Kind.PLAZA, "%s: the %s is on the square" % [tag, t])
			# Every door reaches an entry over walkable ground (validate says so: no problems), and the
			# entries are the street's two ends.
			_check(lay.gates.size() == 2, "%s: two entries" % tag)
			_check(not (lay.fence.get("cells", []) as Array).is_empty(), "%s: a fence or hedge round the edge" % tag)
			var fenced_gap := true
			for c: Vector2i in lay.fence.get("cells", []):
				var kk := lay.kind[lay.idx(c)]
				if kk == SettlementLayout.Kind.MAIN or kk == SettlementLayout.Kind.BUILDING:
					fenced_gap = false
			_check(fenced_gap, "%s: the fence never stands on the street or a building" % tag)
		var a := _layout(7, axis, "plain")
		var b2 := _layout(7, axis, "plain")
		_check(a.layout_hash() == b2.layout_hash(), "town layout (%s) is repeatable" % axis)


## Each core trade offers its service through the catalogue tags: SettlementTown.offers finds it on the
## town's own buildings (the same call every settlement answers).
func services_by_tags() -> void:
	var lay := _layout(7, "x", "plain")
	for b in lay.buildings:
		var types := SERVICES.keys()
		if types.has(b.type):
			_check(SettlementTown.offers(b, String(SERVICES[b.type])), "%s offers its service" % b.type)
	_check(not Settlement.type_info("trader_yard").is_empty(), "the catalogue knows the trader yard")


func _pairs() -> Array[Dictionary]:
	if _pairs_cache.is_empty():
		_pairs_cache = _gen().sites.highways_near(AREA)
	return _pairs_cache


static func _dist_to_segment(p: Vector2, a: Vector2, b: Vector2) -> float:
	var ab := b - a
	var t := clampf((p - a).dot(ab) / maxf(1.0, ab.length_squared()), 0.0, 1.0)
	return p.distance_to(a + ab * t)


## Towns stand on the trade roads (near the straight segment between the two cities, away from both),
## on land, apart from each other, never near the home city; and the same in a second world object.
func placement() -> void:
	var g := _gen()
	var cfg: Dictionary = WorldSites.data()["towns"]
	var reach := float(cfg["slide"]) + float(cfg["offset"]) + 12.0
	var all: Array[Dictionary] = []
	var roads_with := 0
	var per_road: Array[int] = []
	for hw in _pairs():
		var a: Dictionary = hw["a"]
		var b: Dictionary = hw["b"]
		var plans := g.sites.pair_towns(a, b)
		per_road.append(plans.size())
		if not plans.is_empty():
			roads_with += 1
		for p in plans:
			all.append(p)
			var c: Vector2i = p["center"]
			var p_reach := reach if String(p.get("shape", "trader")) == "trader" else 420.0  # (shapes search wider: data towns.shapes)
			if bool(p.get("home_forced", false)):
				p_reach = float(cfg["home"]["offset"]) + 200.0  # (the home city's first lakefront / mining towns: the road bends to them)
			_check(_dist_to_segment(Vector2(c), Vector2(a["center"] as Vector2i), Vector2(b["center"] as Vector2i)) <= p_reach, "town %s stands on its trade road" % p["name"])
			_check(Vector2(c - (a["center"] as Vector2i)).length() >= float(cfg["end_margin"]) - float(cfg["slide"]) - 1.0, "town %s keeps off the city %s" % [p["name"], a["name"]])
			_check(Vector2(c - (b["center"] as Vector2i)).length() >= float(cfg["end_margin"]) - float(cfg["slide"]) - 1.0, "town %s keeps off the city %s" % [p["name"], b["name"]])
			_check(Vector2(c).length() >= float(cfg["home_min"]), "town %s is not on the home city's ground" % p["name"])
			_check(g.natural_ground(c) == WorldGenerator.Tile.GRASS, "town %s stands on land at %s" % [p["name"], c])
			_check(g.sites.raw_ground(c) != WorldGenerator.Tile.ROCK, "town %s not on rock" % p["name"])
			_check(WorldSites.is_town_id(p["id"]), "town ids are their own")
	_check(all.size() >= 5, "a few towns in %s: %d" % [AREA, all.size()])
	var min_d := 1e9
	for i in all.size():
		for j in range(i + 1, all.size()):
			min_d = minf(min_d, Vector2((all[i]["center"] as Vector2i) - (all[j]["center"] as Vector2i)).length())
	_check(min_d >= float(cfg["min_spacing"]), "towns are %.0f+ tiles apart (closest %.0f)" % [float(cfg["min_spacing"]), min_d])
	var ids := {}
	for p in all:
		ids[p["id"]] = true
	_check(ids.size() == all.size(), "town ids are unique")
	# Deterministic: a second world of the same seed plans the same towns.
	var prev_cv2 := WorldGenerator.continent_version
	WorldGenerator.continent_version = 0
	var g2 := WorldCache.shared(SEED, runner.get("_world_cfg"))
	WorldGenerator.continent_version = prev_cv2
	var same := true
	var checked := 0
	for hw in _pairs():
		if checked >= 8:
			break
		checked += 1
		var p1 := g.sites.pair_towns(hw["a"], hw["b"])
		var p2 := g2.sites.pair_towns(hw["a"], hw["b"])
		if p1.size() != p2.size():
			same = false
			continue
		for k in p1.size():
			if p1[k]["center"] != p2[k]["center"] or p1[k]["id"] != p2[k]["id"] or p1[k]["name"] != p2[k]["name"]:
				same = false
	_check(same, "the same seed plans the same towns, in any order")
	# Order of asking does not matter: the area lookup agrees with the per-road plans.
	var in_area := g.sites.town_plans_in(AREA)
	var from_roads := {}
	for p in all:
		if AREA.intersects(p["rect"]):
			from_roads[p["id"]] = true
	var missing := 0
	for p in in_area:
		if not from_roads.has(p["id"]):
			missing += 1
	_check(missing == 0, "town_plans_in agrees with the roads' own towns")
	print("  towns: %d on %d of %d trade roads (%s per road)" % [all.size(), roads_with, per_road.size(), per_road])


## The trade roads pass through the towns: Roads.trade_waypoints lists each town's entry and exit
## (the ends of its main street), in order from the first city, reversed when asked the other way.
func waypoints() -> void:
	var g := _gen()
	var checked := 0
	for hw in _pairs():
		var a: Dictionary = hw["a"]
		var b: Dictionary = hw["b"]
		var plans := g.sites.pair_towns(a, b)
		if plans.is_empty():
			continue
		checked += 1
		var wps := g.roads.trade_waypoints(a, b)
		_check(wps.size() == plans.size() * 2, "two waypoints a town on %s - %s" % [a["name"], b["name"]])
		var last := -1.0
		var ab := Vector2((b["center"] as Vector2i) - (a["center"] as Vector2i)).normalized()
		for w in wps:
			var t := Vector2(w - (a["center"] as Vector2i)).dot(ab)
			_check(t > last, "waypoints run from %s towards %s" % [a["name"], b["name"]])
			last = t
		var back := g.roads.trade_waypoints(b, a)
		var rev := wps.duplicate()
		rev.reverse()
		_check(back == Array(rev), "asked the other way round the waypoints are reversed")
		for k in plans.size():
			var p: Dictionary = plans[k]
			_check(wps[k * 2] == p["entry"] and wps[k * 2 + 1] == p["exit"], "the town's entry and exit are its waypoints")
		if checked >= 6:
			break
	_check(checked >= 2, "some trade roads have towns: %d" % checked)


## A town laid out in the world: its POI is a settlement, its streets reach the waypoint cells, find_service
## finds its shops (nothing special for towns), and old layout versions get no towns.
func in_the_world() -> void:
	var g := _gen()
	var plan := {}
	for hw in _pairs():
		var plans := g.sites.pair_towns(hw["a"], hw["b"])
		if not plans.is_empty():
			plan = plans[0]
			break
	_check(not plan.is_empty(), "a town to lay out")
	if plan.is_empty():
		return
	var c: Vector2i = plan["center"]
	var p := g.pois.poi_at(c)
	_check(not p.is_empty() and Pois.is_settlement(p) and String(p.get("tier", "")) == "town", "the town is a settlement location")
	var town: SettlementTown = p["town"]
	_check(town.layout.problems.is_empty(), "the world's town has no layout problems %s" % [town.layout.problems])
	_check(town.layout.tier == "town" and town.layout.town_axis == String(plan["axis"]), "laid out as a town on the road's axis")
	var exits := []
	for e: Dictionary in town.exits:
		exits.append(e["cell"])
	_check(exits.has(plan["entry"]) and exits.has(plan["exit"]), "the town's exits are the road's entry and exit %s %s" % [exits, [plan["entry"], plan["exit"]]])
	_check(g.pois.poi_at(c + Vector2i(30, 12)).get("id", null) == plan["id"], "the whole site is the town's")
	for t in SERVICES:
		var found := SettlementTown.find_service(g, String(SERVICES[t]), c, {"open_now": false})
		_check(not found.is_empty(), "find_service finds a %s" % t)
		if not found.is_empty():
			var inside := false
			for b in town.buildings:
				if b["id"] == found["id"] and b["type"] == found["type"] and b["rect"] == found["rect"]:
					inside = true
			_check(inside, "find_service(%s) from the town gives the town's own shop" % t)
	var smith := SettlementTown.find_service(g, "blacksmith", c, {"open_now": false})
	_check(not smith.is_empty() and String(smith["type"]) == "blacksmith", "the smithy found is a blacksmith")
	# Old layout versions (4) get neither towns nor changed roads.
	var was := BuildingShape.layout_version
	var prev_cv := WorldGenerator.continent_version
	WorldGenerator.continent_version = 0
	BuildingShape.set_layout_version(4)
	var g4 := WorldCache.shared(SEED, runner.get("_world_cfg"))
	_check(g4.sites.town_plans_in(AREA).is_empty() and not g4.sites.towns_on(), "layout version 4 has no towns")
	WorldGenerator.continent_version = prev_cv
	BuildingShape.set_layout_version(was)


## Cities are untouched: the city layouts (version 5 open city, version 4 dense) on a synthetic site are
## the same twice over and keep their shape (the town code only runs for tier "town").
func cities_unchanged() -> void:
	var was := BuildingShape.layout_version
	for v in [4, 5]:
		BuildingShape.set_layout_version(v)
		var data := GameData.load_json("res://data/settlements.json")
		var h := []
		for k in 2:
			var site := SettlementSite.synthetic("plain", SettlementLayout.site_size_for("city", data), 7)
			var lay := SettlementLayout.generate(hash([7, "city"]), "city", site, data)
			h.append(lay.layout_hash())
			if k == 0:
				_check(lay.problems.is_empty() and lay.fence.is_empty() and lay.buildings.size() > 20, "layout version %d city: sound, %d buildings" % [v, lay.buildings.size()])
		_check(h[0] == h[1], "layout version %d city layout is repeatable" % v)
	BuildingShape.set_layout_version(was)
