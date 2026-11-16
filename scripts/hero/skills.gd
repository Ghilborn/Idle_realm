class_name Skills
extends RefCounted
## Use-based skills, measured in percent and capped at 100% (data/skills.json). Progress follows a schedule of active
## use time — e.g. Mining 0->20 in one day of actual mining, 100 after two weeks.
## Each use says how many seconds it took; the schedule's rate at the current skill gives
## the expected gain for that time, rolled as `gain_trials` chances of +0.01 each so the
## skill creeps up in hundredths.

## Emitted when a skill passes a multiple of `MILESTONE_STEP` (for the adventure log).
signal skill_milestone(id: String, value: int)
## Emitted on every gain (for on-screen "Your skill in ... has increased" messages).
signal skill_gained(id: String, amount: float, value: float)
## Every use (gain or not): stats lean on skills, so the hero rolls for stat gains.
signal skill_used(id: String, seconds: float)

const DATA_PATH := "res://data/skills.json"
const MILESTONE_STEP := 5
const SECONDS_PER_DAY := 86400.0

var values: Dictionary = {}  # id -> float
var quiet := false  # no on-screen gain messages (offline catch-up)
var bonuses: Dictionary = {}  # id -> points from equipped magic gear (not trained)
var mood_factor := 1.0  # a happy hero learns a little faster (set by Life)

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


## The highest a skill can go (100%).
static func cap() -> float:
	return float(data().get("max", 100.0))


## A skill value as shown to the player, e.g. "12.34%".
static func format(value: float) -> String:
	return ("%d%%" % roundi(value)) if is_equal_approx(value, roundf(value)) else "%.1f%%" % value  # whole steps now


## Points gained per second of active use at skill level `skill`, from the schedule.
static func rate_at(skill: float) -> float:
	if skill >= cap():
		return 0.0
	var sched: Array = data().get("schedule", [[0, 0], [100, 14]])
	for i in range(1, sched.size()):
		var a: Array = sched[i - 1]
		var b: Array = sched[i]
		if skill < float(b[0]):
			return (float(b[0]) - float(a[0])) / ((float(b[1]) - float(a[1])) * SECONDS_PER_DAY)
	# Past the last point: keep going at the last segment's pace, slowed down.
	var a: Array = sched[sched.size() - 2]
	var b: Array = sched[sched.size() - 1]
	var last := (float(b[0]) - float(a[0])) / ((float(b[1]) - float(a[1])) * SECONDS_PER_DAY)
	return last * float(data().get("past_last_factor", 0.5))


## Days of active use the schedule expects to go from `from` to `to` (for tests and UI).
static func expected_days(from: float, to: float) -> float:
	var seconds := 0.0
	var s := from
	var step := 0.05
	while s < to:
		var ds := minf(step, to - s)
		seconds += ds / rate_at(s)
		s += ds
	return seconds / SECONDS_PER_DAY


func _init() -> void:
	for s: Dictionary in defs():
		values[s["id"]] = start()


## Skill as used in play: trained value plus bonuses from magic gear.
func value(id: String) -> float:
	return float(values.get(id, 0.0)) + float(bonuses.get(id, 0.0))


## Trained value only (what rises with use and counts toward totals).
func base(id: String) -> float:
	return float(values.get(id, 0.0))


func total() -> float:
	var t := 0.0
	for id: String in values:
		t += float(values[id])
	return t


## Chance per roll that a use lasting `seconds` raises the skill by one step.
func gain_chance(id: String, seconds: float) -> float:
	var d := data()
	var expected := rate_at(base(id)) * seconds * mood_factor
	return clampf(expected / (float(d.get("gain_step", 0.01)) * int(d.get("gain_trials", 10))), 0.0, 1.0)


## One use of a skill that took `seconds` of active effort. Returns the points gained.
## Worn bonus to how fast skills rise (1 = normal; Hero sets it).
var gain_mult := 1.0


func use(id: String, seconds: float, rng: RandomNumberGenerator) -> float:
	if not values.has(id):
		return 0.0
	skill_used.emit(id, seconds)
	var chance := gain_chance(id, seconds)
	chance = minf(1.0, chance * gain_mult)  # a Ring of the Scholar
	var hits := 0
	for _i in int(data().get("gain_trials", 10)):
		if rng.randf() < chance:
			hits += 1
	if hits == 0:
		return 0.0
	var before := base(id)
	var after := minf(snappedf(before + float(data().get("gain_step", 0.01)) * hits, 0.01), cap())
	if after <= before:
		return 0.0
	values[id] = after
	if not quiet:
		skill_gained.emit(id, after - before, after)
	if floori(after / MILESTONE_STEP) > floori(before / MILESTONE_STEP):
		skill_milestone.emit(id, floori(after / MILESTONE_STEP) * MILESTONE_STEP)
	return after - before


## Where every skill starts (data "start", 20%).
static func start() -> float:
	return float(data().get("start", 0.0))
