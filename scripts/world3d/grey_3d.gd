class_name Grey3D
extends RefCounted
## Stand-ins for the layers of World3DView that nobody has built yet: plain blocks in the right place and size, lit like
## everything else. Each goes as soon as the file of the real layer exists (World3DView.LAYERS); the real ones owe it nothing.

const STOREY := 2.14
## Tile -> [library picture, tone, height of the block that stands on it, its width]
const GROUND := {
	WorldGenerator.Tile.GRASS: ["turf", Vector3(0.56, 0.50, 0.42), 0.0, 0.0],
	WorldGenerator.Tile.TALL_GRASS: ["grass", Vector3(0.44, 0.42, 0.36), 0.0, 0.0],
	WorldGenerator.Tile.SAND: ["dirt", Vector3(0.50, 0.46, 0.40), 0.0, 0.0],
	WorldGenerator.Tile.WATER: ["sand_wet", Vector3(0.12, 0.20, 0.26), 0.0, 0.0],
	WorldGenerator.Tile.MARSH: ["swamp_mud", Vector3(0.30, 0.36, 0.30), 0.0, 0.0],
	WorldGenerator.Tile.TREE: ["turf", Vector3(0.50, 0.46, 0.38), 1.9, 0.34],
	WorldGenerator.Tile.ROCK: ["turf", Vector3(0.50, 0.46, 0.38), 0.5, 0.7],
	WorldGenerator.Tile.OUTCROP: ["scree", Vector3(0.5, 0.5, 0.5), 1.2, 1.0],
	WorldGenerator.Tile.ROAD: ["cobbles", Vector3(0.62, 0.57, 0.52), 0.0, 0.0],
}
const OTHER := ["dirt", Vector3(0.44, 0.42, 0.38), 0.0, 0.0]
const GREY := Vector3(0.55, 0.54, 0.52)
const UNDER := 0.9  # so far a wall goes down: the ground dips at a gate's path and in a swamp (land.json, "dips")

static var _lib := {}
static var _mat: ShaderMaterial
static var _sand: ShaderMaterial


static func make(layer: String) -> WorldLayer3D:
	match layer:
		"Ground3D":
			return Ground.new()
		"PieceLayer":
			return Things.new()
	return WorldLayer3D.new()


static func library() -> Dictionary:
	if _lib.is_empty():
		_lib = JSON.parse_string(FileAccess.get_file_as_string(GroundPatch.LIB))
	return _lib


static func material() -> ShaderMaterial:
	if _mat == null:
		_mat = SetLibrary.set_material()
		_mat.set_shader_parameter("stored", false)
	return _mat


## The same with the hue of sandstone, for the walls of a desert city.
static func sand_material() -> ShaderMaterial:
	if _sand == null:
		_sand = SetLibrary.set_material()
		_sand.set_shader_parameter("stored", false)
		_sand.set_shader_parameter("stone_hue", DesertCity.hue())
	return _sand


static func drop_material() -> void:
	_mat = null
	_sand = null


