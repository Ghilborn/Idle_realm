class_name Waystones
extends RefCounted
## Waystones: portals on cleared ground inside a ring of standing stones. One by the home town;
## the rest spread over the world on a grid GRID tiles apart (each moved a little, so two are
## never closer than about 200 tiles), some grid points left empty, none on a mountain or on
## another place. A hero who has seen one can step through any known waystone to any other
## (Hero._waystone_route). Wagons can't go through.

const GRID := 220
const JITTER := 8
const RADIUS := 3  # the cleared circle the stones stand on
const CHANCE := 0.75  # how many grid points have one

var _gen_ref: WeakRef
var _cache: Dictionary = {}  # grid point -> waystone {} (empty: none there)


func _init(generator: WorldGenerator) -> void:
	_gen_ref = weakref(generator)


func _g() -> WorldGenerator:
	return _gen_ref.get_ref()


## The waystone at a grid point: {id, center, name, type "waystone", label, rect, cells, props}, or {}.
func at_grid(gp: Vector2i) -> Dictionary:
	if _cache.has(gp):
		return _cache[gp]
	_cache[gp] = {}
	var gen := _g()
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([gen.world_seed, "waystone", gp.x, gp.y])
	var c: Vector2i
	if gp == Vector2i.ZERO:
		# By the home city: just beyond its land where a main street leaves it (the road out runs
		# on from there, so the stones stand on dry, reachable ground), the southern way out first.
		var town := gen.town
		var out := town.clearing.get_center() + Vector2i(0, town.clearing.size.y / 2 + 6)
		var best := INF
		for e: Dictionary in town.exits:
			var at: Vector2i = (e["cell"] as Vector2i) + (e["dir"] as Vector2i) * (RADIUS + 4) + Vector2i(e["dir"].y, e["dir"].x) * (RADIUS + 2)
			if gen.is_finite_continent() and (not gen.world_bounds().has_point(at) or not gen.is_mainland(at)):
				continue
			var d := Vector2(at - out).length()
			if d < best and BuildingShape.layout_version >= 9:
				at = _clear_of_town(town, e, at)
			if d < best:
				best = d
				c = at
		if best == INF:
			c = out
	else:
		if rng.randf() >= CHANCE:
			return {}
		c = gp * GRID + Vector2i(rng.randi_range(-JITTER, JITTER), rng.randi_range(-JITTER, JITTER))
		if gen.is_finite_continent() and (not gen.world_bounds().has_point(c) or gen.is_ocean(c) or not gen.is_mainland(c)):
			return {}
		if gen.mountains.zone(c) >= 1 or not gen.pois.poi_at(c).is_empty() or gen.town.clearing.grow(30).has_point(c):
			return {}
		var home := at_grid(Vector2i.ZERO)
		if not home.is_empty() and Vector2(c - (home["center"] as Vector2i)).length() < 200.0:
			return {}  # too near the town's own
	var names := ["Sunstone", "Old Ring", "Grey Circle", "Whisper Stones", "Moonring", "Dawnstones", "Ninefold Ring", "Hollow Circle",
		"Elder Stones", "Starfall Ring", "Mistwell", "Thornring", "Ravenstones", "Lantern Circle"]
	var name := ("Townstone" if gp == Vector2i.ZERO else String(names[rng.randi_range(0, names.size() - 1)])) + " Waystone"
	var cells := {}
	for y in range(-RADIUS, RADIUS + 1):
		for x in range(-RADIUS, RADIUS + 1):
			var d := Vector2(x, y).length()
			if d <= RADIUS + 0.5:
				cells[c + Vector2i(x, y)] = WorldGenerator.Tile.ROAD if d <= 1.2 else WorldGenerator.Tile.GRASS
	var props: Array = [{"cell": c, "kind": "waystone_portal"}]
	for i in 8:
		var a := TAU * i / 8.0 + PI / 8.0
		props.append({"cell": c + Vector2i(roundi(cos(a) * RADIUS), roundi(sin(a) * RADIUS)), "kind": "standing_stone"})
	var w := {"id": Vector2i(-10000 - gp.x, -10000 - gp.y), "type": "waystone", "label": "Waystone", "name": name,
		"center": c, "radius": RADIUS, "rect": Rect2i(c - Vector2i(RADIUS, RADIUS), Vector2i(RADIUS * 2 + 1, RADIUS * 2 + 1)),
		"cells": cells, "props": props, "safe": true, "monsters": {}, "buildings": [], "npc_specs": [], "dungeon": {}}
	_cache[gp] = w
	return w


## The first place along a way out of town where the ring stands on nobody's house, field or water (from layout 9 on); `at` if there is none.
func _clear_of_town(town: SettlementTown, e: Dictionary, at: Vector2i) -> Vector2i:
	var dir: Vector2i = e["dir"]
	var side := Vector2i(dir.y, dir.x)
	for more in range(0, 40, 2):  # (as near to the road's end as there is room)
		for off in range(0, more + 1, 2):
			for way: int in [1, -1]:
				var c: Vector2i = (e["cell"] as Vector2i) + dir * (RADIUS + 4 + more - off) + side * way * (RADIUS + 2 + off)
				if _is_clear(town, c):
					return c
	return at


func _is_clear(town: SettlementTown, c: Vector2i) -> bool:
	var ring := Rect2i(c - Vector2i(RADIUS, RADIUS), Vector2i.ONE * (RADIUS * 2 + 1)).grow(1)
	if town.buildings.any(func(b: Dictionary) -> bool: return (b["rect"] as Rect2i).intersects(ring)):
		return false
	if _g().is_finite_continent() and not _g().is_mainland(c):
		return false
	for y in range(ring.position.y, ring.end.y):
		for x in range(ring.position.x, ring.end.x):
			if _g().is_ocean(Vector2i(x, y)):
				return false
	return true


## The waystone whose clearing holds `cell`, or {}.
func at(cell: Vector2i) -> Dictionary:
	var gp := Vector2i(roundi(float(cell.x) / GRID), roundi(float(cell.y) / GRID))
	for g in [gp, Vector2i.ZERO]:
		var w := at_grid(g)
		if not w.is_empty() and (w["rect"] as Rect2i).has_point(cell):
			return w
	return {}


## Waystones within `radius` tiles of `cell`.
func near(cell: Vector2i, radius: float) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var r := ceili((radius + JITTER + GRID / 2.0) / GRID)  # (grid points whose waystone can be within radius)
	var gp := Vector2i(roundi(float(cell.x) / GRID), roundi(float(cell.y) / GRID))
	for gy in range(gp.y - r, gp.y + r + 1):
		for gx in range(gp.x - r, gp.x + r + 1):
			var w := at_grid(Vector2i(gx, gy))
			if not w.is_empty() and Vector2(w["center"] - cell).length() <= radius:
				out.append(w)
	var home := at_grid(Vector2i.ZERO)
	if not home.is_empty() and Vector2(home["center"] - cell).length() <= radius and not out.has(home):
		out.append(home)
	return out
