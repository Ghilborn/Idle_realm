extends RefCounted
## Farming (owner plan v8, data/farming.json, scripts/economy/farming.gd): crops and 2x2 fruit trees on the hero's own
## land, seeds from the General Store and from harvests, the Sickle, real-time growth. Run from tests/run_tests.gd.

const SEED := 7

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


## A hero on seed 7 with a Log Cabin on its own land (as test_land does).
func _farmer() -> Array:
	var g := WorldCache.shared(SEED, runner.get("_world_cfg"))
	var wh: Array = runner.call("_combat_world", SEED, g.town.spawn_cell, [], false)
	var hero: Hero = wh[1]
	var land := Land.find_new(hero, Housing.size_of("deed_log_cabin"))
	Land.buy(hero, land, true)
	hero.bag.add("deed_log_cabin")
	Housing.place(hero, "deed_log_cabin", Land.house_rect(land, Housing.size_of("deed_log_cabin")))
	hero.priorities["gather"] = 60.0
	hero.priorities["farming"] = 80.0
	return wh


## The plan's table: what opens at which Farming, where it grows, items for produce and seeds, 2x2 fruit trees.
func farm_data() -> void:
	var want := {"wheat": 0, "flax": 0, "jute": 0, "tomatoes": 0, "potatoes": 0, "onions": 0, "garlic": 0, "cotton": 20,
		"apple": 20, "peach": 30, "hops": 50, "barley": 50, "grapes": 60, "date_palm": 70, "banana": 70}
	_check(Farming.plants().size() == want.size(), "%d farm plants, got %d" % [want.size(), Farming.plants().size()])
	for id: String in want:
		var p := Farming.plant_def(id)
		_check(not p.is_empty(), "%s is defined" % id)
		if p.is_empty():
			continue
		_check(int(p["unlock"]) == int(want[id]), "%s opens at %d%% Farming" % [id, want[id]])
		_check(not Inventory.item_def(Farming.item_of(p)).is_empty(), "%s gives an item (%s)" % [id, Farming.item_of(p)])
		_check(not Inventory.item_def(String(p["seed"])).is_empty() and Farming.is_seed(String(p["seed"])), "%s has a seed item" % id)
		_check(int(p.get("seed_price", 0)) > 0 and float(p.get("seed_drop", 0.0)) > 0.0, "%s has a seed price and a drop chance" % id)
		var biomes: Array = p.get("biomes", [])
		if id in ["date_palm", "banana"]:
			_check(biomes == ["desert"], "%s grows in the desert only" % id)
		elif id in ["tomatoes", "potatoes", "apple", "peach"]:
			_check(biomes == ["meadow"], "%s grows in meadows only" % id)
		else:
			_check(biomes.has("meadow") and biomes.has("desert"), "%s grows in meadows and the desert" % id)
		_check(Farming.cells_of(p) == (2 if id in ["apple", "peach", "date_palm", "banana"] else 1), "%s takes the right space" % id)
		for key in ["young", "maturing", "mature"]:
			var sp := String((p.get("sprites", {}) as Dictionary).get(key, ""))
			_check(sp != "" and PlantArt.has(sp), "%s has a %s sprite (%s)" % [id, key, sp])
	_check(Gear.is_work_tool("sickle") and Hero.TOOL_FOR["farming"] == "sickle", "the Sickle is the farming tool")
	_check(not Skills.defs().filter(func(s: Dictionary) -> bool: return s["id"] == "farming").is_empty(), "Farming is a skill")


