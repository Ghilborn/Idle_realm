extends "res://tools/world3d/boat_shot.gd"
## Pictures and films of the fish in the waters, many places in one go (the game starts only once):
##   bash tools/world3d/fish_shot.sh OUT --tour=@-189_-183,@-326_194,pier --hour=14        OUT_at-189_-183.png ...: he stands on that cell, or at the harbour of the city
##   --film=160: a film of each stop (jpg, 20 a second);  --wait=9: seconds before the picture


func _ashore() -> void:
	_shore = true
	var gen: WorldGenerator = _m.generator
	_hero.bag.add("fishing_rod")
	_hour(_o.hour)
	for stop: String in str(_o.tour).replace("/", ",").split(",", false):
		var what := stop.get_slice(":", 0)
		var at := Vector2i.ZERO
		_shore = true
		if what == "pier":  # he stands at the harbour of the city
			for pier: Dictionary in gen.town.piers():
				var trip := Sailing.trip_for(gen, pier, 0)
				if not trip.is_empty():
					at = trip.embark
		elif what.begins_with("@"):  # @x_y
			at = Vector2i(int(what.substr(1).get_slice("_", 0)), int(what.get_slice("_", 1)))
		_hero.teleport(at)
		_hero.fish_phase = ""
		_m.world.on_hero_moved(_hero.cell, _hero.reveal_radius())
		await _stand()
		if what.begins_with("@") or what == "pier":
			_shore = false  # (he only stands there)
			_hero.state = Walker.State.RESTING
		for i in int(float(_o.get("wait", "9")) * 30.0):
			_tick()
		await _stand()
		await _shoot("%s_%s" % [_o.out, stop.replace(":", "").replace("@", "at")], "shore", _o.hour)
	quit()

