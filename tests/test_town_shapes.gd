extends RefCounted
## Town shapes (towns v2, docs/plans/towns_and_roads.md): layouts per shape, and the shape chosen from the site.
## Registered in tests/run_tests.gd ("towns: shapes ...").

## World seed 9 has all five special shapes within 5000 tiles of the origin (tools/list_towns.gd).
const SEED := 9
const K := SettlementLayout.Kind

static var _gen_cache: WorldGenerator

## Drops the shared world (static, so it would still be alive at exit: "resources still in use").
static func release() -> void:
	_gen_cache = null


var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func _gen() -> WorldGenerator:
	if _gen_cache == null:
		BuildingShape.set_layout_version(BuildingShape.CURRENT)
		_gen_cache = WorldGenerator.new(SEED, runner.get("_world_cfg"))
	return _gen_cache


## A layout of `shape` on a synthetic site (junction shapes: plain; lakefront: the coast, sea to the east;
## mining: the mountain, rock to the north).
static func layout(seed_value: int, shape: String, axis: String, side: int, fwd: int) -> SettlementLayout:
	var site_kind := "plain"
	if shape == "lakefront":
		site_kind = "coast"
	elif shape == "mining":
		site_kind = "mountain"
	var data := SettlementLayout.town_data(GameData.load_json("res://data/settlements.json"), {"axis": axis, "shape": shape, "side": side, "fwd": fwd})
	var site := SettlementSite.synthetic(site_kind, SettlementLayout.site_size_for("town", data), seed_value)
	return SettlementLayout.generate(hash([seed_value, "town", shape]), "town", site, data)


## (shape, axis, side, fwd) combinations that suit the synthetic sites.
static func cases() -> Array[Array]:
	return [
		["crossroads", "x", 1, 1], ["crossroads", "y", 1, 1],
		["tjunction", "x", 1, 1], ["tjunction", "y", -1, -1], ["yjunction", "x", -1, 1], ["yjunction", "y", 1, -1],
		["lakefront", "y", 1, 1], ["mining", "x", -1, 1],
	]


