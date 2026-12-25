class_name Brain
extends RefCounted
## Decides what the hero does next (design §3.4):
##  1. Must-do rules (flee, recover, heal, bank when full). The hero never just rests:
##     tiredness wears off on town, bank and home stops.
##  2. Score every candidate activity:
##       weight (slider × personality bias) × opportunity × likes − travel cost
##  3. Pick among the best with personality-driven randomness, preferring to keep
##     doing the current activity (commitment).
##
## A plan is a Dictionary:
##   act       Act value
##   dest      cell to walk to
##   node      cell being worked (rock, tree, building door) or the dest itself
##   score     final score
##   label     short text for the HUD ("Mining")
##   reasons   Array[String] of contributing factors (trait names, "nearby"...)
##   work      seconds to spend working on arrival (0 = none)
##   anim      animation to play while working

enum Act { EXPLORE, SEARCH_ORE, SEARCH_TREES, MINE, CHOP, REST, TOWN, BANK, FIGHT, FLEE, HEAL, GHOST, GONE, VISIT,
	ENTER, DESCEND, LEAVE, CHEST, CHALLENGE, BOSS_WAIT, TRADE, BUILD, HOME, CRAFT, FISH, SEARCH_WATER, QUEST, QUEST_WORK, SOCIAL, TRAIN, FORAGE, FARM }

const ACT_NAMES := ["Explore", "Look for ore", "Look for trees", "Mine", "Chop wood", "Rest", "Visit town", "Bank",
	"Fight", "Flee", "Bandage", "Ghost run", "-", "Visit", "Enter dungeon", "Go deeper", "Leave dungeon", "Open chest", "Challenge boss", "Await boss", "Town run", "Build house", "Go home", "Craft", "Fish", "Look for water", "Quest", "Quest work", "Socialise", "Train", "Forage", "Farm"]
const SEARCH_RADIUS := 32.0  # how far the hero considers known resource spots
const TRAVEL_COST_PER_TILE := 0.006
const TOWN_VISIT_INTERVAL := 240.0  # seconds; the town pull builds up over this time

var hero: Hero
var last_candidates: Array[Dictionary] = []


func _init(owner: Hero) -> void:
	hero = owner


## The hero's next plan. `current` is the plan being carried out (may be empty).
func decide(current: Dictionary = {}) -> Dictionary:
	var p := hero.personality
	# 1. Must-do rules.
	var must := _must_do(current)
	if not must.is_empty():
		return must

	# 2. Score candidates.
	var cands := candidates()
	last_candidates = cands
	if cands.is_empty():
		return _idle_plan()

	# Commitment: the current activity gets a bonus so the hero doesn't flip-flop.
	if not current.is_empty():
		for c in cands:
			if c["act"] == current["act"]:
				c["score"] = float(c["score"]) * (1.0 + p.k("commitment"))

	# 3. Choose.
	return choose(cands, p.k("randomness"))


## Should the hero drop `current` for something else? Checked every few seconds.
func should_switch(current: Dictionary) -> Dictionary:
	var act: int = current["act"]
	# Fights and ghost runs are seen through; fleeing ends once safe.
	if act == Act.GHOST or act == Act.BOSS_WAIT or act == Act.CHALLENGE or act == Act.QUEST_WORK:
		return {}
	if act == Act.FIGHT:
		if not should_flee():
			return {}
		return flee_plan(["badly hurt"])
	if act == Act.FLEE:
		return {} if not _safe_to_rest() else decide({})  # (keep running while anything is near or on our heels)
	var must := _must_do(current)
	if not must.is_empty():
		# A rule is in force (bag full, hurt, ...): it holds against the sliders, or a candidate
		# would win here and the rule win back from it every re-think (seen: a bag-full town run
		# and crafting at the Carpenter's swapping every 4 s, 14.8 flip-flop sweep).
		return must if must["act"] != act else {}
	var cands := candidates()
	last_candidates = cands
	if cands.is_empty():
		return {}
	var best := cands[0]
	var keep := float(current.get("score", 0.0)) * (1.0 + hero.personality.k("commitment"))
	if best["act"] != current["act"] and float(best["score"]) > keep * 1.15:
		return best
	return {}


## Rules that override the sliders, in order. Returns an empty Dictionary if none apply.
func _must_do(current: Dictionary) -> Dictionary:
	if hero.is_ghost:
		return ghost_plan()
	if should_flee() and _hunting(8.0):
		return flee_plan(["badly hurt"])  # (only from something that's after us: an idle monster nearby is no reason to run)
	# Hurt, and nothing near or on our heels: patch up before anything else (a bandage, or sitting
	# down to rest), so the hero never goes back out half dead and has to run
	# again. (Bandaging or resting a few tiles from a foe only ends in another flight.)
	if hero.health_fraction() < PATCH_UP_BELOW and _safe_to_rest():
		var heal_spell := hero.heal_spell_now()
		if heal_spell != "":
			var hp_plan := _plan(Act.HEAL, hero.cell, hero.cell, 1.0, "Casting %s" % String(Spells.spell(heal_spell)["name"]),
				_why(["retreat_health"], ["%d%% health" % roundi(hero.health_fraction() * 100.0)]), Spells.cast_seconds(heal_spell, hero.skills.value("arcane_lore")), "cast")
			hp_plan["spell"] = heal_spell
			return hp_plan
		if hero.bag.has("bandage"):
			return _plan(Act.HEAL, hero.cell, hero.cell, 1.0, "Bandaging",
				_why(["retreat_health"], ["%d%% health" % roundi(hero.health_fraction() * 100.0)]),
				float((Combat.data().get("bandage", {}) as Dictionary).get("seconds", 5.0)), "cast")
		return _plan(Act.REST, hero.cell, hero.cell, 1.0, "Resting", _why(["retreat_health"], ["patching up: %d%% health" % roundi(hero.health_fraction() * 100.0)]), 15.0, "stance")
	if hero.returning_to_boss != null and hero.boss_event.is_empty():
		var boss := _returning_boss()
		if boss != null:
			var spot := _approach_spot(boss.cell, 4)
			var why: Array[String] = ["you asked to watch"]
			var p := _plan(Act.CHALLENGE, spot, boss.cell, 5.0, "Challenging the %s" % boss.display_name, why, 0.0, "")
			p["target"] = boss
			return p
		var lair: Vector2i = hero.boss_return.get("cell", hero.cell)
		if Vector2(lair - hero.cell).length() > 6.0:
			return return_to_boss_plan()
		hero.say("boss_gone", {"monster": String(hero.boss_return.get("name", "boss"))})
		hero.cancel_boss_return()  # got there, and it's nowhere to be seen
	if hero.bag.is_full():
		return _bank_plan(["bag full"])
	return _pocket_plan(current)


## Gold carried is lost on death: in town with some on them, the hero puts it in the bank before anything else.
const BANK_GOLD := 25
const BANK_WITHIN := 80


func _pocket_plan(current: Dictionary) -> Dictionary:
	var bank_only: Array = ["bank"]
	if hero.gold < BANK_GOLD or hero.in_dungeon() or not (current.is_empty() or current.get("stops", []) == bank_only):
		return {}
	if not hero.world().generator.town.contains(hero.cell):
		return {}
	var bank := _service("bank")
	if bank.is_empty():
		return {}
	var spot := Hero.stop_spot(bank)
	if Monster._chebyshev(spot, hero.cell) > BANK_WITHIN:
		return {}
	var why: Array[String] = ["%d gold in the pocket" % hero.gold]
	var plan := _plan(Act.TRADE, spot, spot, 1.0, "Banking gold", why, 3.0, "stance")
	plan["stops"] = bank_only.duplicate()
	return plan


# --- Combat decisions -------------------------------------------------------------

## True when health is below this hero's retreat point (Cautious heroes leave early,
## Berserkers late).
func should_flee() -> bool:
	return hero.health_fraction() < hero.personality.k("retreat_health")


## The hero was attacked: fight back, or run if already badly hurt.
func react_to_attack(attacker: Monster) -> Dictionary:
	if should_flee():
		return flee_plan(["badly hurt"])
	return fight_plan(attacker, ["attacked by a %s" % attacker.display_name])


func fight_plan(m: Monster, reasons: Array) -> Dictionary:
	var why: Array[String] = []
	why.assign(reasons)
	# Archers and casters fight from range: they make for a spot within reach, not beside it.
	var reach := hero.ranged_reach()
	var spot := _approach_spot(m.cell, reach - 1) if reach > 1 else _adjacent_spot(m.cell)
	var p := _plan(Act.FIGHT, spot, m.cell, 1.0, "Fighting", why, 0.0, "swing")
	p["target"] = m
	return p


## Runs toward town (monsters give up at their leash or the town edge).
func flee_plan(reasons: Array) -> Dictionary:
	var why: Array[String] = []
	why.assign(reasons)
	if hero.adventure_log.entries.is_empty() or hero.adventure_log.entries[-1]["event"] != "flee":
		hero.say("flee")
	if hero.in_dungeon():
		# Underground, the way out is up the stairs.
		var exit := _dungeon_exit()
		return _plan(Act.FLEE, exit, exit, 2.0, "Fleeing", why, 0.0, "")
	var dest := _escape_spot()
	return _plan(Act.FLEE, dest, dest, 2.0, "Fleeing", why, 0.0, "")


func ghost_plan() -> Dictionary:
	var spot := hero.healer_spot()
	var why: Array[String] = ["died"]
	return _plan(Act.GHOST, spot, spot, 9.0, "Ghost", why, 4.0, "cast")


## Living, visible monsters within `radius` tiles.
## Below this much health (and safe), the hero patches up before doing anything else.
const PATCH_UP_BELOW := 0.6


## Something within `radius` that is after the hero (chasing or fighting it).
func _hunting(radius: float) -> bool:
	for m in _threats(radius):
		if m.mode in [Monster.Mode.CHASE, Monster.Mode.FIGHT]:
			return true
	return false


