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
var _nocache := false
var _ahead := false  # --ahead: a new game whose world was made while the creation screen was open
var _waiting := false
var _wait_cache := false
var _phase := 0


func _initialize() -> void:
	process_frame.connect(_begin, CONNECT_ONE_SHOT)


func _begin() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seed="):
			_seed = int(a.substr(7))
		elif a == "--ahead":
			_ahead = true
		elif a == "--nocache":
			_nocache = true
		elif a.begins_with("--tag="):
			_tag = a.substr(6)
		elif a.begins_with("--mode="):
			_mode = a.substr(7)
	_path = "user://prof_load_%s%d.dat" % [_tag, _seed]
	var session: Node = root.get_node("Session")
	if _nocache:
		WorldCache.delete(_path)
	if _ahead:  # (as the menu: a new character's world from the creation screen, a saved one from the title screen)
		session.prefetch(session.seed_key(_seed) if _mode == "new" else _path)
		_waiting = true
		return
	_go(session)


func _go(session: Node) -> void:
	_t0 = Time.get_ticks_msec()
	if _mode == "new":
		DirAccess.remove_absolute(_path)
		WorldCache.delete(_path)
		session.new_character = {"name": "Prof", "seed": _seed, "female": false}
		session.save_path = _path
		session._enter_game("Creating character…")
	else:
		session.play(_path)


func _process(_delta: float) -> bool:
	var session: Node = root.get_node("Session")
	if _waiting:  # (the creation screen is open: the world is made ahead; then "Begin")
		if not session._pre.is_empty() and String(session._pre["phase"]) == "done":
			_waiting = false
			_go(session)
		return false
	var main := current_scene
	if main != null and String(main.scene_file_path).ends_with("main.tscn") and main.get("_loaded") == true and not session.loading_shown():
		if not _wait_cache:
			_wait_cache = true
			var gen: Variant = main.get("generator")
			print("PROFLOAD %s seed=%d total_ms=%d cache_used=%s" % [_mode, _seed, Time.get_ticks_msec() - _t0, str(gen.cache_used) if gen != null else "?"])
			if _mode == "new":
				main.call("save_game")
				print("PROFLOAD saved ", FileAccess.file_exists(_path))
		if _mode == "new" and not FileAccess.file_exists(WorldCache.path_for(_path)) and Time.get_ticks_msec() - _t0 < 300000:
			return false  # (the world cache is written a few seconds after loading: wait for it)
		if _mode == "new":
			print("PROFLOAD cache bytes=", FileAccess.get_file_as_bytes(WorldCache.path_for(_path)).size())
		quit()
	elif Time.get_ticks_msec() - _t0 > 900000:
		print("PROFLOAD timeout")
		quit()
	return false
