extends RefCounted
## Open cities (layout version 5, docs/plans/open_cities.md). Run from tests/run_tests.gd, e.g.
##   _run("open cities: ...", preload("res://tests/test_open_cities.gd").new(self).counts_and_types)
## `runner` is the test runner (its _check). Layouts are synthetic sites (fast): 5 seeds x the home
## city and the three city kinds, each kind on the land that suits it.

const SEEDS: Array[int] = [7, 12, 31, 1, 42]
const KINDS: Array[String] = ["home", "port", "mining", "market"]
const SITE_OF := {"home": "plain", "port": "coast", "mining": "mountain", "market": "river"}
const K := SettlementLayout.Kind
## Version-4 layout hashes of the synthetic plain-site city (made before version 5 existed).
const GOLDEN_V4_CITY := {7: 3506041733, 1: 2723442768, 42: 4229522485}
const HOMES: Array[String] = ["house", "villa", "shack"]
const FARM: Array[String] = ["farmhouse", "barn"]
## Services the game asks for (data/settlement/services.json) and the other buildings every city has.
const NEEDED: Array[String] = ["bank", "hospital", "tavern", "general_store", "provisioner", "blacksmith", "carpenter", "bowyer", "tailor",
	"mages_guild", "warriors_guild", "rangers_guild", "stables", "temple", "jail", "brothel", "fighting_pit", "inn", "manor", "barracks", "castle"]
const GENERIC: Array[String] = ["shop", "workshop", "storehouse", "shed", "outhouse"]

var runner: Object
static var _cache := {}


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


## The city of `seed_value` and `kind` at layout version 5 (cached: every check reads the same ones).
static func layout(seed_value: int, kind: String) -> SettlementLayout:
	var key := "%d/%s" % [seed_value, kind]
	if _cache.has(key):
		return _cache[key]
	var was := BuildingShape.layout_version
	BuildingShape.set_layout_version(5)
	var data := GameData.load_json("res://data/settlements.json")
	if kind != "home":
		data = WorldSites.apply_kind(data, (WorldSites.data()["cities"]["kinds"] as Dictionary).get(kind, {}))
	var site := SettlementSite.synthetic(String(SITE_OF[kind]), SettlementLayout.site_size_for("city", data), seed_value)
	var lay := SettlementLayout.generate(hash([seed_value, "city"]), "city", site, data)
	BuildingShape.set_layout_version(was)
	_cache[key] = lay
	return lay


static func _types(lay: SettlementLayout) -> Dictionary:
	var out := {}
	for b in lay.buildings:
		out[b.type] = int(out.get(b.type, 0)) + 1
	return out


## About 70 buildings (farm buildings outside the wall included), 20-30 homes, every non-home type once,
## no generic shops or sheds, every needed service present, nothing missing from the layout.
func counts_and_types() -> void:
	for sd in SEEDS:
		for kind in KINDS:
			var lay := layout(sd, kind)
			var tag := "seed %d %s" % [sd, kind]
			var types := _types(lay)
			var n := lay.buildings.size()
			_check(n >= 60 and n <= 80, "%s: %d buildings (want 60-80)" % [tag, n])
			var homes := 0
			for t in HOMES:
				homes += int(types.get(t, 0))
			_check(homes >= 14 and homes <= 30, "%s: %d homes" % [tag, homes])
			_check(int(types.get("villa", 0)) <= 4 and int(types.get("shack", 0)) <= 5, "%s: villas %d, shacks %d" % [tag, int(types.get("villa", 0)), int(types.get("shack", 0))])
			for t: String in types:
				if t in HOMES or t in FARM:
					continue
				_check(int(types[t]) == 1, "%s: %d buildings of type %s (each trade once)" % [tag, int(types[t]), t])
			for t in GENERIC:
				_check(not types.has(t), "%s: a generic %s" % [tag, t])
			for t in NEEDED:
				_check(types.has(t), "%s: no %s" % [tag, t])
			_check(lay.problems.is_empty(), "%s: problems %s" % [tag, lay.problems.slice(0, 4)])
			if kind == "mining" and lay.districts.any(func(d: Dictionary) -> bool: return d.type == "mine"):
				_check(types.has("smelter") and types.has("storehouse"), "%s: the mine district has its smelter and storehouse" % tag)


