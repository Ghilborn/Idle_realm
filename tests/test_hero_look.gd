extends RefCounted
## Per-piece hero clothing (docs/plans/hero_itemization_handover.md steps 3, cloth batch): the
## layer stack HeroLook builds from worn gear, the shirt and legs slots, taking the body armour
## off, robes sharing the body slot, starting kits, and the version-2 -> 3 save migration.
## Run from tests/run_tests.gd; `runner` is the test runner.

var runner: Object

const SHIRT := "traveller_shirt:cloth"
const LEGS := "traveller_legwear:cloth"
const BOOTS := "boots:leather"
const ROBE := "cloth_armor:cloth"
const COAT := "noble_attire:cloth"


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func _strs(a: Array) -> Array[String]:
	var out: Array[String] = []
	for x in a:
		out.append(String(x))
	return out


func _eq(got: Array[String], want: Array, what: String) -> void:
	_check(got == _strs(want), "%s: got %s, want %s" % [what, got, want])


## The pure stack, for both sexes, over art that need not exist yet.
func layer_stack() -> void:
	for female in [false, true]:
		var p := "hero_f_" if female else "hero_m_"
		var hair := HeroLook.hair_layer(female)
		var sx := "female" if female else "male"
		_eq(HeroLook.layers({}, female), [p + "base", hair], "%s empty" % sx)
		_eq(HeroLook.layers({"weapon": "sword:iron_ore", "chest": ""}, female), [p + "base", hair], "%s weapon only is not a piece" % sx)
		_eq(HeroLook.layers({"chest": SHIRT}, female), [p + "base", p + "shirt_traveller", hair], "%s shirt only" % sx)
		_eq(HeroLook.layers({"chest": SHIRT, "feet": BOOTS}, female), [p + "base", p + "boots_traveller", p + "shirt_traveller", hair], "%s shirt and boots" % sx)
		_eq(HeroLook.layers({"chest": SHIRT, "legs": LEGS, "feet": BOOTS}, female),
			[p + "base", p + "boots_traveller", p + "legs_traveller", p + "shirt_traveller", hair], "%s shirt, legs, boots" % sx)
		var all := {"legs": LEGS, "feet": BOOTS, "hands": "gloves:leather", "waist": "sash:cloth", "head": "cap:leather", "chest": ROBE}
		_eq(HeroLook.layers(all, female), [p + "base", p + "boots_traveller", p + "gloves_traveller", p + "robe_mage", hair, p + "hat_traveller"], "%s robe over everything" % sx)
		all["chest"] = COAT
		_eq(HeroLook.layers(all, female), [p + "base", p + "boots_traveller", p + "gloves_traveller", p + "robe_noble", hair, p + "hat_traveller"], "%s noble robe over everything" % sx)
		all["chest"] = SHIRT
		_eq(HeroLook.layers(all, female), [p + "base", p + "boots_traveller", p + "gloves_traveller", p + "legs_traveller", p + "shirt_traveller", hair, p + "hat_traveller"],
			"%s the same, a shirt instead of the robe" % sx)
		# A cape goes between two passes of hair, as before.
		_eq(HeroLook.layers({"chest": SHIRT}, female, "cape_travel"), [p + "base", p + "shirt_traveller", hair, "cape_travel", hair], "%s cape" % sx)
		# Leather and plate are pieces like any other: the chest slot holds one of them, the rest shows and mixes.
		_eq(HeroLook.layers({"legs": LEGS, "feet": BOOTS, "chest": "leather_armor:leather"}, female),
			[p + "base", p + "boots_traveller", p + "legs_traveller", p + "armor_leather", hair], "%s leather chest over cloth" % sx)
		_eq(HeroLook.layers({"legs": "plate_legs:iron_ore", "feet": "plate_boots:iron_ore", "hands": "plate_gloves:iron_ore", "chest": "steel_armor:mithril_ore"}, female),
			[p + "base", p + "boots_plate", p + "gloves_plate", p + "legs_plate", p + "armor_plate", hair], "%s a full set of plate" % sx)
		_eq(HeroLook.layers({"legs": "leather_legs:leather", "feet": "plate_boots:copper_ore", "hands": "leather_gloves:leather", "chest": "studded_armor:leather"}, female),
			[p + "base", p + "boots_plate", p + "gloves_leather", p + "legs_leather", p + "armor_leather", hair], "%s leather and plate mixed" % sx)
		# A hat after the hair; it swaps the hair for its trimmed layer when that exists.
		var hat_art := func(l: String) -> bool: return l.ends_with("hat_traveller") or l.ends_with("_hat") or l.contains("base") or l.ends_with("cape_travel") or l.contains("hair")
		_eq(HeroLook.layers({"head": "cap:leather"}, female, "cape_travel", hat_art), [p + "base", hair + "_hat", "cape_travel", hair + "_hat", p + "hat_traveller"], "%s a hat trims the hair" % sx)
		var no_trim := func(l: String) -> bool: return not l.ends_with("_hat") or l.contains("hat_traveller")
		_eq(HeroLook.layers({"head": "cap:leather"}, female, "", no_trim), [p + "base", hair, p + "hat_traveller"], "%s no trimmed hair art: the plain hair" % sx)
		# Mix and match: pieces of three sets together (one item serves both sexes; only the art switches).
		_eq(HeroLook.layers({"chest": "noble_shirt:cloth", "legs": LEGS, "feet": "mage_boots:cloth", "hands": "mage_gloves:cloth"}, female),
			[p + "base", p + "boots_mage", p + "gloves_mage", p + "legs_traveller", p + "shirt_noble", hair], "%s mixed sets" % sx)
		_eq(HeroLook.layers({"chest": "mage_shirt:cloth", "legs": "noble_legwear:cloth", "feet": "noble_boots:leather", "hands": "gloves:leather"}, female),
			[p + "base", p + "boots_noble", p + "gloves_traveller", p + "legs_noble", p + "shirt_mage", hair], "%s mixed sets, a shirt and no robe" % sx)
		_eq(HeroLook.layers({"legs": "noble_legwear:cloth", "feet": "noble_boots:leather", "chest": "noble_attire:cloth", "hands": "mage_gloves:cloth"}, female),
			[p + "base", p + "boots_noble", p + "gloves_mage", p + "robe_noble", hair], "%s a noble robe over mage pieces: gloves and boots still show" % sx)
	# Missing art is skipped, never an error: only the pieces that exist are listed.
	var only_base := func(l: String) -> bool: return l.ends_with("_base") or l.contains("hair")
	_eq(HeroLook.layers({"legs": LEGS, "chest": ROBE}, false, "", only_base), ["hero_m_base", HeroLook.hair_layer(false)], "no art yet: the bare body")
	# Covers come from data: robes and coats cover legs and waist; the apron unique is no robe.
	for id in [ROBE, COAT]:
		_check(Array(Gear.covers_of(id)) == ["legs", "waist"], "%s covers legs and waist" % id)
	var apron := "cloth_armor:leather:skill.blacksmithing=10;u=smiths_apron"
	_check(Gear.look_of(apron) == "" and Gear.covers_of(apron).is_empty() and Gear.parse(apron)["slot"] == "chest", "the Smith's Apron is no robe: no look, covers nothing, still body armour")
	_eq(HeroLook.layers({"chest": apron}, false), ["hero_m_base", HeroLook.hair_layer(false)], "an apron has no art: nothing is drawn")
	_check(Gear.look_of("cloth_armor:cloth:armor=2;u=robe_of_the_archmage") == "robe_mage", "the Robe of the Archmage keeps the robe look")
	# A full suit is worth what the single item was, and no more.
	var suit := func(ids: Array) -> float: return ids.reduce(func(t: float, id: String) -> float: return t + Gear.armor_value(id), 0.0)
	_check(is_equal_approx(suit.call(["steel_armor:iron_ore", "plate_legs:iron_ore"]), 6.0), "plate chest and leggings add up to the old plate")
	_check(is_equal_approx(suit.call(["leather_armor:leather", "leather_legs:leather"]), 3.0), "leather chest and leggings add up to the old leather")
	_check(is_equal_approx(suit.call(["studded_armor:leather", "leather_legs:leather"]), 4.5), "studded chest and leather leggings add up to the old studded")
	# Looks of the cloth batch, in data.
	var looks := {"leather_armor:leather": "armor_leather", "studded_armor:leather": "armor_leather", "steel_armor:iron_ore": "armor_plate", "leather_legs:leather": "legs_leather",
		"leather_gloves:leather": "gloves_leather", "leather_boots:leather": "boots_leather", "plate_legs:iron_ore": "legs_plate", "plate_gloves:iron_ore": "gloves_plate",
		"plate_boots:iron_ore": "boots_plate", "gloves:leather": "gloves_traveller", "boots:leather": "boots_traveller", "cap:leather": "hat_traveller", SHIRT: "shirt_traveller", LEGS: "legs_traveller",
		ROBE: "robe_mage", COAT: "robe_noble", "noble_gloves:leather": "gloves_noble", "noble_boots:leather": "boots_noble", "mage_gloves:cloth": "gloves_mage",
		"mage_boots:cloth": "boots_mage", "mage_shirt:cloth": "shirt_mage", "noble_shirt:cloth": "shirt_noble", "mage_legwear:cloth": "legs_mage", "noble_legwear:cloth": "legs_noble"}
	for id: String in looks:
		_check(Gear.look_of(id) == looks[id], "look of %s: %s" % [id, Gear.look_of(id)])


