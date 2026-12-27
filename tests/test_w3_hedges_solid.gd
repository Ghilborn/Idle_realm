extends RefCounted
## World rebuild: the hedges of the towns stop everybody, on exactly the cells where they are drawn (Hedges3D, WorldGenerator.hedge_at).
## Found by tests/run_tests.gd.

const TOWNS := [[1, Vector2i(-243, 345)], [1, Vector2i(-500, 137)], [9, Vector2i(316, 238)]]  # Packwick, Bellbury, Marmarket

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func cases() -> Array:
	var out := [["world3d: a town's hedge switched off changes nothing", off], ["world3d: a hedge that shuts ground in gets a gap", gap],
		["world3d: the hero gets into a hedged town and out, riding and on foot", rides]]
	for i in TOWNS.size():
		out.append(["world3d: the hedge of town %d is solid where it is drawn and nowhere else" % (i + 1), solid.bind(TOWNS[i])])
		out.append(["world3d: the paths into town %d go through the gaps of its hedge" % (i + 1), ways.bind(TOWNS[i])])
	return out


## Switches the hedges (1, 0; -1: as the game has them) for a town that is laid out already, and forgets what was read of its tiles.
static func switch(g: WorldGenerator, t: SettlementTown, how: int) -> void:
	if how >= 0 and not PieceLayer.cfg().has("town_hedges_was"):
		PieceLayer.cfg().town_hedges_was = PieceLayer.cfg().town_hedges
	if how >= 0:
		PieceLayer.cfg().town_hedges = how == 1
	elif PieceLayer.cfg().has("town_hedges_was"):
		PieceLayer.cfg().town_hedges = PieceLayer.cfg().town_hedges_was
		PieceLayer.cfg().erase("town_hedges_was")
	Hedges3D.put(how)
	Hedges3D.lay(t)
	g._base_cache = {}
	g.hedges = {}
	NavGrid.of(g).clear()


func _town(row: Array) -> Array:
	var g := WorldCache.shared(row[0], runner.get("_world_cfg"))
	var t := TerrainArt.town_at(g, row[1])
	_check(t != null and String(t.layout.fence.get("style", "")) == "hedge", "seed %d has no town with a hedge at %s" % row)
	return [g, t]


static func _tiles(g: WorldGenerator, r: Rect2i) -> PackedByteArray:
	var out := PackedByteArray()
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			out.append(g.tile_at(Vector2i(x, y)))
	return out


func solid(row: Array) -> void:
	var gt := _town(row)
	var g: WorldGenerator = gt[0]
	var t: SettlementTown = gt[1]
	var r := t.bounds.grow(2)
	switch(g, t, 0)
	var before := _tiles(g, r)
	switch(g, t, 1)
	var after := _tiles(g, r)
	var laid := Hedges3D.of_town(g, t)
	_check(laid.size() > 100, "only %d pieces round %s" % [laid.size(), t.town_name])
	var world := WorldMap.new()
	world.draws = false
	world.setup(g, runner.get("_world_cfg"))
	var i := 0
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			var c := Vector2i(x, y)
			if laid.has(c):
				_check(before[i] in Hedges3D.OPEN and not g.is_walkable(c) and not world.is_walkable(c) and WorldGenerator.BLOCKING.has(NavGrid.of(g).tile(g, c)), "a hedge is drawn at %s and somebody can walk there" % c)
				_check(world.view_tile(c) == before[i], "the ground under the hedge at %s changed" % c)
				_check(t._walk_open.is_empty() or t._walk_open[t._li(c)] == 0, "the walk fields cross the hedge at %s" % c)
			elif before[i] != after[i]:
				_check(false, "no hedge is drawn at %s, but it was a %s and is a %s" % [c, WorldGenerator.TILE_NAMES[before[i]], WorldGenerator.TILE_NAMES[after[i]]])
			i += 1
	# In parts, as the chunks ask for it, it is the same hedge.
	var parts := {}
	for y in range(floori(r.position.y / 16.0), ceili(r.end.y / 16.0)):
		for x in range(floori(r.position.x / 16.0), ceili(r.end.x / 16.0)):
			parts.merge(Hedges3D.of_town(g, t, Rect2i(x * 16, y * 16, 16, 16)))
	_check(parts == laid, "%s: chunk by chunk the hedge is another one" % t.town_name)
	# Nothing of the town stands or starts in it.
	for spec: Dictionary in t.npc_specs:
		for v: Variant in spec.values():
			_check(not (v is Vector2i and laid.has(v)), "%s: a townsperson belongs on a hedge at %s" % [t.town_name, v])
	for a: Dictionary in t.animals:
		_check(not laid.keys().any(func(c: Vector2i) -> bool: return (a.area as Rect2i).has_point(c)), "%s: a pasture across the hedge" % t.town_name)
	_check(not laid.has(t.spawn_cell) and not t.hitching_posts.any(func(c: Vector2i) -> bool: return laid.has(c)), "%s: a hedge on a post or the spawn" % t.town_name)
	world.free()
	switch(g, t, -1)


