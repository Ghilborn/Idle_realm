## Splits every character sheet in assets/rendered/characters/ that is wider or taller than 4096 px
## into <name>_a.png (frames 0-15) and <name>_b.png (frames 16-31), each at most 4096 wide, and
## removes the big PNG and its .import. The halves get the original's import settings.
## Run: Godot --headless --path . --script res://tools/split_char_sheets.gd
extends SceneTree

const DIR := "res://assets/rendered/characters/"
const LIMIT := 4096


func _init() -> void:
	var da := DirAccess.open(DIR)
	var names: Array[String] = []
	for f in da.get_files():
		if f.ends_with(".png"):
			names.append(f)
	for f in names:
		var img := Image.load_from_file(ProjectSettings.globalize_path(DIR + f))
		if img == null or (img.get_width() <= LIMIT and img.get_height() <= LIMIT):
			continue
		if img.get_height() > LIMIT:
			push_error("%s is %d tall: not splittable by columns" % [f, img.get_height()])
			continue
		var base := f.get_basename()
		var half := img.get_width() / 2
		for i in 2:
			var part := img.get_region(Rect2i(i * half, 0, half, img.get_height()))
			part.save_png(ProjectSettings.globalize_path(DIR + "%s_%s.png" % [base, "ab"[i]]))
		var imp := FileAccess.get_file_as_string(DIR + f + ".import")
		for i in 2:
			var nm := "%s_%s" % [base, "ab"[i]]
			var txt := imp.replace(base + ".png", nm + ".png")
			txt = txt.replace(base + ".png-", nm + ".png-")
			var out := FileAccess.open(DIR + nm + ".png.import", FileAccess.WRITE)
			out.store_string(_fresh(txt))
		DirAccess.remove_absolute(ProjectSettings.globalize_path(DIR + f))
		DirAccess.remove_absolute(ProjectSettings.globalize_path(DIR + f + ".import"))
		print("split ", f, " ", img.get_size())
	quit()


## Drops the uid and the imported-file paths so Godot makes new ones on import.
func _fresh(txt: String) -> String:
	var lines: PackedStringArray = []
	for l in txt.split("\n"):
		if l.begins_with("uid=") or l.begins_with("path=") or l.begins_with("dest_files="):
			continue
		lines.append(l)
	return "\n".join(lines)
