class_name OfflineProgress
extends RefCounted
## Progress while the game was closed (milestone 11). Time away runs at RATE (half
## speed) with no cap, simulated statistically in ticks rather than frame by frame:
## each tick the hero does one activity, picked by the same slider-times-personality
## weights the brain uses. Gathering rolls real swings (so rare finds and skill gains
## follow the normal rules), exploring reveals real map along a wandering walk, and
## fights are resolved from the combat maths against monsters of the area. Town runs
## (selling, banking, crafting, deeds) happen when the bag fills and every couple of
## hours, and cost the walk there and back. The last half hour (simulated) is not
## estimated but played out for real by the hero itself, so they really travel, and
## where they end up matches what the summary says. Statistical fights never kill.
## A short absence is played out entirely.

const RATE := 0.5
## Every this many seconds of game time away, the hero's own life moves on (chats, training, drinks).
const LIFE_EVENT_EVERY := 300.0
const TICK := 30.0
const MAX_TICKS := 6000  # longer absences use longer ticks
const TOWN_RUN_EVERY := 7200.0  # simulated seconds
const REVEAL_CAP := 25000  # most map cells revealed in one absence
const WANDER_LIMIT := 400.0  # tiles from where the hero was
const SEARCH_SECONDS := 150.0  # time to find a fair fight, at average monster density
const LIVE_SECONDS := 480.0  # the last 8 simulated minutes are played out for real (the rest is estimated)
const LIVE_STEP := 0.75
const MAX_CATCH_UP_MSEC := 8000  # the whole catching up never takes longer than this of real time
const CRAFT_SESSION := 240.0  # estimated time per crafting session, walking included


## Simulates `real_seconds` away in one go (tests). Returns a summary (see `summary_lines`).
static func simulate(hero: Hero, real_seconds: float) -> Dictionary:
	var out := begin(hero, real_seconds)
	run(hero, out, -1)
	return finish(hero, out)


## The game spreads the catching up over frames behind a progress screen, and never lets
## it take longer than MAX_CATCH_UP_MSEC of real time (the rest simply passes):
##   var out := begin(hero, away); while not run(hero, out, budget): await a frame;
##   finish(hero, out). First the earlier part of the absence is estimated, then the last
##   stretch is played out for real.
static func begin(hero: Hero, real_seconds: float) -> Dictionary:
	hero.meal_pass(real_seconds)  # (no eating while away; a meal in progress just runs down)
	var sailed := Sailing.catch_up(hero, real_seconds)  # (a hero away aboard a boat first finishes the trip)
	real_seconds = maxf(0.0, real_seconds - float(sailed["used"]))
	var sim := maxf(0.0, real_seconds) * RATE
	var out := {
		"real_seconds": real_seconds, "sim_seconds": sim, "kills": 0, "kills_by": {}, "loot": {}, "kill_gold": 0, "magic": [], "gathered": {}, "rares": [],
		"tiles": 0, "walked": 0, "walked_before": int(hero.stats.get("tiles_walked", 0)), "town_runs": 0, "gold_before": hero.gold + hero.bank_gold,
		"skills_before": hero.skills.values.duplicate(), "house_before": Housing.tier(hero),
		"crafted_before": int(hero.stats.get("items_crafted", 0)),
		"wishes_before": int(hero.stats.get("wishes_fulfilled", 0)),
		"friends_before": hero.life.friend_count(),
		"hunted": 0, "magic_ids": [], "fish_before": int(hero.stats.get("fish_caught", 0)) - int(sailed["caught"]), "sailed": bool(sailed["sailed"]),
		"places_before": hero.memory.places.keys(), "biomes_before": hero._biomes_seen.keys(),
	}
	(out["gathered"] as Dictionary).merge(sailed["gathered"])
	(out["rares"] as Array).append_array(sailed["rares"])
	out["live_total"] = 0.0
	out["live_done"] = 0.0
	out["tiles_before"] = int(hero.stats.get("tiles_explored", 0))
	out["t0"] = Time.get_ticks_msec()
	out["phase"] = "done"
	out["st"] = {}
	if sim < 1.0:
		return out
	hero.skills.quiet = true  # the summary lists the gains instead of hundreds of pop-ups
	hero.ledger = {}  # everything made, sold, smelted and banked while away
	var live := minf(sim, LIVE_SECONDS)  # the last stretch is played out for real
	out["st"] = {
		"left": sim - live, "live": live, "tick": maxf(TICK, sim / MAX_TICKS), "weights": _weights(hero), "walker": hero.cell,
		"heading": hero.rng().randf_range(-PI, PI), "since_town": 0.0, "revealed": 0, "kill_carry": 0.0, "swing_carry": 0.0, "craft_carry": 0.0,
	}
	out["phase"] = "estimate"
	return out


## How far through the catching up (0..1), for the progress screen.
static func progress(out: Dictionary) -> float:
	var sim := float(out["sim_seconds"])
	if sim <= 0.0 or String(out["phase"]) == "done":
		return 1.0
	var st: Dictionary = out["st"]
	var remaining := float(out["live_total"]) - float(out["live_done"])
	if String(out["phase"]) == "estimate":
		remaining = float(st["left"]) + float(st["live"])
	return clampf(1.0 - remaining / sim, 0.0, 1.0)


