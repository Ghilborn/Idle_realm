class_name Roads
extends RefCounted
## Roads and paths across the world, in three levels (tunables in data/roads.json):
##  - trade roads (kind 3, 3 wide, paved) between cities, routed through an ordered list of
##    waypoints (trade_waypoints: the gates of the towns on the way, none yet);
##  - roads (kind 2, 2 wide) from each village (and extra city) to the nearest settlement, or to
##    the nearest trade road when that is closer;
##  - paths (kind 1, 1 wide) from dungeons, forts, shrines, cemeteries and huts to the nearest
##    settlement or trade road.
## Bandit camps get no road.
##
## Routes follow the land: a turn-penalised A* over a coarse grid prefers open ground, goes round
## lakes and hills where it can, cuts through woods and fords short stretches of water (drawn as
## road: a bridge or ford). Cells of a higher level are cheaper, and a route ends where it first
## touches one, so roads join in junctions instead of running side by side. The searched line is
## then string-pulled and its corners are rounded, and only then painted at its width.
##
## Lazy and deterministic: the first time any cell near a location is asked about, the links of
## all locations around it are routed and remembered. The same seed always gives the same roads:
## a link only reads higher levels (trade roads), which depend on plans alone and are all built
## before a lower level looks at them.

const CHUNK := 32  # road cells are indexed in chunks of this size
const NO_ROAD := ["camp", "swamp_grotto", "corrupted_oasis"]
const JUMP_MARGIN := 64  # tiles round a jump's goal that must be ready (the arrival view)
const KIND_NONE := 0
const KIND_PATH := 1
## The fewest tiles across that any way is laid.
const MIN_PAINTED := 2
const KIND_ROAD := 2
const KIND_TRADE := 3
const LEVEL_PATH := 1
const LEVEL_ROAD := 2
const LEVEL_TRADE := 3
const LEVEL_KEYS := {1: "path", 2: "road", 3: "trade"}
const NET_BUCKET := 16  # trade-road points are indexed in buckets of this size
const NO_CELL := Vector2i(1 << 30, 1 << 30)
const HW_BLOCK := 1024  # trade roads are listed for blocks of this size...
const HW_REACH := 1700  # ...grown by this (more than any area a link looks at is round its centre)

var _gen_ref: WeakRef
var _cfg: Dictionary = GameData.load_json("res://data/roads.json")
var _link_radius: int = int(_cfg.get("link_radius", 320))
var _margin: int = int(_cfg.get("margin", 30))
## How far a trade road may stray from the box round its two ends (and the waypoints): wide enough to go round a lake.
var _trade_margin: int = int(_cfg.get("trade_margin", _cfg.get("margin", 30)))
var _cells: Dictionary = {}  # chunk -> {cell: width}
var _net: Dictionary = {}  # bucket -> Array[Vector3i] (x, y, width): the points of the trade roads
var _linked: Dictionary = {}  # poi id -> true once routed
var _group_net: Dictionary = {}  # path group key -> Array[Vector3i]: points of its paths so far
var _plans: Dictionary = {}  # poi id -> its _plan_link (for path groups)
var _ready_regions: Dictionary = {}
var _busy := false
var links: Array[Dictionary] = []  # {from, to, kind ("road"/"path"/"highway"), a, b} for the map


func _init(generator: WorldGenerator) -> void:
	_gen_ref = weakref(generator)


func _g() -> WorldGenerator:
	return _gen_ref.get_ref() as WorldGenerator


## Tunables of a level: its width in tiles, and its search grid in tiles.
func _width_of(level: int) -> int:
	return int((_cfg.get("levels", {}) as Dictionary).get(LEVEL_KEYS[level], {}).get("width", level))


func _coarse_of(level: int) -> int:
	return int((_cfg.get("levels", {}) as Dictionary).get(LEVEL_KEYS[level], {}).get("coarse", 6))


func _f(key: String, default: float) -> float:
	return float(_cfg.get(key, default))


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
	var gen := _g()
	var pois := gen.pois
	var finite := gen.is_finite_continent()
	var wb := gen.world_bounds()
	var reach := int(ceil(float(_link_radius) / pois.region))
	for ry in range(region.y - reach, region.y + reach + 1):
		for rx in range(region.x - reach, region.x + reach + 1):
			var r := Vector2i(rx, ry)
			if finite and not wb.intersects(Rect2i(r * pois.region, Vector2i(pois.region, pois.region))):
				continue
			if not pois.is_generated(r):
				if not pois.village_ready(r):
					return false  # (a village: its layout is on a worker thread)
				pois.poi_in_region(r)
				return false
	return true


var _hw_job: RouteJob
var _hw_key := ""


## Searches the routes `_ensure(region)` would otherwise search all at once (the trade roads near, and
## the roads and gate stretches of the extra cities), one a call, the costs of the grid in slices, and
## keeps them in _routes for _link and _highway_gate_stretch. True when none is left.
func _preroute_highways(region: Vector2i, until_usec: int) -> bool:
	var gen := _g()
	if gen.sites == null:
		return true
	var size := gen.pois.region
	var finite := gen.is_finite_continent()
	var wb := gen.world_bounds()
	var want: Array = []  # [from, to, level, key, coarse, use_net, group key]
	var reach := int(ceil(float(_link_radius) / size))
	for ry in range(region.y - reach, region.y + reach + 1):
		for rx in range(region.x - reach, region.x + reach + 1):
			var r := Vector2i(rx, ry)
			if finite and not wb.intersects(Rect2i(r * size, Vector2i(size, size))):
				continue
			var lp := gen.pois.poi_in_region(r)  # (generated: _pregenerate)
			if not lp.is_empty() and not _linked.has(lp["id"]):
				if not _trade_step(_gate_rect(lp["center"]), until_usec):
					return false
				var lplan := _plan_link(lp)
				if not lplan.is_empty() and _group_before_linked(lp, lplan):
					want.append([lplan["from"], lplan["to"], _level_of(lp), str(lp["id"]), 0, true, _group_key(lp, lplan)])
	var area := Rect2i((region - Vector2i(reach, reach)) * size, Vector2i(size, size) * (reach * 2 + 1))
	for cp in gen.sites.city_plans_in(area):
		if not gen.pois._city_pois.has(cp["id"]):
			continue  # (not laid out: _jump_cities makes it first)
		var cpoi: Dictionary = gen.pois._city_pois[cp["id"]]
		if not _linked.has(cpoi["id"]):
			if not _trade_step(_gate_rect(cpoi["center"]), until_usec):
				return false
			var plan := _plan_link(cpoi)
			if not plan.is_empty():
				want.append([plan["from"], plan["to"], LEVEL_ROAD, str(cpoi["id"]), 0, true, ""])
		if gen.sites.highways_on():
			for hp in gen.sites.highway_partners(cp):
				var gkey := "gate|%s|%s" % [hp["key"], str(cp["id"])]
				if not _linked.has(gkey):
					var ends := _gate_stretch_ends(cp, (hp["other"] as Dictionary)["center"], cpoi["town"])
					if not ends.is_empty():
						want.append([ends[0], ends[1], LEVEL_ROAD, gkey, 0, false, ""])
	for w in want:
		var from: Vector2i = w[0]
		var to: Vector2i = w[1]
		if _routes.has([from, to]):
			continue
		if _hw_job == null or _hw_key != String(w[3]):
			_hw_job = RouteJob.new(self, from, to, int(w[2]), int(w[4]), bool(w[5]), String(w[6]))
			_hw_key = String(w[3])
		var tc := Time.get_ticks_usec()
		var done := _hw_job.step(until_usec)
		Prof.add("roads.hwcosts", tc)
		if not done:
			return false
		_routes[[from, to]] = _hw_job.route()
		_hw_job = null
		_hw_key = ""
		return false  # (one a call)
	return true


