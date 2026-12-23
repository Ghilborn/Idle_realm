extends RefCounted
## The Meshy hero in the game (docs/plans/handoff_wiring.md): every kept outfit piece is a wearable item
## with its layer, the draw order, the hair under head pieces, the weapon class animations and the tints.
## Run from tests/run_tests.gd; `runner` is the test runner.

var runner: Object
const LAYERS := "res://assets/rendered/layers/"
## Sheets of pieces the owner cut (Keep = No in the outfit review doc): left on disk, no item wears them.
const UNUSED_LAYERS: Array[String] = ["meshy_f_desert_waist", "meshy_f_fancy3_head", "meshy_f_fancy_legs", "meshy_m_beggar_head"]
## Layers of kept pieces that are not rendered yet (the game draws nothing for them): the male Blacksmith Apron.
const KNOWN_MISSING_LAYERS: Array[String] = ["meshy_m_blacksmith_waist"]


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func _eq(got: Array[String], want: Array, what: String) -> void:
	var w: Array[String] = []
	for x in want:
		w.append(String(x))
	_check(got == w, "%s: got %s, want %s" % [what, got, w])


## Every outfit piece and every worn item that names a Meshy stem has its layer; every piece layer on disk is
## worn by some item (so every kept piece can be put on).
func pieces() -> void:
	for sx in ["f", "m"]:
		_check(HeroSprites.has_layer("meshy_%s_body" % sx) and HeroSprites.has_layer("meshy_%s_arms" % sx), "body and arms of %s" % sx)
	var all: Dictionary = Gear.data()["outfit_pieces"]
	var worn := {}
	for base: String in all:
		var def: Dictionary = all[base]
		var id := base + ":" + Gear.default_material(base)
		_check(Gear.parse(id).get("slot", "") == String(def["slot"]) and (Gear.name_of(id).ends_with(Gear.label_of(def, true)) or Gear.name_of(id).ends_with(Gear.label_of(def, false))), "%s is a wearable item (%s)" % [id, Gear.name_of(id)])
		for sx: String in ["f", "m"]:
			var layer := "meshy_%s_%s" % [sx, Gear.meshy_of(id, sx == "f")]
			if String(def["sexes"]).contains(sx):
				_check(HeroSprites.has_layer(layer) or layer in KNOWN_MISSING_LAYERS, "no layer %s for %s" % [layer, id])
				worn[layer] = true
	for section: String in ["accessories"]:
		var items: Dictionary = Gear.data()[section]
		for base: String in items:
			if not (items[base] is Dictionary) or not (items[base] as Dictionary).has("meshy"):
				continue
			for sx: String in ["f", "m"]:
				var layer := "meshy_%s_%s" % [sx, Gear.meshy_of(base + ":cloth", sx == "f")]
				_check(HeroSprites.has_layer(layer), "%s names %s, which has no art" % [base, layer])
				worn[layer] = true
	for f: String in DirAccess.get_files_at(LAYERS):
		if not f.ends_with(".json") or not (f.begins_with("meshy_f_") or f.begins_with("meshy_m_")):
			continue
		var layer := f.get_basename()
		var piece_slot := layer.get_slice("_", layer.get_slice_count("_") - 1)
		if layer.contains("_hair_") or not (HeroLook.hero_data()["order"] as Array).has(piece_slot) or piece_slot in ["arms", "hair"]:
			continue  # (body, arms, hair and weapon layers are not pieces)
		_check(worn.has(layer) or layer in UNUSED_LAYERS, "the piece %s is worn by no outfit item" % layer)
	_check(HeroLook.outfits(true).size() >= 15 and HeroLook.outfits(false).size() >= 15, "outfits offered: %d f, %d m" % [HeroLook.outfits(true).size(), HeroLook.outfits(false).size()])
	_check(String((HeroLook.outfits(true)[0] as Dictionary)["id"]) == "common" and String((HeroLook.outfits(false)[0] as Dictionary)["id"]) == "common", "the default outfit is common")


