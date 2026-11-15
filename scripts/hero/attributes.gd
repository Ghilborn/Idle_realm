class_name Attributes
extends RefCounted
## Strength, Dexterity and Intelligence (data/stats.json): limits, starting rules and
## how use raises them. The hero applies their effects (health, carrying, damage,
## stamina, attack speed, mana).

const DATA_PATH := "res://data/stats.json"
const KEYS: Array[String] = ["str", "dex", "int"]
const NAMES := {"str": "Strength", "dex": "Dexterity", "int": "Intelligence"}

static var _data: Dictionary = {}


static func data() -> Dictionary:
	if _data.is_empty():
		_data = GameData.load_json(DATA_PATH)
	return _data


static func defaults() -> Dictionary:
	var d: Dictionary = data().get("default", {"str": 20, "dex": 30, "int": 30})
	return {"str": int(d["str"]), "dex": int(d["dex"]), "int": int(d["int"])}


## Brings a starting spread into the rules: each stat within start_min..start_max and
## the total exactly start_total (excess or shortfall is spread over the others).
static func normalize_start(wanted: Dictionary) -> Dictionary:
	var d := data()
	var lo := int(d.get("start_min", 10))
	var hi := int(d.get("start_max", 60))
	var total := int(d.get("start_total", 80))
	var out := {}
	for k in KEYS:
		out[k] = clampi(int(wanted.get(k, total / 3)), lo, hi)
	var guard := 0
	while _sum(out) != total and guard < 500:
		guard += 1
		var diff := total - _sum(out)
		for k in KEYS:
			if diff > 0 and int(out[k]) < hi:
				out[k] = int(out[k]) + 1
				diff -= 1
			elif diff < 0 and int(out[k]) > lo:
				out[k] = int(out[k]) - 1
				diff += 1
			if diff == 0:
				break
	return out


static func _sum(s: Dictionary) -> int:
	return int(s.get("str", 0)) + int(s.get("dex", 0)) + int(s.get("int", 0))


## Which stats a skill leans on: {"str": 0.7, "dex": 0.3}.
static func shares(skill_id: String) -> Dictionary:
	return (data().get("skills", {}) as Dictionary).get(skill_id, {})


## Chance that `seconds` of using a skill raises a stat by one point.
static func gain_chance(stat_value: int, share: float, seconds: float, total: int) -> float:
	var d := data()
	if stat_value >= int(d.get("cap_each", 100)) or total >= int(d.get("cap_total", 225)):
		return 0.0
	return clampf(float(d.get("gain_rate", 0.000435)) * (1.2 - stat_value / 100.0) * share * seconds, 0.0, 1.0)
