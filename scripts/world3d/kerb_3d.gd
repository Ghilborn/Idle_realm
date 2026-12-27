class_name Kerb3D
extends WorldLayer3D
## The kerb of the town roads and grass islands (docs/plans/world_rebuild/stages/stage_2.md S2-41): the 2D game's cream stones in two courses,
## each stone a body of its own with its length, height, worn edge and one plain colour, as the approved stairs have them.
## KerbLines says where it runs. One mesh a chunk, no picture of its own: the stones carry their colour in their corners and look at one
## grainless spot of the shared library. The camera never turns, so sides that face away from it are not made.
## As a layer of World3DView it follows Ground3D, which knows the lines and says when a chunk's are known (kerb_known).

const CHUNK := 16
const SPOT := Vector2(0.172, 0.047)  # the grainless spot: layer 0 of the library (plaster), as tools/world3d/kit/old_kit.py uses it
const SPOT_COLOUR := Color(0.558, 0.420, 0.244)  # what the library shows there (linear)
const NONE := Vector2i(1 << 30, 1 << 30)
const STEP_USEC := 300  # script time a frame for what the ground did again after the chunk was shown
const SUN_FROM := 4  # quality step
const AWAY := -0.69  # a worn edge whose side points so far away from the camera is hidden by its own stone
const SEEN := Vector2(0.70710678, 0.70710678)  # towards the camera, on the ground
const STRAIGHT := 0.99999  # the cosine of the angle between two joints whose stones lie in one line

var lines: KerbLines
var height_at := Callable()  # (place in cells) -> height of the ground there, 3D units. Not set: 0
var _chunks := {}
var _todo := {}  # chunk -> rows done
var _making := NONE
var _cast_for := -1
var _ground: Ground3D
var _material: ShaderMaterial
var _sand: ShaderMaterial  # the kerb of a desert city (DesertCity)

# what is being made
var _at := PackedVector3Array()
var _way := PackedVector3Array()
var _colour := PackedColorArray()
var _idx := PackedInt32Array()
var _corner := Vector2.ZERO

static var _tones: Array[Color] = []
static var _shares := PackedFloat32Array()


func _init() -> void:
	_material = SetLibrary.set_material()
	_material.set_shader_parameter("stored", false)
	if DesertCity.wanted():
		_sand = SetLibrary.set_material()
		_sand.set_shader_parameter("stored", false)
		_sand.set_shader_parameter("stone_hue", DesertCity.hue())
		_sand.set_shader_parameter("all_stone", true)


func setup(the_view: World3DView) -> void:
	super(the_view)
	for layer in view.layers:
		if layer is Ground3D:
			follow(layer)


## Lays the kerb wherever this ground has one.
func follow(the_ground: Ground3D) -> void:
	_ground = the_ground
	lines = the_ground.kerb
	height_at = the_ground.height_at
	the_ground.kerb_known.connect(func(chunk: Vector2i) -> void: _todo[chunk] = 0)


func wants(kind: String) -> bool:
	return kind == "kerb"  # (it takes its places from the ground's lines, not from the items)


func load_chunk(chunk: Vector2i) -> bool:
	return not _todo.has(chunk) or _work(chunk)


func free_chunk(chunk: Vector2i) -> void:
	_todo.erase(chunk)
	if _making == chunk:
		_making = NONE
	if _chunks.has(chunk):
		_chunks[chunk].queue_free()
		_chunks.erase(chunk)


func is_ready(chunk: Vector2i) -> bool:
	while _todo.has(chunk):  # (behind a loading screen)
		_work(chunk)
	return true


## So low a stone throws next to no shadow: from High on only.
static func _casts() -> GeometryInstance3D.ShadowCastingSetting:
	return GeometryInstance3D.SHADOW_CASTING_SETTING_ON if Quality3D.step >= SUN_FROM else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func step(_delta: float) -> void:
	if _cast_for != Quality3D.step:
		_cast_for = Quality3D.step
		for node: Node3D in _chunks.values():
			for part: Node in node.get_children():
				(part as MeshInstance3D).cast_shadow = _casts()
	var t0 := Time.get_ticks_usec()
	while not _todo.is_empty() and Time.get_ticks_usec() - t0 < STEP_USEC:
		_work(_making if _todo.has(_making) else _todo.keys()[0])


