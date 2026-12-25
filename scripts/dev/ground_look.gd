extends Node3D
## Pictures and measurements of the ground (Ground3D, stages/stage_2.md S2-04), on the game's own world, beside the game.
##   godot --path . --resolution 1080x1620 res://scenes/ground_look.tscn -- --shot=/tmp/ground --views=street,meadow,desert,shore,swamp
##       [--looks=day,night,blocky] [--zoom=1.0,1.4,0.7] [--at=x,y] [--seed=7] [--rain=0.0] [--things=0] [--grass=3] [--origin=300,-170]
## Views: street, square, village, meadow, desert, shore, swamp, heights: places of the world; kinds: every kind beside its neighbours;
## house: the finished tavern on its street. --walk=200: the hero's walk of that many cells, with what the ground costs a frame.

const LOOKS := {"day": [12.0, 0.0], "morning": [8.0, 0.0], "golden": [18.4, 0.0], "night": [22.0, 0.0], "blocky": [12.0, 0.0625],
	"fine": [12.0, 0.03], "coarse": [12.0, 0.125], "blocky_night": [22.0, 0.0625]}
const Stand := preload("res://tools/world3d/kit/stand.gd")
const TREES := ["tr_oak_a", "tr_oak_b", "tr_linden_a", "tr_linden_b", "tr_birch_a", "tr_birch_b"]
const REACH := 26  # cells round the middle that get houses and trees

var args := {}
var clock := SkyClock.new()
var grid := LightGrid.new()
var cam := Camera3D.new()
var ground: Ground3D
var gen: WorldGenerator
var world: WorldMap
var things: Node3D
var lamps: Array[int] = []
var middle := Vector2.ZERO  # cells


func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		var kv := a.trim_prefix("--").split("=", true, 1)
		args[kv[0]] = kv[1] if kv.size() > 1 else "1"
	var we := WorldEnvironment.new()
	we.environment = SkyClock.film()
	add_child(we)
	clock.environment = we.environment
	clock.sun = SkyClock.make_sun()
	clock.live_sun = true
	add_child(clock.sun)
	add_child(grid)
	add_child(cam)
	Quality3D.apply(int(args.get("quality", "5")), get_viewport(), clock, grid)
	if args.has("walk"):
		await _walk(int(args.walk))
	else:
		for view: String in String(args.get("views", "street")).split(","):
			await _view(view)
	get_tree().quit()


func _view(view: String) -> void:
	_clear()
	match view:
		"kinds":
			_kinds()
		"tile":
			_tile()
		"house":
			_tavern()
		"heights":
			_heights()
		_:
			_world()
			var at := _find(view)
			if args.has("at"):
				var q := String(args.at).split(",")
				at = Vector2i(int(q[0]), int(q[1]))
			if at == Vector2i(1 << 30, 0):
				print("NO PLACE for ", view)
				return
			middle = Vector2(at) + Vector2(0.5, 0.5)
			Iso3D.origin = at
			if args.has("origin"):  # (the same place drawn from another origin must give the same picture)
				var o := String(args.origin).split(",")
				Iso3D.origin += Vector2i(int(o[0]), int(o[1]))
			world.update_around(at)
			ground = Ground3D.new()
			add_child(ground)
			ground.setup_world(world)
			if args.has("grass"):  # the same length everywhere (1 lawn, 2 meadow, 3 tall): the dearest view there can be
				var length := int(args.grass)
				ground.length_at = func(_c: Vector2i) -> int: return length
			var t0 := Time.get_ticks_usec()
			var many := ground._todo.size()
			ground.work(middle, 0)
			print("PLACE %s %s %s: %d chunks in %.1f ms" % [view, at, WorldGenerator.BIOME_KEYS[gen.biome_at(at)], many, (Time.get_ticks_usec() - t0) / 1000.0])
			if args.get("things", "1") != "0":
				_things()
	print("GRASS %s: %s tufts and triangles" % [view, ground.grass.count()])
	ground.material.set_shader_parameter("rain", float(args.get("rain", "0")))
	for look: String in String(args.get("looks", "day")).split(","):
		for zoom: String in String(args.get("zoom", "1.0")).split(","):
			await _picture(view, look, float(zoom))


func _clear() -> void:
	for n: Node in [ground, things]:
		if n != null:
			n.free()
	ground = null
	things = Node3D.new()
	add_child(things)
	for l in lamps:
		grid.remove(l)
	lamps.clear()
	grid.clear_walls(self)


