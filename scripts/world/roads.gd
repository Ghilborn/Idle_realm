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
const NO_ROAD := ["camp", "swamp_grotto"]
const JUMP_MARGIN := 64  # tiles round a jump's goal that must be ready (the arrival view)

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

## The regions within `margin` tiles of `cell` (what the screen at `cell` can show).
func _regions_near(cell: Vector2i, margin: int) -> Array[Vector2i]:
	var pois := _g().pois
	var r0 := pois.region_of(cell - Vector2i(margin, margin))
	var r1 := pois.region_of(cell + Vector2i(margin, margin))
	var out: Array[Vector2i] = []
	for ry in range(r0.y, r1.y + 1):
		for rx in range(r0.x, r1.x + 1):
			out.append(Vector2i(rx, ry))
	return out


## True once the links round `cell` are all routed (is_road there will not search).
func is_warm(cell: Vector2i, margin: int = JUMP_MARGIN) -> bool:
	if Dungeons.is_dungeon(cell) or Upstairs.is_upstairs(cell):
		return true
	for r in _regions_near(cell, margin):
		if not _ready_regions.has(r):
			return false
	return true


## Prepares the ground round `cell` a little a call (about `budget_usec`), for a jump the hero is
## about to make: the links are routed ahead with prelink_step (waiting for worker threads), then
## each region the arrival view reaches is made ready. Returns true once is_warm(cell). Same routes
## as the lazy way: each link is made from its own plan.
func warm_step(cell: Vector2i, budget_usec: int = 6000, margin: int = JUMP_MARGIN, wait_workers: bool = true) -> bool:
	if is_warm(cell, margin):
		return true
	var t0 := Time.get_ticks_usec()
	prelink_step(cell, budget_usec, 0, wait_workers)
	var pois := _g().pois
	if _pre_region != pois.region_of(cell) or not _pre_queue.is_empty() or _pre_job != null:
		return false
	for r in _regions_near(cell, margin):
		if not _ready_regions.has(r):
			if Time.get_ticks_usec() - t0 >= budget_usec:
				return false
			if not _pregenerate(r):
				return false
			if not _preroute_highways(r, t0 + budget_usec):
				return false
			var te := Time.get_ticks_usec()
			_ensure(r)
			Prof.add("roads.ensure", te)
	return true


## Generates the locations `_ensure(region)` will ask for, one a call (each is 10-90 ms); true when all are.
func _pregenerate(region: Vector2i) -> bool:
	var pois := _g().pois
	var reach := int(ceil(float(LINK_RADIUS) / pois.region))
	for ry in range(region.y - reach, region.y + reach + 1):
		for rx in range(region.x - reach, region.x + reach + 1):
			var r := Vector2i(rx, ry)
			if not pois.is_generated(r):
				if not pois.village_ready(r):
					return false  # (a village: its layout is on a worker thread)
				pois.poi_in_region(r)
				return false
	return true


var _hw_job: RouteJob
var _hw_key := ""


## Searches the routes `_ensure(region)` would otherwise search all at once (the highways, and the
## roads and highway stretches of the extra cities), one a call, the costs of the grid in slices, and
## keeps them in _routes for _highway, _link and _highway_gate_stretch. True when none is left.
func _preroute_highways(region: Vector2i, until_usec: int) -> bool:
	var gen := _g()
	if gen.sites == null:
		return true
	var size := gen.pois.region
	var want: Array = []  # [from, to, coarse, highway, key]
	var cfg := gen.sites.highway_cfg()
	for hw in gen.sites.highways_near(Rect2i(region * size, Vector2i(size, size))):
		if _linked.has(String(hw["key"])):
			continue
		var a: Dictionary = hw["a"]
		var b: Dictionary = hw["b"]
		want.append([WorldSites.site_edge(a, b["center"]), WorldSites.site_edge(b, a["center"]), int(cfg.get("coarse", 16)), true, String(hw["key"])])
	var reach := int(ceil(float(LINK_RADIUS) / size))
	for ry in range(region.y - reach, region.y + reach + 1):
		for rx in range(region.x - reach, region.x + reach + 1):
			var lp := gen.pois.poi_in_region(Vector2i(rx, ry))  # (generated: _pregenerate)
			if not lp.is_empty() and not _linked.has(lp["id"]):
				var lplan := _plan_link(lp)
				if not lplan.is_empty():
					want.append([lplan["from"], lplan["to"], COARSE, false, str(lp["id"])])
	var area := Rect2i((region - Vector2i(reach, reach)) * size, Vector2i(size, size) * (reach * 2 + 1))
	for cp in gen.sites.city_plans_in(area):
		if not gen.pois._city_pois.has(cp["id"]):
			continue  # (not laid out: _jump_cities makes it first)
		var cpoi: Dictionary = gen.pois._city_pois[cp["id"]]
		if not _linked.has(cpoi["id"]):
			var plan := _plan_link(cpoi)
			if not plan.is_empty():
				want.append([plan["from"], plan["to"], COARSE, false, str(cpoi["id"])])
		if gen.sites.highways_on():
			for hp in gen.sites.highway_partners(cp):
				var gkey := "gate|%s|%s" % [hp["key"], str(cp["id"])]
				if not _linked.has(gkey):
					var ends := _gate_stretch_ends(cp, (hp["other"] as Dictionary)["center"], cpoi["town"])
					if not ends.is_empty():
						want.append([ends[0], ends[1], COARSE, false, gkey])
	for w in want:
		var from: Vector2i = w[0]
		var to: Vector2i = w[1]
		if _routes.has([from, to]):
			continue
		if _hw_job == null or _hw_key != String(w[4]):
			_hw_job = RouteJob.new(self, from, to, int(w[2]), bool(w[3]))
			_hw_key = String(w[4])
		var tc := Time.get_ticks_usec()
		var costs_done := _hw_job.step(until_usec)
		Prof.add("roads.hwcosts", tc)
		if not costs_done:
			return false
		tc = Time.get_ticks_usec()
		_routes[[from, to]] = _hw_job.waypoints()
		Prof.add("roads.hwastar", tc)
		_hw_job = null
		_hw_key = ""
		return false  # (one a call)
	return true


