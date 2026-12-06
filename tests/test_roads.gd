extends RefCounted
## The road network (scripts/world/roads.gd, data/roads.json). Run from tests/run_tests.gd, e.g.
##   _run("roads: ...", preload("res://tests/test_roads.gd").new(self).kinds_and_widths)
## `runner` is the test runner (its _check and _world_cfg).

const SEED := 7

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


## The three levels: trade roads 3 wide, roads 2, paths 1; kind_at agrees with width_at; the
## waypoint hook exists (none yet).
func kinds_and_widths() -> void:
	var was := BuildingShape.layout_version
	BuildingShape.set_layout_version(BuildingShape.CURRENT)
	var g := _gen()
	g.tile_at(Vector2i(g.town.clearing.end.x + 20, 0))
	var cfg := GameData.load_json("res://data/roads.json")
	var widths: Dictionary = cfg["levels"]
	_check(int(widths["trade"]["width"]) == 3 and int(widths["road"]["width"]) == 2 and int(widths["path"]["width"]) == 1, "widths 3 / 2 / 1 come from data/roads.json")
	var counts := [0, 0, 0, 0]
	for c in g.roads.cells_in(Rect2i(-300, -300, 600, 600)):
		var k := g.roads.kind_at(c)
		counts[k] += 1
		_check(k == Roads.KIND_NONE or g.roads.width_at(c) == k, "kind %d matches width %d at %s" % [k, g.roads.width_at(c), c])
	_check(g.roads.kind_at(Vector2i(0, 0)) == Roads.KIND_NONE or g.roads.is_road(Vector2i(0, 0)), "kind_at is none off the roads")
	_check(int(counts[Roads.KIND_PATH]) > 20, "paths exist: %s" % [counts])
	# (villages are off at present, so a road is painted by hand)
	g.roads._draw_poly(PackedVector2Array([Vector2(3400, 3400), Vector2(3430, 3400)]), 2, false, false)
	g.roads._busy = false
	_check(g.roads.kind_at(Vector2i(3410, 3400)) == Roads.KIND_ROAD and g.roads.width_at(Vector2i(3410, 3400)) == 2, "a 2 wide way is a road")
	_check(int(counts[Roads.KIND_TRADE]) > 50, "trade roads exist: %s" % [counts])
	_check(g.roads.trade_waypoints(g.sites.home_node(), g.sites.home_node()).is_empty(), "no town waypoints yet")
	BuildingShape.set_layout_version(was)


## A routed line is smooth: it keeps no zig-zag of the coarse search (no sharp turns over a few
## tiles, hardly any back and forth) and stays near the straight way on open ground.
func routes_are_smooth() -> void:
	var g := _gen()
	var total := 0
	var sharp := 0
	for pair in [[Vector2i(900, 700), Vector2i(1100, 760)], [Vector2i(-900, 600), Vector2i(-800, 900)], [Vector2i(500, -1200), Vector2i(380, -1000)]]:
		var r := g.roads._route(pair[0], pair[1], Roads.LEVEL_ROAD)
		var poly: PackedVector2Array = r["poly"]
		_check(poly.size() >= 2, "a route is found %s" % [pair])
		if poly.size() < 2:
			continue
		_check(Vector2i(poly[0].round()) == pair[0] and Vector2i(poly[poly.size() - 1].round()) == pair[1], "the route keeps its ends")
		var length := 0.0
		for i in range(1, poly.size()):
			length += poly[i].distance_to(poly[i - 1])
		_check(length < Vector2(pair[1] - pair[0]).length() * 1.6, "a route is not much longer than straight (%.0f vs %.0f)" % [length, Vector2(pair[1] - pair[0]).length()])
		# Turn over about 6 tiles of line.
		var pts: Array[Vector2] = [poly[0]]
		for q in poly:
			if q.distance_to(pts[pts.size() - 1]) >= 6.0:
				pts.append(q)
		for i in range(1, pts.size() - 1):
			total += 1
			var d1 := (pts[i] - pts[i - 1]).normalized()
			var d2 := (pts[i + 1] - pts[i]).normalized()
			if absf(d1.angle_to(d2)) > deg_to_rad(75.0):
				sharp += 1
	_check(sharp * 12 <= maxi(total, 12), "few sharp turns (%d of %d samples)" % [sharp, total])


