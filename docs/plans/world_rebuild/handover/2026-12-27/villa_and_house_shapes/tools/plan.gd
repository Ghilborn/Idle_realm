extends SceneTree
func _initialize() -> void:
	for side: String in ["+y", "+x"]:
		var size := SetCatalogue.rect_for("villa_terrace", side)
		var b := {"set": "villa_terrace", "type": "villa", "sid": 3, "door_side": side, "rect": Rect2i(Vector2i(100, 200), size), "stories": 2}
		var l := SetCatalogue.layout_of(b)
		print(side, " problems ", l.problems, " seats ", l.seats.size(), " beds ", l.beds.size(), " anchors ", l.npc_anchors.size(), " work ", l.workstations.keys())
		for f: Dictionary in l.floors:
			print("  floor ", f.level, " rooms ", f.rooms.map(func(r: Dictionary) -> String: return "%s %d" % [r.type, r.cells.size()]), " doors ", f.doors.size(), " stairs ", f.stairs)
			# flood through rooms and doors
			var room := {}
			for r: Dictionary in f.rooms:
				for c: Vector2i in r.cells: room[c] = r.id
			var shut := {}
			for p: Dictionary in f.furniture:
				if Interiors.blocks(p) and String(p.role_anchor) != "seat":
					for c in Interiors.piece_cells(p): shut[c] = p.tag
			var ways := {}
			for d: Dictionary in f.doors:
				ways[[d.cell, d.to]] = true; ways[[d.to, d.cell]] = true
			var from: Vector2i = f.rooms[0].entry if f.level == 1 else SetCatalogue.to_world("villa_terrace", side, b.rect, Vector2i(6, 9))
			if f.level == 1: from = f.stairs.back().landing_in
			var seen := {}; var todo := [from]
			while not todo.is_empty():
				var c: Vector2i = todo.pop_back()
				if seen.has(c) or not room.has(c) or shut.has(c): continue
				seen[c] = true
				for v: Vector2i in [Vector2i(1,0),Vector2i(-1,0),Vector2i(0,1),Vector2i(0,-1)]:
					var n := c + v
					if room.has(n) and (room[n] == room[c] or ways.has([c, n])): todo.append(n)
			var left := []
			for c: Vector2i in room:
				if not seen.has(c) and not shut.has(c): left.append(SetCatalogue.to_set("villa_terrace", side, b.rect, c))
			print("    walked ", seen.size(), " never reached ", left)
	quit()
