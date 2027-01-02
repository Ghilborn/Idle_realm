class_name DesertShell
extends RefCounted
## A finished house in the desert (S5-36, the owner on 2027-01-01: the look of 30 December outside, "the new baked version" for the rooms). Its rooms, its
## furniture, its lamps and their stored light stay as they are. Closed, a house of the kit stands on the same ground in clay or sandstone, with the same
## door, its flat or tiled roof, its dome and all that DesertShapes gives it; it goes when the finished house opens (SetLayer, KitHouse.shell).
## Only in the desert, and only for houses that have no look of their own for it. --desertshell=0 switches it off.

const SKIN := {0: 5, 1: 5, 8: 5}  # what still stands round the open rooms, the cut front and the foot, in clay (layers: GUIDE.md 5.2)
const WEARS := ["base", "stub", "front_wall"]

static var on := -1  # 0 or 1 once it is known; tests set it
static var _mats := {}


static func wanted() -> bool:
	if on < 0:
		on = int(not "--desertshell=0" in OS.get_cmdline_user_args())
	return on == 1 and SetCatalogue.in_towns()


## Made for green country: it has no walls of clay or sandstone to wear, and was not made for the desert either.
static func is_green(id: String) -> bool:
	var d := SetCatalogue.info(id)
	var skins: Dictionary = d.get("skins", {})
	return not d.is_empty() and not SetCatalogue.from_kit(id) and not "desert" in d.get("biomes", []) and not (skins.has("sandstone") or skins.has("adobe"))


static func wears(b: Dictionary) -> bool:
	return wanted() and b.has("set") and b.has("door") and is_green(String(b.set)) and DesertCity.is_house(b)


## The same building as a house of the kit.
static func coat(b: Dictionary) -> Dictionary:
	var out := b.duplicate()
	for k: String in ["set", "skin", "dress"]:
		out.erase(k)
	out["kit_house"] = true
	out["any_corner"] = true  # (finished houses have more outlines than those of the kit: a flat roof fits them all)
	for i in 9:  # as high as the house is: the kit's dice may add a storey that one never finds inside
		out["vseed"] = int(b.get("vseed", 0)) + 7919 * (i + 1)  # (BuildingKit remembers looks by this number: never that of the house without its coat)
		if int(BuildingKit.look(out).storeys) == maxi(1, int(b.get("box_stories", 1))):
			break
	return out


## What its parts wear that stay when it is open; null: what they always wear.
static func material(id: String, plan: String, swap: bool, part: String) -> ShaderMaterial:
	if not part in WEARS:
		return null
	var m := SetLibrary.material(id, plan, swap, part)
	if not _mats.has(m):
		var own := m.duplicate() as ShaderMaterial
		var drawn := PackedInt32Array(range(64))
		for layer: int in SKIN:
			drawn[layer] = SKIN[layer]
		own.set_shader_parameter("use_skin", true)
		own.set_shader_parameter("skin", drawn)
		own.set_shader_parameter("stone_hue", DesertCity.hue())
		own.set_shader_parameter("dressed", true)
		if _mats.size() > 48:
			_mats.clear()
		_mats[m] = own
	return _mats[m]