## Nothing after the hero (chasing it) within twice the safe distance, and nothing right beside it.
func _safe_to_rest() -> bool:
	var safe := float(Combat.data().get("flee_safe_distance", 12))
	return not _hunting(safe * 2.0) and _threats(5.0).is_empty()  # nothing after us, nothing right beside us


func _threats(radius: float) -> Array[Monster]:
	var out: Array[Monster] = []
	if hero.spawner == null:
		return out
	for m in hero.spawner.monsters_near(hero.cell, radius):
		if m.is_boss and not hero.is_boss_battle_with(m):
			continue  # a waiting boss is no threat until the battle starts
		if m.is_timid():
			continue  # game (deer and the like) threatens nobody: see _game()
		if m.visible:
			out.append(m)
	return out


## Timid animals in sight: they bolt when struck, so only an archer can hunt them.
func _game(radius: float) -> Array[Monster]:
	var out: Array[Monster] = []
	if hero.spawner == null or not hero.has_bow():
		return out
	for m in hero.spawner.monsters_near(hero.cell, radius):
		if m.is_timid() and m.visible and m.is_alive():
			out.append(m)
	return out


## How dangerous a fight looks to this hero, with personality misjudgement.
func perceived_risk(m: Monster) -> float:
	var r := Combat.risk(hero.fighter(), m.fighter())
	var mis := hero.personality.k("danger_misjudge")
	return r * (1.0 + hero.rng().randf_range(-mis, mis))


## The most risk this hero accepts for a fight worth `value` (0..1).
func risk_limit(value: float) -> float:
	var p := hero.personality
	var shaken := 0.3 * (1.0 - float(hero.life.needs["safety"])) if hero.life != null and hero.life.autonomy else 0.0  # a hero who has just been hurt or killed plays it safer
	return float((Combat.data().get("risk", {}) as Dictionary).get("acceptable", 0.6)) \
		+ p.k("risk_tolerance") + p.k("risk_for_reward") * value - shaken


## Typical risk of the monsters living in a biome, for a healthy hero (cached briefly).
var _biome_risk_cache: Dictionary = {}

func biome_risk(biome: int) -> float:
	var cached: Dictionary = _biome_risk_cache.get(biome, {})
	if not cached.is_empty() and hero.clock - float(cached["at"]) < 30.0:
		return float(cached["risk"])
	var table: Dictionary = (Combat.monster_data().get("biomes", {}) as Dictionary).get(WorldGenerator.BIOME_KEYS[biome], {})
	var total := 0.0
	var weight := 0.0
	var me := hero.fighter(true)
	for kind: String in table:
		total += Combat.risk(me, Combat.monster_fighter(kind)) * float(table[kind])
		weight += float(table[kind])
	var r := total / weight if weight > 0.0 else 0.0
	_biome_risk_cache[biome] = {"risk": r, "at": hero.clock}
	return r


func _adjacent_spot(target: Vector2i) -> Vector2i:
	var best := target
	var best_d := INF
	for d in WorldMap.NEIGHBOURS:
		var c: Vector2i = target + d
		if hero.world().is_walkable(c) and hero.world().generator.relief_allows(target, c):
			var dd := Vector2(c - hero.cell).length_squared()
			if dd < best_d:
				best_d = dd
				best = c
	return best


## Known locations worth a visit: unvisited places (Sightseer, Curious, Treasure Hunter
## like these more), and revisits to poke around.
func _add_visits(out: Array[Dictionary]) -> void:
	var p := hero.personality
	var best := {}
	for entry: Dictionary in hero.memory.places.values():
		var poi: Dictionary = entry["poi"]
		var ptype := String(poi.get("type", ""))
		if ptype == "waystone" or ptype == "shrine":
			continue  # nothing to find at the stones (shrines removed in 3-biome overhaul)
		var appeal := 0.0
		var reasons: Array[String] = []
		if not bool(entry["visited"]):
			appeal = 0.16 * pow(p.bias("poi"), _k()) * (1.0 + 0.5 * maxf(0.0, p.bias("dungeon") - 1.0))
			reasons.append("never been")
		else:
			# Somewhere already found: worth going back to poke around (ruins, graves, old camps
			# turn up odds and ends), more so for a bored or curious hero.
			var since := hero.clock - float(entry.get("last_visit", -1.0e9))
			if since < 600.0:
				continue
			appeal = 0.1 * pow(p.bias("poi"), _k()) * (0.6 + float(hero.priorities.get("explore", 0.0)) / 100.0)
			if hero.life != null and hero.life.autonomy:
				appeal *= (1.0 + 1.2 * (1.0 - float(hero.life.needs["fun"]))) * float(hero.life.phase()["work"])
			appeal *= clampf(since / 1800.0, 0.5, 1.5)
			reasons.append("a good place to poke around")
		# Don't stroll into a garrison that would kill us.
		var garrison: Dictionary = poi.get("monsters", {})
		if not garrison.is_empty():
			var total := 0.0
			var w := 0.0
			for kind: String in garrison:
				total += Combat.risk(hero.fighter(true), Combat.monster_fighter(kind)) * float(garrison[kind])
				w += float(garrison[kind])
			if total / w > risk_limit(0.3):
				continue
		var dist := Vector2(poi["center"] - hero.cell).length()
		if dist > 160.0:
			continue
		var score := appeal - _travel(dist)
		if best.is_empty() or score > float(best["score"]):
			var spot := hero.nearest_walkable(poi["center"], 6)
			var revisit := bool(entry["visited"])
			best = _plan(Act.VISIT, spot, poi["center"], score, ("Poking around %s" if revisit else "Visiting %s") % poi["name"],
				_why(["bias.poi", "bias.dungeon"], reasons), hero.rng().randf_range(25.0, 45.0) if revisit else 6.0, "cast" if revisit else "stance")
			best["poi"] = poi
			best["poi_type"] = ptype
			best["revisit"] = revisit
	if not best.is_empty():
		out.append(best)


## Distance to `to`, counting only the walk to the next portal when it's in another space.
func _distance(to: Vector2i) -> float:
	var via := hero.world().generator.next_portal(hero.cell, to)
	if via.is_empty():
		var town := hero.world().generator.town
		var gate := town.gate_waypoint(hero.cell, to) if town != null else hero.cell
		if gate != hero.cell:
			return Vector2(gate - hero.cell).length() + Vector2(to - gate).length()  # round by the gate
		return Vector2(to - hero.cell).length()
	return Vector2(via["portal"] - hero.cell).length() + 10.0


## The surface cell outside the dungeon the hero is in.
func _dungeon_exit() -> Vector2i:
	var at := Dungeons.locate(hero.cell)
	return hero.world().generator.dungeons.dungeon_of(at["region"]).get("entrance", hero.cell)


## Typical risk of a dungeon level's monsters for a healthy hero.
func dungeon_risk(dtype: String, lvl: int) -> float:
	var spec: Dictionary = (Dungeons.data()["types"] as Dictionary).get(dtype, {})
	var table: Dictionary = spec.get("monsters", {})
	var power := 1.0 + float(Dungeons.data().get("depth_scaling", 0.35)) * (lvl - 1)
	var total := 0.0
	var w := 0.0
	var me := hero.fighter(true)
	for kind: String in table:
		var foe := Combat.monster_fighter(kind)
		foe["hp"] = float(foe["hp"]) * power
		var dmg: Array = foe["damage"]
		foe["damage"] = [float(dmg[0]) * power, float(dmg[1]) * power]
		total += Combat.risk(me, foe) * float(table[kind])
		w += float(table[kind])
	return total / w if w > 0.0 else 0.0


## On the surface: known dungeon entrances worth exploring (Thrill-seekers and Treasure
## Hunters love them), if the first level looks survivable.
func _add_dungeon_entries(out: Array[Dictionary]) -> void:
	var p := hero.personality
	var dungeons := hero.world().generator.dungeons
	var best := {}
	# Ordered to clear dungeons: any known one, however far (waystones help), back in sooner, and
	# braver about it (the least risky one first).
	var ordered := hero.orders != null and hero.orders.combat == "dungeons"
	for entry: Dictionary in hero.memory.places.values():
		var poi: Dictionary = entry["poi"]
		var d: Dictionary = poi.get("dungeon", {})
		if d.is_empty() or hero.clock - float(hero.memory.dungeon_left.get(poi["id"], -1.0e9)) < (30.0 if ordered else 700.0):
			continue
		if hero.memory.is_blacklisted(d["entrance"], hero.clock):
			continue  # no way there found a moment ago (the search for one is costly: not every step)
		if Dungeons.beaten_today(dungeons.boss_defeated, poi["id"], hero.clock):
			continue  # its boss is down: nothing there until it's back (24 hours)
		var risk1 := dungeon_risk(d["type"], 1)
		if risk1 > risk_limit(0.5) and not ordered:  # (under orders the safest is taken, whatever the risk)
			continue
		var dist := Vector2(d["entrance"] - hero.cell).length()
		if dist > 160.0 and not ordered:
			continue
		var first := dungeons.level_if_ready(poi["id"], 1)  # (a cave or mine level is made on a worker: {} until then)
		if first.is_empty():
			continue
		var score := 0.15 * pow(p.bias("dungeon"), _k()) * (1.0 + p.k("reward_weight")) - _travel(dist)
		if ordered:
			score = 0.6 - risk1 * 0.3 - dist * 0.0008  # nearer and safer first; distance never rules one out
		var why: Array[String] = ["treasure below"]
		# Miners like mines and caves: their walls are all ore-bearing rock.
		var mineable := bool(((Dungeons.data()["types"] as Dictionary).get(d["type"], {}) as Dictionary).get("mineable", false))
		if mineable and hero.has_tool("mining"):
			var pr := hero.priorities
			var mine_w := _weight(float(pr["gather"]) * float(pr["mining"]) / maxf(1.0, float(pr["mining"]) + float(pr["lumberjacking"])), p.bias("mining"))
			if mine_w > 0.0:
				score += mine_w * 0.5
				why = ["rich seams of ore in the walls"]
		if best.is_empty() or score > float(best["score"]):
			var arrive: Vector2i = first.get("arrive", first["up"])
			best = _plan(Act.ENTER, arrive, arrive, score, String(d["name"]),
				_why(["bias.dungeon", "reward_weight"], why), 0.0, "")
			best["mine"] = mineable
	if not best.is_empty():
		out.append(best)