## Routes every link that could pass near a region (once).
func _ensure(region: Vector2i) -> void:
	if _ready_regions.has(region):
		return
	_ready_regions[region] = true
	_busy = true
	var pois := _g().pois
	var size := pois.region
	var reach := int(ceil(float(LINK_RADIUS) / size))
	var tz := Time.get_ticks_usec()
	for ry in range(region.y - reach, region.y + reach + 1):
		for rx in range(region.x - reach, region.x + reach + 1):
			var p := pois.poi_in_region(Vector2i(rx, ry))
			if not p.is_empty():
				_link(p)
	tz = Prof.add("ensure.pois", tz)
	# Extra cities (roadmap 14.10) link like villages (laid out here when one is this near).
	var gen := _g()
	if gen.sites != null:
		var area := Rect2i((region - Vector2i(reach, reach)) * size, Vector2i(size, size) * (reach * 2 + 1))
		for cp in gen.sites.city_plans_in(area):
			_link(pois.city_poi(cp))
		tz = Prof.add("ensure.cities", tz)
		# Highways between cities (roadmap D1; layout version 4 and later): the long stretch is
		# routed from plans alone, so no city is laid out for it.
		for hw in gen.sites.highways_near(Rect2i(region * size, Vector2i(size, size))):
			_highway(hw)
		Prof.add("ensure.highways", tz)
	_busy = false


## Connects one location to its nearest settlement.
func _link(p: Dictionary) -> void:
	if _linked.has(p["id"]):
		return
	_linked[p["id"]] = true
	var tl0 := Time.get_ticks_usec()
	if p["type"] == "city" and _g().sites != null:
		_highway_gates(p)
	tl0 = Prof.add("link.gates", tl0)
	var plan := _plan_link(p)
	tl0 = Prof.add("link.plan", tl0)
	if plan.is_empty():
		return
	var start: Vector2i = plan["from"]
	var best_exit: Vector2i = plan["to"]
	var key := [start, best_exit]
	var route: Array[Vector2i] = []
	if _routes.has(key):  # (searched ahead by prelink_step)
		route = _routes[key]
		_routes.erase(key)
	else:
		route = _route(start, best_exit)
	tl0 = Prof.add("link.route", tl0)
	if route.is_empty():
		return
	var is_village: bool = Pois.is_settlement(p)
	var width := 2 if is_village else 1
	for i in range(route.size() - 1):
		_draw_line(route[i], route[i + 1], width)
	Prof.add("link.draw", tl0)
	links.append({"from": start, "to": best_exit, "kind": "road" if is_village else "path", "a": String(p["name"]), "b": String(plan["name"])})


## Where the road of location `p` goes: {from, to, name of the settlement}, or {} for none.
func _plan_link(p: Dictionary) -> Dictionary:
	if NO_ROAD.has(p["type"]):
		return {}
	var gen := _g()
	var center: Vector2i = p["center"]
	var is_village: bool = Pois.is_settlement(p)  # (a village or an extra city)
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
		return {}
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
	return {"from": start, "to": best_exit, "name": best_name}


# --- routing ahead of the hero ---

const PRELINK_RING := 2  # regions round the hero's whose links are made ready
var _routes: Dictionary = {}  # [from, to] -> waypoints searched but not yet used
var _pre_queue: Array[Vector2i] = []  # regions whose locations are still to be linked (last first)
var _pre_region := Vector2i(1 << 30, 0)
var _pre_extra := PRELINK_RING
var _pre_job: RouteJob
var _pre_poi: Dictionary = {}


