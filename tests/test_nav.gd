extends RefCounted
## Pathfinding at scale (roadmap 14.5, docs/plans/14_5_nav.md): NavGrid's cached chunks, the
## PathQueue's budget and townsfolk off screen. Run from tests/run_tests.gd:
##   _run("...", load("res://tests/test_nav.gd").new(_check, _world_cfg, root).cached_paths_match)
## or just these: Godot --headless --path . --script res://tests/run_tests.gd -- --only=nav:

var _check: Callable
var _cfg: Dictionary
var _root: Node


func _init(check: Callable, world_cfg: Dictionary, root: Node) -> void:
	_check = check
	_cfg = world_cfg
	_root = root


func _ok(cond: bool, msg: String) -> void:
	_check.call(cond, msg)


func _world(gen: WorldGenerator) -> WorldMap:
	var w := WorldMap.new()
	w.setup(gen, _cfg)
	_root.add_child(w)
	return w


## Lays out every building within `r` cells of `c` (as streaming would).
func _activate_round(g: WorldGenerator, c: Vector2i, r: int) -> void:
	g.interiors.register_town(g.town)
	var area := Rect2i(c - Vector2i(r, r), Vector2i(2 * r + 1, 2 * r + 1))
	for b in g.town.buildings:
		if Interiors.handles(b) and area.intersects(b["rect"]):
			g.interiors.activate(b)


func _uncached(g: WorldGenerator, a: Vector2i, b: Vector2i, margin: int) -> Array[Vector2i]:
	NavGrid.enabled = false
	var p := GridPathfinder.find_path(g, a, b, margin)
	NavGrid.enabled = true
	return p


func _random_walkable(g: WorldGenerator, rng: RandomNumberGenerator, area: Rect2i) -> Vector2i:
	for _i in 200:
		var c := Vector2i(rng.randi_range(area.position.x, area.end.x - 1), rng.randi_range(area.position.y, area.end.y - 1))
		if g.is_walkable(c):
			return c
	return area.get_center()


## A building with an interior layout whose door locks at night.
func _locking_shop(g: WorldGenerator) -> Dictionary:
	var best := {}
	for b in g.town.buildings:
		if Interiors.handles(b) and not bool(b.get("open_at_night", true)) and not Interiors.layout_of(b).is_empty():
			if best.is_empty() or (b["door_front"] as Vector2i).distance_to(g.town.spawn_cell) < (best["door_front"] as Vector2i).distance_to(g.town.spawn_cell):
				best = b
	return best


# --- tests ------------------------------------------------------------------------------------------

## Cached paths are the very same as the old per-cell reading gives: in the city (edge-aware
## search, room walls, relief), at night with and without keys, in the woods (AStarGrid2D, tree
## costs at the region's border) and with the edge search forced on flat ground.
func cached_paths_match() -> void:
	var g := WorldCache.shared(7, _cfg)
	var plaza: Vector2i = g.town.plaza.get_center()
	_activate_round(g, plaza, 40)
	var rng := RandomNumberGenerator.new()
	rng.seed = 1405
	var cases := 0
	var same := 0
	var found := 0
	var first := ""
	var city := Rect2i(plaza - Vector2i(45, 45), Vector2i(91, 91))
	var wild := Rect2i(g.town.bounds.end + Vector2i(30, 30), Vector2i(80, 80))
	for k in 70:
		var area := city if k < 45 else wild
		var a := _random_walkable(g, rng, area)
		var b := _random_walkable(g, rng, area)
		var margin := [6, 10, 24][k % 3] as int
		for mode in 3:  # day; night (the hero); night with keys (townsfolk)
			g.interiors.set_night(mode > 0)
			g.interiors.ignore_locks = mode == 2
			var want := _uncached(g, a, b, margin)
			var got := GridPathfinder.find_path(g, a, b, margin)
			g.interiors.ignore_locks = false
			cases += 1
			if not want.is_empty():
				found += 1
			if got == want:
				same += 1
			elif first == "":
				first = "%s -> %s margin %d mode %d: %d cells cached, %d uncached" % [a, b, margin, mode, got.size(), want.size()]
	g.interiors.set_night(false)
	GridPathfinder.force_edge_search = true
	for k in 10:
		var a := _random_walkable(g, rng, wild)
		var b := _random_walkable(g, rng, wild)
		cases += 1
		if GridPathfinder.find_path(g, a, b, 8) == _uncached(g, a, b, 8):
			same += 1
		elif first == "":
			first = "forced edge search %s -> %s" % [a, b]
	GridPathfinder.force_edge_search = false
	_ok(found >= cases / 2, "most cases find a path (%d of %d)" % [found, cases])
	_ok(same == cases, "cached paths equal uncached ones: %d of %d; first difference %s" % [same, cases, first])
	_ok(NavGrid.of(g).chunk_count() > 0, "chunks were cached")


