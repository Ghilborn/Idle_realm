class_name Stall
extends RefCounted
## The hero's market stall in the town square: crafted gear of standard or better
## quality goes on it instead of being sold cheap to a merchant, and townsfolk buy
## pieces over time at close to their full worth (more for Exceptional work). The
## takings go straight to the bank. Lives in `hero.stall`:
##   {items: {gear id: n}, last: clock of the last check, sold: n, earned: gold}

const CAPACITY := 20  # pieces on display
const MEAN_SECONDS := 2400.0  # a piece's typical wait for a buyer (game time)
const PRICE_RATE := 0.95  # of the piece's worth, before Appraisal


static func items(hero: Hero) -> Dictionary:
	return hero.stall.get_or_add("items", {})


static func count(hero: Hero) -> int:
	var n := 0
	for id: String in items(hero):
		n += int(items(hero)[id])
	return n


## Should this bag item go on the stall? Crafted-style gear that isn't Crude, magic,
## a gathering tool, or something the hero would rather wear.
static func wants(hero: Hero, id: String) -> bool:
	if id.begins_with("scroll_"):
		return not id.ends_with(":q=low")  # spell scrolls go on the stall unless Crude
	if not Gear.is_gear(id) or Gear.is_unique(id) or Gathering.is_gathering_tool(id):
		return false
	if Gear.quality(id) == "low":
		return false  # Crude work goes to the merchant
	return Economy.upgrade_gain(hero, id) <= 0.05


## Puts what's worth displaying from the bag on the stall (while there's room).
static func stock(hero: Hero) -> int:
	tick(hero)  # settle sales so far first
	var put := 0
	for id: String in hero.bag.items.keys():
		if not wants(hero, id):
			continue
		var n := mini(int(hero.bag.items[id]), CAPACITY - count(hero))
		if n <= 0:
			break
		hero.bag.remove(id, n)
		items(hero)[id] = int(items(hero).get(id, 0)) + n
		hero.note("stocked", Inventory.item_name(id), n)
		put += n
	return put


## Price a townsperson pays for a piece.
static func price(hero: Hero, id: String) -> int:
	var worth := float(Inventory.item_def(id).get("value", 0))
	return maxi(1, roundi(worth * PRICE_RATE * (1.0 + hero.skills.value("appraisal") / 400.0)))


## Sells what townsfolk bought since the last check (each piece has an even chance per
## moment of finding a buyer). Returns {name: [n, gold]} sold this time.
static func tick(hero: Hero) -> Dictionary:
	var sold := {}
	var last := float(hero.stall.get("last", hero.clock))
	var elapsed := hero.clock - last
	hero.stall["last"] = hero.clock
	if elapsed <= 0.0 or items(hero).is_empty():
		return sold
	var p := 1.0 - exp(-elapsed / MEAN_SECONDS)
	for id: String in items(hero).keys():
		var n := int(items(hero)[id])
		var gone := 0
		for i in n:
			if hero.rng().randf() < p:
				gone += 1
		if gone == 0:
			continue
		var gold := price(hero, id) * gone
		if gone == n:
			items(hero).erase(id)
		else:
			items(hero)[id] = n - gone
		hero.bank_gold += gold
		var item_name := Inventory.item_name(id)
		var a: Array = sold.get(item_name, [0, 0])
		sold[item_name] = [int(a[0]) + gone, int(a[1]) + gold]
		hero.note("stall_sold", item_name, gone, gold)
		hero.stall["sold"] = int(hero.stall.get("sold", 0)) + gone
		hero.stall["earned"] = int(hero.stall.get("earned", 0)) + gold
		hero.skills.use("appraisal", 1.0 * gone, hero.rng())
	return sold
