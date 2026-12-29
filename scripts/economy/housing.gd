class_name Housing
extends RefCounted
## House deeds (data/housing.json), UO style: a deed is an item, bought from the Carpenter
## or crafted with Carpentry. Placing it builds the house on open, flat land in the wilds;
## a bigger deed replaces the house, keeping its storage and furniture. The Build slider
## (and personality: Artisans and Nesters care more, Nomads less) decides how much the
## hero works toward the next deed.

const DATA_PATH := "res://data/housing.json"
const FLAT: Array[int] = [WorldGenerator.Tile.GRASS, WorldGenerator.Tile.TALL_GRASS, WorldGenerator.Tile.SAND]
const MAX_TREE_SHARE := 0.35  # trees on a plot get cleared, but not a whole forest
const WAY_OUT_DISTANCE := 6  # tiles beyond the plot the door must connect to
const PLOT_TRIES := 90

static var _data: Dictionary = {}


static func data() -> Dictionary:
	if _data.is_empty():
		_data = GameData.load_json(DATA_PATH)
	return _data


static func deeds() -> Array:
	return data().get("deeds", [])


static func deed(id: String) -> Dictionary:
	for d: Dictionary in deeds():
		if d["id"] == id:
			return d
	return {}


## Every deed in a size category (tier). Add more deeds to a tier in housing.json and
## they show up here.
static func deeds_of_tier(tier: int) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for d: Dictionary in deeds():
		if int(d["tier"]) == tier:
			out.append(d)
	return out


static func deed_of_tier(tier: int) -> Dictionary:
	var all := deeds_of_tier(tier)
	return all[0] if not all.is_empty() else {}


static func category_name(tier: int) -> String:
	for c: Dictionary in data().get("categories", []):
		if int(c["tier"]) == tier:
			return String(c["name"])
	return "Tier %d" % tier


static func tiers() -> Array[int]:
	var out: Array[int] = []
	for d: Dictionary in deeds():
		if not out.has(int(d["tier"])):
			out.append(int(d["tier"]))
	out.sort()
	return out


static func is_deed(id: String) -> bool:
	return id.begins_with("deed_") and not deed(id).is_empty()


static func furniture_list() -> Array:
	return data().get("furniture", [])


static func furniture(id: String) -> Dictionary:
	for f: Dictionary in furniture_list():
		if f["id"] == id:
			return f
	return {}


## Item definition of a deed (for bags, shops and the HUD).
static func item_def(id: String) -> Dictionary:
	var d := deed(id)
	return {"id": id, "name": "%s Deed" % String(d.get("name", "House")), "weight": 1,
		"value": int(d.get("price", 0)), "category": "deed"}


static func size_of(id: String) -> Vector2i:
	var s: Array = deed(id).get("size", [4, 4])
	return Vector2i(int(s[0]), int(s[1]))


static func tier(hero: Hero) -> int:
	return hero.house.tier() if hero.house != null else 0


## The deed the hero is working toward: their favourite in the next size category up
## (Cottage or Log Cabin first...), or {} at the top. Each hero has a stable taste:
## Artisans favour the hardest-to-make deed, Thrifty heroes the cheapest, Hoarders the
## roomiest, everyone else a personal (seeded) favourite.
static func next_deed(hero: Hero) -> Dictionary:
	if tier(hero) == 0 and not deed(Land.first_deed()).is_empty():
		return deed(Land.first_deed())  # every hero's first house is the Log Cabin (owner 2026-12-20: land plots)
	var options := deeds_of_tier(tier(hero) + 1)
	if options.size() <= 1:
		return options[0] if not options.is_empty() else {}
	var p := hero.personality
	var best := {}
	var best_score := -INF
	for d in options:
		var score := float(posmod(hash([hero.hero_name, d["id"]]), 1000)) / 1000.0
		if p.has_trait("artisan"):
			score += float(d["skill"]) / 10.0
		if p.has_trait("thrifty"):
			score -= float(d["price"]) / 100.0
		if p.has_trait("hoarder"):
			score += float(d["storage"]) / 50.0
		if score > best_score:
			best_score = score
			best = d
	return best


# --- Wanting a house --------------------------------------------------------------

## Build slider times personality, like the brain's activity weights (0 = off).
static func build_weight(hero: Hero) -> float:
	var k := clampf(1.0 - hero.personality.k("slider_obedience"), 0.3, 1.5)
	return float(hero.priorities.get("build", 0.0)) / 100.0 * pow(hero.personality.bias("build"), k)


static func wants_to_build(hero: Hero) -> bool:
	return build_weight(hero) >= 0.1 and (hero.orders == null or hero.orders.wants("home"))


## The best deed in the bag that's bigger than the current house, or "".
static func deed_in_bag(hero: Hero) -> String:
	var best := ""
	var best_tier := tier(hero)
	for id: String in hero.bag.items:
		if is_deed(id) and int(deed(id)["tier"]) > best_tier:
			best_tier = int(deed(id)["tier"])
			best = id
	return best


