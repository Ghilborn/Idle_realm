class_name Roads
extends RefCounted
## Roads and paths across the world, linking the places people go:
##  - main roads (2 wide) from each village to the nearest other settlement (the home
##    town or another village), joining at their road exits;
##  - paths (1 wide) from dungeons, forts, shrines, cemeteries and huts to the nearest
##    settlement.
## Routes follow the land: an A* search over a coarse grid prefers open ground, goes
## round lakes and hills where it can, cuts through woods, and fords short stretches of
## water (drawn as road: a bridge or ford). Bandit camps get no road.
##
## Lazy and deterministic: the first time any cell near a location is asked about, the
## links of all locations around it are routed and remembered. The same seed always
## gives the same roads.

const CHUNK := 32  # road cells are indexed in chunks of this size
const COARSE := 6  # route search grid, in tiles
const LINK_RADIUS := 320  # how far a location looks for a settlement to connect to
const NO_ROAD := ["camp"]

var _gen_ref: WeakRef
var _cells: Dictionary = {}  # chunk -> {cell: width}
var _linked: Dictionary = {}  # poi id -> true once routed
var _ready_regions: Dictionary = {}
var _busy := false
var links: Array[Dictionary] = []  # {from, to, kind ("road"/"path"), a, b} for the map


func _init(generator: WorldGenerator) -> void:
	_gen_ref = weakref(generator)


func _g() -> WorldGenerator:
	return _gen_ref.get_ref() as WorldGenerator


## True if a road or path runs through `cell`.
func is_road(cell: Vector2i) -> bool:
	if _busy or Dungeons.is_dungeon(cell):
		return false
	_ensure(_g().pois.region_of(cell))
	var chunk := Vector2i(floori(float(cell.x) / CHUNK), floori(float(cell.y) / CHUNK))
	return (_cells.get(chunk, {}) as Dictionary).has(cell)


## Routes the links of the regions within `ring` regions of `cell`'s, at once (the load screen).
## The first query into a region does this lazily, which cost 0.2-0.5 s mid-game: a hitch in the
## first seconds as the mountains, nav chunks and paths round the hero asked about new regions.
func warm_around(cell: Vector2i, ring: int = 1) -> void:
	if _busy or Dungeons.is_dungeon(cell) or Upstairs.is_upstairs(cell):
		return
	var r := _g().pois.region_of(cell)
	for dy in range(-ring, ring + 1):
		for dx in range(-ring, ring + 1):
			_ensure(r + Vector2i(dx, dy))


## Routes every link that could pass near a region (once).
func _ensure(region: Vector2i) -> void:
	if _ready_regions.has(region):
		return
	_ready_regions[region] = true
	_busy = true
	var pois := _g().pois
	var size := pois.region
	var reach := int(ceil(float(LINK_RADIUS) / size))
	for ry in range(region.y - reach, region.y + reach + 1):
		for rx in range(region.x - reach, region.x + reach + 1):
			var p := pois.poi_in_region(Vector2i(rx, ry))
			if not p.is_empty():
				_link(p)
	# Extra cities (roadmap 14.10) link like villages (laid out here when one is this near).
	var gen := _g()
	if gen.sites != null:
		var area := Rect2i((region - Vector2i(reach, reach)) * size, Vector2i(size, size) * (reach * 2 + 1))
		for cp in gen.sites.city_plans_in(area):
			_link(pois.city_poi(cp))
		# Highways between cities (roadmap D1; layout version 4 and later): the long stretch is
		# routed from plans alone, so no city is laid out for it.
		for hw in gen.sites.highways_near(Rect2i(region * size, Vector2i(size, size))):
			_highway(hw)
	_busy = false


