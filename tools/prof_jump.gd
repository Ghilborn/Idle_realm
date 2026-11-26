extends SceneTree
## Dev: frame times around a far jump (teleport) in the running game.
##   Godot --path . --resolution 720x1280 --script res://tools/prof_jump.gd -- --seed=2 [--to=-979,-727]
var _t := 0.0
var _last := 0
var _jumped := -1.0
var _to := Vector2i(-979, -727)
var _worst := 0.0
var _slow: Array = []
var _pre: Array = []
var _arrived := -1.0


func _initialize() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--to="):
			var p := a.trim_prefix("--to=").split(",")
			_to = Vector2i(int(p[0]), int(p[1]))
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 60
	change_scene_to_file("res://scenes/main.tscn")


func _process(delta: float) -> bool:
	_t += delta
	var now := Time.get_ticks_usec()
	var ms := (now - _last) / 1000.0
	_last = now
	var spans: Dictionary = Prof.take()
	if _jumped >= 0.0 and _arrived < 0.0 and current_scene.hero.cell.x < -500:
		_arrived = _t - _jumped
		print("JUMP arrived after %.2f s" % _arrived)
	if _jumped < 0.0 and _t > 4.0:
		_pre.append(ms)
	if _jumped >= 0.0 and ms > 30.0:
		var parts: Array = []
		for k: String in spans:
			if spans[k] > 1.0:
				parts.append("%s %.1f" % [k, spans[k]])
		print("JUMP slow t+%.2f %.1f ms phase %s: %s" % [_t - _jumped, ms, str(current_scene.get("jump_fade").phase if current_scene.get("jump_fade") != null else -1), ", ".join(parts)])
		_worst = maxf(_worst, ms)
	if int(_t) != int(_t - delta) and int(_t) % 3 == 0:
		print("JUMP t=%d scene=%s" % [int(_t), str(current_scene)])
	if _jumped < 0.0 and _t > 8.0 and current_scene != null and current_scene.get("hero") != null:
		var h = current_scene.hero
		_jumped = _t
		h.jump_to(_to, Callable(), 6)
		print("JUMP requested")
	if _jumped >= 0.0 and _t > _jumped + 25.0:
		_pre.sort()
		print("JUMP pre-jump median %.1f max %.1f ms" % [_pre[_pre.size() / 2], _pre.back()])
		print("JUMP done: worst frame %.1f ms, hero at %s" % [_worst, current_scene.hero.cell])
		return true
	return false