func off() -> void:
	var gt := _town(TOWNS[2])
	var g: WorldGenerator = gt[0]
	var t: SettlementTown = gt[1]
	switch(g, t, 0)
	_check(t.hedge_row.is_empty() and Hedges3D.of_town(g, t).is_empty(), "a hedge although it is switched off")
	for c: Vector2i in t.layout.fence.cells:
		var at := c + t.origin
		_check(g.tile_at(at) == g.town_ground(t, at, true) and not g.hedge_at(at), "the cell %s is not what the town made of it" % at)
	_check(g.hedges.is_empty(), "the world knows of hedges")
	switch(g, t, -1)
	SetCatalogue.put_in_towns(0)
	PieceLayer.cfg().town_hedges_was = PieceLayer.cfg().town_hedges
	PieceLayer.cfg().town_hedges = true
	_check(not Hedges3D.on(), "the old view draws no hedge, so it must not have one that blocks")
	SetCatalogue.put_in_towns(1)
	_check(Hedges3D.on(), "the 3D view has the hedges that things.json switches on")
	SetCatalogue.put_in_towns(-1)
	PieceLayer.cfg().town_hedges = PieceLayer.cfg().town_hedges_was
	PieceLayer.cfg().erase("town_hedges_was")


## From the land outside to every door and exit, and no open ground that was in reach is cut off.
func ways(row: Array) -> void:
	var gt := _town(row)
	var g: WorldGenerator = gt[0]
	var t: SettlementTown = gt[1]
	var r := t.bounds.grow(12)
	switch(g, t, 0)
	var could := _reach(g, r, t.spawn_cell)
	switch(g, t, 1)
	var laid := Hedges3D.of_town(g, t)
	var can := _reach(g, r, t.spawn_cell)
	for c: Vector2i in could:
		if not can.has(c) and not laid.has(c):
			_check(false, "%s: the hedge cuts off %s" % [t.town_name, c])
	var doors: Array[Vector2i] = []
	for b: Dictionary in t.buildings:
		if b.has("door_front") and could.has(b.door_front):
			doors.append(b.door_front)
	_check(doors.size() > 5, "%s has %d doors" % [t.town_name, doors.size()])
	var from: Array[Vector2i] = []
	for side: Vector2i in Hedges3D.ROUND:
		for off_ in range(0, 40):
			var c := t.bounds.get_center() + side * (t.bounds.size.x / 2 + 6) + Vector2i(side.y, side.x) * off_
			if can.has(c):
				from.append(c)
				break
	_check(from.size() >= 3, "%s: nobody can come from more than %d sides" % [t.town_name, from.size()])
	for i in from.size():
		var door := doors[i * 5 % doors.size()]
		var path := GridPathfinder.find_path(g, from[i], door, 40)
		_check(not path.is_empty() and path[-1] == door, "%s: no way from %s to the door at %s" % [t.town_name, from[i], door])
		var last := from[i]
		for c in path:
			_check(not laid.has(c) and g.can_step(last, c), "%s: the way to %s steps over the hedge at %s" % [t.town_name, door, c])
			last = c
	# Where the hedge opens, a rider has at least three cells.
	for c: Vector2i in laid:
		for w: Vector2i in Hedges3D.AROUND:
			_check(not t.is_street(c + w) and not g.roads.is_road(c + w), "%s: the hedge at %s crowds the road at %s" % [t.town_name, c, c + w])
	switch(g, t, -1)


