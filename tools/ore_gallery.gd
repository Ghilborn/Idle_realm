extends SceneTree
## Dev: the steel armour in every ore colour as the game draws it (build/shots/ore_gallery.png).
##   Godot --path . --resolution 1500x400 --script res://tools/ore_gallery.gd


func _initialize() -> void:
	get_root().content_scale_mode = Window.CONTENT_SCALE_MODE_DISABLED
	var root := Node2D.new()
	root.scale = Vector2(1.6, 1.6)
	get_root().add_child(root)
	var bg := ColorRect.new()
	bg.color = Color(0.12, 0.11, 0.09)
	bg.size = Vector2(2000, 600)
	root.add_child(bg)
	var mats: Dictionary = Gear.data()["materials"]
	var i := 0
	for id: String in mats:
		if not mats[id] is Dictionary:
			continue
		var md: Dictionary = mats[id]
		if String(md.get("family", "")) != "metal" or not md.has("color"):
			continue
		var sp := AnimatedSprite2D.new()
		sp.sprite_frames = HeroSprites.build_cached(["steel_armor", "male_head1"], "longsword")
		HeroSprites.fit(sp)
		sp.position = Vector2(60 + i * 100, 150)
		root.add_child(sp)
		sp.play("stance_%s" % HeroSprites.DIR_NAMES[5])
		HeroSprites.set_ore_tint(sp, Color(String(md["color"])), Color(String(md["color2"])) if md.has("color2") else Color(0, 0, 0, 0))
		i += 1
	await create_timer(0.5).timeout
	var img := get_root().get_texture().get_image()
	DirAccess.make_dir_recursive_absolute("res://build/shots")
	img.save_png(ProjectSettings.globalize_path("res://build/shots/ore_gallery.png"))
	quit()
