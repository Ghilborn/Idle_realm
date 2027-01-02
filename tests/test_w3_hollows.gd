extends RefCounted
## World rebuild S5-07: the hollow that mining leaves in a mountain (MinedHollows). The runner finds cases() by itself.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func cases() -> Array:
	return [["world3d: a hollow opens where the hero mines a mountain, and closes when the rock is back", hollow]]


func hollow() -> void:
	var was := [MinedHollows.on, Mountains3D.on]
	MinedHollows.on = 1
	Mountains3D.on = 1
	var gen := WorldCache.shared(7, GameData.load_json("res://data/world_gen.json"))
	var world := WorldMap.new()
	world.generator = gen
	world.resources = ResourceNodes.new(gen)
	var rocks := Mountains3D.new()
	rocks.world = world
	rocks.ready_noise()
	var dug := MinedHollows.new(rocks)
	MinedHollows.cfg()["budget"] = 1000000  # (the whole search in one step)
	var cell := Vector2i(-704, 128)
	var at := world.cell_to_chunk(cell)
	for y in range(-1, 2):
		for x in range(-1, 2):
			while not rocks.load_chunk(at + Vector2i(x, y)):
				pass
	dug.step(1.0)
	_check(dug.all.is_empty(), "nobody has mined here, and there is a hollow")
	var full := world.resources.initial_units(cell)
	world.resources.take(cell, 1.0, 1)
	dug.step(1.0)
	var h: MinedHollows.Hollow = dug.all.get(cell)
	_check(h != null and h.state == 0, "no hollow where he mined")
	if h != null:
		_check(h.row < 2, "a wall stands here, and the ground is broken open")
		_check(rocks._chunks.values().any(func(l: Variant) -> bool: return l is Array and (l as Array).any(func(e: Array) -> bool: return dug.cuts(e))), "the hollow is in no rock")
		_check(Vector2(h.foot.x, h.foot.z).distance_to(Vector2(cell) + Vector2(0.5, 0.5)) < 4.0, "the hollow is far from where he mined")
		world.resources.take(cell, 2.0, ceili(full * 0.5))
		dug.step(1.0)
		_check(h.state == 1, "it grows no deeper")
		world.resources.take(cell, 2.0, full)
		dug.step(1.0)
		_check(h.state == 2, "it is not done when nothing is left")
		world.resources.take(cell + Vector2i(1, 2), 2.0, 2)
		dug.step(1.0)
		_check(gen.tile_at(cell) == WorldGenerator.Tile.ROCK and not gen.is_walkable(cell), "the rock is no longer solid")
		world.resources.last_now = 3.0 + world.resources.regrow_seconds
		for i in 40:
			dug.step(0.3)
		_check(not dug.all.has(cell), "the rock is back and the hollow is still there")
	# wherever he can dig from the near side there is one, in a wall or in the ground
	var places := 0
	for y in range(112, 144):
		for x in range(-718, -690):
			var c := Vector2i(x, y)
			if Gathering.kind_at(gen, c) == "mining" and (gen.is_walkable(c + Vector2i.RIGHT) or gen.is_walkable(c + Vector2i.DOWN)):
				places += 1
				_check(dug.make(c) != null, "no hollow at %s" % c)
	_check(places > 10, "only %d places to dig" % places)
	MinedHollows.on = 0
	var plain := Mountains3D.new()
	_check(plain._hollows == null and plain._spill == null and not MinedHollows.wanted(), "switched off there are none")
	plain.free()
	rocks.free()
	world.free()
	MinedHollows._cfg = {}
	MinedHollows.on = was[0]
	Mountains3D.on = was[1]
