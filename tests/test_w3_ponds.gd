extends RefCounted
## World rebuild S4-07: the ponds are laid last (LandPonds): the world with them is the world without them but for grass and trees under their water, and
## everybody walks round them. The runner finds cases() by itself.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func cases() -> Array:
	return [["world3d: ponds lie in the open and move nothing else in the world", ponds]]


func _world() -> WorldGenerator:
	return WorldGenerator.new(7, runner.get("_world_cfg"))


func ponds() -> void:
	var before := LandPonds.on
	var rivers := LandBrooks.on
	LandBrooks.on = 0  # (they have a test of their own)
	LandPonds.on = 0
	var bare := _world()
	_check(bare.ponds == null, "ponds, though they are off")
	LandPonds.on = 1
	var gen := _world()
	_check(gen.town.clearing == bare.town.clearing, "the home city has moved")
	var free := [WorldGenerator.Tile.GRASS, WorldGenerator.Tile.TALL_GRASS, WorldGenerator.Tile.TREE]
	var seen := 0
	for i in 81:
		var p := gen.ponds.pond_of(Vector2i(i % 9 - 4, i / 9 - 4))
		if p == null:
			continue
		seen += 1
		var water := 0
		var ring: Array[Vector2i] = []
		for y in range(-18, 19):
			for x in range(-18, 19):
				var c := p.at + Vector2i(x, y)
				var was := bare.tile_at(c)
				var now := gen.tile_at(c)
				if gen.ponds.pond_at(c) == null:
					var in_view := range(1, LandPonds.VIEW + 1).any(func(k: int) -> bool: return gen.ponds.pond_at(c - Vector2i(k, k), 0.0) != null)
					if in_view:
						_check(now != WorldGenerator.Tile.TREE, "pond %s: a tree at %s hides the water" % [p.at, c])
					_check(now == was or in_view and was == WorldGenerator.Tile.TREE and now == WorldGenerator.Tile.GRASS, "pond %s: %s was %d and is %d" % [p.at, c, was, now])
				elif p.depth(c) > 0.0:
					water += 1
					_check(now == WorldGenerator.Tile.WATER and was in free, "pond %s: its water at %s lies on tile %d" % [p.at, c, was])
				else:
					_check(gen.is_walkable(c) and was in free, "pond %s: no way round it at %s" % [p.at, c])
					ring.append(c)
		_check(water >= 25, "pond %s is a puddle of %d cells" % [p.at, water])
		var way: Array[Vector2i] = [ring[0]]  # one can walk all the way round
		var been := {ring[0]: true}
		while not way.is_empty():
			var c: Vector2i = way.pop_back()
			for d: Vector2i in [Vector2i.RIGHT, Vector2i.DOWN, Vector2i.LEFT, Vector2i.UP]:
				if not been.has(c + d) and c + d in ring:
					been[c + d] = true
					way.append(c + d)
		_check(been.size() == ring.size(), "pond %s: its bank falls into parts" % p.at)
		var west := ring[0]
		var east := ring[0]
		for c in ring:
			west = c if c.x < west.x else west
			east = c if c.x > east.x else east
		_check(not GridPathfinder.find_path(gen, west, east, 16).is_empty(), "pond %s: no way from %s to %s" % [p.at, west, east])
	_check(seen >= 8, "only %d ponds in 81 squares" % seen)
	BuildingShape.layout_version = BuildingShape.CURRENT - 1
	_check(not LandPonds.wanted(), "a world of an older layout gets ponds")
	BuildingShape.layout_version = BuildingShape.CURRENT
	LandPonds.on = before
	LandBrooks.on = rivers
