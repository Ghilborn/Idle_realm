class_name Loadout
extends RefCounted
## Unique items worn for the job in hand. Every plan has a focus (fighting, mining, woodcutting,
## fishing, crafting, exploring); each unique item helps some foci (its effects). When the focus
## changes and the bank holds uniques that would clearly help, the hero stops at the bank on
## the way: the fitting uniques go on, the rest go in the bank. Plain and magic gear stays put
## unless a unique is better in its slot.

const FOCUS_KEYS := {
	"combat": ["dmg", "spd", "crit", "critdmg", "pierce", "leech", "poison", "burn", "fire", "splash", "slow", "chain",
		"vsbig", "stunms", "combo", "range", "armor", "dr", "shrug", "hp", "hpregen", "sdmg", "mana", "cast", "mp", "mpregen",
		"phoenix", "skill.swordsmanship", "skill.mace_fighting", "skill.archery", "skill.wrestling", "skill.magery",
		"skill.tactics", "skill.defense", "skill.parrying", "skill.anatomy", "skill.healing", "str", "dex", "int", "notice"],
	"mining": ["skill.mining", "bonusore", "luck", "carry", "stam", "str"],
	"lumberjacking": ["skill.lumberjacking", "luck", "carry", "stam", "str"],
	"fishing": ["skill.fishing", "luck", "carry", "stam"],
	"craft": ["skill.blacksmithing", "skill.carpentry", "skill.tailoring", "skill.scribing", "skill.bowcraft", "skill.masonry",
		"savemat", "botch", "fewerlogs", "scrollsell", "sell", "xp"],
	"explore": ["move", "skill.exploration", "skill.cartography", "notice", "carry", "luck", "stam", "teleports"],
}
const COOLDOWN := 600.0  # seconds between bank trips for gear
const WORTH_A_TRIP := 8.0  # how much better (effect points) the new set must be


## What a plan is for.
static func focus_of(plan: Dictionary) -> String:
	var act := int(plan.get("act", -1))
	var g := Brain.gather_kind(act)
	if g != "":
		return g
	match act:
		Brain.Act.SEARCH_ORE: return "mining"
		Brain.Act.SEARCH_TREES: return "lumberjacking"
		Brain.Act.SEARCH_WATER: return "fishing"
		Brain.Act.FIGHT, Brain.Act.ENTER, Brain.Act.DESCEND, Brain.Act.CHALLENGE, Brain.Act.TRAIN: return "combat"
		Brain.Act.CRAFT: return "craft"
		Brain.Act.EXPLORE, Brain.Act.VISIT: return "explore"
	return ""


## How much a unique item helps with a focus (0 if not at all). Weapons count only if they're
## the hero's kind of weapon.
static func score(hero: Hero, id: String, focus: String) -> float:
	if not Gear.is_unique(id):
		return 0.0
	var keys: Array = FOCUS_KEYS.get(focus, [])
	var p := Gear.props(id)
	var s := 0.0
	for k: String in p:
		if keys.has(k) and p[k] is int:
			s += float(p[k])
	var g := Gear.parse(id)
	var tool := String(g["def"].get("tool", "")) if not g.is_empty() else ""
	if tool != "":
		return s + (10.0 if tool == focus else 0.0)  # a unique tool: good for its own job only
	if not g.is_empty() and String(g["slot"]) == "weapon":
		var skill := String(Combat.weapon(Gear.weapon_base(id)).get("skill", ""))
		if (hero.is_caster() and not Gear.is_caster_weapon(id)) or (not hero.is_caster() and skill != String(hero.weapon_def().get("skill", ""))):
			return 0.0  # not this hero's weapon
		if focus == "combat":
			s += 10.0  # a unique weapon is a step up in itself
	return s


## The uniques the hero owns (worn, carried or banked), by slot.
static func _owned_by_slot(hero: Hero) -> Dictionary:
	var out := {}
	var ids: Array = hero.equipment.values() + hero.bag.items.keys() + hero.bank.items.keys()
	for id in ids:
		var s := String(id)
		if not Gear.is_unique(s):
			continue
		var slot := String(Gear.parse(s)["slot"])
		if slot == "ring2":
			slot = "ring"
		if not out.has(slot):
			out[slot] = []
		if not (out[slot] as Array).has(s):
			(out[slot] as Array).append(s)
	return out


## The best uniques for a focus: {slot: id} for slots where one helps (rings fill both hands).
static func best(hero: Hero, focus: String) -> Dictionary:
	var out := {}
	var owned := _owned_by_slot(hero)
	for slot: String in owned:
		var list: Array = owned[slot]
		list.sort_custom(func(a: String, b: String) -> bool: return score(hero, a, focus) > score(hero, b, focus))
		var take := 2 if slot == "ring" else 1
		var slots := ["ring", "ring2"] if slot == "ring" else [slot]
		for i in mini(take, list.size()):
			if score(hero, list[i], focus) > 0.0:
				out[slots[i]] = list[i]
	return out


