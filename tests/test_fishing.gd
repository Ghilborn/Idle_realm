extends RefCounted
## Fishing (data/fishing.json, scripts/hero/fishing.gd, fish_cast.gd, the hero's cast flow): the 30 fish, timing,
## odds, unlocks, one fish a cast, the water kinds, the catch log and trophies, saves.
## Run from tests/run_tests.gd; `runner` is the test runner.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


## 30 fish: 6 kinds of 4 normal (unlocking at 0/20/40/60) and 1 super rare; items for the bag and the shops.
func fish_data() -> void:
	var all := Fishing.all_fish()
	_check(all.size() == 30, "30 fish defined, got %d" % all.size())
	var want := {
		"ocean": ["sardine", "mackerel", "red_snapper", "tuna", "sailfish"],
		"deep_ocean": ["lingcod", "halibut", "mahi_mahi", "swordfish", "oarfish"],
		"river": ["perch", "trout", "salmon", "pike", "sturgeon"],
		"lake": ["bluegill", "largemouth_bass", "walleye", "carp", "golden_koi"],
		"oasis": ["tilapia", "catfish", "barbel", "cichlid", "golden_mahseer"],
		"marsh": ["bullhead", "crappie", "bowfin", "eel", "alligator_gar"],
	}
	_check(Fishing.KINDS.size() == 6, "six water kinds")
	var seen := {}
	for kind: String in want:
		var list := Fishing.fish_of(kind)
		var ids: Array = []
		for f: Dictionary in list:
			ids.append(f["id"])
			_check(not seen.has(f["id"]), "fish id %s is unique" % f["id"])
			seen[f["id"]] = true
		_check(ids == want[kind], "%s fish are %s, got %s" % [kind, want[kind], ids])
		var normals := list.filter(func(f: Dictionary) -> bool: return f["rarity"] == "normal")
		var supers := list.filter(func(f: Dictionary) -> bool: return f["rarity"] == "super_rare")
		_check(normals.size() == 4 and supers.size() == 1, "%s: 4 normal and 1 super rare fish" % kind)
		if normals.size() == 4 and supers.size() == 1:
			var unlocks: Array = normals.map(func(f: Dictionary) -> float: return float(f["unlock"]))
			_check(unlocks == [0.0, 20.0, 40.0, 60.0], "%s unlocks at 0/20/40/60, got %s" % [kind, unlocks])
			_check(float(supers[0]["unlock"]) > 100.0, "%s: the super rare fish needs more than 100" % kind)
			var top := float(normals[3]["value"])
			var sv := float(supers[0]["value"])
			_check(sv >= top * 8.0 and sv <= top * 12.0, "%s: the super rare fish is worth ~10x the top normal one (%s vs %s)" % [kind, sv, top])
			_check(float(normals[0]["value"]) < float(normals[1]["value"]) and float(normals[2]["value"]) < top, "%s: values rise with rarity" % kind)
		for f: Dictionary in list:
			var def := Inventory.item_def(String(f["id"]))
			_check(String(def.get("name", "")) == String(f["name"]) and int(def["value"]) == int(f["value"]) and float(def["weight"]) > 0.0, "%s is an item (name, value, weight)" % f["id"])
			_check(String(f["tag"]) == "cooking_ingredient", "%s is a cooking ingredient" % f["id"])
	# Old bags still load: every old id has a name and a value; the treasure items exist.
	for id in ["sardine", "perch", "trout", "salmon", "tuna", "swordfish", "treasure_chest", "treasure_map"]:
		_check(int(Inventory.item_def(id).get("value", 0)) > 0 and Inventory.item_name(id) != id.capitalize() + "x", "%s keeps an item definition" % id)
	_check(not Fishing.is_fish("moonpike") and int(Inventory.item_def("pearl")["value"]) == 0, "the Moonpike and Black Pearl are gone")