## The stack: order body, feet, legs, arms, chest, neck, waist, hair, hands, ring, head; hair by head piece.
func stack() -> void:
	var ex := HeroSprites.has_layer
	_check(HeroLook.is_meshy(true) and HeroLook.is_meshy(false), "both builds draw the Meshy hero")
	var f := "meshy_f_"
	_eq(HeroLook.layers(HeroLook.dress({}, "common", true), true, "", ex), [f + "body", f + "common_feet", f + "common_legs", f + "arms", f + "common_chest",
		f + "common_waist", f + "hair_loose_ponytail_on_common", f + "common_hands", f + "common_head"], "female common")
	_eq(HeroLook.layers(HeroLook.dress({}, "plate", true), true, "", ex), [f + "body", f + "plate_feet", f + "plate_legs", f + "arms", f + "plate_chest",
		f + "plate_waist", f + "plate_hands", f + "plate_head"], "female plate: the helmet hides the hair")
	_eq(HeroLook.layers(HeroLook.dress({}, "magic", true), true, "", ex), [f + "body", f + "magic_legs", f + "arms", f + "hair_loose_ponytail_on_magic", f + "magic_head"],
		"female mystic (no mystic ring or necklace any more)")
	_eq(HeroLook.layers({"trinket": "amulet:gold_ore", "ring": "ring:gold_ore"}, true, "", ex), [f + "body", f + "arms", f + "magic_neck", f + "hair_loose_ponytail", f + "magic_ring"], "neck before hair, ring after")
	var m := "meshy_m_"
	_eq(HeroLook.layers(HeroLook.dress({}, "common", false), false, "", ex), [m + "body", m + "common_feet", m + "common_legs", m + "arms", m + "common_chest",
		m + "common_waist", m + "hair_short", m + "common_hands"], "male common: no head piece, the bare default hair")
	_eq(HeroLook.layers({"head": "outfit_gypsy_head:cloth"}, false, "", ex, "long"), [m + "body", m + "arms", m + "hair_long_on_gypsy", m + "gypsy_head"], "hair under a hood")
	_eq(HeroLook.layers({"head": "outfit_leather_head:cloth"}, false, "", ex, "long"), [m + "body", m + "arms", m + "leather_tier_2_head"], "no hair under a closed helmet")
	_eq(HeroLook.layers({"head": "outfit_farmer_head:cloth", "chest": "outfit_plate_chest:iron_ore"}, false, "", ex, "tousled"), [m + "body", m + "arms", m + "plate_chest", m + "hair_short_on_farmer", m + "farmer_head"],
		"outfit pieces draw their Meshy piece (per-build stem); an unknown style is the default")
	_eq(HeroLook.layers({"chest": "outfit_blacksmith_chest:cloth"}, true, "", ex), [f + "body", f + "arms", f + "hair_loose_ponytail"], "a piece with no art for the build is not drawn")
	var dressed := HeroLook.dress({"chest": "outfit_plate_chest:iron_ore", "trinket": "wisp_light:trinket"}, "gypsy", false)
	_check(dressed["chest"] == "outfit_plate_chest:iron_ore" and dressed["trinket"] == "wisp_light:trinket" and dressed["head"] == "outfit_gypsy_head:cloth", "an outfit keeps body armour and the trinket: %s" % dressed)
	_check(HeroLook.styles(false).size() == 6 and HeroLook.style_layer(false, "braids") == "meshy_m_hair_braids", "six male hair styles")
	HeroLook.use_meshy = false
	_check(HeroLook.layers({}, false)[0] == "hero_m_base", "off: the old stack")
	HeroLook.use_meshy = true


