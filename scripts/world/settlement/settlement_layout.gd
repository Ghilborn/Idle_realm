class_name SettlementLayout
extends RefCounted
## Procedural settlement LAYOUT (cells, districts, streets, lots, buildings as footprints):
## the planning stage only, no interiors and no scene nodes. Tuned in data/settlements.json.
##
## City pipeline (each stage seeded by hash([seed, tier, stage])):
##  1. Anchors: the castle on the highest level where its compound fits; on flat ground it gets
##     a man-made motte one level up. The market square on flat, low ground near the centre.
##  2. Walls (SettlementWalls): the town wall as an axis-aligned polygon of 8-16 corners round
##     the core, kept back from the sea; the castle's curtain wall round the motte, the bailey
##     inside. Towers on every corner and along the runs; water gates where a river passes.
##  3. Main streets, 4 wide: A* from where outside roads arrive (the site's edge) to the
##     market, and market to the castle door. Gates (with gatehouses) are where they cross a
##     wall, bridges where they cross water, ramps where they climb a level.
##  4. Waterfront (SettlementWaterfront): quays along the river's inner banks, more bridges,
##     water gates through the sea wall onto the harbour. Squares: town square with gallows.
##  5. Districts: Voronoi wards, clipped by main streets and cliffs, typed by rules (castle by
##     the motte, market round the square, docks on water, a mine by rock, slums against and
##     outside the wall, smelly trades downstream / at the edge, gardens high and upstream).
##  6. Side streets along ward borders and across big wards (2 wide), alleys down the backs
##     of thick blocks (1 wide), quays and piers in the docks, a lane up to the mine. Wards are
##     built of ward_grid squares, so their borders (side streets) run along the grid.
##  7. Lots: street-facing buildings packed along each block's frontage, door on the street,
##     best land value first (main-street frontage is prime: no gaps, plugged, slivers paved;
##     cheap land deep in the blocks gets shallower lots, gaps and mud). Along stepped
##     (diagonal) street edges lots step back and claim the wedge in front as a porch.
##     The land behind stays yards and small gardens (back buildings only if back_plots.enabled).
##     Required trades, landmarks, the Stables by the main gate and for-sale plots are picked
##     from the result.
##  8. Hitching posts; farmsteads and strip fields along the roads out of the gates.
##  9. Validation: every door must reach a gate (over streets and yards), and the castle
##     must be reachable from the main gate by main streets alone.
## Villages: a green with a well, lanes to the edges, 2-5 farmhouses (each with a barn) and a
## tavern round the green, strip fields along the lanes. No wall.

## PORCH: the open front of a lot set back from a stepped (diagonal) street, walkable, part of
## the building's lot (buildings[].porch lists its cells).
enum Kind { GRASS, WATER, ROCK, WALL, GATE, MAIN, SIDE, ALLEY, PLAZA, YARD, BUILDING, FIELD, DOCK, BRIDGE, MINE, TOWER, WATER_GATE, GARDEN, MUD, PORCH }

const KIND_NAMES: Array[String] = ["grass", "water", "rock", "wall", "gate", "main", "side", "alley", "plaza", "yard", "building", "field", "dock", "bridge", "mine", "tower", "water_gate", "garden", "mud", "porch"]
const DIRS: Array[Vector2i] = [Vector2i(0, -1), Vector2i(1, 0), Vector2i(0, 1), Vector2i(-1, 0)]
const DIR_NAMES: Array[String] = ["N", "E", "S", "W"]
const FACINGS := {"N": Vector2i(0, -1), "E": Vector2i(1, 0), "S": Vector2i(0, 1), "W": Vector2i(-1, 0)}

var seed_value: int
var tier: String
var site: SettlementSite
var cfg: Dictionary
var tcfg: Dictionary
var size: Vector2i

## Per cell (index y * size.x + x).
var kind := PackedByteArray()
var height := PackedByteArray()
var district := PackedByteArray()  # 0 = none, else districts[id - 1]
var ramp := PackedByteArray()  # 1 = a street cell where the street changes level
var inside := PackedByteArray()  # 1 = inside the wall
var wall_owner := PackedByteArray()  # walls, towers, gates: 1 = town wall, 2 = castle wall
var sea := PackedByteArray()  # 1 = water that is sea (a big body), not river
var sea_dist := PackedInt32Array()  # land's distance to the sea (-1 = far / no sea)

var districts: Array[Dictionary] = []  # {id, type, smelly, inside, cells, centroid}
## {id, type, district, rect, door, facing, stories, landmark, open_at_night, throne_room?}
var buildings: Array[Dictionary] = []
var streets: Array[Dictionary] = []  # {class: main|side|alley, path} or {class, a, b}
var gates: Array[Dictionary] = []  # {cell, cells, main, members, type: gate|water_gate|castle_gate|entry}
var towers: Array[Dictionary] = []  # {rect, type: corner|wall|gatehouse, wall: town|castle}
var wall_polygon: Array[Vector2i] = []  # the town wall's corners, in order
var castle_wall_polygon: Array[Vector2i] = []
var motte := {}  # {rect, level, man_made}
var hitching_posts: Array[Dictionary] = []  # {cell, reason}
var shop_fronts: Dictionary = {}  # layout index of the cells at and beside a shop's door, where its open front and awning are
var mills: Array[Rect2i] = []  # the places of a new village's windmills, kept free of fields (TownDressing sets them up)
var fields: Array[Dictionary] = []  # {rect, crop}
var landmarks: Array[Dictionary] = []  # props: {type: fountain|gallows|market_stall|well, rect}
var plazas: Array[Dictionary] = []  # {type: market|town_square|square|green, rect}
var docks: Array[Dictionary] = []  # {rect, facing}
var mine_entrance := {}  # {cell, facing} or empty
var problems: PackedStringArray = []
var build_ms := 0.0
var timings := {}  # stage -> ms

var centre := Vector2.ZERO
var radius := 0.0
var market_rect := Rect2i()
var castle_rect := Rect2i()
var compound_rect := Rect2i()  # the castle's walled compound (the motte top)
var castle_front := Vector2i(-1, -1)

var occupant := PackedInt32Array()  # building index + 1
var ward_of := PackedInt32Array()  # district index (id - 1), -1 = none
var dist_wall := PackedInt32Array()
var _flat: Array[PackedInt32Array] = []
var _main_route: Array[Vector2i] = []
var _splitter: LotSplitter
## Clear cells kept between any two buildings (and between a building and a wall, tower or gate):
## settlements.json "building_gap", only when BuildingShape.layout_version >= "building_gap_min_version"
## (older saves keep their layouts). 0 = no rule.
var building_gap := 0
## Open city (layout version >= settlements.json open_city.min_version, cities only): see _apply_open_city.
var open_city := false
## Open city with curved main streets, round plazas and islands (open_city.curved, default true).
var curved := false
var open_cfg: Dictionary = {}
## Planted islands (open cities): per cell 0 = none, 1 = planted island (kind GARDEN, NOT walkable), 2 = its kerb
## (an island cell with a street cell beside it). `islands`: [{id, type: plaza|fork, plaza (index in plazas, -1),
## cells, kerb, centre}] for the art.
var island := PackedByteArray()
## Towns (tier "town"): the fence or hedge round the edge ({cells, style: "fence"|"hedge"}) and the road axis ("x" | "y").
var fence: Dictionary = {}
var town_axis := "x"
## Towns: the shape (trader, crossroads, tjunction, yjunction, lakefront, mining), see data/settlements.json town_shapes.
var town_shape := "trader"
## Lakefront towns: the extra ground the square takes to reach the promenade (world-independent layout cells).
var shore_square := Rect2i()
var islands: Array[Dictionary] = []
var _types: Dictionary


static func generate(seed_val: int, tier_name: String, the_site: SettlementSite, data: Dictionary) -> SettlementLayout:
	var l := SettlementLayout.new(seed_val, tier_name, the_site, data)
	var t0 := Time.get_ticks_usec()
	if tier_name == "village":
		l._run_village()
	elif tier_name == "town":
		l._run_town()
	else:
		l._run_walled()
	l.build_ms = (Time.get_ticks_usec() - t0) / 1000.0
	return l


## Fields a snapshot leaves out: they are only used while the layout is being made.
const _SCRATCH: Array[String] = ["site", "_splitter"]


## The finished layout as bytes (WorldCache keeps the home city's): every script field but the scratch ones.
func snapshot() -> PackedByteArray:
	var d := {}
	for p: Dictionary in get_property_list():
		var name := String(p["name"])
		if int(p["usage"]) & PROPERTY_USAGE_SCRIPT_VARIABLE and not _SCRATCH.has(name):
			d[name] = get(name)
	return var_to_bytes(d)


## The layout a snapshot() was taken of; null if the bytes don't hold one.
static func restore(bytes: PackedByteArray) -> SettlementLayout:
	var v: Variant = bytes_to_var(bytes)
	if not (v is Dictionary) or not (v as Dictionary).has("kind"):
		return null
	var l := SettlementLayout.new(0, "", null, {})
	for name: String in v:
		l.set(name, v[name])
	return l


## `data` with the town tier set up for a town shape: the shape's overrides from `town_shapes` and then
## `params` (axis, shape, fwd, side, ...) merged into tiers.town. `data` is not changed.
static func town_data(data: Dictionary, params: Dictionary) -> Dictionary:
	var d := data.duplicate(true)
	var t: Dictionary = d["tiers"]["town"]
	var over: Dictionary = (d.get("town_shapes", {}) as Dictionary).get(String(params.get("shape", "trader")), {})
	for k: String in over:
		if k == "lots":
			(t["lots"] as Dictionary).merge(over["lots"], true)
		else:
			t[k] = over[k]
	for k: String in params:
		t[k] = params[k]
	return d


## The site size a tier wants (for synthetic sites).
static func site_size_for(tier_name: String, data: Dictionary) -> Vector2i:
	var t: Dictionary = data.get("tiers", {}).get(tier_name, {})
	var s := int(t.get("site", 120))
	if tier_name == "city" and BuildingShape.layout_version >= NEW_LOTS:
		s = int(((data.get("city_v9", {}) as Dictionary).get("tier", {}) as Dictionary).get("site", s))
	if tier_name == "village" and BuildingShape.layout_version >= NEW_LOTS:
		s = int((data.get("village_v9", {}) as Dictionary).get("site", s))
	return Vector2i(s, s)


func _init(seed_val: int, tier_name: String, the_site: SettlementSite, data: Dictionary) -> void:
	if the_site == null:
		return  # (restore(): every field comes from the snapshot)
	seed_value = seed_val
	tier = tier_name
	site = the_site
	cfg = data
	tcfg = cfg.get("tiers", {}).get(tier, {})
	_types = cfg.get("building_types", {})
	if BuildingShape.layout_version >= int(cfg.get("building_gap_min_version", 3)):
		building_gap = int(cfg.get("building_gap", 0))
	var big: Dictionary = cfg.get("big_taverns", {})
	if not big.is_empty() and BuildingShape.layout_version >= int(big.get("min_version", 7)):
		_apply_big_taverns(big)
	var oc: Dictionary = cfg.get("open_city", {})
	if tier == "city" and not oc.is_empty() and BuildingShape.layout_version >= int(oc.get("min_version", 5)):
		_apply_open_city(oc)
	if BuildingShape.layout_version >= NEW_LOTS:
		_apply_new_lots()
	size = site.size
	var n := size.x * size.y
	kind.resize(n)
	height = site.height.duplicate()
	district.resize(n)
	district.fill(0)
	ramp.resize(n)
	ramp.fill(0)
	inside.resize(n)
	inside.fill(0)
	occupant.resize(n)
	occupant.fill(0)
	ward_of.resize(n)
	ward_of.fill(-1)
	dist_wall.resize(n)
	dist_wall.fill(-1)
	island.resize(n)
	island.fill(0)
	wall_owner.resize(n)
	wall_owner.fill(0)
	sea_dist.resize(n)
	sea_dist.fill(-1)
	for i in n:
		kind[i] = Kind.WATER if site.water[i] == 1 else (Kind.ROCK if site.rock[i] == 1 else Kind.GRASS)
	_find_sea()
	_splitter = LotSplitter.new(self)


## Open cities (docs/plans/open_cities.md): works on a private copy of the data, so the shared
## settlements.json dictionary (and a city kind's merged copy) stay as they were.
func _apply_open_city(oc: Dictionary) -> void:
	open_city = true
	curved = bool(oc.get("curved", true))
	cfg = cfg.duplicate(true)
	open_cfg = cfg["open_city"]
	_types = cfg.get("building_types", {})
	building_gap = int(oc.get("building_gap", 3))
	var t: Dictionary = cfg["tiers"]["city"]
	var over: Dictionary = (oc.get("tier", {}) as Dictionary).duplicate(true)
	var scale := float(over.get("districts_scale", 1.0))
	var set_counts: Dictionary = over.get("districts_set", {})
	var market_scale := float(over.get("market_scale", 1.0))
	for k in ["districts_scale", "districts_set", "market_scale"]:
		over.erase(k)
	t.merge(over, true)
	if market_scale != 1.0:
		var m: Array = t.get("market", [20, 16])
		t["market"] = [maxi(10, roundi(float(m[0]) * market_scale)), maxi(8, roundi(float(m[1]) * market_scale))]
		var mmax: Array = oc.get("market_max", [])
		if mmax.size() == 2:
			t["market"] = [mini(int(t["market"][0]), int(mmax[0])), mini(int(t["market"][1]), int(mmax[1]))]  # (kinds with a big square keep it in bounds)
	var counts: Dictionary = (t.get("districts", {}) as Dictionary).duplicate()
	for k in counts:
		var n := int(counts[k])
		counts[k] = maxi(1, ceili(float(n) * scale)) if n > 0 and scale != 1.0 else n
	counts.merge(set_counts, true)
	t["districts"] = counts
	tcfg = t
	var dover: Dictionary = oc.get("districts", {})
	var all: Dictionary = dover.get("*", {})
	for dtype: String in cfg["districts"]:
		if dtype == "village":
			continue
		(cfg["districts"][dtype] as Dictionary).merge(all, true)
		if dover.has(dtype):
			(cfg["districts"][dtype] as Dictionary).merge(dover[dtype], true)
	for dtype: String in oc.get("required", {}):
		cfg["required"][dtype] = (oc["required"][dtype] as Array).duplicate()
	var sc: Dictionary = cfg.get("shapes", {})
	sc.merge(oc.get("shapes", {}), true)
	cfg["shapes"] = sc
	(cfg.get("min_footprint", {}) as Dictionary).merge(oc.get("min_footprint", {}), true)


## Big taverns (layout 7, data/settlements.json big_taverns): the tavern's minimum footprint and the lot ranges of the village
## district and the town tier. Works on a copy of the data.
func _apply_big_taverns(big: Dictionary) -> void:
	cfg = cfg.duplicate(true)
	tcfg = cfg.get("tiers", {}).get(tier, {})
	_types = cfg.get("building_types", {})
	(cfg.get("min_footprint", {}) as Dictionary).merge(big.get("min_footprint", {}), true)
	var lots: Dictionary = big.get("lots", {})
	var vd: Dictionary = cfg.get("districts", {}).get("village", {})
	var tl: Dictionary = tcfg.get("lots", {})
	for type: String in lots:
		if vd.has(type):
			vd[type] = (lots[type] as Dictionary).duplicate()
		if tl.has(type):
			tl[type] = (lots[type] as Dictionary).duplicate()


## Water bodies bigger than a share of the site are sea; the rest is river (or a pond).
func _find_sea() -> void:
	var n := kind.size()
	sea.resize(n)
	sea.fill(0)
	var w := size.x
	var seen := PackedByteArray()
	seen.resize(n)
	seen.fill(0)
	var share := float(cfg.get("sea_share", 0.1))
	for s in n:
		if kind[s] != Kind.WATER or seen[s] == 1:
			continue
		var comp: Array[int] = [s]
		seen[s] = 1
		var h := 0
		while h < comp.size():
			var i := comp[h]
			h += 1
			var x := i % w
			for qi in [i - 1 if x > 0 else -1, i + 1 if x < w - 1 else -1, i - w, i + w]:
				if qi >= 0 and qi < n and seen[qi] == 0 and kind[qi] == Kind.WATER:
					seen[qi] = 1
					comp.append(qi)
		if comp.size() > share * n:
			for i in comp:
				sea[i] = 1


# --- small helpers -------------------------------------------------------------------------

func idx(c: Vector2i) -> int:
	return c.y * size.x + c.x


@warning_ignore("integer_division")
func cell(i: int) -> Vector2i:
	return Vector2i(i % size.x, i / size.x)


func has(c: Vector2i) -> bool:
	return c.x >= 0 and c.y >= 0 and c.x < size.x and c.y < size.y


func _rng(stage: String) -> RandomNumberGenerator:
	var r := RandomNumberGenerator.new()
	r.seed = hash([seed_value, tier, stage])
	return r


static func is_street_kind(k: int) -> bool:
	return k == Kind.MAIN or k == Kind.SIDE or k == Kind.ALLEY or k == Kind.GATE or k == Kind.BRIDGE or k == Kind.PLAZA or k == Kind.DOCK


static func is_main_kind(k: int) -> bool:
	return k == Kind.MAIN or k == Kind.GATE or k == Kind.BRIDGE or k == Kind.PLAZA


func _vr(key: String, def: Array, src: Dictionary = {}) -> Vector2i:
	var a: Array = (src if not src.is_empty() else tcfg).get(key, def)
	return Vector2i(int(a[0]), int(a[1]))


func district_cfg(type: String) -> Dictionary:
	return cfg.get("districts", {}).get(type, {})


func district_type(id: int) -> String:
	return "" if id <= 0 or id > districts.size() else String(districts[id - 1].type)


## Summed-area tables of open, level ground per height level, for fast "does it fit" tests.
func _build_flat_tables() -> void:
	_flat.clear()
	var w := size.x + 1
	var t: Array[PackedInt32Array] = []
	for level in 4:
		var arr := PackedInt32Array()
		arr.resize(w * (size.y + 1))
		arr.fill(0)
		t.append(arr)
	var t0 := t[0]
	var t1 := t[1]
	var t2 := t[2]
	var t3 := t[3]
	for y in size.y:
		var r0 := 0
		var r1 := 0
		var r2 := 0
		var r3 := 0
		var up := y * w
		var row := (y + 1) * w
		for x in size.x:
			var i := y * size.x + x
			if kind[i] == Kind.GRASS:
				match height[i]:
					0: r0 += 1
					1: r1 += 1
					2: r2 += 1
					_: r3 += 1
			t0[row + x + 1] = t0[up + x + 1] + r0
			t1[row + x + 1] = t1[up + x + 1] + r1
			t2[row + x + 1] = t2[up + x + 1] + r2
			t3[row + x + 1] = t3[up + x + 1] + r3
	_flat = [t0, t1, t2, t3]


func _flat_rect(r: Rect2i, level: int) -> bool:
	if r.position.x < 0 or r.position.y < 0 or r.end.x > size.x or r.end.y > size.y:
		return false
	var t := _flat[level]
	var w := size.x + 1
	var s := t[r.end.y * w + r.end.x] - t[r.position.y * w + r.end.x] - t[r.end.y * w + r.position.x] + t[r.position.y * w + r.position.x]
	return s == r.size.x * r.size.y


func _rect_centre(r: Rect2i) -> Vector2i:
	return r.position + r.size / 2


# --- city and town -------------------------------------------------------------------------

func _run_walled() -> void:
	var stages: Array[Callable] = [_place_anchors, _build_walls, _paint_anchors, _route_main_streets, _build_waterfront,
		_add_squares, _measure_wall_distance, _build_wards, _type_districts, _cut_streets, _compute_ramps, _place_lots,
		_grow_buildings, _drop_unreachable, _fill_back_plots, _assign_required, _mud_leftovers, _shape_buildings, _measure_blocks,
		_place_hitching_posts, _place_farms]
	if open_city:
		# Open city: exactly the planned buildings, spaced out; leftover lot ground is garden.
		stages = [_place_anchors, _build_walls, _paint_anchors, _route_main_streets, _build_waterfront,
			_add_squares, _plant_islands, _measure_wall_distance, _build_wards, _type_districts, _cut_streets, _compute_ramps, _place_open_lots,
			_drop_unreachable, _shape_buildings, _garden_leftovers, _measure_blocks, _place_hitching_posts, _place_farms]
		if BuildingShape.layout_version >= NEW_LOTS:
			stages.insert(stages.find(_place_open_lots), _wish_lights)
			stages.append(_settle_lights)
	for st in stages:
		var t0 := Time.get_ticks_usec()
		st.call()
		timings[st.get_method()] = (Time.get_ticks_usec() - t0) / 1000.0
	problems.append_array(validate())
	_splitter = null  # (it points back at us)


func _place_anchors() -> void:
	var rng := _rng("anchors")
	_build_flat_tables()
	centre = Vector2(size) * 0.5
	radius = float(tcfg.get("wall_radius", 50))
	var full := _vr("castle", [14, 12])
	var cm := int(tcfg.get("castle_margin", 5))
	var reach := radius * 0.68
	var found := false
	# The highest level the castle fits on (shrinking it a little for a small plateau).
	for level in range(3, -1, -1):
		for scale in [1.0, 0.85, 0.72]:
			var cs := Vector2i((Vector2(full) * scale).round())
			var best := -INF
			for y in range(int(centre.y - reach), int(centre.y + reach), 2):
				for x in range(int(centre.x - reach), int(centre.x + reach), 2):
					var p := Vector2(x, y)
					var d := p.distance_to(centre)
					if d > reach:
						continue
					var r := Rect2i(Vector2i(x, y) - cs / 2, cs)
					if not _flat_rect(r.grow(cm + 1), level):
						continue
					var score := -absf(d - radius * 0.35) + rng.randf() * 6.0
					if score > best:
						best = score
						castle_rect = r
						found = true
			if found or level == 0:
				break
		if found:
			break
	var cs := full
	if not found:
		problems.append("no room for the castle")
		castle_rect = Rect2i(Vector2i(centre) - cs / 2, cs)
	_raise_motte(castle_rect.grow(cm))
	# The market: flat ground near the centre, clear of the castle.
	var ms0 := _vr("market", [14, 12])
	var ms := ms0
	var best_m := -INF
	var min_gap := radius * float(tcfg.get("market_castle_min", 0.3))
	var cc := Vector2(_rect_centre(castle_rect))
	for shrink in ([1.0, 0.82, 0.66, 0.5] if open_city else [1.0]):  # (open cities: a big square gives way to a smaller one where the land is tight)
		ms = ms0 if shrink >= 1.0 else Vector2i(maxi(14, roundi(ms0.x * shrink)), maxi(12, roundi(ms0.y * shrink)))
		for reach_f in [0.5, 0.7, 0.85]:
			var mreach: float = radius * reach_f
			for y in range(int(centre.y - mreach), int(centre.y + mreach)):
				for x in range(int(centre.x - mreach), int(centre.x + mreach)):
					var p := Vector2(x, y)
					if p.distance_to(centre) > mreach or p.distance_to(cc) < min_gap:
						continue
					var r := Rect2i(Vector2i(x, y) - ms / 2, ms)
					if r.grow(8).intersects(compound_rect):
						continue
					var lvl := int(height[idx(Vector2i(x, y))])
					if not _flat_rect(r.grow(2), lvl):
						continue
					var score := -p.distance_to(centre) - lvl * 15.0 + rng.randf() * 3.0
					if score > best_m:
						best_m = score
						market_rect = r
			if best_m > -INF:
				break
		if best_m > -INF:
			break
	if best_m == -INF:
		problems.append("no room for the market")
		market_rect = Rect2i(Vector2i(centre) - ms / 2, ms)


## The castle compound stands one level above its surroundings: on a hilltop by nature, on
## flat ground on a man-made motte with retaining walls.
func _raise_motte(compound: Rect2i) -> void:
	compound_rect = compound
	var level := int(height[idx(_rect_centre(compound))])
	var natural := false
	var ring := compound.grow(6)
	for y in range(ring.position.y, ring.end.y):
		for x in range(ring.position.x, ring.end.x):
			var c := Vector2i(x, y)
			if has(c) and not compound.has_point(c) and kind[idx(c)] == Kind.GRASS and int(height[idx(c)]) < level:
				natural = true
	var man_made := not natural and level < 3 and not SiteSampler.flat_settlements()
	if man_made:
		level += 1
		for y in range(compound.position.y, compound.end.y):
			for x in range(compound.position.x, compound.end.x):
				height[idx(Vector2i(x, y))] = level
	motte = {"rect": compound, "level": level, "man_made": man_made}
	# (The flat tables are left as they were: the market keeps well clear of the compound.)


func _build_walls() -> void:
	var walls := SettlementWalls.new(self)
	if not walls.build_town_wall(_rng("wall")):
		problems.append("the wall does not hold the castle and market")
	walls.build_castle_wall(compound_rect, _rng("castle_wall"))


func _paint_anchors() -> void:
	_paint_plaza(market_rect, "market")
	# The castle: a big keep, its door toward the market.
	var to_market := _rect_centre(market_rect) - _rect_centre(castle_rect)
	var f := 0
	if absi(to_market.x) > absi(to_market.y):
		f = 1 if to_market.x > 0 else 3
	else:
		f = 2 if to_market.y > 0 else 0
	var cc := _rect_centre(castle_rect)
	var door := cc
	match f:
		0: door = Vector2i(cc.x, castle_rect.position.y)
		1: door = Vector2i(castle_rect.end.x - 1, cc.y)
		2: door = Vector2i(cc.x, castle_rect.end.y - 1)
		3: door = Vector2i(castle_rect.position.x, cc.y)
	var placed := {"rect": castle_rect, "door": door, "facing": f}
	if BuildingShape.layout_version >= NEW_LOTS:
		var shapes := SetCatalogue.choices("castle", "S", cc, [], _rng("castle shape").randf(), "desert" if site.desert else "")
		if not shapes.is_empty():  # a finished castle: its gate is always to the south, where one sees it
			f = 2
			var s := SetCatalogue.rect_for(shapes[0], "S").min(castle_rect.size)
			if s == SetCatalogue.rect_for(shapes[0], "S"):  # (a small plateau may have shrunk its ground)
				castle_rect = Rect2i(castle_rect.position + (castle_rect.size - s) / 2, s)
				door = SetCatalogue.door_at(shapes[0], "S", castle_rect)
				placed = {"rect": castle_rect, "door": door, "facing": f, "set": shapes[0]}
			else:
				f = placed.facing
	castle_front = door + DIRS[f]
	var court: Array[Vector2i] = []  # the way through a castle's own court, from its door to where its ground ends
	while placed.has("set") and castle_rect.has_point(castle_front):
		court.append(castle_front)
		castle_front += DIRS[f]
	if not court.is_empty():
		placed["porch"] = court
	var b := _add_building(placed, -1, "castle", 3, true)
	for c in court:
		occupant[idx(c)] = 0
	b["throne_room"] = true
	var tr := Rect2i(castle_rect.position + castle_rect.size / 3, castle_rect.size / 3)
	b["throne_rect"] = tr
	# The market: stalls in rows, a fountain in the middle.
	var mc := _rect_centre(market_rect)
	var fs := int(open_cfg.get("market_fountain", 2)) if curved else 2  # (open cities: a big market fountain, fs x fs tiles)
	landmarks.append({"type": "fountain", "rect": Rect2i(mc - Vector2i(fs / 2, fs / 2), Vector2i(fs, fs))})
	for row_y in [market_rect.position.y + 3, market_rect.end.y - 4]:
		if curved:
			break  # (open cities: the stalls stand by the islands, see _plant_islands)
		for x in range(market_rect.position.x + 3, market_rect.end.x - 4, 4):
			if absi(x + 1 - mc.x) <= 2 and absi(row_y - mc.y) <= 2:
				continue
			landmarks.append({"type": "market_stall", "rect": Rect2i(Vector2i(x, row_y), Vector2i(2, 1))})


