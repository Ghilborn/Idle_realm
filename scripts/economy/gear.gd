class_name Gear
extends RefCounted
## Equipment made of materials (data/gear.json). A gear id is "base:material", e.g.
## "longsword:iron_ore" (an Iron Longsword). The material scales the base's power and value.

const DATA_PATH := "res://data/gear.json"

static var _data: Dictionary = {}


static func data() -> Dictionary:
	if _data.is_empty():
		_data = GameData.load_json(DATA_PATH)
	return _data


static func make(base: String, material: String) -> String:
	return "%s:%s" % [base, material]


static func is_gear(id: String) -> bool:
	return id.contains(":")


## {base, material, slot ("weapon"/"armor"), def, mat} for a gear id, or {} if not gear.
static func parse(id: String) -> Dictionary:
	if not is_gear(id):
		return {}
	var base := id.get_slice(":", 0)
	var material := id.get_slice(":", 1)
	var d := data()
	var slot := "weapon" if (d["weapons"] as Dictionary).has(base) else ("armor" if (d["armors"] as Dictionary).has(base) else "")
	if slot == "":
		return {}
	var def: Dictionary = d["weapons" if slot == "weapon" else "armors"][base]
	var mat: Dictionary = (d["materials"] as Dictionary).get(material, {"name": material.capitalize(), "power": 1.0, "value": 1.0, "difficulty": 0})
	return {"base": base, "material": material, "slot": slot, "def": def, "mat": mat}


static func base_def(base: String) -> Dictionary:
	var d := data()
	return (d["weapons"] as Dictionary).get(base, (d["armors"] as Dictionary).get(base, {}))


static func material_def(material: String) -> Dictionary:
	return (data()["materials"] as Dictionary).get(material, {})


static func name_of(id: String) -> String:
	var g := parse(id)
	if g.is_empty():
		return id
	return "%s %s" % [g["mat"]["name"], g["def"]["name"]]


## Item definition in the shape Inventory uses: {id, name, weight, value, category}.
static func item_def(id: String) -> Dictionary:
	var g := parse(id)
	if g.is_empty():
		return {}
	return {
		"id": id, "name": name_of(id), "weight": float(g["def"].get("weight", 1)),
		"value": roundi(float(g["def"].get("value", 10)) * float(g["mat"].get("value", 1.0))),
		"category": "%s_gear" % String(g["def"].get("family", "metal")),
	}


## Weapon damage range for a gear id (or a plain weapon base), scaled by material.
static func weapon_damage(id: String) -> Array:
	var g := parse(id)
	var base := id if g.is_empty() else String(g["base"])
	var dmg: Array = Combat.weapon(base).get("damage", [1, 4])
	var power := 1.0 if g.is_empty() else float(g["mat"].get("power", 1.0))
	return [float(dmg[0]) * power, float(dmg[1]) * power]


static func weapon_base(id: String) -> String:
	var g := parse(id)
	return id if g.is_empty() else String(g["base"])


static func armor_value(id: String) -> float:
	var g := parse(id)
	if g.is_empty() or g["slot"] != "armor":
		return 0.0
	return float(g["def"].get("armor", 0)) * float(g["mat"].get("power", 1.0))


## Sprite layer that shows this gear on the hero ("" for none).
static func layer(id: String) -> String:
	var g := parse(id)
	return "" if g.is_empty() else String(g["def"].get("layer", ""))
