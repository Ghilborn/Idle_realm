class_name Crafting
extends RefCounted
## Crafting at town workshops (data/recipes.json): Blacksmithing (ingots -> metal weapons
## and armour), Carpentry (logs -> staves and bows), Tailoring (cloth/leather -> armour,
## bags). The material sets the result's strength; rarer materials are harder to work.
##
## Ore can't be worked directly: like UO, it is first smelted into ingots at a forge
## (the town Blacksmith or a forge at home), using the Mining skill. Gear made from an
## ingot carries its metal's material id (an Iron Longsword is "longsword:iron_ore").

const DATA_PATH := "res://data/recipes.json"
const SMELT_SECONDS := 0.5  # per ore, for the visit's length and Mining practice

static var _data: Dictionary = {}
static var _ingot_for_ore: Dictionary = {}


static func data() -> Dictionary:
	if _data.is_empty():
		_data = GameData.load_json(DATA_PATH)
	return _data


static func recipes() -> Array:
	return data().get("recipes", [])


## The metal an ingot is made of ("iron_ingot" -> "iron_ore"), or "".
static func metal_of(id: String) -> String:
	return String(Inventory.item_def(id).get("metal", ""))


## The ingot an ore smelts into ("iron_ore" -> "iron_ingot"), or "" if it isn't ore.
static func ingot_of(ore: String) -> String:
	if _ingot_for_ore.is_empty():
		for it: Dictionary in GameData.load_json("res://data/items.json").get("items", []):
			if it.has("metal"):
				_ingot_for_ore[it["metal"]] = it["id"]
	return String(_ingot_for_ore.get(ore, ""))


## Material id a bag item gives a crafted piece: an ingot gives its metal, logs / cloth /
## leather give themselves; raw ore (and anything else) gives "" (it can't be worked).
static func craft_material(id: String) -> String:
	var metal := metal_of(id)
	if metal != "":
		return metal
	var mat := Gear.material_def(id)
	if mat.is_empty() or mat["family"] == "metal":
		return ""
	return id


## Success chance of a recipe in a material at the hero's skill.
static func chance(hero: Hero, recipe: Dictionary, material: String) -> float:
	var difficulty := float(recipe["difficulty"]) + float(Gear.material_def(material).get("difficulty", 0))
	return clampf(0.5 + (hero.skills.value(recipe["skill"]) - difficulty) / 50.0, 0.05, 0.98)


## True if the player wants crafting at all (the Craft slider), weighted by personality.
static func wants_to_craft(hero: Hero) -> bool:
	return float(hero.priorities.get("craft", 0.0)) * hero.personality.bias("craft") >= 10.0


## The best thing to make at a workshop with what's in the bag: {recipe, material, item}
## or {}. `item` is what gets used up (an ingot, logs...), `material` what the result is
## made of. Prefers the hardest recipe the hero has a fair chance at; Artisans use their
## finest material, everyone else their most plentiful one.
static func choose(hero: Hero, station: String) -> Dictionary:
	var best := {}
	var best_score := -INF
	var artisan := hero.personality.has_trait("artisan")
	var reserved := Housing.materials_wanted(hero)
	for r: Dictionary in recipes():
		if r["station"] != station:
			continue
		if r.get("special", "") == "carry" and hero.stats.get("backpacks", 0) >= 1:
			continue
		for id: String in hero.bag.items:
			var material := craft_material(id)
			if material == "":
				continue
			var mat := Gear.material_def(material)
			if mat.is_empty() or mat["family"] != r["family"] or int(hero.bag.items[id]) - int(reserved.get(id, 0)) < int(r["units"]):
				continue
			var c := chance(hero, r, material)
			if c < 0.3:
				continue
			var score := float(r["difficulty"]) + (float(mat["power"]) * 100.0 if artisan else float(hero.bag.items[id]) * 0.1)
			if score > best_score:
				best_score = score
				best = {"recipe": r, "material": material, "item": id}
	return best


## Workshops where the hero could craft (or, at the Blacksmith, smelt) something now.
static func stations_with_work(hero: Hero) -> Array[String]:
	var out: Array[String] = []
	if ore_to_smelt(hero) > 0:
		out.append("blacksmith")
	if not wants_to_craft(hero):
		return out
	for st in ["blacksmith", "carpenter", "tailor"]:
		if not out.has(st) and not choose(hero, st).is_empty():
			out.append(st)
	return out


## Materials the hero keeps back for crafting (not sold): two crafts' worth per family.
static func materials_wanted(hero: Hero) -> Dictionary:
	var out := {}
	if not wants_to_craft(hero):
		return out
	for id: String in hero.bag.items:
		var material := craft_material(id)
		if material == "":
			continue
		var mat := Gear.material_def(material)
		var most := 0
		for r: Dictionary in recipes():
			if r["family"] == mat["family"]:
				most = maxi(most, int(r["units"]))
		out[id] = most * 2
	return out


# --- Smelting -----------------------------------------------------------------------

## Ore in the bag that would be smelted (what house plans need stays as ore).
static func ore_to_smelt(hero: Hero) -> int:
	var reserved := Housing.materials_wanted(hero)
	var n := 0
	for id: String in hero.bag.items:
		if ingot_of(id) != "":
			n += maxi(0, int(hero.bag.items[id]) - int(reserved.get(id, 0)))
	return n