## The arms as two layers over the chest (the chest's own arm layers replace the bare ones), the one-arm pose sheets
## and the near-arm-on-top order (the art comes with the 2x batch: a made-up `has_art` stands for it).
func offhand_poses() -> void:
	var f := "meshy_f_"
	var made: Array = []
	for n: String in ["body", "arm_l", "arm_r", "common_chest", "common_chest_arm_l", "common_chest_arm_r", "common_hands", "common_hands_arm_l",
			"common_hands_arm_r", "common_waist", "common_head", "hair_loose_ponytail_on_common", "arm_l_torch", "arm_l_palm", "arm_r_focus",
			"common_chest_arm_l_torch", "common_chest_arm_r_focus", "arm_r_book"]:
		made.append(f + n)
	made.append_array(["meshy_torch", "meshy_torch_torch", "meshy_spell_focus", "meshy_spell_focus_focus", "meshy_spellbook", "meshy_spellbook_palm"])
	var has := func(l: String) -> bool: return made.has(l)
	var out := HeroLook.layers(HeroLook.dress({}, "common", true), true, "", has)
	_eq(out, [f + "body", f + "common_chest", f + "common_chest_arm_r", f + "common_chest_arm_l", f + "common_waist", f + "hair_loose_ponytail_on_common",
		f + "common_hands_arm_r", f + "common_hands_arm_l", f + "common_head"], "torso, then the chest's arms, the gloves over them")
	var bare := HeroLook.layers({}, true, "", has)
	_check(bare.has(f + "arm_r") and bare.has(f + "arm_l"), "no chest: the bare arms: %s" % [bare])
	var torch := HeroLook.layers(HeroLook.dress({}, "common", true), true, "", has, "", "torch")
	_check(torch.has(f + "common_chest_arm_l_torch") and torch.has(f + "common_chest_arm_r"), "torch class: the left sleeve in the torch pose: %s" % [torch])
	_check(HeroLook.offhand_pose("meshy_torch") == "torch" and HeroLook.offhand_pose("meshy_spellbook") == "palm" and HeroLook.offhand_pose("") == "", "the left hand's poses")
	var right := f + "common_chest_arm_r"
	var left := f + "common_chest_arm_l"
	_eq(HeroLook.pose_chain(right, "meshy_spell_focus", "", has), [right + "_focus", right], "the focus arm is the right one, casting from the plain sheet")
	_eq(HeroLook.pose_chain(left, "meshy_spell_focus", "", has), [], "a focus leaves the left arm alone")
	_eq(HeroLook.pose_chain(left, "meshy_spell_focus", "meshy_torch", has), [left + "_torch", left], "with a torch in the left")
	_eq(HeroLook.pose_chain(right, "meshy_spell_focus", "meshy_torch", has), [right + "_focus", right], "and the focus still in the right")
	_eq(HeroLook.pose_chain(f + "arm_r_book", "meshy_spell_focus", "meshy_spellbook", has), [f + "arm_r_focus", f + "arm_r_book", f + "arm_r"], "focus, the book cast, plain")
	_eq(HeroLook.pose_chain("meshy_torch", "meshy_spell_focus", "meshy_torch", has), ["meshy_torch_torch", "meshy_torch"], "the torch in its pose")
	_eq(HeroLook.pose_chain("meshy_spell_focus", "meshy_spell_focus", "meshy_torch", has), ["meshy_spell_focus_focus", "meshy_spell_focus"], "the focus over the right palm")
	_eq(HeroLook.pose_chain(right, "meshy_sword", "meshy_torch", has), [], "a sword arm keeps the plain sheet")
	# Facing NE, E, SE the right arm is near: drawn last, the far glove under the near sleeve.
	var names := ["body", "chest", "c_arm_r", "c_arm_l", "waist", "g_arm_r", "g_arm_l"]
	var drawn := func(row: int) -> Array: return HeroLook.arm_order(names, row).map(func(k: int) -> String: return names[k])
	_check(drawn.call(4) == ["body", "chest", "c_arm_l", "g_arm_l", "c_arm_r", "waist", "g_arm_r"], "east: %s" % [drawn.call(4)])
	_check(drawn.call(0) == ["body", "chest", "c_arm_r", "g_arm_r", "c_arm_l", "waist", "g_arm_l"], "west: %s" % [drawn.call(0)])


