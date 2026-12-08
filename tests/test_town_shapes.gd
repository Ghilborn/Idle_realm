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
		_gen_cache = WorldCache.shared(SEED, runner.get("_world_cfg"))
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
		var g := WorldCache.shared(seed_value, runner.get("_world_cfg"))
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
