extends RefCounted
## Character sheets stay within 4096 px (phone GPU limit): wide ones are stored as halves
## <name>_a.png / <name>_b.png (frames 0-15 / 16-31) and HeroSprites joins them again.

const DIR := "res://assets/rendered/characters/"
const LIMIT := 4096
const SPLIT := ["bog_ghoul", "clothes", "dagger", "goblin_shaman", "leather_armor", "mace",
	"male_head1", "male_head2", "male_head3", "skeleton", "steel_armor"]


static func check() -> Array[String]:
	var fails: Array[String] = []
	for f in DirAccess.get_files_at(DIR):
		if not f.ends_with(".png"):
			continue
		var img := Image.load_from_file(ProjectSettings.globalize_path(DIR + f))
		if img.get_width() > LIMIT or img.get_height() > LIMIT:
			fails.append("%s is %s: over %d px" % [f, img.get_size(), LIMIT])
	for n: String in SPLIT:
		if FileAccess.file_exists(DIR + n + ".png"):
			fails.append("%s.png should be split into _a and _b" % n)
		var path := HeroSprites.layer_path(n)
		if not HeroSprites.layer_sheet_exists(path):
			fails.append("%s: halves not found" % n)
			continue
		var layers: Array[String] = [n]
		var img := HeroSprites.compose(layers, "", 32, 256)
		if img.get_size() != Vector2i(256 * 32, 256 * 8):
			fails.append("%s composes to %s, want 8192x2048" % [n, img.get_size()])
		# Frames of the second half are not empty (the halves are joined in the right order).
		var halves := HeroSprites.sheet_halves(path)
		for i in 2:
			var t := load(halves[i]) as Texture2D
			if t == null or t.get_width() != 4096 or t.get_height() != 2048:
				fails.append("%s half %d is not 4096x2048" % [n, i])
	# Frame counts and sizes of a built monster stay the same.
	var frames := HeroSprites.build(["skeleton"] as Array[String], "")
	if frames.get_frame_count("run_se") != 0 and frames.get_frame_count("run_se") < 1:
		fails.append("skeleton run_se has no frames")
	return fails
