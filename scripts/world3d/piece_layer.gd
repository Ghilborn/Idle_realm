class_name PieceLayer
extends WorldLayer3D
## Trees, bushes and the loose things of a street in the running game (docs/plans/world_rebuild, S2-37; GUIDE.md 5.3): what grows is drawn
## by Plants3D, each prop is a node of its own. data/world3d/things.json says which piece stands for what.
## What has no piece yet (walls, piers, props that are still to be made) keeps the plain blocks of Grey3D.

const LIST := "res://data/world3d/things.json"
const OF_DUNGEONS := ["tunnel_mouth", "decline", "timber", "wall_torch", "rails", "minecart", "stalagmite", "stairs_up", "stairs_down"]
const STREET := "res://data/world3d/pieces/street.json"
const SEEN := Vector3(0.6123724, 0.5, 0.6123724)  # towards the camera
const LIFT := 0.025  # the dark at a foot lies this high
const ARRAYS: Array[String] = ["library", "models_out", "models_big", "models_fine"]
const SUN_ON_BUSHES := 4  # from this quality step on a bush casts a shadow of its own
const FULL_WARES := 3  # from this step on each fruit on a stall is round
const SHUT_FROM := 19.5  # from then on the wares of the market are taken in, until
const OPEN_FROM_HOUR := 6.5
const SUN_ON_LOAD := 4  # and so do the wares on a stall
const HEDGE_ROOM := 0.95  # cells between the middle of a hedge and the next bush or flower bed
const ROWS := 4  # rows of cells in one go

var _plain := Grey3D.Things.new()
var _half := {}  # chunk -> [piece -> Array of Transform3D (places in the chunk), next row, FlowerBeds' work]
var _plants := Plants3D.new()
var _still := Still3D.new()
var _houses: SetLayer
var _to_fetch: Array[String] = []
var _to_seat := {}  # Node3D -> its place in cells: put up before the ground under it was there
var _to_plant := {}  # chunk -> true: planted before its ground was as it stays
var _again := {}  # chunk -> true: something changed there
var _stalls := {}  # Node3D -> [item, what it shows now]
var _to_choose := 0  # what is still to be chosen for the picture as it is now: 2 = the small things and the grass, 1 = the grass
var _chosen_at := Vector2.INF  # the middle of the picture the plants were chosen for
var _drawn_for := -1  # the quality step the flowers were planted for
var _look_again := 0.0  # seconds until the hero's stall is looked at again
var _corner := CornerLook.make()  # null: the town as the generator made it

static var _cfg := {}
static var _street := {}
static var _spot: ShaderMaterial
static var _shine: ShaderMaterial
static var _shine_street: Array[ShaderMaterial] = []  # of street lamps: those that burn all night, those that go out after midnight
static var _shine_open: ShaderMaterial  # round an open fire: no glass that glows in its middle
var _tracks := {}  # chunk -> its MeshInstance3D
var _crops := {}  # chunk -> what stands on its fields
var _sails := {}  # Node3D -> seconds for one turn
var _fires := {}  # flame of a brazier -> its number for FireLight
static var _flat: PlaneMesh
static var _card: QuadMesh
static var _skins := {}  # picture array -> material


static func cfg() -> Dictionary:
	if _cfg.is_empty():
		_cfg = JSON.parse_string(FileAccess.get_file_as_string(LIST))
		_street = JSON.parse_string(FileAccess.get_file_as_string(STREET))
	return _cfg


## Is this one of the things of streets, yards and camps (street.json)?
static func knows(id: String) -> bool:
	cfg()
	return _street.has(id)


func setup(the_view: World3DView) -> void:
	super(the_view)
	cfg()
	_spots()
	_plants.name = "Plants"
	add_child(_plants)
	_still.name = "Still"
	add_child(_still)
	for layer in view.layers:
		if layer is SetLayer:
			_houses = layer
	_plain.name = "Plain"
	_plain.setup(the_view)
	add_child(_plain)
	SetLibrary.ask(ARRAYS)
	if DesertCity.wanted():
		SetLibrary.ask(["models_desert", "models_desert2"] as Array[String])
	for id: String in _ids():
		ResourceLoader.load_threaded_request(Pieces3D.file_of(id))
		_to_fetch.append(id)


static func _ids() -> Dictionary:
	var out := {}
	for group: String in ["plants", "props"]:
		for list: Array in cfg()[group].values():
			for p: Array in list:
				out[String(p[0])] = true
	for about: Array in cfg().sails.values():
		out[String(about[0])] = true
	for row: Array in (cfg().beds.rows as Array) + [cfg().beds.lawn]:
		for p: Array in row:
			out[String(p[0])] = true
	if DesertCity.wanted():
		for list: Array in (DesertCity.cfg().plants as Dictionary).values():
			for p: Array in list:
				out[String(p[0])] = true
	for id: String in WoodLayer.aged_ones():
		out[id] = true
	if Hedges3D.on():
		for id: String in Hedges3D.STRAIGHT + [Hedges3D.CORNER, Hedges3D.END]:
			out[id] = true
	return out