## Lays a row of a chunk's cells. True when all of it lies.
func _work(chunk: Vector2i) -> bool:
	if _making != chunk or int(_todo[chunk]) == 0:
		_begin(chunk)
		_making = chunk
		_todo[chunk] = 0
	var row: int = _todo[chunk]
	_todo[chunk] = row + 1
	if row < CHUNK:
		_row(chunk, row)
		return false
	if row == CHUNK:
		_rings(chunk)
		return false
	_todo.erase(chunk)
	_making = NONE
	_show(chunk, _made())
	return true


## A chunk's kerb is drawn in quarters, so that those outside the picture are left out.
func _show(chunk: Vector2i, m: ArrayMesh) -> void:
	if _chunks.has(chunk):
		_chunks[chunk].queue_free()
		_chunks.erase(chunk)
	if m == null:
		return
	var node := Node3D.new()
	node.position = Vector3(chunk.x * CHUNK - Iso3D.origin.x, 0.0, chunk.y * CHUNK - Iso3D.origin.y)
	add_child(node)
	_chunks[chunk] = node
	for quarter in _quarters():
		var part := MeshInstance3D.new()
		part.mesh = quarter
		part.material_override = _sand if _sand != null and DesertCity.at(world.generator, chunk * CHUNK + Vector2i(8, 8)) else _material
		part.cast_shadow = _casts()
		node.add_child(part)


## What has just been laid (_made), by the quarter of the chunk that each triangle begins in.
func _quarters() -> Array[ArrayMesh]:
	var all := [_at, _way, _colour, _idx]
	var idx: Array[PackedInt32Array] = [PackedInt32Array(), PackedInt32Array(), PackedInt32Array(), PackedInt32Array()]
	for i in range(0, _idx.size(), 3):
		var p := _at[_idx[i]]
		idx[int(p.x >= CHUNK / 2.0) + 2 * int(p.z >= CHUNK / 2.0)].append_array([_idx[i], _idx[i + 1], _idx[i + 2]])
	var out: Array[ArrayMesh] = []
	for own in idx:
		if own.is_empty():
			continue
		var now := {}
		_at = PackedVector3Array()
		_way = PackedVector3Array()
		_colour = PackedColorArray()
		_idx = PackedInt32Array()
		for k in own:
			if not now.has(k):
				now[k] = _at.size()
				_at.append(all[0][k])
				_way.append(all[1][k])
				_colour.append(all[2][k])
			_idx.append(now[k])
		out.append(_made())
	return out


## How high somebody at this place (cells) has to lift the feet: over the stones their height, falling to nothing a short step beside them.
func step_up(place: Vector2) -> float:
	if _ground == null or not _ground.by_kerb(place):
		return 0.0
	var best := KerbLines.nearest(lines, place)
	return best.y * (1.0 - smoothstep(0.10, 0.34, best.x))


func triangles(chunk: Vector2i) -> int:
	var n := 0
	for part: Node in (_chunks[chunk] as Node).get_children() if _chunks.has(chunk) else []:
		n += ((part as MeshInstance3D).mesh as ArrayMesh).surface_get_array_index_len(0) / 3
	return n


## The stones of a chunk as one mesh, null where none lie. Each stone belongs to the chunk its line's corner point lies in, those of a ring
## to the one their middle lies in.
func make(chunk: Vector2i) -> ArrayMesh:
	_making = NONE
	_begin(chunk)
	for y in CHUNK:
		_row(chunk, y)
	_rings(chunk)
	return _made()


