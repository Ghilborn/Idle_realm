class_name RiverLayer
extends WorldLayer3D
## The water of the rivers (LandBrooks, S4-07): for each a sheet that follows it down the land, its falls (WaterFalls), and the rings of
## who wades in it. What lies along it is ShoreLayer's (BrookDress).

const SIDE := 1.7  # cells that the sheet reaches further to each side than its water: the bank cuts it off
const ACROSS: Array[float] = [-1.0, -0.62, -0.32, 0.0, 0.32, 0.62, 1.0]
const RINGS := 8

static var _stuff: ShaderMaterial

var _nodes := {}  # Brook -> Node3D
var _held := {}  # Brook -> {chunk: true}
var _rings: Array[Vector4] = []
var _slot := 0
var _next := 0.0


func setup(the_view: World3DView) -> void:
	super(the_view)
	_rings.resize(RINGS)
	_rings.fill(Vector4.ZERO)


func _brooks() -> LandBrooks:
	var ponds := world.generator.ponds
	return ponds.brooks if ponds != null else null


func load_chunk(chunk: Vector2i) -> bool:
	var all := _brooks()
	var n := world.chunk_size
	if all == null or absi(chunk.x * n) > 45000:
		return true
	for b in all.round_(Rect2(Vector2(chunk * n), Vector2.ONE * n)):
		if not _held.has(b):
			_held[b] = {}
		_held[b][chunk] = true
		if not _nodes.has(b):
			_nodes[b] = _make(b)
			add_child(_nodes[b])
	return true


func free_chunk(chunk: Vector2i) -> void:
	for b: LandBrooks.Brook in _held.keys():
		_held[b].erase(chunk)
		if _held[b].is_empty():
			_held.erase(b)
			(_nodes[b] as Node).queue_free()
			_nodes.erase(b)


func stuff() -> ShaderMaterial:
	if _stuff == null:
		_stuff = ShaderMaterial.new()
		_stuff.shader = preload("res://shaders/world3d/river.gdshader")
		if view.ground != null:
			for k: String in ["heights", "level_high", "noise"] + (["streams"] if LandBrooks.to_sea() else []):
				_stuff.set_shader_parameter(k, view.ground.material.get_shader_parameter(k))
		_stuff.set_shader_parameter("sea_waves", load(Water3D.SEA % "waves"))
		_stuff.set_shader_parameter("sea_foam", load(Water3D.SEA % "foam"))
		_stuff.render_priority = 1
		_stuff.set_shader_parameter("running", float(not "--current=0" in OS.get_cmdline_user_args()))
	return _stuff


func _make(b: LandBrooks.Brook) -> Node3D:
	var node := Node3D.new()
	var first := Vector2i(b.path[0])
	node.position = Iso3D.place(first, 0.0)
	var mi := MeshInstance3D.new()
	mi.mesh = sheet(b, Vector2(first))
	mi.material_override = stuff()
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.add_child(mi)
	var high := Iso3D.up_of_px(Heights.level_px())
	for f in b.falls:
		var foot := b.land[-1] if f.spring else b.land[b.fall]
		var lies := (foot - float(RollingHills.data().water)) * high
		var it := WaterFalls.make(f, b.dice, lies)
		it.position = Vector3(f.at.x - first.x, lies, f.at.y - first.y)
		node.add_child(it)
		for heap in WaterFalls.stones(f, b.dice, Vector2(first), _ground_at):
			node.add_child(heap)
	return node


## How high the ground lies at a place, as it is drawn where that is known.
func _ground_at(p: Vector2) -> float:
	if view.ground != null and view.ground.kind_drawn(Vector2i(p.round())) != Ground3D.NOTHING:
		return view.ground.height_at(p + Vector2(0.5, 0.5))
	return view.world.generator.land_level(p) * Iso3D.up_of_px(Heights.level_px())