## On the surface: treasure chests sitting in nearby locations (e.g. Meadow Cemeteries).
func _add_surface_chests(out: Array[Dictionary]) -> void:
	var p := hero.personality
	var world := hero.world()
	var dungeons := world.generator.dungeons
	var exploration := world.exploration
	var reach := int(SEARCH_RADIUS * 1.5)
	var area := Rect2i(hero.cell - Vector2i(reach, reach), Vector2i(reach * 2 + 1, reach * 2 + 1))
	for poi in world.generator.pois.cached_pois_in_rect(area):
		for ch: Dictionary in poi.get("chests", []):
			var c: Vector2i = ch["cell"]
			if dungeons.is_opened(ch, hero.clock) or not exploration.is_explored(c) or hero.memory.is_blacklisted(c, hero.clock):
				continue
			var spot := _adjacent_spot(c)
			if spot == c:
				continue
			var dist := Vector2(spot - hero.cell).length()
			var score := 0.35 * (1.0 + p.k("reward_weight")) * pow(p.bias("dungeon"), _k()) - _travel(dist)
			var plan := _plan(Act.CHEST, spot, c, score, "Treasure", _why(["reward_weight", "bias.dungeon"], ["a chest"]), 4.0, "stance")
			plan["chest"] = ch
			out.append(plan)


## Underground: open chests, go deeper, or head for the exit.
func _add_dungeon(out: Array[Dictionary]) -> void:
	var p := hero.personality
	var dungeons := hero.world().generator.dungeons
	var at := Dungeons.locate(hero.cell)
	var lay := dungeons.level(at["region"], at["level"])
	if lay.is_empty():
		return
	var exploration := hero.world().exploration
	# Chests the hero has seen and not opened (locked ones are retried after a while).
	for ch: Dictionary in lay["chests"]:
		var c: Vector2i = ch["cell"]
		if dungeons.is_opened(ch, hero.clock) or not exploration.is_explored(c) or hero.memory.is_blacklisted(c, hero.clock):
			continue
		if bool(ch["boss"]) and not Dungeons.beaten_today(dungeons.boss_defeated, at["region"], hero.clock):
			continue  # guarded until the boss falls
		var spot := _adjacent_spot(c)
		var dist := Vector2(spot - hero.cell).length()
		var score := 0.35 * (1.0 + p.k("reward_weight")) * pow(p.bias("dungeon"), _k()) * (2.0 if bool(ch["boss"]) else 1.0) - _travel(dist)
		var plan := _plan(Act.CHEST, spot, c, score, "Treasure", _why(["reward_weight", "bias.dungeon"], ["a chest"]), 4.0, "stance")
		plan["chest"] = ch
		out.append(plan)
	# How much of this level has been seen (sampled over its rooms).
	var seen := 0
	var total := 0
	for room: Rect2i in lay["rooms"]:
		total += 1
		if exploration.is_explored(room.get_center()):
			seen += 1
	var explored := float(seen) / maxf(1.0, float(total))
	# Deeper, once most of this level is known and the next looks survivable.
	# (Ordered to clear dungeons: down as soon as the stairs are found, toward the boss.)
	var ordered := hero.orders != null and hero.orders.combat == "dungeons"
	var boss_down := Dungeons.beaten_today(dungeons.boss_defeated, at["region"], hero.clock)
	if lay.has("down") and exploration.is_explored(lay["down"]) and (explored > 0.6 or ordered) and not boss_down:
		var nxt := int(at["level"]) + 1
		if dungeon_risk(lay["type"], nxt) <= risk_limit(0.85 if ordered else 0.6) and hero.health_fraction() > (0.5 if ordered else 0.6):
			var below := dungeons.level(at["region"], nxt)
			var score := 0.16 * pow(p.bias("dungeon"), _k()) * (1.0 + p.k("biome_danger_pref")) - _travel(_distance(below.get("arrive", below["up"])))
			var arrive_b: Vector2i = below.get("arrive", below["up"])
			out.append(_plan(Act.DESCEND, arrive_b, arrive_b, score, "Deeper",
				_why(["bias.dungeon", "biome_danger_pref", "risk_tolerance"], ["level %d" % nxt]), 0.0, ""))
	# Ordered to clear dungeons: search the level room by room for the way down (and the boss),
	# rather than waiting on the urge to explore.
	var mining_here := hero.orders != null and hero.orders.career == "mining" and bool(lay.get("mineable", false))
	if (ordered and not boss_down) or mining_here:
		var boss_seen: bool = lay["boss_room"] == Rect2i() or exploration.is_explored((lay["boss_room"] as Rect2i).get_center())
		var down_seen: bool = not lay.has("down") or exploration.is_explored(lay["down"])
		if mining_here or not (boss_seen and down_seen):  # (a miner searches the workings for fresh seams)
			var room_best := Vector2i(-99999, -99999)
			var room_d := INF
			for room: Rect2i in lay["rooms"]:
				var rc := room.get_center()
				if exploration.is_explored(rc) or hero.memory.is_blacklisted(rc, hero.clock):
					continue
				var dd := Vector2(rc - hero.cell).length()
				if dd < room_d:
					room_d = dd
					room_best = rc
			if room_best != Vector2i(-99999, -99999):
				var spot := hero.nearest_walkable(room_best, 3)
				var delve := _plan(Act.EXPLORE, spot, spot, 0.3, "Searching the level", _why(["bias.dungeon"], ["the way down" if not down_seen else "the boss"]), 0.0, "")
				delve["delve"] = true
				out.append(delve)
	# A mine or cave with a smelter: ore carried and the bag getting heavy? Smelt it to ingots (half
	# the weight) before carrying on, or before the long walk home.
	var smelter: Variant = dungeons.level(at["region"], 1).get("smelter")
	if smelter != null and hero.bag.fill_fraction() >= 0.55 and _carries_ore():
		var sspot := _adjacent_spot(smelter)
		var sp := _plan(Act.CRAFT, sspot, smelter, 0.45 + hero.bag.fill_fraction() * 0.5 - _travel(_distance(sspot)) * 0.3, "Smelting ore",
			_why(["bias.mining"], ["the bag is heavy with ore"]), 6.0, "swing")
		sp["smelter"] = true
		out.append(sp)
	# Leave: bag filling, hurt with no bandages, been down a long time, or nothing left.
	var done := explored >= 0.95 and not (lay.has("down") and exploration.is_explored(lay["down"]))
	var urge := 0.04 + hero.bag.fill_fraction() * 0.5 + clampf(hero.dungeon_time() / 1800.0, 0.0, 1.0) * 0.3
	if not hero.bag.has("bandage"):
		urge += (1.0 - hero.health_fraction()) * 0.5
	if done:
		urge += 0.3
	var exit := _dungeon_exit()
	var leave := _plan(Act.LEAVE, exit, exit, urge - _travel(_distance(exit)) * 0.3, "Leaving",
		_why(["bias.dungeon"], ["level explored" if done else "time to go"]), 0.0, "")
	leave["done"] = (done and not lay.has("down")) or boss_down  # the bottom searched through, or the boss beaten: nothing left here
	if boss_down:
		leave["score"] = float(leave["score"]) + 0.5
		leave["reasons"] = _why(["bias.dungeon"], ["the boss is beaten"])
	out.append(leave)


## A one-time boss in sight: worth challenging if the hero thinks they can win (with
## a little extra nerve for the occasion) and hasn't backed off it recently.
func _add_challenge(out: Array[Dictionary], m: Monster) -> void:
	if hero.clock < float(hero.memory.boss_retry.get(m.spawn_id, -1.0)) or hero.health_fraction() < 0.9:
		return
	var loot: Dictionary = m.def.get("loot", {})
	var g: Array = loot.get("gold", [0, 0])
	var value := clampf((float(g[0]) + float(g[1])) / 2.0 / 60.0, 0.0, 1.0)
	var risk := perceived_risk(m)
	if risk > risk_limit(value) + 0.2:
		return
	var p := hero.personality
	var spot := _approach_spot(m.cell, 4)
	var score := 0.5 * pow(p.bias("combat"), _k()) * (1.0 + p.k("reward_weight")) * pow(p.bias("dungeon"), _k()) \
		- _travel(Vector2(spot - hero.cell).length())
	var plan := _plan(Act.CHALLENGE, spot, m.cell, score, "Challenging the %s" % m.display_name,
		_why(["bias.combat", "bias.dungeon", "risk_tolerance"], ["a boss, risk %d%%" % roundi(risk * 100.0)]), 0.0, "")
	plan["target"] = m
	out.append(plan)


## While waiting for the player to come and watch a boss battle.
func boss_wait_plan(m: Monster) -> Dictionary:
	var why: Array[String] = ["waiting for you to watch"]
	var p := _plan(Act.BOSS_WAIT, hero.cell, m.cell, 99.0, "Boss battle", why, 0.0, "")
	p["target"] = m
	return p


## Straight out of the dungeon.
func leave_plan(reasons: Array) -> Dictionary:
	var why: Array[String] = []
	why.assign(reasons)
	var exit := _dungeon_exit()
	return _plan(Act.LEAVE, exit, exit, 2.0, "Leaving", why, 0.0, "")


## A walkable cell about `dist` tiles from `target` on the hero's side.
func _approach_spot(target: Vector2i, dist: int) -> Vector2i:
	var dir := Vector2(hero.cell - target)
	if dir.length() < 0.5:
		return hero.cell
	var spot := target + Vector2i((dir.normalized() * dist).round())
	return hero.nearest_walkable(spot, 3)


