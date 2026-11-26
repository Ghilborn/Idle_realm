extends RefCounted
## NPC roles and schedules per building (roadmap 14.9, docs/plans/14_9_roles.md), run from
## tests/run_tests.gd, e.g.
##   _run("roles: ...", preload("res://tests/test_roles.gd").new(self).staffed_by_day)
## `runner` is the test runner (its _check and _world_cfg). All on the seed-7 city.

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
	Npc.seat_taken.clear()
	return _city


func _sched(town: SettlementTown, i: int) -> TownsfolkSchedule:
	return TownsfolkSchedule.new(town.npc_specs[i], town.bounds, hash([town.town_name, "npc", i]))


## What `s` would do now in `phase` (a fresh plan; seats given back).
func _plan_in(g: WorldGenerator, s: TownsfolkSchedule, phase: String) -> Dictionary:
	var was := Npc.phase
	Npc.phase = phase
	var p := s.plan(g)
	Npc.phase = was
	if p.has("seat"):
		s.release_seat(p["seat"])
	return p


## A plan that is work in `interior`: going to a work spot there, or ({}) a stroll round one.
static func _working_in(p: Dictionary, s: TownsfolkSchedule, interior: Rect2i) -> bool:
	# (B4: a spot on an upper floor counts by its building's ground plan)
	if p.is_empty():
		return s.anchor != TownsfolkSchedule.NO_CELL and interior.has_point(Upstairs.locate(s.anchor)["world"])
	return String(p.get("kind", "")) == "work" and interior.has_point(Upstairs.locate(p["to"])["world"])


static func _cheb(a: Vector2i, b: Vector2i) -> int:
	return maxi(absi(a.x - b.x), absi(a.y - b.y))


## Every building offering a service has staff, and at Midday someone of them goes to work inside it.
func staffed_by_day() -> void:
	var g := _gen()
	var town := g.town
	var n := 0
	for b in town.buildings:
		var info := Settlement.type_info(String(b["type"]))
		if (info.get("services", []) as Array).is_empty() or not b.has("inside") or bool(b.get("plot", false)):
			continue
		n += 1
		var interior: Rect2i = b["interior"]
		var working := 0
		var staff: Array = town.staff_of.get(int(b["sid"]), [])
		for i: int in staff:
			var s := _sched(town, i)
			var p := _plan_in(g, s, "Midday")
			if _working_in(p, s, interior):
				working += 1
		_check(working >= 1, "%s %s at %s: %d staff, %d at work by day" % [b["type"], b["name"], b["door"], staff.size(), working])
	_check(n >= 20, "the city has many service buildings (%d)" % n)
	# The court: a King at the throne, courtiers in the throne room.
	var castle := town.building_named("castle")
	var court := town.staff_at(castle).map(func(sp: Dictionary) -> String: return String(sp["role"]))
	for r in ["king", "steward", "treasurer", "courtier", "guard"]:
		_check(court.has(r), "the castle has a %s (%s)" % [r, court])
	var lay := Interiors.layout_of(castle)
	for sp: Dictionary in town.staff_at(castle):
		if sp["role"] == "king":
			var at: Vector2i = (sp["routine"]["work"] as Array)[0]
			var room := -1
			for r: Dictionary in lay["floors"][0]["rooms"]:
				if (r["cells"] as Array).has(at):
					room = int(r["id"]) if String(r["type"]) == "throne_room" else -2
			_check(room >= 0, "the King works in the throne room (%s)" % at)
	# The slums: tavern, brothel and pits staffed; a jail with a jailer and guards.
	for t: String in ["tavern", "brothel", "fighting_pit", "jail", "temple", "hospital"]:
		var b := town.building_named(t)
		_check(not b.is_empty() and town.staff_at(b).size() >= (2 if t in ["tavern", "jail", "hospital"] else 1), "%s has staff (%d)" % [t, town.staff_at(b).size() if not b.is_empty() else 0])
	# Work spots: walkable, inside the building, on the layout's anchor cell when it is free.
	var on_anchor := 0
	var spots := 0
	for bi: int in town.staff_of:
		var b: Dictionary = town.buildings[bi]
		for i: int in town.staff_of[bi]:
			var sp: Dictionary = town.npc_specs[i]
			var r: Dictionary = sp["routine"]
			if not r.has("work"):
				continue
			var at: Vector2i = r["work"][0]
			spots += 1
			_check((b["interior"] as Rect2i).has_point(Upstairs.locate(at)["world"]) and g.is_walkable(at), "%s works on the floor of %s (%s)" % [sp["name"], b["type"], at])
			for a: Dictionary in Interiors.layout_of(b).get("npc_anchors", []):
				if a["cell"] == at and String(a["role"]) == String(sp["role"]):
					on_anchor += 1
					break
	_check(on_anchor * 2 >= spots, "most staff stand on their layout anchor (%d of %d)" % [on_anchor, spots])
	var budget := int(SettlementTown.roles_data()["budget"]["max_townsfolk"])
	_check(town.npc_specs.size() <= budget, "townsfolk within the budget (%d <= %d)" % [town.npc_specs.size(), budget])
	_check(budget <= 65 and town.npc_specs.size() >= 50, "a city has 50-65 townsfolk (%d, budget %d)" % [town.npc_specs.size(), budget])
	# Nobody homeless: everyone on a shift has a bed (their own building or a house).
	var homeless := 0
	for sp: Dictionary in town.npc_specs:
		var r: Dictionary = sp.get("routine", {})
		if r.has("shift") and not r.has("sleep"):
			homeless += 1
	_check(homeless == 0, "everyone on a shift has a place to sleep (%d without)" % homeless)


