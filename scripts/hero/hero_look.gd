class_name HeroLook
extends RefCounted
## What the hero looks like: the pure stack of sprite layers for a set of worn gear (design:
## docs/plans/hero_itemization_handover.md section 5). Layers are named hero_{m,f}_<look>, the
## look of each worn piece coming from data/gear.json ("look", "covers").
##
## Draw order: base body, feet, hands, legs, shirt, armor, waist, hair, cape (and hair again),
## head. The weapon is added by HeroSprites on top. (Feet and hands come first: later layers are
## rendered with them held out.) Any piece of any set mixes with any other.
##  - Anything a worn piece "covers" (a robe covers shirt, legs, waist) is not drawn, but stays
##    worn. A hat covering "hair" swaps the hair for its trimmed layer "<hair>_hat" (the plain
##    hair if that layer does not exist).
##  - A piece without a look (a sash, say) is not drawn. A layer that does not exist yet is left
##    out when `exists` is given (HeroSprites.has_layer), never an error.

const HAIR: Array[String] = ["hero_m_hair_tousled", "hero_f_hair_ponytail"]  # male, female: the styles they start with
## Slots drawn between the body and the hair, in order.
const ORDER: Array[String] = ["feet", "hands", "legs", "shirt", "armor", "waist"]


static func prefix(female: bool) -> String:
	return "hero_f_" if female else "hero_m_"


static func hair_layer(female: bool, style: String = "") -> String:
	return PeopleLook.hair_layer(female, style)


## The layer stack (bottom first, without the weapon) for `equipment` ({slot: gear id}).
## `cape` is a ready layer name or "". `exists` (optional Callable(layer) -> bool) drops layers
## that have no art yet.
static func layers(equipment: Dictionary, female: bool, cape: String = "", exists: Callable = Callable(), style: String = "") -> Array[String]:
	var pre := prefix(female)
	var check := exists.is_valid()
	var covered := {}
	for slot: String in equipment:
		for c in Gear.covers_of(String(equipment[slot])):
			covered[c] = true
	var out: Array[String] = [pre + "base"]
	for slot in ORDER:
		if covered.has(slot):
			continue
		var look := Gear.look_of(String(equipment.get(slot, "")))
		if look == "" or (check and not bool(exists.call(pre + look))):
			continue
		out.append(pre + look)
	var hair := hair_layer(female, style)
	if check and not bool(exists.call(hair)):
		hair = hair_layer(female)
	if covered.has("hair") and check and bool(exists.call(hair + "_hat")):
		hair += "_hat"
	out.append(hair)
	if cape != "":
		out.append(cape)
		out.append(hair)
	if not covered.has("head"):
		var head := Gear.look_of(String(equipment.get("head", "")))
		if head != "" and (not check or bool(exists.call(pre + head))):
			out.append(pre + head)
	return out
