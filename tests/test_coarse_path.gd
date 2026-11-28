extends RefCounted
## GridPathfinder.coarse_waypoint, the long way-round search: quick, deterministic, and a chain of
## waypoints leads a long trip to its end. Registered in tests/run_tests.gd.

var runner: Object

const NONE := Vector2i(-99999, -99999)


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


## Follows waypoints from `from` towards `to` (as Hero._travel does, a hop at a time: the next
## waypoint, then the search again from there) over the tiers; returns the hops made, -1 if stuck.
func _hops(gen: WorldGenerator, from: Vector2i, to: Vector2i, slowest: Array) -> int:
	var cur := from
	for hop in 40:
		if Vector2(cur - to).length() <= 12.0:
			return hop
		var next := NONE
		for tier: Array in [[4, 24], [8, 40], [16, 64]]:
			var t0 := Time.get_ticks_usec()
			next = GridPathfinder.coarse_waypoint(gen, cur, to, 32.0 * (1.0 + float(tier[0]) / 8.0), int(tier[0]), int(tier[1]))
			slowest[0] = maxi(int(slowest[0]), Time.get_ticks_usec() - t0)
			if next != NONE and next != cur:
				break
		if next == NONE or next == cur:
			return -1
		cur = next
	return -1


func chain_reaches() -> void:
	var cfg := GameData.load_json("res://data/world_gen.json")
	var tested := 0
	for s in [7, 17]:
		var gen := WorldGenerator.new(s, cfg)
		var c: Vector2i = gen.town.spawn_cell
		for d: Vector2i in [Vector2i(300, 0), Vector2i(0, -340), Vector2i(-250, 200)]:
			var slowest := [0]
			var dest: Vector2i = c + d
			if not gen.is_walkable(dest):
				var near := false
				for r in range(1, 32):
					var found := false
					for dy in range(-r, r + 1):
						for dx in range(-r, r + 1):
							if maxi(absi(dx), absi(dy)) == r and gen.is_walkable(dest + Vector2i(dx, dy)):
								dest = dest + Vector2i(dx, dy)
								found = true
								break
						if found:
							break
					if found:
						near = true
						break
				if not near:
					continue  # (a goal inside a mountain range or lake 60+ tiles wide has no route to find; ranges may seal land off)
			if gen.biome_at(dest) == WorldGenerator.Biome.SWAMP:
				continue  # (a goal deep inside a swamp 200+ tiles wide may sit on an island; the long way round is for firm ground)
			tested += 1
			var hops := _hops(gen, c, dest, slowest)
			_check(hops >= 0, "seed %d: the waypoint chain from %s to %s ended in a dead end" % [s, c, dest])
			# the same again: the same chain (and the cache gives the same answers)
			var again := [0]
			_check(_hops(gen, c, dest, again) == hops, "seed %d: the chain to %s changed on the second go" % [s, dest])
			_check(int(again[0]) < 60000, "seed %d: a cached coarse search to %s took %d ms" % [s, dest, int(again[0]) / 1000])
	_check(tested >= 3, "enough far trips on firm ground were tried (%d)" % tested)


## A goal that cannot be reached gives up quickly instead of filling the whole region.
func hopeless_gives_up() -> void:
	var cfg := GameData.load_json("res://data/world_gen.json")
	var gen := WorldGenerator.new(2, cfg)
	var c: Vector2i = gen.town.spawn_cell
	# The home city's ground is laid out lazily; the game has it before a hero travels (tools/prof_coarse.gd).
	var wr: Rect2i = gen.town.wall_rect.grow(40)
	for y in range(wr.position.y, wr.end.y, 3):
		for x in range(wr.position.x, wr.end.x, 3):
			gen.tile_at(Vector2i(x, y))
	var t0 := Time.get_ticks_usec()
	for tier: Array in [[4, 24], [8, 40], [16, 64]]:
		GridPathfinder.coarse_waypoint(gen, c, Vector2i(-124, -324), 40.0, int(tier[0]), int(tier[1]))
		GridPathfinder.coarse_waypoint(gen, Vector2i(-133, -389), Vector2i(38, -300), 40.0, int(tier[0]), int(tier[1]))
	var ms := (Time.get_ticks_usec() - t0) / 1000
	_check(ms < 2000, "six coarse searches took %d ms" % ms)
	# too big a region is refused at once
	_check(GridPathfinder.coarse_waypoint(gen, c, c + Vector2i(9000, 0), 40.0, 4, 24) == NONE, "an enormous region is refused")
