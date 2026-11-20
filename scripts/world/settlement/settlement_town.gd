class_name SettlementTown
extends RefCounted
## The procedural Settlement (roadmap 14.3) seen through the old town API, so the rest of the
## game (economy, brain, hero, crafting, housing, quests, NPCs, map, HUD, roads) keeps working
## unchanged until 14.6 moves it to service lookups. Used for the home city at the world origin
## and for every village.
##
## What it adds to the layout:
##  - per-cell kinds in the old vocabulary (Kind), which WorldGenerator turns into tiles;
##  - old-style building dicts: rect, door, door_front, door_side, interior (one floor area
##    inside the wall ring), inside (the cell just inside the door), seats (taverns), stories
##    (1, or 2 for the Mages' Guild, whose library is upstairs), plus placeholder drawing hints
##    (box_stories, district, level);
##  - furniture as blocking props (the old placement rules per building), landmarks (fountains,
##    gallows, wells, market stalls) and hitching posts;
##  - townsfolk (data/settlement/townsfolk.json) with routines;
##  - wall pieces (walls, towers, gatehouses, water gates) for the placeholder blocks;
##  - the relief (height levels, ramps) for SettlementRelief, and a soft edge (feather).
## Old building ids ("bank", "tavern", ...) resolve through the catalogue's aliases
## (data/settlement/building_types.json). Pure data, deterministic from the layout.

enum Kind { NONE, ROAD, PLAZA, YARD, BUILDING, CLEARING, GARDEN, FIELD, PROP, FLOOR, PASTURE, WATER, ROCK, WALL, ALLEY, DOCK }

const PEOPLE_PATH := "res://data/settlement/townsfolk.json"
const FACING_SIDE := {"N": "-y", "S": "+y", "E": "+x", "W": "-x"}
## Old town building ids the game looks up (economy, crafting, brain, hero, --start).
const OLD_IDS: Array[String] = ["tavern", "bank", "general_store", "provisioner", "blacksmith", "carpenter",
	"bowyer", "tailor", "healer", "warriors_guild", "mages_guild", "rangers_guild", "stables"]
## Buildings whose game logic needs an upper floor (the Mages' Guild's library).
const UPSTAIRS_IDS: Array[String] = ["mages_guild"]
## Cells between ramps along a terrace edge (at most this far to the nearest way up or down).
const RAMP_GAP := 5
const NO_CELL := Vector2i(-1048576, -1048576)  ## "no cell" from _door_along_wall

var settlement: Settlement
var layout: SettlementLayout
var origin: Vector2i
var is_village := false
var town_name := "Home"

# --- the old Town API -------------------------------------------------------------------
var bounds: Rect2i  # the whole site
var clearing: Rect2i  # (the same: the settlement's land)
var plaza: Rect2i  # the market square (a village's green)
var spawn_cell: Vector2i
var buildings: Array[Dictionary] = []  # index = settlement building id
var outbuildings: Array[Dictionary] = []  # (none: every building is in `buildings`)
var npc_specs: Array[Dictionary] = []
var props: Array[Dictionary] = []  # {cell, kind}
var exits: Array[Dictionary] = []  # {cell, dir}: where main streets reach the land outside
var gates: Array[Vector2i] = []  # one walkable cell in each town gate (empty: no wall)
var wall_rect := Rect2i()
var animals: Array[Dictionary] = []
var field_cells: Dictionary = {}  # cell -> [crop, rows along y, variant] (TerrainArt.field_tile)
## Placeholder blocks for the fortifications: {rect, kind: wall|tower|gatehouse|water_gate, level, owner}.
var wall_pieces: Array[Dictionary] = []

var _k := PackedByteArray()  # per layout cell: Kind
var _relief := PackedByteArray()  # per layout cell: relief byte (Heights)
var _relief_rect := Rect2i()  # world cells holding all non-zero relief
var _relief_blocks: Dictionary = {}  # Vector2i (16-cell block, world) -> true where relief is
var _feather := PackedByteArray()  # per layout cell: 0..255
var _walled_in := PackedByteArray()  # per layout cell: 1 = within the town wall (castle included)
var _by_id: Dictionary = {}  # old id or type -> building index (nearest the spawn)
var _rng := RandomNumberGenerator.new()

static var _home_cache: Dictionary = {}  # world seed -> SettlementTown
static var _village_cache: Dictionary = {}  # hash(seed, location id) -> SettlementTown (pure data, shared)
const VILLAGE_CACHE_MAX := 256
static var _people: Dictionary = {}


static func people() -> Dictionary:
	if _people.is_empty():
		_people = GameData.load_json(PEOPLE_PATH)
	return _people


## The home city of `gen`'s world: a city laid out on the land round the origin (cached per seed).
static func home(gen: WorldGenerator) -> SettlementTown:
	if _home_cache.has(gen.world_seed):
		return _home_cache[gen.world_seed]
	var data := GameData.load_json(Settlement.LAYOUT_DATA_PATH)
	var size := SettlementLayout.site_size_for("city", data)
	var at := -size / 2
	var site := SiteSampler.sample(gen, at, size)
	var st := Settlement.new(SettlementLayout.generate(hash([gen.world_seed, "city"]), "city", site, data), at)
	var t := SettlementTown.new(st, gen._home_town_name(gen.world_seed), false, hash([gen.world_seed, "city_people"]))
	if _home_cache.size() >= 3:
		_home_cache.clear()
	_home_cache[gen.world_seed] = t
	return t


## A village laid out on the land round `centre`.
static func village(gen: WorldGenerator, centre: Vector2i, poi_id: Vector2i, village_name: String) -> SettlementTown:
	var key := hash([gen.world_seed, poi_id, centre, village_name])
	if _village_cache.has(key):
		return _village_cache[key]
	var data := GameData.load_json(Settlement.LAYOUT_DATA_PATH)
	var size := SettlementLayout.site_size_for("village", data)
	var at := centre - size / 2
	var site := SiteSampler.sample(gen, at, size, 2)
	# A village must have its tavern and green: if the land won't take them, try again on
	# levelled ground, then with other dice (all still from the world seed).
	var lay: SettlementLayout = null
	for attempt in 4:
		if attempt == 1:
			site.height.fill(0)
			for i in site.height.size():
				if site.rock[i] == 1:
					site.height[i] = 3
		lay = SettlementLayout.generate(hash([gen.world_seed, "village", poi_id, attempt]) if attempt > 0 else hash([gen.world_seed, "village", poi_id]), "village", site, data)
		if lay.problems.is_empty() and lay.count_type("tavern") > 0:
			break
	var st := Settlement.new(lay, at)
	var t := SettlementTown.new(st, village_name, true, hash([gen.world_seed, "village_people", poi_id]))
	if _village_cache.size() >= VILLAGE_CACHE_MAX:
		_village_cache.clear()
	_village_cache[key] = t
	return t


func _init(the_settlement: Settlement, the_name: String, village_tier: bool, people_seed: int) -> void:
	settlement = the_settlement
	layout = settlement.layout
	origin = settlement.origin
	is_village = village_tier
	town_name = the_name
	_rng.seed = people_seed
	bounds = settlement.bounds()
	clearing = bounds
	plaza = Rect2i(layout.market_rect.position + origin, layout.market_rect.size)
	_paint_kinds()
	_make_buildings()
	_add_landmarks()
	_make_fields()
	_make_walls()
	_make_walled_in()
	_make_exits()
	_make_relief()
	_make_feather()
	spawn_cell = _clear_spawn(settlement.spawn_cell())
	_make_people()


# --- cells ------------------------------------------------------------------------------------

func _li(c: Vector2i) -> int:
	return layout.idx(c - origin)


func _has(c: Vector2i) -> bool:
	return layout.has(c - origin)


