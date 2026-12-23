class_name HeroLook
extends RefCounted
## What the hero looks like: the pure stack of sprite layers for a set of worn gear (design:
## docs/plans/hero_itemization_handover.md section 5). Layers are named hero_{m,f}_<look>, the
## look of each worn piece coming from data/gear.json ("look", "covers").
##
## Draw order: base body, feet, hands, legs, chest, waist, hair, cape (and hair again),
## head. The weapon is added by HeroSprites on top. (Feet and hands come first: later layers are
## rendered with them held out.) Any piece of any set mixes with any other.
##  - Anything a worn piece "covers" (a robe covers legs, waist) is not drawn, but stays
##    worn. A hat covering "hair" swaps the hair for its trimmed layer "<hair>_hat" (the plain
##    hair if that layer does not exist).
##  - A piece without a look (a sash, say) is not drawn. A layer that does not exist yet is left
##    out when `exists` is given (HeroSprites.has_layer), never an error.
##
## The Meshy hero (data/looks.json "hero", on by default when the build's meshy_<f|m>_body layer exists;
## docs/plans/handoff_wiring.md): layers meshy_<f|m>_<stem>, each worn piece's stem from gear.json "meshy"
## (Gear.meshy_of), its slot the stem's last word (common_chest -> chest). Order (owner 2026-12-16): body,
## feet, legs, arms, chest, neck, waist, hair, hands, ring, head; the weapon on top (HeroSprites). Hair follows
## the worn head piece: none under a head piece that hides it (hair_hidden_by), the layer
## meshy_<s>_hair_<style>_on_<outfit> under one that shows it (the bare hair when that layer is missing), the
## bare meshy_<s>_hair_<style> with no head piece. Old capes and weapons (another art scale) are not drawn on it.

const HAIR: Array[String] = ["hero_m_hair_tousled", "hero_f_hair_ponytail"]  # male, female: the styles they start with
## Slots drawn between the body and the hair, in order.
const ORDER: Array[String] = ["feet", "hands", "legs", "chest", "waist"]
## Weapon classes that have their own sheets for the outfit pieces and the arms (meshy_<s>_<piece>_<cls>,
## meshy_<s>_arms_<cls>; the 1h class is the plain sheets).
const CLASS_SHEETS: Array[String] = ["bow", "shield", "pole", "book", "torch"]


## Off: the old hero_* layers even where the Meshy art exists (tests of the old stack).
static var use_meshy := true


static func hero_data() -> Dictionary:
	return PeopleLook.data().get("hero", {})


static func meshy_prefix(female: bool) -> String:
	return "meshy_f_" if female else "meshy_m_"


## True when the hero of this build is drawn from the Meshy layers.
static func is_meshy(female: bool) -> bool:
	return use_meshy and bool(hero_data().get("on", false)) and HeroSprites.has_layer(meshy_prefix(female) + "body")


## The hair styles offered for the hero ([{id, name}], the default first).
static func styles(female: bool) -> Array:
	if is_meshy(female):
		return (hero_data()["hair_styles"] as Dictionary)["f" if female else "m"]
	return PeopleLook.styles(female)


## The style id of `style` for the build (its default when "" or unknown).
static func style_id(female: bool, style: String) -> String:
	var all := styles(female)
	for s: Dictionary in all:
		if String(s["id"]) == style:
			return style
	return String((all[0] as Dictionary)["id"])


## The layer that shows a hair style bare (no head piece): for the creation screen's style buttons.
static func style_layer(female: bool, style: String) -> String:
	if is_meshy(female):
		return meshy_prefix(female) + "hair_" + style_id(female, style)
	return PeopleLook.hair_layer(female, style)


## The Meshy hair layer under a head piece of `head_outfit` ("" = none): "" when that head piece hides the hair.
static func meshy_hair(female: bool, style: String, head_outfit: String, exists: Callable = Callable()) -> String:
	var bare := meshy_prefix(female) + "hair_" + style_id(female, style)
	if head_outfit == "":
		return bare
	var hidden: Array = (hero_data().get("hair_hidden_by", {}) as Dictionary).get("f" if female else "m", [])
	if hidden.has(head_outfit):
		return ""
	var under := bare + "_on_" + head_outfit
	var check := exists if exists.is_valid() else HeroSprites.has_layer
	return under if bool(check.call(under)) else bare


