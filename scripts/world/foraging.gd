class_name Foraging
extends RefCounted
## Foraging (data/foraging.json, owner plan v8): twelve wild plants picked by hand, three each in meadows, swamps,
## deserts and dungeons and caves ("cave": any dungeon or cave floor), for the cook, the alchemist and the tailor.
## A plant spot is a ground cell the world seed marks: `plant_at` is a pure function of the seed and the cell,
## so every run of a world has the same plants. A spot's pickings live in ResourceNodes like a rock's or a
## tree's (regrowing after the plant's own regrow_seconds). Pure functions, so the offline simulation can use them.

const DATA_PATH := "res://data/foraging.json"
const KIND := "foraging"
const SKILL := "herbalism"
const TAG := "cooking_ingredient"
const RARE_CHANCE := 0.01  # (the `chance` a rare plant carries in the merged gathering data: <= Gathering.RARE_FIND_MAX, so a rare find)
const SALT_PLACE := 41
const SALT_PICK := 42
const SALT_UNITS := 43
const CAVE := "cave"  # (the biome key of the dungeon and cave plants)

static var _data: Dictionary = {}
static var _plants: Array[Dictionary] = []
static var _by_id: Dictionary = {}
static var _by_biome: Dictionary = {}  # biome key -> Array[Dictionary]
static var _max_density := 0.0
static var _tile_keys: Dictionary = {}


static func data() -> Dictionary:
	if _data.is_empty():
		_data = GameData.load_json(DATA_PATH)
		_build()
	return _data


static func _build() -> void:
	_plants.clear()
	_by_id.clear()
	_by_biome.clear()
	_tile_keys = {WorldGenerator.Tile.GRASS: "grass", WorldGenerator.Tile.TALL_GRASS: "tall_grass",
		WorldGenerator.Tile.SAND: "sand", WorldGenerator.Tile.MARSH: "marsh"}
	for p: Dictionary in _data.get("plants", []):
		var e := p.duplicate(true)
		e["tag"] = String(p.get("tag", TAG))
		e["unlock"] = float(p.get("unlock", 0))
		_plants.append(e)
		_by_id[String(e["id"])] = e
		var list: Array = _by_biome.get(String(e["biome"]), [])
		list.append(e)
		_by_biome[String(e["biome"])] = list
	_max_density = 0.0
	for k: String in (_data.get("density", {}) as Dictionary):
		_max_density = maxf(_max_density, float(_data["density"][k]))


## Every plant: {id, name, biome, ground, weight, value, tag, category, rarity, unlock, share, regrow_seconds, food, art}.
static func all_plants() -> Array[Dictionary]:
	data()
	return _plants


static func plant_def(id: String) -> Dictionary:
	data()
	return _by_id.get(id, {})


static func is_plant(id: String) -> bool:
	data()
	return _by_id.has(id)


## The plants of one biome key ("meadow", "swamp", "desert"), by unlock skill.
static func plants_of(biome_key: String) -> Array[Dictionary]:
	data()
	var out: Array[Dictionary] = []
	for p: Dictionary in _by_biome.get(biome_key, []):
		out.append(p)
	return out


## Adds the plants to the gathering data as a "foraging" block (called by Gathering.data): `base` the plants anyone
## can pick, `rare` the others (with the Herbalism they need as `required`), so item lists and colours work as before.
static func merge_into(res: Dictionary) -> void:
	var d := data()
	var base: Array = []
	var rare: Array = []
	for p: Dictionary in _plants:
		var e := p.duplicate(true)
		if float(p["unlock"]) <= 0.0:
			e["difficulty"] = 0
			e["share"] = float(p.get("share", 1.0))
			base.append(e)
		else:
			e["required"] = p["unlock"]
			e["chance"] = RARE_CHANCE if String(p["rarity"]) == "rare" else 0.5
			rare.append(e)
	var nu: Array = d.get("node_units", [2, 4])
	res[KIND] = {"node_tile": "", "danger_rare_bonus": 0.0, "units": nu, "base": base, "rare": rare, "legacy": []}


