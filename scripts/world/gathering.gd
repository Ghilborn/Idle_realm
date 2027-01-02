class_name Gathering
extends RefCounted
## Gathering rules (data/resources.json): which skill a node uses, its base resource,
## swing speed, and the rare-find roll. Pure functions, so the offline simulation can
## reuse them.

const DATA_PATH := "res://data/resources.json"
const RARE_FIND_MAX := 0.02  # a tier's base chance at or under this is a "rare find"

static var _data: Dictionary = {}


static func data() -> Dictionary:
	if _data.is_empty():
		_data = GameData.load_json(DATA_PATH)
		Fishing.merge_into(_data)  # (the fish, from data/fishing.json)
		Foraging.merge_into(_data)  # (the plants, from data/foraging.json)
	return _data


## "mining", "lumberjacking", "fishing" or "" for a cell. Any surface mountain rock face
## is mineable in any biome. `tile` may be passed if already known.
static func kind_at(gen: WorldGenerator, cell: Vector2i, tile: int = -1) -> String:
	if tile < 0:
		tile = gen.tile_at(cell)
	if tile != WorldGenerator.Tile.ROCK and tile != WorldGenerator.Tile.TREE and tile != WorldGenerator.Tile.WALL and tile != WorldGenerator.Tile.WATER and tile != WorldGenerator.Tile.MARSH:
		return ""
	if tile != WorldGenerator.Tile.ROCK and in_settlement(gen, cell):
		return ""  # no chopping or fishing in towns and villages (owner 2026-12-08: rock may be mined anywhere)
	match tile:
		WorldGenerator.Tile.WATER:
			# Only the shore: water with open ground beside it (the hero fishes from the bank).
			for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
				if gen.is_walkable(cell + d):
					return "fishing"
			return ""
		WorldGenerator.Tile.MARSH:
			# Marsh water is wadeable: fish its edge, the cells with dry ground (not marsh, not water) beside them.
			for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
				var nt := gen.tile_at(cell + d)
				if nt != WorldGenerator.Tile.MARSH and nt != WorldGenerator.Tile.WATER and gen.is_walkable(cell + d):
					return "fishing"
			return ""
		WorldGenerator.Tile.ROCK:
			if Dungeons.is_dungeon(cell):
				return "mining" if gen.dungeons.mineable_wall(cell) else ""  # ore outcrops in mines and caves
			var allowed: Array = (data().get("mining", {}) as Dictionary).get("mineable_biomes", [])
			if allowed.is_empty() or allowed.has(WorldGenerator.BIOME_KEYS[gen.biome_at(cell)]):
				return "mining"
		WorldGenerator.Tile.TREE:
			return "" if World3DView.wanted() and SwampLayer.is_mushroom(gen, cell) else "lumberjacking"  # (the swamp's high mushrooms are no wood: the owner, 2027-01-01)
		WorldGenerator.Tile.WALL:
			if Dungeons.is_dungeon(cell) and gen.dungeons.mineable_wall(cell):
				return "mining"  # mine and cave walls
	return ""


## True inside the home town or a village (their trees and rocks are left alone).
static func in_settlement(gen: WorldGenerator, cell: Vector2i) -> bool:
	if gen.town.contains(cell):
		return true
	return Pois.is_settlement(gen.pois.poi_at(cell))  # (a village or an extra city)


static func units_range(kind: String) -> Vector2i:
	var u: Array = (data().get(kind, {}) as Dictionary).get("units", [3, 6])
	return Vector2i(int(u[0]), int(u[1]))


## Picks an ordinary resource for one swing, by share. The same odds everywhere:
## every mineable spot can give every ore.
static func pick_base(kind: String, rng: RandomNumberGenerator) -> Dictionary:
	var bases: Array = (data().get(kind, {}) as Dictionary).get("base", [])
	var total := 0.0
	for b: Dictionary in bases:
		total += float(b.get("share", 1.0))
	var x := rng.randf() * total
	for b: Dictionary in bases:
		x -= float(b.get("share", 1.0))
		if x < 0.0:
			return b
	return bases[bases.size() - 1]


static func _danger_mult(kind: String, danger: int) -> float:
	var bonus := float((data().get(kind, {}) as Dictionary).get("danger_rare_bonus", 0.0))
	return 1.0 + bonus * maxf(0.0, float(danger) - 1.0)


## Chance that one swing finds anything at all. For mining this starts tiny (2% at skill 0)
## and rises with every hundredth of a skill point; kinds without a find_chance always find.
static func find_chance(kind: String, skill: float) -> float:
	var fc: Dictionary = (data().get(kind, {}) as Dictionary).get("find_chance", {})
	if fc.is_empty():
		return 1.0
	return clampf(float(fc.get("at_zero", 0.0)) + float(fc.get("per_point", 0.0)) * skill, 0.0, float(fc.get("max", 1.0)))


