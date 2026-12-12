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


static var _units_of: Dictionary = {}


## The materials' worth in a piece of gear: units used x the worth of one unit (an ingot
## for metal), x the crafting markup. Makes crafted goods worth more than what went in.
static func material_worth(base: String, material: String) -> float:
	if _units_of.is_empty():
		for r: Dictionary in recipes():
			_units_of[r["output"]] = int(r["units"])
	var units := int(_units_of.get(base, 0))
	if units == 0:
		return 0.0
	var unit_id := ingot_of(material)
	if unit_id == "":
		unit_id = material
	return units * float(Inventory.item_def(unit_id).get("value", 0)) * float(data().get("material_markup", 1.5))


## Rolls a crafted piece's quality from the skill: "low" (Crude), "" (standard) or "high"
## (Exceptional). Standard work needs some skill, exceptional work a lot; above those
## levels it's a matter of odds that improve with practice (data/recipes.json "quality").
static func roll_quality(skill: float, rng: RandomNumberGenerator) -> String:
	var o := _odds(skill)
	var low := o[0]
	var high := o[1]
	var x := rng.randf()
	if x < high:
		return "high"
	if x < high + low:
		return "low"
	return ""


## Odds of each quality at a skill (for the Skills tab): {low, standard, high}.
static func quality_odds(skill: float) -> Dictionary:
	var o := _odds(skill)
	return {"low": o[0], "standard": 1.0 - o[0] - o[1], "high": o[1]}


## [chance of Crude, chance of Exceptional] at a skill.
static func _odds(skill: float) -> Array[float]:
	var q: Dictionary = data().get("quality", {})
	var mid := float(q.get("standard_from", 20))
	var top := float(q.get("exceptional_from", 50))
	if skill < mid:
		return [1.0, 0.0]
	var high := 0.0
	if skill >= top:
		high = clampf((skill - top) / float(q.get("exceptional_span", 100)), 0.03, float(q.get("exceptional_max", 0.5)))
	var until := float(q.get("crude_until", 60))
	var low := clampf((until - skill) / (until - mid) * 0.7, 0.0, 0.7)
	return [low, high]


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
## Owner 2026-12-08: an 80% chance to fail at 0 skill, falling evenly to 5% at 100 (data/recipes.json
## "fail_chance"). Recipe and material difficulty only decide what the hero is ready to try (`ready_for`).
static func chance(hero: Hero, recipe: Dictionary, material: String) -> float:
	var fc: Dictionary = data().get("fail_chance", {"at_zero": 0.8, "at_hundred": 0.05})
	var t := clampf(hero.skills.value(recipe["skill"]) / 100.0, 0.0, 1.0)
	var c := 1.0 - lerpf(float(fc.get("at_zero", 0.8)), float(fc.get("at_hundred", 0.05)), t)
	if recipe["skill"] == "tailoring" and hero.mod("botch") > 0.0:
		c = 1.0 - (1.0 - c) * maxf(0.0, 1.0 - hero.mod("botch") / 100.0)  # a Seamstress's Thimble
	return c


## Is the recipe (in this material) within reach of the hero's skill? Hard work waits until the
## skill is close to its difficulty.
static func ready_for(hero: Hero, recipe: Dictionary, material: String) -> bool:
	var difficulty := float(recipe["difficulty"]) + float(Gear.material_def(material).get("difficulty", 0))
	return hero.skills.value(recipe["skill"]) + float(data().get("reach", 25.0)) >= difficulty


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
	var wanted := Quests.wanted_craft(hero)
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
			if not ready_for(hero, r, material):
				continue
			var score := float(r["difficulty"]) + (float(mat["power"]) * 100.0 if artisan else float(hero.bag.items[id]) * 0.1)
			if String(r["output"]) == wanted:
				score += 1000.0  # what a craft quest asks for comes first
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
	for st in STATIONS:
		if not out.has(st) and not choose(hero, st).is_empty() and has_station(hero, st):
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
## Owner 2026-12-08: a 90% chance to fail at 0 Mining, falling evenly to 5% at 100 (recipes.json
## "smelt_fail_chance"), whatever the ore.
static func smelt_chance(hero: Hero, _ore: String) -> float:
	var fc: Dictionary = data().get("smelt_fail_chance", {"at_zero": 0.9, "at_hundred": 0.05})
	var t := clampf(hero.skills.value("mining") / 100.0, 0.0, 1.0)
	return 1.0 - lerpf(float(fc.get("at_zero", 0.9)), float(fc.get("at_hundred", 0.05)), t)


