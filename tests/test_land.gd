extends RefCounted
## The hero's land (owner 2026-12-20, scripts/economy/land.gd): houses stand only on a fenced plot of land bought
## outside the city, starting with a wood fence and a Log Cabin; more land is bought a strip at a time and the fence
## moves out to enclose it. Run from tests/run_tests.gd, e.g.
##   _run("land: ...", preload("res://tests/test_land.gd").new(self).bought_and_built)

const SEED := 7

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func _world(traits: Array = []) -> Array:
	var g := WorldCache.shared(SEED, runner.get("_world_cfg"))
	return runner.call("_combat_world", SEED, g.town.spawn_cell, traits, false)


## Every fence cell but the gate blocks (where the ground itself doesn't), the gate is open and in line with the
## house door, and the house door reaches the world outside through the gate.
func _fence_ok(hero: Hero, tag: String) -> void:
	var g := hero.world().generator
	var land := Land.rect_of(hero)
	var gate := Land.gate(hero)
	var leaks := 0
	for c in Land.fence_cells(land):
		if c != gate and g.is_walkable(c):
			leaks += 1
	_check(leaks == 0, "%s: the fence is closed all round (%d open cells)" % [tag, leaks])
	_check(g.is_walkable(gate) and gate.y == land.end.y - 1, "%s: the gate is open, in the front fence" % tag)
	if hero.house != null:
		_check(gate.x == hero.house.door().x, "%s: the gate is in line with the door" % tag)
		var start := hero.house.door_front()
		var seen := {start: true}
		var queue: Array[Vector2i] = [start]
		var out := false
		while not queue.is_empty() and not out:
			var c: Vector2i = queue.pop_back()
			if not land.has_point(c):
				out = true
				break
			for d in Land.SIDES:
				var n: Vector2i = c + d
				if not seen.has(n) and g.is_walkable(n) and g.relief_allows(c, n):
					seen[n] = true
					queue.append(n)
		_check(out, "%s: from the door the hero walks out through the gate" % tag)
	_check(hero.land_props.size() == Land.fence_cells(land).size() - _natural(hero), "%s: every fence cell is drawn (%d pieces)" % [tag, hero.land_props.size()])


func _natural(hero: Hero) -> int:
	var g := hero.world().generator
	var n := 0
	for c in Land.fence_cells(Land.rect_of(hero)):
		if c != Land.gate(hero) and int(g.structures.get(c, -1)) != WorldGenerator.Tile.BUILDING:
			n += 1
	return n


## No land, no house: the first house is a Log Cabin on a fenced plot bought outside the city, paid for on arrival.
func bought_and_built() -> void:
	var wh := _world()
	var world: WorldMap = wh[0]
	var hero: Hero = wh[1]
	var g := world.generator
	_check(Land.fits(Rect2i(Vector2i.ZERO, Land.start_size()), Housing.size_of("deed_stone_house")), "a first plot is roomy (owner 2026-12-20): a stone house fits")
	_check(Housing.next_deed(hero)["id"] == "deed_log_cabin", "the first house is the Log Cabin")
	_check(CityPlots.for_sale(hero).is_empty(), "no city plots for sale")
	hero.priorities["build"] = 60.0
	hero.gold = 0
	hero.bank_gold = 0
	hero.bag.add("deed_log_cabin")
	_check(hero.brain.build_plan("deed_log_cabin").is_empty(), "no gold: no land, no plan")
	_check(Land.reserve(hero, Housing.size_of("deed_log_cabin")) > 0, "a first plot's price is kept back before buying a deed")
	hero.plot_cache.clear()
	hero.plot_retry_at = -1.0
	hero.bank_gold = 5000
	var plan := hero.brain.build_plan("deed_log_cabin")
	var land: Rect2i = plan.get("land", Rect2i())
	_check(not plan.is_empty() and land.size == Land.start_size(), "with gold: a %s plot of land (%s)" % [Land.start_size(), land])
	if plan.is_empty():
		world.free()
		return
	_check(not land.grow(2).intersects(g.town.clearing) and Housing.plot_ok(g, land), "the land is open ground outside the city")
	var cost := Land.cost(hero, land)
	_check(cost > 0 and cost == Land.price(g, land), "the land has a price (%d)" % cost)
	_check(Land.cell_price(g, g.town.bounds.get_center() + Vector2i(0, 600)) < Land.cell_price(g, g.town.bounds.get_center() + Vector2i(0, 40)), "land is cheaper far from the city")
	hero.teleport(plan["dest"])
	hero._start(plan)
	for i in 4000:
		hero.step(0.1)
		if hero.house != null:
			break
	_check(hero.house != null, "the cabin is built (activity: %s)" % hero.activity)
	if hero.house != null:  # (owner 2026-12-20: a new home is the building and a well, on a lawn)
		_check(hero.house.furniture_count("garden_well") == 1 and hero.house.props.size() == 1, "a new home has its well and no other decorations")
		var long_grass := 0
		var wild := 0
		var lot := Land.rect_of(hero)
		for y in range(lot.position.y, lot.end.y):
			for x in range(lot.position.x, lot.end.x):
				long_grass += int(g.tile_at(Vector2i(x, y)) == WorldGenerator.Tile.TALL_GRASS)
				wild += int(Foraging.plant_at(g, Vector2i(x, y)) != "")
		_check(long_grass == 0 and wild == 0, "no long grass or wild plants on the land (%d, %d)" % [long_grass, wild])
	if hero.house == null:
		world.free()
		return
	_check(Land.rect_of(hero) == land and int(hero.land["paid"]) == cost and hero.bank_gold == 5000 - cost, "the land is owned and paid for (bank %d)" % hero.bank_gold)
	_check(hero.house.kind_name() == "Log Cabin" and land.grow(-1 - Land.margin()).encloses(hero.house.rect), "the cabin stands on the land, clear of the fence")
	_check(g.safe_rects.has(land), "the land is a safe zone")
	_fence_ok(hero, "first plot")
	var events := hero.adventure_log.entries.map(func(e: Dictionary) -> String: return e["event"])
	_check(events.has("land_bought") and events.has("house_built") and int(hero.stats.get("land_bought", 0)) == 1, "the purchase is logged and counted")
	world.free()


