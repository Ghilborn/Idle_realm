extends RefCounted
## Cosmetic outfit pieces as items (docs/plans/outfits_finish_plan.md, phase A): labels per sex, the hue palettes
## (data/hue_palettes.json), the starting kit, equipping the pieces and work tools, tints by ore, leather and dye.
## The Meshy layer stack itself is tested in tests/test_meshy_look.gd. Run from tests/run_tests.gd.

var runner: Object

const SHIRT := "outfit_common_chest:cloth"
const LEGS := "outfit_common_legs:cloth"
const BOOTS := "outfit_common_feet:cloth"
const ROBE := "outfit_mage_chest:cloth"
const PLATE := "outfit_plate_chest:iron_ore"
const LEATHER := "outfit_leather_chest:leather"
## The doc's Keep = No items (Outfit pieces keep and label review.md): gone from gear.json.
const REMOVED_ITEMS: Array[String] = ["cloth_armor", "noble_attire", "leather_armor", "studded_armor", "steel_armor", "traveller_shirt", "mage_shirt", "noble_shirt",
	"traveller_legwear", "mage_legwear", "noble_legwear", "leather_legs", "plate_legs", "gloves", "mage_gloves", "noble_gloves", "leather_gloves", "plate_gloves",
	"boots", "mage_boots", "noble_boots", "leather_boots", "plate_boots", "cap", "sash", "outfit_fancy3_head", "outfit_fancy_legs", "outfit_desert_waist",
	"outfit_magic_ring", "outfit_magic_neck"]


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func _world(seed_value: int = 90210) -> Array:
	return runner.call("_combat_world", seed_value, Vector2i(150, 150), [], false)


