extends RefCounted
## Minimal sailing (scripts/hero/sailing.gd, boat.gd, data/sailing.json): the water path from a pier berth to deep ocean,
## the hero's boat trip end to end (board, sail out, fish from the deck, sail home, land), no deep-ocean fishing without a
## boat, and saving and loading a hero at sea (same phase on loading, finished trip after time away).
## Run from tests/run_tests.gd; `runner` is the test runner.

const SEED := 4242
const PRI := {"explore": 0, "gather": 100, "mining": 0, "lumberjacking": 0, "fishing": 100, "combat": 0}
const DEEP := ["lingcod", "halibut", "mahi_mahi", "swordfish", "oarfish"]

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


## The first pier berth with a usable cog trip in the world: [pier, berth index, trip].
func _first_trip(g: WorldGenerator) -> Array:
	for pier: Dictionary in g.town.piers():
		for bi in (pier["berths"] as Array).size():
			var trip := Sailing.trip_for(g, pier, bi)
			if not trip.is_empty():
				return [pier, bi, trip]
	return []


## The path from a berth to deep water is all open water, step by step, ends deep, and is the one every time.
func trip_paths() -> void:
	var g: WorldGenerator = runner.call("_gen", SEED)
	var found := _first_trip(g)
	_check(not found.is_empty(), "a cog berth with a way to deep ocean in the home city of seed %d" % SEED)
	if found.is_empty():
		return
	var pier: Dictionary = found[0]
	var trip: Dictionary = found[2]
	var path: Array = trip["path"]
	_check(path.size() >= 3, "a real sail: %d cells" % path.size())
	var at: Vector2i = trip["berth"]
	var all_water := true
	var steps_ok := true
	for c: Vector2i in path:
		all_water = all_water and g.tile_at(c) == WorldGenerator.Tile.WATER and not g.is_deck(c)
		steps_ok = steps_ok and maxi(absi(c.x - at.x), absi(c.y - at.y)) == 1
		at = c
	_check(all_water, "every cell of the sail is water, none a pier plank")
	_check(steps_ok, "the sail goes one cell at a time")
	_check(Fishing.water_kind(g, trip["cast"]) == "deep_ocean" and Sailing.is_open_sea(g, trip["node"]), "the boat stops in deep ocean and fishes deep ocean")
	_check(Vector2(trip["embark"] - trip["berth"]).length() <= 3.5 and g.is_deck(trip["embark"]), "the hero boards from a plank beside the berth")
	var bi := int(found[1])
	var again := Sailing._find_trip(g, pier, bi)
	_check(again["path"] == path and again["node"] == trip["node"], "the path is repeatable: the world gives the same trip")
	for i in (pier["berths"] as Array).size():
		if String(pier["berths"][i]["boat"]) == "rowboat":
			_check(Sailing.trip_for(g, pier, i).is_empty(), "a rowboat stays scenery: no trip from its berth")
	_check(String(pier["berths"][bi]["boat"]) == "cog" and (pier["berths"][bi]["rect"] as Rect2i).size.x * (pier["berths"][bi]["rect"] as Rect2i).size.y == 24, "the trip is from the 3 x 8 cog berth")
	var gen_clear := true
	for c: Vector2i in path:
		gen_clear = gen_clear and Sailing._clear(g, c)
	_check(gen_clear, "the hull's width is open water all along the sail")
	_check(Boat.axis_for(Vector2(64, 32), "v") == "u" and Boat.axis_for(Vector2(64, -32), "u") == "v" and Boat.axis_for(Vector2(64, 0), "v") == "v", "the hull turns to the way it sails")
	_check(Sailing.path_px(path) > 0.0 and Sailing.num("speed_px", 0.0) > 0.0, "the trip has a length and a speed from data/sailing.json")


func _spawn(trip_start: Vector2i) -> Array:
	var h := runner.call("_spawn_hero", SEED, trip_start, PRI, [], {}, true) as Array
	var hero: Hero = h[1]
	hero.bag.add("fishing_rod")
	hero.skills.values["fishing"] = 50.0
	hero.teleport(trip_start)
	hero.settle_left = 0.0
	return h


