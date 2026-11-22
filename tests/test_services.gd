extends RefCounted
## Service lookups (roadmap 14.6): SettlementTown.service_nearest / find_service, run from
## tests/run_tests.gd, e.g.
##   _run("services: ...", preload("res://tests/test_services.gd").new(self).nearest_by_path)
## `runner` is the test runner (its _check and _world_cfg).

var runner: Object
static var _city: WorldGenerator = null  # (one world for all these tests: the city takes a while)


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func _gen() -> WorldGenerator:
	if _city == null:
		_city = WorldGenerator.new(7, runner.get("_world_cfg"))
	_city.interiors.night = false
	return _city


## Every game service resolves in the city to a building with a way in; services_of / offers
## read the catalogue.
func services_resolve() -> void:
	var g := _gen()
	var town := g.town
	for s: String in (SettlementTown.services_data()["services"] as Dictionary):
		_check(town.has_service(s), "the city offers %s" % s)
		var b := town.service_nearest(s, town.spawn_cell)
		_check(not b.is_empty() and b.has("door_front"), "%s: a building reachable from the market" % s)
		_check(SettlementTown.offers(b, s) and SettlementTown.services_of(b).has(s), "%s: the building found offers it (%s)" % [s, b.get("type", "?")])
	# (A second bank was a coincidence of the denser layout; with the building gap seed 7 has one.)
	_check(town.service_all("bank").size() >= 1, "seed 7 has a bank (%d)" % town.service_all("bank").size())
	_check(not SettlementTown.offers(town.building_named("castle"), "bank"), "the castle is no bank")
	# From a building's own door, that building.
	for b in town.service_all("bank"):
		_check(town.service_nearest("bank", b["door_front"]) == b, "from the door of %s, that bank" % b["door_front"])
		_check(town.service_steps("bank", b["door_front"]) == 0, "no steps from a bank's door")


## Nearest by the walk, not by the straight line: from outside the town wall a shop just behind
## the wall is a long way round by a gate. Checked against a walk over the world's own movement
## rules (is_walkable + can_step).
func nearest_by_path() -> void:
	var g := _gen()
	var town := g.town
	var shops := town.service_all("shop")
	_check(shops.size() >= 10, "many shops (%d)" % shops.size())
	# Cells just outside the wall, all the way round.
	var wr := town.wall_rect.grow(3)
	var samples: Array[Vector2i] = []
	for x in range(wr.position.x, wr.end.x, 6):
		samples.append(Vector2i(x, wr.position.y))
		samples.append(Vector2i(x, wr.end.y - 1))
	for y in range(wr.position.y, wr.end.y, 6):
		samples.append(Vector2i(wr.position.x, y))
		samples.append(Vector2i(wr.end.x - 1, y))
	var differs := 0
	var checked := 0
	for c in samples:
		if not g.is_walkable(c) or town.inside_walls(c):
			continue
		var pick := town.service_nearest("shop", c)
		var straight := _straight_nearest(shops, c)
		if pick.is_empty() or pick == straight:
			continue
		differs += 1
		if checked >= 2:
			continue
		checked += 1
		var walk := _walk_from(g, c, town.bounds)
		var best := 1 << 30
		for b in shops:
			best = mini(best, int(walk.get(b["door_front"], 1 << 30)))
		var mine := int(walk.get(pick["door_front"], 1 << 30))
		var theirs := int(walk.get(straight["door_front"], 1 << 30))
		_check(mine <= best + 8, "from %s the shop picked is %d steps away, the nearest by the walk %d" % [c, mine, best])
		_check(mine < theirs, "from %s the walk to the pick (%d) beats the straight-line nearest (%d steps)" % [c, mine, theirs])
	_check(differs >= 1 and checked >= 1, "outside the wall the walk and the straight line disagree somewhere (%d)" % differs)


## At night the hero is locked out of shops (14.4): the nearest open one is found instead, or none.
func locked_at_night() -> void:
	var g := _gen()
	var town := g.town
	var ins := g.interiors
	var shop: Dictionary = {}
	for b in town.service_all("food"):
		if not bool(b.get("open_at_night", false)) and b.has("interior"):
			shop = b
			break
	_check(not shop.is_empty(), "a food shop that closes at night")
	if shop.is_empty():
		return
	var at: Vector2i = shop["door_front"]
	_check(town.service_nearest("food", at, {"interiors": ins}) == shop, "by day, the shop at the door")
	ins.night = true
	var open := town.service_nearest("food", at, {"interiors": ins})
	_check(not open.is_empty() and open != shop and bool(open.get("open_at_night", false)),
		"at night, the nearest open place for food instead (%s)" % open.get("type", "none"))
	_check(town.service_nearest("bank", town.spawn_cell, {"interiors": ins}).is_empty(), "every bank is locked at night")
	_check(SettlementTown.find_service(g, "bank", town.spawn_cell).is_empty(), "find_service skips locked doors by default")
	_check(not SettlementTown.find_service(g, "bank", town.spawn_cell, {"open_now": false}).is_empty(), "unless asked not to")
	_check(not town.service_nearest("tavern", town.spawn_cell, {"interiors": ins}).is_empty(), "the taverns stay open")
	ins.night = false


## A village has a tavern and farmsteads only: the bank is in the city.
func village_without_service() -> void:
	var g := _gen()
	var village: Dictionary = {}
	for p in g.pois.pois_in_rect(Rect2i(-1500, -1500, 3000, 3000)):
		if p["type"] == "village" and p.has("town"):
			village = p
			break
	_check(not village.is_empty(), "a village nearby")
	if village.is_empty():
		return
	var vt: SettlementTown = village["town"]
	var at := vt.spawn_cell
	_check(not vt.has_service("bank") and vt.service_nearest("bank", at).is_empty(), "the village has no bank")
	var tv := vt.service_nearest("tavern", at)
	_check(not tv.is_empty() and vt.buildings.has(tv), "the village tavern")
	_check(SettlementTown.find_service(g, "tavern", at) == tv, "in the village, its own tavern")
	var bank := SettlementTown.find_service(g, "bank", at)
	_check(not bank.is_empty() and g.town.buildings.has(bank), "from the village, the city's bank")
	_check(g.town.service_steps("bank", at) > Vector2(at - g.town.spawn_cell).length() * 0.5, "the walk to the city bank counts the road there")


static func _straight_nearest(list: Array[Dictionary], c: Vector2i) -> Dictionary:
	var best := {}
	var best_d := INF
	for b in list:
		var d := Vector2((b["door_front"] as Vector2i) - c).length()
		if d < best_d:
			best_d = d
			best = b
	return best


## Steps (4 ways, the world's movement rules) from `from` to every cell reachable in `area`.
static func _walk_from(g: WorldGenerator, from: Vector2i, area: Rect2i) -> Dictionary:
	var dist := {from: 0}
	var queue: Array[Vector2i] = [from]
	var head := 0
	while head < queue.size():
		var c := queue[head]
		head += 1
		var d := int(dist[c]) + 1
		for dir: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			var q := c + dir
			if dist.has(q) or not area.has_point(q) or not g.is_walkable(q) or not g.can_step(c, q):
				continue
			dist[q] = d
			queue.append(q)
	return dist