func _paint_kinds() -> void:
	var K := SettlementLayout.Kind
	var lut := PackedByteArray()
	lut.resize(SettlementLayout.KIND_NAMES.size())
	lut.fill(Kind.CLEARING)
	lut[K.WATER] = Kind.WATER
	lut[K.ROCK] = Kind.ROCK
	lut[K.WALL] = Kind.WALL
	lut[K.TOWER] = Kind.WALL
	lut[K.WATER_GATE] = Kind.WATER
	for k in [K.GATE, K.MAIN, K.SIDE]:
		lut[k] = Kind.ROAD
	lut[K.PLAZA] = Kind.PLAZA
	lut[K.ALLEY] = Kind.ALLEY
	lut[K.MINE] = Kind.ALLEY
	lut[K.YARD] = Kind.YARD
	lut[K.GARDEN] = Kind.GARDEN
	lut[K.BUILDING] = Kind.BUILDING
	lut[K.FIELD] = Kind.FIELD
	lut[K.DOCK] = Kind.DOCK
	lut[K.BRIDGE] = Kind.DOCK
	_k.resize(layout.kind.size())
	for i in layout.kind.size():
		_k[i] = lut[layout.kind[i]]


func _set_kind(c: Vector2i, k: int) -> void:
	if _has(c):
		_k[_li(c)] = k


func _kind(c: Vector2i) -> int:
	return _k[_li(c)] if _has(c) else Kind.NONE


## True for any cell of the settlement's land.
func contains(cell: Vector2i) -> bool:
	return bounds.has_point(cell)


func kind_at(cell: Vector2i) -> int:
	return _kind(cell)


## The tile a cell is generated as (WorldGenerator.Tile), or -1 for open, cleared ground.
func tile_kind(cell: Vector2i) -> int:
	match _kind(cell):
		Kind.ROAD, Kind.PLAZA, Kind.ALLEY:
			return WorldGenerator.Tile.ROAD
		Kind.DOCK, Kind.FLOOR:
			return WorldGenerator.Tile.FLOOR  # quays, piers and bridges are planks
		Kind.BUILDING, Kind.PROP, Kind.WALL:
			return WorldGenerator.Tile.BUILDING
		Kind.GARDEN:
			return WorldGenerator.Tile.TALL_GRASS
		Kind.FIELD:
			return WorldGenerator.Tile.SAND
		Kind.WATER:
			return WorldGenerator.Tile.WATER
		Kind.ROCK:
			return WorldGenerator.Tile.ROCK
		Kind.YARD:
			return WorldGenerator.Tile.GRASS
	return -1


## A street cell (main, side street, alley, plaza, gate, quay or bridge).
func is_street(cell: Vector2i) -> bool:
	var k := _kind(cell)
	return k == Kind.ROAD or k == Kind.PLAZA or k == Kind.ALLEY or k == Kind.DOCK


## main | side | alley | none (Settlement.cell_info's street class).
func street_class(cell: Vector2i) -> String:
	if not _has(cell):
		return Settlement.STREET_NONE
	return settlement._street_lut[layout.kind[_li(cell)]]


## How far inside the settlement's land a cell is (negative: outside, by that many).
func edge_distance(cell: Vector2i) -> float:
	if bounds.has_point(cell):
		return float(mini(mini(cell.x - bounds.position.x, cell.y - bounds.position.y), mini(bounds.end.x - 1 - cell.x, bounds.end.y - 1 - cell.y)))
	var dx := maxi(bounds.position.x - cell.x, cell.x - (bounds.end.x - 1))
	var dy := maxi(bounds.position.y - cell.y, cell.y - (bounds.end.y - 1))
	return -float(maxi(dx, dy))


## 0 outside, 1 among the streets and buildings, fading in between where the cleared land
## gives way to the wild.
func feather(cell: Vector2i) -> float:
	if not _has(cell):
		return 0.0
	return _feather[_li(cell)] / 255.0


## Distance from built land (a chamfer transform), fading over 16 cells, and to 0 at the rim.
func _make_feather() -> void:
	var w := layout.size.x
	var h := layout.size.y
	var n := w * h
	var d := PackedInt32Array()
	d.resize(n)
	var far := 1 << 20
	for i in n:
		var k := _k[i]
		d[i] = far if (k == Kind.CLEARING or k == Kind.WATER or k == Kind.ROCK) else 0
	for y in h:
		for x in w:
			var i := y * w + x
			var v := d[i]
			if x > 0:
				v = mini(v, d[i - 1] + 3)
			if y > 0:
				v = mini(v, d[i - w] + 3)
				if x > 0:
					v = mini(v, d[i - w - 1] + 4)
				if x < w - 1:
					v = mini(v, d[i - w + 1] + 4)
			d[i] = v
	for y in range(h - 1, -1, -1):
		for x in range(w - 1, -1, -1):
			var i := y * w + x
			var v := d[i]
			if x < w - 1:
				v = mini(v, d[i + 1] + 3)
			if y < h - 1:
				v = mini(v, d[i + w] + 3)
				if x < w - 1:
					v = mini(v, d[i + w + 1] + 4)
				if x > 0:
					v = mini(v, d[i + w - 1] + 4)
			d[i] = v
	_feather.resize(n)
	for y in h:
		for x in w:
			var i := y * w + x
			var dist := d[i] / 3.0
			var f := clampf(1.0 - (dist - 4.0) / 16.0, 0.0, 1.0)
			var rim := mini(mini(x, y), mini(w - 1 - x, h - 1 - y))
			f *= clampf(rim / 6.0, 0.0, 1.0)
			_feather[i] = int(round(f * 255.0))


# --- buildings ----------------------------------------------------------------------------------

func _make_buildings() -> void:
	var spawn := settlement.spawn_cell()
	var staff: Dictionary = people().get("staff", {})
	var reach := _door_reach(spawn)  # where a moved door may open onto (never a closed-in pocket)
	var alias_of := {}  # building id -> old id
	for old in OLD_IDS:
		var sb := settlement.building_for_alias(old)
		if not sb.is_empty():
			alias_of[int(sb.id)] = old
	for sb in settlement.buildings:
		var id := int(sb.id)
		var rect: Rect2i = sb.rect
		var door: Vector2i = sb.door
		var front: Vector2i = sb.door_front
		var old := String(alias_of.get(id, ""))
		var type := String(sb.type)
		var bid := old if old != "" else type
		var label := String((staff.get(old, {}) as Dictionary).get("name", "")) if old != "" else ""
		var b := {
			"id": bid, "type": type, "sid": id,
			"name": label if label != "" else ("House" if type in ["house", "shack", "villa", "manor", "farmhouse"] else type.capitalize()),
			"label": label, "sign": String((staff.get(old, {}) as Dictionary).get("sign", "")),
			"rect": rect, "door": door, "door_front": front, "door_side": FACING_SIDE.get(String(sb.facing), "+y"),
			"stories": 2 if old in UPSTAIRS_IDS else 1, "box_stories": maxi(1, int(sb.stories)),
			"district": String(sb.district), "landmark": bool(sb.landmark), "open_at_night": bool(sb.open_at_night),
			"level": int(layout.height[layout.idx(rect.position - origin)]), "placeholder": true,
		}
		if type == "plot_for_sale":
			b["plot"] = true  # an empty plot for a house (14.7): nothing stands there yet
			buildings.append(b)
			continue
		var interior := rect.grow(-1)
		var inward := door - front
		if interior.has_area() and not interior.has_point(door + inward):
			# A door in a corner of the wall ring: move it along its wall to the nearest cell that
			# opens onto the floor, keeping it on the street.
			var moved := _door_along_wall(rect, door, -inward, reach)
			if moved == NO_CELL:
				# Nothing open along that wall (packed lots): try the other wall at this corner.
				var out2 := Vector2i.ZERO
				if inward.x != 0:
					out2 = Vector2i(0, 1) if door.y == rect.end.y - 1 else (Vector2i(0, -1) if door.y == rect.position.y else Vector2i.ZERO)
				else:
					out2 = Vector2i(1, 0) if door.x == rect.end.x - 1 else (Vector2i(-1, 0) if door.x == rect.position.x else Vector2i.ZERO)
				if out2 != Vector2i.ZERO:
					moved = _door_along_wall(rect, door, out2, reach)
					if moved != NO_CELL:
						inward = -out2
						b["door_side"] = {Vector2i(0, -1): "-y", Vector2i(0, 1): "+y", Vector2i(1, 0): "+x", Vector2i(-1, 0): "-x"}[out2]
			if moved != NO_CELL:
				door = moved
				front = door - inward
				b["door"] = door
				b["door_front"] = front
		if interior.has_area() and interior.has_point(door + inward):
			b["interior"] = interior
			b["inside"] = door + inward
			for y in range(rect.position.y, rect.end.y):
				for x in range(rect.position.x, rect.end.x):
					var c := Vector2i(x, y)
					_set_kind(c, Kind.FLOOR if interior.has_point(c) else Kind.BUILDING)
			_set_kind(door, Kind.FLOOR)
		buildings.append(b)
		if not _by_id.has(type) or _d2(b, spawn) < _d2(buildings[int(_by_id[type])], spawn):
			_by_id[type] = buildings.size() - 1
	for id: int in alias_of:
		_by_id[String(alias_of[id])] = id  # (an old id always means its alias)
	# Furniture (after every floor is painted).
	for b in buildings:
		if not b.has("interior"):
			continue
		var t := String(b["type"])
		if t in ["tavern", "inn"]:
			_furnish_tavern(b)
		else:
			_furnish(b)
		if int(b["stories"]) >= 2:
			_add_prop(Upstairs.stairs(b, 0), "stairs", false)