## Deeds travel in the bag (they're for placing, not banking): takes any back out of the
## bank. Returns how many came back.
static func keep_deeds_in_bag(hero: Hero) -> int:
	var n := 0
	for id: String in hero.bank.items.keys():
		if is_deed(id) or Gear.is_unique(id) or Gathering.is_gathering_tool(id):
			var c := hero.bank.remove(id, 9999)
			hero.bag.add(id, c)
			n += c
	return n


## Gold the hero will put toward a deed: most of their savings (houses are the big purchase).
static func build_budget(hero: Hero) -> int:
	if hero.life != null and hero.life.autonomy and hero.life.saving_hard():
		return hero.gold + hero.bank_gold  # the wish of the moment: everything goes on the house
	var frac := clampf(0.7 * hero.personality.k("spend_willingness"), 0.3, 0.95)
	return int((hero.gold + hero.bank_gold) * frac)


# --- Materials (bag, bank and house storage all count: the carpenter fetches them) ---

static func have(hero: Hero, id: String) -> int:
	var n := int(hero.bag.items.get(id, 0)) + int(hero.bank.items.get(id, 0))
	if hero.house != null:
		n += int(hero.house.storage.items.get(id, 0))
	return n


static func has_materials(hero: Hero, mats: Dictionary) -> bool:
	return missing(hero, mats).is_empty()


## What's still needed of `mats`: {id: count}.
static func missing(hero: Hero, mats: Dictionary) -> Dictionary:
	var out := {}
	for id: String in mats:
		var short := int(mats[id]) - have(hero, id)
		if short > 0:
			out[id] = short
	return out


static func _take(hero: Hero, mats: Dictionary, fraction: float = 1.0) -> void:
	for id: String in mats:
		var n := ceili(int(mats[id]) * fraction)
		n -= hero.bag.remove(id, n)
		if n > 0 and hero.house != null:
			n -= hero.house.storage.remove(id, n)
		if n > 0:
			hero.bank.remove(id, n)


## Materials the hero keeps back (not sold or used for other crafts) for the next deed
## and the next piece of furniture.
static func materials_wanted(hero: Hero) -> Dictionary:
	var out := {}
	if not wants_to_build(hero):
		return out
	if deed_in_bag(hero) == "" and can_build_deed(hero, next_deed(hero)):
		var nd := next_deed(hero)
		for id: String in nd.get("materials", {}):
			out[id] = int(out.get(id, 0)) + int(nd["materials"][id])
	if hero.house != null:
		var nf := _wanted_furniture(hero)
		for id: String in nf.get("materials", {}):
			out[id] = int(out.get(id, 0)) + int(nf["materials"][id])
	return out


## How much more the hero wants to gather `kind` ("mining", "lumberjacking") because the
## next deed needs it.
static func gather_boost(hero: Hero, kind: String) -> float:
	if not wants_to_build(hero) or deed_in_bag(hero) != "" or not can_build_deed(hero, next_deed(hero)):
		return 1.0  # buying the deed: gathering only matters for the gold it brings
	for id: String in missing(hero, next_deed(hero).get("materials", {})):
		if (kind == "lumberjacking" and id.ends_with("logs")) or (kind == "mining" and id.ends_with("_ore")):
			return 1.0 + build_weight(hero) * 1.5
	return 1.0


# --- Workshops: deeds, furniture and crafting stations ------------------------------

static func craft_chance(hero: Hero, required: float, skill_id: String = "carpentry") -> float:
	return clampf(0.5 + (hero.skills.value(skill_id) - required) / 50.0, 0.05, 0.98)


## The skill that builds a deed: Carpentry for wooden houses, Masonry for stone ones.
static func deed_skill(d: Dictionary) -> String:
	return String(d.get("craft_skill", "carpentry"))


## Deeds are bought from the Carpenter unless the hero's Carpentry or Masonry has
## reached the deed's level; then they can build it themselves from materials.
static func can_build_deed(hero: Hero, d: Dictionary) -> bool:
	return not d.is_empty() and hero.skills.value(deed_skill(d)) >= float(d.get("skill", 0))


## Once qualified, building a deed usually works; more skill makes it surer.
static func deed_build_chance(hero: Hero, d: Dictionary) -> float:
	return clampf(0.75 + (hero.skills.value(deed_skill(d)) - float(d.get("skill", 0))) / 40.0, 0.75, 0.98)


static func _furniture_skill(f: Dictionary) -> String:
	return String(f.get("skill_id", "carpentry"))