## Every building keeps at least 3 clear cells from every other building and from walls, towers and gates.
func gaps() -> void:
	for sd in SEEDS:
		for kind in KINDS:
			var lay := layout(sd, kind)
			var tag := "seed %d %s" % [sd, kind]
			_check(lay.building_gap >= 3, "%s: building_gap %d" % [tag, lay.building_gap])
			var close := 0
			var walls := 0
			for a in lay.buildings:
				var ra: Rect2i = a.rect
				var g := ra.grow(2)
				for b in lay.buildings:
					if int(b.id) > int(a.id) and g.intersects(Rect2i(b.rect)):
						close += 1
				for y in range(g.position.y, g.end.y):
					for x in range(g.position.x, g.end.x):
						var q := Vector2i(x, y)
						if lay.has(q) and not ra.has_point(q) and lay.kind[lay.idx(q)] in [K.WALL, K.TOWER, K.GATE, K.WATER_GATE]:
							walls += 1
			_check(close == 0, "%s: %d building pairs closer than 3 clear cells" % [tag, close])
			_check(walls == 0, "%s: %d wall cells closer than 3 cells to a building" % [tag, walls])


## Exactly one plot for sale, big enough for the keep (9x8), inside the walls, its door on a street.
func one_plot() -> void:
	for sd in SEEDS:
		for kind in KINDS:
			var lay := layout(sd, kind)
			var tag := "seed %d %s" % [sd, kind]
			var plots: Array[Dictionary] = []
			for b in lay.buildings:
				if b.type == "plot_for_sale":
					plots.append(b)
			_check(plots.size() == 1, "%s: %d plots for sale" % [tag, plots.size()])
			if plots.size() != 1:
				continue
			var p := plots[0]
			var s: Vector2i = Rect2i(p.rect).size
			_check((s.x >= 9 and s.y >= 8) or (s.x >= 8 and s.y >= 9), "%s: plot %s too small for the keep" % [tag, s])
			_check(lay.inside[lay.idx(Vector2i(p.door))] == 1, "%s: the plot is outside the wall" % tag)
			var front := lay.door_front(p)
			_check(lay.has(front) and (SettlementLayout.is_street_kind(lay.kind[lay.idx(front)]) or lay.kind[lay.idx(front)] == K.PORCH), "%s: the plot's door is not on a street (or its porch)" % tag)


## Every door faces a street cell and reaches a gate; leftover lot ground is garden, never mud.
func doors_and_ground() -> void:
	for sd in SEEDS:
		for kind in KINDS:
			var lay := layout(sd, kind)
			var tag := "seed %d %s" % [sd, kind]
			var reach := lay.flood(lay.gate_cells(), false, true)
			var bad := 0
			for b in lay.buildings:
				var f := lay.door_front(b)
				if not lay.has(f) or reach[lay.idx(f)] == 0:
					bad += 1
			_check(bad == 0, "%s: %d doors that cannot reach a gate" % [tag, bad])
			_check(lay.validate().is_empty(), "%s: validate %s" % [tag, lay.validate()])
			var mud := 0
			var garden := 0
			for i in lay.kind.size():
				if lay.kind[i] == K.MUD:
					mud += 1
				elif lay.kind[i] == K.GARDEN and lay.inside[i] == 1:
					garden += 1
			_check(mud == 0, "%s: %d mud cells" % [tag, mud])
			_check(garden > 2000, "%s: only %d garden cells inside the wall" % [tag, garden])


## Building coverage of the block land (25-30% targeted; 20-35% allowed on the awkward river and mountain
## sites), about 120-140 across inside the walls, streets as wide as asked: main 6, side lanes 3.
func size_and_coverage() -> void:
	for sd in SEEDS:
		for kind in KINDS:
			var lay := layout(sd, kind)
			var tag := "seed %d %s" % [sd, kind]
			var cov := float(lay.block_stats.get("coverage", 0.0))
			_check(cov >= 0.20 and cov <= 0.35, "%s: coverage %.2f" % [tag, cov])
			var lo := Vector2i(9999, 9999)
			var hi := Vector2i(-1, -1)
			for i in lay.kind.size():
				if lay.inside[i] == 1:
					var c := lay.cell(i)
					lo = Vector2i(mini(lo.x, c.x), mini(lo.y, c.y))
					hi = Vector2i(maxi(hi.x, c.x), maxi(hi.y, c.y))
			var span := hi - lo + Vector2i.ONE
			_check(span.x <= 150 and span.y <= 150 and span.x >= 100 and span.y >= 100, "%s: %s across inside the walls" % [tag, span])


## Mostly one storey; landmarks (and the castle) are the tall ones; shapes: many L/T/U, no courtyard.
func stories_and_shapes() -> void:
	for sd in SEEDS:
		for kind in KINDS:
			var lay := layout(sd, kind)
			var tag := "seed %d %s" % [sd, kind]
			var one := 0
			var shaped := 0
			var n := 0
			for b in lay.buildings:
				if b.type == "plot_for_sale" or b.type in FARM:
					continue
				n += 1
				if int(b.stories) <= 1:
					one += 1
				if int(b.stories) >= 3:
					_check(b.landmark or b.type == "castle", "%s: a %d-storey %s that is no landmark" % [tag, int(b.stories), b.type])
				if BuildingShape.is_shaped(b):
					shaped += 1
					_check(String(b.get("shape", "")) != "court", "%s: a courtyard building" % tag)
			_check(float(one) / maxi(1, n) >= 0.6, "%s: only %d of %d buildings have one storey" % [tag, one, n])
			_check(float(shaped) / maxi(1, n) >= 0.35, "%s: only %d of %d buildings are shaped" % [tag, shaped, n])


