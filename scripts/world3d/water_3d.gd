class_name Water3D
extends WorldLayer3D
## The water of the 3D world: one level sheet that goes with the hero and shows wherever the ground's map has water under it. The
## ground makes the beds (Ground3D sinks them). The feet of whoever wades near the hero send rings over it.

const WIDE := 72.0
const RINGS := 16

static var foul := {}  # cell -> how far round it the water is black (the grotto of a swamp)

var _sheets: Array[MeshInstance3D] = []  # clear water, the swamps' water
var _rings: Array[Vector4] = []
var _slot := 0
var _next := 0.0
var _up := 0.0


func setup(the_view: World3DView) -> void:
	super(the_view)
	var ground := the_view.ground
	_up = -float(RollingHills.data().water) * Iso3D.up_of_px(Heights.level_px())
	_rings.resize(RINGS)
	_rings.fill(Vector4.ZERO)
	for bog in 2:
		var mi := MeshInstance3D.new()
		mi.name = ["Clear", "Bog"][bog]
		var plane := PlaneMesh.new()
		plane.size = Vector2.ONE * WIDE
		mi.mesh = plane
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		var m := ShaderMaterial.new()
		m.shader = preload("res://shaders/world3d/water.gdshader")
		if ground != null:
			for k: String in ["heights", "level_high", "noise", "map", "shoal"]:
				m.set_shader_parameter(k, ground.material.get_shader_parameter(k))
		m.set_shader_parameter("only", 2 if bog == 1 else 1)
		if bog == 1:
			dark(m)
		else:
			m.set_shader_parameter("open_water", true)
			m.set_shader_parameter("glimmers", 0.30)
			m.set_shader_parameter("shallow", Vector3(0.050, 0.230, 0.200))
			m.set_shader_parameter("deeper", Vector3(0.006, 0.058, 0.078))
		mi.material_override = m
		add_child(mi)
		_sheets.append(mi)


## Bog water: brown, murky, with duckweed; it hardly moves and gives the lights back.
static func dark(m: ShaderMaterial) -> void:
	for p: Array in [["shallow", Vector3(0.050, 0.085, 0.070)], ["deeper", Vector3(0.012, 0.052, 0.056)], ["murk", 5.5], ["lamps", 0.13], ["glimmers", 0.55], ["froth", 0.15], ["weed", 0.36], ["flow", Vector2(0.06, -0.06)]]:
		m.set_shader_parameter(p[0], p[1])


func shift(by: Vector3) -> void:
	super(by)
	for i in RINGS:
		_rings[i] += Vector4(by.x, by.z, 0.0, 0.0)


func step(delta: float) -> void:
	var at := view.place_of(hero)
	var o := Iso3D.origin
	for i in RINGS:
		if _rings[i].w > 0.0:
			_rings[i].z += delta
			if _rings[i].z > 3.2:
				_rings[i].w = 0.0
	_next -= delta
	if _next <= 0.0 and at.y < _up - 0.03 and hero.state == Walker.State.WALKING:
		_next = 0.26
		_rings[_slot] = Vector4(at.x, at.z, 0.0, 1.0)
		_slot = (_slot + 1) % RINGS
	var worst := Vector4.ZERO  # the nearest foul place, in units of the view
	for c: Vector2i in foul:
		var q := Vector2(c) + Vector2(0.5, 0.5) - Vector2(o)
		if q.distance_to(Vector2(at.x, at.z)) < 60.0 and (worst.z == 0.0 or q.distance_to(Vector2(at.x, at.z)) < Vector2(worst.x, worst.y).distance_to(Vector2(at.x, at.z))):
			worst = Vector4(q.x, q.y, foul[c], 1.0)
	for s in _sheets:
		s.position = Vector3(roundf(at.x), _up, roundf(at.z))
		var m := s.material_override as ShaderMaterial
		m.set_shader_parameter("foul", worst)
		m.set_shader_parameter("origin", Vector2(posmod(o.x, 256), posmod(o.y, 256)))
		m.set_shader_parameter("rings", _rings)