## Smelts the bag's ore into ingots at a forge, one ore per ingot; a failed melt loses
## that ore. Trains Mining. Returns {made: {ingot: n}, lost: {ore: n}} and records it in
## the hero's ledger.
## Smelts a single ore (the first kind there is to smelt): {ore, ingot, ok}, or {} when there is none.
static func smelt_one(hero: Hero) -> Dictionary:
	var reserved := Housing.materials_wanted(hero)
	for ore: String in hero.bag.items.keys():
		var ingot := ingot_of(ore)
		if ingot == "" or int(hero.bag.items[ore]) - int(reserved.get(ore, 0)) <= 0:
			continue
		var ok := hero.rng().randf() < smelt_chance(hero, ore)
		hero.bag.remove(ore, 1)
		if ok:
			hero.bag.add(ingot, 1)
			hero.note("smelted", Inventory.item_name(ingot), 1)
			hero.stats["ingots_smelted"] = int(hero.stats.get("ingots_smelted", 0)) + 1
		else:
			hero.note("smelt_lost", Inventory.item_name(ore), 1)
		hero.skills.use("mining", SMELT_SECONDS, hero.rng())
		return {"ore": ore, "ingot": ingot, "ok": ok}
	return {}


## The feed line for one melt ({ore, ingot, ok} from smelt_one).
static func smelt_line(melt: Dictionary) -> String:
	if not bool(melt["ok"]):
		return "You burn up the ore and fail to produce any usable metal."
	var ingot := Inventory.item_name(String(melt["ingot"]))
	return "You smelt the %s successfully and create %s %s." % [Inventory.item_name(String(melt["ore"])), "an" if "aeiou".contains(ingot.left(1).to_lower()) else "a", ingot]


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
	return String({"blacksmithing": "forged", "carpentry": "carved", "tailoring": "sewed", "scribing": "scribed", "bowcraft": "fletched"}.get(skill, "made"))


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
	var is_item := bool(r.get("item", false))  # a plain item (a scroll), not a piece of gear
	var count := int(r.get("count", 1))  # arrows come in bundles
	var grade := "" if special == "carry" or count > 1 else roll_quality(hero.skills.value(r["skill"]), hero.rng())
	var out_name := "Backpack" if special == "carry" else (Inventory.item_name(item_id(r["output"], grade)) if is_item else Gear.name_of(Gear.make(r["output"], material, grade)))
	hero.skills.use(r["skill"], float(r["seconds"]), hero.rng())
	if hero.rng().randf() >= chance(hero, r, material):
		hero.bag.remove(used, maxi(1, roundi(units * 0.5)))  # a failure destroys half the material
		out_name = Inventory.item_name(String(r["output"])) if is_item else Gear.name_of(Gear.make(r["output"], material))
		hero.note("botched", out_name, 1)
		return {"ok": false, "item": "", "name": out_name, "skill": r["skill"], "text": "failed a %s" % out_name}
	if not (r["skill"] == "blacksmithing" and hero.rng().randf() < hero.mod("savemat") / 100.0):
		hero.bag.remove(used, units)  # (a Smith's Apron sometimes saves the material)
	hero.note("made", out_name, count, 0, verb(r["skill"]))
	if special == "carry":
		hero.stats["backpacks"] = int(hero.stats.get("backpacks", 0)) + 1
		hero._apply_bonuses()
		return {"ok": true, "item": "", "name": out_name, "skill": r["skill"], "text": "a backpack (+%d bag)" % int(r.get("amount", 15))}
	var item := item_id(r["output"], grade) if is_item else Gear.make(r["output"], material, grade)
	hero.bag.add(item, count)
	hero.stats["items_crafted"] = int(hero.stats.get("items_crafted", 0)) + 1
	hero.life.on_crafted()
	if is_item:
		return {"ok": true, "item": item, "name": out_name, "skill": r["skill"], "text": ("%d %s" % [count, Ledger.plural(out_name).to_lower()]) if count > 1 else "a %s" % out_name}
	if Economy.upgrade_gain(hero, item) > 0.05:
		hero.equip(item)
		hero.note("equipped", out_name, 1)
	return {"ok": true, "item": item, "name": out_name, "skill": r["skill"], "text": "a %s" % out_name}


## Seconds to make one piece of `recipe` (its own seconds, x craft_time_mult).
static func piece_seconds(recipe: Dictionary) -> float:
	return float(recipe.get("seconds", data().get("craft_seconds", 3.0))) * float(data().get("craft_time_mult", 1.0))


