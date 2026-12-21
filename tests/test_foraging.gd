extends RefCounted
## Foraging (data/foraging.json, scripts/world/foraging.gd, the hero's pick) and raw meat from game animals.
## Run from tests/run_tests.gd; `runner` is the test runner.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


## Plants found in a square of cells: {cell -> id}.
func _scan(gen: WorldGenerator, from: Vector2i, size: int) -> Dictionary:
	var out := {}
	for y in range(from.y, from.y + size):
		for x in range(from.x, from.x + size):
			var id := Foraging.plant_at(gen, Vector2i(x, y))
			if id != "":
				out[Vector2i(x, y)] = id
	return out


## The plan's 12 wild plants, three a biome (meadow, swamp, desert, cave), with the tag, category, rarity, food block and
## Foraging % the cook, the alchemist, the tailor and the shops need. No farmed plant grows wild.
func plant_data() -> void:
	var want := {"wild_berries": ["meadow", 0], "nightshade": ["meadow", 0], "chanterelle": ["meadow", 10],
		"cattail_root": ["swamp", 10], "morel": ["swamp", 20], "skunk_cabbage": ["swamp", 30],
		"aloe": ["desert", 20], "prickly_pear": ["desert", 0], "desert_truffle": ["desert", 55],
		"ginseng": ["cave", 20], "silk_cocoon": ["cave", 40], "blood_moss": ["cave", 30]}
	var all := Foraging.all_plants()
	_check(all.size() == 12, "12 plants defined, got %d" % all.size())
	for p: Dictionary in all:
		var id := String(p["id"])
		_check(want.has(id), "%s is one of the plan's plants" % id)
		if not want.has(id):
			continue
		_check(String(p["biome"]) == String(want[id][0]) and float(p["unlock"]) == float(want[id][1]), "%s grows in %s and opens at %d%%" % [id, want[id][0], want[id][1]])
		_check(String(p["category"]) in ["food", "herb", "supplies"], "%s is food, an herb or tailoring stock" % id)
		_check(String(p["rarity"]) in ["normal", "rare"], "%s is normal or rare" % id)
		if id == "silk_cocoon":
			_check(not p.has("food") and String(p["tag"]) == "tailoring_fibre", "the silk cocoon is tailoring stock, not food")
		else:
			_check(String(p["tag"]) == "cooking_ingredient" and (p.get("food", {}) as Dictionary).has("kind"), "%s is an ingredient with a food block" % id)
		_check(int(p["value"]) > 0 and float(p["weight"]) > 0.0, "%s has a value and a weight" % id)
		var item := Inventory.item_def(id)
		_check(String(item["name"]) == String(p["name"]) and int(item["value"]) == int(p["value"]), "%s is an item with its name and price" % id)
		_check(Economy.shop_buys("general_store", id), "%s sells to the General Store" % id)
		_check(ItemIcons._key(id) != id, "%s has a stand-in bag icon" % id)
		_check(PlantArt.has(String(p.get("sprite", ""))), "%s has its picture (%s)" % [id, p.get("sprite", "")])
		_check(Farming.plant_def(id).is_empty() and not Farming.is_produce(id), "%s is not a farmed plant" % id)
	for key in ["meadow", "swamp", "desert", "cave"]:
		_check(Foraging.plants_of(key).size() == 3, "%s has 3 plants, got %d" % [key, Foraging.plants_of(key).size()])
	for f in ["wild_onion", "blueberry", "field_mushroom", "sage", "bog_cranberry", "marsh_mushroom", "bogbean", "date"]:
		_check(not Foraging.is_plant(f), "the old plant %s is gone" % f)
	_check(not Skills.defs().filter(func(s: Dictionary) -> bool: return s["id"] == "herbalism" and String(s["name"]) == "Foraging" and int(s["active_from"]) < 99).is_empty(), "Foraging (herbalism) is in play")
	_check(Gathering.data().has("foraging") and not (Gathering.data()["foraging"]["base"] as Array).is_empty(), "the plants are merged into the gathering data")


