extends RefCounted
## World rebuild S4-06 and S5-05: what stands beside the roads and at the oases stops everybody, on the cells where it is drawn and nowhere else; and
## every plant that the game has scattered over the desert has a piece. The runner finds cases() by itself.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func cases() -> Array:
	return [["world3d: the camp at an oasis is solid and leaves a way to the water", camp],
		["world3d: every plant and tree of the open desert has a piece", plants]]


func _world() -> WorldGenerator:
	return WorldGenerator.new(7, runner.get("_world_cfg"))


func camp() -> void:
	OasisLayer.on = 1
	var gen := _world()
	var o: Dictionary = {}
	for i in 49:
		if o.is_empty():
			o = gen.desert_oases._oasis_in_grid(Vector2i(i % 7 - 6, i / 7 - 6))
	_check(not o.is_empty(), "no oasis in 49 squares")
	if not o.is_empty():
		var at := Vector2i(OasisLayer.camp_of(gen, o).round())
		_check(not gen.is_walkable(at), "one can walk through the tent at %s" % at)
		var shut := 0
		for i in 121:
			shut += int(OasisLayer.stands_on(gen, at + Vector2i(i % 11 - 5, i / 11 - 5)))
		_check(shut >= 12 and shut <= 36, "%d cells of the camp are shut" % shut)
		var from := at + Vector2i(1, 4)
		for i in 25:
			if not gen.is_walkable(from):
				from = at + Vector2i(i % 5 - 2, 4 + i / 5)
		var to: Vector2i = o.center
		var path: Array[Vector2i] = []
		for far in range(3, 14):  # (a walkable cell of its shore)
			for i in 16:
				var q := Vector2i((Vector2(o.center as Vector2i) + Vector2.from_angle(i * TAU / 16.0) * far).round())
				if path.is_empty() and gen.is_walkable(q) and gen.desert_oases.oasis_shore_dist_at(q, 12.0) < 2.5:
					to = q
					path = GridPathfinder.find_path(gen, from, to, 16)
		_check(not path.is_empty(), "no way from the camp %s to the water %s" % [from, to])
	OasisLayer.on = -1


func plants() -> void:
	for list: Dictionary in [OasisLayer.TREES, OasisLayer.CACTI, OasisLayer.RUINS]:
		for k: String in list:
			var id: String = list[k] if list[k] is String else list[k][0]
			_check(ResourceLoader.exists(Pieces3D.file_of(id)), "%s has no piece %s" % [k, id])
			_check(list == OasisLayer.RUINS and PieceLayer.knows(id) or list != OasisLayer.RUINS and Pieces3D.about().has(id), "%s is in no list" % id)