## The cell of the wall facing `out` (a unit step) nearest `door` that is not a corner of
## `rect` and whose outside neighbour joins the street network (`reach` 1), or failing that open
## ground reachable from the spawn (`reach` 2). NO_CELL when there is none: a front in a pocket
## closed in by other buildings is never picked.
func _door_along_wall(rect: Rect2i, door: Vector2i, out: Vector2i, reach: PackedByteArray) -> Vector2i:
	var along := Vector2i(absi(out.y), absi(out.x))
	var best := NO_CELL
	var best_score := 1 << 30
	for t in range(-maxi(rect.size.x, rect.size.y), maxi(rect.size.x, rect.size.y) + 1):
		var c := door + along * t
		if not rect.has_point(c) or not rect.grow(-1).has_point(c - out) or not _has(c + out):
			continue
		var score := absi(t)
		match reach[_li(c + out)]:
			1: pass
			2: score += 100
			_: continue
		if score < best_score:
			best_score = score
			best = c
	return best


## Per layout cell: 1 = on the street network reachable from the spawn and the gates (streets,
## yards, gardens, mud, porches), 2 = other open ground (grass, fields) reachable from there,
## 0 = neither (buildings, walls, water, rock, closed-in pockets). Steps keep to one height level,
## except street to street (one level, where the relief puts ramps and stairs).
func _door_reach(spawn: Vector2i) -> PackedByteArray:
	var L := SettlementLayout.Kind
	var tier := PackedByteArray()  # per Kind: 1 street network, 2 open ground, 0 blocked
	tier.resize(SettlementLayout.KIND_NAMES.size())
	for k in tier.size():
		if SettlementLayout.is_street_kind(k) or k in [L.YARD, L.GARDEN, L.MUD, L.PORCH]:
			tier[k] = 1
		elif k in [L.GRASS, L.FIELD, L.MINE]:
			tier[k] = 2
	var reach := PackedByteArray()
	reach.resize(layout.kind.size())
	var queue: Array[int] = []
	var starts := layout.gate_cells()
	if _has(spawn):
		starts.append(_li(spawn))
	for i in starts:
		if reach[i] == 0:
			reach[i] = 1
			queue.append(i)
	for pass_tier in [1, 2]:
		if pass_tier == 2:
			queue = []
			for i in reach.size():
				if reach[i] == 1:
					queue.append(i)
		_reach_flood(reach, queue, tier, pass_tier)
	return reach


func _reach_flood(reach: PackedByteArray, queue: Array[int], tier: PackedByteArray, max_tier: int) -> void:
	var w := layout.size.x
	var n := layout.kind.size()
	var kind := layout.kind
	var height := layout.height
	var head := 0
	while head < queue.size():
		var i := queue[head]
		head += 1
		var x := i % w
		var hi := int(height[i])
		var street_i := SettlementLayout.is_street_kind(kind[i])
		for qi in [i - w, i + w, i - 1 if x > 0 else -1, i + 1 if x < w - 1 else -1]:
			if qi < 0 or qi >= n or reach[qi] != 0:
				continue
			var t := tier[kind[qi]]
			if t == 0 or t > max_tier:
				continue
			var dh := absi(int(height[qi]) - hi)
			if dh > 1 or (dh == 1 and not (street_i and SettlementLayout.is_street_kind(kind[qi]))):
				continue
			reach[qi] = max_tier
			queue.append(qi)


static func _d2(b: Dictionary, c: Vector2i) -> int:
	var d: Vector2i = (b["door_front"] as Vector2i) - c
	return d.x * d.x + d.y * d.y


## The main building of a role: the one an old town building id ("bank", "healer", ...) stands
## for (staffed by the townsfolk), or the one of a type nearest the market ("castle", "barn",
## ...), or {}. For setting the town up (staff, routines) and developer options only: the game
## asks service_nearest, since a city has several of most kinds (roadmap 14.6).
func building_named(id: String) -> Dictionary:
	if _by_id.has(id):
		return buildings[int(_by_id[id])]
	return {}


# --- services (roadmap 14.6) ----------------------------------------------------------------------

const SERVICES_PATH := "res://data/settlement/services.json"
static var _services: Dictionary = {}

var _svc_lists: Dictionary = {}  # service -> Array[int] (building indexes)
var _svc_fields: Dictionary = {}  # "service|locked ids" -> [PackedInt32Array steps, PackedInt32Array owner]
var _walk_open := PackedByteArray()  # per layout cell: 1 = open ground the walk fields cross
var _entries: Array[Vector2i] = []  # layout cells of the gates and the lanes out (ways in from outside)


static func services_data() -> Dictionary:
	if _services.is_empty():
		_services = GameData.load_json(SERVICES_PATH)
	return _services


## The catalogue service tag behind a game service ("bank" -> "bank", "healer" -> "heal", ...);
## any other name is taken as a catalogue tag itself ("shop", "smelt", ...).
static func service_tag(service: String) -> String:
	return String((services_data().get("services", {}) as Dictionary).get(service, service))


## True when building `b` (a building dict of any settlement) offers `service`.
static func offers(b: Dictionary, service: String) -> bool:
	if b.is_empty() or bool(b.get("plot", false)):
		return false
	return (Settlement.type_info(String(b.get("type", ""))).get("services", []) as Array).has(service_tag(service))


## The game services (services.json ids) building `b` offers.
static func services_of(b: Dictionary) -> Array[String]:
	var out: Array[String] = []
	for s: String in (services_data().get("services", {}) as Dictionary):
		if offers(b, s):
			out.append(s)
	return out


## The nearest open building offering `service` for someone at `from` in `gen`'s world: in the
## village `from` is in when it offers it, else in the home city (a village has a tavern and
## farmsteads only: for the bank, the shops and the guilds it's the walk to the city). {} when
## neither has one open and reachable. opts as service_nearest, plus "open_now" (default true:
## skip doors gen.interiors has locked).
static func find_service(gen: WorldGenerator, service: String, from: Vector2i, opts: Dictionary = {}) -> Dictionary:
	var o := opts.duplicate()
	if bool(o.get("open_now", true)) and not o.has("interiors"):
		o["interiors"] = gen.interiors
	var home_town := gen.town
	if home_town != null and not home_town.contains(from):
		var p := gen.pois.poi_at(from)
		var vt: Variant = p.get("town", null)
		if vt is SettlementTown and vt != home_town:
			var b := (vt as SettlementTown).service_nearest(service, from, o)
			if not b.is_empty():
				return b
	return home_town.service_nearest(service, from, o) if home_town != null else {}


## Every building of this settlement offering `service` (none for a plot).
func service_all(service: String) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for i: int in _service_ids(service):
		out.append(buildings[i])
	return out


func has_service(service: String) -> bool:
	return not _service_ids(service).is_empty()


func _service_ids(service: String) -> Array[int]:
	if _svc_lists.has(service):
		return _svc_lists[service]
	var ids: Array[int] = []
	for i in buildings.size():
		if offers(buildings[i], service):
			ids.append(i)
	_svc_lists[service] = ids
	return ids