## Routes every link that could pass near a region (once).
func _ensure(region: Vector2i) -> void:
	if _ready_regions.has(region):
		return
	_ready_regions[region] = true
	var gen := _g()
	var pois := gen.pois
	var size := pois.region
	var finite := gen.is_finite_continent()
	var wb := gen.world_bounds()
	if finite and not wb.grow(_link_radius).intersects(Rect2i(region * size, Vector2i(size, size))):
		return
	_busy = true
	var reach := int(ceil(float(_link_radius) / size))
	var tz := Time.get_ticks_usec()
	for ry in range(region.y - reach, region.y + reach + 1):
		for rx in range(region.x - reach, region.x + reach + 1):
			var r := Vector2i(rx, ry)
			if finite and not wb.intersects(Rect2i(r * size, Vector2i(size, size))):
				continue
			var p := pois.poi_in_region(r)
			if not p.is_empty():
				_link(p)
	tz = Prof.add("ensure.pois", tz)
	# Extra cities (roadmap 14.10) link like villages (laid out here when one is this near).
	if gen.sites != null:
		var area := Rect2i((region - Vector2i(reach, reach)) * size, Vector2i(size, size) * (reach * 2 + 1))
		for cp in gen.sites.city_plans_in(area):
			_link(pois.city_poi(cp))
		tz = Prof.add("ensure.cities", tz)
		# The trade roads that cross this region (layout version 4 and later): routed from plans
		# alone, so no city is laid out for them.
		_trade_build_now(Rect2i(region * size, Vector2i(size, size)).grow(_trade_margin))
		Prof.add("ensure.highways", tz)
	_busy = false


func _level_of(p: Dictionary) -> int:
	return LEVEL_ROAD if Pois.is_settlement(p) else LEVEL_PATH


## The ground a location's link may read trade roads in (its search never leaves it).
func _gate_rect(center: Vector2i) -> Rect2i:
	var m := _link_radius + _margin + 48
	return Rect2i(center - Vector2i(m, m), Vector2i(m, m) * 2)


## Connects one location to its nearest settlement (or trade road).
func _link(p: Dictionary) -> void:
	if _linked.has(p["id"]):
		return
	_linked[p["id"]] = true
	var tl0 := Time.get_ticks_usec()
	if p["type"] == "city" and p.get("tier", "") != "town" and _g().sites != null:
		_highway_gates(p)
	tl0 = Prof.add("link.gates", tl0)
	var plan := _plan_link(p)
	tl0 = Prof.add("link.plan", tl0)
	if plan.is_empty():
		return
	var start: Vector2i = plan["from"]
	var best_exit: Vector2i = plan["to"]
	var key := [start, best_exit]
	var level := _level_of(p)
	var gkey := _group_key(p, plan)
	for q in _path_group(p, plan):  # (the paths of this catchment nearer than this one first: this one joins them)
		if q["id"] == p["id"]:
			break
		_link(q)
	var route: Dictionary
	if _routes.has(key):  # (searched ahead by prelink_step)
		route = _routes[key]
		_routes.erase(key)
	else:
		route = _route(start, best_exit, level, 0, true, gkey)
	tl0 = Prof.add("link.route", tl0)
	var poly: PackedVector2Array = route.get("poly", PackedVector2Array())
	if poly.size() < 2:
		return
	_draw_poly(poly, _width_of(level), false, false, gkey)
	Prof.add("link.draw", tl0)
	var end := Vector2i(poly[poly.size() - 1].round())
	links.append({"from": start, "to": end, "kind": "road" if level == LEVEL_ROAD else "path", "a": String(p["name"]),
		"b": "road network" if bool(route.get("net", false)) else String(plan["name"])})


## Where the road of location `p` goes: {from, to, name of the settlement}, or {} for none. The goal
## is the nearest settlement's gate exit, or a point of a trade road when one is much closer.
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
	var area := Rect2i(center - Vector2i(_link_radius, _link_radius), Vector2i(_link_radius * 2, _link_radius * 2))
	var tsc := Time.get_ticks_usec()
	var cands := gen.pois.settlement_candidates(area)
	Prof.add("roads.settle_cands", tsc)
	cands.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		return Vector2(a["center"] - center).length() - float(a["reach"]) < Vector2(b["center"] - center).length() - float(b["reach"]))
	for cand in cands:
		if Vector2(cand["center"] - center).length() - float(cand["reach"]) > best_d:
			break
		if cand.has("plan") and String((cand["plan"] as Dictionary).get("type", "")) == "town":
			# A town is read from its plan (its entry and exit cells) without laying it out, so
			# a road plan near one doesn't build the town at startup (always the plan's cells,
			# built or not, so the roads are the same in any order).
			var tp: Dictionary = cand["plan"]
			if not (tp["rect"] as Rect2i).intersects(area):
				continue
			for ec: Vector2i in [tp["entry"], tp["exit"]]:
				var dt := Vector2(ec - center).length()
				if dt < best_d:
					best_d = dt
					best_exit = ec
					best_name = String(tp["name"])
			continue
		var tso := Time.get_ticks_usec()
		var q := gen.pois.settlement_of(cand)
		Prof.add("roads.settlement_of", tso)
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
	# A trade road much nearer than that settlement is joined instead (read once every trade road
	# this link could meet is built: that is what keeps the roads the same in any order).
	var is_starter_mine: bool = gen.is_finite_continent() and String(p.get("type", "")) == "mine" and (p.get("center", Vector2i.ZERO) as Vector2i) == gen.continent.starter_mine_cell
	if not is_starter_mine and gen.sites != null and gen.sites.highways_on():
		var gate := _gate_rect(center)
		if not _trade_ready(gate):
			var ttb := Time.get_ticks_usec()
			_trade_build_now(gate)
			Prof.add("roads.trade_build", ttb)
		var np := _nearest_net(center, int(_f("snap_radius", 120.0)))
		if np != NO_CELL:
			var nd := Vector2(np - center).length()
			if best_d == INF or nd < best_d * _f("prefer", 0.8):
				best_d = nd
				best_exit = np
				best_name = "trade road"
	if best_d > _link_radius:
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
var _routes: Dictionary = {}  # [from, to] -> {poly, net} searched but not yet used
var _pre_queue: Array[Vector2i] = []  # regions whose locations are still to be linked (last first)
var _pre_region := Vector2i(1 << 30, 0)
var _pre_extra := PRELINK_RING
var _pre_job: RouteJob
var _pre_poi: Dictionary = {}