func _add_fights(out: Array[Dictionary]) -> void:
	var p := hero.personality
	var w := _weight(float(hero.priorities["combat"]), p.bias("combat"))
	w = maxf(w, _tool_money_weight())  # fighting for coin to buy a missing tool
	var quest_boost := Quests.boost(hero, "combat")
	if quest_boost > 1.0:
		w = maxf(w, 0.4) * quest_boost  # a kill quest wants fighting done
	if w <= 0.0 or hero.spawner == null or hero.health_fraction() < 0.5:
		return
	var best := {}
	if hero.spawner != null:
		for m in hero.spawner.monsters_near(hero.cell, 16.0):
			if m.is_boss and m.visible and hero.boss_event.is_empty():
				_add_challenge(out, m)
	for m in _threats(16.0) + _game(16.0):
		if m.is_boss:
			continue  # bosses are fought only as a watched boss battle
		var loot: Dictionary = m.def.get("loot", {})
		var g: Array = loot.get("gold", [0, 0])
		var value := clampf((float(g[0]) + float(g[1])) / 2.0 / 60.0, 0.0, 1.0)
		var risk := perceived_risk(m)
		var quest_target: bool = m.quest_id != "" or _quest_wants(m)
		if risk > risk_limit(value) and not (quest_target and risk < 1.15):
			continue  # looks too dangerous for this hero (a quest target is worth a gamble)
		var dist := Vector2(m.cell - hero.cell).length()
		var fit := maxf(0.1, 1.0 + p.k("target_strength_pref") * (risk - 0.4))
		var grudge := 1.0 + p.k("grudge") if m.kind == hero.grudge_kind else 1.0
		var score := w * fit * grudge * (1.0 + p.k("reward_weight") * value) - _travel(dist)
		if quest_target:
			score *= 2.5
		if best.is_empty() or score > float(best["score"]):
			var reasons: Array[String] = ["%s, risk %d%%" % [m.display_name, roundi(risk * 100.0)]]
			if grudge > 1.0:
				reasons.append("a grudge")
			best = fight_plan(m, [])
			best["score"] = score
			best["label"] = "Hunting"
			best["reasons"] = _why(["bias.combat", "risk_tolerance", "target_strength_pref", "reward_weight", "grudge"], reasons)
	if not best.is_empty():
		out.append(best)


## Picks one candidate: a softmax over the top five scores. Low `temperature` almost
## always takes the best; high temperature (Impulsive) often surprises.
func choose(cands: Array[Dictionary], temperature: float) -> Dictionary:
	cands.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a["score"] > b["score"])
	var top := cands.slice(0, 5).filter(func(c: Dictionary) -> bool: return float(c["score"]) > 0.0)
	if top.is_empty():
		# Nothing tempting: still do the best thing on offer (a long walk to work beats
		# wandering about), and only stroll when there is truly nothing.
		for c in cands:
			if not (int(c["act"]) in [Act.FLEE, Act.REST]):
				return c
		return _idle_plan()
	var best := float(top[0]["score"])
	var t := maxf(temperature, 0.01)
	var weights: Array[float] = []
	var total := 0.0
	for c in top:
		var w := exp((float(c["score"]) / best - 1.0) / t)
		weights.append(w)
		total += w
	var x := hero.rng().randf() * total
	for i in top.size():
		x -= weights[i]
		if x <= 0.0:
			return top[i]
	return top[0]


## All scored candidates, best first.
func candidates() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var p := hero.personality
	var pr := hero.priorities
	var gather_total := maxf(1.0, float(pr["mining"]) + float(pr["lumberjacking"]) + float(pr.get("fishing", 0.0)))
	var mine_slider := float(pr["gather"]) * float(pr["mining"]) / gather_total
	var chop_slider := float(pr["gather"]) * float(pr["lumberjacking"]) / gather_total
	var fish_slider := float(pr["gather"]) * float(pr.get("fishing", 0.0)) / gather_total
	# A crafter (crafting their main job) short of materials who would rather, or must,
	# gather them goes and digs ore /
	# fells trees, for the forge and the workbench.
	var craft_main := float(pr.get("craft", 0.0)) >= maxf(float(pr["explore"]), maxf(float(pr.get("combat", 0.0)), float(pr["gather"])))
	if craft_main and Crafting.wants_to_craft(hero) and Crafting.best_station(hero) == "":
		var craft_slider := float(pr.get("craft", 0.0)) * 0.8
		if hero.has_tool("mining") and Crafting.prefers_gathering(hero, "blacksmith"):
			mine_slider = maxf(mine_slider, craft_slider)
		if hero.has_tool("lumberjacking") and Crafting.prefers_gathering(hero, "carpenter") and hero.skills.value("carpentry") > hero.skills.value("blacksmithing"):
			chop_slider = maxf(chop_slider, craft_slider)

	var explore_w := _weight(float(pr["explore"]), p.bias("explore"))
	var explore := _explore_target()
	if not explore.is_empty() and explore_w > 0.0:
		var opp := clampf(float(explore["fresh"]) / 18.0, 0.15, 1.0)
		out.append(_plan(Act.EXPLORE, explore["target"], explore["target"],
			explore_w * opp * float(explore["likes"]) - _travel(explore["dist"]),
			"Exploring", _why(["bias.explore", "explore_radius", "travel_cost"], explore["why"]), 0.0, ""))

	_add_gather(out, Act.MINE, Act.SEARCH_ORE, WorldGenerator.Tile.ROCK, _weight(mine_slider, p.bias("mining")) * Housing.gather_boost(hero, "mining") * Quests.boost(hero, "mining"),
		"bias.mining", "Mining", "Looking for ore", explore)
	_add_gather(out, Act.CHOP, Act.SEARCH_TREES, WorldGenerator.Tile.TREE, _weight(chop_slider, p.bias("lumberjacking")) * Housing.gather_boost(hero, "lumberjacking") * Quests.boost(hero, "lumberjacking"),
		"bias.lumberjacking", "Chopping wood", "Looking for trees", explore)
	_add_gather(out, Act.FISH, Act.SEARCH_WATER, WorldGenerator.Tile.WATER, _weight(fish_slider, p.bias("fishing")) * Housing.gather_boost(hero, "fishing") * Quests.boost(hero, "fishing"),
		"bias.fishing", "Fishing", "Looking for water", explore)
	_add_forage(out, float(pr["gather"]) * float(pr.get("foraging", 0.0)) / 100.0)
	_add_farming(out, float(pr["gather"]) * float(pr.get("farming", 0.0)) / 100.0)
	var sail := Sailing.fish_plan(self, _weight(fish_slider, p.bias("fishing")) * Housing.gather_boost(hero, "fishing") * Quests.boost(hero, "fishing"))
	if not sail.is_empty():
		out.append(sail)  # (a rowboat at a dock: deep-ocean fishing, only for a hero who fishes by choice)

	_add_fights(out)
	_add_visits(out)
	_add_crafting(out)
	_add_quests(out)
	_add_life(out)
	if hero.in_dungeon():
		_add_dungeon(out)
	else:
		_add_dungeon_entries(out)
		_add_surface_chests(out)
		_add_housing(out)


	# Town: a pull that builds up over time away; Sociable heroes feel it more.
	var town := hero.world().generator.town
	var since := hero.clock - hero.memory.last_town_visit
	var pull := clampf(since / TOWN_VISIT_INTERVAL, 0.0, 1.5)
	if pull > 0.2:
		var spot := _town_spot(town)
		var dist := Vector2(spot - hero.cell).length()
		var town_score := 0.12 * pow(p.bias("town"), _k()) * pull - _travel(dist)
		if town.contains(hero.cell):
			town_score *= 0.6  # already here; mingling still has some appeal
		out.append(_plan(Act.TOWN, spot, spot, town_score, "Visiting town",
			_why(["bias.town"], ["been away %d min" % int(since / 60.0)] if since < 1.0e8 else []),
			hero.rng().randf_range(8.0, 18.0) * clampf(p.bias("town"), 0.5, 2.0), "stance"))

	# Town run: worth it once the bag is getting heavy, there's gold to spend on an
	# upgrade, or materials to craft (Spendthrifts and Tinkerers feel the pull more).
	var fill := hero.load_fraction()  # (the bag, or the mule)
	var reasons: Array[String] = []
	var run_pull := 0.0
	if fill > 0.5:
		run_pull += (fill - 0.4) * 0.6
		reasons.append("bag %d%% full" % roundi(fill * 100.0))
	if Economy.spend_budget(hero) > 20 and _upgrade_available():
		run_pull += 0.15 * p.bias("trade")
		reasons.append("gold to spend")
	if not Crafting.stations_with_work(hero).is_empty():
		run_pull += 0.12 * _weight(float(hero.priorities.get("craft", 0.0)), p.bias("craft")) * 2.0
		reasons.append("things to craft")
	if Economy.can_buy_tool(hero):
		run_pull += 0.35
		reasons.append("a tool to buy")
	if Farming.wants_store(hero):
		run_pull += 0.3 * (1.0 if hero.orders != null and hero.orders.career == "farming" else _weight(float(hero.priorities.get("farming", 0.0)), p.bias("gather")) * 2.0)
		reasons.append("seeds for the farm")
	if Economy.wants_horse(hero):
		run_pull += 0.25
		reasons.append("a horse to buy")
	if Economy.wants_horse_back(hero):
		run_pull += 0.35
		reasons.append("a horse to get back")
	if Economy.needs_quiver(hero):
		run_pull += 0.6
		reasons.append("a quiver for the bow")
	var house_work := Housing.carpenter_work(hero)
	if house_work == "" and not Housing.workshops_with_work(hero).is_empty():
		house_work = "furniture"
	if house_work != "":
		run_pull += 0.15 * Housing.build_weight(hero) * 2.0
		reasons.append({"craft": "a deed to craft", "buy": "a deed to buy", "furniture": "things for the house"}[house_work])
	if run_pull > 0.0:
		var run := town_run_plan(reasons)
		if not run.is_empty():
			run["score"] = run_pull - _travel(_distance(run["dest"]))
			run["reasons"] = _why(["bias.trade", "bias.craft", "spend_willingness", "sell_willingness"], reasons)
			out.append(run)

	if hero.orders != null:
		Orders.add_scouting(hero, out, self, explore_w)
		Orders.add_fallbacks(hero, out, self)
		Orders.shape(hero, out)
	out.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a["score"] > b["score"])
	return out


