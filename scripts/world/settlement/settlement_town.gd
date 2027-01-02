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
var layout_snapshot := PackedByteArray()  # home city only: the layout as made (WorldCache)
var origin: Vector2i
var is_village := false
## Towns (own POI type): proper residents and staff like a city's (but no wall watch), not the village rules.
var town_people := false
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

## Planting of an open city (layout version 5): SettlementPlanting codes per layout cell, null for villages
## and older cities. Planted islands, their kerbs and trees are PROP cells (blocking).
var planting: SettlementPlanting = null
var _k := PackedByteArray()  # per layout cell: Kind
var _relief := PackedByteArray()  # per layout cell: relief byte (Heights)
var _relief_rect := Rect2i()  # world cells holding all non-zero relief
var _relief_blocks: Dictionary = {}  # Vector2i (16-cell block, world) -> true where relief is
var _feather := PackedByteArray()  # per layout cell: 0..255
var _walled_in := PackedByteArray()  # per layout cell: 1 = within the town wall (castle included)
var _by_id: Dictionary = {}  # old id or type -> building index (nearest the spawn)
var _rng := RandomNumberGenerator.new()
## Staff of each building (roadmap 14.9): building index -> Array of npc_specs indices.
var staff_of: Dictionary = {}
var _house_load: Dictionary = {}  # house index -> people sleeping there (residents, staff, guards)
var _sleep_houses: Array[Dictionary] = []  # houses staff and guards may sleep in
var _spot_used: Dictionary = {}  # cell -> true: a work spot taken
var _blocked_cache: Dictionary = {}  # building index -> {cell: true} under layout furniture / stairs
var _errands: Array = []  # errand stops (cached)
## Open squares where idle townsfolk gather by day (open cities, not villages): [{rect (world cells), type}].
var squares: Array[Dictionary] = []
var _stands: Dictionary = {}  # tavern building sid -> standing spots inside ([{cell, face}], cached)

static var _home_cache: Dictionary = {}  # Vector2i(world seed, layout version) -> SettlementTown
static var _village_cache: Dictionary = {}  # hash(seed, location id) -> SettlementTown (pure data, shared)


## Drops the cached towns (the layout version of the world changed: BuildingShape.set_layout_version).
static func clear_caches() -> void:
	_home_cache.clear()
	_village_cache.clear()
const VILLAGE_CACHE_MAX := 256
static var _people: Dictionary = {}
const ROLES_PATH := "res://data/settlement/roles.json"
static var _roles_cfg: Dictionary = {}


static func people() -> Dictionary:
	if _people.is_empty():
		_people = GameData.load_json(PEOPLE_PATH)
	return _people


## Who works where in a city (roadmap 14.9): data/settlement/roles.json.
static func roles_data() -> Dictionary:
	if _roles_cfg.is_empty():
		_roles_cfg = GameData.load_json(ROLES_PATH)
	return _roles_cfg


## The home city of `gen`'s world: a city laid out on the land round the origin (cached per seed).
static func home(gen: WorldGenerator) -> SettlementTown:
	var at_home := Vector2i(gen.world_seed, BuildingShape.layout_version)  # (a world of another layout version has another city)
	if _home_cache.has(at_home):
		var known: SettlementTown = _home_cache[at_home]
		gen.home_layout = known.layout_snapshot
		gen.home_relief = known._relief
		gen.home_fields = known._svc_fields
		return known
	var data := GameData.load_json(Settlement.LAYOUT_DATA_PATH)
	var size := SettlementLayout.site_size_for("city", data)
	var at := -size / 2
	var lay: SettlementLayout = null
	if not gen.home_layout.is_empty():  # (from the world cache: planning the city is most of the work of making a world)
		lay = SettlementLayout.restore(gen.home_layout)
	if lay == null:
		lay = SettlementLayout.generate(hash([gen.world_seed, "city"]), "city", SiteSampler.sample(gen, at, size), data)
		gen.home_layout = lay.snapshot()  # (taken now: the town may add to the layout's dictionaries)
		gen.home_relief = PackedByteArray()
	var st := Settlement.new(lay, at)
	var t := SettlementTown.new(st, gen._home_town_name(gen.world_seed), false, hash([gen.world_seed, "city_people"]), false, gen.home_relief)
	t.layout_snapshot = gen.home_layout
	gen.home_relief = t._relief
	t._svc_fields = gen.home_fields  # (shared: the walk fields to the services are kept in the world cache)
	if not t._svc_fields.is_empty():
		t._make_walk_open()  # (cached fields skip the flood, which makes the ways in: else no service is found from outside)
	if _home_cache.size() >= 3:
		_home_cache.clear()
	_home_cache[at_home] = t
	return t


## An extra city (roadmap 14.10, placed by WorldSites) laid out on the land round `centre`. Like
## the home city, from its own dice; if the land won't take the castle, the market or the
## required trades, once more on levelled ground (cities are rare: the hitch is a few seconds).
static func city(gen: WorldGenerator, centre: Vector2i, city_id: Vector2i, city_name: String, kind_over: Dictionary = {}) -> SettlementTown:
	var data := GameData.load_json(Settlement.LAYOUT_DATA_PATH)
	if not kind_over.is_empty():
		data = WorldSites.apply_kind(data, kind_over)  # a city kind's data overrides (14.10)
	var size := SettlementLayout.site_size_for("city", data)
	var at := centre - size / 2
	var site := SiteSampler.sample(gen, at, size)
	var lay := SettlementLayout.generate(hash([gen.world_seed, "city", city_id]), "city", site, data)
	if not lay.problems.is_empty():
		for i in site.height.size():
			site.height[i] = 3 if site.rock[i] == 1 else 0
		var flat := SettlementLayout.generate(hash([gen.world_seed, "city", city_id, 1]), "city", site, data)
		if flat.problems.size() < lay.problems.size():
			lay = flat
	var st := Settlement.new(lay, at)
	return SettlementTown.new(st, city_name, false, hash([gen.world_seed, "city_people", city_id]))


## A village laid out on the land round `centre`. `kind` (14.10: fishing, mining, farming,
## crossroads) adds the kind's own buildings and settings (data/world_sites.json).
static func village(gen: WorldGenerator, centre: Vector2i, poi_id: Vector2i, village_name: String, kind: String = "") -> SettlementTown:
	var key := hash([gen.world_seed, poi_id, centre, village_name, kind, BuildingShape.layout_version])
	if not _village_cache.has(key):
		keep_village(key, make_village(gen, centre, poi_id, village_name, kind))
	return _village_cache[key]


static func keep_village(key: int, t: SettlementTown) -> void:
	if _village_cache.size() >= VILLAGE_CACHE_MAX:
		_village_cache.clear()
	_village_cache[key] = t


## The layout itself, not cached (also run on a worker thread: Pois.village_ready).
static func make_village(gen: WorldGenerator, centre: Vector2i, poi_id: Vector2i, village_name: String, kind: String) -> SettlementTown:
	var data := GameData.load_json(Settlement.LAYOUT_DATA_PATH)
	var over := gen.sites.village_tier_overrides(kind) if gen.sites != null and kind != "" else {}
	if not over.is_empty():
		data = data.duplicate(true)
		(data["tiers"]["village"] as Dictionary).merge(over, true)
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
	return SettlementTown.new(st, village_name, true, hash([gen.world_seed, "village_people", poi_id]))


func _init(the_settlement: Settlement, the_name: String, village_tier: bool, people_seed: int, with_town_people: bool = false, known_relief := PackedByteArray()) -> void:
	if the_settlement == null:
		return  # (walls alone: FortShape)
	town_people = with_town_people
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
	_plant_gardens()
	_make_walls()
	_make_walled_in()
	_make_exits()
	if known_relief.size() == layout.kind.size():  # (cached: finding the terrace ramps is slow)
		_relief = known_relief
		_index_relief()
	else:
		_make_relief()
	_make_feather()
	_clear_porches()
	_make_tied_horses()
	TownDressing.add(self)
	HouseShapes.lay(self)
	HomeCoat.deal(self)
	DesertShapes.lay(self)
	spawn_cell = _clear_spawn(settlement.spawn_cell())
	if not is_village and BuildingShape.layout_version >= SettlementLayout.NEW_LOTS:
		_make_stage()
		TownMarket.lay(self)
	_make_people()
	piers()  # (made now: the drawing asks from worker threads)


# --- cells ------------------------------------------------------------------------------------

func _li(c: Vector2i) -> int:
	return layout.idx(c - origin)


func _has(c: Vector2i) -> bool:
	return layout.has(c - origin)


var _district_cache := {}


## District type of a cell, for the ground: the district of the cell itself, else of the nearest district cell (streets and
## plazas lie between districts). Smelly districts count as "slums" (rough paving). "" = none in reach.
func district_type_at(cell: Vector2i) -> String:
	if _district_cache.has(cell):
		return _district_cache[cell]
	var out := ""
	for r in 6:
		for dy in range(-r, r + 1):
			for dx in range(-r, r + 1):
				if maxi(absi(dx), absi(dy)) != r:
					continue
				var c := cell + Vector2i(dx, dy)
				if out == "" and _has(c):
					var id := int(layout.district[_li(c)])
					if id > 0 and id <= layout.districts.size():
						var d: Dictionary = layout.districts[id - 1]
						out = "slums" if bool(d.get("smelly", false)) else String(d.get("type", ""))
		if out != "":
			break
	_district_cache[cell] = out
	return out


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


## Plants the garden ground and islands of an open city; island cells and trees block like props.
func _plant_gardens() -> void:
	if is_village or not layout.open_city:
		return
	if BuildingShape.layout_version >= SettlementLayout.NEW_LOTS:
		TownYards.choose(self)
	planting = SettlementPlanting.new(layout)
	for i in _k.size():
		if layout.island[i] != 0 or SettlementPlanting.is_blocking(planting.codes[i]):
			_k[i] = Kind.PROP
	for isl in layout.islands:  # the rounded kerb of every island, cut up by the cells it passes through
		var pieces := IslandCurve.build(isl)
		for c: Vector2i in pieces:
			island_pieces[c + origin] = pieces[c]
	_build_street_kerbs()


## World cell -> {"segs", "grass"} (IslandCurve.build): the piece of an island's rounded kerb in each edge
## cell of an island (open cities). The cell under a piece shows paving, the grass is drawn inside the curve.
var island_pieces: Dictionary = {}

## World cell -> {"segs", "grass": []}: the kerb along the edges of the main streets of an open city where they meet grass (the same
## voxel kerb strips as the islands'): one quad per side, inside the street cell, its outer edge on the cell edge. Drawn by IslandKerb.
var street_kerbs: Dictionary = {}


func _build_street_kerbs() -> void:
	var w := float(IslandCurve.cfg().get("width", 0.22))
	var open_kinds := [SettlementLayout.Kind.GRASS, SettlementLayout.Kind.GARDEN, SettlementLayout.Kind.YARD, SettlementLayout.Kind.MUD]
	# side -> neighbour offset and the quad (a_out, b_out, b_in, a_in) in tile units, outward = the neighbour's side
	var sides := [
		[Vector2i(1, 0), [Vector2(0.5, -0.5), Vector2(0.5, 0.5), Vector2(0.5 - w, 0.5), Vector2(0.5 - w, -0.5)]],
		[Vector2i(0, 1), [Vector2(0.5, 0.5), Vector2(-0.5, 0.5), Vector2(-0.5, 0.5 - w), Vector2(0.5, 0.5 - w)]],
		[Vector2i(-1, 0), [Vector2(-0.5, 0.5), Vector2(-0.5, -0.5), Vector2(-0.5 + w, -0.5), Vector2(-0.5 + w, 0.5)]],
		[Vector2i(0, -1), [Vector2(-0.5, -0.5), Vector2(0.5, -0.5), Vector2(0.5, -0.5 + w), Vector2(-0.5, -0.5 + w)]],
	]
	for i in layout.kind.size():
		if layout.kind[i] != SettlementLayout.Kind.MAIN or layout.island[i] != 0:
			continue
		var lc := layout.cell(i)
		var segs: Array = []
		for sd: Array in sides:
			var n: Vector2i = lc + (sd[0] as Vector2i)
			if not layout.has(n):
				continue
			var ni := layout.idx(n)
			if layout.island[ni] == 0 and open_kinds.has(int(layout.kind[ni])):
				segs.append(PackedVector2Array(sd[1] as Array))
		if not segs.is_empty():
			street_kerbs[lc + origin] = {"segs": segs, "grass": []}