## Unlocks by skill value, the weights of what a catch can be.
func unlocks_and_picks() -> void:
	for kind: String in Fishing.KINDS:
		_check(Fishing.unlocked(kind, 0.0).size() == 1, "%s: one fish at skill 0" % kind)
		_check(Fishing.unlocked(kind, 19.99).size() == 1 and Fishing.unlocked(kind, 20.0).size() == 2, "%s: the second fish opens at 20" % kind)
		_check(Fishing.unlocked(kind, 39.99).size() == 2 and Fishing.unlocked(kind, 40.0).size() == 3, "%s: the third fish opens at 40" % kind)
		_check(Fishing.unlocked(kind, 59.99).size() == 3 and Fishing.unlocked(kind, 60.0).size() == 4, "%s: the fourth fish opens at 60" % kind)
		_check(Fishing.unlocked(kind, 100.0).size() == 4, "%s: the super rare fish is closed at exactly 100" % kind)
		_check(Fishing.unlocked(kind, 100.5).size() == 5, "%s: the super rare fish opens above 100" % kind)
	var ids := func(skill: float) -> Array:
		return Fishing.catchables("lake", skill).map(func(c: Dictionary) -> String: return c["id"])
	_check(ids.call(69.0) == ["bluegill", "largemouth_bass", "walleye", "carp"], "no treasure below 70: %s" % [ids.call(69.0)])
	_check(ids.call(70.0).has("treasure_chest") and not ids.call(70.0).has("treasure_map"), "the treasure chest opens at 70")
	_check(ids.call(90.0).has("treasure_map"), "the treasure map opens at 90")
	_check(ids.call(101.0).has("golden_koi"), "the golden koi is catchable above 100")
	# Weighted toward the lowest unlocked fish.
	var w := {}
	for c: Dictionary in Fishing.catchables("lake", 120.0):
		w[c["id"]] = float(c["weight"])
	_check(w["bluegill"] > w["largemouth_bass"] and w["largemouth_bass"] > w["walleye"] and w["walleye"] > w["carp"] and w["carp"] > w["golden_koi"], "lower fish are likelier: %s" % [w])
	_check(w["treasure_chest"] < w["carp"] and w["treasure_map"] < w["treasure_chest"], "treasure is small, the map smaller")
	# Picks never go outside what the skill has opened.
	var rng := RandomNumberGenerator.new()
	rng.seed = 11
	var low := {}
	for i in 600:
		low[Fishing.pick("river", 25.0, rng)] = true
	_check(low.keys().all(func(k: String) -> bool: return k in ["perch", "trout"]), "at skill 25 only perch and trout: %s" % [low.keys()])
	_check(low.has("perch") and low.has("trout"), "both open fish turn up")
	var high := {}
	for i in 4000:
		high[Fishing.pick("river", 150.0, rng)] = true
	_check(high.has("sturgeon") and high.has("treasure_chest") and high.has("treasure_map") and high.has("salmon"), "at skill 150 everything can turn up: %s" % [high.keys()])


## 10% at 0, linear to 100% at 100 (above it stays 100%).
func catch_rate() -> void:
	_check(is_equal_approx(Fishing.catch_chance(0.0), 0.10), "10%% at skill 0")
	_check(is_equal_approx(Fishing.catch_chance(50.0), 0.55), "55%% at skill 50, got %f" % Fishing.catch_chance(50.0))
	_check(is_equal_approx(Fishing.catch_chance(100.0), 1.0) and is_equal_approx(Fishing.catch_chance(137.0), 1.0), "100%% at 100 and above")
	var rng := RandomNumberGenerator.new()
	rng.seed = 2024
	var n := 5000
	var lo := 0
	var hi := 0
	for i in n:
		if Fishing.roll_landed(0.0, rng):
			lo += 1
		if Fishing.roll_landed(100.0, rng):
			hi += 1
	_check(absi(lo - 500) <= 60, "about 10%% landed at skill 0: %d of %d" % [lo, n])
	_check(hi == n, "every fish is landed at skill 100: %d of %d" % [hi, n])
	# Through the cast itself.
	var landed := 0
	for i in 600:
		var c := FishCast.new("lake", 0.0, rng)
		for k in 400:
			c.step(0.1)
		if c.phase_name() == "caught":
			landed += 1
	_check(landed >= 35 and landed <= 90, "a cast at skill 0 lands ~10%% of the time: %d of 600" % landed)