## Every town gate has a guard posted by day and one by night, just inside it; off screen through
## a day and a night they are there when on duty.
func guards_at_gates() -> void:
	var g := _gen()
	var town := g.town
	_check(town.gates.size() >= 3, "the city has gates (%d)" % town.gates.size())
	var by_gate := {}  # gate -> {shift: [index]}
	for i in town.npc_specs.size():
		var sp: Dictionary = town.npc_specs[i]
		if sp["role"] != "guard" or not (sp.get("routine", {}) as Dictionary).has("work"):
			continue
		var at: Vector2i = sp["routine"]["work"][0]
		for gt in town.gates:
			if _cheb(at, gt) <= 3:
				if not by_gate.has(gt):
					by_gate[gt] = {"day": [], "night": []}
				(by_gate[gt][String(sp["shift"])] as Array).append(i)
				_check(g.is_walkable(at) and town.inside_walls(at), "gate post %s is walkable and inside the wall" % at)
	var night_gates := 0
	for gt in town.gates:
		var e: Dictionary = by_gate.get(gt, {"day": [], "night": []})
		_check(not (e["day"] as Array).is_empty(), "gate %s: guards by day %s" % [gt, e["day"]])
		if not (e["night"] as Array).is_empty():
			night_gates += 1
	_check(night_gates >= 2, "the main gates have a night guard (%d)" % night_gates)
	for phase: String in ["Midday", "Night"]:
		var shift := "day" if phase == "Midday" else "night"
		var scheds: Array[TownsfolkSchedule] = []
		var gate_of: Array[Vector2i] = []
		for gt: Vector2i in by_gate:
			for i: int in by_gate[gt][shift]:
				var s := _sched(town, i)
				s.cell = town.spawn_cell  # (start away: they must walk there)
				scheds.append(s)
				gate_of.append(gt)
		Npc.phase = phase
		for k in 300:
			for s in scheds:
				s.advance(g, 1.0)
		for j in scheds.size():
			_check(_cheb(scheds[j].cell, gate_of[j]) <= 3 + 2, "%s: the %s guard of gate %s is at it (%s)" % [phase, shift, gate_of[j], scheds[j].cell])
	Npc.phase = "Midday"
	# Wall patrols walk posts inside the town wall.
	var walls := 0
	for sp: Dictionary in town.npc_specs:
		if String(sp.get("workplace", "")) == "Town Wall":
			walls += 1
			for c: Vector2i in sp["routine"]["patrol"]:
				_check(town.inside_walls(c) and g.is_walkable(c), "wall post %s inside the wall" % c)
	_check(walls >= 1, "wall patrols (%d)" % walls)


## Buildings open at night (castle, tavern, brothel, fighting pits) have staff on duty at Night;
## shops close: their keepers go to bed.
func night_shift() -> void:
	var g := _gen()
	var town := g.town
	var open_n := 0
	for b in town.buildings:
		if not bool(b.get("open_at_night", false)) or not b.has("inside") or String(b["type"]) in ["house", "shack", "farmhouse"]:
			continue
		var staff: Array = town.staff_of.get(int(b["sid"]), [])
		if staff.is_empty() and not (String(b["type"]) in ["castle", "tavern", "brothel", "fighting_pit"]):
			continue
		open_n += 1
		var interior: Rect2i = b["interior"]
		var on := 0
		var nightly := 0
		for i: int in staff:
			var s := _sched(town, i)
			var p := _plan_in(g, s, "Night")
			if _working_in(p, s, interior):
				on += 1
			if String(town.npc_specs[i].get("shift", "")) in ["night", "all"]:
				nightly += 1
		_check(on >= 1, "%s at %s: %d on duty at night" % [b["type"], b["door"], on])
		if String(b["type"]) in ["tavern", "brothel", "fighting_pit"]:
			_check(nightly >= 1, "%s has a night shift" % b["type"])
	_check(open_n >= 4, "open-at-night buildings checked (%d)" % open_n)
	# A shopkeeper (day shift) goes to bed at night, in the shop.
	var shop: Dictionary = town.service_all("shop")[0]
	var keeper: int = town.staff_of[int(shop["sid"])][0]
	var p := _plan_in(g, _sched(town, keeper), "Night")
	_check(String(p.get("kind", "")) == "home" and (shop["interior"] as Rect2i).has_point(p["to"]), "the %s sleeps in the shop at night (%s)" % [town.npc_specs[keeper]["role"], p])