## Every shape, several seeds: no problems, no overlap, a tavern, the right number of entries, the shape's own
## features (jetty and quay trades, mine entrance with spoil heap and ore yard), every door reachable, repeatable.
func layouts_are_sound() -> void:
	for cs: Array in cases():
		for sd in [1, 7, 12, 31]:
			var shape: String = cs[0]
			var lay := layout(sd, shape, cs[1], cs[2], cs[3])
			var tag := "%s %s side %d seed %d" % [shape, cs[1], cs[2], sd]
			_check(lay.problems.is_empty(), "%s: no problems %s" % [tag, lay.problems])
			_check(lay.town_shape == shape, "%s: the layout knows its shape" % tag)
			_check(lay.count_type("tavern") == 1 and lay.count_type("general_store") == 1, "%s: tavern and general store" % tag)
			_check(lay.buildings.size() >= 9 and lay.buildings.size() <= 20, "%s: 9-20 buildings, got %d" % [tag, lay.buildings.size()])
			_check(lay.wall_polygon.is_empty() and lay.towers.is_empty(), "%s: no wall" % tag)
			var taken := {}
			var overlap := 0
			for b in lay.buildings:
				var r: Rect2i = b.rect
				for y in range(r.position.y, r.end.y):
					for x in range(r.position.x, r.end.x):
						overlap += 1 if taken.has(Vector2i(x, y)) else 0
						taken[Vector2i(x, y)] = true
			_check(overlap == 0, "%s: buildings do not overlap" % tag)
			var want_gates := {"crossroads": 4, "tjunction": 3, "yjunction": 3, "lakefront": 2, "mining": 2}[shape] as int
			_check(lay.gates.size() == want_gates, "%s: %d entries, got %d" % [tag, want_gates, lay.gates.size()])
			var ends := 0
			for g in lay.gates:
				var c: Vector2i = g.cell
				if c.x == 0 or c.y == 0 or c.x == lay.size.x - 1 or c.y == lay.size.y - 1:
					ends += 1
			_check(ends == lay.gates.size(), "%s: every entry is at the site edge" % tag)
			match shape:
				"lakefront":
					_check(lay.docks.size() >= 1, "%s: a jetty" % tag)
					var dock_cells := 0
					for i in lay.kind.size():
						if lay.kind[i] == K.DOCK:
							dock_cells += 1
					_check(dock_cells >= 20, "%s: the jetty is drawn (%d cells)" % [tag, dock_cells])
					_check(lay.count_type("fishmonger") == 1 and lay.count_type("shipwright") == 1, "%s: fishmonger and shipwright" % tag)
					_check(lay.count_type("smokehouse") == 1 and lay.count_type("boat_shed") >= 1, "%s: smokehouse and boat sheds" % tag)
					var types := lay.landmarks.map(func(l: Dictionary) -> String: return l.type)
					_check(types.has("fishing_boat") and types.has("net_rack"), "%s: fishing boats and net racks %s" % [tag, types])
					# The main square runs down to the water: a plaza cell within 8 cells of the lake, and the jetty off its edge.
					var near_water := false
					for y in range(lay.market_rect.position.y, lay.market_rect.end.y):
						for x in range(lay.market_rect.position.x, lay.market_rect.end.x):
							for d in range(1, 9):
								for dv: Vector2i in [Vector2i(d, 0), Vector2i(-d, 0), Vector2i(0, d), Vector2i(0, -d)]:
									var q := Vector2i(x, y) + dv
									if lay.has(q) and lay.kind[lay.idx(q)] == K.WATER:
										near_water = true
					_check(near_water, "%s: the square is on the shore" % tag)
				"mining":
					_check(not lay.mine_entrance.is_empty(), "%s: a mine entrance" % tag)
					var types := lay.landmarks.map(func(l: Dictionary) -> String: return l.type)
					_check(types.has("spoil_heap") and types.has("ore_yard"), "%s: spoil heap and ore yard %s" % [tag, types])
					_check(lay.count_type("smelter") == 1, "%s: a smelter" % tag)
					_check(lay.count_type("miners_hut") >= 2, "%s: miners' huts" % tag)
					_check(lay.count_type("tailor") == 0 and lay.count_type("alchemist") == 0, "%s: fewer shops" % tag)
				"crossroads":
					_check(lay.count_type("inn") == 1, "%s: an inn at the crossing" % tag)
			var again := layout(sd, shape, cs[1], cs[2], cs[3])
			_check(again.layout_hash() == lay.layout_hash(), "%s: repeatable" % tag)
	# The shapes differ from each other.
	var hashes := {}
	for cs: Array in cases():
		hashes[layout(7, cs[0], cs[1], cs[2], cs[3]).layout_hash()] = true
	_check(hashes.size() == cases().size(), "every shape and orientation gives its own layout")


## The v1 shape is unchanged by the shape code.
func trader_is_default() -> void:
	var data := GameData.load_json("res://data/settlements.json")
	var a := SettlementLayout.town_data(data, {"axis": "x"})
	var site := SettlementSite.synthetic("plain", SettlementLayout.site_size_for("town", a), 7)
	var l1 := SettlementLayout.generate(hash([7, "town"]), "town", site, a)
	var b := SettlementLayout.town_data(data, {"axis": "x", "shape": "trader"})
	var l2 := SettlementLayout.generate(hash([7, "town"]), "town", site, b)
	_check(l1.layout_hash() == l2.layout_hash() and l1.town_shape == "trader" and l1.gates.size() == 2, "trader is the default shape")


