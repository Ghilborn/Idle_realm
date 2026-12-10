extends RefCounted
## On-device sprite baking prototype (scripts/hero/sprite_baker.gd): data, camera, determinism, sheet packing, flag off.
## (Headless has no renderer, so the drawing itself is checked by tools/bake_compare.gd.)

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func all() -> void:
	var b := SpriteBaker.data()
	_check(b.parts.size() > 10 and b.joint_names.size() > 10, "bake data has parts and joints")
	_check(b.frame_count("stance") == 8 and b.frame_count("fish_wait") == 4, "bake: stance 8 frames, fish_wait 4")
	_check(b.yaws.size() == 8, "bake: eight facings")
	# camera: 2:1 diamonds, feet at the anchor
	var o := SpriteBaker.project(Vector3.ZERO)
	_check(o.is_equal_approx(Vector2(SpriteBaker.ANCHOR)), "bake: origin lands on the anchor %s" % o)
	var dx := SpriteBaker.project(Vector3(1, 0, 0)) - o
	_check(absf(absf(dx.x) / absf(dx.y) - 2.0) < 0.01 and absf(absf(dx.x) - 64.0) < 0.5, "bake: a world unit is a 64x32 px diamond step (%s)" % dx)
	# determinism of a frame, and frames differ
	var s1 := b.frame_signature("stance", 5, 2)
	_check(s1 == b.frame_signature("stance", 5, 2), "bake: a posed frame is repeatable")
	_check(s1 != b.frame_signature("stance", 0, 2) and s1 != b.frame_signature("fish_wait", 5, 2), "bake: facings and animations differ")
	# sheet: 8 rows x frames, trimmed, within one page
	var sheet := SpriteBaker.Sheet.new()
	for a in SpriteBaker.ANIM_ORDER:
		for row in 8:
			for i in b.frame_count(a):
				var img := Image.create(SpriteBaker.FRAME, SpriteBaker.FRAME, false, Image.FORMAT_RGBA8)
				img.fill_rect(Rect2i(100 + i, 50, 40, 140), Color(1, 0, 0, 1))
				sheet.add(a, row, i, img)
	var packed := sheet.pack()
	var anims: Dictionary = packed["anims"]
	_check(anims.size() == 2 and (anims["stance"][3] as Array).size() == 8 and (anims["fish_wait"][7] as Array).size() == 4, "bake: sheet frame counts per facing")
	var im: Image = (packed["images"] as Array)[0]
	_check(im.get_width() == SpriteBaker.PAGE and im.get_height() <= SpriteBaker.PAGE, "bake: page within 4096")
	var e: Array = anims["stance"][0][0]
	_check(int(e[3]) == 40 and int(e[4]) == 140 and int(e[5]) == 100 - SpriteBaker.ANCHOR.x and int(e[6]) == 50 - SpriteBaker.ANCHOR.y, "bake: frames trimmed with offsets from the anchor %s" % str(e))
	# flag off: the hook returns the very same frames
	_check(not SpriteBaker.active, "bake: flag off by default")
	var frames := SpriteFrames.new()
	var layers: Array[String] = SpriteBaker.DEFAULT_LOOK.duplicate()
	_check(SpriteBaker.overlay(frames, layers, "") == frames, "bake: flag off leaves frames unchanged")
