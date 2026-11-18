extends SceneTree
## Dev: lays out every spell and weapon-special effect in a grid and saves a screenshot
## (build/shots/fx_gallery.png) mid-effect.
##   Godot --path . --resolution 1280x800 --script res://tools/fx_gallery.gd


func _initialize() -> void:
	var root := Node2D.new()
	get_root().add_child(root)
	var bg := ColorRect.new()
	bg.color = Color(0.2, 0.24, 0.16)
	bg.size = Vector2(1400, 900)
	root.add_child(bg)
	var spells := ["bolt", "strike", "pillar", "heal", "bubble", "cloud", "wave", "nova", "wall", "flash"]
	var moves := ["sweep", "whirl", "thrust", "storm", "slam", "shock", "quake", "rain", "flurry", "dragon", "stun"]
	var i := 0
	for k in spells:
		var at := Vector2(110 + (i % 5) * 250, 190 + int(i / 5) * 200)
		var to: Array = [at + Vector2(90, 40)]
		if k == "wall":
			to = [at, at + Vector2(32, 16), 3.0]
		elif k in ["wave", "nova"]:
			to = [2.5]
		elif k in ["bubble", "cloud"]:
			to = [4.0]
		SpellFx.spawn(root, k, at, to, Color(0.7, 0.7, 0.7) if k == "cloud" else Color(1.0, 0.6, 0.2))
		i += 1
	i = 0
	for k in moves:
		var at := Vector2(110 + (i % 6) * 210, 610 + int(i / 6) * 180)
		MoveFx.spawn(root, k, at, [at + Vector2(80, 30)], Color(0.9, 0.9, 1.0))
		i += 1
	await create_timer(0.3).timeout
	var img := get_root().get_texture().get_image()
	DirAccess.make_dir_recursive_absolute("res://build/shots")
	img.save_png(ProjectSettings.globalize_path("res://build/shots/fx_gallery.png"))
	quit()
