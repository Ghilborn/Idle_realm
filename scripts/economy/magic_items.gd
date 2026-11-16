class_name MagicItems
extends RefCounted
## Unique and magic items (data/magic.json). Both are ordinary gear whose id carries a third
## part listing its effects: "gloves:leather:skill.mining=5;u=miners_gloves".
##  - UNIQUE items ("u=<id>") are one of a kind by name (Glacier Staff, Phoenix Feather...),
##    their effects rolled within set ranges. Shown gold; the player decides what to do with
##    them (the hero never sells or wears one on its own).
##  - MAGIC items ("m=1") are ordinary gear with one or two small bonuses that suit the item
##    (a bow never gets spell damage). Shown blue; named for their bonus ("Keen Iron
##    Longsword"); the hero wears or sells them like any other gear.
## Effects are summed over everything worn (Hero.mod) and used where they matter.

const DATA_PATH := "res://data/magic.json"
const NAME_KEY := "u"  # a unique item's id, kept in the effect list
const MAGIC_KEY := "m"  # marks a magic item
const UNIQUE_COLOR := Color("e8b84a")
const MAGIC_COLOR := Color("7ab8ff")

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


static func is_unique_props(props: Dictionary) -> bool:
	return props.has(NAME_KEY)


static func color_for(props: Dictionary) -> Color:
	return UNIQUE_COLOR if is_unique_props(props) else MAGIC_COLOR


# --- Drop chances ------------------------------------------------------------------------------

## Chance of a unique (`tier` "unique") or magic item from a kill, chest or quest ("kill",
## "chest", "quest"); `rarity` scales quest odds (2 = uncommon), `luck` is the hero's luck %.
static func chance(tier: String, source: String, boss: bool = false, rarity: int = 2, luck: float = 0.0) -> float:
	var d: Dictionary = (data().get("drops", {}) as Dictionary).get(tier, {})
	var c := float(d.get(source, 0.0))
	if source == "quest":
		c *= float((data()["drops"].get("quest_rarity", {}) as Dictionary).get(str(rarity), 1.0))
	if boss:
		c *= float(d.get("boss_mult", 1.0))
	return clampf(c * (1.0 + luck / 100.0), 0.0, 1.0)


## Kept for older callers: a kill's unique chance.
static func drop_chance(_monster_hp: float, is_boss: bool) -> float:
	return chance("unique", "kill", is_boss)


# --- Unique items ------------------------------------------------------------------------------

## Rolls a random unique item (by weight) with its effects. Returns its gear id ("" when the
## hero already owns every one). `owned`: unique ids the hero has (worn, carried, banked or
## stored at home), which don't drop again.
static func roll(rng: RandomNumberGenerator, owned: Dictionary = {}) -> String:
	var list := named_list().filter(func(n: Dictionary) -> bool: return not owned.has(String(n["id"])))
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


## A copy of a unique item with freshly rolled effects.
static func make(n: Dictionary, rng: RandomNumberGenerator) -> String:
	var props := {}
	var bonuses: Dictionary = n.get("bonuses", {})
	for k: String in bonuses:
		var r: Array = bonuses[k]
		props[k] = rng.randi_range(int(r[0]), int(r[1]))
	if n.has("skill_roll"):
		# A Bracelet of <Skill>: one skill, usually +5%, rarely +10%, very rarely +15%.
		var skills := _skills_in_play()
		var sk: String = skills[rng.randi_range(0, skills.size() - 1)]
		var v := 5
		var x := rng.randf()
		for opt: Array in n["skill_roll"]:
			x -= float(opt[1])
			if x <= 0.0:
				v = int(opt[0])
				break
		props["skill." + sk] = v
	props[NAME_KEY] = n["id"]
	return "%s:%s:%s" % [n["base"], n["material"], encode(props)]


# --- Magic items -------------------------------------------------------------------------------

## A random magic item: a common piece of gear with one (or two) small fitting bonuses.
static func roll_magic(rng: RandomNumberGenerator) -> String:
	var bases: Dictionary = data().get("magic_bases", {})
	var total := 0.0
	for b: String in bases:
		total += float(bases[b])
	var x := rng.randf() * total
	var base := String(bases.keys()[0])
	for b: String in bases:
		x -= float(bases[b])
		if x <= 0.0:
			base = b
			break
	return make_magic(base, rng)


## A magic version of a plain gear id.
static func make_magic(base_id: String, rng: RandomNumberGenerator) -> String:
	var pool: Dictionary = (data().get("magic_pools", {}) as Dictionary).get(pool_of(base_id), {})
	var props := {MAGIC_KEY: 1}
	var keys := pool.keys()
	if keys.is_empty():
		return base_id
	var count := 2 if rng.randf() < 0.3 and keys.size() > 1 else 1
	for i in count:
		var k: String = keys[rng.randi_range(0, keys.size() - 1)]
		var r: Array = pool[k]
		var key := k
		if k == "skill.weapon":
			key = "skill." + String(Combat.weapon(Gear.weapon_base(base_id)).get("skill", "swordsmanship"))
		elif k == "skill.any":
			var skills := _skills_in_play()
			key = "skill." + String(skills[rng.randi_range(0, skills.size() - 1)])
		props[key] = int(props.get(key, 0)) + rng.randi_range(int(r[0]), int(r[1]))
		keys.erase(k)
	var parts := base_id.split(":")
	return "%s:%s:%s" % [parts[0], parts[1], encode(props)]


