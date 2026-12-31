class_name Fishing
extends RefCounted
## Fishing rules (data/fishing.json): the six water kinds and which one a water cell is, the fish of
## each kind and the skill that unlocks them, the odds of landing a fish, what a landed catch is,
## and the catch log's milestones and trophies. Pure functions, so tests and the offline
## simulation can use them. The timing of one cast is `FishCast`.

const DATA_PATH := "res://data/fishing.json"
const KINDS: Array[String] = ["ocean", "deep_ocean", "river", "lake", "oasis", "marsh"]
const TREASURE_IDS: Array[String] = ["treasure_chest", "treasure_map"]
const TAG := "cooking_ingredient"

static var _data: Dictionary = {}
static var _fish: Array[Dictionary] = []  # every fish, in kind order then unlock order
static var _by_id: Dictionary = {}


static func data() -> Dictionary:
	if _data.is_empty():
		_data = GameData.load_json(DATA_PATH)
		_build()
	return _data


static func _build() -> void:
	_fish.clear()
	_by_id.clear()
	var tiers: Array = _data.get("unlock_skills", [0, 20, 40, 60])
	var above := float(_data.get("super_above", 100.0))
	var kinds: Dictionary = _data.get("kinds", {})
	for kind: String in KINDS:
		var list: Array = (kinds.get(kind, {}) as Dictionary).get("fish", [])
		var tier := 0
		for f: Dictionary in list:
			var e := f.duplicate()
			e["kind"] = kind
			e["tag"] = TAG
			e["rarity"] = String(f.get("rarity", "normal"))
			e["category"] = "supplies"
			if e["rarity"] == "super_rare":
				e["unlock"] = above + 0.01  # (only above 100)
				e["tier"] = -1
			else:
				e["unlock"] = float(tiers[mini(tier, tiers.size() - 1)])
				e["tier"] = tier
				tier += 1
			_fish.append(e)
			_by_id[String(e["id"])] = e


## Every fish: {id, name, value, weight, tag, rarity, kind, unlock (skill needed), tier}.
static func all_fish() -> Array[Dictionary]:
	data()
	return _fish


## The fish of one water kind, normal ones by unlock skill, the super rare one last.
static func fish_of(kind: String) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for f: Dictionary in all_fish():
		if f["kind"] == kind:
			out.append(f)
	return out


static func fish_def(id: String) -> Dictionary:
	data()
	return _by_id.get(id, {})


static func is_fish(id: String) -> bool:
	data()
	return _by_id.has(id)


static func is_treasure(id: String) -> bool:
	return TREASURE_IDS.has(id)


static func is_super_rare(id: String) -> bool:
	return String(fish_def(id).get("rarity", "")) == "super_rare"


## Adds the fish and the treasure items to the gathering data's fishing block (called by
## Gathering.data): `base` the first-tier fish, `rare` the rest (with the skill they need as
## `required`), `legacy` the old catches and treasure, so item lists, quests and colours work as before.
static func merge_into(res: Dictionary) -> void:
	var block: Dictionary = res.get("fishing", {})
	var base: Array = []
	var rare: Array = []
	for f: Dictionary in all_fish():
		var e := f.duplicate()
		if float(f["unlock"]) <= 0.0:
			e["difficulty"] = 0
			e["share"] = 1.0
			base.append(e)
		else:
			e["required"] = f["unlock"]
			e["chance"] = 0.001 if f["rarity"] == "super_rare" else 0.5  # (<= RARE_FIND_MAX only for the super rare: those are "rare finds")
			rare.append(e)
	var legacy: Array = []
	legacy.append_array(_data.get("legacy", []))
	legacy.append_array(_data.get("items", []))
	block["base"] = base
	block["rare"] = rare
	block["legacy"] = legacy
	res["fishing"] = block


# --- Odds --------------------------------------------------------------------------------------

## Chance that a fish that took the bait is landed: 10% at 0 skill, linear to 100% at 100 (the skill
## may pass 100 with gear: still 100%).
static func catch_chance(skill: float) -> float:
	var c: Dictionary = data().get("catch", {})
	var full := maxf(0.001, float(c.get("full_skill", 100.0)))
	var t := clampf(skill / full, 0.0, 1.0)
	return lerpf(float(c.get("at_zero", 0.1)), float(c.get("at_full", 1.0)), t)


static func roll_landed(skill: float, rng: RandomNumberGenerator) -> bool:
	return rng.randf() < catch_chance(skill)


## Seconds from the cast to the nibble, and of the fight after it.
static func roll_nibble(rng: RandomNumberGenerator) -> float:
	var t: Array = (data().get("timing", {}) as Dictionary).get("nibble", [2.0, 8.0])
	return rng.randf_range(float(t[0]), float(t[1]))


static func roll_fight(rng: RandomNumberGenerator) -> float:
	var t: Array = (data().get("timing", {}) as Dictionary).get("fight", [2.0, 5.0])
	return rng.randf_range(float(t[0]), float(t[1]))


static func nibble_phase_seconds() -> float:
	return float((data().get("timing", {}) as Dictionary).get("nibble_phase", 0.6))