## How much better the best set for `focus` is than what's worn (effect points).
static func gain(hero: Hero, focus: String) -> float:
	var now := 0.0
	for slot: String in hero.equipment:
		now += score(hero, String(hero.equipment[slot]), focus)
	var then := 0.0
	for slot: String in best(hero, focus):
		then += score(hero, String(best(hero, focus)[slot]), focus)
	return then - now


## Worth a trip to the bank before setting out on `plan`?
static func wants_trip(hero: Hero, plan: Dictionary) -> String:
	var focus := focus_of(plan)
	if focus == "" or focus == hero.loadout_focus or hero.clock - hero.last_loadout_trip < COOLDOWN:
		return ""
	var banked := false
	for slot: String in best(hero, focus):
		banked = banked or hero.bank.has(String(best(hero, focus)[slot]))
	return focus if banked and gain(hero, focus) >= WORTH_A_TRIP else ""


## At the bank: wear the best uniques for `focus`; bank the uniques taken off.
static func apply(hero: Hero, focus: String) -> Array[String]:
	hero.quiet_bag += 1
	var changed: Array[String] = []
	var want := best(hero, focus)
	for slot: String in want:
		var id := String(want[slot])
		if String(hero.equipment.get(slot, "")) == id:
			continue
		if hero.bank.has(id):
			hero.bank.remove(id, 1)
			hero.bag.add(id)
		if not hero.bag.has(id):
			continue  # (worn in the other ring slot already)
		var old := String(hero.equipment.get(slot, ""))
		hero.bag.remove(id, 1)
		if old != "":
			if slot in ["weapon", "chest"] and not Gear.is_unique(old):
				hero.bank.add(old)  # the everyday weapon or armour waits in the bank
			else:
				hero.bag.add(old)
		hero.equipment[slot] = id
		changed.append(Gear.name_of(id))
	# A unique weapon or armour that doesn't suit this job: back to the everyday one, if banked.
	for slot in ["weapon", "chest"]:
		var cur := String(hero.equipment.get(slot, ""))
		if not Gear.is_unique(cur) or score(hero, cur, focus) > 0.0 or want.has(slot):
			continue
		var plain := ""
		for bid: String in hero.bank.items:
			if not Gear.is_unique(bid) and not Gear.is_work_tool(bid) and not Gear.parse(bid).is_empty() and String(Gear.parse(bid)["slot"]) == slot \
					and (plain == "" or int(Inventory.item_def(bid)["value"]) > int(Inventory.item_def(plain)["value"])):
				plain = bid
		if plain != "":
			hero.bank.remove(plain, 1)
			hero.equipment[slot] = plain
			hero.bank.add(cur)
	# Uniques that don't help now go back in the bank.
	for slot: String in hero.equipment.keys():
		var id := String(hero.equipment[slot])
		if Gear.is_unique(id) and score(hero, id, focus) <= 0.0 and not want.values().has(id) and slot not in ["weapon", "chest"]:
			hero.equipment.erase(slot)
			hero.bank.add(id)
	for id: String in hero.bag.items.keys():
		if Gear.is_unique(id) and not hero.sell_marks.has(id):
			hero.bank.add(id, int(hero.bag.items[id]))
			hero.bag.remove(id, int(hero.bag.items[id]))
	hero.quiet_bag -= 1
	hero.loadout_focus = focus
	hero.last_loadout_trip = hero.clock
	hero._apply_gear_bonuses()
	hero._refresh_look()
	return changed


## A unique in the bag that suits the job in hand better than what's worn goes straight on
## (no trip needed). Marked-to-sell ones stay put for selling.
static func wear_from_bag(hero: Hero) -> void:
	var focus := hero.loadout_focus
	if focus == "":
		focus = focus_of(hero.plan)
	if focus == "":
		focus = "combat"
	for id: String in hero.bag.items.keys():
		if not Gear.is_unique(id) or hero.sell_marks.has(id):
			continue
		var s := score(hero, id, focus)
		if s <= 0.0:
			continue
		var slot := String(Gear.parse(id)["slot"])
		if slot == "ring" and String(hero.equipment.get("ring", "")) != "" and String(hero.equipment.get("ring2", "")) == "":
			slot = "ring2"
		if slot in ["weapon", "offhand"] and not hero.can_swap_hands():
			continue  # (the hands were changed only a moment ago)
		var cur := String(hero.equipment.get(slot, ""))
		if Gear.is_unique(cur) and score(hero, cur, focus) >= s:
			continue
		if slot in ["weapon", "chest"] and cur != "" and not Gear.is_unique(cur):
			hero.bank.add(cur)  # the everyday weapon or armour waits in the bank
			hero.equipment[slot] = ""
		hero.equip(id)
