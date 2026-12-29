class_name Maw3D
extends RefCounted
## The Sunken Maw above ground (Pois._layout_corrupted_oasis): a sinkhole with a molten floor that is itself the way below, burnt land round
## it, and what is left of an oasis. The rock is the mountains' own, the plants are those of the desert, charred.

const RADIUS := 5.5
const DEEP := 3.6
const PLANTS := {
	"palm_tall_a": ["de_palm_a", 1.05], "palm_tall_b": ["de_palm_b", 1.05], "palm_med": ["de_palm_a", 0.85], "palm_short": ["de_palm_b", 0.68],
	"joshua_a": ["de_joshua", 0.8], "joshua_b": ["de_joshua_b", 1.1], "saguaro_a": ["de_cactus_tall", 1.0],
	"prickly_pear_a": ["de_prickly_pear", 0.9], "prickly_pear_b": ["de_cactus_barrel", 0.8], "prickly_pear_c": ["de_agave", 0.9],
	"shrub_straw": ["de_agave", 0.6], "desert_branch": ["de_skull", 1.0],
}
const TALL := ["de_palm_a", "de_palm_b", "de_joshua", "de_joshua_b", "de_cactus_tall"]
const HALF := ["palm_med", "palm_short", "palm_tall_b"]  # (every other one of these is left out: the grove was drawn for thin flat palms)

static var _noise: Texture2D
static var _burnt_skins := {}


## How far from its middle the mouth ends in a direction (maw_hole.gdshaderinc has the same).
static func mouth_at(a: float, dice: float) -> float:
	return RADIUS * (1.0 + 0.065 * sin(a * 3.0 + dice) + 0.045 * sin(a * 5.0 + dice * 1.7) + 0.022 * sin(a * 11.0 + dice * 2.3))


## {node, lamps, tris, draw_calls} as PoiLayer's other places; `corner` = the cell its node stands on (Iso3D.at).
static func build(p: Dictionary, corner: Vector2i, elev: Callable) -> Dictionary:
	var kit: Dictionary = p.corrupted_oasis_kit
	var root := Node3D.new()
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([corner, "maw"])
	var dice := rng.randf() * TAU
	var rect: Rect2i = kit.crater.rect
	var middle := Vector2(rect.position) + Vector2(rect.size) * 0.5  # (corners of cells)
	var rim: float = elev.call(middle + Vector2(RADIUS + 1.0, 0.0))
	var o := Vector2(corner) + Vector2(0.5, 0.5)
	var at := func(q: Vector2, up: float) -> Vector3: return Vector3(q.x - o.x, up, q.y - o.y)
	var world_mid := Vector3(middle.x - Iso3D.origin.x, rim, middle.y - Iso3D.origin.y)
	_floor(root, middle, rim, at, world_mid, dice)
	_burnt(root, middle, float(kit.basin_radius) + 2.0, elev, at, world_mid, dice)
	var low: Array[Vector2] = []
	var loose: Array = []  # [MultiMeshInstance3D, places]: what fades when it stands before the hero (FrontLayer.add)
	_plants(root, kit.props, middle, low, elev, at, rng, loose)
	_rocks(root, middle, rim, dice, rng, at, world_mid, low, elev)
	_vines(root, middle, dice, rng, elev, at)
	var lamps: Array[Dictionary] = [{"at": middle, "color": Color(9.0, 1.0, 0.22), "reach": 15.0, "flame": 0.9}]
	for i in 4:
		lamps.append({"at": middle + Vector2.from_angle(PI * 0.5 * i + 0.4) * (RADIUS + 0.5), "color": Color(4.0, 0.42, 0.10), "reach": 7.0, "flame": 0.9})
	return {"node": root, "tris": 0, "draw_calls": 0, "lamps": lamps, "crows": [], "loose": loose}


static func noise() -> Texture2D:
	if _noise == null:
		var n := FastNoiseLite.new()
		n.seed = 4
		n.frequency = 0.012
		n.fractal_octaves = 4
		var t := NoiseTexture2D.new()
		t.width = 256
		t.height = 256
		t.seamless = true
		t.generate_mipmaps = true
		t.noise = n
		_noise = t
	return _noise


