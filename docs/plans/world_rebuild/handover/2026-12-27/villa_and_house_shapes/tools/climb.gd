extends "res://tools/world3d/shot_game.gd"
## Finds the sample villa in a new town, asks the pathfinder for every seat, bed and work place, walks the hero up the steps and to each seat.
func _shoot(m: Node, hero: Hero, path: String, hour: String) -> void:
	var gen: WorldGenerator = m.generator
	var hit := {}
	for b: Dictionary in gen.town.buildings:
		if b.get("set", "") == "villa_terrace" and (hit.is_empty() or b.get("door_side", "") == str(_o.get("side", "+y"))):
			hit = b
	if hit.is_empty():
		print("NO VILLA"); quit(); return
	print("VILLA ", hit.rect, " side ", hit.get("door_side"), " front ", hit.door_front)
	hero.teleport(hit.door_front)
	await super._shoot(m, hero, path.get_basename() + "_street.png", hour)
	gen.interiors.activate(hit)
	var bad := 0
	for s: Dictionary in SetCatalogue.layout_of(hit).seats:
		if int(s.floor) != 0:
			var up := Upstairs.on_floor(s.cell, int(s.floor))
			var pu := GridPathfinder.find_path(gen, Upstairs.on_floor(Upstairs.landing(hit, 0), 1), up if gen.is_walkable(up) else Upstairs.on_floor(s.get("from", s.cell), int(s.floor)), 30)
			if pu.is_empty(): bad += 1
			print("SEAT up ", s, " path from the landing ", pu.size())
			continue
		var way: Vector2i = s.get("from", s.cell)
		var goal: Vector2i = s.cell if gen.is_walkable(s.cell) else way
		var p := GridPathfinder.find_path(gen, hit.door_front, goal, 30)
		if p.is_empty(): bad += 1
		print("SEAT ", s, " walkable ", gen.is_walkable(s.cell), " path ", p.size())
	print("SEATS ", SetCatalogue.layout_of(hit).seats.size(), " without a path ", bad)
	# up the steps
	hero.teleport(hit.door_front)
	var inside: Vector2i = hit.door * 2 - hit.door_front
	var start: Vector2i = hit.door_front * 2 - hit.door
	hero.teleport(start if gen.is_walkable(start) else hit.door_front)
	hero.set_process(false)
	hero.follow(GridPathfinder.find_path(gen, hero.cell, inside, 20))
	var view: World3DView = m.view3d
	var n := 0
	var last := view.place_of(hero)
	for i in 400:
		hero._walk(0.05)
		var p := view.place_of(hero)
		if absf(p.y - last.y) > 0.12: print("JUMP ", last, " ", p)
		if i % 6 == 0:
			print("CLIMB ", i, " cell ", hero.cell, " t ", hero._step_t, " y ", p.y)
			for k in 3: await process_frame
			await RenderingServer.frame_post_draw
			if n < 8:
				root.get_texture().get_image().save_png(path.get_basename() + "_climb%d.png" % n); n += 1
		last = p
		if hero._path.is_empty(): break
