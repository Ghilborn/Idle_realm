extends RefCounted
## The market square as a gathering place (open cities): stalls round the fountain, idle townsfolk
## standing about it by day and in the tavern at night. Run from tests/run_tests.gd, e.g.
##   _run("squares: ...", preload("res://tests/test_squares.gd").new(self).spots_clear_and_reachable)
## All on the seed-7 city.

var runner: Object
static var _city: WorldGenerator = null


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


func _idlers(town: SettlementTown) -> Array[int]:
	var out: Array[int] = []
	for i in town.npc_specs.size():
		if (town.npc_specs[i].get("routine", {}) as Dictionary).has("idle"):
			out.append(i)
	return out


func _plan(g: WorldGenerator, town: SettlementTown, i: int, phase: String, seed_value: int) -> Dictionary:
	var s := TownsfolkSchedule.new(town.npc_specs[i], town.bounds, seed_value)
	var was := Npc.phase
	Npc.phase = phase
	var p := s.plan(g)
	Npc.phase = was
	s.stand_up()
	if Npc.seat_taken.get(p.get("seat")) == s:  # (he never got there)
		Npc.seat_taken.erase(p.seat)
	return p


## The market has stalls (more than before), the gathering spots are on its clear paving, spread out, and
## everything is reachable on foot from outside the square.
func spots_clear_and_reachable() -> void:
	var g := _gen()
	var town := g.town
	var stalls := 0
	for p: Dictionary in town.props:
		if String(p["kind"]) == "stall":
			stalls += 1
	if town.layout.open_city:
		_check(stalls >= 6, "the market has %d stalls (want 6+)" % stalls)
	var spots := town.gather_spots()
	_check(spots.size() >= 6, "only %d gathering spots" % spots.size())
	var seen := {}
	var r := town.plaza
	for sp: Dictionary in spots:
		var c: Vector2i = sp["cell"]
		_check(r.has_point(c), "spot %s is off the market square" % str(c))
		_check(g.is_walkable(c) and not town.is_island(c), "spot %s is not clear ground" % str(c))
		_check(not seen.has(c), "spot %s given twice" % str(c))
		seen[c] = true
	# Walk out from outside the square: every spot is reached.
	var reach := {}
	var queue: Array[Vector2i] = []
	for y in range(r.position.y - 3, r.end.y + 3):
		for x in range(r.position.x - 3, r.end.x + 3):
			var c := Vector2i(x, y)
			if not r.grow(1).has_point(c) and g.is_walkable(c):
				reach[c] = true
				queue.append(c)
	var h := 0
	while h < queue.size():
		var c := queue[h]
		h += 1
		for d in WorldMap.NEIGHBOURS:
			var n: Vector2i = c + d
			if not reach.has(n) and r.grow(3).has_point(n) and g.is_walkable(n) and g.can_step(c, n):
				reach[n] = true
				queue.append(n)
	var lost := 0
	for sp: Dictionary in spots:
		if not reach.has(sp["cell"]):
			lost += 1
	_check(lost == 0, "%d gathering spots cannot be reached from the streets" % lost)


