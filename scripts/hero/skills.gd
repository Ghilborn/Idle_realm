class_name Skills
extends RefCounted
## Use-based, uncapped skills (data/skills.json). Each use rolls a chance to gain a
## tenth of a point; the chance shrinks as the skill grows, and shrinks further when
## the task is easy for the hero's level (so harder places and rarer finds train better).

## Emitted when a skill passes a multiple of `MILESTONE_STEP` (for the adventure log).
signal skill_milestone(id: String, value: int)

const DATA_PATH := "res://data/skills.json"
const MILESTONE_STEP := 5

var values: Dictionary = {}  # id -> float

static var _data: Dictionary = {}


static func data() -> Dictionary:
	if _data.is_empty():
		_data = GameData.load_json(DATA_PATH)
	return _data


static func defs() -> Array:
	return data().get("skills", [])


static func display_name(id: String) -> String:
	for s: Dictionary in defs():
		if s["id"] == id:
			return String(s["name"])
	return id.capitalize()


func _init() -> void:
	for s: Dictionary in defs():
		values[s["id"]] = 0.0


func value(id: String) -> float:
	return float(values.get(id, 0.0))


func total() -> float:
	var t := 0.0
	for id: String in values:
		t += float(values[id])
	return t


## Chance that one use of a skill at `difficulty` raises it.
func gain_chance(id: String, difficulty: float) -> float:
	var d := data()
	var s := value(id)
	var challenge := clampf(1.0 - (s - difficulty) / float(d.get("challenge_window", 40.0)),
		float(d.get("min_challenge", 0.08)), float(d.get("max_challenge", 1.4)))
	var chance := float(d.get("base_chance", 0.55)) / (1.0 + s / float(d.get("softening", 25.0))) * challenge
	if s >= float(d.get("mastery", 100.0)):
		chance *= float(d.get("past_mastery_factor", 0.3))
	return clampf(chance, 0.0, 1.0)


## One use of a skill. Makes `gain_trials` rolls and adds a hundredth of a point for each
## success, so skills creep up in 0.01 steps. Returns the points gained.
func use(id: String, difficulty: float, rng: RandomNumberGenerator) -> float:
	if not values.has(id):
		return 0.0
	var chance := gain_chance(id, difficulty)
	var hits := 0
	for _i in int(data().get("gain_trials", 1)):
		if rng.randf() < chance:
			hits += 1
	if hits == 0:
		return 0.0
	var before := value(id)
	var after := snappedf(before + float(data().get("gain_step", 0.01)) * hits, 0.01)
	values[id] = after
	if floori(after / MILESTONE_STEP) > floori(before / MILESTONE_STEP):
		skill_milestone.emit(id, floori(after / MILESTONE_STEP) * MILESTONE_STEP)
	return after - before
