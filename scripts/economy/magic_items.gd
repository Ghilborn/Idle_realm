class_name MagicItems
extends RefCounted
## Rare magic loot (data/magic.json): weapons, armour, clothing and jewelry with bonuses
## such as +20% damage ("of Vanquishing"), +5% Mining, or +3 Strength. A magic item is
## ordinary gear whose id has a third part listing its bonuses, so bags, saves, prices
## and equipping all just work: "longsword:iron_ore:dmg=20", "gloves:leather:skill.mining=5".
## Heroes never sell or equip them on their own; the player decides (Bag tab).

const DATA_PATH := "res://data/magic.json"

static var _data: Dictionary = {}


static func data() -> Dictionary:
	if _data.is_empty():
		_data = GameData.load_json(DATA_PATH)
	return _data


## Chance that a kill drops a magic item: tougher monsters drop more; bosses always do.
static func drop_chance(monster_hp: float, is_boss: bool) -> float:
	var d: Dictionary = data().get("drop", {})
	if is_boss:
		return float(d.get("boss", 1.0))
	return clampf(float(d.get("base_chance", 0.008)) * monster_hp / 30.0,
		float(d.get("min_chance", 0.004)), float(d.get("max_chance", 0.04)))


## Rolls a random magic item id.
static func roll(rng: RandomNumberGenerator) -> String:
	var d := data()
	var bases: Dictionary = d.get("bases", {})
	var kind: String = _weighted(bases.keys(), bases.keys().map(func(k: String) -> float: return float(bases[k]["weight"])), rng)
	var items: Array = bases[kind]["items"]
	var base: String = items[rng.randi_range(0, items.size() - 1)]
	var family := String(Gear.base_def(base).get("family", "metal"))
	var mats: Array = (d.get("materials", {}) as Dictionary).get(family, ["iron_ore"])
	var material: String = mats[rng.randi_range(0, mats.size() - 1)]
	var props := {}
	_add_bonus(props, kind, base, rng)
	if rng.randf() < float((d.get("drop", {}) as Dictionary).get("second_bonus", 0.15)):
		_add_bonus(props, kind, base, rng)
	return "%s:%s:%s" % [base, material, encode(props)]


static func encode(props: Dictionary) -> String:
	var parts: Array[String] = []
	var keys := props.keys()
	keys.sort()
	for k: String in keys:
		parts.append("%s=%d" % [k, int(props[k])])
	return ";".join(parts)


static func _add_bonus(props: Dictionary, kind: String, base: String, rng: RandomNumberGenerator) -> void:
	var d := data()
	var weights: Dictionary = (d.get("bonus_weights", {}) as Dictionary).get(kind, {"skill": 1})
	var bonus_id: String = _weighted(weights.keys(), weights.keys().map(func(k: String) -> float: return float(weights[k])), rng)
	var spec: Dictionary = d["bonuses"][bonus_id]
	var tier: int = _weighted([0, 1, 2, 3, 4], (d.get("tier_weights", [50, 28, 14, 6, 2]) as Array).map(func(w: Variant) -> float: return float(w)), rng)
	var amount := int(spec["tiers"][tier][0])
	var key := bonus_id
	if bonus_id == "skill":
		var fits: Dictionary = spec.get("weapon_skills", {})
		if kind == "weapon" and fits.has(base) and rng.randf() < 0.6:
			key = "skill." + String(fits[base])  # weapons favour their own fighting skill
		else:
			var skills: Dictionary = spec.get("skills", {})
			key = "skill." + String(_weighted(skills.keys(), skills.keys().map(func(k: String) -> float: return float(skills[k])), rng))
	props[key] = maxi(int(props.get(key, 0)), amount)


static func _weighted(keys: Array, weights: Array, rng: RandomNumberGenerator) -> Variant:
	var total := 0.0
	for w: float in weights:
		total += w
	var x := rng.randf() * total
	for i in keys.size():
		x -= float(weights[i])
		if x <= 0.0:
			return keys[i]
	return keys[keys.size() - 1]


## The tier (0-4) of a bonus amount, for naming and value.
static func _tier(bonus_id: String, amount: int) -> int:
	var tiers: Array = (data().get("bonuses", {}) as Dictionary).get(bonus_id, {}).get("tiers", [])
	var best := 0
	for i in tiers.size():
		if amount >= int(tiers[i][0]):
			best = i
	return best


## The strongest bonus names the item: "Iron Longsword of Vanquishing",
## "Gloves of Mining", "Ring of Strength".
static func title(plain: String, props: Dictionary) -> String:
	var best := ""
	var best_tier := -1
	for k: String in props:
		var t := _tier(k.get_slice(".", 0), int(props[k]))
		if t > best_tier:
			best_tier = t
			best = k
	if best == "":
		return plain
	if best.begins_with("skill."):
		return "%s of %s" % [plain, Skills.display_name(best.get_slice(".", 1))]
	var spec: Dictionary = (data().get("bonuses", {}) as Dictionary).get(best, {})
	return "%s of %s" % [plain, String(spec["tiers"][best_tier][1])]


## "+20% damage, +5% Mining" for the Bag tab and the log.
static func describe(props: Dictionary) -> String:
	var parts: Array[String] = []
	for k: String in props:
		var v := int(props[k])
		if k == "dmg":
			parts.append("+%d%% damage" % v)
		elif k == "armor":
			parts.append("+%d armor" % v)
		elif k.begins_with("skill."):
			parts.append("+%d%% %s" % [v, Skills.display_name(k.get_slice(".", 1))])
		elif k in ["str", "dex", "int"]:
			parts.append("+%d %s" % [v, {"str": "Strength", "dex": "Dexterity", "int": "Intelligence"}[k]])
	return ", ".join(parts)


## Magic items are worth far more than plain ones, more so for strong bonuses.
static func value_multiplier(props: Dictionary) -> float:
	if props.is_empty():
		return 1.0
	var m := 2.0
	for k: String in props:
		m += float(data().get("value_per_tier", 0.8)) * (1 + _tier(k.get_slice(".", 0), int(props[k])))
	return m