## The same seed puts the same plants in the same cells; each sits on its biome's ground, never in a town.
func repeatable_same_plants() -> void:
	var a: WorldGenerator = runner.call("_gen", 4242)
	var b: WorldGenerator = runner.call("_gen", 4242)
	var from := Vector2i(100, 100)
	var pa := _scan(a, from, 120)
	var pb := _scan(b, from, 120)
	_check(pa.size() > 40, "plants grow in 120x120 cells (%d)" % pa.size())
	_check(pa == pb, "the same seed puts the same plants in the same cells")
	var biomes := {}
	var tile_keys := {WorldGenerator.Tile.GRASS: "grass", WorldGenerator.Tile.TALL_GRASS: "tall_grass", WorldGenerator.Tile.SAND: "sand", WorldGenerator.Tile.MARSH: "marsh"}
	var bad := 0
	for c: Vector2i in pa:
		var def := Foraging.plant_def(String(pa[c]))
		var key: String = WorldGenerator.BIOME_KEYS[a.biome_at(c)]
		biomes[key] = true
		if String(def["biome"]) != key or not (def["ground"] as Array).has(tile_keys.get(a.tile_at(c), "")) or Gathering.in_settlement(a, c) or not a.is_walkable(c):
			bad += 1
	_check(bad == 0, "%d plants stand on the wrong ground, biome or in a settlement" % bad)
	var other: WorldGenerator = runner.call("_gen", 7)
	_check(_scan(other, from, 120) != pa, "another seed puts plants elsewhere")


## A spot holds 2-4 pickings, one goes a picking, and it is back after the plant's own regrow time.
func harvest_and_regrow() -> void:
	var g: WorldGenerator = runner.call("_gen", 4242)
	var found := _scan(g, Vector2i(100, 100), 120)
	_check(not found.is_empty(), "a plant to pick")
	if found.is_empty():
		return
	var cell: Vector2i = found.keys()[0]
	var id: String = found[cell]
	var nodes := ResourceNodes.new(g)
	var units := nodes.units_left(cell, 0.0)
	_check(units >= 2 and units <= 4, "a spot starts with 2-4 pickings, got %d" % units)
	_check(nodes.available(cell, 0.0), "fresh spot is available")
	var taken := 0
	while nodes.take(cell, 10.0, 1) > 0:
		taken += 1
	_check(taken == units, "every picking comes out once (%d of %d)" % [taken, units])
	_check(not nodes.available(cell, 11.0), "the picked spot is bare")
	var regrow := Foraging.regrow_seconds(id)
	_check(regrow > 0.0 and absf(nodes.regrow_in(cell, 10.0) - regrow) < 0.01, "regrows after the plant's %d s (got %.1f)" % [int(regrow), nodes.regrow_in(cell, 10.0)])
	_check(not nodes.available(cell, 10.0 + regrow - 1.0), "still bare just before")
	_check(nodes.available(cell, 10.0 + regrow + 1.0) and nodes.units_left(cell, 10.0 + regrow + 1.0) == units, "back in full after the regrow time")
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	for i in 200:
		var y := Foraging.yield_units(rng)
		_check(y >= 1 and y <= 3, "a picking gives 1-3 plants")
	_check(Foraging.swing_seconds(0.0) == 6.0 and Foraging.swing_seconds(100.0) == 3.0, "a picking takes 6 s at 0 Herbalism, 3 s at 100")


## The plants open with Foraging at the plan's percentages.
func skill_gating() -> void:
	var g: WorldGenerator = runner.call("_gen", 4242)
	var nodes := ResourceNodes.new(g)
	var rng := RandomNumberGenerator.new()
	rng.seed = 11
	for key in ["meadow", "swamp", "desert", "cave"]:
		for skill in [0.0, 10.0, 20.0, 30.0, 40.0, 55.0]:
			var seen := {}
			for i in 300:
				var id := Foraging.pick(key, skill, rng)
				if Foraging.plants_of(key).filter(func(p: Dictionary) -> bool: return float(p["unlock"]) <= skill).is_empty():
					_check(id == "", "%s at %d: nothing open, nothing picked" % [key, int(skill)])
					continue
				_check(id != "" and float(Foraging.plant_def(id)["unlock"]) <= skill, "%s at %d Herbalism never picks a plant that needs more (%s)" % [key, int(skill), id])
				seen[id] = true
			var open := Foraging.plants_of(key).filter(func(p: Dictionary) -> bool: return float(p["unlock"]) <= skill)
			if open.is_empty():
				continue
			_check(seen.size() == open.size(), "%s at %d Herbalism finds all %d open plants (saw %d)" % [key, int(skill), open.size(), seen.size()])
	var spots0 := Foraging.nearby(g, nodes, Vector2i(160, 160), 0.0, 0.0, 60, 400)
	var spots100 := Foraging.nearby(g, nodes, Vector2i(160, 160), 0.0, 100.0, 60, 400)
	_check(spots100.size() > spots0.size() and not spots0.is_empty(), "skill opens more spots (%d at 0, %d at 100)" % [spots0.size(), spots100.size()])
	for s: Dictionary in spots0:
		_check(float(Foraging.plant_def(String(s["id"]))["unlock"]) == 0.0, "at 0 Herbalism only the ordinary plants show")


