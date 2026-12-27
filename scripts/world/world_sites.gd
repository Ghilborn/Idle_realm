class_name WorldSites
extends RefCounted
## Where settlements go (roadmap 14.10), tuned in data/world_sites.json: rare extra cities and
## the kind of every village, both read from the land. Pure, deterministic from the world seed
## (hashes of seed, region and salt; never the global RNG) and lazy: a city region is planned
## the first time a cell in or near it is asked about, and a city is only laid out (SettlementTown,
## a few seconds) when something needs its streets: Pois builds it on the first query inside its
## site. The home city at the origin is SettlementTown.home and is not planned here.
##
## A city plan is {id, region, center, rect, kind, name, score, priority}; `id` is the POI id the
## city is known by (Pois turns plans into "city" locations: Vector2i offset by CITY_ID_BASE so it
## never meets a POI region).

const DATA_PATH := "res://data/world_sites.json"
const CITY_ID_BASE := 1 << 24  # city POI ids: Vector2i(CITY_ID_BASE + region.x, region.y)

static var _data: Dictionary = {}

var _gen_ref: WeakRef
var city_region := 1280
var _city_cfg: Dictionary
var _village_cfg: Dictionary
var _city_half := 120  # half the city site (settlements.json tiers.city.site / 2)
var _candidates: Dictionary = {}  # city region -> best scored spot {center, score, kind, priority} or {}
var _plans: Dictionary = {}  # city region -> plan or {}
var _cont_cities_ready := false
var _cont_cities: Array[Dictionary] = []
var _dry_core := 50.0
var _dry_fade := 40.0
var _dry_reach := 90.0  # (core + fade)
## Guards _plans and _candidates: a city layout runs on a worker thread (see prefetch) and reads
## the plans through dry_weight while the main thread may be planning other regions. (Mutex is
## re-entrant, so city_plan may take it again through _candidate.)
var _lock := Mutex.new()
var _jobs: Dictionary = {}  # city id -> _CityJob (laid out in the background, or done)
var _prefetch_cell := Vector2i.ZERO
var _prefetch_tick := 0
var _delivered: Dictionary = {}  # city id -> true: its town went to the caller (never started again)


## One extra city being laid out on a worker thread. `town` is set by the worker as its last act;
## the main thread reads it only once the task is complete (or waited for).
class _CityJob extends RefCounted:
	var task := -1
	var town: SettlementTown


static func data() -> Dictionary:
	if _data.is_empty():
		_data = GameData.load_json(DATA_PATH)
	return _data


func _init(generator: WorldGenerator) -> void:
	_gen_ref = weakref(generator)
	_city_cfg = data().get("cities", {})
	_village_cfg = data().get("villages", {})
	city_region = maxi(256, int(_city_cfg.get("region", 1280)))
	var sdata := GameData.load_json(Settlement.LAYOUT_DATA_PATH)
	_city_half = SettlementLayout.site_size_for("city", sdata).x / 2
	var dry: Dictionary = _city_cfg.get("dry", {})
	_dry_core = GameData.num(dry, "core", 50.0)
	_dry_fade = maxf(1.0, GameData.num(dry, "fade", 40.0))
	_dry_reach = _dry_core + _dry_fade
	_init_towns()


func _g() -> WorldGenerator:
	return _gen_ref.get_ref() as WorldGenerator


func village_cfg() -> Dictionary:
	return _village_cfg


func city_region_of(cell: Vector2i) -> Vector2i:
	return Vector2i(floori(float(cell.x) / city_region), floori(float(cell.y) / city_region))


static func is_city_id(id: Vector2i) -> bool:
	return id.x >= CITY_ID_BASE / 2


# --- laying cities out in the background (roadmap 14.5 load hitches) ----------------------------

## The town of a planned extra city: the one a worker thread laid out (waiting for it if it is
## still running), else laid out now. The layout is a pure function of the world seed and the plan,
## so the result is identical whenever and wherever it is made.
func town_for(plan: Dictionary) -> SettlementTown:
	var id: Vector2i = plan["id"]
	_delivered[id] = true
	var job: _CityJob = _jobs.get(id)
	if job == null:
		return _make_town(_g(), plan)
	_jobs.erase(id)
	ThreadJobs.wait(job.task)
	return job.town


## Starts laying out `plan`'s city on a worker thread (no-op when it is under way or done).
func prefetch(plan: Dictionary) -> void:
	var id: Vector2i = plan["id"]
	if _jobs.has(id) or _delivered.has(id):
		return
	# Everything the worker reads that could still change is made here, on the main thread: the
	# plans round the site (SiteSampler asks dry_weight, which plans regions), the lazy data files.
	city_plans_in(plan["rect"] as Rect2i, 1)
	warm_statics()
	var job := _CityJob.new()
	_jobs[id] = job
	job.task = ThreadJobs.start(_run_job.bind(job, _g(), plan), "city layout")


func _run_job(job: _CityJob, gen: WorldGenerator, plan: Dictionary) -> void:
	job.town = _make_town(gen, plan)


static func _make_town(gen: WorldGenerator, plan: Dictionary) -> SettlementTown:
	return SettlementTown.city(gen, plan["center"], plan["id"], String(plan["name"]), kind_overrides(String(plan.get("kind", ""))))


## The overrides of a city kind (data cities.kinds), or {} when kinds are off for this world:
## layout versions before cities.kinds_min_version keep their cities as they were.
static func kind_overrides(kind: String) -> Dictionary:
	var cfg: Dictionary = data().get("cities", {})
	if BuildingShape.layout_version < int(cfg.get("kinds_min_version", 4)):
		return {}
	return (cfg.get("kinds", {}) as Dictionary).get(kind, {})


## settlements.json with a city kind's overrides applied (see data "_kinds"); `base` is not changed.
static func apply_kind(base: Dictionary, over: Dictionary) -> Dictionary:
	var out := base.duplicate(true)
	var city_tier: Dictionary = out["tiers"]["city"]
	var tier_over: Dictionary = (over.get("tier", {}) as Dictionary).duplicate(true)
	var counts: Dictionary = tier_over.get("districts", {})
	tier_over.erase("districts")
	city_tier.merge(tier_over, true)
	var dc: Dictionary = (city_tier["districts"] as Dictionary).duplicate()
	dc.merge(counts, true)
	city_tier["districts"] = dc
	for dtype: String in over.get("districts", {}):
		var d: Dictionary = (out["districts"] as Dictionary).get(dtype, {})
		d.merge((over["districts"][dtype] as Dictionary).duplicate(true), true)
		out["districts"][dtype] = d
	for dtype: String in over.get("required", {}):
		out["required"][dtype] = (over["required"][dtype] as Array).duplicate()
	return out


## Loads the lazy static data the layout reads, so the worker only ever reads it.
static func warm_statics() -> void:
	Settlement.catalogue()
	SettlementTown.people()
	SettlementTown.roles_data()
	SettlementTown.services_data()
	InteriorLayout.rules()
	IslandCurve.cfg()
	data()


## Called every frame with the hero's cell (cheap): once the hero has moved a little, starts the
## nearest city within `prefetch_radius` that has not been laid out, one at a time.
func prefetch_near(cell: Vector2i) -> void:
	_prefetch_tick += 1
	if _prefetch_tick < 20:
		return  # (a look every third of a second is plenty)
	_prefetch_tick = 0
	_prefetch_cell = cell
	if Dungeons.is_dungeon(cell) or Upstairs.is_upstairs(cell):
		return
	for id: Vector2i in _jobs.keys():
		if not ThreadJobs.is_done((_jobs[id] as _CityJob).task):
			return  # one worker at a time
	var radius := int(_city_cfg.get("prefetch_radius", 1100))
	for plan in cities_near(cell, radius):
		if not _jobs.has(plan["id"]) and not _delivered.has(plan["id"]):
			prefetch(plan)
			return


## True when `plan`'s background layout has finished (false when none is under way).
func prefetch_done(plan: Dictionary) -> bool:
	var job: _CityJob = _jobs.get(plan["id"])
	return job != null and ThreadJobs.is_done(job.task)


## Waits for every background layout (tests, shutdown).
func wait_all() -> void:
	for id: Vector2i in _jobs.keys():
		ThreadJobs.wait((_jobs[id] as _CityJob).task)


# --- cities -----------------------------------------------------------------------------------

