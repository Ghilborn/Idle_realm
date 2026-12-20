extends RefCounted
## Interior layout checks (roadmap 14.4), shared by tests/test_interiors.gd (standalone, verbose)
## and tests/run_tests.gd: lays out the interior of every building of a city and checks
## determinism, reachability, stairs, overlaps and required furniture.

const Interior := preload("res://scripts/world/settlement/interior_layout.gd")

## Pieces every room of a type must have.
const REQUIRED := {
	"throne_room": ["throne"], "bedroom": ["bed"], "guest_room": ["bed"], "royal_chambers": ["bed"], "boudoir": ["bed"],
	"forge": ["forge", "anvil"], "taproom": ["bar_counter"], "dungeon_cells": ["cell_bars"], "sick_ward": ["sickbed"],
	"nave": ["altar"], "shop_floor": ["counter"], "bakehouse": ["oven"], "smelting_hall": ["smelter"],
}

var failures: Array = []
## Required (not optional) rooms a sweep had to leave out on a tight lot: allowed (the layout drops
## rooms that do not fit), listed for a look (tests/test_interiors.gd --sweep).
var dropped: Array = []


## Lays out every building of `lay` and checks it; every `determinism_every`-th building is laid
## out twice and compared. Returns stats: n, two_floor, rooms, pieces, problems, total_ms, avg_ms,
## slowest (a result), results (per building).
func run_city(lay: SettlementLayout, seed_value: int, determinism_every: int = 1) -> Dictionary:
	Interior.rules()  # load the data before timing
	var results: Array = []
	var t0 := Time.get_ticks_usec()
	for b: Dictionary in lay.buildings:
		results.append(Interior.generate(b, seed_value))
	var total_ms := (Time.get_ticks_usec() - t0) / 1000.0
	var st := {"n": 0, "two_floor": 0, "rooms": 0, "pieces": 0, "problems": 0, "total_ms": total_ms,
		"avg_ms": total_ms / maxi(1, lay.buildings.size()), "slowest": {"ms": 0.0}, "results": results}
	for k in lay.buildings.size():
		var b: Dictionary = lay.buildings[k]
		var res: Dictionary = results[k]
		if res.empty:
			if b.type != "plot_for_sale":
				_fail(b, "empty interior: %s" % [res.problems])
			continue
		st.n += 1
		if res.ms > st.slowest.ms:
			st.slowest = res
		if k % maxi(1, determinism_every) == 0 and _key(Interior.generate(b, seed_value)) != _key(res):
			_fail(b, "not deterministic")
		_check(b, res)
		for f: Dictionary in res.floors:
			st.rooms += f.rooms.size()
			st.pieces += f.furniture.size()
		if res.floors.size() > 1:
			st.two_floor += 1
		st.problems += res.problems.size()
	return st


func _fail(b: Dictionary, msg: String) -> void:
	failures.append("%s #%d %s: %s" % [b.type, b.id, Rect2i(b.rect).size, msg])


func _key(res: Dictionary) -> String:
	var d := res.duplicate()
	d.erase("ms")
	return var_to_str(d)


