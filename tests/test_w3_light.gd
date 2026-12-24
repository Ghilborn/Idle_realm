extends RefCounted
## World rebuild: the hours of the day (SkyClock) and the live light grid's bookkeeping. Run from tests/run_tests.gd.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


## Minute by minute through a day and over midnight: nothing jumps.
func hours_blend() -> void:
	var c := SkyClock.new()
	var before := c.at(0.0)
	for m in range(1, 1441):
		var now := c.at(m / 60.0)
		for k: String in now:
			var step: float = absf(now[k] - before[k]) if now[k] is float else (now[k] as Vector3).distance_to(before[k])
			_check(step < 0.05, "%s jumps by %.3f at %02d:%02d" % [k, step, m / 60, m % 60])
		_check(absf((now.sun_dir as Vector3).length() - 1.0) < 0.001 and (now.sun_dir as Vector3).y < -0.2, "the sun shines along %s at minute %d" % [now.sun_dir, m])
		_check((now.sun_dir as Vector3).x + (now.sun_dir as Vector3).z > 0.3, "at minute %d the shadows do not fall towards the lower half of the screen" % m)
		before = now
	_check((c.at(22.0).sky as Vector3).is_equal_approx(Vector3(0.10, 0.14, 0.27)), "22:00 is not the night of light.json: %s" % c.at(22.0).sky)


func night_is_darker() -> void:
	var c := SkyClock.new()
	var noon := c.at(12.0)
	for h: float in [22.0, 0.0, 1.0, 3.0]:
		var night := c.at(h)
		_check((night.sky as Vector3).length() < (noon.sky as Vector3).length() * 0.5 and (night.sun as Vector3).length() < (noon.sun as Vector3).length() * 0.3, "at %s it is nearly as bright as at noon" % h)
		_check(float(night.lamps) > 0.7 and float(noon.lamps) < 0.2, "lamps %.2f at %s, %.2f at noon" % [night.lamps, h, noon.lamps])
		_check((night.sky as Vector3).z > (night.sky as Vector3).x * 1.8, "the night at %s is not blue: %s" % [h, night.sky])