## The city planned in a city region (cheap after the first call: no layout), or {}.
func city_plan(r: Vector2i) -> Dictionary:
	_lock.lock()
	var plan := _city_plan_locked(r)
	_lock.unlock()
	return plan


func _continental_city_plans() -> Array[Dictionary]:
	_lock.lock()
	var res := _continental_city_plans_locked()
	_lock.unlock()
	return res


func _continental_city_plans_locked() -> Array[Dictionary]:
	if _cont_cities_ready:
		return _cont_cities
	_cont_cities_ready = true
	var g := _g()
	if g == null or not g.is_finite_continent():
		return _cont_cities
	var used_regions := {}
	for i in g.continent.major_cities.size():
		var mc: Dictionary = g.continent.major_cities[i]
		var center: Vector2i = mc["cell"]
		var r := city_region_of(center)
		while used_regions.has(r):
			r.x += 1
		used_regions[r] = true
		var sc := score_city(center)
		var kind := String(sc.get("kind", ""))
		if kind == "":
			kind = "port" if g.continent.mainland_sdf(float(center.x), float(center.y)) < 110.0 else "market"
		var rect := Rect2i(center - Vector2i(_city_half, _city_half), Vector2i(_city_half * 2, _city_half * 2))
		var plan := {
			"id": Vector2i(CITY_ID_BASE + r.x, r.y),
			"region": r,
			"center": center,
			"rect": rect,
			"kind": kind,
			"score": float(sc.get("score", 1.0)),
			"priority": 10.0 - float(i),
			"name": _city_name(r),
		}
		_cont_cities.append(plan)
		_plans[r] = plan
	return _cont_cities


func _city_plan_locked(r: Vector2i) -> Dictionary:
	var g := _g()
	if g != null and g.is_finite_continent():
		_continental_city_plans_locked()
		return _plans.get(r, {})
	if _plans.has(r):
		return _plans[r]
	var c := _candidate(r)
	var plan := {}
	if not c.is_empty():
		# Spacing: a higher-priority candidate nearby wins (candidates, not plans, so no chains).
		var spacing := float(_city_cfg.get("min_spacing", 850))
		var reach := int(ceil(spacing / city_region))
		var ok := true
		for dy in range(-reach, reach + 1):
			for dx in range(-reach, reach + 1):
				if (dx == 0 and dy == 0) or not ok:
					continue
				var o := _candidate(r + Vector2i(dx, dy))
				if o.is_empty():
					continue
				if Vector2(o["center"] - c["center"]).length() < spacing and _outranks(o, c):
					ok = false
		if ok:
			var center: Vector2i = c["center"]
			plan = {"id": Vector2i(CITY_ID_BASE + r.x, r.y), "region": r, "center": center,
				"rect": Rect2i(center - Vector2i(_city_half, _city_half), Vector2i(_city_half * 2, _city_half * 2)),
				"kind": c["kind"], "score": c["score"], "priority": c["priority"], "name": _city_name(r)}
	_plans[r] = plan
	return plan


static func _outranks(a: Dictionary, b: Dictionary) -> bool:
	return float(a["priority"]) > float(b["priority"]) or (float(a["priority"]) == float(b["priority"]) and String(a["center"]) < String(b["center"]))


## The planned city whose site holds `cell`, or {}.
func city_plan_at(cell: Vector2i) -> Dictionary:
	var g := _g()
	if g != null and g.is_finite_continent():
		for p in _continental_city_plans():
			if (p["rect"] as Rect2i).has_point(cell):
				return p
		return {}
	if Vector2(cell).length() + _city_half * 1.42 < float(_city_cfg.get("home_clear", 1000)):
		return {}  # (round the home city)
	var p := city_plan(city_region_of(cell))
	return p if not p.is_empty() and (p["rect"] as Rect2i).has_point(cell) else {}


## Planned cities whose site (grown by `margin`) meets `area`.
func city_plans_in(area: Rect2i, margin: int = 0) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var g := _g()
	if g != null and g.is_finite_continent():
		for p in _continental_city_plans():
			if (p["rect"] as Rect2i).grow(margin).intersects(area):
				out.append(p)
		return out
	var a := area.grow(margin)
	var far := 0.0
	for corner in [a.position, a.end, Vector2i(a.position.x, a.end.y), Vector2i(a.end.x, a.position.y)]:
		far = maxf(far, Vector2(corner).length())
	if far + _city_half * 1.42 < float(_city_cfg.get("home_clear", 1000)):
		return out  # (round the home city: no extra city can reach this far in)
	var r0 := city_region_of(a.position)
	var r1 := city_region_of(a.end)
	for ry in range(r0.y, r1.y + 1):
		for rx in range(r0.x, r1.x + 1):
			var p := city_plan(Vector2i(rx, ry))
			if not p.is_empty() and (p["rect"] as Rect2i).grow(margin).intersects(area):
				out.append(p)
	return out


## Planned cities within `radius` of `from`, nearest first (by their centres).
func cities_near(from: Vector2i, radius: int) -> Array[Dictionary]:
	var out: Array[Dictionary] = city_plans_in(Rect2i(from - Vector2i(radius, radius), Vector2i(radius * 2, radius * 2)))
	out = out.filter(func(p: Dictionary) -> bool: return Vector2(p["center"] - from).length() <= radius)
	out.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return Vector2(a["center"] - from).length() < Vector2(b["center"] - from).length())
	return out


# --- highways (roadmap D1) -------------------------------------------------------------------

const HOME_ID := Vector2i(-1, -1)  # the home city's id in highway pairs


func highways_on() -> bool:
	var h: Dictionary = _city_cfg.get("highways", {})
	return bool(h.get("enabled", false)) and BuildingShape.layout_version >= int(h.get("min_version", 4))


func highway_cfg() -> Dictionary:
	return _city_cfg.get("highways", {})


## The home city as a highway node: {id: HOME_ID, center, rect, name, home: true}.
func home_node() -> Dictionary:
	var t := _g().town
	return {"id": HOME_ID, "center": t.clearing.get_center(), "rect": t.clearing, "name": t.town_name, "home": true}


## Highway nodes (the planned extra cities and the home city) whose centres are within `radius` of `from`.
func highway_nodes_near(from: Vector2i, radius: int) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for p in cities_near(from, radius):
		out.append(p)
	var home := home_node()
	if Vector2((home["center"] as Vector2i) - from).length() <= radius:
		out.append(home)
	return out


## True when two cities are joined by a highway: they are a relative-neighbourhood pair (no third
## city nearer to both) and no chain of shorter such pairs already joins them. That keeps exactly the
## minimum spanning tree of all the cities (the home city counts): every city is on the one network,
## with no loop links. Symmetric, a pure function of the plans (so order of visiting does not matter),
## and each test looks only at cities within the pair's own distance, so it is lazy on an infinite world.
var _linked_memo: Dictionary = {}  # "idA|idB" -> bool
var _rng_memo: Dictionary = {}  # "idA|idB" -> bool (relative-neighbourhood pair)


func highway_linked(a: Dictionary, b: Dictionary) -> bool:
	var g := _g()
	if g != null and g.is_finite_continent():
		return bool(a.get("home", false)) != bool(b.get("home", false))
	var mk := _pair_key(a, b)
	if not _linked_memo.has(mk):
		# (always asked the same way round: the search gives up past a cap, which may depend on the end it starts from)
		var linked := _highway_linked(a, b) if str(a["id"]) < str(b["id"]) else _highway_linked(b, a)
		if not linked and (bool(a.get("home", false)) or bool(b.get("home", false))):
			linked = _home_extra_link(b if bool(a.get("home", false)) else a)
		_linked_memo[mk] = linked
	return _linked_memo[mk]


## The home city is always joined to its `home_links` nearest cities (owner rule: it needs more than one road out, for the
## lakefront and mining towns on them, see home_roles), besides the tree's own links.
func _home_extra_link(other: Dictionary) -> bool:
	var n := int((_town_cfg.get("home", {}) as Dictionary).get("links", 2))
	if n <= 0:
		return false
	var near := cities_near(Vector2i.ZERO, highway_reach())
	for i in mini(n, near.size()):
		if str(near[i]["id"]) == str(other["id"]):
			return true
	return false


static func _pair_key(a: Dictionary, b: Dictionary) -> String:
	var ids := [str(a["id"]), str(b["id"])]
	ids.sort()
	return "%s|%s" % ids


