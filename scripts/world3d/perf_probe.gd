class_name PerfProbe
extends CanvasLayer
## Measures the 3D world while it runs: a line a second in user://perf3d.csv and on the screen (docs/plans/world_rebuild/GUIDE.md 8.4).
## Times are honest only on a real graphics chip; draw calls, triangles and memory are the same everywhere.

const FILE := "user://perf3d.csv"
const HEAD := "time,place,step,fps,frame95_ms,longest_ms,script_ms,graphics_ms,calls,triangles,texture_mb"

var place := ""
var rows: Array[Dictionary] = []  # since the last take()

var _label := Label.new()
var _frames := PackedFloat32Array()
var _script := 0.0
var _began := 0
var _before := Time.get_ticks_usec()
var _late := 0  # frames that came more than a quarter too late
var _why := {}  # what was going on in the late frames -> how many
var _last_script := 0.0
var _gpu := PackedFloat32Array([0.0, 0.0, 0.0])  # of the last three frames (the chip's time comes a frame or two late)
var _made := 0  # shaders made so far
var _graphics := 0.0
var _since := 0.0


func _ready() -> void:
	layer = 90
	for end: bool in [false, true]:
		var m := Mark.new()
		m.probe = self
		m.last = end
		m.process_priority = 1000000 if end else -1000000
		add_child(m)
	_label.position = Vector2(14, 90)
	_label.add_theme_font_size_override("font_size", 20)
	_label.add_theme_color_override("font_outline_color", Color.BLACK)
	_label.add_theme_constant_override("outline_size", 6)
	add_child(_label)
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	var f := FileAccess.open(FILE, FileAccess.WRITE)
	if f != null:
		f.store_line(HEAD)


func _exit_tree() -> void:
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), false)


## Stands before or behind all other nodes in the frame, so that the time between the two is what the scripts really take. (Godot's own
## TIME_PROCESS is the longest frame of the last second, with the drawing and the waiting for the screen in it: it said up to 100 ms.)
class Mark:
	extends Node
	var probe: PerfProbe
	var last := false

	func _process(_delta: float) -> void:
		if last:
			probe._last_script = (Time.get_ticks_usec() - probe._began) / 1000.0
			probe._script += probe._last_script
		else:
			probe._began = Time.get_ticks_usec()


func _process(_delta: float) -> void:
	var t := Time.get_ticks_usec()
	var took := (t - _before) / 1000.0  # (delta is smoothed and never above 133 ms)
	_before = t
	_frames.append(took)
	var rid := get_viewport().get_viewport_rid()
	_gpu.remove_at(0)
	_gpu.append(RenderingServer.viewport_get_measured_render_time_gpu(rid))
	_graphics += _gpu[2]
	var made := _shaders_made()
	var due := 1000.0 / float(Quality3D.now.get("fps", 60))
	if took > due * 1.25:
		_late += 1
		var build := RenderingServer.viewport_get_measured_render_time_cpu(rid) + RenderingServer.get_frame_setup_time_cpu()
		var why := "waited"  # nobody was busy: the frame only came at the wrong moment
		if made > _made:
			why = "new shader"
		elif _last_script > due * 0.6:
			why = "script"
		elif _last_script + build > due * 0.9:
			why = "handing over"
		elif maxf(_gpu[0], maxf(_gpu[1], _gpu[2])) > due * 0.95:
			why = "graphics"
		_why[why] = int(_why.get(why, 0)) + 1
	_made = made
	_since += took / 1000.0
	if _since >= 1.0:
		_line()


static func _shaders_made() -> int:
	var n := 0
	for what: RenderingServer.RenderingInfo in [RenderingServer.RENDERING_INFO_PIPELINE_COMPILATIONS_CANVAS, RenderingServer.RENDERING_INFO_PIPELINE_COMPILATIONS_MESH,
			RenderingServer.RENDERING_INFO_PIPELINE_COMPILATIONS_SURFACE, RenderingServer.RENDERING_INFO_PIPELINE_COMPILATIONS_DRAW, RenderingServer.RENDERING_INFO_PIPELINE_COMPILATIONS_SPECIALIZATION]:
		n += RenderingServer.get_rendering_info(what)
	return n


func _line() -> void:
	var sorted := _frames.duplicate()
	sorted.sort()
	var n := sorted.size()
	var row := {
		"place": place, "step": Quality3D.step, "fps": n / _since, "frame95_ms": sorted[mini(n - 1, int(n * 0.95))], "longest_ms": sorted[n - 1], "late": 100.0 * _late / n, "frames": n, "why": _why.duplicate(),
		"script_ms": _script / n, "graphics_ms": _graphics / n,
		"calls": int(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)),
		"triangles": int(RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)),
		"texture_mb": RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TEXTURE_MEM_USED) / 1048576.0}
	rows.append(row)
	_frames.clear()
	_late = 0
	_why.clear()
	_script = 0.0
	_graphics = 0.0
	_since = 0.0
	_label.text = "%s  step %d\n%d fps   95%% %.1f ms   longest %.1f ms\nscript %.1f ms   graphics %.1f ms\n%d calls   %d k triangles   %d MB textures" % [
		place, row.step, roundi(row.fps), row.frame95_ms, row.longest_ms, row.script_ms, row.graphics_ms, row.calls, row.triangles / 1000, row.texture_mb]
	var f := FileAccess.open(FILE, FileAccess.READ_WRITE)
	if f != null:
		f.seek_end()
		f.store_line("%.0f,%s,%d,%.1f,%.2f,%.2f,%.2f,%.2f,%d,%d,%.1f" % [Time.get_unix_time_from_system(), place, row.step, row.fps, row.frame95_ms,
			row.longest_ms, row.script_ms, row.graphics_ms, row.calls, row.triangles, row.texture_mb])


## Means and worst cases of everything since the last call, and starts afresh.
func take() -> Dictionary:
	var out := {"seconds": rows.size()}
	if rows.is_empty():
		return out
	for k: String in ["fps", "late", "script_ms", "graphics_ms", "calls", "triangles"]:
		var sum := 0.0
		for r in rows:
			sum += float(r[k])
		out[k] = sum / rows.size()
	for k: String in ["frame95_ms", "longest_ms", "calls", "triangles", "texture_mb"]:
		var top := 0.0
		for r in rows:
			top = maxf(top, float(r[k]))
		out["most_" + k] = top
	var why := {}
	for r in rows:
		for k: String in r.why:
			why[k] = int(why.get(k, 0)) + int(r.why[k])
	out["why"] = why
	rows.clear()
	return out


static func summary(step_name: String, t: Dictionary) -> String:
	return "PERF %-8s %5.1f fps  late %4.1f%%  95%% %6.1f ms  longest %6.1f ms  script %5.2f ms  graphics %6.2f ms  calls %3d (most %3d)  triangles %6d (most %6d)  textures %3d MB  %s" % [
		step_name, t.get("fps", 0.0), t.get("late", 0.0), t.get("most_frame95_ms", 0.0), t.get("most_longest_ms", 0.0), t.get("script_ms", 0.0), t.get("graphics_ms", 0.0),
		int(t.get("calls", 0)), int(t.get("most_calls", 0)), int(t.get("triangles", 0)), int(t.get("most_triangles", 0)), int(t.get("most_texture_mb", 0)),
		", ".join((t.get("why", {}) as Dictionary).keys().map(func(k: String) -> String: return "%s %d" % [k, t.why[k]]))]
