class_name Brain
extends RefCounted
## Decides what the hero does next (design §3.4):
##  1. Must-do rules (exhausted -> rest).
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

enum Act { EXPLORE, SEARCH_ORE, SEARCH_TREES, MINE, CHOP, REST, TOWN }

const ACT_NAMES := ["Explore", "Look for ore", "Look for trees", "Mine", "Chop wood", "Rest", "Visit town"]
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
	if hero.fatigue >= 1.0:
		return _rest_plan(["exhausted"])

	# 2. Score candidates.
	var cands := candidates()
	last_candidates = cands
	if cands.is_empty():
		return _rest_plan(["nothing to do"])

	# Commitment: the current activity gets a bonus so the hero doesn't flip-flop.
	if not current.is_empty():
		for c in cands:
			if c["act"] == current["act"]:
				c["score"] = float(c["score"]) * (1.0 + p.k("commitment"))

	# 3. Choose.
	return choose(cands, p.k("randomness"))


## Should the hero drop `current` for something else? Checked every few seconds.
func should_switch(current: Dictionary) -> Dictionary:
	if hero.fatigue >= 1.0 and current["act"] != Act.REST:
		return _rest_plan(["exhausted"])
	var cands := candidates()
	last_candidates = cands
	if cands.is_empty():
		return {}
	var best := cands[0]
	var keep := float(current.get("score", 0.0)) * (1.0 + hero.personality.k("commitment"))
	if best["act"] != current["act"] and float(best["score"]) > keep * 1.15:
		return best
	return {}


## Picks one candidate: a softmax over the top five scores. Low `temperature` almost
## always takes the best; high temperature (Impulsive) often surprises.
func choose(cands: Array[Dictionary], temperature: float) -> Dictionary:
	cands.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a["score"] > b["score"])
	var top := cands.slice(0, 5).filter(func(c: Dictionary) -> bool: return float(c["score"]) > 0.0)
	if top.is_empty():
		return _rest_plan(["nothing worth doing"])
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
	var gather_total := maxf(1.0, float(pr["mining"]) + float(pr["lumberjacking"]))
	var mine_slider := float(pr["gather"]) * float(pr["mining"]) / gather_total
	var chop_slider := float(pr["gather"]) * float(pr["lumberjacking"]) / gather_total

	var explore_w := _weight(float(pr["explore"]), p.bias("explore"))
	var explore := _explore_target()
	if not explore.is_empty() and explore_w > 0.0:
		var opp := clampf(float(explore["fresh"]) / 18.0, 0.15, 1.0)
		out.append(_plan(Act.EXPLORE, explore["target"], explore["target"],
			explore_w * opp * float(explore["likes"]) - _travel(explore["dist"]),
			"Exploring", _why(["bias.explore", "explore_radius", "travel_cost"], explore["why"]), 0.0, ""))

	_add_gather(out, Act.MINE, Act.SEARCH_ORE, WorldGenerator.Tile.ROCK, _weight(mine_slider, p.bias("mining")),
		"bias.mining", "Mining", "Looking for ore", explore)
	_add_gather(out, Act.CHOP, Act.SEARCH_TREES, WorldGenerator.Tile.TREE, _weight(chop_slider, p.bias("lumberjacking")),
		"bias.lumberjacking", "Chopping wood", "Looking for trees", explore)

	# Rest: grows with fatigue. No slider; Lazy heroes rest more, Diligent ones less.
	var rest_score := 0.03 + pow(hero.fatigue, 2.0) * 0.7 * p.bias("rest")
	out.append(_plan(Act.REST, hero.cell, hero.cell, rest_score, "Resting",
		_why(["bias.rest", "rest_need"], ["tired %d%%" % roundi(hero.fatigue * 100.0)]), _rest_seconds(), "stance"))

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

	out.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a["score"] > b["score"])
	return out