static func _pair_len(a: Dictionary, b: Dictionary) -> float:
	return Vector2((a["center"] as Vector2i) - (b["center"] as Vector2i)).length()


## True when pair (d1, k1) comes before (d2, k2) in the total order of the pairs (length, then key).
static func _pair_before(d1: float, k1: String, d2: float, k2: String) -> bool:
	return d1 < d2 or (d1 == d2 and k1 < k2)


func _highway_linked(a: Dictionary, b: Dictionary) -> bool:
	if _pair_len(a, b) > highway_reach():
		return false
	if not _rng_pair(a, b):
		return false
	return not _joined_by_shorter(a, b)


## Relative-neighbourhood pair: no third city is nearer to both. (The minimum spanning tree is part of
## this graph, which is connected however far apart the cities are.)
func _rng_pair(a: Dictionary, b: Dictionary) -> bool:
	var mk := _pair_key(a, b)
	if _rng_memo.has(mk):
		return _rng_memo[mk]
	var d := _pair_len(a, b)
	var ok := true
	for c in highway_nodes_near(a["center"], int(d) + 1):
		if c["id"] == a["id"] or c["id"] == b["id"]:
			continue
		if _pair_len(c, a) < d and _pair_len(c, b) < d:
			ok = false
			break
	_rng_memo[mk] = ok
	return ok


## True when a chain of pairs, each before (a, b) in the order, already joins a and b. Searches from
## both ends in turn (nearest the other end first) and stops as soon as one side runs out of cities
## (they are apart: the pair is needed). It looks only at cities within `detour` times the pair's length of
## both ends (else the minimum spanning tree of a country is one huge loop of short roads, and a city 3000
## tiles away would be a 50,000 tile ride), and past `connect_cap` cities seen it gives up. Either way it
## keeps the pair: never a gap, at worst a loop where the only other way round is long.
func _joined_by_shorter(a: Dictionary, b: Dictionary) -> bool:
	var d := _pair_len(a, b)
	var k := _pair_key(a, b)
	var cap := int(highway_cfg().get("connect_cap", 200))
	var reach_d := d * float(highway_cfg().get("detour", 1.8))
	var seen: Array[Dictionary] = [{str(a["id"]): true}, {str(b["id"]): true}]
	var open: Array = [[a], [b]]
	var goal: Array[Dictionary] = [b, a]
	var count := 2
	while true:
		for side in 2:
			var q: Array = open[side]
			if q.is_empty():
				return false
			var bi := 0
			var bd := INF
			for i in q.size():
				var dd := _pair_len(q[i], goal[side])
				if dd < bd:
					bd = dd
					bi = i
			var n: Dictionary = q[bi]
			q.remove_at(bi)
			for m in highway_nodes_near(n["center"], int(d) + 1):
				var mid := str(m["id"])
				if mid == str(n["id"]) or (seen[side] as Dictionary).has(mid):
					continue
				if _pair_len(m, a) > reach_d or _pair_len(m, b) > reach_d:
					continue  # (a detour that leaves the pair's neighbourhood is no bypass)
				if not _pair_before(_pair_len(n, m), _pair_key(n, m), d, k) or not _rng_pair(n, m):
					continue
				if (seen[1 - side] as Dictionary).has(mid):
					return true
				(seen[side] as Dictionary)[mid] = true
				q.append(m)
				count += 1
				if count > cap:
					return false
	return false


## How far apart two joined cities may be (far_distance).
func highway_reach() -> int:
	return int(highway_cfg().get("far_distance", 4500))


## The highways that could cross `area`, as pairs [{a, b, key}] (a is the node with the smaller id
## string, so each pair is the same however it is found). Both ends are within max_distance of it.
## `wanted` (func(a, b) -> bool, optional) drops pairs the caller has no use for before it is worked out whether
## they are joined: that test plans cities far and wide, and was most of a new game's loading time.
func highways_near(area: Rect2i, wanted: Callable = Callable()) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	if not highways_on():
		return out
	var max_d := highway_reach()
	var mid := area.get_center()
	var seen := {}
	var nodes := highway_nodes_near(mid, max_d + maxi(area.size.x, area.size.y))
	for i in nodes.size():
		for j in range(i + 1, nodes.size()):
			var a := nodes[i]
			var b := nodes[j]
			if str(a["id"]) > str(b["id"]):
				a = nodes[j]
				b = nodes[i]
			var key := "%s|%s" % [str(a["id"]), str(b["id"])]
			if seen.has(key):
				continue
			seen[key] = true
			if wanted.is_valid() and not wanted.call(a, b):
				continue
			if highway_linked(a, b):
				out.append({"a": a, "b": b, "key": key})
	return out


## The highways that end at city `node`: [{other, key}] (for the stretch inside its site).
func highway_partners(node: Dictionary) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	if not highways_on():
		return out
	var max_d := highway_reach()
	for o in highway_nodes_near(node["center"], max_d):
		if o["id"] == node["id"]:
			continue
		if highway_linked(node, o):
			var ids := [str(node["id"]), str(o["id"])]
			ids.sort()
			out.append({"other": o, "key": "%s|%s" % [ids[0], ids[1]]})
	return out


## The cell just outside `node`'s site where the highway towards `toward` meets it.
static func site_edge(node: Dictionary, toward: Vector2i) -> Vector2i:
	var r: Rect2i = node["rect"]
	var c: Vector2i = node["center"]
	var d := Vector2(toward - c)
	if d.length() < 1.0:
		return c
	var half := Vector2(r.size) * 0.5
	var t := minf(half.x / maxf(absf(d.x), 0.001), half.y / maxf(absf(d.y), 0.001))
	return c + Vector2i((d * t + d.normalized() * 2.0).round())


## The best spot in a city region (rolls the region's chance first), or {}.
func _candidate(r: Vector2i) -> Dictionary:
	_lock.lock()
	var best := _candidate_locked(r)
	_lock.unlock()
	return best


func _candidate_locked(r: Vector2i) -> Dictionary:
	if _candidates.has(r):
		return _candidates[r]
	var g := _g()
	var best := {}
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([g.world_seed, "city_region", r.x, r.y])
	if rng.randf() < float(_city_cfg.get("chance", 0.5)):
		var inset := clampi(int(_city_cfg.get("inset", 200)), _city_half + 8, city_region / 2)
		var home_clear := float(_city_cfg.get("home_clear", 1000))
		var priority := rng.randf()
		for i in int(_city_cfg.get("candidates", 12)):
			var c := r * city_region + Vector2i(rng.randi_range(inset, city_region - inset), rng.randi_range(inset, city_region - inset))
			if Vector2(c).length() < home_clear or Dungeons.is_dungeon(c) or c.x + _city_half >= Dungeons.BASE_X:
				continue
			var s := score_city(c)
			if s["ok"] and (best.is_empty() or float(s["score"]) > float(best["score"])):
				best = {"center": c, "score": s["score"], "kind": s["kind"], "priority": priority}
	_candidates[r] = best
	return best


## How good a city site centred on `c` is: {ok, score, kind, land, water, rock, core_land}.
func score_city(c: Vector2i) -> Dictionary:
	var g := _g()
	var radius := int(_city_cfg.get("score_radius", 112))
	var step := maxi(4, int(_city_cfg.get("score_step", 16)))
	var core_r := float(_city_cfg.get("core_radius", 64))
	var n := 0
	var land := 0
	var water := 0
	var rock := 0
	var hills := 0
	var core_n := 0
	var core_land := 0
	var core_rock := 0
	var danger := 0.0
	for dy in range(-radius, radius + 1, step):
		for dx in range(-radius, radius + 1, step):
			var d := Vector2(dx, dy).length()
			if d > radius:
				continue
			var cell := c + Vector2i(dx, dy)
			var biome := g.biome_at(cell)
			var t := raw_ground(cell, biome)
			n += 1
			var is_land := t == WorldGenerator.Tile.GRASS
			if is_land:
				land += 1
			elif t == WorldGenerator.Tile.WATER:
				water += 1
			else:
				rock += 1
			if d <= core_r:
				core_n += 1
				if t == WorldGenerator.Tile.ROCK:
					core_rock += 1
				elif is_land or d <= _dry_core:  # (the dry core lifts low ground in the middle)
					core_land += 1
			danger += g.biome_danger(biome)
	var fl := float(land) / maxi(1, n)
	var fw := float(water) / maxi(1, n)
	var fr := float(rock) / maxi(1, n)
	var fc := float(core_land) / maxi(1, core_n)
	var b: Dictionary = _city_cfg.get("bonus", {})
	var score := fl + float(b.get("water", 0.6)) * minf(fw, float(b.get("water_cap", 0.18))) \
		+ float(b.get("rock", 0.5)) * minf(fr, float(b.get("rock_cap", 0.12))) - float(b.get("danger", 0.05)) * danger / maxi(1, n)
	var ok := core_rock == 0 and fc >= float(_city_cfg.get("min_core_land", 0.85)) and fl + fw * 0.5 >= float(_city_cfg.get("min_land", 0.72))
	var fh := float(hills) / maxi(1, n)
	return {"ok": ok, "score": score, "kind": kind_of(fw, fr, fh), "land": fl, "water": fw, "rock": fr, "hills": fh, "core_land": fc}


