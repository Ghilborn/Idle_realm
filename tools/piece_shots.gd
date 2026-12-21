extends SceneTree
## Dev: one in-game picture of every worn outfit piece and armour/accessory piece, both sexes, labelled with its slot
## and name: build/shots/pieces/<f|m>/<slot>_<id>.png, plus a sheet per sex and slot (pieces_<f|m>_<slot>.png).
##   Godot --path . --resolution 1800x900 --script res://tools/piece_shots.gd

const CW := 300
const CH := 430
const COLS := 6
const ROWS := 2
const SLOTS: Array[String] = ["head", "chest", "legs", "waist", "hands", "feet", "ring", "trinket"]


func _items() -> Array:
	var out: Array = []
	var d := Gear.data()
	for sect: String in ["outfit_pieces", "armors", "accessories"]:
		var all: Dictionary = d.get(sect, {})
		for id: String in all:
			var def = all[id]
			if not (def is Dictionary) or String(def.get("meshy", "")) == "":
				continue
			var slot := String(def.get("slot", "chest"))
			if not slot in SLOTS:
				continue
			var fam := String(def.get("family", "cloth"))
			var mat := "cloth" if fam == "cloth" else ("leather" if fam == "leather" else "iron_ore")
			if sect == "outfit_pieces":
				mat = "cloth"
			out.append({"id": id, "slot": slot, "name": String(def.get("name", id)), "sexes": String(def.get("sexes", "fm")), "item": "%s:%s" % [id, mat], "sect": sect})
	return out


func _initialize() -> void:
	get_root().content_scale_mode = Window.CONTENT_SCALE_MODE_DISABLED
	var root := Node2D.new()
	get_root().add_child(root)
	var bg := ColorRect.new()
	bg.color = Color(0.33, 0.36, 0.27)
	bg.size = Vector2(CW * COLS, CH * ROWS)
	root.add_child(bg)
	var base := "res://build/shots/pieces"
	var items := _items()
	print("pieces: ", items.size())
	for female in [true, false]:
		var sx := "f" if female else "m"
		DirAccess.make_dir_recursive_absolute("%s/%s" % [base, sx])
		for slot in SLOTS:
			var list: Array = items.filter(func(it): return it["slot"] == slot and String(it["sexes"]).contains(sx))
			var page := 0
			while page * COLS * ROWS < list.size():
				var batch := list.slice(page * COLS * ROWS, (page + 1) * COLS * ROWS)
				var nodes: Array[Node] = []
				for i in batch.size():
					var it: Dictionary = batch[i]
					var eq := {slot: it["item"]}
					var sp := AnimatedSprite2D.new()
					sp.sprite_frames = HeroSprites.build_cached(HeroLook.layers(eq, female, "", HeroSprites.has_layer), "")
					HeroSprites.fit(sp)
					sp.scale *= 4.4
					var org := Vector2((i % COLS) * CW, (i / COLS) * CH)
					sp.position = org + Vector2(CW / 2.0, CH - 40.0)
					root.add_child(sp)
					nodes.append(sp)
					var tints := {}
					var c := Hero.ore_colors(String(it["item"]).get_slice(":", 1))
					if c[0].a > 0.0:
						tints[slot] = c
					HeroSprites.set_tints(sp, tints)
					if sp.sprite_frames.has_animation("stance_se"):
						sp.play("stance_se")
						sp.pause()
						sp.frame = 0
					var lb := Label.new()
					lb.text = "%s: %s\n(%s, %s)" % [slot.to_upper(), it["name"], it["id"], "female" if female else "male"]
					lb.position = org + Vector2(6, 4)
					lb.size = Vector2(CW - 12, 50)
					lb.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
					lb.add_theme_font_size_override("font_size", 15)
					lb.add_theme_color_override("font_color", Color.WHITE)
					lb.add_theme_color_override("font_outline_color", Color.BLACK)
					lb.add_theme_constant_override("outline_size", 4)
					root.add_child(lb)
					nodes.append(lb)
				await create_timer(0.35).timeout
				var img := get_root().get_texture().get_image()
				var gp := ProjectSettings.globalize_path(base)
				img.get_region(Rect2i(0, 0, CW * COLS, CH * ROWS)).save_png("%s/pieces_%s_%s_%d.png" % [gp, sx, slot, page + 1])
				for i in batch.size():
					var it: Dictionary = batch[i]
					img.get_region(Rect2i((i % COLS) * CW, (i / COLS) * CH, CW, CH)).save_png("%s/%s/%s_%s.png" % [gp, sx, slot, it["id"]])
				for n in nodes:
					n.queue_free()
				await process_frame
				page += 1
	quit()