## Connects one location to its nearest settlement.
func _link(p: Dictionary) -> void:
	if _linked.has(p["id"]):
		return
	_linked[p["id"]] = true
	if NO_ROAD.has(p["type"]):
		return
	var gen := _g()
	var center: Vector2i = p["center"]
	var is_village: bool = Pois.is_settlement(p)  # (a village or an extra city)
	if p["type"] == "city" and gen.sites != null:
		_highway_gates(p)
	var best_exit := Vector2i.ZERO
	var best_d := INF
	var best_name := ""
	# The home town...
	for e: Dictionary in gen.town.exits:
		var d := Vector2(e["cell"] - center).length()
		if d < best_d:
			best_d = d
			best_exit = e["cell"]
			best_name = gen.town.town_name
	# ...or a village (not itself).
	# (Nearest planned settlements first, laid out only while one could still be nearer than the
	# best exit so far: the same choice as reading every location in the area, without laying
	# out every village for miles round; roadmap 14.10.)
	var area := Rect2i(center - Vector2i(LINK_RADIUS, LINK_RADIUS), Vector2i(LINK_RADIUS * 2, LINK_RADIUS * 2))
	var cands := gen.pois.settlement_candidates(area)
	cands.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		return Vector2(a["center"] - center).length() - float(a["reach"]) < Vector2(b["center"] - center).length() - float(b["reach"]))
	for cand in cands:
		if Vector2(cand["center"] - center).length() - float(cand["reach"]) > best_d:
			break
		var q := gen.pois.settlement_of(cand)
		if q.is_empty() or not (q["rect"] as Rect2i).intersects(area):
			continue
		if not Pois.is_settlement(q) or q["id"] == p["id"] or q.get("town") == null:
			continue
		if is_village and _village_order(q, p):
			continue  # each pair of villages is linked once, from the later one
		for e: Dictionary in (q["town"] as SettlementTown).exits:
			var d := Vector2(e["cell"] - center).length()
			if d < best_d:
				best_d = d
				best_exit = e["cell"]
				best_name = String(q["name"])
	if best_d > LINK_RADIUS:
		return
	var start: Vector2i
	if is_village:
		var bd := INF
		for e: Dictionary in (p["town"] as SettlementTown).exits:
			var d := Vector2(e["cell"] - best_exit).length()
			if d < bd:
				bd = d
				start = e["cell"]
	else:
		var rect: Rect2i = p["rect"]
		start = Vector2i(center.x, rect.end.y)  # every location's gate path leaves its +y side
	var route := _route(start, best_exit)
	if route.is_empty():
		return
	var width := 2 if is_village else 1
	for i in range(route.size() - 1):
		_draw_line(route[i], route[i + 1], width)
	links.append({"from": start, "to": best_exit, "kind": "road" if is_village else "path", "a": String(p["name"]), "b": best_name})


func _village_order(a: Dictionary, b: Dictionary) -> bool:
	var ia: Vector2i = a["id"]
	var ib: Vector2i = b["id"]
	return ia.y > ib.y or (ia.y == ib.y and ia.x > ib.x)


## A* over a coarse grid between two cells; returns waypoints (in tiles).
func _route(from: Vector2i, to: Vector2i, coarse: int = COARSE, highway: bool = false) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	var gen := _g()
	var lo := Vector2i(mini(from.x, to.x), mini(from.y, to.y)) - Vector2i(30, 30)
	var hi := Vector2i(maxi(from.x, to.x), maxi(from.y, to.y)) + Vector2i(30, 30)
	var c0 := Vector2i(floori(float(lo.x) / coarse), floori(float(lo.y) / coarse))
	var c1 := Vector2i(floori(float(hi.x) / coarse), floori(float(hi.y) / coarse))
	var astar := AStarGrid2D.new()
	astar.region = Rect2i(c0, c1 - c0 + Vector2i.ONE)
	astar.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ALWAYS
	astar.default_compute_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	astar.default_estimate_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	astar.update()
	for cy in range(c0.y, c1.y + 1):
		for cx in range(c0.x, c1.x + 1):
			var cell := Vector2i(cx, cy) * coarse + Vector2i(coarse / 2, coarse / 2)
			astar.set_point_weight_scale(Vector2i(cx, cy), (_highway_cost(gen, cell) if highway else _cost(gen, cell)))
	var a := Vector2i(floori(float(from.x) / coarse), floori(float(from.y) / coarse))
	var b := Vector2i(floori(float(to.x) / coarse), floori(float(to.y) / coarse))
	var path := astar.get_id_path(a, b)
	if path.is_empty():
		return out
	out.append(from)
	for i in range(1, path.size() - 1):
		var p: Vector2i = path[i]
		# A little wobble so roads don't run ruler-straight, kept small so they still join.
		var jitter := Vector2i(posmod(hash([p.x, p.y, 1]), 3) - 1, posmod(hash([p.x, p.y, 2]), 3) - 1)
		out.append(p * coarse + Vector2i(coarse / 2, coarse / 2) + jitter)
	out.append(to)
	return out


## A highway between two cities (see WorldSites.highways_near): one wide road routed on a coarse
## grid from the edge of one site to the edge of the other (once per pair). Home city ends join the
## home exits at once; an extra city's stretch inside its site is _highway_gates, drawn when the
## city is laid out.
func _highway(hw: Dictionary) -> void:
	var key: String = hw["key"]
	if _linked.has(key):
		return
	_linked[key] = true
	var gen := _g()
	var cfg := gen.sites.highway_cfg()
	var a: Dictionary = hw["a"]
	var b: Dictionary = hw["b"]
	var pa := WorldSites.site_edge(a, b["center"])
	var pb := WorldSites.site_edge(b, a["center"])
	var width := int(cfg.get("width", 3))
	var route := _route(pa, pb, int(cfg.get("coarse", 16)), true)
	if route.is_empty():
		return
	for i in range(route.size() - 1):
		_draw_line(route[i], route[i + 1], width, true)
	links.append({"from": pa, "to": pb, "kind": "highway", "a": String(a["name"]), "b": String(b["name"])})
	for n in [a, b]:
		if n.get("home", false):
			_highway_gate_stretch(n, (b if n["id"] == a["id"] else a)["center"], width, gen.town)


