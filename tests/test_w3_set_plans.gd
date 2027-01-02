extends RefCounted
## World rebuild: the plans of the finished buildings. Found by tests/run_tests.gd.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func cases() -> Array:
	return [["world3d: finished buildings: every room on every floor has a way in", ways_in],
		["world3d: a house that waits its turn keeps its set in memory, however many others come", queue]]


## From the door (upstairs: from the head of the stair) every room is reached over open cells, and no doorway lies on a cell of wall.
func ways_in() -> void:
	var wrong: Array[String] = []
	var rooms := 0
	for id: String in SetCatalogue.ids():
		if SetCatalogue.from_kit(id) or not ResourceLoader.exists("res://assets/world3d/sets/%s/%s_front.glb" % [id, id]):
			continue
		var d := SetCatalogue.info(id)
		for plan: String in ["front", "back"]:
			if not d.has(plan):
				continue
			var floors: Array = d[plan].floors
			for n in floors.size():
				var f: Dictionary = floors[n]
				var rows: Array = f.get("solid", d[plan].get("solid", d.solid))
				var open := {}
				for y in rows.size():
					for x in String(rows[y]).length():
						if String(rows[y])[x] == ".":
							open[Vector2i(x, y)] = true
				for door: Dictionary in f.get("doors", []):
					if not open.has(Vector2i(int(door.cell[0]), int(door.cell[1]))):
						wrong.append("%s %s floor %d: the door %s is walled up" % [id, plan, n, door.cell])
				var from: Array = d[plan].inside if n == 0 else floors[0].stairs.get("landing_in", floors[0].stairs.landing)
				var todo: Array[Vector2i] = [Vector2i(int(from[0]), int(from[1]))]
				var seen := {todo[0]: true}
				while not todo.is_empty():
					var c: Vector2i = todo.pop_back()
					for way: Vector2i in [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]:
						if open.has(c + way) and not seen.has(c + way):
							seen[c + way] = true
							todo.append(c + way)
				for r: Dictionary in f.get("rooms", []):
					if not r.cells is Array:  # (one that is the whole floor)
						continue
					rooms += 1
					if not (r.cells as Array).any(func(c: Array) -> bool: return seen.has(Vector2i(int(c[0]), int(c[1])))):
						wrong.append("%s %s floor %d: no way into the %s" % [id, plan, n, r.type])
	runner.call("_check", rooms > 200, "only %d rooms were looked at" % rooms)
	runner.call("_check", wrong.is_empty(), ", ".join(wrong))


## More different houses at once than SetLibrary.KEEP: each must still be there when its turn to be put up comes. (Before 2 January 2027 the first ones had gone
## out of the memory by then and were never asked for again: bare floorboards in the town.)
func queue() -> void:
	var ids: Array = SetCatalogue.ids().filter(func(id: String) -> bool: return not SetCatalogue.from_kit(id) and SetLibrary.exists(id, "front")).slice(0, SetLibrary.KEEP + 4)
	for id: String in ids:
		SetLibrary.wait_for(id, "front", 1)
	var t := Time.get_ticks_msec()
	var came := {}
	while came.size() < ids.size() and Time.get_ticks_msec() - t < 60000:
		for id: String in ids:
			if SetLibrary.ready(id, "front"):
				came[id] = true
		OS.delay_msec(10)
	var gone := ids.filter(func(id: String) -> bool: return not SetLibrary.ready(id, "front"))
	runner.call("_check", ids.size() > SetLibrary.KEEP and came.size() == ids.size() and gone.is_empty(), "%d of %d came, gone again before their turn: %s" % [came.size(), ids.size(), gone])
	for id: String in ids:
		SetLibrary.wait_for(id, "front", -1)
	runner.call("_check", SetLibrary._awaited.is_empty(), "still awaited: %s" % [SetLibrary._awaited.keys()])
	SetLibrary._trim()
	runner.call("_check", SetLibrary.count() <= SetLibrary.KEEP, "%d sets stay in memory" % SetLibrary.count())