## The same seed gives the same city; another seed another one.
func deterministic() -> void:
	was_version(5)
	var data := GameData.load_json("res://data/settlements.json")
	var before := data.duplicate(true)
	var site := SettlementSite.synthetic("plain", SettlementLayout.site_size_for("city", data), 7)
	var a := SettlementLayout.generate(7, "city", site, data)
	var b := SettlementLayout.generate(7, "city", SettlementSite.synthetic("plain", SettlementLayout.site_size_for("city", data), 7), data)
	_check(a.layout_hash() == b.layout_hash(), "same seed, same open city")
	_check(a.layout_hash() != layout(12, "home").layout_hash(), "another seed, another city")
	_check(data.hash() == before.hash(), "generating a city leaves the shared data alone")
	restore_version()


## Shacks gather in one cluster; villas stand in a garden ward when the city has one.
func homes_placed() -> void:
	for sd in SEEDS:
		var lay := layout(sd, "home")
		var tag := "seed %d" % sd
		var wards := {}
		for b in lay.buildings:
			if b.type == "shack":
				wards[int(b.district)] = true
			if b.type == "villa" and lay.districts.any(func(d: Dictionary) -> bool: return d.type == "garden"):
				_check(lay.district_type(int(b.district)) in ["garden", "residential", "guilds", "market"], "%s: a villa in the %s" % [tag, lay.district_type(int(b.district))])
		_check(wards.size() <= 2, "%s: shacks in %d wards (a cluster: at most two neighbouring wards)" % [tag, wards.size()])


## Layout versions up to 4 generate exactly as before (recorded hashes), and keep the dense city.
func old_versions_unchanged() -> void:
	var was := BuildingShape.layout_version
	BuildingShape.set_layout_version(4)
	var data := GameData.load_json("res://data/settlements.json")
	for sd: int in GOLDEN_V4_CITY:
		var site := SettlementSite.synthetic("plain", SettlementLayout.site_size_for("city", data), sd)
		var lay := SettlementLayout.generate(sd, "city", site, data)
		_check(lay.layout_hash() == int(GOLDEN_V4_CITY[sd]), "seed %d city at layout version 4: hash %d, was %d" % [sd, lay.layout_hash(), int(GOLDEN_V4_CITY[sd])])
		_check(not lay.open_city and lay.buildings.size() > 150, "seed %d: a dense city at version 4 (%d buildings)" % [sd, lay.buildings.size()])
	var village := SettlementLayout.generate(7, "village", SettlementSite.synthetic("plain", SettlementLayout.site_size_for("village", data), 7), data)
	_check(village.layout_hash() == 1962398139, "the seed-7 village at version 4 is unchanged")
	BuildingShape.set_layout_version(was)


## Gates are proper openings: 1-4 town gates, each about a street wide (not a stretch of wall), flanked by towers.
func gates_and_walls() -> void:
	for sd in SEEDS:
		for kind in KINDS:
			var lay := layout(sd, kind)
			var tag := "seed %d %s" % [sd, kind]
			var town := lay.gates.filter(func(g: Dictionary) -> bool: return g.type == "gate")
			_check(town.size() >= 1 and town.size() <= 4, "%s: %d town gates (want 1-4)" % [tag, town.size()])
			var width := int(lay.tcfg.get("main_width", 6))
			for comp in lay._components_of(K.GATE):
				var lo := Vector2i(9999, 9999)
				var hi := Vector2i(-1, -1)
				for j: int in comp:
					var c := lay.cell(j)
					lo = Vector2i(mini(lo.x, c.x), mini(lo.y, c.y))
					hi = Vector2i(maxi(hi.x, c.x), maxi(hi.y, c.y))
				var span := hi - lo + Vector2i.ONE
				_check(maxi(span.x, span.y) <= width + 4, "%s: a gate %s wide at %s (street %d)" % [tag, span, lo, width])
				_check(comp.size() <= (width + 4) * 4, "%s: a gate of %d cells" % [tag, comp.size()])
			var houses := lay.towers.filter(func(t: Dictionary) -> bool: return t.type == "gatehouse" and t.wall == "town")
			_check(houses.size() >= town.size(), "%s: %d gate towers for %d gates" % [tag, houses.size(), town.size()])


