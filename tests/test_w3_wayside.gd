extends RefCounted
## World rebuild S4-06: what stands beside the country roads (WaysideLayer) stops everybody on its cell and nowhere else. Found by tests/run_tests.gd.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func cases() -> Array:
	return [["world3d: what stands beside a country road is solid and leaves the road free", beside], ["world3d: a model for all that stands beside the roads", models]]


func beside() -> void:
	var cfg: Dictionary = runner.get("_world_cfg")
	WaysideLayer.on = 0
	var bare := WorldGenerator.new(7, cfg)
	WaysideLayer.on = 1
	var gen := WorldGenerator.new(7, cfg)
	var seen := 0
	for y in range(-9, -5):
		for x in range(-9, -5):
			var c := WaysideLayer.place_in(gen, Vector2i(x, y))
			if c == WaysideLayer.NONE:
				continue
			seen += 1
			_check(not gen.is_walkable(c), "one can walk through what stands at %s" % c)
			_check(gen.roads.is_road(c + Vector2i.RIGHT) or gen.roads.is_road(c + Vector2i.DOWN), "no road beside %s" % c)
			for i in 25:
				var q := c + Vector2i(i % 5 - 2, i / 5 - 2)
				if q != c:
					_check(gen.tile_at(q) == bare.tile_at(q), "%s beside %s has changed" % [q, c])
	_check(seen >= 3, "only %d things in 16 squares" % seen)
	WaysideLayer.on = -1


func models() -> void:
	for k: Array in WaysideLayer.KINDS:
		_check(Pieces3D.mesh_of(k[0]) != null, "no model for %s" % k[0])