## Labels per sex without possessives, removed items gone, Ring and Amulet kept, the apron and crown present.
func labels_and_items() -> void:
	var d := Gear.data()
	for id in REMOVED_ITEMS:
		var found := false
		for section: String in ["weapons", "armors", "accessories", "outfit_pieces"]:
			found = found or (d[section] as Dictionary).has(id)
		_check(not found, "%s is removed from gear.json" % id)
	_check((d["armors"] as Dictionary).is_empty(), "no armour items are left: body armour is the outfit pieces")
	_check((d["accessories"] as Dictionary).has("ring") and (d["accessories"] as Dictionary).has("amulet"), "Ring and Amulet stay")
	var pieces: Dictionary = d["outfit_pieces"]
	for id: String in pieces:
		for key in ["name", "name_m"]:
			if pieces[id].has(key):
				var label := String(pieces[id][key])
				var old := ["Nobles ", "Farmers ", "Wizards ", "Tailors ", "Blacksmiths ", "Smiths "].filter(func(w: String) -> bool: return label.begins_with(w))
				_check(not label.contains("'") and not label.contains(char(0x2019)) and old.is_empty(),
					"%s has no possessive: %s" % [id, label])
	var want := {"outfit_fancy_head": ["Noble Veil", "Noble Hat"], "outfit_farmer_head": ["Farmer Hat", "Farmer Hat"], "outfit_magic_head": ["Sorceress Hat", "Wizard Hat"],
		"outfit_fancy2_waist": ["Noble Sash", "Noble Sash"], "outfit_tailor_waist": ["Tailor Belt", "Tailor Belt"], "outfit_blacksmith_waist": ["Blacksmith Apron", "Blacksmith Apron"],
		"outfit_farmer_waist": ["Blacksmith Apron", "Blacksmith Apron"], "outfit_common_chest": ["Blouse", "Shirt"], "outfit_magic_legs": ["Noble Skirt", "Noble Skirt"],
		"outfit_plate_chest": ["Platemail Tunic", "Platemail Tunic"], "outfit_crown_head": ["Crown", "Crown"], "outfit_fancy2_head": ["Tiara", "Tiara"],
		"outfit_leather_legs": ["Leather Leggings", "Leather Legs"], "outfit_chainmail_hands": ["Chainmail Gloves", "Chainmail Gloves"], "outfit_chainmail_feet": ["Chainmail Boots", "Chainmail Boots"]}
	for id: String in want:
		_check(pieces.has(id), "%s exists" % id)
		var def: Dictionary = pieces.get(id, {})
		_check(Gear.label_of(def, true) == want[id][0] and Gear.label_of(def, false) == want[id][1], "%s labels %s / %s (want %s)" % [id, Gear.label_of(def, true), Gear.label_of(def, false), want[id]])
	var was := Gear.view_female
	Gear.view_female = true
	_check(Gear.name_of("outfit_common_chest:cloth") == "Blouse", "a woman's top is a Blouse")
	Gear.view_female = false
	_check(Gear.name_of("outfit_common_chest:cloth") == "Shirt" and Gear.name_of("outfit_plate_chest:copper_ore") == "Copper Platemail Tunic", "a man's top is a Shirt; metal pieces name their ore")
	Gear.view_female = was
	_check(Gear.meshy_of("outfit_chainmail_legs:iron_ore", true) == "chainmail_legs" and Gear.meshy_of("outfit_chainmail_legs:iron_ore", false) == "leather_legs", "male Chainmail Legs use the leather legs model")
	_check(Gear.meshy_of("outfit_chainmail_hands:iron_ore", true) == "plate_hands" and Gear.meshy_of("outfit_chainmail_feet:iron_ore", false) == "plate_feet", "Chainmail Gloves and Boots use the plate pieces")
	_check(Gear.meshy_of("outfit_chainmail_waist:iron_ore", false) == "plate_waist" and Gear.meshy_of("outfit_crown_head:gold_ore", true) == "fancy2_head", "male Chainmail Girdle = plate waist; the Crown is the Tiara model")
	_check(String(pieces["outfit_blacksmith_waist"]["sexes"]) == "m" and Gear.meshy_of("outfit_blacksmith_waist:cloth", false) == "blacksmith_waist", "the male Blacksmith Apron entry")
	var sets := {}
	for id: String in pieces:
		var slot_key := "%s/%s" % [pieces[id]["outfit"], pieces[id]["slot"]]
		_check(not sets.has(slot_key), "one default piece per outfit and slot (%s)" % slot_key)
		sets[slot_key] = true


## Hue palettes: every colour a piece can take exists with a colour; 'none' pieces take none; ore pieces take any ore.
func hues() -> void:
	var pieces: Dictionary = Gear.data()["outfit_pieces"]
	var palettes: Dictionary = Gear.hue_data()["palettes"]
	for p: String in palettes:
		for m: String in palettes[p]:
			_check(Gear.material_def(m).has("color"), "palette %s: %s has a colour" % [p, m])
	_check((Gear.hue_data()["tint_zones"] as Dictionary).size() == 3, "three colour zones")
	var counts := {}
	for id: String in pieces:
		var h := String(pieces[id].get("hues", ""))
		counts[h] = int(counts.get(h, 0)) + 1
		var mats := Gear.hue_materials(id)
		if h in ["", "none"]:
			_check(mats.is_empty(), "%s is not recoloured" % id)
		else:
			_check(not mats.is_empty(), "%s has colours to take (%s)" % [id, h])
			_check(h == "ore" or palettes.has(h), "%s names the palette %s" % [id, h])
		_check(not Gear.parse(id + ":" + Gear.default_material(id)).is_empty(), "%s parses" % id)
		for m in mats:
			var mid := "%s:%s" % [id, m]
			_check(not Gear.parse(mid).is_empty() and Hero.ore_colors(mid)[0].a > 0.0, "%s has a colour" % mid)
	_check(int(counts.get("ore", 0)) >= 12 and int(counts.get("leather", 0)) >= 6 and int(counts.get("desert", 0)) >= 4, "ore, leather and desert pieces: %s" % [counts])
	_check(Gear.hue_materials("outfit_plate_chest").has("copper_ore") and not Gear.hue_materials("outfit_plate_chest").has("starsteel_ore"), "plate takes the coloured ores")
	_check(Gear.hue_materials("outfit_tailor_waist").is_empty() and Gear.hue_materials("outfit_blacksmith_waist").is_empty(), "the Tailor Belt and the Apron keep their hue")
	_check(Gear.hue_materials("ring") == ["gold_ore", "silver_ore"], "rings and amulets are gold or silver")
	_check((palettes["leather"] as Array).size() >= 5, "five leather colours")
	_check(Gear.default_material("outfit_plate_head") == "iron_ore" and Gear.default_material("outfit_leather_feet") == "leather" and Gear.default_material("outfit_common_feet") == "cloth", "default materials")


