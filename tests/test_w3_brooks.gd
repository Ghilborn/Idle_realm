extends RefCounted
## World rebuild S4-07: rivers run down the hills into the ponds (LandBrooks). They never run uphill, nobody is cut off by one, and they move nothing else in
## the world. The runner finds cases() by itself.

const WALK: Array[Vector2i] = [Vector2i.RIGHT, Vector2i.DOWN, Vector2i.LEFT, Vector2i.UP]

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func cases() -> Array:
	return [["world3d: rivers run downhill into the ponds and cut nobody off", rivers], ["world3d: a river that reaches the sea cuts nobody off", mouths]]


func _world() -> WorldGenerator:
	var gen := WorldGenerator.new(7, runner.get("_world_cfg"))
	gen.hills = RollingHills.new(gen)  # (the 3D world's own land)
	return gen


func rivers() -> void:
	var before := [LandPonds.on, LandBrooks.on]
	LandPonds.on = 1
	LandBrooks.on = 0
	var bare := _world()
	_check(bare.ponds.brooks == null, "rivers, though they are off")
	LandBrooks.on = 1
	var gen := _world()
	var seen := 0
	var falls := 0
	var springs := 0
	for square: Vector2i in [Vector2i(-12, 3), Vector2i(-4, 1), Vector2i(-4, 0), Vector2i(-1, 3), Vector2i(-4, 5), Vector2i(-9, 0), Vector2i(-10, 4), Vector2i(-5, 0), Vector2i(-11, 4), Vector2i(-13, 3), Vector2i(-13, 5), Vector2i(-14, 5), Vector2i(-13, 6)]:
		var b := gen.ponds.brooks.brook_of(square)
		if b == null:
			continue
		seen += 1
		falls += int(b.fall >= 0)
		springs += int(b.rock)
		for i in b.path.size() - 1:
			_check(b.land[i + 1] >= b.land[i] - 0.0001, "the river of %s runs uphill at %d of %d" % [square, i, b.path.size()])
		for i in b.path.size():  # nor back to where it runs lower: the land between would be a wall
			for j in range(i + LandBrooks.LOOP, b.path.size()):
				_check(b.path[i].distance_to(b.path[j]) > LandBrooks.APART * 0.75, "the river of %s bends back to itself at %s" % [square, b.path[i]])
		if b.fall >= 0:
			_check(b.land[b.fall + 1] - b.land[b.fall] >= 0.9, "the river of %s falls no more than %.2f" % [square, b.land[b.fall + 1] - b.land[b.fall]])
		var around := Rect2i(b.box).grow(5)
		var free := {}
		var wet := 0
		for y in range(around.position.y, around.end.y):
			for x in range(around.position.x, around.end.x):
				var c := Vector2i(x, y)
				var was := bare.tile_at(c)
				var now := gen.tile_at(c)
				var what := gen.ponds.brooks.at(c)
				if gen.is_walkable(c):
					free[c] = true
				if what == 1:
					wet += 1
					_check(now in [WorldGenerator.Tile.MARSH, WorldGenerator.Tile.OUTCROP, WorldGenerator.Tile.WATER, WorldGenerator.Tile.ROAD], "river of %s: tile %d in it at %s" % [square, now, c])
				if now == was:
					continue
				var by := what > 0 or was in [WorldGenerator.Tile.TREE, WorldGenerator.Tile.SAND] and range(1, LandBrooks.VIEW + 1).any(func(k: int) -> bool: return gen.ponds.brooks.at(c - Vector2i(k, k)) > 0)
				_check(by or was == WorldGenerator.Tile.TREE and gen.ponds.brooks.hides_fall(c) or now == WorldGenerator.Tile.OUTCROP and gen.hills.is_ledge(c) or was == WorldGenerator.Tile.OUTCROP, "river of %s: %s, far from it, was %d and is %d" % [square, c, was, now])
				_check(was in [WorldGenerator.Tile.GRASS, WorldGenerator.Tile.TALL_GRASS, WorldGenerator.Tile.TREE, WorldGenerator.Tile.OUTCROP, WorldGenerator.Tile.SAND], "river of %s took tile %d at %s" % [square, was, c])
		_check(wet > b.path.size(), "river of %s is a trickle of %d cells" % [square, wet])
		# whoever could walk about there still can: every place beside it is reached from every other
		var banks: Array[Vector2i] = []
		for c: Vector2i in free:
			if gen.ponds.brooks.at(c) != 1 and bare.is_walkable(c):
				banks.append(c)
		var been := _reach(free, banks[0]) if not banks.is_empty() else {}
		var old := {}
		for y in range(around.position.y, around.end.y):
			for x in range(around.position.x, around.end.x):
				if bare.is_walkable(Vector2i(x, y)):
					old[Vector2i(x, y)] = true
		var was_reached := _reach(old, banks[0]) if not banks.is_empty() else {}
		var lost := banks.filter(func(c: Vector2i) -> bool: return was_reached.has(c) and not been.has(c))
		_check(lost.size() <= 3, "river of %s cuts off %d cells, %s" % [square, lost.size(), lost.slice(0, 3)])
	print("  rivers %d, falls %d, out of rock %d" % [seen, falls, springs])
	_check(seen >= 5 and falls >= 2 and springs >= 1, "only %d rivers, %d falls, %d out of a mountain" % [seen, falls, springs])
	LandPonds.on = before[0]
	LandBrooks.on = before[1]