## True if the house has room for this piece and the hero wants it. Crafting stations
## (forge, workbench, loom) take a station slot and are only wanted by heroes who craft
## (the Craft slider), for a trade they practise; other furniture is always welcome.
static func _wants_piece(hero: Hero, f: Dictionary) -> bool:
	var h := hero.house
	if hero.orders != null and not hero.orders.wants("decor"):
		return false  # nothing spent on the house's insides unless asked
	if h == null or h.furniture_count(f["id"]) >= int(f.get("max", 1)):
		return false
	if String(f.get("effect", "")) == "station":
		if not Crafting.wants_to_craft(hero) or h.free_station_slots() <= 0:
			return false
		var trade := String(f.get("station", ""))
		var practised := false
		for r: Dictionary in Crafting.recipes():
			if r["station"] == trade and hero.skills.value(String(r["skill"])) > 0.0:
				practised = true
		return practised or (trade == "carpenter")
	if String(f.get("effect", "")) == "decor":
		return hero.life != null and hero.life.wants_piece(String(f["id"]))  # decorations come one wish at a time
	return true


## The next piece of furniture the hero would like from `station` (any if ""),
## ignoring materials and gold, or {}.
static func _wanted_furniture(hero: Hero, station: String = "") -> Dictionary:
	for f: Dictionary in furniture_list():
		if station != "" and String(f.get("made_at", "carpenter")) != station:
			continue
		if _wants_piece(hero, f) and (craft_chance(hero, float(f["skill"]), _furniture_skill(f)) >= 0.3 or int(f.get("price", 0)) > 0):
			return f
	return {}


## The next piece of furniture the hero can get at `station` right now:
## {piece, how ("craft" or "buy")} or {}.
static func next_furniture(hero: Hero, station: String) -> Dictionary:
	for f: Dictionary in furniture_list():
		if String(f.get("made_at", "carpenter")) != station or not _wants_piece(hero, f):
			continue
		if has_materials(hero, f["materials"]) and craft_chance(hero, float(f["skill"]), _furniture_skill(f)) >= 0.3:
			return {"piece": f, "how": "craft"}
		var price := int(f.get("price", 0))
		var budget := Economy.spend_budget(hero)
		if hero.life != null and hero.life.wants_piece(String(f["id"])):
			budget = maxi(budget, int((hero.gold + hero.bank_gold) * 0.8))  # a wish is worth digging deep for
		if price > 0 and price <= budget:
			return {"piece": f, "how": "buy"}
	return {}


## What the hero would do at a workshop for their house: "craft" or "buy" a deed (at
## the Carpenter), get "furniture" (including crafting stations), or "".
static func workshop_work(hero: Hero, station: String) -> String:
	if not wants_to_build(hero):
		return ""
	if station == "carpenter" and deed_in_bag(hero) == "":
		var nd := next_deed(hero)
		if not nd.is_empty():
			if can_build_deed(hero, nd) and has_materials(hero, nd["materials"]):
				return "craft"
			if Economy.buy_price(hero, nd["id"]) + Land.reserve(hero, size_of(nd["id"])) <= build_budget(hero):
				return "buy"  # (keeping back the price of the land to build it on)
	if hero.house != null and not next_furniture(hero, station).is_empty():
		return "furniture"
	return ""


## Shorthand for the Carpenter, where deeds come from.
static func carpenter_work(hero: Hero) -> String:
	return workshop_work(hero, "carpenter")


## Workshops with house work to do right now.
static func workshops_with_work(hero: Hero) -> Array[String]:
	var out: Array[String] = []
	for st in ["blacksmith", "carpenter", "tailor"]:
		if workshop_work(hero, st) != "":
			out.append(st)
	return out


## Everything house-related done on a workshop visit. Returns notes for the trade log.
static func do_workshop(hero: Hero, station: String) -> Array[String]:
	var notes: Array[String] = []
	var work := workshop_work(hero, station)
	if work == "craft" or work == "buy":
		var nd := next_deed(hero)
		if work == "craft":
			var c := deed_build_chance(hero, nd)
			hero.skills.use(deed_skill(nd), 30.0, hero.rng())
			if hero.rng().randf() < c:
				_take(hero, nd["materials"])
				hero.bag.add(nd["id"])
				hero.stats["deeds_crafted"] = int(hero.stats.get("deeds_crafted", 0)) + 1
				notes.append("crafted a %s" % Inventory.item_name(nd["id"]))
				hero.say("deed_crafted", {"item": Inventory.item_name(nd["id"])})
			else:
				_take(hero, nd["materials"], 0.1)
				notes.append("botched a %s" % Inventory.item_name(nd["id"]))
		elif Economy.pay(hero, Economy.buy_price(hero, nd["id"])):
			hero.bag.add(nd["id"])
			notes.append("bought a %s" % Inventory.item_name(nd["id"]))
			hero.say("deed", {"item": Inventory.item_name(nd["id"])})
	for _i in 2:
		if hero.house == null:
			break
		var pick := next_furniture(hero, station)
		if pick.is_empty():
			break
		var f: Dictionary = pick["piece"]
		var label := String(f["name"]).to_lower()
		var home := hero.house.kind_name().to_lower()
		if pick["how"] == "buy":
			if not Economy.pay(hero, int(f["price"])):
				break
			hero.house.add_furniture(f["id"])
			notes.append("bought a %s for the %s" % [label, home])
			_new_piece(hero, f)
		else:
			hero.skills.use(_furniture_skill(f), 15.0, hero.rng())
			if hero.rng().randf() < craft_chance(hero, float(f["skill"]), _furniture_skill(f)):
				_take(hero, f["materials"], maxf(0.3, 1.0 - hero.mod("fewerlogs") / 100.0))  # (a Master's Plane saves wood)
				hero.house.add_furniture(f["id"])
				notes.append("built a %s for the %s" % [label, home])
				_new_piece(hero, f)
			else:
				_take(hero, f["materials"], 0.25)
				notes.append("ruined a %s" % label)
				continue
		if String(f.get("effect", "")) == "station":
			hero.say("station_built", {"item": String(f["name"]), "home": home})
	return notes