## The sheet of a river: rows across it from its mouth up, closer together where it falls.
static func sheet(b: LandBrooks.Brook, first: Vector2) -> ArrayMesh:
	var high := Iso3D.up_of_px(Heights.level_px())
	var low := float(RollingHills.data().water)
	var last := b.path.size() - 1.0
	var rows := []  # [where along it, height, foam, how much of it is there]
	var lip := b.fall - 0.35  # (a fall is a piece of its own, WaterFalls)
	var foot := lip - float(b.falls[0].info.foot[2]) * b.falls[0].size if b.fall >= 0 else -99.0
	var cap := b.half[-1] + SIDE  # a spring in the grass is a round pool: its water reaches past the river's last point
	var end := last - 0.9 if b.rock else last + cap
	var s := -8.0 if b.sea else 0.0  # (one that reaches the sea runs on under its waves)
	while s <= end:
		if b.fall < 0 or s < lip - 0.2 or s > lip + 0.75:
			var foam := 0.62 * smoothstep(6.0, 1.0, foot - s) if s < lip else 0.10
			if b.rock:
				foam = maxf(foam, 0.62 * smoothstep(7.5, 2.5, last - s))
			rows.append([s, (LandBrooks.Brook.along(b.land, s if b.fall < 0 else (maxf(s, b.fall + 1.0) if s > lip else minf(s, b.fall))) - low) * high, foam, (smoothstep(-8.0, -7.0, s) if b.sea else smoothstep(b.edge - 3.1, b.edge - 0.3, s)) * (1.0 if b.rock else smoothstep(0.0, 0.4, last + cap - s))])
		s += 0.5
	if b.fall >= 0:
		rows.append([lip + 0.78, (b.land[b.fall + 1] - low) * high, 0.1, 1.0])
	rows.sort_custom(func(p: Array, q: Array) -> bool: return p[0] < q[0])
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var wide := ACROSS.size()
	var was := PackedVector2Array()  # the row before
	for row: Array in rows:
		var at: float = row[0]
		var p: Vector2 = b.place(at)
		var way: Vector2 = (b.place(minf(maxf(at, 0.0) + 0.6, last)) - b.place(maxf(minf(at, last) - 0.6, 0.0))).normalized()
		var half := LandBrooks.Brook.along(b.half, minf(at, last))
		var side := SIDE - 0.55 * smoothstep(1.4, 2.4, half) + (1.5 * smoothstep(1.8, 3.2, half) if b.sea else 0.0)  # (a great one wets more of its banks)
		if b.fall >= 0:  # (at its lip the rocks hold it)
			side = lerpf(0.30, SIDE, smoothstep(0.8, 2.6, at - lip)) if at > lip else side
		var reach: float = half + side + 0.05
		var turn := absf((b.place(minf(at + 1.5, last)) - b.place(clampf(at, 0.0, last))).angle_to(b.place(clampf(at, 0.0, last)) - b.place(clampf(at - 1.5, 0.0, last)))) / 1.5 if b.sea and at > 1.5 and at < last - 1.5 else 0.0  # radians a cell
		var across := 0
		var now := PackedVector2Array()
		for x: float in ACROSS:
			var q: Vector2 = p + Vector2(-way.y, way.x) * x * reach
			var y: float = row[1]
			if b.sea:  # on the inside of a tight bend the rows would cross: there they stop at each other, and the water stands as high as its bed has it there
				var crossed := was.size() > across and (q - was[across]).dot(way) < 0.0
				if crossed:
					q = was[across]
				if crossed or turn * absf(x * reach) > 0.4:
					y = (LandBrooks.Brook.along(b.land, b.field(q, 12.0).y) - low) * high
				now.append(q)
				across += 1
			st.set_uv(Vector2(x * reach / half, at))
			st.set_uv2(Vector2(half, smoothstep(27.0, 12.0, at) if b.sea else 0.0))
			st.set_color(Color(row[2], smoothstep(2.6, 0.9, at - lip) if b.fall >= 0 and at > lip else 0.0, row[3] * (0.0 if absf(x) > 0.9 and (b.rock and at > last - 6.0 or b.sea and at < -6.0) else 1.0), smoothstep(1.7, 3.2, half) if b.sea else 0.0))
			st.set_normal(Vector3.UP)
			st.set_tangent(Plane(Vector3(-way.x, 0.0, -way.y), 1.0))
			st.add_vertex(Vector3(q.x - first.x, y, q.y - first.y))
		was = now
	for r in rows.size() - 1:
		if b.fall >= 0 and rows[r][0] < lip and rows[r + 1][0] > lip:
			continue
		for i in wide - 1:
			var a := r * wide + i
			for k: int in [a, a + wide, a + 1, a + 1, a + wide, a + wide + 1]:
				st.add_index(k)
	return st.commit()


func step(delta: float) -> void:
	if _nodes.is_empty():
		return
	var o := Iso3D.origin
	var at := view.place_of(hero)
	for i in RINGS:
		if _rings[i].w > 0.0:
			_rings[i].z += delta
			if _rings[i].z > 3.2:
				_rings[i].w = 0.0
	_next -= delta
	if _next <= 0.0 and not WakeLayer.wanted() and hero.state == Walker.State.WALKING and _brooks() != null and _brooks().at(hero.cell) == 1:
		_next = 0.26
		_rings[_slot] = Vector4(at.x, at.z, 0.0, 1.0)
		_slot = (_slot + 1) % RINGS
	stuff().set_shader_parameter("origin", Vector2(posmod(o.x, 256), posmod(o.y, 256)))
	stuff().set_shader_parameter("rings", _rings)


func shift(by: Vector3) -> void:
	super(by)
	for i in RINGS:
		_rings[i] += Vector4(by.x, by.z, 0.0, 0.0)


func finish() -> void:
	_stuff = null