## Those that reach the sea: from the sea up over a beach, never uphill, no tile taken but grass, trees and sand. Their deep stops everyone, their shallows
## lead across (owner, 31 December: "cross at shallows only"): nobody is cut off, nobody stands on a bank of sand he cannot leave, and the game's own way
## finder goes round by the shallows, from bank to bank, all along each of them.
func mouths() -> void:
	var before := [LandPonds.on, LandBrooks.on, LandBrooks._sea]
	LandPonds.on = 1
	LandBrooks.on = 1
	LandBrooks._sea = 0
	var bare := _world()
	LandBrooks._sea = 1
	var gen := _world()
	var brooks := gen.ponds.brooks
	var seen := {}
	for place: Vector2 in [Vector2(-172, -202), Vector2(920, -178), Vector2(-799, 53), Vector2(-278, 406)]:
		for b in brooks.round_(Rect2(place, Vector2.ZERO).grow(20.0)):
			if not b.sea or seen.has(b):
				continue
			seen[b] = true
			var who := "the river to the sea at %s" % b.path[0]
			_check(gen.is_ocean(Vector2i(b.path[0].round())), who + " ends on land")
			for i in b.path.size() - 1:
				_check(b.land[i + 1] >= b.land[i] - 0.0001, who + " runs uphill at %d" % i)
			_check(b.deep.size() > 60 and not b.fords.is_empty(), who + " has %d deep cells and %d shallows" % [b.deep.size(), b.fords.size()])
			var around := Rect2i(b.box).grow(6)
			var free := {}
			var old := {}
			for y in range(around.position.y, around.end.y):
				for x in range(around.position.x, around.end.x):
					var c := Vector2i(x, y)
					if gen.is_walkable(c):
						free[c] = true
					if bare.is_walkable(c):
						old[c] = true
					if b.deep.has(c):
						_check(not gen.is_walkable(c) or gen.roads.is_road(c), who + ": one can stand in its deep at %s" % c)
					if gen.tile_at(c) != bare.tile_at(c):
						_check(bare.tile_at(c) in [WorldGenerator.Tile.GRASS, WorldGenerator.Tile.TALL_GRASS, WorldGenerator.Tile.TREE, WorldGenerator.Tile.SAND, WorldGenerator.Tile.OUTCROP, WorldGenerator.Tile.WATER], who + " took tile %d at %s" % [bare.tile_at(c), c])
			var start: Vector2i = free.keys().filter(func(c: Vector2i) -> bool: return old.has(c) and brooks.at(c) != 1)[0]
			var was := _reach(old, start)
			var been := _reach(free, start)
			var lost := free.keys().filter(func(c: Vector2i) -> bool: return not been.has(c) and (was.has(c) or brooks.at(c) == 1))
			_check(lost.size() <= 3, who + " cuts off %d cells: %s" % [lost.size(), lost.slice(0, 3)])
			var ways := 0
			for i in range(3, b.path.size() - 2, 3):
				var side := (b.path[i + 1] - b.path[i - 1]).normalized().orthogonal()
				var banks: Array[Vector2i] = []
				for k: float in [-1.0, 1.0]:
					for far in 8:
						var c := Vector2i((b.path[i] + side * k * (b.half[i] + 1.5 + far * 0.5)).round())
						if gen.is_walkable(c):
							banks.append(c)
							break
				if b.half[i] < 2.5 or banks.size() < 2:  # (one bank is the sea)
					continue
				var way := GridPathfinder.find_path(gen, banks[0], banks[1], 16)  # (as far to the sides as the hero looks: hero.json, path_search_margin and 6)
				_check(not way.is_empty(), who + ": no way from %s to %s" % [banks[0], banks[1]])
				_check(not way.any(func(c: Vector2i) -> bool: return brooks.is_deep(c) and not gen.roads.is_road(c)), who + ": the way from %s goes through the deep" % banks[0])
				ways += 1
			_check(ways >= 4, who + ": only %d ways across looked for" % ways)
			for o in brooks.round_(b.box.grow(20.0)):
				_check(o == b or not LandBrooks._meet(o, b), who + " runs into another, at %s" % o.path[0])
	_check(seen.size() == 4, "%d rivers reach the sea there, not 4" % seen.size())
	LandPonds.on = before[0]
	LandBrooks.on = before[1]
	LandBrooks._sea = before[2]


func _reach(free: Dictionary, from: Vector2i) -> Dictionary:
	var been := {from: true}
	var way: Array[Vector2i] = [from]
	while not way.is_empty():
		var c: Vector2i = way.pop_back()
		for d in WALK:
			if free.has(c + d) and not been.has(c + d):
				been[c + d] = true
				way.append(c + d)
	return been
