class_name Crops3D
extends RefCounted
## What stands on the fields (docs/plans/world_rebuild, S3-13; the owner's two pictures of a farm): ripe wheat, waist high and so close that
## no ground shows. Every field is a bed of earth that lies higher than the lawn (shaders/world3d/earth.gdshader: ridges, a crumbling bank, clods); the
## grass along it is Grass3D's. Per chunk: the bed, tufts, which are pictures of modelled ears (tools/world3d/fine/wheat.py), whole ones at the rim of
## the field, and the mass below their ears (one sheet with sides).
## Which cell is a field, and of what, the town knows (SettlementTown.field_cells); the look is made by shaders/world3d/crop.gdshader.

const WHEAT := 0  # as SettlementTown._make_fields numbers them
const MASS := 0.50  # units: the sheet below them
const INSET := 0.36  # units from the border of the field to the first stalks
const INNER := 7  # tufts on a cell
const RIM := 4  # tufts more along each side of a cell where the field ends
const LOW := 0.42  # where the picture of a tuft inside the field begins
const PICTURES := 8  # of wheat; four of maize follow, and four of cabbages
const CORN := 3
const RIDGES := 0.17  # units: how high the plants stand that grow on the ridges (as earth.gdshader has them: every half cell)
const BANK := 0.13  # units from the border of a field's cells to the foot of its bank (earth.gdshader has these three too)
const SLOPE := 0.20
const RISE := 0.15  # units: how high one stands on it, between its ridges and its furrows
const FINE := 8  # steps across a cell of the bed
const ALONG := 2  # and along its ridges, where no edge is near

static var _cards := {}  # low, or what -> mesh
static var _stuff: ShaderMaterial
static var _earth: ShaderMaterial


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
	var bare := on.keys().filter(func(c: Vector2i) -> bool: return area.has_point(c) and not _is(on, c))
	if cells.is_empty() and bare.is_empty():
		return null
	var share := lerpf(0.35, 1.0, float(Quality3D.now.get("grass", 1.0)))
	var inner := PackedFloat32Array()
	var rim := PackedFloat32Array()
	var sheet := {"at": PackedVector3Array(), "n": PackedVector3Array(), "uv": PackedVector2Array(), "idx": PackedInt32Array()}
	for c in cells:
		var up: float = foot.call(Vector2(c) + Vector2(0.5, 0.5)) + RISE
		var o := Vector2(c - area.position) - Vector2(0.5, 0.5)
		var dice := hash(c)
		var first := Vector2(float(dice & 0xFFFF), float((dice >> 16) & 0xFFFF)) / 65536.0
		for k in ceili(INNER * share):
			var q := Vector2(fposmod(first.x + k * 0.7548777, 1.0), fposmod(first.y + k * 0.5698403, 1.0))
			if _free(on, c, q):
				_add(inner, o + q, up, fposmod(first.x * 7.3 + k * 0.618034, 1.0), 1.0, -1, 0.0)
		for way: Vector2i in [Vector2i.RIGHT, Vector2i.DOWN, Vector2i.LEFT, Vector2i.UP]:
			if _is(on, c + way):
				continue
			var seen := way.x + way.y > 0  # (the far sides show their ears alone)
			var many := ceili(RIM * share) if seen else 2
			for k in many:
				var s := (k + fposmod(first.x * 3.1 + k * 0.618034, 1.0)) / many
				var q := Vector2(0.5, 0.5) + Vector2(way) * (0.5 - INSET + 0.09 * sin(k * 2.7 + first.y * 9.0)) + Vector2(way.y, way.x).abs() * (s - 0.5)
				if _free(on, c, q, 0.08):
					_add(rim, o + q, up, fposmod(first.y * 5.1 + k * 0.618034, 1.0), 0.95, -1, 1.0)
		_sheet(sheet, on, c, o, up)
	var node := Node3D.new()
	node.name = "Crops"
	_bed(node, on, cells, bare, area, foot)
	var rows := {true: PackedFloat32Array(), false: PackedFloat32Array()}  # maize, cabbages
	for c: Vector2i in bare:
		_row(rows[int(on[c][0]) == CORN], on, c, Vector2(c - area.position) - Vector2(0.5, 0.5), foot.call(Vector2(c) + Vector2(0.5, 0.5)) + RIDGES)
	for tall: bool in rows:
		if not (rows[tall] as PackedFloat32Array).is_empty():
			node.add_child(_many(rows[tall], card(0.0, 0.92 if tall else 0.40), area.size))
	for list: PackedFloat32Array in [inner, rim]:
		if not list.is_empty():
			node.add_child(_many(list, card(0.0 if list == rim else LOW), area.size))
	if cells.is_empty():
		return node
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


