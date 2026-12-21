class_name CityPlots
extends RefCounted
## City house plots (roadmap 14.7). Since 2026-12-20 none are for sale (data "for_sale": false; houses stand only on the
## hero's land outside the city, Land): the layout keeps its lot as garden ground, and this is read only by old saves. The plots are the settlement layout's empty
## "plot_for_sale" lots (SettlementTown buildings with "plot": true); this reads them without
## touching the layout, prices them from data/city_plots.json and handles buying one.
## The hero owns at most one plot: `hero.city_plot` = {sid, rect, price} (saved).

const DATA_PATH := "res://data/city_plots.json"
const BFS_LIMIT := 4000  # cells searched from a house door to the plot's street front

static var _data: Dictionary = {}
static var _cache_town: WeakRef = null  # plots() of the last town asked about
static var _cache: Array[Dictionary] = []


static func data() -> Dictionary:
	if _data.is_empty():
		_data = GameData.load_json(DATA_PATH)
	return _data


## Every plot for sale in the home city: [{sid, rect, door_front, street_side, district, level, land_value, price}].
static func plots(gen: WorldGenerator) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var t := gen.town
	if t == null:
		return out
	if _cache_town != null and _cache_town.get_ref() == t:
		return _cache
	for b in t.buildings:
		if not bool(b.get("plot", false)):
			continue
		var r: Rect2i = b["rect"]
		var lv := _land_value(t, r)
		out.append({"sid": int(b["sid"]), "rect": r, "door_front": b["door_front"], "district": String(b.get("district", "")),
			"level": int(b.get("level", 0)), "street_side": String(b.get("door_side", "+y")), "land_value": lv, "price": price_for(r, lv)})
	_cache_town = weakref(t)
	_cache = out
	return out


static func plot(gen: WorldGenerator, sid: int) -> Dictionary:
	for p in plots(gen):
		if int(p["sid"]) == sid:
			return p
	return {}


## The plot whose lot contains all of `rect`, or {}.
static func plot_holding(gen: WorldGenerator, rect: Rect2i) -> Dictionary:
	for p in plots(gen):
		if (p["rect"] as Rect2i).encloses(rect):
			return p
	return {}


static func _land_value(t: SettlementTown, r: Rect2i) -> float:
	var lay := t.layout
	if lay == null or lay.land_value.is_empty():
		return 0.0
	var sum := 0.0
	var n := 0
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			var lc := Vector2i(x, y) - t.origin
			if lay.has(lc):
				sum += lay.land_value[lay.idx(lc)]
				n += 1
	return sum / n if n > 0 else 0.0


static func price_for(r: Rect2i, land_value: float) -> int:
	var cfg := data()
	var raw := (float(cfg.get("base", 100)) + float(cfg.get("per_cell", 3)) * r.get_area()) * (1.0 + float(cfg.get("land_value_mult", 2.0)) * land_value)
	var step := maxi(1, int(cfg.get("round", 10)))
	return maxi(step, roundi(raw / step) * step)


# --- Fitting a house onto a plot -----------------------------------------------------------

## Where a house of `size` stands on the plot: inside the lot, every cell open ground on the
## lot's level, and its door (the middle of the +y wall) able to reach the plot's street front
## with the house standing. Cells of `ignore` (the hero's current house) count as open.
## The spot nearest the street front wins. Rect2i() if it doesn't fit.
static func house_rect(gen: WorldGenerator, p: Dictionary, size: Vector2i, ignore: Rect2i = Rect2i()) -> Rect2i:
	var lot: Rect2i = p["rect"]
	if size.x > lot.size.x or size.y > lot.size.y:
		return Rect2i()
	var front: Vector2i = p["door_front"]
	var spots: Array[Rect2i] = []
	for y in range(lot.position.y, lot.end.y - size.y + 1):
		for x in range(lot.position.x, lot.end.x - size.x + 1):
			spots.append(Rect2i(Vector2i(x, y), size))
	spots.sort_custom(func(a: Rect2i, b: Rect2i) -> bool:
		return _door_front(a, door_side(p, a)).distance_squared_to(front) < _door_front(b, door_side(p, b)).distance_squared_to(front))
	for r in spots:
		if rect_ok(gen, p, r, ignore):
			return r
	return Rect2i()


## The cell in front of a house's door on `side` (House.door_front).
static func _door_front(r: Rect2i, side: String = "+y") -> Vector2i:
	if side == "+x":
		return Vector2i(r.end.x, r.position.y + r.size.y / 2)
	return Vector2i(r.position.x + r.size.x / 2, r.end.y)


