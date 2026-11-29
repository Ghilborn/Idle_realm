extends SceneTree
## Dev: wall time from "Play" / "New game" in the menu to the first frame the hero can move (Main's loading
## screen gone), the same path the menu takes (Session.start_new / Session.play). Phase times come from
## Main's LOADPROF marks (set LOADPROF=1).
##   LOADPROF=1 NOPREFETCH=1 Godot --headless --path . --script res://tools/prof_load.gd -- --seed=7 --mode=new|load
## `--mode=load` first makes a new character (saved), then times Session.play on it in a second run, so run
## `--mode=new` first for that seed (it leaves user://prof_load_<seed>.dat behind). Prints PROFLOAD lines.
var _t0 := 0
var _seed := 7
var _mode := "new"
var _path := ""
var _tag := ""
var _phase := 0


func _initialize() -> void:
	process_frame.connect(_begin, CONNECT_ONE_SHOT)


func _begin() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seed="):
			_seed = int(a.substr(7))
		elif a.begins_with("--tag="):
			_tag = a.substr(6)
		elif a.begins_with("--mode="):
			_mode = a.substr(7)
	_path = "user://prof_load_%s%d.dat" % [_tag, _seed]
	var session: Node = root.get_node("Session")
	_t0 = Time.get_ticks_msec()
	if _mode == "new":
		DirAccess.remove_absolute(_path)
		session.new_character = {"name": "Prof", "seed": _seed, "female": false}
		session.save_path = _path
		session._enter_game("Creating character…")
	else:
		session.play(_path)


func _process(_delta: float) -> bool:
	var session: Node = root.get_node("Session")
	var main := current_scene
	if main != null and String(main.scene_file_path).ends_with("main.tscn") and main.get("_loaded") == true and not session.loading_shown():
		print("PROFLOAD %s seed=%d total_ms=%d" % [_mode, _seed, Time.get_ticks_msec() - _t0])
		if _mode == "new":
			main.call("save_game")
			print("PROFLOAD saved ", FileAccess.file_exists(_path))
		quit()
	elif Time.get_ticks_msec() - _t0 > 900000:
		print("PROFLOAD timeout")
		quit()
	return false