## Waiting 2-8 s, then the nibble, then a 2-5 s fight; one result a cast.
func timing_and_one_fish() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 77
	var caught := 0
	for i in 300:
		var c := FishCast.new("ocean", 100.0, rng)
		_check(c.phase_name() == "waiting" and c.wait_seconds >= 2.0 and c.wait_seconds <= 8.0, "the nibble comes after 2-8 s: %f" % c.wait_seconds)
		var events: Array[String] = []
		var t := 0.0
		var nibble_at := -1.0
		var hooked_at := -1.0
		while not c.is_done() and t < 30.0:
			var ev := c.step(0.05)
			t += 0.05
			for e in ev:
				events.append(e)
				if e == "nibble":
					nibble_at = t
				elif e == "hooked":
					hooked_at = t
		_check(events.size() == 3 and events[0] == "nibble" and events[1] == "hooked" and events[2] in ["caught", "escaped"], "a cast: nibble, hooked, one result: %s" % [events])
		_check(absf(nibble_at - c.wait_seconds) < 0.11, "the nibble is at the rolled time (%f vs %f)" % [nibble_at, c.wait_seconds])
		_check(c.fight_seconds >= 2.0 and c.fight_seconds <= 5.0, "the fight lasts 2-5 s: %f" % c.fight_seconds)
		_check(absf((t - hooked_at) - c.fight_seconds) < 0.11, "the fight takes the rolled time")
		_check(c.step(5.0).is_empty() and c.is_done(), "nothing more happens after the result")
		if c.phase_name() == "caught":
			caught += 1
			_check(c.item_id != "", "a caught cast names its item")
			_check(Fishing.is_treasure(c.item_id) or (Fishing.is_fish(c.item_id) and String(Fishing.fish_def(c.item_id)["kind"]) == "ocean"), "ocean water gives ocean fish or treasure: %s" % c.item_id)
		else:
			_check(c.item_id == "", "an escaped cast has no item")
	_check(caught == 300, "at skill 100 every fish is landed (%d)" % caught)
	# A big step finishes the whole cast in order.
	var c2 := FishCast.new("lake", 100.0, rng)
	var all := c2.step(60.0)
	_check(all.size() == 3 and c2.is_done(), "one long step runs the cast through: %s" % [all])


## The catch log, milestones, trophies and the save.
func log_and_trophies() -> void:
	var h := runner.call("_spawn_hero", 4242, Vector2i(160, 160), {"explore": 0, "gather": 0, "mining": 0, "lumberjacking": 0, "fishing": 0, "combat": 0}, []) as Array
	var hero: Hero = h[1]
	var world: WorldMap = h[0]
	var trophies_seen: Array = []
	hero.fish_trophy.connect(func(id: String) -> void: trophies_seen.append(id))
	var ms := hero.fish_milestones()
	_check((ms["kinds"] as Dictionary).size() == 6 and int(ms["normal_total"]) == 24 and int(ms["super_total"]) == 6 and int(ms["normal_caught"]) == 0, "an empty log: 6 kinds, 24 + 6 fish, none caught")
	_check((hero.trophies as Array).is_empty(), "no trophies yet")
	for f: Dictionary in Fishing.all_fish():
		if f["rarity"] == "normal" and f["id"] != "eel":
			hero.record_catch(String(f["id"]))
	_check(hero.trophies.is_empty() and trophies_seen.is_empty(), "23 of 24 is not the Master Angler")
	hero.record_catch("treasure_chest")
	_check(int(hero.stats.get("fish_caught", 0)) == 23 and hero.bag.has("treasure_chest"), "treasure is not counted as a fish (%d)" % int(hero.stats.get("fish_caught", 0)))
	hero.record_catch("eel")
	_check(hero.trophies == ["master_angler"] and trophies_seen == ["master_angler"], "the 24th fish earns the Master Angler: %s" % [hero.trophies])
	hero.record_catch("eel")
	_check(trophies_seen.size() == 1, "a trophy is awarded once")
	var kinds: Dictionary = hero.fish_milestones()["kinds"]
	var marsh: Array = kinds["marsh"]
	_check(marsh.size() == 5 and bool(marsh[3]["caught"]) and int(marsh[3]["count"]) == 2 and not bool(marsh[4]["caught"]), "the marsh page shows the eel twice and no gar: %s" % [marsh])
	for f: Dictionary in Fishing.all_fish():
		if f["rarity"] == "super_rare":
			hero.record_catch(String(f["id"]))
	_check(hero.trophies == ["master_angler", "legendary_angler"] and trophies_seen.size() == 2, "all six super rare fish earn the Legendary Angler: %s" % [hero.trophies])
	# Saved and loaded.
	var d := SaveGame._capture_hero(hero)
	_check((d["fish_log"] as Dictionary).size() == 30 and (d["trophies"] as Array).size() == 2, "the log and trophies are in the save")
	var saved_log := hero.fish_log.duplicate()
	hero.fish_log = {}
	hero.trophies = []
	SaveGame.restore_hero(hero, d)
	_check(hero.fish_log == saved_log and hero.trophies == ["master_angler", "legendary_angler"], "the log and trophies come back from a save")
	world.free()


