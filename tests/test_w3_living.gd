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
		["world3d: the minstrel plays in the square while the market is awake, and goes home at night", in_new_city.bind(_minstrel)],
		["world3d: the market of the new city: stalls that face all ways, their merchants, and one for the hero", in_new_city.bind(_market)],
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


func _minstrel(g: WorldGenerator) -> void:
	var town := g.town
	var there := town.npc_specs.filter(func(s: Dictionary) -> bool: return s.role == "minstrel")
	_check(there.size() == 1 and not town.stage.is_empty(), "%d minstrels in the city" % there.size())
	if there.is_empty():
		return
	var seat: Vector2i = town.stage.cell
	_check(town.plaza.has_point(seat) and not g.is_walkable(seat) and g.is_walkable(town.stage.from), "the crate at %s is not in the square, or nobody gets to it" % seat)
	_check(maxi(absi(seat.x - town.spawn_cell.x), absi(seat.y - town.spawn_cell.y)) >= 4, "the crate stands where the hero wakes")
	_check(town.gather_spots().filter(func(s: Dictionary) -> bool: return s.face == seat).size() >= 3, "nobody stops to listen")
	_check(Vector2(town.stage.lamp - seat).length() <= 4.0, "the street light at %s is too far from the crate at %s" % [town.stage.lamp, seat])
	for t: Array in [["Evening", 19.0, true], ["Night", 21.0, true], ["Night", 3.0, false]]:
		Npc.phase = t[0]
		Npc.hour = t[1]
		var one := TownsfolkSchedule.new(there[0], town.bounds, 3)
		one.settle()
		_check(one.on_stage() == t[2], "when the game starts at %s the minstrel is %s" % [t[1], "not at the crate" if t[2] else "at the crate"])
		one.stand_up()
	var s := TownsfolkSchedule.new(there[0], town.bounds, 5)
	for t: Array in [["Morning", 7.0, false], ["Morning", 8.0, true], ["Evening", 19.0, true], ["Night", 21.0, true], ["Night", 23.5, false], ["Night", 3.0, false]]:
		Npc.phase = t[0]
		Npc.hour = t[1]
		var p := s.plan(g)
		s.cell = p.to
		s.arrive(p)
		_check(s.on_stage() == t[2], "at %s the minstrel is %s" % [t[1], "not at the crate" if t[2] else "still at the crate"])
		_check(t[2] == (Npc.seat_taken.get(seat) == s), "at %s the crate is %s" % [t[1], "free" if t[2] else "taken"])
		s.stand_up()
	var idle := town.npc_specs.filter(func(q: Dictionary) -> bool: return (q.get("routine", {}) as Dictionary).has("listen"))
	_check(not idle.is_empty(), "nobody has time to listen")
	for t: Array in [["Night", 20.2], ["Night", 23.0], ["Night", 2.0]]:
		Npc.phase = t[0]
		Npc.hour = t[1]
		var heard := 0
		for i in mini(idle.size(), 12):
			var one := TownsfolkSchedule.new(idle[i], town.bounds, i)
			var p := one.plan(g)
			if String(p.get("kind", "")) == "idle" and p.face == seat:
				heard += 1
				_check(g.is_walkable(p.to), "%s cannot stand at %s" % [one.npc_name, p.to])
			one.stand_up()
		_check((heard > 0) == (t[1] == 20.2), "%d listen at %s" % [heard, t[1]])
	Npc.hour = 14.0