## Planting, growing in real time, harvesting with the Sickle (yield, perhaps seeds, practice), replanting; trees on
## 2x2 ground that never overlaps; nothing on the house, its ring or the path to the gate.
func grow_and_harvest() -> void:
	var wh := _farmer()
	var world: WorldMap = wh[0]
	var hero: Hero = wh[1]
	Farming.now_override = 1_000_000.0
	_check(Farming.farms(hero), "a hero with land and Farming in its priorities farms")
	_check(Farming.next_task(hero).is_empty(), "no seeds: nothing to do")
	hero.bag.add("wheat_seeds", 3)
	var job := Farming.next_task(hero)
	_check(String(job.get("task", "")) == "plant" and String(job.get("id", "")) == "wheat", "with seeds: planting wheat (%s)" % job)
	var at: Vector2i = job.get("at", Vector2i.ZERO)
	_check(Land.rect_of(hero).grow(-1).has_point(at) and not hero.house.rect.grow(1).has_point(at), "inside the fence, off the house and its ring")
	_check(Farming.plant(hero, at, "wheat") and int(hero.bag.items.get("wheat_seeds", 0)) == 2, "planted from a seed")
	_check(Farming.stage(hero.farm[at], Farming.now()) == "young", "a new crop is young")
	_check(Farming.harvest(hero, at).is_empty(), "not ripe: no harvest")
	Farming.now_override += 60.0 * 20.0 + 1.0
	_check(Farming.is_ready(hero.farm[at], Farming.now()), "ripe after its grow time")
	hero.bag.remove("sickle", 99)
	_check(Farming.harvest(hero, at).is_empty(), "grain needs the Sickle")
	hero.bag.add("sickle")
	var skill0 := hero.skills.value(Farming.SKILL)
	var got := Farming.harvest(hero, at)
	_check(not got.is_empty() and int(got["count"]) > 0 and hero.bag.has("wheat"), "harvested wheat (%s)" % got)
	_check(hero.farm.has(at) and Farming.stage(hero.farm[at], Farming.now()) == "young", "replanted at once from a seed in the bag")
	_check(hero.skills.value(Farming.SKILL) >= skill0, "Farming practised")
	# Trees: 2x2 each, apart, opened by skill.
	hero.skills.values[Farming.SKILL] = 0.0
	_check(Farming.plantable(hero).filter(func(p: Dictionary) -> bool: return p["id"] == "apple").is_empty(), "apples need 20% Farming")
	hero.skills.values[Farming.SKILL] = 35.0
	hero.bag.add("apple_sapling", 1)
	hero.bag.add("peach_sapling", 1)
	var spots: Array[Vector2i] = []
	for id in ["apple", "peach"]:
		var t := Farming.free_spot(hero, 2)
		_check(t != Vector2i(-99999, -99999) and Farming.plant(hero, t, id), "a %s tree planted at %s" % [id, t])
		spots.append(t)
	if spots.size() == 2:
		_check(not Rect2i(spots[0], Vector2i(2, 2)).intersects(Rect2i(spots[1], Vector2i(2, 2))), "two trees never share ground")
		_check(Farming.taken(hero).size() == 1 + 8, "a crop cell and two 2x2 trees taken")
		var tree: Vector2i = spots[0]
		Farming.now_override += 60.0 * 120.0 + 1.0
		var picked := Farming.harvest(hero, tree)
		_check(int(picked.get("count", 0)) > 0 and hero.bag.has("apple"), "apples picked")
		_check(hero.farm.has(tree) and Farming.stage(hero.farm[tree], Farming.now()) == "mature", "the tree stays and fruits again")
		Farming.now_override += 60.0 * 45.0 + 1.0
		_check(Farming.is_ready(hero.farm[tree], Farming.now()), "ripe again after the regrow time")
	Farming.now_override = 0.0
	world.free()


## Seed drops: over many harvests the plant's seed comes back at about its chance.
func seed_drops() -> void:
	var wh := _farmer()
	var world: WorldMap = wh[0]
	var hero: Hero = wh[1]
	Farming.now_override = 2_000_000.0
	hero.bag.add("sickle")
	var at := Farming.free_spot(hero, 1)
	var drops := 0
	for i in 200:
		hero.bag.items.erase("onion")
		hero.bag.items.erase("onion_seeds")
		hero.bag.add("onion_seeds", 1)
		hero.farm.erase(at)
		Farming.plant(hero, at, "onions")
		Farming.now_override += 60.0 * 20.0 + 1.0
		var got := Farming.harvest(hero, at)
		if int(got.get("seeds", 0)) > 0:
			drops += 1
	var chance := float(Farming.plant_def("onions")["seed_drop"])
	_check(absf(drops / 200.0 - chance) < 0.12, "seeds drop at about %.0f%% (%d of 200)" % [chance * 100.0, drops])
	Farming.now_override = 0.0
	world.free()


