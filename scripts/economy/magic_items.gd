class_name MagicItems
extends RefCounted
## Rare named magic loot (data/magic.json), e.g. Miner's Gloves (+5% Mining). Each named
## item keeps its name, base and material; its bonuses are rolled within set ranges when
## it drops. A magic item is ordinary gear whose id has a third part listing its bonuses
## and which named item it is: "gloves:leather:skill.mining=5;u=miners_gloves". So bags,
## saves, prices and equipping all just work. Heroes never sell or equip them on their
## own; the player decides (Bag tab).

const DATA_PATH := "res://data/magic.json"
const NAME_KEY := "u"  # the named item's id, kept in the bonus list

static var _data: Dictionary = {}


static func data() -> Dictionary:
	if _data.is_empty():
		_data = GameData.load_json(DATA_PATH)
	return _data


static func named_list() -> Array:
	return data().get("named", [])


static func named(id: String) -> Dictionary:
	for n: Dictionary in named_list():
		if n["id"] == id:
			return n
	return {}


## Chance that a kill drops a magic item: tougher monsters drop more; bosses always do.
static func drop_chance(monster_hp: float, is_boss: bool) -> float:
	var d: Dictionary = data().get("drop", {})
	if is_boss:
		return float(d.get("boss", 1.0))
	return clampf(float(d.get("base_chance", 0.008)) * monster_hp / 30.0,
		float(d.get("min_chance", 0.004)), float(d.get("max_chance", 0.04)))


## Rolls a random named item (by weight) with its bonuses. Returns its gear id.
static func roll(rng: RandomNumberGenerator) -> String:
	var list := named_list()
	if list.is_empty():
		return ""
	var total := 0.0
	for n: Dictionary in list:
		total += float(n.get("weight", 1))
	var x := rng.randf() * total
	var pick: Dictionary = list[list.size() - 1]
	for n: Dictionary in list:
		x -= float(n.get("weight", 1))
		if x <= 0.0:
			pick = n
			break
	return make(pick, rng)


## A copy of a named item with freshly rolled bonuses.
static func make(n: Dictionary, rng: RandomNumberGenerator) -> String:
	var props := {}
	var bonuses: Dictionary = n.get("bonuses", {})
	for k: String in bonuses:
		var r: Array = bonuses[k]
		props[k] = rng.randi_range(int(r[0]), int(r[1]))
	props[NAME_KEY] = n["id"]
	return "%s:%s:%s" % [n["base"], n["material"], encode(props)]


static func encode(props: Dictionary) -> String:
	var parts: Array[String] = []
	var keys := props.keys()
	keys.sort()
	for k: String in keys:
		parts.append("%s=%s" % [k, str(props[k])])
	return ";".join(parts)


## The item's name: its named-item name (or the plain gear name if unnamed).
static func title(plain: String, props: Dictionary) -> String:
	var n := named(String(props.get(NAME_KEY, "")))
	return String(n["name"]) if not n.is_empty() else plain


## "+5% Mining, +20% damage" for the Bag tab and the log.
static func describe(props: Dictionary) -> String:
	var parts: Array[String] = []
	for k: String in props:
		if k == NAME_KEY:
			continue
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


## Magic items are worth far more than plain ones, more so for big bonuses.
static func value_multiplier(props: Dictionary) -> float:
	if props.is_empty():
		return 1.0
	var m := 3.0
	for k: String in props:
		if k != NAME_KEY:
			m += float(data().get("value_per_bonus_point", 0.15)) * float(props[k])
	return m