func _world() -> void:
	if world != null:
		return
	gen = WorldGenerator.new(int(args.get("seed", "7")), GameData.load_json("res://data/world_gen.json"))
	world = WorldMap.new()
	world.draws = false
	world.setup(gen, GameData.load_json("res://data/world_gen.json"))
	world.visible = false
	add_child(world)


func _picture(view: String, look: String, zoom: float) -> void:
	var high := 1280.0 / (ArtScale.zoom(0.7143) * zoom)
	if view == "tile":  # a cell is 128 px wide at zoom 1, as on the old sheet
		high = get_viewport().get_visible_rect().size.y * 0.5 / zoom
	var l: Array = LOOKS[look]
	RenderingServer.global_shader_parameter_set("w3_voxel", l[1])
	clock.apply(clock.at(l[0]))
	grid.strength = 0.3 + 0.7 * float(clock.now.lamps) if l[0] > 18.0 else 0.0
	var here := Vector2(middle) - Vector2(Iso3D.origin)
	Iso3D.aim(cam, Vector3(here.x, ground.height_at(middle), here.y), high)
	cam.current = true
	for i in 12:
		grid.step(0.1, here)
		await get_tree().process_frame
	await RenderingServer.frame_post_draw
	var path := "%s_%s_%s%s.png" % [args.get("shot", "/tmp/ground"), view, look, "" if zoom == 1.0 else "_%.1f" % zoom]
	get_viewport().get_texture().get_image().save_png(path)
	print("SHOT ", path)
	if args.has("cost"):  # what the grass adds to the picture
		var vp := get_viewport().get_viewport_rid()
		RenderingServer.viewport_set_measure_render_time(vp, true)
		for on: bool in [true, false]:
			ground.grass.visible = on
			for i in 8:
				await get_tree().process_frame
			print("COST grass %s: %d triangles, %d draw calls" % [on, RenderingServer.viewport_get_render_info(vp, RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE, RenderingServer.VIEWPORT_RENDER_INFO_PRIMITIVES_IN_FRAME), RenderingServer.viewport_get_render_info(vp, RenderingServer.VIEWPORT_RENDER_INFO_TYPE_VISIBLE, RenderingServer.VIEWPORT_RENDER_INFO_DRAW_CALLS_IN_FRAME)])
		ground.grass.visible = true


# --- Places ----------------------------------------------------------------------------------------------------------

func _find(view: String) -> Vector2i:
	var home := gen.town.spawn_cell
	match view:
		"street":
			return _near(home, 1, func(c: Vector2i) -> bool: return gen.town.is_kerbed_main(c) and _wide(c, 2, func(k: Vector2i) -> bool: return gen.town.building_at(k).is_empty()) and _built_round(c))
		"square":
			return _near(home, 1, func(c: Vector2i) -> bool: return gen.town.kind_at(c) == SettlementTown.Kind.PLAZA and gen.town.district_type_at(c) == "market")
		"village":
			for p: Dictionary in gen.pois.pois_in_rect(Rect2i(home - Vector2i.ONE * 1200, Vector2i.ONE * 2400)):
				if p.type in ["village", "town"] and p.get("town") != null:
					return (p.town as SettlementTown).spawn_cell
		"meadow":
			return _near(home, 3, func(c: Vector2i) -> bool: return gen.tile_at(c) == WorldGenerator.Tile.ROAD and TerrainArt.town_at(gen, c) == null and gen.pois.poi_at(c).is_empty() and gen.roads.kind_at(c) == Roads.KIND_PATH and gen.biome_at(c) == WorldGenerator.Biome.MEADOW)
		"trade":
			return _near(home, 3, func(c: Vector2i) -> bool: return gen.tile_at(c) == WorldGenerator.Tile.ROAD and TerrainArt.town_at(gen, c) == null and gen.roads.kind_at(c) >= Roads.KIND_ROAD and gen.biome_at(c) == WorldGenerator.Biome.MEADOW)
		"shore":
			return _near(home, 5, func(c: Vector2i) -> bool: return gen.tile_at(c) == WorldGenerator.Tile.SAND and TerrainArt.town_at(gen, c) == null and gen.biome_at(c) == WorldGenerator.Biome.MEADOW and gen.tile_at(c + Vector2i(4, 4)) == WorldGenerator.Tile.WATER and gen.tile_at(c - Vector2i(4, 4)) == WorldGenerator.Tile.GRASS)
		"desert", "swamp":
			var want := WorldGenerator.Biome.DESERT if view == "desert" else WorldGenerator.Biome.SWAMP
			return _near(home, 9, func(c: Vector2i) -> bool: return gen.biome_at(c) == want and gen.biome_at(c + Vector2i(5, -5)) == WorldGenerator.Biome.MEADOW and gen.tile_at(c) != WorldGenerator.Tile.WATER)
	return Vector2i(1 << 30, 0)


