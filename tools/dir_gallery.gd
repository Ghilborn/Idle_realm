extends SceneTree
## Dev: one layer in all 8 directions (stand), to check rows against the hero (build/shots/dir_gallery.png).


func _initialize() -> void:
	get_root().content_scale_mode = Window.CONTENT_SCALE_MODE_DISABLED
	var root := Node2D.new()
	root.scale = Vector2(1.6, 1.6)
	get_root().add_child(root)
	var bg := ColorRect.new()
	bg.color = Color(0.2, 0.24, 0.16)
	bg.size = Vector2(2400, 900)
	root.add_child(bg)
	var rows := [["clothes", "male_head1"], ["horse_riding_horse_bay"], ["animal_mount"], ["animal_cow"]]
	for r in rows.size():
		for d in 8:
			var sp := AnimatedSprite2D.new()
			var names: Array[String] = []
			for n in rows[r]:
				names.append(n)
			sp.sprite_frames = HeroSprites.build_cached(names, "")
			HeroSprites.fit(sp)
			sp.position = Vector2(70 + d * 130, 110 + r * 150)
			root.add_child(sp)
			var a := ("stance_%s" if r == 0 else "stand_%s") % HeroSprites.DIR_NAMES[d]
			if sp.sprite_frames.has_animation(a):
				sp.play(a)
	await create_timer(0.6).timeout
	DirAccess.make_dir_recursive_absolute("res://build/shots")
	get_root().get_texture().get_image().save_png(ProjectSettings.globalize_path("res://build/shots/dir_gallery.png"))
	quit()