## Does some more of the catching up, for at most `budget_usec` of real time (negative: all of
## it). Returns true when it's finished.
static func run(hero: Hero, out: Dictionary, budget_usec: int) -> bool:
	var t0 := Time.get_ticks_usec()
	while true:
		match String(out["phase"]):
			"done":
				return true
			"estimate":
				var st: Dictionary = out["st"]
				if float(st["left"]) > 0.0:
					_estimate_tick(hero, out, st)
				else:
					_estimate_done(hero, out)
			"live":
				if float(out["live_done"]) >= float(out["live_total"]) or hero.boss_pending():
					out["phase"] = "done"
				else:
					_live_step(hero, out)
		if budget_usec >= 0:
			if Time.get_ticks_msec() - int(out["t0"]) > MAX_CATCH_UP_MSEC:
				_give_up(hero, out)  # taking too long: the rest of the time just passes
			elif Time.get_ticks_usec() - t0 >= budget_usec:
				return String(out["phase"]) == "done"
	return true


## One tick of the estimated part: the hero does one activity, picked by their priorities.
static func _estimate_tick(hero: Hero, out: Dictionary, st: Dictionary) -> void:
	var rng := hero.rng()
	var dt := minf(float(st["tick"]), float(st["left"]))
	st["left"] = float(st["left"]) - dt
	hero.clock += dt
	hero.life.tick(dt)  # needs, wishes and mood move on while away too
	_life_events(hero, out, st, dt)
	st["life_n"] = int(st.get("life_n", 0)) + 1
	if int(st["life_n"]) % 25 == 0:
		st["weights"] = _weights(hero)  # and so does what the hero feels like doing
	st["since_town"] = float(st["since_town"]) + dt
	var act := _pick(st["weights"], rng)
	match act:
		"mining", "lumberjacking", "fishing":
			st["swing_carry"] = _gather(hero, act, dt, float(st["swing_carry"]), out, rng)
		"foraging":
			st["forage_carry"] = _forage(hero, dt, float(st.get("forage_carry", 0.0)), out, rng)
		"combat":
			st["kill_carry"] = _fight(hero, dt, float(st["kill_carry"]), out, rng)
		"explore":
			hero.skills.use("exploration", dt, rng)
			if int(st["revealed"]) < REVEAL_CAP and not hero.in_dungeon():
				var r := _wander(hero, st["walker"], float(st["heading"]), dt, rng)
				st["walker"] = r[0]
				st["heading"] = r[1]
				st["revealed"] = int(st["revealed"]) + int(r[2])
				out["walked"] = int(out["walked"]) + int(r[3])
		"craft":
			st["craft_carry"] = float(st["craft_carry"]) + dt
			if float(st["craft_carry"]) >= CRAFT_SESSION:
				st["craft_carry"] = 0.0
				var station := Crafting.best_station(hero)
				if station != "":
					hero._craft_session(station)
				else:
					st["weights"] = _weights(hero)  # out of materials and gold
	if hero.bag.is_full() or float(st["since_town"]) >= TOWN_RUN_EVERY or (Economy.can_buy_tool(hero) and float(st["since_town"]) > 600.0):
		_town_run(hero, out)
		hero.life.on_town_visit()
		if hero.life.is_interested("social"):
			hero.life.fill("social", 0.5)  # a natter while in town
		if hero.house != null and hero.life.is_interested("home"):
			hero.life.fill("comfort", 0.5)  # and a night at home
		var trip := minf(float(st["left"]), _town_trip_seconds(hero))  # walking there and back takes time too
		st["left"] = float(st["left"]) - trip
		hero.clock += trip
		st["since_town"] = 0.0
		st["weights"] = _weights(hero)  # a new tool (or deed) changes what the hero can do


## The estimated part is over: put the hero where their wandering took them, then start the
## stretch played out for real.
static func _estimate_done(hero: Hero, out: Dictionary) -> void:
	var st: Dictionary = out["st"]
	Stall.tick(hero)
	if float(out["sim_seconds"]) > float(st["live"]):
		var walker: Vector2i = st["walker"]
		if walker != hero.cell and hero.world().is_walkable(walker):
			hero.teleport(walker)  # wherever the wandering took them
		_carry_on(hero)  # then a fresh decision for the stretch played out for real
	out["live_total"] = float(st["live"])
	_live_start(hero, out)
	out["phase"] = "live"


## Out of time: whatever is left of the absence just passes (the hero ends where they were).
static func _give_up(hero: Hero, out: Dictionary) -> void:
	var st: Dictionary = out["st"]
	if String(out["phase"]) == "estimate":
		hero.clock += float(st["left"]) + float(st["live"])  # (the stretch that would have been played out too)
		st["left"] = 0.0
		Stall.tick(hero)
		var walker: Vector2i = st["walker"]
		if walker != hero.cell and hero.world().is_walkable(walker):
			hero.teleport(walker)
		_carry_on(hero)
		out["live_total"] = 0.0
	# (in the played-out stretch `finish` adds the unplayed time to the clock)
	out["phase"] = "done"


