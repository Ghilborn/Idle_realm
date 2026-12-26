class_name ContactShade
extends RefCounted
## The dark round the foot of a thing that stands outdoors, in the thing's own outline, so that it stands in the paving and not on a picture of it.
## data/world3d/things.json, feet: id -> patches, each [x, z, half its width, half its depth, how round its corners are, how far the dark reaches, how dark, and 0 more where one sees the ground under it].

const LIST := "res://data/world3d/things.json"
const LIFT := 0.02

static var _feet := {}  # id -> its patches, once one is asked for a mesh of them
static var _paint: ShaderMaterial


static func has(id: String) -> bool:
	if _feet.is_empty():
		_feet = ((JSON.parse_string(FileAccess.get_file_as_string(LIST)) as Dictionary).feet as Dictionary).duplicate()
	return _feet.has(id)


static func node(id: String) -> MeshInstance3D:
	if not has(id):
		return null
	if _feet[id] is Array:
		_feet[id] = _mesh(_feet[id])
	if _paint == null:
		_paint = ShaderMaterial.new()
		_paint.shader = preload("res://shaders/world3d/contact.gdshader")
		_paint.set_shader_parameter("outline", true)
	var mi := MeshInstance3D.new()
	mi.name = "Foot"
	mi.mesh = _feet[id]
	mi.material_override = _paint
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	return mi


static func _mesh(patches: Array) -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for i in patches.size():
		var p: Array = patches[i]
		var wide := float(p[2]) + float(p[5])
		var deep := float(p[3]) + float(p[5])
		for c: Vector2 in [Vector2(-1, -1), Vector2(1, -1), Vector2(1, 1), Vector2(-1, 1)]:
			st.set_uv(Vector2(c.x * wide, c.y * deep))
			st.set_uv2(Vector2(p[2], p[3]))
			st.set_color(Color(float(p[4]) * 0.25, p[5], p[6], 1.0 if p.size() < 8 else 0.0))  # (a colour goes to 1; the roundest corner is 4)
			st.add_vertex(Vector3(float(p[0]) + c.x * wide, LIFT + 0.0008 * i, float(p[1]) + c.y * deep))
		for k: int in [0, 1, 2, 0, 2, 3]:
			st.add_index(i * 4 + k)
	return st.commit()