## The shape comes from the site. Checked on the planned towns of a world: every plan's shape matches its
## surroundings (a lake or rock face across the road, a second trade road meeting the first), a second world
## of the same seed plans the same shapes, and the shapes of the plans lay out without problems.
func chosen_from_the_site() -> void:
	var g := _gen()
	var found := {}
	var cfg: Dictionary = (WorldSites.data()["towns"] as Dictionary)["shapes"]
	for area: Rect2i in _areas():
		for p in g.sites.town_plans_in(area):
			var shape := String(p["shape"])
			found[shape] = int(found.get(shape, 0)) + 1
			var c: Vector2i = p["center"]
			var axis := String(p["axis"])
			var sv := TownShapes.side_vec(axis, int(p["side"]))
			match "stamped" if bool(p.get("stamp", false)) else shape:
				"stamped":
					pass  # (the home city's own: no shore or foot in the world, the site is stamped; tested in home_links)
				"lakefront", "mining":
					var target := WorldGenerator.Tile.WATER if shape == "lakefront" else WorldGenerator.Tile.ROCK
					var sc: Dictionary = cfg[shape]
					var d := int(sc["shore_dist"])
					var tol := int(sc["shore_tol"])
					var across := false  # (lobed shores: the water or rock is somewhere within the tolerance and a little beyond)
					for k in range(d - tol, d + tol + 60, 4):
						if g.sites.raw_ground(c + sv * k) == target:
							across = true
					_check(across, "%s %s: the %s is across the road" % [shape, p["name"], "lake" if shape == "lakefront" else "rock face"])
					_check(g.sites.raw_ground(c - sv * 12) == WorldGenerator.Tile.GRASS and g.sites.raw_ground(c) == WorldGenerator.Tile.GRASS, "%s %s: dry land behind" % [shape, p["name"]])
					_check(g.sites.raw_ground(c + sv * 8) == WorldGenerator.Tile.GRASS, "%s %s: land up to the shore" % [shape, p["name"]])
				"crossroads", "tjunction", "yjunction":
					var joins := String(p["join"]).split("+")
					_check(joins.size() == (2 if shape == "crossroads" and "+" in String(p["join"]) else 1) or shape == "crossroads", "%s %s: joins" % [shape, p["name"]])
					for jk in joins:
						if jk == "":
							continue  # (a biased junction: a local spur, no second trade road)
						var other := _highway(g, jk)
						_check(not other.is_empty(), "%s %s: that road exists" % [shape, p["name"]])
						if not other.is_empty():
							var d := _dist_to_segment(Vector2(c), Vector2(other["a"]["center"] as Vector2i), Vector2(other["b"]["center"] as Vector2i))
							_check(d <= float(cfg["junction_reach"]) + float(cfg["fork_dist"]) + 60.0, "%s %s: the second road is near (%.0f)" % [shape, p["name"], d])
			_check(String(p["shape"]) in TownShapes.SHAPES, "known shape %s" % shape)
			_check(Vector2(c).length() >= float(WorldSites.data()["towns"]["home_min"]), "%s: not within 750 of home" % p["name"])
	print("  town shapes found: %s" % [found])
	for sh in ["crossroads", "tjunction", "yjunction", "lakefront", "mining"]:
		_check(found.has(sh), "the test world has a %s town" % sh)
	# Residents and the mine under the mining town.
	for area: Rect2i in _areas():
		for p in g.sites.town_plans_in(area):
			var sh := String(p["shape"])
			if sh != "mining" and sh != "lakefront":
				continue
			var town := g.sites.town_for_plan(p)
			var roles := {}
			for sp in town.npc_specs:
				roles[String(sp["role"])] = int(roles.get(String(sp["role"]), 0)) + 1
			_check(town.npc_specs.size() >= 10 and town.npc_specs.size() <= 60, "%s %s: %d residents and staff" % [sh, p["name"], town.npc_specs.size()])
			_check(roles.has("resident") and roles.has("innkeeper") or roles.has("tavern_keeper") or roles.size() >= 4, "%s: several roles %s" % [sh, roles])
			if sh == "lakefront":
				_check(roles.has("fishmonger"), "lakefront %s: fishers %s" % [p["name"], roles])
			else:
				var e := g.sites.town_mine_entrance(p)
				_check(e.x != -99999, "mining %s: the layout has a mine entrance" % p["name"])
				var reg := g.pois.region_of(e)
				var d := g.dungeons.dungeon_of(reg)
				_check(String(d.get("type", "")) == "mine" and d.get("entrance", Vector2i.ZERO) == e, "mining %s: the entrance leads to a mine dungeon %s" % [p["name"], d])
				var lay := g.dungeons.level(reg, 1)
				_check(not lay.is_empty() and lay.has("up") and not (lay["floor_cells"] as Dictionary).is_empty(), "mining %s: the mine's first level exists" % p["name"])
				_check(town.is_village and town.town_people, "town people flag set")
	var g2 := WorldGenerator.new(SEED, runner.get("_world_cfg"))
	var same := true
	for area: Rect2i in _areas():
		var p1 := g.sites.town_plans_in(area)
		var p2 := g2.sites.town_plans_in(area)
		same = same and p1.size() == p2.size()
		for k in mini(p1.size(), p2.size()):
			same = same and p1[k]["center"] == p2[k]["center"] and p1[k]["shape"] == p2[k]["shape"] and p1[k]["side"] == p2[k]["side"]
	_check(same, "the same seed plans the same shapes")