## Share of time per activity, from the sliders and personality (like the brain).
static func _weights(hero: Hero) -> Dictionary:
	var pr := hero.priorities
	var p := hero.personality
	var b := hero.brain
	var gather_total := maxf(1.0, float(pr["mining"]) + float(pr["lumberjacking"]) + float(pr.get("fishing", 0.0)))
	var w := {
		"explore": b._weight(float(pr["explore"]), p.bias("explore")),
		"mining": b._weight(float(pr["gather"]) * float(pr["mining"]) / gather_total, p.bias("mining")) * Housing.gather_boost(hero, "mining") if hero.has_tool("mining") else 0.0,
		"lumberjacking": b._weight(float(pr["gather"]) * float(pr["lumberjacking"]) / gather_total, p.bias("lumberjacking")) * Housing.gather_boost(hero, "lumberjacking") if hero.has_tool("lumberjacking") else 0.0,
		"fishing": b._weight(float(pr["gather"]) * float(pr.get("fishing", 0.0)) / gather_total, p.bias("fishing")) * Housing.gather_boost(hero, "fishing") if hero.has_tool("fishing") else 0.0,
		"foraging": b._weight(float(pr["gather"]) * float(pr.get("foraging", 0.0)) / 100.0, p.bias("gather")),
		"combat": maxf(b._weight(float(pr.get("combat", 0.0)), p.bias("combat")), b._tool_money_weight()),
		"craft": b._weight(float(pr.get("craft", 0.0)), p.bias("craft")) if Crafting.best_station(hero) != "" else 0.0,
	}
	return w


static func _pick(weights: Dictionary, rng: RandomNumberGenerator) -> String:
	var total := 0.0
	for k: String in weights:
		total += float(weights[k])
	var x := rng.randf() * total
	for k: String in weights:
		x -= float(weights[k])
		if x <= 0.0:
			return k
	return "explore"  # nothing weighted: wander (the hero never just rests)


## Swings at rocks or trees for `dt` seconds (some of it spent walking between nodes).
static func _gather(hero: Hero, kind: String, dt: float, carry: float, out: Dictionary, rng: RandomNumberGenerator) -> float:
	if kind == "fishing":
		return _fish(hero, dt, carry, out, rng)
	var gen := hero.world().generator
	var skill := hero.skills.value(kind)
	var swing := Gathering.swing_seconds(skill, hero.story.bonus("gather_speed"), kind)
	var swings := dt * 0.8 / swing + carry  # a fifth of the time goes on walking between nodes
	var n := int(swings)
	var danger: int = {"lumberjacking": 1, "fishing": 1}.get(kind, 2)  # mining happens in the hills and peaks
	danger = maxi(danger, gen.biome_danger(gen.biome_at(hero.cell)))
	var gathered: Dictionary = out["gathered"]
	var per_find := Gathering.units_per_find(kind, rng)  # (one roll stands for the whole stretch away)
	for i in n:
		if hero.bag.is_full() or not hero.has_tool(kind):
			break
		hero._wear_tool(kind)
		if rng.randf() >= Gathering.find_chance(kind, hero.skills.value(kind)):
			continue
		var vein: Dictionary = {}
		var units := per_find
		if kind == "mining":  # as in play: one ore a swing, scarce ore in piles of 1 or 2
			vein = Gathering.roll(kind, hero.skills.value(kind), danger, hero.rare_multiplier(), rng)
			units = Gathering.units_of(kind, String(vein["id"]), per_find, rng)
		for u in units:
			var res: Dictionary = vein if not vein.is_empty() else Gathering.roll(kind, hero.skills.value(kind), danger, hero.rare_multiplier(), rng)
			hero.bag.add(res["id"])
			gathered[res["id"]] = int(gathered.get(res["id"], 0)) + 1
			hero.stats["resources_gathered"] += 1
			var stat: String = {"mining": "ore_mined", "lumberjacking": "logs_chopped", "fishing": "fish_caught"}[kind]
			hero.stats[stat] = int(hero.stats.get(stat, 0)) + 1
			if res["rare"]:
				hero.stats["rare_finds"] += 1
				(out["rares"] as Array).append(Inventory.item_name(res["id"]))
	hero.skills.use(kind, dt * 0.8, rng)
	if kind == "mining" and Housing.wants_to_build(hero):
		hero.skills.use("masonry", dt * 0.4, rng)
	return swings - n