## Weapon class animations first, attack fallbacks, the weapon layer and old sheets of another scale.
func sprites() -> void:
	var meta := {"anims": {"stance": [], "stance_1h": [], "run": [], "slash": [], "heavy": [], "cast": []}}
	_check(HeroSprites._source(meta, "stance", "meshy_sword", "1h") == "stance_1h", "the class's own stance first")
	_check(HeroSprites._source(meta, "stance", "", "pole") == "stance" and HeroSprites._source(meta, "run", "meshy_sword", "1h") == "run", "else the plain one")
	_check(HeroSprites._source(meta, "swing", "meshy_sword", "1h") == "slash", "the sword slashes")
	_check(HeroSprites._source(meta, "swing", "battle_axe", "1h") == "slash" and HeroSprites._source(meta, "swing", "dagger", "1h") == "slash", "the battle axe and the dagger slash")
	_check(HeroSprites._source(meta, "swing", "meshy_f_pickaxe", "1h") == "heavy" and HeroSprites._source(meta, "swing", "meshy_f_bardiche", "pole") == "heavy", "an old sheet: the heavy swing stands in")
	_check(HeroSprites._source(meta, "cast", "meshy_f_spell_focus", "1h") == "cast" and HeroSprites._source(meta, "swing", "meshy_f_smith_hammer", "1h") == "slash", "an old sheet: focus casts, the hammer slashes")
	var next := {"anims": {"slash": [], "heavy": [], "cast": [], "focus": [], "swing": [], "chop_2h": [], "heavy_2h": [], "hammer": []}}
	var own := {"wood_axe": "swing", "pickaxe": "chop_2h", "smith_hammer": "hammer", "bardiche": "heavy_2h", "quarterstaff": "heavy_2h",
		"magic_staff": "heavy_2h", "spell_focus": "focus", "wand": "cast", "battle_axe": "slash", "spear": "slash", "mace": "slash"}
	for w: String in own:
		_check(HeroSprites._source(next, "swing", "meshy_f_" + w, "1h") == own[w], "%s plays %s" % [w, own[w]])
	_check(HeroSprites._source(next, "swing", "meshy_m_pickaxe", "torch", "meshy_m_torch") == "swing", "a pick with a torch: the one-handed swing")
	_check(HeroSprites._source(next, "cast", "meshy_f_spell_focus", "1h") == "focus" and HeroSprites._source(next, "cast", "meshy_f_sword", "1h") == "cast", "the focus casts with its own clip")
	_check(HeroLook.effective_class("meshy_f_sword", "meshy_f_torch") == "torch", "a torch in the off hand is its own class")
	var counts: Dictionary = HeroSprites.anim_config()["frames"]
	_check(int(counts["stance"]) == 10 and int(counts["die"]) == 36 and int(counts["shoot"]) == 32 and int(counts["cast"]) == 40, "the owner's frame table")
	_check(HeroSprites._source(meta, "cast", "", "") == "cast", "cast")
	_check(HeroLook.class_of_layer("meshy_sword") == "1h" and HeroLook.class_of_layer("") == "unarmed" and Gear.weapon_class("bow:logs") == "bow" and Gear.weapon_class("bardiche:iron_ore") == "pole", "weapon classes")
	_check(HeroLook.weapon_layer(true, "sword:iron_ore") in ["meshy_f_sword", "meshy_sword"] and HeroLook.weapon_layer(true, "cloak:cloth") == "", "the sword's Meshy layer; no art: none")
	var axe := HeroLook.weapon_layer(true, "", "battle_axe")
	_check(axe == "" or axe.ends_with("wood_axe"), "a held woodaxe draws the wood axe (%s)" % axe)
	var layers := HeroLook.layers(HeroLook.dress({}, "common", true), true, "", HeroSprites.has_layer)
	var frames := HeroSprites.build(layers, "meshy_f_sword")
	_check(frames.has_meta("voxel") and frames.get_frame_count("stance_s") == 8 and frames.get_frame_count("run_se") == 16 and frames.get_frame_count("swing_s") == 12,
		"female common with a sword: stance 8, run 16, swing 12 (%s)" % frames.get_animation_names().size())
	for a in ["block", "die", "cast", "shoot"]:
		_check(frames.has_animation(a + "_n"), "the Meshy hero has %s" % a)
	# Lead-in / lead-out clips between the stance and the actions (data/hero_anim.json).
	for kind in ["swing", "block", "cast", "shoot", "die", "run", "walk"]:
		_check(frames.has_animation("lead_in_%s_s" % kind) and frames.get_frame_count("lead_in_%s_s" % kind) == ((HeroSprites.anim_config()["leads"][kind]["in"]) as Array).size(), "a lead-in for %s" % kind)
	_check(frames.get_frame_count("lead_out_swing_s") == 2 and frames.has_animation("lead_out_run_s") and not frames.has_animation("lead_out_die_s"), "lead-outs: two after a swing, none after dying")
	_check(not frames.get_animation_loop("lead_in_run_s") and not frames.get_animation_loop("lead_out_swing_s"), "lead clips play once")
	_check(HeroSprites.lead_between(frames, "stance_s", "run_s") == "lead_in_run_s" and HeroSprites.lead_between(frames, "swing_ne", "stance_ne") == "lead_out_swing_ne", "lead clips between stance and an action")
	_check(HeroSprites.lead_between(frames, "run_s", "swing_s") == "" and HeroSprites.lead_between(frames, "swing_s", "swing_s") == "" and HeroSprites.lead_between(frames, "stance_s", "sit_s") == "" and HeroSprites.lead_between(frames, "lead_in_run_s", "run_s") == "",
		"no lead between two actions, for the same clip, for a clip with none, or from a lead")
	if frames.has_meta("head3"):
		var track: Dictionary = (frames.get_meta("head3") as Dictionary)["track"]
		_check((track.get("lead_in_swing_s", []) as Array).size() == 2 and (track.get("lead_out_swing_s", []) as Array).size() == 2, "the lead clips carry head places")
	var with_old := HeroSprites.build(layers, "sword", HeroSprites.COLUMNS, "shield")
	_check(with_old.get_frame_count("swing_s") == 12, "an old weapon sheet (another scale) is left out, the look still builds")
	HeroSprites.clear_caches()
	# Exact markers: a soft edge over a marked pixel is no zone; uncovered and own markers stay exact.
	var base := Image.create(3, 1, false, Image.FORMAT_RGBA8)
	base.fill(Color8(200, 150, 120, 248))
	var base_mask := Image.create(3, 1, false, Image.FORMAT_RGBA8)
	base_mask.fill(Color(1, 1, 1, 1))
	var top := Image.create(3, 1, false, Image.FORMAT_RGBA8)
	top.set_pixel(1, 0, Color8(40, 40, 200, 128))  # a soft edge
	top.set_pixel(2, 0, Color8(40, 40, 200, 254))  # a marked voxel
	var top_mask := Image.create(3, 1, false, Image.FORMAT_RGBA8)
	top_mask.set_pixel(2, 0, Color(1, 1, 1, 1))
	var parts := [[{"images": [base], "mask_images": [base_mask]}, [0, 0, 0, 3, 1], Rect2i(0, 0, 3, 1)],
		[{"images": [top], "mask_images": [top_mask]}, [0, 0, 0, 3, 1], Rect2i(0, 0, 3, 1)]]
	var out := HeroSprites._compose_sealed(parts, Rect2i(0, 0, 3, 1))
	var a := [out.get_pixel(0, 0).a8, out.get_pixel(1, 0).a8, out.get_pixel(2, 0).a8]
	_check(a == [248, 255, 254], "markers after composing: uncovered skin 248, soft edge 255 (no zone), own marker 254: %s" % [a])
	_check(out.get_pixel(1, 0).b8 > 120 and out.get_pixel(1, 0).r8 < 160, "the soft edge is blended (%s)" % out.get_pixel(1, 0))