## Takes one piece out of the loader's hands: the first chunks wait for all of them, so that no prop loads in the middle of a frame.
func _fetch() -> void:
	var id: String = _to_fetch.pop_back()
	ResourceLoader.load_threaded_get(Pieces3D.file_of(id))
	if id.begins_with("tr_") and Plants3D.is_tree(id):
		for level in [1, 2]:
			Plants3D.light_mesh(id, level)
	if _street.has(id):
		Pieces3D.mesh_of(id, 1)
		var stall := id.begins_with("st_market_") or id == "st_stall_c_full"
		FrontOnly.learn(Pieces3D.mesh_of(id), id.ends_with("_goods") or id.ends_with("_stores") or id in ["st_stall_c_full", "st_market_open", "st_market_wagon"], stall)  # (the others would lose their apples and loaves)
		skin(String(_street[id].array))
	if _to_fetch.is_empty():
		SetLibrary.hold(ARRAYS)


# --- what grows --------------------------------------------------------------------------------------------------------

func load_chunk(chunk: Vector2i) -> bool:
	if not _to_fetch.is_empty():
		_fetch()
		return false
	if not _half.has(chunk):
		_half[chunk] = [{}, 0, null]
	var job: Array = _half[chunk]
	var n := world.chunk_size
	if job[1] >= n:  # then the flowers along the kerbs
		if job[2] == null:
			job[2] = FlowerBeds.begin(view, chunk)
			return false
		if not FlowerBeds.go_on(view, job[2], job[0]):
			return false
		if job.size() < 4:
			job.append(WallGreen.houses(world.generator, Rect2i(chunk * n, Vector2i(n, n))) if WallGreen.wanted() else [])
		var at_walls: Array = job[3]
		for h: Array in at_walls:
			KitHouse.request(h[1])
		if not at_walls.all(func(h: Array) -> bool: return KitHouse.ready(h[1])):
			waiting = true
			return false
		if job.size() < 5:  # (what is left takes some milliseconds: a part a frame)
			job.append(0)
		job[4] += 1
		if job[4] == 1:
			_at_houses(chunk, job[0], at_walls)
			return false
		if job[4] == 2:
			if Hedges3D.on():
				_hedges(chunk, job[0])
			_to_plant.erase(chunk)
			if view != null and view.ground != null and not view.ground.is_settled(chunk * n) and (not job[0].is_empty() or String(world.generator.pois.poi_at(chunk * n + Vector2i(n, n) / 2).get("type", "")) == "village"):
				_to_plant[chunk] = true
			for list: Array in job[0].values():  # everything stands on the ground as it is drawn: beside a path that lies lower than the land does
				for i in list.size():
					var t: Transform3D = list[i]
					t.origin.y = _foot(Vector2(chunk * n) + Vector2(t.origin.x + 0.5, t.origin.z + 0.5))
					list[i] = t
			return false
		_half.erase(chunk)
		_again.erase(chunk)
		_plants.set_chunk(chunk, job[0], cfg().foot, LIFT)
		_mark(chunk)
		_soften(chunk, job[0])
		return true
	for y in range(job[1], mini(int(job[1]) + ROWS, n)):
		for x in n:
			_plant(chunk * n + Vector2i(x, y), Vector2(x, y), job[0])
	job[1] += ROWS
	return false


## What grows at the doors and up the walls of the houses, and none of the beds in the way of a street lamp.
func _at_houses(chunk: Vector2i, into: Dictionary, at_walls: Array) -> void:
	var n := world.chunk_size
	FlowerBeds.at_doors(world.generator, Rect2i(chunk * n, Vector2i(n, n)), into)
	for h: Array in at_walls:
		WallGreen.plant(world.generator, h[0], h[1], KitHouse.pieces_of(h[1]), Rect2i(chunk * n, Vector2i(n, n)), into)
	if view.lamps != null:
		for id: String in into:
			if id.contains("bed"):
				into[id] = (into[id] as Array).filter(func(t: Transform3D) -> bool: return not view.lamps.by_lamp(Vector2(chunk * n) + Vector2(t.origin.x + 0.5, t.origin.z + 0.5), float(cfg().street_lamps.bare)))


## Hedges, bushes and clumps of flowers throw shadows from the lamps, as long as they are high: the tallest of each cell is enough.
func _soften(chunk: Vector2i, into: Dictionary) -> void:
	if view == null or view.grid == null:
		return
	var trunks: Array[Vector2] = []
	var best := {}  # cell -> [its height, its place, half its width]
	for id: String in into:
		for t: Transform3D in into[id]:
			if Plants3D.is_tree(id):  # (its trunk; the crown is over the flames)
				trunks.append(Vector2(t.origin.x + 0.5, t.origin.z + 0.5))
				continue
			var half := 0.5 if id.contains("hedge") else clampf(float(cfg().foot.get(id, 1.0)) * t.basis.get_scale().x * 0.32, 0.2, 0.5)  # (a hedge has no gaps)
			var high := (LampKeeper.HEDGE if id.contains("hedge") else Plants3D.size_of(id).y) * t.basis.get_scale().y
			var at := Vector2(t.origin.x + 0.5, t.origin.z + 0.5)
			var c := Vector2i(at.floor())
			if not best.has(c) or float(best[c][0]) < high:
				best[c] = [high, at, half]
	var o := Vector2(chunk * world.chunk_size) - Vector2(Iso3D.origin)
	var out: Array[Rect2] = []
	var highs := PackedFloat32Array()
	for c: Vector2i in best:
		out.append(Rect2(o + best[c][1] - Vector2.ONE * float(best[c][2]), Vector2.ONE * float(best[c][2]) * 2.0))
		highs.append(best[c][0])
	for at in trunks:
		out.append(Rect2(o + at - Vector2.ONE * LampKeeper.TRUNK * 0.5, Vector2.ONE * LampKeeper.TRUNK))
		highs.append(LightGrid.TALLEST)
	view.grid.set_walls("plants %s" % chunk, out, highs)


