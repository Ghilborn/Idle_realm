extends RefCounted
## World rebuild, S2-06: what the running game tells the light grid (LampKeeper). Run from tests/run_tests.gd (cases() lists the tests).

const SEED := 7

var runner: Object
var world: WorldMap
var hero: Hero
var view: World3DView
var _origin := Vector2i.ZERO


func _init(the_runner: Object) -> void:
	runner = the_runner


func cases() -> Array:
	return [
		["world3d: walls of the town and the land stop light", town_walls],
		["world3d: underground all but the floor stops light", dungeon_walls],
		["world3d: the hero's torch moves the light with him", torch],
		["world3d: the grid rests by day and takes 32 lamps", many_lamps],
		["world3d: the lamplighter's round", lamplighter],
	]


## Street lamps go on one after the other within ten minutes at dusk; after midnight one weak lamp in three stays, every strong one.
func lamplighter() -> void:
	var clock := SkyClock.new()
	var from := INF
	var to := 0.0
	var h := 16.5
	while h < 18.0:
		var lit := 0
		for x in range(0, 65, 8):
			lit += int(LampKeeper.tended(Vector2(x, 0), float(clock.at(h).lamps), h, false) > 0.5)
		if lit > 0:
			from = minf(from, h)
		if lit < 9:
			to = maxf(to, h)
		h += 1.0 / 60.0
	_check(from > 16.6 and to > from + 0.05 and to - from < 0.25, "the lamps go on from %.2f to %.2f" % [from, to])
	var late := 0
	for x in 30:
		for y in 30:
			var c := Vector2i(x - 15, y - 15)
			late += int(LampKeeper.tended(Vector2(c), float(clock.at(2.0).lamps), 2.0, LampKeeper.is_sparse(c, true)) > 0.5)
			_check(LampKeeper.tended(Vector2(c), float(clock.at(2.0).lamps), 2.0, LampKeeper.is_sparse(c, false)) > 0.5, "a strong lamp is out at two")
	_check(late == 300, "%d of 900 lamps burn at two" % late)


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func _open(at: Callable) -> void:
	var g := WorldCache.shared(SEED, runner.get("_world_cfg"))
	world = WorldMap.new()
	world.draws = false
	var cfg: Dictionary = (runner.get("_world_cfg") as Dictionary).duplicate()
	cfg["load_radius_chunks"] = 1
	world.setup(g, cfg)
	(runner.get("root") as Node).add_child(world)
	hero = Hero.new()
	world.add_child(hero)
	hero.setup(world, at.call(g), (runner.get("_hero_cfg") as Dictionary).duplicate(true), 5, Personality.from_ids([]))
	hero.make_lights()
	var cam := Camera2D.new()
	hero.add_child(cam)
	_origin = Iso3D.origin
	view = World3DView.new()
	view.setup(world, hero, cam)
	view.grid._make_views()  # (the runner has nothing in the tree)
	world.on_hero_moved(hero.cell, hero.reveal_radius())
	var pois := PoiManager.new()
	view.add_child(pois)
	pois.setup(world, hero)
	view.listen(pois)
	var city := SettlementStreamer.new()
	view.add_child(city)
	city.setup(world, g.town)
	view.listen(city)
	city.flush()
	for i in 400:
		view.work(100000)
	_hour(22.0)


func _shut() -> void:
	world.view_3d = null
	view.free()
	world.free()
	Iso3D.origin = _origin
	Lighting.night = 0.0
	Grey3D.drop_material()


func _hour(h: float) -> void:
	view.clock.apply(view.clock.at(h))
	Lighting.night = 1.0 if h > 20.0 or h < 5.0 else 0.0


func _keeper() -> LampKeeper:
	return view.get_node("LampKeeper")


func _step() -> void:
	_keeper().step(0.1)
	var at := view.place_of(hero)
	view.grid._wait = 0.1
	view.grid.step(0.1, Vector2(at.x, at.z))


## The wall map round the hero against what each cell is. -> how many walls were seen
func _compare(what: Callable) -> int:
	_step()
	var seen := 0
	for y in range(-11, 12):
		for x in range(-11, 12):
			var c := hero.cell + Vector2i(x, y)
			var p := Iso3D.at(c)
			var want: Variant = what.call(c)
			if want == null:
				continue
			seen += int(bool(want))
			_check(view.grid.wall_at(Vector2(p.x, p.z)) == bool(want), "cell %s (tile %d): %s on the wall map" % [c, world.view_tile(c), "open" if want else "a wall"])
	return seen


func town_walls() -> void:
	_open(func(g: WorldGenerator) -> Vector2i:
		for w: Dictionary in g.town.wall_pieces:  # in the street beside a wall
			for d: Vector2i in [Vector2i(0, 3), Vector2i(3, 0), Vector2i(0, -3), Vector2i(-3, 0)]:
				if g.is_walkable((w.rect as Rect2i).position + d):
					return (w.rect as Rect2i).position + d
		return g.town.spawn_cell)
	var pieces: Array = world.generator.town.wall_pieces
	var walls := _compare(func(c: Vector2i) -> Variant:
		if pieces.any(func(w: Dictionary) -> bool: return (w.rect as Rect2i).has_point(c)):
			return not world.generator.is_walkable(c)
		match world.view_tile(c):
			WorldGenerator.Tile.WALL, WorldGenerator.Tile.OUTCROP, WorldGenerator.Tile.TREE:
				return true
			WorldGenerator.Tile.ROAD, WorldGenerator.Tile.GRASS:
				return false
		return null)
	_check(walls > 5, "only %d walls near the city wall" % walls)
	var t := Time.get_ticks_usec()
	for i in 20:
		_keeper().step(0.016)
	var each := (Time.get_ticks_usec() - t) / 20.0
	t = Time.get_ticks_usec()
	for i in 20:
		view.grid._draw_walls(LightGrid.AREA / view.grid.texels)
	print("    a frame of the lamps %.3f ms, the wall map (every 2 cells walked) %.2f ms" % [each / 1000.0, (Time.get_ticks_usec() - t) / 20000.0])
	_shut()


