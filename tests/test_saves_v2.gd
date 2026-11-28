extends RefCounted
## Save version 2 and city house plots (roadmap 14.7), run from tests/run_tests.gd, e.g.
##   _run("saves v2: ...", preload("res://tests/test_saves_v2.gd").new(self).v1_save_migrates)
## `runner` is the test runner (its _check, _combat_world and configs).

const SEED := 7
const PATH := "user://test_save_v1.dat"

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


## [world, hero] with no monsters, the hero at `at` (default: the city spawn).
func _world(at: Vector2i = Vector2i(999999, 999999), traits: Array = []) -> Array:
	var g := WorldGenerator.new(SEED, runner.get("_world_cfg"))
	return runner.call("_combat_world", SEED, g.town.spawn_cell if at.x == 999999 else at, traits, false)


## A version-1 save as the game wrote it before the city: the v2 capture minus what 14.7
## added (city_plot), version 1, the hero standing where a city building now is, a house in
## the middle of the city (the old town's surroundings), the horse at the old Stables and a
## plot picked for the next deed.
func _v1_fixture(world: WorldMap, hero: Hero, house_rect: Rect2i) -> Dictionary:
	var t := world.generator.town
	hero.skills.values["mining"] = 55.5
	hero.gold = 321
	hero.bank_gold = 7654
	hero.bag.add("iron_ore", 9)
	hero.bank.add("logs", 120)
	hero.stats["monsters_killed"] = 42
	hero.horse = {"name": "Bramble", "where": "stables", "stable": Vector2i(-3, 4)}
	var data := SaveGame.capture(world, hero, 1000.0)
	data["version"] = 1
	var h: Dictionary = data["hero"]
	h.erase("city_plot")
	var inside := Vector2i.ZERO
	for b in t.buildings:
		if not bool(b.get("plot", false)) and (b["rect"] as Rect2i).get_area() >= 25:
			inside = (b["rect"] as Rect2i).get_center()
			break
	h["cell"] = inside
	h["plot_cache"] = {"deed_stone_house": Rect2i(3, 3, 6, 6)}
	h["house"] = {"deed": "deed_cottage", "rect": house_rect, "storage": {"silver_ore": 7}, "furniture": {"bed": 1, "rug": 2}, "built_at": 50.0}
	# The old house's walls were world structures, saved with the world.
	var w: Dictionary = data["world"]
	var st: Dictionary = w["structures"]
	for y in range(house_rect.position.y, house_rect.end.y):
		for x in range(house_rect.position.x, house_rect.end.x):
			st[Vector2i(x, y)] = WorldGenerator.Tile.BUILDING
	(w["safe_rects"] as Array).append(house_rect.grow(2))
	return data


func _write_raw(data: Dictionary) -> void:
	var f := FileAccess.open(PATH, FileAccess.WRITE)
	f.store_var(data)
	f.close()


## Reads a v1 save from disk into a fresh world and hero, as main.gd does.
func _load(path: String) -> Array:
	var data := SaveGame.read(path)
	_check(not data.is_empty(), "the v1 save reads")
	if data.is_empty():
		return []
	var g2 := WorldGenerator.new(int(data["seed"]), runner.get("_world_cfg"))
	var world2: WorldMap = runner.call("_make_world", g2)
	SaveGame.restore_world(world2, data["world"])
	var hero2 := Hero.new()
	world2.add_child(hero2)
	hero2.setup(world2, (data["hero"] as Dictionary)["cell"], (runner.get("_hero_cfg") as Dictionary).duplicate(true), int(data["seed"]))
	SaveGame.restore_hero(hero2, data["hero"])
	return [world2, hero2, data]


