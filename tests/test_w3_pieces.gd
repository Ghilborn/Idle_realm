extends RefCounted
## World rebuild: trees, bushes and street things in the running game (PieceLayer, S2-37). Run from tests/run_tests.gd.

const SEED := 7

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func cases() -> Array:
	return [["world3d: things.json names pieces that there are", names], ["world3d: a planted island gets its trees and loses them", island]]


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func names() -> void:
	var cfg := PieceLayer.cfg()
	var trees: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/world3d/pieces/trees_town.json"))
	var street: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(PieceLayer.STREET))
	for id: String in PieceLayer._ids():
		_check(trees.has(id) or street.has(id), "nobody knows the piece " + id)
		_check(ResourceLoader.exists(Pieces3D.FILES % id), "no file for " + id)
	for code: String in cfg.plants:
		var all := 0.0
		for p: Array in cfg.plants[code]:
			all += float(p[1])
			_check(trees.has(p[0]) and cfg.foot.has(p[0]), "%s has no line under foot or is no plant" % p[0])
		_check(absf(all - 1.0) < 0.001, "the shares of plant %s come to %.2f" % [code, all])
	for id: String in cfg.lamps:
		_check(street.has(id), "nobody knows the lamp " + id)
	var corner: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(PieceLayer.CORNER))
	for t: Dictionary in corner.things:
		_check(cfg.props.has(t.kind), "the corner has a %s that nothing stands for" % t.kind)


func island() -> void:
	var g := WorldCache.shared(SEED, runner.get("_world_cfg"))
	var chunk := Vector2i(1 << 30, 0)
	var trees := {}  # chunk -> how many
	for y in range(g.town.bounds.position.y, g.town.bounds.end.y):
		for x in range(g.town.bounds.position.x, g.town.bounds.end.x):
			var c := Vector2i(x, y)
			if SettlementPlanting.is_blocking(g.town.plant_at(c)):
				_check(PieceLayer.plant_of(g, c) != "", "no tree on %s" % c)
				var at := Vector2i(floori(x / 16.0), floori(y / 16.0))
				trees[at] = int(trees.get(at, 0)) + 1
				if g.town.is_island(c):
					chunk = at
	_check(trees.has(chunk), "no island of the town has a tree")
	var world := WorldMap.new()
	world.draws = false
	world.setup(g, runner.get("_world_cfg"))
	var view := World3DView.new()
	view.world = world
	var layer := PieceLayer.new()
	layer.setup(view)
	var goes := 0
	while not layer.load_chunk(chunk) and goes < 60:
		goes += 1
	var node: Node3D = layer._nodes.get(chunk)
	_check(node != null and goes > 0, "nothing grows there, or all of it came in one go")
	if node != null:
		var n := 0
		for mi: MultiMeshInstance3D in node.get_children():
			if String(mi.name).begins_with("tr_oak"):
				n += mi.multimesh.instance_count
		_check(n == trees[chunk], "%d trees stand, %d are planted" % [n, trees[chunk]])
		_check(node.get_child_count() <= 5, "%d things to draw for the plants of a chunk" % node.get_child_count())
	var made: Variant = layer.add_item(world.item_3d("prop", Vector2i(3, 3), {"kind": "lantern", "cell": Vector2i(3, 3)}))
	_check(made is Node3D and (made as Node3D).get_child_count() == 1 and (made as Node3D).get_child(0).get_child_count() == 2, "a street lamp needs its foot and its shine")
	layer.free_chunk(chunk)
	_check(not layer._nodes.has(chunk), "the trees stay when their chunk goes")
	layer.free()
	view.free()
	world.free()
