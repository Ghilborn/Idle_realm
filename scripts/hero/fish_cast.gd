class_name FishCast
extends RefCounted
## One cast of the line as a small state machine, driven by step(delta) so tests and the
## presentation can read it deterministically:
##   waiting (2-8 s after the cast) -> nibble (a short tug) -> fighting (2-5 s) -> caught | escaped
## One cast gives one result. The result is decided when the fight ends (Fishing.roll_landed at
## the hero's skill); a caught cast then names its item (Fishing.pick).

enum Phase { WAITING, NIBBLE, FIGHTING, CAUGHT, ESCAPED }
const PHASE_NAMES: Array[String] = ["waiting", "nibble", "fighting", "caught", "escaped"]

var phase: Phase = Phase.WAITING
var wait_seconds := 0.0  # the rolled time from the cast to the nibble
var fight_seconds := 0.0  # the rolled length of the fight
var phase_left := 0.0  # seconds left in the current phase (0 once it is over)
var elapsed := 0.0  # seconds since the cast
var item_id := ""  # what was landed ("" until caught)
var kind := ""  # the water kind fished

var _skill := 0.0
var _rng: RandomNumberGenerator


## Casts the line into water of `water_kind`; `skill` is the hero's fishing value (gear included).
func _init(water_kind: String, skill: float, rng: RandomNumberGenerator) -> void:
	kind = water_kind
	_skill = skill
	_rng = rng
	wait_seconds = Fishing.roll_nibble(rng)
	phase_left = wait_seconds


func phase_name() -> String:
	return PHASE_NAMES[phase]


func is_done() -> bool:
	return phase == Phase.CAUGHT or phase == Phase.ESCAPED


## Seconds the fish has been fought (0 before the fight).
func fight_progress() -> float:
	return fight_seconds - phase_left if phase == Phase.FIGHTING else (fight_seconds if is_done() and fight_seconds > 0.0 else 0.0)


## Advances by `delta`; returns the events that happened, in order: "nibble", "hooked", "caught", "escaped".
func step(delta: float) -> Array[String]:
	var events: Array[String] = []
	var left := delta
	while left > 0.0 and not is_done():
		var used := minf(left, phase_left)
		phase_left -= used
		elapsed += used
		left -= used
		if phase_left > 0.0:
			break
		match phase:
			Phase.WAITING:
				phase = Phase.NIBBLE
				phase_left = Fishing.nibble_phase_seconds()
				events.append("nibble")
			Phase.NIBBLE:
				phase = Phase.FIGHTING
				fight_seconds = Fishing.roll_fight(_rng)
				phase_left = fight_seconds
				events.append("hooked")
			Phase.FIGHTING:
				if Fishing.roll_landed(_skill, _rng):
					phase = Phase.CAUGHT
					item_id = Fishing.pick(kind, _skill, _rng)
					events.append("caught")
				else:
					phase = Phase.ESCAPED
					events.append("escaped")
				phase_left = 0.0
	return events