## World cells under a fountain or stall: paved like the square round them (not bare ground).
var hedge_row: Dictionary = {}  # cells of the world where the hedge round a town may stand (Hedges3D.lay; empty: none, or switched off)
var paved_props: Dictionary = {}
var mud_props: Dictionary = {}  # cells of a mine's spoil heap and ore yard: bare earth trodden hard (the 3D ground)
var grass_props: Dictionary = {}  # cells under what stands on grass (TownDressing): the lawn goes on there, however near the street is


## Paving grade per street cell (TerrainArt.paving_grade caches here).
var grade_cache: Dictionary = {}


## Is this world cell part of a main street of an open city (Kind.MAIN, and the gates and bridges it runs through)? Those streets keep the fine setts along their whole length.
func is_kerbed_main(cell: Vector2i) -> bool:
	return planting != null and _has(cell) and [SettlementLayout.Kind.MAIN, SettlementLayout.Kind.GATE, SettlementLayout.Kind.BRIDGE].has(int(layout.kind[_li(cell)]))


## Is this world cell an edge cell of a planted island (it shows paving with the curved kerb and grass on it)?
func is_island_edge(cell: Vector2i) -> bool:
	return island_pieces.has(cell)


## SettlementPlanting code of a world cell (0: not planted by the town).
func plant_at(cell: Vector2i) -> int:
	if planting == null or not _has(cell):
		return 0
	return planting.codes[_li(cell)]


## Is this world cell part of a planted island (blocked, never walkable)?
func is_island(cell: Vector2i) -> bool:
	return planting != null and _has(cell) and layout.island[_li(cell)] != 0


func _set_kind(c: Vector2i, k: int) -> void:
	if _has(c):
		_k[_li(c)] = k


## Something stands on this cell (TownDressing).
func block(c: Vector2i) -> void:
	_set_kind(c, Kind.PROP)
	grass_props[c] = true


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
			return WorldGenerator.Tile.GRASS if planting != null else WorldGenerator.Tile.TALL_GRASS
		Kind.FIELD:
			return WorldGenerator.Tile.SAND
		Kind.WATER:
			return WorldGenerator.Tile.WATER
		Kind.ROCK:
			return WorldGenerator.Tile.ROCK
		Kind.YARD:
			return WorldGenerator.Tile.GRASS
	return -1


var _piers: Array = []
var _pier_cells: Dictionary = {}  # world cell -> index in _piers (over water)
var _deck_cells: Dictionary = {}  # the same, and the landings on the shore
var _piers_made := false


## The big piers out over the water (docs/plans/docks.md), in world cells: {cells, axis, facing, berths: [{boat,
## rect, axis}], start, rect}. Their cells are DOCK (walkable planks) but the ground under them is water.
func piers() -> Array:
	if not _piers_made:
		_piers_made = true
		if layout != null:
			for d: Dictionary in layout.docks:
				if not bool(d.get("pier", false)):
					continue
				var cells: Array[Vector2i] = []
				for c: Vector2i in d["cells"]:
					cells.append(c + origin)
					_pier_cells[c + origin] = _piers.size()
					_deck_cells[c + origin] = _piers.size()
				var landing: Array[Vector2i] = []
				for c: Vector2i in d.get("landing", []):
					landing.append(c + origin)
					_deck_cells[c + origin] = _piers.size()
				var berths: Array = []
				for b: Dictionary in d.get("berths", []):
					berths.append({"boat": b["boat"], "axis": b["axis"], "rect": Rect2i((b["rect"] as Rect2i).position + origin, (b["rect"] as Rect2i).size)})
				_piers.append({"cells": cells, "landing": landing, "axis": d["axis"], "facing": d["facing"], "berths": berths,
					"start": (d["start"] as Vector2i) + origin, "rect": Rect2i((d["rect"] as Rect2i).position + origin, (d["rect"] as Rect2i).size)})
	return _piers


## True on a cell of a big pier (planks over water).
func is_pier(cell: Vector2i) -> bool:
	if not _piers_made:
		piers()
	return _pier_cells.has(cell)


## True on a pier cell or its landing on the shore (where walkers stand on the deck).
func is_deck(cell: Vector2i) -> bool:
	if not _piers_made:
		piers()
	return _deck_cells.has(cell)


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
		for k in ["shape", "parts", "notches", "yard", "style", "skin", "dress", "lot", "yard_kind"]:
			if sb.has(k):
				b[k] = sb[k]
		b["vseed"] = layout.seed_value  # (kit variety dice: BuildingKit.look)
		if sb.has("set"):  # a finished building: its own floor plan
			var plan := SetCatalogue.building_dict(String(sb.set), String(sb.facing), rect.position, id, String(sb.district), type)
			for k: String in ["set", "side", "inner_parts", "parts", "notches", "shape"]:
				if plan.has(k):
					b[k] = plan[k]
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
			var shaped := BuildingShape.is_shaped(b)
			var floor_cells := {}  # shaped buildings: the cells inside the walls
			if shaped:
				for ir in BuildingShape.inner_region(rect, b["notches"]):
					for c in BuildingShape.cells([ir]):
						floor_cells[c] = true
				b["inner_parts"] = BuildingShape.inner_region(rect, b["notches"])
				floor_cells[b["inside"]] = true
			for y in range(rect.position.y, rect.end.y):
				for x in range(rect.position.x, rect.end.x):
					var c := Vector2i(x, y)
					if shaped:
						if not BuildingShape.contains(b["parts"], c):
							continue  # a notch: stays yard
						_set_kind(c, Kind.FLOOR if floor_cells.has(c) else Kind.BUILDING)
					else:
						_set_kind(c, Kind.FLOOR if interior.has_point(c) else Kind.BUILDING)
			if b.has("set"):  # (the walls between its rooms)
				for y in range(interior.position.y, interior.end.y):
					for x in range(interior.position.x, interior.end.x):
						if not (b["inner_parts"] as Array).any(func(r: Rect2i) -> bool: return r.has_point(Vector2i(x, y))) and BuildingShape.contains(BuildingShape.parts_of(b), Vector2i(x, y)):
							_set_kind(Vector2i(x, y), Kind.BUILDING)
			_set_kind(door, Kind.FLOOR)
		buildings.append(b)
		if not _by_id.has(type) or _d2(b, spawn) < _d2(buildings[int(_by_id[type])], spawn):
			_by_id[type] = buildings.size() - 1
	for id: int in alias_of:
		_by_id[String(alias_of[id])] = id  # (an old id always means its alias)
	# Kit dressing spots (BuildingKit): never on a door front, however far a door was moved above.
	var fronts := {}
	for b in buildings:
		fronts[b["door_front"]] = true
	for b in buildings:
		if b.has("yard"):
			var keep: Array[Vector2i] = []
			for c: Vector2i in b["yard"]:
				if not fronts.has(c):
					keep.append(c)
			b["yard"] = keep
	# Furniture (after every floor is painted): the InteriorLayout's (B4, one source of truth with the
	# staff spots), else the old placeholder props.
	for b in buildings:
		if not b.has("interior"):
			continue
		if _furnish_from_layout(b):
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
## village or city `from` is in when it offers it, else in the nearest city (the home city or,
## roadmap 14.10, an extra city nearer than it, by straight distance between centres; a village
## has a tavern and farmsteads, maybe an inn or a store: for the bank, the shops and the guilds
## it's the walk to a city). {} when none has one open and reachable. opts as service_nearest,
## plus "open_now" (default true: skip doors gen.interiors has locked).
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
	for t in cities_by_distance(gen, from):
		var b := t.service_nearest(service, from, o)
		if not b.is_empty():
			return b
	return {}


## The home city and the extra cities nearer to `from` than it, nearest first (extra cities are
## laid out on first use here; WorldSites plans say where they are).
static func cities_by_distance(gen: WorldGenerator, from: Vector2i) -> Array[SettlementTown]:
	var out: Array[SettlementTown] = []
	var home_d := Vector2(from - (gen.town.clearing.get_center() if gen.town != null else Vector2i.ZERO)).length()
	if gen.sites != null and gen.pois != null and not Dungeons.is_dungeon(from) and not Upstairs.is_upstairs(from):
		var cap := float((WorldSites.data().get("cities", {}) as Dictionary).get("service_radius", 2000))
		for plan in gen.sites.cities_near(from, int(minf(home_d, cap))):
			out.append(gen.pois.city_poi(plan)["town"])
	if gen.town != null:
		out.append(gen.town)
	return out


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
	var seeds := PackedInt32Array()
	var owners := PackedInt32Array()
	for id in open_ids:
		var df: Vector2i = buildings[id]["door_front"]
		if _has(df):
			seeds.append(_li(df))
			owners.append(id)
	var field := _flood(seeds, owners, _walk_open)
	if _svc_fields.size() >= int(services_data().get("field_cache_max", 48)):
		_svc_fields.clear()
	_svc_fields[key] = field
	return field


var _field_jobs: Dictionary = {}  # field key -> {task, field}: walk fields being flooded on a worker thread


## Warms the walk field of `service` (over the buildings open now) without stalling a frame: the flood
## runs on a worker thread, the result is stored here. True once it is in the cache; call again until
## then. Headless it floods at once. Same field as _service_field makes.
func warm_service_field(service: String, opts: Dictionary = {}) -> bool:
	var open_ids := _open_of(service, opts)
	if open_ids.is_empty():
		return true
	var key := "%s|%s" % [service, open_ids]
	if _svc_fields.has(key):
		return true
	if DisplayServer.get_name() == "headless":
		_service_field(service, open_ids)
		return true
	if _field_jobs.has(key):
		var running: Dictionary = _field_jobs[key]
		if not ThreadJobs.is_done(int(running["task"])):
			return false
		ThreadJobs.wait(int(running["task"]))
		_field_jobs.erase(key)
		if _svc_fields.size() >= int(services_data().get("field_cache_max", 48)):
			_svc_fields.clear()
		_svc_fields[key] = running["field"]
		return true
	if _walk_open.is_empty():
		_make_walk_open()
	var seeds := PackedInt32Array()
	var owners := PackedInt32Array()
	for id in open_ids:
		var df: Vector2i = buildings[id]["door_front"]
		if _has(df):
			seeds.append(_li(df))
			owners.append(id)
	var job := {"field": []}
	var open := _walk_open
	job["task"] = ThreadJobs.start(func() -> void: job["field"] = _flood(seeds, owners, open), "walk field")
	_field_jobs[key] = job
	return false


## Which layout cells the walk fields cross (outdoor open ground), and the ways in from outside.
func _make_walk_open() -> void:
	var n := _k.size()
	_walk_open.resize(n)
	for i in n:
		var k := _k[i]
		_walk_open[i] = 1 if (k == Kind.ROAD or k == Kind.PLAZA or k == Kind.ALLEY or k == Kind.DOCK or k == Kind.YARD \
			or k == Kind.GARDEN or k == Kind.FIELD or k == Kind.CLEARING) else 0
	for c: Vector2i in hedge_row:  # (a gap that a country road makes in it doesn't count here: the street's always does)
		_walk_open[_li(c)] = 0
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


## Furnishes `b` from its InteriorLayout (B4): cells under its ground floor's blocking furniture are
## PROP (so they block before the building streams in and Interiors.activate lays the same tiles),
## and its seats ({cell, face[, from]}: the cell they look at; InteriorLayout.seat_ways) are the layout's ground-floor seats in public
## rooms (tavern patrons, the hero), or any ground-floor seat for a tavern without one there. The
## furniture itself is drawn by InteriorView. False when the building has no usable layout.
func _furnish_from_layout(b: Dictionary) -> bool:
	var lay := Interiors.layout_of(b)
	if lay.is_empty():
		return false
	var f0: Dictionary = lay["floors"][0]
	for p: Dictionary in f0["furniture"]:
		if Interiors.blocks(p):
			for c in Interiors.piece_cells(p):
				if _kind(c) == Kind.FLOOR:
					_set_kind(c, Kind.PROP)
	if String(b["type"]) in ["tavern", "inn"]:
		var public := {}
		for rm: Dictionary in f0["rooms"]:
			if bool(rm["public"]):
				public[int(rm["id"])] = true
		var seats: Array = []
		var any: Array = []
		for st: Dictionary in lay["seats"]:
			if int(st["floor"]) != 0 or st["cell"] == b["inside"] or String(st["tag"]) == "privy_seat":
				continue
			var f := maxi(0, InteriorLayout.DIR_NAMES.find(String(st["facing"])))
			var seat := {"cell": st["cell"], "face": (st["cell"] as Vector2i) + InteriorLayout.DIRS[f]}
			seat["table"] = _table_of(f0["furniture"], seat)
			if seat["table"] >= 0:
				seat["at"] = [String(st["tag"]), String(f0["furniture"][seat["table"]].get("tag", f0["furniture"][seat["table"]].get("id", "")))]
			if st.has("from"):
				seat["from"] = st["from"]  # (a bench in the wall row: walked to here, then slid onto)
			any.append(seat)
			if public.has(int(st["room"])):
				seats.append(seat)
		if seats.is_empty():
			seats = any
		if seats.is_empty():
			seats = _standing_seats(b, f0)
		b["seats"] = seats
	return true


