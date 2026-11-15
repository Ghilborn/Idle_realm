class_name Town
extends RefCounted
## Procedurally lays out the starting town around the world origin.
##
## Layout: a square grid of blocks separated by 2-wide streets. One block next to the
## central crossroads is the plaza (the hero's spawn). Every required building from
## data/town.json gets its own block, placed in a random order; leftover blocks get
## 1-2 NPC houses. Buildings sit toward the front (+x/+y, i.e. screen-down) of their
## block so their door wall faces the camera, with a walkable cell in front of the door.
##
## Pure data: the WorldGenerator asks it what each cell is, WorldMap draws the
## buildings, and Main spawns the NPCs it lists.

enum Kind { NONE, ROAD, PLAZA, YARD, BUILDING, CLEARING }

var bounds: Rect2i  # the town proper (streets and blocks)
var clearing: Rect2i  # bounds plus an open margin of grass around the town
var plaza: Rect2i
var spawn_cell: Vector2i
var buildings: Array[Dictionary] = []
var npc_specs: Array[Dictionary] = []
var town_name := "Home"

var _kinds: Dictionary = {}  # Vector2i -> Kind, only for cells inside `bounds`


func _init(world_seed: int, cfg: Dictionary, place_at: Vector2i = Vector2i.ZERO, salt: Variant = "town") -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([world_seed, salt])

	var blocks := int(cfg.get("blocks_per_side", 4))
	var spacing := int(cfg.get("street_spacing", 9))
	var street := int(cfg.get("street_width", 2))
	var margin := int(cfg.get("clearing_margin", 4))
	var half := blocks / 2

	var lo := -half * spacing
	var hi := half * spacing + street - 1
	bounds = Rect2i(lo, lo, hi - lo + 1, hi - lo + 1)
	clearing = bounds.grow(margin)

	# Streets everywhere first, then carve out block interiors.
	for y in range(lo, hi + 1):
		for x in range(lo, hi + 1):
			_kinds[Vector2i(x, y)] = Kind.ROAD

	var interior := spacing - street
	var lots: Array[Vector2i] = []  # top-left (minimum) corner of each block interior
	for bj in blocks:
		for bi in blocks:
			var origin := Vector2i((bi - half) * spacing + street, (bj - half) * spacing + street)
			for y in interior:
				for x in interior:
					_kinds[origin + Vector2i(x, y)] = Kind.YARD
			lots.append(origin)

	# Plaza: the block just up-left of the central crossroads.
	var plaza_origin := Vector2i(-spacing + street, -spacing + street)
	plaza = Rect2i(plaza_origin, Vector2i(interior, interior))
	for y in interior:
		for x in interior:
			_kinds[plaza_origin + Vector2i(x, y)] = Kind.PLAZA
	lots.erase(plaza_origin)
	spawn_cell = plaza.get_center()

	# Shuffle lots with our seeded RNG (Array.shuffle uses the global RNG).
	for i in range(lots.size() - 1, 0, -1):
		var j := rng.randi_range(0, i)
		var tmp := lots[i]
		lots[i] = lots[j]
		lots[j] = tmp

	var roles: Dictionary = cfg.get("npc_roles", {})
	var names: Array = cfg.get("names", ["Townsperson"])
	var lot_index := 0
	for spec: Dictionary in cfg.get("buildings", []):
		if lot_index >= lots.size():
			push_warning("Town: not enough blocks for every building")
			break
		var size := Vector2i(int(spec["size"][0]), int(spec["size"][1]))
		var b := _place(lots[lot_index], interior, size, spec)
		lot_index += 1
		for role: String in spec.get("npcs", []):
			_add_npc(role, b, roles, names, rng)

	var house_cfg: Dictionary = cfg.get("house", {})
	var per_block: Array = house_cfg.get("per_block", [1, 2])
	var residents: Array = house_cfg.get("residents", [1, 2])
	var house_size := Vector2i(int(house_cfg.get("size", [3, 3])[0]), int(house_cfg.get("size", [3, 3])[1]))
	var walls: Array = house_cfg.get("walls", ["plaster"])
	var roofs: Array = house_cfg.get("roofs", ["thatch"])
	while lot_index < lots.size():
		var origin := lots[lot_index]
		lot_index += 1
		var count := rng.randi_range(int(per_block[0]), int(per_block[1]))
		var spots: Array[Vector2i] = []
		if count == 1:
			spots.append(Vector2i(2, 2))
		else:
			spots.append(Vector2i(0, 2))
			spots.append(Vector2i(interior - house_size.x, 2))
		for spot in spots:
			var spec := {
				"id": "house", "name": "House", "stories": 1, "sign": "",
				"walls": walls[rng.randi_range(0, walls.size() - 1)],
				"roof": roofs[rng.randi_range(0, roofs.size() - 1)],
			}
			var b := _place_at(origin + spot, house_size, spec)
			for _r in rng.randi_range(int(residents[0]), int(residents[1])):
				_add_npc("resident", b, roles, names, rng)

	# Guards start at the plaza corners, not on the hero's spawn cell.
	var corners: Array[Vector2i] = [plaza.position + Vector2i(1, 1), plaza.end - Vector2i(2, 2),
		Vector2i(plaza.position.x + 1, plaza.end.y - 2), Vector2i(plaza.end.x - 2, plaza.position.y + 1)]
	for g in int(cfg.get("guards", 2)):
		_add_npc("guard", {"name": "Plaza", "door_front": corners[g % corners.size()]}, roles, names, rng)

	if place_at != Vector2i.ZERO:
		_shift(place_at)
	for spec in npc_specs:
		spec["area"] = bounds


