class_name Specials
extends RefCounted
## Weapon special attacks (data/specials.json): which are unlocked at a skill level, and which
## one to use against the foes in reach.

const PATH := "res://data/specials.json"

static var _data: Dictionary = {}


static func data() -> Dictionary:
	if _data.is_empty():
		_data = GameData.load_json(PATH)
	return _data


## The specials of a weapon skill that a hero with `skill` percent has unlocked.
static func unlocked(skill_id: String, skill: float) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for m: Dictionary in (data()["skills"] as Dictionary).get(skill_id, []):
		if skill >= float(m["at"]):
			out.append(m)
	return out


static func move(id: String) -> Dictionary:
	for sid: String in data()["skills"]:
		for m: Dictionary in data()["skills"][sid]:
			if m["id"] == id:
				return m
	return {}


## Rough value of a move against `foes` in its reach: damage dealt (in normal blows) plus a
## little for each second of stun or disarm, per foe, and of the hero braced (guard).
static func score(m: Dictionary, foes_by_radius: Dictionary) -> float:
	var n := float(foes_by_radius.get(int(m.get("aoe", 0)), 1)) if int(m.get("aoe", 0)) > 0 else 1.0
	return float(m.get("mult", 1.0)) * float(m.get("hits", 1)) * n + float(m.get("stun", 0.0)) * 0.25 * n \
		+ float(m.get("disarm", 0.0)) * 0.15 * n + float(m.get("guard", 0.0)) * 0.15


## The best special to use now. `stamina_left` is the fraction of stamina the hero has;
## `foes_by_radius` how many foes (the target included) stand within 1 and within 2 tiles, as {1: n, 2: n}; `target_hp` and
## `normal_hit` (average damage of an ordinary blow) stop specials being wasted on foes about
## to die. {} when none is worth it.
static func choose(skill_id: String, skill: float, stamina_left: float, foes_by_radius: Dictionary, target_hp: float, normal_hit: float) -> Dictionary:
	if target_hp <= normal_hit * 1.2:
		return {}
	var best: Dictionary = {}
	var best_score := 0.0
	var floor_left := float(data().get("min_stamina_left", 0.1))
	for m in unlocked(skill_id, skill):
		if stamina_left - float(m["stamina"]) < floor_left:
			continue
		var s := score(m, foes_by_radius)
		if s > best_score:
			best_score = s
			best = m
	return best