## A taproom with no chairs or benches laid out: places to stand at the bar and the tables (free floor
## cells in front of a bar counter or counter, or round a table, in a public room), facing it. At most 8.
func _standing_seats(b: Dictionary, f0: Dictionary) -> Array:
	var out: Array = []
	var public := {}
	for rm: Dictionary in f0["rooms"]:
		if bool(rm["public"]):
			for c: Vector2i in rm["cells"]:
				public[c] = true
	var taken := {}
	for p: Dictionary in f0["furniture"]:
		if not String(p["tag"]) in ["bar_counter", "counter", "table"]:
			continue
		# (the side it faces: never behind the bar, where the staff stand)
		var ds: Array = [InteriorLayout.DIRS[maxi(0, InteriorLayout.DIR_NAMES.find(String(p["facing"])))]]
		if String(p["tag"]) == "table":
			ds = [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]
		for q in Interiors.piece_cells(p):
			for d: Vector2i in ds:
				var c: Vector2i = q + d
				if out.size() >= 8 or taken.has(c) or not public.has(c) or c == b["inside"] or _kind(c) != Kind.FLOOR 						or _layout_blocked(b).has(c):
					continue
				taken[c] = true
				out.append({"cell": c, "face": q})
	return out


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


## The number of the table (booth, bar) in a storey's furniture that one sits at on `seat`, or -1: guests of one table sit together (TownsfolkSchedule).
static func _table_of(furniture: Array, seat: Dictionary) -> int:
	for i in furniture.size():
		var p: Dictionary = furniture[i]
		var tag := String(p.get("tag", p.get("id", "")))
		var r := Rect2i(p["cell"], p["size"])
		if tag == "booth" and r.has_point(seat["cell"]) or (tag.ends_with("table") or tag == "bar_counter") and r.has_point(seat["face"]):
			return i
	return -1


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
	var market_day := not is_village and BuildingShape.layout_version >= SettlementLayout.NEW_LOTS  # (TownMarket sets the stalls)
	for lm in layout.landmarks:
		if market_day and lm.type == "market_stall":
			continue
		var r := Rect2i(Rect2i(lm.rect).position + origin, Rect2i(lm.rect).size)
		var kind := String(lm.type)
		if kind == "market_stall":
			kind = "stall"
		var at := r.position + r.size / 2
		if r.size.x <= 1 or r.size.y <= 1:
			at = r.position + Vector2i(r.size.x - 1, r.size.y - 1)
		var prop := {"cell": at, "kind": kind}
		if kind == "fountain":
			prop["size"] = r.size.x  # tiles across (2; the market's is bigger in open cities): PropArt reads it from the node's meta "size"
		elif kind in ["fishing_boat", "net_rack", "spoil_heap", "ore_yard"] and r.size.y > r.size.x:
			prop["turn"] = 90.0  # (the 3D view: it lies along y)
		props.append(prop)
		for y in range(r.position.y, r.end.y):
			for x in range(r.position.x, r.end.x):
				_set_kind(Vector2i(x, y), Kind.PROP)
				if kind in ["spoil_heap", "ore_yard"]:
					mud_props[Vector2i(x, y)] = true
				paved_props[Vector2i(x, y)] = true  # (every landmark stands on the street's ground: a well's bare dirt showed as a hard square)
	for hp in layout.hitching_posts:
		props.append({"cell": Vector2i(hp.cell) + origin, "kind": "hitching_post"})
	if is_village and BuildingShape.layout_version >= SettlementLayout.NEW_LOTS:
		_make_green()


## Where the minstrel of a new city sits and plays: a crate on a rug in the market square, a stroll from the fountain, facing the camera, with bare paving before it for those
## who stop to listen, nothing tall in the way, and out of the way of the streets. {} without room. Always under a light (the owner, 30 December): `lamp` is the kerb of a
## flower bed at their side, where StreetLamps sets a lamppost for them; without such a bed one of the evening's fires is near.
var stage := {}
var market: Array[Dictionary] = []  # the stalls of a new city (TownMarket)

const STAGE_AHEAD := [Vector2i(3, 0), Vector2i(0, 3), Vector2i(4, 2), Vector2i(2, 4)]  # where they stand and listen


func _make_stage() -> void:
	var r := Rect2i(layout.market_rect.position + origin, layout.market_rect.size)
	var stalls: Array[Vector2i] = []
	var well := r.get_center()
	for p: Dictionary in props:
		if r.has_point(p["cell"]):
			stalls.append(p["cell"])
			if String(p["kind"]) == "fountain":
				well = p["cell"]
	var lanes := {}
	for st: Dictionary in layout.streets:
		for c: Vector2i in st.get("path", []):
			if r.grow(3).has_point(c + origin):
				lanes[c + origin] = true
	var fires: Array[Vector2i] = []  # (the strong lights of the evening, LightPlan)
	for l: Dictionary in layout.lights:
		if int(l.rank) == 2:
			fires.append(Vector2i(l.get("stand", l.cell)) + origin)
	var best := NO_CELL
	var light := NO_CELL
	var most := -INF
	var inner := r.grow(-3)
	for y in range(inner.position.y, inner.end.y):
		for x in range(inner.position.x, inner.end.x):
			var c := Vector2i(x, y)
			if not _bare(Rect2i(c - Vector2i.ONE, Vector2i(4, 4))) or STAGE_AHEAD.any(func(d: Vector2i) -> bool: return not _bare(Rect2i(c + d, Vector2i.ONE))):
				continue
			if maxi(absi(c.x - spawn_cell.x), absi(c.y - spawn_cell.y)) < 4:
				continue
			var by: float = fires.reduce(func(least: float, f: Vector2i) -> float: return minf(least, Vector2(f - c).length()), INF)
			if by < 2.0:
				continue
			var lamp := _kerb_beside(c)
			var s := -absf(Vector2(c).distance_to(Vector2(well)) - 7.0) - (clampf(by - 2.5, 0.0, 6.0) * 4.0 + 2.0 if lamp == NO_CELL else 0.0)
			for p in stalls:
				var d := p - c
				if d.x + d.y > 0 and d.x + d.y < 12 and absi(d.x - d.y) < 5:  # (it would stand before them)
					s -= 6.0
				elif Vector2(d).length() < 6.0:
					s -= 4.0
			for k in range(2, 14):  # a house between them and the camera
				var row: Array = [-1, 0, 1, 2].filter(func(w: int) -> bool: return _kind(c + Vector2i(k + w, k - w)) in [Kind.BUILDING, Kind.FLOOR, Kind.WALL])
				if not row.is_empty():
					s -= float(15 - k) * 1.2
					break
			for y2 in range(-1, 3):
				for x2 in range(-1, 3):
					s -= float(lanes.has(c + Vector2i(x2, y2)))
			for k in range(2, 5):  # trees or flowers behind them
				s += 1.0 if is_island(c - Vector2i(k, k)) else 0.0
			if s > most:
				most = s
				best = c
				light = lamp
	if best == NO_CELL:
		return
	stage = {"cell": best, "lamp": light, "from": best + Vector2i(0, -1), "face": Vector2(best + Vector2i.ONE)}  # (the face as Vector2: it is not a walkable cell)
	props.append({"cell": best, "kind": "minstrel", "turn": 45.0})
	for c: Vector2i in [best, best + Vector2i(1, 0), best + Vector2i(0, 1), best + Vector2i.ONE]:
		_set_kind(c, Kind.PROP)
		paved_props[c] = true


## The cell of a flower bed's rim beside somebody who sits at `c` and looks to the camera: left or right of them or a little before them, two or three cells off.
func _kerb_beside(c: Vector2i) -> Vector2i:
	var best := NO_CELL
	var most := 0.0
	for y in range(-3, 5):
		for x in range(-3, 5):
			var d := Vector2(x, y) - Vector2(0.3, 0.3)
			var before := (d.x + d.y) * 0.7071
			if before < -0.6 or before > 2.0 or d.length() < 1.7 or d.length() > 3.3 or absf(d.x - d.y) * 0.7071 < 1.4 or not is_island(c + Vector2i(x, y)):
				continue
			if [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN].all(func(o: Vector2i) -> bool: return is_island(c + Vector2i(x, y) + o)):
				continue
			var s := 9.0 - absf(before - 0.7) - d.length()
			if s > most:
				most = s
				best = c + Vector2i(x, y)
	return best


## Is all of this level open paving, with nothing on it?
func _bare(r: Rect2i) -> bool:
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			var c := Vector2i(x, y)
			if _kind(c) != Kind.PLAZA or is_island(c) or layout.height[_li(c)] != layout.height[_li(r.position)]:
				return false
	return true


## A new village's square is bare earth (the owner, 28 December; the wheels that crossed it: VillageTracks). What stands there stands beside it, on the grass at its rim, never
## where people walk and ride (the owner, 30 December): the notice board with its face to the square and to the camera, a lantern near each corner. On a large square
## somebody has left a cart.
func _make_green() -> void:
	var r := Rect2i(layout.market_rect.position + origin, layout.market_rect.size)
	var lanes: Array[Vector2] = []
	for st: Dictionary in layout.streets:
		for c: Vector2i in st.path:
			if r.grow(4).has_point(c + origin) and Vector2(c + origin).distance_to(Vector2(r.get_center())) > 4.0:
				lanes.append(Vector2(c + origin))
	var ways := {}  # (nobody walks round the notice board to get in at the tavern)
	for b in buildings:
		if b.has("door_front") and r.grow(6).has_point(b["door_front"]):
			for c in SettlementLayout.way_to_door(b["door_front"], b["door_front"] - b["door"]):
				ways[c] = true
	var ruts := PackedVector2Array()
	for l: Dictionary in VillageTracks.lines(self):
		for p: Vector2 in l.points:
			if r.grow(9).has_point(Vector2i(p)):
				ruts.append(p)
	var board := _beside_green(r, ruts, ways, Vector2(r.get_center()) + Vector2(-2.0, -2.0), Vector2i(3, 1), 6.0)
	var side := _beside_green(r, ruts, ways, Vector2(r.get_center()) + Vector2(-2.0, -2.0), Vector2i(1, 3), 6.0)  # (with its back to the west)
	if board.size.x > 0:
		_set_down(board, "notice_board", 0.0, true)
	elif side.size.x > 0:
		_set_down(side, "notice_board", 90.0, true)
	else:
		_set_down(_clear_of(lanes, ways, r, r.position + Vector2i(1 if r.size.x < 14 else 6, 0 if r.size.x < 14 else 1), Vector2i(3, 1), 3), "notice_board", 0.0)
	if r.size.x >= 14:  # (a small square has no room for a cart)
		_set_down(_clear_of(lanes, ways, r, Vector2i(r.end.x - 5, r.position.y + 1), Vector2i(2, 1), 3), "cart", 12.0)
	for corner: Vector2i in [r.position, Vector2i(r.end.x - 1, r.position.y), Vector2i(r.position.x, r.end.y - 1), r.end - Vector2i.ONE]:
		var at := _beside_green(r, ruts, ways, Vector2(corner) + Vector2(0.5, 0.5), Vector2i.ONE, 5.0)
		if at.size.x > 0 and not props.any(func(p: Dictionary) -> bool: return p.kind == "lantern" and Vector2(p.cell - at.position).length() < 5.0):
			_set_down(at, "lantern", 0.0, true)