## Shorthand: a Carpenter visit.
static func do_carpenter(hero: Hero) -> Array[String]:
	return do_workshop(hero, "carpenter")


# --- Plots and placing -------------------------------------------------------------

## True if a house can stand on `rect`: open, flat land with a clear margin, outside
## towns, locations, quarries and dungeons. Cells of `ignore` (the old house) are fine.
static func plot_ok(gen: WorldGenerator, rect: Rect2i, ignore: Rect2i = Rect2i()) -> bool:
	var cfg: Dictionary = data().get("plot", {})
	var outer := rect.grow(int(cfg.get("margin", 2)))
	if outer.intersects(gen.town.clearing.grow(4)):
		return false
	var trees := 0
	for y in range(outer.position.y, outer.end.y):
		for x in range(outer.position.x, outer.end.x):
			var c := Vector2i(x, y)
			if ignore.has_area() and ignore.has_point(c):
				continue
			if Dungeons.is_dungeon(c) or int(gen.structures.get(c, -1)) == WorldGenerator.Tile.BUILDING:
				return false
			var t := gen.tile_at(c)
			if t == WorldGenerator.Tile.TREE:
				trees += 1
			elif not FLAT.has(t):
				return false
	if trees > outer.get_area() * MAX_TREE_SHARE:
		return false
	var keep := rect.grow(int(cfg.get("keep_clear_of_pois", 6)))
	var probes: Array[Vector2i] = [keep.position, keep.end - Vector2i.ONE, Vector2i(keep.position.x, keep.end.y - 1),
		Vector2i(keep.end.x - 1, keep.position.y), rect.get_center()]
	for y in range(outer.position.y, outer.end.y, 2):
		probes.append(Vector2i(outer.position.x, y))
		probes.append(Vector2i(outer.end.x - 1, y))
	for p in probes:
		if not gen.pois.poi_at(p).is_empty() or gen.is_quarry(p):
			return false
	return _door_has_way_out(gen, rect, outer, ignore)


## With the house standing, can someone get from its door out into the wider world?
## (Trees round a small clearing could otherwise seal the hero in.) Flood fill from the
## door over walkable land, counting the cleared margin as open, until it escapes a box
## a few tiles bigger than the plot.
static func _door_has_way_out(gen: WorldGenerator, rect: Rect2i, outer: Rect2i, ignore: Rect2i) -> bool:
	var box := outer.grow(WAY_OUT_DISTANCE)
	var start := Vector2i(rect.position.x + rect.size.x / 2, rect.end.y)
	var seen := {start: true}
	var queue: Array[Vector2i] = [start]
	while not queue.is_empty():
		var c: Vector2i = queue.pop_back()
		if not box.has_point(c):
			return true
		for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			var n := c + d
			if seen.has(n) or rect.has_point(n):
				continue
			seen[n] = true
			var open := outer.has_point(n) or (ignore.has_area() and ignore.has_point(n)) or gen.is_walkable(n)
			if open:
				queue.append(n)
	return false