## What a piece being made is and what it uses, for the status line: "Making a Copper Sword · 7 Copper Ingots".
static func piece_text(pick: Dictionary) -> String:
	if pick.is_empty():
		return "Crafting…"
	var r: Dictionary = pick["recipe"]
	var is_item := bool(r.get("item", false))
	var out_name := "Backpack" if String(r.get("special", "")) == "carry" else (Inventory.item_name(String(r["output"])) if is_item else Gear.name_of(Gear.make(r["output"], pick["material"])))
	var n := int(r["units"])
	var used := Inventory.item_name(String(pick["item"]))
	var doing := String({"blacksmithing": "Forging", "carpentry": "Carving", "tailoring": "Sewing", "scribing": "Scribing", "bowcraft": "Fletching"}.get(String(r["skill"]), "Making"))
	return "%s a %s · uses %d %s" % [doing, out_name, n, Ledger.plural(used) if n != 1 else used]


## Seconds a workshop visit will take (smelting, plus up to max_crafts_per_visit crafts).
static func session_seconds(hero: Hero, station: String) -> float:
	var t := 0.0
	if station == "blacksmith":
		t += minf(30.0, SMELT_SECONDS * ore_to_smelt(hero))
	var pick := choose(hero, station)
	if pick.is_empty():
		return t
	return t + piece_seconds(pick["recipe"]) * mini(int(data().get("max_crafts_per_visit", 6)),
		int(hero.bag.items.get(pick["item"], 0)) / int(pick["recipe"]["units"]))


# --- Crafting as a job (the Craft slider) ---------------------------------------------

const STATIONS: Array[String] = ["blacksmith", "carpenter", "bowyer", "tailor", "mages_guild"]
const FAMILIES := {"blacksmith": ["metal"], "carpenter": ["wood"], "bowyer": ["wood", "leather"], "tailor": ["cloth", "leather"], "mages_guild": ["paper"]}
## The crafting skill and the Craft sub-slider (priority) of each workshop.
const STATION_SKILL := {"blacksmith": "blacksmithing", "carpenter": "carpentry", "bowyer": "bowcraft", "tailor": "tailoring", "mages_guild": "scribing"}
const STATION_SLIDER := {"blacksmith": "smithing", "carpenter": "woodworking", "bowyer": "woodworking", "tailor": "tailoring", "mages_guild": "scribing"}


## Units the hero could work at a station from bag and bank (ore counts: it smelts).
static func material_units(hero: Hero, station: String) -> int:
	var n := 0
	for store: Inventory in [hero.bag, hero.bank]:
		for id: String in store.items:
			if _station_material(id, station):
				n += int(store.items[id])
	return n


static func _station_material(id: String, station: String) -> bool:
	if station == "blacksmith" and ingot_of(id) != "":
		return true  # ore: smelted first
	var material := craft_material(id)
	if material == "":
		return false
	return String(Gear.material_def(material).get("family", "")) in (FAMILIES[station] as Array)


## Cheapest material this station's shop sells (ingots at the Blacksmith...), or "".
static func buyable_material(station: String) -> String:
	var best := ""
	var best_price := INF
	for id: String in Economy.shop(station).get("sells", []):
		if Gear.is_gear(id) or not _station_material(id, station) or ingot_of(id) != "":
			continue
		var v := float(Inventory.item_def(id).get("value", 0))
		if v > 0.0 and v < best_price:
			best_price = v
			best = id
	return best


## Smallest (or with `largest`, biggest) recipe at a station the hero has a fair
## chance at: units needed.
static func _min_units(hero: Hero, station: String, largest: bool = false) -> int:
	var units := 0 if largest else 999
	for r: Dictionary in recipes():
		var plain := String({"metal": "copper_ore", "wood": "logs", "paper": "parchment"}.get(r["family"], r["family"]))  # the easiest material
		if r["station"] == station and r.get("special", "") == "" and chance(hero, r, plain) >= 0.3:
			units = maxi(units, int(r["units"])) if largest else mini(units, int(r["units"]))
	return units


## True when the workshop has a crafting table to stand at (owner 2026-12-10: nothing is made unless the
## hero is at the trade's own station; a workshop without one is only a shop).
static func has_station(hero: Hero, station: String) -> bool:
	var b := hero.service_building(station)
	return not b.is_empty() and not Hero.station_stand(b).is_empty()


## Could the hero do a crafting session at `station` now (materials in bag or bank, or
## gold to buy them)?
static func can_work(hero: Hero, station: String) -> bool:
	if station == "blacksmith" and not hero.has_tool("smithing"):
		return false  # no forging without a smith hammer
	if not has_station(hero, station):
		return false
	var need := _min_units(hero, station)
	if need >= 999:
		return false
	var have := material_units(hero, station)
	var gatherer := prefers_gathering(hero, station)
	if have >= need:
		if hero.orders != null and hero.orders.career_task == "craft":
			return true  # the craft task: to the workshop with whatever there is
		# Gatherers bring in a good load before heading for the workshop.
		return not gatherer or have >= need * int(data().get("buy_crafts", 4)) or hero.bag.fill_fraction() > 0.7
	if gatherer:
		return false  # off to dig or chop for it instead
	var buy := buyable_material(station)
	return buy != "" and _material_budget(hero) >= Economy.buy_price(hero, buy) * need


