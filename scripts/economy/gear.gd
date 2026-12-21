class_name Gear
extends RefCounted
## Equipment made of materials (data/gear.json). A gear id is "base:material", e.g.
## "sword:iron_ore" (an Iron Sword). The material scales the base's power and value.
## A third part holds extras: magic bonuses ("dmg=20;skill.mining=5") and, for crafted
## pieces, quality ("q=low" Crude, "q=high" Exceptional; standard has none).

const DATA_PATH := "res://data/gear.json"

## Legacy weapon and shield bases remapped to the canonical 13-item roster.
const LEGACY_BASES := {
	"shortsword": "sword",
	"longsword": "sword",
	"greatsword": "bardiche",
	"hatchet": "battle_axe",
	"staff": "quarterstaff",
	"greatstaff": "mage_staff",
	"shortbow": "bow",
	"longbow": "bow",
	"buckler": "shield",
	"kite_shield": "shield",
	"tower_shield": "shield",
}

static var _data: Dictionary = {}
static var _hues: Dictionary = {}
## Whose labels a name shows: gear.json gives most outfit pieces a female name ("name") and a male one
## ("name_m"). The Hero sets this when its build changes (there is one hero on screen).
static var view_female := false


static func migrate_id(id: String) -> String:
	if id == "":
		return id
	if is_gear(id):
		var base := id.get_slice(":", 0)
		if LEGACY_BASES.has(base):
			var rest := id.substr(base.length())
			return String(LEGACY_BASES[base]) + rest
		return id
	return String(LEGACY_BASES.get(id, id))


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


## A work tool (pickaxe, fishing rod, woodaxe, smith hammer; plain or a unique one).
static func is_work_tool(id: String) -> bool:
	var g := parse(id)
	return not g.is_empty() and String(g["def"].get("tool", "")) != ""


static func is_gear(id: String) -> bool:
	return id.contains(":") and not id.begins_with("scroll_")


## {base, material, slot ("weapon" = main hand, "chest", "legs", "feet"...), def, mat} for a gear id, or {} if not gear.
static func parse(id: String) -> Dictionary:
	var tools: Dictionary = data().get("tools", {})
	if tools.has(id):  # a plain pickaxe or fishing rod: main-hand gear with no material
		return {"base": id, "material": "", "slot": String(tools[id].get("slot", "weapon")), "def": tools[id], "mat": {"name": "", "power": 1.0, "value": 1.0, "difficulty": 0}}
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
		slot = "chest"
		def = d["armors"][base]
	elif (d.get("accessories", {}) as Dictionary).has(base):
		def = d["accessories"][base]
		slot = String(def.get("slot", ""))
	elif (d.get("outfit_pieces", {}) as Dictionary).has(base):  # cosmetic Meshy outfit pieces (HeroLook)
		def = d["outfit_pieces"][base]
		slot = String(def.get("slot", ""))
	elif base == "spellbook" and (d.get("spellbooks", {}) as Dictionary).has(material):
		def = (d["spellbooks"][material] as Dictionary).duplicate()
		def["slot"] = "offhand"
		def["family"] = "paper"
		def["weight"] = 2
		def["armor"] = 0.0
		def["layer"] = "spellbook"
		return {"base": base, "material": material, "slot": "offhand", "def": def, "mat": {"name": "", "power": 1.0, "value": 1.0, "difficulty": 0}}
	if slot == "":
		return {}
	var mat: Dictionary = (d["materials"] as Dictionary).get(material, {"name": material.capitalize(), "power": 1.0, "value": 1.0, "difficulty": 0})
	return {"base": base, "material": material, "slot": slot, "def": def, "mat": mat}


static func base_def(base: String) -> Dictionary:
	var d := data()
	for section: String in ["weapons", "armors", "accessories", "outfit_pieces"]:
		if (d.get(section, {}) as Dictionary).has(base):
			return d[section][base]
	return {}


## data/hue_palettes.json: the colour palettes a piece can take (gear.json "hues") and which sheet colour
## zone each slot tints (Hero.gear_tints).
static func hue_data() -> Dictionary:
	if _hues.is_empty():
		_hues = GameData.load_json("res://data/hue_palettes.json")
	return _hues


## The materials a piece (base id) can be made of for its colour: "ore" = every coloured metal, "none" or no
## "hues" = no choice ([]), else the named palette in hue_palettes.json.
static func hue_materials(base: String) -> Array:
	var hues := String(base_def(base).get("hues", ""))
	if hues == "" or hues == "none":
		return []
	var out: Array = []
	if hues == "ore":
		var mats: Dictionary = data()["materials"]
		for m: String in mats:
			var md: Variant = mats[m]
			if md is Dictionary and md.get("family", "") == "metal" and md.has("color"):
				out.append(m)
		return out
	return ((hue_data().get("palettes", {}) as Dictionary).get(hues, []) as Array).duplicate()


## The material a cosmetic outfit piece starts in: iron for "ore" pieces, leather for "leather" ones, else cloth
## (no tint of its own).
static func default_material(base: String) -> String:
	match String(base_def(base).get("hues", "")):
		"ore":
			return "iron_ore"
		"leather":
			return "leather"
	return "cloth"