## Picks a plot for a house of `size`. Where depends on personality: Homebodies settle
## close to town, Loners and wanderers far out, Thrill-seekers don't mind danger.
## An upgrade (`ignore` = the old house) tries to stay on the same spot.
## Returns an empty Rect2i if nothing suitable was found.
static func find_plot(hero: Hero, size: Vector2i, ignore: Rect2i = Rect2i(), extra_ok: Callable = Callable()) -> Rect2i:
	var gen := hero.world().generator
	var cfg: Dictionary = data().get("plot", {})
	var p := hero.personality
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([gen.world_seed, "plot", hero.hero_name, size.x, size.y, ignore.position.x, ignore.position.y])
	var anchor: Vector2i
	var far_anchor := Vector2i.ZERO  # (the fallback's: well outside the city on that side)
	var tries: Array[Rect2i] = []
	if ignore.has_area():
		anchor = ignore.get_center()
		tries.append(Rect2i(ignore.end - size, size))  # same front corner
		tries.append(Rect2i(ignore.position, size))
		tries.append(Rect2i(anchor - size / 2, size))
	else:
		var town_center := gen.town.bounds.get_center()
		var dir := Vector2(hero.cell - town_center)
		if dir.length() < 4.0:
			dir = Vector2.RIGHT.rotated(rng.randf() * TAU)
		dir = dir.normalized().rotated(rng.randf_range(-0.7, 0.7))
		var edge := maxf(gen.town.clearing.size.x, gen.town.clearing.size.y) / 2.0
		var dist := maxf(float(cfg.get("min_town_distance", 30)), edge + p.k("home_distance"))
		anchor = town_center + Vector2i((dir * dist).round())
		far_anchor = town_center + Vector2i((dir * (edge * 1.5 + 30.0)).round())
	var radius := float(cfg.get("search_radius", 45))
	for i in PLOT_TRIES:
		var r := radius * float(i + 1) / PLOT_TRIES
		var c := anchor + Vector2i(roundi(rng.randf_range(-r, r)), roundi(rng.randf_range(-r, r)))
		tries.append(Rect2i(c - size / 2, size))
	var best := Rect2i()
	var best_score := -INF
	var danger_pref := p.k("biome_danger_pref")
	for i in tries.size():
		var rect := tries[i]
		if not plot_ok(gen, rect, ignore) or (extra_ok.is_valid() and not bool(extra_ok.call(rect))):
			continue
		var c := rect.get_center()
		var score := -Vector2(c - anchor).length() - gen.danger_at(c) * 8.0 * (0.5 - danger_pref)
		if ignore.has_area() and i < 3:
			score += 1000.0  # staying put beats moving house
		if score > best_score:
			best_score = score
			best = rect
		if ignore.has_area() and i < 3:
			break
	if not best.has_area() and not ignore.has_area():
		best = find_plot_near(gen, size, far_anchor, 320, extra_ok)  # (a swamp or lake on that side of the city: the nearest open ground instead)
	return best


## The open wilds spot nearest to `anchor` for a house of `size` (a save moving a house out of a
## city that changed, SaveGame): rings outwards, so it is deterministic and as near as the rules allow.
## Rect2i() if nothing within `limit` tiles.
static func find_plot_near(gen: WorldGenerator, size: Vector2i, anchor: Vector2i, limit: int = 400, extra_ok: Callable = Callable()) -> Rect2i:
	for r in range(0, limit, 2):
		var best := Rect2i()
		var best_d := INF
		var step := maxi(2, r / 8)
		for i in range(-r, r + 1, step):
			for c: Vector2i in [anchor + Vector2i(i, -r), anchor + Vector2i(i, r), anchor + Vector2i(-r, i), anchor + Vector2i(r, i)]:
				var rect := Rect2i(c - size / 2, size)
				var dist := Vector2(c - anchor).length()
				if dist < best_d and plot_ok(gen, rect) and (not extra_ok.is_valid() or bool(extra_ok.call(rect))):
					best = rect
					best_d = dist
		if best.has_area():
			return best
	return Rect2i()


## Where the house from `deed_id` would go (owner 2026-12-20: houses only on the hero's own fenced land outside the
## city, never in the city): on the hero's land when the house fits there, else on that land grown strip by strip,
## else (no land yet) on a first plot found in the wilds. The land must be affordable (the deed is already in the bag).
## {rect (the house), sid (-1), land (the land it needs, the hero's own or to buy), cost (gold for that land)} or {}.
static func choose_site(hero: Hero, deed_id: String) -> Dictionary:
	var size := size_of(deed_id)
	if hero.house != null and int(deed(deed_id).get("tier", 0)) <= hero.house.tier() and bool(CityPlots.data().get("upgrade", {}).get("never_downsize", true)):
		return {}  # a house is only ever replaced by a bigger one (never torn down for a smaller)
	var land := Land.rect_of(hero)
	if land.has_area() and not Land.fits(land, size):
		land = Land.grow_for(hero, size)
	elif not land.has_area():
		land = Land.find_new(hero, size)
	if not land.has_area():
		return {}  # no room to grow, or no open land nearby: the brain looks again later
	var cost := Land.cost(hero, land)
	if cost > hero.gold + hero.bank_gold:
		return {}  # saving up for the land
	return {"rect": Land.house_rect(land, size), "sid": -1, "land": land, "cost": cost}


## True if a house can still go on `rect` on `land` (the hero's own, or land still to be bought there).
static func site_ok(hero: Hero, rect: Rect2i, _sid: int = -1, land: Rect2i = Rect2i()) -> bool:
	if not land.has_area():
		land = Land.rect_of(hero)
	if not land.has_area() or not land.grow(-1 - Land.margin()).encloses(rect):
		return false
	return Land.land_ok(hero, land) and Land.cost(hero, land) <= hero.gold + hero.bank_gold