## Which bonus pool suits a piece of gear.
static func pool_of(id: String) -> String:
	var g := Gear.parse(id)
	if g.is_empty():
		return ""
	var base := String(g["base"])
	match String(g["slot"]):
		"weapon":
			return "bow" if Gear.needs_quiver(id) else "melee"
		"armor":
			return "robe" if base == "cloth_armor" else "armor"
		"offhand":
			if Gear.is_spellbook(id):
				return "spellbook"
			if Gear.is_quiver(id):
				return "quiver"
			return "shield" if Gear.is_shield(id) else ""
		"feet": return "boots"
		"hands": return "gloves"
		"head": return "cap"
		"back": return "cloak"
		"waist": return "sash"
		"ring": return "ring"
		"neck": return "amulet"
		"wrist": return "bracelet"
		"trinket": return "trinket"
	return ""


static func _skills_in_play() -> Array:
	var out: Array = []
	for s: Dictionary in Skills.defs():
		if int(s.get("active_from", 1)) < 99:
			out.append(String(s["id"]))
	return out


# --- Names and words ---------------------------------------------------------------------------

static func encode(props: Dictionary) -> String:
	var parts: Array[String] = []
	var keys := props.keys()
	keys.sort()
	for k: String in keys:
		parts.append("%s=%s" % [k, str(props[k])])
	return ";".join(parts)


## The item's name: a unique's own name, or the plain name with a magic prefix.
static func title(plain: String, props: Dictionary) -> String:
	var n := named(String(props.get(NAME_KEY, "")))
	if not n.is_empty():
		var nm := String(n["name"])
		if nm.contains("%s"):
			for k: String in props:
				if k.begins_with("skill."):
					nm = nm % Skills.display_name(k.get_slice(".", 1))
					break
		return nm
	if props.has(MAGIC_KEY):
		var prefixes: Dictionary = data().get("prefixes", {})
		for k: String in props:
			if k == MAGIC_KEY:
				continue
			var p := String(prefixes.get(k.get_slice(".", 0), ""))
			if p != "":
				return "%s %s" % [p, plain]
		return "Magic " + plain
	return plain


const WORDS := {
	"dmg": "+%d%% damage", "spd": "+%d%% attack speed", "crit": "+%d%% critical chance", "critdmg": "+%d%% critical damage",
	"pierce": "ignores %d%% of armour", "leech": "heals %d%% of damage dealt", "poison": "poisons for %d a second", "burn": "burns for %d a second",
	"fire": "+%d%% fire damage", "splash": "%d%% of each blow to foes nearby", "slow": "slows foes nearby by %d%%", "chain": "lightning leaps to %d more foe",
	"vsbig": "+%d%% damage to bigger foes", "stunms": "stuns on hit (%d ms)", "combo": "%d%% chance of a second blow", "range": "+%d range",
	"armor": "+%d armour", "dr": "%d%% less damage taken", "shrug": "%d%% chance to shrug off a blow", "move": "+%d%% movement speed",
	"carry": "+%d stones carried", "hp": "+%d health", "hpregen": "+%d%% healing", "mp": "+%d mana", "mpregen": "+%d%% mana regeneration",
	"stam": "%d%% less tiring", "sdmg": "+%d%% spell damage", "mana": "spells cost %d%% less mana", "cast": "%d%% faster casting",
	"notice": "monsters notice you %d%% later", "xp": "+%d%% skill gain", "luck": "+%d%% luck", "phoenix": "once a day, survives a killing blow",
	"teleports": "+%d teleports a day", "rest": "home rest and comfort twice as fast", "sell": "+%d%% sell prices", "tankard": "merrier drinking, no sore heads",
	"bonusore": "%d%% chance of an extra ore", "savemat": "%d%% chance a craft uses no material", "scrollsell": "+%d%% for scrolls sold",
	"botch": "%d%% fewer botched pieces", "fewerlogs": "furniture needs %d%% fewer materials",
}


## "+5% Mining, +20% damage" for the Bag tab and the log.
static func describe(props: Dictionary) -> String:
	var parts: Array[String] = []
	for k: String in props:
		if k == NAME_KEY or k == MAGIC_KEY:
			continue
		var v := int(props[k])
		if k.begins_with("skill."):
			parts.append("+%d%% %s" % [v, Skills.display_name(k.get_slice(".", 1))])
		elif k in ["str", "dex", "int"]:
			parts.append("+%d %s" % [v, {"str": "Strength", "dex": "Dexterity", "int": "Intelligence"}[k]])
		elif WORDS.has(k):
			var w := String(WORDS[k])
			parts.append(w % v if w.contains("%d") else w)
	return ", ".join(parts)


## Unique and magic items are worth more than plain ones; uniques far more.
static func value_multiplier(props: Dictionary) -> float:
	if props.is_empty():
		return 1.0
	var m := 4.0 if is_unique_props(props) else 1.6
	for k: String in props:
		if k != NAME_KEY and k != MAGIC_KEY:
			m += float(data().get("value_per_bonus_point", 0.15)) * minf(float(props[k]), 60.0) * (1.0 if is_unique_props(props) else 0.5)
	return m