static func material_def(material: String) -> Dictionary:
	return (data()["materials"] as Dictionary).get(material, {})


static func label_of(def: Dictionary, female: bool = view_female) -> String:
	if not female and def.has("name_m"):
		return String(def["name_m"])
	return String(def.get("name", ""))


static func name_of(id: String) -> String:
	var g := parse(id)
	if g.is_empty():
		return id
	var label := label_of(g["def"])
	var plain := "%s %s" % [g["mat"]["name"], label]
	if bool(g["def"].get("named", false)):
		plain = label  # a named weapon (Glacial Staff...)
	elif g["slot"] == "trinket" or (g["slot"] == "offhand" and not bool(g["def"].get("shield", false))):
		plain = label  # spellbooks, torches and trinkets go by their own names
	elif g["slot"] != "weapon" and g["def"].get("family", "") in ["cloth", "leather"]:
		plain = label  # "Gloves", not "Leather Gloves of..."; keeps names short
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


static func is_shield(id: String) -> bool:
	var g := parse(id)
	return not g.is_empty() and bool(g["def"].get("shield", false))


## How well a shield parries (1 = a kite shield); 0 for anything else.
static func parry_of(id: String) -> float:
	var g := parse(id)
	return float(g["def"].get("parry", 0.0)) if not g.is_empty() and bool(g["def"].get("shield", false)) else 0.0


static func is_two_handed(id: String) -> bool:
	return bool(Combat.weapon(weapon_base(id)).get("two_handed", false)) if id != "" else false


static func is_dual_wield(id: String) -> bool:
	var g := parse(id)
	return not g.is_empty() and bool(g["def"].get("dual_wield", false))


static func is_caster_weapon(id: String) -> bool:
	var g := parse(id)
	return not g.is_empty() and String(g["slot"]) == "weapon" and (g["def"] as Dictionary).has("spell")


## Sprite layer for an item worn in the off hand ("" for none).
static func offhand_layer(id: String) -> String:
	var g := parse(id)
	if g.is_empty():
		return ""
	if (g["def"] as Dictionary).has("offhand_layer"):
		return String(g["def"]["offhand_layer"])
	return String(g["def"].get("layer", ""))


static func is_quiver(id: String) -> bool:
	var g := parse(id)
	return not g.is_empty() and bool(g["def"].get("quiver", false))


## A quiver's bow bonuses {dmg (fraction), speed (fraction), range (tiles)}; zeros otherwise.
static func quiver_stats(id: String) -> Dictionary:
	var out := {"dmg": 0.0, "speed": 0.0, "range": 0}
	if not is_quiver(id):
		return out
	var b: Dictionary = parse(id)["def"].get("bow", {})
	var q := _q(id, "power")
	out["dmg"] = float(b.get("dmg", 0)) / 100.0 * q
	out["speed"] = float(b.get("speed", 0)) / 100.0 * q
	out["range"] = int(b.get("range", 0))
	return out


## "+10% bow damage, 15% faster shots, +1 range" for a quiver.
static func quiver_text(id: String) -> String:
	var s := quiver_stats(id)
	var parts: Array[String] = []
	if float(s["dmg"]) > 0.0:
		parts.append("+%d%% bow damage" % roundi(float(s["dmg"]) * 100.0))
	if float(s["speed"]) > 0.0:
		parts.append("%d%% faster shots" % roundi(float(s["speed"]) * 100.0))
	if int(s["range"]) > 0:
		parts.append("+%d range" % int(s["range"]))
	return ", ".join(parts)


## Does this weapon need a quiver in the off hand to be used (a bow)?
static func needs_quiver(weapon_id: String) -> bool:
	return weapon_id != "" and String(Combat.weapon(weapon_base(weapon_id)).get("needs", "")) == "quiver"


static func is_torch(id: String) -> bool:
	return id.begins_with("torch:")


static func is_trinket(id: String) -> bool:
	var g := parse(id)
	return not g.is_empty() and g["slot"] == "trinket"


## The light a piece of gear gives off as {radius, color}, or {} (torches, light trinkets).
static func light_of(id: String) -> Dictionary:
	var g := parse(id)
	if g.is_empty() or not (g["def"] as Dictionary).has("light"):
		return {}
	var l: Array = g["def"]["light"]
	return {"radius": float(l[0]), "color": Color(String(l[1]))}


static func is_spellbook(id: String) -> bool:
	return id.begins_with("spellbook:") and not parse(id).is_empty()


## A spellbook's bonuses as fractions: {cast (faster casting), mana (cheaper spells), dmg
## (harder-hitting spells)}; all zero for anything else (or nothing).
static func book_stats(id: String) -> Dictionary:
	var out := {"cast": 0.0, "mana": 0.0, "dmg": 0.0}
	if not is_spellbook(id):
		return out
	var def: Dictionary = parse(id)["def"]
	for k: String in out:
		out[k] = float(def.get(k, 0)) / 100.0
	return out