## Builds the house from `deed_id` on `rect` (replacing the old one, whose storage and
## furniture move over). Consumes the deed.
static func place(hero: Hero, deed_id: String, rect: Rect2i) -> House:
	var world := hero.world()
	var gen := world.generator
	var old: House = hero.house
	var h := House.new(deed_id, rect)
	h.built_at = hero.clock
	h.side = _side_for(gen, rect)
	if old != null:
		h.furniture = old.furniture.duplicate()
		h.storage.items = old.storage.items
		if not CityPlots.plot_holding(gen, old.rect).is_empty():
			world.clear_structure(old.rect)  # the plot's own ground comes back
		else:
			world.set_structure(old.rect, WorldGenerator.Tile.GRASS)  # the old footprint stays cleared
		gen.safe_rects.erase(old.rect.grow(int(data().get("plot", {}).get("margin", 2))))
		if old.node != null and is_instance_valid(old.node):
			old.node.queue_free()
		for pr in old.props:
			if is_instance_valid(pr):
				pr.queue_free()
	if old == null:
		h.add_furniture("garden_well")  # (a new home is just the building and its well, owner 2026-12-20)
	h.storage.capacity = h.capacity()
	h.level = gen.height_at(rect.position)
	var in_city := false  # (houses stand only on the hero's land, outside the city: owner 2026-12-20)
	# Clear trees from the plot's margin (in the wilds), then build.
	var cleared: Array[Vector2i] = []
	var outer := rect.grow(int(data().get("plot", {}).get("margin", 2)))
	for y in range(outer.position.y, outer.end.y):
		for x in range(outer.position.x, outer.end.x):
			if not in_city and gen.tile_at(Vector2i(x, y)) == WorldGenerator.Tile.TREE:
				cleared.append(Vector2i(x, y))
	world.set_structure_cells(cleared, WorldGenerator.Tile.GRASS)
	world.set_structure(rect, WorldGenerator.Tile.BUILDING)
	open_interior(world, h)
	if rect.has_point(hero.cell):
		hero.teleport(rect.position + Vector2i(rect.size.x / 2, rect.size.y))  # step out of the doorway
	gen.safe_rects.append(rect.grow(int(data().get("plot", {}).get("margin", 2))))
	world.reveal_rect(rect.grow(3))
	var node := Building.new()
	gen.upstairs.add_house(h.building_info(hero.hero_name))
	node.setup(world, h.building_info(hero.hero_name))
	world.add_child(node)
	h.node = node
	hero.house = h
	hero.bag.remove(deed_id, 1)
	if Land.rect_of(hero).encloses(rect):
		Land.lay_fence(hero)  # (the gate in line with the new door)
	sync_props(hero)
	return h


## Puts what the hero is keeping (not selling) into house storage, while it fits.
## Bandages and deeds stay in the bag. Returns {count, value}.
static func store(hero: Hero) -> Dictionary:
	var h: House = hero.house
	if h == null:
		return {"count": 0, "value": 0}
	var sale := Economy.for_sale(hero)
	var moved := 0
	var value := 0
	for id: String in hero.bag.items.keys():
		if id == "bandage" or is_deed(id) or Gear.is_unique(id) or Gathering.is_gathering_tool(id) or Inventory.category(id) == "quest":
			continue
		var keep := int(hero.bag.items[id]) - int(sale.get(id, 0))
		var w := float(Inventory.item_def(id)["weight"])
		var room := int(floor((h.storage.capacity - h.storage.weight()) / maxf(0.01, w)))
		var n := mini(keep, room)
		if n <= 0:
			continue
		hero.bag.remove(id, n)
		h.storage.add(id, n)
		moved += n
		value += int(Inventory.item_def(id)["value"]) * n
	return {"count": moved, "value": value}


## Weight of what `store` would put away right now (ignoring storage room).
static func storable_weight(hero: Hero) -> float:
	if hero.house == null:
		return 0.0
	var sale := Economy.for_sale(hero)
	var w := 0.0
	for id: String in hero.bag.items:
		if id == "bandage" or is_deed(id) or Gear.is_unique(id) or Gathering.is_gathering_tool(id) or Inventory.category(id) == "quest":
			continue
		w += float(Inventory.item_def(id)["weight"]) * (int(hero.bag.items[id]) - int(sale.get(id, 0)))
	return w


