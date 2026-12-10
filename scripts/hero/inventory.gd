class_name Inventory
extends RefCounted
## A bag (limited by weight in stones) or a bank vault (unlimited). Item definitions
## (name, weight, value) come from data/resources.json.

var items: Dictionary = {}  # id -> count

## Emitted when items go in (delta > 0) or out (delta < 0).
signal changed(id: String, delta: int)
var capacity := INF

static var _defs: Dictionary = {}


static func item_def(id: String) -> Dictionary:
	if _defs.is_empty():
		var d := Gathering.data()
		for kind in ["mining", "lumberjacking", "fishing", "foraging"]:
			var k: Dictionary = d.get(kind, {})
			for list in [k.get("base", []), k.get("rare", []), k.get("legacy", [])]:
				for it: Dictionary in list:
					_defs[it["id"]] = it
		for s: Dictionary in Spells.defs():  # spell scrolls: found on foes, read to learn the spell
			var sid := "spell_" + String(s["id"])
			_defs[sid] = {"id": sid, "name": "Spell Scroll: " + String(s["name"]), "weight": 0.2, "value": 40 + int(s.get("magery", 0)) * 4, "category": "spell_scroll"}
		for it: Dictionary in GameData.load_json("res://data/items.json").get("items", []):
			_defs[it["id"]] = it
	if id.begins_with("scroll_") and id.contains(":q="):  # a scroll of a given quality
		var base := item_def(id.get_slice(":", 0)).duplicate()
		var q: Dictionary = Gear.QUALITY.get(id.get_slice("=", 1), {})
		base["id"] = id
		base["name"] = "%s %s" % [q.get("name", ""), base["name"]]
		base["value"] = roundi(float(base["value"]) * float(q.get("value", 1.0)))
		return base
	if id.begins_with("dish_"):
		return Cooking.dish_def(id)  # a cooked dish: its buff is in the id
	if Gear.is_gear(id):
		return Gear.item_def(id)
	if id.begins_with("deed_") and Housing.is_deed(id):
		return Housing.item_def(id)
	return _defs.get(id, {"id": id, "name": id.capitalize(), "weight": 1, "value": 0})


## Shop category of an item: ore, ingot, wood, supplies, or <family>_gear.
static func category(id: String) -> String:
	var def := item_def(id)
	if def.has("category"):
		return String(def["category"])
	var mat := Gear.material_def(id)
	if not mat.is_empty():
		return "ore" if mat["family"] == "metal" else ("wood" if mat["family"] == "wood" else "supplies")
	return "supplies"


static func item_name(id: String) -> String:
	return String(item_def(id)["name"])


func _init(cap: float = INF) -> void:
	capacity = cap


func add(id: String, count: int = 1) -> void:
	items[id] = int(items.get(id, 0)) + count
	if count != 0:
		changed.emit(id, count)


## Removes up to `n` of an item; returns how many were removed.
func remove(id: String, n: int = 1) -> int:
	var have := int(items.get(id, 0))
	var taken := mini(have, n)
	if have - taken <= 0:
		items.erase(id)
	else:
		items[id] = have - taken
	if taken > 0:
		changed.emit(id, -taken)
	return taken


func has(id: String) -> bool:
	return int(items.get(id, 0)) > 0


func count() -> int:
	var n := 0
	for id: String in items:
		n += int(items[id])
	return n


func weight() -> float:
	var w := 0.0
	for id: String in items:
		w += float(item_def(id)["weight"]) * int(items[id])
	return w


func value() -> int:
	var v := 0
	for id: String in items:
		v += int(item_def(id)["value"]) * int(items[id])
	return v


## True if another unit of the heaviest common resource wouldn't fit.
func is_full() -> bool:
	return weight() + 4.0 > capacity


func fill_fraction() -> float:
	return 0.0 if capacity == INF else clampf(weight() / capacity, 0.0, 1.0)


## Moves everything into `other`; returns how many items moved.
func move_all_to(other: Inventory) -> int:
	var n := count()
	for id: String in items:
		other.add(id, int(items[id]))
	items.clear()
	return n


## Items sorted by total value, most valuable first: [{id, name, count, value}].
func listing() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for id: String in items:
		var def := item_def(id)
		out.append({"id": id, "name": def["name"], "count": int(items[id]), "value": int(def["value"]) * int(items[id])})
	out.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a["value"] > b["value"])
	return out