## The Meshy stack (bottom first, without the weapon) for `equipment` ({slot: gear id}).
static func meshy_layers(equipment: Dictionary, female: bool, exists: Callable = Callable(), style: String = "", cls: String = "") -> Array[String]:
	var pre := meshy_prefix(female)
	var check := exists.is_valid()
	var order: Array = hero_data().get("order", [])
	var covered := {}
	for slot: String in equipment:
		for c in Gear.def_of(String(equipment[slot])).get("meshy_covers", []):
			covered[String(c)] = true
	var by_slot := {}  # piece slot -> layer
	for slot: String in equipment:
		var id := String(equipment[slot])
		var def := Gear.def_of(id)
		if def.has("class") or String(Gear.parse(id).get("slot", "")) in ["weapon", "offhand"]:
			continue  # (weapons, tools and the off hand are drawn by HeroSprites)
		var stem := Gear.meshy_of(id, female)
		var piece_slot := stem.get_slice("_", stem.get_slice_count("_") - 1)
		if stem == "" or not order.has(piece_slot) or covered.has(piece_slot) or by_slot.has(piece_slot):
			continue
		if check and not bool(exists.call(pre + stem)):
			continue
		by_slot[piece_slot] = pre + stem
	var head_outfit := ""
	if by_slot.has("head"):
		var h := String(by_slot["head"]).trim_prefix(pre)
		head_outfit = h.substr(0, h.length() - "_head".length())
	var has_art: Callable = exists if check else HeroSprites.has_layer
	# Arms as two layers each with its own holding poses (owner 2026-12-20: focus right, torch or book left): they are
	# drawn over the chest, with the sleeves and gloves (_add_arms; arm_order sorts near and far per direction).
	var split := bool(has_art.call(pre + "arm_l")) and bool(has_art.call(pre + "arm_r"))
	var out: Array[String] = [pre + "body"]
	for s: String in order:
		var layer := ""
		match s:
			"arms": layer = "" if split else pre + "arms"
			"hair": layer = "" if covered.has("hair") else meshy_hair(female, style, head_outfit, exists)
			_: layer = String(by_slot.get(s, ""))
		if layer != "" and (not check or bool(exists.call(layer))):
			out.append(layer)
	if split:
		_add_arms(out, pre, by_slot, has_art)
	if cls in CLASS_SHEETS:  # the class's own sheet of a piece or the arms where it has one (else the plain sheet)
		var has: Callable = exists if check else HeroSprites.has_layer
		for k in range(1, out.size()):
			var cl := out[k] + "_" + cls
			if not out[k].contains("_hair_") and bool(has.call(cl)):
				out[k] = cl
	return out


## Puts both arms into a layer stack, before the belt, hair or head (whichever is first) and after the chest. A worn
## chest's arm layer (sleeve and the skin it leaves bare) replaces the bare arm, so no skin is drawn over its cloth.
## Gloves and rings with arm layers replace their one-piece sheet, at its place.
static func _add_arms(out: Array[String], pre: String, by_slot: Dictionary, has_art: Callable) -> void:
	var at := out.size()
	for k in range(1, out.size()):
		var l := out[k]
		if l.contains("_hair_") or l == String(by_slot.get("waist", "-")) or l == String(by_slot.get("hands", "-")) \
				or l == String(by_slot.get("ring", "-")) or l == String(by_slot.get("head", "-")):
			at = k
			break
	var chest := String(by_slot.get("chest", ""))
	for side: String in ["_arm_r", "_arm_l"]:
		out.insert(at, chest + side if chest != "" and bool(has_art.call(chest + side)) else pre + side.trim_prefix("_"))
		at += 1
	for s: String in ["hands", "ring"]:
		var piece := String(by_slot.get(s, ""))
		var i := out.find(piece)
		if piece == "" or i < 0:
			continue
		var parts: Array[String] = []
		for side: String in ["_arm_r", "_arm_l"]:
			if bool(has_art.call(piece + side)):
				parts.append(piece + side)
		if parts.is_empty():
			continue
		out.remove_at(i)
		for p in parts:
			out.insert(i, p)
			i += 1


## The draw order (indices into `layers`) for direction `row` (HeroSprites.DIR_NAMES). Facing NE, E or SE the right arm
## is the near one: the far (left) arm's sleeve and glove are drawn before the right sleeve; else the other way round.
static func arm_order(layers: Array, row: int) -> Array[int]:
	var near := "_arm_r" if row in [3, 4, 5] else "_arm_l"
	var far := "_arm_l" if near == "_arm_r" else "_arm_r"
	var out: Array[int] = []
	var first_near := -1
	var far_ones: Array[int] = []
	for k in layers.size():
		var name := String(layers[k])
		for c: String in CLASS_SHEETS:
			name = name.trim_suffix("_" + c)
		if name.ends_with(far):
			far_ones.append(k)
			continue
		if name.ends_with(near) and first_near < 0:
			first_near = out.size()
		out.append(k)
	var i := first_near if first_near >= 0 else out.size()
	for k in far_ones:
		out.insert(i, k)
		i += 1
	return out


## The off hand's holding pose over the normal animations (the LEFT arm): "torch", "palm" (a spell book) or "".
static func offhand_pose(offhand_layer: String) -> String:
	if offhand_layer.ends_with("torch"):
		return "torch"
	if offhand_layer.ends_with("spellbook"):
		return "palm"
	return ""