## Seconds per swing at a skill level, with a speed bonus (fraction); `kind` applies that
## kind's `swing_mult` (mining is slower).
static func swing_seconds(skill: float, speed_bonus: float = 0.0, kind: String = "") -> float:
	var d := data()
	var s := float(d.get("swing_seconds", 2.6)) * (1.0 - skill * float(d.get("swing_speedup_per_skill", 0.004)))
	return maxf(float(d.get("min_swing_seconds", 1.1)), s / (1.0 + speed_bonus)) * swing_mult(kind)


## How many times longer a swing of `kind` takes than the base swing (1 if not set).
static func swing_mult(kind: String) -> float:
	return float((data().get(kind, {}) as Dictionary).get("swing_mult", 1.0)) if kind != "" else 1.0


## Rolls one swing's result: {id, rare, difficulty}. Rarest tiers are tried first and
## only those the hero's skill has unlocked; otherwise an ordinary resource is picked.
## `rare_mult` folds in personality and rewards.
static func roll(kind: String, skill: float, danger: int, rare_mult: float,
		rng: RandomNumberGenerator) -> Dictionary:
	var d := data()
	var rare: Array = (d.get(kind, {}) as Dictionary).get("rare", [])
	var danger_mult := _danger_mult(kind, danger)
	for i in range(rare.size() - 1, -1, -1):
		var tier: Dictionary = rare[i]
		var req := float(tier["required"])
		if skill < req:
			continue
		var chance := float(tier["chance"]) * (1.0 + bonus_per_point(kind) * (skill - req))
		var common := bool(tier.get("common", false))  # (an everyday ore that opens with skill: no "rare find")
		if rng.randf() < chance * danger_mult * (1.0 if common else rare_mult):
			# Only tiers of RARE_FIND_MAX or less count as a "rare find" (pop-up, rare tally).
			return {"id": tier["id"], "rare": not common and float(tier["chance"]) <= RARE_FIND_MAX, "difficulty": req}
	var base := pick_base(kind, rng)
	# Dangerous biomes make ordinary work count as harder practice (not better ore).
	return {"id": base["id"], "rare": false, "difficulty": float(base.get("difficulty", 0)) + (danger - 1) * 8.0}


## Chance that a swing at this skill finds *any* rare tier (for tests and tooltips).
static func rare_chance(kind: String, skill: float, danger: int, rare_mult: float) -> float:
	var d := data()
	var miss := 1.0
	var danger_mult := _danger_mult(kind, danger)
	for tier: Dictionary in (d.get(kind, {}) as Dictionary).get("rare", []):
		var req := float(tier["required"])
		if skill >= req:
			if bool(tier.get("common", false)) or float(tier["chance"]) > RARE_FIND_MAX:
				continue
			var c := float(tier["chance"]) * (1.0 + bonus_per_point(kind) * (skill - req))
			miss *= 1.0 - clampf(c * danger_mult * rare_mult, 0.0, 1.0)
	return 1.0 - miss


## True for gathering tools: pickaxes, fishing rods, and battle axes (any Battle Axe, magic or not).
static func is_gathering_tool(id: String) -> bool:
	return Gear.is_work_tool(id) or Gear.weapon_base(id) == "battle_axe"  # (a work tool or any battle axe: the hero keeps these)


## The shop item to buy for gathering `kind` ("pickaxe", "fishing_rod", or "woodaxe").
static func tool_to_buy(kind: String) -> String:
	return {"mining": "pickaxe", "fishing": "fishing_rod", "smithing": "smith_hammer"}.get(kind, "woodaxe")


## True for the scarce tiers (silver and up for mining): not the everyday base or "common" ores.
static func is_scarce(kind: String, id: String) -> bool:
	for t: Dictionary in (data().get(kind, {}) as Dictionary).get("rare", []):
		if String(t["id"]) == id:
			return not bool(t.get("common", false))
	return false


## Units of a scarce find (a pile of 1 or 2 ore), else `units` unchanged.
static func units_of(kind: String, id: String, units: int, rng: RandomNumberGenerator) -> int:
	var u: Variant = (data().get(kind, {}) as Dictionary).get("rare_units_per_find", null)
	if not (u is Array) or not is_scarce(kind, id):
		return units
	return rng.randi_range(int(u[0]), int(u[1]))


## How much a rare tier's chance grows per skill point above its requirement (a fraction of
## itself): the kind's own figure, else the general one.
static func bonus_per_point(kind: String) -> float:
	var d := data()
	return float((d.get(kind, {}) as Dictionary).get("skill_bonus_per_point", d.get("skill_bonus_per_point", 0.01)))


## Units one successful swing yields: the kind's own range (mining: 2 to 5), else the general figure.
static func units_per_find(kind: String, rng: RandomNumberGenerator) -> int:
	var u: Variant = (data().get(kind, {}) as Dictionary).get("units_per_find", null)
	if u is Array:
		return rng.randi_range(int(u[0]), int(u[1]))
	return int(data().get("units_per_find", 1))
