extends Node
## Autoload "Session": carries the player's choice from the menus into the game, and
## manages the character save files (one per character in user://characters/).

const DIR := "user://characters"
const LEGACY_SAVE := "user://save.dat"
## Quick resume: a game left this recently (switched away, and Android closed it) is reopened
## straight away, past the splash and the menu.
const RESUME_FILE := "user://resume.json"
const RESUME_SECONDS := 600.0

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


## The game was left (app switched away) while playing the character saved at `path`.
func mark_left(path: String, now: float = Time.get_unix_time_from_system()) -> void:
	if not path.begins_with(DIR):
		return  # (developer games are not resumed)
	var f := FileAccess.open(RESUME_FILE, FileAccess.WRITE)
	if f != null:
		f.store_string(JSON.stringify({"path": path, "left_at": now}))


func forget_left() -> void:
	if FileAccess.file_exists(RESUME_FILE):
		DirAccess.remove_absolute(RESUME_FILE)


## The save to reopen straight away, or "". Asked once: the note is used up.
func take_resume(now: float = Time.get_unix_time_from_system()) -> String:
	if not FileAccess.file_exists(RESUME_FILE):
		return ""
	var d: Variant = JSON.parse_string(FileAccess.get_file_as_string(RESUME_FILE))
	forget_left()
	if not (d is Dictionary):
		return ""
	var path := String(d.get("path", ""))
	var away := now - float(d.get("left_at", 0.0))
	return path if away >= 0.0 and away <= RESUME_SECONDS and FileAccess.file_exists(path) else ""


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
		var d := SaveGame.read(path, false)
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
		WorldCache.delete(path)  # (its world cache goes too)


func play(path: String) -> void:
	save_path = path
	new_character = {}
	var same := _pre.is_empty() or String(_pre["path"]) == path
	_enter_game("Loading your hero…" if same else "Changing character…")


func start_new(spec: Dictionary) -> void:
	new_character = spec.duplicate()
	save_path = new_save_path(String(spec.get("name", "hero")))
	_enter_game("Creating character…")


## The loading screen goes up at once (the tap is answered this frame); the game scene is
## changed to only once it has been drawn. Main moves the bar on and takes it down. A world
## made ahead for another character is put away first (its worker can't be stopped half way).
func _enter_game(title: String) -> void:
	show_loading(title, "Starting…", 0.02)
	var key := _entry_key()
	_want = key
	await get_tree().process_frame
	await get_tree().process_frame  # (drawn, not just built)
	if not _pre.is_empty() and String(_pre["path"]) != key:
		while _pre_busy():
			show_loading("", "Putting the last world away…", 0.02)
			await get_tree().process_frame
		_drop_prefetch()
	get_tree().change_scene_to_file("res://scenes/main.tscn")


# --- Making the "Continue" world ahead -------------------------------------------------
# While the menu is open, the last-played character's world is made on a worker thread (the
# generator and the home city's layout), then the city's art (prop atlases, building kit pages,
# townsfolk looks, in parallel) and, a little a frame, the roads round the hero. Main takes it
# over when that character is played; otherwise it is put away.

var _pre: Dictionary = {}  # {path, seed, cell, phase, task, made, generator, group, looks, built}
var _want := ""  # the character to make ahead ("" = none)
const PREFETCH_ROAD_USEC := 4000  # roads routed per menu frame (keeps the menu smooth)


## Starts making `path`'s world ahead (once the one under way, if another, is finished).
## NOPREFETCH in the environment turns it off (timing comparisons).
func prefetch(path: String) -> void:
	if OS.has_environment("NOPREFETCH"):
		return
	_want = path
	if _pre.is_empty():
		_start_prefetch()


## What the world made ahead has to be called for the game being entered: the character's save, or for a new
## character the seed the creation screen showed (`seed_key`); "" when nothing made ahead is that world.
func _entry_key() -> String:
	if has_prefetch(save_path):
		return save_path
	if not new_character.is_empty() and has_prefetch(seed_key(int(new_character.get("seed", 0)))):
		return seed_key(int(new_character["seed"]))
	return ""


## The name of the world made ahead for a new character (the seed is chosen on the creation screen, so the world
## can be made while the player picks a name and a class).
static func seed_key(seed_value: int) -> String:
	return "seed:%d" % seed_value


## True when what is made ahead is the world of the game about to be entered (`path`'s character, or `spec`'s seed).
func has_prefetch_for(path: String, spec: Dictionary) -> bool:
	if has_prefetch(path):
		return true
	return not spec.is_empty() and has_prefetch(seed_key(int(spec.get("seed", 0))))


## True when the world for `path` is being made ahead (or is ready).
func has_prefetch(path: String) -> bool:
	return not _pre.is_empty() and String(_pre["path"]) == path


## True while a worker is still on it (Main waits for that; the roads it can carry on itself).
func prefetch_busy() -> bool:
	return _pre_busy()


