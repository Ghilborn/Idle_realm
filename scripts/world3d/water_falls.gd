class_name WaterFalls
## Waterfalls (S4-07): the cliffs and the water of tools/world3d/pieces/falls.py, and what flies and hangs before them.


const PIECES := "res://assets/world3d/pieces/"

static var _rock: ShaderMaterial
static var _loose: ShaderMaterial
static var _washes := {}  # shader and dice -> ShaderMaterial


## A fall with all that belongs to it; its middle is the lip, at the height of the lower water.
static func make(f: LandBrooks.Fall, dice: float, lies: float) -> Node3D:  # lies: how high the lower water stands
	var node := Node3D.new()
	node.basis = Basis(Vector3.UP, f.turn()).scaled(Vector3.ONE * f.size)
	var rock := MultiMesh.new()
	rock.transform_format = MultiMesh.TRANSFORM_3D
	rock.use_custom_data = true
	rock.mesh = Pieces3D.mesh_of(f.kind)
	rock.instance_count = 1
	rock.set_instance_transform(0, Transform3D.IDENTITY)
	rock.set_instance_custom_data(0, Color(lies - 0.3, dice, float(f.info.high) * f.size, 0.0))
	var it := MultiMeshInstance3D.new()
	it.multimesh = rock
	it.material_override = _stone()
	node.add_child(it)
	var noise := Ground3D._noises()[0] as Texture2D
	_wash(node, f.kind + "_pool", "fall_pool", 2, dice, noise)
	_wash(node, f.kind + "_water", "fall", 3, dice, noise)
	spray(node, f.info, noise)
	return node


## What has come off a cliff and lies round its foot and on its brow: boulders of the mountains, large ones against the rock in one mesh, in another (which
## throws no shadow) small ones, thinning out. `land`: how high the ground lies at a place (cells -> units); `first`: the cell they are told from.
static func stones(f: LandBrooks.Fall, dice: float, first: Vector2, land: Callable) -> Array[MultiMeshInstance3D]:
	var rng := RandomNumberGenerator.new()
	rng.seed = int(dice * 1e9) + 77
	var large := SurfaceTool.new()
	var small := SurfaceTool.new()
	large.begin(Mesh.PRIMITIVE_TRIANGLES)
	small.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rim := f.rim(0.8)
	var many := [0, 0]
	for w: Array in f.wings():
		many[0] = _wing(large, rng, many[0], w, f, first, land)
	for i in rim.size():
		var p: Vector2 = rim[i][0]
		var out: Vector2 = rim[i][1]
		var heap := 0.5 + 0.5 * sin(i * 1.45 + dice * 60.0) * sin(i * 0.59 + dice * 23.0)
		if rng.randf() < 0.30 + 0.55 * heap:
			many[0] = _boulder(large, rng, many[0], p + out * rng.randf_range(0.0, 0.35) + out.orthogonal() * rng.randf_range(-0.4, 0.4), rng.randf_range(0.42, 0.72) + 0.38 * heap * rng.randf(), first, land)
		for k in 1 + int(heap * 2.7):
			var far := 0.30 + pow(rng.randf(), 1.4) * 1.5
			many[1] = _boulder(small, rng, many[1], p + out * far + out.orthogonal() * rng.randf_range(-0.8, 0.8), lerpf(0.36, 0.10, minf(1.0, far / 1.5)) * rng.randf_range(0.7, 1.4), first, land)
	if _loose == null:
		_loose = Mountains3D.stuff().duplicate()
		_loose.set_shader_parameter("own_foot", 1.0)
	var both: Array[MultiMeshInstance3D] = []
	for i in 2:
		if many[i] == 0:
			continue
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_custom_data = true
		mm.mesh = (small if i else large).commit()
		mm.instance_count = 1
		mm.set_instance_transform(0, Transform3D.IDENTITY)
		mm.set_instance_custom_data(0, Color(0.0, dice, 1.0, 0.0))
		var it := MultiMeshInstance3D.new()
		it.multimesh = mm
		it.material_override = _loose
		if i:
			it.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		both.append(it)
	return both


## One of the rocks with which the cliff runs out into the hill (LandBrooks.Fall.wings).
static func _wing(st: SurfaceTool, rng: RandomNumberGenerator, from: int, w: Array, f: LandBrooks.Fall, first: Vector2, land: Callable) -> int:
	var size: float = float(w[2]) * f.size
	var p := f.at + f._turned((w[1] as Vector2) * f.size)
	var mesh := Mountains3D.mesh_of(w[0] + (Mountains3D.MIRROR if w[3] else ""))
	var turn := Basis(Vector3.UP, f.turn() + rng.randf_range(-0.22, 0.22)) * Basis.from_scale(Vector3(size, size * rng.randf_range(0.92, 1.1), size))
	var box := mesh.get_aabb()
	var low := INF  # the land before its foot, from one end to the other
	for x: float in [-0.7, 0.0, 0.7]:
		var q := turn * Vector3(box.position.x * 0.5 * -x + box.end.x * 0.5 * x, 0.0, box.end.z * 0.8)
		low = minf(low, land.call(p + Vector2(q.x, q.z)))
	return _put(st, from, mesh, turn, p, low - 0.10 * size, low, first)


