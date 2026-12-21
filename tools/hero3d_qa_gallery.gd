extends SceneTree
## Renders a 3x2 visual QA gallery of modular Hero3DSprite loadouts (male, female,
## mix-and-match, per-slot dyes, weapons, shields, hair) for immediate inspection.
## Run: C:\Godot\Godot_v4.7.2-stable_win64.exe --path A:\IdleRealm_hero3d --script res://tools/hero3d_qa_gallery.gd

func _initialize() -> void:
	var canvas := Node2D.new()
	root.add_child(canvas)

	var bg := ColorRect.new()
	bg.color = Color(0.16, 0.20, 0.16, 1.0)
	bg.size = Vector2(720, 1280)
	canvas.add_child(bg)

	var cases: Array[Dictionary] = [
		{
			"title": "F: Plate + Sword",
			"female": true,
			"equip": HeroLook.dress({"weapon": "sword:iron_ore"}, "plate", true),
			"hair": "loose_ponytail", "skin": "e5c4a1", "hcol": "4a3120", "anim": "slash",
		},
		{
			"title": "M: Plate + Axe + Shield",
			"female": false,
			"equip": HeroLook.dress({"weapon": "battle_axe:iron_ore", "offhand": "shield:iron_ore"}, "plate", false),
			"hair": "short", "skin": "e5c4a1", "hcol": "3b2818", "anim": "slash",
		},
		{
			"title": "F: Mage + Staff",
			"female": true,
			"equip": HeroLook.dress({"weapon": "mage_staff:oak"}, "mage", true),
			"hair": "loose_ponytail", "skin": "e5c4a1", "hcol": "8a5a30", "anim": "cast",
		},
		{
			"title": "F: Gypsy + Bow",
			"female": true,
			"equip": HeroLook.dress({"weapon": "bow:oak", "offhand": "quiver:leather"}, "gypsy", true),
			"hair": "loose_ponytail", "skin": "d8a87e", "hcol": "201815", "anim": "walk",
		},
		{
			"title": "F: Mix-Match + Dyes",
			"female": true,
			"equip": {
				"chest": "outfit_plate_chest:iron_ore",
				"legs": "outfit_leather_legs:leather",
				"head": "outfit_mage_head:cloth",
				"feet": "outfit_gypsy_feet:leather",
				"hands": "outfit_plate_hands:iron_ore",
				"weapon": "sword:gold_ore",
				"offhand": "torch:logs",
			},
			"hair": "loose_ponytail", "skin": "e5c4a1", "hcol": "8a2a20", "anim": "run",
			"blue_chest": true,
		},
		{
			"title": "M: Blacksmith + Hammer",
			"female": false,
			"equip": HeroLook.dress({"weapon": "smith_hammer"}, "blacksmith", false),
			"hair": "braids", "skin": "d8a87e", "hcol": "4a3120", "anim": "hammer",
		},
	]

	for i in cases.size():
		var c: Dictionary = cases[i]
		var col := i % 2
		var row := i / 2
		var pos := Vector2(180 + col * 360, 320 + row * 380)

		var h := Hero3DSprite.new()
		h.position = pos
		h.scale = Vector2(2.2, 2.2)
		canvas.add_child(h)
		h.set_resolution(190)
		h.apply_look(bool(c["female"]), c["equip"], String(c["hair"]), String(c["skin"]), String(c["hcol"]))
		if bool(c.get("blue_chest", false)):
			h._tint_meshes(h._mounted_slots.get("chest", []), Color(0.14, 0.50, 1.0), 0.90, 1.75)
			h.set_weapon_tint(Color(1.0, 0.88, 0.14), 0.92, 1.95)
		h.set_facing(6)
		h.play_anim(String(c["anim"]))

		var lbl := Label.new()
		lbl.text = String(c["title"])
		lbl.position = pos + Vector2(-95, 32)
		lbl.add_theme_font_size_override("font_size", 20)
		canvas.add_child(lbl)


func _process(_delta: float) -> bool:
	if Input.is_key_pressed(KEY_ESCAPE):
		quit()
		return true
	return false