## The hedge round a town goes to the plants; bushes and flowers make room for it.
func _hedges(chunk: Vector2i, into: Dictionary) -> void:
	var n := world.chunk_size
	var here := Rect2i(chunk * n, Vector2i(n, n))
	var town: SettlementTown = null
	for corner: Vector2i in [here.position, here.end - Vector2i.ONE, Vector2i(here.position.x, here.end.y - 1), Vector2i(here.end.x - 1, here.position.y)]:
		if town == null:  # (a town is larger than a chunk: one of its corners lies in it)
			town = TerrainArt.town_at(world.generator, corner)
	if town == null:
		return
	var laid := Hedges3D.of_town(world.generator, town, here.grow(2))
	if laid.is_empty():
		return
	for id: String in into:
		if not Plants3D.is_tree(id):
			into[id] = (into[id] as Array).filter(func(t: Transform3D) -> bool:
				var at := Vector2(t.origin.x, t.origin.z) + Vector2(here.position)
				var c := Vector2i(at.round())
				for x in range(-1, 2):
					for y in range(-1, 2):
						if laid.has(c + Vector2i(x, y)) and at.distance_to(Vector2(c + Vector2i(x, y))) < HEDGE_ROOM:
							return false
				return true)
	for c: Vector2i in laid:
		if here.has_point(c):
			var id: String = laid[c][0]
			if not into.has(id):
				into[id] = []
			var up := Iso3D.up_of_px((world.generator.height_at(c) + world.generator.land_level(Vector2(c))) * Heights.level_px())
			into[id].append(Transform3D(Basis(Vector3.UP, deg_to_rad(laid[c][1])), Vector3(c.x - here.position.x, up, c.y - here.position.y)))


func free_chunk(chunk: Vector2i) -> void:
	_half.erase(chunk)
	_again.erase(chunk)
	_to_plant.erase(chunk)
	_plants.drop(chunk)
	for of: Dictionary in [_tracks, _crops]:
		if of.has(chunk):
			(of[chunk] as Node).queue_free()
			of.erase(chunk)
	if view != null and view.grid != null:
		view.grid.clear_walls("plants %s" % chunk)


func refresh(chunk: Vector2i, _rect: Rect2i) -> void:
	_again[chunk] = true


func step(delta: float) -> void:
	if not _to_seat.is_empty() or not _to_plant.is_empty():
		_seat(delta == 0.0)
	_look_at_stalls(delta)
	if StandIns.wanted() and view != null and is_instance_valid(view.hero):
		StandIns.tell(view.hero.cell)
	FrontOnly.step()
	if _handed != FrontOnly.handed:
		_handed = FrontOnly.handed
		_still.changed()
	if _corner != null and _corner.set_up(view):
		_corner = null
	_shine.set_shader_parameter("power", float(view.clock.now.lamps))
	for m in _shine_street:
		m.set_shader_parameter("power", float(view.clock.now.lamps))
		m.set_shader_parameter("hour", view.hour)
		m.set_shader_parameter("zero", Vector2(Iso3D.origin))
	_shine_open.set_shader_parameter("power", 0.45 * float(view.clock.now.lamps))
	_burn()
	_blow()
	Crops3D.earth().set_shader_parameter("origin", Vector2(posmod(Iso3D.origin.x, 1024), posmod(Iso3D.origin.y, 1024)))
	Crops3D.stuff().set_shader_parameter("origin", Vector2(posmod(Iso3D.origin.x, 1024), posmod(Iso3D.origin.y, 1024)))
	if _drawn_for != Quality3D.step:  # (another step has more or fewer flowers)
		if _drawn_for >= 0:
			for chunk: Vector2i in _plants.chunks():
				_again[chunk] = true
			for was: Array in _stalls.values():
				was[1] = ""  # (_look_at_stalls lays them again)
		_drawn_for = Quality3D.step
	if not _again.is_empty() and _to_fetch.is_empty():
		load_chunk(_again.keys()[0])
	if view.rig != null and view.rig.camera.is_inside_tree():
		var picture := view.rig.camera.get_viewport().get_visible_rect().size
		var sun_way: Vector3 = view.clock.now.sun_dir if view.clock.live_sun else Vector3.ZERO
		var covers: Array[ScreenSieve.Cover] = _houses.covers if _houses != null else ([] as Array[ScreenSieve.Cover])
		var covers_for := _houses.covers_for if _houses != null else 0
		_plants.hero = view.place_of(hero)
		var again := _plants.look(view.rig.camera, picture.x / maxf(picture.y, 1.0), sun_way, delta, covers, covers_for)
		if again:
			view.front.trees = _plants.front
			view.front.each_tree = _plants.fronts
		var shown := _plants.picture()
		# (plants, small things and grass take some milliseconds each: while he walks they take turns, a frame each; after a jump, or when
		# the plants were chosen again before the others had their turn, all at once)
		var at_once: bool = delta == 0.0 or again and (_to_choose > 0 or (shown[0] as Vector2).distance_to(_chosen_at) > 2.0)
		if again:
			_chosen_at = shown[0]
			_to_choose = 2
			if not at_once:
				return
		if _still.is_new() or _to_choose == 2:
			_still.look(shown[0], shown[1], sun_way, covers, covers_for)
			if _to_choose == 2:
				_to_choose = 1
				if not at_once:
					return
		if view.ground != null and (view.ground.grass.is_new() or _to_choose == 1):
			view.ground.grass.show_only(Rect2(shown[0] - shown[1], shown[1] * 2.0), _plants, covers)
			_to_choose = 0