# --- Placement -----------------------------------------------------------------------------------

## The plant id growing at a cell, or "": decided by the world seed alone (not by what was picked).
static func plant_at(gen: WorldGenerator, cell: Vector2i) -> String:
	data()
	var r := _unit(gen, cell, SALT_PLACE)
	if r >= _max_density:
		return ""
	var cave := Dungeons.is_dungeon(cell)
	var key: String = CAVE if cave else String(WorldGenerator.BIOME_KEYS[gen.biome_at(cell)])
	if r >= float((_data["density"] as Dictionary).get(key, 0.0)):
		return ""
	var ground := ""
	if cave:
		if not _cave_floor(gen, cell):
			return ""
		ground = "floor"
	else:
		var tile := gen.tile_at(cell)
		if not _tile_keys.has(tile) or Gathering.in_settlement(gen, cell) or not open_ground(gen, cell):
			return ""
		ground = _tile_keys[tile]
	var fit: Array[Dictionary] = []
	var total := 0.0
	for p: Dictionary in _by_biome.get(key, []):
		if not (p["ground"] as Array).has(ground):
			continue
		if p.has("near_water") and not _near_water(gen, cell, int(p["near_water"])):
			continue
		if p.has("near_tree") and not _near_tree(gen, cell, int(p["near_tree"])):
			continue
		fit.append(p)
		total += float(p.get("share", 1.0))
	if fit.is_empty():
		return ""
	var x := _unit(gen, cell, SALT_PICK) * total
	for p: Dictionary in fit:
		x -= float(p.get("share", 1.0))
		if x < 0.0:
			return String(p["id"])
	return String(fit[fit.size() - 1]["id"])


static func _near_tree(gen: WorldGenerator, cell: Vector2i, far: int) -> bool:
	for y in range(-far, far + 1):
		for x in range(-far, far + 1):
			if gen.tile_at(cell + Vector2i(x, y)) == WorldGenerator.Tile.TREE:
				return true
	return false


## True where a wild plant can be seen (owner 2026-12-20): not on the hero's land, and no long grass on the cell or
## beside it (the grass sprites hide a small plant).
static func open_ground(gen: WorldGenerator, cell: Vector2i) -> bool:
	if gen.hero_lot.has_point(cell):
		return false
	for dy in range(-1, 2):
		for dx in range(-1, 2):
			if gen.tile_at(cell + Vector2i(dx, dy)) == WorldGenerator.Tile.TALL_GRASS:
				return false
	return true


## A repeatable number in [0, 1) for a cell, from the world seed (the same idea as WorldGenerator.cell_random, with a
## cheaper hash: the brain scans a few hundred cells at a time).
static func _unit(gen: WorldGenerator, cell: Vector2i, salt: int) -> float:
	var h: int = hash((cell.x * 73856093) ^ (cell.y * 19349663) ^ (gen.world_seed + salt * 2654435761))
	return float(posmod(h, 1_000_003)) / 1_000_003.0


## A dungeon or cave floor cell a plant may grow on: open floor of a level that exists, away from its ways up and down
## and its chests and props.
static func _cave_floor(gen: WorldGenerator, cell: Vector2i) -> bool:
	if gen.dungeons == null:
		return false
	var l := Dungeons.locate(cell)
	var lay: Dictionary = gen.dungeons.level_if_made(l["region"], l["level"])
	if lay.is_empty() or not (lay["floor_cells"] as Dictionary).has(cell):
		return false
	if (lay.get("chest_cells", {}) as Dictionary).has(cell) or (lay.get("blocking_cells", {}) as Dictionary).has(cell):
		return false
	for k in ["up", "down", "arrive", "arrive_down", "smelter"]:
		if lay.has(k) and lay[k] is Vector2i and maxi(absi((lay[k] as Vector2i).x - cell.x), absi((lay[k] as Vector2i).y - cell.y)) <= 2:
			return false
	for k in ["entry_cells"]:
		for c: Vector2i in (lay.get(k, []) as Array):
			if maxi(absi(c.x - cell.x), absi(c.y - cell.y)) <= 1:
				return false
	return true


