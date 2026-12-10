class_name Cooking
extends RefCounted
## Cooking and food buffs (data/cooking.json). Ingredients (fish, meat, plants, grain) are cooked at a
## hearth into dishes whose item id carries their buff; eating a dish gives a timed flat bonus to the
## max hp / stamina / mana (`Hero.meal`, drawn on the bars as the bonus segment). Pure functions so
## tests and the brain can use them.

const DATA_PATH := "res://data/cooking.json"
const STATS: Array[String] = ["hp", "stamina", "mana"]
const SKILL := "cooking"

static var _data: Dictionary = {}
static var _re: RegEx = null


static func data() -> Dictionary:
	if _data.is_empty():
		_data = GameData.load_json(DATA_PATH)
	return _data


static func recipes() -> Array:
	return data().get("recipes", [])


static func recipe(id: String) -> Dictionary:
	for r: Dictionary in recipes():
		if r["id"] == id:
			return r
	return {}


static func _f(key: String, default: float) -> float:
	return float(data().get(key, default))


# --- Ingredients ------------------------------------------------------------------------------

## The food kind of an item ("fish", "meat", "berry"...), or "" when it can't be cooked.
static func food_kind(id: String) -> String:
	if is_dish(id) or Gear.is_gear(id):
		return ""
	var over: Dictionary = data().get("kind_of_id", {})
	if over.has(id):
		return String(over[id])
	var def := Inventory.item_def(id)
	var food: Variant = def.get("food", null)
	if food is Dictionary:
		return String((food as Dictionary).get("kind", ""))
	if String(def.get("tag", "")) == "cooking_ingredient":
		return "fish"  # (the fish carry the tag but no food block)
	return ""


static func is_ingredient(id: String) -> bool:
	return food_kind(id) != ""


## How much a unit of this ingredient is worth in buff points: base x (1 + k ln(1 + value)) x rarity.
static func potency(id: String) -> float:
	var def := Inventory.item_def(id)
	var v := maxf(0.0, float(def.get("value", 0)))
	var mult := float((data().get("rarity_mult", {}) as Dictionary).get(String(def.get("rarity", "normal")), 1.0))
	return _f("potency_base", 2.0) * (1.0 + _f("potency_log_k", 0.45) * log(1.0 + v)) * mult


## {hp, stamina, mana} points one unit of an ingredient gives: its potency split over its two
## strongest stats.
static func ingredient_buff(id: String) -> Dictionary:
	var out := {"hp": 0.0, "stamina": 0.0, "mana": 0.0}
	var kind := food_kind(id)
	if kind == "":
		return out
	var aff: Dictionary = (data().get("kinds", {}) as Dictionary).get(kind, {})
	var keys: Array = aff.keys()
	keys.sort_custom(func(a: String, b: String) -> bool: return float(aff[a]) > float(aff[b]))
	var p := potency(id)
	for i in mini(2, keys.size()):
		out[keys[i]] = p * float(aff[keys[i]])
	return out


# --- Dishes -----------------------------------------------------------------------------------

static func is_dish(id: String) -> bool:
	return id.begins_with("dish_")


static func _regex() -> RegEx:
	if _re == null:
		_re = RegEx.new()
		_re.compile("^dish_(.+)_h(\\d+)s(\\d+)m(\\d+)(x?)$")
	return _re


## {recipe, buff {hp, stamina, mana}, masterwork} of a dish id, or {} for anything else.
static func parse(id: String) -> Dictionary:
	if not is_dish(id):
		return {}
	var m := _regex().search(id)
	if m == null:
		return {}
	return {"recipe": m.get_string(1), "masterwork": m.get_string(5) == "x",
		"buff": {"hp": int(m.get_string(2)), "stamina": int(m.get_string(3)), "mana": int(m.get_string(4))}}


static func dish_id(recipe_id: String, buff: Dictionary, masterwork: bool) -> String:
	return "dish_%s_h%ds%dm%d%s" % [recipe_id, int(buff["hp"]), int(buff["stamina"]), int(buff["mana"]), "x" if masterwork else ""]


static func total(buff: Dictionary) -> float:
	return float(buff.get("hp", 0)) + float(buff.get("stamina", 0)) + float(buff.get("mana", 0))