## A route that meets a trade road ends on it (no parallel running), and cells keep the wider width.
func routes_merge() -> void:
	var g := _gen()
	# A made-up trade road, a vertical line.
	for y in range(2800, 3201):
		g.roads._net_add(Vector2i(3060, y), 3)
	var r := g.roads._route(Vector2i(3000, 3000), Vector2i(3200, 3010), Roads.LEVEL_ROAD)
	var poly: PackedVector2Array = r["poly"]
	_check(bool(r["net"]), "a route across a trade road ends on it")
	if poly.size() >= 2:
		var end := Vector2i(poly[poly.size() - 1].round())
		_check(end.x == 3060, "it ends on the road's line (%s)" % end)
	# Paths see it too; a trade road does not merge into others.
	var t := g.roads._route(Vector2i(3000, 3000), Vector2i(3200, 3010), Roads.LEVEL_TRADE)
	_check(not bool(t["net"]), "trade roads do not stop at one another")
	# The wider road wins where two meet.
	g.roads._draw_poly(PackedVector2Array([Vector2(3300, 3000), Vector2(3320, 3000)]), 3, false, false)
	g.roads._draw_poly(PackedVector2Array([Vector2(3300, 3000), Vector2(3320, 3000)]), 1, false, false)
	g.roads._busy = false
	_check(g.roads.width_at(Vector2i(3310, 3000)) == 3, "the wider road is kept where a path crosses")


## Same seed, same roads, whatever order places are visited in (with trade roads, roads and paths).
func order_independent() -> void:
	var was := BuildingShape.layout_version
	BuildingShape.set_layout_version(BuildingShape.CURRENT)
	var area := Rect2i(-260, -260, 520, 520)
	var a := _gen()
	a.tile_at(Vector2i(0, 120))
	a.roads.warm_around(Vector2i(0, 0), 2)
	var b := _gen()
	b.tile_at(Vector2i(-200, 150))
	b.tile_at(Vector2i(180, -150))
	b.roads.warm_around(Vector2i(0, 0), 2)
	var ca := a.roads.cells_in(area)
	var cb := b.roads.cells_in(area)
	ca.sort()
	cb.sort()
	_check(ca.size() > 500, "there are road cells (%d)" % ca.size())
	_check(ca == cb, "roads do not depend on the order places were visited (%d vs %d)" % [ca.size(), cb.size()])
	var same := true
	for c in ca.slice(0, 400):
		same = same and a.roads.width_at(c) == b.roads.width_at(c)
	_check(same, "and neither do their widths")
	BuildingShape.set_layout_version(was)


## Every trade road is unbroken from end to end (outside the sites it stops at), and every city is
## on one (the nearest neighbour is joined even beyond max_distance).
func trade_roads_unbroken() -> void:
	var was := BuildingShape.layout_version
	BuildingShape.set_layout_version(BuildingShape.CURRENT)
	var g := _gen()
	var area := Rect2i(-2300, -2300, 4600, 4600)
	for cp in g.sites.city_plans_in(area):
		_check(not g.sites.highway_partners(cp).is_empty(), "city %s is on a trade road" % cp["name"])
	var hws := g.sites.highways_near(Rect2i(-300, -300, 600, 600))
	_check(not hws.is_empty(), "trade roads near home")
	var broken := 0
	var walked := 0
	for hw in hws.slice(0, 3):
		var job := Roads.ChainJob.new(g.roads, g.roads._trade_points(hw))
		job.step(1 << 62)
		var poly := job.poly()
		_check(poly.size() >= 2, "trade road %s is routed" % hw["key"])
		g.roads._highway(hw)
		g.roads._busy = false
		for i in range(1, poly.size()):
			var a := Vector2i(poly[i - 1].round())
			var b := Vector2i(poly[i].round())
			var steps := maxi(absi(b.x - a.x), absi(b.y - a.y))
			for s in steps + 1:
				var c := Vector2i(Vector2(a).lerp(Vector2(b), float(s) / maxf(1.0, steps)).round())
				if g.town.contains(c) or not g.sites.city_plan_at(c).is_empty() or not g.sites.town_plan_at(c).is_empty() or not g.pois.poi_at(c).is_empty():
					continue  # (a town's own street, or a location's ground (a port's docks), carries the road through it)
				walked += 1
				if g.roads.kind_at(c) != Roads.KIND_TRADE:
					broken += 1
	_check(walked > 500 and broken == 0, "trade roads have no gaps (%d broken of %d cells)" % [broken, walked])
	BuildingShape.set_layout_version(was)