static func _reach(g: WorldGenerator, r: Rect2i, from: Vector2i) -> Dictionary:
	var seen := {from: true}
	var next: Array[Vector2i] = [from]
	while not next.is_empty():
		var c: Vector2i = next.pop_back()
		for w: Vector2i in Hedges3D.ROUND:
			var n := c + w
			if r.has_point(n) and not seen.has(n) and g.is_walkable(n) and g.relief_allows(c, n):
				seen[n] = true
				next.append(n)
	return seen


## A ring of hedge on the open lawn, as no town has one.
func gap() -> void:
	var t: SettlementTown = _town(TOWNS[2])[1]
	var ring := Rect2i()
	for y in range(2, t.layout.size.y - 14):
		for x in range(2, t.layout.size.x - 14):
			var r := Rect2i(t.origin + Vector2i(x, y), Vector2i(12, 12))
			if not ring.has_area() and range(144).all(func(i: int) -> bool: return t.tile_kind(r.position + Vector2i(i % 12, i / 12)) == -1):
				ring = r
	_check(ring.has_area(), "the town has no lawn")
	var row := {}
	for i in 144:
		var c := ring.position + Vector2i(i % 12, i / 12)
		if not ring.grow(-1).has_point(c):
			row[c] = Hedges3D.UNKNOWN
	Hedges3D._open_gaps(t, row)
	_check(row.size() == 44 - Hedges3D.GAP, "%d of 44 cells are left" % row.size())
	Hedges3D._open_gaps(t, row)
	_check(row.size() == 44 - Hedges3D.GAP, "a ring with a gap got a second one")


func rides() -> void:
	var gt := _town(TOWNS[2])
	var g: WorldGenerator = gt[0]
	var t: SettlementTown = gt[1]
	switch(g, t, 1)
	var laid := Hedges3D.of_town(g, t)
	var world := WorldMap.new()
	world.draws = false
	world.setup(g, runner.get("_world_cfg"))
	(runner as SceneTree).root.add_child(world)
	var hero := Hero.new()
	world.add_child(hero)
	hero.setup(world, t.spawn_cell, (runner.get("_hero_cfg") as Dictionary).duplicate(true), 5, Personality.from_ids([]))
	var inside := t.spawn_cell
	var outside := Vector2i(t.bounds.get_center().x + 20, t.bounds.position.y - 5)
	outside = hero.nearest_walkable(outside, 6)
	hero.buy_horse("riding_horse")
	for riding: bool in [true, false]:
		hero.horse["where"] = "hero" if riding else "stables"
		for to: Vector2i in [outside, inside]:
			var from := outside if to == inside else inside
			hero.teleport(from)
			_check(hero.is_mounted() == (riding and from == outside), "at %s the hero rides: %s" % [from, hero.is_mounted()])  # (nobody rides inside a town: the horse is led)
			_check(hero.walk_to(to, 60), "no way from %s to %s" % [from, to])
			var over := 0
			for i in 3000:
				hero._walk(0.1)
				over += int(laid.has(hero.cell))
				if hero.cell == to:
					break
			_check(hero.cell == to and over == 0, "%s from %s to %s ended at %s, %d steps on the hedge" % ["riding" if riding else "on foot", from, to, hero.cell, over])
	# A game saved before the hedge was solid may have left him in it.
	hero.teleport(laid.keys()[0])
	SaveGame.restore_hero(hero, SaveGame._capture_hero(hero))
	_check(g.is_walkable(hero.cell) and Vector2(hero.cell - laid.keys()[0]).length() < 6.0, "the hero of an old save stands in the hedge at %s" % hero.cell)
	world.queue_free()
	switch(g, t, -1)
