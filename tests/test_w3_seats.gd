extends RefCounted
## World rebuild: booths tight in the corners of a finished tavern seat people on the benches in the wall row too: they walk to
## `from`, beside the booth, sit at `cell` and stand up at `from` (InteriorLayout.seat_ways). The runner finds cases() by itself.

const SIDES: Array[String] = ["S", "E", "N", "W"]
const NONE := Vector2i(-99999, -99999)

var runner: Object
var _tavern := preload("res://tests/test_w3_catalogue.gd").new(null)


func _init(the_runner: Object) -> void:
	runner = the_runner


func cases() -> Array:
	return [
		["world3d: four to a booth", four_to_a_booth],
		["world3d: townsfolk slide into a booth and out again", townsfolk_sit],
		["world3d: the hero slides into a booth and out again", hero_sits],
		["world3d: seats of today's worlds are unchanged", old_rooms],
	]


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


## A flat world with the tavern standing in it, its seats as a town would write them.
func _stand(side: String) -> Array:
	var g := WorldCache.shared(7, runner.get("_world_cfg"))
	g.height_provider = null
	var b := SetCatalogue.building_dict("tavern_hearth", side, Vector2i(4000, 4000), 9100 + SIDES.find(side), "tavern_quarter")
	_check(g.town._furnish_from_layout(b), "%s: the town cannot furnish it" % side)
	_tavern._stand(g, b)
	Npc.seat_taken.clear()
	return [g, b]


## Places on the map need its tile set's shape, which a machine without the ground's pictures does not have.
func _shape(world: WorldMap) -> void:
	if world.ground.tile_set == null:
		var ts := TileSet.new()
		ts.tile_shape = TileSet.TILE_SHAPE_ISOMETRIC
		ts.tile_layout = TileSet.TILE_LAYOUT_DIAMOND_DOWN
		ts.tile_size = TerrainArt.tile_px()
		world.ground.tile_set = ts


## [{rect, seats}] of every booth.
func _booths(b: Dictionary) -> Array:
	var out: Array = []
	for p: Dictionary in Interiors.layout_of(b)["floors"][0]["furniture"]:
		if p["tag"] == "booth":
			var r := Rect2i(p["cell"], p["size"])
			out.append({"rect": r, "seats": (b["seats"] as Array).filter(func(s: Dictionary) -> bool: return r.has_point(s["cell"]))})
	return out


func four_to_a_booth() -> void:  # (three booths: the fourth corner is the turning stair's)
	var ways := {}
	for side in SIDES:
		var made := _stand(side)
		var g: WorldGenerator = made[0]
		var b: Dictionary = made[1]
		var all := {}  # every cell somebody waits or sits on -> how often
		for s: Dictionary in b["seats"]:
			for c: Vector2i in ([s["cell"], s["from"]] if s.has("from") else [s["cell"]]):
				all[c] = int(all.get(c, 0)) + 1
		_check(all.values().max() == 1, "%s: two seats share a cell" % side)
		var booths := _booths(b)
		_check(booths.size() == 3, "%s: %d booths" % [side, booths.size()])
		ways[side] = []
		for bo: Dictionary in booths:
			var r: Rect2i = bo["rect"]
			# (one beside the street door keeps the way in clear: it seats three)
			var by_door: bool = r.grow(1).has_point(b["inside"])
			_check(bo["seats"].size() == (3 if by_door else 4), "%s: the booth at %s seats %d" % [side, r, bo["seats"].size()])
			for s: Dictionary in bo["seats"]:
				var at: Vector2i = s.get("from", s["cell"])
				var way := _tavern._walk(g, b, at)
				ways[side].append(snappedf(way, 0.1))
				_check(way > 0.0, "%s: no way to %s for the bench at %s" % [side, at, s["cell"]])
				_check(GridPathfinder.find_path(g, at, b["door_front"], 6).back() == b["door_front"], "%s: no way out from %s" % [side, at])
				_check(r.has_point(s["face"]) and not s["face"] == s["cell"], "%s: on the bench at %s one looks at %s" % [side, s["cell"], s["face"]])
				if not s.has("from"):
					_check(g.is_walkable(s["cell"]), "%s: the bench at %s is no floor and has no way in" % [side, s["cell"]])
					continue
				_check(not g.is_walkable(s["cell"]) and not r.has_point(at), "%s: the bench at %s needs no way in" % [side, s["cell"]])
				# Beside the booth's own floor, with no room wall between.
				var open := false
				for d in InteriorLayout.DIRS:
					open = open or (r.has_point(at + d) and g.is_walkable(at + d) and g.relief_allows(at, at + d))
				_check(open, "%s: one cannot slide from %s into the booth at %s" % [side, at, r])
		ways[side].sort()
		# Nobody stands about where others slide in.
		for st: Dictionary in g.town._tavern_stands(b):
			_check(not all.has(st["cell"]), "%s: a standing guest at %s is in the way" % [side, st["cell"]])
	_check(ways["S"] == ways["E"] and ways["N"] == ways["W"], "the room and its mirror image are used differently: %s" % [ways])