func shift(by: Vector3) -> void:
	super(by)
	_plain.position -= by  # (its own things move, not the layer: add_item goes by the new origin)
	_plain.shift(by)


## What grows on a cell goes into `into`. `at`: the cell in its chunk.
func _plant(cell: Vector2i, at: Vector2, into: Dictionary) -> void:
	if Mountains3D.wanted() and view.mountains != null and view.mountains.is_rock(cell):
		return  # (its own spruces stand there)
	var code := plant_of(world.generator, cell)
	if code == "wild" and WoodLayer.wanted():
		var other: Variant = WoodLayer.instead(world.generator, cell)
		if other != null:
			if not other.is_empty():
				into[other[0]] = into.get(other[0], [])
				into[other[0]].append(Transform3D(Basis.from_scale(Vector3.ONE * float(other[1])), Vector3(at.x + other[2].x, Iso3D.up_of_px((world.generator.height_at(cell) + world.generator.land_level(Vector2(cell) + other[2])) * Heights.level_px()), at.y + other[2].y)))
			return
	var desert := DesertCity.at(world.generator, cell)
	if desert and OasisLayer.wanted():
		var own := OasisLayer.plant(world.generator, cell)
		if not own.is_empty():
			var near := Vector2(world.generator.cell_random(cell, 73) - 0.5, world.generator.cell_random(cell, 74) - 0.5) * 0.5
			into[own[0]] = into.get(own[0], [])
			into[own[0]].append(Transform3D(Basis(Vector3.UP, world.generator.cell_random(cell, 75) * TAU).scaled(Vector3.ONE * float(own[1]) * lerpf(0.88, 1.12, world.generator.cell_random(cell, 72))), Vector3(at.x + near.x, Iso3D.up_of_px(world.generator.surface_level(cell) * Heights.level_px()) - 0.04, at.y + near.y)))
			return
	if code == "":
		if not desert and TerrainArt.plant_at(world.generator, cell) == SettlementPlanting.FLOWERS and not TerrainArt.town_at(world.generator, cell).is_island(cell):
			FlowerBeds.lawn(world.generator, cell, at, into)
		return
	var list: Array = (DesertCity.cfg() if desert else cfg()).plants[code]
	var pick := world.generator.cell_random(cell, 71)
	var p: Array = list[0]
	for q: Array in list:
		p = q
		pick -= float(q[1])
		if pick < 0.0:
			break
	var size := lerpf(p[2], p[3], world.generator.cell_random(cell, 72))
	var off := Vector2(world.generator.cell_random(cell, 73) - 0.5, world.generator.cell_random(cell, 74) - 0.5) * 2.0 * float(cfg().reach)
	var up := Iso3D.up_of_px((world.generator.height_at(cell) + world.generator.land_level(Vector2(cell) + off)) * Heights.level_px())
	var id := WoodLayer.aged(world.generator, cell, p[0]) if code == "wild" and not desert else String(p[0])
	if not into.has(id):
		into[id] = []
	into[id].append(Transform3D(Basis(Vector3.UP, _turn(id, world.generator.cell_random(cell, 75))).scaled(Vector3.ONE * size), Vector3(at.x + off.x, up, at.y + off.y)))


## The line of things.json for what grows on a cell, "" = nothing with a body.
static func plant_of(gen: WorldGenerator, cell: Vector2i) -> String:
	var code := TerrainArt.plant_at(gen, cell)  # (first: a cell of a planted island is no grass to the game)
	if code > 0:
		return str(code) if cfg().plants.has(str(code)) else ""
	return "wild" if gen.tile_at(cell) == WorldGenerator.Tile.TREE and gen.biome_at(cell) == WorldGenerator.Biome.MEADOW else ""


## Bushes stand any way round; a tree turns only a little: its light is laid in it for the sun's side, and its twigs show best from the camera's.
static func _turn(id: String, r: float) -> float:
	return (r - 0.5) * 1.2 if Plants3D.is_tree(id) else r * TAU


## Dark spots on the ground, for a node that is moved with its owner.
static func shade(spots: Array[Transform3D]) -> MultiMeshInstance3D:
	_spots()
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = _flat
	mm.instance_count = spots.size()
	for i in spots.size():
		mm.set_instance_transform(i, spots[i])
	var mi := MultiMeshInstance3D.new()
	mi.name = "Feet"
	mi.multimesh = mm
	mi.material_override = _spot
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return mi


static func flat() -> PlaneMesh:
	_spots()
	return _flat


static func spot() -> ShaderMaterial:
	_spots()
	return _spot