## Rebuilds the hero's house from a save (the world's structures and safe zones are
## restored separately; this brings back the house itself and its drawing).
static func restore(hero: Hero, deed_id: String, rect: Rect2i, storage: Dictionary, furniture_counts: Dictionary, built_at: float) -> House:
	var h := House.new(deed_id, rect)
	h.furniture = furniture_counts.duplicate()
	h.side = _side_for(hero.world().generator, rect)
	h.storage.items = storage.duplicate()
	h.storage.capacity = h.capacity()
	h.built_at = built_at
	var world := hero.world()
	h.level = world.generator.height_at(rect.position)
	if h.side != "+y":
		world.set_structure(Rect2i(Vector2i(rect.position.x + rect.size.x / 2, rect.end.y - 1), Vector2i.ONE), WorldGenerator.Tile.BUILDING)  # (an old front door, from before doors faced the street)
	open_interior(world, h)  # (houses from before they had insides open up too)
	world.generator.upstairs.add_house(h.building_info(hero.hero_name))
	var node := Building.new()
	node.setup(world, h.building_info(hero.hero_name))
	world.add_child(node)
	h.node = node
	hero.house = h
	sync_props(hero)
	return h


# --- Decorating ----------------------------------------------------------------------

## A new piece has gone into the house: put garden pieces outside, and let the hero enjoy it.
static func _new_piece(hero: Hero, f: Dictionary) -> void:
	sync_props(hero)
	if String(f.get("effect", "")) == "decor" or String(f.get("effect", "")) == "rest":
		if hero.life != null:
			hero.life.on_decorated(String(f["name"]))
		hero.say("life", {"text": "%s steps back to admire the new %s. The %s feels more like home (%s)." % [
			hero.hero_name, String(f["name"]).to_lower(), hero.house.kind_name().to_lower(), hero.house.comfort_word().to_lower()]})


## The piece the hero would wish for next: something it has room for, can make or afford
## before too long, cheapest and most comforting first, with a personal quirk. {} if none.
static func wish_piece(hero: Hero) -> Dictionary:
	var h := hero.house
	if h == null:
		return {}
	var best: Dictionary = {}
	var best_score := -INF
	var budget := float(hero.gold + hero.bank_gold)
	for f: Dictionary in furniture_list():
		if h.furniture_count(String(f["id"])) >= int(f.get("max", 1)):
			continue
		var effect := String(f.get("effect", ""))
		if effect == "station" or effect == "none":
			continue
		var price := float(f.get("price", 0))
		var can_make := has_materials(hero, f["materials"]) and craft_chance(hero, float(f["skill"]), _furniture_skill(f)) >= 0.3
		if not can_make and (price <= 0.0 or price > budget * 2.0 + 150.0):
			continue  # out of reach for now
		var value := float(f.get("comfort", 2.0)) + (1.5 if effect == "rest" else 0.0) + (1.0 if effect == "storage" else 0.0)
		var quirk := float(posmod(hash([hero.hero_name, f["id"]]), 100)) / 100.0  # every hero has their own taste
		var score := value * 1.2 - price / 150.0 + quirk * 1.5 + (1.0 if can_make else 0.0)
		if score > best_score:
			best_score = score
			best = f
	return best


## Stands the garden pieces (flower beds, lantern, bench...) round the house.
static func sync_props(hero: Hero) -> void:
	var h := hero.house
	if h == null:
		return
	for pr in h.props:
		if is_instance_valid(pr):
			pr.queue_free()
	h.props.clear()
	if h.node != null and is_instance_valid(h.node):
		h.node.info["home"] = h.furniture.duplicate()
	var world := hero.world()
	var gen := world.generator
	gen.hero_doorstep = h.door_front()
	world.refresh_cells(Rect2i(h.door_front() - Vector2i.ONE, Vector2i(3, 3)), true)
	_furnish_inside(hero)
	# Spots: the garden in front of the house (the two sides facing the viewer), one and two
	# cells out from the walls, never in the doorway. Round the back only when that is full.
	var door := h.door_front()
	var land := Land.rect_of(hero)
	var lot: Rect2i = land.grow(-1) if land.encloses(h.rect) else Rect2i()  # inside the fence only
	var front: Array[Vector2i] = []
	var back: Array[Vector2i] = []
	for g in [1, 2]:
		var ring := h.rect.grow(g)
		for x in range(ring.position.x, ring.end.x):
			front.append(Vector2i(x, ring.end.y - 1))
			back.append(Vector2i(x, ring.position.y))
		for y in range(ring.position.y, ring.end.y - 1):
			front.append(Vector2i(ring.end.x - 1, y))
			back.append(Vector2i(ring.position.x, y))
	# A fixed shuffle per house, so pieces keep their places from one visit to the next.
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([h.rect.position.x, h.rect.position.y])
	for i in range(front.size() - 1, 0, -1):
		var j := rng.randi_range(0, i)
		var tmp := front[i]
		front[i] = front[j]
		front[j] = tmp
	var free: Array[Vector2i] = []
	var taken := {}
	for c in front + back:
		if lot.has_area() and absi(c.x - door.x) <= 1 and c.y >= door.y:
			continue  # the path from the door to the gate
		if (h.side == "+y" and absi(c.x - door.x) <= 1 and c.y >= door.y) or (h.side == "+x" and absi(c.y - door.y) <= 1 and c.x >= door.x):
			continue  # keep the path to the door clear
		if taken.has(c) or not gen.is_walkable(c) or (lot.has_area() and not lot.has_point(c)):
			continue
		# Not shoulder to shoulder: leave a gap between pieces where there is room.
		if taken.has(c + Vector2i(1, 0)) or taken.has(c - Vector2i(1, 0)) or taken.has(c + Vector2i(0, 1)) or taken.has(c - Vector2i(0, 1)):
			continue
		taken[c] = true
		free.append(c)
	var k := 0
	for f: Dictionary in furniture_list():
		var kind := String(f.get("outside", ""))
		if kind == "":
			continue
		for _n in h.furniture_count(String(f["id"])):
			if k >= free.size():
				return
			# The well has its own place in the front yard, beside the path, where it is seen.
			var at := free[k]
			var yard := door + Vector2i(-3, 1)
			if kind == "well" and h.side == "+y" and lot.has_point(yard) and gen.is_walkable(yard) and not free.slice(0, k).has(yard):
				at = yard
				var later := free.find(yard)
				if later > k:
					free[later] = free[k]  # (nothing else goes where the well stands)
			var prop := PropArt.new()
			prop.setup(world, at, kind)
			world.add_child(prop)
			h.props.append(prop)
			k += 1