## The nearest open building offering `service` the hero can walk to (Hero.service_building,
## roadmap 14.6): doors locked for the night (14.4) are skipped, so the hero doesn't plan to go in.
func _service(service: String, from: Vector2i = Hero.NO_STOP) -> Dictionary:
	return hero.service_building(service, from)


func _bank_spot() -> Vector2i:
	var bank := _service("bank")
	return bank.get("inside", bank.get("door_front", hero.world().generator.town.spawn_cell))


## A full bag sends the hero on a town run (sell, bank, maybe shop); plain banking if
## the town has no shops to visit.
func _bank_plan(reasons: Array) -> Dictionary:
	var home := _home_plan(reasons, true)
	if not home.is_empty():
		return home
	var run := town_run_plan(reasons)
	if not run.is_empty():
		run["score"] = 1.0
		return run
	if _service("bank").is_empty():
		return {}  # no bank open (locked for the night) within reach
	var why: Array[String] = []
	why.assign(reasons)
	var spot := _bank_spot()
	return _plan(Act.BANK, spot, spot, 1.0, "Banking", why, 3.0, "stance")


## A trip around town: a list of buildings to visit in order (see Economy.plan_stops).
func town_run_plan(reasons: Array) -> Dictionary:
	var stops: Array[String] = []
	var fb := {}
	for b in Economy.plan_stops(hero):
		var sb := _service(b)
		if not sb.is_empty():
			stops.append(b)
			if fb.is_empty():
				fb = sb
	if stops.is_empty():
		return {}
	var why: Array[String] = []
	why.assign(reasons)
	var first := Hero.stop_spot(fb)
	var p := _plan(Act.TRADE, first, first, 0.5, "Town run", why, 3.0, "stance")
	p["stops"] = stops
	return p


func _upgrade_available() -> bool:
	for b in ["blacksmith", "carpenter", "tailor"]:
		if Economy.best_upgrade(hero, b) != "":
			return true
	return false


func _add_gather(out: Array[Dictionary], act: int, search_act: int, tile: int, w: float, bias_knob: String,
		label: String, search_label: String, explore: Dictionary) -> void:
	if w <= 0.0 or hero.bag.is_full():
		return
	var p := hero.personality
	var world := hero.world()
	var kind := gather_kind(act)
	var for_quest := Quests.task_note(hero, kind) if Quests.boost(hero, kind) > 1.0 else ""
	label += for_quest
	search_label += for_quest
	if not hero.has_tool(kind):
		return  # no pickaxe, hatchet or rod: earn the gold for one first
	var nodes := hero.memory.find_nodes(tile, hero.cell, SEARCH_RADIUS * p.k("explore_radius"), hero.clock,
		hero.rng(), p.k("memory_decay"), 6)
	var added := false
	for n in nodes:
		if not world.resources.available(n["node"], hero.clock):
			# Someone (or something) emptied it; remember until it regrows.
			hero.memory.deplete(n["node"], hero.clock, world.resources.regrow_in(n["node"], hero.clock))
			continue
		var spot := _work_spot(n["node"])
		if spot == Vector2i(-99999, -99999):
			continue
		var biome := world.generator.biome_at(n["node"])
		var familiar := 1.0 + p.k("memory_weight") * minf(1.0, float(n["worked"]))
		# Richer spots (where rare finds are likelier) tempt Greedy and Prospector heroes.
		var richness := clampf(Gathering._danger_mult(kind, world.generator.biome_danger(biome)) - 1.0, 0.0, 1.0)
		var reward := (1.0 + p.k("reward_weight") * richness) * (1.0 + p.k("rare_seek") * richness)
		var score := w * familiar * reward * p.biome_pref(biome) - _travel(n["dist"])
		var reasons: Array[String] = ["%d tile%s away" % [int(n["dist"]), "" if int(n["dist"]) == 1 else "s"]]
		if int(n["worked"]) > 0:
			reasons.append("worked here before")
		if richness > 0.0:
			reasons.append("rich ground")
		out.append(_plan(act, spot, n["node"], score, label,
			_why([bias_knob, "biome." + String(WorldGenerator.BIOME_KEYS[biome]), "memory_weight", "reward_weight", "rare_seek"], reasons),
			1.0, "swing"))
		added = true
		break  # nearest usable spot is enough
	if not added:
		# Nothing known nearby: go looking (exploring with a purpose). Ore is only found in
		# the mountains, so the search leans toward hills and peaks.
		var search := explore
		var why_extra: Array[String] = ["none known nearby"]
		if kind == "mining":
			# Everyone in the land knows where the great mountains lie: head straight for the
			# nearest, to dig at its foot (mountains occur in all 3 biomes).
			var foot := _mountain_foot()
			if foot.x != 99999:
				search = {"target": foot, "likes": 1.0, "dist": Vector2(foot - hero.cell).length()}
				why_extra.append("heading for the mountains")
			else:
				search = _explore_target()
				why_extra.append("heading for the mountains")
		if not search.is_empty():
			out.append(_plan(search_act, search["target"], search["target"],
				w * 0.55 * minf(float(search["likes"]), 1.2) - _travel(search["dist"]), search_label,
				_why([bias_knob], why_extra), 0.0, ""))


## Berries, mushrooms and herbs close by (Foraging): the nearest spot whose plant the hero's Herbalism opens. No tool,
## and nothing to search for: where nothing grows nearby the hero simply does something else.
func _add_forage(out: Array[Dictionary], slider: float) -> void:
	var w := _weight(slider, hero.personality.bias("gather"))
	if w <= 0.0 or hero.bag.is_full():
		return
	var world := hero.world()
	var skill := hero.skills.value(Foraging.SKILL)
	var spots := Foraging.nearby(world.generator, world.resources, hero.cell, hero.clock, skill, Foraging.scan_radius())
	for s in spots:
		var node: Vector2i = s["node"]
		var spot := _work_spot(node)
		if spot == Vector2i(-99999, -99999):
			continue
		var def := Foraging.plant_def(String(s["id"]))
		var biome := world.generator.biome_at(node)
		var reward := 1.0 + minf(0.5, float(def["value"]) / 60.0)  # (a rarer plant tempts more)
		var score := w * reward * hero.personality.biome_pref(biome) - _travel(float(s["dist"]))
		out.append(_plan(Act.FORAGE, spot, node, score, "Foraging",
			_why(["bias.gather", "biome." + String(WorldGenerator.BIOME_KEYS[biome])], ["%s, %d tiles away" % [def["name"], int(s["dist"])]]),
			1.0, "stance"))
		return  # the nearest usable spot is enough


## Planting and harvesting on the hero's own land (Farming): the next ripe plant to pick, else a seed in the bag to
## sow on free ground. Seeds come from the General Store (a town run, Economy) and from harvests.
func _add_farming(out: Array[Dictionary], slider: float) -> void:
	if hero.in_dungeon() or not Farming.farms(hero) or hero.bag.is_full():
		return
	var job := Farming.next_task(hero)
	if job.is_empty():
		return
	var at: Vector2i = job["at"]
	var spot := _work_spot(at)
	if spot == Vector2i(-99999, -99999):
		return
	var task := String(job["task"])
	var p := Farming.plant_def(String(job["id"]))
	var w := _weight(slider, hero.personality.bias("gather"))
	var pull := 1.4 if task == "harvest" else 1.1  # (ripe fruit waits on no one: picking comes first)
	var label := ("Harvesting %s" if task == "harvest" else "Planting %s") % String(p.get("name", job["id"]))
	var plan := _plan(Act.FARM, spot, at, w * pull - _travel(_distance(spot)), label,
		_why(["bias.gather"], ["%s, %d tiles away" % [label, int(Vector2(spot - hero.cell).length())]]),
		Farming.work_seconds(task, hero.skills.value(Farming.SKILL)), "swing" if task == "harvest" and Farming.needs_sickle(p) else "stance")
	plan["task"] = task
	plan["farm_at"] = at
	plan["plant"] = String(job["id"])
	out.append(plan)


