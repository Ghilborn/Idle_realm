extends RefCounted
## Looks of people (data/looks.json, PeopleLook): townsfolk sheets and colours, the hero's hair
## styles. Run from tests/run_tests.gd; `runner` is the test runner.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


## Every role in the towns, the miners and the stall sellers have a sheet, and people of one role differ.
func townsfolk() -> void:
	var d := PeopleLook.data()
	var used := {}
	for kind: String in d["kinds"]:
		for sx: String in ["m", "f"]:
			for id: String in d["kinds"][kind][sx]:
				used["%s_%s" % [sx, id]] = true
	for id: String in used:
		_check((d["sheets"] as Dictionary).has(id) and HeroSprites.has_layer(PeopleLook.PREFIX + id), "no sheet %s" % id)
	for id: String in d["sheets"]:
		_check(used.has(id), "nobody wears the sheet %s" % id)
	for role: String in d["roles"]:
		_check((d["kinds"] as Dictionary).has(d["roles"][role]), "role %s has no kind" % role)
	for id: String in PropArt.STALL_SELLERS:
		_check(HeroSprites.has_layer(PeopleLook.PREFIX + id), "stall seller %s" % id)
	var seen := {}
	for i in 30:
		var look := PeopleLook.townsperson("resident", i % 2 == 0, i)
		_check(look == PeopleLook.townsperson("resident", i % 2 == 0, i), "a person keeps their look")
		seen[str(look["outfit"], look["tints"])] = true
	_check(seen.size() > 20, "residents look different (%d of 30)" % seen.size())
	var miner := HeroSprites.build_cached([String(PeopleLook.townsperson("miner", false, 1)["outfit"])] as Array[String], "")
	_check(miner.has_animation("swing_se") and miner.get_frame_count("swing_se") > 6, "miners swing their pick")
	var clips := HeroSprites.clips_of(String(PeopleLook.townsperson("miner", false, 1)["outfit"]), false)  # (the 3D view keeps only the time of them)
	_check(clips.get_animation_names().size() == miner.get_animation_names().size(), "the clear clips are as many as the drawn ones")
	for anim in miner.get_animation_names():
		_check(clips.has_animation(anim) and clips.get_frame_count(anim) == miner.get_frame_count(anim) and is_equal_approx(clips.get_animation_speed(anim), miner.get_animation_speed(anim))
				and clips.get_animation_loop(anim) == miner.get_animation_loop(anim), "clear clip %s as long as the drawn one" % anim)


## The hero's own hair and outfits offered at creation, and their hair and skin kept.
func hero_features() -> void:
	for female: bool in [false, true]:
		var sx := "f" if female else "m"
		for st: Dictionary in HeroLook.styles(female):
			_check(ResourceLoader.exists("res://assets/hero3d/hair/%s_%s.glb" % [sx, st["id"]]), "missing hair %s_%s" % [sx, st["id"]])
		_check(HeroLook.outfits(female).size() >= 10, "few outfits to choose from")
	_check(HeroLook.style_id(true, "spiky") == HeroLook.style_id(true, ""), "a style of the other sex falls back")
	var h := Hero.new()
	h.set_features({"hair_style": "short", "hair_color": "c9a35c", "skin_color": "6f4128"})
	_check(h.hair_style == "short" and h.hair_color == "c9a35c" and h.skin_color == "6f4128", "hair and skin are kept")
	h.free()