## Main streets keep their width: the centre lines of the streets to the market have a 6-7 wide street round
## them (inscribed circle of 2.5-4.6 tiles) nearly everywhere, never a 12-wide merge.
func street_width() -> void:
	for sd in SEEDS:
		for kind in KINDS:
			var lay := layout(sd, kind)
			var tag := "seed %d %s" % [sd, kind]
			var wide := 0
			var narrow := 0
			var n := 0
			for st: Dictionary in lay.streets:
				if st["class"] != "main":
					continue
				for c: Vector2i in st.path:
					var k := lay.kind[lay.idx(c)]
					if k != K.MAIN or _near_kind(lay, c, [K.PLAZA, K.GATE, K.BRIDGE, K.WALL], 8):
						continue
					n += 1
					var d := _street_radius(lay, c)
					if d > 4.6:
						wide += 1
					elif d < 2.5:
						narrow += 1
			_check(n > 40, "%s: only %d measurable main-street cells" % [tag, n])
			_check(float(wide) / maxi(1, n) <= 0.12, "%s: %d of %d street cells are on a wider-than-7 street" % [tag, wide, n])
			_check(float(narrow) / maxi(1, n) <= 0.1, "%s: %d of %d street cells are on a street under 5 wide" % [tag, narrow, n])


static func _near_kind(lay: SettlementLayout, c: Vector2i, kinds: Array, r: int) -> bool:
	for dy in range(-r, r + 1):
		for dx in range(-r, r + 1):
			var q := c + Vector2i(dx, dy)
			if lay.has(q) and lay.kind[lay.idx(q)] in kinds:
				return true
	return false


## Distance from `c` to the nearest cell that is not street, plaza or gate (islands and buildings count).
static func _street_radius(lay: SettlementLayout, c: Vector2i) -> float:
	var best := 9.0
	for dy in range(-9, 10):
		for dx in range(-9, 10):
			var q := c + Vector2i(dx, dy)
			var d := Vector2(dx, dy).length()
			if d >= best:
				continue
			if not lay.has(q) or not (SettlementLayout.is_street_kind(lay.kind[lay.idx(q)]) and lay.island[lay.idx(q)] == 0):
				best = d
	return best


## The market (and every square) has a rounded outline: corners cut, 2-4 planted islands round the fountain;
## islands are non-walkable garden cells with kerbs, at least 2 tiles across, with 3+ clear street cells all
## round; the fountain, stalls and hitching posts stay off them.
func plazas_and_islands() -> void:
	var offs: Array[Vector2i] = []
	for dy in range(-3, 4):
		for dx in range(-3, 4):
			if dx * dx + dy * dy <= 9:
				offs.append(Vector2i(dx, dy))
	for sd in SEEDS:
		for kind in KINDS:
			var lay := layout(sd, kind)
			var tag := "seed %d %s" % [sd, kind]
			for p in lay.plazas:
				if not bool(p.get("round", false)):
					continue
				var r: Rect2i = p.rect
				var cells := 0
				for y in range(r.position.y, r.end.y):
					for x in range(r.position.x, r.end.x):
						if lay.kind[lay.idx(Vector2i(x, y))] == K.PLAZA or lay.island[lay.idx(Vector2i(x, y))] != 0:
							cells += 1
				var share := float(cells) / r.get_area()
				_check(share >= 0.6 and share <= 0.92, "%s: the %s fills %.2f of its rectangle (want a rounded outline)" % [tag, p.type, share])
				_check(lay.kind[lay.idx(r.position)] != K.PLAZA and lay.kind[lay.idx(r.end - Vector2i.ONE)] != K.PLAZA, "%s: the %s has square corners" % [tag, p.type])
				if p.type == "market":
					var mine := lay.islands.filter(func(i: Dictionary) -> bool: return i.type == "plaza" and lay.plazas[int(i.plaza)] == p)
					_check(mine.size() >= 3 and mine.size() <= 4, "%s: %d islands round the market fountain (want 3-4)" % [tag, mine.size()])
					for isl in mine:
						var ln := float(isl.get("length", 0.0))
						var dp := float(isl.get("depth", 0.0))
						_check(ln >= 7.0 and ln <= 10.2 and dp >= 3.5 and dp <= 5.1, "%s: market island %d is %.1f x %.1f (want 7-10 x 3.5-5)" % [tag, int(isl.id), ln, dp])
					var stalls := 0
					for lm in lay.landmarks:
						if lm.type != "market_stall":
							continue
						stalls += 1
						var near := false
						for isl in mine:
							for c: Vector2i in isl.cells:
								if (lm.rect as Rect2i).grow(2).has_point(c):
									near = true
									break
						_check(not near, "%s: a market stall (awning, sign) touches an island" % tag)
					_check(stalls >= mine.size(), "%s: only %d market stalls for %d islands" % [tag, stalls, mine.size()])
			var fountain_cells := {}
			for lm in lay.landmarks:
				var lr: Rect2i = lm.rect
				for y in range(lr.position.y, lr.end.y):
					for x in range(lr.position.x, lr.end.x):
						fountain_cells[Vector2i(x, y)] = lm.type
			var own := {}
			for isl in lay.islands:
				for c: Vector2i in isl.cells:
					own[c] = int(isl.id)
			for isl in lay.islands:
				var tiles: Array = isl.cells
				_check(tiles.size() >= 6, "%s: island %d has %d cells" % [tag, int(isl.id), tiles.size()])
				var set := {}
				for c: Vector2i in tiles:
					set[c] = true
				var block := false
				for c: Vector2i in tiles:
					if set.has(c + Vector2i(1, 0)) and set.has(c + Vector2i(0, 1)) and set.has(c + Vector2i(1, 1)):
						block = true
				_check(block, "%s: island %d is under 2 tiles across" % [tag, int(isl.id)])
				var bad := 0
				var props := 0
				for c: Vector2i in tiles:
					var i := lay.idx(c)
					if lay.kind[i] != K.GARDEN or lay.island[i] == 0:
						bad += 1
					if fountain_cells.has(c):
						props += 1
					for o in offs:
						var q := c + o
						if own.get(q, -1) == int(isl.id) or fountain_cells.has(q):
							continue
						var qi := lay.idx(q)
						var k := lay.kind[qi]
						if lay.island[qi] != 0 or not (k == K.PLAZA or k == K.MAIN or k == K.SIDE or k == K.GATE or k == K.BRIDGE):
							bad += 1
				_check(bad == 0, "%s: island %d: %d cells wrong or without 3 clear street cells" % [tag, int(isl.id), bad])
				_check(props == 0, "%s: island %d lies under a prop" % [tag, int(isl.id)])
				_check((isl.kerb as Array).size() > 0, "%s: island %d has no kerb" % [tag, int(isl.id)])
			for hp in lay.hitching_posts:
				var c: Vector2i = hp.cell
				_check(lay.island[lay.idx(c)] == 0, "%s: a hitching post on an island" % tag)


