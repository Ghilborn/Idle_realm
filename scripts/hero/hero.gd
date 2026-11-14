class_name Hero
extends Walker
## The player's hero. Has a rolled Personality, a Memory of what they've seen, and a
## Brain that picks the next plan. The Hero carries plans out:
##   travel (in hops of HOP_TILES for long trips) -> work on arrival -> short pause -> decide again
## While walking, the Brain re-checks every REEVAL_SECONDS and may switch plans.

signal activity_changed(text: String)
signal plan_changed(plan: Dictionary)

const HOP_TILES := 30.0
const REEVAL_SECONDS := 4.0
const NODE_RECOVERY_SECONDS := 240.0  # placeholder until real resource nodes (milestone 4)

## Screen directions as map-grid vectors (screen up = grid -x -y in this isometric layout).
const DIRECTION_VECTORS := {
	"n": Vector2(-1, -1), "e": Vector2(1, -1), "s": Vector2(1, 1), "w": Vector2(-1, 1),
}

var hero_name := "Hero"
var activity: String = ""
var personality: Personality
var memory := HeroMemory.new()
var brain: Brain
var plan: Dictionary = {}
var clock := 0.0  # seconds of game time this hero has lived
var fatigue := 0.0  # 0 = fresh, 1 = exhausted (must rest)
var heading := 0.0  # radians on the map grid; drifts randomly while exploring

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

var _reeval_left := REEVAL_SECONDS
var _dirty := false
var _trip_length := 0.0


func setup(world_map: WorldMap, start_cell: Vector2i, cfg: Dictionary, rng_seed: int, forced: Personality = null) -> void:
	_rng.seed = rng_seed
	personality = forced if forced != null else Personality.roll(_rng)
	brain = Brain.new(self)
	var names: Array = cfg.get("names", ["Hero"])
	hero_name = String(names[_rng.randi_range(0, names.size() - 1)])

	move_speed_tiles = GameData.num(cfg, "move_speed_tiles", move_speed_tiles) * personality.k("move_speed")
	rest_time_min = GameData.num(cfg, "rest_time_min", rest_time_min)
	rest_time_max = GameData.num(cfg, "rest_time_max", rest_time_max)
	wander_min_distance = int(cfg.get("wander_min_distance", wander_min_distance))
	path_search_margin = int(cfg.get("path_search_margin", path_search_margin))
	base_reveal_radius = int(cfg.get("reveal_radius", base_reveal_radius))
	explore_radius = GameData.num(cfg, "explore_radius", explore_radius)
	explore_candidates = int(cfg.get("explore_candidates", explore_candidates))
	fatigue_work_seconds = GameData.num(cfg, "fatigue_work_seconds", fatigue_work_seconds)
	fatigue_walk_seconds = GameData.num(cfg, "fatigue_walk_seconds", fatigue_walk_seconds)
	var pri: Dictionary = cfg.get("priorities", {})
	for k: String in priorities:
		priorities[k] = float(pri.get(k, priorities[k]))
	var dirs: Dictionary = cfg.get("explore_directions", {})
	for k: String in direction_priorities:
		direction_priorities[k] = float(dirs.get(k, 0.0))

	var look: Dictionary = cfg.get("appearance", {})
	var body: Array[String] = []
	for layer in look.get("body", ["clothes", "male_head1"]):
		body.append(String(layer))
	setup_walker(world_map, start_cell, HeroSprites.build_cached(body, String(look.get("weapon", ""))), rng_seed)
	world_map.cells_revealed.connect(func(cells: Array[Vector2i]) -> void: memory.learn(world_map, cells))
	memory.last_town_visit = 0.0
	heading = _rng.randf_range(-PI, PI)
	rest(0.5)
	_set_activity("Resting…")


# --- Accessors used by the Brain ----------------------------------------------

func world() -> WorldMap:
	return _world


func rng() -> RandomNumberGenerator:
	return _rng