func dungeon_walls() -> void:
	_open(func(g: WorldGenerator) -> Vector2i:
		for y in range(-4, 5):
			for x in range(-4, 5):
				var d := g.dungeons.dungeon_of(Vector2i(x, y))
				if not d.is_empty() and Dungeons.uses_mine_layout(String(d.get("type", ""))):
					return g.dungeons.start_cell(Vector2i(x, y), 1)
		return g.town.spawn_cell)
	_check(Dungeons.is_dungeon(hero.cell), "no mine in this world")
	var walls := _compare(func(c: Vector2i) -> Variant: return not world.generator.is_walkable(c) if world.view_tile(c) != WorldGenerator.Tile.FLOOR else false)
	_check(walls > 50, "only %d walls round the hero underground" % walls)
	var cave: Cave3D  # (it hangs the torches of a mine and lights them)
	for l in view.layers:
		if l is Cave3D:
			cave = l
	var t0 := Time.get_ticks_msec()
	while not cave._jobs.is_empty() and Time.get_ticks_msec() - t0 < 30000:  # (its rock is made on other threads)
		OS.delay_msec(5)
		cave.step(0.0)
	var lamps := 0
	for key: Variant in cave._fires._places:
		lamps += (cave._fires._places[key].lamps as Array).size()
	_check(lamps > 0, "no torch lights the mine")
	_check(view.grid.lamps().size() >= lamps, "only %d of the mine's %d lamps shine" % [view.grid.lamps().size(), lamps])
	_shut()


func torch() -> void:
	_open(func(g: WorldGenerator) -> Vector2i: return g.town.spawn_cell)
	for g: Variant in Lighting._lights:  # (a light of an earlier test may be freed already)
		if is_instance_valid(g):
			(g as LightGlow).base_energy = 0.0
	_step()
	var before := view.grid.lamps().size()
	hero._torch_light.base_energy = 1.0
	_step()
	_check(view.grid.lamps().size() == before + 1, "a torch lit is %d lamps more" % (view.grid.lamps().size() - before))
	for i in 5:
		hero.position += Vector2(40, 20)
		_step()
		var at := view.place_of(hero)
		_check(view.grid.lamps().any(func(l: Dictionary) -> bool: return (l.at as Vector2).distance_to(Vector2(at.x, at.z)) < 0.01), "the light stays behind")
	# The origin moves (S2-03): the flames that stay and the walls go with it.
	var was := _seen_from_hero()
	view.move_origin(Iso3D.origin + Vector2i(768, -768))
	_step()
	var now := _seen_from_hero()
	_check(now.size() == was.size(), "%d lamps and walls, %d after the origin moved" % [was.size(), now.size()])
	var off := 0.0
	for i in mini(was.size(), now.size()):
		off = maxf(off, (was[i] as Vector2).distance_to(now[i]))
	_check(off < 0.01, "lamps or walls %.2f units off after the origin moved" % off)
	hero.visible = false
	_step()
	var by_him := func() -> bool: return view.grid.lamps().any(func(l: Dictionary) -> bool: return (l.at as Vector2).distance_to(Vector2(view.place_of(hero).x, view.place_of(hero).z)) < 0.01)
	_check(not by_him.call(), "a torch that is not seen still shines")
	hero.visible = true
	_hour(12.0)
	_step()
	_check(not by_him.call(), "the torch shines at noon")
	_shut()


## Lamps and walls as they lie from the hero, each kind in its own order.
func _seen_from_hero() -> Array:
	var p := Vector2(view.place_of(hero).x, view.place_of(hero).z)
	var out: Array = view.grid.lamps().map(func(l: Dictionary) -> Vector2: return (l.at as Vector2) - p)
	for rects: Array in view.grid._walls.values():
		out.append_array(rects.map(func(r: Rect2) -> Vector2: return r.position - p))
	return out


func many_lamps() -> void:
	_open(func(g: WorldGenerator) -> Vector2i: return g.town.spawn_cell)
	var at := view.place_of(hero)
	var mine: Array[int] = []
	for i in 60:
		mine.append(view.grid.add(Vector2(at.x + i % 8 - 4, at.z + i / 8 - 4), Color(1.0, 0.7, 0.4) * (0.5 + i * 0.02), 4.0))
	for i in 20:
		_step()
	var place: Array = view.grid._mats[0].get_shader_parameter("lamp")
	_check(place.size() == LightGrid.MOST and int(view.grid._mats[0].get_shader_parameter("count")) <= LightGrid.MOST, "%d lamps for the shader" % place.size())
	_check(not view.grid._calm, "sixty lamps, and the grid rests")
	for n in mine:
		view.grid.remove(n)
	_hour(12.0)
	_step()
	_step()
	_check(view.grid._calm, "noon without a lamp, and the grid is drawn at full rate")
	_check(view.grid._wait > 3.5 / view.grid.rate, "the grid does not wait longer when it rests")
	_shut()