## Are the houses round a place in styles that have pieces, and at least four of them?
func _built_round(c: Vector2i) -> bool:
	var many := 0
	for b: Dictionary in gen.town.buildings:
		if Rect2i(c - Vector2i(11, 11), Vector2i(26, 26)).intersects(b.rect):
			if not String(BuildingKit.look(b).get("k4", "")) in ["timber", "fieldstone"]:
				return false
			many += 1
	return many >= 4


func _wide(c: Vector2i, r: int, fits: Callable) -> bool:
	for y in range(-r, r + 1, 2):
		for x in range(-r, r + 1, 2):
			if not fits.call(c + Vector2i(x, y)):
				return false
	return true


## The nearest cell that fits, looked for in rings with a step.
func _near(from: Vector2i, every: int, fits: Callable) -> Vector2i:
	for r in range(0, 260):
		for i in range(-r, r + 1):
			for c: Vector2i in [Vector2i(i, -r), Vector2i(i, r), Vector2i(-r, i), Vector2i(r, i)]:
				if fits.call(from + c * every):
					return from + c * every
	return Vector2i(1 << 30, 0)


# --- What stands there, for the pictures only --------------------------------------------------------------------------

func _things() -> void:
	var c0 := Vector2i(middle)
	var near := Rect2i(c0 - Vector2i.ONE * REACH, Vector2i.ONE * REACH * 2)
	var pieces := Pieces3D.new()
	things.add_child(pieces)
	var town := TerrainArt.town_at(gen, c0)
	var kit: Dictionary = GameData.load_json("res://data/world3d/kit.json")
	var walls: Array[Rect2] = []
	if town != null:
		for b: Dictionary in town.buildings:
			var r: Rect2i = b.rect
			if near.intersects(r) and bool(b.get("placeholder", false)) and not bool(b.get("plot", false)):
				_house(kit, b)
				for q: Rect2i in BuildingShape.parts_of(b):
					walls.append(Rect2(Vector2(q.position - Iso3D.origin) + Vector2(0.15, 0.15), Vector2(q.size) - Vector2(0.3, 0.3)))
	for y in range(near.position.y, near.end.y):
		for x in range(near.position.x, near.end.x):
			var c := Vector2i(x, y)
			if gen.tile_at(c) == WorldGenerator.Tile.TREE and gen.cell_random(c, 41) < 0.6 and gen.biome_at(c) != WorldGenerator.Biome.DESERT:
				var at := Iso3D.at(c)
				pieces.put(TREES[int(gen.cell_random(c, 42) * TREES.size()) % TREES.size()], at + Vector3(gen.cell_random(c, 43) - 0.5, ground.height_at(Vector2(c)), gen.cell_random(c, 44) - 0.5) * 0.6, gen.cell_random(c, 45) * 360.0)
			elif town == null and gen.tile_at(c) == WorldGenerator.Tile.ROAD and posmod(x + y, 12) == 0 and posmod(x, 3) == 0 and near.grow(-14).has_point(c):
				_lamp(Vector2(c - Iso3D.origin) + Vector2(0.5, 0.5), 1.2, 8.0)
	if town != null:
		for p: Dictionary in town.props:  # the lamps of its streets
			if near.has_point(p.cell) and String(p.kind).contains("lamp"):
				_lamp(Vector2(p.cell - Iso3D.origin) + Vector2(0.5, 0.5), 1.5, 7.0)
	pieces.build()
	grid.set_walls(self, walls)