## The plants of one cell, in rows on its ridges, clear of the bank.
static func _row(list: PackedFloat32Array, on: Dictionary, c: Vector2i, o: Vector2, up: float) -> void:
	var tall := int(on[c][0]) == CORN
	var many := 3 if tall and _around(on, c) != 0 else 2  # (inside a field of maize leaf stands to leaf)
	for r in 2:
		for k in many:
			var dice := fposmod(float(hash(c * 7 + Vector2i(r, k)) & 0xFFFFFF) * 0.000321, 1.0)
			var s := (k + 0.5 + (dice - 0.5) * 0.30) / many
			var a := r * 0.5 + 0.03 * sin(dice * 40.0)
			var q := Vector2(a, s) if bool(on[c][1]) else Vector2(s, a)
			if _inside(on, Vector2(c) + q.clampf(0.0, 0.999)) < BANK + SLOPE + 0.06:
				continue
			_add(list, o + q, up, dice, 1.0 if tall else 1.28, (8 if tall else 12) + int(dice * 613.0) % 4, 1.0)


## What is a field in the town a cell lies in.
static func field_cells(gen: WorldGenerator, cell: Vector2i) -> Dictionary:
	var town := TerrainArt.town_at(gen, cell)
	return town.field_cells if town != null else {}


## Is this cell a field, or does it lie beside one?
static func by_field(gen: WorldGenerator, cell: Vector2i) -> bool:
	var on := field_cells(gen, cell)
	return not on.is_empty() and _around(on, cell, true) < 256


static func _wander(p: Vector2) -> float:
	var c := Vector2(fposmod(p.x, 1024.0), fposmod(p.y, 1024.0))
	return 0.045 * sin(c.x * 1.9 + 1.4 * sin(c.y * 1.3)) + 0.045 * sin(c.y * 2.2 + 1.2 * sin(c.x * 1.5))


## How far inside a field a place lies, up to 0.9 units. 0 outside.
static func _inside(on: Dictionary, place: Vector2) -> float:
	var c := Vector2i(place.floor())
	if not on.has(c):
		return 0.0
	var q := place - Vector2(c)
	var d := 0.9
	for y in range(-1, 2):
		for x in range(-1, 2):
			if (x != 0 or y != 0) and not on.has(c + Vector2i(x, y)):
				d = minf(d, Vector2([q.x, 0.0, 1.0 - q.x][x + 1], [q.y, 0.0, 1.0 - q.y][y + 1]).length())
	return d


## Does the bed cover this place, so that no grass grows there? (On its foot some does.)
static func in_earth(on: Dictionary, place: Vector2) -> bool:
	return _inside(on, place) > BANK + 0.05 + _wander(place)


## How much higher than the land one stands here, on the bed of a field.
static func rise(gen: WorldGenerator, place: Vector2) -> float:
	var on := field_cells(gen, Vector2i(place.floor()))
	if on.is_empty():
		return 0.0
	return RISE * smoothstep(BANK - 0.05, BANK + SLOPE, _inside(on, place))


## Which of the eight neighbours of a cell are no field (as bits). `or_field`: 256 when none of the nine is one.
static func _around(on: Dictionary, c: Vector2i, or_field := false) -> int:
	var gone := 0
	var bit := 0
	for y in range(-1, 2):
		for x in range(-1, 2):
			if x != 0 or y != 0:
				if not on.has(c + Vector2i(x, y)):
					gone |= 1 << bit
				bit += 1
	return 256 if or_field and gone == 255 and not on.has(c) else gone


