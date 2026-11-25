extends SceneTree
## Dev: frame times of the running game. Prints the percentiles and the slow frames with what they spent it on
## (Prof spans), and how far apart the spikes are.
##   Godot --path . --resolution 720x1280 --script res://tools/prof_frames.gd -- --seed=7 --start-biome=grassland [--secs=40]

var _t := 0.0
var _last := 0
var _rows: Array = []
var _secs := 40.0


func _initialize() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--secs="):
			_secs = float(a.trim_prefix("--secs="))
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	Engine.max_fps = 60
	change_scene_to_file("res://scenes/main.tscn")


func _process(delta: float) -> bool:
	_t += delta
	var now := Time.get_ticks_usec()
	if _t > 10.0:  # (loading and the first screenful are not what we measure)
		var spans: Dictionary = Prof.take()
		_rows.append([_t, Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0, (now - _last) / 1000.0, spans])
	else:
		Prof.take()
	_last = now
	if _t > 10.0 + _secs:
		_report()
		return true
	return false


func _report() -> void:
	var d: Array = _rows.map(func(r: Array) -> float: return r[2])
	var s := d.duplicate()
	s.sort()
	print("PROF frames %d  median %.1f  p95 %.1f  p99 %.1f  max %.1f ms" % [s.size(), s[s.size() / 2], s[int(s.size() * 0.95)], s[int(s.size() * 0.99)], s.back()])
	var total := {}
	var worst := {}
	for r: Array in _rows:
		for k: String in r[3]:
			total[k] = float(total.get(k, 0.0)) + float(r[3][k])
			worst[k] = maxf(float(worst.get(k, 0.0)), float(r[3][k]))
	var keys := total.keys()
	keys.sort_custom(func(a: String, b: String) -> bool: return worst[a] > worst[b])
	for k: String in keys:
		print("PROF span %-28s mean %.2f  worst %.1f ms" % [k, float(total[k]) / _rows.size(), worst[k]])
	for r: Array in _rows:
		if r[2] > maxf(22.0, float(s[s.size() / 2]) * 1.4):
			var parts: Array = []
			for k: String in r[3]:
				if r[3][k] > 1.0:
					parts.append("%s %.1f" % [k, r[3][k]])
			print("PROF slow t=%.2f %.1f ms: %s" % [r[0], r[2], ", ".join(parts)])
