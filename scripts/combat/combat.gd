class_name Combat
extends RefCounted
## Combat rules (data/combat.json, data/monsters.json): hit chance, damage, weapon
## stats and the risk estimate the Brain uses to pick fights. Pure functions over
## "fighter" Dictionaries so the offline simulation and tests can use them:
##   {hp, max_hp, damage: [min, max], swing_seconds, weapon_skill, tactics, defense, armor}

const COMBAT_PATH := "res://data/combat.json"
const MONSTERS_PATH := "res://data/monsters.json"

static var _combat: Dictionary = {}
static var _monsters: Dictionary = {}


static func data() -> Dictionary:
	if _combat.is_empty():
		_combat = GameData.load_json(COMBAT_PATH)
	return _combat


static func monster_data() -> Dictionary:
	if _monsters.is_empty():
		_monsters = GameData.load_json(MONSTERS_PATH)
	return _monsters


static var _tough: Dictionary = {}


## A monster kind's stats. Out in the world (everything but the beginner dungeon's "beginner"
## monsters) they are made tougher by "toughness" in monsters.json: hp and damage scaled up
## and skill raised, so fights out there are a real risk.
## Game animals ("animal" in monsters.json; deer for now): hunted rather than fought.
static func is_animal(kind: String) -> bool:
	return bool(((monster_data().get("monsters", {}) as Dictionary).get(kind, {}) as Dictionary).get("animal", false))


static func monster_def(kind: String) -> Dictionary:
	if _tough.has(kind):
		return _tough[kind]
	var base: Dictionary = (monster_data().get("monsters", {}) as Dictionary).get(kind, {})
	if base.is_empty() or bool(base.get("beginner", false)):
		_tough[kind] = base
		return base
	var t: Dictionary = monster_data().get("toughness", {})
	var d := base.duplicate(true)
	d["hp"] = float(base.get("hp", 10)) * float(t.get("hp", 1.0))
	var dmg: Array = base.get("damage", [1, 3])
	d["damage"] = [float(dmg[0]) * float(t.get("damage", 1.0)), float(dmg[1]) * float(t.get("damage", 1.0))]
	d["skill"] = float(base.get("skill", 0)) + float(t.get("skill", 0.0))
	_tough[kind] = d
	return d


static func weapon(id: String) -> Dictionary:
	var w: Dictionary = data().get("weapons", {})
	return w.get(id, w.get("", {"name": "Fists", "damage": [1, 4], "swing_seconds": 2.0, "skill": "wrestling"}))


## Chance that an attack with `attack_skill` hits a defender with `defense` (both percent).
static func hit_chance(attack_skill: float, defense: float) -> float:
	var h: Dictionary = data().get("hit", {})
	return clampf(float(h.get("base", 0.55)) + float(h.get("per_skill_diff", 0.004)) * (attack_skill - defense),
		float(h.get("min", 0.1)), float(h.get("max", 0.95)))


## Damage of one hit before the defender's reduction.
static func roll_damage(dmg: Array, tactics: float, rng: RandomNumberGenerator) -> float:
	var base := rng.randf_range(float(dmg[0]), float(dmg[1]))
	return base * (1.0 + float(data().get("tactics_bonus", 0.5)) * tactics / 100.0)


## Damage actually taken by a defender with `defense` (percent) and flat `armor`.
static func mitigate(amount: float, defense: float, armor: float) -> int:
	var reduced := amount * (1.0 - float(data().get("defense_reduction", 0.3)) * defense / 100.0) - armor
	return maxi(1, roundi(reduced))


## Average damage per second `a` deals to `b`, counting misses and mitigation.
static func dps(a: Dictionary, b: Dictionary) -> float:
	var dmg: Array = a["damage"]
	if float(dmg[1]) <= 0.0:  # harmless (a timid deer): it never hurts anyone
		return 0.0
	var avg := (float(dmg[0]) + float(dmg[1])) / 2.0 * (1.0 + float(data().get("tactics_bonus", 0.5)) * float(a.get("tactics", 0.0)) / 100.0)
	var landed := maxf(1.0, avg * (1.0 - float(data().get("defense_reduction", 0.3)) * float(b.get("defense", 0.0)) / 100.0) - float(b.get("armor", 0.0)))
	return landed * hit_chance(float(a.get("weapon_skill", 0.0)), float(b.get("defense", 0.0))) / float(a["swing_seconds"])


## How risky it is for `hero` to fight `foe`: time for the hero to win divided by time
## for the foe to win. Below 1 the hero should win; 0.6 means winning with ~40% health left.
static func risk(hero: Dictionary, foe: Dictionary) -> float:
	var hero_ttk := float(foe["hp"]) / maxf(0.01, dps(hero, foe))
	var foe_ttk := float(hero["hp"]) / maxf(0.01, dps(foe, hero))
	return hero_ttk / maxf(0.01, foe_ttk)


## A fighter Dictionary for a monster kind at full health.
static func monster_fighter(kind: String) -> Dictionary:
	var m := monster_def(kind)
	var skill := float(m.get("skill", 0))
	return {
		"hp": float(m.get("hp", 10)), "max_hp": float(m.get("hp", 10)), "damage": m.get("damage", [1, 3]),
		"swing_seconds": float(m.get("swing_seconds", 2.5)), "weapon_skill": skill, "tactics": skill * 0.5,
		"defense": skill * 0.6, "armor": float(m.get("armor", 0)),
	}


## Which monster kind spawns for a biome, given a random number in [0, 1).
static func pick_monster(biome_key: String, r: float) -> String:
	var table: Dictionary = (monster_data().get("biomes", {}) as Dictionary).get(biome_key, {})
	var total := 0.0
	for k: String in table:
		total += float(table[k])
	var x := r * total
	for k: String in table:
		x -= float(table[k])
		if x < 0.0:
			return k
	return table.keys()[0] if not table.is_empty() else ""