## A v1 save loads, keeps progress, wakes at the city spawn; the old house in the city is
## refunded (storage to the bank, furniture paid back, the deed back in the bag).
func v1_save_migrates() -> void:
	var wh := _world()
	var world: WorldMap = wh[0]
	var hero: Hero = wh[1]
	var t := world.generator.town
	var old_house := Rect2i(t.spawn_cell + Vector2i(6, 6), Vector2i(5, 5))  # where the old town stood
	var fixture := _v1_fixture(world, hero, old_house)
	_write_raw(fixture)
	var loaded := _load(PATH)
	if loaded.is_empty():
		world.free()
		return
	var world2: WorldMap = loaded[0]
	var hero2: Hero = loaded[1]
	var data: Dictionary = loaded[2]
	var g2 := world2.generator
	_check(int(data["version"]) == SaveGame.VERSION and int(data["migrated_from"]) == 1, "migrated to version %d" % SaveGame.VERSION)
	# Progress kept.
	_check(hero2.hero_name == hero.hero_name, "name kept")
	_check(is_equal_approx(hero2.skills.value("mining"), 55.5), "skills kept")
	_check(hero2.gold == 321, "gold kept (%d)" % hero2.gold)
	_check(int(hero2.bag.items.get("iron_ore", 0)) == 9 and int(hero2.bank.items.get("logs", 0)) == 120, "bag and bank kept")
	_check(int(hero2.stats["monsters_killed"]) == 42, "stats kept")
	_check(hero2.adventure_log.entries.size() >= hero.adventure_log.entries.size(), "log kept")
	# The old house: refunded, the deed back for a fresh plot.
	_check(hero2.house == null, "the old house in the city is taken down")
	_check(hero2.bag.has("deed_cottage"), "the deed is back in the bag")
	_check(int(hero2.bank.items.get("silver_ore", 0)) == 7, "its storage went to the bank")
	var refund := int(Housing.furniture("bed")["price"]) + 2 * int(Housing.furniture("rug")["price"])
	_check(hero2.bank_gold == 7654 + refund, "furniture refunded (%d, want %d)" % [hero2.bank_gold, 7654 + refund])
	_check(not g2.structures.has(old_house.get_center()) and not g2.safe_rects.has(old_house.grow(2)), "the old walls are gone from the city")
	_check(not hero2.horse.has("stable") and String(hero2.horse.get("name", "")) == "Bramble", "the horse kept, its old stable dropped")
	_check(not hero2.plot_cache.has("deed_stone_house"), "old plot choices dropped")
	# The spawn.
	_check(hero2.cell == g2.town.spawn_cell, "at the city spawn (%s, want %s)" % [hero2.cell, g2.town.spawn_cell])
	_check(g2.is_walkable(hero2.cell) and g2.town.building_at(hero2.cell).is_empty(), "the spawn is open ground")
	_check(not g2.town.service_nearest("bank", hero2.cell).is_empty(), "the bank can be reached from the spawn")
	# The fresh plot offer: the hero has a deed and plans to build it on a city plot.
	hero2.priorities["build"] = 60.0
	var plan := hero2.brain.build_plan("deed_cottage")
	_check(not plan.is_empty() and int(plan.get("city_plot", -1)) >= 0, "a city plot is offered for the deed (plan %s)" % plan.get("label", "none"))
	# Saving again writes the current version with the plot field.
	var again := SaveGame.capture(world2, hero2, 2000.0)
	_check(int(again["version"]) == SaveGame.VERSION and (again["hero"] as Dictionary).has("city_plot"), "saved again as the current version")
	SaveGame.delete(PATH)
	world.free()
	world2.free()


## A v1 house far out in the wilds still fits: it stays, with its storage and furniture.
func v1_wild_house_kept() -> void:
	var wh := _world()
	var world: WorldMap = wh[0]
	var hero: Hero = wh[1]
	hero.priorities["build"] = 60.0
	# (a version-1 save loads in the old biome scale: pick the plot on that terrain, well out from the city)
	WorldGenerator.biome_scale = 1
	var old_gen := WorldGenerator.new(world.generator.world_seed, runner.get("_world_cfg"))
	var rect := Housing.find_plot_near(old_gen, Housing.size_of("deed_cottage"), Vector2i(330, 40), 300)
	WorldGenerator.biome_scale = WorldGenerator.BIOME_SCALE_CURRENT
	_check(rect.has_area(), "a wild plot")
	var fixture := _v1_fixture(world, hero, rect)
	_write_raw(fixture)
	var loaded := _load(PATH)
	if loaded.is_empty():
		world.free()
		return
	var hero2: Hero = loaded[1]
	_check(hero2.house != null and hero2.house.rect == rect, "the wild house stands")
	if hero2.house != null:
		_check(int(hero2.house.storage.items.get("silver_ore", 0)) == 7 and hero2.house.furniture_count("rug") == 2, "its contents kept")
	_check(not hero2.bag.has("deed_cottage"), "no spare deed")
	_check(hero2.cell == (loaded[0] as WorldMap).generator.town.spawn_cell, "still wakes at the city spawn")
	SaveGame.delete(PATH)
	world.free()
	(loaded[0] as WorldMap).free()


