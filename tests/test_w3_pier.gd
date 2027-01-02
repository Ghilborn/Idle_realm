extends RefCounted
## World rebuild S3-32: nobody walks on bare water. The stand-in pier has boards under every cell that the game lets people walk on, as high
## as it lets them stand, a rail or a boat at every open side, and lanterns. The runner finds cases() by itself.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func cases() -> Array:
	return [["world3d: a pier has boards, a rail, boats and lanterns", all], ["world3d: the harbour's pieces cover the whole pier", harbour], ["world3d: the list of stand-ins names what is round the hero", stand_ins]]


func stand_ins() -> void:
	StandIns.forget(1)
	var near := Node.new()
	var far := Node.new()
	var gone := Node.new()
	StandIns.note(near, "pier", Vector2i(3, 0))
	StandIns.note(far, "pier", Vector2i(90, 0))
	StandIns.note(gone, "urn", Vector2i(1, 0))
	gone.free()
	_check(StandIns.round_(Vector2i.ZERO) == {"pier": 1}, "round the hero stand %s" % StandIns.round_(Vector2i.ZERO))
	near.free()
	far.free()
	StandIns.forget(0)
	var none := Node.new()
	StandIns.note(none, "urn", Vector2i.ZERO)
	_check(StandIns.round_(Vector2i.ZERO).is_empty(), "they are kept although nobody asks")
	none.free()
	StandIns.forget()


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


## S5-08: a deck under every cell, posts that reach the water, a rope, rail or ladder along every open side.
func harbour() -> void:
	Pier3D._harbour = 1
	var g: WorldGenerator = WorldCache.shared(7, runner.get("_world_cfg"))
	var world: WorldMap = runner.call("_make_world", g)
	for p: Dictionary in g.town.piers():
		var pier := Pier3D.new()
		pier.make(world, p)
		var count := func(id: String) -> int:
			var it := pier.get_node_or_null(id) as MultiMeshInstance3D
			return it.multimesh.instance_count if it != null else 0
		var cells := Pier3D.cells_of(p)
		_check(count.call("ha_deck_a") + count.call("ha_deck_b") + count.call("ha_pier_ramp") == cells.size(), "decks for %d cells" % cells.size())
		var spans: int = count.call("ha_pier_beam")
		_check(spans > 0 and count.call("ha_pier_rail") + count.call("ha_pier_rope") + count.call("ha_pier_ladder") >= spans, "%d spans are not all closed" % spans)
		_check(count.call("ha_pier_post") >= spans / 2, "too few posts for %d spans" % spans)
		var foot := pier.top(g, p.cells[0]) + Pieces3D.mesh_of("ha_pier_post").get_aabb().position.y
		_check(foot < Pier3D.water() - 0.3, "the posts end at %.2f, over the water" % foot)
		pier.free()
	world.free()
	Pier3D._harbour = -1


func all() -> void:
	Pier3D._harbour = 0  # (the plain pier, which stands where the harbour's own pieces are switched off)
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
	Pier3D._harbour = -1