func _world(seed_value: int = 90210) -> Array:
	return runner.call("_combat_world", seed_value, Vector2i(150, 150), [], false)


## Equip and unequip the new slots; the body armour comes off; robes share its slot.
func slots_and_equip() -> void:
	var cw := _world()
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	# The starting kit: shirt, legwear and boots on, no body armour.
	_check(hero.equipment.get("chest") == SHIRT and hero.equipment.get("legs") == LEGS and hero.equipment.get("feet") == BOOTS, "starts in shirt, legwear and boots")
	_check(not hero.equipment.has("armor") and not hero.equipment.has("shirt"), "one chest slot: no separate shirt or body slots")
	_check(Gear.armor_value(SHIRT) <= 0.1 and Gear.armor_value(LEGS) <= 0.1, "shirt and legwear add (almost) no armour")
	var base_armor := float(Combat.data().get("hero", {}).get("armor", 0))
	_check(is_equal_approx(hero.armor_value(), base_armor + Gear.armor_value(BOOTS)), "the starting armour is the boots' (%.2f)" % hero.armor_value())
	_check(hero.fighter()["armor"] == hero.armor_value(), "fighter() copes with no body armour")
	_check(hero.armor_allows_mage_armour(100.0), "Mage Armour with no body armour")
	_check(Hud.SLOT_NAMES.has("chest") and Hud.SLOT_NAMES.has("legs") and Paperdoll.LEFT.has("chest") and Paperdoll.RIGHT.has("legs"), "the HUD names and the paperdoll show the chest and legs slots")
	for gone in ["shirt", "armor", "neck", "wrist"]:
		_check(not Hud.SLOT_NAMES.has(gone) and not Paperdoll.LEFT.has(gone) and not Paperdoll.RIGHT.has(gone), "no %s slot" % gone)
	_check(Hud.SLOT_NAMES["weapon"] == "Main hand", "the weapon slot is called Main hand")
	_check(Gear.name_of(SHIRT) == "Traveller's Shirt" and Gear.name_of(LEGS) == "Traveller's Legwear" and Gear.name_of(COAT) == "Noble Attire" and Gear.name_of(ROBE) == "Cloth Robe", "item names: %s, %s, %s" % [Gear.name_of(LEGS), Gear.name_of(COAT), Gear.name_of(ROBE)])
	# The stack follows what is worn.
	_check(hero._look_layers() == HeroLook.layers(hero.equipment, false, "", HeroSprites.has_layer), "the hero draws through HeroLook")
	hero.set_female(true)
	_check(hero._look_layers()[0] == "hero_f_base", "the female build uses the female layers")
	hero.set_female(false)
	# Equip and unequip the new slots.
	hero.bag.add("traveller_shirt:cloth:q=high")
	hero.equip("traveller_shirt:cloth:q=high")
	_check(hero.equipment["chest"] == "traveller_shirt:cloth:q=high" and hero.bag.has(SHIRT), "a second shirt swaps with the worn one, which goes in the bag")
	_check(hero.player_unequip("chest") and not hero.equipment.has("chest") and hero.bag.has("traveller_shirt:cloth:q=high"), "a shirt can be taken off")
	_check(hero.player_unequip("legs") and not hero.equipment.has("legs") and hero.bag.has(LEGS), "legs can be taken off")
	hero.equip(LEGS)
	hero.equip(SHIRT)
	_check(hero.equipment["chest"] == SHIRT and hero.equipment["legs"] == LEGS, "shirt and legs go back on")
	_check(not hero.player_unequip("weapon"), "the weapon stays in hand")
	# Work tools have a slot each: pickaxe, fishing rod, woodaxe, smith hammer. The main hand keeps the weapon.
	var sword: String = hero.equipment["weapon"]
	for t in [["pickaxe", "pickaxe", "mining"], ["fishing_rod", "fishing_rod", "fishing"], ["woodaxe", "woodaxe", "lumberjacking"], ["smith_hammer", "hammer", "smithing"]]:
		_check(Gear.parse(t[0])["slot"] == t[1] and Gear.is_work_tool(t[0]), "%s is a tool for the %s slot" % [t[0], t[1]])
		hero.bag.add(t[0])
		hero.equip(t[0])
		_check(hero.equipment.get(t[1]) == t[0] and hero.equipment["weapon"] == sword, "%s goes in its own slot, the weapon stays in the main hand" % t[0])
		_check(hero.has_tool(t[2]) and hero.tool_id(t[2]) == t[0], "a worn %s is the tool" % t[0])
		_check(Economy.upgrade_gain(hero, t[0]) == 0.0 and Gear.armor_value(t[0]) == 0.0, "a tool is no upgrade and no armour")
		_check(hero.player_unequip(t[1]) and not hero.equipment.has(t[1]) and hero.bag.has(t[0]), "%s can be put down" % t[0])
	hero.bag.remove("smith_hammer", int(hero.bag.items.get("smith_hammer", 0)))
	_check(not hero.has_tool("smithing") and not Crafting.can_work(hero, "blacksmith") and Economy.tools_wanted(hero).has("smith_hammer") == (float(hero.priorities.get("craft", 0.0)) > 0.0 and float(hero.priorities.get("smithing", 0.0)) > 0.0 and (hero.life == null or not hero.life.autonomy or hero.life.is_interested("craft"))), "no forging without a smith hammer, and one is wanted")
	hero.tool_wear["mining"] = 1
	hero.bag.add("pickaxe")
	hero.equip("pickaxe")
	hero._wear_tool("mining")
	_check(not hero.equipment.has("pickaxe") and hero.equipment["weapon"] == sword, "a worn pickaxe that breaks leaves its slot, the weapon untouched")
	for slot in ["pickaxe", "fishing_rod", "woodaxe", "hammer"]:
		_check(Hud.SLOT_NAMES.has(slot) and (Paperdoll.LEFT.has(slot) or Paperdoll.RIGHT.has(slot)), "the HUD names and the paperdoll show the %s slot" % slot)
	_check(Gear.parse("relic_pickaxe:trinket")["slot"] == "pickaxe" and Gear.parse("relic_rod:trinket")["slot"] == "fishing_rod", "the unique pickaxe and rod fill the pickaxe and rod slots")
	# Robes and chests share the body slot.
	var armor0 := hero.armor_value()
	hero.bag.add(ROBE)
	hero.equip(ROBE)
	_check(hero.equipment["chest"] == ROBE and is_equal_approx(hero.armor_value(), armor0 + Gear.armor_value(ROBE)), "a robe is chest armour (stats count)")
	_check(hero.bag.has(SHIRT) and hero.equipment["legs"] == LEGS, "a robe takes the shirt's place (the shirt is in the bag) and covers the legs without taking them off")
	hero.bag.add("leather_armor:leather")
	hero.equip("leather_armor:leather")
	_check(hero.equipment["chest"] == "leather_armor:leather" and hero.bag.has(ROBE) and not hero.bag.has("leather_armor:leather"), "a chest and a robe exclude each other: the robe is back in the bag")
	hero.bag.add(COAT)
	hero.equip(COAT)
	_check(hero.equipment["chest"] == COAT and hero.bag.has("leather_armor:leather") and hero.bag.has(ROBE), "noble attire takes the body slot too")
	# The body armour can come off now; nothing breaks without it.
	_check(hero.player_unequip("chest") and not hero.equipment.has("chest") and hero.bag.has(COAT), "the body armour can be taken off")
	_check(is_equal_approx(hero.armor_value(), armor0), "no body armour: its armour is gone (%.2f)" % hero.armor_value())
	_check(not hero.player_unequip("chest"), "(nothing to take off twice)")
	_check(hero.fighter(true)["armor"] == hero.armor_value() and hero.fighter(true, "", ROBE)["armor"] == armor0 + Gear.armor_value(ROBE), "fighter() with no armour, and with a robe tried on")
	Loadout.apply(hero, "combat")  # (no unique anywhere: must not trip over an empty body slot)
	Loadout.wear_from_bag(hero)
	_check(Economy.upgrade_gain(hero, ROBE) > 0.0, "any body armour is an upgrade over none")
	_check(Combat.mitigate(6.0, hero.defense_skill(), hero.armor_value()) > 0.0, "a blow lands on a hero with no body armour")
	# Auto-equip does not swap pieces for equal ones, and shirts never count as upgrades.
	_check(Economy.upgrade_gain(hero, SHIRT) == 0.0 and Economy.upgrade_gain(hero, LEGS) == 0.0, "an equal shirt or legwear is no upgrade")
	hero.equip(ROBE)
	_check(Economy.upgrade_gain(hero, ROBE) == 0.0 and Economy.upgrade_gain(hero, COAT) == 0.0, "an equal robe or coat is no upgrade (no endless swapping)")
	# Uniques built on the robe keep their stats and slot.
	var archmage := "cloth_armor:cloth:mana=15;skill.magery=12;u=robe_of_the_archmage"
	_check(Gear.parse(archmage)["slot"] == "chest" and Gear.look_of(archmage) == "robe_mage", "the Robe of the Archmage is a robe in the body slot")
	hero.bag.add(archmage)
	hero.equip(archmage)
	_check(hero.mod("mana") >= 15.0 and hero.equipment["chest"] == archmage, "its bonuses count when worn")
	world.free()

	# Starting kits by class.
	var mage: Array = runner.call("_class_hero", {"archetype": "mage"})
	var mh: Hero = mage[1]
	_check(mh.equipment["chest"] == ROBE and mh.equipment["legs"] == LEGS and mh.equipment["feet"] == BOOTS, "the Mage starts in the robe, legwear and boots")
	_check(mh.armor_allows_mage_armour(0.0), "a Mage can wear Mage Armour in the robe")
	(mage[0] as WorldMap).free()
	var fighter: Array = runner.call("_class_hero", {"archetype": "fighter"})
	var fh: Hero = fighter[1]
	_check(fh.equipment["chest"] == "leather_armor:leather" and fh.equipment["legs"] == "leather_legs:leather" and fh.equipment["feet"] == BOOTS, "the Fighter keeps the leather armour, with legwear and boots")
	(fighter[0] as WorldMap).free()
	for id in ["explorer", "lumberjack", "miner", "carpenter", "blacksmith", "tailor"]:
		var c: Array = runner.call("_class_hero", {"archetype": id})
		var ch: Hero = c[1]
		_check(ch.equipment.get("chest") == SHIRT and ch.equipment.get("legs") == LEGS and ch.equipment.get("feet") == BOOTS and not ch.bag.has(ROBE),
			"%s starts in shirt, legwear and boots (no robe)" % id)
		_check(Archetypes.kit_text(Archetypes.get_def(id)).contains("clothes"), "%s: the kit text mentions the clothes" % id)
		(c[0] as WorldMap).free()
	for kit in [["lumberjack", "woodaxe", "lumberjacking"], ["carpenter", "woodaxe", "lumberjacking"], ["blacksmith", "smith_hammer", "smithing"]]:
		var kc: Array = runner.call("_class_hero", {"archetype": kit[0]})
		var kh: Hero = kc[1]
		kh._tend_gear(2.0)
		_check(kh.has_tool(kit[2]) and kh.tool_id(kit[2]) == kit[1] and not String(kh.equipment["weapon"]).begins_with("battle_axe"), "the %s starts with a %s (and no battle axe in hand)" % [kit[0], kit[1]])
		(kc[0] as WorldMap).free()
	var cu: Array = runner.call("_class_hero", {"archetype": "custom", "skills": {"magery": 25, "meditation": 15, "arcane_lore": 10}})
	_check((cu[1] as Hero).equipment["chest"] == ROBE, "a custom Mage starts in the robe")
	(cu[0] as WorldMap).free()
	_check(HeroLook.layers(Archetypes.look_equipment(Archetypes.get_def("mage")), true).has("hero_f_robe_mage"), "the create-screen preview shows the Mage's robe")