## The General Store: a sickle and seeds bought within the seed budget; seeds are never sold and stay in the bag at
## the bank; a town run stops at the store for them.
func store_seeds() -> void:
	var wh := _farmer()
	var world: WorldMap = wh[0]
	var hero: Hero = wh[1]
	hero.bag.remove("sickle", 99)
	hero.gold = 0
	hero.bank_gold = 600
	_check(Farming.wants_store(hero), "a farmer with gold and no seeds wants the store")
	_check(Economy.plan_stops(hero).has("general_store"), "the town run stops at the General Store")
	var before := hero.gold + hero.bank_gold
	Economy.do_stop(hero, "general_store")
	var spent := before - hero.gold - hero.bank_gold
	_check(hero.has_tool(Farming.KIND), "a sickle bought")
	var seeds := 0
	for id: String in hero.bag.items:
		if Farming.is_seed(id):
			seeds += int(hero.bag.items[id])
	_check(seeds > 0, "seeds bought (%d)" % seeds)
	_check(spent <= int(Farming.data()["sickle_price"]) + int(600 * float(Farming.data()["seed_budget_share"])) + 1, "within the budget (spent %d)" % spent)
	_check(Economy.for_sale(hero).keys().filter(func(id: String) -> bool: return Farming.is_seed(id) and int(Economy.for_sale(hero)[id]) > 0).is_empty(), "seeds are never sold")
	Economy.do_stop(hero, "bank")
	var kept := 0
	for id: String in hero.bag.items:
		if Farming.is_seed(id):
			kept += int(hero.bag.items[id])
	_check(kept == seeds and hero.has_tool(Farming.KIND), "seeds and the sickle stay in the bag at the bank")
	hero.bank_gold = 0
	hero.gold = 0
	_check(not Farming.wants_store(hero) or not hero.has_tool(Farming.KIND), "no gold: no trip for seeds")
	world.free()


## The hero does it by itself: walks out and plants the seeds it carries.
func hero_farms() -> void:
	var wh := _farmer()
	var world: WorldMap = wh[0]
	var hero: Hero = wh[1]
	hero.bag.add("sickle")
	hero.bag.add("wheat_seeds", 2)
	hero.orders.career = "farming"
	hero.orders.focus = "career"
	for i in 3000:
		hero.step(0.1)
		if Farming.count(hero, false) >= 2:
			break
	_check(Farming.count(hero, false) >= 1, "the hero planted its seeds (%d planted, activity: %s)" % [Farming.count(hero, false), hero.activity])
	world.free()


## The farm is saved and comes back.
func farm_saved() -> void:
	var wh := _farmer()
	var world: WorldMap = wh[0]
	var hero: Hero = wh[1]
	hero.bag.add("garlic_cloves", 1)
	var at := Farming.free_spot(hero, 1)
	Farming.plant(hero, at, "garlic")
	var d := SaveGame._capture_hero(hero)
	_check((d.get("farm", []) as Array).size() == 1, "the farm is saved")
	var wh2: Array = runner.call("_combat_world", SEED, world.generator.town.spawn_cell, [], false)
	var hero2: Hero = wh2[1]
	SaveGame.restore_hero(hero2, d)
	_check(hero2.farm.has(at) and String(hero2.farm[at]["id"]) == "garlic" and is_equal_approx(float(hero2.farm[at]["at"]), float(hero.farm[at]["at"])), "the garlic is back where it was")
	world.free()
	(wh2[0] as WorldMap).free()