static func _tell(m: ShaderMaterial, world_mid: Vector3, dice: float) -> void:
	m.set_shader_parameter("maw", Vector4(world_mid.x, world_mid.y, world_mid.z, RADIUS))
	m.set_shader_parameter("maw_dice", dice)
	m.set_shader_parameter("molten", -DEEP)


## The far walls of the pit, as deep as one sees, and a broken lip all round, open where the path comes in.
static func _rocks(root: Node3D, middle: Vector2, rim: float, dice: float, rng: RandomNumberGenerator, at: Callable, world_mid: Vector3, low: Array[Vector2], elev: Callable) -> void:
	var m := PoiLayer.mountain_rock_material().duplicate() as ShaderMaterial
	m.shader = preload("res://shaders/world3d/maw_rock.gdshader")
	_tell(m, world_mid, dice)
	var all := {}
	var put := func(id: String, q: Vector2, up: float, yaw: float, size: Vector3) -> void:
		var mirrored := rng.randf() < 0.5
		var key := id + (Mountains3D.MIRROR if mirrored else "")
		if not all.has(key):
			all[key] = []
		all[key].append([Transform3D(Basis(Vector3.UP, yaw).scaled_local(size), at.call(q, up)), Color(up, rng.randf(), size.y * 3.0, float(mirrored))])
	var away := PI * 1.25  # (from the middle to the wall that faces us)
	for i in 9:  # the walls
		var a := away + (i - 4) * 0.36
		var n := Vector2.from_angle(a)
		var q := middle + n * (mouth_at(a, dice) + 0.25)
		put.call("mk_outcrop_a", q, rim - DEEP - 0.5, atan2(-n.x, -n.y) + rng.randf_range(-0.2, 0.2), Vector3(0.62, rng.randf_range(1.12, 1.25), 0.36))
		n = Vector2.from_angle(a + 0.18)
		put.call("mk_outcrop_a", middle + n * (mouth_at(a + 0.18, dice) + 1.05), rim - DEEP + 1.1, atan2(-n.x, -n.y) + rng.randf_range(-0.25, 0.25), Vector3(0.66, rng.randf_range(0.86, 0.98), 0.42))
	var count := 34
	for i in count:  # the lip
		var a := TAU * (i + rng.randf_range(-0.3, 0.3)) / count
		var n := Vector2.from_angle(a)
		if absf(angle_difference(a, PI * 0.5)) < 0.30:
			continue
		var back := maxf(n.dot(Vector2(-0.7071, -0.7071)), 0.0)
		var id: String = ["mk_boulder_a", "mk_boulder_b", "mk_boulder_c", "mk_rubble_a"][rng.randi() % 4]
		var size := rng.randf_range(0.55, 0.85) + 0.45 * back
		put.call(id, middle + n * (mouth_at(a, dice) + 0.32 + 0.25 * rng.randf()), rim - 0.12 - 0.22 * rng.randf(), PI * 0.25 + rng.randf_range(-0.6, 0.6), Vector3(size, size * rng.randf_range(0.55, 0.9), size))
	for i in 26:  # and what broke off it
		var a := rng.randf() * TAU
		if absf(angle_difference(a, PI * 0.5)) < 0.36:
			continue
		var size := rng.randf_range(0.4, 0.9)
		put.call(["mk_boulder_c", "mk_boulder_d", "mk_rubble_a"][i % 3], middle + Vector2.from_angle(a) * (RADIUS + rng.randf_range(1.0, 3.2)), rim - 0.08, PI * 0.25 + rng.randf_range(-0.7, 0.7), Vector3.ONE * size)
	for q: Vector2 in low:
		put.call(["mk_boulder_a", "mk_boulder_b", "mk_boulder_c"][rng.randi() % 3], q, float(elev.call(q)) - 0.06, PI * 0.25 + rng.randf_range(-0.6, 0.6), Vector3.ONE * rng.randf_range(0.42, 0.72))
	for key: String in all:
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.use_custom_data = true
		mm.mesh = Mountains3D.mesh_of(key, false)
		mm.instance_count = all[key].size()
		for i in mm.instance_count:
			mm.set_instance_transform(i, all[key][i][0])
			mm.set_instance_custom_data(i, all[key][i][1])
		_show(root, mm, m, false)


