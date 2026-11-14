class_name Hero
extends Walker
## The player's hero. Current behaviour is exploring: pick a reachable spot that would
## reveal the most unexplored land, walk there, rest briefly, repeat.
##
## Direction is random (a loose, drifting heading so the hero doesn't pace back and forth)
## unless the player sets the North/East/South/West priority sliders, which bias the
## hero toward those screen directions. Opposite directions cancel out.
## Milestone 3 adds the other priorities (gather, combat, build).

signal activity_changed(text: String)

## Screen directions as map-grid vectors (screen up = grid -x -y in this isometric layout).
const DIRECTION_VECTORS := {
	"n": Vector2(-1, -1), "e": Vector2(1, -1), "s": Vector2(1, 1), "w": Vector2(-1, 1),
}

var activity: String = ""
var wander_radius := 14
var wander_min_distance := 4
var path_search_margin := 10
var reveal_radius := 7  # how far the hero sees; the Exploration skill will raise this
var explore_radius := 18  # how far ahead the hero looks for new land
var explore_candidates := 16
## Explore direction priorities, 0-100 each, keyed "n", "e", "s", "w".
var direction_priorities := {"n": 0.0, "e": 0.0, "s": 0.0, "w": 0.0}

var _heading := 0.0  # radians on the map grid; drifts randomly while exploring


func setup(world: WorldMap, start_cell: Vector2i, cfg: Dictionary, rng_seed: int) -> void:
	move_speed_tiles = GameData.num(cfg, "move_speed_tiles", move_speed_tiles)
	wander_radius = int(cfg.get("wander_radius", wander_radius))
	wander_min_distance = int(cfg.get("wander_min_distance", wander_min_distance))
	rest_time_min = GameData.num(cfg, "rest_time_min", rest_time_min)
	rest_time_max = GameData.num(cfg, "rest_time_max", rest_time_max)
	path_search_margin = int(cfg.get("path_search_margin", path_search_margin))
	reveal_radius = int(cfg.get("reveal_radius", reveal_radius))
	explore_radius = int(cfg.get("explore_radius", explore_radius))
	explore_candidates = int(cfg.get("explore_candidates", explore_candidates))
	var dirs: Dictionary = cfg.get("explore_directions", {})
	for k: String in direction_priorities:
		direction_priorities[k] = float(dirs.get(k, 0.0))

	var look: Dictionary = cfg.get("appearance", {})
	var body: Array[String] = []
	for layer in look.get("body", ["clothes", "male_head1"]):
		body.append(String(layer))
	var frames := HeroSprites.build_cached(body, String(look.get("weapon", "")))
	setup_walker(world, start_cell, frames, rng_seed)
	_heading = _rng.randf_range(-PI, PI)
	_start_resting()


## Sets one direction priority (0-100).
func set_direction_priority(dir: String, value: float) -> void:
	if direction_priorities.has(dir):
		direction_priorities[dir] = clampf(value, 0.0, 100.0)


## The combined preferred direction on the map grid (zero vector = no preference).
## Length grows with slider strength: 0 (none) up to ~1 (one slider at 100).
func preferred_direction() -> Vector2:
	var pref := Vector2.ZERO
	for k: String in DIRECTION_VECTORS:
		pref += (DIRECTION_VECTORS[k] as Vector2).normalized() * (direction_priorities[k] / 100.0)
	return pref


func _on_rest_finished() -> void:
	if not _choose_explore_target():
		_choose_wander_target()


func _on_arrived() -> void:
	_start_resting()


## Picks the reachable spot that would reveal the most new land, biased toward the
## player's preferred direction if any. Returns false if nothing was reachable.
func _choose_explore_target() -> bool:
	var exploration := _world.exploration
	var pref := preferred_direction()
	var strength := minf(pref.length(), 1.0)
	var pref_angle := pref.angle()
	var candidates: Array[Dictionary] = []
	for i in explore_candidates:
		# With a preference, most candidates are aimed along it (tighter as it gets stronger).
		var ang: float
		if strength > 0.05 and i < explore_candidates * (0.4 + 0.5 * strength):
			ang = pref_angle + _rng.randf_range(-1.0, 1.0) * lerpf(1.4, 0.5, strength)
		else:
			ang = _heading + _rng.randf_range(-1.6, 1.6)
		var dist := _rng.randf_range(float(wander_min_distance), float(explore_radius))
		var target := cell + Vector2i(roundi(cos(ang) * dist), roundi(sin(ang) * dist))
		if target == cell or not _world.generator.is_walkable(target):
			continue
		var fresh := exploration.unexplored_near(target, reveal_radius, 2)
		var score := float(fresh) * 4.0 + _rng.randf() * 3.0
		score += cos(ang - _heading) * 1.5  # mild persistence so the hero doesn't zig-zag
		if strength > 0.05:
			score += cos(ang - pref_angle) * strength * 40.0
		candidates.append({"target": target, "score": score, "fresh": fresh, "angle": ang})
	candidates.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a["score"] > b["score"])

	for c in candidates.slice(0, 5):
		if not walk_to(c["target"], path_search_margin):
			continue
		# The heading drifts randomly; it turns harder when there's nothing new nearby.
		var turn := 0.5 if int(c["fresh"]) > 0 else 1.5
		_heading = lerp_angle(_heading, float(c["angle"]), 0.5) + _rng.randf_range(-turn, turn)
		_set_activity("Exploring…")
		return true
	_heading += _rng.randf_range(PI * 0.5, PI * 1.5)  # blocked: try another way next time
	return false


func _choose_wander_target() -> void:
	for _attempt in 20:
		var offset := Vector2i(
			_rng.randi_range(-wander_radius, wander_radius),
			_rng.randi_range(-wander_radius, wander_radius))
		if maxi(absi(offset.x), absi(offset.y)) < wander_min_distance:
			continue
		var target := cell + offset
		if _world.generator.is_walkable(target) and walk_to(target, path_search_margin):
			_set_activity("Wandering…")
			return
	# Nowhere reachable this time (e.g. boxed in); rest and try again.
	_start_resting()


func _start_resting() -> void:
	rest()
	_set_activity("Resting…")


func _set_activity(text: String) -> void:
	if text != activity:
		activity = text
		activity_changed.emit(text)