## More land: a strip at a time from the Home tab, the fence moved out; a bigger house grows the land to fit.
func grows() -> void:
	# The first plot now holds every house (18x18), so the growth a house forces is checked from a small plot.
	var size: Variant = Land.data()["start_size"]
	Land.data()["start_size"] = [13, 13]
	_grows_from_small()
	Land.data()["start_size"] = size


func _grows_from_small() -> void:
	var wh := _world()
	var world: WorldMap = wh[0]
	var hero: Hero = wh[1]
	var g := world.generator
	hero.bank_gold = 20000
	var land := Land.find_new(hero, Housing.size_of("deed_log_cabin"))
	_check(land.has_area() and Land.buy(hero, land), "a first plot")
	hero.bag.add("deed_log_cabin")
	Housing.place(hero, "deed_log_cabin", Land.house_rect(land, Housing.size_of("deed_log_cabin")))
	_fence_ok(hero, "cabin")
	# One strip, as the Home tab's button buys it.
	var more := Land.grow_once(hero)
	_check(more.has_area() and more.encloses(land) and more.get_area() > land.get_area(), "a strip of land to buy (%s)" % more)
	if not more.has_area():
		world.free()
		return
	var before := hero.bank_gold
	var cost := Land.cost(hero, more)
	_check(Land.buy(hero, more) and hero.bank_gold == before - cost and Land.rect_of(hero) == more, "bought for %d" % cost)
	var inner := 0
	for c in Land.fence_cells(land):
		if not Land.fence_cells(more).has(c) and not hero.house.rect.has_point(c) and not g.is_walkable(c) and Land._on_border(land, c):
			inner += 1
	_check(inner == 0, "the old fence came down where the land grew (%d cells left)" % inner)
	_check(g.safe_rects.has(more) and not g.safe_rects.has(land), "the safe zone grew with it")
	_fence_ok(hero, "grown")
	# A Stone House needs more room than a first plot: the land grows to fit when it is built.
	_check(not Land.fits(land, Housing.size_of("deed_stone_house")), "a first plot is too small for a stone house")
	_check(Land.reserve(hero, Housing.size_of("deed_keep")) > 0, "the land a keep needs is kept back before buying its deed")
	hero.bag.add("deed_stone_house")
	var site := Housing.choose_site(hero, "deed_stone_house")
	var want: Rect2i = site.get("land", Rect2i())
	_check(not site.is_empty() and Land.fits(want, Housing.size_of("deed_stone_house")) and want.encloses(more), "the land grows to fit the stone house (%s)" % want)
	if not site.is_empty():
		_check(Land.buy(hero, want), "the extra land is bought")
		Housing.place(hero, "deed_stone_house", site["rect"])
		_check(hero.house.tier() == 2 and Land.rect_of(hero).encloses(hero.house.rect), "the stone house replaces the cabin on the land")
		_fence_ok(hero, "stone house")
	world.free()


