extends RefCounted
## World rebuild: watch mode (WatchMode, S5-25). Found by tests/run_tests.gd.

const HALF := Vector2(360, 640)

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func cases() -> Array:
	return [["world3d: watch mode: switched off, and never land beyond the furthest view", frame], ["world3d: watch mode: the hero at a third of the picture", third],
		["world3d: watch mode: the camera glides no faster than it may", slow], ["world3d: watch mode: fewer pictures a second, and all of them back after it", pictures],
		["world3d: watch mode: it never changes the zoom and has no camera button", still]]


func frame() -> void:
	var asked := Array(OS.get_cmdline_user_args()).any(func(a: String) -> bool: return a.begins_with("--watch="))
	_check(asked or WatchMode.wanted() == 0.0, "watch mode is on though nobody asked")
	for z: float in [1.0, 1.1, 1.3, 1.6, 1.8]:
		for to: Vector2 in [Vector2(500, 0), Vector2(-500, 300), Vector2(0, -500), Vector2(10, 10)]:
			var at := WatchMode.place(to, HALF, z, 1.0)
			_check(absf(at.x) + HALF.x / z <= HALF.x + 0.01 and absf(at.y) + HALF.y / z <= HALF.y + 0.01, "zoom %.1f towards %s shows land that need not be there" % [z, to])
	_check(WatchMode.place(Vector2(500, 0), HALF, 1.0, 1.0) == Vector2.ZERO, "at the furthest zoom he must stand in the middle")


func third() -> void:
	var at := WatchMode.place(Vector2(500, 0), HALF, 1.8, 1.0)
	var on_screen := (HALF.x - at.x * 1.8) / (HALF.x * 2.0)
	_check(absf(on_screen - 1.0 / 3.0) < 0.01, "he stands at %.2f of the picture" % on_screen)


func slow() -> void:
	var at := Vector2.ZERO
	var fastest := 0.0
	for i in 600:
		var next := WatchMode.glide(at, Vector2(90, 40), 1.0 / 30.0)
		fastest = maxf(fastest, next.distance_to(at) * 30.0 / Iso3D.PX)
		at = next
	_check(fastest <= float(WatchMode.book().move) + 0.001, "%.2f units a second" % fastest)
	_check(at.distance_to(Vector2(90, 40)) < 1.0, "it never arrives: %s" % at)


func pictures() -> void:
	var had := Quality3D.now
	Quality3D.now = {"fps": 60}
	Quality3D.most = 30
	_check(Quality3D.goal() == 30, "watch mode wants %d pictures" % Quality3D.goal())
	Quality3D.most = 0
	_check(Quality3D.goal() == 60, "%d pictures after it" % Quality3D.goal())
	Quality3D.now = had


## The owner, 30 December: no zoom, no camera button.
func still() -> void:
	var words := FileAccess.get_file_as_string("res://scripts/world3d/watch_mode.gd")
	_check(not words.contains("camera.zoom =") and not words.contains("save_png"), "it zooms or takes photos")
	_check(not WatchMode.book().has("zoom"), "watch.json has a zoom")