## A version-2 save migrates without losing anything; new saves keep the slots; equip timing.
func saves_and_timing() -> void:
	var cw := _world(90211)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	hero.gold = 777
	hero.skills.values["mining"] = 44.5
	hero.bag.add("iron_ore", 5)
	hero.bank.add("logs", 9)
	for old_armor in ["cloth_armor:cloth", "leather_armor:leather", "steel_armor:mithril_ore"]:
		# A hero as saved before the shirt and legs slots (v2, with legacy longsword): just a weapon, body armour and boots.
		hero.equipment = {"weapon": "longsword:iron_ore", "armor": old_armor, "feet": BOOTS}
		var data := SaveGame.capture(world, hero, 1000.0)
		data["version"] = 2
		var stats_before := float(hero.armor_value())  # with the old values: leather 3, plate 6
		stats_before += {"leather_armor:leather": 0.75, "steel_armor:mithril_ore": Gear.armor_value("plate_legs:mithril_ore")}.get(old_armor, 0.0)
		var path := "user://test_save_v2_look.dat"
		SaveGame.write(data, path)
		var read := SaveGame.read(path)
		SaveGame.delete(path)
		_check(not read.is_empty() and int(read["version"]) == SaveGame.VERSION and SaveGame.VERSION >= 4, "a version-2 save reads as the current version")
		var h: Dictionary = read["hero"]
		var eq: Dictionary = h["equipment"]
		_check(eq["weapon"] == "sword:iron_ore" and eq["chest"] == old_armor and eq["feet"] == BOOTS, "%s: weapon migrated to sword, body armour and boots kept" % old_armor)
		var want_legs: String = {"leather_armor:leather": "leather_legs:leather", "steel_armor:mithril_ore": "plate_legs:mithril_ore"}.get(old_armor, LEGS)
		_check(not eq.has("shirt") and not eq.has("armor") and eq.get("legs") == want_legs, "%s: the old body armour is the chest, the free legwear is given" % old_armor)
		_check(int(h["gold"]) == 777 and int((h["bag"] as Dictionary)["iron_ore"]) == 5 and int((h["bank"] as Dictionary)["logs"]) == 9 and is_equal_approx(float((h["skills"] as Dictionary)["mining"]), 44.5), "%s: gold, bag, bank, skills kept" % old_armor)
		# Restored into a hero: same armour (the new pieces add none), and the right look.
		var cw2 := _world(90211)
		var hero2: Hero = cw2[1]
		SaveGame.restore_hero(hero2, h)
		_check(is_equal_approx(hero2.armor_value(), stats_before), "%s: armour unchanged by the migration (%.2f vs %.2f)" % [old_armor, hero2.armor_value(), stats_before])
		_check(hero2.equipment["chest"] == old_armor and hero2.gold == 777, "%s: restored" % old_armor)
		var layers := hero2._look_layers()
		_check(layers == HeroLook.layers(hero2.equipment, false, "", HeroSprites.has_layer) and layers[0] == "hero_m_base", "%s: drawn piece by piece (%s)" % [old_armor, layers])
		(cw2[0] as WorldMap).free()
	# A current save is left alone, and keeps the empty body slot.
	hero.equipment = {"weapon": "sword:iron_ore", "chest": SHIRT}
	var v4 := SaveGame.capture(world, hero, 1000.0)
	_check(int(v4["version"]) == SaveGame.VERSION and SaveGame.migrate(v4) == v4, "a current save is not migrated")
	_check((v4["hero"] as Dictionary)["equipment"]["chest"] == SHIRT and not (v4["hero"] as Dictionary)["equipment"].has("legs"), "a hero with legs off saves without them")
	world.free()
	# A version-14 save: the shirt and body slots merge (armour wins), no neck or wrist slot.
	var v14 := {"version": 14, "hero": {"equipment": {"weapon": "sword:iron_ore", "armor": "steel_armor:iron_ore", "shirt": SHIRT, "neck": "amulet:silver_ore", "wrist": "bracelet:silver_ore"},
		"bag": {"necklace:silver_ore": 2, "logs": 3}, "bank": {}, "gold": 10}}
	var m14 := SaveGame.migrate(v14)
	var e14: Dictionary = m14["hero"]["equipment"]
	_check(e14["chest"] == "steel_armor:iron_ore" and not e14.has("armor") and not e14.has("shirt") and not e14.has("neck") and not e14.has("wrist"), "v14: one chest slot, no neck or wrist")
	_check(e14["trinket"] == "amulet:silver_ore" and int(m14["hero"]["gold"]) == 10 + 60 and not (m14["hero"]["bag"] as Dictionary).has("necklace:silver_ore") and int(m14["hero"]["bag"]["logs"]) == 3, "v14: the amulet is a trinket now (the bracelet goes to the bag); necklaces are sold")
	_check(int((m14["hero"]["bag"] as Dictionary).get("bracelet:silver_ore", 0)) == 1, "v14: the worn bracelet is kept, in the bag")
	var v14b := {"version": 14, "hero": {"equipment": {"weapon": "sword:iron_ore", "armor": "", "shirt": SHIRT}, "bag": {}, "bank": {}, "gold": 0}}
	_check(SaveGame.migrate(v14b)["hero"]["equipment"]["chest"] == SHIRT, "v14: with no body armour the shirt is the chest")
	# Equip timing: recomposing a hero from 8 layers (existing layers stand in; caches cold, then warm).
	var stack: Array[String] = ["hero_m_base", "hero_m_clothes", "hero_m_leather_armor", "hero_m_steel_armor", "hero_m_hair_tousled", "hero_m_base", "hero_m_clothes", "hero_m_hair_tousled"]
	if not HeroSprites.has_layer(stack[0]):
		return
	HeroSprites.release_layers()
	var t0 := Time.get_ticks_msec()
	HeroSprites.build(stack, "sword", HeroSprites.COLUMNS, "shield")
	var cold := Time.get_ticks_msec() - t0
	var warm := {}
	for n in [3, 5, 8]:  # layers (a different stack each time: never a cache hit)
		var s2: Array[String] = []
		s2.assign(stack.slice(0, n))
		s2[n - 1] = ["hero_m_hair_tousled", "hero_m_clothes", "hero_m_steel_armor"][n % 3]
		t0 = Time.get_ticks_msec()
		HeroSprites.build(s2, "sword", HeroSprites.COLUMNS, "shield")
		warm[n] = Time.get_ticks_msec() - t0
	print("    equip timing (all frames, + weapon): 8 layers %d ms cold pages; warm 3 layers %d ms, 5 layers %d ms, 8 layers %d ms" % [cold, warm[3], warm[5], warm[8]])
	_check(int(warm[8]) < 10000, "composing 8 layers took %d ms" % int(warm[8]))


