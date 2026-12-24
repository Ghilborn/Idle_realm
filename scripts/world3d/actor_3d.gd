class_name Actor3D
extends Node3D
## Somebody in the 3D world: a body at a cell, lit by the place it stands in (docs/plans/world_rebuild/GUIDE.md 3.3, 5.6).
## Set cell_pos, height, facing, house and clock, then call step(delta) every frame.

const FILE := "res://data/world3d/actors.json"
const BUILT := 1.90 * ActorRig.RIG_HEIGHT_SCALE_M  # how tall ActorRig stands by itself, in units
const CHEST := 1.1  # where the light is read
const FAR := 0.25  # units walked before it is read again
const MUCH := 0.02  # or when the light itself changed by this share
const GLIDE := 0.15  # seconds to the new light

var kind := "hero"
var body: ActorRig
var cell_pos := Vector2.ZERO  # in cells, whole numbers = the middle of a cell
var height := 0.0  # of the floor, in units
var facing := 6  # HeroSprites row: 0 to 7 = W, NW, N, NE, E, SE, S, SW on the screen
var house: SetNode  # the building they are in, or null outdoors
var clock: SkyClock

var _cube: Array[Vector3] = []
var _goal: Array[Vector3] = []
var _read_at := Vector3.INF
var _read_tones: Array[Vector3] = []
var _read_house: SetNode
var _shadow: MeshInstance3D
var _lit: Array[GeometryInstance3D] = []

var _crowd := false

static var _table := {}


func _init(what := "hero") -> void:
	kind = what
	if _table.is_empty():
		_table = JSON.parse_string(FileAccess.get_file_as_string(FILE))
	var about: Dictionary = _table.get(kind, _table.hero)
	_crowd = about.get("crowd", false)
	body = ActorRig.new()
	body.lit_shader = preload("res://shaders/world3d/actor_lit.gdshader")
	var holder := Node3D.new()
	holder.name = "Size"
	holder.scale = Vector3.ONE * float(about.height) / BUILT
	add_child(holder)
	holder.add_child(body)
	_shadow = MeshInstance3D.new()
	var q := PlaneMesh.new()
	q.size = Vector2(0.95, 0.95)
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/world3d/foot_shadow.gdshader")
	q.material = m
	_shadow.mesh = q
	_shadow.position.y = 0.02
	_shadow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_shadow)


## Dresses the body: the same words as Hero3DSprite.apply_look.
func dress(female: bool, equipment: Dictionary, hair := "", skin := "e5c4a1", hair_colour := "4a3120", tool := "") -> void:
	body.apply_look(female, equipment, hair, skin, hair_colour, tool)
	_lit.clear()
	for n in ActorRig._walk_tree(body):
		if n is MeshInstance3D and not n.is_queued_for_deletion():
			_lit.append(n)
			if _crowd:  # many of them: the soft spot under their feet has to do
				n.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if not _cube.is_empty():
		_put()


func play(clip: String) -> void:
	body.play_anim(clip)


func step(delta: float) -> void:
	position = Vector3(cell_pos.x - Iso3D.origin.x + 0.5, height, cell_pos.y - Iso3D.origin.y + 0.5)
	if body._current_facing != facing:
		body.set_facing(facing)
	if clock == null or clock.now.is_empty():
		return
	var tones := _tones()
	if _read_house != house or _read_at == Vector3.INF or _read_at.distance_to(position) > FAR or _changed(tones):
		_goal = light_at(position + Vector3(0.0, CHEST, 0.0), house, tones, clock.now.sun_dir)
		_read_at = position
		_read_tones = tones
		_read_house = house
	if _cube.is_empty():
		_cube = _goal.duplicate()
		_put()
	elif _cube != _goal:
		var t := minf(1.0, delta / GLIDE)
		var near := true
		for f in 6:
			_cube[f] = _cube[f].lerp(_goal[f], t)
			near = near and _cube[f].distance_to(_goal[f]) < 0.002
		if near:
			_cube = _goal.duplicate()
		_put()


## Fire A, B, C, sky, sun bounce, sun direct (none of it while a live sun shines).
func _tones() -> Array[Vector3]:
	var fire: Dictionary = house.fire if house != null else {"A": Vector3.ZERO, "B": Vector3.ZERO, "C": Vector3.ZERO}
	var out: Array[Vector3] = [fire.A, fire.B, fire.C, clock.now.sky, clock.now.sun, Vector3.ZERO if clock.live_sun else clock.now.sun]
	return out


func _changed(tones: Array[Vector3]) -> bool:
	for i in 6:
		if tones[i].distance_to(_read_tones[i]) > MUCH * maxf(_read_tones[i].length(), 0.05):
			return true
	return false


## The light arriving at a place from +x, -x, +y, -y, +z, -z.
static func light_at(p: Vector3, in_house: SetNode, tones: Array[Vector3], sun_dir: Vector3) -> Array[Vector3]:
	if in_house != null:
		return in_house.probes().read(in_house.transform.affine_inverse() * p, tones, in_house.swap)
	var out: Array[Vector3] = []
	for way: Vector3 in [Vector3.RIGHT, Vector3.LEFT, Vector3.UP, Vector3.DOWN, Vector3.BACK, Vector3.FORWARD]:
		out.append(tones[3] * (0.62 + 0.38 * way.y) + tones[4] * 0.16 + tones[5] * maxf(way.dot(-sun_dir), 0.0))  # (as set_lit does for pieces)
	return out


func _put() -> void:
	for gi in _lit:
		if is_instance_valid(gi):
			SetProbes.put(gi, _cube)
	_shadow.set_instance_shader_parameter("dark", 0.75 if house != null else (0.35 if clock.live_sun else 0.55))