## The item definition of a dish id (Inventory.item_def): name, weight, value from its buff.
static func dish_def(id: String) -> Dictionary:
	var p := parse(id)
	if p.is_empty():
		return {"id": id, "name": id.capitalize(), "weight": 0.5, "value": 1, "category": "dish"}
	var r := recipe(String(p["recipe"]))
	var name := String(r.get("name", String(p["recipe"]).capitalize()))
	if bool(p["masterwork"]):
		name = "Masterwork " + name
	var buff: Dictionary = p["buff"]
	return {"id": id, "name": name, "weight": _f("dish_weight", 0.5), "category": "dish", "dish": true,
		"value": maxi(1, roundi(total(buff) * _f("value_per_point", 2.5))), "icon": String(r.get("icon", "bandage")), "buff": buff}


## "+12 hp, +5 stamina" for a buff.
static func describe(buff: Dictionary) -> String:
	var parts: Array[String] = []
	for s in STATS:
		if int(round(float(buff.get(s, 0)))) > 0:
			parts.append("+%d %s" % [int(round(float(buff[s]))), s])
	return ", ".join(parts)


## The buff of a dish made of `ids` (one per recipe slot) by a cook of `skill`.
static func dish_buff(r: Dictionary, ids: Array, skill: float, masterwork: bool) -> Dictionary:
	var sum := {"hp": 0.0, "stamina": 0.0, "mana": 0.0}
	for id: String in ids:
		var b := ingredient_buff(id)
		for s in STATS:
			sum[s] += float(b[s])
	var k := float(r.get("mult", 1.0)) * (1.0 + clampf(skill, 0.0, 100.0) / 100.0 * _f("skill_gain", 0.5)) * (_f("masterwork_mult", 1.25) if masterwork else 1.0)
	var out := {}
	for s in STATS:
		out[s] = roundi(float(sum[s]) * k)
	return out


static func masterwork_chance(skill: float) -> float:
	var m: Dictionary = data().get("masterwork_chance", {})
	return lerpf(float(m.get("at_zero", 0.02)), float(m.get("at_hundred", 0.3)), clampf(skill / 100.0, 0.0, 1.0))


# --- What the hero prefers --------------------------------------------------------------------

## How much each stat matters to this hero ({hp, stamina, mana}, the favourite 1.0, the others at
## least style_floor): melee fighters want hp, mages mana, archers stamina; gatherers and explorers
## lean to stamina; a mix wants a bit of everything.
static func style(hero: Hero) -> Dictionary:
	var sk := hero.skills
	var melee := maxf(sk.value("swordsmanship"), maxf(sk.value("mace_fighting"), sk.value("wrestling")))
	var ranged := sk.value("archery")
	var mage := sk.value("magery")
	var weapon_id := String(hero.equipment.get("weapon", ""))
	if hero.is_caster():
		mage += 25.0
	elif weapon_id != "" and hero.weapon_def().get("range", 1) is int and int(hero.weapon_def().get("range", 1)) > 1:
		ranged += 25.0
	elif weapon_id != "":
		melee += 25.0
	if hero.has_spellbook():
		mage += 10.0
	var pr := hero.priorities
	var roam := (float(pr.get("gather", 0.0)) + float(pr.get("explore", 0.0))) / 200.0
	var shares := {"hp": melee + 1.0, "stamina": ranged + 1.0 + 20.0 * roam, "mana": mage + 1.0}
	var sum := float(shares["hp"]) + float(shares["stamina"]) + float(shares["mana"])
	var fl := _f("style_floor", 0.25)
	var top := 0.0
	for s in STATS:
		top = maxf(top, float(shares[s]) / sum)
	var out := {}
	for s in STATS:  # the favourite is 1.0, the rest follow in proportion but never under the floor
		out[s] = clampf(float(shares[s]) / sum / maxf(0.01, top), fl, 1.0)
	return out


static func score(buff: Dictionary, weights: Dictionary) -> float:
	var t := 0.0
	for s in STATS:
		t += float(buff.get(s, 0)) * float(weights.get(s, 1.0))
	return t


## The stat a hero most wants ("hp", "stamina" or "mana").
static func favourite(hero: Hero) -> String:
	var w := style(hero)
	var best := "hp"
	for s in STATS:
		if float(w[s]) > float(w[best]) + 0.0001:
			best = s
	return best


# --- Cooking ----------------------------------------------------------------------------------

## Ingredient counts the hero can cook from: bag and bank together.
static func pool(hero: Hero) -> Dictionary:
	var out := {}
	for store: Inventory in [hero.bag, hero.bank]:
		for id: String in store.items:
			if is_ingredient(id):
				out[id] = int(out.get(id, 0)) + int(store.items[id])
	return out


