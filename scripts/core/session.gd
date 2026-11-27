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
	_enter_game("Loading your hero…")


func start_new(spec: Dictionary) -> void:
	new_character = spec.duplicate()
	save_path = new_save_path(String(spec.get("name", "hero")))
	_enter_game("Creating your world…")


## The loading screen goes up at once (the tap is answered this frame); the game scene is
## changed to only once it has been drawn. Main moves the bar on and takes it down.
func _enter_game(title: String) -> void:
	show_loading(title, "Starting…", 0.02)
	await get_tree().process_frame
	await get_tree().process_frame  # (drawn, not just built)
	get_tree().change_scene_to_file("res://scenes/main.tscn")


# --- Loading screen ---------------------------------------------------------------

var _loading: CanvasLayer
var _loading_title: Label
var _loading_step: Label
var _loading_bar: ProgressBar


## Shows (or updates) the full-screen loading screen: a title, what is happening, and how far (0..1).
func show_loading(title: String, step: String, done: float) -> void:
	if _loading == null:
		_loading = CanvasLayer.new()
		_loading.layer = 120  # over the menu and the game's HUD
		var bg := ColorRect.new()
		bg.color = Color(0.06, 0.05, 0.04, 1.0)  # (as the "catching up" screen that may follow)
		bg.set_anchors_preset(Control.PRESET_FULL_RECT)
		bg.mouse_filter = Control.MOUSE_FILTER_STOP  # no second tap on the menu behind
		_loading.add_child(bg)
		var col := VBoxContainer.new()
		col.set_anchors_preset(Control.PRESET_FULL_RECT)
		col.offset_left = 48
		col.offset_right = -48
		col.alignment = BoxContainer.ALIGNMENT_CENTER
		col.add_theme_constant_override("separation", 18)
		bg.add_child(col)
		_loading_title = Label.new()
		_loading_title.add_theme_font_size_override("font_size", 34)
		_loading_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		_loading_title.modulate = Color("f0d68a")
		col.add_child(_loading_title)
		_loading_step = Label.new()
		_loading_step.add_theme_font_size_override("font_size", 22)
		_loading_step.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		_loading_step.modulate = Color(1, 1, 1, 0.75)
		col.add_child(_loading_step)
		_loading_bar = ProgressBar.new()
		_loading_bar.custom_minimum_size = Vector2(0, 28)
		_loading_bar.max_value = 1.0
		_loading_bar.step = 0.0
		_loading_bar.show_percentage = false
		col.add_child(_loading_bar)
		add_child(_loading)
	if title != "":
		_loading_title.text = title
	_loading_step.text = step
	_loading_bar.value = done
	_loading.visible = true


func loading_shown() -> bool:
	return _loading != null and _loading.visible


func hide_loading() -> void:
	if _loading != null:
		_loading.visible = false


func back_to_menu() -> void:
	save_path = ""
	new_character = {}
	get_tree().paused = false
	get_tree().change_scene_to_file("res://scenes/menu.tscn")