## Drops a route search still under way (the job and its Roads point at each other: a cycle that would leak at exit).
func stop_prelink() -> void:
	_pre_job = null
	_hw_job = null
	_trade_job = null
	_trade_key = ""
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
		var reach := int(ceil(float(_link_radius) / pois.region)) + extra_ring
		var gen := _g()
		var finite := gen.is_finite_continent()
		var wb := gen.world_bounds()
		for dy in range(-reach, reach + 1):
			for dx in range(-reach, reach + 1):
				var r := here + Vector2i(dx, dy)
				if finite and not wb.intersects(Rect2i(r * pois.region, Vector2i(pois.region, pois.region))):
					continue
				_pre_queue.append(r)
		_pre_queue.sort_custom(func(a: Vector2i, b: Vector2i) -> bool:
			return (a - here).length_squared() > (b - here).length_squared())
	_busy = true
	# The trade roads crossing the ground round the hero first (_ensure would search them all at once).
	var ring_area := Rect2i(here * pois.region, Vector2i(pois.region, pois.region)).grow(pois.region * (1 + extra_ring) + JUMP_MARGIN)
	if not _trade_step(ring_area, t0 + budget_usec):
		_busy = false
		return
	while Time.get_ticks_usec() - t0 < budget_usec:
		if _pre_job != null:
			var tc := Time.get_ticks_usec()
			var costs_done := _pre_job.step(t0 + budget_usec)
			Prof.add("roads.costs", tc)
			if not costs_done:
				break
			if not _linked.has(_pre_poi["id"]):
				var tj := Time.get_ticks_usec()
				_routes[[_pre_job.from, _pre_job.to]] = _pre_job.route()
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
		if not _neighbours_generated(p):
			break  # (one village's ground made this call; the plan is cheap once they all are)
		# The trade roads this link may meet come first (a bit a call).
		var ttr := Time.get_ticks_usec()
		var trade_done := _trade_step(_gate_rect(p["center"]), t0 + budget_usec)
		Prof.add("roads.trade", ttr)
		if not trade_done:
			if wait_workers:
				continue
			break
		var tp := Time.get_ticks_usec()
		var plan := _plan_link(p)
		tp = Prof.add("roads.plan", tp)
		if plan.is_empty():
			_link(p)
			continue
		var todo := p
		var todo_plan := plan
		if _level_of(p) == LEVEL_PATH:
			if not _trade_step(_group_gate(plan), t0 + budget_usec):
				break
			for q in _path_group(p, plan):  # (the nearer paths of its catchment are routed first)
				if q["id"] == p["id"]:
					break
				if not _linked.has(q["id"]):
					todo = q
					todo_plan = _plan_cached(q)
					break
		_pre_poi = todo
		_pre_job = RouteJob.new(self, todo_plan["from"], todo_plan["to"], _level_of(todo), 0, true, _group_key(todo, todo_plan))
		Prof.add("roads.jobinit", tp)
	_busy = false


## Generates (poi_in_region: tens of milliseconds each) the villages _plan_link may ask about for `p`, one
## a call; true when they all are, so the plan itself is quick.
func _neighbours_generated(p: Dictionary) -> bool:
	var gen := _g()
	var center: Vector2i = p["center"]
	var area := Rect2i(center - Vector2i(_link_radius, _link_radius), Vector2i(_link_radius * 2, _link_radius * 2))
	for cand in gen.pois.settlement_candidates(area):
		if cand.has("region") and not gen.pois.is_generated(cand["region"]):
			gen.pois.poi_in_region(cand["region"])
			return false
	return true


## True once the villages _plan_link may ask about for `p` are laid out (or on the way: false).
func _neighbours_ready(p: Dictionary) -> bool:
	var center: Vector2i = p["center"]
	for cand in _g().pois.settlement_candidates(Rect2i(center - Vector2i(_link_radius, _link_radius), Vector2i(_link_radius * 2, _link_radius * 2))):
		if cand.has("region") and not _g().pois.village_ready(cand["region"]):
			return false
	return true


func _village_order(a: Dictionary, b: Dictionary) -> bool:
	var ia: Vector2i = a["id"]
	var ib: Vector2i = b["id"]
	return ia.y > ib.y or (ia.y == ib.y and ia.x > ib.x)


## A route between two cells of a level, searched in one go: {poly, net} (see RouteJob).
func _route(from: Vector2i, to: Vector2i, level: int, coarse: int = 0, use_net: bool = true, net_key: String = "") -> Dictionary:
	var job := RouteJob.new(self, from, to, level, coarse, use_net, net_key)
	job.step(1 << 62)
	return job.route()


# --- catchments: the paths that lead to one settlement merge into trunks ---

func _plan_cached(p: Dictionary) -> Dictionary:
	if not _plans.has(p["id"]):
		_plans[p["id"]] = _plan_link(p)
	return _plans[p["id"]]


## The key of the path group of `p` (all paths ending at the same cell), or "" for other levels.
func _group_key(p: Dictionary, plan: Dictionary) -> String:
	if _level_of(p) != LEVEL_PATH or plan.is_empty():
		return ""
	var to: Vector2i = plan["to"]
	return "%d,%d" % [to.x, to.y]