## The land and its fence come back from a save; the save holds the land.
func saved_and_loaded() -> void:
	var wh := _world()
	var world: WorldMap = wh[0]
	var hero: Hero = wh[1]
	var land := Land.find_new(hero, Housing.size_of("deed_log_cabin"))
	Land.buy(hero, land, true)
	hero.bag.add("deed_log_cabin")
	Housing.place(hero, "deed_log_cabin", Land.house_rect(land, Housing.size_of("deed_log_cabin")))
	var d := SaveGame._capture_hero(hero)
	_check((d.get("land", {}) as Dictionary).has("rect"), "the land is saved")
	var wh2 := _world()
	var world2: WorldMap = wh2[0]
	var hero2: Hero = wh2[1]
	world2.generator.structures.merge(world.generator.structures, true)  # (as a load restores the world first: the cleared trees)
	SaveGame.restore_hero(hero2, d)
	_check(Land.rect_of(hero2) == land and hero2.house != null and hero2.house.rect == hero.house.rect, "land and house restored")
	_fence_ok(hero2, "restored")
	world.free()
	world2.free()


## Saves from before land (v16): a wilds house gets its land round it, a city-plot house moves out with everything,
## a bare city plot is paid back.
func old_homes_get_land() -> void:
	# A house in the wilds, with no land: it stays, and its land is fenced round it.
	var wh := _world()
	var world: WorldMap = wh[0]
	var hero: Hero = wh[1]
	var wild := Housing.find_plot(hero, Housing.size_of("deed_cottage"))
	hero.bag.add("deed_cottage")
	Housing.place(hero, "deed_cottage", wild)
	_check(not Land.has_land(hero), "an old wilds house has no land")
	var m: Dictionary = Land.migrate(hero)
	_check(hero.house.rect == wild and Land.rect_of(hero).encloses(wild) and Land.fits(Land.rect_of(hero), wild.size) and String(m["text"]) != "", "the wilds house stays and gets its land (%s)" % Land.rect_of(hero))
	_check(int(hero.land.get("paid", -1)) == 0, "given free")
	_fence_ok(hero, "old wilds house")
	world.free()
	# A house on the city's plot: it moves out onto free land, with its storage and furniture.
	var wh2 := _world()
	var world2: WorldMap = wh2[0]
	var hero2: Hero = wh2[1]
	var g2 := world2.generator
	var p := CityPlots.plots(g2)[0]
	var r := CityPlots.house_rect(g2, p, Housing.size_of("deed_villa"))
	hero2.city_plot = {"sid": int(p["sid"]), "rect": p["rect"], "price": 330}
	hero2.bag.add("deed_villa")
	Housing.place(hero2, "deed_villa", r)
	hero2.house.add_furniture("bed")
	hero2.house.storage.add("silver_ore", 4)
	var bank := hero2.bank_gold
	var m2: Dictionary = Land.migrate(hero2)
	var land := Land.rect_of(hero2)
	_check(hero2.house != null and hero2.house.deed_id == "deed_villa" and land.encloses(hero2.house.rect) and not land.intersects(g2.town.clearing), "the city house moved out onto land (%s)" % land)
	_check(hero2.city_plot.is_empty() and hero2.bank_gold == bank and (m2["moved_from"] as Rect2i) == r, "the plot is given up for free land")
	_check(hero2.house.furniture_count("bed") == 1 and int(hero2.house.storage.items.get("silver_ore", 0)) == 4, "furniture and storage kept")
	_check(g2.is_walkable(r.get_center()) and not g2.safe_rects.has(r.grow(2)), "the old house is gone from the city")
	_fence_ok(hero2, "moved villa")
	world2.free()
	# A bare city plot: paid back.
	var wh3 := _world()
	var world3: WorldMap = wh3[0]
	var hero3: Hero = wh3[1]
	hero3.city_plot = {"sid": 1, "rect": Rect2i(0, 0, 5, 5), "price": 330}
	var b3 := hero3.bank_gold
	Land.migrate(hero3)
	_check(hero3.city_plot.is_empty() and hero3.bank_gold == b3 + 330 and not Land.has_land(hero3), "a bare city plot is paid back")
	world3.free()