## The market of a new city (the owner, 30 December): more stalls than before, turned to all sides, room to walk between them, a merchant behind each by day and
## nobody at night, and one under flags for the hero in the home city, which they reach.
func _market(g: WorldGenerator) -> void:
	var town := g.town
	_check(town.market.size() >= 12, "only %d stalls" % town.market.size())
	var well := town.plaza.get_center()
	for p: Dictionary in town.props:
		if p.kind == "fountain" and town.plaza.has_point(p.cell):
			well = p.cell
	var looks := {}
	var dyes := {}
	var slanting := 0
	var taken := {}
	for m in town.market:
		looks[m.look] = true
		dyes[m.dye] = true
		slanting += int(absf(fposmod(m.turn + 45.0, 90.0) - 45.0) > 5.0)
		var front := TownMarket.out(m.turn, Vector2(0.0, 1.0))
		_check(front.dot(Vector2(well - m.cell).normalized()) > 0.9, "the stall at %s turns away from the fountain" % m.cell)
		for q: Vector2i in m.body:
			_check(not g.is_walkable(q) and not taken.has(q), "people walk through the stall at %s, or two stand in one place" % m.cell)
			taken[q] = true
		for q: Vector2i in m.at + [m.from]:
			_check(g.is_walkable(q) and not GridPathfinder.find_path(g, town.spawn_cell, q).is_empty(), "nobody gets to %s at the stall at %s" % [q, m.cell])
		_check(g.is_walkable(m.stand) == (m.stand == m.from), "the merchant of %s stands in a wall" % m.cell)
	_check(looks.size() >= 5 and dyes.size() >= 4, "%d shapes in %d colours" % [looks.size(), dyes.size()])
	var alike := {}
	for m in town.market:
		if not m.rent and not TownMarket.book().kinds[m.look].get("plain", false):
			var one := "%s %s" % [m.look, m.dye]
			_check(not alike.has(one), "two stalls are both " + one)
			alike[one] = true
	_check(slanting * 2 > town.market.size(), "only %d stalls stand aslant" % slanting)
	var called := town.npc_specs.slice(-town.market.size() - int(TownMarket.book().shoppers)).map(func(s: Dictionary) -> String: return String(s.name).get_slice(" ", 0))
	for one: String in called:
		_check(called.count(one) == 1, "%s stands at two stalls" % one)
	var sellers := town.npc_specs.filter(func(s: Dictionary) -> bool: return s.role == "stallkeeper")
	_check(sellers.size() == town.market.size(), "%d merchants for %d stalls" % [sellers.size(), town.market.size()])
	for t: Array in [["Morning", 8.0, true], ["Midday", 13.0, true], ["Evening", 19.0, true], ["Night", 21.0, false], ["Night", 3.0, false]]:
		Npc.phase = t[0]
		Npc.hour = t[1]
		for q in sellers:
			var s := TownsfolkSchedule.new(q, town.bounds, 3)
			s.settle()
			var hired: bool = q.routine.has("hired")
			_check(s.at_stall() == (t[2] and not hired), "at %s %s is %s" % [t[1], q.name, "not at the stall" if t[2] else "still at the stall"])
			var p := s.plan(g)
			_check((p.get("seat", Vector2i.ZERO) == q.routine.stall.cell) == (t[2] and not hired), "at %s %s plans %s" % [t[1], q.name, p])
			s.stand_up()
			if p.has("seat"):
				Npc.seat_taken.erase(p.seat)
	Npc.phase = "Midday"
	Npc.hour = 14.0
	var own := TownMarket.to_rent(town)
	_check(not own.is_empty() and town.market.filter(func(m: Dictionary) -> bool: return m.rent).size() == 1, "no stall for the hero, or two")
	_check(town.props.filter(func(p: Dictionary) -> bool: return p.kind == "stall" and p.rent and p.cell == own.cell).size() == 1, "the hero's stall stands nowhere")
	var spots := town.gather_spots()
	_check(not spots.any(func(s: Dictionary) -> bool: return s.cell == own.at.back()), "townsfolk stand where the hero does")
	_check(spots.filter(func(s: Dictionary) -> bool: return s.get("browse", false)).size() >= town.market.size() * 2 - 1, "few places for customers")
	Npc.hero_sells = true
	var hired := TownsfolkSchedule.new(sellers.filter(func(q: Dictionary) -> bool: return q.routine.has("hired"))[0], town.bounds, 3)
	hired.settle()
	_check(hired.at_stall(), "nobody sells the hero's wares")
	hired.stand_up()
	Npc.hero_sells = false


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