## The building offering `service` whose door is the fewest steps from `from` (a world cell),
## walking this settlement's open ground (streets, yards, open land; height steps as the movement
## rules allow), or {} when it has none.
## opts:
##  - "interiors": Interiors: skip doors it says are locked now (shops and homes at night, 14.4);
##  - "reachable" (default true): only doors the walk reaches from `from`; false falls back to the
##    nearest in a straight line when none is reachable.
## From inside a building the walk starts at its door; from outside the settlement's land, at
## the gate or lane out that makes the shortest trip (straight line to it, then the walk).
## Each service has a walk field from all its open doors at once, made on first use and kept
## (one per set of locked doors), so a query is a few lookups.
func service_nearest(service: String, from: Vector2i, opts: Dictionary = {}) -> Dictionary:
	var ids := _service_ids(service)
	if ids.is_empty():
		return {}
	var open_ids: Array[int] = []
	var ins: Interiors = opts.get("interiors", null)
	for i in ids:
		if ins == null or not ins.is_locked(buildings[i]):
			open_ids.append(i)
	if open_ids.is_empty():
		return {}
	var field := _service_field(service, open_ids)
	var hit := _field_lookup(field, from)
	if hit >= 0:
		return buildings[hit]
	if bool(opts.get("reachable", true)):
		return {}
	var best := -1
	var best_d := 1 << 62
	for i in open_ids:
		var d := _d2(buildings[i], from)
		if d < best_d:
			best_d = d
			best = i
	return buildings[best]


## Steps from `from` to the door of the nearest open building offering `service` (as
## service_nearest walks it), or -1 when none is reachable.
func service_steps(service: String, from: Vector2i, opts: Dictionary = {}) -> int:
	var b := service_nearest(service, from, opts)
	if b.is_empty():
		return -1
	var field := _service_field(service, _open_of(service, opts))
	return _field_steps(field, from)


func _open_of(service: String, opts: Dictionary) -> Array[int]:
	var out: Array[int] = []
	var ins: Interiors = opts.get("interiors", null)
	for i in _service_ids(service):
		if ins == null or not ins.is_locked(buildings[i]):
			out.append(i)
	return out


## The owner (building index) of the walk field at `from`, or -1.
func _field_lookup(field: Array, from: Vector2i) -> int:
	var at := _field_start(field, from)
	return -1 if at < 0 else int((field[1] as PackedInt32Array)[at])


func _field_steps(field: Array, from: Vector2i) -> int:
	var at := _field_start(field, from)
	if at < 0:
		return -1
	var steps := int((field[0] as PackedInt32Array)[at])
	if not _has(from) or _li(from) != at:
		steps += roundi(Vector2(from - (layout.cell(at) + origin)).length())  # (to where the walk starts)
	return steps


## The layout cell the walk from `from` starts at (reached by the field), or -1.
func _field_start(field: Array, from: Vector2i) -> int:
	var steps: PackedInt32Array = field[0]
	if _has(from):
		var i := _li(from)
		if steps[i] >= 0:
			return i
		# In a building (or on its furniture): from its door.
		var o := int(layout.occupant[i]) - 1
		if o >= 0 and o < buildings.size():
			var df: Vector2i = buildings[o]["door_front"]
			if _has(df) and steps[_li(df)] >= 0:
				return _li(df)
		# On a wall, a fountain or the like: the nearest reached cell round it.
		for r in range(1, 4):
			for dy in range(-r, r + 1):
				for dx in range(-r, r + 1):
					if maxi(absi(dx), absi(dy)) != r:
						continue
					var q := from + Vector2i(dx, dy)
					if _has(q) and steps[_li(q)] >= 0:
						return _li(q)
		if inside_walls(from):
			return -1
	# Outside (or on a patch the walk doesn't reach): in by the gate or lane that makes the
	# shortest trip.
	var best := -1
	var best_d := INF
	for e in _entries:
		var i := layout.idx(e)
		if steps[i] < 0:
			continue
		var d := Vector2(from - (e + origin)).length() + float(steps[i])
		if d < best_d:
			best_d = d
			best = i
	return best


## A walk (4 ways) over open ground from the doors of `open_ids` at once: per layout cell the
## steps to the nearest of them and which one (-1 where the walk doesn't reach).
func _service_field(service: String, open_ids: Array[int]) -> Array:
	var key := "%s|%s" % [service, open_ids]
	if _svc_fields.has(key):
		return _svc_fields[key]
	if _walk_open.is_empty():
		_make_walk_open()
	var n := _k.size()
	var w := layout.size.x
	var steps := PackedInt32Array()
	steps.resize(n)
	steps.fill(-1)
	var owner := PackedInt32Array()
	owner.resize(n)
	owner.fill(-1)
	var queue := PackedInt32Array()
	for id in open_ids:
		var df: Vector2i = buildings[id]["door_front"]
		if not _has(df):
			continue
		var i := _li(df)
		if steps[i] < 0:
			steps[i] = 0
			owner[i] = id
			queue.append(i)
	var head := 0
	var relief := _relief
	var open := _walk_open
	var back: Array[Vector2i] = [Vector2i(-1, 0), Vector2i(1, 0), Vector2i(0, -1), Vector2i(0, 1)]  # q -> i, per DIRS
	var nbr := PackedInt32Array([0, 0, 0, 0])
	while head < queue.size():
		var i := queue[head]
		head += 1
		var x := i % w
		var ri := relief[i]
		var si := steps[i] + 1
		var oi := owner[i]
		nbr[0] = i + 1 if x < w - 1 else -1
		nbr[1] = i - 1 if x > 0 else -1
		nbr[2] = i + w if i + w < n else -1
		nbr[3] = i - w
		for di in 4:
			var q := nbr[di]
			if q < 0 or open[q] == 0 or steps[q] >= 0:
				continue
			var rq := relief[q]
			if (ri != rq or ri > 3) and not Heights.edge_open(rq, ri, back[di], 0, 0):
				continue  # (walking from q to i, as the hero would come)
			steps[q] = si
			owner[q] = oi
			queue.append(q)
	var field := [steps, owner]
	if _svc_fields.size() >= int(services_data().get("field_cache_max", 48)):
		_svc_fields.clear()
	_svc_fields[key] = field
	return field


## Which layout cells the walk fields cross (outdoor open ground), and the ways in from outside.
func _make_walk_open() -> void:
	var n := _k.size()
	_walk_open.resize(n)
	for i in n:
		var k := _k[i]
		_walk_open[i] = 1 if (k == Kind.ROAD or k == Kind.PLAZA or k == Kind.ALLEY or k == Kind.DOCK or k == Kind.YARD \
			or k == Kind.GARDEN or k == Kind.FIELD or k == Kind.CLEARING) else 0
	_entries.clear()
	for g in gates:
		_entries.append(g - origin)
	for e in exits:
		if not _entries.has(Vector2i(e["cell"]) - origin):
			_entries.append(Vector2i(e["cell"]) - origin)
	# The rim of the land, every few cells: open ground anywhere round a village (or a city
	# without a wall) is a way in.
	var w := layout.size.x
	var h := layout.size.y
	for x in range(0, w, 4):
		for y in [0, h - 1]:
			if _walk_open[y * w + x] == 1 and _walled_in[y * w + x] == 0:
				_entries.append(Vector2i(x, y))
	for y in range(0, h, 4):
		for x in [0, w - 1]:
			if _walk_open[y * w + x] == 1 and _walled_in[y * w + x] == 0:
				_entries.append(Vector2i(x, y))


## The building whose footprint holds `cell`, or {}.
func building_at(cell: Vector2i) -> Dictionary:
	if not _has(cell):
		return {}
	var o := int(layout.occupant[_li(cell)]) - 1
	if o < 0 or o >= buildings.size() or bool(buildings[o].get("plot", false)):
		return {}
	return buildings[o]


func _add_prop(c: Vector2i, kind: String, blocking: bool) -> void:
	props.append({"cell": c, "kind": kind})
	if blocking:
		_set_kind(c, Kind.PROP)