func townsfolk_sit() -> void:
	for side: String in ["S", "W"]:
		var made := _stand(side)
		var g: WorldGenerator = made[0]
		var b: Dictionary = made[1]
		var seats: Array = _booths(b)[0]["seats"]
		var world: WorldMap = runner.call("_make_world", g)
		_shape(world)
		var use_view := Npc.use_view
		Npc.use_view = false
		var guests: Array[Npc] = []
		for i in seats.size():
			var n := Npc.new()
			world.add_child(n)
			var spec := {"role": "patron", "name": "Guest %d" % i, "home": b["inside"], "inside": b["inside"], "wander": 0, "routine": {"seats": seats}}
			n.setup(world, spec, 11 + i)
			guests.append(n)
		var sat := {}  # seat -> who, when all of them sit at once
		for t in 6000:
			for n in guests:
				n.step(0.05)
			var used := {}
			for n in guests:
				if n._seat != NONE:
					used[n._seat] = n
					_check(n.position == world.map_to_local(n._seat), "%s: %s sits beside the bench" % [side, n.npc_name])
					_check(g.is_walkable(n.cell), "%s: %s would get up inside the wall at %s" % [side, n.npc_name, n.cell])
					_check(n.cell == n.sched.seat_from, "%s: %s sits at %s, came by %s" % [side, n.npc_name, n.cell, n.sched.seat_from])
			if used.size() == guests.size():
				sat = used
				break
		_check(sat.size() >= 3, "%s: %d guests never sat in one booth" % [side, guests.size()])
		if not sat.is_empty():
			var from := {}
			for n in guests:
				from[n.cell] = true
			_check(from.size() == guests.size(), "%s: guests share the cell they slide in from" % side)
			# Up and out: each stands on the floor where they came from, and the bench is free again.
			for n in guests:
				var was := n._seat
				n._stand_up()
				n.sched.stand_up()
				_check(n.position == world.map_to_local(n.cell) and not Npc.seat_taken.has(was), "%s: %s does not get out of the booth" % [side, n.npc_name])
				_check(not GridPathfinder.find_path(g, n.cell, b["door_front"], 6).is_empty(), "%s: %s cannot leave" % [side, n.npc_name])
		world.free()
		# Off screen, by the clock alone.
		Npc.seat_taken.clear()
		var in_wall := seats.filter(func(x: Dictionary) -> bool: return x.has("from"))
		var s := TownsfolkSchedule.new({"role": "patron", "name": "Far", "home": b["inside"], "wander": 0, "routine": {"seats": in_wall}}, Rect2i(), 5)
		var benches := {}
		for t in 4000:
			s.advance(g, 1.0)
			if s.seat != NONE:
				benches[s.seat] = true
				_check(s.cell == s.seat_from and g.is_walkable(s.cell), "%s: off screen at %s on the bench %s" % [side, s.cell, s.seat])
		_check(benches.size() == in_wall.size(), "%s: off screen only %d of %d benches were used" % [side, benches.size(), in_wall.size()])
		s.stand_up()
		_check(Npc.seat_taken.is_empty(), "%s: a bench stays taken" % side)
		Npc.use_view = use_view