## Unknown versions are refused; a v2 save reads without migration.
func versions() -> void:
	_write_raw({"version": 0, "hero": {}, "world": {}})
	_check(SaveGame.read(PATH).is_empty(), "version 0 refused")
	_write_raw({"version": SaveGame.VERSION + 1, "hero": {}, "world": {}})
	_check(SaveGame.read(PATH).is_empty(), "a newer version refused")
	_write_raw({"version": SaveGame.VERSION, "seed": 7, "hero": {"cell": Vector2i(1, 2)}, "world": {}})
	var d := SaveGame.read(PATH)
	_check(not d.is_empty() and not d.has("migrated_from"), "the current version reads as is")
	SaveGame.delete(PATH)


## Plots for sale exist in the city, lie on open ground the hero can walk to from the spawn,
## are priced from data (cheaper on lower land value), and reading them leaves the layout alone.
func plots_exist() -> void:
	BuildingShape.set_layout_version(BuildingShape.CURRENT)  # (the saves read just before may have set an older layout: it builds the dense city)
	SettlementTown.clear_caches()
	var g := WorldGenerator.new(SEED, runner.get("_world_cfg"))
	var t := g.town
	var before := t.layout.layout_hash()
	var plots := CityPlots.plots(g)
	_check(plots.size() == 1, "seed 7 has one plot for sale (%d)" % plots.size())
	var reach := _walk_field(g, t.spawn_cell, t.bounds.grow(4))
	var fits := 0
	for p in plots:
		var r: Rect2i = p["rect"]
		var open := 0
		for y in range(r.position.y, r.end.y):
			for x in range(r.position.x, r.end.x):
				if g.is_walkable(Vector2i(x, y)):
					open += 1
		_check(open == r.get_area(), "plot %d: every cell open ground (%d / %d)" % [p["sid"], open, r.get_area()])
		_check(reach.has(p["door_front"]), "plot %d: its street front reached from the spawn" % p["sid"])
		_check(float(p["land_value"]) < 0.6, "plot %d on low-value land (%.2f)" % [p["sid"], p["land_value"]])
		_check(int(p["price"]) == CityPlots.price_for(r, float(p["land_value"])) and int(p["price"]) > 0, "plot %d priced from data" % p["sid"])
		var hr := CityPlots.house_rect(g, p, Housing.size_of("deed_cottage"))
		if hr.has_area():
			fits += 1
			var door := Vector2i(hr.position.x + hr.size.x / 2, hr.end.y)
			_check(r.encloses(hr), "plot %d: the cottage stays on the lot" % p["sid"])
			_check(reach.has(door) or _walk_field(g, door, r.grow(12), hr).has(p["door_front"]), "plot %d: the cottage door reaches the street" % p["sid"])
	_check(fits == plots.size(), "a cottage fits on every plot (%d)" % fits)
	var r0 := Rect2i(0, 0, 8, 8)
	_check(CityPlots.price_for(r0, 0.1) < CityPlots.price_for(r0, 0.5), "lower land value, lower price")
	_check(t.layout.layout_hash() == before, "the layout hash is unchanged")