func _check(b: Dictionary, res: Dictionary) -> void:
	var floors: Array = res.floors
	var stair: Dictionary = floors[0].stairs[0] if not floors[0].stairs.is_empty() else {}
	for f: Dictionary in floors:
		var level: int = f.level
		var room_of := {}
		for r: Dictionary in f.rooms:
			for c: Vector2i in r.cells:
				room_of[c] = r.id
		# Furniture: no overlaps with each other, doors or stairs.
		var taken := {}
		var clear := {}
		for d: Dictionary in f.doors:
			clear[d.to] = "door"
			if d.kind == "interior":
				clear[d.cell] = "door"
		if not stair.is_empty():
			for c: Vector2i in stair.cells:
				clear[c] = "stairs"
			clear[stair.foot if level == 0 else stair.landing] = "stair end"
			clear[stair.get("foot_in", stair.foot) if level == 0 else stair.get("landing_in", stair.landing)] = "stair end"
		var blocked := {}
		for p: Dictionary in f.furniture:
			var sz: Vector2i = p.size
			for y in sz.y:
				for x in sz.x:
					var c: Vector2i = p.cell + Vector2i(x, y)
					if taken.has(c):
						_fail(b, "floor %d: %s overlaps %s at %s" % [level, p.tag, taken[c], c])
					if clear.has(c):
						_fail(b, "floor %d: %s on a %s cell %s" % [level, p.tag, clear[c], c])
					if room_of.get(c, -1) != p.room and not (room_of.get(c, -1) == -1 and [Vector2i(0, 1), Vector2i(1, 0), Vector2i(0, -1), Vector2i(-1, 0)].any(func(d: Vector2i) -> bool: return room_of.get(c + d, -1) == p.room)):
						_fail(b, "floor %d: %s outside its room at %s" % [level, p.tag, c])  # (its back row may stand in the wall row of its room)
					taken[c] = p.tag
					if p.blocks:
						blocked[c] = true
		# Reachability from the street door (floor 0) or the landing (floor 1).
		var door_pairs := {}
		for d: Dictionary in f.doors:
			if d.kind == "interior":
				door_pairs[Vector4i(d.cell.x, d.cell.y, d.to.x, d.to.y)] = true
				door_pairs[Vector4i(d.to.x, d.to.y, d.cell.x, d.cell.y)] = true
		var start: Vector2i
		if level == 0:
			start = f.doors[0].to
		elif not stair.is_empty():
			start = stair.get("landing_in", stair.landing)
		else:
			_fail(b, "upper floor without stairs")
			continue
		if not room_of.has(start) or blocked.has(start):
			_fail(b, "floor %d: start cell %s not walkable" % [level, start])
			continue
		var seen := {start: true}
		var stack: Array = [start]
		while not stack.is_empty():
			var c: Vector2i = stack.pop_back()
			for dv: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
				var nb: Vector2i = c + dv
				if seen.has(nb) or not room_of.has(nb) or blocked.has(nb):
					continue
				if room_of[nb] != room_of[c] and not door_pairs.has(Vector4i(c.x, c.y, nb.x, nb.y)):
					continue
				seen[nb] = true
				stack.append(nb)
		var reached_rooms := {}
		for c: Vector2i in seen:
			reached_rooms[room_of[c]] = true
		for r: Dictionary in f.rooms:
			if not reached_rooms.has(r.id):
				_fail(b, "floor %d: room %s (%s) unreachable" % [level, r.id, r.type])
		for d: Dictionary in f.doors:
			if not seen.has(d.to) or (d.kind == "interior" and not seen.has(d.cell)):
				_fail(b, "floor %d: door %d unreachable" % [level, d.id])
		for p: Dictionary in f.furniture:
			if p.blocks and (p.use_cell == Vector2i(-1, -1) or not seen.has(p.use_cell)):
				_fail(b, "floor %d: %s has no reachable use cell" % [level, p.tag])
		# Stairs.
		if not stair.is_empty():
			var end: Vector2i = stair.get("foot_in", stair.foot) if level == 0 else stair.get("landing_in", stair.landing)
			if not seen.has(end):
				_fail(b, "floor %d: stair end %s unreachable" % [level, end])
			for c: Vector2i in stair.cells:
				if room_of.has(c):
					_fail(b, "floor %d: stair cell %s is also floor" % [level, c])
		# Required pieces.
		for r: Dictionary in f.rooms:
			for tag: String in REQUIRED.get(r.type, []):
				var found := false
				for p: Dictionary in f.furniture:
					if p.room == r.id and p.tag == tag:
						found = true
				if not found:
					_fail(b, "floor %d: %s without %s (%d cells)" % [level, r.type, tag, r.cells.size()])
	# Stair geometry and floor link.
	if floors.size() > 1:
		if stair.is_empty() or floors[1].stairs.is_empty():
			_fail(b, "two floors but no stairs")
			return
		var dvs := {"N": Vector2i(0, -1), "E": Vector2i(1, 0), "S": Vector2i(0, 1), "W": Vector2i(-1, 0)}
		var dv: Vector2i = dvs[stair.dir]
		var cells: Array = stair.cells
		var inner := Rect2i(Rect2i(b.rect).position + Vector2i.ONE, Rect2i(b.rect).size - Vector2i(2, 2))
		var inside := func(c: Vector2i) -> bool:
			if BuildingShape.is_shaped(b):  # (a shaped building: inside its walls = its inner parts)
				return BuildingShape.contains(BuildingShape.inner_region(b.rect, b.get("notches", [])), c)
			return inner.has_point(c)
		var top: Vector2i = cells[cells.size() - 1]
		if cells[0] - dv != stair.foot:
			_fail(b, "stair foot not below the run")
		if stair.has("turn"):
			# the turning stair (owner 2026-12-20): foot, corner, head; against the walls on its outer sides
			var tv: Vector2i = dvs[stair.turn]
			if cells.size() != 3 or cells[1] - cells[0] != dv or cells[2] - cells[1] != tv:
				_fail(b, "turning stair not foot, corner, head")
			elif BuildingShape.layout_version >= 8 and stair.landing != top + tv:
				_fail(b, "landing not straight past the head")
			else:
				# flush on the drawn walls (owner 2026-12-20): past a back side (north, west) the outside, past a front side
				# (south, east) the cut-away stub row
				var rr := Rect2i(b.rect)
				var in_building := func(c: Vector2i) -> bool:
					if not rr.has_point(c):
						return false
					for n in b.get("notches", []):
						if Rect2i(n).has_point(c):
							return false
					return true
				for e: Array in [[cells[1], dv], [cells[1], -tv], [cells[0], -tv], [cells[2], dv]]:
					var o: Vector2i = e[0] + e[1]
					var back: bool = e[1] == Vector2i(0, -1) or e[1] == Vector2i(-1, 0)
					if inside.call(o) or (back and in_building.call(o)) or (not back and not in_building.call(o)):
						_fail(b, "turning stair not flush on the walls (past %s toward %s)" % [e[0], e[1]])
		else:
			if cells.size() < 2 or cells.size() > 3:
				_fail(b, "stair run of %d cells" % cells.size())
			for i in range(1, cells.size()):
				if cells[i] - cells[i - 1] != dv:
					_fail(b, "stair run not straight")
			if inside.call(top + dv):
				_fail(b, "stairs do not rise toward a wall")
		if absi(top.x - stair.landing.x) + absi(top.y - stair.landing.y) != 1:
			_fail(b, "landing not beside the top step")
		if floors[1].openings != cells:
			_fail(b, "floor 1 opening does not match the stairs")
		if stair.from_level != 0 or stair.to_level != 1:
			_fail(b, "stair levels %d->%d" % [stair.from_level, stair.to_level])
	elif int(b.stories) > 1:
		pass  # too small for stairs: laid out on one floor (reported in dropped/problems if rooms were lost)