## Ground whose trade roads the plans of a path group read.
func _group_gate(plan: Dictionary) -> Rect2i:
	var to: Vector2i = plan["to"]
	var m := _link_radius * 2 + _margin + 48
	return Rect2i(to - Vector2i(m, m), Vector2i(m, m) * 2)


## The locations whose paths end where `plan`'s does, nearest to that end first (ties: by id), so
## each can join the paths before it. Depends on plans only, never on what is routed: the same
## whichever order places are visited in. Villages and other levels have no group.
func _path_group(p: Dictionary, plan: Dictionary) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	if _level_of(p) != LEVEL_PATH or plan.is_empty():
		return out
	var pois := _g().pois
	var to: Vector2i = plan["to"]
	var reach := int(ceil(float(_link_radius) / pois.region))
	var tr := pois.region_of(to)
	for ry in range(tr.y - reach, tr.y + reach + 1):
		for rx in range(tr.x - reach, tr.x + reach + 1):
			var r := Vector2i(rx, ry)
			if String(pois.rolled(r).get("type", "")) == "village" and not pois.is_generated(r):
				continue
			var q := pois.poi_in_region(r)
			if q.is_empty() or Pois.is_settlement(q) or NO_ROAD.has(q["type"]):
				continue
			var qp := _plan_cached(q)
			if not qp.is_empty() and qp["to"] == to:
				out.append(q)
	out.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		var da := Vector2((a["center"] as Vector2i) - to).length_squared()
		var db := Vector2((b["center"] as Vector2i) - to).length_squared()
		if da != db:
			return da < db
		return _village_order(b, a))
	return out


## True when every path of `p`'s group nearer than it is routed (so p may be searched now).
func _group_before_linked(p: Dictionary, plan: Dictionary) -> bool:
	for q in _path_group(p, plan):
		if q["id"] == p["id"]:
			return true
		if not _linked.has(q["id"]):
			return false
	return true


func _group_net_in(key: String, area: Rect2i) -> Array[Vector3i]:
	var out: Array[Vector3i] = []
	if key == "":
		return out
	for q: Vector3i in _group_net.get(key, []):
		if area.has_point(Vector2i(q.x, q.y)):
			out.append(q)
	return out


# --- trade roads (level 3) ---

var _trade_job: ChainJob
var _trade_key := ""
var _trade_poly: Dictionary = {}  # key -> PackedVector2Array searched, waiting to be drawn
var _trade_pts: Dictionary = {}  # key -> Array[Vector2i]: edge, waypoints..., edge
var _hw_cache: Dictionary = {}


## The waypoints a trade road between cities `a` and `b` (highway nodes: {id, center, rect, name})
## must pass through, in order from `a` to `b`: for each town on the way (WorldSites.town_waypoints)
## the cells where the road enters and leaves its site, the ends of the town's main street.
func trade_waypoints(a: Dictionary, b: Dictionary) -> Array[Vector2i]:
	var gen := _g()
	if gen.sites == null:
		return []
	return gen.sites.town_waypoints(a, b)


## The cells a trade road is routed through: from `a`'s site edge, via the waypoints, to `b`'s.
func _trade_points(hw: Dictionary) -> Array[Vector2i]:
	var key: String = hw["key"]
	if _trade_pts.has(key):
		return _trade_pts[key]
	var a: Dictionary = hw["a"]
	var b: Dictionary = hw["b"]
	var twp := Time.get_ticks_usec()
	var wps := trade_waypoints(a, b)
	Prof.add("roads.waypoints", twp)
	var out: Array[Vector2i] = [WorldSites.site_edge(a, (wps[0] if not wps.is_empty() else b["center"]))]
	out.append_array(wps)
	out.append(WorldSites.site_edge(b, (wps[wps.size() - 1] if not wps.is_empty() else a["center"])))
	_trade_pts[key] = out
	return out


## Ground a trade road's search covers.
func _trade_rect(hw: Dictionary) -> Rect2i:
	var pts := _trade_points(hw)
	var lo: Vector2i = pts[0]
	var hi: Vector2i = pts[0]
	for q in pts:
		lo = Vector2i(mini(lo.x, q.x), mini(lo.y, q.y))
		hi = Vector2i(maxi(hi.x, q.x), maxi(hi.y, q.y))
	var m := _trade_margin + _coarse_of(LEVEL_TRADE) + 2
	return Rect2i(lo - Vector2i(m, m), hi - lo + Vector2i(m, m) * 2 + Vector2i.ONE)


## The trade roads whose search ground meets `area`, built or not.
func _trade_near(area: Rect2i) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var gen := _g()
	if gen.sites == null or not gen.sites.highways_on():
		return out
	# (planned once for a block of ground: the plans do not change, and each search is slow)
	var block := Vector2i(floori(float(area.get_center().x) / HW_BLOCK), floori(float(area.get_center().y) / HW_BLOCK))
	var key := "%d,%d" % [block.x, block.y]
	if not _hw_cache.has(key):
		var thn := Time.get_ticks_usec()
		_hw_cache[key] = gen.sites.highways_near(Rect2i(block * HW_BLOCK, Vector2i(HW_BLOCK, HW_BLOCK)).grow(HW_REACH))
		Prof.add("roads.highways_near", thn)
	for hw: Dictionary in _hw_cache[key]:
		if _trade_rect(hw).intersects(area):
			out.append(hw)
	return out


## True when every trade road near `area` is built.
func _trade_ready(area: Rect2i) -> bool:
	for hw in _trade_near(area):
		if not _linked.has(String(hw["key"])):
			return false
	return true


## Builds the trade roads near `area` (all at once).
func _trade_build_now(area: Rect2i) -> void:
	for hw in _trade_near(area):
		_highway(hw)


## Searches the trade roads near `area` a bit a call; true once all are built.
func _trade_step(area: Rect2i, until_usec: int) -> bool:
	for hw in _trade_near(area):
		var key := String(hw["key"])
		if _linked.has(key):
			continue
		if _trade_job == null or _trade_key != key:
			_trade_job = ChainJob.new(self, _trade_points(hw))
			_trade_key = key
		var tc := Time.get_ticks_usec()
		var done := _trade_job.step(until_usec)
		Prof.add("roads.hwcosts", tc)
		if not done:
			return false
		_trade_poly[key] = _trade_job.poly()
		_trade_job = null
		_trade_key = ""
		var tb := Time.get_ticks_usec()
		_highway(hw)
		Prof.add("roads.hwdraw", tb)
		if Time.get_ticks_usec() >= until_usec:
			return _trade_ready(area)
	return true