## Which wall the door of a house on `r` goes in (d4): the visible wall (+y front-left or +x
## front-right, the only ones drawn) whose door front is nearer the plot's street front, so the
## door looks toward the street where it can. "+y" when the street is no nearer on either.
static func door_side(p: Dictionary, r: Rect2i) -> String:
	if not bool(data().get("door_to_street", true)):
		return "+y"
	var front: Vector2i = p["door_front"]
	var dy := _door_front(r, "+y").distance_squared_to(front)
	var dx := _door_front(r, "+x").distance_squared_to(front)
	return "+x" if dx < dy else "+y"


## True if a house can stand on `r` inside plot `p` (see house_rect).
static func rect_ok(gen: WorldGenerator, p: Dictionary, r: Rect2i, ignore: Rect2i = Rect2i()) -> bool:
	var lot: Rect2i = p["rect"]
	if not lot.encloses(r):
		return false
	var level := int(p.get("level", 0))
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			var c := Vector2i(x, y)
			if ignore.has_area() and ignore.has_point(c):
				continue
			if not gen.is_walkable(c) or gen.height_at(c) != level:
				return false
	var side := door_side(p, r)
	var start := _door_front(r, side)
	if not _open(gen, start, r, ignore):
		return false
	var door := start - (Vector2i(1, 0) if side == "+x" else Vector2i(0, 1))
	if not gen.relief_allows(start, door):
		return false  # a step or cliff right at the door (raised plots, d4)
	return _reaches(gen, start, p["door_front"], r, ignore)


static func _open(gen: WorldGenerator, c: Vector2i, house: Rect2i, ignore: Rect2i) -> bool:
	if house.has_point(c):
		return false
	return gen.is_walkable(c) or (ignore.has_area() and ignore.has_point(c))


## A walk (by the movement rules) from the new door to the street front, around the house.
static func _reaches(gen: WorldGenerator, start: Vector2i, goal: Vector2i, house: Rect2i, ignore: Rect2i) -> bool:
	var seen := {start: true}
	var queue: Array[Vector2i] = [start]
	var head := 0
	while head < queue.size() and head < BFS_LIMIT:
		var c := queue[head]
		head += 1
		if c == goal:
			return true
		for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			var n := c + d
			if seen.has(n) or not _open(gen, n, house, ignore):
				continue
			var inside_old := ignore.has_area() and (ignore.has_point(n) or ignore.has_point(c))
			if not inside_old and not gen.relief_allows(c, n):
				continue
			seen[n] = true
			queue.append(n)
	return false


# --- Choosing and buying ---------------------------------------------------------------------

## Where a house upgrade may go, so the hero never flips between the city plot and the wilds
## (data "upgrade"): "plot" = the house stands on the hero's own plot and the bigger one replaces it
## there (no second plot is bought); "wilds" = it stands out in the wilds and upgrades stay out there;
## "any" = no house yet, or a plot too small for the new house (then the hero may move: the old plot
## is sold back).
static func home_ground(hero: Hero, size: Vector2i) -> String:
	if hero.house == null:
		return "any"
	var rules: Dictionary = data().get("upgrade", {})
	if not hero.city_plot.is_empty() and on_own_plot(hero, hero.house.rect):
		var lot: Rect2i = hero.city_plot["rect"]
		if bool(rules.get("in_place", true)) and size.x <= lot.size.x and size.y <= lot.size.y:
			return "plot"
		return "any"
	if hero.city_plot.is_empty() and bool(rules.get("wilds_stay", true)):
		return "wilds"
	return "any"


## True if this hero would rather live out in the wilds (Loners, far-ranging heroes).
static func prefers_wilds(hero: Hero) -> bool:
	return hero.personality.k("home_distance") >= float(data().get("wilds_home_distance", 50.0))


## The plot a house of `size` would go on: the hero's own plot when the house fits there,
## else the cheapest plot for sale that fits and that the hero can pay for (with `budget`,
## default all their gold). {plot, rect} or {}.
static func choose(hero: Hero, size: Vector2i, ignore: Rect2i = Rect2i(), budget: int = -1) -> Dictionary:
	var gen := hero.world().generator
	var ground := home_ground(hero, size)
	if not hero.city_plot.is_empty():
		var own := plot(gen, int(hero.city_plot["sid"]))
		if not own.is_empty():
			var r := house_rect(gen, own, size, ignore)
			if r.has_area():
				return {"plot": own, "rect": r}
	if ground != "any" or prefers_wilds(hero):
		return {}  # an upgrade stays where the house stands (see home_ground)
	var money := budget if budget >= 0 else hero.gold + hero.bank_gold
	if not hero.city_plot.is_empty():
		money += resale_value(hero)  # the old plot is sold back on moving
	var best := {}
	for p in for_sale(hero):
		if int(p["price"]) > money or (not best.is_empty() and int(p["price"]) >= int(best["plot"]["price"])):
			continue
		var r := house_rect(gen, p, size, ignore)
		if r.has_area():
			best = {"plot": p, "rect": r}
	return best


