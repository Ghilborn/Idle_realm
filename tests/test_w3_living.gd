extends RefCounted
## World rebuild S3-05: hero and townsfolk live in the houses of the new city (layout version 9). The runner finds cases() by itself.

const VERSION := 9
const SIDES: Array[Vector2i] = [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]
const DAY := 1800.0  # seconds of the hero's day (data/life.json)

var runner: Object
static var _city: WorldGenerator = null  # (one world for all these tests)
const _roles := preload("res://tests/test_roles.gd")
const _services := preload("res://tests/test_services.gd")


func _init(the_runner: Object) -> void:
	runner = the_runner


func cases() -> Array:
	return [
		["world3d: every seat, bed, bench and place of work in the new city can be walked to", in_new_city.bind(_places)],
		["world3d: services, night locks and night shifts in the new city", in_new_city.bind(_old_rules)],
		["world3d: a day in the new city", in_new_city.bind(_day)],
	]


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func in_new_city(what: Callable) -> void:
	BuildingShape.set_layout_version(VERSION)
	if _city == null:
		_city = WorldGenerator.new(int(OS.get_environment("W3_SEED")) if OS.has_environment("W3_SEED") else 7, runner.get("_world_cfg"))
	Npc.seat_taken.clear()
	what.call(_city)
	Npc.seat_taken.clear()
	Npc.phase = "Midday"
	_city.interiors.ignore_locks = false
	_city.interiors.night = false
	BuildingShape.set_layout_version(BuildingShape.CURRENT)


## The cells of house `b` and round it that are walked to from its front door.
static func _reach(g: WorldGenerator, b: Dictionary) -> Dictionary:
	var within := (b.rect as Rect2i).grow(2)
	var seen := {b.door_front: true}
	var next: Array[Vector2i] = [b.door_front]
	while not next.is_empty():
		var c: Vector2i = next.pop_back()
		for d in SIDES:
			var n := c + d
			if within.has_point(n) and not seen.has(n) and g.is_walkable(n) and g.can_step(c, n):
				seen[n] = true
				next.append(n)
	return seen


func _places(g: WorldGenerator) -> void:
	var town := g.town
	g.interiors.ignore_locks = true
	var counts := {"houses": 0, "seats": 0, "beds": 0, "pieces": 0, "stairs": 0, "work": 0}
	for b: Dictionary in town.buildings:
		if not Interiors.handles(b):
			continue
		var name := "%s at %s" % [b.type, b.rect]
		var lay := Interiors.layout_of(b)
		_check(not lay.is_empty(), "%s has no rooms" % name)
		if lay.is_empty():
			continue
		counts.houses += 1
		g.interiors.activate(b)
		var seen := _reach(g, b)
		var must := {"door": b.inside}
		for s: Dictionary in (b.get("seats", []) as Array) + (lay.seats as Array).filter(func(s: Dictionary) -> bool: return int(s.floor) == 0):
			must["seat %s" % s.cell] = s.get("from", s.cell)
			counts.seats += 1
		for s: Dictionary in lay.beds:
			if int(s.floor) == 0:
				must["bed %s" % s.cell] = s.use_cell
			counts.beds += 1
		for p: Dictionary in lay.floors[0].furniture:
			if p.has("use_cell") and p.use_cell != InteriorLayout.NONE:
				must["%s %s" % [p.tag, p.cell]] = p.use_cell
				counts.pieces += 1
		var stand := Hero.station_stand(b)
		if not stand.is_empty():
			must["the hero's place at work"] = stand.cell
		var flight := Interiors.flight_of(b)
		if not flight.is_empty():
			must["top of the stairs"] = (flight.cells as Array).back()
			counts.stairs += 1
		for s: Dictionary in town.staff_at(b):
			for c in (s.routine as Dictionary).get("work", []) + [s.routine.get("sleep", b.inside)]:
				if (b.rect as Rect2i).has_point(c):  # (not upstairs)
					must["%s's place %s" % [s.role, c]] = c
					counts.work += 1
		for what: String in must:
			_check(seen.has(must[what]), "%s: no way to the %s" % [name, what])
	print("  ", counts)
	_check(counts.houses >= 50 and counts.seats >= 100 and counts.beds >= 50 and counts.stairs >= 10 and counts.work >= 60, "too little was looked at: %s" % counts)


## The rules of today's city hold in the new one: its tests, run on it.
func _old_rules(g: WorldGenerator) -> void:
	var services := _services.new(runner)
	var roles := _roles.new(runner)
	var was := [services._city, roles._city]
	services._city = g
	roles._city = g
	services.services_resolve()
	services.locked_at_night()
	roles.night_shift()
	roles.guards_at_gates()
	services._city = was[0]
	roles._city = was[1]


## 40 townsfolk through 24 hours, and the hero's way to every service, inside to where he does his business there.
func _day(g: WorldGenerator) -> void:
	var town := g.town
	var folk: Array[TownsfolkSchedule] = []
	var busy: Array[Dictionary] = []
	var step := maxi(1, town.npc_specs.size() / 40)
	for i in range(0, town.npc_specs.size(), step):
		folk.append(TownsfolkSchedule.new(town.npc_specs[i], town.bounds, hash([town.town_name, "npc", i])))
		busy.append({})
	g.interiors.ignore_locks = true  # (townsfolk have keys)
	var in_wall := {}
	for phase: String in ["Morning", "Midday", "Evening", "Night"]:
		Npc.phase = phase
		for k in int(DAY / 4.0 / 5.0):
			for i in folk.size():
				folk[i].advance(g, 5.0)
				busy[i][folk[i].cell] = true
				if folk[i].mode == TownsfolkSchedule.Mode.REST and not Upstairs.is_upstairs(folk[i].cell) and not g.is_walkable(folk[i].cell):
					in_wall["%s %s" % [folk[i].role, folk[i].cell]] = true
	_check(in_wall.is_empty(), "somebody stands in a wall: %s" % [in_wall.keys()])
	var moved := busy.filter(func(d: Dictionary) -> bool: return d.size() >= 2).size()
	_check(moved >= folk.size() * 3 / 4, "only %d of %d people went anywhere in a day" % [moved, folk.size()])
	g.interiors.ignore_locks = false
	var lost: Array[String] = []
	for service: String in SettlementTown.services_data()["services"]:
		var b := SettlementTown.find_service(g, service, town.spawn_cell)
		if b.is_empty():
			lost.append(service)
			continue
		g.interiors.activate(b)
		var at := town.spawn_cell
		for goal: Vector2i in [b.door_front, Hero.stop_spot(b), b.door_front]:
			var guard := 0
			while at != goal and guard < 40:
				guard += 1
				var way := GridPathfinder.find_path(g, at, goal, 24)
				if way.is_empty():
					break
				at = way[-1]
			if at != goal:
				lost.append("%s (%s)" % [service, goal - (b.rect as Rect2i).position])
				at = goal
	_check(lost.is_empty(), "the hero finds no way to %s" % [lost])
