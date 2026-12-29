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
			var farms := town.layout.buildings.filter(func(b: Dictionary) -> bool: return b.type == "farmhouse")
			var rest := town.layout.buildings.filter(func(b: Dictionary) -> bool: return not b.type in ["farmhouse", "barn"])
			_check(rest.size() >= 2 and rest.size() <= 3 and farms.size() >= 1 and farms.size() <= 3, "%s: %s" % [tag, town.layout.buildings.map(func(b: Dictionary) -> String: return b.type)])
			for b: Dictionary in farms:
				_check(Vector2(Rect2i(b.rect).get_center() - Vector2i(town.layout.market_rect.get_center())).length() > 22.0, "%s: a farmhouse at the square" % tag)
			var boards := town.props.filter(func(q: Dictionary) -> bool: return q.kind == "notice_board" and town.plaza.has_point(q.cell))
			for e: Dictionary in town.exits:
				_check(town.props.any(func(q: Dictionary) -> bool: return q.kind == "lantern" and Vector2(q.cell - e.cell).length() < 36.0), "%s: no lantern at the lane by %s" % [tag, e.cell])
			_check(boards.size() == 1, "%s has %d notice boards in its square" % [tag, boards.size()])
			print("    %s: %d farmhouses, %s" % [tag, farms.size(), rest.map(func(b: Dictionary) -> String: return b.type)])
			for c: Vector2i in [p.rect.position, p.rect.end - Vector2i.ONE, Vector2i(p.rect.position.x, p.rect.end.y - 1), Vector2i(p.rect.end.x - 1, p.rect.position.y)]:
				_check(g.pois.poi_at(c).get("id") == v[0], "%s is not found at its corner %s" % [tag, c])
			_check(g.pois.pois_in_rect(p.rect).size() == 1, "%s shares its land with %s" % [tag, g.pois.pois_in_rect(p.rect).map(func(q: Dictionary) -> String: return q.type)])
			for b: Dictionary in town.buildings:
				for c: Vector2i in [b.rect.position, b.rect.end - Vector2i.ONE]:
					_check(not g.natural_ground(c) in [WorldGenerator.Tile.WATER, WorldGenerator.Tile.ROCK], "%s: %s stands in water or rock" % [tag, b.get("type", b.get("name"))])
			var wet := PackedByteArray(Array(town.layout.kind).map(func(k: int) -> int: return int(k == SettlementLayout.Kind.WATER)))  # (the owner: a lake of one tile should not be possible)
			_check(SiteSampler.loose_water(wet, town.layout.size).is_empty(), "%s has a puddle" % tag)
			var mills := town.props.filter(func(q: Dictionary) -> bool: return q.kind == "windmill")
			var wheat := town.layout.mills.filter(func(m: Rect2i) -> bool: return town.layout.fields.any(func(f: Dictionary) -> bool: return f.crop == "wheat" and Rect2i(f.rect).grow(4).intersects(m)))
			_check(mills.size() >= maxi(1, town.layout.gates.size() - 1) and wheat.size() * 2 >= mills.size(), "%s: %d windmills, %d by wheat, on %d roads" % [tag, mills.size(), wheat.size(), town.layout.gates.size()])
			print("    %s: %d roads, %d windmills, %d of them by wheat, %d fields" % [tag, town.layout.gates.size(), mills.size(), wheat.size(), town.layout.fields.size()])
			_check(town.layout.fields.size() >= 8, "%s has only %d fields" % [tag, town.layout.fields.size()])
			var scares := town.props.filter(func(q: Dictionary) -> bool: return q.kind == "scarecrow")
			_check(scares.size() * 2 >= town.layout.fields.size(), "%s: %d scarecrows for %d fields" % [tag, scares.size(), town.layout.fields.size()])
			for q: Dictionary in scares:
				_check(town.field_cells.has(q.cell) and not g.is_walkable(q.cell), "%s: the scarecrow at %s stands outside the crops, or one walks through it" % [tag, q.cell])
			for f: Dictionary in town.layout.fields:
				_check(scares.filter(func(q: Dictionary) -> bool: return Rect2i(f.rect).has_point(q.cell - town.origin)).size() <= 1, "%s: two scarecrows in the field at %s" % [tag, f.rect])
			print("    %s: %d scarecrows in %d fields" % [tag, scares.size(), town.layout.fields.size()])
			var lonely := 0
			for f: Dictionary in town.layout.fields:
				var ring := Rect2i(f.rect).grow(1)
				var trail := false
				for y in range(ring.position.y, ring.end.y):
					for x in range(ring.position.x, ring.end.x):
						trail = trail or town.layout.has(Vector2i(x, y)) and town.layout.kind[town.layout.idx(Vector2i(x, y))] == SettlementLayout.Kind.ALLEY
				lonely += int(not trail)
			_check(lonely <= 2, "%s: no trail leads to %d of %d fields" % [tag, lonely, town.layout.fields.size()])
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
