extends Node
## Autoload "Session": carries the player's choice from the menus into the game, and
## manages the character save files (one per character in user://characters/).

const DIR := "user://characters"
const LEGACY_SAVE := "user://save.dat"

## Save file the game should load and keep saving to ("" = Main decides, e.g. dev runs).
var save_path := ""
## Set when starting a brand-new character: {name, archetype, stats, seed}.
var new_character: Dictionary = {}


func _ready() -> void:
	DirAccess.make_dir_recursive_absolute(DIR)
	_migrate_legacy()


## The old single save becomes a character file.
func _migrate_legacy() -> void:
	if not FileAccess.file_exists(LEGACY_SAVE):
		return
	var d := SaveGame.read(LEGACY_SAVE)
	if not d.is_empty():
		var hname := String((d.get("hero", {}) as Dictionary).get("name", "hero"))
		DirAccess.rename_absolute(LEGACY_SAVE, new_save_path(hname))
	else:
		DirAccess.remove_absolute(LEGACY_SAVE)


## A fresh, unused file name for a character.
func new_save_path(hero_name: String) -> String:
	var slug := hero_name.to_lower().validate_filename().replace(" ", "_")
	if slug == "":
		slug = "hero"
	var path := "%s/%s.dat" % [DIR, slug]
	var n := 2
	while FileAccess.file_exists(path):
		path = "%s/%s_%d.dat" % [DIR, slug, n]
		n += 1
	return path


## Summaries of every saved character, most recently played first:
## [{path, name, archetype, skill_total, stats, house, saved_at}].
func characters() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var dir := DirAccess.open(DIR)
	if dir == null:
		return out
	for f in dir.get_files():
		if not f.ends_with(".dat"):
			continue
		var path := "%s/%s" % [DIR, f]
		var d := SaveGame.read(path)
		if d.is_empty():
			continue
		var h: Dictionary = d.get("hero", {})
		var skills: Dictionary = h.get("skills", {})
		var total := 0.0
		for s: String in skills:
			total += float(skills[s])
		var house: Dictionary = h.get("house", {})
		out.append({
			"path": path, "name": String(h.get("name", "?")), "archetype": String(h.get("archetype", "")),
			"skill_total": total, "stats": h.get("attributes", {}), "saved_at": float(d.get("saved_at", 0)),
			"house": String(Housing.deed(String(house.get("deed", ""))).get("name", "")) if not house.is_empty() else "",
			"gold": int(h.get("gold", 0)) + int(h.get("bank_gold", 0)),
		})
	out.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a["saved_at"] > b["saved_at"])
	return out


func delete_character(path: String) -> void:
	if path.begins_with(DIR) and FileAccess.file_exists(path):
		DirAccess.remove_absolute(path)


func play(path: String) -> void:
	save_path = path
	new_character = {}
	get_tree().change_scene_to_file("res://scenes/main.tscn")


func start_new(spec: Dictionary) -> void:
	new_character = spec.duplicate()
	save_path = new_save_path(String(spec.get("name", "hero")))
	get_tree().change_scene_to_file("res://scenes/main.tscn")


func back_to_menu() -> void:
	save_path = ""
	new_character = {}
	get_tree().paused = false
	get_tree().change_scene_to_file("res://scenes/menu.tscn")
