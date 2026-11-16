class_name Economy
extends RefCounted
## Town trade (data/shops.json): prices, what the hero sells or keeps, upgrades worth
## buying, and what happens at each shop on a town run. Personality matters: Haggler,
## Charming, Gruff and Generous change prices; Hoarder banks instead of selling;
## Thrifty/Spendthrift change how much the hero is willing to spend.

const DATA_PATH := "res://data/shops.json"
## The order a town run visits buildings in.
## Below this much gold (carried plus banked), spare ingots are sold rather than kept.
const SHORT_OF_GOLD := 150
const ROUTE: Array[String] = ["stables", "blacksmith", "carpenter", "bowyer", "tailor", "mages_guild", "general_store", "provisioner", "healer", "bank"]

static var _data: Dictionary = {}


static func data() -> Dictionary:
	if _data.is_empty():
		_data = GameData.load_json(DATA_PATH)
	return _data


static func shop(id: String) -> Dictionary:
	return (data().get("shops", {}) as Dictionary).get(id, {})


static func _relations(hero: Hero) -> float:
	return hero.personality.k("npc_relations") * float(data().get("relations_effect", 0.1))


## What a shop charges the hero for an item.
static func buy_price(hero: Hero, id: String) -> int:
	var v := float(Inventory.item_def(id)["value"]) * float(data().get("buy_markup", 1.0))
	return maxi(1, roundi(v * hero.personality.k("price_buy") * (1.0 - _relations(hero))))


## What a shop pays the hero for an item (0 if it doesn't buy that kind of thing).
static func sell_price(hero: Hero, shop_id: String, id: String) -> int:
	var s := shop(shop_id)
	if not shop_buys(shop_id, id):
		return 0
	var v := float(Inventory.item_def(id)["value"]) * float(s.get("rate", 0.4))
	v *= hero.personality.k("price_sell") * (1.0 + _relations(hero))
	v *= 1.0 + float(data().get("appraisal_bonus", 0.5)) * hero.skills.value("appraisal") / 100.0
	return maxi(1, roundi(v))


static func shop_buys(shop_id: String, id: String) -> bool:
	var buys: Array = shop(shop_id).get("buys", [])
	return buys.has("any") or buys.has(Inventory.category(id))


## How many of each bag item the hero wants to sell (the rest is kept: equipped gear,
## bandages, crafting materials, and a share for the bank depending on personality).
static func for_sale(hero: Hero) -> Dictionary:
	var out := {}
	var p := hero.personality
	var sell_frac := clampf(p.k("sell_willingness") * (1.0 - p.k("bank_share")) + 0.25, 0.1, 1.0)
	var keep_for_crafting := Crafting.materials_wanted(hero)
	var keep_for_house := Housing.materials_wanted(hero)
	for id: String in hero.bag.items:
		if id == "arrows":
			continue  # arrows are kept for the bow
		if id == "bandage" or Housing.is_deed(id) or Gathering.is_gathering_tool(id) or Inventory.category(id) == "quest":
			continue  # supplies, deeds, tools and quest items are never sold
		var n := int(hero.bag.items[id])
		n -= mini(n, int(keep_for_crafting.get(id, 0)) + int(keep_for_house.get(id, 0)))
		if Gear.is_torch(id):
			out[id] = maxi(0, int(hero.bag.items[id]) - 1)  # always keep one torch
			continue
		if Gear.is_trinket(id):
			out[id] = int(hero.bag.items[id]) if hero.sell_marks.has(id) else 0  # found treasures: the player decides
			continue
		if Gear.is_magic(id):
			out[id] = int(hero.bag.items[id]) if hero.sell_marks.has(id) else 0  # the player decides
		elif Gear.is_gear(id):
			out[id] = n  # spare gear always goes
		elif Inventory.category(id) == "ingot" and hero.gold + hero.bank_gold < SHORT_OF_GOLD:
			out[id] = n  # short of coin: spare ingots go to the Blacksmith
		else:
			out[id] = int(floor(n * sell_frac))
	return out


