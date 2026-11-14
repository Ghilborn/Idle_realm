class_name Hero
extends Walker
## The player's hero. Has a rolled Personality, a Memory of what they've seen, Skills,
## a Bag (and a bank vault), life Stats, an Adventure Log and a Story of acts, and a
## Brain that picks the next plan. The Hero carries plans out:
##   travel (in hops of HOP_TILES for long trips) -> work on arrival -> short pause -> decide again
## While walking, the Brain re-checks every REEVAL_SECONDS and may switch plans.
## Gathering work is a series of swings; each swing takes one unit from the node.

signal activity_changed(text: String)
signal plan_changed(plan: Dictionary)
signal stats_changed()

const HOP_TILES := 30.0
const REEVAL_SECONDS := 4.0
const EXPLORE_LOG_EVERY := 2500  # tiles
const LOST_LOG_COOLDOWN := 90.0

## Screen directions as map-grid vectors (screen up = grid -x -y in this isometric layout).
const DIRECTION_VECTORS := {
	"n": Vector2(-1, -1), "e": Vector2(1, -1), "s": Vector2(1, 1), "w": Vector2(-1, 1),
}

var hero_name := "Hero"
var activity: String = ""
var personality: Personality
var memory := HeroMemory.new()
var skills := Skills.new()
var bag := Inventory.new(120.0)
var bank := Inventory.new()
var adventure_log := AdventureLog.new()
var story := Story.new()
var brain: Brain
var plan: Dictionary = {}
var clock := 0.0  # seconds of game time this hero has lived
var fatigue := 0.0  # 0 = fresh, 1 = exhausted (must rest)
var heading := 0.0  # radians on the map grid; drifts randomly while exploring
## Life statistics (story act goals read these).
var stats := {
	"tiles_explored": 0, "resources_gathered": 0, "ore_mined": 0, "logs_chopped": 0,
	"rare_finds": 0, "deposits": 0, "town_visits": 0, "biomes_visited": 0,
	"rare_biomes_visited": 0, "skill_total": 0.0,
}

var wander_min_distance := 4
var path_search_margin := 10
var base_reveal_radius := 7
var explore_radius := 18.0
var explore_candidates := 16
var fatigue_work_seconds := 420.0  # seconds of work until exhausted (before personality)
var fatigue_walk_seconds := 900.0

## Activity priorities (0-100): explore, gather, mining, lumberjacking, combat, build.
var priorities := {"explore": 50.0, "gather": 50.0, "mining": 50.0, "lumberjacking": 50.0, "combat": 0.0, "build": 0.0}
## Explore direction priorities, 0-100 each, keyed "n", "e", "s", "w".
var direction_priorities := {"n": 0.0, "e": 0.0, "s": 0.0, "w": 0.0}

var _base_move_speed := 3.0
var _base_capacity := 120.0
var _reeval_left := REEVAL_SECONDS
var _dirty := false
var _trip_length := 0.0
var _swing_left := 0.0
var _session: Dictionary = {}  # item id -> count gathered this work session
var _session_swings := 0
var _biomes_seen: Dictionary = {}
var _tiles_for_skill := 0  # tiles revealed since the last Exploration use
var _explore_seconds := 0.0
var _next_explore_log := EXPLORE_LOG_EVERY
var _last_lost_log := -1.0e9
var _last_biome := -1
var _bag_full_logged := false


