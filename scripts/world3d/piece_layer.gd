class_name PieceLayer
extends WorldLayer3D
## Trees, bushes and the loose things of a street in the running game (docs/plans/world_rebuild, S2-37; GUIDE.md 5.3): one MultiMesh a chunk
## for every kind that grows there, and a node of its own for each prop. data/world3d/things.json says which piece stands for what.
## What has no piece yet (walls, piers, props that are still to be made) keeps the plain blocks of Grey3D.

const LIST := "res://data/world3d/things.json"
const STREET := "res://data/world3d/pieces/street.json"
const SEEN := Vector3(0.6123724, 0.5, 0.6123724)  # towards the camera
const LIFT := 0.025  # the dark at a foot lies this high
const ARRAYS: Array[String] = ["library", "models_out", "models_big"]
const SUN_ON_BUSHES := 4  # from this quality step on a bush casts a shadow of its own
const ROWS := 4  # rows of cells in one go

var _plain := Grey3D.Things.new()
var _half := {}  # chunk -> [piece -> Array of Transform3D (places in the chunk), next row, FlowerBeds' work]
var _nodes := {}  # chunk -> Node3D
var _to_fetch: Array[String] = []
var _again := {}  # chunk -> true: something changed there
var _stalls := {}  # Node3D -> [item, what it shows now]
var _drawn_for := -1  # the quality step the flowers were planted for
var _look_again := 0.0  # seconds until the hero's stall is looked at again
var _corner := CornerLook.make()  # null: the town as the generator made it

static var _cfg := {}
static var _street := {}
static var _spot: ShaderMaterial
static var _shine: ShaderMaterial
static var _flat: PlaneMesh
static var _card: QuadMesh
static var _skins := {}  # picture array -> material


static func cfg() -> Dictionary:
	if _cfg.is_empty():
		_cfg = JSON.parse_string(FileAccess.get_file_as_string(LIST))
		_street = JSON.parse_string(FileAccess.get_file_as_string(STREET))
	return _cfg


func setup(the_view: World3DView) -> void:
	super(the_view)
	cfg()
	_spots()
	_plain.name = "Plain"
	_plain.setup(the_view)
	add_child(_plain)
	SetLibrary.ask(ARRAYS)
	for id: String in _ids():
		ResourceLoader.load_threaded_request(Pieces3D.FILES % id)
		_to_fetch.append(id)


static func _ids() -> Dictionary:
	var out := {}
	for group: String in ["plants", "props"]:
		for list: Array in cfg()[group].values():
			for p: Array in list:
				out[String(p[0])] = true
	for row: Array in (cfg().beds.rows as Array) + [cfg().beds.lawn]:
		for p: Array in row:
			out[String(p[0])] = true
	return out


## Takes one piece out of the loader's hands: the first chunks wait for all of them, so that no prop loads in the middle of a frame.
func _fetch() -> void:
	var id: String = _to_fetch.pop_back()
	ResourceLoader.load_threaded_get(Pieces3D.FILES % id)
	Pieces3D.mesh_of(id)
	if _street.has(id):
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
		_half.erase(chunk)
		_again.erase(chunk)
		if view.lamps != null:
			for id: String in job[0]:
				if id.contains("bed"):
					job[0][id] = (job[0][id] as Array).filter(func(t: Transform3D) -> bool: return not view.lamps.by_lamp(Vector2(chunk * n) + Vector2(t.origin.x + 0.5, t.origin.z + 0.5), float(cfg().street_lamps.bare)))
		_show(chunk, job[0])
		return true
	for y in range(job[1], mini(int(job[1]) + ROWS, n)):
		for x in n:
			_plant(chunk * n + Vector2i(x, y), Vector2(x, y), job[0])
	job[1] += ROWS
	return false


func free_chunk(chunk: Vector2i) -> void:
	_half.erase(chunk)
	_again.erase(chunk)
	if _nodes.has(chunk):
		_nodes[chunk].queue_free()
		_nodes.erase(chunk)


func refresh(chunk: Vector2i, _rect: Rect2i) -> void:
	_again[chunk] = true


func step(delta: float) -> void:
	_look_at_stalls(delta)
	if _corner != null and _corner.set_up(view):
		_corner = null
	_shine.set_shader_parameter("power", float(view.clock.now.lamps))
	if _drawn_for != Quality3D.step:  # (another step has more or fewer flowers)
		if _drawn_for >= 0:
			for chunk: Vector2i in _nodes:
				_again[chunk] = true
		_drawn_for = Quality3D.step
	if not _again.is_empty() and _to_fetch.is_empty():
		load_chunk(_again.keys()[0])


