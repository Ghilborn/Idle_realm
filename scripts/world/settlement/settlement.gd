class_name Settlement
extends RefCounted
## One placed settlement: a SettlementLayout plus where it sits in the world (`origin` is the
## world cell of layout cell (0, 0)), with indexes for the questions the game asks of a town:
## what is at a cell, which building offers a service, which building stands in for an old
## town building id ("bank", "tavern", ...). Building types, their rooms, roles, services and aliases
## are in data/settlement/building_types.json (open_at_night stays in data/settlements.json).
## No randomness of its own: the same layout gives the same Settlement.

const CATALOGUE_PATH := "res://data/settlement/building_types.json"
const LAYOUT_DATA_PATH := "res://data/settlements.json"
const STREET_NONE := "none"

static var _catalogue: Dictionary = {}

var layout: SettlementLayout
var origin: Vector2i
## World-space buildings, index = layout building id: {id, type, district, rect, door,
## door_front, facing, stories, landmark, open_at_night, services, aliases, and for L/T/U/court
## buildings shape, parts, notches (BuildingShape; `rect` is then the bounding box)}.
var buildings: Array[Dictionary] = []
## Layout building types the catalogue does not know (should stay empty).
var unknown_types: PackedStringArray = []

var _by_type: Dictionary = {}  # type -> Array[int]
var _by_service: Dictionary = {}  # service tag -> Array[int]
var _by_alias: Dictionary = {}  # old id -> building id
var _street_lut := PackedStringArray()  # Kind -> street class
var _spawn := Vector2i.ZERO  # layout cell


## The catalogue's "types" (cached).
static func catalogue() -> Dictionary:
	if _catalogue.is_empty():
		_catalogue = GameData.load_json(CATALOGUE_PATH).get("types", {})
	return _catalogue


static func type_info(type: String) -> Dictionary:
	return BuildingShape.versioned(catalogue().get(type, {}))


## Generates the layout and places it with its (0, 0) cell at `world_origin`.
static func build(seed_val: int, tier_name: String, site: SettlementSite, world_origin: Vector2i) -> Settlement:
	var data := GameData.load_json(LAYOUT_DATA_PATH)
	return Settlement.new(SettlementLayout.generate(seed_val, tier_name, site, data), world_origin)


func _init(the_layout: SettlementLayout, world_origin: Vector2i = Vector2i.ZERO) -> void:
	layout = the_layout
	origin = world_origin
	_street_lut.resize(SettlementLayout.KIND_NAMES.size())
	for k in SettlementLayout.KIND_NAMES.size():
		_street_lut[k] = _street_class_of(k)
	if SetCatalogue.in_towns():
		SetCatalogue.place_in(layout)
	_index_buildings()
	_spawn = _find_spawn()
	_index_aliases()


static func _street_class_of(k: int) -> String:
	if SettlementLayout.is_main_kind(k):
		return "main"
	if k == SettlementLayout.Kind.SIDE or k == SettlementLayout.Kind.DOCK:
		return "side"
	if k == SettlementLayout.Kind.ALLEY:
		return "alley"
	return STREET_NONE


func _index_buildings() -> void:
	var cat := catalogue()
	for b in layout.buildings:
		var type := String(b.type)
		var info: Dictionary = cat.get(type, {})
		if info.is_empty() and not unknown_types.has(type):
			unknown_types.append(type)
		var id := int(b.id)
		var services: Array = info.get("services", [])
		var aliases: Array = info.get("aliases", [])
		var wb := {
			"id": id, "type": type, "district": layout.district_type(int(b.district)),
			"rect": Rect2i(Rect2i(b.rect).position + origin, Rect2i(b.rect).size),
			"door": Vector2i(b.door) + origin, "door_front": layout.door_front(b) + origin,
			"facing": b.facing, "stories": int(b.stories), "landmark": bool(b.landmark),
			"open_at_night": bool(b.open_at_night), "services": services, "aliases": aliases,
		}
		wb.merge(BuildingShape.shifted(b, origin))  # shape, parts, notches (only when shaped)
		if b.has("yard"):  # free lot cells for kit dressing (SettlementLayout._assign_yards)
			var yard: Array[Vector2i] = []
			for c: Vector2i in b.yard:
				yard.append(c + origin)
			wb["yard"] = yard
		if b.has("set") and (SetCatalogue.in_towns() or _door_in_court(b)):  # a finished building stands there (SetCatalogue.place_in)
			wb["set"] = b.set
		for k: String in ["style", "skin", "dress", "yard_kind"]:  # (layout version 9)
			if b.has(k):
				wb[k] = b[k]
		if b.has("lot"):
			wb["lot"] = Rect2i((b.lot as Rect2i).position + origin, (b.lot as Rect2i).size)
		buildings.append(wb)
		_add_to(_by_type, type, id)
		for s in services:
			_add_to(_by_service, String(s), id)