## Picks wild plants for `dt` seconds (a fifth of it walking between spots): the plants of the hero's biome that
## their Herbalism opens, 1-3 a picking, as in play.
static func _forage(hero: Hero, dt: float, carry: float, out: Dictionary, rng: RandomNumberGenerator) -> float:
	var skill := hero.skills.value(Foraging.SKILL)
	var pickings := dt * 0.8 / Foraging.swing_seconds(skill) + carry
	var n := int(pickings)
	var key: String = Foraging.CAVE if Dungeons.is_dungeon(hero.cell) else String(WorldGenerator.BIOME_KEYS[hero.world().generator.biome_at(hero.cell)])
	var gathered: Dictionary = out["gathered"]
	for i in n:
		if hero.bag.is_full():
			break
		var id := Foraging.pick(key, skill, rng)
		if id == "":
			break
		for u in Foraging.yield_units(rng):
			hero.bag.add(id)
			gathered[id] = int(gathered.get(id, 0)) + 1
			hero.stats["resources_gathered"] += 1
			hero.stats["plants_foraged"] = int(hero.stats.get("plants_foraged", 0)) + 1
		if Foraging.is_rare(id):
			hero.stats["rare_finds"] += 1
			(out["rares"] as Array).append(Inventory.item_name(id))
		for fid in Foraging.fibre_finds(id, skill, rng):
			hero.bag.add(fid)
			hero.stats["rare_finds"] += 1
			(out["rares"] as Array).append(Inventory.item_name(fid))
	hero.skills.use(Foraging.SKILL, dt * 0.8, rng)
	return pickings - n


## Casts for `dt` seconds (some of it spent walking between spots): one fish a cast, as in play, from the water
## the hero's biome has (the coast by the sea is not known here: lake water, marsh or oasis).
static func _fish(hero: Hero, dt: float, carry: float, out: Dictionary, rng: RandomNumberGenerator) -> float:
	var boat_share := Sailing.offline_share(hero)  # (a boat at a dock in reach: deep ocean, minus a fixed round trip)
	var casts := dt * 0.8 * boat_share / Fishing.mean_cast_seconds() + carry
	var n := int(casts)
	var biome := hero.world().generator.biome_at(hero.cell)
	var water := "marsh" if biome == WorldGenerator.Biome.SWAMP else ("oasis" if biome == WorldGenerator.Biome.DESERT else "lake")
	if boat_share < 1.0:
		water = "deep_ocean"
	var gathered: Dictionary = out["gathered"]
	for i in n:
		if hero.bag.is_full() or not hero.has_tool("fishing"):
			break
		hero._wear_tool("fishing")
		var skill := hero.skills.value("fishing")
		if not Fishing.roll_landed(skill, rng):
			continue
		var id := Fishing.pick(water, skill, rng)
		hero.record_catch(id)
		gathered[id] = int(gathered.get(id, 0)) + 1
		if Fishing.is_super_rare(id):
			hero.stats["rare_finds"] += 1
			(out["rares"] as Array).append(Inventory.item_name(id))
	hero.skills.use("fishing", dt * 0.8, rng)
	return casts - n


## Hunts monsters of the area for `dt` seconds: only ones the hero would win against.
static func _fight(hero: Hero, dt: float, carry: float, out: Dictionary, rng: RandomNumberGenerator) -> float:
	var gen := hero.world().generator
	var biome := gen.biome_at(hero.cell)
	var kind := Combat.pick_monster(WorldGenerator.BIOME_KEYS[biome], rng.randf())
	if kind == "":
		return carry
	var me := hero.fighter(true)
	var foe := Combat.monster_fighter(kind)
	if Combat.risk(me, foe) > hero.brain.risk_limit(0.3):
		hero.skills.use("tracking", dt * 0.3, rng)  # looked for a fair fight, found none
		return carry
	# Finding a fair fight takes a while (monsters are spread out, more so in quiet
	# biomes); then the fight itself.
	var density := float((Combat.monster_data().get("density", {}) as Dictionary).get(WorldGenerator.BIOME_KEYS[biome], 0.8))
	var search := SEARCH_SECONDS / maxf(0.2, density)
	var kill_time := float(foe["hp"]) / maxf(0.01, Combat.dps(me, foe)) + search
	var kills := dt / kill_time + carry
	var n := int(kills)
	var def := Combat.monster_def(kind)
	var loot: Dictionary = def.get("loot", {})
	var monster_name := String(def.get("name", kind))
	var by_kind: Dictionary = out["kills_by"]
	var found: Dictionary = out["loot"]
	var animal := Combat.is_animal(kind)
	for i in n:
		var g: Array = loot.get("gold", [0, 0])
		var coins := rng.randi_range(int(g[0]), int(g[1]))
		hero.gold += coins
		out["kill_gold"] = int(out["kill_gold"]) + coins
		hero.roll_spell_scroll(rng)
		var items: Dictionary = loot.get("items", {})
		for id: String in items:
			if rng.randf() < float(items[id]) and not hero.bag.is_full():
				hero.bag.add(id)
				found[id] = int(found.get(id, 0)) + 1
		for magic: String in hero.roll_drops("kill", "a " + monster_name):
			(out["magic_ids"] as Array).append(magic)
			(out["magic"] as Array).append("%s (%s)" % [Gear.name_of(magic), MagicItems.describe(Gear.props(magic))])
		hero.stats["monsters_killed"] += 1
		out["kills"] = int(out["kills"]) + 1
		by_kind[monster_name] = int(by_kind.get(monster_name, 0)) + 1
		if animal:
			out["hunted"] = int(out["hunted"]) + 1
	var fight_secs := minf(dt, n * (kill_time - search))
	if fight_secs > 0.0:
		var w := hero.weapon_def()
		hero.skills.use(String(w.get("skill", "wrestling")), fight_secs, rng)
		hero.skills.use("tactics", fight_secs, rng)
		hero.skills.use("defense", fight_secs, rng)
	return kills - n