## What stands inside each kind of building (placeholder furniture), most important first.
const FURNITURE := {
	"blacksmith": ["forge", "anvil", "tool_rack", "ingot_pile", "barrel", "grindstone"],
	"bank": ["counter", "strongbox", "strongbox", "bookshelf", "chest"],
	"general_store": ["counter", "shelf", "shelf", "crates", "barrel", "sacks"],
	"provisioner": ["counter", "barrel", "sacks", "barrel", "table", "crates"],
	"carpenter": ["workbench", "lumber", "tool_rack", "sawhorse", "barrel"],
	"bowyer": ["workbench", "bow_rack", "lumber", "target", "barrel"],
	"tailor": ["loom", "cloth_bolts", "table", "shelf", "spinning_wheel"],
	"healer": ["bed", "bed", "table", "herbs", "cauldron"],
	"warriors_guild": ["weapon_rack", "dummy", "armor_stand", "dummy", "table"],
	"mages_guild": ["bookshelf", "bookshelf", "cauldron", "orb", "table"],
	"rangers_guild": ["target", "bow_rack", "table", "barrel", "target"],
	"house": ["bed", "table", "hearth", "chest"],
}
## Layout building types furnished like an old one.
const FURNISH_AS := {
	"shack": "house", "villa": "house", "manor": "house", "farmhouse": "house", "miners_hut": "house",
	"shop": "general_store", "baker": "provisioner", "jeweler": "bank", "weaver": "tailor", "cooper": "carpenter",
	"hospital": "healer", "barracks": "warriors_guild", "armoury": "warriors_guild", "scribe": "mages_guild",
	"alchemist": "mages_guild", "smelter": "blacksmith", "storehouse": "provisioner", "warehouse": "provisioner",
}


## Furniture along the back and side walls of a building's floor, keeping the doorway, the spot
## just inside it and a way through clear. Pieces are blocking props.
func _furnish(b: Dictionary) -> void:
	var key := String(b["id"])
	if not FURNITURE.has(key):
		key = String(FURNISH_AS.get(String(b["type"]), b["type"]))
	var list: Array = FURNITURE.get(key, [])
	var interior: Rect2i = b["interior"]
	if list.is_empty() or not interior.has_area():
		return
	var out := (b["door_front"] as Vector2i) - (b["door"] as Vector2i)  # towards the street
	var across := Vector2i(absi(out.y), absi(out.x))
	var inside: Vector2i = b["inside"]
	var back: Array[Vector2i] = []
	var sides: Array[Vector2i] = []
	for y in range(interior.position.y, interior.end.y):
		for x in range(interior.position.x, interior.end.x):
			var c := Vector2i(x, y)
			if not interior.has_point(c + out):
				continue  # the front row stays clear
			if maxi(absi(c.x - inside.x), absi(c.y - inside.y)) <= 1:
				continue
			if int(b.get("stories", 1)) >= 2 and (c == Upstairs.stairs(b, 0) or c == Upstairs.landing(b, 0)):
				continue  # the stairs, and the step off them
			if not interior.has_point(c - out):
				back.append(c)
			elif not interior.has_point(c + across) or not interior.has_point(c - across):
				sides.append(c)
	var mid := Vector2(interior.get_center())
	back.sort_custom(func(a: Vector2i, c: Vector2i) -> bool: return Vector2(a).distance_to(mid) < Vector2(c).distance_to(mid))
	sides.sort_custom(func(a: Vector2i, c: Vector2i) -> bool: return a.x * out.x + a.y * out.y < c.x * out.x + c.y * out.y)
	var spots := back + sides
	var most := mini(list.size(), maxi(1, interior.get_area() / 3))
	for i in mini(most, spots.size()):
		_add_prop(spots[i], String(list[i]), true)


## The tavern floor: a bar with stools along the back wall (a keg and the hearth at its ends),
## round tables with chairs, booths along the side walls, the front row and the way in clear.
## Seats go in b["seats"] as {cell, face} for patrons (and the hero).
func _furnish_tavern(b: Dictionary) -> void:
	var interior: Rect2i = b["interior"]
	var out: Vector2i = (b["door_front"] as Vector2i) - (b["door"] as Vector2i)
	var across := Vector2i(absi(out.y), absi(out.x))
	var inside: Vector2i = b["inside"]
	var back0 := Vector2i(99999, 99999)
	for y in range(interior.position.y, interior.end.y):
		for x in range(interior.position.x, interior.end.x):
			var c := Vector2i(x, y)
			if interior.has_point(c - out):
				continue
			if back0.x == 99999 or c.x * across.x + c.y * across.y < back0.x * across.x + back0.y * across.y:
				back0 = c
	var depth := interior.size.y if out.y != 0 else interior.size.x
	var width := interior.size.x if out.y != 0 else interior.size.y
	var door_l := (inside - back0).x * across.x + (inside - back0).y * across.y
	var at := func(d: int, l: int) -> Vector2i: return back0 + out * d + across * l
	var free := func(d: int, l: int) -> bool:
		var c: Vector2i = at.call(d, l)
		return interior.has_point(c) and c != inside and not (l == door_l and d >= 2) and d < depth - 1 \
			and _kind(c) == Kind.FLOOR
	var seats: Array = []
	for l in width:
		if not free.call(0, l):
			continue
		var kind := "keg" if l == 0 else ("hearth" if l == width - 1 else "bar_counter")
		_add_prop(at.call(0, l), kind, true)
		if kind == "bar_counter" and free.call(1, l):
			_add_prop(at.call(1, l), "stool", false)
			seats.append({"cell": at.call(1, l), "face": at.call(0, l)})
	if depth >= 5:
		var row := 3
		for tl in [2, width - 3]:
			if tl <= 0 or tl >= width - 1 or not free.call(row, tl):
				continue
			_add_prop(at.call(row, tl), "round_table", true)
			for side in [-1, 1]:
				if free.call(row, tl + side):
					_add_prop(at.call(row, tl + side), "chair", false)
					seats.append({"cell": at.call(row, tl + side), "face": at.call(row, tl)})
		for l in [0, width - 1]:
			for d in range(2, depth - 1):
				if free.call(d, l):
					_add_prop(at.call(d, l), "booth", false)
					seats.append({"cell": at.call(d, l), "face": at.call(d, l + (1 if l == 0 else -1))})
	if seats.is_empty():
		# A small taproom: stools on the free floor, facing the back wall.
		for y in range(interior.position.y, interior.end.y):
			for x in range(interior.position.x, interior.end.x):
				var c := Vector2i(x, y)
				if seats.size() >= 4 or c == inside or _kind(c) != Kind.FLOOR or not interior.has_point(c + out):
					continue
				if (c - inside).length_squared() <= 1:
					continue
				_add_prop(c, "stool", false)
				seats.append({"cell": c, "face": c - out})
	b["seats"] = seats


## Fountains, wells, gallows and market stalls (blocking every cell of their footprint), and
## hitching posts beside the main streets.
func _add_landmarks() -> void:
	for lm in layout.landmarks:
		var r := Rect2i(Rect2i(lm.rect).position + origin, Rect2i(lm.rect).size)
		var kind := String(lm.type)
		if kind == "market_stall":
			kind = "stall"
		var at := r.position + r.size / 2
		if r.size.x <= 1 or r.size.y <= 1:
			at = r.position + Vector2i(r.size.x - 1, r.size.y - 1)
		props.append({"cell": at, "kind": kind})
		for y in range(r.position.y, r.end.y):
			for x in range(r.position.x, r.end.x):
				_set_kind(Vector2i(x, y), Kind.PROP)
	for hp in layout.hitching_posts:
		props.append({"cell": Vector2i(hp.cell) + origin, "kind": "hitching_post"})


## Fields: one crop to a field (wheat, cabbage, greens, sprouts as TerrainArt draws them).
func _make_fields() -> void:
	var crops := {"wheat": 0, "vegetables": 1, "corn": 3}
	for f in layout.fields:
		var r := Rect2i(Rect2i(f.rect).position + origin, Rect2i(f.rect).size)
		var crop := int(crops.get(String(f.crop), 2))
		var rows_y := r.size.y > r.size.x
		for y in range(r.position.y, r.end.y):
			for x in range(r.position.x, r.end.x):
				var c := Vector2i(x, y)
				if _kind(c) == Kind.FIELD:
					field_cells[c] = [crop, rows_y, posmod(x * 7 + y * 3, 2)]


# --- walls, gates, exits ------------------------------------------------------------------------

