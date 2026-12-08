extends SceneTree
## Dev: the tier-1 station sprites (furniture sheet entries with "st") as the game draws them, one open floor,
## no walls: build/shots/stations_<facing>.png. Godot --path . --resolution 1620x920 --script res://tools/station_gallery.gd -- [facing S|E|N|W]

const TAGS: Array[String] = ["forge", "anvil", "smelter", "workbench", "loom", "drying_rack", "spinning_wheel", "oven", "cauldron", "training_dummy"]


func _initialize() -> void:
	get_root().content_scale_mode = Window.CONTENT_SCALE_MODE_DISABLED
	var facing := "S"
	for a in OS.get_cmdline_user_args():
		if a.length() == 1:
			facing = a
	var root := Node2D.new()
	get_root().add_child(root)
	var bg := ColorRect.new()
	bg.color = Color(0.42, 0.34, 0.27)
	bg.size = Vector2(3000, 2000)
	root.add_child(bg)
	var k := 1.5
	for i in TAGS.size():
		var at := Vector2(190 + (i % 5) * 310, 330 + (i / 5) * 400)
		var id := "%s_%s" % [TAGS[i], facing]
		if facing == "C":  # --C: chair and loom in each of the four facings (N E S W), side by side
			id = "%s_%s" % ["chair" if i < 4 else "loom", "NESW"[i % 4]]
		for sheet_name: String in ["furniture", "furniture_glow"]:
			var gid := id + ("_glow" if sheet_name.ends_with("glow") else "")
			var m: Dictionary = BuildingKit.meta({"sheet": sheet_name, "id": gid})
			if m.is_empty():
				print("missing ", sheet_name, " ", gid)
				continue
			var tex := BuildingKit.page(m)
			var d := BuildingKit.dest_rect(m, Vector2.ZERO)
			var sp := Sprite2D.new()
			sp.texture = tex
			sp.region_enabled = true
			sp.region_rect = BuildingKit.src_rect(m)
			sp.centered = false
			sp.scale = Vector2(k, k) * d.size / sp.region_rect.size
			sp.position = at + d.position * k
			if sheet_name.ends_with("glow"):
				var mat := CanvasItemMaterial.new()
				mat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
				sp.material = mat
			root.add_child(sp)
		var l := Label.new()
		l.text = TAGS[i]
		l.position = at + Vector2(-40, 40)
		root.add_child(l)
	DirAccess.make_dir_recursive_absolute("res://build/shots")
	await create_timer(0.5).timeout
	get_root().get_texture().get_image().save_png(ProjectSettings.globalize_path("res://build/shots/stations_%s.png" % facing))
	quit()
