class_name Personality
extends RefCounted
## A hero's personality: a handful of traits rolled from data/traits.json, combined into
## a set of named "knobs" the Brain reads (risk tolerance, activity biases, randomness...).
##
## Traits whose systems aren't built yet (active_from > CURRENT_MILESTONE) are rolled and
## shown, but don't change any knob until their milestone arrives.

## Bump this as milestones land, so traits for newly built systems start to matter.
const CURRENT_MILESTONE := 10
const DATA_PATH := "res://data/traits.json"

## Rolled traits: {id, name, category, rarity, text, intensity, scale, active}
var traits: Array[Dictionary] = []
var knobs: Dictionary = {}

static var _data: Dictionary = {}
static var _by_id: Dictionary = {}


static func data() -> Dictionary:
	if _data.is_empty():
		_data = GameData.load_json(DATA_PATH)
		for t: Dictionary in _data.get("traits", []):
			_by_id[t["id"]] = t
	return _data


static func trait_def(id: String) -> Dictionary:
	data()
	return _by_id.get(id, {})


## Rolls a new random personality.
static func roll(rng: RandomNumberGenerator) -> Personality:
	var d := data()
	var count := int(d.get("traits_per_hero", 6))
	var max_per_cat := int(d.get("max_per_category", 2))
	var rarity_w: Dictionary = d.get("rarity_weights", {})
	var pool: Array = (d.get("traits", []) as Array).duplicate()
	var chosen: Array[Dictionary] = []
	var per_cat := {}
	while chosen.size() < count and not pool.is_empty():
		# Weighted pick by rarity.
		var total := 0.0
		for t: Dictionary in pool:
			total += float(rarity_w.get(t["rarity"], 1))
		var x := rng.randf() * total
		var pick: Dictionary = pool[pool.size() - 1]
		for t: Dictionary in pool:
			x -= float(rarity_w.get(t["rarity"], 1))
			if x < 0.0:
				pick = t
				break
		pool.erase(pick)
		if int(per_cat.get(pick["category"], 0)) >= max_per_cat:
			continue
		if _conflicts_with(pick, chosen):
			continue
		per_cat[pick["category"]] = int(per_cat.get(pick["category"], 0)) + 1
		chosen.append(pick)

	var p := Personality.new()
	for t in chosen:
		var level := _roll_intensity(rng, d.get("intensities", []))
		p.traits.append(_entry(t, level))
	p._apply()
	return p


## A personality with exactly these traits (for tests and debugging).
static func from_ids(ids: Array, intensity_label: String = "marked") -> Personality:
	var d := data()
	var level: Dictionary = {"label": "marked", "scale": 1.0}
	for l: Dictionary in d.get("intensities", []):
		if l["label"] == intensity_label:
			level = l
	var p := Personality.new()
	for id: String in ids:
		var t := trait_def(id)
		if t.is_empty():
			push_error("Personality: unknown trait %s" % id)
			continue
		p.traits.append(_entry(t, level))
	p._apply()
	return p


static func _conflicts_with(t: Dictionary, chosen: Array[Dictionary]) -> bool:
	for c in chosen:
		if (t.get("conflicts", []) as Array).has(c["id"]) or (c.get("conflicts", []) as Array).has(t["id"]):
			return true
	return false


static func _roll_intensity(rng: RandomNumberGenerator, levels: Array) -> Dictionary:
	if levels.is_empty():
		return {"label": "marked", "scale": 1.0}
	var total := 0.0
	for l: Dictionary in levels:
		total += float(l.get("weight", 1))
	var x := rng.randf() * total
	for l: Dictionary in levels:
		x -= float(l.get("weight", 1))
		if x < 0.0:
			return l
	return levels[levels.size() - 1]


static func _entry(t: Dictionary, level: Dictionary) -> Dictionary:
	return {
		"id": t["id"], "name": t["name"], "category": t["category"], "rarity": t["rarity"],
		"text": t["text"], "intensity": level["label"], "scale": float(level["scale"]),
		"active": int(t.get("active_from", 1)) <= CURRENT_MILESTONE,
	}


## Combines the active traits into knob values, clamped to each knob's range.
func _apply() -> void:
	var defs: Dictionary = data().get("knobs", {})
	knobs.clear()
	for k: String in defs:
		if k.begins_with("_"):
			continue
		knobs[k] = float(defs[k]["default"])
	for entry in traits:
		if not entry["active"]:
			continue
		var t := trait_def(entry["id"])
		var s: float = entry["scale"]
		var adds: Dictionary = t.get("add", {})
		for k: String in adds:
			knobs[k] = float(knobs.get(k, 0.0)) + float(adds[k]) * s
		var muls: Dictionary = t.get("mul", {})
		for k: String in muls:
			knobs[k] = float(knobs.get(k, 1.0)) * (1.0 + (float(muls[k]) - 1.0) * s)
	for k: String in knobs:
		if defs.has(k):
			knobs[k] = clampf(knobs[k], float(defs[k]["min"]), float(defs[k]["max"]))


## Value of a knob (see data/traits.json "knobs").
func k(knob: String) -> float:
	return float(knobs.get(knob, 0.0))


func bias(activity: String) -> float:
	return float(knobs.get("bias." + activity, 1.0))


func biome_pref(biome: int) -> float:
	return float(knobs.get("biome." + String(WorldGenerator.BIOME_KEYS[biome]), 1.0))


func has_trait(id: String) -> bool:
	for t in traits:
		if t["id"] == id:
			return true
	return false


## Names of active traits that touch any of the given knobs (for "Why" explanations).
func traits_affecting(knob_names: Array) -> Array[String]:
	var out: Array[String] = []
	for entry in traits:
		if not entry["active"]:
			continue
		var t := trait_def(entry["id"])
		for k: String in knob_names:
			if (t.get("add", {}) as Dictionary).has(k) or (t.get("mul", {}) as Dictionary).has(k):
				out.append(String(entry["name"]))
				break
	return out