## The place for something of `size` on the grass at the rim of the green nearest to `want`: a cell off all trodden ground, clear of the ruts and of the ways to the doors, and
## not hidden behind a house. What is long looks along its short side (y or x), and the green or a lane lies before it. Without room: a rect of no size.
func _beside_green(r: Rect2i, ruts: PackedVector2Array, ways: Dictionary, want: Vector2, size: Vector2i, reach: float) -> Rect2i:
	const SOFT := [Kind.NONE, Kind.YARD, Kind.CLEARING, Kind.PASTURE]
	const TROD := [Kind.ROAD, Kind.PLAZA, Kind.ALLEY]
	var best := Rect2i(Vector2i.ZERO, Vector2i.ZERO)
	var least := INF
	var from := r.grow(ceili(reach))
	for y in range(from.position.y, from.end.y):
		for x in range(from.position.x, from.end.x):
			var one := Rect2i(Vector2i(x, y), size)
			var s := (Vector2(one.position) + Vector2(size) * 0.5).distance_to(want)
			if s >= least:
				continue
			var ok := true
			for cy in range(y - 1, one.end.y + 1):
				for cx in range(x - 1, one.end.x + 1):
					var c := Vector2i(cx, cy)
					var k := _kind(c)
					ok = ok and not ways.has(c) and (k in SOFT if one.has_point(c) else not k in [Kind.PROP, Kind.BUILDING, Kind.WALL, Kind.GARDEN, Kind.WATER, Kind.ROCK, Kind.FIELD])
			if not ok:
				continue
			var ahead := Vector2i(0, 1) if size.x > size.y else Vector2i(1, 0)
			var edge := 99  # (how far it is to the trodden ground before it, or on any side of a single post)
			for k in range(1, 5):
				var seen: Array = [one.end - Vector2i.ONE - size / 2 + ahead * k] if size != Vector2i.ONE else [Vector2i(x + k, y), Vector2i(x - k, y), Vector2i(x, y + k), Vector2i(x, y - k)]
				if seen.any(func(c: Vector2i) -> bool: return _kind(c) in TROD):
					edge = k
					break
			if edge > 3:
				continue
			if range(1, 9).any(func(k: int) -> bool: return _kind(one.end - Vector2i.ONE + Vector2i(k, k)) in [Kind.BUILDING, Kind.FLOOR]):
				continue  # (a house stands before it)
			var middle := Rect2(one).grow(0.9)
			for p in ruts:
				ok = ok and not middle.has_point(p)
			if ok:
				least = s
				best = one
	return best


## The place for something of `size` within `reach` cells of `want` that wheels keep farthest from (3 cells are enough), on the square's free ground.
func _clear_of(lanes: Array[Vector2], ways: Dictionary, r: Rect2i, want: Vector2i, size: Vector2i, reach: int) -> Rect2i:
	var best := Rect2i(want, size)
	var most := -INF
	var mid := Vector2i(10, 8).min(Vector2i(Vector2(r.size) * 0.55))  # (where the wheels turn round the well)
	var loop := VillageTracks.ROUND_WELL.min(Vector2(r.size) * VillageTracks.SHARE)
	for y in range(-reach, reach + 1):
		for x in range(-reach, reach + 1):
			var one := Rect2i(want + Vector2i(x, y), size)
			var free := r.encloses(one) and not one.intersects(Rect2i(r.get_center() - mid / 2, mid))
			for cy in range(one.position.y - 1, one.end.y + 1):  # (nor beside another thing)
				for cx in range(one.position.x - 1, one.end.x + 1):
					free = free and _kind(Vector2i(cx, cy)) != Kind.PROP and not ways.has(Vector2i(cx, cy)) and (_kind(Vector2i(cx, cy)) == Kind.PLAZA or not one.has_point(Vector2i(cx, cy)))
			if not free:
				continue
			var near := 3.0
			for l in lanes:
				near = minf(near, l.distance_to(Vector2(one.position) + Vector2(one.size - Vector2i.ONE) * 0.5))
			near = minf(near, absf(((Vector2(one.position) + Vector2(one.size) * 0.5 - Vector2(r.get_center())) / loop).length() - 1.0) * minf(loop.x, loop.y))
			var s := near * 2.0 - Vector2(x, y).length() * 0.4
			if s > most:
				most = s
				best = one
	return best


## `grass`: beside the paving (_beside_green has looked), and its ground stays as it is.
func _set_down(r: Rect2i, kind: String, turn: float, grass := false) -> void:
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			if _kind(Vector2i(x, y)) != Kind.PLAZA and not grass:
				return
	props.append({"cell": r.position + r.size / 2, "kind": kind, "turn": turn})
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			_set_kind(Vector2i(x, y), Kind.PROP)
			if not grass:
				paved_props[Vector2i(x, y)] = true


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
	if gates.is_empty():
		return from
	if gates.has(from) or inside_walls(from) == inside_walls(to):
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
		var trail := Vector2(to - g).length()
		var d := lead + trail
		if d < best_d and not (g == _entered_by and to == _trip_to):
			best_d = d
			best = g
	if best != from and to == _trip_to and _entered_by != NO_CELL and not inside_walls(to):
		_exited_by = best  # (the gate this trip leaves by: not to be entered again by city_crossing_waypoint)
		_trip_to = to
	return best


## Does the straight line from `a` to `b` pass through the walled city?
func _crosses_wall(a: Vector2i, b: Vector2i) -> bool:
	var d := Vector2(b - a)
	var n := int(d.length() / 2.0)
	for i in range(1, n):
		var c := a + Vector2i((d * (float(i) / float(n))).round())
		if _has(c) and inside_walls(c):
			return true
	return false


## For a hero outside the wall going to a spot outside it on the far side of the city, who has found
## that the way round is shut (hops along the line end in a pocket against the wall, a lake or the
## land's shape): by the city. First to the gate that is nearest on foot and best placed for the goal,
## then in through it (the way out is chosen by `gate_waypoint` from there, never the gate it came in
## by). `from` when the city is not in the way, or no gate can be reached from here.
func city_crossing_waypoint(from: Vector2i, to: Vector2i) -> Vector2i:
	if gates.is_empty() or inside_walls(from) or inside_walls(to) or not _crosses_wall(from, to):
		return from
	if to == _trip_to and _exited_by != NO_CELL:
		return from  # (this trip already went through the city and left it by a gate: on to the goal, not back in)
	if gates.has(from):
		_entered_by = from
		_trip_to = to
		for d: Vector2i in [Vector2i(0, 1), Vector2i(0, -1), Vector2i(1, 0), Vector2i(-1, 0)]:
			var k := _kind(from + d) if _has(from + d) else Kind.WALL
			if inside_walls(from + d) and (k == Kind.ROAD or k == Kind.PLAZA or k == Kind.ALLEY):
				return from + d
		return from
	_trip_to = to
	_entered_by = NO_CELL
	_exited_by = NO_CELL
	var best := from
	var best_d := INF
	for gi in gates.size():
		var steps := outside_steps(gi, from)
		var lead := float(steps) if steps >= 0 else 2.0 * Vector2(gates[gi] - from).length()  # (off the streets and fields: by eye)
		var d := lead + Vector2(to - gates[gi]).length()
		if d < best_d:
			best_d = d
			best = gates[gi]
	return best


var _entered_by := NO_CELL  # the gate a trip across the city went in by (its way out is another gate)
var _exited_by := NO_CELL  # the gate it is to leave by
var _trip_to := NO_CELL  # that trip's goal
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
	_index_relief()


## Where the relief is (the bounding rect and the 16-cell blocks).
func _index_relief() -> void:
	var lo := Vector2i(1 << 30, 1 << 30)
	var hi := Vector2i(-(1 << 30), -(1 << 30))
	for i in _relief.size():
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
	# The spawn can be a fountain or stall at this point (it is moved clear later): start the walk
	# from the nearest open street cell instead, or the whole connecting pass would be skipped.
	var spawn := settlement.spawn_cell() - origin
	var start := -1
	for r in range(0, 24):
		var best_d := 1 << 30
		for dy in range(-r, r + 1):
			for dx in range(-r, r + 1):
				if maxi(absi(dx), absi(dy)) != r:
					continue
				var sc := spawn + Vector2i(dx, dy)
				if not layout.has(sc):
					continue
				var si := layout.idx(sc)
				if open[si] == 1 and (_k[si] == Kind.ROAD or _k[si] == Kind.PLAZA) and dx * dx + dy * dy < best_d:
					best_d = dx * dx + dy * dy
					start = si
		if start >= 0:
			break
	if start < 0:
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
# Villages: an innkeeper and patrons, residents and farmers (townsfolk.json "village"). Cities
# (roadmap 14.9, docs/plans/14_9_roles.md, data/settlement/roles.json): residents and farmers as
# before, the watch (gate, wall and market guards), and staff for every workplace from its
# catalogue roles, standing on the interior layout's NPC anchors, each with a shift.

func _make_people() -> void:
	var cfg := people()
	var roles: Dictionary = cfg.get("npc_roles", {})
	var names: Array = cfg.get("names", ["Townsperson"])
	var names_f: Array = cfg.get("names_f", names)
	var wander_r := int(cfg.get("town_wander", 30))
	var vcfg: Dictionary = cfg.get("village", {})
	if is_village and not town_people:
		var tv := building_named("tavern")
		if not tv.is_empty():
			var tnpcs: Array = vcfg.get("tavern_npcs", ["innkeeper"])
			if BuildingShape.layout_version >= 7 and vcfg.has("tavern_npcs_v7"):
				tnpcs = vcfg["tavern_npcs_v7"]  # (big taverns, layout 7: a full house)
			for role: String in tnpcs:
				_add_npc(role, tv, roles, names, names_f)
				if BuildingShape.layout_version >= SettlementLayout.NEW_LOTS:
					_give_post(npc_specs[-1], tv)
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
		_make_city_people(cfg, roles, names, names_f)
	for spec in npc_specs:
		if int(spec.get("wander", 0)) < 0:
			spec["wander"] = wander_r  # "anywhere in town" is a stroll round home in a city this size
		if not spec.has("area"):
			spec["area"] = bounds  # (errands reach across the city)
	_assign_routines()
	if is_village:
		_protect_villager_spots()
	else:
		if not stage.is_empty():
			_add_minstrel(names, names_f)
		TownMarket.people(self)


## Who works in a new village's tavern has a place there instead of strolling about at the door: the innkeeper behind the bar, the cook at the pot, the barmaid from table to table.
func _give_post(spec: Dictionary, b: Dictionary) -> void:
	var role := String(spec["role"])
	var at := _counter_spot(b) if role == "innkeeper" else _work_spot(b, role, 0, {}) if role in ["cook", "barmaid"] else {}
	if at.is_empty():
		return
	_spot_used[at["cell"]] = true
	spec["home"] = at["cell"]
	var routine := {"shift": "all", "work": [at["cell"]], "work_face": [Vector2(at["face"])], "sleep": at["cell"], "still": true}
	spec["routine"] = routine
	if role == "barmaid":
		_wait_at_tables(routine, b)


## The barmaid's rounds: a place to stand at each table.
func _wait_at_tables(routine: Dictionary, b: Dictionary) -> void:
	var at := {}
	var kept := {}
	for s: Dictionary in b.get("seats", []):
		kept[s["cell"]] = true
		kept[s.get("from", s["cell"])] = true
	var blocked := _layout_blocked(b)
	for s: Dictionary in b.get("seats", []):
		var t := int(s.get("table", -1))
		if t < 0 or at.has(t):
			continue
		for d in SettlementLayout.DIRS:
			var c: Vector2i = s["face"] + d * (1 if d.x + d.y < 0 else 2)
			for q: Vector2i in [c, (s["cell"] as Vector2i) + d]:
				if not at.has(t) and _kind(q) == Kind.FLOOR and not blocked.has(q) and not kept.has(q) and not _spot_used.has(q):
					at[t] = q
					routine["work"].append(q)
					routine["work_face"].append(Vector2(s["face"]))
	routine["serves"] = true
	routine["still"] = true  # (no strolls between)


## They come last and roll no dice, so everybody else keeps their name, look and day.
func _add_minstrel(names: Array, names_f: Array) -> void:
	var h := hash([seed_for_looks(), "minstrel"])
	var female := posmod(h, 2) == 1 and not names_f.is_empty()
	var pool := names_f if female else names
	var rc := roles_data()
	var routine := {"shift": "hours", "hours": rc.get("minstrel_hours", [7.5, 22.5]), "stage": stage, "work": [stage["from"]], "still": true, "sleep": stage["from"]}
	var house := _house_for(stage["cell"], int(rc.get("house_capacity", 2)))
	if not house.is_empty():
		routine["sleep"] = house["inside"]
	var seats := _tavern_seats_near(stage["cell"])
	if not seats.is_empty():
		routine["evening_seats"] = seats
	npc_specs.append({"role": "minstrel", "name": "%s the Minstrel" % (pool[posmod(h / 7, pool.size())] if not pool.is_empty() else "Robin"),
		"look": PeopleLook.townsperson("minstrel", female, h), "wander": 0, "home": stage["from"], "inside": routine["sleep"], "area": bounds, "routine": routine})


## No kit dressing (B4) on a villager's spots (home, inside, work, sleep...) or the cells round them
## (the way to them): those cells come out of every building's yard. Indoor spots are already off
## the layout's furniture (_add_npc).
func _protect_villager_spots() -> void:
	var keep := {}
	for spec in npc_specs:
		var cells: Array[Vector2i] = []
		SettlementStreamer._cells_in(spec, cells, 0)
		for c in cells:
			keep[c] = true
			for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
				keep[c + d] = true
	for b in buildings:
		if b.has("yard"):
			var left: Array[Vector2i] = []
			for c: Vector2i in b["yard"]:
				if not keep.has(c):
					left.append(c)
			b["yard"] = left


