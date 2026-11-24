class_name PeopleLook
extends RefCounted
## How people look (data/looks.json): the hair styles, hair and skin colours offered at character
## creation, and the random whole outfits of townsfolk. Outfit, hair and headgear are separate
## sheets shared by everyone; colours are put on by the tint shader (HeroSprites.set_tints).
##
## A townsperson's look: {"outfit": layer, "hair": layer or "", "head": layer or "", "weapon": id,
## "female": bool, "tints": {slot: html colour}}.

const DATA := "res://data/looks.json"
## Tint slots of the colour zones in townsfolk sheets (tools/blender/hero_base/rig.py MARKERS).
const ZONE_SLOTS: Array[String] = ["armor", "weapon", "legs"]  # main dye, second dye, leather


static func data() -> Dictionary:
	return GameData.load_json(DATA)


static func styles(female: bool) -> Array:
	return (data()["hair_styles"] as Dictionary)["f" if female else "m"]


## The hair layer of a style ("" or a style of the other sex: the sex's first).
static func hair_layer(female: bool, style: String = "") -> String:
	var all := styles(female)
	var id := String((all[0] as Dictionary)["id"])
	for s: Dictionary in all:
		if String(s["id"]) == style:
			id = style
	return ("hero_f_hair_" if female else "hero_m_hair_") + id


## A random look for a townsperson of `role`. `weapon` is what the role carries (armed outfits only).
static func townsperson(role: String, female: bool, weapon: String, rng_seed: int) -> Dictionary:
	var d := data()
	var rng := RandomNumberGenerator.new()
	rng.seed = rng_seed
	var kind := String((d["roles"] as Dictionary).get(role, "general"))
	var def: Dictionary = (d["outfits"] as Dictionary)[kind]
	var sx := "f" if female else "m"
	var outfits: Array = def[sx]
	var outfit := "%s_%s" % [outfits[rng.randi_range(0, outfits.size() - 1)], sx]
	var gear: Dictionary = (d["headgear"] as Dictionary).get(outfit, {})
	var all := styles(female)
	var hair := hair_layer(female, String((all[rng.randi_range(0, all.size() - 1)] as Dictionary)["id"]))
	if (d["hooded"] as Array).has(outfit):
		hair = ""  # (what a hood shows is in the outfit's sheet)
	elif bool(gear.get("hat", false)):
		hair += "_hat"
	var skin := _pick(d["skin_colors"], rng)
	var hairs: Array = (d["hair_colors"] as Array).duplicate()
	var grey: String = hairs.pop_back()
	var hair_color := grey if rng.randf() < float(d["grey_hair_chance"]) else _pick(hairs, rng)
	var lists: Array = def.get("dyes", ["natural", "natural"])
	var dyes: Dictionary = d["dyes"]
	var gap := float(d["min_contrast"])
	var main := _pick_apart(dyes[lists[0]], [skin], gap, rng)
	var second := _pick_apart(dyes[lists[1]], [skin, main], gap, rng)
	var leather := _pick_apart(d["leathers"], [skin, main], gap, rng)
	return {
		"outfit": "townsfolk_" + outfit,
		"hair": hair,
		"head": "townsfolk_head_" + String(gear["layer"]) if gear.has("layer") else "",
		"weapon": weapon if bool(def.get("armed", false)) else "",
		"female": female,
		"tints": {ZONE_SLOTS[0]: main, ZONE_SLOTS[1]: second, ZONE_SLOTS[2]: leather, "hair": hair_color, "skin": skin},
	}


## The tints of a look, as HeroSprites.set_tints takes them. An armed look wears bare steel (its
## weapon keeps its own colour).
static func tints(look: Dictionary) -> Dictionary:
	var out := {}
	for slot: String in look["tints"]:
		if slot == "weapon" and String(look.get("weapon", "")) != "":
			continue
		out[slot] = [Color(String(look["tints"][slot]))]
	return out


## Are the sheets of a look there (else: the old stand-ins)?
static func has_art(look: Dictionary) -> bool:
	return HeroSprites.has_layer(String(look["outfit"]))


## Dresses `sprite` (already showing the outfit's frames) in a look: hair and headgear as child
## sprites that follow its animation, and the colours.
static func dress(sprite: AnimatedSprite2D, look: Dictionary) -> void:
	HeroSprites.set_tints(sprite, tints(look))
	for part: String in ["hair", "head"]:
		var layer := String(look.get(part, ""))
		if layer == "" or not HeroSprites.has_layer(layer):
			continue
		var over := AnimatedSprite2D.new()
		over.name = part.capitalize()
		over.sprite_frames = HeroSprites.build_cached([layer] as Array[String], "", HeroSprites.WALK_ONLY_COLUMNS)
		over.offset = sprite.offset
		over.texture_filter = sprite.texture_filter
		over.material = sprite.material
		sprite.add_child(over)
		var follow := func() -> void:
			if over.sprite_frames.has_animation(sprite.animation):
				over.animation = sprite.animation
				over.frame = sprite.frame
		sprite.animation_changed.connect(follow)
		sprite.frame_changed.connect(follow)
		follow.call()


## Builds (and caches) what a look needs, while the game loads.
static func warm_up(look: Dictionary) -> void:
	HeroSprites.build_cached([String(look["outfit"])] as Array[String], String(look["weapon"]), HeroSprites.WALK_ONLY_COLUMNS)
	for part: String in ["hair", "head"]:
		var layer := String(look.get(part, ""))
		if layer != "" and HeroSprites.has_layer(layer):
			HeroSprites.build_cached([layer] as Array[String], "", HeroSprites.WALK_ONLY_COLUMNS)


static func _pick(list: Array, rng: RandomNumberGenerator) -> String:
	return String(list[rng.randi_range(0, list.size() - 1)])


## One of `list` that differs clearly from every colour in `others` (the most different one when none does).
static func _pick_apart(list: Array, others: Array, gap: float, rng: RandomNumberGenerator) -> String:
	var good: Array = []
	var best := String(list[0])
	var best_gap := -1.0
	for c: String in list:
		var near := INF
		for o: String in others:
			near = minf(near, _distance(Color(c), Color(o)))
		if near >= gap:
			good.append(c)
		if near > best_gap:
			best_gap = near
			best = c
	return _pick(good, rng) if not good.is_empty() else best


static func _distance(a: Color, b: Color) -> float:
	return Vector3(a.r - b.r, a.g - b.g, a.b - b.b).length()