## The kind of city the land suits (data cities.kind_order): port by water, mining by mountain
## rock or hills, else market. Shares are of the scored circle.
func kind_of(water: float, rock: float, hills: float) -> String:
	for k: String in _city_cfg.get("kind_order", ["port", "mining", "market"]):
		match k:
			"port":
				if water >= float(_city_cfg.get("port_water", 0.18)):
					return k
			"mining":
				if rock >= float(_city_cfg.get("mining_rock", 0.05)) or hills >= float(_city_cfg.get("mining_hills", 0.5)):
					return k
	return "market"


func _city_name(r: Vector2i) -> String:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([_g().world_seed, "city_name", r.x, r.y])
	var nm: Dictionary = _city_cfg.get("names", {})
	var a: Array = nm.get("first", ["New"])
	var b: Array = nm.get("second", ["town"])
	return String(a[rng.randi_range(0, a.size() - 1)]) + String(b[rng.randi_range(0, b.size() - 1)])


## The land without any settlement's dry core: WATER, ROCK or GRASS (what placement reads).
func raw_ground(cell: Vector2i, biome: int = -1) -> int:
	return raw_ground_in(_g(), cell, biome)


## raw_ground with the generator in hand (the scans over thousands of cells ask for it once).
func raw_ground_in(g: WorldGenerator, cell: Vector2i, biome: int = -1) -> int:
	if g.is_finite_continent() and (not g.world_bounds().has_point(cell) or not g.is_mainland(cell)):
		return WorldGenerator.Tile.WATER
	if g.mountains.is_rock(cell):
		return WorldGenerator.Tile.ROCK
	if biome < 0:
		return WorldGenerator.Tile.WATER if g.raw_wet(cell) else WorldGenerator.Tile.GRASS
	return WorldGenerator.Tile.WATER if g.raw_height(cell, biome) < g.biome_water_level(biome) else WorldGenerator.Tile.GRASS


## 1 on an extra city's dry core, fading to 0 (like the home city's; see WorldGenerator.dry_weight).
func dry_weight(cell: Vector2i) -> float:
	var w := _city_dry_weight(cell)
	if w < 1.0 and _town_dry_on:
		w = maxf(w, town_dry_weight(cell))
	return w


func _city_dry_weight(cell: Vector2i) -> float:
	var g := _g()
	if g != null and g.is_finite_continent():
		for p in _continental_city_plans():
			var r := Vector2(cell - (p["center"] as Vector2i)).length()
			if r < _dry_reach:
				return 1.0 if r <= _dry_core else 1.0 - smoothstep(_dry_core, _dry_reach, r)
		return 0.0
	if Vector2(cell).length() < float(_city_cfg.get("home_clear", 1000)) - _city_half - _dry_reach:
		return 0.0  # (no extra city this near the home city)
	var p := city_plan(city_region_of(cell))
	if p.is_empty():
		return 0.0
	var r := Vector2(cell - (p["center"] as Vector2i)).length()
	if r <= _dry_core:
		return 1.0
	if r >= _dry_reach:
		return 0.0
	return 1.0 - smoothstep(_dry_core, _dry_reach, r)


# --- villages ---------------------------------------------------------------------------------

## Shares of the land round `c` out to the village score radius: {land, water, rock, hills, biome}.
func village_land(c: Vector2i) -> Dictionary:
	var g := _g()
	var radius := int(_village_cfg.get("score_radius", 40))
	var step := maxi(2, int(_village_cfg.get("score_step", 8)))
	var n := 0
	var land := 0
	var water := 0
	var rock := 0
	var hills := 0
	for dy in range(-radius, radius + 1, step):
		for dx in range(-radius, radius + 1, step):
			if Vector2(dx, dy).length() > radius:
				continue
			var cell := c + Vector2i(dx, dy)
			n += 1
			match g.natural_ground(cell):
				WorldGenerator.Tile.WATER: water += 1
				WorldGenerator.Tile.ROCK: rock += 1
				_: land += 1
			if g.mountains.zone(cell) >= 1:
				hills += 1
	var nf := float(maxi(1, n))
	return {"land": land / nf, "water": water / nf, "rock": rock / nf, "hills": hills / nf,
		"biome": WorldGenerator.BIOME_KEYS[g.biome_at(c)], "centre_land": g.natural_ground(c) == WorldGenerator.Tile.GRASS}


## The kind of village the land at `c` suits (fishing, mining, farming, crossroads), or "" when
## a village can't stand there (too little land, or water or rock at the centre).
func village_kind(c: Vector2i) -> String:
	return village_kind_of(village_land(c))


func village_kind_of(l: Dictionary) -> String:
	if not bool(l["centre_land"]) or float(l["land"]) < float(_village_cfg.get("min_land", 0.6)):
		return ""
	var kinds: Dictionary = _village_cfg.get("kinds", {})
	for k: String in _village_cfg.get("order", ["mining", "fishing", "farming", "crossroads"]):
		var spec: Dictionary = kinds.get(k, {})
		if kind_fits(k, spec, l):
			return k
	return "crossroads"


static func kind_fits(k: String, spec: Dictionary, l: Dictionary) -> bool:
	match k:
		"fishing":
			var w: Array = spec.get("water", [0.06, 0.4])
			return float(l["water"]) >= float(w[0]) and float(l["water"]) <= float(w[1])
		"mining":
			return float(l["rock"]) >= float(spec.get("rock_min", 0.03)) or float(l["hills"]) >= float(spec.get("hills_min", 0.5))
		"farming":
			return (spec.get("biomes", ["meadow"]) as Array).has(l["biome"]) \
				and float(l["water"]) <= float(spec.get("farm_max_wet", 0.04)) and float(l["rock"]) <= float(spec.get("farm_max_rock", 0.0))
	return true


## How well `kind` fits the land (for picking the best spot): a larger value is better.
static func kind_score(kind: String, l: Dictionary) -> float:
	match kind:
		"fishing":
			return 1.0 - absf(float(l["water"]) - 0.25) * 3.0 + float(l["land"]) * 0.2
		"mining":
			return minf(float(l["rock"]), 0.2) * 3.0 + float(l["hills"]) * 0.3 + float(l["land"]) * 0.2
	return float(l["land"])


## The village tier overrides for `kind` (settlements.json "tiers.village" merged with the
## kind's "tier" and its "extra" buildings), or {} for a plain village.
func village_tier_overrides(kind: String) -> Dictionary:
	var spec: Dictionary = (_village_cfg.get("kinds", {}) as Dictionary).get(kind, {})
	var out: Dictionary = (spec.get("tier", {}) as Dictionary).duplicate()
	var extra: Array = spec.get("extra", [])
	if not extra.is_empty():
		out["extra"] = extra.duplicate()
	return out


## A village name for `kind` (its own name parts, or "" to keep the generic ones).
func village_name(kind: String, rng: RandomNumberGenerator) -> String:
	var spec: Dictionary = (_village_cfg.get("kinds", {}) as Dictionary).get(kind, {})
	var nm: Dictionary = spec.get("names", {})
	if nm.is_empty():
		return ""
	var a: Array = nm.get("first", [""])
	var b: Array = nm.get("second", [""])
	return String(a[rng.randi_range(0, a.size() - 1)]) + String(b[rng.randi_range(0, b.size() - 1)])


