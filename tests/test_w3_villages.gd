extends RefCounted
## World rebuild S3-13: villages come back, only in the new worlds (layout version 9). The runner finds cases() by itself.

const VERSION := 9

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func cases() -> Array:
	return [["world3d: only new worlds have villages, on good land and with a tavern to walk to", all]]


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


static func sites_of(g: WorldGenerator) -> Array:
	var out := []
	var a := g.pois.region_of(g.world_bounds().position)
	var b := g.pois.region_of(g.world_bounds().end)
	for y in range(a.y, b.y + 1):
		for x in range(a.x, b.x + 1):
			var v := g.pois._extra_village_site(Vector2i(x, y))
			if not v.is_empty():
				out.append([Vector2i(x, y), v])
	return out


func all() -> void:
	var cfg: Dictionary = runner.get("_world_cfg")
	_check(sites_of(WorldCache.shared(7, cfg)).is_empty(), "a world of today has villages")
	BuildingShape.set_layout_version(VERSION)
	for s: int in ([int(OS.get_environment("W3_SEED"))] if OS.has_environment("W3_SEED") else [12]):
		var g := WorldGenerator.new(s, cfg)
		var all_ := sites_of(g)
		_check(all_.size() >= 2, "world %d has only %d villages" % [s, all_.size()])
		for i in all_.size():
			for j in i:
				_check(Vector2(all_[i][1].center).distance_to(Vector2(all_[j][1].center)) >= 130.0, "two villages side by side: %s, %s" % [all_[i][1].center, all_[j][1].center])
		var stand := 0
		for v: Array in all_:
			var p := g.pois.poi_in_region(v[0])
			if p.is_empty():
				continue  # (a quarry or the sea has the land)
			stand += 1
			var town: SettlementTown = p.town
			var tag := "%s of world %d at %s" % [p.name, s, p.center]
			_check(p.type == "village" and town.layout.problems.is_empty(), "%s: %s" % [tag, town.layout.problems])
			_check(town.layout.buildings.size() >= 7, "%s has only %d buildings" % [tag, town.layout.buildings.size()])
			_check(Rect2i(v[0] * g.pois.region, Vector2i.ONE * g.pois.region).encloses(p.rect), "%s reaches out of its region: %s" % [tag, p.rect])
			for b: Dictionary in town.buildings:
				for c: Vector2i in [b.rect.position, b.rect.end - Vector2i.ONE]:
					_check(not g.natural_ground(c) in [WorldGenerator.Tile.WATER, WorldGenerator.Tile.ROCK], "%s: %s stands in water or rock" % [tag, b.get("type", b.get("name"))])
			var tavern := town.building_named("tavern")
			var from := _open_edge(g, town)
			_check(from.x != 1 << 30, "%s has no way in" % tag)
			if from.x != 1 << 30 and not tavern.is_empty():
				_check(not GridPathfinder.find_path(g, from, tavern.door_front).is_empty(), "%s: no way from %s to the tavern at %s" % [tag, from, tavern.door_front])
			_check(g.pois.poi_at(tavern.door_front).get("id") == v[0], "%s is not found by its cells" % tag)
		print("    world %d: %d villages, %d stand" % [s, all_.size(), stand])
		_check(stand >= 1 and stand >= all_.size() - 1, "%d of %d villages stand" % [stand, all_.size()])
	BuildingShape.set_layout_version(BuildingShape.CURRENT)


## Where a lane leaves the village.
static func _open_edge(g: WorldGenerator, town: SettlementTown) -> Vector2i:
	for e: Dictionary in town.layout.gates:
		var c: Vector2i = e.cell + town.origin
		if g.is_walkable(c):
			return c
	return Vector2i(1 << 30, 0)