## Drops a route search still under way (the job and its Roads point at each other: a cycle that would leak at exit).
func stop_prelink() -> void:
	_pre_job = null
	_hw_job = null
	_pre_poi = {}
	_pre_queue.clear()


## Routes the links the hero will soon need, `budget_usec` or so of work a call (every frame), so that
## _ensure finds them done when the hero gets there instead of stopping the game for a third of a second.
func prelink_step(cell: Vector2i, budget_usec: int = 1500, extra_ring: int = PRELINK_RING, wait_workers: bool = false) -> void:
	if _busy or Dungeons.is_dungeon(cell) or Upstairs.is_upstairs(cell):
		return
	var t0 := Time.get_ticks_usec()
	var pois := _g().pois
	var here := pois.region_of(cell)
	if here != _pre_region or extra_ring != _pre_extra:
		_pre_region = here
		_pre_extra = extra_ring
		_pre_queue.clear()
		var reach := int(ceil(float(LINK_RADIUS) / pois.region)) + extra_ring
		for dy in range(-reach, reach + 1):
			for dx in range(-reach, reach + 1):
				_pre_queue.append(here + Vector2i(dx, dy))
		_pre_queue.sort_custom(func(a: Vector2i, b: Vector2i) -> bool:
			return (a - here).length_squared() > (b - here).length_squared())
	_busy = true
	while Time.get_ticks_usec() - t0 < budget_usec:
		if _pre_job != null:
			var tc := Time.get_ticks_usec()
			var costs_done := _pre_job.step(t0 + budget_usec)
			Prof.add("roads.costs", tc)
			if not costs_done:
				break
			if not _linked.has(_pre_poi["id"]):
				var tj := Time.get_ticks_usec()
				_routes[[_pre_job.from, _pre_job.to]] = _pre_job.waypoints()
				tj = Prof.add("roads.astar", tj)
				_link(_pre_poi)
				Prof.add("roads.link", tj)
			_pre_job = null
			continue
		if _pre_queue.is_empty():
			break
		var tv := Time.get_ticks_usec()
		var vready := pois.village_ready(_pre_queue.back())
		tv = Prof.add("roads.village_ready", tv)
		if not vready:
			if wait_workers:  # (a jump behind the fade: wait for the worker thread rather than for the next frame)
				OS.delay_msec(1)
				continue
			break  # (being laid out on a worker thread)
		var p := pois.poi_in_region(_pre_queue.back())
		if p.is_empty() or _linked.has(p["id"]):
			_pre_queue.pop_back()
			continue
		var tn := Time.get_ticks_usec()
		var nready := _neighbours_ready(p)
		Prof.add("roads.neighbours", tn)
		if not nready:
			if wait_workers:
				OS.delay_msec(1)
				continue
			break
		_pre_queue.pop_back()
		if not _neighbours_generated(p):
			break  # (one village's ground made this call; the plan is cheap once they all are)
		var tp := Time.get_ticks_usec()
		var plan := _plan_link(p)
		tp = Prof.add("roads.plan", tp)
		if plan.is_empty():
			_link(p)
			continue
		_pre_poi = p
		_pre_job = RouteJob.new(self, plan["from"], plan["to"], COARSE, false)
		Prof.add("roads.jobinit", tp)
	_busy = false


## Generates (poi_in_region: tens of milliseconds each) the villages _plan_link may ask about for `p`, one
## a call; true when they all are, so the plan itself is quick.
func _neighbours_generated(p: Dictionary) -> bool:
	var gen := _g()
	var center: Vector2i = p["center"]
	var area := Rect2i(center - Vector2i(LINK_RADIUS, LINK_RADIUS), Vector2i(LINK_RADIUS * 2, LINK_RADIUS * 2))
	for cand in gen.pois.settlement_candidates(area):
		if cand.has("region") and not gen.pois.is_generated(cand["region"]):
			gen.pois.poi_in_region(cand["region"])
			return false
	return true


## True once the villages _plan_link may ask about for `p` are laid out (or on the way: false).
func _neighbours_ready(p: Dictionary) -> bool:
	var center: Vector2i = p["center"]
	for cand in _g().pois.settlement_candidates(Rect2i(center - Vector2i(LINK_RADIUS, LINK_RADIUS), Vector2i(LINK_RADIUS * 2, LINK_RADIUS * 2))):
		if cand.has("region") and not _g().pois.village_ready(cand["region"]):
			return false
	return true


func _village_order(a: Dictionary, b: Dictionary) -> bool:
	var ia: Vector2i = a["id"]
	var ib: Vector2i = b["id"]
	return ia.y > ib.y or (ia.y == ib.y and ia.x > ib.x)