func shift(by: Vector3) -> void:
	super(by)
	_plain.position -= by  # (its own things move, not the layer: add_item goes by the new origin)
	_plain.shift(by)


## What grows on a cell goes into `into`. `at`: the cell in its chunk.
func _plant(cell: Vector2i, at: Vector2, into: Dictionary) -> void:
	var code := plant_of(world.generator, cell)
	if code == "":
		if TerrainArt.plant_at(world.generator, cell) == SettlementPlanting.FLOWERS and not TerrainArt.town_at(world.generator, cell).is_island(cell):
			FlowerBeds.lawn(world.generator, cell, at, into)
		return
	var list: Array = cfg().plants[code]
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
	if not into.has(p[0]):
		into[p[0]] = []
	into[p[0]].append(Transform3D(Basis(Vector3.UP, world.generator.cell_random(cell, 75) * TAU).scaled(Vector3.ONE * size), Vector3(at.x + off.x, up, at.y + off.y)))


## The line of things.json for what grows on a cell, "" = nothing with a body.
static func plant_of(gen: WorldGenerator, cell: Vector2i) -> String:
	var code := TerrainArt.plant_at(gen, cell)  # (first: a cell of a planted island is no grass to the game)
	if code > 0:
		return str(code) if cfg().plants.has(str(code)) else ""
	return "wild" if gen.tile_at(cell) == WorldGenerator.Tile.TREE and gen.biome_at(cell) == WorldGenerator.Biome.MEADOW else ""


## How many common trees one of these is as heavy as to draw (a willow: five). A grove of heavy ones is drawn with the middle meshes.
static func _weight(id: String) -> int:
	return maxi(1, roundi(float((Pieces3D.about()[id].lod as Array)[0]) / 6000.0)) if Pieces3D.about().has(id) else 1


func _show(chunk: Vector2i, plants: Dictionary) -> void:
	if _nodes.has(chunk):
		_nodes[chunk].queue_free()
		_nodes.erase(chunk)
	if plants.is_empty():
		return
	var node := Node3D.new()
	node.position = Iso3D.place(chunk * world.chunk_size, 0.0)
	var trees := 0
	for id: String in plants:
		trees += (plants[id] as Array).size() * _weight(id) if not (id.contains("bush") or id.contains("bed")) else 0
	for id: String in plants:
		var list: Array = plants[id]
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = Pieces3D.mesh_of(id, 0 if (trees <= int(cfg().near) and Quality3D.step >= int(cfg().full.trees) if not (id.contains("bush") or id.contains("bed")) else Quality3D.step >= int(cfg().full.get(id.left(6), 0))) else 1)
		mm.instance_count = list.size()
		for i in list.size():
			mm.set_instance_transform(i, list[i])
		var mi := MultiMeshInstance3D.new()
		mi.name = id
		mi.multimesh = mm
		mi.material_override = Pieces3D.leaf_material()
		if not id.contains("bed") and not id.contains("bush"):  # (a crown throws the shadow of its middle mesh: nobody sees the difference, the sun draws a quarter)
			if mm.mesh != Pieces3D.mesh_of(id, 1):
				node.add_child(_shade_of(id, mm))
				mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		elif id.contains("bed") or Quality3D.step < SUN_ON_BUSHES:  # (their dark is that of _feet; a second drawing for the sun doubles their cost)
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		node.add_child(mi)
	node.add_child(_feet(plants))
	add_child(node)
	_nodes[chunk] = node


## The shadow alone of the same trees, by a lighter mesh.
static func _shade_of(id: String, of: MultiMesh) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = Pieces3D.mesh_of(id, 1)
	mm.instance_count = of.instance_count
	for i in of.instance_count:
		mm.set_instance_transform(i, of.get_instance_transform(i))
	var mi := MultiMeshInstance3D.new()
	mi.name = "Shade_" + id
	mi.multimesh = mm
	mi.material_override = Pieces3D.leaf_material()
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	return mi


## The dark at the foot of all that grows in a chunk: one thing to draw.
func _feet(plants: Dictionary) -> MultiMeshInstance3D:
	var spots: Array[Transform3D] = []
	for id: String in plants:
		var wide := float(cfg().foot.get(id, 1.0))
		for t: Transform3D in plants[id]:
			spots.append(Transform3D(Basis.from_scale(Vector3.ONE * wide * t.basis.x.length()), t.origin + Vector3.UP * LIFT))
	return shade(spots)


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