## The starting kit, equipping pieces and tools, class kits.
func slots_and_equip() -> void:
	var cw := _world()
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	_check(hero.equipment.get("chest") == SHIRT and hero.equipment.get("legs") == LEGS and hero.equipment.get("feet") == BOOTS, "starts in the common top, pants and boots")
	_check(not hero.equipment.has("armor") and not hero.equipment.has("shirt"), "one chest slot: no separate shirt or body slots")
	_check(Gear.armor_value(SHIRT) <= 0.1 and Gear.armor_value(LEGS) <= 0.1, "top and pants add (almost) no armour")
	var base_armor := float(Combat.data().get("hero", {}).get("armor", 0))
	_check(is_equal_approx(hero.armor_value(), base_armor + Gear.armor_value(BOOTS)), "the starting armour is the boots' (%.2f)" % hero.armor_value())
	_check(hero.fighter()["armor"] == hero.armor_value(), "fighter() copes with no body armour")
	_check(hero.armor_allows_mage_armour(100.0), "Mage Armour in plain clothes")
	_check(Hud.SLOT_NAMES.has("chest") and Hud.SLOT_NAMES.has("legs") and Paperdoll.LEFT.has("chest") and Paperdoll.RIGHT.has("legs"), "the HUD names and the paperdoll show the chest and legs slots")
	_check(Hud.SLOT_NAMES["weapon"] == "Main hand", "the weapon slot is called Main hand")
	_check(Gear.armor_value(PLATE) > Gear.armor_value(LEATHER) and Gear.armor_value(LEATHER) > Gear.armor_value(ROBE), "plate beats leather beats the mage top")
	_check(is_equal_approx(Gear.armor_value(PLATE) + Gear.armor_value("outfit_plate_legs:iron_ore"), 6.0), "plate chest and leggings add up to the old plate (6)")
	_check(is_equal_approx(Gear.armor_value(LEATHER) + Gear.armor_value("outfit_leather_legs:leather"), 3.0), "leather chest and leggings add up to the old leather (3)")
	hero.bag.add("outfit_common_chest:cloth:q=high")
	hero.equip("outfit_common_chest:cloth:q=high")
	_check(hero.equipment["chest"] == "outfit_common_chest:cloth:q=high" and hero.bag.has(SHIRT), "a second top swaps with the worn one, which goes in the bag")
	_check(hero.player_unequip("chest") and not hero.equipment.has("chest") and hero.bag.has("outfit_common_chest:cloth:q=high"), "a top can be taken off")
	_check(hero.player_unequip("legs") and not hero.equipment.has("legs") and hero.bag.has(LEGS), "legs can be taken off")
	hero.equip(LEGS)
	hero.equip(SHIRT)
	_check(hero.equipment["chest"] == SHIRT and hero.equipment["legs"] == LEGS, "top and legs go back on")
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
	_check(not hero.has_tool("smithing") and not Crafting.can_work(hero, "blacksmith"), "no forging without a smith hammer")
	hero.tool_wear["mining"] = 1
	hero.bag.add("pickaxe")
	hero.equip("pickaxe")
	hero._wear_tool("mining")
	_check(not hero.equipment.has("pickaxe") and hero.equipment["weapon"] == sword, "a worn pickaxe that breaks leaves its slot, the weapon untouched")
	for slot in ["pickaxe", "fishing_rod", "woodaxe", "hammer"]:
		_check(Hud.SLOT_NAMES.has(slot) and (Paperdoll.LEFT.has(slot) or Paperdoll.RIGHT.has(slot)), "the HUD names and the paperdoll show the %s slot" % slot)
	_check(Gear.parse("relic_pickaxe:trinket")["slot"] == "pickaxe" and Gear.parse("relic_rod:trinket")["slot"] == "fishing_rod", "the unique pickaxe and rod fill the pickaxe and rod slots")
	# Chest pieces share the one body slot; armour counts.
	var armor0 := hero.armor_value()
	hero.bag.add(LEATHER)
	hero.equip(LEATHER)
	_check(hero.equipment["chest"] == LEATHER and is_equal_approx(hero.armor_value(), armor0 + Gear.armor_value(LEATHER) - Gear.armor_value(SHIRT)), "a leather tunic is chest armour (stats count)")
	_check(hero.bag.has(SHIRT), "the top it replaced is in the bag")
	_check(hero.player_unequip("chest") and not hero.equipment.has("chest") and hero.bag.has(LEATHER), "the chest piece can come off")
	_check(is_equal_approx(hero.armor_value(), armor0 - Gear.armor_value(SHIRT)), "no chest piece: its armour is gone (%.2f)" % hero.armor_value())
	_check(not hero.player_unequip("chest"), "(nothing to take off twice)")
	Loadout.apply(hero, "combat")
	Loadout.wear_from_bag(hero)
	_check(Economy.upgrade_gain(hero, PLATE) > 0.0 and Combat.mitigate(6.0, hero.defense_skill(), hero.armor_value()) > 0.0, "a chest piece is an upgrade over none; a blow lands on a bare chest")
	hero.equip(ROBE)
	_check(Economy.upgrade_gain(hero, ROBE) == 0.0, "an equal piece is no upgrade (no endless swapping)")
	var archmage := "outfit_mage_chest:cloth:mana=15;skill.magery=12;u=robe_of_the_archmage"
	_check(Gear.parse(archmage)["slot"] == "chest", "the Robe of the Archmage is a chest piece")
	hero.bag.add(archmage)
	hero.equip(archmage)
	_check(hero.mod("mana") >= 15.0 and hero.equipment["chest"] == archmage, "its bonuses count when worn")
	world.free()
	# Starting kits by class.
	var mage: Array = runner.call("_class_hero", {"archetype": "mage"})
	var mh: Hero = mage[1]
	_check(mh.equipment["chest"] == ROBE and mh.equipment["legs"] == LEGS and mh.equipment["feet"] == BOOTS, "the Mage starts in the mage top, pants and boots")
	_check(mh.armor_allows_mage_armour(0.0), "a Mage can wear Mage Armour in the mage top")
	(mage[0] as WorldMap).free()
	var fighter: Array = runner.call("_class_hero", {"archetype": "fighter"})
	var fh: Hero = fighter[1]
	_check(fh.equipment["chest"] == LEATHER and fh.equipment["legs"] == "outfit_leather_legs:leather" and fh.equipment["feet"] == BOOTS, "the Fighter keeps the leather tunic and leggings, with boots")
	(fighter[0] as WorldMap).free()
	for id in ["explorer", "lumberjack", "miner", "carpenter", "blacksmith", "tailor"]:
		var c: Array = runner.call("_class_hero", {"archetype": id})
		var ch: Hero = c[1]
		_check(ch.equipment.get("chest") == SHIRT and ch.equipment.get("legs") == LEGS and ch.equipment.get("feet") == BOOTS, "%s starts in the common top, pants and boots" % id)
		_check(Archetypes.kit_text(Archetypes.get_def(id)).contains("clothes"), "%s: the kit text mentions the clothes" % id)
		(c[0] as WorldMap).free()
	for kit in [["lumberjack", "woodaxe", "lumberjacking"], ["carpenter", "woodaxe", "lumberjacking"], ["blacksmith", "smith_hammer", "smithing"]]:
		var kc: Array = runner.call("_class_hero", {"archetype": kit[0]})
		var kh: Hero = kc[1]
		kh._tend_gear(2.0)
		_check(kh.has_tool(kit[2]) and kh.tool_id(kit[2]) == kit[1] and not String(kh.equipment["weapon"]).begins_with("battle_axe"), "the %s starts with a %s (and no battle axe in hand)" % [kit[0], kit[1]])
		(kc[0] as WorldMap).free()
	var cu: Array = runner.call("_class_hero", {"archetype": "custom", "skills": {"magery": 25, "meditation": 15, "arcane_lore": 10}})
	_check((cu[1] as Hero).equipment["chest"] == ROBE, "a custom Mage starts in the mage top")
	(cu[0] as WorldMap).free()