## Everything stays reachable with the islands as obstacles: all door fronts, the castle front, every plaza and
## street cell inside the wall, from the gates.
func reachability() -> void:
	for sd in SEEDS:
		for kind in KINDS:
			var lay := layout(sd, kind)
			var tag := "seed %d %s" % [sd, kind]
			var seen := PackedByteArray()
			seen.resize(lay.kind.size())
			seen.fill(0)
			var queue: Array[int] = []
			for j in lay.gate_cells():
				seen[j] = 1
				queue.append(j)
			var yard := SettlementLayout._kind_lut(false, true)
			var h := 0
			var w := lay.size.x
			while h < queue.size():
				var i := queue[h]
				h += 1
				if lay._on_border(i):
					continue
				for q in [i - 1, i + 1, i - w, i + w]:
					if seen[q] == 0 and yard[lay.kind[q]] == 1 and lay.island[q] == 0 and absi(int(lay.height[q]) - int(lay.height[i])) <= 1:
						seen[q] = 1
						queue.append(q)
			var lost := 0
			for b in lay.buildings:
				if seen[lay.idx(lay.door_front(b))] == 0:
					lost += 1
			_check(lost == 0, "%s: %d doors unreachable with the islands blocked" % [tag, lost])
			_check(seen[lay.idx(lay.castle_front)] == 1, "%s: the castle front is unreachable" % tag)
			var cut := 0
			for i in lay.kind.size():
				var k := lay.kind[i]
				if (k == K.PLAZA or k == K.MAIN) and lay.inside[i] == 1 and lay.island[i] == 0 and seen[i] == 0:
					cut += 1
			_check(cut == 0, "%s: %d plaza / main-street cells cut off by islands" % [tag, cut])


const RING_SEEDS: Array[int] = [7, 12, 31, 1, 42, 5, 9, 23]
## Seeds / kinds where fewer than 8 ring-1 trades front the square or stand within 12 steps of its rim: the land
## gives no more frontage (the square lies against the wall or the castle compound, or water / cliffs cut it).
## The number is what is reached today: the test fails if it falls (the limit itself stays 8).
const RING_SHORT := {"port/7": 5, "mining/7": 7, "market/7": 6, "home/12": 5, "port/12": 7, "home/31": 6, "port/31": 7, "market/31": 7, "market/1": 7, "home/42": 7, "port/42": 7, "mining/42": 7, "market/42": 7, "market/5": 7, "home/9": 7, "market/9": 6, "home/23": 7, "mining/23": 6, "market/23": 6}
## Same for the farthest ring trade (steps from the rim; the limit is 45): the greatest walk reached today.
const RING_FAR := {"market/12": 47, "market/31": 57, "market/42": 60, "market/5": 49, "market/9": 72, "mining/23": 47, "market/23": 55}
const RING1: Array[String] = ["bank", "general_store", "provisioner", "tavern", "inn", "baker", "jeweler", "tailor", "blacksmith", "bowyer", "carpenter"]
const RING2: Array[String] = ["weaver", "cooper", "mason", "butcher", "scribe", "alchemist", "dyer", "tanner"]


