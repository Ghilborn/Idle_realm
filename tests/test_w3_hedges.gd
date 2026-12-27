extends RefCounted
## World rebuild: the hedges of the towns (Hedges3D, S2-29). Found by tests/run_tests.gd.

const Solid := preload("res://tests/test_w3_hedges_solid.gd")
const LIST := "res://data/world3d/pieces/hedges_town.json"
const MOST := [900, 250]  # triangles of one cell, near by and in the game (tests/test_w3_trees.gd: hedge)
const SEED := 9  # Marmarket, a town by a lake, has a hedge round it
const TOWN := Vector2i(316, 238)

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func cases() -> Array:
	return [["world3d: every hedge piece has two levels, leaves and wood", levels], ["world3d: a hedge closes at its corners and ends clean at a gap", joints],
		["world3d: a town's hedge leaves doors, streets and trees alone", town], ["world3d: a town's hedge is planted once in each cell, and only when it is switched on", planted]]


func levels() -> void:
	var list: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(LIST))
	for id: String in Hedges3D.STRAIGHT + [Hedges3D.CORNER, Hedges3D.END]:
		_check(list.has(id) and Pieces3D.about().has(id), "nobody knows the piece " + id)
		for level in 2:
			var a := Pieces3D.mesh_of(id, level).surface_get_arrays(0)
			var n := (a[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
			_check(n <= MOST[level] and n == int(list[id].lod[level]), "%s level %d has %d triangles" % [id, level, n])
			var layers := {}
			for c in a[Mesh.ARRAY_COLOR] as PackedColorArray:
				layers[int(c.a * 64.0)] = true
			_check(layers.has(60) and (level == 1 or layers.has(59)), "%s level %d has layers %s" % [id, level, layers.keys()])


## Every way a row can turn or end: each piece fills its cell up to the next hedge and stays back from every open side.
func joints() -> void:
	var cells := {}
	for x in 7:
		for y in 6:
			if (x in [0, 6] or y in [0, 5]) and not Vector2i(x, y) in [Vector2i(3, 5), Vector2i(6, 2), Vector2i(3, 0), Vector2i(0, 3)]:
				cells[Vector2i(x, y)] = true
	var laid := Hedges3D.plan(cells)
	_check(laid.size() == cells.size(), "%d pieces for %d cells" % [laid.size(), cells.size()])
	var kinds := {}
	for c: Vector2i in laid:
		var id: String = laid[c][0]
		kinds[id] = int(kinds.get(id, 0)) + 1
		var beside := Hedges3D.ROUND.filter(func(w: Vector2i) -> bool: return cells.has(c + w)).size()
		_check((id == Hedges3D.END) == (beside == 1), "%s has %d neighbours and got %s" % [c, beside, id])
		for level in 2:
			var turned := Basis(Vector3.UP, deg_to_rad(laid[c][1]))
			for way: Vector2i in Hedges3D.ROUND:
				var far := 0.0
				for v in Pieces3D.mesh_of(id, level).surface_get_arrays(0)[Mesh.ARRAY_VERTEX] as PackedVector3Array:
					var p := turned * v  # (the middle of a twig, which reaches 0.13 to 0.16 to all sides)
					far = maxf(far, p.x * way.x + p.z * way.y)
				if cells.has(c + way):
					_check(far > 0.40 and far < 0.56, "%s level %d on %s reaches %.2f towards the next hedge" % [id, level, c, far])
				else:
					_check(far < 0.42, "%s level %d on %s reaches %.2f into the open" % [id, level, c, far])
	_check(kinds.get(Hedges3D.CORNER, 0) == 4 and kinds.get(Hedges3D.END, 0) == 8, "four corners and four gaps make %s" % kinds)


func town() -> void:
	var g := WorldCache.shared(SEED, runner.get("_world_cfg"))
	var t := TerrainArt.town_at(g, TOWN)
	_check(t != null and String(t.layout.fence.get("style", "")) == "hedge", "there is no town with a hedge at %s" % TOWN)
	if t == null:
		return
	Solid.switch(g, t, 1)
	var laid := Hedges3D.of_town(g, t)
	_check(laid.size() > 100 and laid.size() <= (t.layout.fence.cells as Array).size(), "%d pieces round the town" % laid.size())
	var doors := {}
	for b: Dictionary in t.layout.buildings:
		doors[b.door + t.origin] = true
		doors[t.layout.door_front(b) + t.origin] = true
	var kinds := {}
	for c: Vector2i in laid:
		_check((c - t.origin) in (t.layout.fence.cells as Array), "%s is no cell of the plan" % c)
		_check(not doors.has(c), "a hedge before a door at %s" % c)
		_check(not t.is_street(c) and not g.roads.is_road(c), "a hedge on a street at %s" % c)
		_check(g.hedges[c] in Hedges3D.OPEN, "a hedge where a %s stands, at %s" % [WorldGenerator.Tile.keys()[g.hedges[c]], c])
		var beside := Hedges3D.ROUND.filter(func(w: Vector2i) -> bool: return laid.has(c + w)).size()
		_check(beside == 1 or beside == 2, "%s has %d neighbours: there is no piece for that" % [c, beside])
		kinds[laid[c][0]] = int(kinds.get(laid[c][0], 0)) + 1
	_check(kinds.get(Hedges3D.END, 0) >= 4, "a hedge with a street through it needs ends: %s" % kinds)
	_check(Hedges3D.of_town(g, g.town).is_empty(), "the home city has a wall, no hedge")
	Solid.switch(g, t, -1)


func planted() -> void:
	var g := WorldCache.shared(SEED, runner.get("_world_cfg"))
	var t := TerrainArt.town_at(g, TOWN)
	Solid.switch(g, t, 1)
	var laid := Hedges3D.of_town(g, t)
	var world := WorldMap.new()
	world.draws = false
	world.setup(g, runner.get("_world_cfg"))
	var view := World3DView.new()
	view.world = world
	var layer := PieceLayer.new()
	var corner: Vector2i = laid.keys()[0]
	var chunk := Vector2i(floori(corner.x / 16.0), floori(corner.y / 16.0))
	var here := laid.keys().filter(func(c: Vector2i) -> bool: return Rect2i(chunk * 16, Vector2i(16, 16)).has_point(c)).size()
	layer.setup(view)
	for on: bool in [true, false]:
		Solid.switch(g, t, int(on))
		layer.free_chunk(chunk)
		var goes := 0
		while not layer.load_chunk(chunk) and goes < 200:
			goes += 1
		var n: int = layer._plants.count(chunk, "tr_bush_hedge")
		_check(n == (here if on else 0), "%d pieces planted for %d cells, switched %s" % [n, here, "on" if on else "off"])
	Solid.switch(g, t, -1)
	layer.free()
	view.rig.free()  # (never in the tree)
	view.free()
	world.free()