## Laying out a building's interior, or building on cells, drops the cached chunks there: paths
## then see the new walls and furniture, as a fresh search does.
func invalidation_on_activation() -> void:
	var g := WorldCache.shared(7, _cfg)
	g.interiors.register_town(g.town)
	var shop := _locking_shop(g)
	_ok(not shop.is_empty(), "a building with a layout to try")
	if shop.is_empty():
		return
	var front: Vector2i = shop["door_front"]
	var interior: Rect2i = shop["interior"]
	var far: Vector2i = shop["inside"] if shop.has("inside") else interior.end - Vector2i.ONE  # (the cell just inside the door: always floor, so the search caches chunks)
	# Before the layout: the inside is plain floor (cached that way).
	var before := GridPathfinder.find_path(g, front, far, 12)
	var nav := NavGrid.of(g)
	var drops := nav.drops
	g.interiors.activate(shop)
	_ok(nav.drops > drops, "activating the interior dropped cached chunks (%d -> %d)" % [drops, nav.drops])
	var after := GridPathfinder.find_path(g, front, far, 12)
	_ok(after == _uncached(g, front, far, 12), "after activation the cached path matches a fresh search (%d vs %d cells, before %d)" % [
		after.size(), _uncached(g, front, far, 12).size(), before.size()])
	for c in after:
		if not g.is_walkable(c):
			_ok(false, "the path crosses blocking furniture at %s" % c)
			break
	# Terrain: a structure built across the way (WorldMap.set_structure) is gone round.
	var world := _world(g)
	var a := g.town.spawn_cell
	var b := a + Vector2i(14, 0)
	for i in 30:
		if g.is_walkable(b) and not GridPathfinder.find_path(g, a, b, 10).is_empty():
			break
		b += Vector2i(0, 1)
	var path := GridPathfinder.find_path(g, a, b, 10)
	_ok(path.size() > 4, "a path to block (%d cells)" % path.size())
	if path.size() > 4:
		var mid := path[path.size() / 2]
		world.set_structure(Rect2i(mid, Vector2i.ONE), WorldGenerator.Tile.BUILDING)
		var round := GridPathfinder.find_path(g, a, b, 10)
		_ok(not round.has(mid), "the new structure at %s is gone round" % mid)
		_ok(round == _uncached(g, a, b, 10), "and the cached path matches a fresh search")
		world.clear_structure(Rect2i(mid, Vector2i.ONE))
		_ok(GridPathfinder.find_path(g, a, b, 10) == _uncached(g, a, b, 10), "cleared again: cached matches fresh")
	world.free()


## Night locks are laid over the cache as they stand when asked: no way in at night for the hero,
## a way in with keys, and by day again, all without stale chunks.
func invalidation_at_night() -> void:
	var g := WorldCache.shared(7, _cfg)
	g.interiors.register_town(g.town)
	var shop := _locking_shop(g)
	if shop.is_empty():
		_ok(false, "a shop that locks")
		return
	g.interiors.activate(shop)
	var front: Vector2i = shop["door_front"]
	var inside: Vector2i = shop["inside"]
	var side := front + Vector2i(3, 3)
	var shop_rect: Rect2i = shop.get("rect", Rect2i())
	for off: Vector2i in [Vector2i(3, 3), Vector2i(-3, 3), Vector2i(3, -3), Vector2i(-3, -3), Vector2i(0, 5), Vector2i(0, -5), Vector2i(5, 0), Vector2i(-5, 0)]:
		side = front + off  # (a street cell in the open, not inside the shop or its walls)
		if g.is_walkable(side) and not shop_rect.grow(1).has_point(side):
			break
	_ok(not GridPathfinder.find_path(g, side, inside, 12).is_empty(), "by day: in through the door")
	g.interiors.set_night(true)
	_ok(GridPathfinder.find_path(g, side, inside, 12).is_empty(), "at night: no way in for the hero")
	g.interiors.ignore_locks = true
	var keyed := GridPathfinder.find_path(g, side, inside, 12)
	g.interiors.ignore_locks = false
	_ok(not keyed.is_empty() and keyed.back() == inside, "at night with keys (townsfolk): in")
	var q := PathQueue.of(g)
	var t := q.request(side, inside, 12, true)
	var t2 := q.request(side, inside, 12, false)
	for i in 20:
		q.new_frame()
		q.pump(g)
	_ok(t.done and not t.path.is_empty() and t2.done and t2.path.is_empty(), "queued: keys get in, the hero doesn't")
	var out := GridPathfinder.find_path(g, inside, side, 12)
	_ok(not out.is_empty(), "at night whoever is inside can leave")
	g.interiors.set_night(false)
	_ok(GridPathfinder.find_path(g, side, inside, 12) == _uncached(g, side, inside, 12) and not GridPathfinder.find_path(g, side, inside, 12).is_empty(),
		"morning: open again, same as a fresh search")


