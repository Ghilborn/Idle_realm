extends WorldLayer3D
## The wild plants that are gathered by hand (Foraging, S4-11), one node each; what was just picked is gone until it has grown again.
## data/world3d/things.json `forage` says which piece stands for which plant; a plant without one is not shown.

const LOOK_AGAIN := 1.0  # seconds
const PICTURES: Array[String] = ["models_wild"]  # (the first three plants wear models_home, the prickly pear models_desert2)

var _here := {}  # chunk -> Array of [cell, node]
var _wait := 0.0
var _held := false
const SHINE := 1.1  # units that the shine on the ground is wider than the plant
static var _under: ShaderMaterial
static var _skins := {}  # a street's material -> the same for plants


## Their pictures come behind the loading screen, not when the first plant is met.
func setup(the_view: World3DView) -> void:
	super(the_view)
	SetLibrary.ask(PICTURES)


func load_chunk(chunk: Vector2i) -> bool:
	if not _held:
		SetLibrary.hold(PICTURES)
		_held = true
	free_chunk(chunk)
	var list: Dictionary = PieceLayer.cfg().get("forage", {})
	var gen := world.generator
	var n := world.chunk_size
	var made := []
	for i in n * n:
		var cell := chunk * n + Vector2i(i % n, i / n)
		var id := Foraging.plant_at(gen, cell)
		if not list.has(id):
			continue
		var dice := hash([cell, "forage"])
		var it := PieceLayer.piece(list[id][0], Iso3D.place(cell, 0.0), dice % 360 if list[id].size() < 3 else dice % int(list[id][2]) - int(list[id][2]) / 2, float(list[id][1]) * (0.88 + 0.24 * (dice / 360 % 100) / 100.0))
		it.position.y = _foot(cell)
		dress_up(it)
		it.visible = world.resources.available(cell, world.resources.last_now)
		add_child(it)
		made.append([cell, it])
	if not made.is_empty():
		_here[chunk] = made
	return true


## A piece becomes a plant to gather: its leaves catch the light, and the ground under it shines a little.
static func dress_up(it: MeshInstance3D) -> void:
	it.material_override = dress(it)
	var size := it.mesh.get_aabb().size
	var dark := MeshInstance3D.new()
	dark.mesh = PieceLayer.flat()
	dark.material_override = _ground()
	dark.scale = Vector3.ONE * (maxf(size.x, size.z) + SHINE)
	dark.position.y = PieceLayer.LIFT
	dark.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	dark.name = "Shine"
	it.add_child(dark)


static func _ground() -> ShaderMaterial:
	if _under == null:
		_under = ShaderMaterial.new()
		_under.shader = preload("res://shaders/world3d/plant_ground.gdshader")
	return _under


## The material of a piece, told that it is a plant.
static func dress(it: MeshInstance3D) -> Material:
	var was := it.material_override as ShaderMaterial
	if not _skins.has(was):
		_skins[was] = was.duplicate()
		_skins[was].set_shader_parameter("leafy", 1.0)
	return _skins[was]


func free_chunk(chunk: Vector2i) -> void:
	for m: Array in _here.get(chunk, []):
		(m[1] as Node3D).queue_free()
	_here.erase(chunk)


func finish() -> void:
	_skins.clear()
	_under = null


func refresh(chunk: Vector2i, _rect: Rect2i) -> void:
	load_chunk(chunk)


func step(delta: float) -> void:
	_wait -= delta
	if _wait > 0.0:
		return
	_wait = LOOK_AGAIN
	for list: Array in _here.values():
		for m: Array in list:
			(m[1] as Node3D).visible = world.resources.available(m[0], world.resources.last_now)
			var foot := _foot(m[0])
			if (m[1] as Node3D).position.y != foot or not (m[1] as Node3D).has_meta("leant"):  # (the ground may have come after it)
				(m[1] as Node3D).position.y = foot
				(m[1] as Node3D).set_meta("leant", true)
				_lean(m[1], m[0])


## On a slope the shine lies along the ground, not half in it.
func _lean(it: Node3D, cell: Vector2i) -> void:
	var shine := it.get_node_or_null("Shine") as Node3D
	if shine == null or view == null or Dungeons.is_dungeon(cell):
		return
	var mid := Vector2(cell) + Vector2(0.5, 0.5)
	var up := Vector3(view.foot_at(mid - Vector2(0.7, 0.0)) - view.foot_at(mid + Vector2(0.7, 0.0)), 1.4, view.foot_at(mid - Vector2(0.0, 0.7)) - view.foot_at(mid + Vector2(0.0, 0.7))).normalized()
	up = (it.basis.orthonormalized().inverse() * up).normalized()
	var size := shine.basis.get_scale()
	shine.basis = Basis(Quaternion(Vector3.UP, up)).scaled_local(size) if up.y < 0.9999 else Basis.from_scale(size)


func _foot(cell: Vector2i) -> float:
	if Dungeons.is_dungeon(cell):  # (Cave3D and Crypt3D lay their own level floor over the ground)
		return 0.012
	return view.foot_at(Vector2(cell) + Vector2(0.5, 0.5)) if view != null else 0.0
