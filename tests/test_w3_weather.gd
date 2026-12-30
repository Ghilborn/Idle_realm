extends RefCounted
## Headless unit tests for Weather3D (task S4-09): data config, deterministic weather picking,
## wetness accumulation/drying, wind scaling, lightning flash, and SkyClock dimming.

var _t: SceneTree


func _init(runner: SceneTree) -> void:
	_t = runner


func cases() -> Array:
	return [
		["world3d: weather - weather.json defines clear, cloudy, mist, rain and storm", _cfg_loads],
		["world3d: weather - choice is deterministic from seed, day, slot and biome", _deterministic_pick],
		["world3d: weather - rain raises wetness and wind, clear dries slowly", _wetness_and_wind],
		["world3d: weather - storm dims sky and triggers lightning flash", _storm_and_lightning],
		["world3d: weather - all 5 states set distinct cloud shadow, mist and trigger_lightning", _five_states],
	]


func _cfg_loads() -> void:
	Weather3D.reload_cfg()
	var data := Weather3D.cfg()
	_t.call("_check", not data.is_empty(), "weather.json did not load")
	var kinds: Dictionary = data.get("kinds", {})
	for k: String in Weather3D.KINDS:
		_t.call("_check", kinds.has(k), "missing weather kind %s" % k)


func _deterministic_pick() -> void:
	var a := Weather3D.pick_weather(7, 3, 2, "default", false)
	var b := Weather3D.pick_weather(7, 3, 2, "default", false)
	_t.call("_check", a == b and Weather3D.KINDS.has(a), "weather pick not deterministic: %s vs %s" % [a, b])
	# Town evenings rain roughly 1 in 5 (plus base rain weight).
	var wet_count := 0
	for day in 200:
		var k := Weather3D.pick_weather(13, day, 7, "default", true)
		if k == "rain" or k == "storm":
			wet_count += 1
	_t.call("_check", wet_count >= 35 and wet_count <= 110, "unexpected town evening rain share: %d / 200" % wet_count)


func _wetness_and_wind() -> void:
	var w := Weather3D.new()
	w.forced_kind = "clear"
	w.set_weather("clear", true)
	_t.call("_check", is_zero_approx(w.wetness) and is_zero_approx(w.rain), "clear weather should start dry")

	w.forced_kind = "rain"
	w.set_weather("rain", false)
	for _i in 35:
		w.step(1.0)
	_t.call("_check", w.rain > 0.80 and w.wetness > 0.45, "rain did not build wetness: rain=%.2f wet=%.2f" % [w.rain, w.wetness])
	_t.call("_check", w.wind_strength > 0.55, "rain wind too weak: %.2f" % w.wind_strength)

	# Switching back to clear transitions out of rain and then dries slowly (not instantly).
	var wet_peak := w.wetness
	w.forced_kind = "clear"
	w.set_weather("clear", false)
	for _i in 35:
		w.step(1.0)
	_t.call("_check", w.wetness < wet_peak and w.wetness > 0.15, "street should dry slowly, got %.2f from %.2f" % [w.wetness, wet_peak])
	w.free()


func _storm_and_lightning() -> void:
	var w := Weather3D.new()
	w.forced_kind = "storm"
	w.set_weather("storm", true)
	var clock := SkyClock.new()
	var base := clock.at(22.0)
	var dimmed := w.dim(base)
	_t.call("_check", (dimmed.sky as Vector3).y < (base.sky as Vector3).y, "storm did not dim night sky")
	_t.call("_check", w.wind_strength >= 0.95, "storm wind should be strong: %.2f" % w.wind_strength)

	# Advance until a lightning flash fires.
	var flashed := false
	for _i in 400:
		w.step(0.05)
		if w.lightning_flash > 0.25:
			flashed = true
			var lit := w.dim(base)
			_t.call("_check", (lit.sky as Vector3).y > (base.sky as Vector3).y * 2.0, "lightning flash did not brighten sky")
			break
	_t.call("_check", flashed, "storm never triggered lightning within 20s")
	w.free()


func _five_states() -> void:
	var w := Weather3D.new()
	w.forced_kind = "cloudy"
	w.set_weather("cloudy", true)
	w.step(0.05)
	_t.call("_check", w.cloud_shadow > 0.65 and is_zero_approx(w.rain), "cloudy should cast strong cloud shadow without rain")

	w.forced_kind = "mist"
	w.set_weather("mist", true)
	w.step(0.05)
	_t.call("_check", w.mist > 0.80 and is_zero_approx(w.rain), "mist should raise atmospheric mist without rain")

	w.forced_kind = "storm"
	w.set_weather("storm", true)
	w.trigger_lightning()
	_t.call("_check", w.lightning_flash > 0.80, "trigger_lightning should fire immediate bright flash")
	w.step(0.30)
	_t.call("_check", w.lightning_flash < 0.05, "lightning flash should decay cleanly after duration")
	w.free()
