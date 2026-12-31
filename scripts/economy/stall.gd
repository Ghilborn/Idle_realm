class_name Stall
extends RefCounted
## The hero's market stall in the town square: crafted gear of standard or better
## quality goes on it instead of being sold cheap to a merchant, and townsfolk buy
## pieces over time at close to their full worth (more for Exceptional work). The
## takings go straight to the bank. The king rents the stall out (data/stall.json: 3000
## gold a week) and the hero must walk to it, to pay and to set wares out; without paid rent
## nothing sells and what is left goes back to the bank. Lives in `hero.stall`:
##   {items: {gear id: n}, last: clock of the last check, sold: n, earned: gold,
##    cell: the cell the hero stands at, face: the stall it looks at, paid_until: clock}

const CAPACITY := 20  # pieces on display
const MEAN_SECONDS := 2400.0  # a piece's typical wait for a buyer (game time)
const PRICE_RATE := 0.95  # of the piece's worth, before Appraisal


static func data() -> Dictionary:
	return GameData.load_json("res://data/stall.json")


static func rent() -> int:
	return int(data().get("rent", 3000))


static func rent_seconds() -> float:
	return float(data().get("rent_days", 7)) * Skills.SECONDS_PER_DAY


## True while the week's rent is paid.
static func rented(hero: Hero) -> bool:
	return hero.clock < float(hero.stall.get("paid_until", 0.0)) and hero.stall.has("cell")


## The stall's spot as a building-like dictionary (so a town run can stop at it), or {} when the
## hero has none yet and there is no stall in the home city to claim.
static func site(hero: Hero) -> Dictionary:
	var own := _kept_for_hire(hero)
	if not own.is_empty():  # (a new city: always the one under the flags)
		if hero.stall.has("cell"):
			hero.stall["cell"] = own["cell"]
			hero.stall["face"] = own["face"]
		return _site_of(own["cell"], own["face"])
	if not hero.stall.has("cell"):
		var spot := _claim_spot(hero)
		if spot.is_empty():
			return {}
		return _site_of(spot["cell"], spot["face"])
	return _site_of(hero.stall["cell"], hero.stall.get("face", hero.stall["cell"]))


static func _site_of(stand: Vector2i, face: Vector2i) -> Dictionary:
	return {"name": "Market stall", "type": "market_stall", "inside": stand, "door_front": stand, "face": face}


## The stall that a new home city keeps for the hero (TownMarket): where they stand and what they look at, {} elsewhere.
static func _kept_for_hire(hero: Hero) -> Dictionary:
	if hero.world() == null or hero.world().generator.town == null:
		return {}
	var m := TownMarket.to_rent(hero.world().generator.town)
	return {} if m.is_empty() else {"cell": m.at.back(), "face": m.cell}


## The nearest free spot in front of a market stall in the home city's square.
static func _claim_spot(hero: Hero) -> Dictionary:
	if hero.world() == null or hero.world().generator.town == null:
		return {}
	var own := _kept_for_hire(hero)
	if not own.is_empty():
		return own
	var best := {}
	var best_d := 1 << 62
	for g: Dictionary in hero.world().generator.town.gather_spots():
		if not bool(g.get("browse", false)):
			continue
		var d := (Vector2i(g["cell"]) - hero.cell).length_squared()
		if d < best_d:
			best_d = d
			best = g
	return best


## The king holds court by day (Morning, Midday) and sleeps in the evening and at night: no renting then.
static func king_awake() -> bool:
	return Npc.phase == "Morning" or Npc.phase == "Midday"


## The castle, with the hero's spot for a talk with the king: the free cell beside the throne that is nearest the
## castle door. The plain building when there is no king, {} when there is no castle open.
static func castle_site(hero: Hero) -> Dictionary:
	var gen := hero.world().generator
	if gen.town == null or not king_awake():
		return {}  # (the king sleeps: the castle is shut to the hero's business)
	var b: Dictionary = gen.town.service_nearest("castle", hero.cell, {"interiors": gen.interiors})
	if b.is_empty():
		return b
	var king := gen.town.king_spot()
	if king.x == -99999:
		return b
	var best := Vector2i(-99999, -99999)
	var best_d := 1 << 62
	var door: Vector2i = b.get("door_front", king)
	for d in WorldMap.NEIGHBOURS:
		var c: Vector2i = king + d
		if hero.world().is_walkable(c) and gen.relief_allows(king, c):
			var dd := (c - door).length_squared()
			if dd < best_d:
				best_d = dd
				best = c
	if best.x == -99999:
		return b
	var site: Dictionary = b.duplicate()
	site["inside"] = best  # (the hero walks in to stand before the king)
	site["door_front"] = door
	site["king_cell"] = king
	return site


