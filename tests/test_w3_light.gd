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
		var way: Vector3 = now.sun_dir
		_check(way.x - way.z > 0.7, "at minute %d the shadows do not fall to the right of the screen" % m)
		_check(way.z < -0.3, "at minute %d the walls that face the lower left get no light" % m)
		_check((now.sun_dir_in as Vector3).x + (now.sun_dir_in as Vector3).z > 0.3, "at minute %d the stored sun of the rooms has left its place" % m)
		before = now
	_check((c.at(22.0).sky_in as Vector3).is_equal_approx(Vector3(0.10, 0.14, 0.27)), "the rooms at 22:00 have not kept the night they were approved in: %s" % c.at(22.0).sky_in)


func night_is_darker() -> void:
	var c := SkyClock.new()
	var noon := c.at(12.0)
	for h: float in [22.0, 0.0, 1.0, 3.0]:
		var night := c.at(h)
		_check((night.sky as Vector3).length() < (noon.sky as Vector3).length() * 0.5 and (night.sun as Vector3).length() < (noon.sun as Vector3).length() * 0.3, "at %s it is nearly as bright as at noon" % h)
		_check(float(night.lamps) > 0.7 and float(noon.lamps) < 0.2, "lamps %.2f at %s, %.2f at noon" % [night.lamps, h, noon.lamps])
		_check((night.sky as Vector3).z > (night.sky as Vector3).x * 1.5, "the night at %s is not cool: %s" % [h, night.sky])


## Fire light lives as in the owner's reference GIF: beats of two to four a second, spread by 0.10 to 0.13; the radius within 5%.
func fire_lives() -> void:
	var n := 3000
	var all: Array[float] = []
	var sum := 0.0
	var step := 0.0
	var alike := 0.0
	var turns := 0
	for i in n:
		var t := i / 10.0  # (as the pictures of the GIF)
		var now := FireLight.at(t, 3.0)
		all.append(now)
		sum += now
		_check(now >= 0.67 and now <= 1.56, "an open fire burns %.2f as strong as it was made" % now)
		_check(absf(FireLight.at(t, 3.0, false) - 1.0) <= 0.0501, "a lantern goes further than 5%")
		_check(absf(FireLight.size(t, 3.0) - 1.0) <= 0.0501, "a pool's radius goes further than 5%")
		alike += (now - 1.0) * (FireLight.at(t, 3.1) - 1.0)
		if i > 0:
			step += absf(now - all[i - 1])
		if i > 1 and (now - all[i - 1]) * (all[i - 1] - all[i - 2]) < 0.0:
			turns += 1
		var s := FireLight.shake(t, 3.0)
		_check(absf(s.x) <= 1.0 and absf(s.y) <= 1.0, "a flame leaves its place: %s" % s)
	var mean := sum / n
	var spread := 0.0
	for v in all:
		spread += (v - mean) * (v - mean)
	spread = sqrt(spread / n)
	_check(absf(mean - 1.0) < 0.02, "fires burn %.3f as bright as they were made" % mean)
	_check(spread > 0.145 and spread < 0.205, "the light is spread by %.3f, not by about 0.17 (of which the ground shows 0.10, as the reference)" % spread)
	_check(step / n > 0.10 and step / n < 0.22, "in a tenth of a second it changes by %.3f" % (step / n))
	_check(turns / 2.0 / (n / 10.0) > 2.0 and turns / 2.0 / (n / 10.0) < 4.5, "%.1f beats a second" % (turns / 2.0 / (n / 10.0)))
	_check(absf(alike / n) < 0.3 * spread * spread, "two flames burn alike")
	print("  fire: mean %.3f spread %.3f step %.3f beats %.1f" % [mean, spread, step / n, turns / 2.0 / (n / 10.0)])
	_check(not FireLight.is_fire(Color(0.45, 0.65, 1.0)) and not FireLight.is_fire(Color(0.40, 1.0, 0.52)), "magic burns like a fire")
	_check(FireLight.is_fire(Color(1.0, 0.8, 0.5)) and FireLight.is_fire(Color(1.0, 0.6, 0.3)), "a lantern or a brazier is no fire")
	var g := LightGrid.new()
	var lamp := g.add(Vector2.ZERO, Color.WHITE, 4.0)
	g.burn(lamp, 1.05, Vector2(-1.0, 1.0))
	_check(is_equal_approx(g.lamps()[0].size, 1.05) and is_equal_approx(g.lamps()[0].reach, 4.0), "the pool does not keep its own radius")
	_check(is_equal_approx(g.lamps()[0].shake, 0.99), "the flame's place is packed wrongly: %f" % g.lamps()[0].shake)
	g.free()