## A wandering walk through walkable land, revealing the map as it goes.
## Returns [where it ended, heading, cells revealed].
static func _wander(hero: Hero, from: Vector2i, heading: float, dt: float, rng: RandomNumberGenerator) -> Array:
	var world := hero.world()
	var gen := world.generator
	var steps := mini(int(dt * hero.move_speed_tiles * 0.3), 120)  # exploring includes stops and detours
	var pos := from
	var count := 0
	var moved := 0
	var radius := hero.reveal_radius()
	for i in steps:
		heading += rng.randf_range(-0.35, 0.35)
		var pref := hero.preferred_direction()
		if pref != Vector2.ZERO:
			heading = lerp_angle(heading, pref.angle(), 0.05)
		if Vector2(pos - hero.cell).length() > WANDER_LIMIT:
			heading = lerp_angle(heading, Vector2(hero.cell - pos).angle(), 0.5)
		var next := pos + Vector2i(Vector2.RIGHT.rotated(heading).round())
		if not gen.is_walkable(next) or not gen.relief_allows(pos, next) or Dungeons.is_dungeon(next):
			heading += PI * rng.randf_range(0.5, 1.5)
			continue
		pos = next
		moved += 1
		if i % 3 == 0:
			count += world.reveal(pos, radius).size()
	return [pos, heading, count, moved]


## Selling, banking, crafting, deeds and furniture, as on a normal town run; and
## placing a deed if one is waiting.
static func _town_run(hero: Hero, out: Dictionary) -> void:
	if hero.house != null:
		Housing.store(hero)
	var stops := Economy.plan_stops(hero)
	if not stops.has("bank"):
		stops.append("bank")
	for b in stops:
		if b in Crafting.STATIONS:
			hero._craft_at(b)
		Economy.do_stop(hero, b)
		if b in Crafting.STATIONS:
			Housing.do_workshop(hero, b)
	hero.stats["town_visits"] += 1
	hero.memory.last_town_visit = hero.clock
	out["town_runs"] = int(out["town_runs"]) + 1
	var deed_id := Housing.deed_in_bag(hero)
	if deed_id != "":
		var site := Housing.choose_site(hero, deed_id)  # on the hero's own land, bought or grown first (owner 2026-12-20)
		var plot: Rect2i = site.get("rect", Rect2i())
		if plot.has_area() and Land.buy(hero, site["land"]):
			var upgrade := hero.house != null
			var old_name := hero.house.kind_name() if upgrade else ""
			Housing.place(hero, deed_id, plot)
			hero.stats["houses_built"] = int(hero.stats.get("houses_built", 0)) + 1
			if upgrade:
				hero.say("house_upgraded", {"item": hero.house.kind_name(), "old": old_name})
			else:
				hero.say("house_built", {"item": hero.house.kind_name(),
					"biome": WorldGenerator.BIOME_NAMES[hero.world().generator.biome_at(hero.house.center())]})


static func _finish(hero: Hero, out: Dictionary) -> Dictionary:
	hero.skills.quiet = false
	hero.fatigue = 0.0
	if not hero.is_ghost:
		hero.hp = hero.max_hp
	hero._stats_updated()
	var gains: Array[Dictionary] = []
	var before: Dictionary = out["skills_before"]
	for id: String in hero.skills.values:
		var d := float(hero.skills.values[id]) - float(before.get(id, 0.0))
		if d >= 0.05:
			gains.append({"id": id, "name": Skills.display_name(id), "gain": d, "value": float(hero.skills.values[id])})
	gains.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a["gain"] > b["gain"])
	out["skill_gains"] = gains
	var total := 0.0
	for id: String in hero.skills.values:
		total += maxf(0.0, float(hero.skills.values[id]) - float(before.get(id, 0.0)))
	out["skill_total_gain"] = total
	out["gold"] = hero.gold + hero.bank_gold - int(out["gold_before"])
	out["crafted"] = int(hero.stats.get("items_crafted", 0)) - int(out["crafted_before"])
	out["wishes"] = int(hero.stats.get("wishes_fulfilled", 0)) - int(out.get("wishes_before", 0))
	out["new_friends"] = maxi(0, hero.life.friend_count() - int(out.get("friends_before", 0)))
	out["house_after"] = Housing.tier(hero)
	out.erase("skills_before")
	return out


static func duration_text(seconds: float) -> String:
	var s := int(seconds)
	if s >= 86400:
		return "%d day%s %d h" % [s / 86400, "" if s / 86400 == 1 else "s", (s % 86400) / 3600]
	if s >= 3600:
		return "%d h %d min" % [s / 3600, (s % 3600) / 60]
	return "%d min" % maxi(1, s / 60)