static func _spots() -> void:
	if _spot != null:
		return
	_spot = ShaderMaterial.new()
	_spot.shader = preload("res://shaders/world3d/contact.gdshader")
	_shine = ShaderMaterial.new()
	_shine.shader = preload("res://shaders/world3d/halo.gdshader")
	_flat = PlaneMesh.new()
	_flat.size = Vector2.ONE
	_card = QuadMesh.new()


# --- props --------------------------------------------------------------------------------------------------------------

func wants(kind: String) -> bool:
	return _plain.wants(kind)


func add_item(item: Dictionary) -> Variant:
	var kind := String(item.data.get("kind", ""))
	if CornerLook.leaves_out(kind):
		return Node3D.new()
	if kind == "stall":
		kind = _stall_now(item.cell)
	var list: Variant = cfg().props.get(kind) if item.kind == "prop" else null
	if item.data.has("piece"):
		list = [[item.data.piece, 0.0, 0.0, 0.0, item.data.get("size", 1.0)]]
	if list == null:
		return _plain.add_item(item)
	var node := Node3D.new()
	node.position = Iso3D.place(item.cell, Iso3D.up_of_px((world.generator.height_at(item.cell) + world.generator.land_level(Vector2(item.cell))) * Heights.level_px()))
	node.position += Vector3(item.data.get("x", 0.0), 0.0, item.data.get("z", 0.0))
	_set_pieces(node, list, float(item.data.get("turn", 0.0)))
	if cfg().sized.has(kind):
		node.scale = Vector3.ONE * float(item.data.get("size", cfg().sized[kind])) / float(cfg().sized[kind])
	if kind.begins_with("stall"):
		_stalls[node] = [item, kind]
	add_child(node)
	return node


func _set_pieces(node: Node3D, list: Array, turn: float) -> void:
	for p: Array in list:
		# (a thing that lies along y is turned with everything round it; what lies off the middle of its cell stays there)
		var at := Vector3(p[1], p[5] if p.size() > 5 else 0.0, p[2])
		var it := piece(p[0], at if list.size() == 1 else Basis(Vector3.UP, deg_to_rad(turn)) * at, float(p[3]) + turn, p[4])
		node.add_child(it)
		if not _street.has(p[0]):  # (a bush in a tub)
			continue
		var size: Array = _street[p[0]].size
		if p == list[0]:  # (what lies on it and stands round it has no dark of its own)
			_under(it, Vector3(float(size[0]) + 0.35, 1.0, float(size[2]) + 0.35))
		if cfg().lamps.has(p[0]):
			_glow(it, cfg().lamps[p[0]])


## Which stall stands on a cell: the hero's own flies its flags and is empty until there are wares on it; every third merchant has no roof.
func _stall_now(cell: Vector2i) -> String:
	var hero: Hero = world.hero if is_instance_valid(world.hero) else null
	if hero != null and Stall.rented(hero):
		var face := Vector2i(hero.stall.get("face", hero.stall["cell"]))
		if absi(face.x - cell.x) <= 1 and absi(face.y - cell.y) <= 1:
			return "stall_hero" if not (hero.stall.get("items", {}) as Dictionary).is_empty() else "stall_hero_empty"
	return "stall_open" if posmod(hash([cell.x, cell.y]), 3) == 0 else "stall"


## The hero rents a stall, sets wares out or sells the last of them: the stall changes where it stands.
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
		var now := _stall_now(was[0].cell)
		if now != was[1]:
			was[1] = now
			for old: Node in node.get_children():
				old.queue_free()
			_set_pieces(node, cfg().props[now], float(was[0].data.get("turn", 0.0)))


func _under(it: Node3D, size: Vector3) -> void:
	var mi := MeshInstance3D.new()
	mi.name = "Foot"
	mi.mesh = _flat
	mi.material_override = _spot
	mi.scale = size
	mi.position.y = LIFT
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	it.add_child(mi)


func _glow(it: Node3D, about: Array) -> void:
	var mi := MeshInstance3D.new()
	mi.name = "Shine"
	mi.mesh = _card
	mi.material_override = _shine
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
	mi.material_override = Pieces3D.leaf_material() if id.begins_with("tr_") else skin(String(_street[id].array))
	mi.transform = Transform3D(Basis(Vector3.UP, deg_to_rad(turn)).scaled(Vector3.ONE * size), at)
	return mi


static func skin(array: String) -> ShaderMaterial:
	if not _skins.has(array):
		var m := SetLibrary.set_material(array)
		m.set_shader_parameter("stored", false)
		_skins[array] = SetLibrary.outside(m) if array == "library" else SetLibrary.painted(m)
	return _skins[array]


func finish() -> void:
	_skins.clear()