func hero_sits() -> void:
	var made: Array = runner.call("_spawn_hero", 7, Vector2i(4000, 3990), {}, [])
	var world: WorldMap = made[0]
	_shape(world)
	var h: Hero = made[1]
	var g := world.generator
	g.height_provider = null
	var b := SetCatalogue.building_dict("tavern_hearth", "S", Vector2i(4000, 4000), 9200, "tavern_quarter")
	g.town._furnish_from_layout(b)
	_tavern._stand(g, b)
	Npc.seat_taken.clear()
	h.teleport(b["inside"])
	h.memory.places["test tavern"] = {"poi": {"buildings": [b], "center": b["inside"], "type": "village", "name": "Testford", "id": "test tavern"}, "visited": true}
	# Every seat but one bench in the wall row is taken: the brain must choose that one, and walk beside the booth.
	var bench := {}
	for s: Dictionary in b["seats"]:
		if s.has("from") and bench.is_empty():
			bench = s
		else:
			Npc.seat_taken[s["cell"]] = world
	h.life.last_tavern = -1.0e6
	h.life.needs["social"] = 0.0
	h.life.needs["fun"] = 0.0
	var plans: Array[Dictionary] = []
	h.brain._add_tavern(plans)
	_check(plans.size() == 1 and plans[0].get("sit") == bench["cell"] and plans[0]["dest"] == bench["from"], "the brain plans %s, wanted the bench %s" % [plans, bench])
	if plans.size() == 1:
		var p := plans[0]
		p["work"] = 4.0
		var feet: Vector2 = h._sprite.position
		h._start(p)
		_check(Npc.seat_taken.get(bench["cell"]) == h, "the bench is not kept while he walks")
		var sat := false
		for t in 1200:
			h.step(0.05)
			if h._sat_at == bench["cell"]:
				sat = true
				_check(h.position == world.map_to_local(bench["cell"]) and h.cell == bench["from"], "he sits at %s, on cell %s" % [h.position, h.cell])
				_check(h._facing == HeroSprites.dir_for(world.map_to_local(bench["face"]) - world.map_to_local(bench["cell"])), "he looks away from the table")
			elif sat:
				break
		_check(sat, "he never sat down (at %s, plan %s)" % [h.cell, h.plan])
		_check(h._sat_at == NONE and not Npc.seat_taken.has(bench["cell"]), "he does not get up")
		_check(h.cell == bench["from"] and h.position == world.map_to_local(h.cell) and h._sprite.position == feet, "up again he is drawn at %s (sprite %s, was %s)" % [h.position, h._sprite.position, feet])
		# Called away in the middle of his drink, and on the way to it.
		for i in 2:
			h.teleport(b["inside"])
			h._start(p.duplicate())
			for t in 1200:
				if i == 1 and h._sat_at != NONE:
					break
				if i == 0 and t > 10:
					break
				h.step(0.05)
			h._start({"act": Brain.Act.REST, "dest": h.cell, "node": h.cell, "work": 1.0, "label": "", "reasons": [], "score": 1.0, "anim": "stance"})
			_check(not Npc.seat_taken.has(bench["cell"]) and h._sat_at == NONE and h._sprite.position == feet, "called away (%d) the bench stays his" % i)
	Npc.seat_taken.clear()
	world.free()


func old_rooms() -> void:
	var was := BuildingShape.layout_version
	for v in [8, 9]:
		BuildingShape.set_layout_version(v)
		for k in 4:
			var door: Vector2i = [Vector2i(108, 111), Vector2i(117, 106), Vector2i(108, 100), Vector2i(100, 106)][k]
			var lay := InteriorLayout.generate({"id": 5 + k, "type": "tavern", "rect": Rect2i(100, 100, 18, 12), "door": door, "facing": SIDES[k], "stories": 1}, 77)
			var floor_cells := {}
			for r: Dictionary in lay["floors"][0]["rooms"]:
				for c: Vector2i in r["cells"]:
					floor_cells[c] = true
			var in_wall := 0
			var with_way := 0
			var used := {}
			for s: Dictionary in lay["seats"]:
				in_wall += 0 if floor_cells.has(s["cell"]) else 1
				if s.has("from"):
					with_way += 1
					_check(floor_cells.has(s["from"]) and not used.has(s["from"]), "layout %d: %s is no way in" % [v, s["from"]])
					used[s["from"]] = true
			if v == 8:
				_check(with_way == 0 and in_wall > 0, "layout 8, %s: %d benches in the wall row, %d with a way in" % [SIDES[k], in_wall, with_way])
			else:
				_check(with_way == in_wall and with_way > 0, "layout 9, %s: %d benches in the wall row, %d with a way in" % [SIDES[k], in_wall, with_way])
	BuildingShape.set_layout_version(was)