## Picks the best spot to explore toward: lots of unexplored land, in the player's
## preferred direction, in places this hero likes. Returns {target, fresh, dist, likes, why}.
func _explore_target(prefer_biomes: Array = []) -> Dictionary:
	var p := hero.personality
	var gen := hero.world().generator
	var exploration := hero.world().exploration
	var pref := hero.preferred_direction()
	var strength := minf(pref.length(), 1.0)
	var pref_angle := pref.angle()
	var radius := hero.explore_radius * p.k("explore_radius")
	# Hemmed in (trips keep failing): look further afield and in more directions, down to
	# turning right round, so a barrier in the favourite direction is always gone round.
	var stuck := hero.lost_streak
	var spread := 1.0 + 0.45 * stuck
	var min_dist := float(hero.wander_min_distance) + 15.0 * stuck
	radius *= 1.0 + 0.6 * stuck
	if stuck >= 4:
		strength *= 0.3  # the favourite direction has failed us: weigh it much less
	var best := {}
	var best_inner := -INF
	# In a cave or mine the walkable ground is a thin web of tunnels in rock: random compass targets mostly
	# land in rock, so the targets are picked among the level's floor cells instead.
	var pool: Array = []
	if hero.in_dungeon():
		var at := Dungeons.locate(hero.cell)
		pool = gen.dungeons.level(at["region"], at["level"]).get("floor_list", [])
	for i in hero.explore_candidates:
		var ang: float
		if not pool.is_empty():
			var pick: Vector2i = pool[hero.rng().randi_range(0, pool.size() - 1)]
			if pick == hero.cell or Vector2(pick - hero.cell).length() < 6.0 or hero.memory.is_blacklisted(pick, hero.clock):
				continue
			var delta := pick - hero.cell
			var fresh_p := exploration.unexplored_near(pick, hero.reveal_radius(), 2)
			var inner_p := float(fresh_p) + cos(Vector2(delta).angle() - hero.heading) * 1.5 + hero.rng().randf() * 2.0
			if inner_p > best_inner:
				best_inner = inner_p
				best = {"target": pick, "fresh": fresh_p, "dist": Vector2(delta).length(), "likes": 1.0, "why": [] as Array[String], "angle": Vector2(delta).angle()}
			continue
		if stuck >= 3 and i % 2 == 0:
			ang = hero.rng().randf_range(-PI, PI)  # any way at all
		elif strength > 0.05 and i < hero.explore_candidates * (0.4 + 0.5 * strength):
			ang = pref_angle + hero.rng().randf_range(-1.0, 1.0) * lerpf(1.4, 0.5, strength) * spread
		else:
			ang = hero.heading + hero.rng().randf_range(-1.6, 1.6) * spread
		var dist := hero.rng().randf_range(minf(min_dist, radius * 0.6), radius)
		var target := hero.cell + Vector2i(roundi(cos(ang) * dist), roundi(sin(ang) * dist))
		if target == hero.cell or not hero.world().is_walkable(target) or hero.memory.is_blacklisted(target, hero.clock):
			continue
		var fresh := exploration.unexplored_near(target, hero.reveal_radius(), 2)
		var why: Array[String] = []
		# Likes: biome preferences (Superstitious, Hydrophobic...), danger appetite
		# (Thrill-seeker), water avoidance, and the player's direction sliders.
		var biome := gen.biome_at(target)
		var likes := p.biome_pref(biome)
		# Steer clear of biomes whose monsters would likely kill this hero.
		if biome_risk(biome) > risk_limit(0.0) + 0.3:
			likes *= 0.15
			why.append("too dangerous")
		if not prefer_biomes.is_empty():
			likes *= 4.0 if prefer_biomes.has(biome) else 0.6
		likes *= maxf(0.2, 1.0 + p.k("biome_danger_pref") * (gen.biome_danger(biome) - 2.0) * 0.5)
		if p.k("water_avoid") > 0.0 and _near_water(target):
			likes *= 1.0 - 0.6 * p.k("water_avoid")
		if strength > 0.05:
			likes *= maxf(0.05, 1.0 + 2.5 * strength * cos(ang - pref_angle))
			why.append("heading %s" % hero.direction_label())
		if Dungeons.is_dungeon(target):
			likes = 1.0  # underground, biomes and compass directions don't apply
			why.clear()
		# Cartographer: prefer filling gaps close by over long jumps.
		likes *= 1.0 + p.k("systematic_explore") * (1.0 - clampf(dist / radius, 0.0, 1.0))
		var inner := float(fresh) * likes + cos(ang - hero.heading) * 1.5 + hero.rng().randf() * 2.0
		if inner > best_inner:
			best_inner = inner
			best = {"target": target, "fresh": fresh, "dist": dist, "likes": likes, "why": why, "angle": ang}
	return best


## Slider (0-100) times personality bias, with obedience deciding how much the bias counts.
func _weight(slider: float, bias: float) -> float:
	return slider / 100.0 * pow(bias, _k())


func _k() -> float:
	return clampf(1.0 - hero.personality.k("slider_obedience"), 0.3, 1.5)


func _travel(dist: float) -> float:
	return dist * TRAVEL_COST_PER_TILE * hero.personality.k("travel_cost")


## When nothing scores: stroll somewhere nearby (never stand about resting), and the
## next decision comes on arrival.
func _idle_plan() -> Dictionary:
	var why: Array[String] = ["nothing better to do"]
	var target := hero.cell
	for i in 12:
		var c := hero.cell + Vector2i(hero.rng().randi_range(-8, 8), hero.rng().randi_range(-8, 8))
		if c != hero.cell and hero.world().is_walkable(c):
			target = c
			break
	return _plan(Act.EXPLORE, target, target, 0.01, "Wandering", why, 0.0 if target != hero.cell else 2.0, "stance")


## A walkable cell next to a node, nearest to the hero; sentinel if none.
func _work_spot(node: Vector2i) -> Vector2i:
	var best := Vector2i(-99999, -99999)
	var best_d := INF
	for d in WorldMap.NEIGHBOURS:
		var c: Vector2i = node + d
		if not hero.world().is_walkable(c) or not hero.world().generator.relief_allows(node, c) or hero.memory.is_blacklisted(c, hero.clock):
			continue
		var dd := Vector2(c - hero.cell).length_squared()
		if dd < best_d:
			best_d = dd
			best = c
	return best


func _town_spot(town: SettlementTown) -> Vector2i:
	# A door near the market (a city has hundreds of buildings: wandering to the far ones is not a visit).
	var near := town.buildings.filter(func(b: Dictionary) -> bool: return Vector2(b["door_front"] - town.spawn_cell).length() < 36.0)
	var b: Dictionary = near[hero.rng().randi_range(0, near.size() - 1)] if not near.is_empty() else {}
	return b.get("door_front", town.spawn_cell)


func _near_water(cell: Vector2i) -> bool:
	for d in WorldMap.NEIGHBOURS:
		if hero.world().tile_cached(cell + d * 2) == WorldGenerator.Tile.WATER:
			return true
	return false


func _why(knobs: Array, extra: Array) -> Array[String]:
	var out: Array[String] = []
	out.append_array(hero.personality.traits_affecting(knobs))
	for e in extra:
		out.append(String(e))
	return out


func _plan(act: int, dest: Vector2i, node: Vector2i, score: float, label: String, reasons: Array[String],
		work: float, anim: String) -> Dictionary:
	return {"act": act, "dest": dest, "node": node, "score": score, "label": label,
		"reasons": reasons, "work": work, "anim": anim}


# --- House (milestone 10) -----------------------------------------------------------

## Placing a deed (strong pull: it's what the deed is for), and trips home to store
## things, rest faster, and use home workshops. Homebodies feel home's pull more.
func _add_housing(out: Array[Dictionary]) -> void:
	var deed_id := Housing.deed_in_bag(hero)
	if deed_id != "":
		var b := build_plan(deed_id)
		if not b.is_empty():
			out.append(b)
	var h := hero.house
	if h == null:
		return
	var p := hero.personality
	var reasons: Array[String] = []
	var pull := 0.0
	var fill := hero.bag.fill_fraction()
	if fill > 0.5 and Housing.storable_weight(hero) > 10.0 and h.storage.weight() < h.storage.capacity - 10.0:
		pull += (fill - 0.4) * 0.5
		reasons.append("things to store")
	if hero.fatigue > 0.3:
		pull += pow(hero.fatigue, 2.0) * 0.7 * p.bias("rest") * (0.4 + 0.3 * h.rest_multiplier())
		reasons.append("a comfy %s" % ("bed" if h.furniture_count("bed") > 0 else "floor"))
	var work_here := Crafting.stations_with_work(hero)
	for st in h.stations():
		if work_here.has(st):
			pull += 0.12 * _weight(float(hero.priorities.get("craft", 0.0)), p.bias("craft")) * 2.0
			reasons.append("a home workshop")
			break
	var since := hero.clock - hero.memory.last_home_visit
	pull += 0.04 * clampf(since / 900.0, 0.0, 1.0)  # checking on the place now and then
	if hero.life.autonomy and hero.life.is_interested("home"):
		# Home comforts: stronger when Comfort is low, in the evening and at night, and in a house worth coming home to.
		var miss := 1.0 - float(hero.life.needs["comfort"])
		var home_pull := (0.1 + 0.35 * miss) * float(hero.life.phase()["home"]) * (0.7 + 0.06 * minf(10.0, h.comfort())) * hero.life.want_boost("home")
		if since > 240.0 and home_pull > 0.12:
			pull += home_pull
			reasons.append("home comforts" if miss > 0.5 else "the %s" % String(hero.life.phase()["name"]).to_lower())
	var spot := h.rest_spot()  # into the house (up to the bedroom, if it has stairs)
	var score := pull * pow(p.bias("home"), _k()) - _travel(_distance(spot))
	if score <= 0.0 and reasons.is_empty():
		return  # nothing worth going home for: don't shuttle there when there is nothing else to do
	out.append(_plan(Act.HOME, spot, spot, score, "Going home", _why(["bias.home", "bias.rest"], reasons), _home_seconds(), "stance"))


## A trip home; with `bag_full`, only if home is about as close as town and has room
## for what the hero is keeping (selling still happens in town).
func _home_plan(reasons: Array, bag_full: bool = false) -> Dictionary:
	var h := hero.house
	if h == null or hero.in_dungeon():
		return {}
	var spot := h.rest_spot()  # into the house (up to the bedroom, if it has stairs)
	if bag_full:
		var storable := Housing.storable_weight(hero)
		var room := h.storage.capacity - h.storage.weight()
		if storable < hero.bag.weight() * 0.25 or room < storable * 0.5:
			return {}
		if _distance(spot) > _distance(_bank_spot()) * 1.2:
			return {}
	var why: Array[String] = []
	why.assign(reasons)
	return _plan(Act.HOME, spot, spot, 1.0, "Going home", why, _home_seconds(), "stance")


func _home_seconds() -> float:
	var t := 4.0 + hero.fatigue * 20.0 / hero.home_rest_multiplier() * hero.personality.k("rest_need")
	if hero.house != null:
		for st in hero.house.stations():
			t += Crafting.session_seconds(hero, st)
	return clampf(t, 4.0, 90.0)