## Areas of the test world with towns of the shapes (found by tools/list_towns.gd).
static func _areas() -> Array[Rect2i]:
	# (areas of seed 9 with each shape; biome scale 3 moved the lakes and ranges, and the looser lake/foot test finds more)
	return [Rect2i(1400, 1400, 700, 900), Rect2i(-700, -4700, 800, 700), Rect2i(-3900, -2100, 700, 700), Rect2i(3500, -2700, 800, 900),
		Rect2i(4000, -500, 900, 700), Rect2i(2500, -2800, 800, 700), Rect2i(-4700, -2000, 700, 700)]


static func _highway(g: WorldGenerator, key: String) -> Dictionary:
	for hw in g.sites.highways_near(Rect2i(-9000, -9000, 18000, 18000)):
		if hw["key"] == key:
			return hw
	return {}


static func _dist_to_segment(p: Vector2, a: Vector2, b: Vector2) -> float:
	var ab := b - a
	var t := clampf((p - a).dot(ab) / maxf(1.0, ab.length_squared()), 0.0, 1.0)
	return p.distance_to(a + ab * t)


## The bias: about a third of plain slots become crossroads, a third Y (so with the natural shapes a quarter each).
func bias_share() -> void:
	var g := _gen()
	var cross := 0
	var y := 0
	var n := 600
	for i in n:
		var c := TownShapes.biased(g.sites, "k%d" % i, {"center": Vector2i.ZERO, "axis": "x"})
		if c.get("shape", "") == "crossroads":
			cross += 1
		elif c.get("shape", "") == "yjunction":
			y += 1
	_check(float(cross) / n > 0.28 and float(cross) / n < 0.40, "crossroads share of plain slots %.2f" % (float(cross) / n))
	_check(float(y) / n > 0.28 and float(y) / n < 0.40, "Y share of plain slots %.2f" % (float(y) / n))
	var a := TownShapes.biased(g.sites, "k7", {"center": Vector2i.ZERO, "axis": "x"})
	_check(a == TownShapes.biased(g.sites, "k7", {"center": Vector2i.ZERO, "axis": "x"}), "the roll repeats")


## Owner rule: in every world the home city is joined straight by road to a lakefront and a mining town (each the first stop
## on a road out of home: the first town of that road, no other town or city between). 20 seeds; a town with no shore or foot to
## be had has its site stamped with a pond or rock face (plan "stamp"), and the first few of those lay out soundly too.
func home_links(first_seed: int = 1, last_seed: int = 20) -> void:
	BuildingShape.set_layout_version(BuildingShape.CURRENT)
	var stamped := 0
	var checked_layouts := 0
	for seed_value in range(first_seed, last_seed + 1):
		var g := WorldGenerator.new(seed_value, runner.get("_world_cfg"))
		var home := g.sites.home_node()
		var parts := g.sites.highway_partners(home)
		_check(parts.size() >= 2, "seed %d: the home city has at least two roads out (%d)" % [seed_value, parts.size()])
		var lake := false
		var mine := false
		for hp in parts:
			var plans := g.sites.pair_towns(home, hp["other"])
			plans.sort_custom(func(p: Dictionary, q: Dictionary) -> bool: return Vector2(p["center"] as Vector2i).length() < Vector2(q["center"] as Vector2i).length())
			if plans.is_empty():
				continue
			var first: Dictionary = plans[0]
			if first["shape"] == "lakefront":
				lake = true
			elif first["shape"] == "mining":
				mine = true
			if bool(first.get("stamp", false)):
				stamped += 1
				if checked_layouts < 3:
					checked_layouts += 1
					var town := WorldSites.make_town(g, first)
					_check(town.layout.problems.is_empty() and town.layout.count_type("tavern") > 0, "seed %d: the stamped %s town lays out soundly (%s)" % [seed_value, first["shape"], town.layout.problems])
		_check(lake, "seed %d: the home city is joined straight to a lakefront town" % seed_value)
		_check(mine, "seed %d: the home city is joined straight to a mining town" % seed_value)
	print("  home links, seeds %d-%d: %d stamped sites" % [first_seed, last_seed, stamped])