## Collects flat faces with a library picture on them into one mesh.
class Faces:
	static var _shapes := {}  # a hash of its corners -> mesh
	var at := PackedVector3Array()
	var way := PackedVector3Array()
	var tangent := PackedFloat32Array()
	var tone := PackedColorArray()
	var uv := PackedVector2Array()

	## A face with the corner `o` and the sides `u`, `v` (seen from where u x v points away from).
	func face(o: Vector3, u: Vector3, v: Vector3, picture: String, colour: Vector3) -> void:
		var about: Dictionary = Grey3D.library()[picture]
		var n := v.cross(u).normalized()
		var t := u.normalized()
		var c := Color(colour.x, colour.y, colour.z, (float(about.layer) + 0.5) / 64.0)
		var span := float(about.span)
		for k: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 0), Vector2(1, 1), Vector2(0, 1)]:
			var p := o + u * k.x + v * k.y
			at.append(p)
			way.append(n)
			tangent.append_array([t.x, t.y, t.z, 1.0])
			tone.append(c)
			uv.append(Vector2(p.dot(t), p.dot(v.normalized())) / span)

	## The top and the two sides that the camera sees, and the two others for the shadow.
	func block(a: Vector3, size: Vector3, picture: String, colour: Vector3) -> void:
		var x := Vector3(size.x, 0, 0)
		var y := Vector3(0, size.y, 0)
		var z := Vector3(0, 0, size.z)
		face(a + y, x, z, picture, colour)
		face(a + z + y, x, -y, picture, colour)
		face(a + x + z + y, -z, -y, picture, colour)
		face(a + x + y, -x, -y, picture, colour)
		face(a + y, z, -y, picture, colour)

	## A gable roof over the rectangle, the ridge along its longer side.
	func roof(a: Vector3, size: Vector2, picture: String, colour: Vector3) -> void:
		var along := Vector3(size.x, 0, 0)
		var over := Vector3(0, 0, size.y)
		if size.y > size.x:
			var swap := along
			along = over
			over = swap
		var up := Vector3(0, over.length() * 0.42, 0)
		if size.y > size.x:
			face(a + along, -along, over / 2 + up, picture, colour)
			face(a + over, along, -over / 2 + up, picture, colour)
		else:
			face(a, along, over / 2 + up, picture, colour)
			face(a + over + along, -along, -over / 2 + up, picture, colour)
		for end: Vector3 in [a, a + along]:  # the gables, both ways round
			for turn: Array in [[end, end + over], [end + over, end]]:
				var p: Vector3 = turn[0]
				var q: Vector3 = turn[1]
				var c := Color(Grey3D.GREY.x, Grey3D.GREY.y, Grey3D.GREY.z, 0.5 / 64.0)
				var n := ((q - p).cross(end + over / 2 + up - p)).normalized() * -1.0
				for v: Vector3 in [p, q, end + over / 2 + up]:
					at.append(v)
					way.append(n)
					tangent.append_array([1.0, 0.0, 0.0, 1.0])
					tone.append(c)
					uv.append(Vector2(v.x + v.z, v.y) / 3.0)

	func mesh() -> ArrayMesh:
		var m := ArrayMesh.new()
		if at.is_empty():
			return m
		var a := []
		a.resize(Mesh.ARRAY_MAX)
		a[Mesh.ARRAY_VERTEX] = at
		a[Mesh.ARRAY_NORMAL] = way
		a[Mesh.ARRAY_TANGENT] = tangent
		a[Mesh.ARRAY_COLOR] = tone
		a[Mesh.ARRAY_TEX_UV] = uv
		m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
		return m

	## `shape`: things of one shape share their mesh, so that they can be drawn together (Still3D).
	func node(shape := 0) -> MeshInstance3D:
		var mi := MeshInstance3D.new()
		if shape != 0 and not _shapes.has(shape):
			_shapes[shape] = mesh()
		mi.mesh = _shapes[shape] if shape != 0 else mesh()
		mi.material_override = Grey3D.material()
		return mi


