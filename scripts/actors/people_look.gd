class_name PeopleLook
extends RefCounted
## How people look (data/looks.json): the hair and skin colours offered at character creation, and the townsfolk's
## outfits. A townsperson is one sprite sheet, made from the hero's installed 3D outfits by tools/bake_townsfolk.gd
## (hair, hat and what they hold are in it); hair and skin get their own colours from the tint shader.
##
## A townsperson's look: {"outfit": layer, "female": bool, "tints": {"hair": html colour, "skin": html colour}}.

const DATA := "res://data/looks.json"
const PREFIX := "folk_"  # + a sheet id of data/looks.json "sheets"


static var _data := GameData.load_json(DATA)


static func data() -> Dictionary:
	return _data


## A random look for a townsperson of `role`.
static func townsperson(role: String, female: bool, rng_seed: int) -> Dictionary:
	var d := data()
	var rng := RandomNumberGenerator.new()
	rng.seed = rng_seed
	var kind := String((d["roles"] as Dictionary).get(role, "general"))
	var sx := "f" if female else "m"
	var outfit := _pick((d["kinds"] as Dictionary)[kind][sx], rng)
	var skin := _pick(d["skin_colors"], rng)
	var hairs: Array = (d["hair_colors"] as Array).duplicate()
	var grey: String = hairs.pop_back()
	var hair := grey if rng.randf() < float(d["grey_hair_chance"]) else _pick(hairs, rng)
	return {"outfit": "%s%s_%s" % [PREFIX, sx, outfit], "female": female, "tints": {"hair": hair, "skin": skin}}


## The tints of a look, as HeroSprites.set_tints takes them.
static func tints(look: Dictionary) -> Dictionary:
	var out := {}
	for slot: String in look["tints"]:
		out[slot] = [Color(String(look["tints"][slot]))]
	return out


## Is the sheet of a look there?
static func has_art(look: Dictionary) -> bool:
	return HeroSprites.has_layer(String(look["outfit"]))


static func _pick(list: Array, rng: RandomNumberGenerator) -> String:
	return String(list[rng.randi_range(0, list.size() - 1)])