## The station for a crafting session: where the hero is most skilled, among those with
## work to do. "" if none.
static func best_station(hero: Hero) -> String:
	var best := ""
	var best_score := 0.0
	for st in STATIONS:
		# The Craft sub-sliders say how much the player wants each kind of work; skill
		# breaks ties in favour of what the hero is already good at.
		var wish := float(hero.priorities.get(STATION_SLIDER[st], 50.0))
		if wish <= 0.0:
			continue
		var score := wish * (1.0 + hero.skills.value(STATION_SKILL[st]) / 200.0)
		if score > best_score and can_work(hero, st):
			best_score = score
			best = st
	return best


## Gets the materials for a session into the bag: everything of the station's kind
## from the bank (as much as the bag takes), then, if still short, buys some from the
## shop with the gold the hero is willing to spend.
static func gather_materials(hero: Hero, station: String) -> void:
	for id: String in hero.bank.items.keys():
		if not _station_material(id, station):
			continue
		var room := int(floor((hero.bag.capacity - hero.bag.weight()) / maxf(0.1, float(Inventory.item_def(id).get("weight", 1)))))
		var n := mini(int(hero.bank.items[id]), room)
		if n > 0:
			hero.bank.remove(id, n)
			hero.bag.add(id, n)
			hero.note("fetched", Inventory.item_name(id), n)
	if station == "blacksmith" and ore_to_smelt(hero) > 0:
		return  # ore first; smelting makes ingots
	if not choose(hero, station).is_empty():
		return
	var buy := buyable_material(station)
	if buy == "" or prefers_gathering(hero, station) or (hero.orders != null and hero.orders.gather_own):
		return  # (ordered to gather their own: never bought)
	var price := Economy.buy_price(hero, buy)
	var want := _min_units(hero, station, true) * int(data().get("buy_crafts", 4))  # enough for a few of the best pieces
	var n := mini(want, _material_budget(hero) / maxi(1, price))
	n = mini(n, int(floor((hero.bag.capacity - hero.bag.weight()) / maxf(0.1, float(Inventory.item_def(buy).get("weight", 1))))))
	if n >= _min_units(hero, station) and Economy.pay(hero, n * price):
		hero.bag.add(buy, n)
		hero.note("bought", Inventory.item_name(buy), n, n * price)
		hero.say("life", {"text": "%s bought %d %s for %d gold at the %s, to work at the table." % [hero.hero_name, n, Inventory.item_name(buy), n * price, hero._building_label(station).to_lower()]})


## The gathering skill that supplies a station ("" for the Tailor: cloth and leather
## are only bought or looted).
static func supply_skill(station: String) -> String:
	return String({"blacksmith": "mining", "carpenter": "lumberjacking"}.get(station, ""))


## Short of materials: would this hero rather gather them than buy them? Thrifty
## heroes, the hard up and good miners / lumberjacks go and get their own; Spendthrifts
## with gold to spare buy. Needs the tool (or the means to buy one).
static func prefers_gathering(hero: Hero, station: String) -> bool:
	var skill := supply_skill(station)
	if skill == "":
		return false
	if hero.orders != null and hero.orders.gather_own:
		return true
	if hero.orders != null and hero.orders.career_task != "":
		return true  # a career task: gather what runs short, never buy
	var has_tool := hero.has_tool(skill)
	if not has_tool and not Economy.can_buy_tool(hero):
		return false
	var buy := buyable_material(station)
	var need := _min_units(hero, station) * int(data().get("buy_crafts", 4))
	var afford := 0.0
	if buy != "":
		afford = clampf(float(_material_budget(hero)) / maxf(1.0, float(Economy.buy_price(hero, buy) * need)), 0.0, 1.5)
	var buy_pull := afford * hero.personality.k("spend_willingness")
	var gather_pull := (1.0 if has_tool else 0.6) * (0.5 + hero.skills.value(skill) / 100.0) * float(data().get("gather_preference", 0.8))
	return gather_pull >= buy_pull


## Id of a crafted plain item: "scroll_fire" or, for Crude \/ Exceptional work,
## "scroll_fire:q=high".
static func item_id(base: String, grade: String) -> String:
	return "%s:q=%s" % [base, grade] if Gear.QUALITY.has(grade) else base


## Gold the hero will put into bought materials. Nothing while saving up for a house: the
## deed comes first (crafting from gathered or banked materials carries on).
static func _material_budget(hero: Hero) -> int:
	if hero.life != null and hero.life.autonomy and hero.life.saving_hard():
		return 0
	return Economy.spend_budget(hero)