## Where each skill gets trained, for the summary ("Trained Blacksmithing at the forge").
const TRAINED_AT := {
	"blacksmithing": "at the forge", "carpentry": "at the workbench", "tailoring": "at the loom",
	"mining": "at the rock face and the furnace", "lumberjacking": "among the trees", "masonry": "while dressing stone",
	"exploration": "out in the wilds", "fishing": "at the water's edge", "herbalism": "among the wild plants", "scribing": "over the parchment", "tracking": "on the hunt", "tactics": "in battle", "defense": "in battle",
	"swordsmanship": "in battle", "mace_fighting": "in battle", "archery": "in battle", "wrestling": "in battle",
	"healing": "while binding wounds", "appraisal": "while haggling", "begging": "on the street corner",
}


## Human-readable lines for the "While you were away…" panel: what was gathered, what was
## made and what became of it, the fights, and each skill's progress.
static func summary_lines(hero: Hero, s: Dictionary) -> Array[String]:
	var lines: Array[String] = []
	lines.append("Away for %s." % duration_text(float(s["real_seconds"])))
	var gathered: Dictionary = s.get("gathered", {})
	if not gathered.is_empty():
		var parts: Array[String] = []
		for id: String in gathered:
			parts.append("%dx %s" % [int(gathered[id]), Inventory.item_name(id)])
		lines.append("Gathered " + Ledger.join(parts) + ".")
	var rares: Array = s.get("rares", [])
	if not rares.is_empty():
		lines.append("Rare finds: " + Ledger.join(_times(rares)) + ".")
	# Town work: smelting, crafting and what became of it, sales, purchases, repairs, banking.
	for phrase in Ledger.describe(s.get("ledger", {}), true):
		lines.append(phrase.left(1).to_upper() + phrase.substr(1) + ".")
	if int(s.get("kills", 0)) > 0:
		var by: Dictionary = s.get("kills_by", {})
		var kinds: Array[String] = []
		var names := by.keys()
		names.sort_custom(func(a: String, b: String) -> bool: return int(by[a]) > int(by[b]))
		for n: String in names:
			kinds.append(Ledger.count_text(int(by[n]), n))
		lines.append("Defeated %d monster%s: %s." % [int(s["kills"]), "s" if int(s["kills"]) > 1 else "", Ledger.join(kinds)])
		var loot_parts: Array[String] = ["%d gold" % int(s.get("kill_gold", 0))]
		var found: Dictionary = s.get("loot", {})
		for id: String in found:
			loot_parts.append("%dx %s" % [int(found[id]), Inventory.item_name(id)])
		lines.append("Their loot: " + Ledger.join(loot_parts) + ".")
	var treasure: Array[String] = _times(s.get("magic", []))
	if not treasure.is_empty():
		lines.append("Treasure found: " + Ledger.join(treasure) + ". It's in your bag; you decide whether to wear or sell it.")
	if int(s.get("meters", 0)) > 0:
		lines.append("Travelled %s meters." % _thousands(int(s["meters"])))
	for g: Dictionary in (s.get("skill_gains", []) as Array).slice(0, 8):
		var where := String(TRAINED_AT.get(g["id"], ""))
		lines.append("Trained %s%s: %.1f%% → %.1f%% (+%.1f%%)." % [g["name"], " " + where if where != "" else "",
			float(g["value"]) - float(g["gain"]), g["value"], g["gain"]])
	var gold := int(s.get("gold", 0))
	lines.append("%s %d gold overall (%d town run%s)." % ["Earned" if gold >= 0 else "Spent", absi(gold),
		int(s.get("town_runs", 0)), "" if int(s.get("town_runs", 0)) == 1 else "s"])
	if int(s.get("chats", 0)) > 0:
		lines.append("Chatted with townsfolk %d time%s%s." % [int(s["chats"]), "" if int(s["chats"]) == 1 else "s", (" and made %d new friend%s" % [int(s.get("new_friends", 0)), "" if int(s.get("new_friends", 0)) == 1 else "s"]) if int(s.get("new_friends", 0)) > 0 else ""])
	if int(s.get("trained", 0)) > 0:
		lines.append("Trained at the guild %d time%s." % [int(s["trained"]), "" if int(s["trained"]) == 1 else "s"])
	if int(s.get("drinks", 0)) > 0:
		lines.append("Spent %d evening%s over a drink." % [int(s["drinks"]), "" if int(s["drinks"]) == 1 else "s"])
	if int(s.get("wishes", 0)) > 0:
		lines.append("%d wish%s came true." % [int(s["wishes"]), "" if int(s["wishes"]) == 1 else "es"])
	if hero.life != null and hero.life.autonomy:
		lines.append("Feeling %s." % hero.life.mood_word().to_lower())
	if int(s.get("house_after", 0)) > int(s.get("house_before", 0)) and hero.house != null:
		lines.append("Now living in a %s!" % hero.house.kind_name())
	return lines