## Average seconds of one cast (for the offline simulation).
static func mean_cast_seconds() -> float:
	var t: Dictionary = data().get("timing", {})
	var n: Array = t.get("nibble", [2.0, 8.0])
	var f: Array = t.get("fight", [2.0, 5.0])
	return (float(n[0]) + float(n[1])) * 0.5 + float(t.get("nibble_phase", 0.6)) + (float(f[0]) + float(f[1])) * 0.5 + float(t.get("recast_pause", 1.0))


## The fish of `kind` a skill value has unlocked (the super rare one only above `super_above`).
static func unlocked(kind: String, skill: float) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for f: Dictionary in fish_of(kind):
		if skill >= float(f["unlock"]):
			out.append(f)
	return out


## Everything a landed catch may be at this skill, with its weight: [{id, weight}].
static func catchables(kind: String, skill: float) -> Array[Dictionary]:
	var d := data()
	var tw: Array = d.get("tier_weights", [8.0, 4.0, 2.0, 1.0])
	var out: Array[Dictionary] = []
	for f: Dictionary in unlocked(kind, skill):
		var w := float(d.get("super_weight", 0.25)) if int(f["tier"]) < 0 else float(tw[mini(int(f["tier"]), tw.size() - 1)])
		out.append({"id": f["id"], "weight": w})
	for t: Dictionary in d.get("treasure", []):
		if skill >= float(t["unlock"]):
			out.append({"id": t["id"], "weight": float(t["weight"])})
	return out


## What a landed catch is: one of the catchables, by weight.
static func pick(kind: String, skill: float, rng: RandomNumberGenerator) -> String:
	var list := catchables(kind, skill)
	var total := 0.0
	for c: Dictionary in list:
		total += float(c["weight"])
	var x := rng.randf() * total
	for c: Dictionary in list:
		x -= float(c["weight"])
		if x < 0.0:
			return String(c["id"])
	return String(list[list.size() - 1]["id"])


# --- Water kinds ---------------------------------------------------------------------------------

## Which of the six kinds of water a water cell is ("" if it isn't water a rod can use). From the
## world's own data, so it is the same for the same seed: ocean (and deep ocean, far from any
## shore), oasis pools, big lakes and rivers, the swamp's marsh; other ponds count as lake.
static func water_kind(gen: WorldGenerator, cell: Vector2i) -> String:
	var t := gen.tile_at(cell)
	if t == WorldGenerator.Tile.MARSH:
		return "marsh"
	if t != WorldGenerator.Tile.WATER:
		return ""
	if gen.is_ocean(cell):
		var far := float(data().get("deep_ocean_distance", 24.0))
		return "deep_ocean" if gen.continent.coast_sdf(float(cell.x), float(cell.y)) <= -far else "ocean"
	if gen.desert_oases != null and gen.biome_at(cell) == WorldGenerator.Biome.DESERT and gen.desert_oases.is_oasis_water(cell):
		return "oasis"
	if gen.biome_at(cell) == WorldGenerator.Biome.SWAMP:
		return "marsh"
	if gen.ponds != null and gen.ponds.brooks != null and gen.ponds.brooks.is_deep(cell):
		return "river"
	if gen.water != null:
		if gen.water.in_lake(cell.x, cell.y):
			return "lake"
		if gen.water.depth(cell.x, cell.y, 0.0) > 0.0:
			return "river"
	return "lake"


## Deep ocean can only be fished from a boat; everything else from the bank.
static func can_fish(kind: String, on_boat: bool) -> bool:
	if kind == "":
		return false
	return on_boat or kind != "deep_ocean"


# --- The catch log -------------------------------------------------------------------------------

## Per water kind, its fish with whether the log holds them:
## {kind: [{id, name, caught: bool, count: int, super_rare: bool}]}.
static func milestones(log: Dictionary) -> Dictionary:
	var out := {}
	for kind: String in KINDS:
		var list: Array = []
		for f: Dictionary in fish_of(kind):
			var n := int(log.get(f["id"], 0))
			list.append({"id": f["id"], "name": f["name"], "caught": n > 0, "count": n, "super_rare": f["rarity"] == "super_rare"})
		out[kind] = list
	return out


## The trophy ids the log has earned.
static func earned_trophies(log: Dictionary) -> Array[String]:
	var normal := true
	var supers := true
	for f: Dictionary in all_fish():
		var has := int(log.get(f["id"], 0)) > 0
		if f["rarity"] == "super_rare":
			supers = supers and has
		else:
			normal = normal and has
	var out: Array[String] = []
	if normal:
		out.append("master_angler")
	if supers:
		out.append("legendary_angler")
	return out


static func trophy_name(id: String) -> String:
	return String(((data().get("trophies", {}) as Dictionary).get(id, {}) as Dictionary).get("name", id.capitalize()))


## A catch log seeded from what a bag and bank hold (an old save has no log).
static func log_from_items(items: Dictionary) -> Dictionary:
	var out := {}
	for id: String in items:
		if is_fish(id) and int(items[id]) > 0:
			out[id] = int(items[id])
	return out