## A house of the kit, put together as sheet.gd does it (KitHouse builds them in the game: S2-27).
func _house(kit: Dictionary, b: Dictionary) -> void:
	var look := BuildingKit.look(b)
	if not String(look.get("k4", "")) in ["timber", "fieldstone"]:
		_box(b)
		return
	var view: Array = []
	for p: Dictionary in BuildingKit.assemble(b):
		if Stand.find(kit, p.sheet, p.id).is_empty():
			_box(b)
			return
		var one := {"id": p.id, "sheet": p.sheet, "u": p.u, "v": p.v, "z": p.z, "role": p.role}
		if p.get("dir") is Vector2i:
			one["dir"] = [p.dir.x, p.dir.y]
		view.append(one)
	var corner := Vector2(Iso3D.origin)
	var dice := hash([7, b.get("sid", 0)])
	var list := Stand.spots(kit, view, corner, dice)
	var mi := MeshInstance3D.new()
	mi.mesh = Stand.melt(kit, list, Stand.lie(view, corner, dice))
	mi.material_override = _plain()
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
	things.add_child(mi)
	mi.set_instance_shader_parameter("fire_b", KitHouse._mean_one(KitHouse.CANDLE) * (1.0 if String(args.get("looks", "day")).contains("night") else 0.2))
	for q in list:
		var here := Vector2(q.at.origin.x, q.at.origin.z) + Vector2(q.at.basis.z.x, q.at.basis.z.z) * 0.8
		if String(q.id).begins_with("wall_door"):
			_lamp(here, 1.6, 6.0)
		elif String(q.id).begins_with("wall_window") and lamps.size() < 28 and q.at.origin.y < 1.0:
			_lamp(here, 0.6, 2.6)


## The styles that have no pieces yet: a plastered block of the right size.
func _box(b: Dictionary) -> void:
	for q: Rect2i in BuildingShape.parts_of(b):
		var box := BoxMesh.new()
		box.size = Vector3(q.size.x - 0.2, 2.4, q.size.y - 0.2)
		var a := box.surface_get_arrays(0)
		var c := PackedColorArray()
		c.resize((a[Mesh.ARRAY_VERTEX] as PackedVector3Array).size())
		c.fill(Color(0.5, 0.48, 0.45, 0.5 / 64.0))
		a[Mesh.ARRAY_COLOR] = c
		var m := ArrayMesh.new()
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
		var mi := MeshInstance3D.new()
		mi.mesh = m
		mi.material_override = _plain()
		mi.position = Vector3(q.position.x - Iso3D.origin.x + q.size.x * 0.5, 1.2, q.position.y - Iso3D.origin.y + q.size.y * 0.5)
		things.add_child(mi)


func _plain() -> ShaderMaterial:
	var m := SetLibrary.set_material()
	m.set_shader_parameter("stored", false)
	return m


func _lamp(at: Vector2, power: float, reach: float) -> void:
	lamps.append(grid.add(at, KitHouse.CANDLE.srgb_to_linear() * power, reach, 1.0))


## One kind of ground (--kind=1) alone on 8 x 8 cells, with a lamp beside it at night: to be held against the tile of the 2D game.
func _tile() -> void:
	Iso3D.origin = Vector2i.ZERO
	middle = Vector2(4, 4)
	ground = Ground3D.new()
	add_child(ground)
	var kind := int(args.get("kind", "1"))
	ground.length_at = func(c: Vector2i) -> int: return Grass3D.TALL if (c - Vector2i(7, 1)).length() < 2.3 else (Grass3D.MEADOW if c.x > 3 else Grass3D.LAWN)
	ground.setup_made(Rect2i(-1, -1, 3, 3), func(c: Vector2i) -> int: return kind if Rect2i(0, 0, 8, 8).has_point(c) or args.has("full") else int(args.get("beside", "9")))
	ground.work(middle, 0)
	_lamp(Vector2(3.2, 3.2), 1.6, 8.0)


## Every kind of ground in a patch of its own, eight in a row, grass and earth in between.
func _kinds() -> void:
	Iso3D.origin = Vector2i.ZERO
	middle = Vector2(12, 9)
	ground = Ground3D.new()
	add_child(ground)
	ground.setup_made(Rect2i(-2, -2, 5, 5), func(c: Vector2i) -> int:
		var k := floori(c.x / 4.0) + 6 * floori(c.y / 4.5)
		return k if c.x >= 0 and c.x < 24 and c.y >= 0 and k < 23 else GroundBlend.GRASS)
	ground.work(middle, 0)
	_lamp(Vector2(6, 6), 1.6, 8.0)
	_lamp(Vector2(18, 12), 1.6, 8.0)