func _make_city_people(cfg: Dictionary, roles: Dictionary, names: Array, names_f: Array) -> void:
	var rc := roles_data()
	# Residents in the houses nearest the market, farmers at the nearest farms.
	var houses := buildings.filter(func(b: Dictionary) -> bool: return String(b["type"]) in ["house", "villa", "shack"] and b.has("inside"))
	houses.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return _d2(a, spawn_cell) < _d2(b, spawn_cell))
	for i in mini(int(cfg.get("residents", 16)), houses.size()):
		_add_npc("resident", houses[i], roles, names, names_f)
		_house_load[int(houses[i]["sid"])] = 1
	var farms := buildings.filter(func(b: Dictionary) -> bool: return String(b["type"]) == "farmhouse" and b.has("inside"))
	farms.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return _d2(a, spawn_cell) < _d2(b, spawn_cell))
	for i in mini(int(cfg.get("farmers", 4)), farms.size()):
		_add_npc("farmer", farms[i], roles, names, names_f)
	_sleep_houses = buildings.filter(func(b: Dictionary) -> bool: return String(b["type"]) in ["house", "shack"] and b.has("inside"))
	var room := int((rc.get("budget", {}) as Dictionary).get("max_townsfolk", 240)) - npc_specs.size()
	if not town_people:
		room -= _make_watch(rc, roles, names, names_f, room)
	for job: Dictionary in _staff_jobs(rc):
		if room <= 0:
			break
		if _add_staff(job, rc, roles, names, names_f):
			room -= 1


## Everyone's look follows from the settlement and their place in it.
func seed_for_looks() -> int:
	return hash([bounds, spawn_cell])


## Name, title, look and stroll range of a new townsperson of `role` (not yet added).
func _new_spec(role: String, roles: Dictionary, names: Array, names_f: Array) -> Dictionary:
	var r: Dictionary = roles.get(role, {})
	if role in ["patron", "resident"]:
		_rng.randi_range(0, 2)  # (the pick of an old look, kept so that everyone in saved games keeps their name)
	var k := _rng.randi_range(0, 3)
	var female := String(r.get("sex", "")) != "m" and (bool(r.get("female", false)) or k % 2 == 1) and not names_f.is_empty()
	var pool := names_f if female else names
	var person: String = pool[_rng.randi_range(0, pool.size() - 1)] if not pool.is_empty() else "Townsperson"
	var title: String = r.get("title", role.capitalize() if not roles.has(role) else "")
	var wander: Variant = r.get("wander", 4)
	return {
		"role": role,
		"name": person if title == "" else "%s the %s" % [person, title],
		"look": PeopleLook.townsperson(role, female, hash([seed_for_looks(), role, npc_specs.size(), k])),
		"wander": -1 if String(str(wander)) == "town" else int(wander),
	}


func _add_npc(role: String, home: Dictionary, roles: Dictionary, names: Array, names_f: Array) -> void:
	var r: Dictionary = roles.get(role, {})
	var spec := _new_spec(role, roles, names, names_f)
	spec["home"] = home["door_front"]
	spec["workplace"] = home.get("name", "")
	spec["inside"] = home.get("inside", home["door_front"])
	var interior: Rect2i = home.get("interior", Rect2i())
	if bool(r.get("indoors", false)) and interior.has_area():
		var inside: Vector2i = home["inside"]
		var spot := inside
		var choices: Array[Vector2i] = []
		for dy in range(-2, 3):
			for dx in range(-2, 3):
				var c := inside + Vector2i(dx, dy)
				if c != inside and interior.has_point(c) and _kind(c) == Kind.FLOOR and not _layout_blocked(home).has(c):
					choices.append(c)  # (never on the layout's furniture, seats included, or its stairs)
		if not choices.is_empty():
			spot = choices[_rng.randi_range(0, choices.size() - 1)]
		spec["home"] = spot
		spec["stay_in"] = interior
		spec["area"] = interior.grow(1)
		spec["wander"] = mini(int(spec["wander"]) if int(spec["wander"]) > 0 else 3, 3)
	if role == "farmer":
		spec["area"] = Rect2i((spec["home"] as Vector2i) - Vector2i(24, 24), Vector2i(49, 49)).intersection(bounds)
	npc_specs.append(spec)


# --- staff (roadmap 14.9) ---------------------------------------------------------------------------

## Where the king stands at his throne (his post), or NO cell (-99999) when this settlement has no king.
func king_spot() -> Vector2i:
	for spec: Dictionary in npc_specs:
		if String(spec.get("role", "")) == "king":
			var work: Array = (spec.get("routine", {}) as Dictionary).get("work", [])
			return Vector2i(work[0]) if not work.is_empty() else Vector2i(spec["home"])
	return Vector2i(-99999, -99999)


## The staff of building `b`: their npc_specs.
func staff_at(b: Dictionary) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for i: int in staff_of.get(int(b.get("sid", -1)), []):
		out.append(npc_specs[i])
	return out


## Every job to fill, most wanted first: {b (building index), role, k (index within the role),
## prio, keeper, extra?}. prio 0: the first role of service and landmark buildings; 1: their
## other roles and extras; 2, 3: the same for the other workplaces. Nearer the market first.
func _staff_jobs(rc: Dictionary) -> Array[Dictionary]:
	var jobs: Array[Dictionary] = []
	var prio_types: Array = rc.get("priority_types", [])
	var none: Array = rc.get("no_staff_types", [])
	var skip: Dictionary = rc.get("skip_roles", {})
	var extras: Dictionary = rc.get("extras", {})
	var core: Dictionary = rc.get("core_roles", {})  # type -> {role: how many of them (first k) are as wanted as the keeper}
	var centre := plaza.get_center()
	for b in buildings:
		var type := String(b["type"])
		if bool(b.get("plot", false)) or not b.has("inside") or type in none:
			continue
		var info := Settlement.type_info(type)
		var base := 0 if (type in prio_types or not (info.get("services", []) as Array).is_empty()) else 2
		var cat: Dictionary = info.get("roles", {})
		var d := _d2(b, centre)
		var first := true
		for role: String in cat:
			if role in (skip.get(type, []) as Array):
				continue
			for k in int(cat[role]):
				var keeper := first and k == 0
				var is_core := k < int((core.get(type, {}) as Dictionary).get(role, 0))
				jobs.append({"b": int(b["sid"]), "role": role, "k": k, "keeper": keeper,
					"prio": 0 if (keeper or is_core) and base == 0 else (base if keeper else base + 1), "d": d, "seq": jobs.size()})
			first = false
		for ex: Dictionary in extras.get(type, []):
			var ex_count := int(ex.get("count_v7", ex.get("count", 1))) if BuildingShape.layout_version >= 7 else int(ex.get("count", 1))
			for k in ex_count:
				jobs.append({"b": int(b["sid"]), "role": String(ex["role"]), "k": k, "keeper": false,
					"prio": int(ex.get("prio", base + 1)), "d": d, "seq": jobs.size(), "extra": ex})
	jobs.sort_custom(func(a: Dictionary, c: Dictionary) -> bool:
		if int(a["prio"]) != int(c["prio"]):
			return int(a["prio"]) < int(c["prio"])
		if int(a["d"]) != int(c["d"]):
			return int(a["d"]) < int(c["d"])
		return int(a["seq"]) < int(c["seq"]))
	return jobs


## The shift of `role` in a building of `type`: day, night or all (split: alternate by k).
static func shift_for(rc: Dictionary, type: String, role: String, k: int) -> String:
	var s := String(((rc.get("type_shift", {}) as Dictionary).get(type, {}) as Dictionary).get(role,
		(rc.get("role_shift", {}) as Dictionary).get(role, rc.get("default_shift", "day"))))
	if s == "split":
		s = "day" if k % 2 == 0 else "night"
	return s


func _add_staff(job: Dictionary, rc: Dictionary, roles: Dictionary, names: Array, names_f: Array) -> bool:
	var bi := int(job["b"])
	var b: Dictionary = buildings[bi]
	var role := String(job["role"])
	var k := int(job["k"])
	var type := String(b["type"])
	var ex: Dictionary = job.get("extra", {})
	var interior: Rect2i = b["interior"]
	if bool(ex.get("seats", false)):  # patrons: a seat, all day
		var seats: Array = b.get("seats", [])
		if seats.is_empty():
			return false
		_add_npc(role, b, roles, names, names_f)
		npc_specs[-1]["routine"] = {"seats": seats}
		_note_staff(bi)
		return true
	var at := _work_spot(b, role, k, ex)
	if at.is_empty():
		return false
	var keeper_post := false  # (the keeper stays behind the counter all shift: no other spots, no strolls)
	var trade_spot := {}  # (a keeper stands behind the counter; their trade's spot becomes a second place to work)
	if bool(job["keeper"]) and not ex.has("room"):
		var behind := _counter_spot(b)
		if not behind.is_empty() and behind["cell"] != at["cell"]:
			trade_spot = at
			at = behind
			keeper_post = true
	var spot: Vector2i = at["cell"]
	_spot_used[spot] = true
	var shift := String(ex["shift"]) if ex.has("shift") else shift_for(rc, type, role, k)
	var spec := _new_spec(role, roles, names, names_f)
	spec["home"] = spot
	spec["inside"] = spot
	spec["workplace"] = String(b["name"])
	spec["building"] = bi
	spec["wander"] = 2
	# (faces as Vector2: the streamer keeps every Vector2i of a spec walkable, and a face is furniture)
	var routine := {"shift": shift, "work": [spot], "work_face": [Vector2(at["face"])]}
	if keeper_post:
		routine["still"] = true
	elif role == "barmaid" and BuildingShape.layout_version >= SettlementLayout.NEW_LOTS:
		_wait_at_tables(routine, b)
	else:
		for more: Dictionary in _more_spots(b, spot, int(rc.get("extra_spots", 2))):
			(routine["work"] as Array).append(more["cell"])
			(routine["work_face"] as Array).append(Vector2(more["face"]))
	var live_in := type in (rc.get("live_in_types", []) as Array) or bool(job["keeper"])
	var sleep := spot
	if not live_in:
		var h := _house_for(b["door_front"], int(rc.get("house_capacity", 2)))
		if h.is_empty():
			live_in = true
		else:
			sleep = h["inside"]
	if live_in:
		sleep = _sleep_spot(b, spot)
		spec["stay_in"] = interior
		spec["area"] = interior.grow(1)
	else:
		routine["work_in"] = interior
		if shift == "day" and _rng.randf() < float(rc.get("evening_tavern", 0.4)):
			var seats := _tavern_seats_near(sleep)
			if not seats.is_empty():
				routine["evening_seats"] = seats
		elif shift == "night":
			routine["errands"] = _errand_cells()
	if role == "king":
		# The king sits on his throne all day, never strolling, and goes to bed in the royal chambers at night.
		var throne := _throne_seat(b)
		if not throne.is_empty():
			routine["throne"] = {"cell": throne["cell"], "face": Vector2(throne["face"])}  # (the face as Vector2: it is not a walkable cell)
			routine["work"] = [throne["cell"]]
			routine["work_face"] = [Vector2(throne["face"])]
			routine["still"] = true
			spec["home"] = throne["cell"]
			spec["inside"] = throne["cell"]
			spec["wander"] = 0
		var bed := _king_bed(b)
		if bed != NO_CELL:
			sleep = bed
	routine["sleep"] = sleep
	if shift == "day":
		routine["inside"] = sleep  # (where they are at night, as for everyone else)
	spec["routine"] = routine
	spec["shift"] = shift
	npc_specs.append(spec)
	_note_staff(bi)
	return true


func _note_staff(bi: int) -> void:
	if not staff_of.has(bi):
		staff_of[bi] = []
	(staff_of[bi] as Array).append(npc_specs.size() - 1)