## Each worn piece carries the colour of its own ore, leather or dye; the Meshy hero shares three colour zones.
func piece_tints() -> void:
	var iron := Hero.ore_colors(PLATE)[0]
	var copper := Hero.ore_colors("outfit_plate_chest:copper_ore")[0]
	_check(iron.a > 0.0 and copper.a > 0.0 and iron != copper, "plate takes its ore's colour")
	_check(Hero.ore_colors(LEATHER)[0].a > 0.0 and Hero.ore_colors(LEATHER)[0] != Hero.ore_colors("outfit_leather_chest:hard_leather")[0], "leathers have colours of their own")
	_check(Hero.ore_colors("outfit_gypsy_chest:desert_clay")[0].a > 0.0 and Hero.ore_colors(SHIRT)[0].a == 0.0 and Hero.ore_colors("outfit_tailor_waist:cloth")[0].a == 0.0, "dyed cloth has a colour; plain cloth none")
	var h := Hero.new()
	h.female = true
	h.equipment = {"weapon": "sword:iron_ore", "chest": PLATE, "legs": "outfit_chainmail_legs:copper_ore", "feet": "outfit_leather_feet:hard_leather", "head": "outfit_farmer_head:straw_gold"}
	var t := h.gear_tints()
	_check(t.has("armor") and t.has("weapon") and t.has("legs"), "zones: chest/head -> 254, legs -> 253, feet -> 252: %s" % [t.keys()])
	_check((t["armor"] as Array)[0] == iron and (t["weapon"] as Array)[0] == Hero.ore_colors("outfit_chainmail_legs:copper_ore")[0], "the chest's iron wins the head's straw; the leggings' copper tints the legs zone")
	h.equipment = {"weapon": "sword:iron_ore", "chest": SHIRT, "head": "outfit_farmer_head:straw_gold"}
	_check(h.gear_tints().has("armor"), "no chest colour: the head piece's dye takes the zone")
	h.free()
	var s := Sprite2D.new()
	HeroSprites.set_tints(s, {"armor": [iron, Color(0, 0, 0, 0)], "legs": [copper, Color(0, 0, 0, 0)]})
	var m := s.material as ShaderMaterial
	var tt: PackedColorArray = m.get_shader_parameter("tint")
	var on: PackedFloat32Array = m.get_shader_parameter("on")
	_check(tt[0].is_equal_approx(iron) and tt[2].is_equal_approx(copper), "a breastplate and leg plates of different ores keep their own colours")
	_check(on[0] == 1.0 and on[1] == 0.0 and on[2] == 1.0 and on[3] == 0.0, "only coloured slots are tinted")
	HeroSprites.set_tints(s, {})
	_check(s.material == null, "nothing coloured: no material")
	s.free()
