extends RefCounted
## tools/cut_frames.py (cutting frames out of rendered layer sheets, data/frame_keys.json): layers stay in step,
## 5 frames at least, key frames kept, pages within 4096. Runs the tool's own self-test (Python with Pillow).
## The game needs no change for a cut sheet: HeroSprites takes the frame count from the sheet's JSON.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func cut_keeps_layers_in_step() -> void:
	var out: Array = []
	var code := OS.execute("python", [ProjectSettings.globalize_path("res://tools/test_cut_frames.py")], out, true)
	_check(code == 0 and "OK" in str(out), "cut_frames self-test: %s" % str(out))
	var keys := GameData.load_json("res://data/frame_keys.json")
	_check((keys["clips"] as Dictionary).has("shoot") and (keys["clips"] as Dictionary).has("slash"), "frame_keys.json lists the clips")