## The best affordable upgrade a shop sells, or "".
static func best_upgrade(hero: Hero, shop_id: String) -> String:
	var budget := spend_budget(hero)
	var best := ""
	var best_gain := 0.1  # must be at least 10% better
	for id: String in shop(shop_id).get("sells", []):
		if not Gear.is_gear(id):
			continue
		var price := buy_price(hero, id)
		if price > budget:
			continue
		var gain := upgrade_gain(hero, id)
		if gain > best_gain:
			best_gain = gain
			best = id
	return best


## How much better (fraction) a piece of gear is than what's equipped in its slot.
static func upgrade_gain(hero: Hero, id: String) -> float:
	var g := Gear.parse(id)
	if g.is_empty():
		return 0.0
	var reference := Combat.monster_fighter("goblin")
	if g["slot"] == "offhand" and Gear.is_spellbook(id):
		# Only spellcasters care for books: how much more the new one helps (cast + mana + damage).
		if hero.skills.value("magery") < 10.0:
			return 0.0
		var now_b := _book_score(hero.offhand_kept())
		return (_book_score(id) - now_b) / maxf(0.15, now_b)
	if Gear.is_shield(id):
		# Fighters want a shield (armour plus parrying); not casters, nor two-handed fighters.
		if hero.is_caster() or Gear.is_two_handed(String(hero.equipment.get("weapon", ""))):
			return 0.0
		var cur := hero.offhand_kept()
		var now_s := Gear.armor_value(cur) + Gear.parry_of(cur) * 2.0 if Gear.is_shield(cur) else 0.0
		var new_s := Gear.armor_value(id) + Gear.parry_of(id) * 2.0
		return (new_s - now_s) / maxf(1.0, now_s)
	if g["slot"] == "weapon":
		if hero.is_caster():
			# Mages wield only staves and wands, for their spell bonuses (on top of the book's);
			# a two-handed one would mean putting the book away.
			if not (g["def"] as Dictionary).has("spell"):
				return 0.0
			var now_w := _book_score(String(hero.equipment.get("weapon", "")))
			var gain_w := (_book_score(id) - now_w) / maxf(0.08, now_w)
			if Gear.is_two_handed(id) and Gear.is_spellbook(hero.offhand_kept()):
				gain_w = (_book_score(id) - now_w - _book_score(hero.offhand_kept())) / maxf(0.08, now_w)
			return gain_w
		var now := Combat.dps(hero.fighter(true), reference)
		var then := Combat.dps(hero.fighter(true, id), reference)
		var gain := then / maxf(0.01, now) - 1.0
		if Gear.is_two_handed(id) and Gear.is_shield(hero.offhand_kept()):
			gain -= 0.35  # a two-handed weapon means giving up the shield
		return gain
	var slot := String(g["slot"])
	var now_armor := hero.armor_value()
	var new_armor := hero.armor_value() - Gear.armor_value(String(hero.equipment.get(slot, ""))) + Gear.armor_value(id)
	return (new_armor - now_armor) / maxf(1.0, now_armor)


static func _book_score(id: String) -> float:
	var s := Gear.spell_stats(id)
	return float(s["cast"]) + float(s["mana"]) + float(s["dmg"])


## Gold the hero is willing to spend right now (carried plus banked).
static func spend_budget(hero: Hero) -> int:
	var frac := clampf(float(data().get("spend_fraction", 0.35)) * hero.personality.k("spend_willingness"), 0.05, 0.9)
	if hero.life != null and hero.life.autonomy:
		frac *= hero.life.saving_factor()  # saving up for a house or something for it
	return int((hero.gold + hero.bank_gold) * frac)


static func pay(hero: Hero, amount: int) -> bool:
	if hero.gold + hero.bank_gold < amount:
		return false
	var from_pocket := mini(hero.gold, amount)
	hero.gold -= from_pocket
	hero.bank_gold -= amount - from_pocket
	return true