func _begin(chunk: Vector2i) -> void:
	_at = PackedVector3Array()
	_way = PackedVector3Array()
	_colour = PackedColorArray()
	_idx = PackedInt32Array()
	_corner = Vector2(chunk * CHUNK)


func _row(chunk: Vector2i, y: int) -> void:
	for x in CHUNK:
		for s: Dictionary in lines.spans_at(chunk * CHUNK + Vector2i(x, y)):
			_lay(s, s.tall[0], s.tall[1], s.dice, s.ends)


func _rings(chunk: Vector2i) -> void:
	var here := Rect2(Vector2(chunk * CHUNK), Vector2.ONE * CHUNK)
	var high := float(KerbLines.cfg().high)
	for line in lines.rings_in(here):
		_lay(line, high, high, hash([line.at[0], 5]), [false, false], here)


func _made() -> ArrayMesh:
	if _at.is_empty():
		return null
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = _at
	a[Mesh.ARRAY_NORMAL] = _way
	a[Mesh.ARRAY_COLOR] = _colour
	a[Mesh.ARRAY_INDEX] = _idx
	var uv := PackedVector2Array()
	uv.resize(_at.size())
	uv.fill(SPOT)
	a[Mesh.ARRAY_TEX_UV] = uv
	var t := PackedFloat32Array()
	t.resize(_at.size() * 4)
	t.fill(0.577)  # (the spot has no bumps: any way will do)
	a[Mesh.ARRAY_TANGENT] = t
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	return m


## The stones along one line: the upper course, half a stone further the lower one on the road's side, and the dark of the joints behind both.
func _lay(line: Dictionary, tall0: float, tall1: float, dice: int, ends: Array, only := Rect2()) -> void:
	var c := KerbLines.cfg()
	var long: float = line.long
	var gap := float(c.joint) * 0.5
	var j := KerbLines.joints(line, dice)
	var r := RandomNumberGenerator.new()
	var run := []  # the dark behind the stones so far, as long as they lie in one straight line
	for i in j.size() - 1:
		if only.has_area() and not only.has_point(KerbLines.place(line, (j[i] + j[i + 1]) * 0.5)[0]):
			continue
		r.seed = hash([dice, i])
		var p := KerbLines.place(line, j[i])
		var q := KerbLines.place(line, j[i + 1])
		var ha := lerpf(tall0, tall1, smoothstep(0.15, 0.85, j[i] / long))
		var hb := lerpf(tall0, tall1, smoothstep(0.15, 0.85, j[i + 1] / long))
		var ground := 0.0
		if height_at.is_valid():
			ground = height_at.call(((p[0] as Vector2) + q[0]) * 0.5)
		var a: Vector2 = p[0]
		var b: Vector2 = q[0]
		var da: Vector2 = p[1]
		var db: Vector2 = q[1]
		if not run.is_empty() and run[2] == a and run[4] == ground and ha == hb and run[5] == ha and run[6] == ha and da.dot(run[1]) > STRAIGHT and db.dot(run[1]) > STRAIGHT:
			run[2] = b
			run[3] = db
		else:
			if not run.is_empty():
				_dark.callv(run)
			run = [a, da, b, db, ground, ha, hb]
		var first: bool = ends[0] and i == 0
		var last: bool = ends[1] and i == j.size() - 2
		_upper(a + da * gap, da, b - db * gap, db, ground, ha, hb, r, first, last)
		if Vector2(da.y, -da.x).dot(SEEN) + Vector2(db.y, -db.x).dot(SEEN) > 0.04 and minf(ha, hb) > float(c.under) * 1.6:
			var m := KerbLines.place(line, lerpf(j[i], j[i + 1], r.randf_range(0.38, 0.62)))
			var ma: Vector2 = m[0]
			var dm: Vector2 = m[1]
			_lower(a + da * (gap if first else 0.0), da, ma - dm * gap, dm, ground, r)
			_lower(ma + dm * gap, dm, b - db * (gap if last else 0.0), db, ground, r)
	if not run.is_empty():
		_dark.callv(run)


