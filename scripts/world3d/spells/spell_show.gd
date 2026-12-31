class_name SpellShow
extends RefCounted
## One spell as it is seen, from the hands to the last ember (S5-22; CombatFx makes them, steps them and lets them go).
## A spell of its own: a script here that extends this, begin() builds its nodes under `root`, show() moves them for `age` seconds.
## Looks only: who is hit and when stands in Hero and data/spells.json.

const TEX := {"puffs": "sp_puff", "flames": "sp_fire", "flow": "sp_flow", "frost": "sp_frost", "rune": "sp_rune"}

static var _mats := {}
static var _meshes := {}

var fx: CombatFx
var root: Node3D  # null without a screen: only the lamps burn then
var from := Vector3.ZERO  # the feet of the caster
var to := Vector3.ZERO  # the ground under the foe, or `from`
var hand := Vector3.ZERO  # where it leaves the caster
var hand_now := Callable()  # -> where that hand is by now (the hero's own spells)
var opts := {}
var look := {}  # colours: data/world3d/spells3d.json "shows"
var number := 1  # dice
var age := 0.0
var life := 1.0
var full := true  # false: many at once, so with fewer parts
var _lamps: Array[int] = []
var _timed: Array[GeometryInstance3D] = []  # their shaders want `age`


## Where things stand and how long it takes. (Without a screen only this runs.)
func plan() -> void:
	pass


func begin() -> void:
	pass


func show(_delta: float) -> void:
	pass


func step(delta: float) -> void:
	for n in _timed:
		n.set_instance_shader_parameter("age", age)
	show(delta)


func finish() -> void:
	var g := fx._grid()
	for l in _lamps:
		if l >= 0 and g != null:
			g.remove(l)
	_lamps.clear()
	if is_instance_valid(root):
		root.queue_free()
	root = null


func shift(by: Vector3) -> void:
	from += by
	to += by
	hand += by
	if is_instance_valid(root):
		root.position += by


# --- tools -----------------------------------------------------------------------------------------------------------------

## Lamp number `i` of this spell on the light grid; put out with power 0.
func lamp(i: int, at: Vector3, colour: Color, power: float, reach: float, wide := 1.3) -> void:
	var g := fx._grid()
	if g == null:
		return
	while _lamps.size() <= i:
		_lamps.append(-1)
	if power <= 0.01:
		if _lamps[i] >= 0:
			g.remove(_lamps[i])
			_lamps[i] = -1
		return
	var c := colour.srgb_to_linear() * power
	if _lamps[i] < 0:
		_lamps[i] = g.add(Vector2(at.x, at.z), c, reach, wide, clampf(at.y - fx._ground_y(at.x, at.z), 0.35, 2.2))
	g.move(_lamps[i], Vector2(at.x, at.z), reach)
	g.tint(_lamps[i], c)


## The names of all their shaders.
static func shaders() -> PackedStringArray:
	var names := PackedStringArray()
	for f in ResourceLoader.list_directory("res://shaders/world3d/spells/"):
		if f.ends_with(".gdshader"):
			names.append(f.trim_suffix(".gdshader"))
	return names


static func paint(shader: String, look: Dictionary, priority: int, keep := true) -> ShaderMaterial:
	var key := "%s %d %s" % [shader, priority, look]
	if keep and _mats.has(key):
		return _mats[key]
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/world3d/spells/%s.gdshader" % shader)
	m.render_priority = priority
	for k: String in look:
		if k in ["how", "light", "cleans", "lamp"]:
			continue
		m.set_shader_parameter(k, Color(String(look[k])) if look[k] is String else look[k])
	for k: String in TEX:
		m.set_shader_parameter(k, load("res://assets/world3d/fx/%s.png" % TEX[k]))
	if keep:  # (what is made for one cast alone goes with it)
		_mats[key] = m
	return m


## What stands in the air (priority -3 and up) is drawn after the shadows on the ground, in the order of its priority; what lies on the ground
## comes before them.
static func _in_order(n: GeometryInstance3D, priority: int) -> int:
	if priority < -3:
		return priority
	n.sorting_offset = 3.0 * priority
	return 1