func _make_walls() -> void:
	var K := SettlementLayout.Kind
	var in_tower := {}
	for t in layout.towers:
		var r := Rect2i(Rect2i(t.rect).position + origin, Rect2i(t.rect).size)
		var lvl := int(layout.height[layout.idx(Rect2i(t.rect).position)])
		wall_pieces.append({"rect": r, "kind": "gatehouse" if String(t.type) == "gatehouse" else "tower", "level": lvl, "owner": String(t.wall)})
		for y in range(r.position.y, r.end.y):
			for x in range(r.position.x, r.end.x):
				in_tower[Vector2i(x, y)] = true
	for i in layout.kind.size():
		var k := int(layout.kind[i])
		if k != K.WALL and k != K.TOWER and k != K.WATER_GATE:
			continue
		var c := layout.cell(i) + origin
		if in_tower.has(c):
			continue
		var owner := "castle" if int(layout.wall_owner[i]) == SettlementWalls.CASTLE else "town"
		wall_pieces.append({"rect": Rect2i(c, Vector2i.ONE), "kind": "water_gate" if k == K.WATER_GATE else "wall", "level": int(layout.height[i]), "owner": owner})
	if not layout.wall_polygon.is_empty():
		var lo := layout.wall_polygon[0]
		var hi := lo
		for p in layout.wall_polygon:
			lo = lo.min(p)
			hi = hi.max(p)
		wall_rect = Rect2i(lo + origin, hi - lo + Vector2i.ONE)
	for g in layout.gates:
		if String(g.type) != "gate":
			continue
		var best := Vector2i(-1, -1)
		var best_d := 1 << 30
		var mid := Vector2i(g.cell)
		for j in g.members:
			var c := layout.cell(int(j))
			var d := (c - mid).length_squared()
			if d < best_d:
				best_d = d
				best = c
		if best.x >= 0:
			gates.append(best + origin)


func _make_exits() -> void:
	var centre := Vector2(layout.size) * 0.5
	var starts: Array[Vector2i] = []
	if is_village:
		for g in layout.gates:
			if String(g.type) == "entry":
				starts.append(Vector2i(g.cell))
	else:
		for st in layout.streets:
			if String(st.get("class", "")) == "main" and String(st.get("to", "")) == "market" and not (st.path as Array).is_empty():
				starts.append(Vector2i((st.path as Array)[0]))
	for c in starts:
		var v := Vector2(c) - centre
		var dir := Vector2i(signi(int(v.x)), 0) if absf(v.x) >= absf(v.y) else Vector2i(0, signi(int(v.y)))
		exits.append({"cell": c + origin, "dir": dir})


## True on a cell of a town gate's passage.
func is_gate(c: Vector2i) -> bool:
	return _has(c) and int(layout.kind[_li(c)]) == SettlementLayout.Kind.GATE and int(layout.wall_owner[_li(c)]) != SettlementWalls.CASTLE


## Which cells the town wall encloses: everything that can't be reached from the site's rim
## without crossing a wall, tower, gate or water gate (so the castle's bailey counts as inside).
func _make_walled_in() -> void:
	var K := SettlementLayout.Kind
	var n := layout.kind.size()
	_walled_in.resize(n)
	_walled_in.fill(1)
	if gates.is_empty():
		_walled_in.fill(0)
		return
	var w := layout.size.x
	var h := layout.size.y
	var queue: Array[int] = []
	var barrier := func(i: int) -> bool:
		var k := int(layout.kind[i])
		return k == K.WALL or k == K.TOWER or k == K.GATE or k == K.WATER_GATE
	for x in w:
		for y in [0, h - 1]:
			var i: int = y * w + x
			if not barrier.call(i) and _walled_in[i] == 1:
				_walled_in[i] = 0
				queue.append(i)
	for y in h:
		for x in [0, w - 1]:
			var i: int = y * w + x
			if not barrier.call(i) and _walled_in[i] == 1:
				_walled_in[i] = 0
				queue.append(i)
	var head := 0
	while head < queue.size():
		var i := queue[head]
		head += 1
		var x := i % w
		for q in [i - 1 if x > 0 else -1, i + 1 if x < w - 1 else -1, i - w, i + w]:
			if q < 0 or q >= n or _walled_in[q] == 0 or barrier.call(q):
				continue
			_walled_in[q] = 0
			queue.append(q)


## True when `c` is inside the town wall, the castle included (never for a village).
func inside_walls(c: Vector2i) -> bool:
	if gates.is_empty() or not _has(c):
		return false
	var k := _kind(c)
	return _walled_in[_li(c)] == 1 and k != Kind.WALL and not is_gate(c)


## Where to head first to get from `from` to `to` when the wall stands between them: the gate
## that makes the shortest trip. Returns `from` when no detour is needed.
## Outside the wall (on the settlement's land) the gate is chosen by the real walk round the
## outside (outside_steps), since a lake or the wall itself may lie between a gate and the
## straight line to it.
func gate_waypoint(from: Vector2i, to: Vector2i) -> Vector2i:
	if gates.is_empty() or gates.has(from) or inside_walls(from) == inside_walls(to):
		return from
	var best := from
	var best_d := INF
	var outside := not inside_walls(from) and _has(from)
	for gi in gates.size():
		var g := gates[gi]
		var lead := Vector2(g - from).length()
		if outside:
			var steps := outside_steps(gi, from)
			if steps < 0:
				continue  # no way round to this gate from here
			lead = float(steps)
		var d := lead + Vector2(to - g).length()
		if d < best_d:
			best_d = d
			best = g
	return best


var _gate_fields: Array[PackedInt32Array] = []  # per gate: steps from each layout cell (outside the wall), -1 = none


## Steps (4-way, over open ground outside the wall) from `cell` to gate number `gi`; -1 if there
## is no such way on the settlement's land, or `cell` is not on it.
func outside_steps(gi: int, cell: Vector2i) -> int:
	if not _has(cell) or gi < 0 or gi >= gates.size():
		return -1
	if _gate_fields.is_empty():
		_make_gate_fields()
	return _gate_fields[gi][_li(cell)]


## A cell `ahead` steps along the way round the outside of the wall from `cell` towards gate
## `gate` (the gate itself when nearer), or `cell` when there is no such way.
func outside_waypoint(cell: Vector2i, gate: Vector2i, ahead: int) -> Vector2i:
	var gi := gates.find(gate)
	if outside_steps(gi, cell) < 0:
		return cell
	var field := _gate_fields[gi]
	var c := cell
	var w := layout.size.x
	for s in ahead:
		var d := field[_li(c)]
		if d <= 0:
			break
		var next := c
		for dir: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			var q := c + dir
			if _has(q) and field[_li(q)] >= 0 and field[_li(q)] < d:
				next = q
				break
		if next == c:
			break
		c = next
	return c if w > 0 else cell


## Breadth-first walks from every gate over open ground outside the wall (made on first use).
func _make_gate_fields() -> void:
	var n := _k.size()
	var w := layout.size.x
	var open := PackedByteArray()
	open.resize(n)
	for i in n:
		var k := _k[i]
		open[i] = 1 if (_walled_in[i] == 0 and (k == Kind.ROAD or k == Kind.PLAZA or k == Kind.ALLEY or k == Kind.DOCK \
			or k == Kind.YARD or k == Kind.GARDEN or k == Kind.FIELD or k == Kind.CLEARING)) else 0
	for g in gates:
		var field := PackedInt32Array()
		field.resize(n)
		field.fill(-1)
		var start := _li(g)
		field[start] = 0
		var queue: Array[int] = [start]
		var head := 0
		while head < queue.size():
			var i := queue[head]
			head += 1
			var x := i % w
			for q in [i + 1 if x < w - 1 else -1, i - 1 if x > 0 else -1, i + w, i - w]:
				if q < 0 or q >= n or field[q] >= 0 or open[q] == 0:
					continue
				field[q] = field[i] + 1
				queue.append(q)
		_gate_fields.append(field)


# --- heights ------------------------------------------------------------------------------------