## Whatever stands about throws a shadow from the lamps, but for what light goes through; and every fire has the flame of its size.
func things_throw_shadows() -> void:
	for id: String in ["st_tent", "st_chest", "st_barrel", "st_crate", "st_wagon_full", "st_statue_knight", "st_well", "st_stall", "tr_bush_hedge"]:
		_check(LampKeeper.stops_lamps(id), "%s throws no shadow from a lamp" % id)
	for id: String in ["st_fence_iron", "st_fence_wood", "st_cage", "st_ladder", "st_laundry"]:
		_check(not LampKeeper.stops_lamps(id), "%s stops the light, though one sees through it" % id)
	for kind: Array in [["flame", 0.56], ["flame", 0.30], ["flame", 0.058], ["fire", 1.0], ["candle", 1.0]]:
		var node := Fx3D.make(kind[0], Vector3.ZERO, kind[1])
		var shader: String = ((node as GeometryInstance3D).material_override as ShaderMaterial).shader.resource_path.get_file()
		_check(shader == ("fx_candle.gdshader" if kind[0] == "candle" or kind[1] < Fx3D.SMALL else "fx_fire.gdshader"), "%s of size %s burns with %s" % [kind[0], kind[1], shader])
		node.free()


## Everybody who may stand by a fire has a shadow of their own size, and only the nearest reach the graphics chip.
func people_throw_shadows() -> void:
	var table: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(Actor3D.FILE))
	for kind: String in GameData.load_json("res://data/monsters.json").monsters:
		_check(table.has(kind) and table[kind].has("tall"), "%s has no height in actors.json" % kind)
	var small := Actor3D.new("chicken")
	var large := Actor3D.new("bog_witch")
	_check(small.bulk().y < 0.5 and large.bulk().y > 4.0 and large.bulk().x > small.bulk().x, "a chicken (%s) and a bog witch (%s)" % [small.bulk(), large.bulk()])
	small.free()
	large.free()
	var g := LightGrid.new()
	var all: Array[Vector4] = []
	for i in 40:
		all.append(Vector4(40.0 - i, 0.0, 0.2, 1.6))
	g.people(all, Vector2.ZERO)
	_check(g._walkers.size() == LightGrid.WALKERS and g._walkers.all(func(w: Vector4) -> bool: return w.x <= LightGrid.WALKERS), "not the nearest throw shadows")
	g.shift(Vector2(5.0, 0.0))
	_check(is_equal_approx(g._walkers[0].x, 6.0), "their places do not move with the world: %s" % g._walkers[0])
	g.free()


func outline_shadows() -> void:
	var g := LightGrid.new()
	var red := Color(2.8, 0.9, 0.2)
	g.add(Vector2(0.4, 0.0), red, 5.0)  # in the hand
	_check(FlameShadow.strongest(g, Vector2.ZERO, 0.0).is_empty(), "the torch in the hand throws its bearer's shadow")
	g.add(Vector2(3.0, 0.0), red, 12.0)
	g.add(Vector2(0.0, 7.0), red, 12.0)
	_check(FlameShadow.strongest(g, Vector2.ZERO, 0.0).get("at") == Vector2(3.0, 0.0), "not the strongest flame")
	_check(FlameShadow.strongest(g, Vector2.ZERO, 30.0).is_empty(), "a fire throws shadows in broad daylight")
	for far: float in [0.8, 2.0, 5.0, 9.0]:
		for tall: float in [0.35, 1.65, 6.0]:
			var high := FlameShadow.height_of(tall, far, 0.4)
			_check(high > tall and far * tall / (high - tall) < FlameShadow.LONGEST + 0.01, "the shadow of %s at %s from a low fire is %s long" % [tall, far, far * tall / (high - tall)])
	g.free()
