extends SceneTree
## Interior layouts (roadmap 14.4): lays out a whole city (seed 1, plain site) and the interior of
## every building, then checks determinism, reachability, stairs, overlaps and required furniture.
##   Godot --headless --path . --script res://tests/test_interiors.gd [-- --seed=1 --verbose]

const Interior := preload("res://scripts/world/settlement/interior_layout.gd")

## Pieces every room of a type must have.
const REQUIRED := {
	"throne_room": ["throne"], "bedroom": ["bed"], "guest_room": ["bed"], "royal_chambers": ["bed"], "boudoir": ["bed"],
	"forge": ["forge", "anvil"], "taproom": ["bar_counter"], "dungeon_cells": ["cell_bars"], "sick_ward": ["sickbed"],
	"nave": ["altar"], "shop_floor": ["counter"], "bakehouse": ["oven"], "smelting_hall": ["smelter"],
}

var failures: Array = []


func _init() -> void:
	var seed_value := 1
	var verbose := false
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seed="):
			seed_value = int(a.trim_prefix("--seed="))
		elif a == "--verbose":
			verbose = true
	var data := GameData.load_json("res://data/settlements.json")
	var site := SettlementSite.synthetic("plain", SettlementLayout.site_size_for("city", data), seed_value)
	var lay := SettlementLayout.generate(seed_value, "city", site, data)
	Interior.rules()  # load the data before timing
	var results: Array = []
	var t0 := Time.get_ticks_usec()
	for b: Dictionary in lay.buildings:
		results.append(Interior.generate(b, seed_value))
	var total_ms := (Time.get_ticks_usec() - t0) / 1000.0
	var n := 0
	var slowest := {"ms": 0.0}
	var rooms := 0
	var pieces := 0
	var two_floor := 0
	var problems := 0
	for k in lay.buildings.size():
		var b: Dictionary = lay.buildings[k]
		var res: Dictionary = results[k]
		if res.empty:
			if b.type != "plot_for_sale":
				_fail(b, "empty interior: %s" % [res.problems])
			continue
		n += 1
		if res.ms > slowest.ms:
			slowest = res
		# Determinism.
		var again := Interior.generate(b, seed_value)
		if _key(again) != _key(res):
			_fail(b, "not deterministic")
		_check(b, res)
		for f: Dictionary in res.floors:
			rooms += f.rooms.size()
			pieces += f.furniture.size()
		if res.floors.size() > 1:
			two_floor += 1
		problems += res.problems.size()
		if verbose and not res.problems.is_empty():
			print("  %s #%d %s: %s" % [b.type, b.id, Rect2i(b.rect).size, res.problems])
	var avg := total_ms / maxi(1, lay.buildings.size())
	print("interiors: %d buildings (%d with 2 floors), %d rooms, %d pieces, %d soft problems" % [n, two_floor, rooms, pieces, problems])
	print("timing: %.1f ms total, %.3f ms average per building (target < 1 ms), slowest %s #%s %.2f ms" % [
		total_ms, avg, slowest.get("type", "?"), slowest.get("id", "?"), slowest.ms])
	if verbose:
		var per := {}
		for res: Dictionary in results:
			var e: Array = per.get(res.type, [0, 0.0])
			per[res.type] = [e[0] + 1, e[1] + res.ms]
		var line := ""
		for t: String in per:
			line += "%s %.2f  " % [t, per[t][1] / per[t][0]]
		print("  ms by type: ", line)
	if avg >= 1.0:
		print("  note: average above the 1 ms target")
	for f in failures.slice(0, 40):
		print("  FAIL ", f)
	if failures.size() > 40:
		print("  ... %d more" % (failures.size() - 40))
	print("PASS" if failures.is_empty() else "FAIL (%d)" % failures.size())
	quit(0 if failures.is_empty() else 1)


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
					if room_of.get(c, -1) != p.room:
						_fail(b, "floor %d: %s outside its room at %s" % [level, p.tag, c])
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
			start = stair.landing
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
			var end: Vector2i = stair.foot if level == 0 else stair.landing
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
		var dv: Vector2i = {"N": Vector2i(0, -1), "E": Vector2i(1, 0), "S": Vector2i(0, 1), "W": Vector2i(-1, 0)}[stair.dir]
		var cells: Array = stair.cells
		if cells.size() < 2 or cells.size() > 3:
			_fail(b, "stair run of %d cells" % cells.size())
		for i in range(1, cells.size()):
			if cells[i] - cells[i - 1] != dv:
				_fail(b, "stair run not straight")
		if cells[0] - dv != stair.foot:
			_fail(b, "stair foot not below the run")
		var top: Vector2i = cells[cells.size() - 1]
		if absi(top.x - stair.landing.x) + absi(top.y - stair.landing.y) != 1:
			_fail(b, "landing not beside the top step")
		var inner := Rect2i(Rect2i(b.rect).position + Vector2i.ONE, Rect2i(b.rect).size - Vector2i(2, 2))
		if inner.has_point(top + dv):
			_fail(b, "stairs do not rise toward a wall")
		if floors[1].openings != cells:
			_fail(b, "floor 1 opening does not match the stairs")
		if stair.from_level != 0 or stair.to_level != 1:
			_fail(b, "stair levels %d->%d" % [stair.from_level, stair.to_level])
	elif int(b.stories) > 1:
		pass  # too small for stairs: laid out on one floor (reported in dropped/problems if rooms were lost)