## Relief bytes from the layout: its level per cell, and a ramp on the lower side of every
## place where a street meets a street one level up, pointing at the higher street cell. Water and rock stay
## level 0 (rock is the mountain, drawn as its own surface).
func _make_relief() -> void:
	var K := SettlementLayout.Kind
	var n := layout.kind.size()
	_relief.resize(n)
	var lut := SettlementLayout._kind_lut(false)
	var lo := Vector2i(1 << 30, 1 << 30)
	var hi := Vector2i(-(1 << 30), -(1 << 30))
	for i in n:
		var k := int(layout.kind[i])
		var lvl := 0 if (k == K.WATER or k == K.ROCK or k == K.WATER_GATE) else int(layout.height[i])
		var r := Heights.pack(lvl)
		if lut[k] == 1:  # (any street meeting a street one level up: the layout marks only some)
			var c := layout.cell(i)
			for di in Heights.DIRS.size():
				var q := c + Heights.DIRS[di]
				if not layout.has(q):
					continue
				var qi := layout.idx(q)
				if lut[layout.kind[qi]] == 1 and int(layout.height[qi]) == lvl + 1 and int(layout.kind[qi]) != K.WATER:
					r = Heights.pack(lvl, Heights.Connector.RAMP, di)
					break
		_relief[i] = r
	# A door one level off its street (the lot is on the next terrace): a ramp on the lower of
	# the two, up to the other.
	for b in buildings:
		if not b.has("inside"):
			continue
		var door: Vector2i = b["door"]
		var front: Vector2i = b["door_front"]
		if not _has(door) or not _has(front):
			continue
		var ld := _relief[_li(door)] & 3
		var lf := _relief[_li(front)] & 3
		if absi(ld - lf) != 1:
			continue
		var low := door if ld < lf else front
		var high := front if ld < lf else door
		if Heights.kind_of(_relief[_li(low)]) == Heights.Connector.NONE:
			_relief[_li(low)] = Heights.pack(mini(ld, lf), Heights.Connector.RAMP, Heights.dir_index(high - low))
	_connect_terraces()
	for i in n:
		if _relief[i] != 0:
			var c := layout.cell(i) + origin
			lo = lo.min(c)
			hi = hi.max(c)
			_relief_blocks[Vector2i(floori(c.x / 16.0), floori(c.y / 16.0))] = true
	_relief_rect = Rect2i(lo, hi - lo + Vector2i.ONE) if hi.x >= lo.x else Rect2i()


## Terrace edges inside a settlement get a ramp every RAMP_GAP cells or so (open ground only:
## not through walls, buildings or the castle's retaining wall), so a step up is never a long way
## round. Then no stranded terraces: every patch of open ground must be reachable from the spawn.
## A walk (4 ways, the movement rule) from the spawn over open ground; wherever it stops at a
## one-level step up or down into ground it hasn't reached, a ramp goes on the lower cell (the
## first such place found, in cell order) and the walk carries on from there. Repeats until
## nothing new is reached. Streets already have their ramps (the layout's), so this mostly joins
## yards, gardens and the open land on terraces.
func _connect_terraces() -> void:
	var n := _k.size()
	var w := layout.size.x
	var open := PackedByteArray()
	open.resize(n)
	for i in n:
		var k := _k[i]
		open[i] = 1 if (k == Kind.ROAD or k == Kind.PLAZA or k == Kind.ALLEY or k == Kind.DOCK or k == Kind.YARD 			or k == Kind.GARDEN or k == Kind.FIELD or k == Kind.CLEARING or k == Kind.FLOOR) else 0
	# Every few cells along a terrace edge a ramp, so nobody walks far round a step.
	var gap := RAMP_GAP
	var has_ramp_near := func(c: Vector2i) -> bool:
		for dy in range(-gap, gap + 1):
			for dx in range(-gap, gap + 1):
				var q := c + Vector2i(dx, dy)
				if layout.has(q) and Heights.kind_of(_relief[layout.idx(q)]) != Heights.Connector.NONE:
					return true
		return false
	for i in n:
		if open[i] == 0 or _k[i] == Kind.FLOOR or Heights.kind_of(_relief[i]) != Heights.Connector.NONE:
			continue
		var c := layout.cell(i)
		var li := _relief[i] & 3
		for di in 4:
			var q := c + Heights.DIRS[di]
			if not layout.has(q):
				continue
			var qi := layout.idx(q)
			if open[qi] == 0 or _k[qi] == Kind.FLOOR or (_relief[qi] & 3) != li + 1:
				continue
			if not has_ramp_near.call(c):
				_relief[i] = Heights.pack(li, Heights.Connector.RAMP, di)
			break
	var seen := PackedByteArray()
	seen.resize(n)
	seen.fill(0)
	var start := _li(settlement.spawn_cell())
	if open[start] == 0:
		return
	var queue: Array[int] = [start]
	seen[start] = 1
	for round in 12:
		var head := 0
		while head < queue.size():
			var i := queue[head]
			head += 1
			var x := i % w
			for di in 4:
				var q: int = [i + 1 if x < w - 1 else -1, i - 1 if x > 0 else -1, i + w, i - w][di]
				if q < 0 or q >= n or seen[q] == 1 or open[q] == 0:
					continue
				if not Heights.edge_open(_relief[i], _relief[q], Heights.DIRS[di], 0, 0):
					continue
				seen[q] = 1
				queue.append(q)
		# Ramps where the walk stopped at a one-level step into ground not reached yet.
		queue.clear()
		var added := 0
		for i in n:
			if seen[i] == 0 or open[i] == 0:
				continue
			var x := i % w
			for di in 4:
				var q: int = [i + 1 if x < w - 1 else -1, i - 1 if x > 0 else -1, i + w, i - w][di]
				if q < 0 or q >= n or seen[q] == 1 or open[q] == 0:
					continue
				var li := _relief[i] & 3
				var lq := _relief[q] & 3
				if absi(li - lq) != 1:
					continue
				var low := i if li < lq else q
				var high := q if li < lq else i
				if Heights.kind_of(_relief[low]) != Heights.Connector.NONE or _k[low] == Kind.FLOOR:
					continue
				_relief[low] = Heights.pack(mini(li, lq), Heights.Connector.RAMP, Heights.dir_index(layout.cell(high) - layout.cell(low)))
				seen[q] = 1
				queue.append(q)
				added += 1
		if added == 0:
			break


func relief_at(cell: Vector2i) -> int:
	return _relief[_li(cell)] if _has(cell) else 0


## The rectangle holding all of this settlement's raised ground (empty when flat).
func relief_rect() -> Rect2i:
	return _relief_rect


func has_relief_in(rect: Rect2i) -> bool:
	if _relief_rect.size == Vector2i.ZERO or not _relief_rect.intersects(rect):
		return false
	var r := rect.intersection(_relief_rect)
	var b0 := Vector2i(floori(r.position.x / 16.0), floori(r.position.y / 16.0))
	var b1 := Vector2i(floori((r.end.x - 1) / 16.0), floori((r.end.y - 1) / 16.0))
	for by in range(b0.y, b1.y + 1):
		for bx in range(b0.x, b1.x + 1):
			if _relief_blocks.has(Vector2i(bx, by)):
				return true
	return false


## The level a cell is at (0-3).
func level_at(cell: Vector2i) -> int:
	return relief_at(cell) & 3


# --- the spawn ----------------------------------------------------------------------------------

## The settlement's spawn, moved off any fountain or stall onto open street, two cells clear.
func _clear_spawn(want: Vector2i) -> Vector2i:
	var best := want
	var best_d := 1 << 30
	for r in range(0, 12):
		for dy in range(-r, r + 1):
			for dx in range(-r, r + 1):
				if maxi(absi(dx), absi(dy)) != r:
					continue
				var c := want + Vector2i(dx, dy)
				var k := _kind(c)
				if k != Kind.ROAD and k != Kind.PLAZA:
					continue
				if Heights.kind_of(relief_at(c)) != Heights.Connector.NONE:
					continue
				var clear := true
				for p in props:
					var pc: Vector2i = p["cell"]
					if absi(pc.x - c.x) <= 1 and absi(pc.y - c.y) <= 1:
						clear = false
						break
				for oy in range(-2, 3):
					for ox in range(-2, 3):
						var kk := _kind(c + Vector2i(ox, oy))
						if kk == Kind.PROP or kk == Kind.BUILDING or kk == Kind.WALL or kk == Kind.WATER or kk == Kind.ROCK or kk == Kind.CLEARING:
							clear = false
				if clear and (c - want).length_squared() < best_d:
					best_d = (c - want).length_squared()
					best = c
		if best_d < (1 << 30):
			return best
	return want


