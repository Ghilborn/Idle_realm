extends RefCounted
## World rebuild: the rolling land of the 3D world (RollingHills) and the ground and water that follow it. Found by tests/run_tests.gd.

const SEED := 7

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func cases() -> Array:
	return [
		["world3d: hills roll in open country, towns and shores stay level", land],
		["world3d: nothing in a town floats: the land is level under every house, wall and yard", level_towns],
		["world3d: houses, stalls and plants stand on the ground as it is drawn, also beside a sunken path", feet],
		["world3d: ledges stand on hillsides and block the way", ledges],
		["world3d: who climbs a hill goes slower", climbing],
		["world3d: the ground follows the hills and sinks at paths and water", ground_follows],
		["world3d: a swamp grows mushrooms, lanterns and boards, and is dim", swamp],
	]


func land() -> void:
	var g := WorldCache.shared(SEED, runner.get("_world_cfg"))
	var hills := RollingHills.new(g)
	var most := 0.0
	var foot := 0.0
	var steep := 0.0
	var raised := 0
	var open := 0
	for y in range(-420, 421, 30):
		for x in range(-420, 421, 30):
			var c := Vector2i(x, y)
			var h := hills.height(Vector2(c))
			_check(h >= 0.0, "the land at %s lies at %.2f" % [c, h])
			most = maxf(most, h)
			steep = maxf(steep, absf(hills.slope(Vector2(c) + Vector2(1, 0)) - hills.slope(Vector2(c))))
			if g.biome_at(c) == WorldGenerator.Biome.DESERT:
				_check(h < 0.6, "a hill of %.2f in the desert at %s" % [h, c])  # (its rim may still fade out)
			elif g.biome_at(c) == WorldGenerator.Biome.MEADOW:
				open += 1
				raised += int(h > 0.5)
				if g.mountains.zone(c) >= 1:
					foot = maxf(foot, h)
			if not g.pois.poi_at(c).is_empty() or g.raw_wet(c):
				_check(h < 0.35, "%s must be level and lies at %.2f" % [c, h])
	_check(most > 2.5 and most < 7.0, "the highest hill has %.2f levels" % most)
	_check(foot > 3.0, "by the mountains the land is only %.2f high" % foot)
	_check(steep < 0.8, "a slope of %.2f levels a cell" % steep)
	_check(raised > open * 0.2, "only %d of %d places in the meadows are hilly" % [raised, open])
	for d: Vector2i in [Vector2i.ZERO, Vector2i(30, 0), Vector2i(0, -40), Vector2i(-25, 25)]:
		_check(hills.height(Vector2(g.town.spawn_cell + d)) == 0.0 or not g.town.contains(g.town.spawn_cell + d), "the home city is not level at %s" % d)
	var again := RollingHills.new(g)  # asked from another side it is the same land
	for c: Vector2 in [Vector2(56, 280), Vector2(-216, 165), Vector2(300.5, -120.25), Vector2(-90, 310)]:
		_check(absf(again.height(c) - hills.height(c)) < 1e-6, "%s has two heights" % c)
	_check(hills.height(Vector2(Dungeons.BASE_X + 5, 5)) == 0.0, "hills in the dungeons")


## The dice of a region may say "a crater" where a desert city then takes the land: no hollow may stay under its houses and walls.
func level_towns() -> void:
	var g := WorldCache.shared(SEED, runner.get("_world_cfg"))
	var lost := 0
	for y in range(-9, 0):
		for x in range(-6, 4):
			var r := Vector2i(x, y)
			if String(g.pois.rolled(r).get("type", "")) != "corrupted_oasis":
				continue
			var c: Vector2i = g.pois.rolled(r).center
			var real: bool = g.pois.poi_in_region(r).get("type", "") == "corrupted_oasis"
			_check((g.pois.maw_of(r) != Pois.NO_MAW) == real, "the crater at %s stands: %s, but the land says otherwise" % [c, real])
			var deep := g.land_level(Vector2(c) + DesertDunes.CRATER_BOWL_OFFSET)
			_check(deep < -1.0 if real else deep > -0.01, "crater at %s (stands: %s): the land lies at %.2f" % [c, real, deep])
			lost += int(not real)
	_check(lost > 0, "no crater gave way to a city: this world tests nothing")
	var towns: Array[SettlementTown] = [g.town]
	for c: Vector2i in [Vector2i(-116, -631), Vector2i(-157, -476)]:  # a city and a town in the desert
		towns.append(TerrainArt.town_at(g, c))
	for t in towns:
		if t == null:
			_check(false, "the desert has lost its city or town")
			continue
		var things := 0
		var off := 0
		var worst := 0.0
		for y in range(t.clearing.position.y, t.clearing.end.y):
			for x in range(t.clearing.position.x, t.clearing.end.x):
				var c := Vector2i(x, y)
				if g.tile_at(c) in [WorldGenerator.Tile.BUILDING, WorldGenerator.Tile.WALL]:
					things += 1
					var most := 0.0
					for corner: Vector2 in [Vector2(-0.5, -0.5), Vector2(0.5, 0.5)]:
						most = maxf(most, absf(g.land_level(Vector2(c) + corner)))
					off += int(most > 0.1)
					worst = maxf(worst, most)
		_check(things > 300 and off == 0, "%s: %d of %d cells with houses, walls and things hang over the land or lie under it, by up to %.2f levels" % [t.town_name, off, things, worst])