static func _spots() -> void:
	if _spot != null:
		return
	_spot = ShaderMaterial.new()
	_spot.shader = preload("res://shaders/world3d/contact.gdshader")
	_shine = ShaderMaterial.new()
	_shine.shader = preload("res://shaders/world3d/halo.gdshader")
	_shine_street = [_shine.duplicate(), _shine.duplicate()]
	for i in 2:
		_shine_street[i].set_shader_parameter("tended", 1.0)
		_shine_street[i].set_shader_parameter("sparse", float(i))
	_shine_open = _shine.duplicate()
	_shine_open.set_shader_parameter("glass", 0.0)
	_flat = PlaneMesh.new()
	_flat.size = Vector2.ONE
	_card = QuadMesh.new()


## The tracks of carts on the lanes and the square of a village.
func _mark(chunk: Vector2i) -> void:
	if _tracks.has(chunk):
		(_tracks[chunk] as Node).queue_free()
		_tracks.erase(chunk)
	var n := world.chunk_size
	var made := VillageTracks.lay(world.generator, Rect2i(chunk * n, Vector2i(n, n)), _foot)
	if made != null:
		made.position = Iso3D.place(chunk * n, 0.0) - Vector3(0.5, 0.0, 0.5)
		add_child(made)
		_tracks[chunk] = made
	if _crops.has(chunk):
		(_crops[chunk] as Node).queue_free()
		_crops.erase(chunk)
	var grown := Crops3D.lay(world.generator, Rect2i(chunk * n, Vector2i(n, n)), view.land_at if view != null else _foot)
	if grown != null:
		grown.position = Iso3D.place(chunk * n, 0.0)
		add_child(grown)
		_crops[chunk] = grown


# --- props --------------------------------------------------------------------------------------------------------------

func wants(kind: String) -> bool:
	return _plain.wants(kind)