## Where `role` (its `k`th) works in `b`: {cell, face} — the layout's anchor for it (an extra:
## a cell of its room type), moved to the nearest plain floor cell clear of the layout's blocking
## furniture and stairs (so it is walkable before and after the building is activated). {} when
## the building has no floor.
func _work_spot(b: Dictionary, role: String, k: int, ex: Dictionary) -> Dictionary:
	var lay := Interiors.layout_of(b)
	var want: Vector2i = b["inside"]
	var face := TownsfolkSchedule.NO_CELL
	var piece := -1
	if not lay.is_empty():
		var f0: Dictionary = lay["floors"][0]
		if ex.has("room"):
			var cells: Array = []
			for r: Dictionary in f0["rooms"]:
				if String(r["type"]) == String(ex["room"]):
					cells.append_array(r["cells"])
			if not cells.is_empty():
				want = cells[_rng.randi_range(0, cells.size() - 1)]
		else:
			for a: Dictionary in lay["npc_anchors"]:
				if String(a["role"]) == role and int(a["index"]) == k:
					if int(a["floor"]) == 0:
						want = a["cell"]
						piece = int(a.get("piece", -1))
					elif Upstairs.from_layout(b, int(a["floor"])):
						var up := _upper_spot(b, int(a["floor"]), a["cell"], int(a.get("piece", -1)))
						if not up.is_empty():
							return up  # (B4: an upstairs spot, worked upstairs: up the real stairs)
					break
	var c := _floor_spot(b, want)
	if c == NO_CELL:
		return {}
	if piece >= 0:
		for p: Dictionary in lay["floors"][0]["furniture"]:
			if int(p["id"]) == piece:
				var pr := Rect2i(p["cell"], p["size"])
				face = Vector2i(clampi(c.x, pr.position.x, pr.end.x - 1), clampi(c.y, pr.position.y, pr.end.y - 1))
				break
	if face == c:
		face = TownsfolkSchedule.NO_CELL
	return {"cell": c, "face": face}


## The throne of castle `b`: {cell, face} (the cell it looks at), or {}.
func _throne_seat(b: Dictionary) -> Dictionary:
	var lay := Interiors.layout_of(b)
	if lay.is_empty():
		return {}
	for st: Dictionary in lay["seats"]:
		if int(st["floor"]) == 0 and String(st["tag"]) == "throne":
			var f := maxi(0, InteriorLayout.DIR_NAMES.find(String(st["facing"])))
			return {"cell": st["cell"], "face": (st["cell"] as Vector2i) + InteriorLayout.DIRS[f]}
	return {}


## A bed in the castle's royal chambers upstairs (as an Upstairs cell), or NO_CELL.
func _king_bed(b: Dictionary) -> Vector2i:
	var lay := Interiors.layout_of(b)
	if lay.is_empty():
		return NO_CELL
	for bed: Dictionary in lay["beds"]:
		var f := int(bed["floor"])
		if f < 1 or not Upstairs.from_layout(b, f):
			continue
		for rm: Dictionary in lay["floors"][f]["rooms"]:
			if int(rm["id"]) == int(bed["room"]) and String(rm["type"]) == "royal_chambers":
				var c: Vector2i = bed["use_cell"] if bed["use_cell"] != InteriorLayout.NONE else bed["cell"]
				return Upstairs.on_floor(c, f)
	return NO_CELL


## The cell behind the counter of `b` (its ground floor) and the counter it faces: {cell, face}, or {}
## (no counter, or no plain floor behind it).
func _counter_spot(b: Dictionary) -> Dictionary:
	var lay := Interiors.layout_of(b)
	if lay.is_empty():
		return {}
	for p: Dictionary in lay["floors"][0]["furniture"]:
		if String(p["role_anchor"]) != "counter" or p["staff_cell"] == InteriorLayout.NONE:
			continue
		var c: Vector2i = p["staff_cell"]
		if _kind(c) != Kind.FLOOR or _layout_blocked(b).has(c):
			continue
		var pr := Rect2i(p["cell"], p["size"])
		return {"cell": c, "face": Vector2i(clampi(c.x, pr.position.x, pr.end.x - 1), clampi(c.y, pr.position.y, pr.end.y - 1))}
	return {}


## A work spot on upper floor `f` of `b` (B4): the free floor cell of the layout nearest `want` (off
## its furniture, the stair opening and the landing), as an Upstairs cell, facing its piece. {} if none.
func _upper_spot(b: Dictionary, f: int, want: Vector2i, piece: int) -> Dictionary:
	var fl: Dictionary = Interiors.layout_of(b)["floors"][f]
	var landing := Upstairs.landing(b, f - 1)
	var best := NO_CELL
	var best_d := 1 << 30
	for rm: Dictionary in fl["rooms"]:
		for c: Vector2i in rm["cells"]:
			if c == landing or Interiors.upper_tile(b, f, c) != WorldGenerator.Tile.FLOOR:
				continue
			var taken := _spot_used.has(Upstairs.on_floor(c, f))
			var covered := false
			for p: Dictionary in fl["furniture"]:
				if Rect2i(p["cell"], p["size"]).has_point(c) and bool(p.get("blocks", true)):
					covered = true  # (a seat: kept for sitters)
					break
			if covered:
				continue
			var d := (c - want).length_squared() + (1000 if taken else 0)
			if d < best_d:
				best_d = d
				best = c
	if best == NO_CELL:
		return {}
	var face := TownsfolkSchedule.NO_CELL
	for p: Dictionary in fl["furniture"]:
		if int(p["id"]) == piece:
			var pr := Rect2i(p["cell"], p["size"])
			var fc := Vector2i(clampi(best.x, pr.position.x, pr.end.x - 1), clampi(best.y, pr.position.y, pr.end.y - 1))
			if fc != best:
				face = Upstairs.on_floor(fc, f)
	return {"cell": Upstairs.on_floor(best, f), "face": face}


## Up to `n` more places to work beside `spot` ({cell, face}): the use cells of other furniture in
## its room (shelves, crates, the hearth), else plain floor cells round it. Shared freely. (None
## beside an upstairs spot.)
func _more_spots(b: Dictionary, spot: Vector2i, n: int) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	if Upstairs.is_upstairs(spot):
		return out
	var blocked := _layout_blocked(b)
	var interior: Rect2i = b["interior"]
	var ok := func(c: Vector2i) -> bool:
		return c != spot and interior.has_point(c) and _kind(c) == Kind.FLOOR and c != b["inside"] and not blocked.has(c) \
			and not out.any(func(o: Dictionary) -> bool: return o["cell"] == c)
	var lay := Interiors.layout_of(b)
	if not lay.is_empty():
		var f0: Dictionary = lay["floors"][0]
		var room := -1
		for r: Dictionary in f0["rooms"]:
			if (r["cells"] as Array).has(spot):
				room = int(r["id"])
		var pieces: Array = (f0["furniture"] as Array).filter(func(p: Dictionary) -> bool:
			return int(p["room"]) == room and p["use_cell"] != InteriorLayout.NONE)
		for k in pieces.size():  # (a seeded shuffle)
			var j := _rng.randi_range(k, pieces.size() - 1)
			var t: Variant = pieces[k]
			pieces[k] = pieces[j]
			pieces[j] = t
		if BuildingShape.layout_version >= InteriorLayout.EXTRAS_FROM:  # (what a trade tends comes first: the smith's trough and bellows)
			var rules: Dictionary = InteriorLayout.rules()["pieces"]
			var tended := func(p: Dictionary) -> bool: return bool((rules.get(p["tag"], {}) as Dictionary).get("tended", false))
			pieces = pieces.filter(tended) + pieces.filter(func(p: Dictionary) -> bool: return not tended.call(p))
		for p: Dictionary in pieces:
			if out.size() >= n:
				break
			var c: Vector2i = p["use_cell"]
			if ok.call(c):
				var pr := Rect2i(p["cell"], p["size"])
				out.append({"cell": c, "face": Vector2i(clampi(c.x, pr.position.x, pr.end.x - 1), clampi(c.y, pr.position.y, pr.end.y - 1))})
	for r in range(1, 3):
		for dy in range(-r, r + 1):
			for dx in range(-r, r + 1):
				var c := spot + Vector2i(dx, dy)
				if out.size() < n and ok.call(c):
					out.append({"cell": c, "face": TownsfolkSchedule.NO_CELL})
	return out


## The plain floor cell of `b` nearest `want` that no one else works on (shared if all are taken),
## never the cell inside the door, under the layout's blocking furniture or on its stairs.
func _floor_spot(b: Dictionary, want: Vector2i) -> Vector2i:
	var interior: Rect2i = b["interior"]
	var blocked := _layout_blocked(b)
	var best := NO_CELL
	var best_d := 1 << 30
	var shared := NO_CELL
	var shared_d := 1 << 30
	for y in range(interior.position.y, interior.end.y):
		for x in range(interior.position.x, interior.end.x):
			var c := Vector2i(x, y)
			if _kind(c) != Kind.FLOOR or c == b["inside"] or blocked.has(c):
				continue
			var d := (c - want).length_squared()
			if _spot_used.has(c):
				if d < shared_d:
					shared_d = d
					shared = c
			elif d < best_d:
				best_d = d
				best = c
	return best if best != NO_CELL else shared


## Cells of `b` under its layout's blocking furniture or on its stair flight (cached).
func _layout_blocked(b: Dictionary) -> Dictionary:
	var sid := int(b["sid"])
	if _blocked_cache.has(sid):
		return _blocked_cache[sid]
	var out := {}
	var lay := Interiors.layout_of(b)
	if not lay.is_empty():
		for p: Dictionary in lay["floors"][0]["furniture"]:
			if not bool(p.get("blocks", true)):
				continue  # (carpets, banners, the ring: stood on; seats are kept for sitters)
			for c in Interiors.piece_cells(p):
				out[c] = true
		for c: Vector2i in Interiors.flight_of(b).get("cells", []):
			out[c] = true
	_blocked_cache[sid] = out
	return out


## Where someone living in `b` sleeps: beside a ground-floor bed or bunk, else a floor cell away
## from the door; `fallback` when there is none.
func _sleep_spot(b: Dictionary, fallback: Vector2i) -> Vector2i:
	var lay := Interiors.layout_of(b)
	var want := NO_CELL
	if not lay.is_empty():
		var beds: Array = (lay["beds"] as Array).filter(func(x: Dictionary) -> bool: return int(x["floor"]) == 0)
		if not beds.is_empty():
			var bed: Dictionary = beds[_rng.randi_range(0, beds.size() - 1)]
			want = bed["use_cell"] if bed["use_cell"] != InteriorLayout.NONE else bed["cell"]
	if want == NO_CELL:
		var interior: Rect2i = b["interior"]
		var inside: Vector2i = b["inside"]
		want = interior.position + interior.end - Vector2i.ONE - (inside - interior.position)
	var c := _floor_spot(b, want)
	return c if c != NO_CELL else fallback


## The house nearest `near` with room for another sleeper (taken), or {}.
func _house_for(near: Vector2i, capacity: int) -> Dictionary:
	var best := {}
	var best_d := 1 << 30
	for h: Dictionary in _sleep_houses:
		if int(_house_load.get(int(h["sid"]), 0)) >= capacity:
			continue
		var d := ((h["door_front"] as Vector2i) - near).length_squared()
		if d < best_d:
			best_d = d
			best = h
	if not best.is_empty():
		_house_load[int(best["sid"])] = int(_house_load.get(int(best["sid"]), 0)) + 1
	return best


## The seats of the tavern nearest `c` ([] if no tavern has seats).
func _tavern_seats_near(c: Vector2i) -> Array:
	return _tavern_near(c).get("seats", [])


## The tavern (or inn) with seats nearest `c`, or {}.
func _tavern_near(c: Vector2i) -> Dictionary:
	var best := {}
	var best_d := 1 << 30
	for b in buildings:
		if String(b["type"]) in ["tavern", "inn"] and not (b.get("seats", []) as Array).is_empty():
			var d := ((b["door_front"] as Vector2i) - c).length_squared()
			if d < best_d:
				best_d = d
				best = b
	return best


## Places to stand inside tavern `b` when the seats are taken ([{cell, face}], at most roles.json
## squares.tavern_stands): plain floor cells of its ground floor, clear of furniture, seats and the
## spot inside the door, spread out, facing the room's middle. Cached.
func _tavern_stands(b: Dictionary) -> Array:
	var sid := int(b["sid"])
	if _stands.has(sid):
		return _stands[sid]
	var out: Array = []
	_stands[sid] = out
	var interior: Rect2i = b.get("interior", Rect2i())
	if not interior.has_area():
		return out
	var blocked := _layout_blocked(b)
	var seat_cells := {}
	for st: Dictionary in b.get("seats", []):
		seat_cells[st["cell"]] = true
		seat_cells[st.get("from", st["cell"])] = true
	var want := int(((roles_data().get("squares", {}) as Dictionary)).get("tavern_stands", 6))
	var mid := interior.position + interior.size / 2
	for y in range(interior.position.y, interior.end.y):
		for x in range(interior.position.x, interior.end.x):
			var c := Vector2i(x, y)
			if out.size() >= want or c == b["inside"] or _kind(c) != Kind.FLOOR or blocked.has(c) or seat_cells.has(c):
				continue
			if Upstairs.is_upstairs(c) or posmod(x + y, 2) != 0:
				continue
			if maxi(absi(c.x - b["inside"].x), absi(c.y - b["inside"].y)) <= 1:
				continue
			out.append({"cell": c, "face": mid})
	return out