# --- towns on the trade roads (docs/plans/towns_and_roads.md) --------------------------------------
#
# A town is planned for every `every` tiles of a trade road (the straight segment between two linked
# cities, see highway_linked): evenly spaced between `end_margin` from either city, each at the best
# scoring spot within `slide` along and `offset` across the segment (flat, dry, rock-free land, a
# dry strip along the road), kept `min_spacing` from the towns of the other roads at the same cities
# (the higher priority one stays). Pure functions of the world seed and the city plans, so they do
# not depend on which area was asked about first; nothing is laid out until a town is needed.
# A town plan is {id, type: "town", center, rect, axis ("x"|"y": the road's direction), name, pair
# (the highway key), slot, score, priority, entry, exit (the cells where the road enters and leaves
# the site, in order from the pair's first city)}.

const TOWN_ID_BASE := 1 << 26  # town POI ids: Vector2i(TOWN_ID_BASE + hash bits, hash bits)
const TOWN_BLOCK := 1024  # town plans are indexed in blocks of this size

var _town_cfg: Dictionary
var _town_half := 70
var _slot_memo: Dictionary = {}  # "pair|slot" -> candidate {center, score, priority, axis} or {}
var _pair_memo: Dictionary = {}  # pair key -> Array[Dictionary] (town plans)
var _block_memo: Dictionary = {}  # block -> Array[Dictionary] (plans meeting it)
var _partner_memo: Dictionary = {}  # node id string -> Array[Dictionary] (highway partners)


var _town_dry_core := 44.0
var _town_dry_reach := 74.0
var _town_dry_on := false  # (set once the plans may be asked: not while a town is being scored)


func _init_towns() -> void:
	_town_cfg = data().get("towns", {})
	var dry: Dictionary = _town_cfg.get("dry", {})
	_town_dry_core = GameData.num(dry, "core", 44.0)
	_town_dry_reach = _town_dry_core + maxf(1.0, GameData.num(dry, "fade", 30.0))
	_town_dry_on = bool(_town_cfg.get("enabled", false))
	var sdata := GameData.load_json(Settlement.LAYOUT_DATA_PATH)
	_town_half = SettlementLayout.site_size_for("town", sdata).x / 2


func town_config() -> Dictionary:
	return _town_cfg


func town_half() -> int:
	return _town_half


func towns_on() -> bool:
	return bool(_town_cfg.get("enabled", false)) and highways_on() and BuildingShape.layout_version >= int(_town_cfg.get("min_version", 5))


static func is_town_id(id: Vector2i) -> bool:
	return id.x >= TOWN_ID_BASE


## The two highway nodes in the order their pair is keyed (smaller id string first).
static func ordered_pair(a: Dictionary, b: Dictionary) -> Array[Dictionary]:
	if str(a["id"]) > str(b["id"]):
		return [b, a]
	return [a, b]


func _town_scale_t() -> float:
	var g := _g()
	if g == null or not g.is_finite_continent():
		return 1.0
	return clampf((float(g.continent.world_size) - 2000.0) / 8000.0, 0.0, 1.0)


func _town_every() -> float:
	var base := float(_town_cfg.get("every", 750))
	var g := _g()
	return lerpf(420.0, base, _town_scale_t()) if g != null and g.is_finite_continent() else base


func _town_home_min() -> float:
	var base := float(_town_cfg.get("home_min", 750))
	var g := _g()
	return lerpf(290.0, base, _town_scale_t()) if g != null and g.is_finite_continent() else base


func _town_end_margin() -> float:
	var base := float(_town_cfg.get("end_margin", 300))
	var g := _g()
	return lerpf(180.0, base, _town_scale_t()) if g != null and g.is_finite_continent() else base


func _town_max_per_road() -> int:
	var base := int(_town_cfg.get("max_per_road", 6))
	var g := _g()
	return roundi(lerpf(2.0, float(base), _town_scale_t())) if g != null and g.is_finite_continent() else base


## How many towns the trade road between `a` and `b` gets.
func town_count(a: Dictionary, b: Dictionary) -> int:
	var length := Vector2((b["center"] as Vector2i) - (a["center"] as Vector2i)).length()
	var usable := length - 2.0 * _town_end_margin()
	if usable < 0.0:
		return 0
	return mini(_town_max_per_road(), int(floor(usable / maxf(1.0, _town_every()))) + 1)


## The towns of the trade road between cities `a` and `b` (highway nodes), in order from the one
## whose id string is smaller.
func pair_towns(a: Dictionary, b: Dictionary) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	if not towns_on():
		return out
	var ab := ordered_pair(a, b)
	var key := "%s|%s" % [str(ab[0]["id"]), str(ab[1]["id"])]
	_lock.lock()
	if _pair_memo.has(key):
		out.assign(_pair_memo[key])
		_lock.unlock()
		return out
	var n := town_count(ab[0], ab[1])
	for i in n:
		var cand := _slot_candidate(ab[0], ab[1], i, n)
		if cand.is_empty() or not _slot_survives(ab[0], ab[1], i, cand):
			continue
		out.append(_make_plan(ab, key, i, cand))
	out = _apply_home_role(ab, key, out)
	_pair_memo[key] = out.duplicate()
	_lock.unlock()
	return out


# --- the home city's first towns (owner rule 2026-11-28) ------------------------------------------------
# In every world the home city is joined straight by road (the town is the first stop on the road out, no other town or
# city between) to at least one lakefront town and one mining town. The home city has at least two roads (_home_extra_link);
# the lakefront goes on one, the mining town on another: for each road and kind the nearest real shore (water) or mountain
# foot within `offset` of the road, found along the road from home outwards, makes the slot (the road bends to pass through
# the town); the pair of roads with the least added distance is chosen. Where there is no shore or foot, the slot is put on the
# road and the town's site is stamped with a pond or a rock face on its far side (plan "stamp": make_town). Other towns nearer
# to home than the forced one are dropped.

var _home_roles_memo: Dictionary = {}  # pair key -> {role, cand}
var _home_roles_done := false


func _home_pair_geom(other: Dictionary) -> Dictionary:
	var ca := Vector2(home_node()["center"] as Vector2i)
	var cb := Vector2(other["center"] as Vector2i)
	var length := ca.distance_to(cb)
	var dir := (cb - ca) / maxf(1.0, length)
	return {"ca": ca, "cb": cb, "length": length, "dir": dir, "axis": "x" if absf(dir.x) >= absf(dir.y) else "y"}


## The best lakefront or mining candidate (want) on the road from home to `other`, with "cost" (tiles of road to the town plus
## a bit more for every tile it lies off the road), or {}.
func _home_candidate(other: Dictionary, want: String) -> Dictionary:
	var hc: Dictionary = _town_cfg.get("home", {})
	var gm := _home_pair_geom(other)
	var dir: Vector2 = gm["dir"]
	var perp := Vector2(-dir.y, dir.x)
	var em := _town_end_margin()
	var home_min := _town_home_min()
	var t := maxf(home_min + 100.0, em)
	var t_end := float(gm["length"]) - em
	var step := float(hc.get("step", 120))
	var wide := int(hc.get("offset", 1100))
	var best := {}
	var best_cost := INF
	while t <= t_end and t < best_cost:
		var base: Vector2 = (gm["ca"] as Vector2) + dir * t
		var cand := TownShapes.shore_candidate(self, base, dir, String(gm["axis"]), home_min, want, wide, float(wide) + 150.0)
		if not cand.is_empty():
			var lat := absf((Vector2(cand["center"] as Vector2i) - base).dot(perp))
			var cost := t + 1.5 * lat
			if cost < best_cost:
				best_cost = cost
				best = cand.duplicate()
				best["cost"] = cost
		t += step
	return best