# --- townsfolk ----------------------------------------------------------------------------------

func _make_people() -> void:
	var cfg := people()
	var roles: Dictionary = cfg.get("npc_roles", {})
	var names: Array = cfg.get("names", ["Townsperson"])
	var names_f: Array = cfg.get("names_f", names)
	var wander_r := int(cfg.get("town_wander", 30))
	var vcfg: Dictionary = cfg.get("village", {})
	if is_village:
		var tv := building_named("tavern")
		if not tv.is_empty():
			for role: String in vcfg.get("tavern_npcs", ["innkeeper"]):
				_add_npc(role, tv, roles, names, names_f)
		var rr: Array = vcfg.get("residents", [1, 2])
		var homes := buildings.filter(func(b: Dictionary) -> bool: return String(b["type"]) == "farmhouse" and b.has("inside"))
		for i in _rng.randi_range(int(rr[0]), int(rr[1])):
			if homes.is_empty():
				break
			_add_npc("resident", homes[i % homes.size()], roles, names, names_f)
		var farmers := 0
		for b in homes:
			if farmers >= int(vcfg.get("farmers", 3)):
				break
			_add_npc("farmer", b, roles, names, names_f)
			farmers += 1
	else:
		var staff: Dictionary = cfg.get("staff", {})
		for old in OLD_IDS:
			var b := building_named(old)
			if b.is_empty():
				continue
			for role: String in (staff.get(old, {}) as Dictionary).get("npcs", []):
				_add_npc(role, b, roles, names, names_f)
		# Residents in the houses nearest the market.
		var houses := buildings.filter(func(b: Dictionary) -> bool: return String(b["type"]) in ["house", "villa", "shack"] and b.has("inside"))
		houses.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return _d2(a, spawn_cell) < _d2(b, spawn_cell))
		for i in mini(int(cfg.get("residents", 16)), houses.size()):
			_add_npc("resident", houses[i], roles, names, names_f)
		var farms := buildings.filter(func(b: Dictionary) -> bool: return String(b["type"]) == "farmhouse" and b.has("inside"))
		farms.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return _d2(a, spawn_cell) < _d2(b, spawn_cell))
		for i in mini(int(cfg.get("farmers", 4)), farms.size()):
			_add_npc("farmer", farms[i], roles, names, names_f)
		var corners: Array[Vector2i] = [plaza.position + Vector2i(2, 2), plaza.end - Vector2i(3, 3),
			Vector2i(plaza.position.x + 2, plaza.end.y - 3), Vector2i(plaza.end.x - 3, plaza.position.y + 2)]
		for g in int(cfg.get("guards", 2)):
			var post := _walkable_near(corners[g % corners.size()])
			_add_npc("guard", {"name": "Market Square", "door_front": post}, roles, names, names_f)
	for spec in npc_specs:
		if int(spec.get("wander", 0)) < 0:
			spec["wander"] = wander_r  # "anywhere in town" is a stroll round home in a city this size
		if not spec.has("area"):
			spec["area"] = bounds  # (errands reach across the city)
	_assign_routines()


func _walkable_near(c: Vector2i) -> Vector2i:
	for r in 6:
		for dy in range(-r, r + 1):
			for dx in range(-r, r + 1):
				var q := c + Vector2i(dx, dy)
				var k := _kind(q)
				if (k == Kind.ROAD or k == Kind.PLAZA) and Heights.kind_of(relief_at(q)) == Heights.Connector.NONE:
					return q
	return c


func _add_npc(role: String, home: Dictionary, roles: Dictionary, names: Array, names_f: Array) -> void:
	var r: Dictionary = roles.get(role, {})
	var body: Array = r.get("body", ["clothes", "male_head1"])
	var options: Array = r.get("body_options", [])
	if not options.is_empty():
		body = options[_rng.randi_range(0, options.size() - 1)]
	var weapon: String = r.get("weapon", "")
	var look := String(r.get("look", role))
	var pool := names
	if HeroSprites.has_layer("npc_%s_0" % look):
		var k := _rng.randi_range(0, 3)
		body = ["npc_%s_%d" % [look, k]]
		weapon = ""
		if k % 2 == 1 and not names_f.is_empty():
			pool = names_f
	var person: String = pool[_rng.randi_range(0, pool.size() - 1)] if not pool.is_empty() else "Townsperson"
	var title: String = r.get("title", "")
	var wander: Variant = r.get("wander", 4)
	var spec := {
		"role": role,
		"name": person if title == "" else "%s the %s" % [person, title],
		"body": body,
		"weapon": weapon,
		"home": home["door_front"],
		"workplace": home.get("name", ""),
		"inside": home.get("inside", home["door_front"]),
		"wander": -1 if String(str(wander)) == "town" else int(wander),
	}
	var interior: Rect2i = home.get("interior", Rect2i())
	if bool(r.get("indoors", false)) and interior.has_area():
		var inside: Vector2i = home["inside"]
		var spot := inside
		var choices: Array[Vector2i] = []
		for dy in range(-2, 3):
			for dx in range(-2, 3):
				var c := inside + Vector2i(dx, dy)
				if c != inside and interior.has_point(c) and _kind(c) == Kind.FLOOR:
					choices.append(c)
		if not choices.is_empty():
			spot = choices[_rng.randi_range(0, choices.size() - 1)]
		spec["home"] = spot
		spec["stay_in"] = interior
		spec["area"] = interior.grow(1)
		spec["wander"] = mini(int(spec["wander"]) if int(spec["wander"]) > 0 else 3, 3)
	if role == "farmer":
		spec["area"] = Rect2i((spec["home"] as Vector2i) - Vector2i(24, 24), Vector2i(49, 49)).intersection(bounds)
	npc_specs.append(spec)


## Gives each townsperson a routine (see Npc): errands to the shops and the market, fields to
## work, a beat to walk, or a seat at the tavern.
func _assign_routines() -> void:
	var errands: Array = []
	for old in OLD_IDS:
		var b := building_named(old)
		if not b.is_empty() and b.has("inside"):
			errands.append(b["inside"])
	var c := plaza.get_center()
	for off: Vector2i in [Vector2i(3, 0), Vector2i(-3, 0), Vector2i(0, 3), Vector2i(0, -3), Vector2i(3, 3)]:
		errands.append(_walkable_near(c + off))
	var tavern := building_named("tavern")
	var seats: Array = tavern.get("seats", [])
	var beat: Array = [_walkable_near(plaza.position + Vector2i(2, 2)), _walkable_near(plaza.end - Vector2i(3, 3))]
	for gt in gates:
		var rel := gt - c
		var inward := Vector2i(-signi(rel.x), 0) if absi(rel.x) >= absi(rel.y) else Vector2i(0, -signi(rel.y))
		var post := gt + inward * 4
		beat.append(post if _kind(post) == Kind.ROAD else gt)
	for old in OLD_IDS:
		var b := building_named(old)
		if not b.is_empty() and _rng.randf() < 0.4:
			beat.append(b["door_front"])
	for spec in npc_specs:
		var r := {}
		match String(spec["role"]):
			"resident":
				var mine: Array = []
				for i in 4:
					if not errands.is_empty():
						mine.append(errands[_rng.randi_range(0, errands.size() - 1)])
				r = {"errands": mine, "inside": spec.get("inside", spec["home"])}
				if not seats.is_empty() and _rng.randf() < 0.6:
					r["evening_seats"] = seats
			"farmer":
				var home: Vector2i = spec["home"]
				var near: Array = []
				for fc: Vector2i in field_cells:
					if posmod(fc.x + fc.y, 3) == 0 and Vector2(fc - home).length() < 24.0:
						near.append(fc)
				near.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return Vector2(a - home).length() < Vector2(b - home).length())
				r = {"fields": near.slice(0, 10), "inside": spec.get("inside", home)}
			"guard":
				r = {"patrol": beat}
				spec["area"] = bounds
			"patron":
				r = {"seats": seats}
		if not r.is_empty():
			spec["routine"] = r