## The ground dips at paths of earth and in a bog: it must be level again at the wall of a house, and what stands on a path goes down with it.
func feet() -> void:
	var origin := Iso3D.origin
	var g := WorldCache.shared(SEED, runner.get("_world_cfg"))
	var world := WorldMap.new()
	world.draws = false
	world.setup(g, runner.get("_world_cfg"))
	(runner.get("root") as Node).add_child(world)
	var ground := Ground3D.new()
	(runner.get("root") as Node).add_child(ground)
	ground.land_at = func(place: Vector2) -> float: return g.land_level(place - Vector2(0.5, 0.5))
	ground.setup_world(world)
	var view := World3DView.new()
	view.world = world
	view.ground = ground
	var at := Vector2i(-150, -462)  # a town with lanes of earth
	Iso3D.origin = at
	world.update_around(at)
	ground.work(Vector2(at), 0)
	var walls := 0
	for b: Dictionary in TerrainArt.town_at(g, at).buildings:
		var r: Rect2i = b.rect
		if bool(b.get("plot", false)) or not Rect2i(at - Vector2i(18, 18), Vector2i(36, 36)).encloses(r):
			continue
		for i in 21:
			for q: Vector2 in [Vector2(lerpf(r.position.x, r.end.x, i / 20.0), r.end.y + 0.1), Vector2(r.end.x + 0.1, lerpf(r.position.y, r.end.y, i / 20.0))]:
				walls += 1
				_check(absf(ground.height_at(q)) < 0.1, "%s %s: the ground at its wall lies at %.2f" % [b.type, r, ground.height_at(q)])
	var sunk := 0
	for y in range(-18, 18):
		for x in range(-18, 18):
			var c := at + Vector2i(x, y)
			var place := Vector2(c) + Vector2(0.5, 0.5)
			if ground.kind_drawn(c) == (DesertCity.ground(GroundBlend.ROAD) if DesertCity.at(g, c) else GroundBlend.ROAD):  # (this town lies in the desert)
				sunk += int(ground.height_at(place) < -0.15)
				_check(absf(view.foot_at(place) - ground.height_at(place)) < 0.001, "what stands at %s hangs over the path" % c)
	_check(walls > 80 and sunk > 20, "%d places at walls, %d cells of sunken path: nothing is tested here" % [walls, sunk])
	view.rig.free()  # (never in the tree)
	view.free()
	ground.free()
	world.free()
	Iso3D.origin = origin


func ledges() -> void:
	var g := WorldCache.shared(SEED, runner.get("_world_cfg"))
	var had := g.hills
	var base := g._base_cache
	g._base_cache = {}
	g.hills = RollingHills.new(g)
	var many := 0
	var shut := 0
	for y in range(6, 18):
		for x in range(-14, 8):
			var l := g.hills.ledge_of(Vector2i(x, y))
			if l == null:
				continue
			many += 1
			var step := g.hills.height(l.at + l.up * 0.9) - g.hills.height(l.at - l.up * 0.9)
			_check(step > 0.6 and step < 2.6, "the ledge at %s is a step of %.2f levels" % [l.at, step])
			var c := Vector2i(l.at.floor())  # of the four cells round its middle the one nearest to its edge
			for d: Vector2i in [Vector2i.RIGHT, Vector2i.DOWN, Vector2i.ONE]:
				var q := Vector2i(l.at.floor()) + d
				c = q if absf(l.side(q).y) < absf(l.side(c).y) else c
			if g.natural_tile(c) in [WorldGenerator.Tile.GRASS, WorldGenerator.Tile.TALL_GRASS, WorldGenerator.Tile.TREE] and g.tile_at(c) != WorldGenerator.Tile.ROAD:
				_check(not g.is_walkable(c), "one can walk through the ledge at %s" % c)
				shut += 1
			var along := Vector2(-l.up.y, l.up.x)
			var past := Vector2i((l.at + along * (l.half + 2.0) + l.up * l.bend * (l.half + 2.0) * (l.half + 2.0)).round())
			_check(g.tile_at(past) != WorldGenerator.Tile.OUTCROP or g.hills.ledges_near(past).size() > 1, "no way round the ledge at %s" % l.at)
	print("    %d ledges in 440 x 240 cells" % many)
	_check(many > 8 and shut > 4, "%d ledges, %d of them shut" % [many, shut])
	_check(RockLayer.stones().size() == RockLayer.BLOCKS + RockLayer.LOOSE, "stones are missing")
	g.hills = had
	g._base_cache = base