func setup(world_map: WorldMap, start_cell: Vector2i, cfg: Dictionary, rng_seed: int, forced: Personality = null) -> void:
	_rng.seed = rng_seed
	personality = forced if forced != null else Personality.roll(_rng)
	brain = Brain.new(self)
	var names: Array = cfg.get("names", ["Hero"])
	hero_name = String(names[_rng.randi_range(0, names.size() - 1)])

	_base_move_speed = GameData.num(cfg, "move_speed_tiles", move_speed_tiles)
	rest_time_min = GameData.num(cfg, "rest_time_min", rest_time_min)
	rest_time_max = GameData.num(cfg, "rest_time_max", rest_time_max)
	wander_min_distance = int(cfg.get("wander_min_distance", wander_min_distance))
	path_search_margin = int(cfg.get("path_search_margin", path_search_margin))
	base_reveal_radius = int(cfg.get("reveal_radius", base_reveal_radius))
	explore_radius = GameData.num(cfg, "explore_radius", explore_radius)
	explore_candidates = int(cfg.get("explore_candidates", explore_candidates))
	fatigue_work_seconds = GameData.num(cfg, "fatigue_work_seconds", fatigue_work_seconds)
	fatigue_walk_seconds = GameData.num(cfg, "fatigue_walk_seconds", fatigue_walk_seconds)
	_base_capacity = float(Gathering.data().get("bag_capacity", 120))
	var pri: Dictionary = cfg.get("priorities", {})
	for k: String in priorities:
		priorities[k] = float(pri.get(k, priorities[k]))
	var dirs: Dictionary = cfg.get("explore_directions", {})
	for k: String in direction_priorities:
		direction_priorities[k] = float(dirs.get(k, 0.0))
	_apply_bonuses()

	var look: Dictionary = cfg.get("appearance", {})
	var body: Array[String] = []
	for layer in look.get("body", ["clothes", "male_head1"]):
		body.append(String(layer))
	setup_walker(world_map, start_cell, HeroSprites.build_cached(body, String(look.get("weapon", ""))), rng_seed)
	world_map.cells_revealed.connect(_on_cells_revealed)
	cell_changed.connect(_on_cell_changed)
	skills.skill_milestone.connect(_on_skill_milestone)
	story.act_completed.connect(_on_act_completed)
	memory.last_town_visit = 0.0
	heading = _rng.randf_range(-PI, PI)
	say("start", {"name": hero_name})
	say("act_start", {"act": story.current_name()})
	_note_biome(start_cell)
	rest(0.5)
	_set_activity("Resting…")


# --- Accessors used by the Brain and HUD ----------------------------------------

func world() -> WorldMap:
	return _world


func rng() -> RandomNumberGenerator:
	return _rng


func reveal_radius() -> int:
	return maxi(2, base_reveal_radius + roundi(personality.k("reveal_radius"))
		+ int(skills.value("exploration") / 25.0) + roundi(story.bonus("reveal_radius")))


## Multiplier on rare-find chances from personality and story rewards.
func rare_multiplier() -> float:
	return (1.0 + personality.k("rare_seek")) * (1.0 + story.bonus("rare_chance"))


## The combined preferred direction on the map grid (zero vector = no preference).
## Length grows with slider strength: 0 (none) up to ~1 (one slider at 100).
func preferred_direction() -> Vector2:
	var pref := Vector2.ZERO
	for k: String in DIRECTION_VECTORS:
		pref += (DIRECTION_VECTORS[k] as Vector2).normalized() * (direction_priorities[k] / 100.0)
	return pref


func direction_label() -> String:
	var ns: float = direction_priorities["n"] - direction_priorities["s"]
	var ew: float = direction_priorities["e"] - direction_priorities["w"]
	var parts: Array[String] = []
	if absf(ns) >= 5:
		parts.append("north" if ns > 0 else "south")
	if absf(ew) >= 5:
		parts.append("east" if ew > 0 else "west")
	return "-".join(parts) if not parts.is_empty() else "anywhere"


## How far along the current task is (0..1), for the HUD's progress bar:
## working = time spent (or node units used, when gathering), travelling = distance covered.
func task_progress() -> float:
	if state == State.WORKING:
		var act := int(plan.get("act", -1))
		var by_time := clampf(1.0 - _work_left / _work_total, 0.0, 1.0)
		if act == Brain.Act.MINE or act == Brain.Act.CHOP:
			# Whichever comes first: the node running out, or the session's time limit.
			var start := float(plan.get("units_at_start", 1))
			var left := float(_world.resources.units_left(plan["node"], clock))
			return maxf(by_time, clampf(1.0 - left / maxf(1.0, start), 0.0, 1.0))
		return by_time
	if state == State.WALKING and not plan.is_empty() and _trip_length > 0.0:
		var left := Vector2(plan["dest"] - cell).length()
		return clampf(1.0 - left / _trip_length, 0.0, 1.0)
	return 0.0


## Adds an adventure log line for an event (see data/log.json).
func say(event: String, params: Dictionary = {}) -> void:
	var p := params.duplicate()
	if not p.has("name"):
		p["name"] = hero_name
	adventure_log.add(event, p, clock, personality, _rng)


# --- Player input -------------------------------------------------------------

func set_direction_priority(dir: String, value: float) -> void:
	if direction_priorities.has(dir):
		direction_priorities[dir] = clampf(value, 0.0, 100.0)
		_dirty = true