## A hero with a rod who likes fishing takes the boat: boards, sails out, catches deep-ocean fish aboard, comes home ashore.
func voyage_flow() -> void:
	var g: WorldGenerator = runner.call("_gen", SEED)
	var found := _first_trip(g)
	if found.is_empty():
		_check(false, "no trip in the test world")
		return
	var trip: Dictionary = found[2]
	var h := _spawn(trip["embark"])
	var hero: Hero = h[1]
	var phases := {}
	var caught: Array = []
	hero.fish_caught.connect(func(id: String) -> void:
		caught.append([id, hero.on_boat, hero.fish_water_kind]))
	var offered := Sailing.fish_plan(hero.brain, 1.0)
	_check(not offered.is_empty() and offered["act"] == Brain.Act.FISH and offered["dest"] == trip["embark"], "the brain offers a fishing trip from the dock")
	for i in 6000:
		hero.step(0.1)
		if hero.voyage != null:
			phases[hero.voyage.phase] = true
		if hero.clock > 30.0 and hero.voyage == null and phases.has(Sailing.Phase.BACK) and hero.sail_next_at > 0.0:
			break
	for ph in [Sailing.Phase.BOARD, Sailing.Phase.OUT, Sailing.Phase.FISH, Sailing.Phase.BACK, Sailing.Phase.LAND]:
		_check(phases.has(ph), "the trip went through phase %d (%s)" % [ph, phases.keys()])
	var deep := caught.filter(func(c: Array) -> bool: return DEEP.has(c[0]))
	_check(not deep.is_empty(), "a deep-ocean fish was caught: %s" % [caught])
	_check(deep.all(func(c: Array) -> bool: return c[1] and c[2] == "deep_ocean"), "deep-ocean fish are only caught aboard")
	_check(not hero.on_boat and hero.voyage == null and hero.boat_lift == 0.0, "back ashore: not on the boat")
	_check(g.is_walkable(hero.cell), "the hero stands on land or planks after the trip: %s" % hero.cell)
	_check(hero.sail_next_at > hero.clock, "a cooldown follows the trip (no flip-flop)")
	_check(Sailing.fish_plan(hero.brain, 1.0).is_empty(), "no new trip planned during the cooldown")
	(h[0] as WorldMap).free()


## Deep water is refused without a boat; a hero with no rod gets no trip.
func no_boat_no_deep() -> void:
	var g: WorldGenerator = runner.call("_gen", SEED)
	var found := _first_trip(g)
	if found.is_empty():
		_check(false, "no trip in the test world")
		return
	var trip: Dictionary = found[2]
	var h := _spawn(trip["embark"])
	var hero: Hero = h[1]
	_check(not Fishing.can_fish("deep_ocean", false) and Fishing.can_fish("deep_ocean", true), "deep ocean needs a boat")
	hero.plan = {"act": Brain.Act.FISH, "dest": hero.cell, "node": trip["node"], "work": 1.0, "score": 1.0, "label": "x", "reasons": []}
	hero._begin_work()
	_check(hero.voyage == null and hero.plan.is_empty() and hero.fish_phase == "idle", "no cast into deep ocean from the shore (no trip, no boat)")
	hero.bag.remove("fishing_rod", 1)
	hero.equipment.erase("fishing_rod")
	_check(Sailing.fish_plan(hero.brain, 1.0).is_empty() or hero.has_tool("fishing"), "no rod, no trip")
	(h[0] as WorldMap).free()


## Runs `hero` until its voyage is in `phase` (a few steps in), returns false if it never was.
func _until(hero: Hero, phase: int, steps: int = 4000) -> bool:
	for i in steps:
		hero.step(0.1)
		if hero.voyage != null and int(hero.voyage.phase) == phase:
			for k in 5:
				hero.step(0.1)
			return hero.voyage != null and int(hero.voyage.phase) == phase
	return false


func _roundtrip(d: Dictionary) -> Dictionary:
	return bytes_to_var(var_to_bytes(d)) as Dictionary


func _load(saved: Dictionary) -> Array:
	var h := runner.call("_spawn_hero", SEED, saved["cell"], PRI, [], {}, true) as Array
	var hero: Hero = h[1]
	hero.cell = saved["cell"]
	hero.position = (h[0] as WorldMap).map_to_local(hero.cell)
	SaveGame.restore_hero(hero, saved)
	return h


## A hero saved out at sea (sailing out, fishing, sailing home) is loaded still aboard in the same phase, goes on
## with the trip; loaded after a long time away it has finished the trip: ashore, the catch in its log. A v11 save loads.
func save_out() -> void:
	_save_case(Sailing.Phase.OUT, true)


func save_fishing() -> void:
	_save_case(Sailing.Phase.FISH, false)


func save_returning() -> void:
	_save_case(Sailing.Phase.BACK, false)