## The road's own slot with a pond or a rock face stamped on its site (no shore or foot to be had): on the road about
## `home_min` + 150 from home, the nearest dry spot that scores.
## `wide`: the second try when that finds nothing (short roads of a finite continent): from just past `home_min`, every
## 40 tiles, up to 300 off the road.
func _home_synthetic(other: Dictionary, want: String, key: String, wide: bool = false) -> Dictionary:
	var gm := _home_pair_geom(other)
	var dir: Vector2 = gm["dir"]
	var axis := String(gm["axis"])
	var perp := Vector2(-dir.y, dir.x)
	var home_min := _town_home_min()
	var em := _town_end_margin()
	var h := hash([_g().world_seed, "home_stamp", key, want])
	var sd0 := 1 if (h & 1) == 0 else -1
	# (a finite continent: both sides are tried and the driest site is kept, see _stamp_wet; older worlds take the first)
	var sides: Array = [sd0, -sd0] if _g().is_finite_continent() else [sd0]
	var t := maxf(home_min + (20.0 if wide else 150.0), em)
	var t_end := maxf(t, float(gm["length"]) - em)
	var sc: Dictionary = (TownShapes.cfg(self).get(want, {}) as Dictionary)
	var offs: Array = [0, -60, 60, -120, 120, -200, 200, -250, 250, -300, 300] if wide else [0, -60, 60, -120, 120, -200, 200]
	var best := {}
	var best_wet := INF
	while t <= t_end:
		var base: Vector2 = (gm["ca"] as Vector2) + dir * t
		for dp in offs:
			for ds in [0, -45, 45, -90, 90]:
				var c := Vector2i((base + dir * float(ds) + perp * float(dp)).round())
				if Vector2(c).length() < home_min or Dungeons.is_dungeon(c) or c.x + _town_half >= Dungeons.BASE_X:
					continue
				if _g().is_finite_continent() and (not _g().world_bounds().has_point(c) or not _g().is_mainland(c)):
					continue
				if not bool(score_town(c, axis)["ok"]):
					continue
				for sd: int in sides:
					var wet := _stamp_wet(c, axis, sd, want)
					if wet < best_wet:
						best_wet = wet
						var sv := TownShapes.side_vec(axis, sd)
						best = {"center": c, "score": 1.0, "axis": axis, "shape": want, "fwd": 1 if (dir.x if axis == "x" else dir.y) >= 0.0 else -1,
							"side": sd, "dry_center": c - sv * int(sc.get("dry_back", 20)), "stamp": true, "cost": t, "priority": 5.0,
							"drain": wet > STAMP_DRY}  # (no dry site to be had: the town side is drained, see _stamp_site)
					if best_wet <= STAMP_DRY:
						return best
		t += 40.0 if wide else 150.0
	return best


const STAMP_DRY := 0.03  # share of a stamped site's town side that may be wet and still count as dry


## On a finite continent: the share of a stamped site's town side (all but the far strip the pond or rock face takes) that is
## not dry land (shore, marsh, the sea): with the stamp besides, a wet town side leaves no room for all the trades. Older
## worlds: 0 (they keep their sites).
func _stamp_wet(c: Vector2i, axis: String, sd: int, want: String) -> float:
	var g := _g()
	if not g.is_finite_continent():
		return 0.0
	var half := _town_half
	var lim := 28 if want == "lakefront" else 38
	var wet := 0
	var n := 0
	for a in range(-half, half + 1, 5):
		for b in range(-half, lim, 5):
			var off := Vector2i(a, b * sd) if axis == "x" else Vector2i(b * sd, a)
			n += 1
			if raw_ground_in(g, c + off) != WorldGenerator.Tile.GRASS:
				wet += 1
	return float(wet) / float(maxi(1, n))


func home_roles() -> Dictionary:
	if _home_roles_done:
		return _home_roles_memo
	_home_roles_done = true
	var parts := _partners(home_node())
	if parts.is_empty():
		return _home_roles_memo
	parts.sort_custom(func(p: Dictionary, q: Dictionary) -> bool: return String(p["key"]) < String(q["key"]))
	var lake: Array[Dictionary] = []
	var mine: Array[Dictionary] = []
	for hp in parts:
		lake.append(_home_candidate(hp["other"], "lakefront"))
		mine.append(_home_candidate(hp["other"], "mining"))
	var best_i := -1
	var best_j := -1
	var best_cost := INF
	for i in parts.size():
		for j in parts.size():
			if i == j and parts.size() > 1:
				continue
			var ci := float(lake[i].get("cost", 1.0e6))
			var cj := float(mine[j].get("cost", 1.0e6)) if i != j else 2.0e6
			if ci + cj < best_cost:
				best_cost = ci + cj
				best_i = i
				best_j = j
	for pair in [[best_i, "lakefront", lake], [best_j, "mining", mine]]:
		var idx: int = pair[0]
		if idx < 0 or (pair[1] == "mining" and best_i == best_j):
			continue
		var cand: Dictionary = (pair[2] as Array)[idx]
		if cand.is_empty():
			cand = _home_synthetic(parts[idx]["other"], String(pair[1]), String(parts[idx]["key"]))
		if cand.is_empty():
			cand = _home_synthetic(parts[idx]["other"], String(pair[1]), String(parts[idx]["key"]), true)
		if cand.is_empty():
			continue
		cand["priority"] = 5.0
		_home_roles_memo[String(parts[idx]["key"])] = {"role": String(pair[1]), "cand": cand}
	return _home_roles_memo


## The road's towns with the home city's forced first stop put in (see home_roles), the nearer ones dropped.
func _apply_home_role(ab: Array[Dictionary], key: String, plans: Array[Dictionary]) -> Array[Dictionary]:
	if not (bool(ab[0].get("home", false)) or bool(ab[1].get("home", false))):
		return plans
	var role: Dictionary = home_roles().get(key, {})
	if role.is_empty():
		return plans
	var cand: Dictionary = role["cand"]
	var home_c := Vector2(home_node()["center"] as Vector2i)
	var fd := Vector2(cand["center"] as Vector2i).distance_to(home_c)
	var spacing := float(_town_cfg.get("min_spacing", 330))
	var out: Array[Dictionary] = []
	for p in plans:
		if Vector2(p["center"] as Vector2i).distance_to(home_c) > fd + spacing:
			out.append(p)
	var forced := _make_plan(ab, key, 90 if role["role"] == "lakefront" else 91, cand)
	forced["home_forced"] = true
	out.append(forced)
	var first := Vector2(ab[0]["center"] as Vector2i)
	out.sort_custom(func(p: Dictionary, q: Dictionary) -> bool: return Vector2(p["center"] as Vector2i).distance_to(first) < Vector2(q["center"] as Vector2i).distance_to(first))
	return out


func _slot_candidate(a: Dictionary, b: Dictionary, i: int, n: int) -> Dictionary:
	var key := "%s|%s|%d" % [str(a["id"]), str(b["id"]), i]
	if _slot_memo.has(key):
		return _slot_memo[key]
	var g := _g()
	var ca: Vector2 = Vector2(a["center"] as Vector2i)
	var cb: Vector2 = Vector2(b["center"] as Vector2i)
	var length := ca.distance_to(cb)
	var dir := (cb - ca) / maxf(1.0, length)
	var perp := Vector2(-dir.y, dir.x)
	var em := _town_end_margin()
	var usable := length - 2.0 * em
	var t := em + (usable * 0.5 if n <= 1 else usable * float(i) / float(n - 1))
	var base := ca + dir * t
	var axis := "x" if absf(dir.x) >= absf(dir.y) else "y"
	var slide := int(_town_cfg.get("slide", 90))
	var slide_step := maxi(8, int(_town_cfg.get("slide_step", 45)))
	var off := int(_town_cfg.get("offset", 70))
	var off_step := maxi(8, int(_town_cfg.get("offset_step", 70)))
	var home_min := _town_home_min()
	var prio_rng := RandomNumberGenerator.new()
	prio_rng.seed = hash([g.world_seed, "town_slot", key])
	var priority := prio_rng.randf()
	# A junction, a lake shore or a mountain foot near the slot gives the town its shape (TownShapes).
	var shaped := TownShapes.pick(self, a, b, base, dir, axis, home_min)
	if not shaped.is_empty():
		var sc_pt: Vector2i = shaped["center"]
		if not g.is_finite_continent() or (g.world_bounds().has_point(sc_pt) and g.is_mainland(sc_pt) and bool(score_town(sc_pt, String(shaped.get("axis", axis)))["ok"])):
			shaped["priority"] = priority + (2.0 if String(shaped["shape"]).ends_with("junction") or shaped["shape"] == "crossroads" else 1.0)
			_slot_memo[key] = shaped
			return shaped
	var best := {}
	for ds in range(-slide, slide + 1, slide_step):
		for dp in range(-off, off + 1, off_step):
			var c := Vector2i((base + dir * float(ds) + perp * float(dp)).round())
			if Vector2(c).length() < home_min or Dungeons.is_dungeon(c) or c.x + _town_half >= Dungeons.BASE_X:
				continue
			if g.is_finite_continent() and (not g.world_bounds().has_point(c) or not g.is_mainland(c)):
				continue
			var s := score_town(c, axis)
			if not bool(s["ok"]):
				continue
			var sc := float(s["score"]) - float(_town_cfg.get("stray", 0.0004)) * (absf(ds) + absf(dp))
			if best.is_empty() or sc > float(best["score"]):
				best = {"center": c, "score": sc, "priority": priority, "axis": axis}
	if best.is_empty() and g.is_finite_continent():
		for dp in range(-280, 281, 70):
			for ds in range(-180, 181, 60):
				var c := Vector2i((base + dir * float(ds) + perp * float(dp)).round())
				if Vector2(c).length() < home_min or not g.world_bounds().has_point(c) or not g.is_mainland(c):
					continue
				var s := score_town(c, axis)
				if not bool(s["ok"]):
					continue
				var sc := float(s["score"]) - float(_town_cfg.get("stray", 0.0004)) * (absf(ds) + absf(dp))
				if best.is_empty() or sc > float(best["score"]):
					best = {"center": c, "score": sc, "priority": priority, "axis": axis}
	if not best.is_empty():
		best = TownShapes.biased(self, key, best)  # (about a quarter crossroads, a quarter Y)
	_slot_memo[key] = best
	return best