## Saves from before version 11 get a log from their fish.
func migration() -> void:
	_check(SaveGame.VERSION >= 12, "save version 12 or later")
	var old := {"version": 10, "layout_version": BuildingShape.CURRENT, "hero": {"bag": {"sardine": 3, "logs": 5, "moonpike": 1}, "bank": {"sardine": 2, "tuna": 1, "pearl": 1}, "gold": 10}, "world": {}}
	var m := SaveGame.migrate(old)
	_check(int(m["version"]) == SaveGame.VERSION and int(m["migrated_from"]) == 10, "a v10 save moves to the current version")
	var hd: Dictionary = m["hero"]
	_check(int(hd["gold"]) == 1130 and not (hd["bag"] as Dictionary).has("moonpike") and not (hd["bank"] as Dictionary).has("pearl"), "held moonpike and pearl are paid out in gold")
	_check(hd["fish_log"] == {"sardine": 5, "tuna": 1} and (hd["trophies"] as Array).is_empty(), "its log starts from the fish held: %s" % [hd["fish_log"]])
	var v9 := SaveGame.migrate({"version": 9, "hero": {"bag": {"perch": 4}}, "world": {}})
	_check(int(v9["version"]) == SaveGame.VERSION and (v9["hero"]["fish_log"] as Dictionary) == {"perch": 4}, "older saves get it too")
	var cur := {"version": SaveGame.VERSION, "hero": {"fish_log": {"eel": 1}}}
	_check(SaveGame.migrate(cur) == cur, "a current save is left alone")


## Which water a cell is: marsh edges fishable, deep ocean only from a boat.
func water_kinds() -> void:
	var g: WorldGenerator = runner.call("_gen", 4242)
	# Marsh: a marsh cell with dry ground beside it (put in by hand, then taken away again).
	var dry: Vector2i = runner.call("_open_cell", g, Vector2i(200, 200))
	var m := dry + Vector2i(1, 0)
	var was: Variant = g.structures.get(m)
	var had := g.structures.has(m)
	g.structures[m] = WorldGenerator.Tile.MARSH
	_check(Gathering.kind_at(g, m) == "fishing" or Gathering.in_settlement(g, m), "a marsh edge cell can be fished (%s)" % [Gathering.kind_at(g, m)])
	if not Gathering.in_settlement(g, m):
		_check(Fishing.water_kind(g, m) == "marsh", "its water is marsh: %s" % Fishing.water_kind(g, m))
	var far := m + Vector2i(1, 0)
	var had2 := g.structures.has(far)
	g.structures[far] = WorldGenerator.Tile.MARSH
	_check(Gathering.kind_at(g, far) == "" or g.is_walkable(far + Vector2i(1, 0)) or g.is_walkable(far + Vector2i(0, 1)) or g.is_walkable(far + Vector2i(0, -1)), "marsh with no dry bank is not an edge")
	if not had2:
		g.structures.erase(far)
	if had:
		g.structures[m] = was
	else:
		g.structures.erase(m)
	# Ocean and deep ocean.
	var c: ContinentLayout = g.continent
	var shallow := Vector2i(99999, 99999)
	var deep := Vector2i(99999, 99999)
	if c != null:
		var b: Rect2i = c.bounds
		for y in range(b.position.y, b.end.y, 80):
			for x in range(b.position.x, b.end.x, 80):
				var cell := Vector2i(x, y)
				if not g.is_ocean(cell):
					continue
				var sdf := c.coast_sdf(float(x), float(y))
				if sdf > -20.0 and sdf < -3.0 and shallow.x == 99999:
					shallow = cell
				elif sdf < -40.0 and deep.x == 99999:
					deep = cell
			if shallow.x != 99999 and deep.x != 99999:
				break
	if deep.x != 99999:
		_check(Fishing.water_kind(g, deep) == "deep_ocean", "far from shore the sea is deep ocean: %s" % Fishing.water_kind(g, deep))
		_check(not Fishing.can_fish("deep_ocean", false) and Fishing.can_fish("deep_ocean", true), "deep ocean is fished from a boat only")
		_check(Fishing.water_kind(g, deep) == Fishing.water_kind(g, deep), "the kind of a cell is the same every time")
	else:
		_check(false, "no deep ocean found in the test world")
	if shallow.x != 99999:
		_check(Fishing.water_kind(g, shallow) == "ocean", "near the shore the sea is ocean: %s" % Fishing.water_kind(g, shallow))
		_check(Fishing.can_fish("ocean", false) and Fishing.can_fish("lake", false) and Fishing.can_fish("marsh", false) and not Fishing.can_fish("", true), "the bank is enough for every other water")
	# Every shore the hero can use near the start has a valid kind that is not deep ocean.
	var shore: Vector2i = runner.call("_find_shore", g, Vector2i(160, 160), 200)
	if shore.x != 99999:
		for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			if Gathering.kind_at(g, shore + d) == "fishing":
				var k := Fishing.water_kind(g, shore + d)
				_check(k in Fishing.KINDS and k != "deep_ocean", "a shore spot has a shore kind: %s" % k)


