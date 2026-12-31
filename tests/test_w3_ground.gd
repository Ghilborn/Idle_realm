extends RefCounted
## World rebuild: the ground of the world as one surface (Ground3D, S2-04). Found by tests/run_tests.gd.

const SEED := 7

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func cases() -> Array:
	return [
		["world3d: every kind of ground has its pictures", kinds],
		["world3d: the ground follows the hero through the world", follows],
		["world3d: the ground climbs hills without a crack", hills],
		["world3d: the ground is dark beside walls", walls],
		["world3d: a mine's ore yard lies on trodden earth", ore_yard],
		["world3d: a field is a bed of earth on the lawn, higher than what lies round it", fields],
		["world3d: a paved country road has a smooth edge, and no kerb", country_road],
	]


func _divides(a: float, b: float) -> bool:
	return absf(b / a - roundf(b / a)) < 0.001


func kinds() -> void:
	var rows := Ground3D.kinds()
	_check(rows.size() > Ground3D.NOTHING and rows.size() <= Ground3D.MAX_KINDS, "%d kinds" % rows.size())
	var lib: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://assets/world3d/library/library.json"))
	var spans := {}
	for k: String in lib:
		spans[int(lib[k].layer)] = float(lib[k].span)
	var names := {"WATER": GroundBlend.WATER, "COBBLE": GroundBlend.COBBLE, "GRASS": GroundBlend.GRASS, "PAVED": GroundBlend.PAVED, "OASIS_TURF": GroundBlend.OASIS_TURF,
		"MAIN_STREET": Ground3D.MAIN_STREET, "MARKET": Ground3D.MARKET, "PLANKS": Ground3D.PLANKS, "NOTHING": Ground3D.NOTHING, "HOUSE_FLOOR": Ground3D.HOUSE_FLOOR}
	for i in rows.size():
		var k: Dictionary = rows[i]
		_check(int(k.number) == i, "row %d has number %s" % [i, k.number])
		_check(not names.has(k.name) or names[k.name] == i, "%s stands at %d" % [k.name, i])
		_check(spans.has(int(k.layer)) and spans.has(int(k.second)), "%s: no picture %s or %s" % [k.name, k.layer, k.second])
		_check(Ground3D.COPIES.has(k.copies), "%s: copies %s" % [k.name, k.copies])
		_check((k.copies in ["stones", "blades"]) == Ground3D.TILES.has(k.get("tile", "")), "%s: tile %s" % [k.name, k.get("tile", "")])
		_check(k.copies != "stones" or Ground3D.STONES.has(k.tile), "%s: its stones have no colours" % k.name)
		# the moving origin may not shift any pattern: each repeats after PERIOD cells, the turned copy too
		if k.has("tile"):
			_check(_divides(Ground3D.TILES[k.tile][1], Ground3D.PERIOD), "%s: its tile jumps when the origin moves" % k.name)
			continue
		var span := float(k.get("span", spans[int(k.layer)]))
		_check(_divides(span, Ground3D.PERIOD) and _divides(float(k.get("second_span", spans[int(k.second)])), Ground3D.PERIOD), "%s: its picture jumps when the origin moves" % k.name)
		_check(k.copies != "turned" or (_divides(span / 0.625, Ground3D.PERIOD) and _divides(span / 0.46875, Ground3D.PERIOD)), "%s: its turned copy jumps when the origin moves" % k.name)


