extends RefCounted
## World rebuild: caves and mines open in a mountainside, and the mountain that is built round them (S5-07). Found by tests/run_tests.gd.

const SEEDS := [7]  # (11, 99 and 4242 were looked through once: no exception)

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func cases() -> Array:
	return [
		["world3d: every cave and mine opens in a mountainside", mouths],
	]


## All mouths of a world: [cell, kind, region's type].
static func mouths_of(gen: WorldGenerator) -> Array:
	var out: Array = []
	var bounds := gen.world_bounds()
	var a := gen.pois.region_of(bounds.position)
	var b := gen.pois.region_of(bounds.end)
	for y in range(a.y, b.y + 1):
		for x in range(a.x, b.x + 1):
			var p := gen.pois.poi_in_region(Vector2i(x, y))
			for prop: Dictionary in p.get("props", []):
				if prop.kind == "cave_mouth" or prop.kind == "mine_entrance":
					out.append([prop.cell, prop.kind, p.type])
	return out


func mouths() -> void:
	var seen := {}
	for s: int in SEEDS:
		var gen: WorldGenerator = runner.call("_gen", s)
		for m: Array in mouths_of(gen):
			if m[2] == "swamp_grotto" or m[2] == "corrupted_oasis":
				continue  # (a mound in the bog and a crater: no mountain, on purpose)
			seen[m[1]] = int(seen.get(m[1], 0)) + 1
			var c: Vector2i = m[0]
			for x in range(-2, 3):
				_check(gen.tile_at(c + Vector2i(x, -1)) == WorldGenerator.Tile.ROCK, "seed %d: rock beside and behind the %s at %s (%d)" % [s, m[1], c, x])
			var deep := 0
			while deep < 12 and gen.tile_at(c + Vector2i(0, -1 - deep)) == WorldGenerator.Tile.ROCK:
				deep += 1
			_check(deep >= 4, "seed %d: only %d cells of rock behind the %s at %s" % [s, deep, m[1], c])
			_check(gen.is_walkable(c) and gen.is_walkable(c + Vector2i(0, 1)), "seed %d: the way into the %s at %s is open" % [s, m[1], c])
	_check(int(seen.get("cave_mouth", 0)) > 1 and int(seen.get("mine_entrance", 0)) > 1, "too few to tell: %s" % seen)