## The game's own test hill: a terrace with a ramp and a plateau on it with stairs.
func _heights() -> void:
	Iso3D.origin = Vector2i.ZERO
	var hill := HeightPatch.demo(Vector2i.ZERO)
	middle = Vector2(8, 8)
	ground = Ground3D.new()
	add_child(ground)
	ground.setup_made(Rect2i(-2, -2, 5, 5), func(c: Vector2i) -> int:
		return GroundBlend.ROAD if hill.ramp.has(c) or c == hill.ramp_low else (Ground3D.STONE_FLOOR if hill.stairs.has(c) else GroundBlend.GRASS),
		Callable(), (hill.patch as HeightPatch).relief_at)
	ground.work(middle, 0)


## The finished tavern on a street of flagstones, a lane of earth beside it.
func _tavern() -> void:
	Iso3D.origin = Vector2i(100, 100)
	var set_ := SetNode.new()
	set_.clock = clock
	set_.setup("tavern_hearth", "S", Vector2i(100, 100), 7)
	things.add_child(set_)
	set_.join(grid)
	var s: Vector2i = set_.size
	var rows: Array = SetLibrary.info("tavern_hearth").solid if SetLibrary.info("tavern_hearth").has("solid") else []
	var inside := func(c: Vector2i) -> bool:
		var q := c - Vector2i(100, 100)
		if q.x < 0 or q.y < 0 or q.x >= s.x or q.y >= s.y:
			return false
		return rows.is_empty() or (q.y < rows.size() and q.x < String(rows[q.y]).length() and String(rows[q.y])[q.x] != " ")
	middle = Vector2(100, 100) + Vector2(s.x * 0.62, s.y + 1.0)
	ground = Ground3D.new()
	ground.low = -0.1
	add_child(ground)
	ground.setup_made(Rect2i(4, 4, 6, 6), func(c: Vector2i) -> int:
		var q := c - Vector2i(100, 100)
		if inside.call(c):
			return Ground3D.YARD
		if q.y >= s.y + 2 and q.y < s.y + 6:
			return Ground3D.MAIN_STREET
		if q.x >= s.x + 2 and q.x < s.x + 5 and q.y < s.y + 2:
			return GroundBlend.ROAD
		return GroundBlend.GRASS, func(c: Vector2i) -> float: return 1.0 if inside.call(c) else 0.0)
	ground.work(middle, 0)


# --- The walk --------------------------------------------------------------------------------------------------------

## The hero walks `cells` cells along a slant line; the map loads as in the game. Prints what the ground takes a frame, and stops at a
## place on the screen that has no ground.
func _walk(cells: int) -> void:
	_world()
	things = Node3D.new()
	add_child(things)
	var from := gen.town.spawn_cell
	middle = Vector2(from)
	Iso3D.origin = from
	world.update_around(from)
	ground = Ground3D.new()
	add_child(ground)
	ground.setup_world(world)
	ground.work(middle, 0)
	var took: Array[int] = []
	var holes := 0
	var sent := 0
	var frames := cells * 15  # (4 cells a second at 60 frames)
	var cell := from
	for i in frames:
		middle = Vector2(from) + Vector2(1.0, 0.35).normalized() * cells * float(i) / frames
		if Vector2i(middle) != cell:
			cell = Vector2i(middle)
			world.update_around(cell)
		world._process(1.0 / 60.0)
		ground.work(middle)
		took.append(ground.spent_usec)
		sent = maxi(sent, ground.sent_usec)
		if ground.spent_usec > 3000:
			print("slow at step %d: %d us, sending %d" % [i, ground.spent_usec, ground.sent_usec])
		if not ground.ready_round(middle, 22.0):
			holes += 1
		if i % 60 == 0:
			await get_tree().process_frame
	took.sort()
	var sum := 0
	for t in took:
		sum += t
	print("WALK %s: %d cells, %d frames, ground %.3f ms a frame, 99%% %.3f ms, longest %.3f ms, frames with ground missing within 22 cells: %d, longest sending %.3f ms" % [
		"OK" if holes == 0 and took[int(took.size() * 0.99)] < 1000 else "FAIL", cells, frames, sum / 1000.0 / frames, took[int(took.size() * 0.99)] / 1000.0, took[-1] / 1000.0, holes, sent / 1000.0])
