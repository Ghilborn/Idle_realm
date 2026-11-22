extends RefCounted
## Character sheets at 2x pixel density (256 px frames, feet at (128, 196), "scale": 2.0
## sidecar) are drawn at half size with the feet on the node's position.


static func check() -> Array[String]:
	var fails: Array[String] = []
	var sc := 2.0
	var frames := SpriteFrames.new()
	frames.set_meta("char_scale", sc)
	var spr := AnimatedSprite2D.new()
	spr.sprite_frames = frames
	HeroSprites.fit(spr)
	var fs := Vector2(256, 256)
	if not (fs * spr.scale).is_equal_approx(Vector2(128, 128)):
		fails.append("a 256 px frame should cover 128 world px, got %s" % [fs * spr.scale])
	var feet := (Vector2(128, 196) - fs / 2.0 + spr.offset) * spr.scale
	if not feet.is_equal_approx(Vector2.ZERO):
		fails.append("2x sheet feet are not on the node position: %s" % [feet])
	spr.free()
	if not is_equal_approx(ArtScale.sheet_scale({"scale": 2.0}), 2.0):
		fails.append("sheet_scale should read 2.0")
	return fails