## Moves the whole layout so its centre sits at `origin` (used for villages).
func _shift(origin: Vector2i) -> void:
	bounds.position += origin
	clearing.position += origin
	plaza.position += origin
	spawn_cell += origin
	var moved: Dictionary = {}
	for c: Vector2i in _kinds:
		moved[c + origin] = _kinds[c]
	_kinds = moved
	for b in buildings:
		b["rect"] = Rect2i((b["rect"] as Rect2i).position + origin, (b["rect"] as Rect2i).size)
		b["door"] = (b["door"] as Vector2i) + origin
		b["door_front"] = (b["door_front"] as Vector2i) + origin
	for spec in npc_specs:
		spec["home"] = (spec["home"] as Vector2i) + origin


## True for any cell in the town or its surrounding clearing.
func contains(cell: Vector2i) -> bool:
	return clearing.has_point(cell)


func kind_at(cell: Vector2i) -> int:
	if not clearing.has_point(cell):
		return Kind.NONE
	return _kinds.get(cell, Kind.CLEARING)


func building_named(id: String) -> Dictionary:
	for b in buildings:
		if b["id"] == id:
			return b
	return {}


## Places a building in the front (+x/+y) corner of a block, one cell in from the edge.
func _place(lot_origin: Vector2i, interior: int, size: Vector2i, spec: Dictionary) -> Dictionary:
	var far := lot_origin + Vector2i(interior - 2, interior - 2)  # last cell of the footprint
	return _place_at(far - size + Vector2i.ONE, size, spec)


func _place_at(top_left: Vector2i, size: Vector2i, spec: Dictionary) -> Dictionary:
	var rect := Rect2i(top_left, size)
	for y in range(rect.position.y, rect.end.y):
		for x in range(rect.position.x, rect.end.x):
			_kinds[Vector2i(x, y)] = Kind.BUILDING
	# Door in the middle of the front-left wall (the y = max side), facing the camera.
	var door := Vector2i(rect.position.x + size.x / 2, rect.end.y - 1)
	var b := {
		"id": spec.get("id", "house"),
		"name": spec.get("name", "House"),
		"rect": rect,
		"door": door,
		"door_front": door + Vector2i(0, 1),
		"walls": spec.get("walls", "plaster"),
		"roof": spec.get("roof", "red"),
		"stories": int(spec.get("stories", 1)),
		"sign": spec.get("sign", ""),
	}
	buildings.append(b)
	return b


func _add_npc(role: String, home: Dictionary, roles: Dictionary, names: Array, rng: RandomNumberGenerator) -> void:
	var r: Dictionary = roles.get(role, {})
	var body: Array = r.get("body", ["clothes", "male_head1"])
	var options: Array = r.get("body_options", [])
	if not options.is_empty():
		body = options[rng.randi_range(0, options.size() - 1)]
	var person: String = names[rng.randi_range(0, names.size() - 1)] if not names.is_empty() else "Townsperson"
	var title: String = r.get("title", "")
	var wander: Variant = r.get("wander", 4)
	npc_specs.append({
		"role": role,
		"name": person if title == "" else "%s the %s" % [person, title],
		"body": body,
		"weapon": r.get("weapon", ""),
		"home": home["door_front"],
		"workplace": home["name"],
		"wander": -1 if String(str(wander)) == "town" else int(wander),
	})