## The stretches of the highways that end at extra city `p` (a POI), from its site edge to its
## nearest gate exit; the city is laid out, so its exits are known.
func _highway_gates(p: Dictionary) -> void:
	var gen := _g()
	if not gen.sites.highways_on():
		return
	var plan := gen.sites.city_plan(gen.sites.city_region_of(p["center"]))
	if plan.is_empty():
		return
	var width := int(gen.sites.highway_cfg().get("width", 3))
	for hp in gen.sites.highway_partners(plan):
		var key := "gate|%s|%s" % [hp["key"], str(plan["id"])]
		if _linked.has(key):
			continue
		_linked[key] = true
		_highway_gate_stretch(plan, (hp["other"] as Dictionary)["center"], width, p["town"])


## The road from `node`'s site edge (towards `toward`) to the nearest of `town`'s gate exits.
func _highway_gate_stretch(node: Dictionary, toward: Vector2i, width: int, town: SettlementTown) -> void:
	var edge := WorldSites.site_edge(node, toward)
	var start := edge
	var best := INF
	for e: Dictionary in town.exits:
		var d := Vector2(e["cell"] - edge).length()
		if d < best:
			best = d
			start = e["cell"]
	if best == INF:
		return
	var route := _route(edge, start)
	for i in range(route.size() - 1):
		_draw_line(route[i], route[i + 1], width)


## How hard a stretch of land is to build a road across.
func _cost(gen: WorldGenerator, cell: Vector2i) -> float:
	if gen.town.contains(cell) or (gen.sites != null and not gen.sites.city_plan_at(cell).is_empty()):
		return 1.0
	var p := gen.pois.poi_at(cell)
	if not p.is_empty() and p["type"] != "village":
		return 30.0  # go round other locations
	match gen.natural_tile(cell):
		WorldGenerator.Tile.WATER:
			return 14.0
		WorldGenerator.Tile.ROCK:
			return 6.0
		WorldGenerator.Tile.TREE:
			return 2.0
		WorldGenerator.Tile.SAND:
			return 1.4
	return 1.0 + 0.4 * gen.biome_danger(gen.biome_at(cell))


## Cost of a coarse cell for a highway: the land only (no location lookups, which would build every
## region on the way), so the route stays cheap over a thousand tiles.
func _highway_cost(gen: WorldGenerator, cell: Vector2i) -> float:
	match gen.natural_tile(cell):
		WorldGenerator.Tile.WATER:
			return 14.0
		WorldGenerator.Tile.ROCK:
			return 8.0
		WorldGenerator.Tile.TREE:
			return 1.6
		WorldGenerator.Tile.SAND:
			return 1.3
	return 1.0 + 0.3 * gen.biome_danger(gen.biome_at(cell))


## Paints a straight stretch of road `width` tiles wide (skipping town and location
## areas, which have their own streets).
func _draw_line(a: Vector2i, b: Vector2i, width: int, outer: bool = false) -> void:
	var gen := _g()
	var steps := maxi(absi(b.x - a.x), absi(b.y - a.y))
	for i in steps + 1:
		var t := float(i) / maxf(1.0, steps)
		var c := Vector2i(Vector2(a).lerp(Vector2(b), t).round())
		for dy in width:
			for dx in width:
				var cell := c + Vector2i(dx, dy)
				# (the town has its own streets; the open ground round it is for the road to cross)
				if gen.town.contains(cell) and gen.town.kind_at(cell) != SettlementTown.Kind.CLEARING:
					continue
				if outer and gen.sites != null and not gen.sites.city_plan_at(cell).is_empty():
					continue  # (a highway stops at an extra city's site; the inside is _highway_gates')
				var here := gen.pois.poi_at(cell)
				if not here.is_empty() and not (here["type"] == "city" and (here["town"] as SettlementTown).kind_at(cell) == SettlementTown.Kind.CLEARING):
					continue  # (an extra city's open ground is crossed like the home city's)
				var chunk := Vector2i(floori(float(cell.x) / CHUNK), floori(float(cell.y) / CHUNK))
				if not _cells.has(chunk):
					_cells[chunk] = {}
				if outer and int((_cells[chunk] as Dictionary).get(cell, 0)) >= width:
					continue
				_cells[chunk][cell] = width


## Road cells in a rectangle (for the map).
func cells_in(area: Rect2i) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	_ensure(_g().pois.region_of(area.get_center()))
	var c0 := Vector2i(floori(float(area.position.x) / CHUNK), floori(float(area.position.y) / CHUNK))
	var c1 := Vector2i(floori(float(area.end.x) / CHUNK), floori(float(area.end.y) / CHUNK))
	for cy in range(c0.y, c1.y + 1):
		for cx in range(c0.x, c1.x + 1):
			for cell: Vector2i in _cells.get(Vector2i(cx, cy), {}):
				if area.has_point(cell):
					out.append(cell)
	return out


## How wide the way through `cell` is: 2 on a main road, 1 on a path, 0 off the roads.
func width_at(cell: Vector2i) -> int:
	if not is_road(cell):
		return 0
	var chunk := Vector2i(floori(float(cell.x) / CHUNK), floori(float(cell.y) / CHUNK))
	return int((_cells.get(chunk, {}) as Dictionary).get(cell, 1))