static func _tone(roll: float) -> Color:
	if _tones.is_empty():
		var sum := 0.0
		for t: Array in KerbLines.cfg().tones:
			sum += float(t[1])
		var so_far := 0.0
		for t: Array in KerbLines.cfg().tones:
			so_far += float(t[1]) / sum
			_shares.append(so_far)
			_tones.append(Color(String(t[0])).srgb_to_linear())
	for i in _tones.size():
		if roll <= _shares[i]:
			return _tones[i]
	return _tones[-1]


static func _paint(c: Color, dim: float) -> Color:
	return Color(minf(1.0, c.r * dim / SPOT_COLOUR.r), minf(1.0, c.g * dim / SPOT_COLOUR.g), minf(1.0, c.b * dim / SPOT_COLOUR.b), 0.5 / 64.0)


## A stone of the upper course from joint a to joint b (places in cells, and the way the line runs there).
func _upper(a: Vector2, da: Vector2, b: Vector2, db: Vector2, ground: float, ha: float, hb: float, r: RandomNumberGenerator, first: bool, last: bool) -> void:
	var c := KerbLines.cfg()
	var worn := float(c.worn)
	var half := float(c.wide) * 0.5 + r.randf_range(-0.005, 0.005)
	var colour := _tone(r.randf()) * r.randf_range(0.95, 1.05)
	var lift := r.randf_range(-1.0, 1.0) * float(c.rough)
	var lean := r.randf_range(-0.4, 0.4) * float(c.rough)
	var na := Vector2(da.y, -da.x)  # towards the road
	var nb := Vector2(db.y, -db.x)
	var out := (na + nb).normalized()
	var under := float(c.under) if minf(ha, hb) > float(c.under) * 1.6 else -float(c.foot)
	# Its outline from above: road side at a, road side at b, land side at b, land side at a. Side i lies between corner i and i + 1.
	var rim: Array[Vector2] = [a + na * half, b + nb * half, b - nb * half, a - na * half]
	var top := [ground + ha + lift + lean, ground + hb + lift - lean, ground + hb + lift - lean, ground + ha + lift + lean]
	var sides: Array[Vector2] = [out, db, -out, -da]
	var bright := _paint(colour, 1.0)
	var edge := _paint(colour, 1.04)
	var base := _at.size()
	for i in 4:  # the face
		var inwards := (sides[i] + sides[(i + 3) % 4]) * worn * r.randf_range(0.75, 1.3)
		_put(rim[i] - inwards, top[i], Vector3(0, 1, 0), bright)
	_quad(base, base + 1, base + 2, base + 3)
	for i in 4:  # the worn edge round it
		var n := Vector3(sides[i].x, 0.45, sides[i].y).normalized()
		_put(rim[i], top[i] - worn * 0.85, n, edge)
		_put(rim[(i + 1) % 4], top[(i + 1) % 4] - worn * 0.85, n, edge)
	for i in 4:
		var v := base + 4 + i * 2
		if sides[i].dot(SEEN) < AWAY:
			continue
		_quad(base + i, v, v + 1, base + (i + 1) % 4)
		_three(base + i, v, base + 4 + ((i + 3) % 4) * 2 + 1)
	for i in 4:  # the sides that the camera sees; between two stones only the worn edge shows
		if sides[i].dot(SEEN) < 0.02 or (i == 1 and not last) or (i == 3 and not first):
			continue
		var k := (i + 1) % 4
		var n := Vector3(sides[i].x, 0.0, sides[i].y)
		var foot: float = ground + (under + 0.012 if i == 0 and under > 0.0 else -float(c.foot))
		var shade := _paint(colour, 0.86 if i == 0 and under > 0.0 else 0.55)
		var v := _at.size()
		_put(rim[i], top[i] - worn * 0.85, n, bright)
		_put(rim[k], top[k] - worn * 0.85, n, bright)
		_put(rim[k], foot, n, shade)
		_put(rim[i], foot, n, shade)
		_quad(v, v + 1, v + 2, v + 3)


