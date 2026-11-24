extends RefCounted
## Looks of people (data/looks.json, PeopleLook): townsfolk outfits and colours, the hero's hair
## style, hair colour and skin. Run from tests/run_tests.gd; `runner` is the test runner.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


## Every role, both sexes: real sheets, deterministic, colours from the lists.
func townsfolk() -> void:
	var d := PeopleLook.data()
	var known := GameData.load_json("res://data/settlement/townsfolk.json")["npc_roles"] as Dictionary
	for role: String in known:
		_check((d["roles"] as Dictionary).has(role) or role in ["resident", "patron"], "no outfit chosen for the role %s" % role)
	var hairs := {}
	var dyes := {}
	for role: String in known:
		for female in [false, true]:
			for s in 12:
				var l := PeopleLook.townsperson(role, female, "longsword", s)
				_check(l == PeopleLook.townsperson(role, female, "longsword", s), "a look is not repeatable")
				for part: String in ["outfit", "hair", "head"]:
					_check(l[part] == "" or HeroSprites.has_layer(l[part]), "%s: no sheet %s" % [role, l[part]])
				_check(String(l["outfit"]).ends_with("_f" if female else "_m"), "%s wears the other sex's outfit" % role)
				_check((l["weapon"] != "") == (String(l["outfit"]).begins_with("townsfolk_guard")), "%s: only guards are armed" % role)
				_check((l["tints"] as Dictionary)["armor"] != (l["tints"] as Dictionary)["skin"], "cloth the colour of skin")
				hairs[l["hair"]] = true
				dyes[l["tints"]["armor"]] = true
	_check(hairs.size() >= 8, "townsfolk have few hair styles: %s" % [hairs.keys()])
	_check(dyes.size() >= 10, "townsfolk wear few colours: %s" % [dyes.keys()])
	_check(not PeopleLook.tints(PeopleLook.townsperson("guard", false, "longsword", 1)).has("weapon"), "a guard's sword takes a cloth dye")


## Hair and headgear follow the body's animation.
func dressing() -> void:
	var look := PeopleLook.townsperson("farmer", false, "", 1)
	var sprite := AnimatedSprite2D.new()
	sprite.sprite_frames = HeroSprites.build_cached([String(look["outfit"])] as Array[String], "", HeroSprites.WALK_ONLY_COLUMNS)
	PeopleLook.dress(sprite, look)
	_check(sprite.get_child_count() == 2, "a farmer has hair and a hat over the body")
	sprite.animation = "run_se"
	sprite.frame = 5
	for c: AnimatedSprite2D in sprite.get_children():
		_check(c.animation == &"run_se" and c.frame == 5, "%s does not follow the body" % c.name)
		_check(c.material == sprite.material and c.material != null, "%s is not coloured" % c.name)
	sprite.free()


## The hero's own hair and skin: layers, tints, save and load.
func hero_features() -> void:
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