static func _floor(root: Node3D, middle: Vector2, rim: float, at: Callable, world_mid: Vector3, dice: float) -> void:
	for wall: bool in [true, false]:
		var m := ShaderMaterial.new()
		m.shader = preload("res://shaders/world3d/maw_floor.gdshader")
		m.set_shader_parameter("noise", noise())
		m.set_shader_parameter("wall", wall)
		_tell(m, world_mid, dice)
		var mesh: PrimitiveMesh
		if wall:
			mesh = CylinderMesh.new()
			mesh.top_radius = RADIUS + 3.2
			mesh.bottom_radius = RADIUS + 3.2
			mesh.height = DEEP
			mesh.cap_top = false
			mesh.cap_bottom = false
			mesh.radial_segments = 32
			mesh.rings = 0
		else:
			mesh = PlaneMesh.new()
			mesh.size = Vector2.ONE * (RADIUS + 3.4) * 2.0
		var mi := MeshInstance3D.new()
		mi.mesh = mesh
		mi.material_override = m
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.position = at.call(middle, rim - (DEEP * 0.5 + 0.02 if wall else DEEP))
		mi.custom_aabb = AABB(Vector3(-12, -8, -12), Vector3(24, 16, 24))
		root.add_child(mi)


static func _burnt(root: Node3D, middle: Vector2, reach: float, elev: Callable, at: Callable, world_mid: Vector3, dice: float) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var n := ceili(reach)
	for y in range(-n, n + 1):
		for x in range(-n, n + 1):
			var q := middle + Vector2(x, y)
			st.add_vertex(at.call(q, float(elev.call(q)) + 0.035))
	var w := n * 2 + 1
	for y in w - 1:
		for x in w - 1:
			if Vector2(x - n + 0.5, y - n + 0.5).length() < reach + 1.0:
				var i := y * w + x
				for k: int in [i, i + 1, i + w, i + 1, i + w + 1, i + w]:
					st.add_index(k)
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/world3d/maw_burnt.gdshader")
	m.set_shader_parameter("noise", noise())
	_tell(m, world_mid, dice)
	m.set_shader_parameter("reach", reach)
	m.render_priority = -20
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(mi)


static func _plants(root: Node3D, props: Array, middle: Vector2, low: Array[Vector2], elev: Callable, at: Callable, rng: RandomNumberGenerator, loose: Array) -> void:
	var all := {}
	var turn := 0
	for q: Dictionary in props:
		var kind := String(q.kind)
		var what: Array = PLANTS.get(kind, [])
		if kind.begins_with("obsidian"):
			continue
		if what.is_empty():
			continue
		var off := Vector2(q.cell) + Vector2(0.5, 0.5) - middle
		if off.x + off.y > 0.0 and absf(off.x - off.y) < 11.0 and off.x + off.y < 19.0 and String(what[0]) in TALL:
			low.append(Vector2(q.cell) + Vector2(0.5, 0.5))  # (nothing tall stands between the pit and us: a rock instead)
			continue
		if kind in HALF:
			turn += 1
			if turn % 2 == 0:
				continue
		if not all.has(what[0]):
			all[what[0]] = []
		var place := Vector2(q.cell) + Vector2(0.5, 0.5)
		var size: float = what[1] * rng.randf_range(0.88, 1.1)
		var lean := Basis.from_euler(Vector3(rng.randf_range(-0.07, 0.07), rng.randf() * TAU, rng.randf_range(-0.07, 0.07)))
		all[what[0]].append(Transform3D(lean.scaled(Vector3.ONE * size), at.call(place, float(elev.call(place)) - 0.02)))
	for id: String in all:
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = Pieces3D.mesh_of(id, int(Pieces3D.lighter()))
		mm.instance_count = all[id].size()
		for i in mm.instance_count:
			mm.set_instance_transform(i, all[id][i])
		loose.append([_show(root, mm, _charred(Pieces3D.about()[id].array), true), all[id]])