## The paths of one settlement's catchment share trunks: fewer path cells than separate spokes, and
## some paths end on another.
func paths_share_trunks() -> void:
	var g := _gen()
	g.tile_at(Vector2i(g.town.clearing.end.x + 20, 0))
	g.roads.warm_around(Vector2i(0, 0), 2)
	var joined := g.roads.links.filter(func(l: Dictionary) -> bool: return l["kind"] == "path" and l["b"] == "road network")
	_check(joined.size() >= 2, "paths join one another (%d of %d)" % [joined.size(), g.roads.links.size()])


## Every planned city (and the home city) is on one trade network: the highways over a large area
## join them all (a tree, plus a loop only where the way round is long), for several seeds.
func network_connected() -> void:
	var was := BuildingShape.layout_version
	var prev_cv := WorldGenerator.continent_version
	WorldGenerator.continent_version = 0
	BuildingShape.set_layout_version(BuildingShape.CURRENT)
	for sd in [12, 7, 31]:
		var g := WorldCache.shared(sd, runner.get("_world_cfg"))
		var inner := Rect2i(-4000, -4000, 8000, 8000)
		var nodes: Array[Dictionary] = g.sites.city_plans_in(inner)
		nodes.append(g.sites.home_node())
		var parent := {}
		for n in nodes:
			parent[str(n["id"])] = str(n["id"])
		var edges := 0
		var loops := 0
		for hw in g.sites.highways_near(inner.grow(4000)):
			for e in [hw["a"], hw["b"]]:
				if not parent.has(str(e["id"])):
					parent[str(e["id"])] = str(e["id"])  # (a city just outside the area still links others)
			var ra := _root(parent, str(hw["a"]["id"]))
			var rb := _root(parent, str(hw["b"]["id"]))
			edges += 1
			if ra == rb:
				loops += 1
			else:
				parent[ra] = rb
		var home := _root(parent, str(WorldSites.HOME_ID))
		var apart := 0
		for n in nodes:
			if _root(parent, str(n["id"])) != home:
				apart += 1
		_check(nodes.size() >= 4, "seed %d: cities in the area (%d)" % [sd, nodes.size()])
		_check(apart == 0, "seed %d: every city is joined to home by trade roads (%d of %d apart)" % [sd, apart, nodes.size()])
		_check(loops * 6 <= edges, "seed %d: few loop links, only where the way round is long (%d of %d)" % [sd, loops, edges])
		# (the pairs do not depend on which end is asked first or on what was asked before)
		var g2 := WorldCache.shared(sd, runner.get("_world_cfg"))
		var far := nodes[nodes.size() / 2]
		g2.sites.highway_partners(far)
		var same := true
		for hw in g.sites.highways_near(Rect2i(-3000, -3000, 6000, 6000)):
			same = same and g2.sites.highway_linked(hw["b"], hw["a"])
		_check(same, "seed %d: the pairs are the same in any order of asking" % sd)
	WorldGenerator.continent_version = prev_cv
	BuildingShape.set_layout_version(was)


static func _root(parent: Dictionary, k: String) -> String:
	while parent.has(k) and parent[k] != k:
		k = parent[k]
	return k