func set_priority(key: String, value: float) -> void:
	if priorities.has(key):
		priorities[key] = clampf(value, 0.0, 100.0)
		_dirty = true


# --- Behaviour ----------------------------------------------------------------

func step(delta: float) -> void:
	clock += delta
	var need := personality.k("rest_need") if personality else 1.0
	match state:
		State.WORKING:
			var act := int(plan.get("act", -1))
			if act == Brain.Act.REST:
				fatigue = maxf(0.0, fatigue - delta / 20.0)
			else:
				fatigue = minf(1.0, fatigue + delta * need / fatigue_work_seconds)
			if act == Brain.Act.MINE or act == Brain.Act.CHOP:
				_swing_left -= delta
				if _swing_left <= 0.0:
					_swing()
		State.WALKING:
			fatigue = minf(1.0, fatigue + delta * need / fatigue_walk_seconds)
			_train_exploration(delta)
			_reeval_left -= delta
			if _reeval_left <= 0.0 and not plan.is_empty():
				_reeval_left = REEVAL_SECONDS
				var alt := brain.should_switch(plan)
				if not alt.is_empty():
					_start(alt)
	if _dirty and state != State.WORKING and brain != null:
		_dirty = false
		_decide()
	super.step(delta)


## Exploration trains on time actually spent walking into new land, like any other
## skill's active-use time: every EXPLORE_SKILL_SECONDS of walking that revealed tiles
## counts as one use of that many seconds.
func _train_exploration(delta: float) -> void:
	_explore_seconds += delta
	var per_use := float(Skills.data().get("exploration_seconds_per_use", 15))
	if _explore_seconds < per_use:
		return
	if _tiles_for_skill > 0:
		skills.use("exploration", _explore_seconds, _rng)
		_stats_updated()
	_explore_seconds = 0.0
	_tiles_for_skill = 0


func _on_rest_finished() -> void:
	_decide()


func _decide() -> void:
	_start(brain.decide(plan))


func _start(p: Dictionary) -> void:
	plan = p
	_reeval_left = REEVAL_SECONDS
	var act: int = plan["act"]
	if act == Brain.Act.EXPLORE or act == Brain.Act.SEARCH_ORE or act == Brain.Act.SEARCH_TREES:
		# The travel heading drifts toward where we're going, plus a random wobble.
		var ang := Vector2(plan["dest"] - cell).angle()
		heading = lerp_angle(heading, ang, 0.5) + _rng.randf_range(-0.6, 0.6)
	if act == Brain.Act.BANK and bag.is_full() and not _bag_full_logged:
		_bag_full_logged = true
		say("bag_full", {"weight": int(bag.weight())})
	_trip_length = Vector2(plan["dest"] - cell).length()
	plan_changed.emit(plan)
	if cell == plan["dest"]:
		_begin_work()
	else:
		_travel()


func _travel() -> void:
	var dest: Vector2i = plan["dest"]
	var to := Vector2(dest - cell)
	if to.length() <= HOP_TILES:
		if walk_to(dest, path_search_margin):
			_set_activity(_travel_text())
			return
	# Long trip (or a blocked short one): try hop points at a few angles and lengths.
	for length in [HOP_TILES, HOP_TILES * 0.5]:
		for spread in [0.0, -0.4, 0.4, -0.8, 0.8, -1.2, 1.2]:
			var hop := _hop_point(to, float(length), float(spread))
			if hop != Vector2i(-99999, -99999) and Vector2(dest - hop).length() < to.length() \
					and walk_to(hop, path_search_margin + 6):
				_set_activity(_travel_text())
				return
	var act := int(plan.get("act", -1))
	if act == Brain.Act.BANK:
		# The bank must be reached eventually: wander a little to get unstuck, then retry.
		_choose_unstick_step()
		return
	# Can't get there: remember that for a while and think again.
	memory.blacklist(dest, clock)
	memory.blacklist(plan["node"], clock)
	if clock - _last_lost_log > LOST_LOG_COOLDOWN:
		_last_lost_log = clock
		say("lost")
	plan = {}
	rest(0.3)
	_set_activity("Rethinking…")


## A walkable cell `length` tiles toward the destination, turned by `spread` radians.
func _hop_point(to: Vector2, length: float, spread: float) -> Vector2i:
	var p := cell + Vector2i((to.normalized().rotated(spread) * length).round())
	for r in 4:
		for d: Vector2i in [Vector2i.ZERO, Vector2i(r, 0), Vector2i(-r, 0), Vector2i(0, r), Vector2i(0, -r)]:
			if _world.is_walkable(p + d) and not memory.is_blacklisted(p + d, clock):
				return p + d
	return Vector2i(-99999, -99999)


