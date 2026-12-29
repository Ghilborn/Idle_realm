class_name Grotto3D
extends RefCounted
## What makes the cave mouth of a swamp grotto its own (PoiLayer): an eerie green light out of the hill, and black water round it (Water3D.foul).

const BLACK := 11.0  # cells: so far the water is foul

static var _skins := {}


## Changes what PoiLayer.build_cave_mouth_node made for this cell. `facing`: "S" or "E", the way the mouth looks.
static func light(built: Dictionary, corner: Vector2i, facing: String) -> void:
	var root: Node3D = built.node
	(root.get_node("CaveBlackBack") as MeshInstance3D).material_override = skin(0)
	root.get_node("CaveShadowFloor").free()
	var foot: float = (root.get_node("CaveBlackBack") as MeshInstance3D).mesh.get_aabb().position.y + 0.16
	var out := Vector3(1, 0, 0) if facing == "E" else Vector3(0, 0, 1)
	var side := Vector3(0, 0, 1) if facing == "E" else Vector3(1, 0, 0)
	var mouth := Vector3(0.5, foot, 0.5) + side * 0.35 - out * 0.9  # (the middle of the gap)
	var fan := MeshInstance3D.new()
	fan.mesh = _fan(mouth - out * 1.6 + Vector3.UP * 0.05, out, side)
	fan.material_override = skin(1)
	fan.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	root.add_child(fan)
	var haze := MeshInstance3D.new()
	var quad := QuadMesh.new()
	quad.size = Vector2(5.4, 5.0)
	haze.mesh = quad
	haze.material_override = skin(2)
	haze.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	haze.position = mouth + out * 0.9 + Vector3.UP * 1.5
	haze.rotation.y = PI / 4.0
	root.add_child(haze)
	var at := Vector2(corner) + Vector2(mouth.x, mouth.z)
	var way := Vector2(out.x, out.z)
	built.lamps = [{"at": at + way * 0.3, "color": Color(0.55, 3.6, 0.75), "reach": 7.5, "flame": 1.1}, {"at": at + way * 3.2, "color": Color(0.12, 1.0, 0.22), "reach": 8.0, "flame": 1.6}]


static func _fan(at: Vector3, out: Vector3, side: Vector3) -> ArrayMesh:
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = PackedVector3Array([at - side * 4.2, at + side * 4.2, at + side * 4.2 + out * 9.0, at - side * 4.2 + out * 9.0])
	a[Mesh.ARRAY_TEX_UV] = PackedVector2Array([Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)])
	a[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 1, 2, 0, 2, 3])
	var m := ArrayMesh.new()
	m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	return m


static func skin(mode: int) -> ShaderMaterial:
	if not _skins.has(mode):
		var m := ShaderMaterial.new()
		m.shader = load("res://shaders/world3d/grotto_glow.gdshader")
		m.set_shader_parameter("mode", mode)
		m.set_shader_parameter("noise", load("res://assets/world3d/fx/smoke_noise.png"))
		m.render_priority = [0, 5, 10][mode]
		_skins[mode] = m
	return _skins[mode]