func _paint_plaza(r: Rect2i, type: String) -> void:
	var round_it := curved and type != "bailey" and type != "green"
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			if round_it and not _in_round_plaza(r, Vector2i(x, y)):
				continue
			kind[idx(Vector2i(x, y))] = Kind.PLAZA
	plazas.append({"type": type, "rect": r, "round": round_it})


# --- open cities: round plazas and planted islands ---------------------------------------------

## Is cell `c` inside the rounded outline of plaza rect `r` (a squircle: corners cut, sides straight)?
func _in_round_plaza(r: Rect2i, c: Vector2i) -> bool:
	var e := float(open_cfg.get("plaza_exponent", 2.6))
	var dx := absf(float(c.x) - (r.position.x + (r.size.x - 1) * 0.5)) / (r.size.x * 0.5)
	var dy := absf(float(c.y) - (r.position.y + (r.size.y - 1) * 0.5)) / (r.size.y * 0.5)
	return pow(dx, e) + pow(dy, e) <= 1.0


func _walkable_street(k: int) -> bool:
	return k == Kind.PLAZA or k == Kind.MAIN or k == Kind.SIDE or k == Kind.GATE or k == Kind.BRIDGE or k == Kind.ALLEY or k == Kind.DOCK


## Planted islands (design: open_cities.md, Garden District reference). Each island is a set of GARDEN
## cells inside a plaza or a wide main street; `island` marks them (1 = planted, 2 = kerb: an island
## cell with a street cell beside it) and `islands` lists them for the art. Every island is at least 2
## tiles across and has 3+ clear street cells all round it (checked cell by cell), so everything stays
## reachable. Stalls and the fountain stay clear of them.
func _plant_islands() -> void:
	if not curved:
		return
	var rng := _rng("islands")
	var icfg: Dictionary = open_cfg.get("islands", {})
	for pi in plazas.size():
		var p: Dictionary = plazas[pi]
		if not bool(p.get("round", false)):
			continue
		var made := _plant_plaza_islands(pi, p, icfg)
		if p.type == "market":
			_place_stalls(p, made)
	_plant_fork_islands(rng, icfg)
	for isl in islands:
		var kerb: Array[Vector2i] = []
		for c: Vector2i in isl.cells:
			for d in DIRS:
				var q: Vector2i = c + d
				if not has(q) or island[idx(q)] == 0:
					island[idx(c)] = 2
					kerb.append(c)
					break
		isl["kerb"] = kerb


## Direction (angle from the centre) of every street that arrives at a round plaza, one per street.
func _arrival_angles(r: Rect2i, ctr: Vector2) -> Array[float]:
	var raw: Array[float] = []
	var g := r.grow(1)
	for y in range(g.position.y, g.end.y):
		for x in range(g.position.x, g.end.x):
			var q := Vector2i(x, y)
			if not has(q) or r.has_point(q) and kind[idx(q)] == Kind.PLAZA:
				continue
			var k := kind[idx(q)]
			if k != Kind.MAIN and k != Kind.GATE and k != Kind.BRIDGE:
				continue
			for d in DIRS:
				if r.has_point(q + d) and kind[idx(q + d)] == Kind.PLAZA:
					raw.append(fposmod((Vector2(q) - ctr).angle(), TAU))
					break
	raw.sort()
	var groups: Array[Array] = []
	for a in raw:
		if groups.is_empty() or a - float(groups[-1][-1]) > 0.5:
			groups.append([a])
		else:
			groups[-1].append(a)
	if groups.size() > 1 and float(groups[0][0]) + TAU - float(groups[-1][-1]) <= 0.5:
		groups[0].append_array(groups.pop_back().map(func(a: float) -> float: return a - TAU))
	var out: Array[float] = []
	for gr in groups:
		var sx := 0.0
		var sy := 0.0
		for a: float in gr:
			sx += cos(a)
			sy += sin(a)
		out.append(fposmod(atan2(sy, sx), TAU))
	out.sort()
	return out


func _clear_offsets(radius: float) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	var n := ceili(radius)
	for dy in range(-n, n + 1):
		for dx in range(-n, n + 1):
			if dx * dx + dy * dy <= radius * radius:
				out.append(Vector2i(dx, dy))
	return out


## Do all of `cells` have `clear` tiles of street (or plaza) round them? (`own`: the island's own cells,
## `occupied`: cells of the fountain and other props, which only need `prop_gap` tiles to the island.)
func _island_clear(cells: Array[Vector2i], own: Dictionary, occupied: Dictionary, icfg: Dictionary) -> bool:
	var offs := _clear_offsets(float(icfg.get("clear", 3.0)))
	var near := _clear_offsets(float(icfg.get("prop_gap", 2.0)))
	for c in cells:
		for o in offs:
			var q := c + o
			if not has(q):
				return false
			var qi := idx(q)
			if own.has(qi):
				continue
			if island[qi] != 0 or not _walkable_street(kind[qi]):
				return false
		for o in near:
			var q := c + o
			if has(q) and occupied.has(idx(q)):
				return false
	return true


func _has_2x2(cells: Array[Vector2i]) -> bool:
	var s := {}
	for c in cells:
		s[c] = true
	for c in cells:
		if s.has(c + Vector2i(1, 0)) and s.has(c + Vector2i(0, 1)) and s.has(c + Vector2i(1, 1)):
			return true
	return false


func _prop_cells() -> Dictionary:
	var occ := {}
	for lm in landmarks:
		var r: Rect2i = lm.rect
		for y in range(r.position.y, r.end.y):
			for x in range(r.position.x, r.end.x):
				occ[idx(Vector2i(x, y))] = true
	return occ


func _commit_island(cells: Array[Vector2i], type: String, plaza_i: int, centre_pt: Vector2, extra: Dictionary = {}) -> Dictionary:
	for c in cells:
		kind[idx(c)] = Kind.GARDEN
		island[idx(c)] = 1
	var isl := {"id": islands.size(), "type": type, "plaza": plaza_i, "cells": cells, "kerb": [] as Array[Vector2i], "centre": centre_pt}
	isl.merge(extra)
	islands.append(isl)
	return isl


## 2-4 crescents round the centre object of a rounded plaza, one in each wide gap between the streets
## that arrive (the fountain's ring of paving stays open). Returns [{angle, r_out}] of the ones kept.
func _plant_plaza_islands(pi: int, p: Dictionary, icfg: Dictionary) -> Array[Dictionary]:
	var r: Rect2i = p.rect
	var ctr := Vector2(r.position) + Vector2(r.size - Vector2i.ONE) * 0.5
	if p.type == "market" and icfg.has("market"):
		return _plant_market_islands(pi, p, icfg)
	var arrivals := _arrival_angles(r, ctr)
	if arrivals.is_empty():
		arrivals.append(PI * 0.5)
	if arrivals.size() == 1:
		var a0 := arrivals[0]
		arrivals = [a0, fposmod(a0 + 2.1, TAU), fposmod(a0 + 4.2, TAU)]
		arrivals.sort()
	var sectors: Array[Vector2] = []  # (centre angle, gap)
	for k in arrivals.size():
		var a := arrivals[k]
		var b := arrivals[(k + 1) % arrivals.size()]
		var gap := fposmod(b - a, TAU)
		if gap < float(icfg.get("min_gap", 1.2)):
			continue
		var parts := maxi(1, roundi(gap / float(icfg.get("sector_rad", 1.8))))  # a wide gap holds several islands
		for q in parts:
			sectors.append(Vector2(a + gap * (q + 0.5) / parts, gap / parts))
	sectors.sort_custom(func(x: Vector2, y: Vector2) -> bool: return x.y > y.y)
	var occupied := _prop_cells()
	var tries: Array = icfg.get("tries", [[4.4, 2.8], [4.2, 2.4], [4.0, 2.2], [3.6, 2.2]])
	if p.type == "market":  # a bigger fountain pushes the islands out (the gap to it stays prop_gap)
		var grow := (float(open_cfg.get("market_fountain", 2)) - 2.0) * float(icfg.get("fountain_grow", 1.4))
		tries = tries.map(func(t: Array) -> Array: return [float(t[0]) + grow, t[1]])
	var made: Array[Dictionary] = []
	var want := int(icfg.get("max_per_plaza", 4))
	var thetas: Array[float] = []  # (the middle of each gap between the arriving streets first, then either side of it)
	for sec in sectors:
		for shift in [0.0, 0.3, -0.3]:
			thetas.append(sec.x + shift)
	if thetas.is_empty():
		for k in 12:
			thetas.append(TAU * k / 12.0)
	var room := _room_map(r, occupied, icfg)
	# Largest first: the longest, thickest band that fits at any listed angle, until `want` are placed. Most
	# candidates are thrown out by a handful of lookups in the clearance map; only a fitting one is worked out.
	for floor_k in [float(icfg.get("min_shrink", 0.85)), 0.0]:  # (the second pass, shapes allowed to shrink more, only when under two islands)
		if floor_k == 0.0 and made.size() >= 2:
			break
		var more := true
		while more and made.size() < want:
			more = false
			for length: float in icfg.get("lengths", [9.0, 8.0, 7.0, 6.0, 5.0]):
				for t: Array in tries:
					var mid := float(t[0]) + float(t[1]) * 0.5
					for theta in thetas:
						if not _arc_fits_room(ctr, theta, length * 0.5 / mid, mid, float(t[1]) * 0.5, room):
							continue
						var shape := _arc_island(ctr, theta, length * 0.5 / mid, float(t[0]), float(t[1]), occupied, icfg, floor_k, room)
						if shape.is_empty():
							continue
						var cells: Array[Vector2i] = shape["cells"]
						if cells.size() < int(icfg.get("min_cells", 8)) or not _has_2x2(cells):
							continue
						var own := {}
						for c in cells:
							own[idx(c)] = true
						if not _island_clear(cells, own, occupied, icfg):
							continue
						_commit_island(cells, "plaza", pi, ctr + Vector2.from_angle(theta) * mid, {"angle": theta, "ring": float(t[0]) + float(t[1]), "outline": shape["outline"]})
						made.append({"angle": theta, "r_out": float(t[0]) + float(t[1])})
						_room_take(room, cells, icfg)
						more = true
						break
					if more:
						break
				if more:
					break
	if made.size() > 0:
		p["islands"] = made.size()
	return made


## The market square: a ring of 3-4 generous kerbed islands round the fountain (7-10 long, 3.5-5 deep),
## spaced evenly with 3+ clear cells between them. For each start angle and count (4, else 3) the slots are
## filled one by one with the biggest band that fits near its angle (the clearance map `room` decides, the
## shape and _island_clear confirm); the ring with the most ground wins. Returns [{angle, r_out}].
func _plant_market_islands(pi: int, p: Dictionary, icfg_in: Dictionary) -> Array[Dictionary]:
	var icfg := icfg_in.duplicate()
	var mc: Dictionary = icfg["market"]
	icfg["min_cover"] = float(mc.get("min_cover", icfg.get("min_cover", 0.15)))
	var r: Rect2i = p.rect
	var ctr := Vector2(r.position) + Vector2(r.size - Vector2i.ONE) * 0.5
	var occupied := _prop_cells()
	var room0 := _room_map(r, occupied, icfg)
	var lengths: Array = mc.get("lengths", [10.0, 9.0, 8.0, 7.5])
	var depths: Array = mc.get("depths", [5.0, 4.5, 4.0, 3.8])
	var r0s: Array = mc.get("r0", [5.2, 6.0, 6.8, 7.6, 8.4])
	var window := float(mc.get("window", 0.5))
	var wstep := float(mc.get("window_step", 0.1))
	var floor_k := float(mc.get("min_shrink", 0.92))
	var best: Array[Dictionary] = []
	var best_score := -1.0
	var t_start := Time.get_ticks_usec()
	var good := float(mc.get("good_cells", 44))
	for n: int in mc.get("counts", [4, 3]):
		for oi in int(mc.get("offsets", 4)):
			var phi := TAU / n * oi / int(mc.get("offsets", 4))
			var room := room0.duplicate()
			var ring: Array[Dictionary] = []
			var score := 0.0
			for k in n:
				var theta0 := phi + TAU * k / n
				var found := {}
				for length: float in lengths:
					for depth: float in depths:
						for r0: float in r0s:
							var mid := r0 + depth * 0.5
							for si in range(0, int(window / wstep) + 1):
								for sg in ([0.0] if si == 0 else [1.0, -1.0]):
									var theta: float = theta0 + sg * si * wstep
									if not _arc_fits_room(ctr, theta, length * 0.5 / mid, mid, depth * 0.5, room):
										continue
									var shape := _arc_island(ctr, theta, length * 0.5 / mid, r0, depth, occupied, icfg, floor_k, room)
									if shape.is_empty():
										continue
									var cells: Array[Vector2i] = shape["cells"]
									var own := {}
									for c in cells:
										own[idx(c)] = true
									if not _has_2x2(cells) or not _island_clear(cells, own, occupied, icfg):
										continue
									if _hidden_share(cells) > float(mc.get("max_hidden", 0.2)):
										continue
									found = {"theta": theta, "mid": mid, "r_out": r0 + depth, "shape": shape}
									break
								if not found.is_empty():
									break
							if not found.is_empty():
								break
						if not found.is_empty():
							break
					if not found.is_empty():
						break
				if found.is_empty():
					continue
				var cells2: Array[Vector2i] = found.shape["cells"]
				_room_take(room, cells2, icfg)
				ring.append(found)
				score += cells2.size()
			if ring.size() >= 3 and score > best_score:
				best_score = score
				best.assign(ring)
			if best.size() == 4 and best_score >= good * 4.0:  # (big enough all round: no need to look further)
				break
		if best.size() == 4 and best_score >= good * 4.0:
			break
	timings["market_islands"] = (Time.get_ticks_usec() - t_start) / 1000.0
	if best.is_empty():  # (a cramped square: the ordinary crescents)
		var icfg2 := icfg_in.duplicate()
		icfg2.erase("market")
		return _plant_plaza_islands(pi, p, icfg2)
	var made: Array[Dictionary] = []
	for f in best:
		var shape: Dictionary = f.shape
		_commit_island(shape["cells"], "plaza", pi, ctr + Vector2.from_angle(float(f.theta)) * float(f.mid),
			{"angle": float(f.theta), "ring": float(f.r_out), "outline": shape["outline"], "length": shape["length"], "depth": shape["depth"]})
		made.append({"angle": float(f.theta), "r_out": float(f.r_out)})
	p["islands"] = made.size()
	return made


## The share of `cells` with ground that is not street (so a building will stand there) a few cells down-screen
## (+x +y) of them: a tall roof there would draw over the island.
func _hidden_share(cells: Array[Vector2i]) -> float:
	var n := 0
	for c in cells:
		for o in [Vector2i(5, 5), Vector2i(4, 5), Vector2i(5, 4)]:
			var q: Vector2i = c + o
			if has(q) and not _walkable_street(kind[idx(q)]) and island[idx(q)] == 0:
				n += 1
				break
	return float(n) / maxf(1.0, float(cells.size()))


## The plaza cells with `clear` free street cells round them (and `prop_gap` to props): where an island may
## stand (a quick test before a shape is fitted; _island_clear stays the judge).
func _room_map(r: Rect2i, occupied: Dictionary, icfg: Dictionary) -> Dictionary:
	var out := {}
	var offs := _clear_offsets(maxf(float(icfg.get("clear", 3.0)), float(icfg.get("prop_gap", 2.0))))
	var w := size.x
	var deltas := PackedInt32Array()
	for o in offs:
		deltas.append(o.y * w + o.x)
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			var i := y * w + x
			if kind[i] != Kind.PLAZA or island[i] != 0 or occupied.has(i):
				continue
			var ok := true
			for k in offs.size():
				var q := Vector2i(x + offs[k].x, y + offs[k].y)
				if q.x < 0 or q.y < 0 or q.x >= size.x or q.y >= size.y:
					ok = false
					break
				var qi := i + deltas[k]
				if island[qi] != 0 or occupied.has(qi) or not _walkable_street(kind[qi]):
					ok = false
					break
			if ok:
				out[i] = true
	return out


## An island took `cells`: nothing within `clear` of them has room for another any more.
func _room_take(room: Dictionary, cells: Array[Vector2i], icfg: Dictionary) -> void:
	var offs := _clear_offsets(maxf(float(icfg.get("clear", 3.0)), float(icfg.get("prop_gap", 2.0))))
	for c in cells:
		for o in offs:
			if has(c + o):
				room.erase(idx(c + o))


## A first look at an arc band (see _arc_island): are points along its middle and both edges, and its ends,
## all in cells of `room`?
func _arc_fits_room(ctr: Vector2, theta: float, half: float, mid: float, h: float, room: Dictionary) -> bool:
	var n := maxi(2, ceili(2.0 * half * mid / 0.8))
	for i in n + 1:
		var a := theta + lerpf(-half, half, float(i) / n)
		var d := Vector2.from_angle(a)
		for rr in [mid, mid - h * 0.9, mid + h * 0.9]:
			var q := Vector2i((ctr + d * rr).round())
			if not has(q) or not room.has(idx(q)):
				return false
	return true


## An island of true shape: a band of constant thickness round `ctr` (between radii r0 and r0 + thick, about
## `half` radians either side of `theta`, round ends), its blocked cells picked from the outline: {"outline",
## "cells"}, or {} when it does not fit. A shape that covers a sliver of some cell (under `min_cover`) is shrunk,
## never notched, and every cell it touches must be free plaza.
func _arc_island(ctr: Vector2, theta: float, half: float, r0: float, thick: float, occupied: Dictionary, icfg: Dictionary, shrink_floor: float, room: Dictionary) -> Dictionary:
	var h := thick * 0.5
	var mid := r0 + h
	var min_r := float(icfg.get("min_radius", 0.8))
	var min_cover := float(icfg.get("min_cover", 0.15))
	var alpha0 := maxf(0.03, half - h / mid)
	var k := 1.0
	while h * k >= min_r and k >= shrink_floor:  # (shrunk towards the middle of the band, thickness and length together)
		var poly := IslandShape.arc_band(ctr, mid, h * k, theta - alpha0 * k, theta + alpha0 * k)
		if IslandShape.no_slivers(poly, min_cover):
			var cells: Array[Vector2i] = IslandShape.cells_of(poly)["cells"]
			for c in cells:
				if not has(c) or kind[idx(c)] != Kind.PLAZA or occupied.has(idx(c)) or not room.has(idx(c)):
					return {}
			return {"outline": poly, "cells": cells, "length": 2.0 * (alpha0 * k * mid + h * k), "depth": 2.0 * h * k}
		k -= 0.05
	return {}


## The cells of a crescent round `ctr`: between radius r0 and r0 + thick (thickest in the middle,
## tapering to the ends, bowed outward a little), within `half` radians of `theta`.
func _crescent(r: Rect2i, ctr: Vector2, theta: float, half: float, r0: float, thick: float, occupied: Dictionary) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			var c := Vector2i(x, y)
			var ci := idx(c)
			if kind[ci] != Kind.PLAZA or occupied.has(ci):
				continue
			var v := Vector2(c) - ctr
			var d := v.length()
			if d < r0 - 0.2 or d > r0 + thick + 0.8:
				continue
			var u := angle_difference(theta, v.angle()) / half
			if absf(u) >= 1.0:
				continue
			var taper := sqrt(1.0 - u * u)
			var inner := r0 + 0.35 * u * u + 0.25 * sin(u * 2.4)
			var width := thick * pow(taper, 0.7)
			if d >= inner and d <= inner + width:
				out.append(c)
	return out


## Market stalls, on the ring of paving between the islands and the shopfronts: one at each island's angle and
## then in the gaps between them, up to open_city.islands.market.stalls, each 3 (else 2) clear cells from every
## island (kerb, awning and sign included), 4+ from the other stalls, off the plaza's edge.
func _place_stalls(p: Dictionary, made: Array[Dictionary]) -> void:
	var r: Rect2i = p.rect
	var ctr := Vector2(r.position) + Vector2(r.size - Vector2i.ONE) * 0.5
	var occupied := _prop_cells()
	var mcfg: Dictionary = (open_cfg.get("islands", {}) as Dictionary).get("market", {})
	var angles: Array[float] = []
	for m in made:
		angles.append(float(m.angle))
	angles.sort()
	var order: Array[float] = angles.duplicate()
	for k in angles.size():
		var a := angles[k]
		var b := angles[(k + 1) % angles.size()] + (TAU if k == angles.size() - 1 else 0.0)
		order.append((a + b) * 0.5)
		order.append(a + (b - a) * 0.25)  # (and, if the ring has room, in between those again)
		order.append(a + (b - a) * 0.75)
	var want := maxi(made.size(), int(mcfg.get("stalls", made.size()))) if mcfg.has("stalls") else made.size()
	var placed: Array[Rect2i] = []
	for ang in order:
		if placed.size() >= want:
			break
		var dir := Vector2.from_angle(ang)
		var done := false
		for margin in [3, 2]:
			for step in 24:
				var s: Vector2 = ctr + dir * (20.0 - step * 0.5)
				var rect := Rect2i(Vector2i(s.round()) - Vector2i(1, 0), Vector2i(2, 1))
				if _stall_ok(r, rect, occupied, placed, margin):
					landmarks.append({"type": "market_stall", "rect": rect})
					placed.append(rect)
					done = true
					break
			if done:
				break


func _stall_ok(r: Rect2i, rect: Rect2i, occupied: Dictionary, placed: Array[Rect2i], margin: int) -> bool:
	for o in placed:
		if o.grow(4).intersects(rect):
			return false
	for y in range(rect.position.y - margin, rect.end.y + margin):
		for x in range(rect.position.x - margin, rect.end.x + margin):
			var q := Vector2i(x, y)
			if not has(q):
				return false
			if rect.has_point(q):
				if kind[idx(q)] != Kind.PLAZA or island[idx(q)] != 0 or occupied.has(idx(q)):
					return false
			elif island[idx(q)] != 0:
				return false
	return _near_plaza_edge(r, rect) > 1


## How many cells of plaza the stall has on each side before the plaza's edge (min over the 4 sides, capped).
func _near_plaza_edge(r: Rect2i, stall: Rect2i) -> int:
	var best := 3
	for d in DIRS:
		var n := 0
		var q := stall.position if d.x + d.y < 0 else stall.end - Vector2i.ONE
		for step in 3:
			q += d
			if has(q) and kind[idx(q)] == Kind.PLAZA:
				n += 1
			else:
				break
		best = mini(best, n)
	return best


## Wide places on main streets (forks, junctions): a planted lens, sized to leave 3+ clear cells all round.
func _plant_fork_islands(rng: RandomNumberGenerator, icfg: Dictionary) -> void:
	var need := float(icfg.get("fork_min_width", 4.8))
	var spacing := float(icfg.get("fork_spacing", 11.0))
	var keep_off := int(icfg.get("fork_wall_gap", 9))
	var scan := _clear_offsets(need)
	scan.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return a.length_squared() < b.length_squared())
	var wide := _clear_offsets(8.0)
	wide.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return a.length_squared() < b.length_squared())
	var cands: Array[Vector2i] = []
	var widths := {}
	for i in kind.size():
		if kind[i] != Kind.MAIN or island[i] != 0:
			continue
		var c := cell(i)
		var ok := true
		for o in scan:
			var q := c + o
			if not has(q) or not _walkable_street(kind[idx(q)]):
				ok = false
				break
		if not ok:
			continue
		var wdt := 8.0
		for o in wide:
			var q := c + o
			if not has(q) or not _walkable_street(kind[idx(q)]):
				wdt = Vector2(o).length()
				break
		widths[c] = wdt
		cands.append(c)
	cands.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return float(widths[a]) > float(widths[b]) or (float(widths[a]) == float(widths[b]) and (a.y < b.y or (a.y == b.y and a.x < b.x))))
	var picked: Array[Vector2i] = []
	var occupied := _prop_cells()
	var max_n := int(icfg.get("fork_max", 6))
	for c in cands:
		if picked.size() >= max_n:
			break
		var near_pick := false
		for q in picked:
			if Vector2(q).distance_to(Vector2(c)) < spacing:
				near_pick = true
		if near_pick:
			continue
		var bad := false
		var lvl := height[idx(c)]
		for dy in range(-keep_off, keep_off + 1):
			for dx in range(-keep_off, keep_off + 1):
				var q := c + Vector2i(dx, dy)
				if not has(q):
					bad = true
					continue
				var k := kind[idx(q)]
				if k == Kind.WALL or k == Kind.TOWER or k == Kind.GATE or k == Kind.WATER_GATE or k == Kind.WATER:
					bad = true
				elif (k == Kind.PLAZA and absi(dx) <= 6 and absi(dy) <= 6) or (absi(dx) <= 5 and absi(dy) <= 5 and (height[idx(q)] != lvl or kind[idx(q)] == Kind.BRIDGE)):
					bad = true
			if bad:
				break
		if bad:
			continue
		var a := clampf(float(widths[c]) - 3.3, 1.7, float(icfg.get("fork_max_semi", 3.4)))
		var b := a * 0.6
		var ang: float = [0.0, PI * 0.25, PI * 0.5, PI * 0.75][rng.randi() % 4]
		var cells: Array[Vector2i] = []
		var poly := PackedVector2Array()
		var rad := maxf(b, float(icfg.get("min_radius", 0.8)) + 0.2)
		var min_cover := float(icfg.get("min_cover", 0.15))
		while rad >= float(icfg.get("min_radius", 0.8)):  # (a stadium; shrunk, never notched, until no cell is covered by a sliver)
			poly = IslandShape.capsule(Vector2(c), ang, maxf(a - rad, 0.3), rad)
			var res := IslandShape.cells_of(poly)
			if float(res["min_cover"]) >= min_cover:
				cells = res["cells"]
				break
			rad -= 0.02
		var all_main := not cells.is_empty()
		for q in cells:
			if not has(q) or kind[idx(q)] != Kind.MAIN:
				all_main = false
		if not all_main or cells.size() < int(icfg.get("min_cells", 8)) or not _has_2x2(cells):
			continue
		var own := {}
		for q in cells:
			own[idx(q)] = true
		if not _island_clear(cells, own, occupied, icfg):
			continue
		_commit_island(cells, "fork", -1, Vector2(c), {"outline": poly})
		picked.append(c)


## Where outside roads arrive: points on the site's edge, spread round the compass, on land.
func _entry_points(count: int, rng: RandomNumberGenerator, min_out: float) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	var angles: Array[float] = []
	var base := rng.randf() * TAU
	for g in count:
		var th := base + g * TAU / count + rng.randf_range(-0.2, 0.2) * TAU / count
		for attempt in 16:
			var a := th + (attempt / 2) * 0.18 * (1 if attempt % 2 == 0 else -1)
			var ok := true
			for other in angles:
				if absf(angle_difference(a, other)) < 0.7:
					ok = false
			if not ok:
				continue
			var e := _edge_entry(a, min_out)
			if e.x >= 0:
				out.append(e)
				angles.append(a)
				break
	return out


## Is there water within `r` cells of `c`? (Curved cities: a road does not arrive on a shore and start with a bridge.)
func _water_near(c: Vector2i, r: int) -> bool:
	for dy in range(-r, r + 1):
		for dx in range(-r, r + 1):
			var q := c + Vector2i(dx, dy)
			if has(q) and kind[idx(q)] == Kind.WATER:
				return true
	return false


func _edge_entry(a: float, min_out: float) -> Vector2i:
	var dir := Vector2.from_angle(a)
	var t := 0.0
	while has(Vector2i((centre + dir * (t + 1.0)).round())):
		t += 1.0
	while t > min_out:
		var c := Vector2i((centre + dir * t).round())
		if has(c) and (kind[idx(c)] == Kind.GRASS) and c.x > 1 and c.y > 1 and c.x < size.x - 2 and c.y < size.y - 2 and not (curved and _water_near(c, 4)):
			return c
		t -= 1.0
	return Vector2i(-1, -1)