## A layer that lacks an anim draws its stance or slash; the blend frame is a dither of the two poses with exact markers.
func anim_fallback_and_blend() -> void:
	_check(HeroSprites.anim_fallback({"anims": {"slash": [], "run": []}}) == "slash" and HeroSprites.anim_fallback({"anims": {"slash": [], "stance": []}}) == "stance" and HeroSprites.anim_fallback({"anims": {}}) == "", "fallback: stance, else slash, else none")
	var a := Image.create(8, 8, false, Image.FORMAT_RGBA8)
	a.fill(Color8(200, 0, 0, 254))
	var b := Image.create(8, 8, false, Image.FORMAT_RGBA8)
	b.fill(Color8(0, 0, 200, 253))
	var r := HeroSprites.blend_frames(["stance", 0, 0, a, 0, 0], ["swing", 0, 0, b, 4, 0], 0.5)
	var img: Image = r[3]
	_check(img.get_size() == Vector2i(12, 8) and int(r[4]) == 0 and int(r[5]) == 0, "the blend frame spans both poses: %s" % img.get_size())
	var seen := {}
	var from_b := 0
	for y in 8:
		for x in range(4, 8):
			if img.get_pixel(x, y).a8 == 253:
				from_b += 1
	for y in 8:
		for x in 12:
			seen[img.get_pixel(x, y).a8] = true
	_check(from_b == 16 and seen.keys().all(func(v: int) -> bool: return v in [0, 253, 254]), "half of the shared pixels come from each pose and the markers stay exact (%d, %s)" % [from_b, seen.keys()])
	var lo := HeroSprites.blend_frames(["a", 0, 0, a, 0, 0], ["b", 0, 0, b, 0, 0], 0.25)[3] as Image
	var hi := HeroSprites.blend_frames(["a", 0, 0, a, 0, 0], ["b", 0, 0, b, 0, 0], 0.75)[3] as Image
	var count := func(im: Image) -> int:
		var n := 0
		for y in 8:
			for x in 8:
				n += 1 if im.get_pixel(x, y).a8 == 253 else 0
		return n
	_check(int(count.call(lo)) == 16 and int(count.call(hi)) == 48, "a quarter and three quarters of the second pose (%d, %d of 64)" % [count.call(lo), count.call(hi)])


