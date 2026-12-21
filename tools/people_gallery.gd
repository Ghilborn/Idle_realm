extends SceneTree
## Dev: townsfolk as the game draws them (PeopleLook), and the hero in each hair style with other
## hair and skin colours: build/shots/people_<stance|run>.png.
##   Godot --path . --resolution 1760x1180 --script res://tools/people_gallery.gd

const ROLES: Array[String] = ["resident", "resident", "patron", "blacksmith", "carpenter", "tailor", "farmer", "alchemist", "noble", "priest", "guard"]


func _initialize() -> void:
	get_root().content_scale_mode = Window.CONTENT_SCALE_MODE_DISABLED
	var root := Node2D.new()
	get_root().add_child(root)
	var bg := ColorRect.new()
	bg.color = Color(0.33, 0.36, 0.27)
	bg.size = Vector2(3000, 2000)
	root.add_child(bg)
	var sprites: Array[AnimatedSprite2D] = []
	for i in ROLES.size():
		for row in 4:
			var role := "king" if i == 2 and row == 0 else ROLES[i]
			var look := PeopleLook.townsperson(role, row % 2 == 1, "longsword", 100 * row + i * 7 + 3)
			var sp := AnimatedSprite2D.new()
			sp.sprite_frames = HeroSprites.build_cached([String(look["outfit"])] as Array[String], String(look["weapon"]), HeroSprites.WALK_ONLY_COLUMNS)
			_place(root, sp, i, row)
			PeopleLook.dress(sp, look)
			sp.set_meta("dir", HeroSprites.DIR_NAMES[5 if row < 2 else [7, 1, 3][i % 3]])
			sprites.append(sp)
	var eqs: Array[Dictionary] = [{}, {"chest": "outfit_common_chest:cloth", "legs": "outfit_common_legs:cloth", "feet": "outfit_common_feet:cloth", "head": "outfit_leather_head:leather"},
		{"chest": "outfit_plate_chest:copper_ore", "legs": "outfit_plate_legs:iron_ore", "feet": "outfit_plate_feet:iron_ore"}]
	var d := PeopleLook.data()
	for i in ROLES.size():
		var female := i % 2 == 1
		var st := PeopleLook.styles(female)
		var eq := eqs[i / 4]
		var sp := AnimatedSprite2D.new()
		sp.sprite_frames = HeroSprites.build_cached(HeroLook.layers(eq, female, "", HeroSprites.has_layer, String(st[(i / 2) % st.size()]["id"])), "")
		_place(root, sp, i, 4)
		var tints := {"hair": [Color(String(d["hair_colors"][(i + 3) % 7]))], "skin": [Color(String(d["skin_colors"][(i + 1) % 5]))]}
		for slot in HeroSprites.TINT_SLOTS:
			var c := Hero.ore_colors(String(eq.get(slot, "")))
			if c[0].a > 0.0:
				tints[slot] = c
		HeroSprites.set_tints(sp, tints)
		sp.set_meta("dir", HeroSprites.DIR_NAMES[5])
		sprites.append(sp)
	DirAccess.make_dir_recursive_absolute("res://build/shots")
	for anim: String in ["stance", "run"]:
		for sp in sprites:
			sp.animation = "%s_%s" % [anim, sp.get_meta("dir")]
			sp.frame = 0 if anim == "stance" else 3
		await create_timer(0.5).timeout
		get_root().get_texture().get_image().save_png(ProjectSettings.globalize_path("res://build/shots/people_%s.png" % anim))
	quit()


func _place(root: Node2D, sp: AnimatedSprite2D, i: int, row: int) -> void:
	HeroSprites.fit(sp)
	sp.scale *= 2.4
	sp.position = Vector2(80 + i * 160, 205 + row * 235)
	root.add_child(sp)