func _route_main_streets() -> void:
	var rng := _rng("streets")
	var net := StreetNetwork.new(self, rng.randi(), cfg.get("street_cost", {}))
	var gr := _vr("gates", [2, 3])
	var entries := _entry_points(rng.randi_range(gr.x, gr.y), rng, radius * 1.15)
	var mc := _rect_centre(market_rect)
	var width := int(tcfg.get("main_width", 4))
	for e in entries:
		var path := net.route(e, mc)
		if path.is_empty():
			problems.append("no main street from %s" % e)
			continue
		net.paint(path, Kind.MAIN, width)
		streets.append({"class": "main", "path": path, "to": "market", "segments": net.last_segments})
		if _main_route.is_empty():
			_main_route = path
	var cpath := net.route(mc, castle_front)
	if cpath.is_empty():
		problems.append("no main street to the castle")
	else:
		net.join_streets = false
		net.paint(cpath, Kind.MAIN, width)
		streets.append({"class": "main", "path": cpath, "to": "castle", "segments": net.last_segments})
	# Gates: each run of wall the streets broke through; gatehouses flank them.
	var walls := SettlementWalls.new(self)
	var main_cell := Vector2i(-1, -1)
	for p in _main_route:
		if kind[idx(p)] == Kind.GATE:
			main_cell = p
			break
	for comp in _components_of(Kind.GATE):
		var sum := Vector2.ZERO
		var is_main := false
		for j in comp:
			sum += Vector2(cell(j))
			if main_cell.x >= 0 and j == idx(main_cell):
				is_main = true
		var owner := int(wall_owner[comp[0]])
		var g := {"cell": Vector2i((sum / comp.size()).round()), "cells": comp.size(), "main": is_main, "members": comp,
			"type": "castle_gate" if owner == SettlementWalls.CASTLE else "gate"}
		if is_main:
			gates.push_front(g)
		else:
			gates.append(g)
		walls.add_gatehouse(comp, owner)
	var town_gates := gates.filter(func(g: Dictionary) -> bool: return g.type == "gate")
	if town_gates.is_empty():
		problems.append("no gates")
	elif not town_gates.any(func(g: Dictionary) -> bool: return g.main):
		town_gates[0]["main"] = true
	# A river passing through the wall does so under water gates.
	for comp in _components_of(Kind.WATER_GATE):
		var sum := Vector2.ZERO
		for j in comp:
			sum += Vector2(cell(j))
		var members: Array[int] = []
		gates.append({"cell": Vector2i((sum / comp.size()).round()), "cells": comp.size(), "main": false, "members": members, "type": "water_gate"})


## 8-connected groups of cells of kind `k`.
func _components_of(k: int) -> Array[Array]:
	var out: Array[Array] = []
	var seen := PackedByteArray()
	seen.resize(kind.size())
	seen.fill(0)
	var w := size.x
	for i in kind.size():
		if kind[i] != k or seen[i] == 1:
			continue
		var comp: Array[int] = []
		var stack: Array[int] = [i]
		seen[i] = 1
		while not stack.is_empty():
			var j: int = stack.pop_back()
			comp.append(j)
			if _on_border(j):
				continue
			for o in [-w - 1, -w, -w + 1, -1, 1, w - 1, w, w + 1]:
				var q: int = j + o
				if kind[q] == k and seen[q] == 0:
					seen[q] = 1
					stack.append(q)
		out.append(comp)
	return out


func _build_waterfront() -> void:
	var wf := SettlementWaterfront.new(self)
	var rng := _rng("waterfront")
	wf.measure_sea_distance(16)
	wf.river_quays()
	wf.side_bridges(rng)
	wf.sea_water_gates(rng)


func _add_squares() -> void:
	var fr := _vr("fountains", [1, 2])
	var rng := _rng("squares")
	var fountains := rng.randi_range(fr.x, fr.y) - 1  # one is in the market
	var sq := _vr("town_square", [10, 8])
	var routes: Array = []
	for s in streets:
		if s.get("to", "") == "market":
			routes.append(s.path)
	var squares := int(tcfg.get("squares", 1))
	var k := -1
	var used: Array[int] = []
	for attempt in squares * routes.size():
		if k + 1 >= squares:
			break
		var ri := attempt % routes.size()
		if ri in used:
			continue
		var path: Array[Vector2i] = routes[ri]
		# Between the gate and the market, about halfway.
		var gate_i := 0
		for j in path.size():
			if kind[idx(path[j])] == Kind.GATE:
				gate_i = j
		var r := Rect2i()
		for frac in [0.5, 0.35, 0.65, 0.2, 0.8]:
			r = _find_square(path[int(lerpf(gate_i, path.size() - 1, frac))], sq if k < 0 else sq - Vector2i(2, 2))
			if r.size.x > 0:
				break
		if r.size.x == 0:
			continue
		used.append(ri)
		k += 1
		_paint_plaza(r, "town_square" if k == 0 else "square")
		var c := _rect_centre(r)
		if k == 0:
			landmarks.append({"type": "gallows", "rect": Rect2i(c - Vector2i(1, 1), Vector2i(2, 2))})
			if fountains > 0 and not curved:
				landmarks.append({"type": "fountain", "rect": Rect2i(r.position + Vector2i(1, 1), Vector2i(2, 2))})
				fountains -= 1
		elif fountains > 0:
			landmarks.append({"type": "fountain", "rect": Rect2i(c - Vector2i(1, 1), Vector2i(2, 2))})
			fountains -= 1
	if not plazas.any(func(p: Dictionary) -> bool: return p.type == "town_square"):
		problems.append("no town square")


func _find_square(p: Vector2i, sq: Vector2i) -> Rect2i:
	var best := Rect2i()
	var best_d := INF
	for dy in range(-14, 15):
		for dx in range(-14, 15):
			var r := Rect2i(p + Vector2i(dx, dy) - sq / 2, sq)
			var d := Vector2(dx, dy).length()
			if d >= best_d or r.position.x < 1 or r.position.y < 1 or r.end.x >= size.x - 1 or r.end.y >= size.y - 1:
				continue
			var lvl := int(height[idx(r.position)])
			var ok := true
			for y in range(r.position.y, r.end.y):
				for x in range(r.position.x, r.end.x):
					var i := y * size.x + x
					if inside[i] == 0 or kind[i] != Kind.GRASS or int(height[i]) != lvl:
						ok = false
						break
				if not ok:
					break
			if not ok:
				continue
			var touches := 0
			var g := r.grow(1)
			for y in range(g.position.y, g.end.y):
				for x in range(g.position.x, g.end.x):
					var i := y * size.x + x
					if kind[i] == Kind.MAIN and int(height[i]) == lvl:
						touches += 1
			if touches >= 3:
				best = r
				best_d = d
	return best


func _measure_wall_distance() -> void:
	var queue: Array[int] = []
	for i in kind.size():
		if wall_owner[i] == SettlementWalls.TOWN:
			dist_wall[i] = 0
			queue.append(i)
	var head := 0
	var w := size.x
	while head < queue.size():
		var i := queue[head]
		head += 1
		if _on_border(i):
			continue
		for qi in [i - 1, i + 1, i - w, i + w]:
			if dist_wall[qi] >= 0 or inside[qi] == 1 or kind[qi] == Kind.WATER or kind[qi] == Kind.ROCK:
				continue
			dist_wall[qi] = dist_wall[i] + 1
			queue.append(qi)
	# A lane round the outside of the wall by the slum gates, so the slums have a street.
	var slum_spread := float(tcfg.get("slum_spread", 24))
	for gc_i in _slum_gate_cells():
		var gc := Vector2(gc_i)
		for i in kind.size():
			if kind[i] == Kind.GRASS and inside[i] == 0 and dist_wall[i] >= 1 and dist_wall[i] <= 2 and Vector2(cell(i)).distance_to(gc) <= slum_spread:
				kind[i] = Kind.SIDE


## The town gates the slums gather outside (the main gate first).
func _slum_gate_cells() -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	for g in gates:
		if g.type == "gate" and out.size() < int(tcfg.get("slum_gates", 1)):
			out.append(g.cell)
	return out


func _on_border(i: int) -> bool:
	var x := i % size.x
	return x == 0 or x == size.x - 1 or i < size.x or i >= kind.size() - size.x


## Wards: Voronoi cells of scattered seeds, inside regions bounded by main streets, squares,
## walls and cliffs (so a ward never spans a main street or a level change). Slum wards lie
## in a band just outside the wall by the main gate (and, for cities, a second gate).
func _build_wards() -> void:
	var rng := _rng("wards")
	var cand := PackedInt32Array()
	var slum_band := int(tcfg.get("slum_band", 10))
	var slum_spread := float(tcfg.get("slum_spread", 24))
	var slum_gates := _slum_gate_cells()
	var harbour_band := int(tcfg.get("harbour_band", 12))
	for i in kind.size():
		if kind[i] != Kind.GRASS:
			continue
		if inside[i] == 1:
			cand.append(i)
		elif dist_wall[i] >= 1 and dist_wall[i] <= harbour_band and sea_dist[i] >= 0 and sea_dist[i] <= 12:
			cand.append(i)  # the harbour strip between the sea wall and the sea
		elif dist_wall[i] >= 2 and dist_wall[i] <= slum_band:
			var c := Vector2(cell(i))
			for g in slum_gates:
				if c.distance_to(Vector2(g)) <= slum_spread:
					cand.append(i)
					break
	if open_city and BuildingShape.layout_version >= NEW_LOTS:
		_draw_lines()
	# Seeds, spread out.
	var seeds: Array[Vector2i] = []
	var spacing := float(tcfg.get("ward_spacing", 16))
	var target := int(tcfg.get("wards", 8))
	var inside_cells: Array[int] = []
	var outside_cells: Array[int] = []
	for i in cand:
		if inside[i] == 1:
			inside_cells.append(i)
		else:
			outside_cells.append(i)
	for attempt in target * 40:
		if seeds.size() >= target or inside_cells.is_empty():
			break
		var c := cell(inside_cells[rng.randi() % inside_cells.size()])
		if seeds.all(func(s: Vector2i) -> bool: return Vector2(s).distance_to(Vector2(c)) >= spacing):
			seeds.append(c)
	var slum_seeds := 0
	for attempt in 200:
		if slum_seeds >= slum_gates.size() * int(tcfg.get("slum_wards_per_gate", 2)) or outside_cells.is_empty():
			break
		var c := cell(outside_cells[rng.randi() % outside_cells.size()])
		if seeds.all(func(s: Vector2i) -> bool: return Vector2(s).distance_to(Vector2(c)) >= spacing * 0.6):
			seeds.append(c)
			slum_seeds += 1
	# Regions, then the nearest seed within each region.
	var min_cells := int(cfg.get("min_ward_cells", 40))
	var grid := maxi(1, int(tcfg.get("ward_grid", 1)))
	var grid_off := Vector2i(roundi(centre.x), roundi(centre.y))
	var ward_cells: Array[PackedInt32Array] = []
	for region in _splitter.components(cand):
		var mine: Array[Vector2i] = []
		var lookup := {}
		for i in region:
			lookup[i] = true
		for s in seeds:
			if lookup.has(idx(s)):
				mine.append(s)
		if mine.is_empty():
			if region.size() >= min_cells:
				ward_cells.append(region)
			continue
		var first := ward_cells.size()
		for s in mine:
			ward_cells.append(PackedInt32Array())
		# Each cell goes with the seed nearest the centre of its ward_grid square, so ward
		# borders (the side streets) run along grid lines: axis runs, never diagonals.
		var near_of := {}
		for i in region:
			var c := cell(i)
			var sq := Vector2i(floori(float(c.x - grid_off.x) / grid), floori(float(c.y - grid_off.y) / grid)) if _lines.is_empty() else _square_of(c)
			var best: int = near_of.get(sq, -1)
			if best < 0:
				var ctr := Vector2(grid_off + sq * grid) + Vector2.ONE * (grid - 1) * 0.5
				if not _lines.is_empty():
					ctr = _middle_of(sq)
				if grid <= 1:
					ctr = Vector2(c)
				var best_d := INF
				for k in mine.size():
					var d := ctr.distance_squared_to(Vector2(mine[k]))
					if d < best_d:
						best_d = d
						best = k
				if grid > 1:
					near_of[sq] = best
			ward_cells[first + best].append(i)
	var kept: Array[PackedInt32Array] = []
	for wc in ward_cells:
		if not wc.is_empty():
			kept.append(wc)
	ward_cells = kept
	for w in ward_cells.size():
		var sum := Vector2.ZERO
		for i in ward_cells[w]:
			ward_of[i] = w
			district[i] = w + 1
			sum += Vector2(cell(i))
		var first_i := ward_cells[w][0] if ward_cells[w].size() > 0 else 0
		districts.append({"id": w + 1, "type": "residential", "smelly": false, "inside": inside[first_i] == 1,
			"cells": ward_cells[w].size(), "centroid": sum / maxi(1, ward_cells[w].size()), "_cells": ward_cells[w]})


func _type_districts() -> void:
	var counts: Dictionary = tcfg.get("districts", {})
	var mc := Vector2(_rect_centre(market_rect))
	var cc := Vector2(_rect_centre(castle_rect))
	var castle_level := int(height[idx(_rect_centre(castle_rect))])
	var main_gate := Vector2(gates[0].cell) if not gates.is_empty() else centre
	# Features.
	var wdist := SettlementWaterfront.new(self).water_distance(3)
	for d in districts:
		var water := 0
		var rock := 0
		var wall := 0
		var plaza := 0
		var hsum := 0
		var cells: PackedInt32Array = d._cells
		var w := size.x
		var near_market := market_rect.grow(6)
		var near_castle := castle_rect.grow(8)
		var castle_touch := 0
		for i in cells:
			hsum += height[i]
			if wdist[i] >= 0:
				water += 1
			if _on_border(i):
				continue
			for qi in [i - 1, i + 1, i - w, i + w]:
				var k := kind[qi]
				if k == Kind.ROCK:
					rock += 1
				elif k == Kind.WALL and wall_owner[qi] == SettlementWalls.TOWN:
					wall += 1
			var ci := Vector2i(i % w, int(i / w))
			if near_market.has_point(ci):
				plaza += 1
			if near_castle.has_point(ci):
				castle_touch += 1
		d["_water"] = water
		d["_rock"] = rock
		d["_wall"] = wall
		d["_plaza"] = plaza
		d["_castle"] = castle_touch
		d["_height"] = float(hsum) / maxi(1, cells.size())
		d["_down"] = (Vector2(d.centroid) - centre).dot(site.flow) / radius
	var free: Array[Dictionary] = []
	for d in districts:
		if not d.inside:
			d.type = "docks" if int(d._water) >= 8 else "slums"
		elif int(d.cells) >= 20:
			free.append(d)
	var typed_min := int(cfg.get("min_typed_ward_cells", 150))
	var take := func(type: String, n: int, score: Callable) -> void:
		var pool := free.duplicate()
		pool.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return score.call(a) > score.call(b))
		var got := 0
		for d in pool:
			if got >= n:
				break
			if float(score.call(d)) <= -1e8 or (int(d.cells) < typed_min and type != "slums"):
				continue
			d.type = type
			free.erase(d)
			got += 1
	take.call("castle", int(counts.get("castle", 1)), func(d: Dictionary) -> float:
		return float(d._castle) * 0.5 + minf(float(d.cells), 600.0) * 0.05 - Vector2(d.centroid).distance_to(cc) - (0.0 if roundi(float(d._height)) == castle_level else radius))
	take.call("market", int(counts.get("market", 1)), func(d: Dictionary) -> float:
		return float(d._plaza) * 4.0 - Vector2(d.centroid).distance_to(mc))
	take.call("docks", int(counts.get("docks", 1)), func(d: Dictionary) -> float:
		return float(d._water) if int(d._water) >= 8 else -1e9)
	take.call("mine", int(counts.get("mine", 1)), func(d: Dictionary) -> float:
		return float(d._rock) if int(d._rock) >= 4 else -1e9)
	take.call("slums", int(counts.get("slums_inside", 0)), func(d: Dictionary) -> float:
		return -Vector2(d.centroid).distance_to(main_gate) if int(d._wall) > 0 else -1e9)
	take.call("garden", int(counts.get("garden", 1)), func(d: Dictionary) -> float:
		return float(d._height) * 20.0 - Vector2(d.centroid).distance_to(cc) - float(d._down) * 40.0 - float(d._wall) * 0.5)
	take.call("guilds", int(counts.get("guilds", 1)), func(d: Dictionary) -> float:
		return -Vector2(d.centroid).distance_to(mc))
	var prof := int(counts.get("professions", 2))
	var prof_score := func(d: Dictionary) -> float:
		return Vector2(d.centroid).distance_to(centre) / radius + minf(1.0, float(d._wall) / 10.0) + float(d._down) * 1.5
	take.call("professions", prof, prof_score)
	var profs: Array[Dictionary] = []
	for d in districts:
		if d.type == "professions":
			profs.append(d)
	profs.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return prof_score.call(a) > prof_score.call(b))
	for k in mini(int(counts.get("smelly", 1)), profs.size()):
		profs[k].smelly = true
	# The castle stands in the castle district.
	var castle_d := 0
	for d in districts:
		if d.type == "castle":
			castle_d = int(d.id)
			break
	if not buildings.is_empty():
		buildings[0].district = castle_d
		_set_rect_district(compound_rect, castle_d)


func _set_rect_district(r: Rect2i, id: int) -> void:
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			district[idx(Vector2i(x, y))] = id


## Layout version 9: the lines that side streets run along, [those across x, those across y]: uneven squares, each as wide as two rows of lots
## with their yards back to back.
var _lines: Array[PackedInt32Array] = []


func _draw_lines() -> void:
	var rng := _rng("lines")
	var step := _vr("square", [29, 34], cfg.get("city_v9", {}))
	for a in 2:
		var line := PackedInt32Array()
		var at := -rng.randi_range(0, step.x)
		while at < size[a]:
			line.append(at)
			at += rng.randi_range(step.x, step.y)
		line.append(at)
		_lines.append(line)


func _square_of(c: Vector2i) -> Vector2i:
	return Vector2i(_lines[0].bsearch(c.x, false) - 1, _lines[1].bsearch(c.y, false) - 1)


func _middle_of(sq: Vector2i) -> Vector2:
	return Vector2(_lines[0][sq.x] + _lines[0][mini(sq.x + 1, _lines[0].size() - 1)], _lines[1][sq.y] + _lines[1][mini(sq.y + 1, _lines[1].size() - 1)]) * 0.5


## The side streets of version 9 run along the lines, but not all of them: two squares of one ward may be one long block, and no street runs close
## beside a main street or the wall.
func _cut_new_streets(rng: RandomNumberGenerator) -> void:
	var c9: Dictionary = cfg.get("city_v9", {})
	var wide := int(c9.get("side_width", 3))
	var near := int(c9.get("street_apart", 10))
	var bands := {}  # [axis, line, square along it] -> the cells of that piece of street
	for i in kind.size():
		if ward_of[i] < 0 or kind[i] != Kind.GRASS or _on_border(i):
			continue
		var c := cell(i)
		var sq := _square_of(c)
		for a in 2:
			if c[a] - _lines[a][sq[a]] < wide:
				var key := Vector3i(a, sq[a], sq[1 - a])
				if not bands.has(key):
					bands[key] = [] as Array[int]
				(bands[key] as Array[int]).append(i)
	var joined := {}  # square -> true: it is one block with a neighbour
	var keys := bands.keys()
	keys.sort()
	for key: Vector3i in keys:
		var cells: Array[int] = bands[key]
		var across := Vector2i(1, 0) if key.x == 0 else Vector2i(0, 1)
		var beside := 0
		for i in cells:
			for d: int in range(-near, near + 1):
				var q := cell(i) + across * d
				if has(q) and (is_main_kind(kind[idx(q)]) or kind[idx(q)] == Kind.WALL):
					beside += 1
					break
		var here := Vector2i(key.y, key.z) if key.x == 0 else Vector2i(key.z, key.y)
		var there := here - across
		var one_ward := ward_of[cells[0]] == ward_of[maxi(0, cells[0] - (wide + 1) * (1 if key.x == 0 else size.x))]
		if beside > cells.size() * 0.6:
			continue
		if one_ward and not joined.has(here) and not joined.has(there) and rng.randf() < float(c9.get("long_blocks", 0.5)):
			joined[here] = true
			joined[there] = true
			continue
		for i in cells:
			kind[i] = Kind.SIDE


func _cut_streets() -> void:
	if not _lines.is_empty():
		var rng9 := _rng("side_streets")
		_cut_new_streets(rng9)
		_add_access_lanes()
		SettlementWaterfront.new(self).build_docks(rng9)
		_build_mine_lane()
		for d in districts:
			for comp in _splitter.components(d._cells):
				_splitter.blocks.append(comp)
		for pass_i in 3:
			if not _connect_stray_streets():
				break
		_splitter.open_blocks()
		return
	var rng := _rng("side_streets")
	var n := kind.size()
	# Side streets along ward borders (both sides of the border: 2 wide).
	var mark := PackedInt32Array()
	var sx := size.x
	for i in n:
		var w := ward_of[i]
		if w < 0 or kind[i] != Kind.GRASS or _on_border(i):
			continue
		for qi in [i - 1, i + 1, i - sx, i + sx]:
			if ward_of[qi] >= 0 and ward_of[qi] != w and height[qi] == height[i]:
				mark.append(i)
				break
	if open_city:
		# 3 wide: one more cell on the side of the lower-numbered ward (cells of the same ward next to a marked one).
		var extra := PackedInt32Array()
		var marked := {}
		for i in mark:
			marked[i] = true
		for i in mark:
			var w := ward_of[i]
			var hi := false
			for qi in [i - 1, i + 1, i - sx, i + sx]:
				if ward_of[qi] > w and height[qi] == height[i]:
					hi = true
			if not hi:
				continue
			for qi in [i - 1, i + 1, i - sx, i + sx]:
				if ward_of[qi] == w and kind[qi] == Kind.GRASS and height[qi] == height[i] and not marked.has(qi) and not _on_border(qi):
					marked[qi] = true
					extra.append(qi)
		mark.append_array(extra)
	for i in mark:
		kind[i] = Kind.SIDE
	_add_access_lanes()
	SettlementWaterfront.new(self).build_docks(rng)
	_build_mine_lane()
	# Big wards are cut into blocks; thick blocks get an alley.
	for d in districts:
		_splitter.split_ward(d._cells, district_cfg(d.type), rng)
	for c in _splitter.cuts:
		streets.append(c)
	for pass_i in 3:
		if not _connect_stray_streets():
			break
	_splitter.open_blocks()


## Side streets and alleys that no gate reaches (on a terrace, behind a ward border) get a
## lane across open ground to the nearest reached street. Returns true if it painted any.
func _connect_stray_streets() -> bool:
	var reach := flood(gate_cells(), false)
	var lut := _kind_lut(false)
	var w := size.x
	var n := kind.size()
	# Label the stray networks.
	var label := PackedInt32Array()
	label.resize(n)
	label.fill(-1)
	var comps: Array[Array] = []
	for s in n:
		if lut[kind[s]] == 0 or reach[s] == 1 or label[s] >= 0 or _on_border(s):
			continue
		var c := comps.size()
		var cells: Array[int] = [s]
		label[s] = c
		var h := 0
		while h < cells.size():
			var i := cells[h]
			h += 1
			if _on_border(i):
				continue
			for qi in [i - 1, i + 1, i - w, i + w]:
				if label[qi] < 0 and lut[kind[qi]] == 1 and absi(int(height[qi]) - int(height[i])) <= 1:
					label[qi] = c
					cells.append(qi)
		comps.append(cells)
	# Each walks over open ground until it meets a reached street (one level up/down at most).
	var vis := PackedInt32Array()
	vis.resize(n)
	vis.fill(-1)
	var parent := PackedInt32Array()
	parent.resize(n)
	var painted := false
	for c in comps.size():
		var queue: Array[int] = []
		for i in comps[c]:
			vis[i] = c
			parent[i] = -1
			queue.append(i)
		var head := 0
		var goal := -1
		while head < queue.size() and goal < 0 and head < 6000:
			var i := queue[head]
			head += 1
			if _on_border(i):
				continue
			for qi in [i - 1, i + 1, i - w, i + w]:
				if vis[qi] == c:
					continue
				var dh := absi(int(height[qi]) - int(height[i]))
				if reach[qi] == 1 and dh <= 1:
					goal = i
					break
				if kind[qi] == Kind.GRASS and ward_of[qi] >= 0 and dh == 0:
					vis[qi] = c
					parent[qi] = i
					queue.append(qi)
		if goal < 0:
			continue
		var j := goal
		while j >= 0 and label[j] != c:
			kind[j] = Kind.SIDE
			painted = true
			j = parent[j]
	return painted


## A ward on a terrace that no street on its own level reaches (say a mound beside the main
## street) gets a lane ramping up into it from the nearest reachable street.
func _add_access_lanes() -> void:
	var reach := flood(gate_cells(), false)
	var w := size.x
	var lane_len := int(cfg.get("access_lane_length", 14))
	for d in districts:
		var cells: PackedInt32Array = d._cells
		var best := -1
		var best_dir := 0
		var best_score := INF
		var reached := false
		var cen: Vector2 = d.centroid
		for i in cells:
			if _on_border(i) or kind[i] != Kind.GRASS:
				continue
			for f in 4:
				var qi: int = i + ([-w, 1, w, -1][f] as int)
				if reach[qi] == 0:
					continue
				var dh := absi(int(height[qi]) - int(height[i]))
				if dh == 0:
					reached = true
				elif dh == 1:
					var sc := Vector2(cell(i)).distance_to(cen)
					if sc < best_score:
						best_score = sc
						best = i
						best_dir = f
			if reached:
				break
		if reached or best < 0:
			continue
		var into := -DIRS[best_dir]
		var lat := Vector2i(-into.y, into.x)
		var c := cell(best)
		var lvl := height[best]
		for t in lane_len:
			var p := c + into * t
			var painted := false
			for q in [p, p + lat]:
				if has(q) and ward_of[idx(q)] == ward_of[best] and kind[idx(q)] == Kind.GRASS and height[idx(q)] == lvl:
					kind[idx(q)] = Kind.SIDE
					painted = true
			if not painted:
				break
		streets.append({"class": "side", "a": c, "b": c + into * (lane_len - 1)})


## A lane from the nearest street to a face of the rock, and the mine entrance in it.
func _build_mine_lane() -> void:
	for d in districts:
		if d.type != "mine":
			continue
		var cells: PackedInt32Array = d._cells
		var member := {}
		for i in cells:
			member[i] = true
		var parent := {}
		var queue: Array[int] = []
		for i in cells:
			if kind[i] != Kind.GRASS:
				continue
			var c := cell(i)
			for dir in DIRS:
				var q := c + dir
				if has(q) and is_street_kind(kind[idx(q)]) and absi(int(height[idx(q)]) - int(height[i])) <= 1:
					parent[i] = -1
					queue.append(i)
					break
		var head := 0
		var goal := -1
		var goal_rock := Vector2i(-1, -1)
		while head < queue.size() and goal < 0:
			var i := queue[head]
			head += 1
			var c := cell(i)
			for dir in DIRS:
				var q := c + dir
				if not has(q):
					continue
				var qi := idx(q)
				if kind[qi] == Kind.ROCK and parent.has(i):
					goal = i
					goal_rock = q
					break
				if member.has(qi) and not parent.has(qi) and kind[qi] == Kind.GRASS and height[qi] == height[i]:
					parent[qi] = i
					queue.append(qi)
		if goal < 0:
			d.type = "professions"  # no reachable rock face after all: an ordinary trades ward
			continue
		var j := goal
		var path: Array[int] = []
		while j >= 0:
			path.append(j)
			j = parent[j]
		for i in path:
			kind[i] = Kind.SIDE
			for side in [Vector2i(1, 0), Vector2i(0, 1)]:
				var q: Vector2i = cell(i) + side
				if has(q) and member.has(idx(q)) and kind[idx(q)] == Kind.GRASS and height[idx(q)] == height[i]:
					kind[idx(q)] = Kind.SIDE
					break
		var dir := goal_rock - cell(goal)
		kind[idx(goal_rock)] = Kind.MINE
		var lat := goal_rock + Vector2i(-dir.y, dir.x)
		if has(lat) and kind[idx(lat)] == Kind.ROCK:
			kind[idx(lat)] = Kind.MINE
		mine_entrance = {"cell": goal_rock, "facing": DIR_NAMES[DIRS.find(-dir)]}
		return