func reveal_radius() -> int:
	return maxi(2, base_reveal_radius + roundi(personality.k("reveal_radius")))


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
## working = time spent, travelling = distance covered, pausing = 0.
func task_progress() -> float:
	if state == State.WORKING:
		return clampf(1.0 - _work_left / _work_total, 0.0, 1.0)
	if state == State.WALKING and not plan.is_empty() and _trip_length > 0.0:
		var left := Vector2(plan["dest"] - cell).length()
		return clampf(1.0 - left / _trip_length, 0.0, 1.0)
	return 0.0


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
			if plan.get("act", -1) == Brain.Act.REST:
				fatigue = maxf(0.0, fatigue - delta / 20.0)
			else:
				fatigue = minf(1.0, fatigue + delta * need / fatigue_work_seconds)
		State.WALKING:
			fatigue = minf(1.0, fatigue + delta * need / fatigue_walk_seconds)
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
	_trip_length = Vector2(plan["dest"] - cell).length()
	plan_changed.emit(plan)
	if cell == plan["dest"]:
		_begin_work()
	else:
		_travel()


func _travel() -> void:
	var dest: Vector2i = plan["dest"]
	var to := Vector2(dest - cell)
	var goal := dest
	if to.length() > HOP_TILES:
		goal = _hop_point(to)
	if goal != Vector2i(-99999, -99999) and walk_to(goal, path_search_margin):
		_set_activity(_travel_text())
		return
	# Can't get there: remember that for a while and think again.
	memory.blacklist(dest, clock)
	memory.blacklist(plan["node"], clock)
	plan = {}
	rest(0.3)
	_set_activity("Rethinking…")


## A reachable walkable cell about HOP_TILES toward the destination.
func _hop_point(to: Vector2) -> Vector2i:
	var dir := to.normalized()
	for tries in 6:
		var spread := (tries - 2.5) * 0.25
		var p := cell + Vector2i((dir.rotated(spread) * HOP_TILES).round())
		for r in 4:
			for d: Vector2i in [Vector2i.ZERO, Vector2i(r, 0), Vector2i(-r, 0), Vector2i(0, r), Vector2i(0, -r)]:
				if _world.is_walkable(p + d) and not memory.is_blacklisted(p + d, clock):
					return p + d
	return Vector2i(-99999, -99999)


func _on_arrived() -> void:
	if plan.is_empty():
		rest()
		return
	if cell == plan["dest"]:
		_begin_work()
	else:
		_travel()  # next hop


func _begin_work() -> void:
	if float(plan.get("work", 0.0)) > 0.0:
		work(float(plan["work"]), String(plan.get("anim", "stance")), plan["node"])
		_set_activity(_work_text())
	else:
		_finish_plan()


func _on_work_finished() -> void:
	match int(plan.get("act", -1)):
		Brain.Act.MINE, Brain.Act.CHOP:
			memory.deplete(plan["node"], clock, NODE_RECOVERY_SECONDS)
		Brain.Act.REST:
			fatigue = 0.0
		Brain.Act.TOWN:
			memory.last_town_visit = clock
	_finish_plan()


func _finish_plan() -> void:
	plan = {}
	rest(_rng.randf_range(rest_time_min, rest_time_max))


func _travel_text() -> String:
	match int(plan.get("act", -1)):
		Brain.Act.EXPLORE: return "Exploring…"
		Brain.Act.SEARCH_ORE: return "Looking for ore…"
		Brain.Act.SEARCH_TREES: return "Looking for trees…"
		Brain.Act.MINE: return "Heading to a rock…"
		Brain.Act.CHOP: return "Heading to a tree…"
		Brain.Act.TOWN: return "Heading into town…"
	return "Walking…"


func _work_text() -> String:
	match int(plan.get("act", -1)):
		Brain.Act.MINE: return "Mining…"
		Brain.Act.CHOP: return "Chopping wood…"
		Brain.Act.REST: return "Resting…"
		Brain.Act.TOWN: return "Chatting in town…"
	return "Working…"


func _set_activity(text: String) -> void:
	if text != activity:
		activity = text
		activity_changed.emit(text)