func _pre_busy() -> bool:
	return not _pre.is_empty() and String(_pre["phase"]) in ["world", "looks"]


## Hands the world made ahead to Main (once not busy):
## {generator, looks: [[layers, weapon], ...], built: [SpriteFrames, ...]}.
func take_prefetch() -> Dictionary:
	var out := {"generator": _pre["generator"], "looks": _pre.get("looks", []), "built": _pre.get("built", [])}
	_pre = {}
	_want = ""
	return out


func _start_prefetch() -> void:
	if _want == "":
		return
	var is_new := _want.begins_with("seed:")  # (a new character's world: no save, no cache, the hero starts at the town)
	var d := SaveGame.read("user://no_such_save.dat" if is_new else _want)  # (sets the layout version this world is made with)
	if d.is_empty() and not is_new:
		_want = ""
		return
	var seed_value := int(_want.substr(5)) if is_new else int(d.get("seed", 0))
	var cell: Variant = null if is_new else (d.get("hero", {}) as Dictionary).get("cell", null)
	var cfg := GameData.load_json("res://data/world_gen.json")
	var made: Array = []
	_pre = {"path": _want, "seed": seed_value, "cell": cell, "phase": "world", "made": made, "new": is_new}
	var cache_path := "" if is_new else WorldCache.path_for(_want)
	_pre["task"] = WorkerThreadPool.add_task(func() -> void:
		var gen := WorldGenerator.new(seed_value, cfg, {} if cache_path == "" else WorldCache.read(cache_path, seed_value))  # (the world cache, if a valid one)
		made.append(gen)
		var at: Variant = gen.town.spawn_cell if cache_path == "" else cell  # (a new hero starts at the town)
		if at is Vector2i:
			gen.waystones.near(at, 90.0)  # (what placing the hero there looks up)
		SettlementStreamer.warm_up_scenery())


func _process(_delta: float) -> void:
	if _pre.is_empty():
		return
	match String(_pre["phase"]):
		"world":
			if not WorkerThreadPool.is_task_completed(int(_pre["task"])):
				return
			WorkerThreadPool.wait_for_task_completion(int(_pre["task"]))
			_pre.erase("task")
			_pre["generator"] = (_pre["made"] as Array)[0]
			if _want != String(_pre["path"]):
				_restart_prefetch()
				return
			if (_pre["cell"] is Vector2i) == false and bool(_pre.get("new", false)):
				_pre["cell"] = (_pre["generator"] as WorldGenerator).town.spawn_cell
			var gen: WorldGenerator = _pre["generator"]
			var looks: Array = SettlementStreamer.townsfolk_looks(gen.town).filter(func(l: Array) -> bool:
				return not HeroSprites.is_cached(l[0], l[1], HeroSprites.WALK_ONLY_COLUMNS))
			var built: Array = []
			built.resize(looks.size())
			_pre["looks"] = looks
			_pre["built"] = built
			_pre["group"] = WorkerThreadPool.add_group_task(func(i: int) -> void:
				built[i] = HeroSprites.build(looks[i][0], looks[i][1], HeroSprites.WALK_ONLY_COLUMNS), looks.size())
			_pre["phase"] = "looks"
		"looks":
			if not WorkerThreadPool.is_group_task_completed(int(_pre["group"])):
				return
			WorkerThreadPool.wait_for_group_task_completion(int(_pre["group"]))
			_pre.erase("group")
			_pre["phase"] = "roads" if _pre["cell"] is Vector2i else "done"
		"roads":
			if _want != String(_pre["path"]):
				_restart_prefetch()
			elif (_pre["generator"] as WorldGenerator).roads.warm_step(_pre["cell"], PREFETCH_ROAD_USEC, Roads.JUMP_MARGIN, false):
				_pre["phase"] = "done"
		"done":
			if _want != String(_pre["path"]):
				_restart_prefetch()


func _restart_prefetch() -> void:
	_drop_prefetch()
	_start_prefetch()


## Puts away a world made ahead (only once no worker is on it): its own worker jobs are stopped.
func _drop_prefetch() -> void:
	if _pre.is_empty():
		return
	var gen: WorldGenerator = _pre.get("generator", null)
	_pre = {}
	if gen != null:
		gen.pois.finish_village_job()
		gen.roads.stop_prelink()
		if gen.sites != null:
			gen.sites.wait_all()


func _exit_tree() -> void:
	if _pre.is_empty():
		return
	if _pre.has("task"):
		WorkerThreadPool.wait_for_task_completion(int(_pre["task"]))
		if not (_pre["made"] as Array).is_empty():
			_pre["generator"] = (_pre["made"] as Array)[0]
	if _pre.has("group"):
		WorkerThreadPool.wait_for_group_task_completion(int(_pre["group"]))
	_drop_prefetch()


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
	forget_left()  # (left for the menu on purpose)
	save_path = ""
	new_character = {}
	get_tree().paused = false
	get_tree().change_scene_to_file("res://scenes/menu.tscn")