## In the city, then far off: what is drawn is what the world has there, nothing old is left in the window that wraps round.
func follows() -> void:
	var origin := Iso3D.origin
	var g := WorldCache.shared(SEED, runner.get("_world_cfg"))
	var world := WorldMap.new()
	world.draws = false
	world.setup(g, runner.get("_world_cfg"))
	(runner.get("root") as Node).add_child(world)
	var ground := Ground3D.new()
	(runner.get("root") as Node).add_child(ground)
	ground.setup_world(world)
	var seen := {}
	var from := g.town.spawn_cell
	for at: Vector2i in [from, from + Vector2i(40, 9), from + Vector2i(256, 0), from + Vector2i(256, 250)]:
		Iso3D.origin = at
		world.update_around(at)
		_check(at.x < from.x + 200 or not ground.ready_round(Vector2(at)), "round %s it says that it is ready before it began" % at)
		ground.work(Vector2(at), 0)
		_check(ground.ready_round(Vector2(at), 24.0), "ground is missing round %s" % at)
		var wrong := 0
		for y in range(-24, 25, 2):
			for x in range(-24, 25, 2):
				var c := at + Vector2i(x, y)
				var k := ground.kind_drawn(c)
				seen[k] = true
				wrong += int(k != ground.world_kind(c))
		_check(wrong == 0, "%d cells round %s are drawn as something else" % [wrong, at])
		for c: Vector2i in ground._chunks:
			_check(world.is_chunk_loaded(c), "the ground of chunk %s stayed behind" % c)
			_check(ground._chunks[c].position == Vector3(c.x * 16 - at.x, 0, c.y * 16 - at.y), "chunk %s did not move with the origin" % c)
	for k: int in [Ground3D.MAIN_STREET, Ground3D.SIDE_STREET, Ground3D.HOUSE_FLOOR, GroundBlend.GRASS, GroundBlend.BLOOM]:
		_check(seen.has(k), "never saw %s" % Ground3D.kinds()[k].name)
	var here := from + Vector2i(256, 250)  # something is built: only the ground near it is done again
	for y in 3:
		for x in 3:
			g.structures[here + Vector2i(x, y)] = WorldGenerator.Tile.ROAD
	world._refresh_rect(Rect2i(here, Vector2i(3, 3)))
	ground.changed(Rect2i(here, Vector2i(3, 3)))
	ground.work(Vector2(here), 0)
	_check(ground.kind_drawn(here + Vector2i.ONE) == ground.world_kind(here + Vector2i.ONE), "a change of the world does not show")
	for y in 3:
		for x in 3:
			g.structures.erase(here + Vector2i(x, y))
	ground.free()
	world.free()
	Iso3D.origin = origin


func hills() -> void:
	var hill := HeightPatch.demo(Vector2i(-9, 250))  # (over the borders of chunks and of the window)
	var patch: HeightPatch = hill.patch
	var ground := Ground3D.new()
	ground.setup_made(Rect2i(-2, 14, 4, 4), func(_c: Vector2i) -> int: return GroundBlend.GRASS, Callable(), patch.relief_at)
	ground.work(Vector2(0, 256), 0)
	var high := Iso3D.up_of_px(Heights.level_px())
	var levels := {}
	for y in range(246, 270):
		for x in range(-14, 12):
			var c := Vector2i(x, y)
			var r := patch.relief_at(c)
			var want := float(r & 3) if r < 4 else ((r & 3) + (patch.relief_at(c + Heights.dir_of(r)) & 3)) * 0.5
			levels[want] = true
			var got := (ground.height_at(Vector2(c) + Vector2(0.5, 0.5))) / high
			_check(absf(got - want) < 0.02, "%s: the ground is at level %.2f, should be %.2f" % [c, got, want])
	_check(levels.size() >= 4, "the test hill has only the levels %s" % [levels.keys()])
	var most := 0.0  # up the middle of the ramp the ground is a slope, not a step
	var low: Vector2i = hill.ramp_low
	var way := Vector2(hill.ramp[0] - low)
	for i in 20:
		var a := ground.height_at(Vector2(low) + Vector2(0.5, 0.5) + way * i * 0.1)
		most = maxf(most, absf(ground.height_at(Vector2(low) + Vector2(0.5, 0.5) + way * (i + 1) * 0.1) - a))
	_check(most <= high * 0.11, "the ramp has a step of %.2f" % most)
	for fine: bool in [true, false]:  # both meshes have the same points along their rim
		var rim := {}
		for v: Vector3 in Ground3D.mesh(fine).surface_get_arrays(0)[Mesh.ARRAY_VERTEX]:
			if v.x == 0.0 or v.z == 0.0 or v.x == 16.0 or v.z == 16.0:
				rim[v] = true
		_check(rim.size() == 128, "%d points on the rim" % rim.size())
	var fewer := 0
	for chunk: Vector2i in ground._chunks:  # land that is straight here and bent there: no edge has a hole on its other side
		var a: Array = (ground._chunks[chunk] as MeshInstance3D).mesh.surface_get_arrays(0)
		var at: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
		var idx: PackedInt32Array = a[Mesh.ARRAY_INDEX]
		fewer += int(at.size() > 1000 and idx.size() < 2048 * 3)
		var edges := {}
		for i in range(0, idx.size(), 3):
			for k in 3:
				var p := idx[i + k]
				var q := idx[i + (k + 1) % 3]
				edges[Vector2i(mini(p, q), maxi(p, q))] = int(edges.get(Vector2i(mini(p, q), maxi(p, q)), 0)) + 1
		var open := 0
		for e: Vector2i in edges:
			var v := at[e.x]
			var w := at[e.y]
			var on_rim := (v.x == w.x and (v.x == 0.0 or v.x == 16.0)) or (v.z == w.z and (v.z == 0.0 or v.z == 16.0))
			open += int(edges[e] != (1 if on_rim else 2) or on_rim and not is_equal_approx(v.distance_to(w), 0.5))
		_check(open == 0, "chunk %s: %d edges of its ground are open" % [chunk, open])
	_check(fewer > 0, "no hill has straight land with fewer points")
	ground.free()