## Chance to smelt one ore into an ingot: Mining against the metal's difficulty.
static func smelt_chance(hero: Hero, ore: String) -> float:
	var difficulty := float(Gear.material_def(ore).get("difficulty", 0))
	return clampf(0.65 + (hero.skills.value("mining") - difficulty) / 40.0, 0.2, 0.99)


## Smelts the bag's ore into ingots at a forge, one ore per ingot; a failed melt loses
## that ore. Trains Mining. Returns {made: {ingot: n}, lost: {ore: n}} and records it in
## the hero's ledger.
static func smelt_all(hero: Hero) -> Dictionary:
	var made := {}
	var lost := {}
	var reserved := Housing.materials_wanted(hero)
	for ore: String in hero.bag.items.keys():
		var ingot := ingot_of(ore)
		if ingot == "":
			continue
		var n := int(hero.bag.items[ore]) - int(reserved.get(ore, 0))
		if n <= 0:
			continue
		var c := smelt_chance(hero, ore)
		var ok := 0
		for i in n:
			if hero.rng().randf() < c:
				ok += 1
		hero.bag.remove(ore, n)
		if ok > 0:
			hero.bag.add(ingot, ok)
			made[ingot] = ok
			hero.note("smelted", Inventory.item_name(ingot), ok)
		if n - ok > 0:
			lost[ore] = n - ok
			hero.note("smelt_lost", Inventory.item_name(ore), n - ok)
		hero.skills.use("mining", SMELT_SECONDS * n, hero.rng())
	if not made.is_empty():
		hero.stats["ingots_smelted"] = int(hero.stats.get("ingots_smelted", 0)) + _sum(made)
	return {"made": made, "lost": lost}


## "smelted 20 Copper Ore into 18 Copper Ingots (2 lost in the fire)" style text, or "".
static func smelt_text(result: Dictionary) -> String:
	var made: Dictionary = result.get("made", {})
	var lost: Dictionary = result.get("lost", {})
	var ores := {}
	for ore: String in lost:
		ores[ore] = true
	for ingot: String in made:
		ores[metal_of(ingot)] = true
	var parts: Array[String] = []
	for ore: String in ores:
		var ingot := ingot_of(ore)
		var ok := int(made.get(ingot, 0))
		var bad := int(lost.get(ore, 0))
		var t := "%s into %s" % [Ledger.count_text(ok + bad, Inventory.item_name(ore)), Ledger.count_text(ok, Inventory.item_name(ingot))]
		if bad > 0:
			t += " (%d lost in the fire)" % bad
		parts.append(t)
	return "smelted " + ", ".join(parts) if not parts.is_empty() else ""


static func _sum(d: Dictionary) -> int:
	var n := 0
	for k: String in d:
		n += int(d[k])
	return n


# --- Making things --------------------------------------------------------------------

## Verb for a crafting skill, past tense ("forged").
static func verb(skill: String) -> String:
	return String({"blacksmithing": "forged", "carpentry": "carved", "tailoring": "sewed"}.get(skill, "made"))


## Crafts one item. Returns {ok, item (gear id or ""), name, skill, text}. Trains the
## skill either way, and records the result in the hero's ledger.
static func craft_one(hero: Hero, station: String) -> Dictionary:
	var pick := choose(hero, station)
	if pick.is_empty():
		return {"ok": false, "item": "", "name": "", "skill": "", "text": ""}
	var r: Dictionary = pick["recipe"]
	var material: String = pick["material"]
	var used: String = pick["item"]
	var units := int(r["units"])
	var special := String(r.get("special", ""))
	var out_name := "Backpack" if special == "carry" else Gear.name_of(Gear.make(r["output"], material))
	hero.skills.use(r["skill"], float(r["seconds"]), hero.rng())
	if hero.rng().randf() >= chance(hero, r, material):
		hero.bag.remove(used, units / 2)
		hero.note("botched", out_name, 1)
		return {"ok": false, "item": "", "name": out_name, "skill": r["skill"], "text": "failed a %s" % out_name}
	hero.bag.remove(used, units)
	hero.note("made", out_name, 1, 0, verb(r["skill"]))
	if special == "carry":
		hero.stats["backpacks"] = int(hero.stats.get("backpacks", 0)) + 1
		hero._apply_bonuses()
		return {"ok": true, "item": "", "name": out_name, "skill": r["skill"], "text": "a backpack (+%d bag)" % int(r.get("amount", 15))}
	var item := Gear.make(r["output"], material)
	hero.bag.add(item)
	hero.stats["items_crafted"] = int(hero.stats.get("items_crafted", 0)) + 1
	if Economy.upgrade_gain(hero, item) > 0.05:
		hero.equip(item)
		hero.note("equipped", out_name, 1)
	return {"ok": true, "item": item, "name": out_name, "skill": r["skill"], "text": "a %s" % out_name}


## Seconds a workshop visit will take (smelting, plus up to max_crafts_per_visit crafts).
static func session_seconds(hero: Hero, station: String) -> float:
	var t := 0.0
	if station == "blacksmith":
		t += minf(30.0, SMELT_SECONDS * ore_to_smelt(hero))
	var pick := choose(hero, station)
	if pick.is_empty():
		return t
	return t + float(pick["recipe"]["seconds"]) * mini(int(data().get("max_crafts_per_visit", 6)),
		int(hero.bag.items.get(pick["item"], 0)) / int(pick["recipe"]["units"]))