# --- Inside the house ---------------------------------------------------------------------------
# A house has walls round the edge, a walkable floor and an open doorway, like a town shop; the
# walls are cut away while the hero is inside. Furniture that isn't for the garden stands on the
# floor: along the back wall first, then the side walls, leaving the doorway, the spot just
# inside it and the way in clear.

## Indoor pieces and how they're drawn (PropArt kinds).
const INDOOR_ART := {
	"bed": "bed", "storage_chest": "chest", "forge": "forge", "workbench": "workbench", "loom": "loom",
	"trophy_rack": "armor_stand", "table_chairs": "table_chairs", "rug": "rug", "curtains": "curtains",
	"bookshelf": "bookshelf", "hearth": "hearth", "painting": "painting",
}


## The door wall for a house on `rect`: toward the street on a city plot, else the front-left wall.
static func _side_for(gen: WorldGenerator, rect: Rect2i) -> String:
	var p := CityPlots.plot_holding(gen, rect)
	return CityPlots.door_side(p, rect) if not p.is_empty() else "+y"


## Makes the floor inside the walls (and the doorway) walkable.
static func open_interior(world: WorldMap, h: House) -> void:
	var inner := h.interior()
	if not inner.has_area():
		return
	world.set_structure(inner, WorldGenerator.Tile.FLOOR)
	world.set_structure(Rect2i(h.door(), Vector2i.ONE), WorldGenerator.Tile.FLOOR)


## Floor spots for furniture, best first: the back wall from the middle out, then the sides.
static func indoor_spots(h: House) -> Array[Vector2i]:
	var inner := h.interior()
	var inside := h.inside()
	var back: Array[Vector2i] = []
	var sides: Array[Vector2i] = []
	for y in range(inner.position.y, inner.end.y):
		for x in range(inner.position.x, inner.end.x):
			var c := Vector2i(x, y)
			if (h.side == "+y" and c.x == inside.x and c.y >= inside.y - 1) or (h.side == "+x" and c.y == inside.y and c.x >= inside.x - 1):
				continue  # the way in, and the spot inside the door
			if h.stories() >= 2 and (c == inner.position or c == inner.position + Vector2i(0, 1)):
				continue  # the stairs, and the step off them
			if y == inner.position.y:
				back.append(c)
			elif x == inner.position.x or x == inner.end.x - 1:
				sides.append(c)
	var mid := float(inner.position.x + inner.end.x - 1) / 2.0
	back.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return absf(a.x - mid) < absf(b.x - mid))
	sides.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return a.y < b.y)
	var out: Array[Vector2i] = []
	out.append_array(back)
	out.append_array(sides)
	return out


static func _furnish_inside(hero: Hero) -> void:
	var h := hero.house
	var world := hero.world()
	var spots := indoor_spots(h)
	var k := 0
	var tall := h.stories() >= 2
	if tall:
		var st := PropArt.new()
		st.setup(world, Upstairs.stairs(h.building_info(hero.hero_name), 0), "stairs")
		world.add_child(st)
		h.props.append(st)
	for f: Dictionary in furniture_list():
		var id := String(f["id"])
		if String(f.get("outside", "")) != "" or not INDOOR_ART.has(id):
			continue
		if tall and id == "bed":
			continue  # the bed is upstairs, in the bedroom
		for _n in h.furniture_count(id):
			if k >= spots.size():
				return
			var prop := PropArt.new()
			prop.setup(world, spots[k], String(INDOOR_ART[id]))
			world.add_child(prop)
			h.props.append(prop)
			k += 1