## Walks somewhere nearby at random (keeping the plan) to get around an obstacle.
func _choose_unstick_step() -> void:
	for _i in 12:
		var t := cell + Vector2i(_rng.randi_range(-12, 12), _rng.randi_range(-12, 12))
		if _world.is_walkable(t) and walk_to(t, path_search_margin):
			_set_activity("Finding a way around…")
			return
	rest(1.0)


func _on_arrived() -> void:
	if plan.is_empty():
		rest()
		return
	if cell == plan["dest"]:
		_begin_work()
	else:
		_travel()  # next hop


func _begin_work() -> void:
	var act := int(plan.get("act", -1))
	if act == Brain.Act.MINE or act == Brain.Act.CHOP:
		if not _world.resources.available(plan["node"], clock) or bag.is_full():
			memory.deplete(plan["node"], clock, _world.resources.regrow_in(plan["node"], clock))
			_finish_plan()
			return
		plan["units_at_start"] = _world.resources.units_left(plan["node"], clock)
		_session.clear()
		_session_swings = 0
		_swing_left = _swing_time(act)
		work(float(Gathering.data().get("session_cap_seconds", 45)), "swing", plan["node"])
		_set_activity(_work_text())
	elif float(plan.get("work", 0.0)) > 0.0:
		work(float(plan["work"]), String(plan.get("anim", "stance")), plan["node"])
		_set_activity(_work_text())
	else:
		_finish_plan()


func _swing_time(act: int) -> float:
	var skill := "mining" if act == Brain.Act.MINE else "lumberjacking"
	return Gathering.swing_seconds(skills.value(skill), story.bonus("gather_speed"))


## One swing at a rock or tree: take a unit, roll for a rare find, maybe gain skill.
func _swing() -> void:
	var act := int(plan["act"])
	var kind := "mining" if act == Brain.Act.MINE else "lumberjacking"
	var node: Vector2i = plan["node"]
	_swing_left = _swing_time(act)
	if not _world.resources.available(node, clock):
		_work_left = 0.0
		return
	var gen := _world.generator
	var danger := gen.biome_danger(gen.biome_at(node))
	_session_swings += 1
	# Most swings by an unskilled miner find nothing; they still learn from trying.
	if _rng.randf() >= Gathering.find_chance(kind, skills.value(kind)):
		skills.use(kind, _swing_time(act), _rng)
		_stats_updated()
		return
	_world.resources.take(node, clock)
	var result := Gathering.roll(kind, skills.value(kind), danger, rare_multiplier(), _rng)
	bag.add(result["id"])
	_session[result["id"]] = int(_session.get(result["id"], 0)) + 1
	stats["resources_gathered"] += 1
	stats["ore_mined" if kind == "mining" else "logs_chopped"] += 1
	if result["rare"]:
		stats["rare_finds"] += 1
		say("rare_find", {"item": Inventory.item_name(result["id"])})
	skills.use(kind, _swing_time(act), _rng)
	_stats_updated()
	if bag.is_full() or not _world.resources.available(node, clock):
		_work_left = 0.0  # stop this session; the brain decides what's next


func _on_work_finished() -> void:
	match int(plan.get("act", -1)):
		Brain.Act.MINE, Brain.Act.CHOP:
			var node: Vector2i = plan["node"]
			if not _world.resources.available(node, clock):
				memory.deplete(node, clock, _world.resources.regrow_in(node, clock))
			else:
				memory.deplete(node, clock, 0.0)  # counts as worked, still usable
			_log_session(int(plan["act"]))
		Brain.Act.REST:
			if fatigue_was_high():
				say("rest")
			fatigue = 0.0
		Brain.Act.TOWN:
			memory.last_town_visit = clock
			stats["town_visits"] += 1
			say("town_visit")
			_stats_updated()
		Brain.Act.BANK:
			var value := bag.value()
			var moved := bag.move_all_to(bank)
			_bag_full_logged = false
			stats["town_visits"] += 1  # a bank trip is a trip to town too
			memory.last_town_visit = clock
			if moved > 0:
				stats["deposits"] += 1
				say("deposit", {"count": moved, "value": value})
			_stats_updated()
	_finish_plan()


