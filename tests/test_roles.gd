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
		_city = WorldCache.shared(7, runner.get("_world_cfg"))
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


## Every town gate has a guard posted by day and one by night, just inside it; off screen through
## a day and a night they are there when on duty.
func guards_at_gates() -> void:
	var g := _gen()
	var town := g.town
	_check(town.gates.size() >= 2, "the city has gates (%d)" % town.gates.size())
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