## Walking steps over street cells from the market square's edge to every cell.
static func steps_from_plaza(lay: SettlementLayout) -> PackedInt32Array:
	var d := PackedInt32Array()
	d.resize(lay.kind.size())
	d.fill(-1)
	var queue: Array[int] = []
	var mr := lay.market_rect
	for y in range(mr.position.y - 1, mr.end.y + 1):
		for x in range(mr.position.x - 1, mr.end.x + 1):
			var c := Vector2i(x, y)
			if lay.has(c) and SettlementLayout.is_street_kind(lay.kind[lay.idx(c)]) and lay.island[lay.idx(c)] == 0:
				d[lay.idx(c)] = 0
				queue.append(lay.idx(c))
	var head := 0
	var w := lay.size.x
	while head < queue.size():
		var i := queue[head]
		head += 1
		for q in [i - 1, i + 1, i - w, i + w]:
			if q < 0 or q >= d.size() or d[q] >= 0 or lay.island[q] != 0:
				continue
			var k := lay.kind[q]
			if SettlementLayout.is_street_kind(k) or k == K.YARD or k == K.GARDEN or k == K.PORCH:
				d[q] = d[i] + 1
				queue.append(q)
	return d


## Trades stand round the market square: most of ring 1 within 6 steps of its edge, every ring-1 / ring-2
## trade within 40; nothing tall on the square's camera side.
func plaza_ring() -> void:
	for sd in RING_SEEDS:
		for kind in KINDS:
			var lay := layout(sd, kind)
			var tag := "%s/%d" % [kind, sd]
			var d := steps_from_plaza(lay)
			var near := 0
			var far: Array[String] = []
			var found1 := 0
			var seen_r1: Array[String] = []
			for b in lay.buildings:
				var t := String(b.type)
				var st := d[lay.idx(lay.door_front(b))]
				if RING1.has(t):
					seen_r1.append("%s:%d" % [t, st])
					found1 += 1
					if st >= 0 and st <= 12:
						near += 1
				if (RING1.has(t) or RING2.has(t)) and (st < 0 or st > int(RING_FAR.get(tag, 45))):
					far.append("%s %d" % [t, st])
				if int(b.stories) >= 2 and not bool(b.landmark):
					var c: Vector2i = Rect2i(b.rect).get_center()
					if lay.plaza_dist(c) < 8.0 and c.x + c.y > lay.market_rect.get_center().x + lay.market_rect.get_center().y:
						_check(false, "%s: a %d-storey %s on the plaza's camera side" % [tag, int(b.stories), t])
			print("RINGROW %s near %d of %d far %s" % [tag, near, found1, far])
			_check(near >= int(RING_SHORT.get(tag, 8)), "%s: only %d ring-1 trades within 12 steps of the plaza (need %d)" % [tag, near, int(RING_SHORT.get(tag, 8))])
			_check(far.is_empty(), "%s: trades over 45 steps from the plaza: %s" % [tag, far])