## Extra rare rolls a picking of plant `id` makes at this skill (Blood Moss fibre, plan v8): the items found.
static func fibre_finds(id: String, skill: float, rng: RandomNumberGenerator) -> Array[String]:
	var out: Array[String] = []
	for f: Dictionary in ((data().get("fibre", {}) as Dictionary).get(id, []) as Array):
		var from := float(f.get("from", 100))
		if skill < from:
			continue
		var chance := float(f["chance"]) * (1.0 + maxf(0.0, skill - 100.0) * float(f.get("over_100_mult", 0.0)))
		if rng.randf() < chance:
			out.append(String(f["item"]))
	return out


static func _near_water(gen: WorldGenerator, cell: Vector2i, radius: int) -> bool:
	for dy in range(-radius, radius + 1):
		for dx in range(-radius, radius + 1):
			if gen.tile_at(cell + Vector2i(dx, dy)) == WorldGenerator.Tile.WATER:
				return true
	return false


## Pickings a fresh spot starts with (0 where nothing grows).
static func units_at(gen: WorldGenerator, cell: Vector2i) -> int:
	if plant_at(gen, cell) == "":
		return 0
	var u: Array = data().get("node_units", [2, 4])
	return int(u[0]) + int(_unit(gen, cell, SALT_UNITS) * (int(u[1]) - int(u[0]) + 1))


## Seconds a picked spot takes to regrow ("" or an unknown plant: -1, the caller keeps its own figure).
static func regrow_seconds(id: String) -> float:
	return float(plant_def(id).get("regrow_seconds", -1.0))


## Spots within `radius` of `from` the hero could pick now, nearest first: [{node, id, dist}] (at most `limit`).
## `now` and `resources` decide what is left; `skill` is the Herbalism that opens the plant.
static func nearby(gen: WorldGenerator, resources: ResourceNodes, from: Vector2i, now: float, skill: float,
		radius: int, limit: int = 6) -> Array[Dictionary]:
	var found: Array[Dictionary] = []
	for dy in range(-radius, radius + 1):
		for dx in range(-radius, radius + 1):
			var c := from + Vector2i(dx, dy)
			var id := plant_at(gen, c)
			if id == "" or float(plant_def(id)["unlock"]) > skill or not resources.available(c, now):
				continue
			found.append({"node": c, "id": id, "dist": Vector2(dx, dy).length()})
	found.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a["dist"] < b["dist"])
	if found.size() > limit:
		found.resize(limit)
	return found


# --- Picking -------------------------------------------------------------------------------------

## Seconds one picking takes at a skill (6 at 0, 3 at 100).
static func swing_seconds(skill: float) -> float:
	var s: Array = data().get("swing_seconds", [6.0, 3.0])
	return lerpf(float(s[0]), float(s[1]), clampf(skill / 100.0, 0.0, 1.0))


## Plants one picking gives (1 to 3).
static func yield_units(rng: RandomNumberGenerator) -> int:
	var y: Array = data().get("yield", [1, 3])
	return rng.randi_range(int(y[0]), int(y[1]))


static func scan_radius() -> int:
	return int(data().get("scan_radius", 10))


## True for the rarest plants (a "rare find").
static func is_rare(id: String) -> bool:
	return String(plant_def(id).get("rarity", "normal")) == "rare"


## The plant of a biome one picking finds at this skill (by share, among those the skill opens), for the
## estimated stretches of time away.
static func pick(biome_key: String, skill: float, rng: RandomNumberGenerator) -> String:
	var open: Array[Dictionary] = []
	var total := 0.0
	for p: Dictionary in plants_of(biome_key):
		if float(p["unlock"]) <= skill:
			open.append(p)
			total += float(p.get("share", 1.0))
	if open.is_empty():
		return ""
	var x := rng.randf() * total
	for p: Dictionary in open:
		x -= float(p.get("share", 1.0))
		if x < 0.0:
			return String(p["id"])
	return String(open[open.size() - 1]["id"])
