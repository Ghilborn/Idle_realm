extends SceneTree
## Dev: every converted horse sheet (stand, facing down-right) beside the hero (build/shots/horse_gallery.png).
##   Godot --path . --resolution 2200x700 --script res://tools/horse_gallery.gd


func _initialize() -> void:
	get_root().content_scale_mode = Window.CONTENT_SCALE_MODE_DISABLED
	var root := Node2D.new()
	root.scale = Vector2(2.6, 2.6)
	get_root().add_child(root)
	var bg := ColorRect.new()
	bg.color = Color(0.2, 0.24, 0.16)
	bg.size = Vector2(2400, 900)
	root.add_child(bg)
	var i := 0
	for breed in ["pony", "mountX", "riding_horse", "destrier"]:
		for coat in ["bay", "dapple", "chestnut", "black", "dun", "palomino", "white"]:
			if breed == "mountX" and coat != "bay":
				continue
			var layer := "animal_mount" if breed == "mountX" else "horse_%s_%s" % [breed, coat]
			if not HeroSprites.has_layer(layer):
				continue
			var sp := AnimatedSprite2D.new()
			sp.sprite_frames = HeroSprites.build_cached([layer], "")
			HeroSprites.fit(sp)
			sp.position = Vector2(90 + (i % 7) * 110, 150 + int(i / 7) * 160)
			root.add_child(sp)
			sp.play("walk_%s" % HeroSprites.DIR_NAMES[5])
			var h := AnimatedSprite2D.new()
			h.sprite_frames = HeroSprites.build_cached(["clothes", "male_head1"], "longsword")
			HeroSprites.fit(h)
			h.position = sp.position + Vector2(-70, 6)
			root.add_child(h)
			h.play("stance_%s" % HeroSprites.DIR_NAMES[5])
			i += 1
	await create_timer(0.6).timeout
	var img := get_root().get_texture().get_image()
	DirAccess.make_dir_recursive_absolute("res://build/shots")
	img.save_png(ProjectSettings.globalize_path("res://build/shots/horse_gallery.png"))
	quit()