static func ready_for(hero: Hero, r: Dictionary) -> bool:
	return hero.skills.value(SKILL) + _f("reach", 25.0) >= float(r.get("difficulty", 0))


## The best dish to cook now: {recipe, items: Array[String], buff (a guess at skill, no masterwork)} or {}.
## Each slot takes the ingredient that serves the hero's taste best (so the rarest, most valuable ones).
static func choose(hero: Hero, avail: Dictionary = {}) -> Dictionary:
	var stock: Dictionary = avail if not avail.is_empty() else pool(hero)
	var weights := style(hero)
	var skill := hero.skills.value(SKILL)
	var best := {}
	var best_score := -INF
	for r: Dictionary in recipes():
		if not ready_for(hero, r):
			continue
		var left := stock.duplicate()
		var items: Array = []
		for kind: String in r["slots"]:
			var pick := ""
			var pick_score := -INF
			for id: String in left:
				if int(left[id]) <= 0 or food_kind(id) != kind:
					continue
				var s := score(ingredient_buff(id), weights)
				if s > pick_score:
					pick_score = s
					pick = id
			if pick == "":
				items = []
				break
			left[pick] = int(left[pick]) - 1
			items.append(pick)
		if items.is_empty():
			continue
		var buff := dish_buff(r, items, skill, false)
		var sc := score(buff, weights)
		if sc > best_score:
			best_score = sc
			best = {"recipe": r, "items": items, "buff": buff}
	return best


static func can_cook(hero: Hero) -> bool:
	return not choose(hero).is_empty()


static func _take(hero: Hero, id: String) -> void:
	if hero.bag.remove(id, 1) == 0:
		hero.bank.remove(id, 1)


## Cooks one dish with what the hero has (bag first, then the bank): trains Cooking, may come out a
## masterwork. Returns {ok, item, name, text}.
static func cook_one(hero: Hero) -> Dictionary:
	var pick := choose(hero)
	if pick.is_empty():
		return {"ok": false, "item": "", "name": "", "text": ""}
	var r: Dictionary = pick["recipe"]
	var skill := hero.skills.value(SKILL)
	hero.skills.use(SKILL, float(r.get("seconds", 6)), hero.rng())
	var master := hero.rng().randf() < masterwork_chance(skill)
	var buff := dish_buff(r, pick["items"], skill, master)
	for id: String in pick["items"]:
		_take(hero, id)
	var item := dish_id(String(r["id"]), buff, master)
	hero.bag.add(item, 1)
	var nm := Inventory.item_name(item)
	hero.note("made", nm, 1, 0, "cooked")
	hero.stats["dishes_cooked"] = int(hero.stats.get("dishes_cooked", 0)) + 1
	return {"ok": true, "item": item, "name": nm, "text": "%s (%s)" % [nm, describe(buff)]}


## A cooking session: up to `n` dishes (the day's batch). Returns the dishes made.
static func cook_session(hero: Hero, n: int = -1) -> Array[Dictionary]:
	var made: Array[Dictionary] = []
	for _i in (n if n > 0 else int(_f("batch", 3))):
		var res := cook_one(hero)
		if not bool(res["ok"]):
			break
		made.append(res)
	return made


## Brings ingredients from the bank to the bag for a session (up to fetch_units), best first.
static func fetch_from_bank(hero: Hero) -> int:
	var ids: Array = []
	for id: String in hero.bank.items:
		if is_ingredient(id) and ingredient_value_ok(id):
			ids.append(id)
	ids.sort_custom(func(a: String, b: String) -> bool: return potency(a) > potency(b))
	var left := int(_f("fetch_units", 12.0))
	var moved := 0
	for id: String in ids:
		if left <= 0:
			break
		var n := mini(left, int(hero.bank.items[id]))
		hero.bank.remove(id, n)
		hero.bag.add(id, n)
		left -= n
		moved += n
	return moved


static func dishes_in(inv: Inventory) -> int:
	var n := 0
	for id: String in inv.items:
		if is_dish(id):
			n += int(inv.items[id])
	return n


## Seconds a batch of dishes will take at the hearth.
static func batch_seconds(hero: Hero) -> float:
	var pick := choose(hero)
	if pick.is_empty():
		return 0.0
	return float((pick["recipe"] as Dictionary).get("seconds", 6)) * float(_f("batch", 3.0)) * float(Crafting.data().get("craft_time_mult", 1.0))