## Which buildings are worth visiting on a town run right now, in route order.
static func plan_stops(hero: Hero) -> Array[String]:
	var stops: Array[String] = []
	var sale := for_sale(hero)
	var crafts := Crafting.stations_with_work(hero)
	for b in ROUTE:
		var go := false
		if crafts.has(b):
			go = true
		if Housing.workshop_work(hero, b) != "":
			go = true
		if not go and _tool_here(hero, b) != "":
			go = true
		if b == "blacksmith" and not tools_to_repair(hero).is_empty():
			go = true
		if b == "bank":
			go = hero.bag.count() > hero.bag.items.get("bandage", 0) or hero.gold > 100
		elif b == "healer":
			go = hero.health_fraction() < 0.7 and hero.gold + hero.bank_gold > 10
		elif not go:
			for id: String in sale:
				if int(sale[id]) > 0 and shop_buys(b, id) and _best_buyer(hero, id) == b:
					go = true
					break
			if not go and best_upgrade(hero, b) != "":
				go = true
			if not go and b == "bowyer" and arrows_wanted(hero) > 0:
				go = true
			if not go and b == "stables" and wants_horse(hero):
				go = true
			if not go and _needs_bandages(hero) and (shop(b).get("sells", []) as Array).has("bandage") and b == _bandage_shop(hero):
				go = true
		if go:
			stops.append(b)
	return stops


static func _needs_bandages(hero: Hero) -> bool:
	return int(hero.bag.items.get("bandage", 0)) < int(data().get("bandage_target", 15)) / 2


static func _bandage_shop(hero: Hero) -> String:
	for b in ["provisioner", "healer", "general_store"]:
		if not hero.world().generator.town.building_named(b).is_empty():
			return b
	return "general_store"


## The shop that pays most for an item.
static func _best_buyer(hero: Hero, id: String) -> String:
	var best := ""
	var best_price := 0
	for b in ROUTE:
		var p := sell_price(hero, b, id)
		if p > best_price:
			best_price = p
			best = b
	return best