## The "While you were away…" panel: a few headlines, some of which open to a list.
## Each entry is {"text": headline, "details": [[left, right], ...]} (no details: not expandable).
static func summary_sections(s: Dictionary) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	# Items found: gathered goods, monster loot and treasure, the most valuable first.
	var counts := {}
	for key in ["gathered", "loot"]:
		var d: Dictionary = s.get(key, {})
		for id: String in d:
			counts[id] = int(counts.get(id, 0)) + int(d[id])
	for id: String in s.get("magic_ids", []):
		counts[id] = int(counts.get(id, 0)) + 1
	var rows: Array[Dictionary] = []
	var found := 0
	for id: String in counts:
		var n := int(counts[id])
		found += n
		var item_name := Inventory.item_name(id)
		if Gear.is_gear(id) and not Gear.props(id).is_empty():
			item_name += " (%s)" % MagicItems.describe(Gear.props(id))
		rows.append({"name": item_name, "n": n, "value": int(Inventory.item_def(id).get("value", 0)) * n})
	rows.sort_custom(func(a: Dictionary, b: Dictionary) -> bool:
		return int(a["value"]) > int(b["value"]) if a["value"] != b["value"] else String(a["name"]) < String(b["name"]))
	if found > 0:
		var details: Array = []
		for r in rows:
			details.append(["%d× %s" % [r["n"], r["name"]] if int(r["n"]) > 1 else String(r["name"]), "%s g" % _thousands(int(r["value"]))])
		out.append({"text": _thousands(found) + (" item" if found == 1 else " items") + " found", "details": details})
	var crafted := int(s.get("crafted", 0))
	if crafted > 0:
		out.append({"text": Ledger.count_text(crafted, "item") + " crafted", "details": []})
	var total := float(s.get("skill_total_gain", 0.0))
	if total >= 0.05:
		var details: Array = []
		for g: Dictionary in s.get("skill_gains", []):
			details.append(["%s  %.1f%% → %.1f%%" % [g["name"], float(g["value"]) - float(g["gain"]), g["value"]], "+%.1f%%" % g["gain"]])
		out.append({"text": "+%.1f%% skills trained" % total, "details": details})
	var hunted := int(s.get("hunted", 0))
	var fought := int(s.get("kills", 0)) - hunted
	if fought > 0:
		out.append({"text": Ledger.count_text(fought, "monster") + " fought", "details": []})
	var areas: Array = s.get("areas", [])
	if not areas.is_empty():
		out.append({"text": Ledger.count_text(areas.size(), "area") + " discovered", "details": areas.duplicate()})
	if bool(s.get("sailed", false)):
		out.append({"text": "Sailed out to the deep ocean and back", "details": []})
	var fish := int(s.get("fish", 0))
	if fish > 0:
		out.append({"text": "%s fish caught" % _thousands(fish), "details": []})
	if hunted > 0:
		out.append({"text": Ledger.count_text(hunted, "animal") + " hunted", "details": []})
	return out


## Places and lands first found while away, as [name, kind] rows.
static func _new_areas(hero: Hero, places_before: Array, biomes_before: Array) -> Array:
	var out: Array = []
	for b: int in hero._biomes_seen:
		if not biomes_before.has(b):
			out.append([String(WorldGenerator.BIOME_NAMES[b]), "region"])
	for id: Vector2i in hero.memory.places:
		if places_before.has(id):
			continue
		var p: Dictionary = (hero.memory.places[id] as Dictionary).get("poi", {})
		out.append([String(p.get("name", "A place")), String(p.get("label", "")).to_lower()])
	return out


## The hero carries on from where you left them: town runs while away are accounted for,
## but they are found back at their own spot, picking up where they were (unless that
## spot is no longer safe to stand on).
static func _carry_on(hero: Hero) -> void:
	hero.plan = {}
	var spot := hero.cell
	if not hero.world().is_walkable(spot):
		spot = hero.nearest_walkable(spot, 6)
	hero.teleport(spot)
	hero.rest(0.1)


## How long a trip to the bank and back takes from where the hero is (walking speed,
## with some allowance for winding roads and the town gate).
static func _town_trip_seconds(hero: Hero) -> float:
	if hero.in_dungeon():
		return 600.0
	var bank := hero.brain._bank_spot()
	return Vector2(bank - hero.cell).length() * 1.3 * 2.0 / maxf(0.5, hero.move_speed_tiles) + 60.0


## The last stretch is played out for real: the hero thinks, walks, works, fights and
## goes to town exactly as when you watch (with the monsters nearby moving too), so
## where they end up and what the summary says always match. The map is updated as
## they go; nothing is drawn until the end.
static func _live_start(hero: Hero, out: Dictionary) -> void:
	out["visits_before"] = int(hero.stats.get("town_visits", 0))
	hero.away = {"gathered": {}, "rares": [], "kills": 0, "kills_by": {}, "loot": {}, "kill_gold": 0, "hunted": 0,
		"magic": [], "magic_ids": [], "ledger": hero.ledger.duplicate(true)}
	FloatingText.muted = true
	hero.world().start_catch_up()