## Does its door lie back from the edge of its ground, as at castle_court, behind its court? Then no rooms can be made up for it
## (InteriorLayout wants a street door in an outer wall): it has those of its set, whatever view is on.
static func _door_in_court(b: Dictionary) -> bool:
	return (b.rect as Rect2i).has_point((b.door as Vector2i) + SettlementLayout.DIRS[SettlementLayout.DIR_NAMES.find(String(b.facing))])


static func _add_to(index: Dictionary, key: String, id: int) -> void:
	if not index.has(key):
		index[key] = [] as Array[int]
	(index[key] as Array[int]).append(id)


## Each old id goes to the building of a type that lists it, nearest the spawn (the market).
func _index_aliases() -> void:
	var spawn_w := _spawn + origin
	for b in buildings:
		for a in b.aliases:
			var old := String(a)
			if not _by_alias.has(old) or _dist2(b, spawn_w) < _dist2(buildings[int(_by_alias[old])], spawn_w):
				_by_alias[old] = int(b.id)


static func _dist2(b: Dictionary, c: Vector2i) -> int:
	var d: Vector2i = Vector2i(b.door_front) - c
	return d.x * d.x + d.y * d.y


## A main-street or plaza cell by the market (the middle of the town for a village).
func _find_spawn() -> Vector2i:
	var r := layout.market_rect
	if r.size == Vector2i.ZERO:
		for p in layout.plazas:
			r = Rect2i(p.rect)
			break
	var centre := Vector2i(layout.size / 2) if r.size == Vector2i.ZERO else r.position + r.size / 2
	var best := Vector2i(-1, -1)
	var best_d := 1 << 30
	for rad in [8, 24, maxi(layout.size.x, layout.size.y)]:
		var area := Rect2i(centre - Vector2i(rad, rad), Vector2i(rad, rad) * 2 + Vector2i.ONE).intersection(Rect2i(Vector2i.ZERO, layout.size))
		for y in range(area.position.y, area.end.y):
			for x in range(area.position.x, area.end.x):
				var c := Vector2i(x, y)
				if not SettlementLayout.is_main_kind(layout.kind[layout.idx(c)]) or layout.kind[layout.idx(c)] == SettlementLayout.Kind.GATE:
					continue
				var d := (c - centre).length_squared()
				if d < best_d:
					best_d = d
					best = c
		if best.x >= 0:
			return best
	return centre


# --- queries (world cells) --------------------------------------------------------------

func bounds() -> Rect2i:
	return Rect2i(origin, layout.size)


func contains(world_cell: Vector2i) -> bool:
	return bounds().has_point(world_cell)


## {kind, height, district, building_id (-1 = none), street_class: main|side|alley|none, island: 0|1|2,
## blocked}. Planted islands (open cities; kind garden) are `blocked` for walking: island 1 = planted, 2 = its kerb.
func cell_info(world_cell: Vector2i) -> Dictionary:
	var c := world_cell - origin
	if not layout.has(c):
		return {"kind": "", "height": 0, "district": "", "building_id": -1, "street_class": STREET_NONE, "island": 0, "blocked": false}
	var i := layout.idx(c)
	var k := int(layout.kind[i])
	return {"kind": SettlementLayout.KIND_NAMES[k], "height": int(layout.height[i]),
		"district": layout.district_type(int(layout.district[i])), "building_id": int(layout.occupant[i]) - 1,
		"street_class": _street_lut[k], "island": int(layout.island[i]), "blocked": layout.island[i] != 0}


## Is this world cell a planted island (open cities)? Not walkable; see SettlementLayout.island / islands.
func is_island(world_cell: Vector2i) -> bool:
	var c := world_cell - origin
	return layout.has(c) and layout.island[layout.idx(c)] != 0


func building_by_id(id: int) -> Dictionary:
	return buildings[id] if id >= 0 and id < buildings.size() else {}


func buildings_of_type(type: String) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for id: int in _by_type.get(type, []):
		out.append(buildings[id])
	return out


## The building that stands in for an old town building id ("bank", "healer", "stables", ...).
func building_for_alias(old_id: String) -> Dictionary:
	return buildings[int(_by_alias[old_id])] if _by_alias.has(old_id) else {}


func aliases() -> Array:
	return _by_alias.keys()


## The building offering `service` whose door is nearest `world_cell`, or {}.
func service_nearest(service: String, world_cell: Vector2i) -> Dictionary:
	var best := {}
	var best_d := 1 << 62
	for id: int in _by_service.get(service, []):
		var d := _dist2(buildings[id], world_cell)
		if d < best_d:
			best_d = d
			best = buildings[id]
	return best


## A main-street or plaza cell by the market, in world cells.
func spawn_cell() -> Vector2i:
	return _spawn + origin


## A fingerprint of everything this adds to the layout, for determinism tests.
func service_hash() -> int:
	return hash([layout.layout_hash(), origin, _spawn, _by_alias, _by_service, _by_type])
