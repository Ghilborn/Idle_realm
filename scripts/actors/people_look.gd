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
	if meshy_on(female):
		return _meshy_person(role, female, weapon, rng_seed, d)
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
	if look.has("pieces"):  # (a Meshy look: the body takes skin and hair, each piece its own dye: dress())
		for slot: String in ["skin", "hair"]:
			out[slot] = [Color(String(look["tints"][slot]))]
		return out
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
	if look.has("pieces"):
		var k := 0
		for piece: Dictionary in look["pieces"]:
			var over := _layer_sprite(sprite, String(piece["layer"]), "Piece%d" % k)
			k += 1
			var t := tints(look)
			if String(piece["dye"]) != "":
				t["armor"] = [Color(String(piece["dye"]))]
			HeroSprites.set_tints(over, t)
		return
	for part: String in ["hair", "head"]:
		var layer := String(look.get(part, ""))
		if layer == "" or not HeroSprites.has_layer(layer):
			continue
		var over := _layer_sprite(sprite, layer, part.capitalize())
		over.material = sprite.material


## A child sprite of `sprite` showing one layer's walk-only frames, following its animation.
static func _layer_sprite(sprite: AnimatedSprite2D, layer: String, node_name: String) -> AnimatedSprite2D:
	var over := AnimatedSprite2D.new()
	over.name = node_name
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
	return over


## Builds (and caches) what a look needs, while the game loads.
static func warm_up(look: Dictionary) -> void:
	HeroSprites.build_cached([String(look["outfit"])] as Array[String], String(look["weapon"]), HeroSprites.WALK_ONLY_COLUMNS)
	for layer in layers_of(look):
		HeroSprites.build_cached([layer] as Array[String], "", HeroSprites.WALK_ONLY_COLUMNS)


## The child-sprite layers of a look besides its body (a Meshy look's pieces; an old look's hair and headgear).
static func layers_of(look: Dictionary) -> Array[String]:
	var out: Array[String] = []
	if look.has("pieces"):
		for piece: Dictionary in look["pieces"]:
			out.append(String(piece["layer"]))
		return out
	for part: String in ["hair", "head"]:
		var layer := String(look.get(part, ""))
		if layer != "" and HeroSprites.has_layer(layer):
			out.append(layer)
	return out


# ---- Townsfolk from the Meshy hero layers (data/looks.json "npc") ----

static var _anim_ok := {}


## Are townsfolk drawn from the Meshy layers (and is the body there)?
static func meshy_on(female: bool) -> bool:
	var n: Dictionary = data().get("npc", {})
	return bool(n.get("on", false)) and HeroSprites.has_layer(HeroLook.meshy_prefix(female) + "body")


## Is `layer` there with the anims townsfolk need (stance, run)?
static func layer_ok(layer: String) -> bool:
	if _anim_ok.has(layer):
		return _anim_ok[layer]
	var ok := HeroSprites.has_layer(layer)
	if ok:
		var anims: Dictionary = (GameData.load_json(HeroSprites._dir(layer) + layer + ".json") as Dictionary).get("anims", {})
		for a: String in data()["npc"]["required_anims"]:
			ok = ok and anims.has(a)
	_anim_ok[layer] = ok
	return ok


static func _meshy_person(role: String, female: bool, weapon: String, rng_seed: int, d: Dictionary) -> Dictionary:
	var n: Dictionary = d["npc"]
	var rng := RandomNumberGenerator.new()
	rng.seed = rng_seed
	var sx := "f" if female else "m"
	var pre := HeroLook.meshy_prefix(female)
	var kind_id := String((n["roles"] as Dictionary).get(role, "civilian"))
	var kind: Dictionary = (n["kinds"] as Dictionary)[kind_id]
	var pools: Dictionary = (n["pools"] as Dictionary)[sx]
	var set_name := ""
	if kind.has("set"):
		set_name = _pick(kind["set"][sx], rng)
	var chosen := {}  # slot -> set
	for slot: String in ["feet", "legs", "chest", "waist", "hands", "head"]:
		var pick := ""
		for want: String in (kind.get("fixed", {}) as Dictionary).get(slot, []):
			if pick == "" and layer_ok("%s%s_%s" % [pre, want, slot]):
				pick = want
		if pick == "" and set_name != "" and layer_ok("%s%s_%s" % [pre, set_name, slot]):
			pick = set_name
		for also: String in kind.get("set_also", []):
			if pick == "" and set_name != "" and layer_ok("%s%s_%s" % [pre, also, slot]):
				pick = also
		if pick == "" and (set_name == "" or (n["essential"] as Array).has(slot)):
			var from := _pick(pools[slot], rng)
			if from != "" and layer_ok("%s%s_%s" % [pre, from, slot]):
				pick = from
		chosen[slot] = pick
	var all := (HeroLook.hero_data()["hair_styles"] as Dictionary)[sx] as Array
	var style := String((all[rng.randi_range(0, all.size() - 1)] as Dictionary)["id"])
	var hair := pre + "hair_" + style
	var head := String(chosen["head"])
	if head != "":
		if ((HeroLook.hero_data()["hair_hidden_by"] as Dictionary)[sx] as Array).has(head):
			hair = ""
		elif layer_ok(hair + "_on_" + head):
			hair += "_on_" + head
	var skin := _pick(d["skin_colors"], rng)
	var hairs: Array = (d["hair_colors"] as Array).duplicate()
	var grey: String = hairs.pop_back()
	var hair_color := grey if rng.randf() < float(d["grey_hair_chance"]) else _pick(hairs, rng)
	var gap := float(d["min_contrast"])
	var dyes_of: Dictionary = kind.get("dyes", (n["kinds"] as Dictionary)["civilian"]["dyes"])
	var pieces: Array = []
	var previous := skin
	var first_dye := ""
	for slot: String in n["order"]:
		var layer := ""
		match slot:
			"arms": layer = pre + "arms"
			"hair": layer = hair
			_:
				if String(chosen[slot]) != "":
					layer = "%s%s_%s" % [pre, chosen[slot], slot]
		if layer == "" or not layer_ok(layer):
			continue
		var dye := ""
		if slot in ["feet", "legs", "chest", "waist", "hands", "head"] and not bool(kind.get("undyed", false)):
			var names: Array = dyes_of.get(slot, dyes_of.get("*", ["natural"]))
			var list: Array = []
			for nm: String in names:
				list.append_array(d["dyes"][nm] if (d["dyes"] as Dictionary).has(nm) else d[nm])
			dye = _pick_apart(list, [skin, previous], gap, rng)
			previous = dye
			first_dye = first_dye if first_dye != "" else dye
		pieces.append({"layer": layer, "dye": dye})
	var weapon_layer := ""
	if bool(kind.get("armed", false)) and weapon != "":
		var stem := String((n["weapon_layers"] as Dictionary).get(weapon, weapon))
		for l: String in [pre + stem, "meshy_" + stem]:
			if weapon_layer == "" and HeroSprites.has_layer(l):
				weapon_layer = l
	return {
		"outfit": pre + "body", "pieces": pieces, "hair": hair, "head": "", "weapon": weapon_layer, "female": female,
		"meshy": true, "kind": kind_id, "sets": chosen,
		"tints": {"armor": first_dye if first_dye != "" else skin, "legs": _pick(d["leathers"], rng), "hair": hair_color, "skin": skin},
	}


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
