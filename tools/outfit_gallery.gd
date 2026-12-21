extends SceneTree
## Dev: worn outfits of both sexes as the game draws them (layers, tints, masks), one sheet per
## animation: build/shots/outfits_<anim>.png. Columns: outfits, rows: male and female, each facing
## the front and the back. Prints how long each outfit takes to build.
##   Godot --path . --resolution 1600x900 --script res://tools/outfit_gallery.gd

const OUTFITS: Array[Dictionary] = [
	{},
	{"chest": "outfit_common_chest:cloth", "legs": "outfit_common_legs:cloth", "feet": "outfit_common_feet:cloth", "hands": "outfit_common_hands:cloth", "head": "outfit_leather_head:leather", "weapon": "dagger:iron_ore"},
	{"chest": "outfit_leather_chest:leather", "legs": "outfit_leather_legs:leather", "feet": "outfit_leather_feet:leather", "hands": "outfit_leather_hands:leather", "weapon": "bow:logs"},
	{"chest": "outfit_plate_chest:iron_ore", "legs": "outfit_plate_legs:iron_ore", "feet": "outfit_plate_feet:iron_ore", "hands": "outfit_plate_hands:iron_ore", "weapon": "sword:iron_ore"},
	{"chest": "outfit_plate_chest:mithril_ore", "legs": "outfit_plate_legs:copper_ore", "feet": "outfit_plate_feet:mithril_ore", "hands": "outfit_plate_hands:copper_ore", "weapon": "sword:copper_ore"},
	{"chest": "outfit_mage_chest:cloth", "feet": "outfit_mage_feet:cloth", "hands": "outfit_common_hands:cloth", "weapon": "quarterstaff:logs"},
	{"chest": "outfit_mage_chest:cloth", "legs": "outfit_fancy2_legs:cloth", "feet": "outfit_common_feet:cloth"},
	{"chest": "outfit_fancy2_chest:cloth", "feet": "outfit_common_feet:cloth", "hands": "outfit_common_hands:cloth"},
	{"chest": "outfit_fancy_chest:cloth", "legs": "outfit_plate_legs:iron_ore", "feet": "outfit_leather_feet:leather", "hands": "outfit_plate_hands:iron_ore", "head": "outfit_leather_head:leather", "weapon": "mace:iron_ore"},
	{"chest": "outfit_leather_chest:leather", "legs": "outfit_mage_legs:cloth", "feet": "outfit_plate_feet:iron_ore"},
]


func _initialize() -> void:
	get_root().content_scale_mode = Window.CONTENT_SCALE_MODE_DISABLED
	var root := Node2D.new()
	get_root().add_child(root)
	var bg := ColorRect.new()
	bg.color = Color(0.33, 0.36, 0.27)
	bg.size = Vector2(3000, 2000)
	root.add_child(bg)
	var sprites: Array[AnimatedSprite2D] = []
	for i in OUTFITS.size():
		for row in 4:
			var eq := OUTFITS[i]
			var sp := AnimatedSprite2D.new()
			var t := Time.get_ticks_msec()
			sp.sprite_frames = HeroSprites.build_cached(HeroLook.layers(eq, row >= 2, "", HeroSprites.has_layer), Gear.layer(String(eq.get("weapon", ""))))
			if row % 2 == 0:
				print("%s outfit %d built in %d ms" % ["female" if row >= 2 else "male", i, Time.get_ticks_msec() - t])
			HeroSprites.fit(sp)
			var s := 2.4
			sp.scale *= s
			sp.position = Vector2(80 + i * 160, 200 + row * 222)
			root.add_child(sp)
			var tints := {}
			for slot in HeroSprites.TINT_SLOTS:
				var c := Hero.ore_colors(String(eq.get(slot, "")))
				if c[0].a > 0.0:
					tints[slot] = c
			HeroSprites.set_tints(sp, tints)
			sp.set_meta("dir", HeroSprites.DIR_NAMES[5 if row % 2 == 0 else 1])
			sprites.append(sp)
	DirAccess.make_dir_recursive_absolute("res://build/shots")
	for anim: String in ["stance", "run", "swing"]:
		for sp in sprites:
			var n := "%s_%s" % [anim, sp.get_meta("dir")]
			if sp.sprite_frames.has_animation(n):
				sp.play(n)
				sp.pause()
				sp.frame = 0 if anim == "stance" else 2
		await create_timer(0.3).timeout
		get_root().get_texture().get_image().save_png(ProjectSettings.globalize_path("res://build/shots/outfits_%s.png" % anim))
	quit()