## No trade, no shift: at a spot on the market square by day (most of the time), in the tavern (a seat or
## a standing spot inside) or at home at night; staff keep their shifts.
func idle_day_and_night() -> void:
	var g := _gen()
	var town := g.town
	var idlers := _idlers(town)
	_check(idlers.size() >= 4, "only %d idle townsfolk" % idlers.size())
	var day := 0
	var tries := 0
	var tavern_n := 0
	var other_n := 0
	var spot_cells := {}
	for sp: Dictionary in town.gather_spots():
		spot_cells[sp["cell"]] = true
	for i in idlers:
		for k in 8:
			var p := _plan(g, town, i, "Midday" if k % 2 == 0 else "Morning", k * 31 + i)
			tries += 1
			if String(p.get("kind", "")) == "idle":
				day += 1
				_check(spot_cells.has(p["to"]), "idler %d sent to %s, not a square spot" % [i, str(p["to"])])
		var tv := town._tavern_near(town.npc_specs[i]["home"])
		for k in 8:
			var p := _plan(g, town, i, "Night" if k % 2 == 0 else "Evening", k * 17 + i)
			var kind := String(p.get("kind", ""))
			var in_tavern := not tv.is_empty() and (tv["interior"] as Rect2i).has_point(p["to"])
			if not in_tavern and kind == "sit":  # (a city with several big taverns: any of them will do)
				for tb: Dictionary in town.buildings:
					if String(tb["type"]) == "tavern" and (tb["rect"] as Rect2i).has_point(p["to"]):  # (booths stand in the back wall row)
						in_tavern = true
			if (kind == "sit" or kind == "idle") and in_tavern:
				tavern_n += 1
			else:
				other_n += 1
				_check(kind == "home" or kind == "", "idler %d at night plans '%s' to %s in %s (own tavern %s)" % [i, kind, p.get("to"), town.building_at(p["to"]).get("type", "-") if p.has("to") else "?", tv.get("rect", "none")])
	_check(day * 100 >= tries * 60, "idlers at the square %d of %d day plans (want 70%%+)" % [day, tries])
	_check(tavern_n > other_n, "tavern at night %d, elsewhere %d" % [tavern_n, other_n])
	_browse_in_an_hour(g, town, idlers)


## Workers with a shift are not idlers: no square spots in their routine.
func staff_not_idle() -> void:
	var g := _gen()
	for spec in g.town.npc_specs:
		var r: Dictionary = spec.get("routine", {})
		if r.has("shift"):
			_check(not r.has("idle"), "%s works a shift and idles" % String(spec["name"]))


## Idlers live a midday hour off screen: each visits 2+ different spots, browsing stalls facing them, and
## no two ever hold the same cell.
func _browse_in_an_hour(g: WorldGenerator, town: SettlementTown, idlers: Array[int]) -> void:
	var browse_cells := {}
	for sp: Dictionary in town.gather_spots():
		if sp.get("browse", false):
			browse_cells[sp["cell"]] = sp["face"]
	_check(browse_cells.size() >= 4, "only %d browse spots" % browse_cells.size())
	for c: Vector2i in browse_cells:
		var f: Vector2i = browse_cells[c]
		_check(maxi(absi(f.x - c.x), absi(f.y - c.y)) == 1 and town.paved_props.has(f), "browse spot %s does not face a stall" % str(c))
	var was := Npc.phase
	Npc.phase = "Midday"
	Npc.seat_taken.clear()
	var scheds: Array[TownsfolkSchedule] = []
	var seen: Array[Dictionary] = []
	for i in idlers.slice(0, 8):
		scheds.append(TownsfolkSchedule.new(town.npc_specs[i], town.bounds, 100 + i))
		seen.append({})
	var browsed := 0
	var dup := 0
	for _step in 360:
		for k in scheds.size():
			var s := scheds[k]
			s.advance(g, 10.0)
			if s.mode == TownsfolkSchedule.Mode.REST and s.held == s.cell and s.held != TownsfolkSchedule.NO_CELL:
				seen[k][s.cell] = true
				if browse_cells.has(s.cell):
					browsed += 1
					_check(s.face == browse_cells[s.cell], "browser at %s faces %s, not its stall" % [str(s.cell), str(s.face)])
		var held := {}
		for s in scheds:
			if s.held != TownsfolkSchedule.NO_CELL:
				if held.has(s.held):
					dup += 1
				held[s.held] = true
	for s in scheds:
		s.stand_up()
	Npc.phase = was
	var enough := 0
	for k in scheds.size():
		if (seen[k] as Dictionary).size() >= 2:
			enough += 1
	_check(dup == 0, "%d times two idlers held the same cell" % dup)
	_check(browsed > 0, "nobody browsed a stall in an hour")
	_check(enough * 4 >= scheds.size() * 3, "only %d of %d idlers visited 2+ spots in an hour" % [enough, scheds.size()])
