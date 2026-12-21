class_name Archetypes
extends RefCounted
## Character archetypes (data/archetypes.json): Explorer, Fighter, Mage, Lumberjack, Fisherman,
## Miner, Carpenter, Blacksmith, Tailor, or Custom (pick 3 skills, split 50 points).
## Each sets starting stats, skills (always 50 points in all), gear, tools, gold and
## activity sliders. Gathering and fighting skills always come with their tool or weapon.

const DATA_PATH := "res://data/archetypes.json"
const CUSTOM := "custom"

static var _data: Dictionary = {}


static func data() -> Dictionary:
	if _data.is_empty():
		_data = GameData.load_json(DATA_PATH)
	return _data


static func all() -> Array:
	return data().get("archetypes", [])


static func get_def(id: String) -> Dictionary:
	for a: Dictionary in all():
		if a["id"] == id:
			return a
	return {}


static func default_id() -> String:
	return String(data().get("default", "explorer"))


static func skill_total() -> int:
	return int(data().get("skill_total", 50))


static func custom_rules() -> Dictionary:
	return data().get("custom", {})


## Every skill a custom character may pick: all the skills in play (not the ones still to come).
static func custom_choices() -> Array:
	var out: Array = []
	for s: Dictionary in Skills.defs():
		if int(s.get("active_from", 1)) < 99:
			out.append(String(s["id"]))
	return out


## True if `skills` is a valid custom pick: the right number of skills from the
## allowed list, in steps, adding up to the class total.
static func valid_custom(skills: Dictionary) -> bool:
	var rules := custom_rules()
	var choices: Array = custom_choices()
	if skills.size() != int(rules.get("skills_count", 3)):
		return false
	var total := 0
	for s: String in skills:
		var v := int(skills[s])
		if not choices.has(s) or v <= 0 or v > int(rules.get("max_each", 50)) or v % int(rules.get("step", 5)) != 0:
			return false
		total += v
	return total == skill_total()


## A custom class built from three chosen skills: their items, and sliders to suit.
static func custom_def(skills: Dictionary) -> Dictionary:
	var item_map: Dictionary = data().get("skill_items", {})
	var slider_map: Dictionary = data().get("skill_sliders", {})
	var weapons: Array[String] = []
	var armor := ""  # (the traveller's clothes are everyone's; a robe or leather comes with a skill)
	var legs := ""  # (armour for the legs; else the traveller's)
	var offhand := ""
	var items := {}
	var pri := {"explore": 40, "gather": 0, "mining": 50, "lumberjacking": 50, "fishing": 0, "foraging": 0, "farming": 25, "cooking": 15, "combat": 20, "craft": 0, "smithing": 0, "woodworking": 0, "tailoring": 0, "scribing": 0, "build": 0}
	var order := skills.keys()
	order.sort_custom(func(a: String, b: String) -> bool: return int(skills[a]) > int(skills[b]))  # main skill first
	for s: String in order:
		var gear: Dictionary = item_map.get(s, {})
		if gear.has("weapon") and not weapons.has(String(gear["weapon"])):
			weapons.append(String(gear["weapon"]))
		if gear.has("armor"):
			armor = String(gear["armor"])
		if gear.has("legs"):
			legs = String(gear["legs"])
		if gear.has("offhand") and offhand == "":
			offhand = String(gear["offhand"])
		var its: Dictionary = gear.get("items", {})
		for it: String in its:
			items[it] = maxi(int(items.get(it, 0)), int(its[it]))
		var sl: Dictionary = slider_map.get(s, {})
		for k: String in sl:
			pri[k] = maxi(int(pri.get(k, 0)), int(sl[k]))
	if pri["gather"] > 0 and not (skills.has("mining") or skills.has("blacksmithing") or skills.has("masonry")):
		pri["mining"] = 0
	if pri["gather"] > 0 and not (skills.has("lumberjacking") or skills.has("carpentry")):
		pri["lumberjacking"] = 0
	# The first weapon is wielded; any others ride in the bag.
	var weapon := weapons[0] if not weapons.is_empty() else "dagger:iron_ore"
	for i in range(1, weapons.size()):
		items[weapons[i]] = 1
	if Gear.needs_quiver(weapon) and not Gear.is_quiver(offhand):
		if offhand != "":
			items[offhand] = 1
		offhand = "quiver:leather"  # a bow needs a quiver
	elif Gear.is_spellbook(offhand) and weapon != "":
		items[weapon] = 1  # a spellbook is never held with a weapon: it rides in the bag
		weapon = ""
	elif Gear.is_two_handed(weapon) and offhand != "":
		items[weapon] = 1  # the off hand comes first: a two-handed weapon rides in the bag
		weapon = ""
	return {"id": CUSTOM, "name": "Custom", "text": "Your own mix of skills.", "skills": skills.duplicate(),
		"weapon": weapon, "offhand": offhand, "armor": armor, "legs": legs, "items": items, "gold": int(custom_rules().get("gold", 20)),
		"priorities": pri, "stats": Attributes.defaults()}