func add_item(item: Dictionary) -> Variant:
	if item.kind == "pier":
		return _pier(item)
	var kind := String(item.data.get("kind", ""))
	if CornerLook.leaves_out(kind):
		return Node3D.new()
	if kind == "stall" or kind == "chest" or kind == "minstrel":
		kind = _now(kind, item.cell, item.data)
	var list: Variant = cfg().props.get(kind) if item.kind == "prop" else null
	if item.data.has("pieces"):  # (a fence: Fences3D)
		list = item.data.pieces
	if item.data.has("piece"):
		list = [[item.data.piece, 0.0, 0.0, 0.0, item.data.get("size", 1.0)]]
	if list == null and kind in OF_DUNGEONS and _dungeon_draws(String(item.data.get("style", ""))):
		return Node3D.new()
	if list == null and kind == "forge":
		return _smelter(item.cell)
	if list == null and kind == "waystone_portal":
		return _portal(item.cell)
	if list == null:
		var block: Variant = _plain.add_item(item)
		if block is MeshInstance3D and view != null and (block as MeshInstance3D).mesh.get_surface_count() > 0:
			_still.add(block, self)
		if block is Node:
			StandIns.note(block, kind if kind != "" else String(item.kind), item.cell)
		return block
	var node := Node3D.new()
	node.position = Iso3D.place(item.cell, 0.0) + Vector3(item.data.get("x", 0.0), 0.0, item.data.get("z", 0.0))
	var place := Vector2(item.cell) + Vector2(0.5 + item.data.get("x", 0.0), 0.5 + item.data.get("z", 0.0))
	node.position.y = _foot(place)
	var turn := _turn_of(item.data)
	if kind == "standing_stone" and not item.data.has("turn"):  # (no two look the same way)
		turn = float(posmod(hash([item.cell, "stone"]), 80) - 40)
	_set_pieces(node, list, turn, item.data.get("dye"))
	_set_on_fire(node, list, item.cell)
	_set_sails(node, list, turn, item.cell)
	if kind == "lantern":
		for shine: Node in node.find_children("Shine", "MeshInstance3D", true, false):
			(shine as MeshInstance3D).material_override = _shine_street[int(LampKeeper.is_sparse(item.cell, bool(item.data.get("weak", false))))]
	if cfg().sized.has(kind):
		node.scale = Vector3.ONE * float(item.data.get("size", cfg().sized[kind])) / float(cfg().sized[kind])
	if kind.begins_with("stall") or kind.begins_with("chest") or kind.begins_with("minstrel"):
		_stalls[node] = [item, kind]
	add_child(node)
	if item.data.get("low", false) and Quality3D.step < SUN_ON_LOAD:  # (a low thing in a yard has its dark at the foot and no shadow of the sun: TownYards)
		for it: Node in node.get_children():
			if it is MeshInstance3D:
				(it as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	else:
		_ask_for_shadow(node)
	if view != null and view.ground != null and not view.ground.is_settled(Vector2i(place.floor())):
		_to_seat[node] = place
	else:
		_draw_together(node)
	return node


## The working smelter by the way into a mine: the model of the houses (and of the mine's entrance).
func _smelter(cell: Vector2i) -> Node3D:
	var it := MeshInstance3D.new()
	var root := (load("res://assets/world3d/kit/sn_smelter_m.glb") as PackedScene).instantiate()
	it.mesh = (root.find_children("*", "MeshInstance3D", true, false)[0] as MeshInstance3D).mesh
	root.free()
	it.material_override = coals()
	it.position = Iso3D.place(cell, 0.0)
	it.position.y = _foot(Vector2(cell) + Vector2(0.5, 0.5))
	add_child(it)
	return it


const GEMS: Array[Vector3] = [Vector3(0.0, 3.02, 0.12), Vector3(-1.04, 0.36, 0.20), Vector3(1.04, 0.36, 0.20)]  # the crystals of st_gate


## The gate in the middle of a waystone's ring: a slim arch that two serpents climb, the light in it and the shine of its crystals.
func _portal(cell: Vector2i) -> Node3D:
	var node := piece("st_gate", Iso3D.place(cell, 0.0), 0.0, 1.0)
	node.position.y = _foot(Vector2(cell) + Vector2(0.5, 0.5))
	var put := func(mode: int, at: Vector3, size: Vector2, turn: float) -> void:
		var it := MeshInstance3D.new()
		it.mesh = _card
		it.material_override = portal(mode)
		it.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		it.position = at
		it.rotation.y = turn
		it.scale = Vector3(size.x, size.y, 1.0)
		node.add_child(it)
	put.call(0, Vector3(0.0, 1.47, 0.0), GATE, 0.0)
	for g in GEMS:
		put.call(1, g + Vector3(0.12, 0.10, 0.12), Vector2.ONE * (1.25 if g.x == 0.0 else 0.8), PI / 4.0)
	add_child(node)
	return node


const GATE := Vector2(1.70, 2.95)  # the sheet of light: a little larger than the opening, its shape is the shader's


## `mode`: 0 the light in the arch, 1 the halo of a crystal.
static func portal(mode: int) -> ShaderMaterial:
	var key := "portal %d" % mode
	if not _skins.has(key):
		var m := ShaderMaterial.new()
		m.shader = load("res://shaders/world3d/portal.gdshader")
		m.set_shader_parameter("mode", mode)
		m.set_shader_parameter("size", GATE)
		m.set_shader_parameter("noise", load("res://assets/world3d/fx/smoke_noise.png"))
		_skins[key] = m
	return _skins[key]


## Cave3D and Crypt3D draw these with their rock and walls: no block for them here.
static func _dungeon_draws(style: String) -> bool:
	return style == "crypt" or Dungeons.is_cave_style(style)


## A pier with its boats and the town's own lanterns (LampKeeper lights them).
func _pier(item: Dictionary) -> Node3D:
	var node := Pier3D.new()
	node.position = Iso3D.place(item.data.start, 0.0)
	node.make(world, item.data)
	add_child(node)
	StandIns.note(node, "pier", item.data.start)
	var posts := Pier3D.lamps(world, item.data).map(func(l: Array) -> Array:
		var at: Vector2 = l[1] - Vector2(item.data.start) - Vector2(0.5, 0.5)
		return ["st_street_light", at.x, at.y, 0.0, 0.85, l[2]])
	_set_pieces(node, posts, 0.0)
	for shine: Node in node.find_children("Shine", "MeshInstance3D", true, false):
		(shine as MeshInstance3D).material_override = _shine_street[0]
	return node


## How high a thing's foot is (World3DView.foot_at); without the 3D view (tests) as high as the land.
func _foot(place: Vector2) -> float:
	return view.foot_at(place) if view != null else Iso3D.up_of_px((world.generator.height_at(Vector2i(place.floor())) + world.generator.land_level(place - Vector2(0.5, 0.5))) * Heights.level_px())


## What came before its ground is set on it now. `all`: at once, behind a loading screen.
const SEAT_EACH := 4  # frames: so often each of them is looked at


func _seat(all: bool) -> void:
	for chunk: Vector2i in _to_plant.keys():
		if view.ground.is_settled(chunk * world.chunk_size):
			_to_plant.erase(chunk)
			_again[chunk] = true
	var i := Engine.get_process_frames() if not all else 0
	for node: Variant in _to_seat.keys():
		i += 1
		if not all and i % SEAT_EACH != 0:
			continue
		if not is_instance_valid(node):
			_to_seat.erase(node)
		else:
			(node as Node3D).position.y = _foot(_to_seat[node])
			if view.ground.is_settled(Vector2i((_to_seat[node] as Vector2).floor())):
				_draw_together(node)
				_to_seat.erase(node)


## Its pieces, their feet, shines and shadows are drawn with those of all other things (Still3D). What moves or is still to be changed stays.
func _draw_together(node: Node3D) -> void:
	for it: Node in node.get_children():
		if it.is_queued_for_deletion() or not it is MeshInstance3D:
			continue
		var more := false
		for part: Node in it.get_children():
			if part is MeshInstance3D and String(part.name) in ["Foot", "Shine", "Shade"]:
				_still.add(part, self)
			else:
				more = true  # (the water of a fountain)
		if not more:
			_still.add(it, self)


## The first of its pieces throws the shadow (_sun_on).
func _ask_for_shadow(node: Node3D) -> void:
	for it: Node in node.get_children():
		if it.is_queued_for_deletion() or not it is MeshInstance3D:
			continue
		var throws: MeshInstance3D = it
		var light := Pieces3D.mesh_of(it.name, 1) if _street.has(String(it.name)) else null
		if light != null and light != Pieces3D.mesh_of(it.name):  # (nobody tells its shadow from that of the fine one)
			throws = MeshInstance3D.new()
			throws.name = "Shade"
			throws.mesh = light
			throws.material_override = it.material_override
			throws.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
			it.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			it.add_child(throws)
		if view != null and view.shadows != null:
			view.shadows.add(throws)
		return


## A real flame on what burns openly (things.json, "flames"): not among the pieces, which are drawn together.
func _set_on_fire(node: Node3D, list: Array, cell: Vector2i) -> void:
	for p: Array in list:
		var about: Array = cfg().flames.get(p[0], [])
		if about.is_empty():
			continue
		var holder := Node3D.new()
		holder.name = "Fire"
		var flame := Fx3D.make("flame" if about.size() > 4 else "fire", Vector3(p[1] + about[0], about[1], p[2] + about[2]), about[3])
		flame.set_instance_shader_parameter("phase", fposmod(cell.x * 0.37 + cell.y * 0.73, 1.0))
		holder.add_child(flame)
		node.add_child(holder)
		_fires[flame] = LampKeeper.dice_of(cell)


## The sails of a windmill: not among the pieces, which are drawn together and stand still.
func _set_sails(node: Node3D, list: Array, turn: float, cell: Vector2i) -> void:
	for p: Array in list:
		var about: Array = cfg().sails.get(p[0], [])
		if about.is_empty():
			continue
		var holder := Node3D.new()
		holder.name = "Sails"
		holder.rotation_degrees.y = float(p[3]) + turn
		holder.scale = Vector3.ONE * float(p[4])
		var it := piece(about[0], Vector3(about[1], about[2], about[3]))
		it.set_meta("from", fposmod(cell.x * 0.37 + cell.y * 0.73, 1.0) * TAU)
		it.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
		holder.add_child(it)
		node.add_child(holder)
		_sails[it] = float(about[4])


func _blow() -> void:
	var t := fposmod(Time.get_ticks_msec() / 1000.0, 3600.0)
	for it: Variant in _sails.keys():
		if not is_instance_valid(it):
			_sails.erase(it)
			continue
		var gust := t + 0.6 * sin(t * 0.31)  # (never quite even)
		(it as Node3D).basis = Basis(Vector3.RIGHT, float(it.get_meta("from")) + gust * TAU / _sails[it]) * Basis(Vector3.UP, PI * 0.5)


func _burn() -> void:
	var lit := LampKeeper.at_night(float(view.clock.now.lamps))
	var t := Time.get_ticks_msec() / 1000.0
	for flame: Variant in _fires.keys():
		if not is_instance_valid(flame):
			_fires.erase(flame)
			continue
		Fx3D.shine(flame, lit * FireLight.at(t, _fires[flame]))


## The colours of a market's cloth (market.json, "dyes").
const DYES := {"blue": Color(0.10, 0.23, 0.60), "green": Color(0.13, 0.36, 0.13), "ochre": Color(0.80, 0.42, 0.07), "plum": Color(0.38, 0.09, 0.30), "teal": Color(0.05, 0.36, 0.36),
	"": Color.TRANSPARENT}


## `dye`: a market stall, and the colour of its cloth.
func _set_pieces(node: Node3D, list: Array, turn: float, dye: Variant = null) -> void:
	for p: Array in list:
		# (a thing that lies along y is turned with everything round it; what lies off the middle of its cell stays there)
		var at := Vector3(p[1], p[5] if p.size() > 5 else 0.0, p[2])
		var it := piece(p[0], at if list.size() == 1 else Basis(Vector3.UP, deg_to_rad(turn)) * at, float(p[3]) + turn, p[4])
		if p.size() > 6:  # drawn out along itself
			it.basis = it.basis * Basis.from_scale(Vector3(p[6], 1.0, 1.0))
		node.add_child(it)
		if not _street.has(p[0]):  # (a bush in a tub)
			continue
		var stall: bool = dye != null and (String(p[0]).begins_with("st_market_") or p[0] == "st_stall_c_full")
		if stall:
			it.mesh = FrontOnly.coloured(it.mesh, DYES[dye])
		FrontOnly.thin(it, it.basis, Quality3D.step < FULL_WARES)
		if stall:
			it.set_meta("lump", true)
		it.cast_shadow = _sun_on(p == list[0])
		var size: Array = _street[p[0]].size
		if ContactShade.has(p[0]):
			it.add_child(ContactShade.node(p[0]))
		elif p == list[0]:  # (what lies on it and stands round it has no dark of its own)
			_under(it, Vector3(float(size[0]) + 0.35, 1.0, float(size[2]) + 0.35))
		if p[0] == "st_fountain":
			it.add_child(FountainWater.node())
		if cfg().lamps.has(p[0]):
			_glow(it, cfg().lamps[p[0]], cfg().flames.has(p[0]))


## What a thing carries lies in its shadow or on its own dark: below High the sun leaves it out.
static func _sun_on(first: bool) -> GeometryInstance3D.ShadowCastingSetting:
	return GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED if first or Quality3D.step >= SUN_ON_LOAD else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


## Which stall stands on a cell: the hero's own flies its flags and is empty until there are wares on it; every third merchant has no roof.
func _stall_now(cell: Vector2i, rent := false, look := "") -> String:
	var hero: Hero = world.hero if is_instance_valid(world.hero) else null
	if rent:  # (it flies its flags also while nobody rents it)
		var sells := hero != null and Stall.rented(hero) and not (hero.stall.get("items", {}) as Dictionary).is_empty() and not (view != null and shut(view.hour, cell))
		return "stall_hero" if sells else "stall_hero_empty"
	if hero != null and Stall.rented(hero):
		var face := Vector2i(hero.stall.get("face", hero.stall["cell"]))
		if absi(face.x - cell.x) <= 1 and absi(face.y - cell.y) <= 1:
			return "stall_hero" if not (hero.stall.get("items", {}) as Dictionary).is_empty() else "stall_hero_empty"
	if look != "":  # (a new market: TownMarket)
		return look + "_shut" if view != null and shut(view.hour, cell) else look
	var bare := posmod(hash([cell.x, cell.y]), 3) == 0
	if view != null and shut(view.hour, cell):
		return "stall_open_shut" if bare else "stall_shut"
	return "stall_open" if bare else "stall"


## The merchants take their wares in one after another in the evening, and lay them out again in the morning.
static func shut(hour: float, cell: Vector2i) -> bool:
	return hour >= SHUT_FROM + own_hour(cell) or hour < OPEN_FROM_HOUR + own_hour(cell)


## Not every stall opens and shuts at the same minute: this much of an hour later.
static func own_hour(cell: Vector2i) -> float:
	return posmod(hash([cell, "shut"]), 60) / 60.0


func _now(kind: String, cell: Vector2i, data: Dictionary) -> String:
	if kind.begins_with("stall"):
		return _stall_now(cell, bool(data.get("rent", false)), String(data.get("look", "")))
	if kind.begins_with("minstrel"):
		var there: Variant = Npc.seat_taken.get(cell)
		return "minstrel" if there is TownsfolkSchedule and (there as TownsfolkSchedule).on_stage() else "minstrel_away"
	return "chest_open" if world.generator.dungeons != null and world.generator.dungeons.opened.has(cell) else "chest"


static func _turn_of(data: Dictionary) -> float:
	return float(data.get("turn", {"E": 90.0, "N": 180.0, "W": 270.0}.get(data.get("facing", "S"), 0.0)))


## The hero rents a stall, sets wares out or sells the last of them, or opens a chest: it changes where it stands.
var _handed := 0


func _look_at_stalls(delta: float) -> void:
	_look_again -= delta
	if _look_again > 0.0:
		return
	_look_again = 1.0
	for node: Variant in _stalls.keys():
		if not is_instance_valid(node):
			_stalls.erase(node)
			continue
		var was: Array = _stalls[node]
		var now := _now(was[1], was[0].cell, was[0].data)
		if now != was[1]:
			was[1] = now
			for old: Node in node.get_children():
				old.queue_free()
			_set_pieces(node, cfg().props[now], _turn_of(was[0].data), was[0].data.get("dye"))
			_ask_for_shadow(node)
			_draw_together(node)


func _under(it: Node3D, size: Vector3) -> void:
	var mi := MeshInstance3D.new()
	mi.name = "Foot"
	mi.mesh = _flat
	mi.material_override = _spot
	mi.scale = size
	mi.position.y = LIFT
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	it.add_child(mi)


func _glow(it: Node3D, about: Array, open := false) -> void:
	var mi := MeshInstance3D.new()
	mi.name = "Shine"
	mi.mesh = _card
	mi.material_override = _shine_open if open else _shine
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	it.add_child(mi)
	var turned := it.transform.basis.orthonormalized()
	mi.position = Vector3(about[0], about[1], about[2]) + turned.inverse() * (SEEN * 0.4)  # (before the lamp, seen from the camera)
	mi.basis = turned.inverse() * Basis.from_euler(Vector3(-PI / 6.0, PI / 4.0, 0.0)).scaled(Vector3.ONE * float(about[3]))


## One piece as a node of its own, in the material that its pictures want outdoors.
static func piece(id: String, at: Vector3, turn := 0.0, size := 1.0) -> MeshInstance3D:
	cfg()
	var mi := MeshInstance3D.new()
	mi.name = id
	mi.mesh = Pieces3D.mesh_of(id)
	mi.material_override = Pieces3D.leaves_of(id) if id.begins_with("tr_") else skin(String((_street[id] if _street.has(id) else Pieces3D.about()[id]).array), _basket(id))
	mi.transform = Transform3D(Basis(Vector3.UP, deg_to_rad(turn)).scaled(Vector3.ONE * size), at)
	return mi


## How high the flame stands in a thing's iron basket; 0 without one (logs are lit like all round them).
static func _basket(id: String) -> float:
	var about: Array = cfg().flames.get(id, [])
	return float(about[1]) if about.size() == 4 else 0.0


## `fire`: how high its own flame stands over what it is worn by.
static func skin(array: String, fire := 0.0) -> ShaderMaterial:
	if fire > 0.0:
		var key := "%s fire %.2f" % [array, fire]
		if not _skins.has(key):
			_skins[key] = skin(array).duplicate()
			_skins[key].set_shader_parameter("own_fire", fire + 0.25)
		return _skins[key]
	if not _skins.has(array):
		var m := SetLibrary.set_material(array)
		m.set_shader_parameter("stored", false)
		_skins[array] = SetLibrary.outside(m) if array == "library" else SetLibrary.painted(m)
		_skins[array].set_shader_parameter("cloth_dye", float(array == "models_big"))
	return _skins[array]


## For a smelter that stands alone: its painted coals glow and flicker as those in a smithy; it has no flame.
static func coals() -> ShaderMaterial:
	if not _skins.has("coals"):
		_skins.coals = skin("models_in").duplicate()
		_skins.coals.set_shader_parameter("kindled", 1.0)
	return _skins.coals


func finish() -> void:
	FrontOnly.forget()
	_skins.clear()