func _save_case(only: int, with_v11: bool) -> void:
	var g: WorldGenerator = runner.call("_gen", SEED)
	var found := _first_trip(g)
	if found.is_empty():
		_check(false, "no trip in the test world")
		return
	var h := _spawn(found[2]["embark"])
	var hero: Hero = h[1]
	var world: WorldMap = h[0]
	var saves := {}
	for ph in [only]:
		if not _until(hero, ph):
			_check(false, "never reached phase %d" % ph)
			continue
		saves[ph] = _roundtrip(SaveGame.capture(world, hero, 100.0)["hero"])
	world.free()
	for ph: int in saves:
		var d: Dictionary = saves[ph]
		_check(d.has("voyage") and d["cell"] != null, "a hero at sea is saved with its voyage (phase %d)" % ph)
		var l := _load(d)
		var hero2: Hero = l[1]
		_check(hero2.voyage != null and int(hero2.voyage.phase) == ph and hero2.on_boat and hero2.cell == d["cell"], "loaded at once: still aboard in phase %d" % ph)
		_check(hero2.voyage.boat != null and hero2.state == Walker.State.WORKING and hero2.boat_lift > 0.0, "the boat and the working hero are restored")
		hero2.settle(8.0, d.get("plan", {}))
		for i in 3:
			hero2.step(0.1)
		_check(hero2.voyage != null and int(hero2.voyage.phase) == ph, "settling after the load keeps the trip (phase %d)" % ph)
		if ph == Sailing.Phase.OUT:
			for i in 600:
				hero2.step(0.5)
				if hero2.voyage == null:
					break
			_check(hero2.voyage == null and not hero2.on_boat and g.is_walkable(hero2.cell), "the loaded trip carries on to the landing (phase %d)" % ph)
			(l[0] as WorldMap).free()
			continue
		# Time away: the rest of the trip is played out at once.
		var hero3: Hero = hero2
		hero3.gold = 0
		hero3.bank_gold = 0
		hero3.bank.items.clear()
		for id: String in hero3.bag.items.keys():
			if id != "fishing_rod":
				hero3.bag.items.erase(id)  # (nothing to craft with: the rest of the time away stays on fishing and walking)
		var before := int(hero3.stats.get("fish_caught", 0))
		var out := OfflineProgress.begin(hero3, 150.0)
		for it in 400:
			if OfflineProgress.run(hero3, out, 300000):
				break
		var summary := OfflineProgress.finish(hero3, out)
		_check(hero3.voyage == null and not hero3.on_boat and g.is_walkable(hero3.cell) and hero3.boat_lift == 0.0, "after time away the hero is ashore, off the boat (phase %d)" % ph)
		_check(bool(summary.get("sailed", false)), "the while-away summary mentions the sailing (phase %d)" % ph)
		if ph == Sailing.Phase.FISH:
			var deep := 0
			for id: String in hero3.fish_log:
				if DEEP.has(id):
					deep += int(hero3.fish_log[id])
			_check(deep >= 1 and int(hero3.stats.get("fish_caught", 0)) > before, "deep-ocean catches were recorded while away (phase %d, %d)" % [ph, deep])
		var text := JSON.stringify(OfflineProgress.summary_sections(summary))
		_check(text.contains("Sailed"), "the summary sections say so: %s" % text.left(120))
		(l[0] as WorldMap).free()
	if not with_v11:
		return
	# An older (v11) save has no voyage and loads as a hero ashore.
	var old: Dictionary = (saves.get(Sailing.Phase.OUT, {}) as Dictionary).duplicate(true)
	old.erase("voyage")
	old["plan"] = {}
	var mig := SaveGame.migrate({"version": 11, "layout_version": BuildingShape.CURRENT, "world": {}, "hero": old})
	_check(int(mig["version"]) == SaveGame.VERSION and SaveGame.VERSION >= 12, "a v11 save migrates to the current version")
	var land := _spawn(found[2]["embark"])
	SaveGame.restore_hero(land[1], (mig["hero"] as Dictionary).merged({"cell": found[2]["embark"]}))
	_check((land[1] as Hero).voyage == null and not (land[1] as Hero).on_boat, "a v11 save loads as a hero not sailing")
	(land[0] as WorldMap).free()


## The cog needs a berth: the home city of each warm seed (tools/check.ps1 -WarmSeeds) has one with a way to deep ocean
## (or at least a cog berth: some seeds have no coast at all).
func cog_berths() -> void:
	var report: Array[String] = []
	var any_trip := false
	for sd in [4242, 7, 1618]:
		var g: WorldGenerator = runner.call("_gen", sd)
		var piers := g.town.piers()
		var cogs := 0
		var trips := 0
		for pier: Dictionary in piers:
			for bi in (pier["berths"] as Array).size():
				if String(pier["berths"][bi]["boat"]) == "cog":
					cogs += 1
					if not Sailing.trip_for(g, pier, bi).is_empty():
						trips += 1
		report.append("seed %d: %d piers, %d cog berths, %d with a trip" % [sd, piers.size(), cogs, trips])
		any_trip = any_trip or trips > 0
		_check(piers.is_empty() or cogs > 0, "a harbour city has a cog berth (%s)" % report[-1])
	print("COG BERTHS: ", report)
	_check(any_trip, "at least one warm seed has a cog trip: %s" % [report])