## Every place a schedule sends someone (work spots, sleep spots, posts, seats) is walkable and
## reachable from the spawn with the staffed buildings' interiors activated (as the streamer does);
## a day and a night off screen end with day staff at work by day and in bed at night.
func schedules_reachable() -> void:
	var g := _gen()
	var town := g.town
	# Activate every staffed building with the cells townsfolk are sent to kept walkable.
	var keep := {}
	for sp: Dictionary in town.npc_specs:
		var cells: Array[Vector2i] = []
		SettlementStreamer._cells_in(sp, cells, 0)
		for c in cells:
			var b := town.building_at(c)
			if b.has("interior") and (b["interior"] as Rect2i).has_point(c):
				if not keep.has(b["rect"]):
					keep[b["rect"]] = {}
				keep[b["rect"]][c] = true
	for bi: int in town.staff_of:
		var b: Dictionary = town.buildings[bi]
		g.interiors.activate(b, keep.get(b["rect"], {}))
	for r: Rect2i in keep:
		g.interiors.activate(town.building_at(r.position + Vector2i.ONE), keep[r])
	# Flood from the spawn by the world's own movement rules (townsfolk have keys: by day).
	var area := town.bounds.grow(4)
	var seen := {town.spawn_cell: true}
	var queue: Array[Vector2i] = [town.spawn_cell]
	var qi := 0
	while qi < queue.size():
		var c := queue[qi]
		qi += 1
		for d in WorldMap.NEIGHBOURS:
			var n: Vector2i = c + d
			if not seen.has(n) and area.has_point(n) and g.is_walkable(n) and g.can_step(c, n):
				seen[n] = true
				queue.append(n)
	var bad := 0
	var first := ""
	var targets := 0
	for sp: Dictionary in town.npc_specs:
		var r: Dictionary = sp.get("routine", {})
		var cells: Array = []
		for key: String in ["work", "patrol"]:
			cells.append_array(r.get(key, []))
		for key: String in ["sleep", "inside"]:
			if r.has(key):
				cells.append(r[key])
		for s: Dictionary in r.get("seats", []):
			cells.append(s["cell"])
		for c: Vector2i in cells:
			targets += 1
			if not seen.has(c):
				bad += 1
				if first == "":
					first = "%s the %s (%s): %s (tile %d)" % [sp["name"], sp["role"], sp.get("workplace", ""), c, g.tile_at(c)]
	_check(targets > 150, "schedule targets checked (%d)" % targets)
	_check(bad <= targets / 100, "%d of %d schedule targets unreachable from the spawn; first: %s" % [bad, targets, first])
	# Off screen through a day: at Midday, day staff are at (or strolling round) their work spot;
	# at Night, everyone with a bed to go to is in it.
	var scheds: Array[TownsfolkSchedule] = []
	for i in town.npc_specs.size():
		scheds.append(_sched(town, i))
	Npc.seat_taken.clear()
	for phase: String in ["Midday", "Night"]:
		Npc.phase = phase
		for k in 400:
			for s in scheds:
				s.advance(g, 1.0)
		var due := 0
		var there := 0
		var away := ""
		for i in scheds.size():
			var s := scheds[i]
			var r := s.routine
			if not r.has("shift"):
				continue
			var at := Vector2i.ZERO
			if phase == "Midday" and s.on_duty("Midday") and r.has("work"):
				at = r["work"][0]
				for w: Vector2i in r["work"]:
					if _cheb(s.cell, w) < _cheb(s.cell, at):
						at = w  # (the work spot they are at or strolling round)
			elif phase == "Night" and not s.on_duty("Night") and not r.has("evening_seats"):
				at = r["sleep"]
			else:
				continue
			due += 1
			var ok := s.cell == at or (phase == "Midday" and _cheb(s.cell, at) <= 2 + 1)
			ok = ok and g.is_walkable(s.cell)
			if ok:
				there += 1
			elif away == "":
				away = "%s the %s at %s, wanted %s (%s)" % [s.npc_name, s.role, s.cell, at, TownsfolkSchedule.Mode.keys()[s.mode]]
		_check(due > 30 and there * 100 >= due * 95, "%s: %d of %d where their shift puts them; first away: %s" % [phase, there, due, away])
	Npc.phase = "Midday"
	Npc.seat_taken.clear()
