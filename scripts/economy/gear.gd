class_name Gear
extends RefCounted
## Equipment made of materials (data/gear.json). A gear id is "base:material", e.g.
## "longsword:iron_ore" (an Iron Longsword). The material scales the base's power and value.
## A third part holds extras: magic bonuses ("dmg=20;skill.mining=5") and, for crafted
## pieces, quality ("q=low" Crude, "q=high" Exceptional; standard has none).

const DATA_PATH := "res://data/gear.json"

static var _data: Dictionary = {}


static func data() -> Dictionary:
	if _data.is_empty():
		_data = GameData.load_json(DATA_PATH)
	return _data


const QUALITY := {
	"low": {"name": "Crude", "value": 0.6, "power": 0.9},
	"high": {"name": "Exceptional", "value": 1.8, "power": 1.15},
}


static func make(base: String, material: String, grade: String = "") -> String:
	if QUALITY.has(grade):
		return "%s:%s:q=%s" % [base, material, grade]
	return "%s:%s" % [base, material]


## "low", "high", or "" (standard) for a crafted piece.
static func quality(id: String) -> String:
	if id.get_slice_count(":") < 3:
		return ""
	for part in id.get_slice(":", 2).split(";", false):
		if part.begins_with("q="):
			return part.substr(2)
	return ""


## "Crude", "Exceptional" or "" for display.
static func quality_name(id: String) -> String:
	return String((QUALITY.get(quality(id), {}) as Dictionary).get("name", ""))


static func _q(id: String, key: String) -> float:
	return float((QUALITY.get(quality(id), {}) as Dictionary).get(key, 1.0))


static func is_gear(id: String) -> bool:
	return id.contains(":") and not id.begins_with("scroll_")


## {base, material, slot ("weapon"/"armor"), def, mat} for a gear id, or {} if not gear.
static func parse(id: String) -> Dictionary:
	if not is_gear(id):
		return {}
	var base := id.get_slice(":", 0)
	var material := id.get_slice(":", 1)
	var d := data()
	var slot := ""
	var def: Dictionary = {}
	if (d["weapons"] as Dictionary).has(base):
		slot = "weapon"
		def = d["weapons"][base]
	elif (d["armors"] as Dictionary).has(base):
		slot = "armor"
		def = d["armors"][base]
	elif (d.get("accessories", {}) as Dictionary).has(base):
		def = d["accessories"][base]
		slot = String(def.get("slot", ""))
	if slot == "":
		return {}
	var mat: Dictionary = (d["materials"] as Dictionary).get(material, {"name": material.capitalize(), "power": 1.0, "value": 1.0, "difficulty": 0})
	return {"base": base, "material": material, "slot": slot, "def": def, "mat": mat}


static func base_def(base: String) -> Dictionary:
	var d := data()
	return (d["weapons"] as Dictionary).get(base, (d["armors"] as Dictionary).get(base, (d.get("accessories", {}) as Dictionary).get(base, {})))


static func material_def(material: String) -> Dictionary:
	return (data()["materials"] as Dictionary).get(material, {})


static func name_of(id: String) -> String:
	var g := parse(id)
	if g.is_empty():
		return id
	var plain := "%s %s" % [g["mat"]["name"], g["def"]["name"]]
	if g["slot"] not in ["weapon", "armor"] and g["def"].get("family", "") in ["cloth", "leather"]:
		plain = String(g["def"]["name"])  # "Gloves", not "Leather Gloves of..."; keeps names short
	if quality_name(id) != "":
		plain = quality_name(id) + " " + plain
	return MagicItems.title(plain, props(id)) if is_magic(id) else plain


## Item definition in the shape Inventory uses: {id, name, weight, value, category}.
static func item_def(id: String) -> Dictionary:
	var g := parse(id)
	if g.is_empty():
		return {}
	return {
		"id": id, "name": name_of(id), "weight": float(g["def"].get("weight", 1)),
		"value": roundi((float(g["def"].get("value", 10)) * float(g["mat"].get("value", 1.0)) + Crafting.material_worth(String(g["base"]), String(g["material"])))
			* MagicItems.value_multiplier(props(id)) * _q(id, "value")),
		"category": "%s_gear" % String(g["def"].get("family", "metal")),
		"magic": is_magic(id),
	}


## Weapon damage range for a gear id (or a plain weapon base), scaled by material.
static func weapon_damage(id: String) -> Array:
	var g := parse(id)
	var base := id if g.is_empty() else String(g["base"])
	var dmg: Array = Combat.weapon(base).get("damage", [1, 4])
	var power := 1.0 if g.is_empty() else float(g["mat"].get("power", 1.0)) * _q(id, "power")
	power *= 1.0 + float(props(id).get("dmg", 0)) / 100.0
	return [float(dmg[0]) * power, float(dmg[1]) * power]


static func weapon_base(id: String) -> String:
	var g := parse(id)
	return id if g.is_empty() else String(g["base"])


static func armor_value(id: String) -> float:
	var g := parse(id)
	if g.is_empty() or g["slot"] == "weapon":
		return 0.0
	return float(g["def"].get("armor", 0)) * float(g["mat"].get("power", 1.0)) * _q(id, "power") + float(props(id).get("armor", 0))


## Sprite layer that shows this gear on the hero ("" for none).
static func layer(id: String) -> String:
	var g := parse(id)
	return "" if g.is_empty() else String(g["def"].get("layer", ""))


## True for magic gear: gear whose id carries bonuses (quality alone isn't magic).
static func is_magic(id: String) -> bool:
	return not props(id).is_empty()


## Bonuses of a magic item: {"dmg": 20, "skill.mining": 5, "str": 3...}; {} if plain.
static func props(id: String) -> Dictionary:
	var out := {}
	if id.get_slice_count(":") < 3:
		return out
	for part in id.get_slice(":", 2).split(";", false):
		var kv := part.split("=")
		if kv.size() == 2 and kv[0] != "q":
			out[kv[0]] = int(kv[1]) if kv[1].is_valid_int() else kv[1]
	return out