## A hero who forages walks to plants, picks them, fills the bag with tagged plants and learns Herbalism.
func hero_forages() -> void:
	var g: WorldGenerator = runner.call("_gen", 4242)
	var found := _scan(g, Vector2i(100, 100), 120)
	var start := Vector2i(99999, 0)
	for c: Vector2i in found:
		if float(Foraging.plant_def(String(found[c]))["unlock"]) == 0.0 and g.is_walkable(c):
			start = c
			break
	_check(start.x != 99999, "an ordinary plant near the start")
	if start.x == 99999:
		return
	var h := runner.call("_spawn_hero", 4242, start, {"explore": 0, "gather": 100, "mining": 0, "lumberjacking": 0, "fishing": 0, "foraging": 100, "combat": 0, "craft": 0}, []) as Array
	var hero: Hero = h[1]
	var world: WorldMap = h[0]
	var before := hero.skills.base("herbalism")
	_check(before > 0.0, "Herbalism starts like the other skills")
	var forage_plans := [0]
	hero.plan_changed.connect(func(p: Dictionary) -> void:
		if int(p.get("act", -1)) == Brain.Act.FORAGE:
			forage_plans[0] += 1)
	var trained := [0.0]
	hero.skills.skill_used.connect(func(id: String, seconds: float) -> void:
		if id == "herbalism":
			trained[0] += seconds)
	for i in 3000:
		hero.step(0.1)
	_check(forage_plans[0] >= 1, "the hero chose to forage (plans %d)" % forage_plans[0])
	var plants := 0
	for id: String in hero.bag.items:
		if Foraging.is_plant(id):
			plants += int(hero.bag.items[id])
			_check(String(Inventory.item_def(id).get("tag", "")) == "cooking_ingredient", "%s in the bag is a cooking ingredient" % id)
			_check(float(Foraging.plant_def(id)["unlock"]) <= hero.skills.value("herbalism"), "%s was within the hero's Herbalism" % id)
	_check(plants >= 3, "the bag holds foraged plants (%d)" % plants)
	_check(int(hero.stats.get("plants_foraged", 0)) == plants, "stats count the plants (%d vs %d)" % [int(hero.stats.get("plants_foraged", 0)), plants])
	_check(trained[0] >= 10.0 and hero.skills.base("herbalism") >= before, "picking trains Herbalism (%.0f s of practice, %.2f -> %.2f)" % [trained[0], before, hero.skills.base("herbalism")])
	hero.priorities["foraging"] = 0.0
	var cands := hero.brain.candidates()
	_check(cands.filter(func(c: Dictionary) -> bool: return int(c["act"]) == Brain.Act.FORAGE).is_empty(), "no foraging plan with the slider at 0")
	world.free()


## Raw meat from the game animals: in their loot, an ingredient, and sold like supplies.
func meat_drops_and_sells() -> void:
	var monsters: Dictionary = GameData.load_json("res://data/monsters.json")["monsters"]
	var want := {"deer": "venison", "wolf": "wolf_meat", "wild_boar": "boar_meat", "moose": "moose_meat"}
	for m: String in want:
		var id: String = want[m]
		var chance := float(((monsters[m]["loot"] as Dictionary)["items"] as Dictionary).get(id, 0.0))
		_check(chance >= 0.4 and chance <= 1.0, "%s drops %s often enough (%.2f)" % [m, id, chance])
		var def := Inventory.item_def(id)
		_check(String(def["tag"]) == "cooking_ingredient" and Inventory.category(id) == "food" and int(def["value"]) > 0, "%s is a food ingredient worth something" % id)
		_check(Economy.shop_buys("provisioner", id) and Economy.shop_buys("general_store", id) and not Economy.shop_buys("blacksmith", id), "%s sells to the Provisioner and General Store only" % id)
		_check(ItemIcons._key(id) != id, "%s has a stand-in icon" % id)
	var h := runner.call("_spawn_hero", 4242, Vector2i(160, 160), {"explore": 0, "gather": 0, "combat": 0}, []) as Array
	var hero: Hero = h[1]
	hero.bag.add("venison", 2)
	hero.bag.add("nightshade", 3)
	_check(Economy.sell_price(hero, "provisioner", "venison") >= 1 and Economy.sell_price(hero, "provisioner", "nightshade") >= 1, "meat and herbs have a sell price")
	var sale := Economy.for_sale(hero)
	_check(sale.has("venison") and sale.has("nightshade"), "the hero puts meat and plants up for sale")
	(h[0] as WorldMap).free()