## Every layer of every kept outfit piece has all 10 anims. Gaps do not fail the suite: they are written to
## docs/plans/anim_gaps.txt (a piece with a gap draws its stance or slash there: HeroSprites.anim_fallback).
func anim_gaps() -> void:
	var all10: Array = HeroSprites.anim_config()["anims_all"]
	_check(all10.size() == 9, "nine anims")
	var gaps: Array[String] = []
	var checked := 0
	var seen := {}
	var pieces: Dictionary = Gear.data()["outfit_pieces"].duplicate()
	for a: String in ["ring", "amulet"]:
		pieces[a] = Gear.data()["accessories"][a]
	for id: String in pieces:
		for sx: String in ["f", "m"]:
			if not String(pieces[id].get("sexes", "fm")).contains(sx):
				continue
			var layer := "meshy_%s_%s" % [sx, Gear.meshy_of(id + ":cloth", sx == "f")]
			if seen.has(layer) or not HeroSprites.has_layer(layer):
				continue
			seen[layer] = true
			var f := FileAccess.open(LAYERS + layer + ".json", FileAccess.READ)
			var anims: Dictionary = (JSON.parse_string(f.get_as_text()) as Dictionary).get("anims", {})
			checked += 1
			var missing: Array[String] = []
			for n: String in all10:
				if not anims.has(n):
					missing.append(n)
			if not missing.is_empty():
				gaps.append("%s: lacks %d: %s" % [layer, missing.size(), ", ".join(missing)])
			_check(anims.has("stance") or anims.has("slash"), "%s has a stance or slash to fall back on" % layer)
	gaps.sort()
	var out := FileAccess.open(ProjectSettings.globalize_path("res://docs/plans/anim_gaps.txt"), FileAccess.WRITE)
	if out != null:
		out.store_string("Layers of kept outfit pieces (and Ring, Amulet) that lack some of the 10 anims (%s).\nWritten by the test 'meshy look: every layer has all 10 anims' (tests/test_meshy_look.gd anim_gaps); a layer with a gap draws its stance or slash frame there (HeroSprites.anim_fallback). Render the missing anims, then this list shrinks.\nChecked %d layers, %d with gaps.\n\n%s\n" % [", ".join(all10), checked, gaps.size(), "\n".join(gaps)])
	_check(checked >= 80, "layers checked: %d" % checked)


## The hero: Meshy layers, the weapon layer, tints by zone, wearing an outfit.
func hero() -> void:
	var h := Hero.new()
	h.female = true
	h.equipment = {"weapon": "sword:iron_ore", "chest": "outfit_plate_chest:mithril_ore", "legs": "outfit_plate_legs:mithril_ore"}
	_check(h._look_layers()[0] == "meshy_f_body" and h._look_layers().has("meshy_f_plate_chest"), "the hero draws the Meshy layers: %s" % [h._look_layers()])
	_check(h._weapon_layer() in ["meshy_f_sword", "meshy_sword"], "the sword in hand (%s)" % h._weapon_layer())
	var t := h.gear_tints()
	_check(t.has("armor") and t.has("weapon") and not t.has("legs"), "Meshy tints: chest metal on zone 254 ('armor'), leggings metal on 253 ('weapon'): %s" % [t.keys()])
	h.wear_outfit("nomad")
	_check(h.equipment["chest"] == "outfit_plate_chest:mithril_ore" and h.equipment["head"] == "outfit_nomad_head:cloth", "an outfit over armour")
	h.free()