## The earth of the fields of one chunk, and the clods on it. Under standing wheat only its edge is seen.
static func _bed(node: Node3D, on: Dictionary, wheat: Array[Vector2i], bare: Array, area: Rect2i, foot: Callable) -> void:
	var edge := PackedFloat32Array()
	var across := PackedFloat32Array()  # cells inside, with ridges along x
	var along := PackedFloat32Array()  # and along y
	var rough := PackedFloat32Array()  # under maize, where hardly any is seen
	var clods := PackedFloat32Array()
	var all := []
	all.append_array(wheat)
	all.append_array(bare)
	for c: Vector2i in all:
		var gone := _around(on, c)
		var grown := _is(on, c)
		if grown and gone == 0:
			continue
		var up: float = foot.call(Vector2(c) + Vector2(0.5, 0.5))
		var o := Vector2(c - area.position) - Vector2(0.5, 0.5)
		var down := float(bool(on[c][1]))
		(edge if gone != 0 else rough if int(on[c][0]) == CORN else (along if down > 0.5 else across)).append_array([1.0, 0.0, 0.0, o.x, 0.0, 1.0, 0.0, up, 0.0, 0.0, 1.0, o.y, float(gone), down, 0.0, 0.0])
		var dice := hash(c + Vector2i(31, 7))
		var first := Vector2(float(dice & 0xFFFF), float((dice >> 16) & 0xFFFF)) / 65536.0
		var places: Array[Vector2] = []
		if not grown:
			for k in 1:
				places.append(Vector2(fposmod(first.x + k * 0.7548777, 1.0), fposmod(first.y + k * 0.5698403, 1.0)))
		for way: Vector2i in [Vector2i.RIGHT, Vector2i.DOWN, Vector2i.LEFT, Vector2i.UP]:
			if on.has(c + way):
				continue
			for k in 3 if way.x + way.y > 0 else 1:  # what has rolled down the bank
				var die := fposmod(first.x * 5.3 + k * 0.618034 + way.x * 0.37, 1.0)
				var s := fposmod(first.y * 3.7 + k * 0.754878 + way.y * 0.21, 1.0)
				var q := Vector2(0.5, 0.5) + Vector2(way) * (0.5 - BANK - 0.16 * die + 0.05) + Vector2(way.y, way.x).abs() * (s - 0.5)
				places.append(q - Vector2(way) * _wander(Vector2(c) + q))
		for k in places.size():
			var q := places[k].clamp(Vector2(0.01, 0.01), Vector2(0.99, 0.99))
			var die := fposmod(first.x * 3.9 + k * 0.618034, 1.0)
			var b := Basis(Vector3.UP, die * 40.0) * Basis(Vector3.RIGHT, die * 17.0)
			clods.append_array([b.x.x, b.y.x, b.z.x, o.x + q.x, b.x.y, b.y.y, b.z.y, up, b.x.z, b.y.z, b.z.z, o.y + q.y,
				float(gone), down, lerpf(0.026, 0.066, die * die), fposmod(die * 31.0, 1.0)])
	for one: Array in [[edge, _cell_mesh(FINE, FINE)], [across, _cell_mesh(ALONG, FINE)], [along, _cell_mesh(FINE, ALONG)], [rough, _cell_mesh(4, 4)], [clods, _clod_mesh()]]:
		if not (one[0] as PackedFloat32Array).is_empty():
			var mi := _many(one[0], one[1], area.size)
			mi.material_override = earth()
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF  # (so low: the grass at its foot is drawn darker instead)
			node.add_child(mi)


static func earth() -> ShaderMaterial:
	if _earth == null:
		_earth = ShaderMaterial.new()
		_earth.shader = preload("res://shaders/world3d/earth.gdshader")
		_earth.set_shader_parameter("tiles", load(Ground3D.TILE % "shape"))
		_earth.set_shader_parameter("tiles_albedo", load(Ground3D.TILE % "albedo"))
	return _earth


static func _cell_mesh(wide: int, deep: int) -> ArrayMesh:
	var what := Vector2i(wide, deep)
	if _cards.has(what):
		return _cards[what]
	var at := PackedVector3Array()
	var n := PackedVector3Array()
	var idx := PackedInt32Array()
	for y in deep + 1:
		for x in wide + 1:
			at.append(Vector3(float(x) / wide, 0.0, float(y) / deep))
			n.append(Vector3.UP)
			if x < wide and y < deep:
				var k := y * (wide + 1) + x
				idx.append_array([k, k + 1, k + wide + 2, k, k + wide + 2, k + wide + 1])
	return _keep(what, at, n, idx)