func climbing() -> void:
	var g := WorldCache.shared(SEED, runner.get("_world_cfg"))
	var hills := RollingHills.new(g)
	var least := 1.0
	for x in range(-260, -180):
		var a := Vector2i(x, 168)
		var up := hills.pace(a, a + Vector2i(1, 0))
		var down := hills.pace(a + Vector2i(1, 0), a)
		_check(up == 1.0 or down == 1.0, "slow both ways at %s" % a)
		least = minf(least, minf(up, down))
	_check(least < 0.95 and least > 0.45, "the steepest climb goes at %.2f" % least)


func ground_follows() -> void:
	var origin := Iso3D.origin
	var g := WorldCache.shared(SEED, runner.get("_world_cfg"))
	var had := g.hills
	var base := g._base_cache
	g._base_cache = {}
	g.hills = RollingHills.new(g)
	var world := WorldMap.new()
	world.draws = false
	world.setup(g, runner.get("_world_cfg"))
	(runner.get("root") as Node).add_child(world)
	var ground := Ground3D.new()
	(runner.get("root") as Node).add_child(ground)
	ground.land_at = func(place: Vector2) -> float: return g.land_level(place - Vector2(0.5, 0.5))
	ground.setup_world(world)
	var high := Iso3D.up_of_px(Heights.level_px())
	for at: Vector2i in [Vector2i(56, 280), Vector2i(-32, -159)]:  # a hill, a shore
		Iso3D.origin = at
		world.update_around(at)
		var t := Time.get_ticks_usec()
		ground.work(Vector2(at), 0)
		var with_ := Time.get_ticks_usec() - t
		var n := maxi(1, ground._chunks.size())
		var flat := Ground3D.new()
		(runner.get("root") as Node).add_child(flat)
		flat.setup_world(world)
		t = Time.get_ticks_usec()
		flat.work(Vector2(at), 0)
		print("    a chunk round %s: %.1f ms, level %.1f ms" % [at, with_ / 1000.0 / n, (Time.get_ticks_usec() - t) / 1000.0 / n])
		flat.free()
		var wet := 0
		var top := 0.0
		var slope := 0.0
		for y in range(-20, 21):
			for x in range(-20, 21):
				var c := at + Vector2i(x, y)
				var place := Vector2(c) + Vector2(0.5, 0.5)
				var got := ground.height_at(place) / high
				var bare := g.land_level(Vector2(c))
				top = maxf(top, bare)
				_check(got <= bare + (1.4 if ground.kind_drawn(c) == GroundBlend.SAND else 0.02) and got > bare - (1.37 if g.is_ocean(c) else 1.2), "%s: the ground is at %.2f, the land at %.2f" % [c, got, bare])
				if ground.kind_drawn(c) == GroundBlend.WATER:
					wet += 1
				if Water3D.surf() and range(25).all(func(i: int) -> bool: return ground.kind_drawn(c + Vector2i(i % 5 - 2, i / 5 - 2)) in [GroundBlend.SAND, GroundBlend.WATER]) and absf(g.continent.coast_sdf(c.x, c.y)) < 6.0:
					slope = maxf(slope, absf(ground.height_at(place + Vector2(1, 0)) / high - got))  # (a beach goes down to the sea in one easy slope)
				_check(absf(ground.height_at(place + Vector2(1, 0)) / high - got) < 2.4, "a cliff at %s" % c)
		_check(slope < 0.45, "round %s: a step of %.2f levels on a beach" % [at, slope])
		print("    steepest beach round %s: %.2f levels a cell" % [at, slope])
		_check(top > 1.0 if at.x == 56 else wet > 100, "round %s: top %.2f, %d cells of water" % [at, top, wet])
	ground.free()
	world.free()
	g.hills = had
	g._base_cache = base
	Iso3D.origin = origin


