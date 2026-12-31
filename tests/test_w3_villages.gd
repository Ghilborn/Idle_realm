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
			var boards := town.props.filter(func(q: Dictionary) -> bool: return q.kind == "notice_board" and town.plaza.grow(8).has_point(q.cell))
			for e: Dictionary in town.exits:
				_check(town.props.any(func(q: Dictionary) -> bool: return q.kind == "lantern" and Vector2(q.cell - e.cell).length() < 36.0), "%s: no lantern at the lane by %s" % [tag, e.cell])
			var posts := town.props.filter(func(q: Dictionary) -> bool: return q.kind == "lantern")
			for i in posts.size():
				_check(not posts.slice(0, i).any(func(q: Dictionary) -> bool: return Vector2(q.cell - posts[i].cell).length() < 3.5), "%s: two lanterns side by side at %s" % [tag, posts[i].cell])
			for q: Dictionary in boards + posts.filter(func(o: Dictionary) -> bool: return town.plaza.grow(8).has_point(o.cell)):
				var turned: bool = float(q.turn) == 90.0
				var long := 1 if q.kind == "notice_board" else 0
				for k in range(-long, long + 1):
					var c: Vector2i = q.cell + (Vector2i(0, k) if turned else Vector2i(k, 0))
					_check(not town.paved_props.has(c) and not g.roads.is_road(c), "%s: the %s stands on the road at %s" % [tag, q.kind, c])
				var room := Rect2(q.cell, Vector2.ONE).grow_individual(0.7 + (0 if turned else long), 0.7 + (long if turned else 0), 0.7 + (0 if turned else long), 0.7 + (long if turned else 0))
				_check(not VillageTracks.lines(town).any(func(l: Dictionary) -> bool: return Array(l.points).any(func(p: Vector2) -> bool: return room.has_point(p))), "%s: wheels run by the %s at %s" % [tag, q.kind, q.cell])
			for b: Dictionary in town.buildings:
				if b.has("door_front"):
					for c in SettlementLayout.way_to_door(b.door_front, b.door_front - b.door):
						_check(not boards.any(func(q: Dictionary) -> bool: return absi(q.cell.x - c.x) <= 1 and q.cell.y == c.y), "%s: the notice board stands before a door" % tag)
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
			_guests(g, town, tag)
		print("    world %d: %d villages, %d stand" % [s, all_.size(), stand])
		_check(stand >= 1 and stand >= all_.size() - 1, "%d of %d villages stand" % [stand, all_.size()])
	BuildingShape.set_layout_version(BuildingShape.CURRENT)


## The guests of its tavern sit, most of them at a table with somebody else, from the start and through the evening (the owner, 30 December: not all standing).
func _guests(g: WorldGenerator, town: SettlementTown, tag: String) -> void:
	var specs := town.npc_specs.filter(func(q: Dictionary) -> bool: return q.role == "patron")
	_check(specs.size() >= 4, "%s: %d guests in the tavern" % [tag, specs.size()])
	Npc.seat_taken.clear()
	Npc.phase = "Evening"
	var folk: Array[TownsfolkSchedule] = []
	for i in specs.size():
		folk.append(TownsfolkSchedule.new(specs[i], town.bounds, i))
		folk[-1].settle()
	_check(folk.all(func(q: TownsfolkSchedule) -> bool: return not q.at_table.is_empty()), "%s: not every guest starts at a table" % tag)
	var sat := 0
	var together := 0
	const TIMES := 60
	for t in TIMES:
		for q in folk:
			q.advance(g, 10.0)
		var at := folk.filter(func(q: TownsfolkSchedule) -> bool: return q.seat != TownsfolkSchedule.NO_CELL)
		sat += at.size()
		together += at.filter(func(q: TownsfolkSchedule) -> bool: return at.any(func(o: TownsfolkSchedule) -> bool: return o != q and Vector2(o.seat - q.seat).length() < 4.5)).size()
	print("    %s: of %d guests %.0f%% sit, %.0f%% of them with company" % [tag, folk.size(), 100.0 * sat / (TIMES * folk.size()), 100.0 * together / maxi(sat, 1)])
	_check(sat >= 0.8 * TIMES * folk.size() and together >= 0.7 * sat, "%s: the guests stand about, or each sits alone" % tag)
	Npc.seat_taken.clear()
	Npc.phase = "Midday"


## Where a lane leaves the village.
static func _open_edge(g: WorldGenerator, town: SettlementTown) -> Vector2i:
	for e: Dictionary in town.layout.gates:
		var c: Vector2i = e.cell + town.origin
		if g.is_walkable(c):
			return c
	return Vector2i(1 << 30, 0)