## The head sprite (docs/plans/handoff_head.md): hair and head pieces map to their 3x head layers, the body to its
## head-less sheet; a look with them carries the head frames (8 directions x pitches) and a head place for each body
## frame, and fit() puts a HeadSprite (a third of the size, the body's tint) on the body.
func head() -> void:
	_check(HeroSprites.head3_of("meshy_f_hair_loose_ponytail_on_common", "meshy_f_") == "meshy_f_head3_hair_loose_ponytail_on_common", "hair -> head3 hair")
	_check(HeroSprites.head3_of("meshy_m_leather_head", "meshy_m_") == "meshy_m_head3_leather" and HeroSprites.head3_of("meshy_m_leather_chest", "meshy_m_") == "", "head piece -> head3 piece, others stay")
	if not (HeroSprites.has_layer("meshy_f_body_h3") and HeroSprites.has_layer("meshy_f_head3_bald")):
		_check(true, "no head sprite sheets yet")
		return
	var layers := HeroLook.layers(HeroLook.dress({}, "common", true), true, "", HeroSprites.has_layer)
	var split: Array[String] = layers.duplicate()
	var heads := HeroSprites.head3_split(split)
	_check(split[0] == "meshy_f_body_h3" and heads[0] == "meshy_f_head3_bald", "the head-less body and the bald head: %s %s" % [split, heads])
	_check(not split.any(func(l: String) -> bool: return l.contains("hair_") or l.ends_with("_head")), "no hair or head piece left in the body stack: %s" % [split])
	var frames := HeroSprites.build(layers, "")
	_check(frames.has_meta("head3") and frames.has_animation("head3_s") and frames.get_frame_count("head3_s") == 5, "8 x 5 head frames")
	var p := HeadSprite.place(frames, &"stance_s", 0)
	_check(p.size() == 5 and float(p[1]) < -40.0, "the head sits on the neck, above the feet: %s" % [p])
	var sprite := AnimatedSprite2D.new()
	sprite.sprite_frames = frames
	sprite.animation = &"run_se"
	HeroSprites.fit(sprite)
	var h := sprite.get_node_or_null(HeadSprite.NODE) as HeadSprite
	_check(h != null and h.visible and is_equal_approx(h.scale.x, 1.0 / 3.0) and h.use_parent_material, "the head sprite follows the body")
	sprite.free()
	HeroSprites.head3 = false
	var old := HeroSprites.build(layers, "")
	HeroSprites.head3 = true
	_check(not old.has_meta("head3"), "head3 off: the one-sheet look")
	HeroSprites.clear_caches()