## Going to the plot and building the house there. Plots are chosen once per deed
## (personality decides where) and re-checked before building.
func build_plan(deed_id: String) -> Dictionary:
	if hero.in_dungeon() or hero.clock < hero.plot_retry_at:
		return {}
	# On the hero's own fenced land, bought (or grown) on arrival (owner 2026-12-20: Housing.choose_site).
	var site: Dictionary = hero.plot_cache.get(deed_id, {}) if hero.plot_cache.get(deed_id) is Dictionary else {}
	if site.is_empty() or not site.has("land") or not Housing.site_ok(hero, site["rect"], -1, site["land"]):
		site = Housing.choose_site(hero, deed_id)
		if site.is_empty():
			hero.plot_retry_at = hero.clock + 120.0  # no land to be had (or not yet affordable); look again later
			return {}
		hero.plot_cache[deed_id] = site
	var plot: Rect2i = site["rect"]
	var land: Rect2i = site["land"]
	var door := Vector2i(plot.position.x + plot.size.x / 2, plot.end.y)
	var spot := _outside_spot(door, plot)
	var d := Housing.deed(deed_id)
	var reasons: Array[String] = ["has a %s" % Inventory.item_name(deed_id)]
	if hero.house != null:
		reasons.append("upgrading the %s" % hero.house.kind_name().to_lower())
	if land != Land.rect_of(hero):
		reasons.append("buying land for it" if not Land.has_land(hero) else "buying more land for it")
	var p := _plan(Act.BUILD, spot, plot.get_center(), 0.9 - _travel(_distance(spot)) * 0.5,
		"Building a %s" % String(d.get("name", "house")), _why(["bias.build", "home_distance"], reasons),
		15.0 + int(d.get("tier", 1)) * 8.0, "swing")
	p["deed"] = deed_id
	p["plot"] = plot
	p["land"] = land
	return p


# --- Going back to a boss the player wants to watch ----------------------------------

## Walking back to where the boss lives. On arrival the brain finds the boss and
## challenges it (see `_must_do`).
func return_to_boss_plan() -> Dictionary:
	var r := hero.boss_return
	var at: Vector2i = r.get("cell", hero.cell)
	var spot := _approach_spot(at, 4)
	var why: Array[String] = ["you asked to watch"]
	var p := _plan(Act.CHALLENGE, spot, at, 5.0, "Returning to the %s" % String(r.get("name", "boss")), why, 0.0, "")
	p["returning"] = true
	return p


## The boss the hero is returning to, if it's in sight.
func _returning_boss() -> Monster:
	if hero.spawner == null or hero.returning_to_boss == null:
		return null
	for m in hero.spawner.monsters_near(hero.cell, 20.0):
		if m.is_boss and m.is_alive() and m.spawn_id == hero.returning_to_boss:
			return m
	return null


## The walkable cell nearest `target` that isn't inside `keep_out` (where a house is
## about to go up).
func _outside_spot(target: Vector2i, keep_out: Rect2i) -> Vector2i:
	var world := hero.world()
	for r in range(0, 6):
		for dy in range(-r, r + 1):
			for dx in range(-r, r + 1):
				if maxi(absi(dx), absi(dy)) != r:
					continue
				var c := target + Vector2i(dx, dy)
				if not keep_out.has_point(c) and world.is_walkable(c):
					return c
	return target


## A hero who wants to gather but lacks the tool (and the gold for it) goes looking for
## fights they can win, to earn it. Weighted by how much they wanted to gather.
func _tool_money_weight() -> float:
	if Economy.tools_wanted(hero).is_empty() or Economy.can_buy_tool(hero):
		return 0.0
	return 0.6 * _weight(float(hero.priorities.get("gather", 0.0)), 1.0)


# --- Crafting (the Craft slider) ------------------------------------------------------

## A crafting session at a town workshop: forge, carve or sew a batch from what's in the
## bag and the bank (or bought on the spot), then sell or set it out on the stall.
func _add_crafting(out: Array[Dictionary]) -> void:
	var w := _weight(float(hero.priorities.get("craft", 0.0)), hero.personality.bias("craft"))
	var craft_boost := Quests.boost(hero, "craft")
	if craft_boost > 1.0:
		w = maxf(w, 0.4) * craft_boost  # a craft quest is waiting
	if w <= 0.0 or hero.in_dungeon():
		return
	var station := Crafting.best_station(hero)
	if station == "":
		return
	var b := _service(station)
	if b.is_empty():
		return
	var spot := Hero.stop_spot(b)
	var bname := String(b.get("name", station))
	var reasons: Array[String] = ["%d units of material" % Crafting.material_units(hero, station)]
	var p := _plan(Act.CRAFT, spot, spot, w * 0.9 - _travel(_distance(spot)), "Crafting at the %s" % bname,
		_why(["bias.craft"], reasons), float(Crafting.data().get("session_seconds", 90.0)), "swing")
	p["station"] = station
	out.append(p)


## The gathering skill a gathering activity uses ("" if it isn't one).
static func gather_kind(act: int) -> String:
	match act:
		Act.MINE: return "mining"
		Act.CHOP: return "lumberjacking"
		Act.FISH: return "fishing"
		Act.FORAGE: return "foraging"
	return ""  # (farming is not a wilds gathering session: Hero._farm_work)


var _foot_from := Vector2i(99999, 99999)
var _foot := Vector2i(99999, 99999)


## Open ground at the foot of the nearest mountain (cached while the hero stays about
## where they are), or (99999, 99999) if none is within reach.
func _mountain_foot() -> Vector2i:
	if _foot_from.x != 99999 and Vector2(_foot_from - hero.cell).length() < 40.0 \
			and (_foot.x == 99999 or not hero.memory.is_blacklisted(_foot, hero.clock)):
		return _foot  # (this also remembers "none within reach" while the hero stays about here)
	_foot_from = hero.cell
	var gen := hero.world().generator
	# Only rock that can be mined: a mountain on a town's land (the home city's site is a wide
	# square) is left alone, and heading for it had the hero looking for ore there for ever.
	var rock := gen.mountains.nearest_rock(hero.cell, 700, 8,
		func(c: Vector2i) -> bool: return Gathering.kind_at(gen, c) == "mining")
	_foot = Vector2i(99999, 99999)
	if rock.x != 99999:
		var spot := hero.nearest_walkable(rock, 12)
		if hero.world().is_walkable(spot) and not hero.memory.is_blacklisted(spot, hero.clock):
			_foot = spot
	return _foot


# --- Quests -------------------------------------------------------------------------------------

## Going where a quest needs: its site, or back to hand it in. The quest the player picked as
## the priority pulls much harder; the others are done when it suits the hero.
func _add_quests(out: Array[Dictionary]) -> void:
	if hero.in_dungeon():
		return
	var pri := hero.quests.priority_id
	for q in hero.quests.active():
		var dest := Quests.destination(hero, q)
		if dest == Quests.NONE:
			continue
		var is_pri := String(q["id"]) == pri
		var w := 1.4 if is_pri else 0.14
		if hero.life.autonomy and not is_pri:
			w *= hero.life.want_boost("quest") * (1.0 + 0.5 * (1.0 - float(hero.life.needs["purpose"])))  # a hero short of purpose throws itself into quests
		w *= 1.0 + 0.12 * int(q["rarity"])
		var spot := hero.nearest_walkable(dest, 6)
		var why: Array[String] = ["a %s quest" % Quests.rarity_name(int(q["rarity"])).to_lower()]
		if String(q["id"]) == pri:
			why.append("your priority")
		out.append(_plan(Act.QUEST, spot, spot, w - _travel(_distance(spot)) * (0.3 if is_pri else 1.0), "Quest: %s" % q["title"], why, 0.0, ""))


## Is this monster what an active kill or clear quest is after?
func _quest_wants(m: Monster) -> bool:
	for q in hero.quests.active():
		if String(q["stage"]) == "do" and ((String(q["kind"]) == "kill" and String(q["monster"]) == m.kind) \
				or (String(q["kind"]) == "clear" and (q["area"] as Rect2i).has_point(m.cell))):
			return true
	return false


# --- A life of their own (Life: company, training) ------------------------------------------

func _add_life(out: Array[Dictionary]) -> void:
	var life := hero.life
	if life == null or not life.autonomy or hero.in_dungeon():
		return
	_add_social(out)
	_add_training(out)
	_add_tavern(out)
	_add_cooking(out)


## Cooking a batch of meals at a hearth (the tavern kitchen, or one at home): when the stock of
## meals is low and there is something to cook. A cool-down after each batch keeps the hero from
## going back and forth between the hearth and other work.
func _add_cooking(out: Array[Dictionary]) -> void:
	var cd := float(Cooking.data().get("cook_gap_seconds", 900.0))
	if hero.clock - hero.last_cook < cd or not Cooking.wants_to_cook(hero):
		return
	var pri := float(hero.priorities.get("cooking", float(Cooking.data().get("base_priority", 15.0))))
	var target := float(Cooking.data().get("stock_target", 4))
	var need := clampf((target - Cooking.dishes_in(hero.bag)) / target, 0.2, 1.0)
	var w := _weight(pri, hero.personality.bias("craft")) * (0.6 + 0.4 * need)
	if w <= 0.0:
		return
	var secs := maxf(6.0, Cooking.batch_seconds(hero))
	var why: Array[String] = ["meals for the road", "%s food" % Cooking.favourite(hero)]
	var best: Dictionary = {}
	if hero.house != null and hero.house.furniture_count("hearth") > 0:
		var hs := hero.house.door_front()
		best = _plan(Act.SOCIAL, hs, hs, w * 1.1 - _travel(_distance(hs)), "Cooking at home", _why(["bias.craft"], why), secs, "stance")
		best["at_home"] = true
	for b: Dictionary in _taverns():
		var spot: Vector2i = b.get("inside", b.get("door_front", hero.cell))
		var score := w - _travel(_distance(spot))
		if best.is_empty() or score > float(best["score"]):
			best = _plan(Act.SOCIAL, spot, spot, score, "Cooking at the tavern", _why(["bias.craft"], why), secs, "stance")
	if best.is_empty():
		return
	best["tavern"] = true
	best["cook"] = true
	best["drink"] = "solo"
	out.append(best)