## The queue keeps to its budget: with a tiny budget one request a frame (and a cold region's
## chunks are built over several frames before its search); with a big one, all at once. Answers
## equal find_path's.
func queue_budget() -> void:
	var g := WorldCache.shared(7, _cfg)
	var plaza: Vector2i = g.town.plaza.get_center()
	_activate_round(g, plaza, 30)
	var rng := RandomNumberGenerator.new()
	rng.seed = 79  # (79 for the dense city, 77 before the L/T/U buildings of 14.12, 77 again for open cities, 79 for the continent's home city: the search of the first pair must fit one slice)
	var area := Rect2i(plaza - Vector2i(30, 30), Vector2i(61, 61))
	var pairs: Array = []
	for i in 12:
		pairs.append([_random_walkable(g, rng, area), _random_walkable(g, rng, area)])
	# Cold cache, tiny budget: the first frames only build chunks.
	var q := PathQueue.new()
	q.budget_usec = 1
	var t0: PathQueue.Ticket = q.request(pairs[0][0], pairs[0][1], 24)
	q.new_frame()
	q.pump(g)
	q.pump(g)  # (a second pump in the same frame does nothing)
	_ok(not t0.done and NavGrid.of(g).chunk_count() == 1, "cold: one chunk built in the first frame, no search yet (%d chunks)" % NavGrid.of(g).chunk_count())
	var frames := 1
	while not t0.done and frames < 200:
		q.new_frame()
		q.pump(g)
		frames += 1
	_ok(t0.done and frames > 2, "answered after its chunks were built over %d frames" % frames)
	_ok(t0.path == GridPathfinder.find_path(g, pairs[0][0], pairs[0][1], 24), "the answer equals find_path's")
	# Warm cache, tiny budget: one request a frame, oldest first.
	for p: Array in pairs:
		GridPathfinder.find_path(g, p[0], p[1], 24)  # (warm)
	var tickets: Array[PathQueue.Ticket] = []
	for p: Array in pairs:
		tickets.append(q.request(p[0], p[1], 24))
	q.new_frame()
	q.pump(g)
	var done := tickets.filter(func(t: PathQueue.Ticket) -> bool: return t.done).size()
	_ok(done == 1 and tickets[0].done, "tiny budget: one request served in a frame (%d)" % done)
	q.new_frame()
	q.pump(g)
	_ok(tickets[1].done and not tickets[2].done, "the next frame serves the next one")
	# A real budget: as many as fit, never starting one past the budget.
	q.budget_usec = 2000
	var worst := 0
	var n := 0
	while q.pending() > 0 and n < 100:
		q.new_frame()
		var before := Time.get_ticks_usec()
		q.pump(g)
		worst = maxi(worst, Time.get_ticks_usec() - before)
		n += 1
	_ok(q.pending() == 0, "all served")
	var slowest := 0
	for p: Array in pairs:
		var s0 := Time.get_ticks_usec()
		GridPathfinder.find_path(g, p[0], p[1], 24)
		slowest = maxi(slowest, Time.get_ticks_usec() - s0)
	_ok(worst <= q.budget_usec + slowest * 2 + 1000, "a frame's work stays within the budget plus one search (%d us, budget %d, slowest search %d)" % [worst, q.budget_usec, slowest])
	var same := 0
	for i in pairs.size():
		if tickets[i].path == GridPathfinder.find_path(g, pairs[i][0], pairs[i][1], 24):
			same += 1
	_ok(same == pairs.size(), "queued answers equal find_path's (%d of %d)" % [same, pairs.size()])
	# Cancelled tickets are dropped.
	var tc := q.request(pairs[0][0], pairs[0][1], 24)
	q.cancel(tc)
	_ok(q.pending() == 0 and not tc.done, "a cancelled request is dropped")