## One flat square per cell, with a plain block for every tree and rock.
class Ground extends WorldLayer3D:
	const ROWS := 4  # rows of cells in one go

	var _nodes := {}  # chunk -> MeshInstance3D
	var _half := {}  # chunk -> [Faces, next row]

	func load_chunk(chunk: Vector2i) -> bool:
		var n := world.chunk_size
		var origin := chunk * n
		if not _half.has(chunk):
			_half[chunk] = [Faces.new(), 0]
		var f: Faces = _half[chunk][0]
		var from: int = _half[chunk][1]
		for y in range(from, mini(n, from + ROWS)):
			for x in n:
				_cell(f, origin + Vector2i(x, y), Vector3(x, 0, y))
		_half[chunk][1] = from + ROWS
		if from + ROWS < n:
			return false
		_half.erase(chunk)
		free_node(chunk)
		var mi := f.node()
		mi.position = Iso3D.at(origin) - Vector3(0.5, 0.0, 0.5)
		add_child(mi)
		_nodes[chunk] = mi
		return true

	func _cell(f: Faces, cell: Vector2i, at: Vector3) -> void:
		var about: Array = GROUND.get(world.view_tile(cell), OTHER)
		at.y = Iso3D.up_of_px(world.generator.height_at(cell) * Heights.level_px())
		f.face(at, Vector3.RIGHT, Vector3.BACK, about[0], about[1])
		if at.y > 0.0:  # the two sides of a raised cell that can be seen
			f.face(at + Vector3.BACK, Vector3.RIGHT, Vector3.DOWN * at.y, "cliff", GREY)
			f.face(at + Vector3(1, 0, 1), Vector3.FORWARD, Vector3.DOWN * at.y, "cliff", GREY)
		if float(about[2]) > 0.0:
			var wide: float = about[3]
			f.block(at + Vector3((1.0 - wide) / 2.0, 0, (1.0 - wide) / 2.0), Vector3(wide, about[2], wide), "bark" if wide < 0.5 else "cliff", GREY)

	func free_node(chunk: Vector2i) -> void:
		if _nodes.has(chunk):
			(_nodes[chunk] as Node).queue_free()
			_nodes.erase(chunk)

	func free_chunk(chunk: Vector2i) -> void:
		_half.erase(chunk)
		free_node(chunk)

	func refresh(chunk: Vector2i, _rect: Rect2i) -> void:
		_half.erase(chunk)
		while not load_chunk(chunk):
			pass

	func is_ready(chunk: Vector2i) -> bool:
		return _nodes.has(chunk)

	func finish() -> void:
		Grey3D.drop_material()


## A plain block with a roof for a building that has neither a finished set nor pieces in the kit (SetLayer): the same functions as SetNode.
class Block extends Node3D:
	const HIGH := 0.3

	var b := {}
	var state := "closed"
	var lamps := 1.0
	var strength := {"A": 1.0, "B": 1.0, "C": 1.0}
	var by_itself := false
	var veil := 0.0
	var hole := 0.0
	var hero := Vector3.INF
	var _parts := {}  # whole, low -> MeshInstance3D
	var _grid: LightGrid
	var _lamp := -1  # the light before the door

	func setup(building: Dictionary, up: float) -> void:
		b = building
		var r: Rect2i = b.rect
		position = Iso3D.at(r.position, up) - Vector3(0.5, 0.0, 0.5)
		var high := STOREY * maxi(1, int(b.get("box_stories", b.get("stories", 1))))
		var size := Vector2(r.size)
		var whole := Faces.new()
		whole.block(Vector3(0.05, 0, 0.05), Vector3(size.x - 0.1, high, size.y - 0.1), "plaster", GREY)
		whole.roof(Vector3(-0.2, high, -0.2), size + Vector2(0.4, 0.4), "slate", GREY)
		var low := Faces.new()
		low.block(Vector3.ZERO, Vector3(size.x, 0.02, size.y), "planks", GREY)
		low.block(Vector3.ZERO, Vector3(size.x, high, 0.2), "plaster", GREY)
		low.block(Vector3.ZERO, Vector3(0.2, high, size.y), "plaster", GREY)
		if b.has("door"):
			var d := Vector2((b.door as Vector2i) - r.position)
			var flat: bool = int(d.y) == r.size.y - 1 or int(d.y) == 0
			var mark := Vector3(d.x + 0.2, 0, d.y + 0.06) if flat else Vector3(d.x + 0.06, 0, d.y + 0.2)
			whole.block(mark, Vector3(0.6, 1.5, 0.9) if flat else Vector3(0.9, 1.5, 0.6), "oak", GREY)
		_parts = {"whole": whole.node(), "low": low.node()}
		for n: Node3D in _parts.values():
			add_child(n)
		_parts.low.visible = false

	## Its walls with a gap at the door, and a lamp before it.
	func join(grid: LightGrid) -> void:
		_grid = grid
		var r: Rect2i = b.rect
		var o := Vector2(position.x, position.z)
		var size := Vector2(r.size)
		var walls: Array[Rect2] = []
		var gap := Vector2((b.door as Vector2i) - r.position) if b.has("door") else Vector2(-9, -9)
		for side: Array in [[Rect2(0, 0, size.x, HIGH), gap.y == 0.0], [Rect2(0, size.y - HIGH, size.x, HIGH), gap.y == size.y - 1.0]]:
			var q: Rect2 = side[0]
			if side[1]:
				walls.append(Rect2(o + q.position, Vector2(gap.x, HIGH)))
				q = Rect2(gap.x + 1.0, q.position.y, size.x - gap.x - 1.0, HIGH)
			walls.append(Rect2(o + q.position, q.size))
		var done := walls.size() > 2
		for side: Array in [[Rect2(0, 0, HIGH, size.y), gap.x == 0.0 and not done], [Rect2(size.x - HIGH, 0, HIGH, size.y), gap.x == size.x - 1.0 and not done]]:
			var q: Rect2 = side[0]
			if side[1]:
				walls.append(Rect2(o + q.position, Vector2(HIGH, gap.y)))
				q = Rect2(q.position.x, gap.y + 1.0, HIGH, size.y - gap.y - 1.0)
			walls.append(Rect2(o + q.position, q.size))
		grid.set_walls(self, walls)
		if b.has("door_front"):
			var at := Iso3D.at(b.door_front)
			_lamp = grid.add(Vector2(at.x, at.z), Color.BLACK, 4.5)

	func _exit_tree() -> void:
		if _grid != null and is_queued_for_deletion():
			_grid.clear_walls(self)
			_grid.remove(_lamp)

	func storey() -> float:
		return STOREY

	func eave() -> float:
		return STOREY * maxi(1, int(b.get("box_stories", b.get("stories", 1))))

	func raised() -> float:
		return 0.0

	func prepare() -> void:
		pass

	func prepared() -> bool:
		return true

	func busy() -> bool:
		return false

	func open(to: String) -> void:
		state = to
		_parts.whole.visible = to == "closed"
		_parts.low.visible = to != "closed"
		_parts.low.position.y = STOREY if to == "up_in" else 0.0  # (the same bare room one storey up)

	func step(_delta: float) -> void:
		_parts.whole.set_instance_shader_parameter("dissolve", veil)
		_parts.whole.set_instance_shader_parameter("hole", hole)
		if _grid != null and _lamp >= 0:
			_grid.tint(_lamp, KitLight.CANDLE.srgb_to_linear() * (1.6 * lamps * float(strength.B)))


