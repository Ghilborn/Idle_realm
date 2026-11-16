class_name Spells
extends RefCounted
## Spell rules (data/spells.json): unlock tiers, mana cost, damage, which spell to cast at a
## foe without overkilling it, and the daily teleport allowance. Pure functions so the
## simulation and tests can use them.

const PATH := "res://data/spells.json"

static var _data: Dictionary = {}


static func data() -> Dictionary:
	if _data.is_empty():
		_data = GameData.load_json(PATH)
	return _data


static func defs() -> Array:
	return data().get("spells", [])


static func spell(id: String) -> Dictionary:
	for s: Dictionary in defs():
		if s["id"] == id:
			return s
	return {}


static func is_unlocked(id: String, magery: float) -> bool:
	var s := spell(id)
	return not s.is_empty() and magery >= float(s["magery"])


## Mana needed at this Magery: the base cost, less up to `mana_reduction` at 100%.
static func mana_cost(id: String, magery: float) -> float:
	return float(spell(id)["mana"]) * (1.0 - float(data()["mana_reduction"]) * clampf(magery, 0.0, 100.0) / 100.0)


## [min, max] damage per target at this Magery and Intelligence.
static func damage_range(id: String, magery: float, intelligence: float) -> Array:
	var d: Array = spell(id)["damage"]
	var k := (1.0 + float(data()["damage_per_magery"]) * clampf(magery, 0.0, 100.0) / 100.0) * (1.0 + float(data()["damage_per_int"]) * intelligence)
	return [float(d[0]) * k, float(d[1]) * k]


static func average_damage(id: String, magery: float, intelligence: float) -> float:
	var r := damage_range(id, magery, intelligence)
	return (float(r[0]) + float(r[1])) / 2.0


static func targets(id: String) -> int:
	return int(spell(id).get("targets", 1))


## The spell to cast at a foe with `target_hp` left: of the spells the hero has the Magery
## and mana for, the one doing the most damage that wouldn't overkill (average damage no
## more than the foe's health). `extra` is how many more foes a chain could reach.
## "" when none fits (the hero fights with the weapon instead).
static func choose(magery: float, intelligence: float, mana: float, target_hp: float, extra: int = 0) -> String:
	var best := ""
	var best_dmg := 0.0
	for s: Dictionary in defs():
		var id := String(s["id"])
		if not is_unlocked(id, magery) or mana_cost(id, magery) > mana:
			continue
		var avg := average_damage(id, magery, intelligence)
		if avg > target_hp:
			continue  # would overkill
		var total := avg * float(mini(targets(id), 1 + extra))
		if total > best_dmg:
			best_dmg = total
			best = id
	return best


# --- Teleporting ------------------------------------------------------------------------------

static func teleport_def() -> Dictionary:
	return data()["teleport"]


static func teleports_per_day(magery: float) -> int:
	var t := teleport_def()
	return int(t["bonus_uses_per_day"]) if magery >= float(t["bonus_magery"]) else int(t["uses_per_day"])


static func can_teleport_at(magery: float) -> bool:
	return magery >= float(teleport_def()["magery"])


static func teleport_mana(magery: float) -> float:
	return float(teleport_def()["mana"]) * (1.0 - float(data()["mana_reduction"]) * clampf(magery, 0.0, 100.0) / 100.0)


## Seconds a cast takes: faster with Arcane Lore (twice as fast at 100%).
static func cast_seconds(id: String, arcane_lore: float) -> float:
	return float(spell(id)["cast_seconds"]) / (1.0 + float(data()["lore_speed"]) * clampf(arcane_lore, 0.0, 100.0) / 100.0)


## The Glow spell: a green light beside the caster (learned from a Spell Scroll: Glow).
static func glow_def() -> Dictionary:
	return data()["glow"]


## The cheapest spell the hero has the Magery and mana for ("" if none): a caster's way to
## finish off a foe that any spell would overkill.
static func cheapest(magery: float, mana: float) -> String:
	var best := ""
	var best_cost := INF
	for s: Dictionary in defs():
		var id := String(s["id"])
		var c := mana_cost(id, magery)
		if is_unlocked(id, magery) and c <= mana and c < best_cost:
			best_cost = c
			best = id
	return best