func _compute_ramps() -> void:
	var lut := _kind_lut(false)
	var w := size.x
	for i in kind.size() - w:
		if lut[kind[i]] == 0:
			continue
		var right := i + 1 if i % w < w - 1 else -1
		for qi in [right, i + w]:
			if qi >= 0 and lut[kind[qi]] == 1 and absi(int(height[qi]) - int(height[i])) == 1:
				ramp[i] = 1
				ramp[qi] = 1


func _add_building(placed: Dictionary, ward: int, type: String, stories: int, landmark: bool) -> Dictionary:
	var r: Rect2i = placed.rect
	var b := {"id": buildings.size(), "type": type, "district": ward + 1, "rect": r, "door": placed.door,
		"facing": DIR_NAMES[int(placed.facing)], "stories": stories, "landmark": landmark,
		"open_at_night": bool(_types.get(type, {}).get("open_at_night", false))}
	if placed.has("lot"):
		b["lot"] = placed.lot
	if BuildingShape.layout_version >= NEW_LOTS:
		_dress(b, placed)
	buildings.append(b)
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			var i := idx(Vector2i(x, y))
			kind[i] = Kind.BUILDING
			occupant[i] = buildings.size()
			if ward >= 0:
				district[i] = ward + 1
	if placed.has("porch"):
		var porch: Array[Vector2i] = []
		porch.assign(placed.porch)
		b["porch"] = porch
		for c in porch:
			kind[idx(c)] = Kind.PORCH
			if ward >= 0:
				district[idx(c)] = ward + 1
	return b


static func _pick_weighted(weights: Dictionary, rng: RandomNumberGenerator) -> String:
	var total := 0.0
	for k in weights:
		total += float(weights[k])
	var roll := rng.randf() * total
	for k in weights:
		roll -= float(weights[k])
		if roll <= 0.0:
			return String(k)
	return String(weights.keys()[0]) if not weights.is_empty() else "house"


static func _pick_stories(weights: Array, rng: RandomNumberGenerator) -> int:
	var total := 0.0
	for x in weights:
		total += float(x)
	var roll := rng.randf() * total
	for k in weights.size():
		roll -= float(weights[k])
		if roll <= 0.0:
			return k + 1
	return 1


## Fills the blocks with street-front buildings. The type is picked first, so a type with a
## min_footprint (data/settlements.json, big enough for its rooms) claims a lot that size; when
## it does not fit, a small type from the district takes the lot instead. Required trades and
## landmarks (_pending_required) are placed first, on the first lots that can hold them.
## Frontage is taken in land-value order (plan settlement_8dir.md §3; _measure_land_value): the
## best lots first, with no gaps where the value is high, gaps more likely where it is low.
## Along stepped (diagonal) street edges lots claim the wedge in front as a porch; a frontage
## cell where no lot starts there tries a lot stepped back behind a porch (try_place_porch).
func _place_lots() -> void:
	var rng := _rng("lots")
	var pending := _pending_required()
	var lv := land_value_cfg()
	_splitter.porch_back = int(cfg.get("porch", {}).get("max_back", 3))
	_measure_land_value()
	var all_keys := PackedInt64Array()
	for bi in _splitter.blocks.size():
		var block := _splitter.blocks[bi]
		if block.is_empty() or ward_of[block[0]] < 0:
			continue
		for key in _splitter.frontage(block):
			var c: Vector2i = LotSplitter.key_cell(key)[0]
			var vb := 15 - clampi(int(land_value[idx(c)] * 16.0), 0, 15)
			all_keys.append((vb << 44) | (bi << 27) | key)
	all_keys.sort()
	var stepped: Array[int] = []  # keys whose lot did not fit, on a stepped street edge
	var per_ward := {}  # ward -> [district, dcfg, types, stories, wr, dr, gr, large]
	# With a building gap the required trades and landmarks pick their (large) lots first: lots packed
	# with gaps leave fewer long free runs, and a tavern or a fighting pit must not lose its district.
	for pass_i in (2 if building_gap > 0 else 1):
		var wants_only := building_gap > 0 and pass_i == 0
		for ak in all_keys:
			var key := ak & ((1 << 27) - 1)
			var bi := (ak >> 27) & ((1 << 17) - 1)
			var w := ward_of[_splitter.blocks[bi][0]]
			if not per_ward.has(w):
				var dd := districts[w]
				var dc := district_cfg(dd.type)
				per_ward[w] = [dd, dc, dc.get("smelly_types", {}) if bool(dd.smelly) else dc.get("types", {"house": 1}),
					dc.get("stories", [1]), _vr("w", [4, 6], dc), _vr("d", [4, 7], dc), _vr("gap", [0, 1], dc), dc.get("large", {})]
			var pw: Array = per_ward[w]
			var d: Dictionary = pw[0]
			var types: Dictionary = pw[2]
			var stories: Array = pw[3]
			var wants: Array = pending.get(d.type, [])
			if wants_only and wants.is_empty():
				continue
			var wr: Vector2i = pw[4]
			var dr: Vector2i = pw[5]
			var gr: Vector2i = pw[6]
			var large: Dictionary = pw[7]
			var kc := LotSplitter.key_cell(key)
			var c: Vector2i = kc[0]
			var f: int = kc[1]
			_splitter._level = int(height[idx(c)])
			if not _splitter._free(c, _splitter.block_of[idx(c)]):
				continue
			var w_r := wr
			var d_r := dr
			if not large.is_empty() and rng.randf() < float(large.get("chance", 0.0)):
				w_r = _vr("w", [8, 10], large)
				d_r = _vr("d", [7, 9], large)
			var gap := rng.randi_range(gr.x, gr.y)
			var value := land_value[idx(c)]
			if d.type != "garden":
				if value >= float(lv.high):
					gap = 0
				elif rng.randf() < by_value(lv.gap_by_value, value):
					gap = maxi(gap, 1)
			var placed := {}
			var type := ""
			for want: String in wants:
				placed = _place_sized(c, f, want, wr, dr, w_r, d_r, gap, rng)
				if not placed.is_empty():
					type = want
					wants.erase(want)
					break
			if placed.is_empty() and wants_only:
				continue
			if placed.is_empty():
				type = _pick_weighted(types, rng)
				placed = _place_sized(c, f, type, wr, dr, w_r, d_r, gap, rng)
				if placed.is_empty() and min_footprint(type) != Vector2i.ZERO:
					type = _small_type(types)
					placed = _place_sized(c, f, type, wr, dr, w_r, d_r, gap, rng)
			if not placed.is_empty():
				_add_building(placed, w, type, _pick_stories(stories, rng), false)
			elif _splitter.porch_back > 0 and _splitter.stepped_edge(c, f):
				stepped.append(ak)
	# Stepped street edges: lots set back behind a porch, the camera-facing fronts (E, S) first.
	var order := PackedInt64Array()
	for ak in stepped:
		var f := (ak >> 22) & 3
		order.append(((0 if f == 1 or f == 2 else 1) << 62) | ak)
	order.sort()
	for ok in order:
		var ak := ok & ~(1 << 62)
		var bi := (ak >> 27) & ((1 << 17) - 1)
		var block := _splitter.blocks[bi]
		var w := ward_of[block[0]]
		var d := districts[w]
		var dcfg := district_cfg(d.type)
		var types: Dictionary = dcfg.get("smelly_types", {}) if bool(d.smelly) else dcfg.get("types", {"house": 1})
		var kc := LotSplitter.key_cell(ak & ((1 << 27) - 1))
		var wr := _vr("w", [4, 6], dcfg)
		var dr := _vr("d", [4, 7], dcfg)
		var placed := _splitter.try_place_porch(kc[0], kc[1], Vector2i(mini(wr.x, 3), wr.y), Vector2i(mini(dr.x, 3), dr.y),
			rng.randi_range(wr.x, wr.y), rng.randi_range(dr.x, dr.y), 0, _splitter.porch_back)
		if not placed.is_empty():
			_add_building(placed, w, _small_type(types), _pick_stories(dcfg.get("stories", [1]), rng), false)


## Land value per cell (plan settlement_8dir.md §3): lot cells by main streets, squares and
## gates are worth most, falling off with the walk through the blocks and the side streets and
## alleys between them (exp(-d / lambda)),
## blended (market_weight) with closeness to the market. 0 off the blocks.
var land_value := PackedFloat32Array()
## Walking distance (through lot ground, side streets and alleys) from the nearest main-street
## frontage (-1: none).
var main_dist := PackedInt32Array()
const LAND_VALUE_DEFAULTS := {"lambda": 8.0, "market_weight": 0.25, "high": 0.6,
	"gap_by_value": [[0.6, 0.0], [0.3, 0.25], [0.0, 0.5]],
	"depth_by_value": [[0.6, 20], [0.3, 12], [0.0, 8]],
	"infill_skip_by_value": [[0.6, 0.0], [0.3, 0.3], [0.0, 0.6]]}


func land_value_cfg() -> Dictionary:
	var lv := LAND_VALUE_DEFAULTS.duplicate()
	lv.merge(cfg.get("land_value", {}), true)
	return lv


## A table [[min value, x], ...] (highest first) read at `value`: the x of the first row whose
## min value it reaches.
static func by_value(table: Array, value: float) -> float:
	for row: Array in table:
		if value >= float(row[0]):
			return float(row[1])
	return float(table[-1][1]) if not table.is_empty() else 0.0


func _measure_land_value() -> void:
	var lv := land_value_cfg()
	var n := kind.size()
	var w := size.x
	land_value.resize(n)
	land_value.fill(0.0)
	main_dist.resize(n)
	main_dist.fill(-1)
	var queue: Array[int] = []
	var blk := _splitter.block_of
	for i in n:
		if blk[i] < 0 or kind[i] != Kind.YARD or _on_border(i):
			continue
		for qi in [i - 1, i + 1, i - w, i + w]:
			if is_main_kind(kind[qi]) and height[qi] == height[i]:
				main_dist[i] = 0
				queue.append(i)
				break
	var head := 0
	while head < queue.size():
		var i := queue[head]
		head += 1
		if _on_border(i):
			continue
		for qi in [i - 1, i + 1, i - w, i + w]:
			var kq := kind[qi]
			if main_dist[qi] < 0 and ((blk[qi] >= 0 and kq == Kind.YARD) or kq == Kind.SIDE or kq == Kind.ALLEY or kq == Kind.DOCK):
				main_dist[qi] = main_dist[i] + 1
				queue.append(qi)
	var lam := maxf(0.1, float(lv.lambda))
	var mw := clampf(float(lv.market_weight), 0.0, 1.0)
	var mc := Vector2(_rect_centre(market_rect))
	var far := maxf(1.0, radius)
	for i in n:
		if blk[i] < 0:
			continue
		var street := exp(-float(main_dist[i]) / lam) if main_dist[i] >= 0 else 0.0
		@warning_ignore("integer_division")
		var market := clampf(1.0 - Vector2(i % w, i / w).distance_to(mc) / far, 0.0, 1.0)
		land_value[i] = (1.0 - mw) * street + mw * market


# --- lots of layout version 9 (world rebuild, S3-01) --------------------------------------------

const NEW_LOTS := 9  # from this layout version on a building gets the size its set or data/settlements.json sizes_v9 asks for, and a yard (yards_v9)


## Works on a copy of the data. The room between neighbours is a matter of the yard now, one clear cell always stays.
func _apply_new_lots() -> void:
	cfg = cfg.duplicate(true)
	tcfg = cfg.get("tiers", {}).get(tier, {})
	open_cfg = cfg.get("open_city", {})
	_types = cfg.get("building_types", {})
	building_gap = 1
	_leave_out(cfg.get("not_placed_v9", []))
	if tier == "city":
		tcfg.merge((cfg.get("city_v9", {}) as Dictionary).get("tier", {}), true)
		(open_cfg.get("homes", {}) as Dictionary).merge((cfg.get("city_v9", {}) as Dictionary).get("homes", {}), true)
	else:
		var more: Dictionary = cfg.get(tier + "_v9", {})
		tcfg.merge(more, true)
	if tcfg.has("castle"):
		var most := Vector2i(_size_of("castle")[0].x, _size_of("castle")[1].x)
		for id in SetCatalogue.choices("castle", "S", Vector2i.ZERO, [], 0.0):  # (the ground holds any of its shapes)
			most = most.max(SetCatalogue.rect_for(id, "S"))
		tcfg["castle"] = [most.x, most.y]
		tcfg["castle_margin"] = maxi(int(tcfg.get("castle_margin", 5)), _vr("front", [4, 4], cfg["yards_v9"]["castle"]).x + 1)


## Types that are no longer built (the owner, 2026-12-23; SETS.md 3) go from every list. What a place needs of them another does: every smithy has
## its smelter, miners live in houses, and the tavern has the beds of the inn (the owner, 2026-12-29).
func _leave_out(gone: Array) -> void:
	const INSTEAD := {"smelter": "blacksmith", "miners_hut": "house", "inn": "tavern"}
	var in_list := func(list: Array) -> Array:
		var out: Array = []
		for e: Variant in list:
			var type := String(e[0] if e is Array else e)
			if gone.has(type):
				type = String(INSTEAD.get(type, ""))
				if type == "" or (type in ["blacksmith", "tavern"] and list.any(func(o: Variant) -> bool: return String(o[0] if o is Array else o) == type)):
					continue
				if type in ["blacksmith", "tavern"] and out.any(func(o: Variant) -> bool: return String(o[0] if o is Array else o) == type):
					continue
				e = [type, e[1]] if e is Array else type
			out.append(e)
		return out
	var in_shares := func(shares: Dictionary) -> Dictionary:
		var out := {}
		for type: String in shares:
			var to := String(INSTEAD.get(type, "")) if gone.has(type) else type
			if to != "":
				out[to] = float(out.get(to, 0.0)) + float(shares[type])
		return out
	for d: String in cfg.get("districts", {}):
		var dc: Dictionary = cfg["districts"][d]
		for k: String in ["types", "smelly_types"]:
			if dc.has(k):
				dc[k] = in_shares.call(dc[k])
	for d: String in cfg.get("required", {}):
		cfg["required"][d] = in_list.call(cfg["required"][d])
	for k: String in ["core", "extra", "home_types"]:
		if tcfg.has(k):
			tcfg[k] = in_list.call(tcfg[k])
	if tcfg.has("optional"):
		tcfg["optional"] = in_shares.call(tcfg["optional"])
	for k: String in open_cfg.get("plaza_ring", {}):
		open_cfg["plaza_ring"][k] = in_list.call(open_cfg["plaza_ring"][k])


## The sizes a building of this type may have, without its yard: [frontage from-to, depth from-to]. ZERO twice: the table does not know it.
func _size_of(type: String) -> Array[Vector2i]:
	var of_set := SetCatalogue.min_footprint(type)
	if of_set != Vector2i.ZERO:
		return [Vector2i(of_set.x, of_set.x), Vector2i(of_set.y, of_set.y)]
	var table: Dictionary = cfg.get("sizes_v9", {})
	var row: Dictionary = table.get(String((table.get("_as", {}) as Dictionary).get(type, type)), {})
	return [_vr("w", [0, 0], row), _vr("d", [0, 0], row)]


## The free ground of a building's lot: {front, between, behind} (SETS.md 4).
func _yard_of(type: String) -> Dictionary:
	var all: Dictionary = cfg.get("yards_v9", {})
	if tier == "city":
		for k: String in all:
			if (all[k].get("types", []) as Array).has(type):
				return all[k]
		return all.get("trade", {})
	return all.get(tier, {})


## Tries to put a building of this type with its yard on frontage cell c, facing f; first at a size the dice choose, then at its smallest. An
## answer like LotSplitter.try_place: `rect` is the building alone, `lot` all of its ground, `porch` the way from the street to its door too.
func _place_new_lot(c: Vector2i, f: int, type: String, rng: RandomNumberGenerator) -> Dictionary:
	var sizes := _size_of(type)
	var yard := _yard_of(type)
	var fr := _vr("front", [0, 0], yard)
	var front := rng.randi_range(fr.x, fr.y)
	var bt := _vr("between", [1, 1], yard)
	var gap := rng.randi_range(bt.x, bt.y)
	var behind := int(yard.get("behind", 0))
	var tries: Array = []  # [size, set]
	for id in SetCatalogue.choices(type, DIR_NAMES[f], c, _sets_used, rng.randf(), "desert" if site.desert else ""):
		tries.append([SetCatalogue.rect_for(id, "S"), id])
	var dice := Vector2i(rng.randi_range(sizes[0].x, sizes[0].y), rng.randi_range(sizes[1].x, sizes[1].y))
	if tries.is_empty():
		tries = [[dice, ""]]
		if dice != Vector2i(sizes[0].x, sizes[1].x):
			tries.append([Vector2i(sizes[0].x, sizes[1].x), ""])
	var out := DIRS[f]
	for t: Array in tries:
		var s: Vector2i = t[0]
		var deep := front + s.y + behind
		var before := _splitter.reserved.duplicate() if t[1] != "" else PackedByteArray()
		var placed := _splitter.try_place(c, f, Vector2i(s.x, s.x), Vector2i(deep, deep), s.x, deep, gap)
		if placed.is_empty():
			continue
		var lot: Rect2i = placed.rect
		var to_south := out.x + out.y > 0
		var rect := Rect2i(lot.position + out.abs() * (behind if to_south else front), lot.size - out.abs() * (front + behind))
		var door := (placed.door as Vector2i) - out * front
		if t[1] != "":
			door = SetCatalogue.door_at(t[1], DIR_NAMES[f], rect)
		var way := _way_to_street(door, out)
		if way.is_empty() and not (has(door + out) and is_street_kind(kind[idx(door + out)])):
			if not before.is_empty():
				_splitter.reserved = before  # (the set's own door does not come out on a street here)
			continue
		var porch: Array[Vector2i] = []
		porch.assign(placed.get("porch", []))
		for q in way:
			if not porch.has(q):
				porch.append(q)
			_splitter.reserved[idx(q)] = 1
		placed.merge({"lot": lot, "rect": rect, "door": door}, true)
		if not porch.is_empty():
			placed["porch"] = porch
		if t[1] != "":
			placed["set"] = t[1]
		return placed
	return {}


## The free ground between a door and the street before it, at most a front yard and a step in a slanting street's edge; empty: it opens onto the
## street itself, or there is no way.
func _way_to_street(door: Vector2i, out: Vector2i) -> Array[Vector2i]:
	var way: Array[Vector2i] = []
	var c := door + out
	while way.size() < 7 and has(c) and kind[idx(c)] == Kind.YARD and occupant[idx(c)] == 0:
		way.append(c)
		c += out
	if not has(c) or not is_street_kind(kind[idx(c)]) or height[idx(c)] != height[idx(door)]:
		way.clear()
	return way


var _sets_used: Array = []  # [set, centre] of every finished building that stands


## Layout version 9: what a new building wears where it stands, and what the free ground of its lot is for (data/world3d/placement.json).
func _dress(b: Dictionary, placed: Dictionary) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([seed_value, "dress", b.rect])
	var places: Array = ["desert"] if site.desert else []
	if tier == "city":
		places.append(district_type(int(b.district)))
	else:
		places.append_array([town_shape, tier] if tier == "town" else [tier])
	if placed.has("set"):
		b["set"] = placed.set
		b["stories"] = int(SetCatalogue.info(placed.set).get("stories", 1))
		_sets_used.append([placed.set, Rect2i(b.rect).get_center()])
	b.merge(SetCatalogue.dress_for(String(placed.get("set", "")), places, Vector2(rng.randf(), rng.randf())), true)
	if b.has("lot"):
		b["yard_kind"] = "storage"
		var yards: Dictionary = SetCatalogue.placement().yards
		for k: String in yards:
			if (yards[k] as Array).has(b.type):
				b["yard_kind"] = k


## The cells of a building's lot that are its yard: free ground, neither the building nor the way to its door (layout version 9).
func yard_cells(b: Dictionary) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	var lot: Rect2i = b.get("lot", Rect2i())
	for y in range(lot.position.y, lot.end.y):
		for x in range(lot.position.x, lot.end.x):
			var c := Vector2i(x, y)
			if occupant[idx(c)] == 0 and kind[idx(c)] in [Kind.YARD, Kind.GARDEN, Kind.GRASS]:
				out.append(c)
	return out


## The smallest lot a type needs, [along the street, depth] (either way round); ZERO = any. From version 9 on its yard is in it.
func min_footprint(type: String) -> Vector2i:
	if BuildingShape.layout_version >= NEW_LOTS:
		var sizes := _size_of(type)
		if sizes[0].x > 0:
			var yard := _yard_of(type)
			return Vector2i(sizes[0].x, sizes[1].x + _vr("front", [0, 0], yard).x + int(yard.get("behind", 0)))
	var a: Array = cfg.get("min_footprint", {}).get(type, [])
	var sc: Dictionary = cfg.get("shapes", {})
	if BuildingShape.layout_version >= int(sc.get("min_version", 2)) and (sc.get("min_footprint_v2", {}) as Dictionary).has(type):
		a = sc["min_footprint_v2"][type]  # (bigger lots for the types that can take a U; version 1 worlds keep theirs)
	return Vector2i(int(a[0]), int(a[1])) if a.size() == 2 else Vector2i.ZERO


func fits_footprint(b: Dictionary, type: String) -> bool:
	var m := min_footprint(type)
	var s: Vector2i = Rect2i(b.get("lot", b.rect)).size
	return m == Vector2i.ZERO or (s.x >= m.x and s.y >= m.y) or (s.x >= m.y and s.y >= m.x)


## A lot for `type` at frontage cell c facing f: the district's sizes (wr/dr minimums, w_r/d_r
## preferred ranges), raised to the type's min_footprint in either orientation.
func _place_sized(c: Vector2i, f: int, type: String, wr: Vector2i, dr: Vector2i, w_r: Vector2i, d_r: Vector2i,
		gap: int, rng: RandomNumberGenerator) -> Dictionary:
	if BuildingShape.layout_version >= NEW_LOTS and _size_of(type)[0].x > 0:
		return _place_new_lot(c, f, type, rng)
	var m := min_footprint(type)
	if m == Vector2i.ZERO:
		return _splitter.try_place(c, f, Vector2i(wr.x, w_r.y), Vector2i(dr.x, d_r.y), rng.randi_range(w_r.x, w_r.y), rng.randi_range(d_r.x, d_r.y), gap)
	for o: Vector2i in [m, Vector2i(m.y, m.x)]:
		var wmax := maxi(w_r.y, o.x + 1)
		var dmax := maxi(d_r.y, o.y + 1)
		var placed := _splitter.try_place(c, f, Vector2i(o.x, wmax), Vector2i(o.y, dmax), rng.randi_range(o.x, wmax), rng.randi_range(o.y, dmax), gap)
		if not placed.is_empty():
			return placed
		if m.x == m.y:
			break
	return {}


## The district's first type that needs no big lot (else "house").
func _small_type(types: Dictionary) -> String:
	for t: String in types:
		if min_footprint(t) == Vector2i.ZERO:
			return t
	return "house"


## Required trades and landmarks per district type, for _place_lots to place first: each goes
## to the first district of its chain (the district, then its fallbacks) that the city has.
func _pending_required() -> Dictionary:
	var have := {}
	for d in districts:
		have[d.type] = true
	var pending := {}
	var add := func(chain: Array, type: String) -> void:
		for dt: String in chain:
			if have.has(dt):
				if not pending.has(dt):
					pending[dt] = []
				pending[dt].append(type)
				return
	var required: Dictionary = cfg.get("required", {})
	var fallback: Dictionary = cfg.get("fallback", {})
	for dtype: String in required:
		var chain: Array = [dtype]
		chain.append_array(fallback.get(dtype, []))
		for type: String in required[dtype]:
			add.call(chain, type)
	for type: String in cfg.get("landmarks", {}):
		add.call(cfg.landmarks[type], type)
	return pending


# --- open cities (layout version 5) ----------------------------------------------------------

## What an open city holds, one entry per building: the landmarks, the required trades, every type a
## present district lists (each type once, in the order of open_city.order), the stables by the main
## gate, the one plot for sale, then the homes. {type, chain (district types, first with room; or a
## weights Dictionary), landmark, w, d, gap, cluster, home, gate, plot}.
func _open_plan() -> Array[Dictionary]:
	var oc := open_cfg
	var have := {}
	var smelly := false
	for d in districts:
		have[d.type] = true
		if bool(d.smelly):
			smelly = true
	var exclude: Array = oc.get("exclude", [])
	var fallback: Dictionary = cfg.get("fallback", {})
	var tail: Array = oc.get("fallback_tail", [])
	var order: Array = oc.get("order", [])
	var seen := {}
	var plan: Array[Dictionary] = []
	var chain_for := func(dtype: String) -> Array:
		var chain: Array = [dtype]
		chain.append_array(fallback.get(dtype, []))
		for t in tail:
			if not chain.has(t):
				chain.append(t)
		return chain
	var add := func(type: String, chain: Array, landmark: bool) -> void:
		if seen.has(type) or exclude.has(type):
			return
		seen[type] = true
		plan.append({"type": type, "chain": chain, "landmark": landmark})
	for type: String in cfg.get("landmarks", {}):
		var chain: Array = (cfg["landmarks"][type] as Array).duplicate()
		for t in tail:
			if not chain.has(t):
				chain.append(t)
		add.call(type, chain, true)
	var required: Dictionary = cfg.get("required", {})
	for dtype: String in order:
		if not required.has(dtype) or (dtype in ["docks", "mine"] and not have.has(dtype)):
			continue
		for type: String in required[dtype]:
			add.call(type, chain_for.call(dtype), false)
	for dtype: String in order:
		if not have.has(dtype):
			continue
		var dc := district_cfg(dtype)
		for type: String in dc.get("types", {}):
			add.call(type, chain_for.call(dtype), false)
		if smelly and dtype == "professions":
			for type: String in dc.get("smelly_types", {}):
				add.call(type, chain_for.call(dtype), false)
	# The public stables stand by the main gate (the Stables game service).
	for type: String in cfg.get("by_main_gate", []):
		if not seen.has(type):
			seen[type] = true
			plan.append({"type": type, "chain": tail.duplicate(), "landmark": false, "gate": true})
	# One plot for sale, lot-sized for the keep.
	var pc: Dictionary = oc.get("plot", {})
	plan.append({"type": "plot_for_sale", "chain": pc.get("chain", tail), "landmark": false, "plot": true,
		"w": _vr("w", [11, 13], pc), "d": _vr("d", [10, 12], pc)})
	# Biggest lots first (they need the room), then the homes.
	var rank := func(e: Dictionary) -> int:
		if e.get("plot", false):
			return 0
		if e.get("gate", false):
			return 1
		if BuildingShape.layout_version >= NEW_LOTS:
			return 100000 - min_footprint(String(e.type)).x * min_footprint(String(e.type)).y
		return 100 - mini(99, min_footprint(String(e.type)).x * min_footprint(String(e.type)).y)
	var keyed: Array = []
	for k in plan.size():
		keyed.append([int(rank.call(plan[k])), k])
	keyed.sort()
	var sorted: Array[Dictionary] = []
	for kk in keyed:
		sorted.append(plan[kk[1]])
	sorted = _ring_order(sorted)
	if BuildingShape.layout_version >= NEW_LOTS:  # what the light plan is built round comes first, by the square and the main streets; then the trades
		var first: Array = (cfg.get("city_v9", {}) as Dictionary).get("first", [])
		var head: Array[Dictionary] = []
		for type: String in first:
			head.append_array(sorted.filter(func(e: Dictionary) -> bool: return e.type == type))
		sorted = head + sorted.filter(func(e: Dictionary) -> bool: return not first.has(e.type))
	for type: String in ["villa", "shack", "house"]:
		var hc: Dictionary = (oc.get("homes", {}) as Dictionary).get(type, {})
		for n in int(hc.get("count", 0)):
			sorted.append({"type": type, "chain": hc.get("chain", tail), "landmark": false, "home": true,
				"w": _vr("w", [6, 8], hc), "d": _vr("d", [6, 8], hc), "gap": _vr("gap", [-1, -1], hc) if hc.has("gap") else Vector2i(-1, -1),
				"cluster": bool(hc.get("cluster", false))})
	return sorted


