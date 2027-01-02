class_name Scraps3D
extends MultiMeshInstance3D
## Leaves and chips of wood that fly up, come down and lie for a few seconds (S4-02, S5-23): one draw for all of them, moved by their shader.

const ROUND := 256.0  # seconds after which the clock of the shader starts anew
const LIFE := 4.5

var now := 0.0
var thrown := 0  # since the start
var _slot := 0
var _quiet := INF  # seconds since the last one was thrown


func _init(most := 160) -> void:
	name = "Scraps"
	var card := QuadMesh.new()
	card.size = Vector2.ONE
	multimesh = MultiMesh.new()
	multimesh.transform_format = MultiMesh.TRANSFORM_3D
	multimesh.use_colors = true
	multimesh.use_custom_data = true
	multimesh.mesh = card
	multimesh.instance_count = most
	multimesh.visible_instance_count = 0
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/world3d/fx_scraps.gdshader")
	m.set_shader_parameter("life", LIFE)
	material_override = m
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	custom_aabb = AABB(Vector3(-4096, -64, -4096), Vector3(8192, 128, 8192))
	visible = false


func step(delta: float) -> void:
	now = fmod(now + delta, ROUND)
	_quiet += delta
	visible = _quiet < LIFE + 0.1
	if visible:
		(material_override as ShaderMaterial).set_shader_parameter("now", now)
	else:
		_slot = 0
		multimesh.visible_instance_count = 0


## One of them. `at`: where it starts; `high`: how far over the ground that is; `way`: its speed; `chip`: of wood, otherwise a leaf; `later`: seconds from now.
func throw(at: Vector3, high: float, way: Vector3, size: float, tone: Color, chip: bool, later := 0.0) -> void:
	var b := Basis.from_scale(Vector3(size, maxf(high, 0.01), size))
	multimesh.set_instance_transform(_slot, Transform3D(b, at))
	multimesh.set_instance_custom_data(_slot, Color(way.x, way.z, now + later, way.y))
	multimesh.set_instance_color(_slot, Color(tone.r, tone.g, tone.b, float(chip)))
	_slot = (_slot + 1) % multimesh.instance_count
	thrown += 1
	_quiet = -later
	multimesh.visible_instance_count = mini(maxi(multimesh.visible_instance_count, 0) + 1, multimesh.instance_count)


func shift(by: Vector3) -> void:
	for i in maxi(multimesh.visible_instance_count, 0):
		multimesh.set_instance_transform(i, multimesh.get_instance_transform(i).translated(by))
