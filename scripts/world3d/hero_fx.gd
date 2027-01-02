class_name HeroFx
extends WorldLayer3D
## The traces the hero leaves (docs/plans/world_rebuild, S5-23): prints of boots and hooves in sand, earth and mud, wet soles on stone after
## he has waded, dust behind him where he runs over dry land. His lights (torch, trinket, spells, a glowing weapon) are LampKeeper's and
## Actor3D's, the rings in water Water3D's. One draw for all prints and one for all dust. Numbers: data/world3d/hero_fx.json.
## --herofx=0 switches them off.

const BOOK := "res://data/world3d/hero_fx.json"
const PRINTS := 128
const PUFFS := 36
const SIZE := 0.46  # units: the square a print lies in (hero_print.gdshader)
const LIFT := 0.022
const ROUND := 256.0  # seconds after which the clock of the shaders starts anew (an instance keeps its numbers in 16 bits)
const FEET := ["mixamorig_LeftToeBase", "mixamorig_RightToeBase"]
const SAMPLE := 0.35  # units: how far apart the ground is asked for its slope

static var _book := {}
static var on := -1  # 0 or 1 once it is known; tests set it

var now := 0.0
var prints: MultiMesh
var puffs: MultiMesh
var laid := 0  # prints since the start
var _slot := 0
var _puff := 0
var _up := [true, true]  # is this foot in the air?
var _feet: Array[int] = [-1, -1]
var _toes: Array[Vector2] = [Vector2.ZERO, Vector2.ZERO]  # where they were
var _of: Skeleton3D
var _wet := 0  # steps his feet stay wet
var _last := Vector2.INF  # where the hoof prints were last laid (cells)
var _was := Vector2.INF
var _side := 1.0
var _kinds := {}  # number of a ground -> its row, {} for stone
var _mats: Array[ShaderMaterial] = []
var _actors: ActorLayer


static func wanted() -> bool:
	if on < 0:
		on = int(not "--herofx=0" in OS.get_cmdline_user_args())
	return on == 1


static func book() -> Dictionary:
	if _book.is_empty():
		_book = JSON.parse_string(FileAccess.get_file_as_string(BOOK))
	return _book


func setup(the_view: World3DView) -> void:
	super(the_view)
	if not wanted():
		return
	for ground: Dictionary in book().grounds.values():
		for k: float in ground.kinds:
			_kinds[int(k)] = ground
	for k: float in book().stone:
		_kinds[int(k)] = {}
	var flat := PlaneMesh.new()
	flat.size = Vector2.ONE * SIZE
	prints = _many("Prints", flat, PRINTS, preload("res://shaders/world3d/hero_print.gdshader"), -1)
	var card := QuadMesh.new()
	card.size = Vector2.ONE
	puffs = _many("Dust", card, PUFFS, preload("res://shaders/world3d/hero_dust.gdshader"), 2)
	_mats[1].set_shader_parameter("life", float(book().dust.life))


func _many(what: String, mesh: PrimitiveMesh, count: int, shader: Shader, order: int) -> MultiMesh:
	var m := ShaderMaterial.new()
	m.shader = shader
	m.render_priority = order
	mesh.material = m
	_mats.append(m)
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.use_custom_data = true
	mm.mesh = mesh
	mm.instance_count = count
	mm.visible_instance_count = 0
	mm.custom_aabb = AABB(Vector3(-4096, -64, -4096), Vector3(8192, 128, 8192))  # (they are few: never sorted out)
	var mi := MultiMeshInstance3D.new()
	mi.name = what
	mi.multimesh = mm
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)
	return mm


func step(delta: float) -> void:
	if prints == null or delta <= 0.0:
		return
	now = fmod(now + delta, ROUND)
	for m in _mats:
		m.set_shader_parameter("now", now)
	if _actors == null:
		for l in view.layers:
			if l is ActorLayer:
				_actors = l
	var a: Actor3D = _actors.bodies.get(hero) if _actors != null else null
	if a == null or a.body == null or a.lying or not hero.visible or Upstairs.is_upstairs(hero.cell) or a.house != null or Boat3D.aboard != null:
		_was = Vector2.INF
		return
	var here := Vector2(a.position.x, a.position.z) + Vector2(Iso3D.origin)
	var went := here.distance_to(_was) if _was != Vector2.INF else 0.0
	var pace := went / delta
	_was = here
	var kind := view.ground.kind_drawn(hero.cell) if view.ground != null else -1
	if hero.is_wading() or kind in [GroundBlend.WATER, GroundBlend.SWAMP_WATER] and view.ground.height_at(here) < -0.12:
		_wet = int(book().wet.steps)
		return
	if pace < 0.4 or pace > 12.0:
		return
	if a.horse != null:
		_hooves(here, pace)
	else:
		_boots(a, pace, delta)