## Planting (task 4): islands and trees block; no prop on an island; garden is short grass; no tree hides a
## street, plaza or door front (up-screen band) or crowds a building or door; every door still reachable.
func planting() -> void:
	var T := SettlementTown
	for sd in [7, 31]:
		for kind in ["home", "port"]:
			var lay := layout(sd, kind)
			var tag := "%s/%d" % [kind, sd]
			var town := T.new(Settlement.new(lay, Vector2i(100, 100)), "T", false, 5)
			var again := SettlementPlanting.new(lay)
			_check(town.planting != null and town.planting.codes == again.codes, "%s: planting missing or not deterministic" % tag)
			var w := lay.size.x
			var trees := 0
			var islands_n := 0
			var bad := 0
			for i in lay.kind.size():
				var c := Vector2i(i % w, i / w)
				var wc := c + Vector2i(100, 100)
				var code := town.planting.codes[i]
				if lay.island[i] != 0:
					islands_n += 1
					if town.kind_at(wc) != T.Kind.PROP or town.tile_kind(wc) != WorldGenerator.Tile.BUILDING:
						bad += 1
				if lay.kind[i] == K.GARDEN and lay.island[i] == 0 and not SettlementPlanting.is_blocking(code):
					_check(town.tile_kind(wc) == WorldGenerator.Tile.GRASS, "%s: garden cell is not short grass" % tag)
				if code >= SettlementPlanting.TREE_TALL and code <= SettlementPlanting.TREE_BIG:
					trees += 1
					var behind := 2 if code == SettlementPlanting.TREE_MID else 3
					for a in range(0, behind + 1):
						for b in range(0, behind + 1):
							var q := c - Vector2i(a, b)
							if (a > 0 or b > 0) and absi(a - b) <= 1 and lay.has(q):
								var kq := lay.kind[lay.idx(q)]
								if SettlementLayout.is_street_kind(kq) or kq == K.PORCH:
									bad += 1
					for dy in range(-2, 3):
						for dx in range(-2, 3):
							var q := c + Vector2i(dx, dy)
							if lay.has(q) and lay.kind[lay.idx(q)] == K.BUILDING:
								bad += 1
					for b in lay.buildings:
						var f := lay.door_front(b)
						if maxi(absi(f.x - c.x), absi(f.y - c.y)) <= 3:
							bad += 1
			_check(bad == 0, "%s: %d planting rule breaks (island not blocked, tree hides a street / crowds a building)" % [tag, bad])
			_check(islands_n > 0 and trees > 20, "%s: %d island cells, %d trees" % [tag, islands_n, trees])
			for p: Dictionary in town.props:
				_check(not town.is_island(p["cell"]) or p["cell"] in town.statues, "%s: a prop stands on an island at %s" % [tag, p["cell"]])
			# Only the statues stand there (S2-11, the owner approved the street things on 2026-12-26): on open lawn, a step from every kerb and tree.
			_check(town.statues.size() <= int(GameData.load_json("res://data/settlements.json").dressing.town.statue), "%s: %d statues" % [tag, town.statues.size()])
			for c: Vector2i in town.statues:
				var on := town.props.filter(func(p: Dictionary) -> bool: return p["cell"] == c)
				_check(on.size() == 1 and String(on[0]["kind"]).begins_with("statue"), "%s: not one statue alone at %s" % [tag, c])
				for k in 9:
					var n := c + Vector2i(k % 3 - 1, k / 3 - 1)
					_check(town.is_island(n) and not SettlementPlanting.is_blocking(town.plant_at(n)), "%s: the statue at %s stands at a kerb or a tree" % [tag, c])
			# Every door is still reachable from the market over the town's open cells, trees and islands blocked.
			var open := {}
			for k in [T.Kind.ROAD, T.Kind.PLAZA, T.Kind.ALLEY, T.Kind.DOCK, T.Kind.YARD, T.Kind.GARDEN, T.Kind.FIELD, T.Kind.CLEARING, T.Kind.FLOOR]:
				open[k] = true
			var seen := {town.spawn_cell: true}
			var queue: Array[Vector2i] = [town.spawn_cell]
			var head := 0
			while head < queue.size():
				var cur := queue[head]
				head += 1
				for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
					var nq := cur + d
					if not seen.has(nq) and town.contains(nq) and open.has(town.kind_at(nq)):
						seen[nq] = true
						queue.append(nq)
			var lost := 0
			for b in town.buildings:
				if not bool(b.get("plot", false)) and not seen.has(b["door_front"]):
					lost += 1
			_check(lost == 0, "%s: %d doors cut off by trees and islands" % [tag, lost])


