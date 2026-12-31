class_name SpellMotes
extends RefCounted
## The small parts of a spell, laid out once and moved by the graphics chip (shaders/world3d/spells/motes.gdshader): one draw for all of them.
##   var m := SpellMotes.new(seed); m.add(SpellMotes.SPARK, at, way, born, life, size, {...}); m.node(palette, priority)

enum {SPARK, PUFF, FLAME, GLINT, RING, BUBBLE, SHARD, LIGHT, BLAZE}

const FLOATS := 20

static var _mats := {}
static var _quad: QuadMesh

var dice := RandomNumberGenerator.new()
var count := 0
var _buf := PackedFloat32Array()


func _init(number := 1) -> void:
	dice.seed = number


## `more`: grow = its size at the end (share), drag, rise = pull upwards, stretch = how much longer when fast, turn = radians a second,
## tint, much = 0 to 1. A drag below 0: it is drawn in to `at` from `way` away, `rise` = how far it turns round on the way.
func add(what: int, at: Vector3, way: Vector3, born: float, life: float, size: float, more := {}) -> void:
	var c: Color = more.get("tint", Color.WHITE)
	_buf.append_array(PackedFloat32Array([
		way.x, born, float(more.get("grow", 1.0)), at.x,
		way.y, life, float(more.get("drag", 0.0)), at.y,
		way.z, size, float(more.get("rise", 0.0)), at.z,
		c.r, c.g, c.b, float(more.get("much", 1.0)),
		float(what), dice.randf(), float(more.get("stretch", 0.0)), float(more.get("turn", 0.0))]))
	count += 1


func any(from: float, to: float) -> float:
	return dice.randf_range(from, to)


## Somewhere in a ball.
func ball(radius: float) -> Vector3:
	return Vector3(dice.randfn(), dice.randfn(), dice.randfn()).normalized() * radius * pow(dice.randf(), 0.4)


## `look`: hot, mid, low, smoke (colours), inner.
func node(look: Dictionary, priority := -1) -> MultiMeshInstance3D:
	if _quad == null:
		_quad = QuadMesh.new()
		_quad.size = Vector2.ONE
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.use_custom_data = true
	mm.mesh = _quad
	mm.instance_count = count
	if count > 0:
		mm.buffer = _buf
	var n := MultiMeshInstance3D.new()
	n.name = "Motes"
	n.multimesh = mm
	n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	n.material_override = SpellShow.paint("motes", look, priority)
	return n
