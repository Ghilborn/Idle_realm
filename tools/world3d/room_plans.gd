extends SceneTree
## Prints the rooms of houses, smithies and stores of four worlds as letters on a grid.  godot --headless --path . --script res://tools/world3d/room_plans.gd -- [--v=9]
func _init(): run.call_deferred()
func run():
	var ver := 9
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--v="): ver = int(a.substr(4))
	BuildingShape.set_layout_version(ver)
	WorldCache.test_dir = "res://.godot/test_worlds"
	for s in [7, 9, 12, 1]:
		var gen = WorldCache.shared(s, GameData.load_json("res://data/world_gen.json"))
		var t := {}
		for b in gen.town.buildings:
			if b.get("placeholder", false) and not b.get("plot", false) and b.type in (["blacksmith", "general_store","house"]) and int(t.get(b.type, 0)) < 1:
				t[b.type] = int(t.get(b.type, 0)) + 1
				var l := Interiors.layout_of(b)
				print("== ", b.type, " seed ", s, " ", b.rect.size, " parts ", BuildingShape.parts_of(b).size(), " ms ", l.ms, " ", l.problems)
				for f in l.floors:
					var g := {}
					for r in f.rooms:
						for c in r.cells: g[c] = "."
						g[r.entry] = "e"
					for d in f.doors: g[d.cell] = "D"
					for o in f.stairs: 
						for c in o.cells: g[c] = "%"
					var names := ""
					for i in f.furniture.size():
						var p = f.furniture[i]
						var ch := char(65 + i)
						names += "%s=%s/%s " % [ch, p.tag, p.facing]
						for y in p.size.y:
							for x in p.size.x: g[p.cell + Vector2i(x, y)] = ch
					for y in b.rect.size.y:
						var line := ""
						for x in b.rect.size.x: line += g.get(b.rect.position + Vector2i(x, y), " ")
						print("  |", line)
					print("  rugs ", Furnish.rugs(b, f, b.rect.position), " slots ", Furnish.slots(b, f, b.rect.position, 0.0).map(func(q): return q.slot))
					print("  rooms ", f.rooms.map(func(r): return "%s%s" % [r.type, r.cells.size()]), " ", names)
	quit()