## Does the hero want to cook now? Stock of meals low, ingredients in hand, and the Cooking slider
## (data base_priority unless set) asks for it.
static func wants_to_cook(hero: Hero) -> bool:
	if float(hero.priorities.get("cooking", _f("base_priority", 15.0))) <= 0.0:
		return false
	if dishes_in(hero.bag) >= int(_f("stock_target", 4)):
		return false
	return can_cook(hero)


## Ingredients kept out of the sale pile (and in the bag at a bank stop) while the hero cooks.
static func materials_wanted(hero: Hero) -> Dictionary:
	var out := {}
	if float(hero.priorities.get("cooking", _f("base_priority", 15.0))) <= 0.0:
		return out
	var keep := int(_f("ingredient_keep", 4))
	for id: String in hero.bag.items:
		if is_ingredient(id) and ingredient_value_ok(id):
			out[id] = keep
	return out


## Only ingredients worth a dish are kept back: the very cheapest scraps are sold.
static func ingredient_value_ok(id: String) -> bool:
	return float(Inventory.item_def(id).get("value", 0)) >= 3.0


# --- Eating -----------------------------------------------------------------------------------

## The base max (before gear and food) of a stat, for the cap.
static func base_max(hero: Hero, stat: String) -> float:
	match stat:
		"hp": return hero.base_max_hp()
		"stamina": return hero.max_stamina_base()
		_: return hero.base_max_mana()


## A buff clamped to cap_share of the base max for each stat.
static func capped(hero: Hero, buff: Dictionary) -> Dictionary:
	var out := {}
	for s in STATS:
		out[s] = minf(float(buff.get(s, 0)), floorf(base_max(hero, s) * _f("cap_share", 0.5)))
	return out


## The buff an item gives when eaten (dish, or a raw ingredient at raw_factor): {hp, stamina, mana} or {}.
static func eaten_buff(id: String) -> Dictionary:
	if is_dish(id):
		var p := parse(id)
		return {} if p.is_empty() else (p["buff"] as Dictionary).duplicate()
	if is_ingredient(id):
		var b := ingredient_buff(id)
		var out := {}
		for s in STATS:
			out[s] = roundi(float(b[s]) * _f("raw_factor", 0.2))
		return out
	return {}


static func meal_seconds(id: String) -> float:
	return _f("meal_seconds", 1800.0) if is_dish(id) else _f("raw_seconds", 600.0)


## Would a meal with `buff` replace the one running? Only when none is active, the old one is nearly
## gone, or the new one is much better.
static func replaces(meal: Dictionary, buff: Dictionary) -> bool:
	if meal.is_empty():
		return true
	if float(meal.get("left", 0.0)) <= float(meal.get("total", 1.0)) * _f("replace_left_share", 0.1):
		return true
	return total(buff) > total(meal) * _f("replace_ratio", 1.5)


## The dish in the bag that best suits the hero's taste ("" when none).
static func pick_meal(hero: Hero) -> String:
	var weights := style(hero)
	var best := ""
	var best_score := 0.0
	for id: String in hero.bag.items:
		if not is_dish(id):
			continue
		var s := score(capped(hero, eaten_buff(id)), weights)
		if s > best_score:
			best_score = s
			best = id
	return best


## Eats one of `id` from the bag: the meal starts (a stronger one replaces a weaker, never two at once).
## True when eaten.
static func eat(hero: Hero, id: String) -> bool:
	if not hero.bag.has(id):
		return false
	var buff := capped(hero, eaten_buff(id))
	if total(buff) <= 0.0 or not replaces(hero.meal, buff):
		return false
	hero.bag.remove(id, 1)
	var secs := meal_seconds(id)
	hero.set_meal({"id": id, "name": Inventory.item_name(id), "hp": int(buff["hp"]), "stamina": int(buff["stamina"]), "mana": int(buff["mana"]), "left": secs, "total": secs})
	return true


## Should the hero eat now, and what? ("" = nothing.)
static func meal_to_eat(hero: Hero) -> String:
	var id := pick_meal(hero)
	if id == "":
		return ""
	return id if replaces(hero.meal, capped(hero, eaten_buff(id))) else ""


## One line for a meal: "Grilled Fish: +12 hp, +5 stamina, 24 min left".
static func meal_text(meal: Dictionary) -> String:
	if meal.is_empty():
		return "No meal"
	return "%s: %s, %d min left" % [meal.get("name", "Meal"), describe(meal), ceili(float(meal.get("left", 0.0)) / 60.0)]