static func _boulder(st: SurfaceTool, rng: RandomNumberGenerator, from: int, p: Vector2, size: float, first: Vector2, land: Callable) -> int:
	var mesh := Mountains3D.mesh_of("mk_boulder_" + "abcd"[rng.randi() % 4], size < 0.80)
	var box := mesh.get_aabb()
	var turn := Basis(Vector3(rng.randf_range(-0.2, 0.2), 1.0, rng.randf_range(-0.2, 0.2)).normalized(), rng.randf_range(-1.0, 1.0) * Mountains3D.TURN) * Basis.from_scale(Vector3(rng.randf_range(0.8, 1.2), rng.randf_range(0.7, 1.1), rng.randf_range(0.8, 1.2)) * size)  # (their backs are open)
	var low: float = land.call(p)
	var front: float = land.call(p + LandBrooks.TO_VIEW * 0.6 * size)
	if front > low + 0.22 * size:  # the land would hide all but its rim
		return from
	low = minf(low, front + 0.10 * size)  # (nobody looks under it)
	return _put(st, from, mesh, turn, p, low - box.position.y * size - box.size.y * size * rng.randf_range(0.16, 0.32), low, first)


## A rock more in a mesh of many. y: how high its own ground lies; low: the land there.
static func _put(st: SurfaceTool, from: int, mesh: Mesh, turn: Basis, p: Vector2, y: float, low: float, first: Vector2, kind := Color.BLACK) -> int:  # kind: g how much darker it is, b how mossy its top
	var a := mesh.surface_get_arrays(0)
	var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
	var n: PackedVector3Array = a[Mesh.ARRAY_NORMAL]
	var uv: PackedVector2Array = a[Mesh.ARRAY_TEX_UV]
	for i in v.size():
		var q := turn * v[i] + Vector3(p.x - first.x, y, p.y - first.y)
		st.set_color(Color(clampf((q.y - low) / 4.0, 0.0, 1.0), kind.g, kind.b))
		st.set_uv(uv[i])
		st.set_normal((turn.inverse().transposed() * n[i]).normalized())
		st.add_vertex(q)
	for i: int in a[Mesh.ARRAY_INDEX]:
		st.add_index(from + i)
	return from + v.size()


## The rock of the mountains with the sheet of these cliffs, on which its alpha says how wet it is.
static func _stone() -> ShaderMaterial:
	if _rock == null:
		_rock = Mountains3D.stuff().duplicate()
		_rock.set_shader_parameter("rock_n", load(PIECES + "wf_rock_n.png"))
		_rock.set_shader_parameter("rock_c", load(PIECES + "wf_rock_c.png"))
		_rock.set_shader_parameter("wet_sheet", 1.0)
	return _rock


static func _wash(node: Node3D, piece: String, shader: String, order: int, dice: float, noise: Texture2D) -> void:
	var key := "%s %d" % [shader, int(dice * 6.0)]
	if not _washes.has(key):
		var m := ShaderMaterial.new()
		m.shader = load("res://shaders/world3d/%s.gdshader" % shader)
		m.set_shader_parameter("fall", load("res://assets/world3d/fx/wf_fall.png"))
		m.set_shader_parameter("sea_foam", load(Water3D.SEA % "foam"))
		m.set_shader_parameter("noise", noise)
		m.set_shader_parameter("dice", int(dice * 6.0) * 0.17)
		m.render_priority = order
		_washes[key] = m
	var mi := MeshInstance3D.new()
	mi.mesh = Pieces3D.mesh_of(piece)
	mi.material_override = _washes[key]
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.extra_cull_margin = 0.5
	node.add_child(mi)


## Drops and mist of a fall under `stage`, whose own space is the fall's: x across, z down the river, y from the lower water.
static func spray(stage: Node3D, info: Dictionary, noise: Texture2D) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 4711
	var strikes: Array = info.strikes.filter(func(s: Array) -> bool: return s[1] < float(info.high) - 0.4)
	var drops := MultiMesh.new()
	drops.transform_format = MultiMesh.TRANSFORM_3D
	drops.use_custom_data = true
	var quad := QuadMesh.new()
	quad.size = Vector2(1, 1)
	drops.mesh = quad
	drops.instance_count = strikes.size() * 11
	for i in drops.instance_count:
		var s: Array = strikes[i % strikes.size()]
		drops.set_instance_transform(i, Transform3D(Basis.IDENTITY, Vector3(s[0], s[1], s[2])))
		drops.set_instance_custom_data(i, Color(rng.randf(), s[3], rng.randf(), pow(rng.randf(), 2.0)))
	_add(stage, drops, "fall_drops", noise, 5, AABB(Vector3(-5, -1, -2), Vector3(10, float(info.high) + 3, 8)))
	var mist := MultiMesh.new()
	mist.transform_format = MultiMesh.TRANSFORM_3D
	mist.use_custom_data = true
	mist.mesh = quad
	var low := strikes.filter(func(s: Array) -> bool: return s[1] < 0.2)
	mist.instance_count = 16
	for i in 16:
		var s: Array = low[(i * 7) % low.size()] if i < 12 else strikes[strikes.size() - 1 - i % 4]
		var size := rng.randf_range(1.1, 2.1) if i < 12 else rng.randf_range(0.6, 1.0)
		mist.set_instance_transform(i, Transform3D(Basis.from_scale(Vector3.ONE * size), Vector3(s[0] * 1.05, s[1] + 0.12 + rng.randf() * 0.2, s[2] + rng.randf_range(0.0, 0.5))))
		mist.set_instance_custom_data(i, Color(rng.randf(), rng.randf_range(0.40, 0.62) * (1.0 if i < 12 else 0.7), rng.randf_range(0.5, 1.3), rng.randf_range(0.3, 0.9)))
	_add(stage, mist, "river_mist", noise, 6, AABB(Vector3(-6, -1, -2), Vector3(12, float(info.high) + 3, 9)))


static func _add(stage: Node3D, mm: MultiMesh, shader: String, noise: Texture2D, order: int, box: AABB) -> void:
	var it := MultiMeshInstance3D.new()
	it.multimesh = mm
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/world3d/%s.gdshader" % shader)
	m.set_shader_parameter("noise", noise)
	m.render_priority = order
	it.material_override = m
	it.custom_aabb = box
	it.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	stage.add_child(it)