## What fire left of the owner's plants: their own pictures in one dark hue.
static func _charred(array: String) -> ShaderMaterial:
	if not _burnt_skins.has(array):
		var m := PieceLayer.skin(array).duplicate() as ShaderMaterial
		m.set_shader_parameter("all_stone", true)
		m.set_shader_parameter("stone_hue", Vector4(0.105, 0.080, 0.082, 0.96))
		_burnt_skins[array] = m
	return _burnt_skins[array]


static func _show(root: Node3D, mm: MultiMesh, m: Material, shadow: bool) -> MultiMeshInstance3D:
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = mm
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(mi)
	return mi


## Thick purple roots that come up out of the pit, over the lip and out into the grove.
static func _vines(root: Node3D, middle: Vector2, dice: float, rng: RandomNumberGenerator, elev: Callable, at: Callable) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var first := 0
	for i in 13:
		var a := TAU * (i + rng.randf_range(-0.25, 0.25)) / 13.0
		if absf(angle_difference(a, PI * 0.5)) < 0.34:
			continue
		first = _vine(st, first, middle, a, mouth_at(a, dice), rng.randf_range(3.0, 6.5), rng.randf_range(0.20, 0.34), rng, elev, at)
	st.generate_normals()
	st.generate_tangents()
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/world3d/maw_vine.gdshader")
	m.set_shader_parameter("grain", load("res://assets/world3d/pieces/mk_grain.png"))
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	mi.material_override = m
	root.add_child(mi)


static func _vine(st: SurfaceTool, first: int, middle: Vector2, a: float, mouth: float, far: float, thick: float, rng: RandomNumberGenerator, elev: Callable, at: Callable) -> int:
	const SIDES := 8
	var steps := 26
	var f := rng.randf() * TAU
	var wild := rng.randf_range(0.25, 0.55)
	var line: Array[Vector3] = []
	for s in steps + 1:
		var t := float(s) / steps
		var r := mouth - 0.55 + far * t
		var b := a + wild * sin(t * 5.0 + f) * (0.25 + t) / (1.0 + 0.12 * far)
		var q := middle + Vector2.from_angle(b) * r
		var over := smoothstep(0.0, 0.07, t) * smoothstep(0.42, 0.12, t) * 0.40  # over the lip
		var up := float(elev.call(q)) + over + 0.10 * maxf(sin(t * 13.0 + f), -0.3) * (1.0 - t) + thick * 0.4
		if s < 3:
			up -= [0.9, 0.35, 0.05][s]
		line.append(at.call(q, up))
	for s in steps + 1:
		var t := float(s) / steps
		var ahead := (line[mini(s + 1, steps)] - line[maxi(s - 1, 0)]).normalized()
		var side := ahead.cross(Vector3.UP).normalized()
		var up := side.cross(ahead)
		var r := thick * pow(1.0 - t * 0.97, 0.75) * (1.0 + 0.16 * sin(t * 31.0 + f * 3.0))
		for k in SIDES + 1:
			var w := TAU * k / SIDES
			var bump := 1.0 + 0.14 * sin(w * 3.0 + t * 22.0)
			st.set_uv(Vector2(float(k) / SIDES, t * far * 1.1))
			st.add_vertex(line[s] + (side * cos(w) + up * sin(w)) * r * bump)
	for s in steps:
		for k in SIDES:
			var i := first + s * (SIDES + 1) + k
			for c: int in [i, i + SIDES + 1, i + 1, i + 1, i + SIDES + 1, i + SIDES + 2]:
				st.add_index(c)
	return first + (steps + 1) * (SIDES + 1)
