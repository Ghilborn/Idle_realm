extends RefCounted
## The loading screen's detail line: what is being read or made, and how long it has stayed there.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func all() -> void:
	LoadDetail.enabled = false
	LoadDetail.clear()
	LoadDetail.note("ignored while the screen is down")
	_check(LoadDetail.text() == "", "load detail: nothing is noted while no loading screen is up")
	LoadDetail.enabled = true
	GameData.load_json("res://data/fishing.json")
	_check(LoadDetail.text() == "Reading data/fishing.json", "load detail: a data file read names the file (%s)" % LoadDetail.text())
	LoadDetail.note("World: rivers and lakes")
	_check(LoadDetail.text() == "World: rivers and lakes" and LoadDetail.quiet_seconds() < 1.0, "load detail: a note replaces the last and restarts the clock")
	var screen := LoadingScreen.new()
	screen.begin()
	_check(screen._detail_label != null and screen._detail_label.text == "", "load detail: the screen has the line and starts empty")
	LoadDetail.note("Reading data/hero.json")
	screen._process(0.016)
	_check(screen._detail_label.text == "Reading data/hero.json", "load detail: the screen shows it")
	screen.free()
	LoadDetail.enabled = false
	LoadDetail.clear()