## A trade road between two cities (see WorldSites.highways_near): routed through its waypoints from
## the edge of one site to the edge of the other (once per pair). Home city ends join the home exits
## at once; an extra city's stretch inside its site is _highway_gates, drawn when the city is laid out.
func _highway(hw: Dictionary) -> void:
	var key: String = hw["key"]
	if _linked.has(key):
		return
	_linked[key] = true
	var gen := _g()
	var a: Dictionary = hw["a"]
	var b: Dictionary = hw["b"]
	var poly: PackedVector2Array
	if _trade_poly.has(key):  # (searched ahead)
		poly = _trade_poly[key]
		_trade_poly.erase(key)
	else:
		var job := ChainJob.new(self, _trade_points(hw))
		job.step(1 << 62)
		poly = job.poly()
	if poly.size() < 2:
		return
	var width := _width_of(LEVEL_TRADE)
	_draw_poly(poly, width, true, true)
	links.append({"from": Vector2i(poly[0].round()), "to": Vector2i(poly[poly.size() - 1].round()), "kind": "highway", "a": String(a["name"]), "b": String(b["name"])})
	for n in [a, b]:
		if n.get("home", false):
			_highway_gate_stretch(n, (b if n["id"] == a["id"] else a)["center"], width, gen.town)


## The stretches of the trade roads that end at extra city `p` (a POI), from its site edge to its
## nearest gate exit; the city is laid out, so its exits are known.
func _highway_gates(p: Dictionary) -> void:
	var gen := _g()
	if not gen.sites.highways_on():
		return
	var plan := gen.sites.city_plan(gen.sites.city_region_of(p["center"]))
	if plan.is_empty():
		return
	var width := _width_of(LEVEL_TRADE)
	for hp in gen.sites.highway_partners(plan):
		var key := "gate|%s|%s" % [hp["key"], str(plan["id"])]
		if _linked.has(key):
			continue
		_linked[key] = true
		_highway_gate_stretch(plan, (hp["other"] as Dictionary)["center"], width, p["town"])


## The two ends [edge, gate exit] of a trade road's stretch inside a city's site, or [] when it has no exit.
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
	var route: Dictionary
	if _routes.has([edge, start]):  # (searched ahead by warm_step)
		route = _routes[[edge, start]]
		_routes.erase([edge, start])
	else:
		route = _route(edge, start, LEVEL_ROAD, 0, false)
	var poly: PackedVector2Array = route.get("poly", PackedVector2Array())
	if poly.size() >= 2:
		_draw_poly(poly, width, false, false)


## How hard a stretch of land is to build a road across.
func _cost(gen: WorldGenerator, cell: Vector2i) -> float:
	if gen.is_finite_continent() and (not gen.world_bounds().has_point(cell) or gen.is_ocean(cell) or not gen.is_mainland(cell)):
		return 1.0e7
	var c: Dictionary = _cfg.get("cost", {})
	if gen.town.contains(cell) or (gen.sites != null and not gen.sites.city_plan_at(cell).is_empty()):
		return float(c.get("settled", 1.0))
	var p := gen.pois.poi_at(cell)
	if not p.is_empty() and p["type"] != "village":
		return float(c.get("other_location", 30.0))  # go round other locations
	match gen.natural_tile(cell):
		WorldGenerator.Tile.WATER:
			if gen.water != null and gen.water.in_lake(cell.x, cell.y):
				return float(c.get("lake", 400.0))  # (biome scale 3: go round a lake; a river may be crossed, later by a bridge)
			return float(c.get("water", 14.0))
		WorldGenerator.Tile.MARSH:
			return 2.2  # roads may cross a marsh (a causeway)
		WorldGenerator.Tile.ROCK:
			return float(c.get("rock", 6.0))
		WorldGenerator.Tile.TREE:
			return float(c.get("tree", 2.0))
		WorldGenerator.Tile.SAND:
			return float(c.get("sand", 1.4))
	return float(c.get("base", 1.0)) + float(c.get("danger", 0.4)) * gen.biome_danger(gen.biome_at(cell))


## Cost of a coarse cell for a trade road: the land only (no location lookups, which would build every
## region on the way), so the route stays cheap over a thousand tiles.
func _highway_cost(gen: WorldGenerator, cell: Vector2i) -> float:
	if gen.is_finite_continent() and (not gen.world_bounds().has_point(cell) or gen.is_ocean(cell) or not gen.is_mainland(cell)):
		return 1.0e7
	var c: Dictionary = _cfg.get("trade_cost", {})
	# (round the locations, from their dice alone: a road across one is lost under its cleared ground)
	var avoid := int(c.get("location_avoid", 26))
	var here := gen.pois.region_of(cell)
	for dy in range(-1, 2):
		for dx in range(-1, 2):
			var ro := gen.pois.rolled(here + Vector2i(dx, dy))
			if not bool(ro["nothing"]) and absi((ro["center"] as Vector2i).x - cell.x) <= avoid and absi((ro["center"] as Vector2i).y - cell.y) <= avoid:
				return float(c.get("location_cost", 30.0))
	match gen.natural_tile(cell):
		WorldGenerator.Tile.WATER:
			if gen.water != null and gen.water.in_lake(cell.x, cell.y):
				return float(c.get("lake", 400.0))  # (biome scale 3: go round a lake; a river may be crossed, later by a bridge)
			return float(c.get("water", 14.0))
		WorldGenerator.Tile.MARSH:
			return 2.0
		WorldGenerator.Tile.ROCK:
			return float(c.get("rock", 8.0))
		WorldGenerator.Tile.TREE:
			return float(c.get("tree", 1.6))
		WorldGenerator.Tile.SAND:
			return float(c.get("sand", 1.3))
	return float(c.get("base", 1.0)) + float(c.get("danger", 0.3)) * gen.biome_danger(gen.biome_at(cell))


# --- the network of trade roads (what lower levels merge into) ---

## Notes a cell of a trade road.
func _net_add(c: Vector2i, width: int) -> void:
	var b := Vector2i(floori(float(c.x) / NET_BUCKET), floori(float(c.y) / NET_BUCKET))
	if not _net.has(b):
		_net[b] = []
	(_net[b] as Array).append(Vector3i(c.x, c.y, width))


