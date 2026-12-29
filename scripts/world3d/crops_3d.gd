class_name Crops3D
extends RefCounted
## What stands on the fields (docs/plans/world_rebuild, S3-13; the owner's two pictures of a farm): ripe wheat, waist high and so close that
## no ground shows. Per chunk two pictures: the stalks (one MultiMesh of tufts) and the mass below their ears (one sheet with sides).
## Which cell is a field, and of what, the town knows (SettlementTown.field_cells); the look is made by shaders/world3d/crop.gdshader.

const WHEAT := 0  # as SettlementTown._make_fields numbers them
const HIGH := 0.92  # units, to the ears
const MASS := 0.60  # units: the sheet below them
const INSET := 0.20  # units from the border of the field to the first stalks
const INNER := 8  # tufts on a cell
const RIM := 7  # tufts more along each side of a cell where the field ends
const EARS := 5  # stalks of a tuft

static var _tufts: Array[ArrayMesh] = []
static var _stuff: ShaderMaterial


static func fields(gen: WorldGenerator, area: Rect2i) -> Dictionary:
	for c: Vector2i in [area.get_center(), area.position, area.end - Vector2i.ONE, Vector2i(area.position.x, area.end.y - 1), Vector2i(area.end.x - 1, area.position.y)]:
		var town := TerrainArt.town_at(gen, c)
		if town != null and not town.field_cells.is_empty():
			return town.field_cells
	return {}


## The crops inside `area` (cells) as one node, places counted from the middle of the area's first cell, or null.
static func lay(gen: WorldGenerator, area: Rect2i, foot: Callable) -> Node3D:
	var on := fields(gen, area)
	var cells: Array[Vector2i] = []
	for y in range(area.position.y, area.end.y):
		for x in range(area.position.x, area.end.x):
			if _is(on, Vector2i(x, y)):
				cells.append(Vector2i(x, y))
	if cells.is_empty():
		return null
	var share := lerpf(0.35, 1.0, float(Quality3D.now.get("grass", 1.0)))
	var inner := PackedFloat32Array()
	var rim := PackedFloat32Array()
	var sheet := {"at": PackedVector3Array(), "n": PackedVector3Array(), "uv": PackedVector2Array(), "idx": PackedInt32Array()}
	for c in cells:
		var up: float = foot.call(Vector2(c) + Vector2(0.5, 0.5))
		var o := Vector2(c - area.position) - Vector2(0.5, 0.5)
		var dice := hash(c)
		var first := Vector2(float(dice & 0xFFFF), float((dice >> 16) & 0xFFFF)) / 65536.0
		for k in ceili(INNER * share):
			var q := Vector2(fposmod(first.x + k * 0.7548777, 1.0), fposmod(first.y + k * 0.5698403, 1.0))
			if _free(on, c, q):
				_add(inner, o + q, up, fposmod(first.x * 7.3 + k * 0.618034, 1.0), 1.0)
		for way: Vector2i in [Vector2i.RIGHT, Vector2i.DOWN, Vector2i.LEFT, Vector2i.UP]:
			if _is(on, c + way):
				continue
			var seen := way.x + way.y > 0
			for k in ceili(RIM * share * (1.0 if seen else 0.5)):
				var s := (k + fposmod(first.x * 3.1 + k * 0.618034, 1.0)) / (RIM * share * (1.0 if seen else 0.5))
				var q := Vector2(0.5, 0.5) + Vector2(way) * (0.5 - INSET + 0.05 * sin(k * 2.7 + first.y * 9.0)) + Vector2(way.y, way.x).abs() * (s - 0.5)
				if _free(on, c, q, 0.10):
					_add(rim, o + q, up, fposmod(first.y * 5.1 + k * 0.618034, 1.0), 0.90)
		_sheet(sheet, on, c, o, up)
	var node := Node3D.new()
	node.name = "Crops"
	for list: PackedFloat32Array in [inner, rim]:
		if not list.is_empty():
			node.add_child(_many(list, tuft(int(list == rim)), area.size))
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = sheet.at
	arrays[Mesh.ARRAY_NORMAL] = sheet.n
	arrays[Mesh.ARRAY_TEX_UV] = sheet.uv
	var what := PackedFloat32Array()
	what.resize((sheet.at as PackedVector3Array).size() * 4)
	what.fill(9.0)
	arrays[Mesh.ARRAY_CUSTOM0] = what
	arrays[Mesh.ARRAY_INDEX] = sheet.idx
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
	var mi := MeshInstance3D.new()
	mi.name = "Mass"
	mi.mesh = mesh
	mi.material_override = stuff()
	node.add_child(mi)
	return node


static func stuff() -> ShaderMaterial:
	if _stuff == null:
		_stuff = ShaderMaterial.new()
		_stuff.shader = preload("res://shaders/world3d/crop.gdshader")
	return _stuff


static func _is(on: Dictionary, c: Vector2i) -> bool:
	return on.has(c) and int(on[c][0]) == WHEAT


## Is a place in a cell far enough from the border of the field?
static func _free(on: Dictionary, c: Vector2i, q: Vector2, least := INSET) -> bool:
	for dx in range(-1, 2):
		for dy in range(-1, 2):
			var by := Vector2i(dx, dy)
			var far := Vector2(maxf(0.0, dx * (0.5 - q.x) + 0.5 if dx != 0 else 0.0), maxf(0.0, dy * (0.5 - q.y) + 0.5 if dy != 0 else 0.0))
			if by != Vector2i.ZERO and maxf(far.x, far.y) < least and not _is(on, c + by):
				return false
	return true