## A lump of earth: a ball of twenty faces, squeezed and dented.
static func _clod_mesh() -> ArrayMesh:
	if _cards.has("clod"):
		return _cards["clod"]
	var g := (1.0 + sqrt(5.0)) / 2.0
	var at := PackedVector3Array()
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	for p: Vector3 in [Vector3(-1, g, 0), Vector3(1, g, 0), Vector3(-1, -g, 0), Vector3(1, -g, 0), Vector3(0, -1, g), Vector3(0, 1, g), Vector3(0, -1, -g), Vector3(0, 1, -g),
			Vector3(g, 0, -1), Vector3(g, 0, 1), Vector3(-g, 0, -1), Vector3(-g, 0, 1)]:
		at.append(p.normalized() * Vector3(1.15, 0.8, 0.95) * rng.randf_range(0.78, 1.18))
	var n := PackedVector3Array()
	for p in at:
		n.append(p.normalized())
	# (the engine's fronts go round the other way than the usual list of an icosahedron)
	var idx := PackedInt32Array([0, 5, 11, 0, 1, 5, 0, 7, 1, 0, 10, 7, 0, 11, 10, 1, 9, 5, 5, 4, 11, 11, 2, 10, 10, 6, 7, 7, 8, 1,
		3, 4, 9, 3, 2, 4, 3, 6, 2, 3, 8, 6, 3, 9, 8, 4, 5, 9, 2, 11, 4, 6, 10, 2, 8, 7, 6, 9, 1, 8])
	return _keep("clod", at, n, idx)


static func _keep(what: Variant, at: PackedVector3Array, n: PackedVector3Array, idx: PackedInt32Array) -> ArrayMesh:
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = at
	arrays[Mesh.ARRAY_NORMAL] = n
	arrays[Mesh.ARRAY_INDEX] = idx
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	_cards[what] = m
	return m


static func stuff() -> ShaderMaterial:
	if _stuff == null:
		_stuff = ShaderMaterial.new()
		_stuff.shader = preload("res://shaders/world3d/crop.gdshader")
		_stuff.set_shader_parameter("tufts", load("res://assets/world3d/crops/wheat.png"))
		_stuff.set_shader_parameter("tufts_nrm", load("res://assets/world3d/crops/wheat_nrm.png"))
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


static func _add(list: PackedFloat32Array, q: Vector2, up: float, dice: float, size: float, picture: int, rim: float) -> void:
	list.append_array([1.0, 0.0, 0.0, q.x, 0.0, 1.0, 0.0, up, 0.0, 0.0, 1.0, q.y, size * (0.92 + 0.16 * dice), dice,
		float(picture if picture >= 0 else int(dice * 997.0) % PICTURES), rim])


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


## A picture of a tuft from `low` (share of its height) up: bands that can bend.
static func card(low: float, top := 0.92) -> ArrayMesh:
	var what := Vector2(low, top)
	if _cards.has(what):
		return _cards[what]
	var bands := 1 if top < 0.5 else 2
	var at := PackedVector3Array()
	var uv := PackedVector2Array()
	var idx := PackedInt32Array()
	for i in bands + 1:
		for x in 2:
			at.append(Vector3(x - 0.5, i, 0.0))
			uv.append(Vector2(x, lerpf(low, top, float(i) / bands)))  # (nothing reaches the top of the picture)
		if i < bands:
			var k := i * 2
			idx.append_array([k, k + 1, k + 3, k, k + 3, k + 2])
	var none := PackedFloat32Array()
	none.resize(at.size() * 4)
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = at
	arrays[Mesh.ARRAY_TEX_UV] = uv
	arrays[Mesh.ARRAY_CUSTOM0] = none
	arrays[Mesh.ARRAY_INDEX] = idx
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays, [], {}, Mesh.ARRAY_CUSTOM_RGBA_FLOAT << Mesh.ARRAY_FORMAT_CUSTOM0_SHIFT)
	_cards[what] = m
	return m
