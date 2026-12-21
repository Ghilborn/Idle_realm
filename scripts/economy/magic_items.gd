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
const UNIQUE_COLOR := Color("c58cff")  # purple, and they glow
const MAGIC_COLOR := Color("6fa8ff")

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


## An item's colour for its name and outline: green uncommon, blue magic, yellow rare, purple unique.
static func color_for(props: Dictionary) -> Color:
	if is_unique_props(props):
		return UNIQUE_COLOR
	return Color(String(tier_def(tier_of(props)).get("color", "6fa8ff")))


## 1 uncommon, 2 magic, 3 rare (0 for plain or unique items).
static func tier_of(props: Dictionary) -> int:
	return int(props.get(MAGIC_KEY, 0)) if not is_unique_props(props) else 0


## "Uncommon", "Magic", "Rare", "Unique" or "".
static func tier_name(props: Dictionary) -> String:
	if is_unique_props(props):
		return "Unique"
	return String(tier_def(tier_of(props)).get("name", "")) if tier_of(props) > 0 else ""


# --- Drop chances ------------------------------------------------------------------------------

## Chance of a unique (`tier` "unique") or magic item from a kill, chest or quest ("kill",
## "chest", "quest"); `rarity` scales quest odds (2 = uncommon), `luck` is the hero's luck %.
static func chance(tier: String, source: String, boss: bool = false, rarity: int = 2, luck: float = 0.0) -> float:
	var d: Dictionary = (data().get("drops", {}) as Dictionary).get(tier, {})
	var c := float(d.get(source, 0.0))
	if source == "quest":
		c *= float((data()["drops"].get("quest_rarity", {}) as Dictionary).get(str(rarity), 1.0))
	if boss and d.has("boss_" + source):
		c = float(d["boss_" + source])
	elif boss:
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

## A random coloured item from `source` ("kill", "chest", "quest", "boss"): which tier by
## data tier_odds, then a common piece of gear with that tier's bonuses.
static func roll_magic(rng: RandomNumberGenerator, source: String = "kill") -> String:
	var odds: Array = (data().get("tier_odds", {}) as Dictionary).get(source, [0.7, 0.25, 0.05])
	var tier := 1
	var t := rng.randf()
	for i in odds.size():
		t -= float(odds[i])
		if t <= 0.0:
			tier = i + 1
			break
	return make_magic(_pick_base(rng), rng, tier)


static func _pick_base(rng: RandomNumberGenerator) -> String:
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
	return base


static func tier_def(tier: int) -> Dictionary:
	return (data().get("tiers", {}) as Dictionary).get(str(tier), {"name": "Magic", "color": "6fa8ff", "stats": 1, "scale": 1.0})


## A coloured version of a plain gear id: `tier` 1 uncommon (green, one low stat), 2 magic (blue,
## two mid stats, now and then a rarer one), 3 rare (yellow, three high stats, rarer ones more
## often). Every stat suits the item (a bow never gets spell damage).
static func make_magic(base_id: String, rng: RandomNumberGenerator, tier: int = 1) -> String:
	var pool_name := pool_of(base_id)
	var pool: Dictionary = (data().get("magic_pools", {}) as Dictionary).get(pool_name, {})
	var td := tier_def(tier)
	var scale := float(td.get("scale", 1.0))
	var props := {MAGIC_KEY: tier}
	if pool.is_empty():
		return base_id
	# The choices: the pool's stats (scaled to the tier), plus this tier's rarer specials.
	var choices: Array = []  # [key, [min, max], weight, scaled]
	for k: String in pool:
		choices.append([k, pool[k], 1.0, true])
	var specials: Dictionary = data().get("magic_specials", {})
	for k: String in specials:
		var sp: Dictionary = specials[k]
		if tier >= int(sp.get("tier", 2)) and (sp.get("pools", []) as Array).has(pool_name):
			choices.append([k, sp["range"], float(sp.get("weight", 0.3)), false])
	for i in mini(int(td.get("stats", 1)), choices.size()):
		var total := 0.0
		for c: Array in choices:
			total += float(c[2])
		var x := rng.randf() * total
		var pick: Array = choices[0]
		for c: Array in choices:
			x -= float(c[2])
			if x <= 0.0:
				pick = c
				break
		choices.erase(pick)
		var k: String = pick[0]
		var r: Array = pick[1]
		var lo := float(r[0]) * (scale if pick[3] else 1.0)
		var hi := float(r[1]) * (scale if pick[3] else 1.0)
		var key := k
		if k == "skill.weapon":
			key = "skill." + String(Combat.weapon(Gear.weapon_base(base_id)).get("skill", "swordsmanship"))
		elif k == "skill.any":
			var skills := _skills_in_play()
			key = "skill." + String(skills[rng.randi_range(0, skills.size() - 1)])
		props[key] = int(props.get(key, 0)) + maxi(1, roundi(rng.randf_range(lo, hi)))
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
			if Gear.needs_quiver(id):
				return "bow"
			if String(Combat.weapon(base).get("skill", "")) == "magery":
				return "spellbook"
			return "melee"
		"chest":
			if Gear.base_def(base).get("armor", 0.0) <= 0.0:
				return ""  # (a plain shirt or blouse takes no magic)
			return "robe" if base == "outfit_mage_chest" else "armor"
		"offhand":
			if Gear.is_spellbook(id):
				return "spellbook"
			if Gear.is_quiver(id):
				return "quiver"
			return "shield" if Gear.is_shield(id) else ""
		"legs": return "armor"
		"feet": return "boots"
		"hands": return "gloves"
		"head": return "cap"
		"back": return "cloak"
		"waist": return "sash"
		"ring": return "ring"
		"trinket": return base if base in ["amulet", "bracelet"] else "trinket"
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
		# The first stat gives a prefix ("Keen"); a blue or yellow item's next one a suffix ("of Haste").
		var prefixes: Dictionary = data().get("prefixes", {})
		var suffixes: Dictionary = data().get("suffixes", {})
		var keys: Array = props.keys().filter(func(k: String) -> bool: return k != MAGIC_KEY)
		keys.sort()
		var pre := String(prefixes.get(String(keys[0]).get_slice(".", 0), "")) if not keys.is_empty() else ""
		var suf := ""
		if tier_of(props) >= 2 and keys.size() >= 2:
			suf = String(suffixes.get(String(keys[1]).get_slice(".", 0), ""))
		var out := plain if pre == "" else "%s %s" % [pre, plain]
		return out if suf == "" else "%s %s" % [out, suf]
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
	"manaabsorb": "absorbs %d%% of damage as mana", "multishot": "bows shoot %d extra arrow", "manaleech": "%d%% of damage dealt returns as mana",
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
	var m: float = 4.0 if is_unique_props(props) else float([1.0, 1.3, 1.8, 2.8][clampi(tier_of(props), 0, 3)])
	for k: String in props:
		if k != NAME_KEY and k != MAGIC_KEY:
			m += float(data().get("value_per_bonus_point", 0.15)) * minf(float(props[k]), 60.0) * (1.0 if is_unique_props(props) else 0.5)
	return m