static func _add(list: PackedFloat32Array, q: Vector2, up: float, dice: float, high: float) -> void:
	list.append_array([1.0, 0.0, 0.0, q.x, 0.0, 1.0, 0.0, up, 0.0, 0.0, 1.0, q.y, HIGH * high * (0.94 + 0.12 * dice), dice, 1.0, 0.0])


## The sheet of one cell: four squares on top, and a side down to the ground where the field ends.
static func _sheet(s: Dictionary, on: Dictionary, c: Vector2i, o: Vector2, up: float) -> void:
	for y in 2:
		for x in 2:
			var corners: Array[Vector3] = []
			for d: Vector2i in [Vector2i(0, 0), Vector2i(1, 0), Vector2i(1, 1), Vector2i(0, 1)]:
				corners.append(_corner(on, c * 2 + Vector2i(x, y) + d, c, o, up))
			_square(s, corners, Vector3.UP, [1.0, 1.0, 1.0, 1.0])
			for e in 4:
				var way: Vector2i = [Vector2i.UP, Vector2i.RIGHT, Vector2i.DOWN, Vector2i.LEFT][e]
				if (way == Vector2i.UP and y == 0 or way == Vector2i.DOWN and y == 1 or way == Vector2i.LEFT and x == 0 or way == Vector2i.RIGHT and x == 1) and way.x + way.y > 0 and not _is(on, c + way):
					var a := corners[e]
					var b := corners[(e + 1) % 4]
					_square(s, [a, b, Vector3(b.x, up, b.z), Vector3(a.x, up, a.z)], Vector3(way.x, 0.35, way.y), [0.92, 0.92, 0.0, 0.0])


## A corner of the sheet, on the net of half cells: drawn in where the field ends there, and never quite level.
static func _corner(on: Dictionary, h: Vector2i, c: Vector2i, o: Vector2, up: float) -> Vector3:
	var pull := Vector2.ZERO
	for d: Vector2i in [Vector2i(-1, -1), Vector2i(0, -1), Vector2i(-1, 0), Vector2i(0, 0)]:
		if not _is(on, Vector2i((h.x + d.x) >> 1, (h.y + d.y) >> 1)):
			pull -= Vector2(d) * 2.0 + Vector2.ONE
	var dice := hash(h)
	var one := float(dice & 0xFFFF) / 65536.0
	var two := float((dice >> 16) & 0xFFFF) / 65536.0
	var p := Vector2(h) * 0.5 - Vector2(c) + o + Vector2(signf(pull.x), signf(pull.y)) * (INSET + 0.05 + 0.08 * one)
	return Vector3(p.x, up + MASS * (0.86 + 0.28 * two), p.y)


static func _square(s: Dictionary, corners: Array, n: Vector3, up: Array) -> void:
	var first: int = s.at.size()
	for i in 4:
		s.at.append(corners[i])
		s.n.append(n.normalized())
		s.uv.append(Vector2(0.0, up[i]))
	s.idx.append_array([first, first + 1, first + 2, first, first + 2, first + 3])


static func _many(list: PackedFloat32Array, mesh: ArrayMesh, size: Vector2i) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = mesh
	mm.instance_count = list.size() / 16
	mm.buffer = list
	var least := list[7]
	mm.custom_aabb = AABB(Vector3(-1.0, least - 1.0, -1.0), Vector3(size.x + 1.0, 3.5, size.y + 1.0))
	var node := MultiMeshInstance3D.new()
	node.multimesh = mm
	node.material_override = stuff()
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF  # (the mass below them does it)
	return node


## 0: a tuft inside the field, its stalks begin in the mass; 1: one at its rim, with whole stalks and leaves.
static func tuft(what: int) -> ArrayMesh:
	if _tufts.is_empty():
		_tufts = [_made(false), _made(true)]
	return _tufts[what]


static func _made(whole: bool) -> ArrayMesh:
	var rng := RandomNumberGenerator.new()
	rng.seed = 11
	var at := PackedVector3Array()
	var uv := PackedVector2Array()
	var uv2 := PackedVector2Array()
	var more := PackedFloat32Array()
	var idx := PackedInt32Array()
	for i in EARS:
		var foot := Vector2.from_angle(i * 2.39996) * (0.20 if not whole else 0.13) * sqrt((i + 0.5) / EARS)
		var own := Vector2(rng.randf(), rng.randf())
		var parts := [[1.0, 0.0, [[0, 0], [-1, 0.42], [1, 0.42], [0, 1]], [0, 1, 2, 1, 3, 2]],
			[0.0, 0.0 if whole else 0.5, [[-1, 0], [1, 0], [0, 1]], [0, 1, 2]]]
		if not whole and i % 2 == 1:
			parts.pop_back()
		if i % 3 == 0:
			parts.append([3.0, -0.6 + 0.6 * i, [[-1, 0], [1, 0], [0, 1]], [0, 1, 2]])
		if whole:
			parts.append([2.0, 0.0, [[-1, 0], [1, 0], [0, 1]], [0, 1, 2]])
		for p: Array in parts:
			var first := at.size()
			for q: Array in p[2]:
				at.append(Vector3(foot.x, 0.0, foot.y))
				uv.append(Vector2(q[0], q[1]))
				uv2.append(own)
				more.append_array([p[0], p[1], 0.0, 0.0])
			for k: int in p[3]:
				idx.append(first + k)
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = at
	arrays[Mesh.ARRAY_TEX_UV] = uv
	arrays[Mesh.ARRAY_TEX_UV2] = uv2
	arrays[Mesh.ARRAY_CUSTOM0] = more
	arrays[Mesh.ARRAY_INDEX] = idx
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
	return m