## Trades round the market square (open_city.plaza_ring): ring 1 (door onto the plaza or its street mouths) in
## priority order, then ring 2 (the next-nearest frontage), both right after the big lots; each gets `ring` = 1 / 2.
func _ring_order(plan: Array[Dictionary]) -> Array[Dictionary]:
	var rc: Dictionary = open_cfg.get("plaza_ring", {})
	if rc.is_empty() or market_rect.size == Vector2i.ZERO:
		return plan
	var r1: Array = rc.get("ring1", [])
	var r2: Array = rc.get("ring2", [])
	var head: Array[Dictionary] = []
	var a: Array = []
	var b: Array = []
	var rest: Array[Dictionary] = []
	for e in plan:
		var t := String(e.type)
		if e.get("plot", false) or e.get("gate", false):
			head.append(e)
		elif r1.has(t):
			e["ring"] = 1
			a.append([r1.find(t), e])
		elif r2.has(t):
			e["ring"] = 2
			b.append([r2.find(t), e])
		else:
			rest.append(e)
	a.sort_custom(func(x: Array, y: Array) -> bool: return x[0] < y[0])
	b.sort_custom(func(x: Array, y: Array) -> bool: return x[0] < y[0])
	var out: Array[Dictionary] = head
	for k in a:
		out.append(k[1])
	for k in b:
		out.append(k[1])
	out.append_array(rest)
	return out


## Distance from a layout cell to the market square's rectangle (0 inside).
func plaza_dist(c: Vector2i) -> float:
	var mr := market_rect
	var dx := maxi(maxi(mr.position.x - c.x, 0), c.x - (mr.end.x - 1))
	var dy := maxi(maxi(mr.position.y - c.y, 0), c.y - (mr.end.y - 1))
	return sqrt(float(dx * dx + dy * dy))


func _open_stories(type: String, rng: RandomNumberGenerator) -> int:
	var st: Dictionary = open_cfg.get("stories", {})
	var spec: Variant = st.get(type, st.get("default", [1]))
	if spec is Array:
		return _pick_stories(spec, rng)
	return int(spec)


func _place_open_lots() -> void:
	var rng := _rng("open_lots")
	_splitter.porch_back = int(cfg.get("porch", {}).get("max_back", 3))
	_measure_land_value()
	var state := {"keys": {}, "count": {}, "centres": {}, "cluster": {}, "starts": {}, "reach": flood(gate_cells(), false, true), "gap": _vr("gap", [4, 6], open_cfg)}
	var keys: Dictionary = state.keys
	for bi in _splitter.blocks.size():
		var block := _splitter.blocks[bi]
		if block.is_empty() or ward_of[block[0]] < 0:
			continue
		var w := ward_of[block[0]]
		var ks := _splitter.frontage(block)
		if keys.has(w):
			var all: PackedInt64Array = keys[w]
			all.append_array(ks)
			keys[w] = all
		else:
			keys[w] = ks
	var all_keys := PackedInt64Array()
	for w: int in keys:
		if districts[w].inside and districts[w].type != "castle" and districts[w].type != "slums":  # (the slums are for shacks, not trades)
			all_keys.append_array(keys[w] as PackedInt64Array)
	state["all_keys"] = all_keys
	var near_keys := PackedInt64Array()  # (the frontage within reach of the square, for the first tries of the ring trades)
	if market_rect.size != Vector2i.ZERO:
		for key in all_keys:
			if plaza_dist(LotSplitter.key_cell(key)[0]) <= 22.0:
				near_keys.append(key)
	state["near_keys"] = near_keys
	var plan := _open_plan()
	if BuildingShape.layout_version >= NEW_LOTS:
		plan = _with_greens(plan)
	var nope := {}  # [home type, ward, attempt] that found no room (version 9): there is never more of it later
	var full := {}  # home types for which there was no room left anywhere (version 9: the search is long)
	for e in plan:
		if e.has("green"):
			_leave_green(e, state, rng)
			continue
		if int(full.get(e.type, 0)) >= 3:
			continue
		var placed := false
		for attempt in 3:
			var wards := _open_wards(e, state, rng, attempt == 2)
			if int(e.get("ring", 0)) > 0 and attempt < 2:
				wards = [-1]  # (the square's frontage, from every ward at once; the wards in turn are for the last try)
			for ward in wards:
				var tried := [e.type, ward, attempt]
				if nope.has(tried):
					continue
				if _open_try(e, ward, attempt, state, rng):
					placed = true
					break
				if BuildingShape.layout_version >= NEW_LOTS and e.get("home", false):
					nope[tried] = true
			if placed:
				break
		if not placed:
			if BuildingShape.layout_version >= NEW_LOTS and e.get("home", false):
				full[e.type] = int(full.get(e.type, 0)) + 1
			if not e.get("home", false):
				problems.append("no room for %s" % e.type)  # (a home that finds no room is just left out)


## Light first (version 9, LightPlan): strong lights [{cell, rank, what, b}], weak street lamps [{cell, power}], the share of views that show
## exactly one strong light.
var lights: Array[Dictionary] = []
var lamps: Array[Dictionary] = []
var light_score := 0.0

## The fenced yards of the houses [Rect2i in cells of the layout] (version 9; TownYards.choose sets them when the town is made).
var yards: Array = []
var _light_wishes: Array[Vector2i] = []


func _wish_lights() -> void:
	_light_wishes = LightPlan.wishes(self)


func _settle_lights() -> void:
	var made := LightPlan.settle(self)
	lights.assign(made.lights)
	lamps.assign(made.lamps)
	light_score = made.score
	_light_wishes = []


## How much a wished light counts for a lot of `type` at `c`.
func _wished(type: String, c: Vector2i) -> float:
	if _light_wishes.is_empty() or not (LightPlan.cfg().doors as Array).has(type):
		return 0.0
	var near := float(LightPlan.cfg().wish.near)
	for w in _light_wishes:
		if Vector2(w).distance_to(Vector2(c)) <= near:
			return float(LightPlan.cfg().wish.counts)
	return 0.0


## Greens of version 9: [{type: garden | orchard | trees | corner, rect}], lots that stay empty.
var greens: Array[Dictionary] = []


## One lot in so many stays empty (city_v9.green_every): among the homes, which come last.
func _with_greens(plan: Array[Dictionary]) -> Array[Dictionary]:
	var every := int((cfg.get("city_v9", {}) as Dictionary).get("green_every", 9))
	var kinds := ["garden", "orchard", "trees", "corner"]
	var out: Array[Dictionary] = []
	var homes := plan.filter(func(e: Dictionary) -> bool: return e.get("home", false)).size()
	var want := plan.size() / every
	var seen := 0
	for e in plan:
		out.append(e)
		if e.get("home", false):
			seen += 1
			if want > 0 and seen % maxi(1, homes / want) == 0:
				out.append({"type": "", "green": kinds[(seen / maxi(1, homes / want)) % kinds.size()], "chain": e.chain, "landmark": false, "home": true})
	return out


func _leave_green(e: Dictionary, state: Dictionary, rng: RandomNumberGenerator) -> void:
	for ward in _open_wards(e, state, rng):
		var keys: PackedInt64Array = state.keys[ward]
		for t in 12:
			if keys.is_empty():
				break
			var kc := LotSplitter.key_cell(keys[rng.randi() % keys.size()])
			_splitter._level = int(height[idx(kc[0])])
			if not _splitter._free(kc[0], _splitter.block_of[idx(kc[0])]):
				continue
			var placed := _splitter.try_place(kc[0], kc[1], Vector2i(7, 11), Vector2i(8, 12), rng.randi_range(8, 11), rng.randi_range(9, 12), 1)
			if not placed.is_empty():
				greens.append({"type": e.green, "rect": placed.rect})
				return


## Wards to try for a plan entry, best first: the entry's districts in turn (the lightest-loaded ward
## of a district first; a weights Dictionary spreads over all of them), then any other ward.
func _open_wards(e: Dictionary, state: Dictionary, rng: RandomNumberGenerator, any_ward: bool = false) -> Array[int]:
	var keys: Dictionary = state.keys
	var count: Dictionary = state.count
	var out: Array[int] = []
	if int(e.get("ring", 0)) > 0:
		out.append(-1)  # every ward inside the wall, the frontage nearest the market square first
	if e.get("gate", false):
		var near: Array = []
		for w: int in keys:
			if districts[w].type != "castle" and districts[w].inside and not gates.is_empty():
				near.append([Vector2(districts[w].centroid).distance_to(Vector2(gates[0].cell)), w])
		near.sort()
		for k in near:
			out.append(int(k[1]))
		return out
	var load_of := func(w: int, weight: float) -> float:
		return (float(count.get(w, 0)) + 0.5) / (weight * float(maxi(1, (keys[w] as PackedInt64Array).size()))) + rng.randf() * 1e-4
	var chain: Variant = e.chain
	var weights := {}
	var chain_list: Array = []
	if chain is Dictionary:
		weights = chain
		chain_list = [chain.keys()]
	else:
		for t in chain:
			chain_list.append([t])
	for group: Array in chain_list:
		var wards: Array = []
		for w: int in keys:
			if group.has(districts[w].type) and (e.type != "plot_for_sale" or districts[w].inside):
				wards.append([float(load_of.call(w, float(weights.get(districts[w].type, 1.0)))), w])
		wards.sort()
		if e.get("cluster", false) and state.cluster.has(e.type):
			var cw: int = state.cluster[e.type]
			out.append(cw)
			# the rest of the cluster: the wards nearest the first one
			for k in wards:
				k[0] = Vector2(districts[int(k[1])].centroid).distance_to(Vector2(districts[cw].centroid))
			wards.sort()
		for k in wards:
			if not out.has(int(k[1])):
				out.append(int(k[1]))
	if e.get("cluster", false) and state.cluster.has(e.type):
		var cw2: int = state.cluster[e.type]
		var near: Array = []
		for w: int in keys:
			if not out.has(w) and districts[w].type != "castle" and districts[w].inside:
				near.append([Vector2(districts[w].centroid).distance_to(Vector2(districts[cw2].centroid)), w])
		near.sort()
		var merged: Array[int] = []
		merged.append(cw2)
		for k in near.slice(0, 1):
			merged.append(int(k[1]))
		for w in out:
			if not merged.has(w):
				merged.append(w)
		out = merged
	# Last resort: any ward inside the wall, least loaded first.
	var by_castle: bool = any_ward and e.get("home", false) and BuildingShape.layout_version >= NEW_LOTS  # (its ward can be a whole side of the city)
	var rest: Array = []
	for w: int in keys:
		if not out.has(w) and (districts[w].inside or (any_ward and e.type != "plot_for_sale")) and (districts[w].type != "castle" or by_castle):
			rest.append([float(load_of.call(w, 1.0)), w])
	rest.sort()
	for k in rest:
		out.append(int(k[1]))
	return out


## Tries to place plan entry `e` in ward `ward` (any ward for the gate entry); true if it did.
func _open_try(e: Dictionary, ward: int, attempt: int, state: Dictionary, rng: RandomNumberGenerator) -> bool:
	var type := String(e.type)
	var ring := int(e.get("ring", 0))
	var keys: PackedInt64Array = state.near_keys if (ring > 0 and attempt < 2) else (state.all_keys if ward < 0 else state.keys[ward])
	var stories := 0 if type == "plot_for_sale" else (1 if ring > 0 else _open_stories(type, rng))
	var tall := stories >= 2
	var home: bool = e.get("home", false)
	var gate_c := Vector2(gates[0].cell) if e.get("gate", false) and not gates.is_empty() else Vector2.ZERO
	var cands: Array = []
	var n_keys := keys.size()
	var starts: Dictionary = state.starts
	if not starts.has(ward):
		starts[ward] = rng.randi() % maxi(1, n_keys)
	var start: int = starts[ward]
	for ki in n_keys:
		var key := keys[ki]
		var kc := LotSplitter.key_cell(key)
		var c: Vector2i = kc[0]
		var f: int = kc[1]
		var ci := idx(c)
		_splitter._level = int(height[ci])
		if not _splitter._free(c, _splitter.block_of[ci]) or (state.reach as PackedByteArray)[idx(c + DIRS[f])] == 0:
			continue  # (taken, or a street no gate reaches: harbour strips, cut-off terraces)
		var pd := plaza_dist(c) if market_rect.size != Vector2i.ZERO else 99.0
		# Packed along the streets in key order from a random start (so lots meet at the pitch of
		# lot + gap, no unusable slivers between), the better frontage first.
		var pos := float(posmod(ki - start, n_keys)) / float(maxi(1, n_keys))
		var s := -pos
		if tall and pd < 16.0 and (c - market_rect.get_center()).x + (c - market_rect.get_center()).y > -12:
			continue  # nothing tall on the square's camera side (+x, +y): it would hide the square
		if ring > 0:
			if attempt < 2 and pd > (7.0 if ring == 1 else 22.0):
				continue  # (first tries: only frontage on the square, or the next ring; the last try goes anywhere)
			s = -pd + rng.randf() * 0.01  # nearest the market square first
		elif e.get("gate", false):
			s = -Vector2(c).distance_to(gate_c) + rng.randf()
		else:
			var vb := floorf(land_value[ci] * 3.0)
			s += 2.0 * (vb if not home else 2.0 - vb)
			if home and pd < 22.0:
				s -= 6.0  # homes make way for the trades round the square
			if tall and (f == 1 or f == 2):
				s += 3.0  # a tall building faces +x / +y: the ground behind it (-x, -y) is garden, not street
		s += _wished(type, c)
		cands.append([s, c, f])
	if cands.is_empty():
		return false
	cands.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0])
	var gr: Vector2i = e.get("gap", Vector2i(-1, -1))
	if gr.x < 0:
		gr = state.gap
	var w_r := Vector2i(6, 8)
	var d_r := Vector2i(6, 7)
	var has_dims := e.has("w")
	if has_dims:
		w_r = e.w
		d_r = e.d
		if attempt >= 2 and bool(e.get("home", false)):
			var floor_fp := min_footprint(type)  # (last resort: a smaller home, in any ward, but never below its type's minimum)
			w_r = Vector2i(maxi(maxi(4, floor_fp.x), w_r.x - 2), w_r.y)
			d_r = Vector2i(maxi(maxi(4, floor_fp.y), d_r.x - 2), d_r.y)
	else:
		var m := min_footprint(type)
		if m != Vector2i.ZERO:
			w_r = Vector2i(m.x, m.x + 2)
			d_r = Vector2i(m.y, m.y + 1)
	for k in mini(cands.size(), 140 if ring > 0 and attempt < 2 else 600):
		var c: Vector2i = cands[k][1]
		var f: int = cands[k][2]
		var gap := (maxi(building_gap, 4) if ring > 0 else building_gap) if attempt > 0 else rng.randi_range(gr.x, gr.y)
		var placed := {}
		if has_dims and (BuildingShape.layout_version < NEW_LOTS or type == "plot_for_sale"):
			placed = _splitter.try_place(c, f, w_r, d_r, rng.randi_range(w_r.x, w_r.y), rng.randi_range(d_r.x, d_r.y), gap)
		else:
			placed = _place_sized(c, f, type, w_r, d_r, w_r, d_r, gap, rng)
		if placed.is_empty():
			continue
		var w := ward_of[idx(c)]
		var b := _add_building(placed, w, type, stories, bool(e.get("landmark", false)))
		if type == "plot_for_sale":
			var r: Rect2i = b.rect
			for y in range(r.position.y, r.end.y):
				for x in range(r.position.x, r.end.x):
					kind[idx(Vector2i(x, y))] = Kind.YARD
		(state.count as Dictionary)[w] = int((state.count as Dictionary).get(w, 0)) + 1
		var cl: Array = (state.centres as Dictionary).get(w, [])
		cl.append(Vector2(Rect2i(b.rect).get_center()))
		(state.centres as Dictionary)[w] = cl
		if e.get("cluster", false) and not (state.cluster as Dictionary).has(type):
			(state.cluster as Dictionary)[type] = w
		return true
	return false


## Lot ground nobody built on becomes garden (walkable, planted later), not mud; cells a building's
## kit dressing uses (yard), its notches and a plot for sale stay yard.
func _garden_leftovers() -> void:
	var keep := {}
	for b in buildings:
		for c: Vector2i in b.get("yard", []):
			keep[idx(c)] = true
	for i in kind.size():
		if kind[i] == Kind.YARD and _splitter.block_of[i] >= 0 and occupant[i] == 0 and not keep.has(i) and not notch_cells.has(i):
			kind[i] = Kind.GARDEN


## Density: every street-front building (outside the castle and the districts in grow.skip) grows
## into the free lot ground behind it, a row per round so back-to-back rows meet halfway, up to
## grow.max_depth (less where land is cheap: land_value.depth_by_value); then sideways into gaps
## (at most grow.max_extra_width columns). Terraced rows that fill their blocks. Then small infill
## lots on frontage still free (skipped by chance where land is cheap: infill_skip_by_value), and
## a plug pass over main-street frontage still open (_plug_main_frontage).
func _grow_buildings() -> void:
	var gcfg: Dictionary = cfg.get("grow", {})
	if gcfg.is_empty():
		return
	var lv := land_value_cfg()
	var skip: Array = gcfg.get("skip_districts", ["garden"])
	var max_depth := int(gcfg.get("max_depth", 12))
	var max_extra := int(gcfg.get("max_extra_width", 3))
	var active: Array[Dictionary] = []
	var start_w := {}
	var cap := {}
	var track := func(b: Dictionary) -> void:
		var f := DIR_NAMES.find(String(b.facing))
		start_w[int(b.id)] = Rect2i(b.rect).size.x if f % 2 == 0 else Rect2i(b.rect).size.y
		cap[int(b.id)] = mini(max_depth, int(by_value(lv.depth_by_value, land_value[idx(Vector2i(b.door))])))
	for b in buildings:
		if b.type == "castle" or skip.has(district_type(int(b.district))):
			continue
		active.append(b)
		track.call(b)
	_grow_rounds(active, start_w, cap, max_extra)
	# Frontage still free (short or stepped stretches): small infill buildings, grown in turn.
	var fill: Dictionary = gcfg.get("infill", {})
	var rng := _rng("infill")
	var wr := _vr("w", [3, 5], fill)
	var dr := _vr("d", [3, 6], fill)
	if not fill.is_empty():
		var added: Array[Dictionary] = []
		for bi in _splitter.blocks.size():
			var block := _splitter.blocks[bi]
			if block.is_empty() or ward_of[block[0]] < 0:
				continue
			var w := ward_of[block[0]]
			var d := districts[w]
			if skip.has(d.type):
				continue
			var dcfg := district_cfg(d.type)
			var types: Dictionary = dcfg.get("smelly_types", {}) if bool(d.smelly) else dcfg.get("types", {"house": 1})
			for key in _splitter.frontage(block):
				var kc := LotSplitter.key_cell(key)
				if rng.randf() < by_value(lv.infill_skip_by_value, land_value[idx(kc[0])]):
					continue
				var placed := _splitter.try_place(kc[0], kc[1], wr, dr, rng.randi_range(wr.x, wr.y), rng.randi_range(dr.x, dr.y), 0)
				if not placed.is_empty():
					added.append(_add_building(placed, w, _small_type(types), _pick_stories(dcfg.get("stories", [1]), rng), false))
		for b in added:
			track.call(b)
		active.append_array(added)
		_grow_rounds(active, start_w, cap, max_extra)
	var plugged := _plug_main_frontage(skip, wr, dr, rng)
	for b in plugged:
		track.call(b)
	_grow_rounds(plugged, start_w, cap, max_extra)
	_pave_slivers(skip, int(cfg.get("land_value", {}).get("pave_depth", 2)))


## Main-street frontage still open after the plug pass is a sliver too shallow for a lot (at
## most `depth` cells of open lot ground before a building, wall or street): it becomes part of
## the main street (a wider pavement), not bare ground.
func _pave_slivers(skip: Array, depth: int) -> void:
	var w := size.x
	var offs: Array[int] = [-w, 1, w, -1]
	for i in kind.size():
		if kind[i] != Kind.YARD or main_dist[i] != 0 or _on_border(i) or ward_of[i] < 0 or skip.has(districts[ward_of[i]].type):
			continue
		for f in 4:
			var qi := i + offs[f]
			if not is_main_kind(kind[qi]) or height[qi] != height[i] or kind[qi] == Kind.PORCH:
				continue
			var run: Array[int] = [i]
			var j := i - offs[f]
			while run.size() <= depth and j >= 0 and j < kind.size() and kind[j] == Kind.YARD and height[j] == height[i]:
				run.append(j)
				j -= offs[f]
			if run.size() > depth:
				continue
			for k in run:
				kind[k] = Kind.MAIN
				main_dist[k] = -1
				_splitter.block_of[k] = -1
			break


## High-value frontage left open: every lot cell on a main street (outside `skip` districts)
## that is still open after growth and infill is plugged, by (1) a small lot starting there
## (stepped back behind a porch on a stepped edge), else (2) the building beside it widening
## over it, trimmed back first to the depth that is free (the land behind is worth less).
## Returns the new buildings.
func _plug_main_frontage(skip: Array, wr: Vector2i, dr: Vector2i, rng: RandomNumberGenerator) -> Array[Dictionary]:
	var added: Array[Dictionary] = []
	var w := size.x
	var offs: Array[int] = [-w, 1, w, -1]
	var todo: Array[int] = []
	for i in kind.size():
		if kind[i] == Kind.YARD:
			_splitter.reserved[i] = 0  # (gaps and doorsteps were for the first pass)
		if kind[i] == Kind.YARD and main_dist[i] == 0 and not _on_border(i) and ward_of[i] >= 0 and not skip.has(districts[ward_of[i]].type):
			todo.append(i)
	for pass_i in 2:
		var any := false
		for i in todo:
			if kind[i] != Kind.YARD:
				continue
			var ward := ward_of[i]
			var c := cell(i)
			var dcfg := district_cfg(districts[ward].type)
			var types: Dictionary = dcfg.get("smelly_types", {}) if bool(districts[ward].smelly) else dcfg.get("types", {"house": 1})
			var placed := {}
			for f in 4:
				if not is_main_kind(kind[i + offs[f]]) or height[i + offs[f]] != height[i]:
					continue
				_splitter._level = int(height[i])
				placed = _splitter.try_place(c, f, wr, dr, rng.randi_range(wr.x, wr.y), rng.randi_range(dr.x, dr.y), 0)
				if placed.is_empty() and _splitter.porch_back > 0:
					placed = _splitter.try_place_porch(c, f, wr, dr, wr.y, dr.y, 0, _splitter.porch_back)
				if not placed.is_empty():
					break
			if not placed.is_empty():
				added.append(_add_building(placed, ward, _small_type(types), _pick_stories(dcfg.get("stories", [1]), rng), false))
				any = true
			elif _widen_over(i):
				any = true
		if not any:
			break
	return added


## Lot cell i (open, on a main street) taken by the building beside it along the street: that
## building's side strip must be free from its front row back; if only part is, the building is
## trimmed to that depth first (at least 3 deep, still fitting its type). True if done.
func _widen_over(i: int) -> bool:
	var c := cell(i)
	for side in DIRS:
		var nb := c - side  # the building cell next to c; c lies on its `side`
		var t := 1
		while t < 4 and has(nb) and kind[idx(nb)] == Kind.YARD:
			nb -= side  # open ground between: only a building's back may grow across it
			t += 1
		if not has(nb) or occupant[idx(nb)] == 0:
			continue
		if t > 1:
			var bk: Dictionary = buildings[occupant[idx(nb)] - 1]
			if bk.type == "castle" or bk.get("landmark", false) or bk.type == "plot_for_sale" or side != -FACINGS[bk.facing]:
				continue
			var grew := 0
			while grew < t and _grow_strip(bk, side):
				grew += 1
			if grew > 0:
				return true
			continue
		var b: Dictionary = buildings[occupant[idx(nb)] - 1]
		if b.type == "castle" or b.get("landmark", false) or b.type == "plot_for_sale":
			continue
		var v: Vector2i = FACINGS[b.facing]
		if side == v:
			continue  # c is in front of it
		if side == -v:
			if b.type != "castle" and _grow_strip(b, side):
				return true  # its back grows out to the street
			continue
		if _grow_strip(b, side):
			return true
		var r: Rect2i = b.rect
		var door := Vector2i(b.door)
		if (v.y != 0 and c.y != door.y) or (v.x != 0 and c.x != door.x):
			continue  # trimmed only from the back: c must be level with the front row
		var depth := r.size.y if v.y != 0 else r.size.x
		var free := 0
		while free < depth:
			var q := c - v * free
			if not has(q):
				break
			var qi := idx(q)
			if kind[qi] != Kind.YARD or height[qi] != height[i] or _splitter.block_of[qi] != _splitter.block_of[idx(door)]:
				break
			free += 1
		if free < 3:
			continue
		if free < depth:
			var keep := r
			if v == Vector2i(0, -1):
				keep = Rect2i(r.position, Vector2i(r.size.x, free))
			elif v == Vector2i(0, 1):
				keep = Rect2i(r.position.x, r.end.y - free, r.size.x, free)
			elif v == Vector2i(-1, 0):
				keep = Rect2i(r.position, Vector2i(free, r.size.y))
			else:
				keep = Rect2i(r.end.x - free, r.position.y, free, r.size.y)
			var grown := keep.size + (Vector2i(1, 0) if side.x != 0 else Vector2i(0, 1))
			var m := min_footprint(String(b.type))
			if m != Vector2i.ZERO and not ((grown.x >= m.x and grown.y >= m.y) or (grown.x >= m.y and grown.y >= m.x)):
				continue
			for y in range(r.position.y, r.end.y):
				for x in range(r.position.x, r.end.x):
					if not keep.has_point(Vector2i(x, y)):
						var qi := idx(Vector2i(x, y))
						kind[qi] = Kind.YARD
						occupant[qi] = 0
			b.rect = keep
		if _grow_strip(b, side):
			return true
	return false


func _grow_rounds(active: Array[Dictionary], start_w: Dictionary, cap: Dictionary, max_extra: int) -> void:
	var changed := true
	while changed:
		changed = false
		for b in active:
			var f := DIR_NAMES.find(String(b.facing))
			var r: Rect2i = b.rect
			if (r.size.y if f % 2 == 0 else r.size.x) < int(cap[int(b.id)]) and _grow_strip(b, -DIRS[f]):
				changed = true
		if changed:
			continue
		for b in active:
			var f := DIR_NAMES.find(String(b.facing))
			var u := Vector2i(1, 0) if f % 2 == 0 else Vector2i(0, 1)
			for side: Vector2i in [u, -u]:
				var r: Rect2i = b.rect
				if (r.size.x if f % 2 == 0 else r.size.y) < int(start_w[int(b.id)]) + max_extra and _grow_strip(b, side):
					changed = true


## True when rect r (of building `self_id`, -1 = a new one) keeps `building_gap` clear cells from every
## other building and from walls, towers and gates.
func gap_clear(r: Rect2i, self_id: int = -1) -> bool:
	if building_gap <= 0:
		return true
	var g := r.grow(building_gap)
	for y in range(g.position.y, g.end.y):
		for x in range(g.position.x, g.end.x):
			var q := Vector2i(x, y)
			if r.has_point(q) or not has(q):
				continue
			var qi := idx(q)
			var k := kind[qi]
			if k == Kind.WALL or k == Kind.TOWER or k == Kind.GATE or k == Kind.WATER_GATE:
				return false
			if k == Kind.BUILDING and occupant[qi] != 0 and occupant[qi] != self_id + 1:
				return false
	return true


