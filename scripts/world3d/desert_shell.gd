class_name DesertShell
extends RefCounted
## A finished house in the desert (S5-36, the owner on 2027-01-01: the look of 30 December outside, "the new baked version" for the rooms). Its rooms, its
## furniture, its lamps and their stored light stay as they are. Closed, a house of the kit stands on the same ground in clay or sandstone, with the same
## door, its flat or tiled roof, its dome and all that DesertShapes gives it; it goes when the finished house opens (SetLayer, KitHouse.shell).
## Only in the desert, and only for houses that have no look of their own for it. --desertshell=0 switches it off.

const SKIN := {0: 5, 1: 5, 8: 5}  # what still stands round the open rooms, the cut front and the foot, in clay (layers: GUIDE.md 5.2)
const WEARS := ["base", "stub", "front_wall"]

const CLAY := 5  # layers: GUIDE.md 5.2
const SANDSTONE := 4
const TIMBER := [6, 8]  # logs and a timber frame: none shows outside (a clay tavern has none at all: tools/world3d/join_floors.gd) (the owner, 2027-01-02: "no beams")
const WALLS := [0, 1, 2]  # cream and ochre plaster, field stones
const ROOFS := {14: 15, 16: 15, 17: 15}  # slates, thatch and shingles over a shop window or a porch: clay tiles
const OUTER := ["base", "stub", "front_wall", "up_front"]  # what still stands round the open rooms: as the shell
const ROOMS := ["in_walls", "up_in_room"]  # clay walls (the owner on the trial of 2027-01-02); their boards, and all furniture, stay
const FLOORS := ["in_floor"]  # flagstones in the hue of sandstone; boards and marble stay
const TILED := ["roof_0", "roof_1"]  # a tavern in clay has no shell: its own slates

static var on := -1  # 0 or 1 once it is known; tests set it
static var rooms := -1  # the same for its rooms: --clayrooms=0 leaves them as they are in green country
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


## What a part wears there; null: what it always wears. `clay`: the shell is of clay, not of stone. A house with a `skin` (a tavern in clay) has no shell:
## its own walls stay, its slates become clay tiles and its grey foot takes the hue.
static func material(id: String, plan: String, swap: bool, part: String, clay := true, skin := "") -> ShaderMaterial:
	if rooms < 0:
		rooms = int(not "--clayrooms=0" in OS.get_cmdline_user_args())
	var room := part in ROOMS
	var worn := OUTER + ROOMS + FLOORS if skin == "" else OUTER + TILED + ["up_in_room"]
	if not part in (worn if rooms == 1 else WEARS if skin == "" else []):
		return null
	var m := SetLibrary.material(id, plan, swap, part, skin)
	var key := [m, room, clay, part in FLOORS]
	if not _mats.has(key):
		var own := m.duplicate() as ShaderMaterial
		var drawn := PackedInt32Array(range(64))
		if rooms == 0:
			for layer: int in SKIN:
				drawn[layer] = SKIN[layer]
		elif skin != "":
			if own.get_shader_parameter("skin") != null:
				drawn = (own.get_shader_parameter("skin") as PackedInt32Array).duplicate()
			if part in OUTER:
				for layer: int in TIMBER:
					drawn[layer] = CLAY
				own.set_shader_parameter("open_wall", 0.8)
		elif not part in FLOORS:
			for layer: int in WALLS if room else WALLS + TIMBER:
				drawn[layer] = CLAY if room or clay else SANDSTONE
		for layer: int in ROOFS if rooms == 1 else {}:
			drawn[layer] = ROOFS[layer]
		own.set_shader_parameter("use_skin", true)
		own.set_shader_parameter("skin", drawn)
		own.set_shader_parameter("stone_hue", DesertCity.hue())
		own.set_shader_parameter("dressed", true)
		if _mats.size() > 64:
			_mats.clear()
		_mats[key] = own
	return _mats[key]


## A house of clay without a shell: the taverns.
static func tiles(b: Dictionary) -> bool:
	return wanted() and b.has("set") and SetLibrary.wears(String(b.set), String(b.get("skin", ""))) and DesertCity.is_house(b)
