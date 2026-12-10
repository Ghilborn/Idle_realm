class_name HeroMemory
extends RefCounted
## What the hero knows about the world: resource spots they've seen, spots they've used
## up or couldn't reach, places they've worked before, and when they last visited town.
## The Brain only plans around things in here, so exploring is how the hero learns.

const CHUNK := 16
## Tile types the hero remembers as gatherable spots.
const NODE_TILES: Array[int] = [WorldGenerator.Tile.ROCK, WorldGenerator.Tile.TREE, WorldGenerator.Tile.WATER]

var last_town_visit := -1.0e9
var last_home_visit := -1.0e9
var last_prayer := -1.0e9
## Dungeons the hero left recently: location region -> clock time (they wait before going back).
var dungeon_left: Dictionary = {}
## Bosses the hero backed away from: spawn slot id -> clock time to try again.
var boss_retry: Dictionary = {}
## Locations the hero knows about: poi id -> {poi, visited: bool}.
var places: Dictionary = {}

var _nodes: Dictionary = {}  # tile type -> {chunk Vector2i -> Array[Vector2i]}
var _depleted: Dictionary = {}  # cell -> time it recovers
var _blacklist: Dictionary = {}  # cell -> time it may be tried again
var _worked: Dictionary = {}  # cell -> times worked
var known_count := 0


func _init() -> void:
	for t in NODE_TILES:
		_nodes[t] = {}


## Remembers any gatherable spots among newly seen cells.
func learn(world: WorldMap, cells: Array[Vector2i]) -> void:
	var town := world.generator.town
	for c in cells:
		var t := world.tile_cached(c)
		if town.contains(c) and t != WorldGenerator.Tile.ROCK:
			continue  # nothing but rock to gather in the city (see Gathering.kind_at)
		if t == WorldGenerator.Tile.WALL and Dungeons.is_dungeon(c):
			t = WorldGenerator.Tile.ROCK  # mineable mine/cave walls count as rock
		elif t == WorldGenerator.Tile.MARSH:
			t = WorldGenerator.Tile.WATER  # marsh edges are fishing spots like any shore
		if not _nodes.has(t):
			continue
		if Gathering.kind_at(world.generator, c) == "":
			continue  # scenery (e.g. a boulder outside the mountains, or a crypt wall)
		var chunk := Vector2i(floori(float(c.x) / CHUNK), floori(float(c.y) / CHUNK))
		var bucket: Dictionary = _nodes[t]
		if not bucket.has(chunk):
			bucket[chunk] = [] as Array[Vector2i]
		(bucket[chunk] as Array[Vector2i]).append(c)
		known_count += 1


## Up to `limit` nearest known, usable spots of a tile type within `radius`.
## Each result: {node, dist, worked}. `decay` (Forgetful) randomly drops farther spots.
func find_nodes(tile: int, from: Vector2i, radius: float, now: float, rng: RandomNumberGenerator,
		decay: float = 0.0, limit: int = 3) -> Array[Dictionary]:
	var found: Array[Dictionary] = []
	if not _nodes.has(tile):
		return found
	var bucket: Dictionary = _nodes[tile]
	var c0 := Vector2i(floori(float(from.x - radius) / CHUNK), floori(float(from.y - radius) / CHUNK))
	var c1 := Vector2i(floori(float(from.x + radius) / CHUNK), floori(float(from.y + radius) / CHUNK))
	for cy in range(c0.y, c1.y + 1):
		for cx in range(c0.x, c1.x + 1):
			var list: Array = bucket.get(Vector2i(cx, cy), [])
			for cell: Vector2i in list:
				var dist := Vector2(cell - from).length()
				if dist > radius or not is_usable(cell, now):
					continue
				if decay > 0.0 and rng.randf() < decay * clampf(dist / radius, 0.0, 1.0):
					continue  # forgot about this one
				found.append({"node": cell, "dist": dist, "worked": int(_worked.get(cell, 0))})
	found.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a["dist"] < b["dist"])
	return found.slice(0, limit)


func is_usable(cell: Vector2i, now: float) -> bool:
	return float(_depleted.get(cell, -1.0)) <= now and float(_blacklist.get(cell, -1.0)) <= now


func deplete(cell: Vector2i, now: float, seconds: float) -> void:
	_depleted[cell] = now + seconds
	_worked[cell] = int(_worked.get(cell, 0)) + 1


func blacklist(cell: Vector2i, now: float, seconds: float = 90.0) -> void:
	_blacklist[cell] = now + seconds


func is_blacklisted(cell: Vector2i, now: float) -> bool:
	return float(_blacklist.get(cell, -1.0)) > now


func times_worked(cell: Vector2i) -> int:
	return int(_worked.get(cell, 0))