## The sheets that draw `layer` for this weapon and off hand, the first that has an animation wins: the holding
## pose's sheet (left arm, sleeve, glove and held item: _torch / _palm; right ones and the focus, with a spell focus
## in the right hand: _focus), the class's and the plain one. Only sheets that `has` art are named; [] when `layer`
## is the only one.
static func pose_chain(layer: String, weapon_layer: String, offhand_layer: String, has_art: Callable) -> Array[String]:
	var plain := layer
	if layer != offhand_layer and layer != weapon_layer:  # (the items' own names end in "torch": meshy_torch)
		for c: String in CLASS_SHEETS:
			plain = plain.trim_suffix("_" + c)
	var pose := ""
	if plain.ends_with("_arm_l") or (layer == offhand_layer and layer != ""):
		pose = offhand_pose(offhand_layer)
	elif weapon_layer.ends_with("spell_focus") and (plain.ends_with("_arm_r") or layer == weapon_layer):
		pose = "focus"
	var out: Array[String] = []
	if pose == "":
		return out
	for n: String in [plain + "_" + pose, layer, plain]:
		if not out.has(n) and bool(has_art.call(n)):
			out.append(n)
	if out.size() == 1 and out[0] == layer:
		out.clear()
	return out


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


## The weapon (or held tool) layer on the Meshy hero: meshy_<f|m>_<stem>, else meshy_<stem>, else "" (an old
## weapon sheet is drawn at another art scale and is left out). `id` is a gear id, or a held tool's old layer
## name ("pickaxe", "battle_axe", ...: its stem is the same name).
static func weapon_layer(female: bool, id: String, tool_layer: String = "") -> String:
	var stem := Gear.meshy_of(id, female)
	if tool_layer != "":  # a held tool: the stem of the tool drawn with that old layer (woodaxe: battle_axe -> wood_axe)
		stem = tool_layer
		var tools: Dictionary = Gear.data().get("tools", {})
		for base: String in tools:
			if String(tools[base].get("layer", "")) == tool_layer and String(tools[base].get("meshy", "")) != "":
				stem = String(tools[base]["meshy"])
				break
	if stem == "" or stem == "none":
		return ""
	for l: String in [meshy_prefix(female) + stem, "meshy_" + stem]:
		if HeroSprites.has_layer(l):
			return l
	return ""


## The weapon class a Meshy weapon layer is drawn with (gear.json "class" of the item whose "meshy" stem it
## shows; "unarmed" for no layer, "1h" when no item names it).
static func class_of_layer(layer: String) -> String:
	if layer == "":
		return "unarmed"
	var d := Gear.data()
	for section: String in ["weapons", "tools", "accessories"]:
		var all: Dictionary = d.get(section, {})
		for base: String in all:
			if not (all[base] is Dictionary):
				continue
			var def: Dictionary = all[base]
			for key: String in ["meshy", "meshy_f", "meshy_m"]:
				var stem := String(def.get(key, ""))
				if stem != "" and layer in ["meshy_" + stem, "meshy_f_" + stem, "meshy_m_" + stem]:
					return String(def.get("class", "1h"))
	return "1h"


## The class the hero's sheets are drawn in for a weapon layer and an off-hand layer: a bow or a pole weapon
## first, else a shield or a spellbook in the off hand, else the weapon's own class ("unarmed" with none).
static func effective_class(weapon_layer: String, offhand_layer: String) -> String:
	var wc := class_of_layer(weapon_layer)
	if wc in ["bow", "pole"]:
		return wc
	if offhand_layer.ends_with("shield"):
		return "shield"
	if offhand_layer.ends_with("spellbook"):
		return "book"
	if offhand_layer.ends_with("torch"):
		return "torch"
	return wc


## The Meshy off-hand layer (shield, quiver, spellbook) of a gear id, "" for none or for an old sheet.
static func offhand_layer(female: bool, id: String) -> String:
	var stem := Gear.meshy_of(id, female)
	if stem == "" or stem == "none":
		return ""
	for l: String in [meshy_prefix(female) + stem, "meshy_" + stem]:
		if HeroSprites.has_layer(l):
			return l
	return ""


static func prefix(female: bool) -> String:
	return "hero_f_" if female else "hero_m_"


static func hair_layer(female: bool, style: String = "") -> String:
	return PeopleLook.hair_layer(female, style)


## The layer stack (bottom first, without the weapon) for `equipment` ({slot: gear id}).
## `cape` is a ready layer name or "". `exists` (optional Callable(layer) -> bool) drops layers
## that have no art yet.
static func layers(equipment: Dictionary, female: bool, cape: String = "", exists: Callable = Callable(), style: String = "", cls: String = "") -> Array[String]:
	if is_meshy(female):
		return meshy_layers(equipment, female, exists, style, cls)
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
