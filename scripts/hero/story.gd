class_name Story
extends RefCounted
## Story acts (data/acts.json): Progress Quest-style chapters of the hero's life.
## The current act completes when all its goals are met; its reward is added to
## `bonuses` for good and the next act begins.

signal act_completed(act: Dictionary)

const DATA_PATH := "res://data/acts.json"
const BONUS_KEYS := ["move_speed", "carry", "reveal_radius", "rare_chance", "gather_speed"]

var act_index := 0
var bonuses: Dictionary = {}

static var _data: Dictionary = {}


static func data() -> Dictionary:
	if _data.is_empty():
		_data = GameData.load_json(DATA_PATH)
	return _data


static func acts() -> Array:
	return data().get("acts", [])


func _init() -> void:
	for k: String in BONUS_KEYS:
		bonuses[k] = 0.0


func current() -> Dictionary:
	var list := acts()
	return list[act_index] if act_index < list.size() else {}


func current_name() -> String:
	var a := current()
	return String(a["name"]) if not a.is_empty() else String(data().get("epilogue", "Epilogue"))


func bonus(key: String) -> float:
	return float(bonuses.get(key, 0.0))


## Progress of each goal of the current act: [{label, value, target, fraction}].
func goal_progress(stats: Dictionary) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for g: Dictionary in current().get("goals", []):
		var v := float(stats.get(g["stat"], 0.0))
		var t := float(g["target"])
		out.append({"label": g["label"], "value": v, "target": t, "fraction": clampf(v / t, 0.0, 1.0)})
	return out


## Overall progress of the current act (average of its goals), 0..1.
func progress(stats: Dictionary) -> float:
	var goals := goal_progress(stats)
	if goals.is_empty():
		return 1.0
	var sum := 0.0
	for g in goals:
		sum += float(g["fraction"])
	return sum / goals.size()


## Completes acts whose goals are all met (possibly several at once). Returns how many.
func check(stats: Dictionary) -> int:
	var done := 0
	while not current().is_empty():
		var goals := goal_progress(stats)
		if goals.any(func(g: Dictionary) -> bool: return float(g["fraction"]) < 1.0):
			break
		var act := current()
		var reward: Dictionary = act.get("reward", {})
		for k: String in BONUS_KEYS:
			bonuses[k] = float(bonuses[k]) + float(reward.get(k, 0.0))
		act_index += 1
		done += 1
		act_completed.emit(act)
	return done