## Townsfolk the hero could talk to: those within reach, as {npc, dist}.
func _people_nearby(radius: float) -> Array:
	var out: Array = []
	for n in hero.get_parent().get_children():
		if n is Npc and (n as Npc).npc_name != "" and Hero.npc_here(n):
			var d := Vector2((n as Npc).cell - hero.cell).length()
			if d <= radius:
				out.append({"npc": n, "dist": d})
	return out


## Seeking out company: a chat with someone in town (friends first, but new faces too).
## Lonely heroes and Sociable ones go out of their way for it; evenings are for company.
func _add_social(out: Array[Dictionary]) -> void:
	var life := hero.life
	if not life.is_interested("social"):
		return
	var lonely := 1.0 - float(life.needs["social"])
	if lonely < 0.25:
		return
	var p := hero.personality
	var best: Dictionary = {}
	for e: Dictionary in _people_nearby(140.0):
		var npc: Npc = e["npc"]
		var known := life.friendship(npc.npc_name)
		var since := hero.clock - float((life.friends.get(npc.npc_name, {}) as Dictionary).get("last", -1.0e9))
		if since < 300.0:
			continue  # only just spoke
		var appeal := (0.12 + 0.5 * lonely) * pow(p.bias("town"), _k()) * float(life.phase()["social"]) * life.want_boost("social")
		appeal *= 1.0 + minf(known, 60.0) / 100.0 + (0.15 if known <= 0.0 else 0.0)  # old friends, and the curiosity of a new face
		var score := appeal - _travel(_distance(npc.cell))
		if best.is_empty() or score > float(best["score"]):
			var spot := _adjacent_spot(npc.cell)
			var why: Array[String] = ["wants company" if lonely > 0.6 else "a chat"]
			if known > 0.0:
				why.append(life.friendship_word(npc.npc_name).to_lower())
			best = _plan(Act.SOCIAL, spot, npc.cell, score, "Chatting with %s" % npc.npc_name, _why(["bias.town"], why), hero.rng().randf_range(7.0, 12.0), "stance")
			best["npc"] = npc.npc_name
	if not best.is_empty():
		out.append(best)


## Training at a guild: safe practice for the weapon in hand (or spells), most tempting for
## a hero who isn't yet good at it.
func _add_training(out: Array[Dictionary]) -> void:
	var life := hero.life
	if not life.is_interested("train") or not life.is_interested("combat"):
		return
	var t: Dictionary = Life.data()["training"]
	if hero.clock - life.last_train < float(t["cooldown_seconds"]) or hero.fatigue > 0.7:
		return
	var skill_id := life.train_skill()
	if skill_id == "":
		return
	var guild := String(t["guild"][skill_id])
	var b := _service(guild)
	if b.is_empty():
		return
	var spot := Hero.stop_spot(b)
	var face := spot
	var at := Hero.piece_spot(b, "training_dummy" if guild == "warriors_guild" else ("target" if guild == "rangers_guild" else ""))
	if not at.is_empty():
		spot = at["cell"]  # at the dummy (or the butts), weapon in hand (owner 2026-12-08)
		face = at["face"]
	elif Upstairs.floors(b) >= 2 and SettlementTown.offers(b, "mages_guild"):
		spot = Upstairs.room_spot(b, 1)  # study in the library upstairs
		face = spot
	var green := clampf((70.0 - hero.skills.base(skill_id)) / 70.0, 0.1, 1.0)  # how much there is still to learn
	var w := 0.32 * green * pow(hero.personality.bias("combat"), _k()) * life.want_boost("train") * float(life.phase()["work"])
	w *= 1.0 + 0.6 * (1.0 - float(life.needs["safety"]))  # shaken heroes would rather practise than fight
	var why: Array[String] = ["%s %d%%" % [Skills.display_name(skill_id), int(hero.skills.base(skill_id))]]
	var plan := _plan(Act.TRAIN, spot, face, w - _travel(_distance(spot)), String(t["labels"][guild]), _why(["bias.combat"], why), float(t["seconds"]), "swing")
	plan["skill"] = skill_id
	out.append(plan)


## Taverns the hero knows: the home town's, and those of villages it has found.
func _taverns() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var home := hero.world().generator.town.service_nearest("tavern", hero.cell, {"interiors": hero.world().generator.interiors})
	if not home.is_empty():
		out.append(home)
	for entry: Dictionary in hero.memory.places.values():
		for b: Dictionary in (entry["poi"] as Dictionary).get("buildings", []):
			if SettlementTown.offers(b, "tavern") and not out.has(b):
				out.append(b)
	return out


## An evening at the tavern: company, cheer and a seat by the fire. Evenings above all, and
## when the hero is lonely or bored; Sociable heroes are regulars.
func _add_tavern(out: Array[Dictionary]) -> void:
	var life := hero.life
	if hero.clock - life.last_tavern < 360.0:
		return
	var night := float(life.phase()["home"])  # 0.5 morning .. 2.2 at night
	var lonely := 1.0 - float(life.needs["social"])
	var bored := 1.0 - float(life.needs["fun"])
	var low := 1.0 - life.mood()
	var p := hero.personality
	# Drinking is nobody's job: it comes from wanting company, cheer or comfort, mostly after dark.
	var social := (0.04 + 0.35 * lonely + 0.25 * bored) * pow(p.bias("town"), _k()) * float(life.phase()["social"])
	var solo := (0.03 + 0.3 * low + 0.15 * bored) * (0.6 + 0.3 * night) / maxf(0.6, p.bias("town"))
	var drink := "social" if social >= solo else "solo"
	var appeal := maxf(social, solo)
	if appeal < 0.1:
		return
	var t: Array = Life.data()["tavern"]["seconds"]
	var why: Array[String] = []
	why.append(("wants company" if lonely >= bored else "wants some cheer") if drink == "social" else "a quiet drink")
	why.append(String(life.phase()["name"]).to_lower())
	var best: Dictionary = {}
	# A drink by one's own hearth, for a hero with a home and no wish for company.
	if drink == "solo" and hero.house != null:
		var hs := hero.house.door_front()
		best = _plan(Act.SOCIAL, hs, hs, appeal * 1.1 - _travel(_distance(hs)), "A quiet drink at home", _why(["bias.home"], why), hero.rng().randf_range(float(t[0]), float(t[1])), "stance")
		best["drink"] = "solo"
		best["at_home"] = true
	for b: Dictionary in _taverns():
		var spot: Vector2i = b.get("inside", b.get("door_front", hero.cell))
		var seat := _free_seat(b, drink == "solo")
		var slide := {}  # a booth's bench in the wall row: walked to from beside the booth
		if seat != Vector2i(-99999, -99999):
			spot = seat
			for s: Dictionary in b["seats"]:
				if s["cell"] == seat and s.has("from"):
					slide = s
					spot = s["from"]
		var score := appeal - _travel(_distance(spot))
		if best.is_empty() or score > float(best["score"]):
			best = _plan(Act.SOCIAL, spot, spot, score, "Drinking with the regulars" if drink == "social" else "A quiet drink at the tavern",
				_why(["bias.town"], why), hero.rng().randf_range(float(t[0]), float(t[1])), "stance")
			best["tavern"] = true
			best["drink"] = drink
			if not slide.is_empty():
				best["sit"] = seat
				best["sit_face"] = slide["face"]
	if not best.is_empty():
		best["tavern"] = true
		out.append(best)


## A free seat at a tavern: next to others for company, or a booth on its own for a quiet drink.
func _free_seat(b: Dictionary, alone: bool) -> Vector2i:
	var best := Vector2i(-99999, -99999)
	var best_score := -INF
	for s: Dictionary in b.get("seats", []):
		var c: Vector2i = s["cell"]
		if Npc.seat_taken.has(c):
			continue
		var company := 0
		for o: Vector2i in Npc.seat_taken:
			if Vector2(o - c).length() <= 2.5:
				company += 1
		var score := float(-company if alone else company) + hero.rng().randf() * 0.5
		if score > best_score:
			best_score = score
			best = c
	return best


## Where to run: back the way the hero came, straight away from the monsters, or toward
## town, whichever keeps furthest from every monster about (along the way and at the end),
## so a retreat doesn't run into a second pack.
func _escape_spot() -> Vector2i:
	var world := hero.world()
	var threats := _threats(16.0)
	var here := Vector2(hero.cell)
	var options: Array[Vector2i] = []
	options.append(hero.trail_back(22))  # the way we came
	if not threats.is_empty():
		var away := Vector2.ZERO
		for m in threats:
			away += (here - Vector2(m.cell)).normalized() / maxf(1.0, here.distance_to(Vector2(m.cell)))
		if away.length() > 0.001:
			options.append(hero.cell + Vector2i((away.normalized() * 18.0).round()))
	var town := world.generator.town.spawn_cell
	var to := Vector2(town - hero.cell)
	options.append(town if to.length() <= 20.0 else hero.cell + Vector2i((to.normalized() * 20.0).round()))
	var best := hero.cell
	var best_score := -INF
	for o in options:
		var dest := o
		for r in 5:
			if world.is_walkable(dest):
				break
			dest += Vector2i(hero.rng().randi_range(-r, r), hero.rng().randi_range(-r, r))
		if not world.is_walkable(dest) or dest == hero.cell:
			continue
		# How close the nearest monster comes to the route (sampled) and to the end of it.
		var nearest := 99.0
		for k in 6:
			var p := here.lerp(Vector2(dest), (k + 1) / 6.0)
			for m in threats:
				nearest = minf(nearest, p.distance_to(Vector2(m.cell)) * (1.0 if k < 5 else 0.8))
		var score := minf(nearest, 20.0) - here.distance_to(Vector2(dest)) * 0.05
		if score > best_score:
			best_score = score
			best = dest
	return best


## Ore in the bag (that would smelt down to ingots)?
func _carries_ore() -> bool:
	for id: String in hero.bag.items:
		if Crafting.ingot_of(id) != "":
			return true
	return false