## A stone of the lower course: its front and the worn edge above it.
func _lower(a: Vector2, da: Vector2, b: Vector2, db: Vector2, ground: float, r: RandomNumberGenerator) -> void:
	var c := KerbLines.cfg()
	if a.distance_to(b) < 0.03:
		return
	var out := float(c.wide) * 0.5 + r.randf_range(0.000, 0.010)
	var na := Vector2(da.y, -da.x)
	var nb := Vector2(db.y, -db.x)
	var n := (na + nb).normalized()
	if n.dot(SEEN) < 0.02:
		return
	var up := ground + float(c.under)
	var colour := _tone(r.randf()) * r.randf_range(0.93, 1.03)
	var dim := float(c.under_dim)
	var worn := float(c.worn) * 0.6
	var v := _at.size()
	var flat := Vector3(n.x, 0.0, n.y)
	var slant := Vector3(n.x, 0.8, n.y).normalized()
	_put(a + na * (out - worn), up, slant, _paint(colour, dim * 0.85))
	_put(b + nb * (out - worn), up, slant, _paint(colour, dim * 0.85))
	_put(b + nb * out, up - worn, flat, _paint(colour, dim * 1.04))
	_put(a + na * out, up - worn, flat, _paint(colour, dim * 1.04))
	_put(b + nb * out, ground - float(c.foot), flat, _paint(colour, dim * 0.62))
	_put(a + na * out, ground - float(c.foot), flat, _paint(colour, dim * 0.62))
	_quad(v, v + 1, v + 2, v + 3)
	_quad(v + 3, v + 2, v + 4, v + 5)


## What is seen between two stones.
func _dark(a: Vector2, da: Vector2, b: Vector2, db: Vector2, ground: float, ha: float, hb: float) -> void:
	var c := KerbLines.cfg()
	var na := Vector2(da.y, -da.x)
	var nb := Vector2(db.y, -db.x)
	var half := float(c.wide) * 0.5 - 0.014
	var low := float(c.worn) + float(c.rough) + 0.004
	var colour := _paint(_tone(0.0), float(c.joint_dim))
	var v := _at.size()
	_put(a + na * half, ground + ha - low, Vector3(0, 1, 0), colour)
	_put(b + nb * half, ground + hb - low, Vector3(0, 1, 0), colour)
	_put(b - nb * half, ground + hb - low, Vector3(0, 1, 0), colour)
	_put(a - na * half, ground + ha - low, Vector3(0, 1, 0), colour)
	_quad(v, v + 1, v + 2, v + 3)
	for side: float in [1.0, -1.0]:
		if ((na + nb) * side).dot(SEEN) < 0.04:
			continue
		var n := ((na + nb) * side).normalized()
		v = _at.size()
		_put(a + na * half * side, ground + ha - low, Vector3(n.x, 0, n.y), colour)
		_put(b + nb * half * side, ground + hb - low, Vector3(n.x, 0, n.y), colour)
		_put(b + nb * half * side, ground - float(c.foot), Vector3(n.x, 0, n.y), colour)
		_put(a + na * half * side, ground - float(c.foot), Vector3(n.x, 0, n.y), colour)
		_quad(v, v + 1, v + 2, v + 3)


func _put(p: Vector2, up: float, n: Vector3, c: Color) -> void:
	_at.append(Vector3(p.x - _corner.x, up, p.y - _corner.y))
	_way.append(n)
	_colour.append(c)


## A triangle whose front is where the normals of its corners point.
func _three(a: int, b: int, c: int) -> void:
	if (_at[b] - _at[a]).cross(_at[c] - _at[a]).dot(_way[a] + _way[b] + _way[c]) > 0.0:
		_idx.append_array([a, c, b])
	else:
		_idx.append_array([a, b, c])


func _quad(a: int, b: int, c: int, d: int) -> void:
	_three(a, b, c)
	_three(a, c, d)