## Adds the row or column of cells beside building b in direction d, when all of it is free lot
## ground of the building's block on its level.
func _grow_strip(b: Dictionary, d: Vector2i) -> bool:
	var r: Rect2i = b.rect
	var strip: Rect2i
	if d == Vector2i(0, 1):
		strip = Rect2i(r.position.x, r.end.y, r.size.x, 1)
	elif d == Vector2i(0, -1):
		strip = Rect2i(r.position.x, r.position.y - 1, r.size.x, 1)
	elif d == Vector2i(1, 0):
		strip = Rect2i(r.end.x, r.position.y, 1, r.size.y)
	else:
		strip = Rect2i(r.position.x - 1, r.position.y, 1, r.size.y)
	var di := idx(Vector2i(b.door))
	var lvl := height[di]
	var blk := _splitter.block_of[di]
	for y in range(strip.position.y, strip.end.y):
		for x in range(strip.position.x, strip.end.x):
			var q := Vector2i(x, y)
			if not has(q) or _on_border(idx(q)):
				return false
			var qi := idx(q)
			if kind[qi] != Kind.YARD or height[qi] != lvl or _splitter.block_of[qi] != blk:
				return false
	if not gap_clear(r.merge(strip), int(b.id)):
		return false
	for y in range(strip.position.y, strip.end.y):
		for x in range(strip.position.x, strip.end.x):
			var qi := idx(Vector2i(x, y))
			kind[qi] = Kind.BUILDING
			occupant[qi] = int(b.id) + 1
			if int(b.district) > 0:
				district[qi] = int(b.district)
	b.rect = r.merge(strip)
	return true


## Lot ground left over outside the garden district (and not a plot for sale) is bare mud.
func _mud_leftovers() -> void:
	var keep := PackedByteArray()
	keep.resize(kind.size())
	for b in buildings:
		if b.type == "plot_for_sale":
			var r: Rect2i = b.rect
			for y in range(r.position.y, r.end.y):
				for x in range(r.position.x, r.end.x):
					keep[idx(Vector2i(x, y))] = 1
	for i in kind.size():
		if kind[i] == Kind.YARD and keep[i] == 0 and _splitter.block_of[i] >= 0 and district_type(ward_of[i] + 1) != "garden":
			kind[i] = Kind.MUD


## Gives some buildings an L, T, U or courtyard footprint (roadmap 14.12 B1): `parts` and `notches`
## beside the bounding `rect`; the notch cells go back to lot ground (YARD). Only for layout
## version >= shapes.min_version (BuildingShape.layout_version: older saves keep rectangles), and
## only the types whose catalogue entry lists shapes. Dice come from the seed and the building,
## never from the layout's own streams, so nothing else moves.
func _shape_buildings() -> void:
	var scfg: Dictionary = cfg.get("shapes", {})
	if scfg.is_empty() or BuildingShape.layout_version < int(scfg.get("min_version", 2)):
		return
	_make_shapes(scfg)
	_assign_yards(scfg)


## Cell indices of building notches (courtyards, wing gaps): lot ground that belongs to its building,
## so the density measures count it as built.
var notch_cells := {}


func _make_shapes(scfg: Dictionary) -> void:
	var chance := float(scfg.get("chance", 0.6))
	for b in buildings:
		if b.landmark or b.type == "plot_for_sale" or b.type == "castle" or (BuildingShape.layout_version >= NEW_LOTS and SetCatalogue.has(String(b.type))):
			continue  # (a finished building has the shape of its set)
		var allowed: Array = Settlement.type_info(String(b.type)).get("shapes", [])
		if BuildingShape.layout_version >= int(Settlement.type_info(String(b.type)).get("shapes_before_version", 1 << 30)):
			allowed = []  # (that type takes no shape from this layout version on: the blacksmith, owner 2026-12-08)
		if bool(scfg.get("no_court", false)):
			allowed = allowed.filter(func(s: Variant) -> bool: return String(s) != "court")  # (open cities: no courtyard compounds)
		if allowed.is_empty():
			continue
		var rng := RandomNumberGenerator.new()
		rng.seed = hash([seed_value, "shape", int(b.id), b.rect])
		if rng.randf() >= chance:
			continue
		var fits := Callable()
		if BuildingShape.layout_version >= int(scfg.get("stair_fit_version", 8)) and int(b.stories) >= 2:
			fits = func(m: Dictionary) -> bool:  # (owner 2026-12-20: every two-storey building fits the turning corner stair)
				var t := {"rect": Rect2i(b.rect), "door": b.door, "facing": String(b.facing)}
				t.merge(m, true)
				return InteriorLayout.turn_stair_fits(t)
		var made := BuildingShape.make(Rect2i(b.rect), DIR_NAMES.find(String(b.facing)), allowed, rng, Vector2i(-1, -1), true, fits)
		if made.is_empty():
			continue
		for k in made:
			b[k] = made[k]
		for n: Rect2i in made.notches:
			for y in range(n.position.y, n.end.y):
				for x in range(n.position.x, n.end.x):
					var i := idx(Vector2i(x, y))
					kind[i] = Kind.YARD
					occupant[i] = 0
					notch_cells[i] = true


## Kit dressing spots (variety pass, docs/art/building_kit_v2.md K): for each building `yard` lists
## free lot cells (YARD, no occupant) just outside its near (+x, +y) walls, never a door-front
## cell, notch cells first, then cells next to a street, at most shapes.yard.max. The dressing is
## drawn there by BuildingKit as plain decoration: it does not block (no occupant, no NavGrid change).
func _assign_yards(scfg: Dictionary) -> void:
	var cap := int((scfg.get("yard", {}) as Dictionary).get("max", 10))
	var fronts := {}
	for b in buildings:
		fronts[door_front(b)] = true
	for b in buildings:
		if b.landmark or b.type == "plot_for_sale" or b.type == "castle":
			continue
		var parts := BuildingShape.parts_of(b)
		var notch := {}
		for c in BuildingShape.notch_cells(b):
			notch[c] = true
		var seen := {}
		var cand: Array = []  # [score, cell]
		for c in BuildingShape.cells(parts):
			for d: Vector2i in [Vector2i(0, 1), Vector2i(1, 0)]:
				var q: Vector2i = c + d
				if seen.has(q) or not has(q):
					continue
				seen[q] = true
				var i := idx(q)
				if kind[i] != Kind.YARD or occupant[i] != 0 or fronts.has(q):
					continue
				var score := 2 if notch.has(q) else 0
				for e: Vector2i in DIRS:
					if has(q + e) and is_street_kind(kind[idx(q + e)]):
						score += 1
						break
				cand.append([score, q])
		cand.sort_custom(func(a: Array, c2: Array) -> bool:
			if a[0] != c2[0]:
				return a[0] > c2[0]
			var qa: Vector2i = a[1]
			var qb: Vector2i = c2[1]
			return qa.y < qb.y or (qa.y == qb.y and qa.x < qb.x))
		var out: Array[Vector2i] = []
		for e: Array in cand:
			if out.size() >= cap:
				break
			out.append(e[1])
		if not out.is_empty():
			b["yard"] = out


## Building coverage of the lot blocks inside the wall outside the garden district (squares are
## not blocks): block_cells, built_cells, coverage = built / block cells, blocks = per-block share;
## porch_cells; main_front_cells / main_front_built / main_front_share (lot cells on a main
## street that a building, plot or porch takes); band_cells and mud_bands (share of mud) by
## walking distance from the main streets: 0-4, 5-12, 13+.
var block_stats := {}


func _measure_blocks() -> void:
	var total := 0
	var built := 0
	var per: Array[float] = []
	var porch := 0
	var front := 0
	var front_built := 0
	var band_cells: Array[int] = [0, 0, 0]  # main_dist 0-4, 5-12, 13+ (or none)
	var band_mud: Array[int] = [0, 0, 0]
	if main_dist.size() != kind.size():
		main_dist.resize(kind.size())
		main_dist.fill(-1)
	for blk in _splitter.blocks:
		if blk.is_empty() or district_type(ward_of[blk[0]] + 1) == "garden" or inside[blk[0]] != 1:
			continue
		var n := 0
		var cells := 0
		for i in blk:
			var k := kind[i]
			if is_street_kind(k):
				continue  # (paved over: _pave_slivers)
			cells += 1
			if k == Kind.BUILDING or notch_cells.has(i):
				n += 1
			elif k == Kind.PORCH:
				porch += 1
			var band := 2 if main_dist[i] < 0 or main_dist[i] > 12 else (1 if main_dist[i] > 4 else 0)
			band_cells[band] += 1
			if k == Kind.MUD:
				band_mud[band] += 1
			if main_dist[i] == 0:
				front += 1
				if k == Kind.BUILDING or k == Kind.PORCH or occupant[i] > 0 or notch_cells.has(i):
					front_built += 1
		total += cells
		built += n
		per.append(float(n) / maxi(1, cells))
	var mud_bands: Array[float] = []
	for k in 3:
		mud_bands.append(float(band_mud[k]) / maxi(1, band_cells[k]))
	block_stats = {"block_cells": total, "built_cells": built, "coverage": float(built) / maxi(1, total), "blocks": per,
		"porch_cells": porch, "main_front_cells": front, "main_front_built": front_built,
		"main_front_share": float(front_built) / maxi(1, front), "band_cells": band_cells, "mud_bands": mud_bands}


## Share of the ground inside the wall (not street, wall, water or rock; outside the garden
## district) that is left unbuilt: grass, yard, garden or mud.
func leftover_fraction() -> float:
	var open := 0
	var area := 0
	for i in kind.size():
		if inside[i] != 1:
			continue
		var k := kind[i]
		if is_street_kind(k) or k in [Kind.WALL, Kind.TOWER, Kind.WATER, Kind.ROCK, Kind.WATER_GATE, Kind.MINE, Kind.GATE]:
			continue
		var w := ward_of[i]
		if w >= 0 and districts[w].type == "garden":
			continue
		area += 1
		if (k == Kind.GRASS or k == Kind.YARD or k == Kind.GARDEN or k == Kind.MUD) and not notch_cells.has(i):
			open += 1
	return float(open) / maxi(1, area)


## The land behind the street-front buildings: yards, small gardens and back alleys. With
## back_plots.enabled (off by default) also sheds, stables, workshops and outhouses facing
## the alleys and yards behind, kept only where a way leads to their door.
func _fill_back_plots() -> void:
	var rng := _rng("back_plots")
	var bcfg: Dictionary = cfg.get("back_plots", {})
	if bool(bcfg.get("enabled", false)):
		var all_types: Dictionary = bcfg.get("types", {})
		var before := buildings.size()
		var reach := flood(gate_cells(), false, true)
		for bi in _splitter.blocks.size():
			var block := _splitter.blocks[bi]
			if block.is_empty():
				continue
			var w := ward_of[block[0]]
			if w < 0:
				continue
			var dtype: String = districts[w].type
			var types: Dictionary = all_types.get(dtype, all_types.get("default", {"shed": 1}))
			_splitter.pack_back(block, bcfg, rng, func(placed: Dictionary) -> void:
				var b := _add_building(placed, w, _pick_weighted(types, rng), 1, false)
				b["back"] = true, reach)
		if buildings.size() > before:
			_drop_unreachable()
	# Gardens: some of the enclosed yard left over (yards and gardens can both be walked).
	var chance := float(bcfg.get("garden_chance", 0.5))
	var fronts := {}
	for b in buildings:
		fronts[idx(door_front(b))] = true
	var garden_only := bool(bcfg.get("gardens_in_garden_district_only", true))
	for bi in _splitter.blocks.size():
		var blk := _splitter.blocks[bi]
		if blk.is_empty() or (garden_only and district_type(ward_of[blk[0]] + 1) != "garden"):
			continue
		for comp in _splitter.components(blk, Kind.YARD):
			if comp.size() < 4 or comp.size() > int(bcfg.get("garden_max", 60)) or rng.randf() >= chance:
				continue
			for i in comp:
				if not fronts.has(i) and not _next_to_street(i):
					kind[i] = Kind.GARDEN


func _next_to_street(i: int) -> bool:
	if _on_border(i):
		return true
	var w := size.x
	for qi in [i - 1, i + 1, i - w, i + w]:
		if is_street_kind(kind[qi]):
			return true
	return false


## Flood fill over walkable street cells from `starts`; steps of one level are ramps.
## `yards`: also across open yards and gardens (the way to a back building's door).
func flood(starts: Array[int], main_only: bool, yards: bool = false) -> PackedByteArray:
	var seen := PackedByteArray()
	seen.resize(kind.size())
	seen.fill(0)
	var queue: Array[int] = []
	for s in starts:
		if seen[s] == 0:
			seen[s] = 1
			queue.append(s)
	var lut := _kind_lut(main_only, yards)
	var w := size.x
	var head := 0
	while head < queue.size():
		var i := queue[head]
		head += 1
		if _on_border(i):
			continue
		var hi := int(height[i])
		for qi in [i - 1, i + 1, i - w, i + w]:
			if seen[qi] == 1 or lut[kind[qi]] == 0 or absi(int(height[qi]) - hi) > 1:
				continue
			seen[qi] = 1
			queue.append(qi)
	return seen


## 1 per Kind that is walkable street (or main street only; or street, yard and garden).
static func _kind_lut(main_only: bool, yards: bool = false) -> PackedByteArray:
	var lut := PackedByteArray()
	lut.resize(KIND_NAMES.size())
	for k in KIND_NAMES.size():
		lut[k] = 1 if (is_main_kind(k) if main_only else is_street_kind(k)) else 0
		if yards and (k == Kind.YARD or k == Kind.GARDEN or k == Kind.MUD or k == Kind.PORCH):
			lut[k] = 1
	return lut


func gate_cells(main_gate_only: bool = false) -> Array[int]:
	var out: Array[int] = []
	for g in gates:
		if g.type == "castle_gate" or (main_gate_only and not bool(g.main)):
			continue
		for j in g.members:
			out.append(int(j))
	return out


func door_front(b: Dictionary) -> Vector2i:
	return Vector2i(b.door) + FACINGS[b.facing]


## The street cell where one turns in to a building's door: before the door itself, or before the front yard that lies between (layout version 9).
func street_front(b: Dictionary) -> Vector2i:
	var c := door_front(b)
	for k in 12:
		if BuildingShape.layout_version < NEW_LOTS or not has(c) or kind[idx(c)] != Kind.PORCH:
			break
		c += FACINGS[b.facing]
	return c


func _drop_unreachable() -> void:
	var reach := flood(gate_cells(), false, true)
	var keep: Array[Dictionary] = []
	for b in buildings:
		var f := door_front(b)
		if b.type == "castle" or (has(f) and reach[idx(f)] == 1):
			keep.append(b)
			continue
		if open_city and not (b.type == "house" and BuildingShape.layout_version >= NEW_LOTS):  # (one home fewer is no loss: there are more than the city needs)
			problems.append("%s unreachable" % b.type)  # (open cities place exactly what they need: a drop is a problem)
		var r: Rect2i = b.rect
		for y in range(r.position.y, r.end.y):
			for x in range(r.position.x, r.end.x):
				kind[idx(Vector2i(x, y))] = Kind.YARD
				occupant[idx(Vector2i(x, y))] = 0
		for c: Vector2i in b.get("porch", []):
			kind[idx(c)] = Kind.YARD
	buildings = keep
	for k in buildings.size():
		buildings[k].id = k
		var r: Rect2i = buildings[k].rect
		for y in range(r.position.y, r.end.y):
			for x in range(r.position.x, r.end.x):
				occupant[idx(Vector2i(x, y))] = k + 1


func _area(b: Dictionary) -> int:
	return Rect2i(b.rect).get_area()


## Gives each district its required trades, places the landmarks and the plots for sale,
## by re-purposing the best-suited buildings that were packed in.
func _assign_required() -> void:
	var rng := _rng("required")
	var fixed := {}  # building id -> true once it has a required role
	fixed[0] = true  # the castle
	var required: Dictionary = cfg.get("required", {})
	var fallback: Dictionary = cfg.get("fallback", {})
	for dtype in required:
		for type in required[dtype]:
			var chain: Array = [dtype]
			chain.append_array(fallback.get(dtype, []))
			var done := false
			for b in buildings:
				if b.type == type and chain.has(district_type(int(b.district))) and not b.get("back", false) and not fixed.has(int(b.id)):
					fixed[int(b.id)] = true
					done = true
					break
			if done:
				continue
			if not districts.any(func(d: Dictionary) -> bool: return d.type == dtype) and dtype in ["docks", "mine"]:
				continue
			for dt in chain:
				var b := _best_building(dt, fixed, type == "fighting_pit" or type == "temple", type)
				if not b.is_empty():
					_retype(b, type, false)
					fixed[int(b.id)] = true
					done = true
					break
			if not done:
				problems.append("no %s in the %s" % [type, dtype])
	for type in cfg.get("landmarks", {}):
		var chain: Array = cfg.landmarks[type]
		var done := false
		for b in buildings:  # placed on a big enough lot by _place_lots
			if b.type == type and chain.has(district_type(int(b.district))) and not fixed.has(int(b.id)):
				_retype(b, type, true)
				fixed[int(b.id)] = true
				done = true
				break
		for dt in chain:
			if done:
				break
			var b := _best_building(dt, fixed, true, type)
			if not b.is_empty():
				_retype(b, type, true)
				fixed[int(b.id)] = true
				done = true
				break
		if not done:
			problems.append("no %s" % type)
	# By the main gate (the public Stables): the nearest street-front building to it.
	var main_gate := {}
	for g in gates:
		if bool(g.main) and g.type != "castle_gate":
			main_gate = g
			break
	for type in cfg.get("by_main_gate", []):
		var b := {} if main_gate.is_empty() else _nearest_building(Vector2i(main_gate.cell), fixed, int(cfg.get("by_main_gate_min_area", 16)), String(type))
		if b.is_empty():
			problems.append("no %s by the main gate" % type)
			continue
		_retype(b, String(type), false)
		fixed[int(b.id)] = true
	# Plots for sale: empty lots, mostly in the garden district.
	var fs := _vr("for_sale", [3, 5])
	var want := rng.randi_range(fs.x, fs.y)
	var others := rng.randi_range(0, mini(2, want - 2))
	var chains: Array = []
	for k in want:
		chains.append(["residential", "guilds", "garden", "market"] if k < others else ["garden", "residential", "guilds"])
	for chain in chains:
		for dt in chain:
			var b := _best_building(dt, fixed, true)
			if not b.is_empty():
				_retype(b, "plot_for_sale", false)
				b.stories = 0
				var r: Rect2i = b.rect
				for y in range(r.position.y, r.end.y):
					for x in range(r.position.x, r.end.x):
						kind[idx(Vector2i(x, y))] = Kind.YARD
				fixed[int(b.id)] = true
				break


func _best_building(dtype: String, fixed: Dictionary, biggest: bool, type: String = "") -> Dictionary:
	var best := {}
	var best_score := -INF
	for b in buildings:
		if fixed.has(int(b.id)) or district_type(int(b.district)) != dtype or b.get("back", false) or b.type == "farmhouse" or b.type == "barn":
			continue
		if type != "" and not fits_footprint(b, type):
			continue
		var score := float(_area(b)) if biggest else -absf(_area(b) - 30.0)
		score -= float(b.id) * 1e-4
		if score > best_score:
			best_score = score
			best = b
	return best


## The free street-front building (of at least `min_area` cells, not in the castle or the
## farmland) whose door is nearest `c`.
func _nearest_building(c: Vector2i, fixed: Dictionary, min_area: int, type: String = "") -> Dictionary:
	var best := {}
	var best_d := INF
	for b in buildings:
		var dt := district_type(int(b.district))
		if fixed.has(int(b.id)) or b.get("back", false) or _area(b) < min_area or dt == "castle" or dt == "farmland" or b.type == "farmhouse" or b.type == "barn":
			continue
		if type != "" and not fits_footprint(b, type):
			continue
		var d := Vector2(door_front(b)).distance_squared_to(Vector2(c)) + float(b.id) * 1e-4
		if d < best_d:
			best_d = d
			best = b
	return best


func _retype(b: Dictionary, type: String, landmark: bool) -> void:
	b.type = type
	b.landmark = landmark
	b.open_at_night = bool(_types.get(type, {}).get("open_at_night", false))


## The cells before a building's street door where nothing may stand up: the way in, and what lies between the door and the camera, which looks
## along (-1, -1): a thing one row further out hides what is one cell further to its left.
func door_way(b: Dictionary) -> Array[Vector2i]:
	return way_to_door(door_front(b), FACINGS[b.facing])


static func way_to_door(front: Vector2i, out: Vector2i) -> Array[Vector2i]:
	var cells: Array[Vector2i] = [front, front + out]
	if out.x + out.y > 0:
		var view := Vector2i(out.y, out.x)
		cells.append_array([front + view, front + out + view, front + out + view * 2])
	return cells


func _place_hitching_posts() -> void:
	var spacing := float(cfg.get("hitching", {}).get("spacing", 6))
	var fronts := {}
	var shops: Array = BuildingKit.cfg().get("shop_types", [])
	for b in buildings:
		for q in door_way(b):
			if has(q):
				fronts[idx(q)] = true
		if shops.has(b.type):
			var w: Vector2i = FACINGS[b.facing]
			for q: Vector2i in [door_front(b), door_front(b) + Vector2i(-w.y, w.x), door_front(b) - Vector2i(-w.y, w.x)]:
				if has(q):
					shop_fronts[idx(q)] = true
	fronts.merge(shop_fronts)
	var posts: Array[Vector2i] = []
	var ok := func(q: Vector2i) -> bool:
		if not has(q):
			return false
		var qi := idx(q)
		if (kind[qi] != Kind.MAIN and not (open_city and kind[qi] == Kind.PLAZA and island[qi] == 0)) or fronts.has(qi) or ramp[qi] == 1:
			return false  # (open cities: the square's rim takes posts too: the trades front it)
		var curb := false
		for d in DIRS:
			var r := q + d
			if not has(r):
				continue
			var k := kind[idx(r)]
			if k == Kind.SIDE or k == Kind.ALLEY or k == Kind.DOCK:
				return false
			if k == Kind.YARD or k == Kind.BUILDING or k == Kind.WALL or k == Kind.GRASS or k == Kind.WATER or (open_city and k == Kind.GARDEN):
				curb = true
		if not curb:
			return false
		for p in posts:
			if absi(p.x - q.x) <= 2 and absi(p.y - q.y) <= 2:
				return false
		return true
	var near: Array[Vector2i] = []
	for dy in range(-3, 4):
		for dx in range(-3, 4):
			near.append(Vector2i(dx, dy))
	near.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return a.length_squared() < b.length_squared() or (a.length_squared() == b.length_squared() and (a.y < b.y or (a.y == b.y and a.x < b.x))))
	for i in kind.size():
		if kind[i] != Kind.MAIN:
			continue
		var c := cell(i)
		var mouth := false
		for d in DIRS:
			var q := c + d
			if has(q) and (kind[idx(q)] == Kind.SIDE or kind[idx(q)] == Kind.ALLEY):
				mouth = true
		if not mouth:
			continue
		if posts.any(func(p: Vector2i) -> bool: return Vector2(p).distance_to(Vector2(c)) < spacing):
			continue
		for o in near:
			if ok.call(c + o):
				posts.append(c + o)
				hitching_posts.append({"cell": c + o, "reason": "junction"})
				break
	for b in buildings:
		var f := street_front(b)
		if not has(f) or (kind[idx(f)] != Kind.MAIN and not (open_city and kind[idx(f)] == Kind.PLAZA)):
			continue
		var v: Vector2i = FACINGS[b.facing]
		var lat := Vector2i(-v.y, v.x)
		for q in [f + lat, f - lat, f + lat * 2, f - lat * 2]:
			if ok.call(q):
				posts.append(q)
				hitching_posts.append({"cell": q, "reason": "door"})
				break


## Farmland outside the wall: farmsteads (a farmhouse and a barn) and strip fields along
## the roads leading out of the gates.
func _place_farms() -> void:
	var paths: Array = []
	for st in streets:
		if st.get("to", "") == "market":
			paths.append(st.path)
	var min_wall := int(tcfg.get("field_min_dist", 14))
	_road_farms(paths, func(i: int) -> bool: return inside[i] == 0 and dist_wall[i] >= min_wall,
		_vr("fields", [12, 20]), _vr("farmsteads", [1, 2]))


## Strip fields (and farmsteads, `farmsteads` per road) along `paths` wherever `region_ok`.
func _road_farms(paths: Array, region_ok: Callable, count_r: Vector2i, farmsteads: Vector2i) -> void:
	var rng := _rng("farms")
	var crops: Array = cfg.get("crops", ["wheat", "corn", "vegetables"])
	var lr := _vr("field_len", [14, 24])
	var dr := _vr("field_depth", [6, 10])
	var rows_r := _vr("field_rows", [1, 3])
	var want := rng.randi_range(count_r.x, count_r.y)
	var ward := districts.size()
	districts.append({"id": ward + 1, "type": "farmland", "smelly": false, "inside": false, "cells": 0, "centroid": centre, "_cells": PackedInt32Array()})
	var crop_i := rng.randi() % crops.size()
	# Farmsteads first, then the fields round them.
	for pi in paths.size():
		var path: Array[Vector2i] = paths[pi]
		var steads := rng.randi_range(farmsteads.x, farmsteads.y)
		var j := 3 + rng.randi_range(0, 5)
		while j < path.size() - 3 and steads > 0:
			var p := path[j]
			if bool(region_ok.call(idx(p))):
				var dv := path[j + 3] - path[j - 3]
				var u := Vector2i(1, 0) if absi(dv.x) >= absi(dv.y) else Vector2i(0, 1)
				var sides: Array[Vector2i] = [Vector2i(-u.y, u.x), Vector2i(u.y, -u.x)]
				if rng.randf() < 0.5:
					sides.reverse()
				for side in sides:
					if _farmstead(p, u, side, ward, region_ok, rng):
						steads -= 1
						j += 18
						break
			j += 3
	for pi in paths.size():
		var path: Array[Vector2i] = paths[pi]
		var j := 3
		while j < path.size() - 3 and fields.size() < want:
			var p := path[j]
			if not bool(region_ok.call(idx(p))):
				j += 2
				continue
			var dv := path[j + 3] - path[j - 3]
			var u := Vector2i(1, 0) if absi(dv.x) >= absi(dv.y) else Vector2i(0, 1)
			var step := lr.x
			for side in [Vector2i(-u.y, u.x), Vector2i(u.y, -u.x)]:
				var length := rng.randi_range(lr.x, lr.y)
				var depth := rng.randi_range(dr.x, dr.y)
				var rows := rng.randi_range(rows_r.x, rows_r.y)
				if BuildingShape.layout_version >= NEW_LOTS:  # (big and nearly square; owner, 28 December)
					var got := _broad_field(p, u, side, length, roundi(length * rng.randf_range(0.8, 1.1)), region_ok)
					if got.has_area() and fields.size() < want:
						_sow(got, String(crops[crop_i % crops.size()]), ward, pi)
						crop_i += 1
						step = maxi(step, absi((got.size * u).x + (got.size * u).y))
					continue
				for row in rows:
					var placed := false
					for attempt in [[length, 0], [length, length / 3], [length, -length / 3], [length * 2 / 3, 0], [length / 2, length / 3], [length / 2, -length / 3]]:
						var r := _strip(p, u, side, int(attempt[0]), depth, row, int(attempt[1]))
						if _field_ok(r, region_ok):
							for y in range(r.position.y, r.end.y):
								for x in range(r.position.x, r.end.x):
									kind[idx(Vector2i(x, y))] = Kind.FIELD
									district[idx(Vector2i(x, y))] = ward + 1
							fields.append({"rect": r, "crop": String(crops[crop_i % crops.size()]), "road": pi})
							crop_i += 1 if rng.randf() < 0.7 else 2
							placed = true
							step = maxi(step, int(attempt[0]))
							break
					if not placed:
						break
			j += step + 2