## Where idle townsfolk stand in the market square by day ([{cell, face}], cached; cities, not villages):
## walkable paving at least 2 cells in from the square's edge, clear of props (fountain, stalls) and
## islands, spread spot_gap apart, some beside a stall or the fountain facing it, the rest in pairs facing
## each other (a chat). Cells are all reachable from the street (checked in tests/test_squares.gd).
var _gather: Array = []
var _gather_done := false

func gather_spots() -> Array:
	if _gather_done:
		return _gather
	_gather_done = true
	if is_village:
		return _gather
	var cfg: Dictionary = roles_data().get("squares", {})
	var gap := int(cfg.get("spot_gap", 3))
	var benches: Array[Vector2i] = []  # (what they stand beside and face: stalls and the fountain)
	for p: Dictionary in props:
		if String(p["kind"]) == "fountain" or String(p["kind"]) == "stall" and market.is_empty():
			benches.append(p["cell"])
	var kept := {}  # at a counter stand customers, and behind it its merchant goes in
	for m in market:
		for c: Vector2i in m.at + [m.from]:
			kept[c] = true
	for pl: Dictionary in layout.plazas:
		var t := String(pl["type"])
		if t != "market":
			continue
		var r := Rect2i(Rect2i(pl["rect"]).position + origin, Rect2i(pl["rect"]).size)
		squares.append({"rect": r, "type": t})
		var mine: Array[Vector2i] = []
		var inner := r.grow(-2)
		for y in range(inner.position.y, inner.end.y):
			for x in range(inner.position.x, inner.end.x):
				var c := Vector2i(x, y)
				if _kind(c) != Kind.PLAZA or is_island(c) or Heights.kind_of(relief_at(c)) != Heights.Connector.NONE or kept.has(c):
					continue
				var clear := true
				for d in WorldMap.NEIGHBOURS:
					var n: Vector2i = c + d
					if is_island(n):
						clear = false  # (kept off the kerbs; stalls and the fountain may be stood beside)
						break
				if clear:
					mine.append(c)
		# Before the minstrel, beside a bench next (face it), then the rest, a hashed order so squares look the same each run.
		var picked: Array[Vector2i] = []
		var faces: Array[Vector2i] = []
		if not stage.is_empty() and r.has_point(stage["cell"]):
			for d: Vector2i in STAGE_AHEAD:
				picked.append((stage["cell"] as Vector2i) + d)
				faces.append(stage["cell"])
		for bn in benches:
			if not r.has_point(bn):
				continue
			var near := -1
			var near_d := 1 << 30
			for k in mine.size():
				var d := (mine[k] - bn).length_squared()
				var far := false
				for q in picked:
					if maxi(absi(q.x - mine[k].x), absi(q.y - mine[k].y)) < gap:
						far = true
						break
				if d < near_d and d <= 9 and not far:
					near_d = d
					near = k
			if near >= 0:
				picked.append(mine[near])
				faces.append(bn)
		mine.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return hash([a, r.position]) < hash([b, r.position]))
		for c in mine:
			var ok := true
			for q in picked:
				if maxi(absi(q.x - c.x), absi(q.y - c.y)) < gap:
					ok = false
					break
			if ok:
				picked.append(c)
				faces.append(NO_CELL)
		# Chat pairs: an unfaced spot looks at its nearest unfaced neighbour, who looks back.
		for i in picked.size():
			if faces[i] != NO_CELL:
				continue
			var best := -1
			var best_d := 1 << 30
			for j in picked.size():
				if j != i and faces[j] == NO_CELL:
					var d := (picked[j] - picked[i]).length_squared()
					if d < best_d and d <= 20:
						best_d = d
						best = j
			if best >= 0:
				faces[i] = picked[best]
				faces[best] = picked[i]
			else:
				faces[i] = _rect_mid(r)
		for i in picked.size():
			_gather.append({"cell": picked[i], "face": faces[i], "square": squares.size() - 1})
		# Browse spots: clear paving in front of each stall, facing it (where idlers look at the wares).
		var per := int(cfg.get("browse_per_stall", 2))
		var have := {}
		for c in picked:
			have[c] = true
		var orth: Array[Vector2i] = [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]
		for p: Dictionary in props:
			if String(p["kind"]) != "stall" or not r.has_point(p["cell"]) or not market.is_empty():
				continue
			var body := {p["cell"]: true}  # the stall's footprint: connected prop cells
			var todo: Array[Vector2i] = [p["cell"]]
			while not todo.is_empty() and body.size() < 12:
				var q: Vector2i = todo.pop_back()
				for d in orth:
					var n: Vector2i = q + d
					if not body.has(n) and _kind(n) == Kind.PROP and paved_props.has(n):
						body[n] = true
						todo.append(n)
			var front: Array = []
			for bc: Vector2i in body:
				for d in orth:
					var n: Vector2i = bc + d
					if body.has(n) or have.has(n) or _kind(n) != Kind.PLAZA or not r.has_point(n) or is_island(n):
						continue
					if Heights.kind_of(relief_at(n)) != Heights.Connector.NONE:
						continue
					front.append({"cell": n, "face": bc})
			front.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return hash([a["cell"], r.position]) < hash([b["cell"], r.position]))
			var got := 0
			for f: Dictionary in front:
				if got >= per:
					break
				if have.has(f["cell"]):
					continue
				have[f["cell"]] = true
				got += 1
				_gather.append({"cell": f["cell"], "face": f["face"], "square": squares.size() - 1, "browse": true})
		for m in market:
			if r.has_point(m.cell):
				for k in mini(per, m.at.size() - int(m.rent)):  # (the last place at their own is the hero's)
					_gather.append({"cell": m.at[k], "face": m.cell, "square": squares.size() - 1, "browse": true, "rent": m.rent})
	return _gather


func _rect_mid(r: Rect2i) -> Vector2i:
	return r.position + r.size / 2


## Errand stops: the old-id shops and spots round the market square (cached).
func _errand_cells() -> Array:
	if not _errands.is_empty():
		return _errands
	for old in OLD_IDS:
		var b := building_named(old)
		if not b.is_empty() and b.has("inside"):
			_errands.append(b["inside"])
	var c := plaza.get_center()
	for off: Vector2i in [Vector2i(3, 0), Vector2i(-3, 0), Vector2i(0, 3), Vector2i(0, -3), Vector2i(3, 3)]:
		_errands.append(_walkable_near(c + off))
	return _errands


# --- the watch (roadmap 14.9) -------------------------------------------------------------------------

## Gate guards (day and night posts just inside every town gate), wall patrols (a beat by the
## towers inside the town wall, split shifts) and market guards (day). At most `room`; returns
## how many were added.
func _make_watch(rc: Dictionary, roles: Dictionary, names: Array, names_f: Array, room: int) -> int:
	var w: Dictionary = rc.get("watch", {})
	var made := 0
	var gg: Dictionary = w.get("gate_guards", {"day": 1, "night": 1})
	var by_spawn := gates.duplicate()
	by_spawn.sort_custom(func(a: Vector2i, c: Vector2i) -> bool: return _d2({"door_front": a}, spawn_cell) < _d2({"door_front": c}, spawn_cell))
	var night_gates := int(w.get("night_gates", 99))  # (only the gates nearest the market keep a night guard)
	for g: Vector2i in gates:
		var posts := gate_posts(g)
		if posts.is_empty():
			continue
		for shift: String in ["day", "night"]:
			if shift == "night" and by_spawn.find(g) >= night_gates:
				continue
			for k in int(gg.get(shift, 1)):
				if made >= room:
					return made
				var post: Vector2i = posts[k % posts.size()]
				var work: Array = [post]
				for q in posts:
					if q != post:
						work.append(q)  # (both sides of the street)
				var faces: Array = work.map(func(_q: Vector2i) -> Vector2: return Vector2(g))
				_add_guard({"shift": shift, "work": work, "work_face": faces}, "Town Gate", post, roles, names, names_f)
				made += 1
	var towers: Array[Vector2i] = []
	var mid := Vector2(wall_rect.get_center())
	for p in wall_pieces:
		if String(p["kind"]) == "tower" and String(p["owner"]) == "town":
			var c := _street_near((p["rect"] as Rect2i).get_center(), 6)
			if c != NO_CELL and not towers.has(c):
				towers.append(c)
	towers.sort_custom(func(a: Vector2i, c: Vector2i) -> bool: return (Vector2(a) - mid).angle() < (Vector2(c) - mid).angle())
	var n := int(w.get("wall_patrols", 2))
	var run := mini(int(w.get("wall_beat", 6)), towers.size())
	if run >= 2:
		for i in n:
			if made >= room:
				return made
			var seg: Array = []
			var start := (i * towers.size()) / maxi(n, 1)
			for j in run:
				seg.append(towers[(start + j) % towers.size()])
			var beat := seg.duplicate()
			for j in range(seg.size() - 2, 0, -1):
				beat.append(seg[j])  # (there and back)
			_add_guard({"shift": "day" if i % 2 == 0 else "night", "patrol": beat}, "Town Wall", seg[0], roles, names, names_f)
			made += 1
	var market := _market_beat()
	for i in int(w.get("market_guards", 2)):
		if made >= room:
			return made
		_add_guard({"shift": "day", "patrol": market}, "Market Square", market[i % market.size()], roles, names, names_f)
		made += 1
	return made


func _add_guard(routine: Dictionary, workplace: String, start: Vector2i, roles: Dictionary, names: Array, names_f: Array) -> void:
	var spec := _new_spec("guard", roles, names, names_f)
	spec["home"] = start
	spec["inside"] = start
	spec["workplace"] = workplace
	spec["wander"] = 2
	spec["watch"] = true
	var h := _house_for(start, int(roles_data().get("house_capacity", 2)))
	var sleep: Vector2i = h["inside"] if not h.is_empty() else start
	routine["sleep"] = sleep
	if String(routine["shift"]) == "day":
		routine["inside"] = sleep
	spec["routine"] = routine
	spec["shift"] = routine["shift"]
	npc_specs.append(spec)


## Posts just inside town gate `g` (the cell gate passage `g` is in): beside the street where it
## comes in, at most two. [] when no street cell inside the wall is near.
func gate_posts(g: Vector2i) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	var best := NO_CELL
	var best_k := 99
	var dir := Vector2i.ZERO
	for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
		for k in range(1, 6):
			var c := g + d * k
			if inside_walls(c) and _street_ok(c):
				if k < best_k:
					best_k = k
					best = c
					dir = d
				break
	if best == NO_CELL:
		return out
	var side := Vector2i(absi(dir.y), absi(dir.x))
	for c: Vector2i in [best + side, best - side, best]:
		if out.size() < 2 and inside_walls(c) and _street_ok(c):
			out.append(c)
	return out


## The street or square cell inside the town wall nearest `c` within `r`, or NO_CELL.
func _street_near(c: Vector2i, r: int) -> Vector2i:
	var best := NO_CELL
	var best_d := 1 << 30
	for dy in range(-r, r + 1):
		for dx in range(-r, r + 1):
			var q := c + Vector2i(dx, dy)
			if inside_walls(q) and _street_ok(q):
				var d := dx * dx + dy * dy
				if d < best_d:
					best_d = d
					best = q
	return best


func _street_ok(c: Vector2i) -> bool:
	var k := _kind(c)
	return (k == Kind.ROAD or k == Kind.PLAZA or k == Kind.ALLEY) and Heights.kind_of(relief_at(c)) == Heights.Connector.NONE


## The market guards' beat: round the square, the gates and some of the old-id shop doors.
func _market_beat() -> Array:
	var c := plaza.get_center()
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
	return beat


func _walkable_near(c: Vector2i) -> Vector2i:
	for r in 6:
		for dy in range(-r, r + 1):
			for dx in range(-r, r + 1):
				var q := c + Vector2i(dx, dy)
				var k := _kind(q)
				if (k == Kind.ROAD or k == Kind.PLAZA) and Heights.kind_of(relief_at(q)) == Heights.Connector.NONE:
					return q
	return c


