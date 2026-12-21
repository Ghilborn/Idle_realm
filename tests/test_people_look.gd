extends RefCounted
## Looks of people (data/looks.json, PeopleLook): townsfolk outfits and colours, the hero's hair
## style, hair colour and skin. Run from tests/run_tests.gd; `runner` is the test runner.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


## Every role, both sexes: real Meshy layers that stand and run, repeatable, and the owner's outfit rules.
func townsfolk() -> void:
	var d := PeopleLook.data()
	var known := GameData.load_json("res://data/settlement/townsfolk.json")["npc_roles"] as Dictionary
	for role: String in known:
		_check((d["roles"] as Dictionary).has(role) or role in ["resident", "patron"], "no outfit chosen for the role %s" % role)
	var armour := ["leather", "plate", "chainmail"]
	var guards := ["guard", "captain", "quartermaster", "trainer", "fighter", "guildmaster_warrior", "jailer", "bouncer", "pitmaster"]
	var hairs := {}
	var dyes := {}
	var many := false
	var roles: Array = known.keys()
	roles.append_array(guards + ["king", "noble", "courtier", "treasurer", "steward", "banker", "jeweler", "scribe", "madam", "courtesan",
		"alchemist", "herbalist", "enchanter", "mage", "guildmaster_mage", "cook", "blacksmith", "tailor", "carpenter", "farmer", "farmhand",
		"groom", "stablemaster", "innkeeper", "barmaid", "civilian_x"])
	for role: String in roles:
		for female in [false, true]:
			var sx := "f" if female else "m"
			var pre := "meshy_%s_" % sx
			for s in 6:
				var l := PeopleLook.townsperson(role, female, "sword", s)
				_check(l == PeopleLook.townsperson(role, female, "sword", s), "a look is not repeatable")
				_check(l["outfit"] == pre + "body" and HeroSprites.has_layer(l["outfit"]), "%s: no Meshy body" % role)
				var sets := l["sets"] as Dictionary
				var stems := []
				for piece: Dictionary in l["pieces"]:
					_check(PeopleLook.layer_ok(piece["layer"]), "%s: layer %s missing or cannot stand and run" % [role, piece["layer"]])
					_check(String(piece["layer"]).begins_with(pre), "%s wears the other sex's %s" % [role, piece["layer"]])
					stems.append(String(piece["layer"]).trim_prefix(pre))
				_check(String(l["kind"]) == "guard" or l["tints"]["armor"] != l["tints"]["skin"], "cloth the colour of skin")
				hairs[l["hair"]] = true
				var kind := String(l["kind"])
				var worn := []
				for slot: String in sets:
					if sets[slot] != "":
						worn.append(sets[slot])
				match kind:
					"guard":
						_check(role in guards, "%s is dressed as a guard" % role)
						_check(worn.size() >= 5 and (worn.all(func(w: String) -> bool: return w == "leather") or worn.all(func(w: String) -> bool: return w == "plate")), "%s: not a matching leather or plate set: %s" % [role, worn])
						_check(l["weapon"] != "", "%s is unarmed" % role)
					"apron":
						_check("blacksmith_chest" in stems or (female and "alchemist_chest" in stems), "%s: no apron" % role)
					"tailor":
						_check("tailor_chest" in stems and "tailor_waist" in stems, "tailor: chest and belt")
					"carpenter":
						_check("tailor_waist" in stems, "carpenter: no belt")
					"farmer":
						_check("farmer_head" in stems and sets["chest"] == "common", "farmer: hat and common clothes")
					"king":
						_check(sets["chest"] == "fancy" and sets["legs"] in (["fancy", "fancy2"] if not female else ["fancy"]), "the king is not in fancy clothes")
						var reds := ["8e1f2a", "2f4fa0", "2f3f78"]
						for piece: Dictionary in l["pieces"]:
							_check(piece["dye"] == "" or String(piece["dye"]) in reds or String(piece["dye"]) in d["dyes"]["dark"], "the king wears %s" % piece["dye"])
					"noble":
						_check(String(sets["chest"]).begins_with("fancy"), "%s is not in fancy clothes" % role)
					"alchemist":
						_check("alchemist_chest" in stems, "%s: no alchemist chest" % role)
					"mage":
						_check(sets["chest"] == "mage", "%s: not in mage clothes" % role)
					"tavern":
						_check(sets["chest"] == ("brothel" if female else "common"), "%s: tavern clothes %s" % [role, sets["chest"]])
					"civilian":
						for w in worn:
							_check(not armour.has(w), "%s wears the armour set %s" % [role, w])
						_check(l["weapon"] == "", "%s carries a weapon" % role)
						var seen := {}
						for piece: Dictionary in l["pieces"]:
							if piece["dye"] != "":
								seen[piece["dye"]] = true
								dyes[piece["dye"]] = true
						many = many or seen.size() >= 3
	_check((PeopleLook.townsperson("king", false, "", 1)["kind"] == "king") and (PeopleLook.townsperson("cook", true, "", 1)["kind"] == "apron"), "role kinds")
	_check(many, "a civilian's pieces are not dyed apart")
	_check(hairs.size() >= 6, "townsfolk have few hair styles: %s" % [hairs.keys()])
	_check(dyes.size() >= 10, "townsfolk wear few colours: %s" % [dyes.keys()])


## Pieces follow the body's animation, each with its own colour.
func dressing() -> void:
	var look := PeopleLook.townsperson("farmer", false, "", 1)
	var sprite := AnimatedSprite2D.new()
	sprite.sprite_frames = HeroSprites.build_cached([String(look["outfit"])] as Array[String], "", HeroSprites.WALK_ONLY_COLUMNS)
	PeopleLook.dress(sprite, look)
	if look.has("pieces"):
		_check(sprite.get_child_count() == (look["pieces"] as Array).size() and sprite.get_child_count() >= 5, "a farmer wears pieces over the body")
	else:
		_check(sprite.get_child_count() >= 1, "a farmer wears hair/hat over the body")
	sprite.animation = "run_se"
	sprite.frame = 5
	for c: AnimatedSprite2D in sprite.get_children():
		_check(c.animation == &"run_se" and c.frame == 5, "%s does not follow the body" % c.name)
		_check(c.material != null, "%s is not coloured" % c.name)
	sprite.free()


## The hero's own hair and skin: layers, tints, save and load.
func hero_features() -> void:
	HeroLook.use_meshy = false  # (the old hero_* hair layers; the Meshy hero's: tests/test_meshy_look.gd)
	for female in [false, true]:
		_check(PeopleLook.styles(female).size() >= 3, "few hair styles to choose from")
		for st: Dictionary in PeopleLook.styles(female):
			var hair := PeopleLook.hair_layer(female, st["id"])
			_check(HeroSprites.has_layer(hair) and HeroSprites.has_layer(hair + "_hat"), "missing hair %s" % hair)
			_check(HeroLook.layers({}, female, "", HeroSprites.has_layer, st["id"]).back() == hair, "the hero does not wear %s" % hair)
	_check(PeopleLook.hair_layer(true, "topknot") == PeopleLook.hair_layer(true), "a style of the other sex falls back")
	var h := Hero.new()
	_check(h.gear_tints().get("skin") == null and h.gear_tints().get("hair") == null, "the plain look is not tinted")
	h.set_features({"hair_style": "short", "hair_color": "c9a35c", "skin_color": "6f4128"})
	_check(h._look_layers().has("hero_m_hair_short"), "the chosen hair style is not worn")
	_check(h.gear_tints()["hair"][0] == Color("c9a35c") and h.gear_tints()["skin"][0] == Color("6f4128"), "hair and skin colours")
	h.free()