## Each worn piece carries the colour of its own ore (or, once leathers have colours, leather).
func piece_tints() -> void:
	var iron := Hero.ore_colors("steel_armor:iron_ore")[0]
	var copper := Hero.ore_colors("steel_armor:copper_ore")[0]
	_check(iron.a > 0.0 and copper.a > 0.0 and iron != copper, "plate takes its ore's colour")
	_check(Hero.ore_colors("leather_armor:leather")[0].a == 0.0, "plain leather has no colour of its own yet")
	var s := Sprite2D.new()
	HeroSprites.set_tints(s, {"armor": [iron, Color(0, 0, 0, 0)], "legs": [copper, Color(0, 0, 0, 0)]})
	var m := s.material as ShaderMaterial
	var t: PackedColorArray = m.get_shader_parameter("tint")
	var on: PackedFloat32Array = m.get_shader_parameter("on")
	_check(t[0].is_equal_approx(iron) and t[2].is_equal_approx(copper), "a breastplate and leg plates of different ores keep their own colours")
	_check(on[0] == 1.0 and on[1] == 0.0 and on[2] == 1.0 and on[3] == 0.0, "only coloured slots are tinted")
	HeroSprites.set_tints(s, {})
	_check(s.material == null, "nothing coloured: no material")
	s.free()
