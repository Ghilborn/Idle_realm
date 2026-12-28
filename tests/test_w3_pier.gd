extends RefCounted
## World rebuild S3-32: nobody walks on bare water. The stand-in pier has boards under every cell that the game lets people walk on, as high
## as it lets them stand, a rail or a boat at every open side, and lanterns. The runner finds cases() by itself.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func cases() -> Array:
	return [["world3d: a pier has boards, a rail, boats and lanterns", all]]


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func all() -> void:
	var g: WorldGenerator = WorldCache.shared(7, runner.get("_world_cfg"))
	var world: WorldMap = runner.call("_make_world", g)
	var piers: Array = g.town.piers()
	_check(not piers.is_empty(), "the city has no pier")
	for p: Dictionary in piers:
		var pier := Pier3D.new()
		pier.make(world, p)
		var cells := Pier3D.cells_of(p)
		_check(pier.boards == cells.size() and cells.size() >= (p.cells as Array).size(), "%d boards for %d cells" % [pier.boards, cells.size()])
		var box := (pier.get_node("Deck") as MeshInstance3D).get_aabb()
		var r := Rect2i(p.start, Vector2i.ONE)
		for c: Vector2i in cells:
			r = r.merge(Rect2i(c, Vector2i.ONE))
		_check(box.size.x >= r.size.x - 0.1 and box.size.z >= r.size.y - 0.1, "the deck of %s covers only %s" % [r, box.size])
		_check(absf(Pier3D.top(g, p.cells[0]) - Iso3D.up_of_px(g.surface_level(p.cells[0]) * Heights.level_px() + DockView.DECK_PX)) < 0.01, "the deck is not where people stand")
		_check(Pier3D.top(g, p.cells[0]) > Pier3D.water(), "the deck lies under water")
		_check(pier.get_child_count() == 1 + (p.berths as Array).size(), "%d things for %d boats" % [pier.get_child_count(), (p.berths as Array).size()])
		var lamps := Pier3D.lamps(world, p)
		_check(lamps.size() >= 1 and lamps.all(func(l: Array) -> bool: return cells.has(l[0])), "lanterns: %s" % [lamps])
		pier.free()
	world.free()