## How good a town centred on `c` with its road along `axis` is: {ok, score, land}. The site is
## sampled round it (land share must reach min_land; no rock or water in the core, nor on the
## strip the road runs along).
func score_town(c: Vector2i, axis: String) -> Dictionary:
	var g := _g()
	var finite := g.is_finite_continent()
	if finite and (not g.world_bounds().has_point(c) or not g.is_mainland(c)):
		return {"ok": false, "score": -1.0, "land": 0.0}
	var radius := _town_half
	var step := maxi(4, int(_town_cfg.get("score_step", 12)))
	var core_r := float(_town_cfg.get("core_radius", 46))
	var n := 0
	var land := 0
	var bad_core := 0
	var danger := 0.0
	for dy in range(-radius, radius + 1, step):
		for dx in range(-radius, radius + 1, step):
			var d := Vector2(dx, dy).length()
			if d > radius:
				continue
			var cell := c + Vector2i(dx, dy)
			var biome := g.biome_at(cell)
			var t := raw_ground(cell, biome)
			n += 1
			if finite and (not g.world_bounds().has_point(cell) or not g.is_mainland(cell)):
				if d <= core_r:
					bad_core += 1
			elif t == WorldGenerator.Tile.GRASS or (t == WorldGenerator.Tile.WATER and d <= _town_dry_core):
				land += 1  # (the dry core lifts ponds: town_dry_weight)
			elif d <= core_r and t == WorldGenerator.Tile.ROCK:
				bad_core += 1
			danger += g.biome_danger(biome)
	# The strip the road runs along (the main street and the frontage either side), edge to edge.
	var strip_bad := 0
	var band := int(_town_cfg.get("strip_half", 12))
	for u in range(-radius, radius + 1, 6):
		for v in range(-band, band + 1, 6):
			var cell := c + (Vector2i(u, v) if axis == "x" else Vector2i(v, u))
			if raw_ground(cell) == WorldGenerator.Tile.ROCK:
				strip_bad += 1  # (a pond on the strip is crossed by a causeway)
	var fl := float(land) / maxi(1, n)
	var ok := bad_core == 0 and strip_bad == 0 and fl >= float(_town_cfg.get("min_land", 0.93))
	return {"ok": ok, "score": fl - 0.05 * danger / maxi(1, n), "land": fl}


## True when no town of another road at the same cities, within min_spacing, outranks this one.
func _slot_survives(a: Dictionary, b: Dictionary, i: int, cand: Dictionary) -> bool:
	var spacing := float(_town_cfg.get("min_spacing", 330))
	var own := "%s|%s" % [str(a["id"]), str(b["id"])]
	for node: Dictionary in [a, b]:
		for hp: Dictionary in _partners(node):
			var o := ordered_pair(node, hp["other"])
			if "%s|%s" % [str(o[0]["id"]), str(o[1]["id"])] == own:
				continue
			var m := town_count(o[0], o[1])
			for j in m:
				var oc := _slot_candidate(o[0], o[1], j, m)
				if oc.is_empty():
					continue
				if Vector2((oc["center"] as Vector2i) - (cand["center"] as Vector2i)).length() < spacing and _outranks(oc, cand):
					return false
	return true


func _partners(node: Dictionary) -> Array[Dictionary]:
	var k := str(node["id"])
	if not _partner_memo.has(k):
		_partner_memo[k] = highway_partners(node)
	return _partner_memo[k]


func _make_plan(ab: Array[Dictionary], pair: String, slot: int, cand: Dictionary) -> Dictionary:
	var g := _g()
	var c: Vector2i = cand["center"]
	var h := hash([g.world_seed, "town", pair, slot])
	var id := Vector2i(TOWN_ID_BASE + (h & 0xFFFFF), (h >> 20) & 0xFFFF)
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([g.world_seed, "town_name", pair, slot])
	var nm: Dictionary = _town_cfg.get("names", _city_cfg.get("names", {}))
	var fa: Array = nm.get("first", ["New"])
	var sb: Array = nm.get("second", ["town"])
	var axis: String = cand["axis"]
	var half := _town_half
	var w := Vector2i(half, half) * 2
	var west := c + (Vector2i(-half, 0) if axis == "x" else Vector2i(0, -half))
	var east := c + (Vector2i(half - 1, 0) if axis == "x" else Vector2i(0, half - 1))
	# Travelling from the pair's first city: towards +x (or +y) unless the road runs the other way.
	var d := Vector2((ab[1]["center"] as Vector2i) - (ab[0]["center"] as Vector2i))
	var from_a := (d.x if axis == "x" else d.y) >= 0.0
	return {"id": id, "type": "town", "center": c, "rect": Rect2i(c - Vector2i(half, half), w), "axis": axis,
		"name": String(fa[rng.randi_range(0, fa.size() - 1)]) + String(sb[rng.randi_range(0, sb.size() - 1)]),
		"pair": pair, "slot": slot, "score": cand["score"], "priority": cand["priority"],
		"shape": String(cand.get("shape", "trader")), "fwd": int(cand.get("fwd", 1)), "side": int(cand.get("side", 1)),
		"dry_center": cand.get("dry_center", c), "join": String(cand.get("join", "")), "stamp": bool(cand.get("stamp", false)),
		"drain": bool(cand.get("drain", false)), "entry": west if from_a else east, "exit": east if from_a else west}


## 1 on a town's dry core, fading to 0 (a town's ponds are filled in like a city's; scoring reads the
## land without it, see raw_ground).
func town_dry_weight(cell: Vector2i) -> float:
	if not towns_on() or _g().town == null or Dungeons.is_dungeon(cell) or Upstairs.is_upstairs(cell):
		return 0.0
	if Vector2(cell).length() < _town_home_min() - _town_dry_reach:
		return 0.0
	var best := 0.0
	for p in _block_list(Vector2i(floori(float(cell.x) / TOWN_BLOCK), floori(float(cell.y) / TOWN_BLOCK))):
		var r := Vector2(cell - (p.get("dry_center", p["center"]) as Vector2i)).length()
		if r < _town_dry_reach:
			best = maxf(best, 1.0 if r <= _town_dry_core else 1.0 - smoothstep(_town_dry_core, _town_dry_reach, r))
	return best


## The cells a trade road between `a` and `b` must pass through, in order from `a`: for every town
## on the way the cell where the road enters its site and the one where it leaves (the ends of the
## town's main street).
func town_waypoints(a: Dictionary, b: Dictionary) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	var ab := ordered_pair(a, b)
	var plans := pair_towns(ab[0], ab[1])
	if ab[0]["id"] != a["id"]:
		plans.reverse()
		for p in plans:
			out.append(p["exit"])
			out.append(p["entry"])
	else:
		for p in plans:
			out.append(p["entry"])
			out.append(p["exit"])
	return out


