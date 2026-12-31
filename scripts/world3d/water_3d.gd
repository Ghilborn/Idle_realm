class_name Water3D
extends WorldLayer3D
## The water of the 3D world: one level sheet that goes with the hero and shows wherever the ground's map has water under it. The
## ground makes the beds (Ground3D sinks them). The feet of whoever wades near the hero send rings over it.

const WIDE := 72.0
const RINGS := 16
const SEA := "res://assets/world3d/fx/sea_%s.png"  # tools/world3d/sea_textures.py

## The water of a pond (the owner chose the blue one, 30 December). near, far: its colour where it is thin and where it is deep; how: how fast it hides the bed with
## its depth and towards the middle, how much at the least, duckweed; light: ruffled patches, the sky in it, the sun's net on the bed, waves.
const POND := {"near": Vector3(0.050, 0.250, 0.235), "far": Vector3(0.0040, 0.052, 0.098), "how": Vector4(1.15, 1.85, 0.10, 0.0), "light": Vector4(0.0, 0.55, 1.5, 0.9)}

static var foul := {}  # cell -> how far round it the water is black (the grotto of a swamp)

var _sheets: Array[MeshInstance3D] = []  # clear water, the swamps' water
var _rings: Array[Vector4] = []
var _slot := 0
var _next := 0.0
var _up := 0.0
var _still := -1.0  # how much of a pond the open water near the hero is
var _look := 0.0
var _seen := Vector2i.ZERO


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
			if LandBrooks.to_sea():
				m.set_shader_parameter("streams", ground.material.get_shader_parameter("streams"))
		m.set_shader_parameter("only", 2 if bog == 1 else 1)
		if bog == 1:
			dark(m)
		else:
			m.set_shader_parameter("open_water", true)
			m.set_shader_parameter("surf", 1.0 if surf() else 0.0)
			if surf():
				m.set_shader_parameter("sea", 1.0)
				m.set_shader_parameter("sea_waves", load(SEA % "waves"))
				m.set_shader_parameter("sea_foam", load(SEA % "foam"))
				if ground != null:
					ground.material.set_shader_parameter("sea_foam", load(SEA % "foam"))
			m.set_shader_parameter("rivers", 0.0 if not LandBrooks.wanted() else (2.0 if LandBrooks.to_sea() else 1.0))
			for k: String in POND:
				m.set_shader_parameter("pond_" + k, POND[k])
			if ShoreLayer.wanted():
				m.set_shader_parameter("sea_waves", load(SEA % "waves"))
				m.set_shader_parameter("sea_foam", load(SEA % "foam"))
			m.set_shader_parameter("glimmers", 0.30)
			m.set_shader_parameter("shallow", Vector3(0.050, 0.230, 0.200))
			m.set_shader_parameter("deeper", Vector3(0.006, 0.058, 0.078))
		mi.material_override = m
		add_child(mi)
		_sheets.append(mi)


## Do breakers roll in and run up the beaches, and does the sand slope down into the sea? Only in the 3D world; --surf3d=0 switches it off.
static var _surf := -1


static func surf() -> bool:
	if _surf < 0:
		_surf = int(World3DView.wanted() and not "--surf3d=0" in OS.get_cmdline_user_args())
	return _surf == 1


## Bog water: brown, murky, with duckweed; it hardly moves and gives the lights back.
static func dark(m: ShaderMaterial) -> void:
	for p: Array in [["shallow", Vector3(0.050, 0.085, 0.070)], ["deeper", Vector3(0.012, 0.052, 0.056)], ["murk", 5.5], ["lamps", 0.13], ["glimmers", 0.55], ["froth", 0.15], ["weed", 0.36], ["flow", Vector2(0.06, -0.06)]]:
		m.set_shader_parameter(p[0], p[1])


## Ponds and lakes of the green country lie still among their trees; the sea does not. Whichever is nearer to the hero says how the sheet moves.
func _calm(delta: float) -> void:
	if not ShoreLayer.wanted() and not OasisLayer.wanted():
		return
	_look -= delta
	if _look > 0.0 and _still >= 0.0:
		return
	var now := _still < 0.0 or (hero.cell - _seen).length_squared() > 100  # (put elsewhere)
	_seen = hero.cell
	_look = 0.5
	var c := hero.cell
	var gen := world.generator
	var goal := _still
	var spring := 0.0
	for far in [0, 4, 8, 12, 17, 22]:
		var fresh := 0
		var sea := 0
		for i in 12:
			var q := c + Vector2i(Vector2.from_angle(i * TAU / 12.0) * far)
			if gen.tile_at(q) == WorldGenerator.Tile.WATER and not ShoreLayer.in_river(gen, q):  # (a river has its own sheet)
				if gen.biome_at(q) == WorldGenerator.Biome.DESERT and not gen.is_ocean(q):
					fresh += 1
					spring = 1.0
				elif ShoreLayer.wanted() and ShoreLayer.is_fresh(gen, q):
					fresh += 1
				else:
					sea += 1
		if fresh + sea > 0:
			goal = 1.0 if fresh >= sea else 0.0
			break
	_still = maxf(goal, 0.0) if now else move_toward(_still, maxf(goal, 0.0), 0.2)
	(_sheets[0].material_override as ShaderMaterial).set_shader_parameter("still", _still)
	(_sheets[0].material_override as ShaderMaterial).set_shader_parameter("spring", spring)
	if surf():  # (no breakers on a pond, and none run up its bank)
		var rolls := 1.0 if _still < 0.5 else 0.0
		(_sheets[0].material_override as ShaderMaterial).set_shader_parameter("surf", rolls)
		(_sheets[0].material_override as ShaderMaterial).set_shader_parameter("sea", rolls)
		view.ground.material.set_shader_parameter("surf", rolls)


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
	if _next <= 0.0 and not WakeLayer.wanted() and at.y < _up - 0.03 and hero.state == Walker.State.WALKING:
		_next = 0.26
		_rings[_slot] = Vector4(at.x, at.z, 0.0, 1.0)
		_slot = (_slot + 1) % RINGS
	_calm(delta)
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