## On deck: the hero stands beside the rail on the near side, the boat is the cog, and the cast bobber lands in the water
## beyond the rail on the near side (below and to the side of the hero, not off to the east).
func deck_and_bobber() -> void:
	var g: WorldGenerator = runner.call("_gen", SEED)
	var found := _first_trip(g)
	if found.is_empty():
		_check(false, "no trip in the test world")
		return
	var trip: Dictionary = found[2]
	var h := _spawn(trip["embark"])
	var hero: Hero = h[1]
	_check(_until(hero, Sailing.Phase.FISH), "reached the fishing phase")
	var v := hero.voyage
	if v == null:
		(h[0] as WorldMap).free()
		return
	var world: WorldMap = h[0]
	_check(v.boat != null and Boat.KIND == "cog" and v.boat.axis == String(trip["cast_axis"]), "the cog lies the way the cast was planned")
	var centre := world.map_to_local(hero.cell)
	_check(hero.position.is_equal_approx(centre + Sailing.deck_px(v.boat.axis)) and v.boat.position.is_equal_approx(centre), "the hero stands at the rail, the hull's centre is mid-boat")
	_check(hero.boat_lift > 10.0, "the hero is lifted to deck height: %.1f" % hero.boat_lift)
	var off := v.water_offset(hero)
	var want := world.map_to_local(trip["node"]) - hero.position
	_check(absf(off.x - want.x) < 0.5 and absf(off.y - (want.y + Sailing.num("boat_lift_px", 20.0))) < 0.5, "the line is aimed at the water cell")
	_check(world.generator.tile_at(trip["node"]) == WorldGenerator.Tile.WATER, "the bobber's cell is water")
	_check(absf(want.x) < 140.0 and want.y > 0.0, "the bobber lands near and on the near side of the boat: %s" % want)
	hero.step(0.5)
	_check(hero._fishing_line != null and is_instance_valid(hero._fishing_line), "the rod line is out")
	# the wake: only while the boat moves
	_check(not v.boat.wake_on, "no new foam while the boat holds still")
	world.free()


## Under way: the cog moves slower than the old rowboat did, throws foam, and the hero rides at the same pace.
func wake_while_sailing() -> void:
	var g: WorldGenerator = runner.call("_gen", SEED)
	var found := _first_trip(g)
	if found.is_empty():
		_check(false, "no trip in the test world")
		return
	var h := _spawn(found[2]["embark"])
	var hero: Hero = h[1]
	_check(_until(hero, Sailing.Phase.OUT), "reached the sail out")
	var v := hero.voyage
	for i in 20:
		hero.step(0.1)
	_check(v != null and v.boat.wake_on and v.boat.foam_count() > 0, "foam spreads while the boat sails")
	_check(Sailing.num("speed_px", 99.0) < 90.0, "the cog is slower than the old rowboat (90 px/s)")
	var p0: Vector2 = v.boat.position
	hero.step(0.1)
	_check(v.boat.position.distance_to(p0) <= Sailing.num("speed_px", 0.0) * 0.1 + 0.5, "the boat moves at the data speed")
	(h[0] as WorldMap).free()


## A version-12 save made at sea in the old rowboat loads safely: the hero is put ashore, no boat, no crash.
func old_rowboat_save() -> void:
	var g: WorldGenerator = runner.call("_gen", SEED)
	var found := _first_trip(g)
	if found.is_empty():
		_check(false, "no trip in the test world")
		return
	var h := _spawn(found[2]["embark"])
	var hero: Hero = h[1]
	_check(_until(hero, Sailing.Phase.OUT), "reached the sail out")
	var d := _roundtrip(SaveGame.capture(h[0], hero, 100.0)["hero"])
	(h[0] as WorldMap).free()
	_check((d["voyage"] as Dictionary).get("boat", "") == "cog", "the voyage records its boat kind")
	(d["voyage"] as Dictionary).erase("boat")
	((d["voyage"] as Dictionary)["trip"] as Dictionary).erase("cast_axis")
	var l := _load(d)
	var hero2: Hero = l[1]
	_check(hero2.voyage == null and not hero2.on_boat and hero2.boat_lift == 0.0 and g.is_walkable(hero2.cell), "an old rowboat voyage lands the hero ashore: %s" % hero2.cell)
	for i in 10:
		hero2.step(0.1)
	(l[0] as WorldMap).free()
