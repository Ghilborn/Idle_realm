extends RefCounted
## Open cities wave 2, task 6: the one hero plot per city (sized for the Keep), upgrades in place.
## Run from tests/run_tests.gd, e.g. _run("housing w2: ...", preload("res://tests/test_housing_w2.gd").new(self).upgrade_in_place)

const SEED := 7
const TIERS: Array[String] = ["deed_cottage", "deed_stone_house", "deed_villa", "deed_tower", "deed_keep"]

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func _world(traits: Array = []) -> Array:
	var g := WorldGenerator.new(SEED, runner.get("_world_cfg"))
	return runner.call("_combat_world", SEED, g.town.spawn_cell, traits, false)


## Every house tier fits the city's one plot with its door reaching the street front; the rest is garden.
func plot_fits_every_tier() -> void:
	for s in [7, 11]:
		var g := WorldGenerator.new(s, runner.get("_world_cfg"))
		var plots := CityPlots.plots(g)
		_check(plots.size() == 1, "seed %d: exactly one plot for sale (%d)" % [s, plots.size()])
		for p in plots:
			for d in TIERS:
				var r := CityPlots.house_rect(g, p, Housing.size_of(d))
				_check(r.has_area() and CityPlots.rect_ok(g, p, r), "seed %d: %s fits the plot with a door to the street" % [s, d])
			var keep := CityPlots.house_rect(g, p, Housing.size_of("deed_keep"))
			var lot: Rect2i = p["rect"]
			var garden := 0
			for y in range(lot.position.y, lot.end.y):
				for x in range(lot.position.x, lot.end.x):
					if not keep.has_point(Vector2i(x, y)) and g.is_walkable(Vector2i(x, y)):
						garden += 1
			_check(garden > 0, "seed %d: the unbuilt part of the plot is walkable garden (%d cells)" % [s, garden])


## Cottage first, then each bigger deed replaces the house on the same plot: nothing lost, no second purchase.
func upgrade_in_place() -> void:
	var wh := _world()
	var world: WorldMap = wh[0]
	var hero: Hero = wh[1]
	var g := world.generator
	hero.priorities["build"] = 60.0
	hero.bank_gold = 50000
	hero.bag.add("deed_cottage")
	var site := Housing.choose_site(hero, "deed_cottage")
	_check(int(site.get("sid", -1)) >= 0, "the first house goes on the city plot")
	if site.is_empty() or int(site["sid"]) < 0:
		world.free()
		return
	var sid := int(site["sid"])
	var lot: Rect2i = CityPlots.plot(g, sid)["rect"]
	_check(CityPlots.buy(hero, CityPlots.plot(g, sid)), "the plot is bought")
	Housing.place(hero, "deed_cottage", site["rect"])
	hero.house.add_furniture("bed")
	hero.house.add_furniture("storage_chest")
	hero.house.add_furniture("rug")
	hero.house.add_furniture("rug")
	hero.house.storage.add("silver_ore", 7)
	hero.stall = {"items": {"battle_axe:iron_ore": 2}}
	Housing.sync_props(hero)
	var gold_after_plot := hero.bank_gold
	for i in range(1, TIERS.size()):
		var deed := TIERS[i]
		hero.bag.add(deed)
		var up := Housing.choose_site(hero, deed)
		_check(int(up.get("sid", -1)) == sid, "%s: stays on the own plot (site %s)" % [deed, up])
		if up.is_empty() or int(up["sid"]) != sid:
			break
		_check(lot.encloses(up["rect"]) and Housing.site_ok(hero, up["rect"], sid), "%s: inside the lot and still ok" % deed)
		var old_rect := hero.house.rect
		Housing.place(hero, deed, up["rect"])
		_check(hero.house.deed_id == deed and hero.house.tier() == i + 1, "%s: the house is upgraded" % deed)
		_check(hero.house.furniture_count("bed") == 1 and hero.house.furniture_count("rug") == 2 and hero.house.furniture_count("storage_chest") == 1, "%s: furniture moved over" % deed)
		_check(int(hero.house.storage.items.get("silver_ore", 0)) == 7, "%s: stored goods moved over" % deed)
		_check(int(hero.stall["items"].get("battle_axe:iron_ore", 0)) == 2, "%s: the stall is untouched" % deed)
		_check(int(hero.city_plot.get("sid", -1)) == sid and int(hero.stats.get("plots_bought", 0)) == 1, "%s: no second plot" % deed)
		_check(hero.bank_gold == gold_after_plot, "%s: no gold moved for the plot (%d)" % [deed, hero.bank_gold])
		_check(g.is_walkable(hero.house.door_front()) and g.is_walkable(hero.house.inside()), "%s: door and floor open" % deed)
		for y in range(old_rect.position.y, old_rect.end.y):
			for x in range(old_rect.position.x, old_rect.end.x):
				var c := Vector2i(x, y)
				if not hero.house.rect.has_point(c):
					_check(g.is_walkable(c), "%s: old footprint cell %s is garden again" % [deed, c])
		_check(CityPlots.rect_ok(g, CityPlots.plot(g, sid), hero.house.rect, hero.house.rect), "%s: the door reaches the street" % deed)
	# Never torn down for a smaller house, whatever the deed in the bag.
	hero.bag.add("deed_cottage")
	_check(Housing.choose_site(hero, "deed_cottage").is_empty(), "no downsizing to a cottage")
	hero.bag.add("deed_keep")
	_check(Housing.choose_site(hero, "deed_keep").is_empty(), "no 'upgrade' to the same tier")
	world.free()


