extends SceneTree
## Dev: the Meshy hero of both sexes in each weapon class (bow, shield, pole, book, 1h) and fishing, as the game builds
## the look (HeroLook class sheets, HeroSprites class fallbacks and angler sheets): build/shots/classes.png.
##   Godot --path . --resolution 1500x900 --script res://tools/class_gallery.gd

const CASES: Array[Dictionary] = [
	{"w": "meshy_%s_bow", "o": "meshy_%s_quiver", "cls": "bow", "anim": "shoot", "frame": 6},
	{"w": "meshy_%s_sword", "o": "meshy_%s_plate_shield", "cls": "shield", "anim": "block", "frame": 4},
	{"w": "meshy_%s_bardiche", "o": "", "cls": "pole", "anim": "swing", "frame": 5},
	{"w": "meshy_%s_magic_staff", "o": "meshy_%s_spellbook", "cls": "book", "anim": "cast", "frame": 5},
	{"w": "meshy_%s_sword", "o": "", "cls": "", "anim": "swing", "frame": 5},
	{"w": "meshy_%s_fishing_rod", "o": "", "cls": "", "anim": "fish_fight", "frame": 2},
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
	for sx in 2:
		var female := sx == 0
		for i in CASES.size():
			var c := CASES[i]
			var pre := "f" if female else "m"
			var eq := HeroLook.dress({}, "plate", female)
			var weapon := String(c["w"]) % pre
			var off := String(c["o"]) % pre if String(c["o"]) != "" else ""
			var sp := AnimatedSprite2D.new()
			sp.sprite_frames = HeroSprites.build(HeroLook.layers(eq, female, "", HeroSprites.has_layer, "", String(c["cls"])), weapon, HeroSprites.COLUMNS, off)
			HeroSprites.fit(sp)
			sp.scale *= 2.6
			sp.position = Vector2(120 + i * 240, 300 + sx * 400)
			root.add_child(sp)
			var n := "%s_%s" % [c["anim"], "se"]
			if sp.sprite_frames.has_animation(n):
				sp.play(n)
				sp.pause()
				sp.frame = mini(int(c["frame"]), sp.sprite_frames.get_frame_count(n) - 1)
			else:
				print("missing ", n)
			sprites.append(sp)
	await create_timer(0.5).timeout
	DirAccess.make_dir_recursive_absolute("res://build/shots")
	get_root().get_texture().get_image().save_png(ProjectSettings.globalize_path("res://build/shots/classes.png"))
	quit()