## Walls as blocks; everything loose as a small box.
class Things extends WorldLayer3D:
	func wants(kind: String) -> bool:
		return kind in ["wall", "prop", "kerb", "pier"]

	func add_item(item: Dictionary) -> Variant:
		var d: Dictionary = item.data
		var f := Faces.new()
		var from: Vector2i = item.cell
		match item.kind:
			"wall":
				from = (d.rect as Rect2i).position
				f.block(Vector3(0, -UNDER, 0), Vector3(d.rect.size.x, 3.4 + UNDER, d.rect.size.y), "castle", GREY)
			"kerb":
				f.block(Vector3(0.05, 0, 0.05), Vector3(0.9, 0.12, 0.9), "castle", GREY)
			"pier":
				return null  # (its shape is told in S5; the planks are water in the ground)
			_:
				var wide := 0.6 * maxi(1, int(d.get("size", 1)))
				if String(d.get("kind", "")).contains("fence"):
					f.block(Vector3(0.0, 0, 0.42), Vector3(1.0, 0.8, 0.16), "oak", GREY)
				else:
					f.block(Vector3(0.5 - wide / 2, 0, 0.5 - wide / 2), Vector3(wide, 0.7, wide), "oak", GREY)
		var mi := f.node(hash([f.at, f.uv]))
		if item.kind == "wall" and DesertCity.at(world.generator, from):
			mi.material_override = Grey3D.sand_material()
		mi.position = Iso3D.place(from, Iso3D.up_of_px(world.generator.height_at(from) * Heights.level_px())) - Vector3(0.5, 0.0, 0.5)
		add_child(mi)
		return mi