## True if a house of `size` fits on some plot in the city (a Keep, 9x8, fits few; none = ruled out,
## so the hero goes to the wilds without waiting). `ignore`: cells of the current house.
static func fits_any(gen: WorldGenerator, size: Vector2i, ignore: Rect2i = Rect2i()) -> bool:
	for p in plots(gen):
		if house_rect(gen, p, size, ignore).has_area():
			return true
	return false


## The cheapest price among plots for sale that a house of `size` fits on, or -1 if none.
static func cheapest_fitting(hero: Hero, size: Vector2i, ignore: Rect2i = Rect2i()) -> int:
	var gen := hero.world().generator
	for p in for_sale(hero):  # (cheapest first)
		if house_rect(gen, p, size, ignore).has_area():
			return int(p["price"])
	return -1


## Saving up for a plot (d4): true when the hero can't pay for any plot a house of `size` fits
## on yet, but it is worth waiting for rather than settling in the wilds: a plot does fit, it
## costs no more than data save_up.max_price, and what the hero has (plus the resale of an old
## plot) is at least price x save_up.min_fraction, divided by their patience (traits: Patient
## and Thrifty wait for plots they are further from, Impatient and Restless only when almost
## there). Loners never wait (they prefer the wilds). Stateless, so a waiting hero never
## flip-flops: each re-check gives the same answer until gold changes.
static func should_save_up(hero: Hero, size: Vector2i, ignore: Rect2i = Rect2i()) -> bool:
	var cfg: Dictionary = data().get("save_up", {})
	if not bool(cfg.get("enabled", true)) or prefers_wilds(hero) or home_ground(hero, size) != "any":
		return false
	var price := cheapest_fitting(hero, size, ignore)
	if price < 0 or price > int(cfg.get("max_price", 3000)):
		return false
	var money := hero.gold + hero.bank_gold + (resale_value(hero) if not hero.city_plot.is_empty() else 0)
	if money >= price:
		return false  # affordable: choose() takes it
	var patience := 1.0
	var tr: Dictionary = cfg.get("trait_patience", {})
	for id: String in tr:
		if hero.personality.has_trait(id):
			patience *= float(tr[id])
	return float(money) >= float(price) * float(cfg.get("min_fraction", 0.2)) / maxf(0.1, patience)


## Plots the hero could buy (not their own), cheapest first.
static func for_sale(hero: Hero) -> Array[Dictionary]:
	var own := int(hero.city_plot.get("sid", -1))
	var out: Array[Dictionary] = []
	if not bool(data().get("for_sale", true)):
		return out  # (owner 2026-12-20: no player houses in the city; houses go on the hero's land, Land)
	for p in plots(hero.world().generator):
		if int(p["sid"]) != own:
			out.append(p)
	out.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return int(a["price"]) < int(b["price"]))
	return out


## Gold to keep back for a plot before buying a deed: the cheapest plot the next house fits,
## when the hero has no plot of their own and wants one. 0 otherwise.
static func reserve(hero: Hero, size: Vector2i) -> int:
	if not bool(data().get("reserve_for_plot", true)) or not hero.city_plot.is_empty() or prefers_wilds(hero) or hero.house != null:
		return 0
	var gen := hero.world().generator
	for p in for_sale(hero):
		if house_rect(gen, p, size).has_area():
			return int(p["price"])
	return 0


static func resale_value(hero: Hero) -> int:
	return int(float(hero.city_plot.get("price", 0)) * float(data().get("resale", 0.5)))


## Buys plot `p` (selling back the old plot, if any). False if the hero can't pay.
static func buy(hero: Hero, p: Dictionary) -> bool:
	if int(hero.city_plot.get("sid", -1)) == int(p["sid"]):
		return true
	var back := resale_value(hero) if not hero.city_plot.is_empty() else 0
	if hero.gold + hero.bank_gold + back < int(p["price"]):
		return false
	if back > 0:
		hero.bank_gold += back
	Economy.pay(hero, int(p["price"]))
	hero.city_plot = {"sid": int(p["sid"]), "rect": p["rect"], "price": int(p["price"])}
	hero.stats["plots_bought"] = int(hero.stats.get("plots_bought", 0)) + 1
	hero.say("plot_bought", {"price": int(p["price"]), "district": String(p.get("district", "")).replace("_", " ")})
	return true


## Lets the plot go (the house moved off it): sold back for the resale share.
static func sell_back(hero: Hero) -> int:
	if hero.city_plot.is_empty():
		return 0
	var back := resale_value(hero)
	hero.bank_gold += back
	hero.city_plot = {}
	return back


## True if `rect` lies on the hero's own plot.
static func on_own_plot(hero: Hero, rect: Rect2i) -> bool:
	return not hero.city_plot.is_empty() and (hero.city_plot["rect"] as Rect2i).encloses(rect)