## Buying: the hero pays, owns the plot, builds the deed on it through the brain, the house
## is reachable and saved/restored with the plot. A Loner stays in the wilds.
func plot_bought_and_built() -> void:
	var wh := _world()
	var world: WorldMap = wh[0]
	var hero: Hero = wh[1]
	var g := world.generator
	var before := g.town.layout.layout_hash()
	hero.priorities["build"] = 60.0
	hero.gold = 0
	hero.bank_gold = 0
	hero.bag.add("deed_cottage")
	var poor := hero.brain.build_plan("deed_cottage")
	_check(poor.is_empty() or int(poor.get("city_plot", -1)) < 0, "no gold: no city plot")
	hero.plot_cache.clear()
	hero.plot_retry_at = -1.0
	hero.bank_gold = 5000
	var plan := hero.brain.build_plan("deed_cottage")
	_check(not plan.is_empty() and int(plan.get("city_plot", -1)) >= 0, "with gold: a city plot")
	if plan.is_empty() or int(plan.get("city_plot", -1)) < 0:
		world.free()
		return
	var p := CityPlots.plot(g, int(plan["city_plot"]))
	_check(p == CityPlots.for_sale(hero).filter(func(q: Dictionary) -> bool: return CityPlots.house_rect(g, q, Housing.size_of("deed_cottage")).has_area())[0], "the cheapest fitting plot")
	hero._start(plan)
	for i in 8000:
		hero.step(0.1)
		if hero.house != null:
			break
	_check(hero.house != null, "house built on the plot (activity: %s)" % hero.activity)
	if hero.house == null:
		world.free()
		return
	_check(int(hero.city_plot.get("sid", -1)) == int(p["sid"]), "the plot is owned")
	_check(hero.bank_gold == 5000 - int(p["price"]), "paid %d for it (bank %d)" % [p["price"], hero.bank_gold])
	_check((p["rect"] as Rect2i).encloses(hero.house.rect), "the house is on the plot")
	_check(hero.house.level == int(p["level"]), "drawn at the plot's level")
	_check(g.is_walkable(hero.house.door_front()) and g.is_walkable(hero.house.inside()), "door and floor open")
	var reach := _walk_field(g, g.town.spawn_cell, g.town.bounds.grow(4))
	_check(reach.has(hero.house.door_front()), "the house door reached from the spawn")
	_check(int(hero.stats.get("plots_bought", 0)) == 1, "plot purchase counted")
	_check(hero.adventure_log.entries.any(func(e: Dictionary) -> bool: return String(e["event"]) == "plot_bought"), "plot purchase logged")
	_check(g.town.layout.layout_hash() == before, "the layout hash is unchanged")
	_check(not CityPlots.for_sale(hero).any(func(q: Dictionary) -> bool: return int(q["sid"]) == int(p["sid"])), "an owned plot is not for sale")
	# Upgrade: a Stone House goes on the same plot if it fits; storage carries over.
	hero.house.storage.add("silver_ore", 3)
	hero.bag.add("deed_stone_house")
	var up := hero.brain.build_plan("deed_stone_house")
	if not up.is_empty() and int(up.get("city_plot", -1)) == int(p["sid"]):
		hero._start(up)
		for i in 8000:
			hero.step(0.1)
			if hero.house.tier() == 2:
				break
		_check(hero.house.tier() == 2 and (p["rect"] as Rect2i).encloses(hero.house.rect), "upgraded on the same plot")
		_check(int(hero.house.storage.items.get("silver_ore", 0)) == 3, "storage carried over")
		_check(int(hero.city_plot.get("sid", -1)) == int(p["sid"]), "still owns the plot")
	# Save and load: the plot and the house come back.
	var d := SaveGame._capture_hero(hero)
	var wh2 := _world()
	var world2: WorldMap = wh2[0]
	var hero2: Hero = wh2[1]
	SaveGame.restore_hero(hero2, d)
	_check(hero2.city_plot == hero.city_plot and hero2.house != null and hero2.house.rect == hero.house.rect, "plot and house restored")
	if hero2.house != null:
		_check(hero2.house.level == hero.house.level, "house level restored")
	# A Loner would rather live in the wilds.
	var wh3 := _world(Vector2i(999999, 999999), ["loner"])
	var hero3: Hero = wh3[1]
	hero3.bank_gold = 5000
	_check(CityPlots.prefers_wilds(hero3) and CityPlots.choose(hero3, Housing.size_of("deed_cottage")).is_empty(), "a Loner doesn't buy a city plot")
	world.free()
	world2.free()
	(wh3[0] as WorldMap).free()


## Before buying a deed, a hero without a plot keeps the plot's price back.
func deed_budget_keeps_plot_price() -> void:
	var wh := _world()
	var world: WorldMap = wh[0]
	var hero: Hero = wh[1]
	hero.priorities["build"] = 60.0
	var reserve := CityPlots.reserve(hero, Housing.size_of(Housing.next_deed(hero)["id"]))
	_check(reserve > 0, "a plot price is kept back (%d)" % reserve)
	var deed_price := Economy.buy_price(hero, Housing.next_deed(hero)["id"])
	hero.gold = 0
	for money in [deed_price, deed_price + reserve / 2, (deed_price + reserve) * 3]:
		hero.bank_gold = money
		var budget := Housing.build_budget(hero)
		_check((Housing.workshop_work(hero, "carpenter") == "buy") == (budget >= deed_price + reserve),
			"%d gold (budget %d): buys the deed only with the plot's price to spare (deed %d, plot %d)" % [money, budget, deed_price, reserve])
	_check(Housing.workshop_work(hero, "carpenter") == "buy", "enough for both: buys the deed")
	world.free()


## Cells reachable from `from` by the movement rules inside `box` ({cell: true}); `block`
## counts as solid (a house about to be built).
func _walk_field(g: WorldGenerator, from: Vector2i, box: Rect2i, block: Rect2i = Rect2i()) -> Dictionary:
	var seen := {from: true}
	var queue: Array[Vector2i] = [from]
	var head := 0
	while head < queue.size():
		var c := queue[head]
		head += 1
		for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			var n := c + d
			if seen.has(n) or not box.has_point(n) or (block.has_area() and block.has_point(n)):
				continue
			if not g.can_step(c, n):
				continue
			seen[n] = true
			queue.append(n)
	return seen
