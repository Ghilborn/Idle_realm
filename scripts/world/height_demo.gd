class_name HeightDemo
extends RefCounted
## The --demo=heights developer option (roadmap 14.2): stamps HeightPatch.demo() on open,
## walkable land near the spawn and walks the hero round it.


## Finds a clear spot just outside the home city (whose own relief stays), stamps the demo
## patch there on top of the settlements' relief. Returns HeightPatch.demo()'s landmarks ({} if
## no spot).
static func stamp(gen: WorldGenerator) -> Dictionary:
	var sz: Array = (Heights.data().get("demo", {}) as Dictionary).get("size", [16, 14])
	var size := Vector2i(int(sz[0]), int(sz[1]))
	var near := Vector2i(gen.town.clearing.end.x + size.x, gen.town.clearing.get_center().y)
	var origin := find_site(gen, near, size)
	if origin == NO_SITE:
		push_warning("Heights demo: no clear land near the city")
		return {}
	var d := HeightPatch.demo(origin)
	gen.relief.extra = d["patch"]
	gen.set_height_provider(gen.relief)
	print("Idle Realm: heights demo patch at %s" % origin)
	return d


const NO_SITE := Vector2i(-99999, -99999)
const OPEN_TILES: Array[int] = [WorldGenerator.Tile.GRASS, WorldGenerator.Tile.TALL_GRASS, WorldGenerator.Tile.SAND, WorldGenerator.Tile.ROAD]


## The top-left corner of the nearest `size` rectangle to `near` (searched outward in rings)
## whose cells and a two-cell margin are all open, walkable ground.
static func find_site(gen: WorldGenerator, near: Vector2i, size: Vector2i, max_ring: int = 120) -> Vector2i:
	for ring in range(0, max_ring, 2):
		for dy in range(-ring, ring + 1, 2):
			for dx in range(-ring, ring + 1, 2):
				if maxi(absi(dx), absi(dy)) != ring:
					continue
				var origin := near + Vector2i(dx, dy) - size / 2
				if _clear(gen, Rect2i(origin, size).grow(2)):
					return origin
	return NO_SITE


static func _clear(gen: WorldGenerator, r: Rect2i) -> bool:
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			if not OPEN_TILES.has(gen.tile_at(Vector2i(x, y))):
				return false
	return true


## Where the hero starts: --at=top (plateau), foot (below the terrace's +x cliff), terrace,
## ramp (on the ramp), stairs (on the stairs), behind (on the ground behind the terrace); default: on the ground before the ramp.
static func start_cell(d: Dictionary, at: String) -> Vector2i:
	match at:
		"top":
			return d["top"]
		"foot":
			return d["foot"]
		"terrace":
			return d["terrace_spot"]
		"ramp":
			return (d["ramp"] as Array)[1]
		"stairs":
			return (d["stairs"] as Array)[0]
		"behind":
			var t: Rect2i = d["terrace"]
			return Vector2i(t.position.x + 4, t.position.y - 1)  # level 0, behind the terrace
	return d["ramp_low"]


## The loop the hero walks: up the ramp onto the terrace, up the stairs onto the plateau,
## then down and round to the cliff foot (the pathfinder finds the way between them).
static func tour(d: Dictionary) -> Array[Vector2i]:
	var stops: Array[Vector2i] = [d["terrace_spot"], d["top"], d["foot"], d["ramp_low"]]
	return stops


## Keeps the hero walking the tour: on to the next stop once one is reached. Returns the
## index of the current stop.
static func drive(hero: Hero, stops: Array[Vector2i], i: int) -> int:
	if hero.cell == stops[i]:
		i = (i + 1) % stops.size()
	if hero.goal() != stops[i] or hero.state != Walker.State.WALKING:
		hero.walk_to(stops[i], 20)
	return i