## One step of the stretch played out for real: the hero thinks and acts, and nearby monsters move.
static func _live_step(hero: Hero, out: Dictionary) -> void:
	hero.step(LIVE_STEP)
	if hero.spawner != null:
		hero.spawner._process(LIVE_STEP)  # monsters come and go, roam and fight back
		for m in hero.spawner.monsters_near(hero.cell, 16.0):  # far-off ones would only idle
			m.step(LIVE_STEP)
	out["live_done"] = float(out["live_done"]) + LIVE_STEP


## Wraps up: draws the world where the hero is now and completes the summary.
static func finish(hero: Hero, out: Dictionary) -> Dictionary:
	if not hero.away.is_empty():
		FloatingText.muted = false
		hero.world().finish_catch_up(hero.cell)
		var a := hero.away
		hero.away = {}
		hero.ledger = a["ledger"]
		for key in ["gathered", "loot", "kills_by"]:
			var into: Dictionary = out[key]
			for id: String in a[key]:
				into[id] = int(into.get(id, 0)) + int(a[key][id])
		for key in ["kills", "kill_gold", "hunted"]:
			out[key] = int(out[key]) + int(a[key])
		(out["rares"] as Array).append_array(a["rares"])
		(out["magic_ids"] as Array).append_array(a["magic_ids"])
		(out["magic"] as Array).append_array(a["magic"])
		out["town_runs"] = int(out["town_runs"]) + int(hero.stats.get("town_visits", 0)) - int(out["visits_before"])
		# Time not played out (a boss stopped play) still passes.
		hero.clock += maxf(0.0, float(out["live_total"]) - float(out["live_done"]))
	out["tiles"] = int(hero.stats.get("tiles_explored", 0)) - int(out["tiles_before"])
	out["fish"] = int(hero.stats.get("fish_caught", 0)) - int(out.get("fish_before", 0))
	out["areas"] = _new_areas(hero, out.get("places_before", []), out.get("biomes_before", []))
	for k in ["fish_before", "places_before", "biomes_before"]:
		out.erase(k)
	out["meters"] = int(out["walked"]) + int(hero.stats.get("tiles_walked", 0)) - int(out["walked_before"])  # 1 tile = 1 meter
	out["ledger"] = hero.ledger.duplicate(true)
	hero.ledger = {}
	for k in ["live_total", "live_done", "tiles_before", "visits_before"]:
		out.erase(k)
	return _finish(hero, out)


## ["Silver Ore", "Silver Ore", "Gold Ore"] -> ["2x Silver Ore", "Gold Ore"] (in order of first appearance).
static func _times(names: Array) -> Array[String]:
	var counts := {}
	var order: Array[String] = []
	for n: String in names:
		if not counts.has(n):
			order.append(n)
		counts[n] = int(counts.get(n, 0)) + 1
	var out: Array[String] = []
	for n in order:
		out.append("%dx %s" % [counts[n], n] if int(counts[n]) > 1 else n)
	return out


static func _thousands(n: int) -> String:
	var s := str(absi(n))
	var out := ""
	for i in s.length():
		if i > 0 and (s.length() - i) % 3 == 0:
			out += ","
		out += s[i]
	return ("-" if n < 0 else "") + out


## The hero's own life while away, every few minutes of game time: chats that build
## friendships, practice at the guild, a drink of an evening (all as in play, with the same
## rules), so friendships and training move on whether you watch or not.
static func _life_events(hero: Hero, out: Dictionary, st: Dictionary, dt: float) -> void:
	st["life_t"] = float(st.get("life_t", 0.0)) + dt
	if float(st["life_t"]) < LIFE_EVENT_EVERY:
		return
	st["life_t"] = float(st["life_t"]) - LIFE_EVENT_EVERY
	var life := hero.life
	var rng := hero.rng()
	var phase := String(life.phase()["name"])
	var town := hero.world().generator.town
	# Company: a chat with someone from town, friends first.
	if float(life.needs["social"]) < 0.6 and not town.npc_specs.is_empty() and rng.randf() < 0.7:
		var people: Array = town.npc_specs.filter(func(s: Dictionary) -> bool: return String(s.get("name", "")) != "")
		var known: Array = people.filter(func(s: Dictionary) -> bool: return life.friendship(String(s["name"])) > 0.0)
		var pool: Array = known if not known.is_empty() and rng.randf() < 0.65 else people
		var who: Dictionary = pool[rng.randi_range(0, pool.size() - 1)]
		life.chatted(String(who["name"]), String(who.get("role", "")))
		out["chats"] = int(out.get("chats", 0)) + 1
	# Practice at the guild.
	if life.is_interested("combat") and hero.clock - life.last_train >= float(Life.data()["training"]["cooldown_seconds"]) and rng.randf() < 0.4:
		var sk := life.train_skill()
		if sk != "":
			life.trained(sk)
			out["trained"] = int(out.get("trained", 0)) + 1
	# A drink of an evening.
	if (phase == "Evening" or phase == "Night") and hero.clock - life.last_tavern >= 360.0 and rng.randf() < 0.5:
		var solo := life.mood() < 0.45 or hero.personality.bias("town") < 0.9
		life.drink(solo)
		life.last_tavern = hero.clock
		out["drinks"] = int(out.get("drinks", 0)) + 1