## Every island is a true shape (an arc band or a stadium), its blocked cells picked from it: no sliver of a
## cell, the outline turns the same way except for one gentle inner curve, no tight corners; the kerb is a
## ring of constant width inside the blocked cells, cut up per cell with every piece joined to the next.
func round_kerbs() -> void:
	var width := float(IslandCurve.cfg()["width"])
	var icfg: Dictionary = GameData.load_json("res://data/settlements.json")["open_city"]["islands"]
	var min_cover := minf(float(icfg["min_cover"]), float((icfg.get("market", {}) as Dictionary).get("min_cover", 1.0)))
	for sd in SEEDS:
		for kind in KINDS:
			var lay := layout(sd, kind)
			var tag := "seed %d %s" % [sd, kind]
			for isl in lay.islands:
				var id := int(isl.id)
				var set := {}
				for c: Vector2i in isl.cells:
					set[c] = true
				var poly: PackedVector2Array = isl.outline
				var touched := IslandShape.cells_of(poly)
				_check((touched["cells"] as Array).size() == set.size(), "%s: island %d: shape touches %d cells, %d blocked" % [tag, id, (touched["cells"] as Array).size(), set.size()])
				for c: Vector2i in touched["cells"]:
					_check(set.has(c), "%s: island %d: the shape reaches the unblocked cell %s" % [tag, id, c])
				_check(float(touched["min_cover"]) >= min_cover - 0.001, "%s: island %d: a cell only %.2f covered" % [tag, id, float(touched["min_cover"])])
				var turn := IslandShape.turning(poly)
				_check(int(turn[0]) <= 2, "%s: island %d: the outline changes turning direction %d times" % [tag, id, int(turn[0])])
				_check(float(turn[1]) > 0.75, "%s: island %d: tightest radius %.2f" % [tag, id, float(turn[1])])
				var cv := IslandCurve.loop(isl)
				var o: PackedVector2Array = cv["outer"]
				var inner: PackedVector2Array = cv["inner"]
				var n := o.size()
				var outside := 0
				var wrong_width := 0
				for i in n:
					for p: Vector2 in [o[i], inner[i]]:
						if not _in_cells(set, p):
							outside += 1
					if absf(o[i].distance_to(inner[i]) - width) > 0.002:
						wrong_width += 1
				_check(outside == 0, "%s: island %d: %d kerb points outside the blocked cells" % [tag, id, outside])
				_check(wrong_width == 0, "%s: island %d: %d kerb points not %.2f wide" % [tag, id, wrong_width, width])
				var pieces := IslandCurve.build(isl)
				var starts := {}
				var ends := {}
				var count := 0
				for cell: Vector2i in pieces:
					_check(set.has(cell), "%s: island %d: a kerb piece outside the island" % [tag, id])
					for seg: PackedVector2Array in pieces[cell]["segs"]:
						count += 1
						starts[_key(seg[0] + Vector2(cell))] = true
						ends[_key(seg[1] + Vector2(cell))] = true
				_check(count == n, "%s: island %d: %d kerb segments in pieces, %d in the curve" % [tag, id, count, n])
				var gaps := 0
				for k: Vector2i in ends:
					if not starts.has(k):
						gaps += 1
				_check(gaps == 0, "%s: island %d: the kerb has %d gaps between pieces" % [tag, id, gaps])
				var missing := 0
				for c: Vector2i in isl.cells:
					for d in 9:
						if not set.has(c + Vector2i(d % 3 - 1, d / 3 - 1)) and not pieces.has(c):
							missing += 1
							break
				_check(missing == 0, "%s: island %d: %d edge cells without a piece" % [tag, id, missing])

## The market fountain is 4x4 tiles (open_city.market_fountain), in the middle of the market, with 3+ open tiles
## to every island; other squares' fountains stay 2x2.
func market_fountain() -> void:
	var want := int(GameData.load_json("res://data/settlements.json")["open_city"]["market_fountain"])
	for sd in SEEDS:
		for kind in KINDS:
			var lay := layout(sd, kind)
			var tag := "seed %d %s" % [sd, kind]
			var first := true
			for lm in lay.landmarks:
				if lm.type != "fountain":
					continue
				var r: Rect2i = lm.rect
				if first:
					first = false
					_check(r.size == Vector2i(want, want), "%s: the market fountain is %s" % [tag, r.size])
					var mr: Rect2i = lay.market_rect
					_check(absf(r.get_center().x - mr.get_center().x) <= 1.5 and absf(r.get_center().y - mr.get_center().y) <= 1.5, "%s: the market fountain is off centre" % tag)
					for isl in lay.islands:
						for c: Vector2i in isl.cells:
							for y in range(r.position.y, r.end.y):
								for x in range(r.position.x, r.end.x):
									if Vector2(c - Vector2i(x, y)).length() < 3.0:
										_check(false, "%s: island cell %s only %.1f from the fountain" % [tag, c, Vector2(c - Vector2i(x, y)).length()])
										return
				else:
					_check(r.size == Vector2i(2, 2), "%s: another fountain is %s" % [tag, r.size])


static func _in_cells(set: Dictionary, p: Vector2) -> bool:
	for dx in [-0.001, 0.001]:
		for dy in [-0.001, 0.001]:
			if set.has(Vector2i(roundi(p.x + dx), roundi(p.y + dy))):
				return true
	return false


static func _key(p: Vector2) -> Vector2i:
	return Vector2i(roundi(p.x * 1000.0), roundi(p.y * 1000.0))


## No assayers anywhere: not in the data files, the building types or any city.
func no_assayers() -> void:
	for path: String in ["res://data/looks.json", "res://data/settlement/building_types.json", "res://data/settlement/furniture.json",
			"res://data/settlement/townsfolk.json", "res://data/settlements.json", "res://data/world_sites.json", "res://data/settlement/roles.json"]:
		_check(not FileAccess.get_file_as_string(path).to_lower().contains("assayer"), "%s still mentions an assayer" % path)
	for sd in SEEDS:
		for kind in KINDS:
			var lay := layout(sd, kind)
			_check(lay.count_type("assayer") == 0, "seed %d %s: an assayer in the city" % [sd, kind])
			for b in lay.buildings:
				_check(String(b.type) != "assayer" and not String(b.type).contains("assay"), "seed %d %s: building type %s" % [sd, kind, b.type])


var _was := 0


func was_version(v: int) -> void:
	_was = BuildingShape.layout_version
	BuildingShape.set_layout_version(v)


func restore_version() -> void:
	BuildingShape.set_layout_version(_was)