## The class definition for a creation spec {archetype, skills (custom only)}.
static func resolve(spec: Dictionary) -> Dictionary:
	var id := String(spec.get("archetype", default_id()))
	if id == CUSTOM:
		return custom_def(spec.get("skills", {}))
	var a := get_def(id)
	return a if not a.is_empty() else get_def(default_id())


## Hero config for setup(): the base hero.json plus the class's sliders, kit and gold.
static func hero_config(base_cfg: Dictionary, def: Dictionary) -> Dictionary:
	var cfg := base_cfg.duplicate(true)
	if def.is_empty():
		return cfg
	var pri: Dictionary = (cfg.get("priorities", {}) as Dictionary).duplicate()
	pri.merge(def.get("priorities", {}), true)
	cfg["priorities"] = pri
	cfg["starting_items"] = (def.get("items", {}) as Dictionary).duplicate()
	cfg["starting_gold"] = int(def.get("gold", 0))
	return cfg


## After setup: gear, starting skills, stats and name (stats may be the player's tweak).
static func apply(hero: Hero, def: Dictionary, stats: Dictionary = {}, hero_name: String = "") -> void:
	if def.is_empty():
		return
	hero.archetype = String(def["id"])
	hero.equipment["weapon"] = String(def.get("weapon", hero.equipment.get("weapon", "")))
	if String(def.get("armor", "")) != "":
		hero.equipment["chest"] = String(def["armor"])  # body armour takes the chest slot; the traveller's shirt is gone
	if String(def.get("legs", "")) != "":
		hero.equipment["legs"] = String(def["legs"])
	if String(def.get("offhand", "")) != "":
		hero.equipment["offhand"] = String(def["offhand"])
	hero.hands_rule()
	if Gear.needs_quiver(String(hero.equipment.get("weapon", ""))) and not Gear.is_quiver(String(hero.equipment.get("offhand", ""))):
		hero.equipment["offhand"] = "quiver:leather"  # a bow needs a quiver
	var skills: Dictionary = def.get("skills", {})
	for s: String in skills:
		hero.skills.values[s] = Skills.start() + float(skills[s])  # a class's points come on top of the start
	hero.set_attributes(stats if not stats.is_empty() else def.get("stats", Attributes.defaults()))
	if hero_name.strip_edges() != "":
		hero.hero_name = hero_name.strip_edges().left(20)
	hero._apply_gear_bonuses()
	hero._refresh_look()
	hero.hp = hero.max_hp


## What a class of this definition wears at the start (for the creation preview): its body armour
## (else the traveller's shirt) with the traveller's legs and boots every hero starts in (data/gear.json "starting").
static func look_equipment(def: Dictionary) -> Dictionary:
	var start: Dictionary = Gear.data().get("starting", {})
	var eq := {"chest": String(def.get("armor", start.get("chest", "")))}
	for slot: String in ["legs", "feet"]:
		eq[slot] = String(def.get(slot, start.get(slot, "")))
	return eq


## What a class starts with, for the creation screen.
static func kit_text(def: Dictionary) -> String:
	var parts: Array[String] = []
	if String(def.get("weapon", "")) != "":
		parts.append(Gear.name_of(String(def["weapon"])) + " (wielded)")
	if String(def.get("offhand", "")) != "":
		parts.append(Gear.name_of(String(def["offhand"])) + (" (spellbook)" if Gear.is_spellbook(String(def["offhand"])) else " (off hand)"))
	if String(def.get("armor", "")) != "":
		parts.append(Gear.name_of(String(def["armor"])))
	parts.append("traveller's clothes and boots")
	var items: Dictionary = def.get("items", {})
	for it: String in items:
		parts.append(("%d %s" % [int(items[it]), Inventory.item_name(it)]) if int(items[it]) > 1 else Inventory.item_name(it))
	parts.append("15 bandages")
	parts.append("%d gold" % int(def.get("gold", 0)))
	return ", ".join(parts)


static func skills_text(def: Dictionary) -> String:
	var skills: Dictionary = def.get("skills", {})
	var parts: Array[String] = []
	for s: String in skills:
		parts.append("%s %d%%" % [Skills.display_name(s), int(skills[s])])
	return ", ".join(parts)


static func display_name(id: String) -> String:
	if id == CUSTOM:
		return "Custom"
	return String(get_def(id).get("name", id.capitalize()))