## A mesh with one of the shaders of shaders/world3d/spells/.
func put(mesh: Mesh, shader: String, priority := -1, more := {}) -> MeshInstance3D:
	var n := MeshInstance3D.new()
	n.name = shader.capitalize()
	n.mesh = mesh
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	n.material_override = paint(shader, look.merged(more, true), _in_order(n, priority), more.is_empty())
	n.extra_cull_margin = 6.0
	root.add_child(n)
	_timed.append(n)
	return n


func put_motes(m: SpellMotes, priority := -1) -> MultiMeshInstance3D:
	var n := m.node(look, 1)
	_in_order(n, priority)
	n.set_instance_shader_parameter("floor_y", fx._ground_y(to.x, to.z))
	n.custom_aabb = AABB(from.min(to), (to - from).abs()).grow(5.0)
	root.add_child(n)
	_timed.append(n)
	return n


## A strip `n` long and one wide, for shaders that bend it themselves: UV.x along, UV.y across.
static func strip(n: int) -> ArrayMesh:
	return grid(n, 1)


static func grid(nx: int, ny: int) -> ArrayMesh:
	var key := Vector2i(nx, ny)
	if not _meshes.has(key):
		_meshes[key] = _sheet(nx, ny, func(u: float, v: float) -> Vector3: return Vector3(u, 0.0, v))
	return _meshes[key]


## A sheet that lies on the ground as it is: `place` says where (u, v) is.
func on_ground(nx: int, ny: int, place: Callable, over := 0.045) -> ArrayMesh:
	return _sheet(nx, ny, func(u: float, v: float) -> Vector3:
		var p: Vector3 = place.call(u, v)
		return Vector3(p.x, fx._ground_y(p.x, p.z) + over, p.z))


static func _sheet(nx: int, ny: int, place: Callable) -> ArrayMesh:
	var verts := PackedVector3Array()
	var uvs := PackedVector2Array()
	var index := PackedInt32Array()
	for j in ny + 1:
		for i in nx + 1:
			var uv := Vector2(float(i) / nx, float(j) / ny)
			verts.append(place.call(uv.x, uv.y))
			uvs.append(uv)
			if i < nx and j < ny:
				var a := j * (nx + 1) + i
				index.append_array([a, a + 1, a + nx + 2, a, a + nx + 2, a + nx + 1])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_INDEX] = index
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return m


## A crystal one unit high: six uneven sides and a slanted point.
static func crystal() -> ArrayMesh:
	if _meshes.has("crystal"):
		return _meshes["crystal"]
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var ring := [1.0, 0.82, 1.08, 0.9, 1.12, 0.78]
	var tip := Vector3(0.22, 1.0, -0.12)
	for i in 6:
		var a := TAU * i / 6.0
		var b := TAU * (i + 1) / 6.0
		var p0 := Vector3(cos(a), 0, sin(a)) * float(ring[i])
		var p1 := Vector3(cos(b), 0, sin(b)) * float(ring[(i + 1) % 6])
		var q0 := p0 * 0.72 + Vector3(0.10, 0.62 + 0.08 * sin(a * 2.0), -0.05)
		var q1 := p1 * 0.72 + Vector3(0.10, 0.62 + 0.08 * sin(b * 2.0), -0.05)
		for tri: Array in [[p0, q0, q1], [p0, q1, p1], [q0, tip, q1]]:
			var n: Vector3 = (tri[2] - tri[0]).cross(tri[1] - tri[0]).normalized()
			for k in 3:
				var v: Vector3 = tri[k]
				var corner := Color(1.0 if k == 0 else 0.0, 1.0 if k == 1 else 0.0, 1.0 if k == 2 else 0.0)  # how near an edge is; not the one across a facet
				if tri[2] == q1 and tri[0] == p0:
					corner.g = 1.0
				elif tri[2] == p1:
					corner.b = 1.0
				st.set_color(corner)
				st.set_normal(n)
				st.set_uv(Vector2(float(i) / 6.0, v.y))
				st.add_vertex(v)
	_meshes["crystal"] = st.commit()
	return _meshes["crystal"]


static func ease_out(u: float) -> float:
	return 1.0 - pow(1.0 - clampf(u, 0.0, 1.0), 3.0)
