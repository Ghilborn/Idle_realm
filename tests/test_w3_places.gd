extends RefCounted
## World rebuild S3-31: trips, quests and the map in the new city (layout version 9). The runner finds cases() by itself.

const VERSION := 9
const STARTS: Array[String] = ["castle", "barn", "farmhouse", "house", "villa", "barracks", "jail", "jeweler", "alchemist", "inn", "warehouse"]

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func cases() -> Array:
	return [["world3d: trips, quests and the map in the new city", all]]


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func all() -> void:
	BuildingShape.set_layout_version(VERSION)
	var g := WorldGenerator.new(int(OS.get_environment("W3_SEED")) if OS.has_environment("W3_SEED") else 7, runner.get("_world_cfg"))
	var world: WorldMap = runner.call("_make_world", g)
	var hero := Hero.new()
	world.add_child(hero)
	hero.setup(world, g.town.spawn_cell, (runner.get("_hero_cfg") as Dictionary).duplicate(true), 7)
	_trips(g, hero)
	_quests(g, hero)
	_map(g)
	world.free()
	BuildingShape.set_layout_version(BuildingShape.CURRENT)


## The hero gets to every service from the square and into the house.
func _trips(g: WorldGenerator, hero: Hero) -> void:
	for service: String in GameData.load_json("res://data/settlement/services.json").services:
		var b := hero.service_building(service)
		_check(not b.is_empty(), "nobody offers %s" % service)
		if b.is_empty():
			continue
		_check(g.town.buildings.any(func(o: Dictionary) -> bool: return o.rect == b.rect), "%s: only outside the city, the %s at %s" % [service, b.type, b.rect])
		var inside: Vector2i = b.get("inside", b.door_front)
		_check(g.is_walkable(inside), "%s: %s is not walkable" % [service, inside])
		_check(_walks(g, hero.cell, inside), "%s: no way from the square to %s" % [service, inside])
	for type in STARTS:  # (--start=<type>)
		_check(g.town.buildings.any(func(b: Dictionary) -> bool: return String(b.type) == type), "no %s in the city" % type)


static func _walks(g: WorldGenerator, from: Vector2i, to: Vector2i) -> bool:
	var at := from
	for k in 60:
		if at == to:
			return true
		var way := GridPathfinder.find_path(g, at, to, 24)
		if way.is_empty():
			return false
		at = way[-1]
	return at == to


## Whatever a quest asks, the hero can stand where it sends him.
func _quests(g: WorldGenerator, hero: Hero) -> void:
	for sk: String in hero.skills.values:
		hero.skills.values[sk] = 60.0
	for p in g.pois.pois_in_rect(Rect2i(g.town.spawn_cell, Vector2i.ZERO).grow(700)):
		hero.memory.places[p.id] = {"poi": p, "visited": true}
	var rng := RandomNumberGenerator.new()
	rng.seed = 11
	var kinds := {}
	for i in 120:
		var q := Quests.generate(hero, "npc", rng, "", {"giver": "Mara the Weaver"})
		if q.is_empty():
			continue
		kinds[q.kind] = int(kinds.get(q.kind, 0)) + 1
		for stage: String in ["go", "do", "return"]:
			q.stage = stage
			var to := Quests.destination(hero, q)
			if to != Quests.NONE:
				_check(_near(g, hero.cell, to), "%s (%s): nobody gets within five steps of %s" % [q.title, stage, to])
		if q.site != Quests.NONE and q.kind in ["find", "recover", "slay"]:
			_check(not g.town.contains(q.site), "%s: %s lies in the city" % [q.title, q.site])
	_check(kinds.size() >= 8, "only these kinds of quest: %s" % [kinds])


## Quests.on_cell: five steps away counts as there.
static func _near(g: WorldGenerator, _from: Vector2i, to: Vector2i) -> bool:
	for y in range(-3, 4):
		for x in range(-3, 4):
			if g.is_walkable(to + Vector2i(x, y)):
				return true
	return false


## Houses stand on the map where they stand in the world, and their streets are open.
func _map(g: WorldGenerator) -> void:
	for b in g.town.buildings:
		if bool(b.get("plot", false)):
			continue
		var r: Rect2i = b.rect
		var built := 0
		for y in range(r.position.y, r.end.y):
			for x in range(r.position.x, r.end.x):
				built += int(g.tile_at(Vector2i(x, y)) in [WorldGenerator.Tile.BUILDING, WorldGenerator.Tile.FLOOR])
		_check(built * 2 > r.get_area(), "the %s at %s is hardly on the map (%d of %d cells)" % [b.type, r.position, built, r.get_area()])
		_check(not g.tile_at(b.door_front) in [WorldGenerator.Tile.BUILDING, WorldGenerator.Tile.WALL], "the door of the %s at %s opens on a wall" % [b.type, r.position])
