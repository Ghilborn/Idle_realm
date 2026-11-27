extends SceneTree
## Dev: frame times around a far jump (teleport) in the running game.
##   Godot --path . --resolution 720x1280 --script res://tools/prof_jump.gd -- --seed=2 [--to=-979,-727] [--warm]
## Cold: the jump (a 1.6 s cast) is asked for at 8 s. --warm: the goal is a likely target from the start and
## the jump waits until JumpWarmer has prepared it in the background (the frames meanwhile are counted too).
var _t := 0.0
var _last := 0
var _jumped := -1.0
var _to := Vector2i(-979, -727)
var _worst := 0.0
var _slow: Array = []
var _pre: Array = []
var _arrived := -1.0
var _warm := false
var _post: Array = []
var _noop := false
var _sum: Dictionary = {}
var _hold := 0.0  # --hold=N: walk N more seconds before jumping (a baseline for the frames without warming)
var _warm_t := -1.0
var _bg_worst := 0.0


func _initialize() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--hold="):
			_hold = float(a.trim_prefix("--hold="))
		if a == "--noop":
			_noop = true
		if a == "--warm":
			_warm = true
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
	if _jumped < 0.0 and _t > 10.0:  # (the first seconds are the game loading)
		_pre.append(ms)
		if _warm and current_scene.jump_warmer.is_warm(_to):
			_post.append(ms)
		for k: String in spans:
			_sum[k] = float(_sum.get(k, 0.0)) + float(spans[k])
		_bg_worst = maxf(_bg_worst, ms)
		if ms > 50.0:
			print("JUMP pre-jump slow %.1f ms at t=%.1f: %s" % [ms, _t, str(spans)])
	if _jumped >= 0.0 and ms > 30.0:
		var parts: Array = []
		for k: String in spans:
			if spans[k] > 1.0:
				parts.append("%s %.1f" % [k, spans[k]])
		print("JUMP slow t+%.2f %.1f ms channelling %s: %s" % [_t - _jumped, ms, str(current_scene.jump_warmer.is_channelling()), ", ".join(parts)])
		_worst = maxf(_worst, ms)
	if int(_t) != int(_t - delta) and int(_t) % 3 == 0:
		print("JUMP t=%d scene=%s" % [int(_t), str(current_scene)])
	if _warm and _warm_t < 0.0 and _t > 10.0 and current_scene != null and current_scene.get("jump_warmer") != null:
		current_scene.jump_warmer.targets = func() -> Array[Vector2i]: return [_to] as Array[Vector2i]
		_warm_t = _t
		if _noop:
			current_scene.jump_warmer.prepare = func(_a: Vector2i, _b: int, _c: bool) -> bool: return false
	var ready: bool = _t > 10.0 + _hold and (not _warm or _noop and _t > 10.0 + _hold or current_scene.jump_warmer.is_warm(_to))
	if _warm and _jumped < 0.0 and _t > 10.0 and int(_t * 10.0) % 20 == 0 and not ready:
		print("JUMP waiting for the background warm-up, t=%.1f" % _t)
	if _jumped < 0.0 and ready and current_scene != null and current_scene.get("hero") != null:
		var h = current_scene.hero
		_jumped = _t
		print("JUMP warm after %.1f s" % (_t - _warm_t))
		h.jump_to(_to, Callable(), 6, 0.5)
		print("JUMP requested")
	if _jumped >= 0.0 and _t > _jumped + 25.0:
		_pre.sort()
		var avg: Array = []
		for k: String in _sum:
			if _sum[k] / _pre.size() > 0.2:
				avg.append("%s %.2f" % [k, _sum[k] / _pre.size()])
		print("JUMP pre-jump average ms per frame: ", ", ".join(avg))
		_post.sort()
		if _post.size() > 10:
			print("JUMP after warm-up: median %.1f p99 %.1f over %d frames" % [_post[_post.size() / 2], _post[int(_post.size() * 0.99)], _post.size()])
		print("JUMP pre-jump median %.1f p99 %.1f max %.1f ms over %d frames" % [_pre[_pre.size() / 2], _pre[int(_pre.size() * 0.99)], _pre.back(), _pre.size()])
		print("JUMP channel %.2f s, worst frame before the jump %.1f ms" % [current_scene.jump_warmer.channel_seconds, _bg_worst])
		print("JUMP done: worst frame %.1f ms, hero at %s" % [_worst, current_scene.hero.cell])
		return true
	return false