## Town plans (all roads) whose site, grown by `margin`, meets `area`.
func town_plans_in(area: Rect2i, margin: int = 0) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	if not towns_on() or _g().town == null:
		return out
	var a := area.grow(margin)
	var far := 0.0
	for corner in [a.position, a.end, Vector2i(a.position.x, a.end.y), Vector2i(a.end.x, a.position.y)]:
		far = maxf(far, Vector2(corner).length())
	if far + _town_half * 1.42 < _town_home_min():
		return out
	var seen := {}
	var b0 := Vector2i(floori(float(a.position.x) / TOWN_BLOCK), floori(float(a.position.y) / TOWN_BLOCK))
	var b1 := Vector2i(floori(float(a.end.x) / TOWN_BLOCK), floori(float(a.end.y) / TOWN_BLOCK))
	for by in range(b0.y, b1.y + 1):
		for bx in range(b0.x, b1.x + 1):
			for p: Dictionary in _block_plans(Vector2i(bx, by)):
				if not seen.has(p["id"]) and (p["rect"] as Rect2i).grow(margin).intersects(area):
					seen[p["id"]] = true
					out.append(p)
	return out


func _block_plans(block: Vector2i) -> Array[Dictionary]:
	var res: Array[Dictionary] = []
	res.assign(_block_list(block))
	return res


## The (memoised, shared: do not change) plans meeting a block.
func _block_list(block: Vector2i) -> Array:
	_lock.lock()
	if not _block_memo.has(block):
		var rect := Rect2i(block * TOWN_BLOCK, Vector2i(TOWN_BLOCK, TOWN_BLOCK))
		var list: Array[Dictionary] = []
		# Only roads whose straight line comes into the grown block can put a town on it (towns sit within
		# slide and offset of that line, all well under 1700).
		var near := rect.grow(1700)
		for hw: Dictionary in highways_near(near, func(a: Dictionary, b: Dictionary) -> bool:
				return segment_meets(Vector2(a["center"] as Vector2i), Vector2(b["center"] as Vector2i), Rect2(near))):
			for p in pair_towns(hw["a"], hw["b"]):
				if (p["rect"] as Rect2i).intersects(rect.grow(_town_half)):
					list.append(p)
		_block_memo[block] = list
	var res: Array = _block_memo[block]
	_lock.unlock()
	return res


## True when the straight line from `a` to `b` touches `r`.
static func segment_meets(a: Vector2, b: Vector2, r: Rect2) -> bool:
	if r.has_point(a) or r.has_point(b):
		return true
	var c := [r.position, Vector2(r.end.x, r.position.y), r.end, Vector2(r.position.x, r.end.y)]
	for i in 4:
		if Geometry2D.segment_intersects_segment(a, b, c[i], c[(i + 1) % 4]) != null:
			return true
	return false


## The planned town whose site holds `cell`, or {}.
func town_plan_at(cell: Vector2i) -> Dictionary:
	if not towns_on() or Dungeons.is_dungeon(cell) or Upstairs.is_upstairs(cell):
		return {}
	for p in _block_plans(Vector2i(floori(float(cell.x) / TOWN_BLOCK), floori(float(cell.y) / TOWN_BLOCK))):
		if (p["rect"] as Rect2i).has_point(cell):
			return p
	return {}


## The town of a plan, laid out now (tens of milliseconds). Not kept here: a town holds the world
## generator, which holds these sites (a cycle that leaks at exit); Pois.town_poi keeps the result.
func town_for_plan(plan: Dictionary) -> SettlementTown:
	return make_town(_g(), plan)


## Lays a town out on the land of its plan: the road's axis from the plan, flat ground (the site was
## chosen for it), a second try on levelled ground and then with other dice if it lacks a tavern.
static func make_town(gen: WorldGenerator, plan: Dictionary) -> SettlementTown:
	var data := SettlementLayout.town_data(GameData.load_json(Settlement.LAYOUT_DATA_PATH), {"axis": String(plan["axis"]),
		"shape": String(plan.get("shape", "trader")), "fwd": int(plan.get("fwd", 1)), "side": int(plan.get("side", 1))})
	var size := SettlementLayout.site_size_for("town", data)
	var at: Vector2i = (plan["center"] as Vector2i) - size / 2
	var site := SiteSampler.sample(gen, at, size, 2)
	if bool(plan.get("stamp", false)):
		_stamp_site(site, plan)
	# Level ground (the main street is straight edge to edge, which the sampled levels would break
	# with ramps and cliffs; the site was chosen flat and the world round it is flat).
	for i in site.height.size():
		site.height[i] = 3 if site.rock[i] == 1 else 0
	var lay: SettlementLayout = null
	for attempt in 4:
		lay = SettlementLayout.generate(hash([gen.world_seed, "town", plan["id"], attempt]), "town", site, data)
		if lay.problems.is_empty() and lay.count_type("tavern") > 0:
			break
	var st := Settlement.new(lay, at)
	var town := SettlementTown.new(st, String(plan["name"]), true, hash([gen.world_seed, "town_people", plan["id"]]), true)
	Hedges3D.lay(town)
	return town


## A home-city lakefront or mining town with no shore or foot to be had: the sampled site gets a pond (lakefront) or a rock face
## (mining) on its far side, `side` across the road, as a real shore would stand (inside the site: its cells are the town's).
static func _stamp_site(site: SettlementSite, plan: Dictionary) -> void:
	var axis := String(plan["axis"])
	var sd := int(plan.get("side", 1))
	var shape := String(plan.get("shape", "lakefront"))
	var drain := bool(plan.get("drain", false))  # (a wet site on a continent: its town side is made dry land)
	var dry_to := 28 if shape == "lakefront" else 38
	var cx := site.size.x / 2
	var cy := site.size.y / 2
	for y in site.size.y:
		for x in site.size.x:
			var u := (x - cx) if axis == "x" else (y - cy)
			var v := ((y - cy) if axis == "x" else (x - cx)) * sd
			var i := y * site.size.x + x
			if drain and v < dry_to:
				site.water[i] = 0
			if shape == "lakefront":
				var e := pow(float(u) / 44.0, 2.0) + pow(float(v - 50) / 19.0, 2.0)
				if e < 1.0 + 0.18 * sin(float(u) * 0.23):
					site.water[i] = 1
					site.rock[i] = 0
			elif v >= 40 and v < site.size.x / 2 - 1 and absi(u) <= 52 + int(6.0 * sin(float(v) * 0.4)):
				site.rock[i] = 1
				site.water[i] = 0


# --- the mine under a mining town (towns v2) -------------------------------------------------------------

var _mine_region_memo: Dictionary = {}  # surface region -> dungeon dict ({} when none)
var _mine_entrance_memo: Dictionary = {}  # plan id -> world cell of the mine entrance (or Vector2i(-99999, 0))


## The mine dungeon of a mining town whose entrance lies in surface region `region`: {type: "mine", levels, entrance, name},
## or {}. The entrance is the layout's mine cell (the town is laid out once for it, on first ask).
func town_mine_dungeon(region: Vector2i) -> Dictionary:
	if not towns_on():
		return {}
	_lock.lock()
	var known := _mine_region_memo.has(region)
	var memo: Dictionary = _mine_region_memo.get(region, {})
	_lock.unlock()
	if known:
		return memo
	var out := {}
	var rs: int = _g().pois.region
	for p in town_plans_in(Rect2i(region * rs, Vector2i(rs, rs))):
		if String(p.get("shape", "")) != "mining":
			continue
		var e := town_mine_entrance(p)
		if e.x != -99999 and _g().pois.region_of(e) == region:
			var lv: Variant = ((Dungeons.data()["types"] as Dictionary).get("mine", {}) as Dictionary).get("levels", [2, 3])
			var rng := RandomNumberGenerator.new()
			rng.seed = hash([_g().world_seed, "town_mine", p["id"]])
			var n: int = int(lv) if not (lv is Array) else rng.randi_range(int((lv as Array)[0]), int((lv as Array)[1]))
			out = {"type": "mine", "levels": n, "entrance": e, "name": "%s Mine" % String(p["name"])}
	_lock.lock()
	_mine_region_memo[region] = out
	_lock.unlock()
	return out


## World cell of a mining town's mine entrance (Vector2i(-99999, 0) when its layout has none).
func town_mine_entrance(plan: Dictionary) -> Vector2i:
	_lock.lock()
	var have := _mine_entrance_memo.has(plan["id"])
	_lock.unlock()
	if have:
		return _mine_entrance_memo[plan["id"]]
	var town := make_town(_g(), plan)
	var cell := Vector2i(-99999, 0)
	var me: Dictionary = town.layout.mine_entrance
	if not me.is_empty():
		cell = (me["cell"] as Vector2i) + town.origin
	_lock.lock()
	_mine_entrance_memo[plan["id"]] = cell
	_lock.unlock()
	return cell