## The hero fishes end to end: one fish a cast, signals match the log and the bag, deep water refused without a boat.
func hero_flow() -> void:
	var g: WorldGenerator = runner.call("_gen", 4242)
	var shore: Vector2i = runner.call("_find_shore", g, Vector2i(160, 160), 200)
	_check(shore.x != 99999, "no shore near the test area")
	if shore.x == 99999:
		return
	var h := runner.call("_spawn_hero", 4242, shore, {"explore": 0, "gather": 100, "mining": 0, "lumberjacking": 0, "fishing": 100, "combat": 0}, []) as Array
	var hero: Hero = h[1]
	hero.bag.add("fishing_rod")
	hero.skills.values["fishing"] = 50.0
	var counts := {"nibble": 0, "hooked": 0, "caught": 0, "escaped": 0}
	var caught_ids: Array = []
	hero.fish_nibble.connect(func() -> void: counts["nibble"] += 1)
	hero.fish_hooked.connect(func() -> void: counts["hooked"] += 1)
	hero.fish_escaped.connect(func() -> void: counts["escaped"] += 1)
	hero.fish_caught.connect(func(id: String) -> void:
		counts["caught"] += 1
		caught_ids.append(id))
	var phases := {}
	for i in 3000:
		hero.step(0.1)
		phases[hero.fish_phase] = true
		if hero.fish_phase == "waiting":
			_check(hero.fish_wait_total >= 2.0 and hero.fish_wait_total <= 8.0 and hero.fish_timer <= hero.fish_wait_total + 0.001, "the wait is 2-8 s")
		elif hero.fish_phase == "fighting":
			_check(hero.fish_fight_total >= 2.0 and hero.fish_fight_total <= 5.0, "the fight is 2-5 s")
	_check(phases.has("waiting") and phases.has("fighting"), "the phases are readable: %s" % [phases.keys()])
	var done: int = counts["caught"] + counts["escaped"]
	_check(counts["hooked"] >= done and counts["hooked"] <= done + 1, "every cast ends in one result (hooked %d, results %d)" % [counts["hooked"], done])
	_check(counts["nibble"] >= counts["hooked"], "a nibble comes before every hooked fish")
	_check(done >= 8, "only %d casts finished in 300 s" % done)
	_check(counts["caught"] >= 1 and counts["escaped"] >= 1, "at skill 50 some are landed and some get off: %s" % [counts])
	var fish_in_bag := 0
	var fish_logged := 0
	for id: String in caught_ids:
		if Fishing.is_fish(id):
			fish_in_bag += 1
	for id: String in hero.fish_log:
		fish_logged += int(hero.fish_log[id])
	_check(fish_logged == fish_in_bag and int(hero.stats.get("fish_caught", 0)) == fish_in_bag, "stats and log count the fish caught: %d / %d / %d" % [int(hero.stats.get("fish_caught", 0)), fish_logged, fish_in_bag])
	_check(caught_ids.size() == counts["caught"], "every caught signal names an item")
	_check(hero.skills.value("fishing") >= 50.0, "fishing doesn't lose skill")
	(h[0] as WorldMap).free()