## A field of a new town at one end of its street: the largest square that fits, from 18 cells down to 9.
func _town_field(end: int, side: int, v0: int, mw: int, along: int, vertical: bool, crop: String) -> void:
	for wide in range(18, 8, -1):
		for off in [1, 3, 5]:
			var u1: int = off if end == 0 else along - off - wide
			var vs: int = v0 + mw / 2 + 2 if side > 0 else v0 - mw / 2 - 1 - wide
			var r := Rect2i(_uv(u1, vs, vertical), Vector2i(wide, wide))
			if _field_ok(r, func(_i: int) -> bool: return true):
				for y in range(r.position.y, r.end.y):
					for x in range(r.position.x, r.end.x):
						kind[idx(Vector2i(x, y))] = Kind.FIELD
				fields.append({"rect": r, "crop": crop})
				return


## The largest nearly square field that fits beside the road at `p`: as wanted, else moved along the road, else smaller, down to 9 cells.
func _broad_field(p: Vector2i, u: Vector2i, side: Vector2i, length: int, depth: int, region_ok: Callable) -> Rect2i:
	for part: float in [1.0, 0.85, 0.7, 0.55]:
		var l := roundi(length * part)
		var d := roundi(depth * part)
		if mini(l, d) < 9:
			break
		for shift: int in [0, l / 4, -l / 4, l / 2, -l / 2]:
			var r := _strip(p, u, side, l, d, 0, shift)
			if _field_ok(r, region_ok):
				return r
	return Rect2i()


## May a farmhouse stand here: `out` cells from the green, and far from the other farms?
func _far_out(c: Vector2i, gc: Vector2i, out: Vector2i) -> bool:
	var d := Vector2(c - gc).length()
	return d >= out.x and d <= out.y and not buildings.any(func(b: Dictionary) -> bool: return b.type == "farmhouse" and Vector2(Rect2i(b.rect).get_center() - c).length() < 30.0)


## A windmill beside each road into a new village (owner, 28 December), out where the fields are, with room for a wheat field next to it
## (_ring_of_fields sows it first). A village whose roads leave no room for one has its windmill elsewhere.
func _mill_places(gc: Vector2i) -> void:
	for st in streets.slice(0, gates.size()):  # (the lanes in; a pier's comes after them)
		for least: float in [5.0, 3.0]:
			if _mill_by(st.path, gc, least):
				break
	if mills.is_empty():
		var all: Array[Vector2i] = []
		for y in range(3, size.y - 3, 3):
			for x in range(3, size.x - 3, 3):
				all.append(Vector2i(x, y))
		for least: float in [5.0, 1.0]:
			if mills.is_empty():
				_mill_by(all, gc, least)


func _mill_by(path: Array, gc: Vector2i, least: float) -> bool:
	var found: Array[Dictionary] = []
	var half := TownDressing.MILL / 2
	for k in range(0, path.size(), 2):
		for way in 8:  # (the second four for a road that runs aslant)
			var d := DIRS[way % 4]
			var r := Rect2i((path[k] as Vector2i) + d * (half.x + 4 + way / 4 * 4) - half, TownDressing.MILL)
			var far := Vector2(r.get_center() - gc).length()
			if far < 18.0 or not _open_rect(r.grow(1)) or mills.any(func(q: Rect2i) -> bool: return TownDressing._apart(q, r) < 14.0):
				continue
			var house := INF
			for b in buildings:
				house = minf(house, TownDressing._apart(r, b.rect))
			if house >= least:
				found.append({"rect": r, "score": absf(far - 34.0) + absf(minf(house, 8.0) - 8.0), "n": found.size()})
	found.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.score < b.score or a.score == b.score and a.n < b.n)
	for wide: int in [14, 10, 0]:  # (the wheat beside it)
		for f in found:
			if wide == 0 or _field_by(f.rect, wide).has_area():
				mills.append(f.rect)
				return true
	return false


## Open grass on one level inside the site?
func _open_rect(r: Rect2i) -> bool:
	if r.position.x < 1 or r.position.y < 1 or r.end.x >= size.x or r.end.y >= size.y or not _flat_rect(r, height[idx(r.position)]):
		return false
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			if kind[idx(Vector2i(x, y))] != Kind.GRASS:
				return false
	return true


## A square field with sides of `wide` beside the windmill at `m`, clear of roads, houses, fields and the other mills; no area if none fits.
func _field_by(m: Rect2i, wide: int) -> Rect2i:
	for d in DIRS:
		for slide: int in [0, -4, 4, -7, 7]:
			var c := m.get_center() + d * (m.size.x / 2 + 3) + Vector2i(absi(d.y), absi(d.x)) * slide
			var r := Rect2i(c - Vector2i(wide / 2, wide / 2) + d * (wide / 2), Vector2i(wide, wide))
			if d.x < 0 or d.y < 0:
				r.position += Vector2i(maxi(0, -d.x), maxi(0, -d.y)) * (1 - wide % 2)
			if r.grow(2).intersects(m) or not _open_rect(r.grow(2)) or not _field_ok(r, func(_i: int) -> bool: return true):
				continue
			if mills.any(func(q: Rect2i) -> bool: return q != m and q.grow(2).intersects(r)) or buildings.any(func(b: Dictionary) -> bool: return Rect2i(b.rect).grow(3).intersects(r)):
				continue
			return r
	return Rect2i()


## A new village lies in the midst of its fields (owner, 28 December): nearly square ones side by side, wherever its
## lanes, houses and yards leave room, with trodden trails in the strips of grass between them. The large ones first, those nearest to the green first.
func _ring_of_fields(gc: Vector2i) -> void:
	var rng := _rng("farms")
	var crops: Array = cfg.get("crops", ["wheat", "corn", "vegetables"])
	var from := float(tcfg.get("fields_from", 20))
	var ward := districts.size()
	districts.append({"id": ward + 1, "type": "farmland", "smelly": false, "inside": false, "cells": 0, "centroid": centre, "_cells": PackedInt32Array()})
	for m in mills:  # (the wheat beside each windmill first)
		for side: int in [18, 16, 14, 12, 10]:
			var r := _field_by(m, side)
			if r.has_area():
				_sow(r, "wheat", ward, -1)
				break
	var shut := PackedByteArray()  # where none may lie
	shut.resize(kind.size())
	for i in kind.size():
		var c := cell(i)
		if c.x < 1 or c.y < 1 or c.x >= size.x - 1 or c.y >= size.y - 1:
			shut[i] = 1
		if kind[i] == Kind.GRASS:
			continue
		var by := 3 if kind[i] == Kind.BUILDING or kind[i] == Kind.FIELD else 1
		for y in range(maxi(0, c.y - by), mini(size.y, c.y + by + 1)):
			for x in range(maxi(0, c.x - by), mini(size.x, c.x + by + 1)):
				shut[y * size.x + x] = 1
	for m in mills:
		for y in range(m.position.y - 2, m.end.y + 2):
			for x in range(m.position.x - 2, m.end.x + 2):
				shut[y * size.x + x] = 1
	var anchors: Array[Vector2i] = []
	for y in range(1, size.y - 1, 2):
		for x in range(1, size.x - 1, 2):
			anchors.append(Vector2i(x, y))
	var crop := rng.randi() % crops.size()
	for wide: Vector2i in [Vector2i(16, 20), Vector2i(12, 15), Vector2i(9, 11)]:
		var many := 0
		while many < 40:
			many += 1
			var want := Vector2i(rng.randi_range(wide.x, wide.y), rng.randi_range(wide.x, wide.y))
			var sum := PackedInt32Array()  # shut cells left of and above each corner
			sum.resize((size.x + 1) * (size.y + 1))
			for y in size.y:
				var row := 0
				for x in size.x:
					row += shut[y * size.x + x]
					sum[(y + 1) * (size.x + 1) + x + 1] = sum[y * (size.x + 1) + x + 1] + row
			var best := INF
			var got := Rect2i()
			for a in anchors:
				var e := a + want
				if e.x > size.x or e.y > size.y:
					continue
				if sum[e.y * (size.x + 1) + e.x] - sum[a.y * (size.x + 1) + e.x] - sum[e.y * (size.x + 1) + a.x] + sum[a.y * (size.x + 1) + a.x] > 0:
					continue
				var near := Vector2(gc.clamp(a, e - Vector2i.ONE) - gc).length()
				if near >= from and near < best and _field_ok(Rect2i(a, want), func(_i: int) -> bool: return true):
					best = near
					got = Rect2i(a, want)
			if best == INF:
				if want == Vector2i(wide.x, wide.x):
					break
				if many % 3 != 0:
					continue
				break
			var beside := {}
			for f in fields:
				if Rect2i(f.rect).grow(3).intersects(got):
					beside[f.crop] = int(beside.get(f.crop, 0)) + 1
			var least := crop
			for k in crops.size():  # (not the same as next to it, where that can be)
				if int(beside.get(String(crops[(crop + k) % crops.size()]), 0)) < int(beside.get(String(crops[least % crops.size()]), 0)):
					least = crop + k
			_sow(got, String(crops[least % crops.size()]), ward, -1)
			crop += 1
			var g := got.grow(3).intersection(Rect2i(Vector2i.ZERO, size))
			for y in range(g.position.y, g.end.y):
				for x in range(g.position.x, g.end.x):
					shut[y * size.x + x] = 1


## The trails on which the villagers walk out to their fields: from the lanes to each of them, one cell wide, in the middle of the strips between
## the fields, and each goes on from those that are there already.
func _field_trails(gc: Vector2i) -> void:
	var grid := AStarGrid2D.new()
	grid.region = Rect2i(Vector2i.ZERO, size)
	grid.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_NEVER
	grid.default_compute_heuristic = AStarGrid2D.HEURISTIC_MANHATTAN
	grid.default_estimate_heuristic = AStarGrid2D.HEURISTIC_MANHATTAN
	grid.update()
	var net: Array[Vector2i] = []
	for i in kind.size():
		var c := cell(i)
		var k := kind[i]
		if k == Kind.SIDE or k == Kind.PLAZA:
			net.append(c)
		elif k != Kind.GRASS or c.x < 1 or c.y < 1 or c.x >= size.x - 1 or c.y >= size.y - 1:
			grid.set_point_solid(c)
			continue
		else:
			for d: Vector2i in [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN, Vector2i(1, 1), Vector2i(-1, -1), Vector2i(1, -1), Vector2i(-1, 1)]:
				if has(c + d) and not kind[idx(c + d)] in [Kind.GRASS, Kind.SIDE, Kind.PLAZA]:
					grid.set_point_weight_scale(c, 4.0)
					break
	var order: Array[Rect2i] = []
	for f in fields:
		order.append(f.rect)
	for m in mills:
		order.append(m)
		grid.fill_solid_region(m)
	order.sort_custom(func(a: Rect2i, b: Rect2i) -> bool: return a.get_center().distance_squared_to(gc) < b.get_center().distance_squared_to(gc))
	for rect in order:
		var mid := rect.get_center()
		var ends: Array[Vector2i] = [Vector2i(mid.x, rect.position.y - 1), Vector2i(mid.x, rect.end.y), Vector2i(rect.position.x - 1, mid.y), Vector2i(rect.end.x, mid.y)]
		var from := Vector2i.ZERO
		var to := Vector2i.ZERO
		var best := 1 << 30
		for e in ends:
			if not has(e) or grid.is_point_solid(e):
				continue
			for n in net:
				var d := absi(n.x - e.x) + absi(n.y - e.y)
				if d < best:
					best = d
					from = e
					to = n
		if best == 1 << 30:
			continue
		for c in grid.get_id_path(from, to):
			if kind[idx(c)] != Kind.GRASS:
				if kind[idx(c)] == Kind.ALLEY or kind[idx(c)] == Kind.SIDE or kind[idx(c)] == Kind.PLAZA:
					break  # (it has met another)
				continue
			kind[idx(c)] = Kind.ALLEY
			grid.set_point_weight_scale(c, 0.5)
			net.append(c)


func _sow(r: Rect2i, crop: String, ward: int, road: int) -> void:
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			kind[idx(Vector2i(x, y))] = Kind.FIELD
			district[idx(Vector2i(x, y))] = ward + 1
	fields.append({"rect": r, "crop": crop, "road": road})


## The field beside the road at `p`: `length` along it (axis `u`), `depth` away from it on
## `side`, in row `row` counting from the road (a one-cell verge between rows and the road).
func _strip(p: Vector2i, u: Vector2i, side: Vector2i, length: int, depth: int, row: int, shift: int) -> Rect2i:
	var e := p
	var k := 0
	while k < 8 and has(e) and is_street_kind(kind[idx(e)]):
		e += side
		k += 1
	var near := e + side * (1 + row * (depth + 1))
	var a := near - u * (length / 2) + u * shift
	var b := a + u * (length - 1) + side * (depth - 1)
	return Rect2i(Vector2i(mini(a.x, b.x), mini(a.y, b.y)), Vector2i(absi(b.x - a.x) + 1, absi(b.y - a.y) + 1))


## A farmstead by the road at `p`: a farmhouse and a barn side by side, set back from the
## road behind a strip of farmyard, with a drive out to the road.
## A farm at the road: farmhouse and barn side by side. With the new view they are finished buildings (S6-108; the owner, 1 January 2027: "Do both"), taken in
## turn so that neighbours differ, far enough apart for the wagon. --farmsets=0: as before, from the kit.
static var farm_sets := -1


static func farms_of_sets() -> bool:
	if farm_sets < 0:
		farm_sets = int(not "--farmsets=0" in OS.get_cmdline_user_args())
	return farm_sets == 1 and BuildingShape.layout_version >= NEW_LOTS and SetCatalogue.in_towns()


func _farmstead(p: Vector2i, u: Vector2i, side: Vector2i, ward: int, region_ok: Callable, rng: RandomNumberGenerator) -> bool:
	var e := p
	var k := 0
	while k < 8 and has(e) and is_street_kind(kind[idx(e)]):
		e += side
		k += 1
	if k == 0 or k >= 8:
		return false
	var hw := rng.randi_range(6, 7)
	var bw := 7
	var depth := 5
	if BuildingShape.layout_version >= NEW_LOTS:  # (house and barn side by side, as deep as the deeper of the two)
		hw = _size_of("farmhouse")[0].x
		bw = _size_of("barn")[0].x
		depth = maxi(_size_of("farmhouse")[1].x, _size_of("barn")[1].x)
	var f := DIRS.find(-side)
	if farms_of_sets():
		var roll := rng.randf()
		for h in SetCatalogue.choices("farmhouse", DIR_NAMES[f], e, _sets_used, roll, "desert" if site.desert else ""):
			for b in SetCatalogue.choices("barn", DIR_NAMES[f], e, _sets_used, roll, "desert" if site.desert else ""):
				if _farm_at(e, u, side, f, ward, region_ok, [SetCatalogue.rect_for(h, "S"), h], [SetCatalogue.rect_for(b, "S"), b]):
					return true
		return false
	return _farm_at(e, u, side, f, ward, region_ok, [Vector2i(hw, depth), ""], [Vector2i(bw, depth), ""])


## house, barn: [frontage and depth, the finished building or ""].
func _farm_at(e: Vector2i, u: Vector2i, side: Vector2i, f: int, ward: int, region_ok: Callable, house_of: Array, barn_of: Array) -> bool:
	var hw: int = house_of[0].x
	var bw: int = barn_of[0].x
	var gap := 2 if barn_of[1] == "" else 8 if barn_of[1] in BarnWagon.SETS else 4  # (finished ones: no roof reaches into another, and the wagon stands free)
	var total := hw + gap + bw
	for o in range(1, 7):
		var a := e + side * o - u * (total / 2)
		var house := _rect_of(a, a + u * (hw - 1) + side * (int(house_of[0].y) - 1))
		var barn := _rect_of(a + u * (hw + gap), a + u * (total - 1) + side * (int(barn_of[0].y) - 1))
		if not _field_ok(house, region_ok) or not _field_ok(barn, region_ok):
			continue
		var lvl := height[idx(a)]
		var yard: Array[int] = []
		var ok := true
		for t in total:
			var c := a - side + u * t
			if not has(c) or kind[idx(c)] != Kind.GRASS or height[idx(c)] != lvl:
				ok = false
				break
			yard.append(idx(c))
		if not ok:
			continue
		# The drive, from the middle of the farmyard straight to the road.
		var drive: Array[int] = []
		var c := a - side + u * (total / 2) - side
		var reached := false
		for t in 8:
			if not has(c):
				break
			var kc := kind[idx(c)]
			if is_street_kind(kc):
				reached = absi(int(height[idx(c)]) - int(lvl)) <= 1
				break
			if kc != Kind.GRASS or height[idx(c)] != lvl:
				break
			drive.append(idx(c))
			c -= side
		if not reached:
			continue
		for i in yard:
			kind[i] = Kind.YARD
			district[i] = ward + 1
		for i in drive:
			kind[i] = Kind.SIDE
		for one: Array in [[house, a + u * (hw / 2), "farmhouse", 2, house_of[1]], [barn, a + u * (hw + gap + bw / 2), "barn", 1, barn_of[1]]]:
			var placed := {"rect": one[0], "door": one[1], "facing": f}
			if one[4] != "":
				placed["set"] = one[4]
				placed["door"] = SetCatalogue.door_at(one[4], DIR_NAMES[f], one[0])
			_add_building(placed, ward, one[2], one[3], false)
		return true
	return false


func _rect_of(a: Vector2i, b: Vector2i) -> Rect2i:
	return Rect2i(Vector2i(mini(a.x, b.x), mini(a.y, b.y)), Vector2i(absi(b.x - a.x) + 1, absi(b.y - a.y) + 1))


func _field_ok(r: Rect2i, region_ok: Callable) -> bool:
	if r.position.x < 1 or r.position.y < 1 or r.end.x >= size.x - 1 or r.end.y >= size.y - 1:
		return false
	var lvl := height[idx(r.position)]
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			var i := y * size.x + x
			if kind[i] != Kind.GRASS or height[i] != lvl or not bool(region_ok.call(i)):
				return false
	var g := r.grow(1)
	for y in range(g.position.y, g.end.y):
		for x in range(g.position.x, g.end.x):
			var k := kind[y * size.x + x]
			if k == Kind.FIELD or k == Kind.BUILDING:
				return false
	return true


# --- village -------------------------------------------------------------------------------

## A village by water gets a small pier (docs/plans/docks.md) from the shore nearest its green, and a lane to it.
func _village_pier(net: StreetNetwork, gc: Vector2i) -> void:
	var wf := SettlementWaterfront.new(self)
	var pc := wf.pier_cfg("village")
	if not wf.piers_on() or pc.is_empty():
		return
	var reach := float(pc.get("reach", 30))
	var cands: Array = []
	for i in kind.size():
		if (kind[i] != Kind.GRASS and kind[i] != Kind.SIDE) or _on_border(i):
			continue
		var c := cell(i)
		var dd := Vector2(c).distance_to(Vector2(gc))
		if dd > reach:
			continue
		for f in 4:
			var q: Vector2i = c + DIRS[f]
			if has(q) and kind[idx(q)] == Kind.WATER:
				cands.append([dd, i])
				break
	if cands.is_empty():
		return
	cands.sort()
	var st: Array[int] = []
	for k in mini(48, cands.size()):
		st.append(int(cands[k][1]))
	var pier := wf.build_pier(st, pc, _rng("pier"))
	if pier.is_empty():
		return
	var path := net.route(pier.start, gc)
	if path.is_empty():
		problems.append("no lane to the pier")
		return
	net.paint(path, Kind.SIDE, 2)
	streets.append({"class": "side", "path": path, "to": "pier"})


func _run_village() -> void:
	var rng := _rng("anchors")
	_build_flat_tables()
	centre = Vector2(size) * 0.5
	radius = float(tcfg.get("home_radius", 20))
	var gs := _vr("green", [12, 9])
	var best := INF
	var green := Rect2i()
	for y in range(int(centre.y) - 14, int(centre.y) + 15):
		for x in range(int(centre.x) - 14, int(centre.x) + 15):
			var r := Rect2i(Vector2i(x, y) - gs / 2, gs)
			var lvl := int(height[idx(Vector2i(x, y))])
			if not _flat_rect(r.grow(1), lvl):
				continue
			var d := Vector2(x, y).distance_to(centre) + rng.randf() * 2.0
			if d < best:
				best = d
				green = r
	if best == INF:
		problems.append("no room for the green")
		green = Rect2i(Vector2i(centre) - gs / 2, gs)
	market_rect = green
	_paint_plaza(green, "green")
	var gc := _rect_centre(green)
	landmarks.append({"type": "well", "rect": Rect2i(gc - Vector2i(1, 1), Vector2i(2, 2))})
	# Lanes out to the edges (where the world's roads would join).
	var srng := _rng("streets")
	var net := StreetNetwork.new(self, srng.randi(), cfg.get("street_cost", {}))
	var er := _vr("entries", [2, 3])
	var entries := _entry_points(srng.randi_range(er.x, er.y), srng, float(mini(size.x, size.y)) * 0.38)
	var lane_w := int(tcfg.get("lane_width", 3))
	for e in entries:
		var path := net.route(e, gc)
		if path.is_empty():
			problems.append("no lane from %s" % e)
			continue
		net.paint(path, Kind.SIDE, lane_w)
		streets.append({"class": "side", "path": path, "to": "green"})
		var members: Array[int] = []
		for dy in range(-1, 2):
			for dx in range(-1, 2):
				var q := e + Vector2i(dx, dy)
				if has(q) and is_street_kind(kind[idx(q)]):
					members.append(idx(q))
		gates.append({"cell": e, "cells": members.size(), "main": gates.is_empty(), "members": members, "type": "entry"})
	_village_pier(net, gc)
	_compute_ramps()
	# The tavern and farmhouses round the green.
	districts.append({"id": 1, "type": "village", "smelly": false, "inside": false, "cells": 0, "centroid": Vector2(gc), "_cells": PackedInt32Array()})
	var block := PackedInt32Array()
	for i in kind.size():
		if kind[i] == Kind.GRASS and Vector2(cell(i)).distance_to(Vector2(gc)) <= radius:
			kind[i] = Kind.YARD
			_splitter.block_of[i] = 0
			block.append(i)
	var keys := PackedInt64Array()
	for i in block:
		var c := cell(i)
		for f in 4:
			var q := c + DIRS[f]
			if has(q) and (kind[idx(q)] == Kind.PLAZA or kind[idx(q)] == Kind.SIDE) and height[idx(q)] == height[i]:
				var d2 := int(Vector2(c).distance_squared_to(Vector2(gc)))
				keys.append((d2 * 1048576 + i) * 4 + f)
	keys.sort()
	var hr := _vr("homes", [2, 5])
	var homes := rng.randi_range(hr.x, hr.y)
	var vcfg := district_cfg("village")
	var plan: Array[String] = ["tavern"]
	# The village kind's own buildings (roadmap 14.10, tier "extra": a fishmonger, a smelter, an
	# inn, ...) come next to the tavern, on the green; their own dice, so a village without
	# extras is laid out as before.
	var extra: Array = tcfg.get("extra", [])
	for type: String in extra:
		plan.append(type)
	if tcfg.has("houses"):  # (new villages: homes too, before the farmhouses)
		var n := _vr("houses", [1, 2])  # (with the kind's own buildings: beside the tavern a village has no more)
		for k in rng.randi_range(n.x, n.y) - extra.size():
			plan.append("house")
	for k in homes:
		plan.append("farmhouse")
	var lots_rng := _rng("lots")
	var xrng := _rng("kind")
	var gap := int(vcfg.get("gap", [3, 3])[0])
	var out := _vr("farms_out", [0, 0])  # how far from the green the farmhouses of a new village stand, among the fields
	for pi in plan.size():
		var type := plan[pi]
		var r := xrng if pi >= 1 and pi <= extra.size() else lots_rng
		var dims: Dictionary = vcfg.get(type, vcfg)
		var wr := _vr("w", [6, 8], dims)
		var dr := _vr("d", [5, 7], dims)
		for key in keys:
			var f := key & 3
			var i := (key >> 2) & 1048575
			if type == "farmhouse" and out.x > 0 and not _far_out(cell(i), gc, out):
				continue
			var placed := _splitter.try_place(cell(i), f, wr, dr, r.randi_range(wr.x, wr.y), r.randi_range(dr.x, dr.y), gap) if BuildingShape.layout_version < NEW_LOTS else _place_new_lot(cell(i), f, type, r)
			if not placed.is_empty():
				_add_building(placed, 0, type, _pick_stories(vcfg.get("stories", [1]), r), false)
				break
	if BuildingShape.layout_version >= NEW_LOTS:
		for type: String in ["tavern"] + extra:
			if count_type(type) == 0:
				problems.append("no room for %s" % type)
	# Each farmhouse gets its barn: the nearest free frontage.
	var bdims: Dictionary = vcfg.get("barn", {})
	var bwr := _vr("w", [6, 7], bdims)
	var bdr := _vr("d", [4, 6], bdims)
	for b in buildings.duplicate():
		if b.type != "farmhouse":
			continue
		var bc := Vector2(Rect2i(b.rect).get_center())
		var near: Array[Vector2i] = []  # (distance, key index)
		for k in keys.size():
			var i := (keys[k] >> 2) & 1048575
			var dd := int(Vector2(cell(i)).distance_to(bc))
			if dd <= 24:
				near.append(Vector2i(dd, k))
		near.sort()
		var done := false
		for nk in near:
			var key := keys[nk.y]
			var placed := _splitter.try_place(cell((key >> 2) & 1048575), key & 3, bwr, bdr, lots_rng.randi_range(bwr.x, bwr.y), lots_rng.randi_range(bdr.x, bdr.y), 1) if BuildingShape.layout_version < NEW_LOTS else _place_new_lot(cell((key >> 2) & 1048575), key & 3, "barn", lots_rng)
			if not placed.is_empty():
				_add_building(placed, 0, "barn", 1, false)
				done = true
				break
		if not done:
			# No frontage left: the barn stands in the farmyard, its door onto the yard.
			_splitter._yard_doors = true
			var yard_keys := _splitter.frontage(block)
			var by_dist: Array[Vector2i] = []
			for k in yard_keys.size():
				if (yard_keys[k] >> 24) == 3:
					var kc := LotSplitter.key_cell(yard_keys[k])
					var dd := int(Vector2(kc[0]).distance_to(bc))
					if dd <= 14:
						by_dist.append(Vector2i(dd, k))
			by_dist.sort()
			for nk in by_dist:
				var kc := LotSplitter.key_cell(yard_keys[nk.y])
				var placed := _splitter.try_place(kc[0], kc[1], bwr, bdr, bwr.y, bdr.y, 1) if BuildingShape.layout_version < NEW_LOTS else _place_new_lot(kc[0], kc[1], "barn", lots_rng)
				if not placed.is_empty():
					_add_building(placed, 0, "barn", 1, false)
					break
			_splitter._yard_doors = false
	# Open ground near the buildings stays as farmyard; the rest goes back to grass.
	var near_bldg := PackedByteArray()
	near_bldg.resize(kind.size())
	near_bldg.fill(0)
	for b in buildings:
		var g := Rect2i(b.rect).grow(3).intersection(Rect2i(Vector2i.ZERO, size))
		for y in range(g.position.y, g.end.y):
			for x in range(g.position.x, g.end.x):
				near_bldg[y * size.x + x] = 1
	for i in block:
		if kind[i] == Kind.YARD and near_bldg[i] == 0:
			kind[i] = Kind.GRASS
	_drop_unreachable()
	_set_rect_district(green, 1)
	# A hitching post by the tavern.
	for b in buildings:
		if b.type == "tavern":
			var fr := street_front(b)
			var v: Vector2i = FACINGS[b.facing]
			for q in [fr + Vector2i(-v.y, v.x), fr - Vector2i(-v.y, v.x)]:
				if has(q) and not door_way(b).has(q) and is_street_kind(kind[idx(q)]):
					hitching_posts.append({"cell": q, "reason": "door"})
					break
	# Strip fields along the lanes, beyond the houses.
	var paths: Array = []
	for st in streets:
		paths.append(st.path)
	var reach_out := radius - 2.0
	if BuildingShape.layout_version >= NEW_LOTS:
		_mill_places(gc)
		_ring_of_fields(gc)
		_field_trails(gc)
	else:
		_road_farms(paths, func(i: int) -> bool: return Vector2(cell(i)).distance_to(Vector2(gc)) >= reach_out,
			_vr("fields", [4, 7]), Vector2i.ZERO)
	_shape_buildings()
	problems.append_array(validate())
	_splitter = null