func swamp() -> void:
	var g := WorldCache.shared(SEED, runner.get("_world_cfg"))
	var world := WorldMap.new()
	world.draws = false
	world.setup(g, runner.get("_world_cfg"))
	(runner.get("root") as Node).add_child(world)
	var view := World3DView.new()
	view.world = world
	view.grid = LightGrid.new()
	var layer := SwampLayer.new()
	layer.setup(view)
	(runner.get("root") as Node).add_child(layer)
	var seen := {}
	for at: Vector2i in [Vector2i(182, 306), Vector2i(251, 280)]:
		world.update_around(at)
		for y in range(-1, 2):
			for x in range(-1, 2):
				var chunk := world.cell_to_chunk(at) + Vector2i(x, y)
				var steps := 0
				while not layer.load_chunk(chunk):
					steps += 1
				_check(steps < 8, "chunk %s took %d steps" % [chunk, steps])
				if layer._nodes.has(chunk):
					for n: Node in layer._nodes[chunk].node.get_children():
						seen[String(n.name).rstrip("0123456789@")] = true
	seen.merge(layer._small.names())
	var middle := ScreenSieve.on_screen(Vector3(182, 0, 306))
	layer._small.show_in(Rect2(middle - Vector2(8.5, 15.5), Vector2(17.0, 31.0)))
	var drawn := 0
	for n: MultiMeshInstance3D in layer._small._drawn.values():
		drawn += n.multimesh.visible_instance_count
	layer._small.show_in(Rect2(middle - Vector2(500, 500), Vector2(1000, 1000)))
	var all := 0
	for n: MultiMeshInstance3D in layer._small._drawn.values():
		all += n.multimesh.visible_instance_count
	_check(drawn > 30 and drawn < all * 0.7, "%d small things in the picture of %d" % [drawn, all])
	# No cap grows through another.
	var caps: Array = []
	var job := {"sets": {}, "lamps": [], "decks": []}
	for y in range(276, 336):
		for x in range(152, 212):
			if g.biome_at(Vector2i(x, y)) == WorldGenerator.Biome.SWAMP and world.view_tile(Vector2i(x, y)) == WorldGenerator.Tile.TREE:
				layer._cell(Vector2i(x, y), Vector2(x, y), job)
	for what: Array in job.sets:
		if what[0] == "tree":
			for t: Transform3D in job.sets[what]:
				if t.basis.x.length() > 2.0:
					caps.append([t.origin, t.basis.x.length()])
	var through := 0
	for i in caps.size():
		for j in i:
			var a: Array = caps[i]
			var b: Array = caps[j]
			var flat := Vector2(a[0].x - b[0].x, a[0].z - b[0].z).length()
			var level: bool = a[0].y + a[1] * 0.6 < b[0].y + b[1] and b[0].y + b[1] * 0.6 < a[0].y + a[1]
			through += int(level and flat < (a[1] + b[1]) * 0.35)
	print("    %d big mushrooms, %d pairs that touch" % [caps.size(), through])
	_check(caps.size() > 25 and through == 0, "%d of %d big mushrooms grow through each other" % [through, caps.size()])
	for what: String in ["tree", "dead", "air", "board", "lantern"]:
		_check(seen.has(what), "no %s in the swamp: %s" % [what, seen.keys()])
	_check(view.grid._lamps.size() > 10, "only %d lights" % view.grid._lamps.size())
	_check(not layer._decks.is_empty() and layer.deck_at(Vector2i(251, 280)) > -1.0, "the path over the water has no boards")
	for chunk: Vector2i in layer._nodes.keys():
		layer.free_chunk(chunk)
	_check(layer._small._chunks.is_empty(), "plants stayed behind")
	_check(view.grid._lamps.is_empty() and layer._decks.is_empty(), "lights or boards stayed behind")
	_check(layer.swampy(Vector2i(182, 306)) > 0.8 and layer.swampy(g.town.spawn_cell) == 0.0, "it does not know where the swamp is")
	var clock := SkyClock.new()
	var noon := SwampLayer.dim(clock.at(12.0), 1.0)
	_check((noon.sun as Vector3).length() < 0.4 and noon.lamps == 1.0, "noon in the swamp is bright")
	_check(SwampLayer.dim(clock.at(12.0), 0.0) == clock.at(12.0), "the light changes far from swamps")
	layer.free()
	view.rig.free()  # (never in the tree)
	view.grid.free()
	view.free()
	world.free()