## The points of the trade roads inside `area`.
func _net_in(area: Rect2i) -> Array[Vector3i]:
	var out: Array[Vector3i] = []
	var b0 := Vector2i(floori(float(area.position.x) / NET_BUCKET), floori(float(area.position.y) / NET_BUCKET))
	var b1 := Vector2i(floori(float(area.end.x) / NET_BUCKET), floori(float(area.end.y) / NET_BUCKET))
	for by in range(b0.y, b1.y + 1):
		for bx in range(b0.x, b1.x + 1):
			for q: Vector3i in _net.get(Vector2i(bx, by), []):
				if area.has_point(Vector2i(q.x, q.y)):
					out.append(q)
	return out


## The point of a trade road nearest to `from` within `radius` tiles (ties: the lower cell), or NO_CELL.
func _nearest_net(from: Vector2i, radius: int) -> Vector2i:
	var best := NO_CELL
	var best_d := INF
	for q in _net_in(Rect2i(from - Vector2i(radius, radius), Vector2i(radius, radius) * 2 + Vector2i.ONE)):
		var c := Vector2i(q.x, q.y)
		var d := Vector2(c - from).length_squared()
		if d > float(radius * radius):
			continue
		if d < best_d or (d == best_d and (c.x < best.x or (c.x == best.x and c.y < best.y))):
			best_d = d
			best = c
	return best


# --- routing ---