## Everything the hero does at one building of a town run, recorded in hero.ledger
## (see Ledger). Returns the same as one line of text.
static func do_stop(hero: Hero, building: String) -> String:
	if building == "bank":
		var bandages := hero.bag.remove("bandage", 9999)
		var keep := {}
		for id: String in hero.bag.items:
			if Housing.is_deed(id) or Gathering.is_gathering_tool(id) or Gear.is_magic(id) or Gear.is_torch(id) or Gear.is_spellbook(id) or id == "arrows" or Inventory.category(id) == "quest":
				keep[id] = true
		var moved := 0
		for id: String in hero.bag.items.keys():
			if keep.has(id):
				continue
			var n := int(hero.bag.items[id])
			hero.bag.remove(id, n)
			hero.bank.add(id, n)
			hero.note("banked", Inventory.item_name(id), n)
			moved += n
		hero.bag.add("bandage", bandages)
		hero.bank_gold += hero.gold
		hero.gold = 0
		if moved > 0:
			hero.stats["deposits"] += 1
		return ", ".join(Ledger.describe(hero.ledger))
	if building == "healer" and hero.health_fraction() < 0.99:
		var missing := hero.max_hp - hero.hp
		var cost := roundi(missing * float(shop("healer").get("heal_cost_per_hp", 0.5)))
		if pay(hero, cost):
			hero.hp = hero.max_hp
			hero.note("healed", "", 0, cost)
	# Sell what this shop pays best for.
	var sale := for_sale(hero)
	var earned := 0
	var sold := 0
	for id: String in sale:
		var n := int(sale[id])
		if n <= 0 or _best_buyer(hero, id) != building:
			continue
		var price := sell_price(hero, building, id)
		hero.bag.remove(id, n)
		earned += price * n
		sold += n
		hero.note("sold", Inventory.item_name(id), n, price * n)
		hero.skills.use("appraisal", 2.0 * n, hero.rng())
	for id: String in hero.sell_marks.keys():
		if not hero.bag.has(id):
			hero.sell_marks.erase(id)
	if sold > 0:
		hero.gold += earned
		hero.stats["items_sold"] = int(hero.stats.get("items_sold", 0)) + sold
	# The Blacksmith mends worn tools.
	if building == "blacksmith":
		repair_tools(hero)
	# Buy a gathering tool the hero is missing.
	var tool := _tool_here(hero, building)
	if tool != "":
		var cost := buy_price(hero, tool)
		if pay(hero, cost):
			hero.bag.add(tool)
			hero.note("bought", Inventory.item_name(tool), 1, cost)
			hero.say("tool_bought", {"item": Inventory.item_name(tool)})
	# Buy an upgrade if one is worth it.
	var up := best_upgrade(hero, building)
	if up != "":
		var cost := buy_price(hero, up)
		if pay(hero, cost):
			hero.bag.add(up)
			hero.equip(up)
			hero.note("bought", Gear.name_of(up), 1, cost)
	if building == "bowyer":
		_restock_arrows(hero)
	if building == "stables" and wants_horse(hero):
		var breed := Horses.best_affordable(spend_budget(hero))
		var price := int(Horses.breed(breed).get("price", 0))
		if breed != "" and pay(hero, price):
			hero.buy_horse(breed)
			hero.note("bought", String(Horses.breed(breed)["name"]), 1, price)
	# Restock bandages.
	if (shop(building).get("sells", []) as Array).has("bandage") and _needs_bandages(hero):
		var want := int(data().get("bandage_target", 15)) - int(hero.bag.items.get("bandage", 0))
		var cost := buy_price(hero, "bandage")
		var n := mini(want, (hero.gold + hero.bank_gold) / maxi(1, cost))
		if n > 0 and pay(hero, n * cost):
			hero.bag.add("bandage", n)
			hero.note("bought", "Bandage", n, n * cost)
	# Broke? Begging is always an option at the General Store.
	if building == "general_store" and hero.gold + hero.bank_gold < 10:
		var coins := hero.rng().randi_range(1, 3 + int(hero.skills.value("begging") / 10.0))
		hero.gold += coins
		hero.skills.use("begging", 10.0, hero.rng())
		hero.note("begged", "", 0, coins)
		hero.say("beg", {"gold": coins})
	return ", ".join(Ledger.describe(hero.ledger))


## Gathering tools worn past repair_below that the Blacksmith would mend: [kind, ...].
static func tools_to_repair(hero: Hero) -> Array[String]:
	var out: Array[String] = []
	var below := float(Gathering.data().get("repair_below", 0.5))
	for kind in ["mining", "lumberjacking", "fishing"]:
		if hero.tool_id(kind) != "" and hero.tool_uses_left(kind) < Hero.tool_uses_max() * below:
			out.append(kind)
	return out


## Cost to mend a tool fully: repair_cost x share worn x the tool's price.
static func repair_price(hero: Hero, kind: String) -> int:
	var worn := 1.0 - float(hero.tool_uses_left(kind)) / Hero.tool_uses_max()
	var base := buy_price(hero, Gathering.tool_to_buy(kind))
	return maxi(1, ceili(float(Gathering.data().get("repair_cost", 0.6)) * worn * base))


## Mends worn tools the hero can pay for.
static func repair_tools(hero: Hero) -> void:
	for kind in tools_to_repair(hero):
		var cost := repair_price(hero, kind)
		if pay(hero, cost):
			var item := Inventory.item_name(hero.tool_id(kind))
			hero.tool_wear.erase(kind)  # good as new
			hero.note("repaired", item, 1, cost)



