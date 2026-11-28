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


func _city_plan_locked(r: Vector2i) -> Dictionary:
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
	if Vector2(cell).length() + _city_half * 1.42 < float(_city_cfg.get("home_clear", 1000)):
		return {}  # (round the home city)
	var p := city_plan(city_region_of(cell))
	return p if not p.is_empty() and (p["rect"] as Rect2i).has_point(cell) else {}


## Planned cities whose site (grown by `margin`) meets `area`.
func city_plans_in(area: Rect2i, margin: int = 0) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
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


## True when two cities are joined by a highway: within max_distance and no third city nearer to
## both (relative neighbourhood graph). Symmetric, from plans only.
var _linked_memo: Dictionary = {}  # "idA|idB" -> bool (a pure function of the plans)


func highway_linked(a: Dictionary, b: Dictionary) -> bool:
	var ids := [str(a["id"]), str(b["id"])]
	ids.sort()
	var mk := "%s|%s" % ids
	if not _linked_memo.has(mk):
		_linked_memo[mk] = _highway_linked(a, b)
	return _linked_memo[mk]


func _highway_linked(a: Dictionary, b: Dictionary) -> bool:
	var max_d := float(highway_cfg().get("max_distance", 1500))
	var d := Vector2((a["center"] as Vector2i) - (b["center"] as Vector2i)).length()
	if d > highway_reach():
		return false
	if d <= max_d:
		var blocked := false
		for c in highway_nodes_near(a["center"], int(d)):
			if c["id"] == a["id"] or c["id"] == b["id"]:
				continue
			if Vector2((c["center"] as Vector2i) - (a["center"] as Vector2i)).length() < d and Vector2((c["center"] as Vector2i) - (b["center"] as Vector2i)).length() < d:
				blocked = true
				break
		if not blocked:
			return true
	# A city with no such neighbour still joins the one nearest to it (up to far_distance), so none is left out.
	return _is_nearest(a, b, d) or _is_nearest(b, a, d)


## How far a city looks for its nearest neighbour (far_distance, at least max_distance).
func highway_reach() -> int:
	return maxi(int(highway_cfg().get("max_distance", 1500)), int(highway_cfg().get("far_distance", 0)))


## True when no city is nearer to `a` than `b` (at distance `d`; ties go to the smaller id).
func _is_nearest(a: Dictionary, b: Dictionary, d: float) -> bool:
	for c in highway_nodes_near(a["center"], int(d) + 1):
		if c["id"] == a["id"] or c["id"] == b["id"]:
			continue
		var dc := Vector2((c["center"] as Vector2i) - (a["center"] as Vector2i)).length()
		if dc < d or (dc == d and str(c["id"]) < str(b["id"])):
			return false
	return true


## The highways that could cross `area`, as pairs [{a, b, key}] (a is the node with the smaller id
## string, so each pair is the same however it is found). Both ends are within max_distance of it.
func highways_near(area: Rect2i) -> Array[Dictionary]:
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
	var g := _g()
	if g.mountains.is_rock(cell):
		return WorldGenerator.Tile.ROCK
	var level := g.water_level_at(cell) if biome < 0 else g.biome_water_level(biome)
	return WorldGenerator.Tile.WATER if g.raw_height(cell) < level else WorldGenerator.Tile.GRASS


## 1 on an extra city's dry core, fading to 0 (like the home city's; see WorldGenerator.dry_weight).
func dry_weight(cell: Vector2i) -> float:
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
