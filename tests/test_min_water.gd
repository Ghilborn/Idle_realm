extends RefCounted
## Minimum water sizes: no pond under min_pond_tiles outside swamps and deserts, no oasis under min_water_tiles.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func ponds() -> void:
	var g := WorldCache.shared(7, runner.get("_world_cfg"))
	var least: int = runner.get("_world_cfg")["min_pond_tiles"]
	var seen := {}
	var small: Array = []
	var bodies := 0
	for y in range(-700, 700, 6):
		for x in range(-700, 700, 6):
			var start := Vector2i(x, y)
			if seen.has(start) or not _pond_water(g, start):
				continue
			bodies += 1
			var todo: Array[Vector2i] = [start]
			var body := {start: true}
			var other := false  # joins swamp or desert water
			while not todo.is_empty() and body.size() < least and not other:
				var c: Vector2i = todo.pop_back()
				for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
					var n := c + d
					var t := g.natural_tile(n)
					if body.has(n) or (t != WorldGenerator.Tile.WATER and t != WorldGenerator.Tile.MARSH):
						continue
					other = other or not _pond_water(g, n)
					body[n] = true
					todo.append(n)
			seen.merge(body)
			if body.size() < least and not other:
				small.append([start, body.size()])
	runner.call("_check", bodies > 0, "some water is left near home (%d bodies)" % bodies)
	runner.call("_check", small.is_empty(), "no pond under %d tiles outside swamps and deserts: %s" % [least, small.slice(0, 5)])


func _pond_water(g: WorldGenerator, c: Vector2i) -> bool:
	if g.natural_tile(c) != WorldGenerator.Tile.WATER:  # (cheap test first: most cells are land)
		return false
	var b := g.biome_at(c)
	return b != WorldGenerator.Biome.SWAMP and b != WorldGenerator.Biome.DESERT


func oases() -> void:
	var g := WorldCache.shared(7, runner.get("_world_cfg"))
	var least := int(DesertOases.data()["oases"]["min_water_tiles"])
	var o := g.desert_oases.nearest_oasis(Vector2i.ZERO)
	runner.call("_check", not o.is_empty(), "there is an oasis to measure")
	if o.is_empty():
		return
	var checked := 0
	var around: Vector2i = o["center"]
	for dy in range(-3, 4):
		for dx in range(-3, 4):
			var other := g.desert_oases.nearest_oasis(around + Vector2i(dx, dy) * 150, 150)
			if other.is_empty():
				continue
			var n := g.desert_oases._water_tiles(other)
			checked += 1
			if n < least:
				runner.call("_check", false, "oasis at %s has %d water tiles, under %d" % [other["center"], n, least])
	runner.call("_check", checked > 0, "oases measured")