## A route search that can be spread over frames: the costs of the grid's cells are asked for bit by
## bit, then the path is searched (a turn-penalised A* on 8 neighbours) a bit a call, then shortened
## and rounded. route() gives {poly (PackedVector2Array of tiles), net (it ended on a trade road)}.
class RouteJob:
	const DIRS: Array[Vector2i] = [Vector2i(1, 0), Vector2i(1, 1), Vector2i(0, 1), Vector2i(-1, 1), Vector2i(-1, 0), Vector2i(-1, -1), Vector2i(0, -1), Vector2i(1, -1)]
	var from: Vector2i
	var to: Vector2i
	var touched_net := false
	var _roads: Roads
	var _level: int
	var _coarse: int
	var _use_net: bool
	var _origin: Vector2i
	var _w: int
	var _h: int
	var _cost := PackedFloat32Array()
	var _net := PackedByteArray()
	var _net_pts: Array[Vector3i] = []
	var _next := 0
	var _phase := 0
	var _gscore := PackedFloat32Array()
	var _parent := PackedInt32Array()
	var _pdir := PackedByteArray()
	var _closed := PackedByteArray()
	var _heap_f := PackedFloat32Array()
	var _heap_i := PackedInt32Array()
	var _sid := 0
	var _gid := 0
	var _end := -1
	var _poly := PackedVector2Array()

	func _init(roads: Roads, from_cell: Vector2i, to_cell: Vector2i, level: int, coarse: int = 0, use_net: bool = true, net_key: String = "") -> void:
		_roads = roads
		from = from_cell
		to = to_cell
		_level = level
		_coarse = coarse if coarse > 0 else roads._coarse_of(level)
		_use_net = use_net and level < Roads.LEVEL_TRADE
		var m := roads._trade_margin if level == Roads.LEVEL_TRADE else roads._margin
		var lo := Vector2i(mini(from.x, to.x), mini(from.y, to.y)) - Vector2i(m, m)
		var hi := Vector2i(maxi(from.x, to.x), maxi(from.y, to.y)) + Vector2i(m, m)
		_origin = Vector2i(floori(float(lo.x) / _coarse), floori(float(lo.y) / _coarse))
		var c1 := Vector2i(floori(float(hi.x) / _coarse), floori(float(hi.y) / _coarse))
		_w = c1.x - _origin.x + 1
		_h = c1.y - _origin.y + 1
		_cost.resize(_w * _h)
		_net.resize(_w * _h)
		if _use_net:
			_net_pts = roads._net_in(Rect2i(lo, hi - lo + Vector2i.ONE))
			_net_pts.append_array(roads._group_net_in(net_key, Rect2i(lo, hi - lo + Vector2i.ONE)))
			for q in _net_pts:
				var i := _index_of(Vector2i(q.x, q.y))
				if i >= 0:
					_net[i] = 1

	func _index_of(tile: Vector2i) -> int:
		var cc := Vector2i(floori(float(tile.x) / _coarse), floori(float(tile.y) / _coarse)) - _origin
		if cc.x < 0 or cc.y < 0 or cc.x >= _w or cc.y >= _h:
			return -1
		return cc.y * _w + cc.x

	func _center_of(id: int) -> Vector2:
		return Vector2((_origin + Vector2i(id % _w, id / _w)) * _coarse) + Vector2(_coarse, _coarse) * 0.5

	## Works until `until_usec` (Time.get_ticks_usec()); true once the route is done.
	func step(until_usec: int) -> bool:
		if _phase == 0:
			# (the cost of a cell is worked out when the search first reads it: a search takes in a small part of the
			# ground its box covers, and the trade roads' box is wide)
			_cost.fill(-1.0)
			_phase = 1
			_begin()
		if _phase == 1:
			var ts := Time.get_ticks_usec()
			var found := _search(until_usec)
			Prof.add("roads.rsearch", ts)
			if not found:
				return false
			_phase = 2
			ts = Time.get_ticks_usec()
			_finish()
			Prof.add("roads.rfinish", ts)
		return true

	## The cost of a coarse cell, worked out the first time it is read.
	func _cost_of(id: int) -> float:
		var c := _cost[id]
		if c >= 0.0:
			return c
		var tcost := Time.get_ticks_usec()
		var gen := _roads._g()
		var cell := (_origin + Vector2i(id % _w, id / _w)) * _coarse + Vector2i(_coarse / 2, _coarse / 2)
		c = _roads._highway_cost(gen, cell) if _level == Roads.LEVEL_TRADE else _roads._cost(gen, cell)
		if _net[id] == 1:
			c *= _roads._f("network_discount", 0.6)
		_cost[id] = c
		Prof.add("roads.rcost", tcost)
		return c

	func route() -> Dictionary:
		return {"poly": _poly, "net": touched_net}

	func _begin() -> void:
		var n := _w * _h
		_gscore.resize(n)
		_gscore.fill(INF)
		_parent.resize(n)
		_parent.fill(-1)
		_pdir.resize(n)
		_pdir.fill(255)
		_closed.resize(n)
		_closed.fill(0)
		_sid = maxi(0, _index_of(from))
		_gid = maxi(0, _index_of(to))
		_gscore[_sid] = 0.0
		_push(_h_of(_sid), _sid)

	func _h_of(id: int) -> float:
		var dx := absi(id % _w - _gid % _w)
		var dy := absi(id / _w - _gid / _w)
		return (maxi(dx, dy) + 0.41421356 * mini(dx, dy)) * _coarse

	func _search(until_usec: int) -> bool:
		var pen := _roads._f("turn_penalty", 0.35) * _coarse
		var gap := int(_roads._f("network_min_gap", 3.0))
		var sx := _sid % _w
		var sy := _sid / _w
		var count := 0
		while not _heap_i.is_empty():
			var id := _pop()
			if _closed[id] == 1:
				continue
			_closed[id] = 1
			if id == _gid:
				_end = id
				return true
			var ix := id % _w
			var iy := id / _w
			if _net[id] == 1 and maxi(absi(ix - sx), absi(iy - sy)) >= gap:
				_end = id
				touched_net = true
				return true
			var pd := _pdir[id]
			var g0 := _gscore[id]
			var c0 := _cost_of(id)
			for d in 8:
				var nx := ix + DIRS[d].x
				var ny := iy + DIRS[d].y
				if nx < 0 or ny < 0 or nx >= _w or ny >= _h:
					continue
				var nid := ny * _w + nx
				if _closed[nid] == 1:
					continue
				var step_len := (1.0 if (d & 1) == 0 else 1.41421356) * _coarse
				var ng := g0 + step_len * (c0 + _cost_of(nid)) * 0.5
				if pd != 255:
					var diff := absi(d - pd)
					if diff > 4:
						diff = 8 - diff
					ng += pen * diff
				if ng < _gscore[nid]:
					_gscore[nid] = ng
					_parent[nid] = id
					_pdir[nid] = d
					_push(ng + _h_of(nid), nid)
			count += 1
			if (count & 31) == 0 and Time.get_ticks_usec() >= until_usec:
				return false
		return true  # (no way: _end stays -1)

	func _push(f: float, id: int) -> void:
		_heap_f.append(f)
		_heap_i.append(id)
		var i := _heap_i.size() - 1
		while i > 0:
			var p := (i - 1) >> 1
			if _heap_f[p] <= f:
				break
			_heap_f[i] = _heap_f[p]
			_heap_i[i] = _heap_i[p]
			i = p
		_heap_f[i] = f
		_heap_i[i] = id

	func _pop() -> int:
		var top := _heap_i[0]
		var last_f: float = _heap_f[_heap_f.size() - 1]
		var last_i: int = _heap_i[_heap_i.size() - 1]
		_heap_f.resize(_heap_f.size() - 1)
		_heap_i.resize(_heap_i.size() - 1)
		var n := _heap_i.size()
		if n > 0:
			var i := 0
			while true:
				var c := 2 * i + 1
				if c >= n:
					break
				if c + 1 < n and _heap_f[c + 1] < _heap_f[c]:
					c += 1
				if _heap_f[c] >= last_f:
					break
				_heap_f[i] = _heap_f[c]
				_heap_i[i] = _heap_i[c]
				i = c
			_heap_f[i] = last_f
			_heap_i[i] = last_i
		return top

	## Waypoints (tiles) -> shortened -> rounded.
	func _finish() -> void:
		if _end < 0:
			return
		var ids: Array[int] = []
		var at := _end
		while at >= 0:
			ids.append(at)
			at = _parent[at]
		ids.reverse()
		var pts: Array[Vector2] = [Vector2(from)]
		for k in range(1, ids.size() - 1):
			pts.append(_center_of(ids[k]))
		if touched_net:
			pts.append(_snap_to_net(_center_of(_end)))
		else:
			pts.append(Vector2(to))
		pts = _pull(pts)
		_poly = _round(pts)

	## The trade-road point nearest to `p` (ties: the lower cell).
	func _snap_to_net(p: Vector2) -> Vector2:
		var best := p
		var best_d := INF
		var best_c := Vector2i.ZERO
		for q in _net_pts:
			var c := Vector2i(q.x, q.y)
			var d := p.distance_squared_to(Vector2(c))
			if d < best_d or (d == best_d and (c.x < best_c.x or (c.x == best_c.x and c.y < best_c.y))):
				best_d = d
				best_c = c
				best = Vector2(c)
		return best

	func _cost_at(p: Vector2) -> float:
		var i := _index_of(Vector2i(p.floor()))
		return _cost_of(i) if i >= 0 else 30.0

	## String-pull: from each anchor the farthest waypoint a straight line reaches without costing
	## (much) more than the searched stretch (extended waypoint by waypoint until two in a row fail).
	func _pull(pts: Array[Vector2]) -> Array[Vector2]:
		var out: Array[Vector2] = [pts[0]]
		var n := pts.size()
		var ahead := int(_roads._f("los_ahead", 24.0))
		var slack := _roads._f("los_slack", 1.04)
		var i := 0
		while i < n - 1:
			var best := i + 1
			var pc := _line_cost(pts[i], pts[i + 1])
			var misses := 0
			var j := i + 2
			while j <= mini(n - 1, i + ahead):
				pc += _line_cost(pts[j - 1], pts[j])
				if _line_cost(pts[i], pts[j]) <= pc * slack:
					best = j
					misses = 0
				else:
					misses += 1
					if misses > 1:
						break
				j += 1
			out.append(pts[best])
			i = best
		return out

	## What a straight line from `a` to `b` costs (the coarse cells' costs along it).
	func _line_cost(a: Vector2, b: Vector2) -> float:
		var seg_len := a.distance_to(b)
		var k := maxi(1, ceili(seg_len / (_coarse * 0.5)))
		var seg := seg_len / k
		var sc := 0.0
		var prev_c := _cost_at(a)
		for s in range(1, k + 1):
			var c := _cost_at(a.lerp(b, float(s) / k))
			sc += seg * (prev_c + c) * 0.5
			prev_c = c
		return sc

	## Rounds every corner with a quadratic curve (at most `corner_radius` tiles from the corner on each side).
	func _round(pts: Array[Vector2]) -> PackedVector2Array:
		var out := PackedVector2Array()
		var radius := _roads._f("corner_radius", 14.0)
		var step := _roads._f("curve_step", 1.5)
		out.append(pts[0])
		for k in range(1, pts.size() - 1):
			var p := pts[k]
			var l1 := p.distance_to(pts[k - 1])
			var l2 := p.distance_to(pts[k + 1])
			if l1 < 0.01 or l2 < 0.01:
				continue
			var r := minf(radius, minf(l1, l2) * 0.5)
			if r < 0.75:
				out.append(p)
				continue
			var e := p + (pts[k - 1] - p) / l1 * r
			var x := p + (pts[k + 1] - p) / l2 * r
			var steps := maxi(2, ceili(r * 2.0 / step))
			for s in range(0, steps + 1):
				var t := float(s) / steps
				out.append(e * ((1.0 - t) * (1.0 - t)) + p * (2.0 * t * (1.0 - t)) + x * (t * t))
		out.append(pts[pts.size() - 1])
		return out