func fatigue_was_high() -> bool:
	return float(plan.get("score", 0.0)) >= 0.3 or fatigue > 0.5


func _log_session(act: int) -> void:
	# One line per ordinary resource gathered this session (rare finds were logged as they happened).
	var event := "mined" if act == Brain.Act.MINE else "chopped"
	if _session.is_empty() and _session_swings > 0:
		say("mined_nothing" if act == Brain.Act.MINE else "chopped_nothing", {"swings": _session_swings})
	_session_swings = 0
	for id: String in _session:
		var def := Inventory.item_def(id)
		var is_rare := false
		for k in ["mining", "lumberjacking"]:
			for t: Dictionary in (Gathering.data()[k] as Dictionary).get("rare", []):
				if t["id"] == id:
					is_rare = true
		if not is_rare:
			say(event, {"count": _session[id], "item": def["name"]})
	_session.clear()


func _finish_plan() -> void:
	plan = {}
	rest(_rng.randf_range(rest_time_min, rest_time_max))


# --- World events ---------------------------------------------------------------

func _on_cells_revealed(cells: Array[Vector2i]) -> void:
	memory.learn(_world, cells)
	if clock <= 0.0:
		return  # the home town, known from the start, doesn't count as exploring
	stats["tiles_explored"] += cells.size()
	_tiles_for_skill += cells.size()
	if int(stats["tiles_explored"]) >= _next_explore_log:
		say("explored", {"tiles": _thousands(_next_explore_log)})
		_next_explore_log += EXPLORE_LOG_EVERY
	_stats_updated()


func _on_cell_changed(c: Vector2i) -> void:
	_note_biome(c)


func _note_biome(c: Vector2i) -> void:
	var gen := _world.generator
	if gen.town.contains(c):
		return
	var b := gen.biome_at(c)
	if b == _last_biome:
		return
	_last_biome = b
	if not _biomes_seen.has(b):
		_biomes_seen[b] = true
		stats["biomes_visited"] = _biomes_seen.size()
		var biome_name: String = WorldGenerator.BIOME_NAMES[b]
		if WorldGenerator.RARE_BIOMES.has(b):
			stats["rare_biomes_visited"] = int(stats["rare_biomes_visited"]) + 1
			say("rare_biome", {"biome": biome_name})
		elif b != WorldGenerator.Biome.GRASSLAND:
			say("new_biome", {"biome": biome_name})
		_stats_updated()


func _on_skill_milestone(id: String, value: int) -> void:
	say("skill_up", {"skill": Skills.display_name(id), "value": "%d%%" % value})


func _on_act_completed(act: Dictionary) -> void:
	say("act_complete", {"act": act["name"], "reward": (act.get("reward", {}) as Dictionary).get("text", "")})
	_apply_bonuses()
	if not story.current().is_empty():
		say("act_start", {"act": story.current_name()})


func _stats_updated() -> void:
	stats["skill_total"] = skills.total()
	story.check(stats)
	stats_changed.emit()


## Re-applies personality and story bonuses to speed and bag size.
func _apply_bonuses() -> void:
	move_speed_tiles = _base_move_speed * personality.k("move_speed") * (1.0 + story.bonus("move_speed"))
	bag.capacity = _base_capacity * personality.k("carry") + story.bonus("carry")


static func _thousands(n: int) -> String:
	var s := str(n)
	var out := ""
	while s.length() > 3:
		out = "," + s.right(3) + out
		s = s.left(s.length() - 3)
	return s + out


func _travel_text() -> String:
	match int(plan.get("act", -1)):
		Brain.Act.EXPLORE: return "Exploring…"
		Brain.Act.SEARCH_ORE: return "Looking for ore…"
		Brain.Act.SEARCH_TREES: return "Looking for trees…"
		Brain.Act.MINE: return "Heading to a rock…"
		Brain.Act.CHOP: return "Heading to a tree…"
		Brain.Act.TOWN: return "Heading into town…"
		Brain.Act.BANK: return "Heading to the bank…"
	return "Walking…"


func _work_text() -> String:
	match int(plan.get("act", -1)):
		Brain.Act.MINE: return "Mining…"
		Brain.Act.CHOP: return "Chopping wood…"
		Brain.Act.REST: return "Resting…"
		Brain.Act.TOWN: return "Chatting in town…"
		Brain.Act.BANK: return "Banking…"
	return "Working…"


func _set_activity(text: String) -> void:
	if text != activity:
		activity = text
		activity_changed.emit(text)