func walls() -> void:
	var ground := Ground3D.new()
	var house := Rect2i(4, 4, 8, 8)
	ground.setup_made(Rect2i(-1, -1, 3, 3), func(_c: Vector2i) -> int: return GroundBlend.GRASS, func(c: Vector2i) -> float: return 1.0 if house.has_point(c) else 0.0)
	ground.work(Vector2(8, 8), 0)
	var beside := ground.open_drawn(Vector2i(8, 12))
	_check(beside > 0.45 and beside < 0.8, "beside a wall the openness is %.2f" % beside)
	_check(ground.open_drawn(Vector2i(8, 13)) > beside, "it does not get lighter away from the wall")
	_check(ground.open_drawn(Vector2i(8, 15)) > 0.99 and ground.open_drawn(Vector2i(-10, 8)) > 0.99, "it is dark in the open")
	ground.free()


## In a town in the desert, too, and whether the land round it is loaded or not.
func ore_yard() -> void:
	var g := WorldCache.shared(SEED, runner.get("_world_cfg"))
	var world := WorldMap.new()
	world.draws = false
	world.setup(g, runner.get("_world_cfg"))
	var ground := Ground3D.new()
	ground.world = world
	var town := TerrainArt.town_at(g, Vector2i(-179, -484))  # a mining town whose land is desert
	_check(town != null and town.mud_props.size() > 100, "seed %d has no mining town where it was" % SEED)
	if town != null:
		for rough: bool in [false, true]:
			ground._at_rim = rough
			var other := town.mud_props.keys().filter(func(c: Vector2i) -> bool: return ground.world_kind(c) != (DesertCity.ground(GroundBlend.ROAD) if DesertCity.at(g, c) else GroundBlend.ROAD))
			_check(other.is_empty(), "%d of %d cells are something else (roughly done: %s)" % [other.size(), town.mud_props.size(), rough])
			var bare := town.mud_props.keys().filter(func(c: Vector2i) -> bool: return g.biome_at(c) == WorldGenerator.Biome.DESERT)
			_check(not bare.is_empty(), "the town does not lie in the desert any more")
	ground.free()
	world.free()