## The king's townsperson near `cell`, or null.
static func king_near(hero: Hero, cell: Vector2i) -> Npc:
	for n in hero.get_parent().get_children():
		if n is Npc and (n as Npc).role == "king" and Hero.npc_here(n) and Monster._chebyshev(cell, (n as Npc).cell) <= 5:
			return n
	return null


## Standing at the stall.
static func at_stall(hero: Hero) -> bool:
	return hero.stall.has("cell") and hero.cell == Vector2i(hero.stall["cell"])


## Worth of what the hero could put on the stall (bag) plus what is already on it.
static func ware_value(hero: Hero) -> int:
	var total := 0
	for id: String in hero.bag.items.keys():
		if wants(hero, id):
			total += int(Inventory.item_def(id).get("value", 0)) * int(hero.bag.items[id])
	for id: String in items(hero):
		total += int(Inventory.item_def(id).get("value", 0)) * int(items(hero)[id])
	return total


## Is the rent worth paying now (not rented, or nearly out) and can the hero afford it, with wares to sell?
static func needs_rent(hero: Hero) -> bool:
	if not king_awake() or site(hero).is_empty() or not can_afford_rent(hero):
		return false
	if ware_value(hero) < int(data().get("min_ware_value", 600)):
		return false
	return not rented(hero) or float(hero.stall.get("paid_until", 0.0)) - hero.clock < Skills.SECONDS_PER_DAY


## Should a town run call at the stall to set wares out (the rent being paid, or about to be, at the castle)?
static func wants_visit(hero: Hero) -> bool:
	if site(hero).is_empty():
		return false
	if not rented(hero):
		return needs_rent(hero)
	return count(hero) < CAPACITY and ware_value(hero) > 0 and hero.bag.items.keys().any(func(id: String) -> bool: return wants(hero, id))


static func can_afford_rent(hero: Hero) -> bool:
	return hero.gold + hero.bank_gold >= rent() + int(data().get("reserve", 500))


## At the castle: the rent for the stall is paid to the king's steward (the king is not seen) when it has run
## out or is nearly out. The stall is claimed here if the hero has none yet. Returns "".
static func pay_rent(hero: Hero) -> String:
	if not needs_rent(hero):
		return ""
	if not hero.stall.has("cell"):
		var spot := _claim_spot(hero)
		if spot.is_empty():
			return ""
		hero.stall["cell"] = spot["cell"]
		hero.stall["face"] = spot["face"]
	if Economy.pay(hero, rent()):
		var paid_until := float(hero.stall.get("paid_until", 0.0))
		hero.stall["paid_until"] = maxf(hero.clock, paid_until) + rent_seconds()
		hero.note("stall_rent", "", 0, rent())
	return ""


## At the stall itself: wares go out on it while it is rented (the rent is paid at the castle first).
static func visit(hero: Hero) -> String:
	if rented(hero):
		stock(hero)
	return ""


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
	if not rented(hero) or not at_stall(hero):
		return 0  # (the stall has to be rented, and the hero stands at it)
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
	var paid_until := float(hero.stall.get("paid_until", 0.0))
	var until := minf(hero.clock, paid_until)  # (nothing sells once the rent has run out)
	var elapsed := until - last
	hero.stall["last"] = hero.clock
	if elapsed <= 0.0 or items(hero).is_empty():
		_clear_if_lapsed(hero)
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
	_clear_if_lapsed(hero)
	return sold


## When the rent has run out the king takes the stall back: the unsold wares go to the bank.
static func _clear_if_lapsed(hero: Hero) -> void:
	if hero.clock < float(hero.stall.get("paid_until", 0.0)) or items(hero).is_empty():
		return
	for id: String in items(hero).keys():
		var n := int(items(hero)[id])
		hero.bank.add(id, n)
		hero.note("stall_cleared", Inventory.item_name(id), n)
	items(hero).clear()