## A* over a coarse grid between two cells; returns waypoints (in tiles).
func _route(from: Vector2i, to: Vector2i, coarse: int = COARSE, highway: bool = false) -> Array[Vector2i]:
	var job := RouteJob.new(self, from, to, coarse, highway)
	job.step(1 << 62)
	return job.waypoints()


## A route search that can be spread over frames: the costs of the grid's cells are asked for bit by
## bit, then the path is searched in one go.
class RouteJob:
	var from: Vector2i
	var to: Vector2i
	var _roads: Roads
	var _coarse: int
	var _highway: bool
	var _astar := AStarGrid2D.new()
	var _next := 0

	func _init(roads: Roads, from_cell: Vector2i, to_cell: Vector2i, coarse: int, highway: bool) -> void:
		_roads = roads
		from = from_cell
		to = to_cell
		_coarse = coarse
		_highway = highway
		var lo := Vector2i(mini(from.x, to.x), mini(from.y, to.y)) - Vector2i(30, 30)
		var hi := Vector2i(maxi(from.x, to.x), maxi(from.y, to.y)) + Vector2i(30, 30)
		var c0 := Vector2i(floori(float(lo.x) / coarse), floori(float(lo.y) / coarse))
		var c1 := Vector2i(floori(float(hi.x) / coarse), floori(float(hi.y) / coarse))
		_astar.region = Rect2i(c0, c1 - c0 + Vector2i.ONE)
		_astar.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ALWAYS
		_astar.default_compute_heuristic = AStarGrid2D.HEURISTIC_OCTILE
		_astar.default_estimate_heuristic = AStarGrid2D.HEURISTIC_OCTILE
		_astar.update()

	## Works until `until_usec` (Time.get_ticks_usec()); true once every cost is in.
	func step(until_usec: int) -> bool:
		var gen := _roads._g()
		var area := _astar.region
		var n := area.get_area()
		while _next < n:
			var at := area.position + Vector2i(_next % area.size.x, _next / area.size.x)
			_next += 1
			var cell := at * _coarse + Vector2i(_coarse / 2, _coarse / 2)
			_astar.set_point_weight_scale(at, (_roads._highway_cost(gen, cell) if _highway else _roads._cost(gen, cell)))
			if (_next & 7) == 0 and Time.get_ticks_usec() >= until_usec:
				return _next >= n
		return true

	func waypoints() -> Array[Vector2i]:
		var out: Array[Vector2i] = []
		var a := Vector2i(floori(float(from.x) / _coarse), floori(float(from.y) / _coarse))
		var b := Vector2i(floori(float(to.x) / _coarse), floori(float(to.y) / _coarse))
		var path := _astar.get_id_path(a, b)
		if path.is_empty():
			return out
		out.append(from)
		for i in range(1, path.size() - 1):
			var p: Vector2i = path[i]
			# A little wobble so roads don't run ruler-straight, kept small so they still join.
			var jitter := Vector2i(posmod(hash([p.x, p.y, 1]), 3) - 1, posmod(hash([p.x, p.y, 2]), 3) - 1)
			out.append(p * _coarse + Vector2i(_coarse / 2, _coarse / 2) + jitter)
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
	var route: Array[Vector2i] = []
	if _routes.has([pa, pb]):  # (searched ahead by warm_step)
		route = _routes[[pa, pb]]
		_routes.erase([pa, pb])
	else:
		route = _route(pa, pb, int(cfg.get("coarse", 16)), true)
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


## The two ends [edge, gate exit] of a highway's stretch inside a city's site, or [] when it has no exit.
func _gate_stretch_ends(node: Dictionary, toward: Vector2i, town: SettlementTown) -> Array[Vector2i]:
	var edge := WorldSites.site_edge(node, toward)
	var start := edge
	var best := INF
	for e: Dictionary in town.exits:
		var d := Vector2(e["cell"] - edge).length()
		if d < best:
			best = d
			start = e["cell"]
	if best == INF:
		return []
	return [edge, start]


## The road from `node`'s site edge (towards `toward`) to the nearest of `town`'s gate exits.
func _highway_gate_stretch(node: Dictionary, toward: Vector2i, width: int, town: SettlementTown) -> void:
	var ends := _gate_stretch_ends(node, toward, town)
	if ends.is_empty():
		return
	var edge: Vector2i = ends[0]
	var start: Vector2i = ends[1]
	var route: Array[Vector2i] = []
	if _routes.has([edge, start]):  # (searched ahead by warm_step)
		route = _routes[[edge, start]]
		_routes.erase([edge, start])
	else:
		route = _route(edge, start)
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
		WorldGenerator.Tile.MARSH:
			return 2.2  # roads may cross a marsh (a causeway)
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
		WorldGenerator.Tile.MARSH:
			return 2.0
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
