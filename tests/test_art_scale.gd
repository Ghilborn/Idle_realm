extends RefCounted
## ART_SCALE helpers and consumers (docs/plans/14_12_shapes_and_art_scale.md): at a fake 1.5
## scale everything covers the same world area; at 1.0 nothing moves. Each check returns a list
## of failure messages (tests/run_tests.gd runs it).


static func check() -> Array[String]:
	var fails: Array[String] = []
	var saved := ArtScale._art

	# Helper maths.
	if not is_equal_approx(ArtScale.sheet_scale({"scale": 1.5}), 1.5):
		fails.append("sheet_scale should read the scale key")
	if not is_equal_approx(ArtScale.sheet_scale({}), 1.0):
		fails.append("sheet_scale defaults to 1")
	if not is_equal_approx(ArtScale.sheet_scale("res://no/such/sheet.json"), 1.0):
		fails.append("sheet_scale of a missing file is 1")
	if not is_equal_approx(ArtScale.draw_scale(1.5), 1.0 / 1.5):
		fails.append("draw_scale(1.5) should be 1/1.5")
	if not is_equal_approx(ArtScale.px(96.0, 1.5), 64.0):
		fails.append("px(96, 1.5) should be 64")

	# Camera: default zoom and its limits follow art_scale; --zoom stays a multiplier.
	ArtScale._art = 1.5
	if not is_equal_approx(ArtScale.zoom(1.0), 1.5):
		fails.append("default camera zoom should be art_scale x base")
	if not is_equal_approx(ArtScale.zoom(2.6), 3.9):
		fails.append("zoom-in limit should be multiplied by art_scale")
	if not is_equal_approx(ArtScale.zoom(0.4), 0.6):
		fails.append("--zoom stays a multiplier on art_scale")
	if not is_equal_approx(ArtScale.draw_scale(), 1.0 / 1.5):
		fails.append("draw_scale() defaults to the art scale")
	ArtScale._art = 1.0
	if not is_equal_approx(ArtScale.zoom(1.0), 1.0):
		fails.append("zoom at art_scale 1 must not change")
	ArtScale._art = saved

	# Hero sprite: a 1.5 sheet (192 px frames, anchor 96,147) covers the same world area and
	# puts the feet in the same place as the 1.0 sheet (128 px frames, anchor 64,98).
	var fit_sizes: Array[Vector2] = []
	var fit_feet: Array[Vector2] = []
	for sc: float in [1.0, 1.5]:
		var fs := roundi(HeroSprites.FRAME * sc)
		var frames := SpriteFrames.new()
		if sc != 1.0:
			frames.set_meta("char_scale", sc)
		var spr := AnimatedSprite2D.new()
		spr.sprite_frames = frames
		HeroSprites.fit(spr)
		fit_sizes.append(Vector2(fs, fs) * spr.scale)
		# The frame's feet pixel sits at (anchor * sc) in the frame; centred drawing + offset.
		var feet_px := HeroSprites.ANCHOR * sc
		fit_feet.append((feet_px - Vector2(fs, fs) / 2.0 + spr.offset) * spr.scale)
		spr.free()
	if not fit_sizes[0].is_equal_approx(Vector2(128, 128)) or not fit_sizes[1].is_equal_approx(Vector2(128, 128)):
		fails.append("hero frame world size differs between scales: %s" % [fit_sizes])
	if not fit_feet[0].is_equal_approx(Vector2.ZERO) or not fit_feet[1].is_equal_approx(Vector2.ZERO):
		fails.append("hero feet are not on the node's position: %s" % [fit_feet])
	# Voxel frames.
	var vox_world: Array[Vector2] = []
	for sc: float in [1.0, 1.5]:
		var vf := SpriteFrames.new()
		vf.set_meta("voxel", true)
		if sc != 1.0:
			vf.set_meta("char_scale", sc)
		var vs := AnimatedSprite2D.new()
		vs.sprite_frames = vf
		HeroSprites.fit(vs)
		vox_world.append(HeroSprites.VIRTUAL * sc * vs.scale)
		vs.free()
	if not vox_world[0].is_equal_approx(vox_world[1]):
		fails.append("voxel hero frame world size differs between scales")

	# Composing a stack at a 1.5 frame size gives a 1.5x sheet.
	var img := HeroSprites.compose([] as Array[String], "", 4, 192)
	if img.get_size() != Vector2i(192 * 4, 192 * HeroSprites.ROWS):
		fails.append("compose at frame size 192 made a %s sheet" % img.get_size())
	if not is_equal_approx(HeroSprites.layer_scale("no_such_layer"), 1.0):
		fails.append("layer_scale default is 1")
	if not is_equal_approx(HeroSprites.layer_scale("skeleton"), 1.0):
		fails.append("shipped character sheets are scale 1 for now")

	# Terrain follows its sheet's scale (assets/rendered/terrain.json); the layer draws it at 1/scale.
	var ts := TerrainArt.sheet_scale()
	if TerrainArt.tile_px() != Vector2i(roundi(TerrainArt.TILE_SIZE.x * ts), roundi(TerrainArt.TILE_SIZE.y * ts)) or TerrainArt.cell_px() != roundi(TerrainArt.CELL * ts):
		fails.append("terrain tile and cell sizes should follow the sheet scale")
	if not is_equal_approx(TerrainArt.layer_scale() * ts, 1.0):
		fails.append("terrain layer scale should be 1 / sheet scale")
	# FX at 1.0 stay as they were.
	if not is_equal_approx(SpellFx.fx_scale("no_such_fx"), 1.0):
		fails.append("fx scale default is 1")
	return fails