# --- towns (docs/plans/towns_and_roads.md) -------------------------------------------------------

## (u, v) in the town's frame (u along the road, v across it) to a layout cell.
static func _uv(u: int, v: int, vertical: bool) -> Vector2i:
	return Vector2i(v, u) if vertical else Vector2i(u, v)


func _paint_street_cell(c: Vector2i, k: int) -> void:
	if not has(c):
		return
	var i := idx(c)
	if kind[i] == Kind.GRASS or kind[i] == Kind.MAIN or kind[i] == Kind.SIDE or kind[i] == Kind.PLAZA:
		kind[i] = k
	elif k == Kind.MAIN or k == Kind.PLAZA:
		if kind[i] == Kind.WATER:
			kind[i] = Kind.BRIDGE  # (a causeway over a pond on the road)
		elif kind[i] != Kind.BRIDGE and kind[i] != Kind.GATE and kind[i] != Kind.DOCK:
			# (a pier's landing row lies on the shore street: walkable deck, kept)
			problems.append("street blocked at %s" % c)


## Paints a street of `width` from site point `a` to `b` (u, v floats) with a round brush; returns the cells of its centre line.
func _town_street(a: Vector2, b: Vector2, width: float, vertical: bool, k: int) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	var n := maxi(1, ceili(a.distance_to(b)))
	var r := width * 0.5
	var ri := ceili(r)
	for step in n + 1:
		var p := a.lerp(b, float(step) / float(n))
		var cc := _uv(roundi(p.x), roundi(p.y), vertical)
		if out.is_empty() or out[out.size() - 1] != cc:
			out.append(cc)
		for du in range(-ri, ri + 1):
			for dv in range(-ri, ri + 1):
				if Vector2(du, dv).length() <= r - 0.2 or (du == 0 and dv == 0):
					var q := _uv(roundi(p.x) + du, roundi(p.y) + dv, vertical)
					if has(q) and (k == Kind.MAIN or kind[idx(q)] == Kind.GRASS):
						_paint_street_cell(q, k)
	return out


func _street_near(c: Vector2i, r: int) -> bool:
	for dy in range(-r, r + 1):
		for dx in range(-r, r + 1):
			var q := c + Vector2i(dx, dy)
			if has(q) and is_street_kind(kind[idx(q)]):
				return true
	return false


## A rect from site (u, v) corners (any order), as cells.
func _urect(u0: int, v0: int, u1: int, v1: int, vertical: bool) -> Rect2i:
	var a := _uv(mini(u0, u1), mini(v0, v1), vertical)
	var b := _uv(maxi(u0, u1), maxi(v0, v1), vertical)
	return Rect2i(Vector2i(mini(a.x, b.x), mini(a.y, b.y)), Vector2i(absi(b.x - a.x) + 1, absi(b.y - a.y) + 1))


## Lakefront and mining towns: finds the shore (water) or rock face on side `sd` of the main street.
## Lake: a street from the square to the shore, a promenade along it, a jetty out into the water.
## Mining: the mine entrance in the face, an ore track down to the street, spoil heap and ore yard on mud.
func _town_shore(shape: String, along: int, across: int, mid: int, v0: int, mw: int, sd: int, fwd: int, vertical: bool, anchors: Dictionary) -> void:
	var target := Kind.WATER if shape == "lakefront" else Kind.ROCK
	var shore_v := PackedInt32Array()
	shore_v.resize(along)
	for u in along:
		shore_v[u] = -1
		var v := v0 + sd * (mw / 2 + 1)
		while v >= 0 and v < across:
			var kk := kind[idx(_uv(u, v, vertical))]
			if kk == target:
				shore_v[u] = v
				break
			v += sd
	var eu := -1
	for off in range(0, 30):
		for sgn in [1, -1]:
			var u: int = mid + sgn * off
			if u > 1 and u < along - 2 and shore_v[u] >= 0 and shore_v[u - 1] >= 0 and shore_v[u + 1] >= 0:
				eu = u
				break
		if eu >= 0:
			break
	if eu < 0:
		problems.append("no %s on the %s side" % ["shore" if shape == "lakefront" else "rock face", sd])
		return
	var sv := shore_v[eu]
	if shape == "lakefront":
		var qpath := _town_street(Vector2(eu, v0), Vector2(eu, sv - sd * 2), float(mw), vertical, Kind.MAIN)
		streets.append({"class": "main", "path": qpath, "to": "square"})
		# The main square reaches the shore: 24 wide at the quay, from the street to the promenade.
		shore_square = _urect(eu - 12, v0, eu + 11, sv - sd * 4, vertical)
		# The promenade: three cells wide, on the land side of the waterline.
		for u in range(maxi(0, eu - 22), mini(along - 1, eu + 22)):
			var a := shore_v[u]
			var b := shore_v[u + 1]
			if a < 0 or b < 0:
				continue
			for vv in range(mini(a, b), maxi(a, b) + 1):
				for kq in range(1, 4):
					for uu in [u, u + 1]:
						var c := _uv(uu, vv - sd * kq, vertical)
						if has(c) and kind[idx(c)] == Kind.GRASS:
							kind[idx(c)] = Kind.SIDE
		streets.append({"class": "side", "path": [_uv(eu - 22, sv - sd * 2, vertical), _uv(eu + 22, sv - sd * 2, vertical)], "to": "main"})
		# The pier (docs/plans/docks.md): one big pier out from the promenade by the square.
		var wf := SettlementWaterfront.new(self)
		var pier := {}
		if wf.piers_on():
			var st: Array[int] = []
			for u in range(maxi(0, eu - 8), mini(along, eu + 9)):
				if shore_v[u] >= 0:
					var c := _uv(u, shore_v[u] - sd, vertical)
					if has(c):
						st.append(idx(c))
			pier = wf.build_pier(st, wf.pier_cfg("town"), _rng("pier"))
			if pier.is_empty():
				pier = wf.build_pier(st, wf.pier_cfg("village"), _rng("pier"))
		if pier.is_empty():  # (older layouts, or no room for the pier: the plank jetty)
			var jl := int(tcfg.get("jetty_len", 14))
			for du in range(-1, 2):
				for k2 in range(-2, jl):
					var c := _uv(eu + du, sv + sd * k2, vertical)
					if has(c) and (kind[idx(c)] == Kind.WATER or kind[idx(c)] == Kind.SIDE or kind[idx(c)] == Kind.GRASS):
						kind[idx(c)] = Kind.DOCK
			var jr := _urect(eu - 1, sv - sd * 2, eu + 1, sv + sd * (jl - 1), vertical)
			docks.append({"rect": jr, "facing": DIR_NAMES[DIRS.find(_uv(0, sd, vertical))]})
		anchors["side_quay"] = _uv(eu + fwd * 9, sv - sd * 3, vertical)
		# Fishing boats moored beside the jetty, net racks along the promenade.
		for bu in [-7, 6, 13, -14]:
			var bs := shore_v[clampi(eu + bu + 1, 0, along - 1)]
			if bs < 0:
				continue
			var br := _urect(eu + bu, bs + sd * 2, eu + bu + 2, bs + sd * 9, vertical)
			var wet_n := 0
			for y in range(br.position.y, br.end.y):
				for x in range(br.position.x, br.end.x):
					if has(Vector2i(x, y)) and kind[idx(Vector2i(x, y))] == Kind.WATER:
						wet_n += 1
			if wet_n >= br.get_area() * 9 / 10:
				landmarks.append({"type": "fishing_boat", "rect": br})
		for ru in [-19, -15, 17, 21]:
			var rr := _urect(eu + ru, sv - sd * 6, eu + ru + 3, sv - sd * 5, vertical)
			var dry := true
			for y in range(rr.position.y, rr.end.y):
				for x in range(rr.position.x, rr.end.x):
					if not has(Vector2i(x, y)) or kind[idx(Vector2i(x, y))] != Kind.GRASS:
						dry = false
			if dry:
				landmarks.append({"type": "net_rack", "rect": rr})
	else:
		var ent := _uv(eu, sv, vertical)
		var dirv := _uv(0, sd, vertical)
		kind[idx(ent)] = Kind.MINE
		for lat in [_uv(1, 0, vertical), _uv(-1, 0, vertical)]:
			if has(ent + lat) and kind[idx(ent + lat)] == Kind.ROCK:
				kind[idx(ent + lat)] = Kind.MINE
		mine_entrance = {"cell": ent, "facing": DIR_NAMES[DIRS.find(-dirv)]}
		var tpath := _town_street(Vector2(eu, sv - sd), Vector2(eu, v0 + sd * (mw / 2 + 1)), 3.0, vertical, Kind.SIDE)
		streets.append({"class": "side", "path": tpath, "to": "main"})
		# Spoil heap (beside the entrance, on the foot of the face) and ore yard (half way down the track), on bare mud.
		# (each tries both sides of the track and a few depths until the ground is free grass)
		for pair in [["spoil_heap", 8, 15, 2, 8], ["ore_yard", 5, 16, 12, 18]]:
			var done := false
			for dd in [0, 3, 6, -2]:
				for sg in [fwd, -fwd]:
					if done:
						break
					var r := _urect(eu + sg * int(pair[1]), sv - sd * (int(pair[3]) + dd), eu + sg * int(pair[2]), sv - sd * (int(pair[4]) + dd), vertical)
					var ok := true
					for y in range(r.position.y, r.end.y):
						for x in range(r.position.x, r.end.x):
							if not has(Vector2i(x, y)) or kind[idx(Vector2i(x, y))] != Kind.GRASS:
								ok = false
					if not ok:
						continue
					for y in range(r.position.y, r.end.y):
						for x in range(r.position.x, r.end.x):
							kind[idx(Vector2i(x, y))] = Kind.MUD
					landmarks.append({"type": pair[0], "rect": r})
					done = true
		anchors["side_track"] = _uv(eu, sv - sd * 9, vertical)


## A town: the trade road runs straight through the site along tcfg.axis as the main street, widening
## into a square at the middle (tavern and general store on it); the crafts line the street, the
## trader yard stands towards one end by the road, the homes along two side lanes; a fence or hedge
## closes the edge, open where the street crosses it. No wall. Services come from the catalogue tags
## of the buildings, like any settlement's.
func _run_town() -> void:
	var rng := _rng("anchors")
	var vertical := String(tcfg.get("axis", "x")) == "y"
	town_axis = "y" if vertical else "x"
	var along := size.y if vertical else size.x
	var across := size.x if vertical else size.y
	var mid := along / 2
	var v0 := across / 2
	var mw := int(tcfg.get("main_width", 5))
	var inset := int(tcfg.get("edge_inset", 9))
	centre = Vector2(size) * 0.5
	radius = float(mini(size.x, size.y)) * 0.5 - float(inset)
	# The main street, edge to edge.
	var path: Array[Vector2i] = []
	for u in along:
		path.append(_uv(u, v0, vertical))
		for dv in range(-(mw / 2), mw - mw / 2):
			_paint_street_cell(_uv(u, v0 + dv, vertical), Kind.MAIN)
	streets.append({"class": "main", "path": path, "to": "square"})
	# Other shapes (docs/plans/towns_and_roads.md, towns v2): more streets, a shore, a mountain face.
	var shape := String(tcfg.get("shape", "trader"))
	town_shape = shape
	var fwd := int(tcfg.get("fwd", 1))
	var sd := int(tcfg.get("side", 1))
	var arm_pts: Array[Vector2] = []  # per extra street: (u, v) of its end at the site edge
	var arm_from: Array[Vector2] = []
	var extra_anchors := {}
	match shape:
		"crossroads":
			for s2 in [-1, 1]:
				arm_from.append(Vector2(mid, v0))
				arm_pts.append(Vector2(mid, 0 if s2 < 0 else across - 1))
		"tjunction":
			arm_from.append(Vector2(mid, v0))
			arm_pts.append(Vector2(mid, 0 if sd < 0 else across - 1))
		"yjunction":
			var ju := mid - fwd * int(tcfg.get("fork_back", 16))
			var end_u := along - 1 if fwd > 0 else 0
			var ve := clampi(v0 + sd * roundi(absf(float(end_u - ju)) * float(tcfg.get("fork_slope", 0.6))), 3, across - 4)
			arm_from.append(Vector2(ju, v0))
			arm_pts.append(Vector2(end_u, ve))
		"lakefront", "mining":
			_town_shore(shape, along, across, mid, v0, mw, sd, fwd, vertical, extra_anchors)
	for k in arm_pts.size():
		var apath := _town_street(arm_from[k], arm_pts[k], float(mw), vertical, Kind.MAIN)
		streets.append({"class": "main", "path": apath, "to": "square"})
		var dir_k := (arm_pts[k] - arm_from[k]).normalized()
		extra_anchors["arm%d" % k] = _uv(roundi(arm_from[k].x + dir_k.x * 26.0), roundi(arm_from[k].y + dir_k.y * 26.0), vertical)
	# The square: along the street, wider than it.
	var sq := _vr("square", [24, 14])
	var u0 := mid - sq.x / 2
	var vv0 := v0 - sq.y / 2
	var square := Rect2i(_uv(u0, vv0, vertical), Vector2i(sq.y, sq.x) if vertical else Vector2i(sq.x, sq.y))
	if shore_square.size.x > 0:
		square = square.merge(shore_square)  # (lakefront: the square runs down to the water)
	market_rect = square
	for y in range(square.position.y, square.end.y):
		for x in range(square.position.x, square.end.x):
			_paint_street_cell(Vector2i(x, y), Kind.PLAZA)
	plazas.append({"type": "square", "rect": square, "round": false})
	# Entries: where the road meets the edge of the site.
	var entry_cells: Array[Vector2i] = [_uv(0, v0, vertical), _uv(along - 1, v0, vertical)]
	for ap in arm_pts:
		entry_cells.append(_uv(roundi(ap.x), roundi(ap.y), vertical))
	for e in entry_cells:
		var members: Array[int] = []
		for dy in range(-1, 2):
			for dx in range(-1, 2):
				var q: Vector2i = e + Vector2i(dx, dy)
				if has(q) and is_street_kind(kind[idx(q)]):
					members.append(idx(q))
		gates.append({"cell": e, "cells": members.size(), "main": gates.is_empty(), "members": members, "type": "entry"})
	# Two side lanes off the street, one on each side and each on its own half, for the homes.
	var lane_w := int(tcfg.get("lane_width", 3))
	var lo := _vr("lane_offset", [24, 38])
	var ll := _vr("lane_len", [20, 26])
	var lane_ends: Array[Vector2i] = []
	var half_sign := 1 if rng.randf() < 0.5 else -1
	var lane_mode := String(tcfg.get("lanes", "both"))
	if lane_mode == "landward":  # (both lanes on the side away from the lake, mountain or joining street)
		for li in 2:
			var lu := mid + (1 if li == 0 else -1) * rng.randi_range(lo.x, lo.y)
			var length := rng.randi_range(ll.x, ll.y)
			var lpath: Array[Vector2i] = []
			for dv in range(mw / 2 + 1, mw / 2 + 1 + length):
				lpath.append(_uv(lu, v0 - sd * dv, vertical))
				for du in range(-(lane_w / 2), lane_w - lane_w / 2):
					_paint_street_cell(_uv(lu + du, v0 - sd * dv, vertical), Kind.SIDE)
			streets.append({"class": "side", "path": lpath, "to": "main"})
			lane_ends.append(_uv(lu, v0 - sd * (mw / 2 + length), vertical))
	for li in (2 if lane_mode == "both" else 0):
		var side := 1 if li == 0 else -1
		var lu := mid + half_sign * (1 if li == 0 else -1) * rng.randi_range(lo.x, lo.y)
		var length := rng.randi_range(ll.x, ll.y)
		var lpath: Array[Vector2i] = []
		for dv in range(mw / 2 + 1, mw / 2 + 1 + length):
			lpath.append(_uv(lu, v0 + side * dv, vertical))
			for du in range(-(lane_w / 2), lane_w - lane_w / 2):
				_paint_street_cell(_uv(lu + du, v0 + side * dv, vertical), Kind.SIDE)
		streets.append({"class": "side", "path": lpath, "to": "main"})
		lane_ends.append(_uv(lu, v0 + side * (mw / 2 + length), vertical))
	_compute_ramps()
	districts.append({"id": 1, "type": "village", "smelly": false, "inside": false, "cells": 0, "centroid": centre, "_cells": PackedInt32Array()})
	# Open ground inside the inset is the lots' block.
	var block := PackedInt32Array()
	var inner := Rect2i(Vector2i(inset, inset), size - Vector2i(inset, inset) * 2)
	for y in range(inner.position.y, inner.end.y):
		for x in range(inner.position.x, inner.end.x):
			var i := y * size.x + x
			if kind[i] == Kind.GRASS:
				kind[i] = Kind.YARD
				_splitter.block_of[i] = 0
				block.append(i)
	# Frontage keys: Vector3i(class (0 square, 1 street, 2 lane), cell index, facing).
	var keys: Array[Vector3i] = []
	for i in block:
		var c := cell(i)
		for f in 4:
			var q := c + DIRS[f]
			if not has(q) or height[idx(q)] != height[i]:
				continue
			var qk := kind[idx(q)]
			if qk == Kind.PLAZA:
				keys.append(Vector3i(0, i, f))
			elif qk == Kind.MAIN:
				keys.append(Vector3i(1, i, f))
			elif qk == Kind.SIDE:
				keys.append(Vector3i(2, i, f))
	var yard_side := 1 if rng.randf() < 0.5 else -1
	var yard_in := int(tcfg.get("yard_inset", 24))
	var yard_end := along - yard_in if rng.randf() < 0.5 else yard_in
	var end_in := int(tcfg.get("end_home_inset", 22))
	var anchors := {"end0": _uv(end_in, v0 - 7, vertical), "end1": _uv(along - 1 - end_in, v0 + 7, vertical), "square": _uv(mid, v0, vertical), "street": _uv(mid, v0, vertical), "yard": _uv(yard_end, v0 + yard_side * 10, vertical)}
	anchors.merge(extra_anchors, true)
	var plan: Array = []  # [type, where]
	for entry: Array in tcfg.get("core", []):
		plan.append([String(entry[0]), String(entry[1])])
	var orng := _rng("optional")
	var opt: Dictionary = tcfg.get("optional", {})
	for t: String in opt:
		if orng.randf() < float(opt[t]):
			plan.append([t, "street"])
	var hr := _vr("homes", [3, 6])
	var home_where: Array = tcfg.get("home_where", ["lane0", "end0", "lane1", "end1"])
	var home_types: Array = tcfg.get("home_types", ["house"])
	for k in rng.randi_range(hr.x, hr.y):
		plan.append([String(home_types[k % home_types.size()]), String(home_where[k % home_where.size()])])
	var lots_rng := _rng("lots")
	var gap := int(tcfg.get("gap", 3))
	var lots: Dictionary = tcfg.get("lots", {})
	var core_missing: Array[String] = []
	var stories_w: Array = tcfg.get("stories", [6, 4, 0])
	for item: Array in plan:
		var type: String = item[0]
		var where: String = item[1]
		var dims: Dictionary = lots.get(type, {})
		var wr := _vr("w", [6, 8], dims)
		var dr := _vr("d", [5, 7], dims)
		var is_lane := where.begins_with("lane") or where.begins_with("side_")
		var anchor: Vector2i = anchors[where] if anchors.has(where) else Vector2i(centre.round())
		if where.begins_with("lane") and int(where.substr(4)) < lane_ends.size():
			anchor = lane_ends[int(where.substr(4))]
		var ranked: Array[Vector2i] = []  # (distance, key index), best first
		for ki in keys.size():
			var cls := keys[ki].x
			if (is_lane and cls != 2) or (not is_lane and cls == 2):
				continue
			var d2 := int(Vector2(cell(keys[ki].y)).distance_squared_to(Vector2(anchor)))
			if where == "square" and cls == 1:
				d2 += 4000  # (the square's own frontage first)
			ranked.append(Vector2i(d2, ki))
		if is_lane and ranked.is_empty():
			for ki in keys.size():  # (no lane frontage left: the far ends of the street)
				if keys[ki].x == 1:
					ranked.append(Vector2i(-int(Vector2(cell(keys[ki].y)).distance_squared_to(Vector2(centre))), ki))
		ranked.sort()
		var placed_ok := false
		for rk in ranked:
			var key := keys[rk.y]
			var placed := _splitter.try_place(cell(key.y), key.z, wr, dr, lots_rng.randi_range(wr.x, wr.y), lots_rng.randi_range(dr.x, dr.y), gap) if BuildingShape.layout_version < NEW_LOTS else _place_new_lot(cell(key.y), key.z, type, lots_rng)
			if not placed.is_empty():
				_add_building(placed, 0, type, _pick_stories(stories_w, lots_rng), false)
				placed_ok = true
				break
		if not placed_ok and not opt.has(type) and not home_types.has(type):
			core_missing.append(type)
	for t in core_missing:
		problems.append("no room for %s" % t)
	# Ground near the buildings stays yard; the rest goes back to grass.
	var near_bldg := PackedByteArray()
	near_bldg.resize(kind.size())
	near_bldg.fill(0)
	for b in buildings:
		var g := Rect2i(b.rect).grow(3).intersection(Rect2i(Vector2i.ZERO, size))
		for y in range(g.position.y, g.end.y):
			for x in range(g.position.x, g.end.x):
				near_bldg[y * size.x + x] = 1
	for i in block:
		if kind[i] == Kind.YARD and near_bldg[i] == 0:
			kind[i] = Kind.GRASS
	_drop_unreachable()
	_set_rect_district(square, 1)
	# A well and two stalls on the square, off the street.
	landmarks.append({"type": "well", "rect": Rect2i(_uv(mid + 3, v0 + 4, vertical), Vector2i(2, 2))})
	for su in [mid - 7, mid + 6]:
		landmarks.append({"type": "market_stall", "rect": Rect2i(_uv(su, v0 - 6, vertical), Vector2i(2, 2))})
	# A hitching post by the tavern.
	for b in buildings:
		if b.type == "tavern":
			var fr := street_front(b)
			var vf: Vector2i = FACINGS[b.facing]
			for q in [fr + Vector2i(-vf.y, vf.x), fr - Vector2i(-vf.y, vf.x)]:
				if has(q) and not door_way(b).has(q) and is_street_kind(kind[idx(q)]):
					hitching_posts.append({"cell": q, "reason": "door"})
					break
	# A small garden behind each home (the cells opposite its door).
	var gd := int(tcfg.get("garden_depth", 3))
	for b in buildings:
		if b.type != "house" and b.type != "miners_hut":
			continue
		var br: Rect2i = b.rect
		var back: Vector2i = -FACINGS[b.facing]
		var cells_b: Array[Vector2i] = []
		for y in range(br.position.y, br.end.y):
			for x in range(br.position.x, br.end.x):
				var c := Vector2i(x, y)
				if has(c + back) and kind[idx(c + back)] != Kind.BUILDING:
					for dd in range(1, gd + 1):
						cells_b.append(c + back * dd)
		for c in cells_b:
			if has(c) and (kind[idx(c)] == Kind.YARD or kind[idx(c)] == Kind.GRASS):
				kind[idx(c)] = Kind.GARDEN
	# Kitchen fields just outside the fence, along the road at both ends of the street.
	var fc: Dictionary = tcfg.get("fields", {})
	if not fc.is_empty():
		var frng := _rng("fields")
		var crops: Array = fc.get("crops", ["wheat"])
		var flen := int(fc.get("len", 8))
		var fdep := int(fc.get("depth", 11))
		for end in 2:
			for side in [-1, 1]:
				if frng.randf() > float(fc.get("chance", 0.85)):
					continue
				if BuildingShape.layout_version >= NEW_LOTS:
					_town_field(end, side, v0, mw, along, vertical, String(crops[frng.randi_range(0, crops.size() - 1)]))
					continue
				var u1 := 1 if end == 0 else along - 1 - flen
				var vs: int = v0 + side * (mw / 2 + 2) if side > 0 else v0 - (mw / 2 + 2) - fdep + 1
				var fr := Rect2i(_uv(u1, vs, vertical), Vector2i(fdep, flen) if vertical else Vector2i(flen, fdep))
				var okf := true
				for y in range(fr.position.y, fr.end.y):
					for x in range(fr.position.x, fr.end.x):
						if not has(Vector2i(x, y)) or kind[idx(Vector2i(x, y))] != Kind.GRASS:
							okf = false
				if not okf:
					continue
				for y in range(fr.position.y, fr.end.y):
					for x in range(fr.position.x, fr.end.x):
						kind[idx(Vector2i(x, y))] = Kind.FIELD
				fields.append({"rect": fr, "crop": String(crops[frng.randi_range(0, crops.size() - 1)])})
	# The fence (or hedge) round the edge, open where the street crosses it.
	var fi := int(tcfg.get("fence_inset", 5))
	var fgap := int(tcfg.get("fence_gap", 5))
	var fcells: Array[Vector2i] = []
	var ring := Rect2i(Vector2i(fi, fi), size - Vector2i(fi, fi) * 2)
	for y in range(ring.position.y, ring.end.y):
		for x in range(ring.position.x, ring.end.x):
			if x != ring.position.x and y != ring.position.y and x != ring.end.x - 1 and y != ring.end.y - 1:
				continue
			var c := Vector2i(x, y)
			var cv := c.x if vertical else c.y
			if absi(cv - v0) <= mw / 2 + fgap / 2:
				continue
			var ck := kind[idx(c)]
			if shape != "trader" and _street_near(c, fgap / 2 + 1):
				continue
			if ck == Kind.GRASS or ck == Kind.YARD:
				fcells.append(c)
	fence = {"cells": fcells, "style": "hedge" if _rng("fence").randf() < 0.4 else "fence"}
	_shape_buildings()
	problems.append_array(validate())
	_splitter = null


# --- checks --------------------------------------------------------------------------------

## Problems with the finished layout (empty = fine): doors that cannot reach a gate, a castle
## the main streets do not reach, missing required buildings.
func validate() -> PackedStringArray:
	var out: PackedStringArray = []
	var reach := flood(gate_cells(), false, true)
	for b in buildings:
		var f := door_front(b)
		if not has(f) or reach[idx(f)] == 0:
			out.append("door of %s #%d at %s cannot reach a gate" % [b.type, b.id, b.door])
	if tier != "village" and tier != "town" and not castle_reachable_by_main_street():
		out.append("castle not reachable from the main gate by main streets")
	return out


func castle_reachable_by_main_street() -> bool:
	if castle_front.x < 0:
		return false
	var reach := flood(gate_cells(true), true)
	return reach[idx(castle_front)] == 1


func count_type(type: String, dtype: String = "") -> int:
	var n := 0
	for b in buildings:
		if b.type == type and (dtype == "" or district_type(int(b.district)) == dtype):
			n += 1
	return n


## A fingerprint of the whole layout, for determinism tests.
func layout_hash() -> int:
	var summary: Array = []
	for b in buildings:
		if b.has("parts"):
			summary.append([b.type, b.rect, b.door, b.facing, b.stories, b.district, b.parts])
		else:
			summary.append([b.type, b.rect, b.door, b.facing, b.stories, b.district])
	return hash([kind, height, district, summary, hitching_posts.size(), fields.size()])
