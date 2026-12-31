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


## The spells out of the game for now (`retired` in the data): rows only, nobody casts them.
static func retired() -> Array:
	return data().get("retired", [])


static func spell(id: String) -> Dictionary:
	for s: Dictionary in defs():
		if s["id"] == id:
			return s
	return {}


## `known`: the spells the hero has learned (from scrolls; Fireball from the start). Empty: no limit.
static func is_unlocked(id: String, magery: float, known: Dictionary = {}) -> bool:
	if not known.is_empty() and not known.has(id):
		return false
	var s := spell(id)
	return not s.is_empty() and magery >= float(s["magery"])


## Mana needed at this Magery: the base cost, less up to `mana_reduction` at 100%.
static func mana_cost(id: String, magery: float) -> float:
	return float(spell(id)["mana"]) * (1.0 - float(data()["mana_reduction"]) * clampf(magery, 0.0, 100.0) / 100.0)


## Chance a cast of `id` fizzles at this Magery: `at_unlock` at the spell's own unlock Magery,
## falling in proportion to `at_100` at 100% (data/spells.json `fizzle`).
static func fizzle_chance(id: String, magery: float) -> float:
	var f: Dictionary = data()["fizzle"]
	var unlock := float(spell(id).get("magery", 0))
	var t := clampf((magery - unlock) / maxf(1.0, 100.0 - unlock), 0.0, 1.0)
	return lerpf(float(f["at_unlock"]), float(f["at_100"]), t)


## The share of a spell's mana a fizzled cast costs.
static func fizzle_mana_share() -> float:
	return float(data()["fizzle"]["mana_share"])


## The mana a cast costs on average, counting fizzles (which cost only part): for simulations.
static func expected_mana_cost(id: String, magery: float) -> float:
	var p := fizzle_chance(id, magery)
	return mana_cost(id, magery) * (1.0 - p * (1.0 - fizzle_mana_share()))


## [min, max] damage per target at this Magery and Intelligence.
static func damage_range(id: String, magery: float, intelligence: float) -> Array:
	var s := spell(id)
	if s.has("damage_100"):
		var lo: Array = at_magery(id, "damage", magery)
		var ki := 1.0 + float(data()["damage_per_int"]) * intelligence
		return [float(lo[0]) * ki, float(lo[1]) * ki]
	var d: Array = s.get("damage", [0, 0])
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
static func choose(magery: float, intelligence: float, mana: float, target_hp: float, extra: int = 0, known: Dictionary = {}) -> String:
	var best := ""
	var best_dmg := 0.0
	for s: Dictionary in defs():
		var id := String(s["id"])
		if kind_of(id) != "damage":
			continue  # (the other kinds are cast for their own reasons: Hero._spell_for)
		if not is_unlocked(id, magery, known) or mana_cost(id, magery) > mana:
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
	return data()["blink"]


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
static func cheapest(magery: float, mana: float, known: Dictionary = {}) -> String:
	var best := ""
	var best_cost := INF
	for s: Dictionary in defs():
		var id := String(s["id"])
		if not (kind_of(id) in ["damage", "dot", "hex"]):
			continue
		var c := mana_cost(id, magery)
		if is_unlocked(id, magery, known) and c <= mana and c < best_cost:
			best_cost = c
			best = id
	return best


## A spell's kind: damage (one foe, at once), hex, dot, nova, arc, line, wall, knock, armor, heal or cure.
static func kind_of(id: String) -> String:
	return String(spell(id).get("kind", "damage"))


## A spell value at this Magery: `key` at the unlock, rising in proportion to `key`_100 at 100%
## (numbers, or [min, max] pairs). Without a _100 value, the base value.
static func at_magery(id: String, key: String, magery: float) -> Variant:
	var s := spell(id)
	var base: Variant = s.get(key, 0.0)
	if not s.has(key + "_100"):
		return base
	var top: Variant = s[key + "_100"]
	var unlock := float(s.get("magery", 0))
	var t := clampf((magery - unlock) / maxf(1.0, 100.0 - unlock), 0.0, 1.0)
	if base is Array:
		return [lerpf(float(base[0]), float(top[0]), t), lerpf(float(base[1]), float(top[1]), t)]
	return lerpf(float(base), float(top), t)


## Does a sweep of `arc` degrees round `way`, `reach` cells far, catch somebody `off` cells from the caster?
static func in_arc(off: Vector2, way: Vector2, reach: float, arc: float) -> bool:
	return off.length() <= reach + 0.01 and (off == Vector2.ZERO or way == Vector2.ZERO or absf(rad_to_deg(way.angle_to(off))) <= arc * 0.5 + 0.01)


## Does a wave `wide` cells wide, rolling `reach` cells along `way`, catch somebody `off` cells from the caster?
static func in_line(off: Vector2, way: Vector2, reach: float, wide: float) -> bool:
	var w := way.normalized()
	var along := off.dot(w)
	return along > -0.5 and along <= reach + 0.01 and absf(off.dot(w.orthogonal())) <= wide * 0.5 + 0.01


## How long a spell takes over `cells`, in seconds: what is flung lands when its picture does (CombatFx flies as fast).
static func flight(kind: String, cells: float) -> float:
	match kind:
		"bolt":
			return clampf(cells / 9.0, 0.18, 0.5)
		"gas":
			return clampf(cells / 7.0, 0.25, 0.65)
	return {"strike": 0.25, "pillar": 0.3, "chain": 0.12, "lash": 0.3}.get(kind, 0.2)


## What an attack spell is worth now (expected damage): instant hits, damage over time, a nova
## on `around` foes, a wall that burns the foe for a few seconds.
static func expected_damage(id: String, magery: float, intelligence: float, around: int) -> float:
	var ki := 1.0 + float(data()["damage_per_int"]) * intelligence
	match kind_of(id):
		"damage", "hex":
			return average_damage(id, magery, intelligence) * float(targets(id))
		"dot":
			return float(at_magery(id, "dps", magery)) * float(spell(id).get("seconds", 5.0)) * ki
		"nova", "arc", "line":
			return average_damage(id, magery, intelligence) * float(maxi(1, around))
		"wall":
			return float(at_magery(id, "dps", magery)) * 4.0 * ki
	return 0.0
