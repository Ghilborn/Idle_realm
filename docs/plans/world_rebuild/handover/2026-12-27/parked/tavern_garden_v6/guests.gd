extends SceneTree
func _initialize() -> void: _go.call_deferred()
func arg(k: String) -> String:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--" + k + "="): return a.get_slice("=", 1)
	return ""
func _go() -> void:
	var b := {"set": "tavern_garden", "door_side": "+y", "type": "tavern", "rect": Rect2i(100, 100, 17, 13), "sid": 3, "stories": 1}
	var l := SetCatalogue.layout_of(b)
	print("L problems ", l.problems)
	var reach := {}
	var f: Dictionary = l.floors[0]
	var room := {}
	for r: Dictionary in f.rooms:
		for c: Vector2i in r.cells: room[c] = r.type
	var block := {}
	for p: Dictionary in f.furniture:
		if p.blocks:
			for c in Interiors.piece_cells(p): block[c] = p.tag
	var todo: Array = [Vector2i(103, 111)]
	reach[todo[0]] = true
	while not todo.is_empty():
		var c: Vector2i = todo.pop_back()
		for d in InteriorLayout.DIRS:
			if room.has(c + d) and not reach.has(c + d) and not block.has(c + d):
				reach[c + d] = true
				todo.append(c + d)
	var out: Array = []
	var bad := 0
	for s: Dictionary in l.seats:
		var from: Vector2i = s.get("from", s.cell)
		var ok := reach.has(from) or InteriorLayout.DIRS.any(func(d): return reach.has(from + d))
		var terrace: bool = s.cell.x > 107 and s.cell.y > 105
		if not ok: bad += 1
		print("L ", "TERRACE " if terrace else "inside  ", s.tag, " ", s.cell - Vector2i(100, 100), " ", s.facing, " room ", room.get(s.cell, "-"), " reach ", ok)
		if terrace: out.append(s)
	print("L seats ", l.seats.size(), " terrace ", out.size(), " not reached ", bad)
	change_scene_to_file("res://scenes/world3d_lab.tscn")
	await create_timer(2.0).timeout
	var lab = current_scene
	lab.panel.visible = false
	lab.follow = false
	lab.building.by_itself = false
	lab.walk.place_hero(lab.building.inside())
	lab.building.open("in")
	var w = lab.walk
	var looks: Dictionary = PeopleLook.data()["sheets"]
	w.guests.map(func(g): g.body.cell_pos = Vector2(60, 60))
	var i := 0
	for s: Dictionary in out:
		var g = w._townsman(w.GUESTS[i % w.GUESTS.size()], looks)
		var d: Vector2i = InteriorLayout.DIRS[InteriorLayout.DIR_NAMES.find(s.facing)]
		w._sit(g, {"at": Vector2(s.cell), "facing": w.facing_of(Vector2(d))})
		w.guests.append(g)
		i += 1
	lab.cam.position_smoothing_enabled = false
	lab.target.position = lab.to_px(Vector2(11.2, 8.4))
	await create_timer(1.5).timeout
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(arg("out"))
	print("L saved")
	quit()
