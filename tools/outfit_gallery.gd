extends SceneTree
## Dev: worn outfits of both sexes as the game draws them (layers, tints, masks), one sheet per
## animation: build/shots/outfits_<anim>.png. Columns: outfits, rows: male and female, each facing
## the front and the back. Prints how long each outfit takes to build.
##   Godot --path . --resolution 1600x900 --script res://tools/outfit_gallery.gd

const OUTFITS: Array[Dictionary] = [
	{},
	{"shirt": "traveller_shirt:cloth", "legs": "traveller_legwear:cloth", "feet": "boots:leather", "hands": "gloves:leather", "head": "cap:leather", "weapon": "dagger:iron_ore"},
	{"armor": "leather_armor:leather", "legs": "leather_legs:leather", "feet": "leather_boots:leather", "hands": "leather_gloves:leather", "weapon": "longbow:wood"},
	{"armor": "steel_armor:iron_ore", "legs": "plate_legs:iron_ore", "feet": "plate_boots:iron_ore", "hands": "plate_gloves:iron_ore", "weapon": "longsword:iron_ore"},
	{"armor": "steel_armor:mithril_ore", "legs": "plate_legs:copper_ore", "feet": "plate_boots:mithril_ore", "hands": "plate_gloves:copper_ore", "weapon": "longsword:copper_ore"},
	{"armor": "cloth_armor:cloth", "feet": "mage_boots:cloth", "hands": "mage_gloves:cloth", "weapon": "staff:wood"},
	{"shirt": "mage_shirt:cloth", "legs": "noble_legwear:cloth", "feet": "boots:leather"},
	{"armor": "noble_attire:cloth", "feet": "noble_boots:leather", "hands": "noble_gloves:leather"},
	{"shirt": "noble_shirt:cloth", "legs": "plate_legs:iron_ore", "feet": "leather_boots:leather", "hands": "plate_gloves:iron_ore", "head": "cap:leather", "weapon": "mace:iron_ore"},
	{"armor": "leather_armor:leather", "shirt": "traveller_shirt:cloth", "legs": "mage_legwear:cloth", "feet": "plate_boots:iron_ore"},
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
