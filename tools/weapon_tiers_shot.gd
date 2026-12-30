extends SceneTree
## The tiered weapons in the hero's hands, drawn by the game's own 3D hero:
##   Godot --path . --resolution 320x240 --script res://tools/weapon_tiers_shot.gd -- <out.png> <tier 1-4> [material, default iron_ore]
## Rows: standing (female), attacking (male).

const RES := 384
const SHOWN := [["dagger", ""], ["sword", "shield"], ["battle_axe", ""], ["mace", ""], ["spear", ""], ["bardiche", ""], ["quarterstaff", ""], ["mage_staff", ""], ["bow", "quiver"], ["wand", "spellbook:apprentice_primer"], ["spell_focus", "spellbook:apprentice_primer"], ["", "shield"], ["", "quiver"]]


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	(Gear.data()["weapon_tiers"] as Dictionary)["shown"] = int(args[1])
	var ore := ":" + (args[2] if args.size() > 2 else "iron_ore")
	var sheet := Image.create_empty(RES * SHOWN.size(), RES * 2, false, Image.FORMAT_RGBA8)
	sheet.fill(Color("5c6b4a"))
	var figs: Array[Hero3DSprite] = []
	for row in 2:
		for i in SHOWN.size():
			var h := Hero3DSprite.new()
			root.add_child(h)
			h.apply_quality_tier(4)
			h.set_resolution(RES)
			h._viewport.msaa_3d = Viewport.MSAA_4X
			var worn := HeroLook.dress({}, "leather_tier_2", row == 0)
			var w := String(SHOWN[i][0])
			var o := String(SHOWN[i][1])
			worn["weapon"] = w + ore if w != "" else ""
			worn["offhand"] = (o + ore if o == "shield" else o + ":leather" if o == "quiver" else o) if o != "" else ""
			h.apply_look(row == 0, worn, "" if row == 0 else "short", "e5c4a1", "57381f", "")
			h.set_facing(5 if row == 0 else 6)
			if o == "quiver" and w == "":
				h.set_facing(1 + row)  # from behind
			h.set_process(false)
			var clip := "Stand_and_Drink"
			if row == 1 and w != "":
				clip = "shoot" if w == "bow" else "focus" if w == "spell_focus" else "Right_Hand_Sword_Slash"
			h._anim_player.play(clip, 0.0)
			h._anim_player.seek(0.2 if clip == "Stand_and_Drink" else h._anim_player.get_animation(clip).length * 0.42, true)
			h._anim_player.pause()
			figs.append(h)
	for k in 4:
		await process_frame
	await RenderingServer.frame_post_draw
	for i in figs.size():
		var img := figs[i]._viewport.get_texture().get_image()
		img.convert(Image.FORMAT_RGBA8)
		sheet.blend_rect(img, Rect2i(0, 0, img.get_width(), img.get_height()), Vector2i(i % SHOWN.size() * RES, i / SHOWN.size() * RES))
	sheet.save_png(args[0])
	print("SHOT ", args[0])
	quit()