## Routes a trade road leg by leg (between its waypoints); poly() is the whole line, empty when a
## leg finds no way.
class ChainJob:
	var _pts: Array[Vector2i]
	var _roads: Roads
	var _leg := 0
	var _job: RouteJob
	var _out := PackedVector2Array()
	var _failed := false

	func _init(roads: Roads, pts: Array[Vector2i]) -> void:
		_roads = roads
		_pts = pts

	func step(until_usec: int) -> bool:
		while _leg < _pts.size() - 1 and not _failed:
			if _job == null:
				_job = RouteJob.new(_roads, _pts[_leg], _pts[_leg + 1], Roads.LEVEL_TRADE)
			if not _job.step(until_usec):
				return false
			var r: PackedVector2Array = _job.route()["poly"]
			if r.size() < 2:
				_failed = true
			else:
				_out.append_array(r if _out.is_empty() else r.slice(1))
			_job = null
			_leg += 1
		return true

	func poly() -> PackedVector2Array:
		return PackedVector2Array() if _failed else _out


## Paints a rounded line of road `width` tiles wide (skipping town and location areas, which have
## their own streets). `outer`: a trade road stops at an extra city's site (the inside is
## _highway_gates'); `register`: its cells become part of the trade network lower levels merge into.
func _draw_poly(poly: PackedVector2Array, width: int, outer: bool, register: bool, group_key: String = "") -> void:
	var prev := Vector2i(poly[0].round())
	for i in range(1, poly.size()):
		var cur := Vector2i(poly[i].round())
		_draw_line(prev, cur, width, outer, register, group_key)
		prev = cur


## Paints a straight stretch of road `width` tiles wide.
func _draw_line(a: Vector2i, b: Vector2i, width: int, outer: bool, register: bool, group_key: String = "") -> void:
	var gen := _g()
	var steps := maxi(absi(b.x - a.x), absi(b.y - a.y))
	var painted := maxi(width, MIN_PAINTED)  # (a path is laid 2 tiles wide but stays a path: one tile only touched at corners on a slant)
	var shift := (painted - 1) / 2
	for i in steps + 1:
		var t := float(i) / maxf(1.0, steps)
		var c := Vector2i(Vector2(a).lerp(Vector2(b), t).round())
		if register:
			_net_add(c, width)
		if group_key != "":
			if not _group_net.has(group_key):
				_group_net[group_key] = []
			(_group_net[group_key] as Array).append(Vector3i(c.x, c.y, width))
		var risky := _hazard(c)
		for dy in painted:
			for dx in painted:
				var cell := c + Vector2i(dx - shift, dy - shift)
				if gen.is_finite_continent() and (not gen.world_bounds().has_point(cell) or gen.is_ocean(cell)):
					continue
				if risky:
					# (the town has its own streets; the open ground round it is for the road to cross)
					if gen.town.contains(cell) and gen.town.kind_at(cell) != SettlementTown.Kind.CLEARING:
						continue
					if outer and gen.sites != null and not gen.sites.city_plan_at(cell).is_empty():
						continue  # (a trade road stops at an extra city's site; the inside is _highway_gates')
					var here := gen.pois.poi_at(cell)
					if not here.is_empty() and not ((here["type"] == "city" or here["type"] == "town") and (here["town"] as SettlementTown).kind_at(cell) == SettlementTown.Kind.CLEARING):
						continue  # (an extra city's open ground is crossed like the home city's)
				var chunk := Vector2i(floori(float(cell.x) / CHUNK), floori(float(cell.y) / CHUNK))
				if not _cells.has(chunk):
					_cells[chunk] = {}
				var cc: Dictionary = _cells[chunk]
				if int(cc.get(cell, 0)) < width:  # (the wider road wins where two meet)
					cc[cell] = width


var _hazards: Dictionary = {}  # region -> Array[Rect2i]: ground a road must check cell by cell


## True when cells round `c` may be in a town, a city's site or a location (which the road skips).
func _hazard(c: Vector2i) -> bool:
	var gen := _g()
	var r := gen.pois.region_of(c)
	if not _hazards.has(r):
		var list: Array[Rect2i] = []
		var rr := Rect2i(r * gen.pois.region, Vector2i(gen.pois.region, gen.pois.region))
		if rr.intersects(gen.town.clearing.grow(8)):
			list.append(gen.town.clearing.grow(8))
		if gen.sites != null:
			for cp in gen.sites.city_plans_in(rr.grow(8)):
				list.append((cp["rect"] as Rect2i).grow(8))
		var poi := gen.pois.poi_in_region(r)
		if not poi.is_empty():
			list.append((poi["rect"] as Rect2i).grow(8))
		for v: Array in gen.pois.spills(r):
			list.append((v[1] as Rect2i).grow(8))
		_hazards[r] = list
	for rect: Rect2i in _hazards[r]:
		if rect.has_point(c):
			return true
	return false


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


## How wide the way through `cell` is: 3 on a trade road, 2 on a road, 1 on a path, 0 off the roads.
func width_at(cell: Vector2i) -> int:
	if not is_road(cell):
		return 0
	var chunk := Vector2i(floori(float(cell.x) / CHUNK), floori(float(cell.y) / CHUNK))
	return int((_cells.get(chunk, {}) as Dictionary).get(cell, 1))


## What kind of way runs through `cell`: KIND_NONE, KIND_PATH, KIND_ROAD or KIND_TRADE (for the art).
func kind_at(cell: Vector2i) -> int:
	var w := width_at(cell)
	if w <= 0:
		return KIND_NONE
	if w >= _width_of(LEVEL_TRADE):
		return KIND_TRADE
	if w >= _width_of(LEVEL_ROAD):
		return KIND_ROAD
	return KIND_PATH