## Gives each townsperson without one a routine (see Npc): errands to the shops and the market,
## fields to work, a beat to walk, or a seat at the tavern. (Staff and the watch got theirs.)
func _assign_routines() -> void:
	var errands := _errand_cells()
	var tavern := building_named("tavern")
	var seats: Array = tavern.get("seats", [])
	var beat: Array = []
	var gather := gather_spots()
	for spec in npc_specs:
		if spec.has("routine"):
			continue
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
				if not gather.is_empty():  # no trade: by day at the market square, by night in the tavern (or home)
					r["idle"] = gather.map(func(g: Dictionary) -> Vector2i: return g["cell"])
					r["idle_face"] = gather.map(func(g: Dictionary) -> Vector2: return Vector2(g["face"]))
					r["idle_browse"] = gather.map(func(g: Dictionary) -> bool: return bool(g.get("browse", false)))
					r["idle_rent"] = gather.map(func(g: Dictionary) -> bool: return bool(g.get("rent", false)))
					if not stage.is_empty():
						r["listen"] = STAGE_AHEAD.map(func(d: Vector2i) -> Vector2i: return (stage["cell"] as Vector2i) + d)
						r["listen_face"] = stage["face"] - Vector2.ONE
						r["listen_until"] = float((roles_data().get("minstrel_hours", [7.5, 22.5]) as Array)[1]) - 0.5
					var tv := _tavern_near(spec["home"])
					if not tv.is_empty():
						r["evening_seats"] = tv["seats"]
						r["tavern_stands"] = _tavern_stands(tv)
			"farmer":
				var home: Vector2i = spec["home"]
				var near: Array = []
				for fc: Vector2i in field_cells:
					if posmod(fc.x + fc.y, 3) == 0 and Vector2(fc - home).length() < 24.0 and _kind(fc) == Kind.FIELD:
						near.append(fc)
				near.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return Vector2(a - home).length() < Vector2(b - home).length())
				r = {"fields": near.slice(0, 10), "inside": spec.get("inside", home)}
			"guard":
				if beat.is_empty():
					beat = _market_beat()
				r = {"patrol": beat}
				spec["area"] = bounds
			"patron":
				r = {"seats": seats}
		if not r.is_empty():
			spec["routine"] = r


# --- Riding and hitching posts (roadmap 14.8) --------------------------------------------------
# Street classes (street_class): "main" (main streets, plazas, town gates, bridges), "side" (side
# streets, quays) and "alley" (lanes). Horses may be ridden only on main-class cells inside the
# wall; a rider bound for anywhere else ties the horse at the hitching post whose walk to the
# goal is shortest and walks the rest. The layout puts the posts on main-street frontage at side
# street mouths and beside main-street doors (SettlementLayout._place_hitching_posts).

var statues: Array[Vector2i] = []  # cells of the world (TownDressing)
var hitching_posts: Array[Vector2i] = []  # world cells of the posts riders can reach from a gate
var tied_horses: Array[Dictionary] = []  # scenery: {cell, seed, post} townsfolk horses tied at posts
var _ride_open := PackedByteArray()  # per layout cell: 1 = rideable (main class, open ground)
var _ride_fields: Dictionary = {}  # layout index of a target -> [steps, owner] over rideable cells
var _post_field: Array = []  # walk field from all posts: [steps, owner = index in hitching_posts]
const RIDE_FIELD_CACHE := 16


## True where a horse may be ridden inside the wall: main streets, plazas, gates and bridges
## (not a stall, fountain or other prop on them).
func rideable(cell: Vector2i) -> bool:
	if not _has(cell):
		return false
	_ready_riding()
	return _ride_open[_li(cell)] == 1


func _ready_riding() -> void:
	if not _ride_open.is_empty():
		return
	var n := _k.size()
	_ride_open.resize(n)
	for i in n:
		var k := _k[i]
		_ride_open[i] = 1 if SettlementLayout.is_main_kind(layout.kind[i]) and (k == Kind.ROAD or k == Kind.PLAZA or k == Kind.DOCK) else 0
	# The posts riders can use: on rideable ground joined to a town gate by main streets.
	hitching_posts.clear()
	var from_gate: Array = []
	for g in gates:
		if _ride_open[_li(g)] == 1:
			from_gate = _ride_field(_li(g))
			break
	for hp in layout.hitching_posts:
		var c := Vector2i(hp.cell) + origin
		if _ride_open[_li(c)] == 1 and (from_gate.is_empty() or (from_gate[0] as PackedInt32Array)[_li(c)] >= 0):
			hitching_posts.append(c)


## The hitching post (world cell) a rider bound for `goal` ties up at: the one with the shortest
## walk to it (from a building, its door). NO_CELL when the town has none that walk reaches.
func post_for(goal: Vector2i) -> Vector2i:
	_ready_riding()
	if hitching_posts.is_empty():
		return NO_CELL
	if _post_field.is_empty():
		if _walk_open.is_empty():
			_make_walk_open()
		var seeds := PackedInt32Array()
		var owners := PackedInt32Array()
		for pi in hitching_posts.size():
			seeds.append(_li(hitching_posts[pi]))
			owners.append(pi)
		_post_field = _flood(seeds, owners, _walk_open)
	var hit := _field_lookup(_post_field, goal)
	return hitching_posts[hit] if hit >= 0 else NO_CELL


## Walk steps from the post riders bound for `goal` use to `goal` (-1: none).
func post_steps(goal: Vector2i) -> int:
	if post_for(goal) == NO_CELL:
		return -1
	return _field_steps(_post_field, goal)


## A ride from `from` to `to` over rideable cells only (excluding `from`), or [] when either is
## not rideable or they aren't joined by main streets. 8 ways where the corners are open too.
func ride_path(from: Vector2i, to: Vector2i) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	if from == to or not rideable(from) or not rideable(to):
		return out
	var ti := _li(to)
	var field: Array
	if _ride_fields.has(ti):
		field = _ride_fields[ti]
	else:
		field = _ride_field(ti)
	var steps: PackedInt32Array = field[0]
	var i := _li(from)
	if steps[i] < 0:
		return out
	var w := layout.size.x
	var guard := steps[i] + 2
	while steps[i] > 0 and guard > 0:
		guard -= 1
		var c := layout.cell(i)
		var best := -1
		var best_s := steps[i]
		for dy: int in [-1, 0, 1]:
			for dx: int in [-1, 0, 1]:
				if dx == 0 and dy == 0:
					continue
				var q := c + Vector2i(dx, dy)
				if not layout.has(q):
					continue
				var qi := q.y * w + q.x
				var sq := steps[qi]
				if sq < 0:
					continue
				var diag := dx != 0 and dy != 0
				if diag:
					var c1 := c.y * w + q.x
					var c2 := q.y * w + c.x
					if steps[c1] < 0 or steps[c2] < 0 or _ride_open[c1] == 0 or _ride_open[c2] == 0:
						continue
					var r := _relief[i]
					if r > 3 or _relief[qi] != r or _relief[c1] != r or _relief[c2] != r:
						continue  # (diagonals only across level ground)
				elif not Heights.edge_open(_relief[i], _relief[qi], Vector2i(dx, dy), 0, 0):
					continue
				if sq < best_s:  # (a diagonal across two field steps beats an orthogonal one)
					best = qi
					best_s = sq
		if best < 0:
			out.clear()
			return out
		i = best
		out.append(layout.cell(i) + origin)
	return out


func _ride_field(target: int) -> Array:
	_ready_riding()
	if _ride_fields.has(target):
		return _ride_fields[target]
	var f := _flood(PackedInt32Array([target]), PackedInt32Array([0]), _ride_open)
	if _ride_fields.size() >= RIDE_FIELD_CACHE:
		_ride_fields.clear()
	_ride_fields[target] = f
	return f


## A 4-way walk over `open` cells from `seeds` at once (as _service_field): per layout cell the
## steps to the nearest seed and its owner, -1 where the walk doesn't reach.
func _flood(seeds: PackedInt32Array, owners: PackedInt32Array, open: PackedByteArray) -> Array:
	var n := _k.size()
	var w := layout.size.x
	var steps := PackedInt32Array()
	steps.resize(n)
	steps.fill(-1)
	var owner := PackedInt32Array()
	owner.resize(n)
	owner.fill(-1)
	var queue := PackedInt32Array()
	for s in seeds.size():
		var i := seeds[s]
		if i >= 0 and i < n and steps[i] < 0:
			steps[i] = 0
			owner[i] = owners[s]
			queue.append(i)
	var head := 0
	var relief := _relief
	var back: Array[Vector2i] = [Vector2i(-1, 0), Vector2i(1, 0), Vector2i(0, -1), Vector2i(0, 1)]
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
				continue
			steps[q] = si
			owner[q] = oi
			queue.append(q)
	return [steps, owner]


## Townsfolk horses tied at some posts, for the look of the place (data/settlements.json
## "hitching": tied_horse_share): on the street beside the post, never on the post cell itself.
const RAIL_ON := 0.65  # how much further along the wall a post stands than its cell, so that its rail ends clear of a porch


## Hitching posts beside a door stand past the end of its porch, not among the porch's own posts; one with no room there goes.
func _clear_porches() -> void:
	var ways := {}
	for b in buildings:
		if b.has("door_front"):
			for q in SettlementLayout.way_to_door(b.door_front, b.door_front - b.door):
				ways[q] = true
	for hp: Dictionary in layout.hitching_posts.duplicate():
		if hp.reason != "door":
			continue
		var at: Vector2i = Vector2i(hp.cell) + origin
		for b in buildings:
			if not b.has("door_front") or (b.door_front - at).length_squared() > 4:
				continue
			var out: Vector2i = b.door_front - b.door
			var along := Vector2i(absi(out.y), absi(out.x))
			var a: int = (at.x - b.door_front.x) * along.x + (at.y - b.door_front.y) * along.y
			var run := Vector2i.ZERO  # the porch's cells, counted from the door
			for p in BuildingKit.assemble(b, {"mode": "full"}) if out.x + out.y > 0 and at == b.door_front + along * a else []:
				if String(p.id).begins_with("porch_long"):
					var from := roundi((p.u - b.door.x) * along.x + (p.v - b.door.y) * along.y)
					run = Vector2i(from, from + int(String(p.id).trim_prefix("porch_long").left(1)))
			if run == Vector2i.ZERO or a < run.x - 1 or a > run.y:
				continue
			var prop: Dictionary = props.filter(func(p: Dictionary) -> bool: return p.kind == "hitching_post" and p.cell == at)[0]
			props.erase(prop)
			layout.hitching_posts.erase(hp)
			for to: int in [run.x - 1, run.y]:
				var q: Vector2i = b.door_front + along * to
				var i := layout.idx(q - origin) if layout.has(q - origin) else -1
				if i < 0 or layout.kind[i] != layout.kind[layout.idx(Vector2i(hp.cell))] or ways.has(q) or props.any(func(p: Dictionary) -> bool: return (p.cell - q).length_squared() <= 1):
					continue
				hp.cell = q - origin
				layout.hitching_posts.append(hp)
				var on := Vector2(along) * (-RAIL_ON if to < 0 else RAIL_ON)
				props.append({"cell": q, "kind": "hitching_post", "x": on.x, "z": on.y})
				break
			break


func _make_tied_horses() -> void:
	for p in props:  # the rail stands across the way in which a horse is tied to it (the 3D view: turn in degrees)
		if p.kind == "hitching_post":
			p.turn = 90.0 if _tied_side(p.cell - origin).x != 0 else 0.0
	var share := float(layout.cfg.get("hitching", {}).get("tied_horse_share", 0.0))
	if share <= 0.0 or is_village:
		return
	for hp in layout.hitching_posts:
		var c := Vector2i(hp.cell)
		var h := hash([layout.seed_value, "tied_horse", c])
		if float(posmod(h, 1000)) / 1000.0 >= share:
			continue
		var d := _tied_side(c)
		if d != Vector2i.ZERO:
			tied_horses.append({"cell": c + d + origin, "seed": h, "post": c + origin})


## The side of a post (layout cell) on which a horse of the town is tied: on the street, not under a shop's awning. ZERO: none.
func _tied_side(post: Vector2i) -> Vector2i:
	for d in SettlementLayout.DIRS:
		var q := post + d
		if layout.has(q) and SettlementLayout.is_main_kind(layout.kind[layout.idx(q)]) and _k[layout.idx(q)] == Kind.ROAD and not layout.shop_fronts.has(layout.idx(q)):
			return d
	return Vector2i.ZERO


## True on a hitching post riders can use.
func is_post(c: Vector2i) -> bool:
	_ready_riding()
	return hitching_posts.has(c)


## Where a horse tied at the post `post` stands: a rideable cell beside it (the post itself if
## none), the far side from where the scenery horses stand.
func post_side(post: Vector2i) -> Vector2i:
	for k in range(SettlementLayout.DIRS.size() - 1, -1, -1):
		var q := post + SettlementLayout.DIRS[k]
		if rideable(q):
			return q
	return post