## Spell bonuses of any held piece as fractions {cast, mana, dmg}: a spellbook's, or a staff's or
## wand's (scaled by its wood). Zero for anything else.
static func spell_stats(id: String) -> Dictionary:
	if is_spellbook(id):
		return book_stats(id)
	var out := {"cast": 0.0, "mana": 0.0, "dmg": 0.0}
	var g := parse(id)
	if g.is_empty() or not (g["def"] as Dictionary).has("spell"):
		return out
	var sp: Dictionary = g["def"]["spell"]
	var power := float(g["mat"].get("power", 1.0)) * _q(id, "power")
	for k: String in out:
		out[k] = float(sp.get(k, 0)) / 100.0 * power
	return out


## "12% faster casting, 15% less mana, +8% spell damage" for a spellbook.
static func book_text(id: String) -> String:
	var s := spell_stats(id)
	var parts: Array[String] = []
	if s["cast"] > 0.0:
		parts.append("%d%% faster casting" % roundi(s["cast"] * 100.0))
	if s["mana"] > 0.0:
		parts.append("%d%% less mana" % roundi(s["mana"] * 100.0))
	if s["dmg"] > 0.0:
		parts.append("+%d%% spell damage" % roundi(s["dmg"] * 100.0))
	return ", ".join(parts)


## Every spellbook id of a tier (1 = common ... 4 = legendary).
static func spellbooks_of_tier(tier: int) -> Array[String]:
	var out: Array[String] = []
	var books: Dictionary = data().get("spellbooks", {})
	for b: String in books:
		if int(books[b].get("tier", 1)) == tier:
			out.append("spellbook:" + b)
	return out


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


## The hero layer stem that draws this piece (hero_{m,f}_<look>; see HeroLook), or "" when it
## is not drawn as a piece. A unique may override its base's look in data/magic.json.
static func look_of(id: String) -> String:
	var g := parse(id)
	if g.is_empty():
		return ""
	var n := _named_of(id)
	if n.has("look"):
		return String(n["look"])
	return String(g["def"].get("look", ""))


## Slots (and "hair") this piece hides while worn: a robe covers shirt, legs and waist. The
## covered pieces stay equipped and keep their stats; they are just not drawn.
static func covers_of(id: String) -> Array[String]:
	var out: Array[String] = []
	var g := parse(id)
	if g.is_empty():
		return out
	var n := _named_of(id)
	var list: Array = n["covers"] if n.has("covers") else g["def"].get("covers", [])
	for c in list:
		out.append(String(c))
	return out


## The Meshy piece stem that draws this worn piece on the given build (layer meshy_<f|m>_<stem>, e.g.
## "common_chest"; HeroLook), or "": gear.json "meshy", or "meshy_f" / "meshy_m" for one build. On a weapon
## or tool the stem of its layer meshy_[<f|m>_]<stem> (HeroLook.weapon_layer).
static func meshy_of(id: String, female: bool) -> String:
	var def := def_of(id)
	var own := "meshy_f" if female else "meshy_m"
	return String(def.get(own, def.get("meshy", "")))


## The definition of a gear id or a bare tool id ({} for neither).
static func def_of(id: String) -> Dictionary:
	var g := parse(id)
	return {} if g.is_empty() else g["def"]


## The weapon class a weapon or tool is held as ("1h", "pole", "bow", "shield", "book"; gear.json "class",
## handover 6.1); "" for no item. The hero's sheets may have a class's own animation <anim>_<class>.
static func weapon_class(id: String) -> String:
	if id == "":
		return ""
	return String(def_of(id).get("class", "1h"))


## The cosmetic outfit piece ids (gear.json outfit_pieces) of one outfit that have art for the build:
## {slot: "outfit_<outfit>_<slot>:cloth"}.
static func outfit_items(outfit: String, female: bool) -> Dictionary:
	var out := {}
	var sx := "f" if female else "m"
	var all: Dictionary = data().get("outfit_pieces", {})
	for base: String in all:
		var def: Dictionary = all[base]
		if String(def.get("outfit", "")) == outfit and String(def.get("sexes", "fm")).contains(sx):
			out[String(def["slot"])] = base + ":" + default_material(base)
	return out


static func _named_of(id: String) -> Dictionary:
	var u := String(props(id).get(MagicItems.NAME_KEY, ""))
	return MagicItems.named(u) if u != "" else {}


## True for magic gear: gear whose id carries bonuses (quality alone isn't magic).
static func is_magic(id: String) -> bool:
	return not props(id).is_empty()


## Bonuses of a magic item: {"dmg": 20, "skill.mining": 5, "str": 3...}; {} if plain.
## A unique item (one of a kind, by name: the player decides about it)?
static func is_unique(id: String) -> bool:
	return props(id).has(MagicItems.NAME_KEY)


## A magic item (ordinary gear with a small bonus or two)?
static func is_magic_tier(id: String) -> bool:
	return props(id).has(MagicItems.MAGIC_KEY)


static func props(id: String) -> Dictionary:
	var out := {}
	if id.get_slice_count(":") < 3:
		return out
	for part in id.get_slice(":", 2).split(";", false):
		var kv := part.split("=")
		if kv.size() == 2 and kv[0] != "q":
			out[kv[0]] = int(kv[1]) if kv[1].is_valid_int() else kv[1]
	return out