## Where a foot comes down: near the ground, and it stands still while he goes on.
func _boots(a: Actor3D, pace: float, delta: float) -> void:
	var sk: Skeleton3D = a.body._skeleton
	if sk == null:
		return
	if sk != _of:
		_of = sk
		_feet = [a.body._find_bone(FEET[0]), a.body._find_bone(FEET[1])]
	var about: Dictionary = book().foot
	for i in 2:
		if _feet[i] < 0:
			continue
		var toe := sk.global_transform * sk.get_bone_global_pose(_feet[i]).origin - global_position
		var at := Vector2(toe.x, toe.z) + Vector2(Iso3D.origin)
		var goes := at.distance_to(_toes[i]) / delta / pace
		_toes[i] = at
		if goes > float(about.swings):
			_up[i] = true
		elif _up[i] and goes < float(about.stands) and toe.y - a.position.y < float(about.near):
			_up[i] = false
			var way := a.body.global_basis.z
			var ahead := Vector2(way.x, way.z).normalized()
			_print(at - ahead * 0.05, ahead, 0.0, pace)


## Hooves: two at a time, left and right in turn, a little behind and before each other.
func _hooves(here: Vector2, pace: float) -> void:
	var about: Dictionary = book().hoof
	if _last == Vector2.INF or _last.distance_to(here) > 3.0:
		_last = here
	if _last.distance_to(here) < float(about.stride):
		return
	var ahead := (here - _last).normalized()
	_last = here
	_side = -_side
	var across := Vector2(-ahead.y, ahead.x) * float(about.side) * _side
	_print(here + across + ahead * 0.45, ahead, 1.0, pace)
	_print(here - across - ahead * 0.52, ahead, 1.0, pace)


func _print(place: Vector2, ahead: Vector2, what: float, pace: float) -> void:
	var kind := view.ground.kind_drawn(Vector2i(place.floor()))
	if not _kinds.has(kind):
		_wet = maxi(_wet - 1, 0)
		return
	var g: Dictionary = _kinds[kind]
	var rain := view.weather.wetness if view.weather != null else 0.0
	if g.is_empty():
		if _wet <= 0:
			return
		_lay(place, ahead, Color(what + 2.0, now, float(book().wet.deep) * minf(1.0, _wet / 6.0), 0.01), Color(0, 0, 0, float(book().wet.life) / 256.0))
	else:
		var tone: Array = g.tone
		_lay(place, ahead, Color(what, now, float(g.deep) * (1.0 + float(book().rain.deeper) * rain), float(g.soft)), Color(tone[0], tone[1], tone[2], float(g.life) / 256.0))
		if float(g.dust) > 0.0 and rain < float(book().rain.no_dust_from) and _wet <= 0 and (what > 0.5 or pace > float(book().dust.from)):
			_dust(place - ahead * 0.10, -ahead, tone, float(g.dust) * (1.25 if what > 0.5 else 1.0) * clampf(pace / 3.6, 0.3, 1.2))
	_wet = maxi(_wet - 1, 0)


func _lay(place: Vector2, ahead: Vector2, about: Color, tone: Color) -> void:
	const D := SAMPLE
	var gr := view.ground
	var up := Vector3(gr.height_at(place - Vector2(D, 0)) - gr.height_at(place + Vector2(D, 0)), D * 2.0, gr.height_at(place - Vector2(0, D)) - gr.height_at(place + Vector2(0, D))).normalized()
	var z := (Vector3(ahead.x, 0.0, ahead.y) - up * up.dot(Vector3(ahead.x, 0.0, ahead.y))).normalized()
	var at := Vector3(place.x - Iso3D.origin.x, gr.height_at(place), place.y - Iso3D.origin.y) + up * LIFT
	prints.set_instance_transform(_slot, Transform3D(Basis(up.cross(z), up, z), at))
	prints.set_instance_custom_data(_slot, about)
	prints.set_instance_color(_slot, tone)
	_slot = (_slot + 1) % PRINTS
	laid += 1
	prints.visible_instance_count = mini(laid, PRINTS)


func _dust(place: Vector2, back: Vector2, tone: Array, much: float) -> void:
	for i in 3:
		var dice := float(posmod(hash([laid, i, "dust"]), 1000)) / 1000.0
		var way := back.rotated((dice - 0.5) * 1.6) * (0.25 + 0.35 * dice)
		puffs.set_instance_transform(_puff, Transform3D(Basis.IDENTITY, Vector3(place.x - Iso3D.origin.x, view.ground.height_at(place), place.y - Iso3D.origin.y)))
		puffs.set_instance_custom_data(_puff, Color(way.x, way.y, now + 0.05 * i, much * (0.7 + 0.5 * dice)))
		puffs.set_instance_color(_puff, Color(tone[0], tone[1], tone[2]))
		_puff = (_puff + 1) % PUFFS
	puffs.visible_instance_count = mini(puffs.visible_instance_count + 3, PUFFS)


## The prints stay where they are when the origin moves.
func shift(by: Vector3) -> void:
	for mm: MultiMesh in [prints, puffs]:
		if mm != null:
			for i in maxi(mm.visible_instance_count, 0):
				mm.set_instance_transform(i, mm.get_instance_transform(i).translated(by))