func fields() -> void:
	var g := WorldCache.shared(SEED, runner.get("_world_cfg"))
	var world := WorldMap.new()
	world.draws = false
	world.setup(g, runner.get("_world_cfg"))
	var ground := Ground3D.new()
	ground.world = world
	var on: Dictionary = g.town.field_cells
	var wrong := 0
	var wheat := Vector2i.MAX
	for c: Vector2i in on:
		var mid := Vector2(c) + Vector2(0.5, 0.5)
		wrong += int(ground.world_kind(c) != GroundBlend.GRASS or Crops3D.rise(g, mid) < 0.1 or not Crops3D.in_earth(on, mid))
		for way: Vector2i in [Vector2i.LEFT, Vector2i.RIGHT, Vector2i.UP, Vector2i.DOWN]:
			if not on.has(c + way):
				wrong += int(Crops3D.rise(g, mid + Vector2(way)) != 0.0 or Crops3D.in_earth(on, mid + Vector2(way)))
		if wheat == Vector2i.MAX and int(on[c][0]) == Crops3D.WHEAT:
			wheat = c
	_check(not on.is_empty() and wrong == 0, "%d of %d cells of the fields do not lie as they should" % [wrong, on.size()])
	_check(wheat != Vector2i.MAX, "the town has no wheat")
	var level := func(_p: Vector2) -> float: return 0.0
	var node := Crops3D.lay(g, Rect2i(wheat - Vector2i(8, 8), Vector2i(16, 16)), level)
	var all := 0
	for m in node.get_children():
		if m is MultiMeshInstance3D:
			all += m.multimesh.instance_count * m.multimesh.mesh.surface_get_array_index_len(0) / 3
		else:
			all += m.mesh.surface_get_array_index_len(0) / 3
	_check(all > 0 and all < 40000, "the crops of one chunk have %d triangles" % all)
	node.free()
	var code := FileAccess.get_file_as_string("res://shaders/world3d/earth.gdshader")
	_check(code.contains("const float BANK = %.2f;" % Crops3D.BANK) and code.contains("const float SLOPE = %.2f;" % Crops3D.SLOPE), "the shader has its bank elsewhere than Crops3D")
	ground.free()
	world.free()


## Where a paved road runs through the wild its edge is one smooth line: inside it says so half by half, and nobody steps up as on a kerb.
func country_road() -> void:
	var g := WorldCache.shared(SEED, runner.get("_world_cfg"))
	var world := WorldMap.new()
	world.draws = false
	world.setup(g, runner.get("_world_cfg"))
	var here := Vector2i(-206, -197)
	g.roads.warm_around(here)
	var ground := Ground3D.new()
	ground.world = world
	var chunk := Vector2i((Vector2(here) / Ground3D.CHUNK).floor())
	ground._side.resize(Ground3D.N * Ground3D.N * 8)
	_check(ground._road_sides(chunk), "no paved road at %s" % here)
	var wrong := 0
	var paved := 0
	var jumps := 0
	var is_paved := func(c: Vector2i) -> bool: return g.roads.kind_at(c) >= Roads.KIND_ROAD
	var side := func(p: Vector2i) -> int:
		return ground._side[(posmod(p.y, Ground3D.N * 2) * Ground3D.N * 2 + posmod(p.x, Ground3D.N * 2)) * 2]
	for y in Ground3D.CHUNK * 2:
		for x in Ground3D.CHUNK * 2:
			var p := chunk * Ground3D.CHUNK * 2 + Vector2i(x, y)
			if x > 0:
				jumps += int(absi(side.call(p) - side.call(p - Vector2i(1, 0))) > 70)
			if x & 1 == 0 or y & 1 == 0:
				continue
			var c := Vector2i(p.x >> 1, p.y >> 1)
			var all := 0
			for i in 25:
				all += int(is_paved.call(c + Vector2i(i % 5 - 2, i / 5 - 2)))
			paved += int(is_paved.call(c))
			wrong += int(all == 25 and side.call(p) < 140 or all == 0 and side.call(p) > 100)
	_check(paved > 8 and wrong == 0 and jumps == 0, "%d paved cells, %d lie on the wrong side, %d jumps" % [paved, wrong, jumps])
	_check(not ground.by_kerb(Vector2(here)), "somebody steps up onto a country road's edge")
	_check(not ground._road_sides(chunk + Vector2i(0, 9999)), "a road where there is none")
	ground.free()
	world.free()