func _add_gather(out: Array[Dictionary], act: int, search_act: int, tile: int, w: float, bias_knob: String,
		label: String, search_label: String, explore: Dictionary) -> void:
	if w <= 0.0:
		return
	var p := hero.personality
	var nodes := hero.memory.find_nodes(tile, hero.cell, SEARCH_RADIUS * p.k("explore_radius"), hero.clock,
		hero.rng(), p.k("memory_decay"))
	var added := false
	for n in nodes:
		var spot := _work_spot(n["node"])
		if spot == Vector2i(-99999, -99999):
			continue
		var biome := hero.world().generator.biome_at(n["node"])
		var familiar := 1.0 + p.k("memory_weight") * minf(1.0, float(n["worked"]))
		var score := w * familiar * p.biome_pref(biome) - _travel(n["dist"])
		var reasons: Array[String] = ["%d tile%s away" % [int(n["dist"]), "" if int(n["dist"]) == 1 else "s"]]
		if int(n["worked"]) > 0:
			reasons.append("worked here before")
		out.append(_plan(act, spot, n["node"], score, label,
			_why([bias_knob, "biome." + String(WorldGenerator.BIOME_KEYS[biome]), "memory_weight"], reasons),
			hero.rng().randf_range(6.0, 10.0) * (1.0 + 0.5 * maxf(0.0, p.k("low_yield_tolerance"))), "swing"))
		added = true
		break  # nearest usable spot is enough
	if not added and not explore.is_empty():
		# Nothing known nearby: go looking (exploring with a purpose).
		out.append(_plan(search_act, explore["target"], explore["target"],
			w * 0.55 * float(explore["likes"]) - _travel(explore["dist"]), search_label,
			_why([bias_knob], ["none known nearby"]), 0.0, ""))


## Picks the best spot to explore toward: lots of unexplored land, in the player's
## preferred direction, in places this hero likes. Returns {target, fresh, dist, likes, why}.
func _explore_target() -> Dictionary:
	var p := hero.personality
	var gen := hero.world().generator
	var exploration := hero.world().exploration
	var pref := hero.preferred_direction()
	var strength := minf(pref.length(), 1.0)
	var pref_angle := pref.angle()
	var radius := hero.explore_radius * p.k("explore_radius")
	var best := {}
	var best_inner := -INF
	for i in hero.explore_candidates:
		var ang: float
		if strength > 0.05 and i < hero.explore_candidates * (0.4 + 0.5 * strength):
			ang = pref_angle + hero.rng().randf_range(-1.0, 1.0) * lerpf(1.4, 0.5, strength)
		else:
			ang = hero.heading + hero.rng().randf_range(-1.6, 1.6)
		var dist := hero.rng().randf_range(float(hero.wander_min_distance), radius)
		var target := hero.cell + Vector2i(roundi(cos(ang) * dist), roundi(sin(ang) * dist))
		if target == hero.cell or not hero.world().is_walkable(target) or hero.memory.is_blacklisted(target, hero.clock):
			continue
		var fresh := exploration.unexplored_near(target, hero.reveal_radius(), 2)
		var why: Array[String] = []
		# Likes: biome preferences (Superstitious, Hydrophobic...), danger appetite
		# (Thrill-seeker), water avoidance, and the player's direction sliders.
		var biome := gen.biome_at(target)
		var likes := p.biome_pref(biome)
		likes *= maxf(0.2, 1.0 + p.k("biome_danger_pref") * (gen.biome_danger(biome) - 2.0) * 0.5)
		if p.k("water_avoid") > 0.0 and _near_water(target):
			likes *= 1.0 - 0.6 * p.k("water_avoid")
		if strength > 0.05:
			likes *= maxf(0.05, 1.0 + 2.5 * strength * cos(ang - pref_angle))
			why.append("heading %s" % hero.direction_label())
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


func _rest_seconds() -> float:
	return clampf(8.0 + hero.fatigue * 30.0, 6.0, 40.0) * hero.personality.k("rest_need")


func _rest_plan(reasons: Array) -> Dictionary:
	var why: Array[String] = []
	why.assign(reasons)
	return _plan(Act.REST, hero.cell, hero.cell, 1.0, "Resting", why, _rest_seconds(), "stance")


## A walkable cell next to a node, nearest to the hero; sentinel if none.
func _work_spot(node: Vector2i) -> Vector2i:
	var best := Vector2i(-99999, -99999)
	var best_d := INF
	for d in WorldMap.NEIGHBOURS:
		var c: Vector2i = node + d
		if not hero.world().is_walkable(c) or hero.memory.is_blacklisted(c, hero.clock):
			continue
		var dd := Vector2(c - hero.cell).length_squared()
		if dd < best_d:
			best_d = dd
			best = c
	return best


func _town_spot(town: Town) -> Vector2i:
	var b: Dictionary = town.buildings[hero.rng().randi_range(0, town.buildings.size() - 1)] if not town.buildings.is_empty() else {}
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