## Gathering tools the hero wants but doesn't have (for the gathering they do).
static func tools_wanted(hero: Hero) -> Array[String]:
	var out: Array[String] = []
	var pr := hero.priorities
	for kind in ["mining", "lumberjacking", "fishing"]:
		if float(pr.get("gather", 0.0)) > 0.0 and float(pr.get(kind, 0.0)) > 0.0 and not hero.has_tool(kind) \
				and (hero.life == null or not hero.life.autonomy or (hero.life.is_interested("gather") and hero.life.is_interested(kind)) or Quests.needs(hero).has(kind)):  # no shopping for a whim
			out.append(Gathering.tool_to_buy(kind))
	return out


## A wanted tool this shop sells that the hero can afford, or "".
static func _tool_here(hero: Hero, shop_id: String) -> String:
	var sells: Array = shop(shop_id).get("sells", [])
	for t in tools_wanted(hero):
		if sells.has(t) and buy_price(hero, t) <= hero.gold + hero.bank_gold:
			return t
	return ""


## True if some shop in town would sell the hero a tool they need right now.
static func can_buy_tool(hero: Hero) -> bool:
	for b in ROUTE:
		if _tool_here(hero, b) != "":
			return true
	return false


# --- Arrows -------------------------------------------------------------------------------------

const ARROW_TARGET := 100  # how many an archer likes to carry
const ARROW_LOW := 25  # below this, a town run to the Bowyer is on the cards


## Does the hero's bow (if any) shoot arrows?
static func uses_arrows(hero: Hero) -> bool:
	var w := String(hero.equipment.get("weapon", ""))
	return w != "" and String(Combat.weapon(Gear.weapon_base(w)).get("ammo", "")) == "arrows"


## How many arrows the hero would like to get (0 when not an archer, or well stocked).
static func arrows_wanted(hero: Hero) -> int:
	if not uses_arrows(hero):
		return 0
	return maxi(0, ARROW_TARGET - int(hero.bag.items.get("arrows", 0)))


static func needs_arrows(hero: Hero) -> bool:
	return uses_arrows(hero) and int(hero.bag.items.get("arrows", 0)) < ARROW_LOW


## At the Bowyer: fletch arrows from wood in the bag (Bowcraft; 20 a log), then buy the rest.
static func _restock_arrows(hero: Hero) -> void:
	var want := arrows_wanted(hero)
	if want <= 0:
		return
	var recipe: Dictionary = {}
	for r: Dictionary in Crafting.recipes():
		if String(r["output"]) == "arrows":
			recipe = r
	var made := 0
	if not recipe.is_empty():
		for id: String in hero.bag.items.keys():
			var mat := Gear.material_def(Crafting.craft_material(id))
			if mat.is_empty() or mat["family"] != "wood" or Crafting.craft_material(id) != id:
				continue
			while want > 0 and int(hero.bag.items.get(id, 0)) > 0:
				hero.skills.use("bowcraft", float(recipe["seconds"]), hero.rng())
				hero.bag.remove(id, 1)
				if hero.rng().randf() < Crafting.chance(hero, recipe, id):
					hero.bag.add("arrows", int(recipe["count"]))
					want -= int(recipe["count"])
					made += int(recipe["count"])
	if made > 0:
		hero.note("made", "Arrow", made, 0, "fletched")
	want = arrows_wanted(hero)
	if want > 0:
		var cost := buy_price(hero, "arrows")
		var n := mini(want, (hero.gold + hero.bank_gold) / maxi(1, cost))
		if n > 0 and pay(hero, n * cost):
			hero.bag.add("arrows", n)
			hero.note("bought", "Arrow", n, n * cost)


## Would the hero buy a horse now? (None yet, not saving hard for a house, and can afford one.)
static func wants_horse(hero: Hero) -> bool:
	if not hero.horse.is_empty():
		return false
	if hero.life != null and hero.life.autonomy and hero.life.saving_hard():
		return false
	return spend_budget(hero) >= Horses.cheapest_price()
