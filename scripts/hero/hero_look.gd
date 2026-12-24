class_name HeroLook
extends RefCounted
## The hero's choices of look (data/looks.json "hero"): hair styles and outfits offered at character creation, and the
## pieces of an outfit put on. The figure itself is drawn live by Hero3DSprite.


static func hero_data() -> Dictionary:
	return PeopleLook.data().get("hero", {})


## The hair styles offered for the hero ([{id, name}], the default first).
static func styles(female: bool) -> Array:
	return (hero_data()["hair_styles"] as Dictionary)["f" if female else "m"]


## The style id of `style` for the build (its default when "" or unknown).
static func style_id(female: bool, style: String) -> String:
	var all := styles(female)
	for s: Dictionary in all:
		if String(s["id"]) == style:
			return style
	return String((all[0] as Dictionary)["id"])


## The outfits offered at character creation that have art for the build (data/looks.json hero outfits, the
## default first): [{id, name}].
static func outfits(female: bool) -> Array:
	var out: Array = []
	var names: Dictionary = hero_data().get("outfit_names", {})
	for o: String in hero_data().get("outfits", []):
		if _has_art(Gear.outfit_items(o, female), female):
			out.append({"id": o, "name": String(names.get(o, o.capitalize()))})
	return out


## True when a piece of `items` ({slot: gear id}) has its installed 3D art for the build (some outfits exist for one sex only).
static func _has_art(items: Dictionary, female: bool) -> bool:
	for slot: String in items:
		var stem := Gear.meshy_of(String(items[slot]), female)
		if stem != "" and ResourceLoader.exists("res://assets/hero3d/outfits/%s_%s.glb" % ["f" if female else "m", stem.substr(0, stem.rfind("_"))]):
			return true
	return false


## `equipment` with an outfit's cosmetic pieces put on (character creation): each piece goes in its slot,
## replacing what is there, except body armour in the chest slot (a class's armour stays on) and the trinket
## slot (kept for light trinkets). Other slots keep what they hold.
static func dress(equipment: Dictionary, outfit: String, female: bool) -> Dictionary:
	var out := equipment.duplicate()
	var pieces := Gear.outfit_items(outfit, female)
	for slot: String in pieces:
		if slot == "trinket":
			continue
		var worn := String(out.get(slot, ""))
		if slot == "chest" and Gear.armor_value(worn) > 0.0:  # (a class's body armour stays on)
			continue
		out[slot] = pieces[slot]
	return out