## The brain gives the same answer every time (no flip-flop between plot and wilds), also for a wilds house.
func no_flip_flop() -> void:
	var wh := _world()
	var world: WorldMap = wh[0]
	var hero: Hero = wh[1]
	var g := world.generator
	hero.priorities["build"] = 60.0
	hero.bank_gold = 50000
	hero.bag.add("deed_cottage")
	var site := Housing.choose_site(hero, "deed_cottage")
	CityPlots.buy(hero, CityPlots.plot(g, int(site["sid"])))
	Housing.place(hero, "deed_cottage", site["rect"])
	hero.bag.add("deed_villa")
	for i in 6:
		hero.plot_cache.clear()
		hero.plot_retry_at = -1.0
		var plan := hero.brain.build_plan("deed_villa")
		_check(int(plan.get("city_plot", -1)) == int(site["sid"]), "ask %d: the villa plan is on the own plot" % i)
	hero.bank_gold = 0
	hero.gold = 0
	hero.plot_cache.clear()
	hero.plot_retry_at = -1.0
	_check(int(hero.brain.build_plan("deed_villa").get("city_plot", -1)) == int(site["sid"]), "no gold: still the own plot")
	# A hero whose house stands in the wilds upgrades in the wilds, not in the city.
	var wh2 := _world()
	var world2: WorldMap = wh2[0]
	var h2: Hero = wh2[1]
	h2.priorities["build"] = 60.0
	h2.bank_gold = 50000
	var wild := Housing.find_plot(h2, Housing.size_of("deed_cottage"))
	_check(wild.has_area(), "a wilds spot for the cottage")
	if wild.has_area():
		h2.bag.add("deed_cottage")
		Housing.place(h2, "deed_cottage", wild)
		h2.bag.add("deed_stone_house")
		for i in 4:
			var s2 := Housing.choose_site(h2, "deed_stone_house")
			_check(not s2.is_empty() and int(s2["sid"]) < 0, "ask %d: the wilds house is upgraded in the wilds" % i)
		_check(h2.city_plot.is_empty() and not CityPlots.should_save_up(h2, Housing.size_of("deed_stone_house")), "no plot bought, not saving for one")
	world.free()
	world2.free()