## Weapon layers and classes: every gear weapon, tool and off-hand item that names a Meshy stem resolves to existing
## sheets for both sexes; a class (bow, shield, pole, book) swaps in the class sheets of the arms and pieces; the
## angler's sheets exist and the fishing pose is built while a rod is held.
func classes() -> void:
	var d := Gear.data()
	var stems := {}
	for section: String in ["weapons", "tools", "accessories", "spellbooks"]:
		for base: String in d[section]:
			var def: Variant = d[section][base]
			if not (def is Dictionary) or String((def as Dictionary).get("meshy", "")) == "":
				continue
			stems[String(def["meshy"])] = true
			var id: String = base if section == "tools" else ("spellbook:" + base if section == "spellbooks" else base + ":iron_ore")
			var off: bool = section == "spellbooks" or String((def as Dictionary).get("slot", "")) == "offhand"
			for female: bool in [true, false]:
				var layer := HeroLook.offhand_layer(female, id) if off else HeroLook.weapon_layer(female, id)
				_check(layer.begins_with(HeroLook.meshy_prefix(female)) and HeroSprites.has_layer(layer), "%s has no %s layer (%s)" % [base, "f" if female else "m", layer])
	for st: String in ["sword", "dagger", "mace", "spear", "battle_axe", "magic_staff", "spell_focus", "wand", "pickaxe", "wood_axe", "smith_hammer", "fishing_rod", "bardiche", "quarterstaff", "bow", "quiver", "wooden_shield", "plate_shield", "spellbook"]:
		_check(stems.has(st), "no gear item uses the %s layer" % st)
		for pre: String in ["meshy_f_", "meshy_m_"]:
			_check(HeroSprites.has_layer(pre + st), "no sheet %s%s" % [pre, st])
	_check(Gear.weapon_class("wand:iron_ore") == "1h" and Gear.weapon_class("bow:logs") == "bow" and Gear.weapon_class("quarterstaff:logs") == "pole", "weapon classes of items")
	var bow := "meshy_f_bow"
	var shield := HeroLook.offhand_layer(true, "shield:iron_ore")
	var book := HeroLook.offhand_layer(false, "spellbook:ember_codex:cloth")
	_check(shield == "meshy_f_plate_shield" and book in ["meshy_m_spellbook", ""], "off-hand layers: %s %s" % [shield, book])
	_check(HeroLook.effective_class(bow, "meshy_f_quiver") == "bow" and HeroLook.effective_class("meshy_f_sword", shield) == "shield" and HeroLook.effective_class("meshy_f_sword", "meshy_f_spellbook") == "book"
		and HeroLook.effective_class("meshy_f_quarterstaff", shield) == "pole" and HeroLook.effective_class("meshy_f_sword", "") == "1h" and HeroLook.effective_class("", "") == "unarmed", "effective classes")
	var ex := HeroSprites.has_layer
	for female: bool in [true, false]:
		var pre := HeroLook.meshy_prefix(female)
		var eq := HeroLook.dress({}, "common", female)
		var plain := HeroLook.layers(eq, female, "", ex)
		for cls: String in HeroLook.CLASS_SHEETS:
			if cls == "torch" and not ex.call(pre + "arms_torch"):
				continue  # (its arms sheet comes with the 2x batch; until then the plain arms)
			var l := HeroLook.layers(eq, female, "", ex, "", cls)
			_check(l.size() == plain.size() and l.has(pre + "arms_" + cls) and not l.has(pre + "arms"), "%s arms of the %s class: %s" % [pre, cls, l])
			for x in l:
				_check(ex.call(x), "layer %s exists" % x)
		_check(HeroLook.layers(eq, female, "", ex, "", "1h") == plain and HeroLook.layers(eq, female, "", ex, "", "unarmed") == plain, "1h and unarmed use the plain sheets")
		for f: String in ["body_h3_fish", "arms_fish", "fishing_rod_fish"]:
			_check(ex.call(pre + f), "angler sheet %s%s" % [pre, f])
	# Builds: the class arms with the plain sheets for the anims they lack; the angler's anims while a rod is held.
	var f_layers := HeroLook.layers(HeroLook.dress({}, "common", true), true, "", ex, "", "bow")
	var fr := HeroSprites.build(f_layers, "meshy_f_bow", HeroSprites.COLUMNS, "meshy_f_quiver")
	_check(fr.has_animation("shoot_s") and fr.has_animation("stance_s") and fr.has_animation("die_s") and fr.has_animation("swing_s"), "female bow: shoot, stance, die (plain arms), swing")
	HeroSprites.clear_caches()
	var m_layers := HeroLook.layers(HeroLook.dress({}, "common", false), false, "", ex, "", "shield")
	var mr := HeroSprites.build(m_layers, "meshy_m_sword", HeroSprites.COLUMNS, "meshy_m_plate_shield")
	_check(mr.has_animation("block_se") and mr.has_animation("swing_n") and mr.has_animation("run_w") and mr.has_animation("fish_wait_s") == false, "male shield: block, swing, run, no angler pose without a rod")
	HeroSprites.clear_caches()
	var rod := HeroSprites.build(HeroLook.layers(HeroLook.dress({}, "common", false), false, "", ex), "meshy_m_fishing_rod")
	for a in ["fish", "fish_wait", "fish_nibble", "fish_fight", "fish_hoist", "fish_carry", "stance", "run"]:
		_check(rod.has_animation(a + "_se"), "male angler has %s" % a)
	_check(rod.has_meta("head3") and rod.has_animation("head3_s"), "the angler keeps the head sprite")
	HeroSprites.clear_caches()
	var plain_fr := HeroSprites.build(HeroLook.layers(HeroLook.dress({}, "common", true), true, "", ex), "meshy_f_sword")
	_check(not plain_fr.has_animation("fish_wait_s"), "a sword is no rod")
	HeroSprites.clear_caches()
	# A missing sheet is no error: an unknown class and an unknown weapon layer fall back to the plain look.
	_check(HeroLook.layers({}, true, "", ex, "", "nonsense") == HeroLook.layers({}, true, "", ex), "an unknown class: the plain sheets")
	var odd := HeroSprites.build(HeroLook.layers({}, true, "", ex), "meshy_f_no_such_weapon")
	_check(odd.has_animation("stance_s"), "an unknown weapon layer is left out")
	HeroSprites.clear_caches()
