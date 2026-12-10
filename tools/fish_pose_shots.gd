extends SceneTree
## Dev: the angler's pose as the game draws it (HeroSprites, the default look, the fishing rod in hand), with a red dot
## where FishingShow.rod_tip_of puts the start of the line. Columns: wait, nibble, fight, hoist, carry; rows: three
## facings for the male hero, then for the female.   build/mockups/fish/rod_pose_ingame.png
##   Godot --path . --resolution 1100x1300 --script res://tools/fish_pose_shots.gd

const ANIMS: Array[String] = ["fish_wait", "fish_nibble", "fish_fight", "fish_hoist", "fish_carry"]
const FRAMES: Array[int] = [1, 1, 1, 2, 2]  # (a frame of each that shows the pose)
const FACINGS: Array[int] = [5, 3, 0]  # se, ne, w


func _initialize() -> void:
	get_root().content_scale_mode = Window.CONTENT_SCALE_MODE_DISABLED
	var root := Node2D.new()
	get_root().add_child(root)
	var bg := ColorRect.new()
	bg.color = Color(0.33, 0.40, 0.30)
	bg.size = Vector2(3000, 2000)
	root.add_child(bg)
	var dots: Array[Node2D] = []
	var missing := 0
	for sex in 2:
		var layers := HeroLook.layers({}, sex == 1, "", HeroSprites.has_layer)
		var frames := HeroSprites.build_cached(layers, "fishing_rod")
		for fi in FACINGS.size():
			for ai in ANIMS.size():
				var sp := AnimatedSprite2D.new()
				sp.sprite_frames = frames
				HeroSprites.fit(sp)
				sp.scale *= 2.0
				sp.position = Vector2(110 + ai * 210, 190 + (sex * 3 + fi) * 205)
				root.add_child(sp)
				var n := "%s_%s" % [ANIMS[ai], HeroSprites.DIR_NAMES[FACINGS[fi]]]
				if not frames.has_animation(n):
					missing += 1
					continue
				sp.play(n)
				sp.pause()
				sp.frame = mini(FRAMES[ai], frames.get_frame_count(n) - 1)
				var tip := FishingShow.rod_tip_of(sp)
				if tip != Vector2.INF:
					var d := ColorRect.new()
					d.color = Color(1, 0.1, 0.1)
					d.size = Vector2(6, 6)
					d.position = tip - Vector2(3, 3)
					root.add_child(d)
	print("missing animations: ", missing)
	await create_timer(0.5).timeout
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://build/mockups/fish"))
	get_root().get_texture().get_image().save_png(ProjectSettings.globalize_path("res://build/mockups/fish/rod_pose_ingame.png"))
	quit()