## Plants and Herbalism survive a save; a picked spot keeps its regrow time.
func foraging_saved() -> void:
	var g: WorldGenerator = runner.call("_gen", 4242)
	var found := _scan(g, Vector2i(100, 100), 120)
	var spot: Vector2i = found.keys()[0] if not found.is_empty() else Vector2i(160, 160)
	var h := runner.call("_spawn_hero", 4242, spot, {"explore": 0, "gather": 0, "combat": 0}, []) as Array
	var hero: Hero = h[1]
	var world: WorldMap = h[0]
	hero.bag.add("wild_berries", 4)
	hero.skills.values["herbalism"] = 33.5
	while world.resources.take(spot, 5.0, 1) > 0:
		pass
	var d := SaveGame._capture_hero(hero)
	hero.bag.items.clear()
	hero.skills.values["herbalism"] = 0.0
	SaveGame.restore_hero(hero, d)
	_check(int(hero.bag.items.get("wild_berries", 0)) == 4 and absf(hero.skills.base("herbalism") - 33.5) < 0.001, "plants and Herbalism come back from a save")
	var state: Dictionary = (world.resources._state as Dictionary).duplicate(true)
	_check(state.has(spot) and int(state[spot]["left"]) == 0 and float(state[spot]["regrow_at"]) > 5.0, "a picked spot is recorded bare, with its regrow time")
	world.free()


## Ginseng, Silk Cocoon and Blood Moss grow on the floors of dungeons and caves (never by the stairs), and a Blood Moss
## picking rolls for its fibre only from 90% Foraging (the refined fibre from 100%).
func cave_plants_and_fibre() -> void:
	var g := WorldCache.shared(1618, runner.get("_world_cfg"))
	var found := {}
	var cells := 0
	var tried := 0
	var pois: Dictionary = runner.call("_dungeon_pois", g)
	for t: String in pois:
		var lay := g.dungeons.level(pois[t]["id"], 1)
		if lay.is_empty():
			continue
		tried += 1
		for c: Vector2i in (lay["floor_cells"] as Dictionary):
			cells += 1
			var id := Foraging.plant_at(g, c)
			if id != "":
				found[c] = id
				_check(String(Foraging.plant_def(id)["biome"]) == "cave", "%s on a dungeon floor is a cave plant" % id)
				_check(Vector2(c - (lay["up"] as Vector2i)).length() > 2.0, "no plant on the way up")
	_check(tried > 0 and cells > 0, "dungeon floors to look at (%d levels, %d cells)" % [tried, cells])
	_check(not found.is_empty(), "cave plants grow on dungeon floors (%d in %d cells)" % [found.size(), cells])
	var rng := RandomNumberGenerator.new()
	rng.seed = 3
	var low := 0
	var high := 0
	var refined := 0
	for i in 40000:
		low += Foraging.fibre_finds("blood_moss", 89.0, rng).size()
		for f in Foraging.fibre_finds("blood_moss", 100.0, rng):
			high += 1
			if f == "refined_blood_moss_fibre":
				refined += 1
	_check(low == 0, "no fibre below 90%")
	_check(high > 40 and high < 200, "about 0.25%% of pickings give fibre at 100%% (%d of 40000)" % high)
	_check(refined <= 20, "the refined fibre is far rarer (%d)" % refined)
	_check(Foraging.fibre_finds("morel", 100.0, rng).is_empty(), "only Blood Moss has fibre")
	_check(Inventory.item_def("blood_moss_fibre")["rarity"] == "rare" and int(Inventory.item_def("refined_blood_moss_fibre")["value"]) > int(Inventory.item_def("blood_moss_fibre")["value"]), "the fibres are rare items, the refined one dearer")
