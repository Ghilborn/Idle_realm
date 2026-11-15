class_name Crafting
extends RefCounted
## Crafting at town workshops (data/recipes.json): Blacksmithing (ore -> metal weapons and
## armour), Carpentry (logs -> staves and bows), Tailoring (cloth/leather -> armour, bags).
## The material sets the result's strength; rarer materials are harder to work.

const DATA_PATH := "res://data/recipes.json"

static var _data: Dictionary = {}


static func data() -> Dictionary:
	if _data.is_empty():
		_data = GameData.load_json(DATA_PATH)
	return _data


static func recipes() -> Array:
	return data().get("recipes", [])


## Success chance of a recipe in a material at the hero's skill.
static func chance(hero: Hero, recipe: Dictionary, material: String) -> float:
	var difficulty := float(recipe["difficulty"]) + float(Gear.material_def(material).get("difficulty", 0))
	return clampf(0.5 + (hero.skills.value(recipe["skill"]) - difficulty) / 50.0, 0.05, 0.98)


## True if the player wants crafting at all (the Craft slider), weighted by personality.
static func wants_to_craft(hero: Hero) -> bool:
	return float(hero.priorities.get("craft", 0.0)) * hero.personality.bias("craft") >= 10.0


## The best thing to make at a workshop with what's in the bag: {recipe, material} or {}.
## Prefers the hardest recipe the hero has a fair chance at; Artisans use their finest
## material, everyone else their most plentiful one.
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
			var mat := Gear.material_def(id)
			if mat.is_empty() or mat["family"] != r["family"] or int(hero.bag.items[id]) - int(reserved.get(id, 0)) < int(r["units"]):
				continue
			var c := chance(hero, r, id)
			if c < 0.3:
				continue
			var score := float(r["difficulty"]) + (float(mat["power"]) * 100.0 if artisan else float(hero.bag.items[id]) * 0.1)
			if score > best_score:
				best_score = score
				best = {"recipe": r, "material": id}
	return best


## Workshops where the hero could craft something now.
static func stations_with_work(hero: Hero) -> Array[String]:
	var out: Array[String] = []
	if not wants_to_craft(hero):
		return out
	for st in ["blacksmith", "carpenter", "tailor"]:
		if not choose(hero, st).is_empty():
			out.append(st)
	return out


## Materials the hero keeps back for crafting (not sold): two crafts' worth per family.
static func materials_wanted(hero: Hero) -> Dictionary:
	var out := {}
	if not wants_to_craft(hero):
		return out
	for id: String in hero.bag.items:
		var mat := Gear.material_def(id)
		if mat.is_empty():
			continue
		var most := 0
		for r: Dictionary in recipes():
			if r["family"] == mat["family"]:
				most = maxi(most, int(r["units"]))
		out[id] = most * 2
	return out


## Crafts one item. Returns {ok, item (gear id or ""), text}. Trains the skill either way.
static func craft_one(hero: Hero, station: String) -> Dictionary:
	var pick := choose(hero, station)
	if pick.is_empty():
		return {"ok": false, "item": "", "text": ""}
	var r: Dictionary = pick["recipe"]
	var material: String = pick["material"]
	var units := int(r["units"])
	hero.skills.use(r["skill"], float(r["seconds"]), hero.rng())
	if hero.rng().randf() >= chance(hero, r, material):
		hero.bag.remove(material, units / 2)
		return {"ok": false, "item": "", "text": "failed a %s" % String(r["output"]).replace("_", " ")}
	hero.bag.remove(material, units)
	if r.get("special", "") == "carry":
		hero.stats["backpacks"] = int(hero.stats.get("backpacks", 0)) + 1
		hero.bag.capacity += float(r.get("amount", 15))
		return {"ok": true, "item": "", "text": "a backpack (+%d bag)" % int(r.get("amount", 15))}
	var item := Gear.make(r["output"], material)
	hero.bag.add(item)
	hero.stats["items_crafted"] = int(hero.stats.get("items_crafted", 0)) + 1
	if Economy.upgrade_gain(hero, item) > 0.05:
		hero.equip(item)
	return {"ok": true, "item": item, "text": "a %s" % Gear.name_of(item)}


## Seconds a workshop visit will take (up to max_crafts_per_visit crafts).
static func session_seconds(hero: Hero, station: String) -> float:
	var pick := choose(hero, station)
	if pick.is_empty():
		return 0.0
	return float(pick["recipe"]["seconds"]) * mini(int(data().get("max_crafts_per_visit", 6)),
		int(hero.bag.items.get(pick["material"], 0)) / int(pick["recipe"]["units"]))