## Off screen, townsfolk follow their routine without pathfinding and end up at its spots; they are
## streamed back in where their day has taken them; coming on screen mid-trip they appear on a path.
func offscreen_schedules() -> void:
	var g := WorldCache.shared(7, _cfg)
	var world := _world(g)
	var st := SettlementStreamer.new()
	_root.add_child(st)
	st.setup(world, g.town)
	world.update_around(g.town.spawn_cell)
	st.flush()
	Npc.seat_taken.clear()
	Npc.phase = "Night"
	Npc.use_view = true
	Npc.view = Rect2(Vector2(-1e7, -1e7), Vector2(1, 1))  # nobody on screen
	var npcs: Array[Npc] = []
	for i in st.npc_count():
		if st.npc_node(i) != null:
			npcs.append(st.npc_node(i))
	_ok(npcs.size() >= 5, "townsfolk streamed round the spawn (%d)" % npcs.size())
	GridPathfinder.profile = true
	GridPathfinder.prof_calls = 0
	for f in 2400:  # 240 s
		for n in npcs:
			n.step(0.1)
		st.advance_offscreen(0.1)
	var calls := GridPathfinder.prof_calls
	GridPathfinder.profile = false
	_ok(calls == 0, "no paths searched for townsfolk off screen (%d)" % calls)
	# Night: everyone with a home inside (and no tavern seat) is in it, live or not.
	var homes := 0
	var at_home := 0
	var away := ""
	var trips := 0
	for i in st.npc_count():
		var s := st.schedule(i)
		trips += s.trips
		var r := s.routine
		if not r.has("inside") or not (r.get("seats", []) as Array).is_empty() or not (r.get("evening_seats", []) as Array).is_empty():
			continue
		homes += 1
		if s.cell == r["inside"] and g.is_walkable(s.cell):
			at_home += 1
		elif away == "":
			away = "%s the %s at %s, home %s (%s)" % [s.npc_name, s.role, s.cell, r["inside"], TownsfolkSchedule.Mode.keys()[s.mode]]
	_ok(homes >= 5 and at_home == homes, "at night %d of %d are home; first away: %s" % [at_home, homes, away])
	_ok(trips > 0, "trips were made off screen (%d)" % trips)
	for n in npcs:
		if is_instance_valid(n):
			_ok(n.cell == n.sched.cell and g.is_walkable(n.cell), "%s stands where the schedule says (%s)" % [n.npc_name, n.cell])
	# Away from the city, a day passes; back again they are streamed in where it took them.
	world.update_around(g.town.spawn_cell + Vector2i(600, 0))
	_ok(st.live_count() == 0, "all freed far away")
	Npc.phase = "Midday"
	for k in 60:
		st.advance_offscreen(1.0)
	Npc.phase = "Night"
	for k in 300:
		st.advance_offscreen(1.0)
	world.update_around(g.town.spawn_cell)
	st.flush()
	var placed := 0
	var wrong := ""
	for i in st.npc_count():
		var n := st.npc_node(i)
		if n == null:
			continue
		var s := st.schedule(i)
		if n.cell == s.cell:
			placed += 1
		elif wrong == "":
			wrong = "%s at %s, schedule %s" % [n.npc_name, n.cell, s.cell]
	_ok(placed > 0 and wrong == "", "streamed back in where their schedule is (%d; %s)" % [placed, wrong])
	# On screen mid-trip: a path is queued and they appear along it, then walk.
	var mover: Npc = null
	var goal := g.town.spawn_cell
	var live: Array[Npc] = []
	for i in st.npc_count():
		if st.npc_node(i) != null:
			live.append(st.npc_node(i))
	for f in 1200:  # (fresh nodes rest first, then go off-screen at their next choice)
		for n in live:
			if not n.is_ghost():
				n.step(0.1)
		if live.any(func(n: Npc) -> bool: return n.is_ghost()):
			break
	for n in live:
		if not n.is_ghost():
			continue
		var s := n.sched
		if s.mode == TownsfolkSchedule.Mode.TRIP:
			s.advance(g, 0.0)
		if s.mode == TownsfolkSchedule.Mode.TRIP and (s.trip_to - s.trip_from).length() > 6:
			goal = s.trip_to
		elif (s.cell - goal).length() > 6:
			s.mode = TownsfolkSchedule.Mode.REST
			s.start_trip({"to": goal, "kind": "errand", "dwell": 5.0, "face": goal, "margin": 24})
		else:
			continue
		if GridPathfinder.find_path(g, s.trip_from, goal, int(s.next.get("margin", 24))).is_empty():
			continue
		s.trip_left = s.trip_total * 0.5
		mover = n
		break
	_ok(mover != null, "someone to bring on screen mid-trip")
	if mover != null:
		Npc.use_view = false  # (everything on screen)
		for f in 30:
			mover.step(1.0 / 30.0)
			if not mover.is_ghost():
				break
		_ok(not mover.is_ghost() and mover.state == Walker.State.WALKING, "it appears on its way, walking (%s)" % Walker.State.keys()[mover.state])
		_ok(mover.cell != mover.sched.trip_from and g.is_walkable(mover.cell), "part way along, not back at the start (%s)" % mover.cell)
		_ok(mover.path_end() == goal, "still headed for the trip's end")
	Npc.use_view = false
	Npc.phase = "Midday"
	Npc.seat_taken.clear()
	st.free()
	world.free()