## Every type in settlements.json's min_footprint, at its smallest lot and one or two cells bigger
## each way, with the street door on either side (the long or the short wall), at the type's fewest
## and most stories. `full`: `seeds` seeds for every size and door side (tests/test_interiors.gd
## --sweep, ~20 s); otherwise `seeds` per type, cycling through the sizes and door sides (run_tests,
## ~2 s). Adds a failure for every soft problem (a missing bed, a floor that could not be laid out)
## and every check above; required rooms left out go to `dropped`. Returns the number of buildings.
func sweep_min_footprints(seeds: int = 20, full: bool = false) -> int:
	Interior.rules()
	var cfg0: Dictionary = GameData.load_json("res://data/settlements.json")
	var mins: Dictionary = (cfg0.get("min_footprint", {}) as Dictionary).duplicate()
	var bt: Dictionary = cfg0.get("big_taverns", {})
	if BuildingShape.layout_version >= int(bt.get("min_version", 99)):
		mins.merge(bt.get("min_footprint", {}), true)  # (a big tavern's taproom needs its 16 x 11)
	var n := 0
	for type: String in mins:
		var tdef := Interior.type_def(type)
		if tdef.is_empty():
			_fail({"type": type, "id": -1, "rect": Rect2i()}, "no interior rules for a min_footprint type")
			continue
		var hint: Array = tdef.get("stories_hint", [1, 1])
		var fp: Array = mins[type]
		var combos: Array = []  # [size, side]
		for k in 3:
			for sz: Vector2i in [Vector2i(int(fp[0]) + k, int(fp[1])), Vector2i(int(fp[0]), int(fp[1]) + k)]:
				for side in 2:  # door on the x-long wall (S) or the y-long wall (E)
					if not combos.has([sz, side]):
						combos.append([sz, side])
		var runs: Array = []  # [combo, seed]
		if full:
			for cb: Array in combos:
				for s in seeds:
					runs.append([cb, s])
		else:
			for s in seeds:
				runs.append([combos[s % combos.size()], s])
		for run: Array in runs:
			var sz: Vector2i = run[0][0]
			var side: int = run[0][1]
			var s: int = run[1]
			var rect := Rect2i(Vector2i(20, 30), sz)
			var along := (sz.x if side == 0 else sz.y) - 2
			var t := 1 + (s * 7 + 3) % maxi(1, along)
			var door := Vector2i(rect.position.x + t, rect.end.y - 1) if side == 0 else Vector2i(rect.end.x - 1, rect.position.y + t)
			var b := {"id": 1000 + s, "type": type, "rect": rect, "door": door, "facing": "S" if side == 0 else "E",
				"stories": int(hint[(s / combos.size()) % hint.size()] if not full else hint[s % hint.size()])}
			var res := Interior.generate(b, s)
			n += 1
			if res.empty:
				_fail(b, "empty interior: %s" % [res.problems])
				continue
			for p: String in res.problems:
				_fail(b, "door %s, %d stories, seed %d: %s" % [b.facing, b.stories, s, p])
			for d: String in res.dropped_rooms:
				if not _optional_room(tdef, d):
					dropped.append("%s %s door %s, %d stories, seed %d: %s" % [type, sz, b.facing, b.stories, s, d])
			_check(b, res)
	return n


static func _optional_room(tdef: Dictionary, room_type: String) -> bool:
	for spec: Dictionary in tdef.get("rooms", []):
		if String(spec.type) == room_type:
			return bool(spec.get("optional", false)) or String(spec.get("floor", "")) == "cellar"
	return true  # a filler room
